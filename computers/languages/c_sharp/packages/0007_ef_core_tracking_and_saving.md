# EF Core: Tracking and Saving

Change tracking, no-tracking queries, identity resolution, entity states, `SaveChanges`, `ExecuteUpdate`/`ExecuteDelete`, and transactions.

Snippets use the model and seed data from [Setup and models](0002_ef_core_setup_and_models.md). Logged SQL comes from `LogTo` as shown on [Querying](0005_ef_core_querying.md).

## Tracking queries

By default, a query that returns entities is a tracking query. The context remembers each entity (a snapshot of its values) so `SaveChanges` can write changes back.

Identity resolution: one tracked instance per primary key. A second query that finds the same row returns the same object.

```csharp
Product a = db.Products.First(p => p.ProductId == 1);
Product b = db.Products.First(p => p.ProductName == "Chai");
Console.WriteLine(ReferenceEquals(a, b)); // True
```

The tracked instance is not refreshed. EF Core does not overwrite a tracked entity's values with database values on a later query:

```csharp
Product chai = db.Products.Single(p => p.ProductId == 1);
db.Products.ExecuteUpdate(s => s.SetProperty(p => p.Stock, (short)999)); // changes the database directly
Console.WriteLine(chai.Stock);                                                 // 49
Console.WriteLine(db.Products.Single(p => p.ProductId == 1).Stock);              // 49
Console.WriteLine(db.Products.AsNoTracking().Single(p => p.ProductId == 1).Stock); // 999
```

(`Stock` was 39, then 49 after an earlier `ExecuteUpdate` added 10.)

## No-tracking queries

| Method | Tracked | Identity resolution |
|---|---|---|
| Default | Yes | Yes |
| `AsNoTracking()` | No | No: same row, new instance each time |
| `AsNoTrackingWithIdentityResolution()` | No | Yes, within that one query |
| `AsTracking()` | Yes | Yes. Use when the default is no-tracking. |

```csharp
Product c = db.Products.AsNoTracking().First(p => p.ProductId == 1);
Product d = db.Products.AsNoTracking().First(p => p.ProductId == 1);
Console.WriteLine(ReferenceEquals(c, d));              // False
Console.WriteLine(db.ChangeTracker.Entries().Count()); // 1   only `a` from above

var plain = db.Products.AsNoTracking()
    .Include(p => p.Category).Where(p => p.CategoryId == 1).ToList();
Console.WriteLine(ReferenceEquals(plain[0].Category, plain[1].Category));       // False

var resolved = db.Products.AsNoTrackingWithIdentityResolution()
    .Include(p => p.Category).Where(p => p.CategoryId == 1).ToList();
Console.WriteLine(ReferenceEquals(resolved[0].Category, resolved[1].Category)); // True
```

- No-tracking queries are generally quicker. Use them for read-only results.
- No-tracking queries ignore local changes and added-but-unsaved entities. They return what is in the database.
- Without identity resolution, the same row can appear as many objects. Not always a win: repeating a large no-tracking query in one context duplicates every entity.
- A projection with no entity types in it (`Select(p => new { p.ProductId, p.ProductName })`) tracks nothing. Checked: entry count stayed at `1`.
- Keyless entity types are never tracked.

Change the default:

```csharp
db.ChangeTracker.QueryTrackingBehavior = QueryTrackingBehavior.NoTracking;          // this instance
optionsBuilder.UseQueryTrackingBehavior(QueryTrackingBehavior.NoTracking);           // every instance, in OnConfiguring
```

## Entity states

| `EntityState` | Tracked | In database | `SaveChanges` does |
|---|---|---|---|
| `Detached` | No | - | Nothing |
| `Added` | Yes | No | `INSERT` |
| `Unchanged` | Yes | Yes | Nothing |
| `Modified` | Yes | Yes | `UPDATE` of the changed columns only |
| `Deleted` | Yes | Yes | `DELETE` |

## Insert, update, delete with `SaveChanges`

```csharp
Product p = new() { CategoryId = 2, ProductName = "Bob's Burgers", Cost = 500m, Stock = 72 };
db.Products.Add(p);
Console.WriteLine($"{db.Entry(p).State} {p.ProductId}");            // Added 0
int affected = db.SaveChanges();
Console.WriteLine($"{affected} {db.Entry(p).State} {p.ProductId}"); // 1 Unchanged 7

p.Cost += 20m;
Console.WriteLine(db.Entry(p).State); // Modified
db.SaveChanges();

db.Products.Remove(p);
Console.WriteLine(db.Entry(p).State); // Deleted
db.SaveChanges();
Console.WriteLine(db.Entry(p).State); // Detached
```

SQL sent by the three `SaveChanges` calls (parameters hidden):

```sql
INSERT INTO "Products" ("CategoryId", "UnitPrice", "Discontinued", "ProductName", "UnitsInStock")
VALUES (@p0, @p1, @p2, @p3, @p4)
RETURNING "ProductId";

UPDATE "Products" SET "UnitPrice" = @p0
WHERE "ProductId" = @p1
RETURNING 1;

DELETE FROM "Products"
WHERE "ProductId" = @p0
RETURNING 1;
```

- `SaveChanges()` returns an `int`: the number of state entries (entities) written to the database. `SaveChangesAsync()` returns `Task<int>`.
- The database generated `ProductId = 7`. EF Core read it back with `RETURNING` and set the property.
- The `UPDATE` only sets `UnitPrice`: EF Core tracks changes per property.
- `db.Add(p)` works too. The generic method knows the entity type, so it knows the table.
- `Remove` on an `Added` entity just stops tracking it. No `DELETE` is sent.
- `RemoveRange(entities)` removes many. Each still becomes its own `DELETE`.

### When changes are detected

Snapshot change tracking: EF Core compares current values to the snapshot taken when the entity was tracked. It does this in `DetectChanges()`.

`DetectChanges()` runs automatically in `SaveChanges`, `ChangeTracker.Entries()`, `ChangeTracker.HasChanges()`, and `DbSet.Local`. `db.Entry(x)` detects changes for that one entity. You rarely call it yourself.

## `ExecuteUpdate` and `ExecuteDelete` (EF Core 7+)

Bulk update and delete: one SQL statement, no entities loaded, no change tracker.

```csharp
int updated = db.Products
    .Where(p => p.CategoryId == 1)
    .ExecuteUpdate(s => s.SetProperty(p => p.Stock, p => p.Stock + 10));
Console.WriteLine(updated); // 3

int deleted = db.Products.Where(p => p.Discontinued).ExecuteDelete();
Console.WriteLine(deleted); // 1
```

```sql
UPDATE "Products" AS "p"
SET "UnitsInStock" = "p"."UnitsInStock" + 10
WHERE "p"."CategoryId" = 1

DELETE FROM "Products" AS "p"
WHERE "p"."Discontinued"
```

- `SetProperty(property, value)`. The value is a constant or a lambda over the current row (`p => p.Stock + 10`).
- Chain `SetProperty` calls to set several columns in one `UPDATE`.
- Both return the number of rows affected. Async: `ExecuteUpdateAsync`, `ExecuteDeleteAsync`.
- They run immediately. They are not queued for `SaveChanges`.

EF Core 10: the setters can be a normal lambda with statements, so conditions are easy:

```csharp
bool rename = true;
db.Products
    .Where(p => p.ProductId == 6)
    .ExecuteUpdate(s =>
    {
        s.SetProperty(p => p.Stock, (short)0);
        if (rename) s.SetProperty(p => p.ProductName, "Ikura (sold out)");
    });
```

```sql
UPDATE "Products" AS "p"
SET "UnitsInStock" = @p,
    "ProductName" = @p1
WHERE "p"."ProductId" = 6
```

Types must match. A `decimal?` property times a `double` literal does not compile:

```csharp
.ExecuteUpdate(s => s.SetProperty(p => p.Cost, p => p.Cost * 1.1));
// error CS0019: Operator '*' cannot be applied to operands of type 'decimal?' and 'double'
```

Use `1.1m`.

| | `SaveChanges` | `ExecuteUpdate` / `ExecuteDelete` |
|---|---|---|
| Loads entities first | Yes | No |
| Uses change tracker | Yes | No. Tracked entities are not updated (see [Tracking queries](#tracking-queries)). |
| Statements | One per entity | One per call |
| Insert | Yes (`Add`) | No. Update and delete only. |
| Transaction | Implicit, per call | None of its own |
| Concurrency tokens | Checked automatically | Not checked. Use the returned row count. |
| Providers | All | Relational only |

Do not mix both on the same entities. Example from Learn: load a blog (rating 5), `ExecuteUpdate` sets the database to 6, then `blog.Rating += 2` and `SaveChanges` writes 7. The `ExecuteUpdate` change is lost.

Databases usually allow only one table per `UPDATE` or `DELETE`.

## Transactions

### Implicit

If the provider supports transactions, all changes in one `SaveChanges` call are applied in a transaction. It fully succeeds, or the database is left unchanged.

`ExecuteUpdate`, `ExecuteDelete`, and separate `SaveChanges` calls do not share a transaction. To group them, start one.

### Explicit

`IDbContextTransaction` is in `Microsoft.EntityFrameworkCore.Storage`.

```csharp
using IDbContextTransaction t = db.Database.BeginTransaction();
Console.WriteLine(t.GetDbTransaction().IsolationLevel); // Serializable
db.Products.Add(new Product { CategoryId = 1, ProductName = "Temp" });
db.SaveChanges();
Console.WriteLine(db.Products.Count()); // 6   visible inside the transaction
t.Rollback();
Console.WriteLine(db.Products.Count()); // 5
```

- `Commit()` makes the changes permanent. `Rollback()` undoes them.
- Disposing without `Commit()` rolls back. Checked: a `using` block with `SaveChanges` and no `Commit` left the count at 5.
- Async: `BeginTransactionAsync`, `CommitAsync`, `RollbackAsync`.
- Inside a transaction, `SaveChanges` creates a savepoint first. On error it rolls back to the savepoint, not the whole transaction.
- Manual savepoints: `t.CreateSavepoint("name")`, `t.RollbackToSavepoint("name")`.
- Explicit transactions do not work with retrying execution strategies (connection resiliency).

### Isolation levels

`BeginTransaction(IsolationLevel.ReadCommitted)` asks for a level. What you get depends on the database.

| `System.Data.IsolationLevel` | Meaning (from the .NET docs) |
|---|---|
| `ReadUncommitted` | Dirty reads possible. No shared locks issued, no exclusive locks honored. |
| `ReadCommitted` | No dirty reads. Data can change before the transaction ends: non-repeatable reads and phantoms possible. |
| `RepeatableRead` | Locks all data a query used. No non-repeatable reads. Phantoms still possible. |
| `Serializable` | Range lock. Others cannot update or insert rows in the range until the transaction ends. |
| `Snapshot` | Reads a stored version of the data. Less blocking. Does not see other transactions' changes, even on requery. |

SQLite transactions are serializable by default (printed above). Microsoft.Data.Sqlite treats the requested level as a minimum and promotes it to `ReadUncommitted` (shared cache only) or `Serializable`.

## Questions

> [!question]
> Two tracking queries in one context return the same row. How many objects do you get?

> [!answer]-
> One. Identity resolution returns the already-tracked instance. `AsNoTracking()` would return two.

> [!question]
> A row changes in the database after you loaded it with a tracking query. You query it again in the same context. Which value do you see?

> [!answer]-
> The old value. EF Core returns the tracked instance and does not overwrite it with database values. Use `AsNoTracking()` or a new context to see the new value.

> [!question]
> What does `SaveChanges()` return?

> [!answer]-
> An `int`: the number of state entries (entities) written to the database.

> [!question]
> After `Add(p)` and `SaveChanges()`, what are `p`'s state and key?

> [!answer]-
> `Unchanged`, and `ProductId` holds the database-generated value (read back with `RETURNING` on SQLite). Before saving it was `Added` with key `0`.

> [!question]
> You load a product, then call `ExecuteUpdate` on it. Does the loaded object change?

> [!answer]-
> No. `ExecuteUpdate` bypasses the change tracker. The tracked instance keeps its old values, and a later `SaveChanges` can overwrite the `ExecuteUpdate` change.

> [!question]
> Is a single `SaveChanges` call atomic? Are two `ExecuteUpdate` calls atomic together?

> [!answer]-
> One `SaveChanges` runs in a transaction, so yes. Two `ExecuteUpdate` calls do not share one. Wrap them in `db.Database.BeginTransaction()` and `Commit()`.

> [!question]
> A transaction is disposed without `Commit()`. What happens?

> [!answer]-
> It rolls back. None of its changes stay.

> [!question]
> What does the `Serializable` isolation level mean?

> [!answer]-
> A range lock: other users cannot update or insert rows in the range until the transaction ends. It is SQLite's default.

## Sources

- [Tracking vs. no-tracking queries](https://learn.microsoft.com/en-us/ef/core/querying/tracking) (identity resolution, values not overwritten, `AsNoTracking`, `AsNoTrackingWithIdentityResolution`, `UseQueryTrackingBehavior`, `AsTracking`, projections, keyless types)
- [Change tracking](https://learn.microsoft.com/en-us/ef/core/change-tracking/) (entity states table, property-level updates)
- [Change detection and notifications](https://learn.microsoft.com/en-us/ef/core/change-tracking/change-detection) (snapshot tracking, when `DetectChanges` runs)
- [DbContext.SaveChanges](https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.dbcontext.savechanges) (returns "the number of state entries written to the database")
- [Basic SaveChanges](https://learn.microsoft.com/en-us/ef/core/saving/basic) (`Add`, `Remove` on added entities, transactional `SaveChanges`)
- [ExecuteUpdate and ExecuteDelete](https://learn.microsoft.com/en-us/ef/core/saving/execute-insert-update-delete) (no change tracker, no implicit transaction, rows affected, limitations, the rating example)
- [What's new in EF Core 7](https://learn.microsoft.com/en-us/ef/core/what-is-new/ef-core-7.0/whatsnew) (`ExecuteUpdate`/`ExecuteDelete` introduced) and [EF Core 10](https://learn.microsoft.com/en-us/ef/core/what-is-new/ef-core-10.0/whatsnew) (non-expression lambda)
- [Transactions](https://learn.microsoft.com/en-us/ef/core/saving/transactions) (default behavior, `BeginTransaction`, auto-rollback on dispose, savepoints, execution strategies)
- [IsolationLevel enum](https://learn.microsoft.com/en-us/dotnet/api/system.data.isolationlevel) (level descriptions)
- [Microsoft.Data.Sqlite transactions](https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/transactions) (serializable default, promotion)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 10: DbContext lifetime p. 544; exercise questions pp. 563–564. Online extras: [ch10-loading-tracking.md](https://github.com/markjprice/cs14net10/blob/main/docs/ch10-loading-tracking.md) (tracking, identity resolution, three scenarios), [ch10-modifying.md](https://github.com/markjprice/cs14net10/blob/main/docs/ch10-modifying.md) (`Add`, update, `Remove`/`RemoveRange`, `ExecuteUpdate`/`ExecuteDelete`), [ch10-transactions.md](https://github.com/markjprice/cs14net10/blob/main/docs/ch10-transactions.md) (implicit and explicit transactions, isolation levels).
- All snippets run with Microsoft.EntityFrameworkCore.Sqlite 10.0.15 on .NET SDK 10.0.115, Linux. Outputs and SQL copied from the runs.
