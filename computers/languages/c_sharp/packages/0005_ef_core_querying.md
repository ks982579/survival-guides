# EF Core: Querying

LINQ to Entities, seeing the SQL (`ToQueryString`, `LogTo`), single-row methods, global query filters, and raw SQL. Filling navigation properties is on [Loading related data](0006_ef_core_loading_related_data.md).

Snippets use the model and seed data from [Setup and models](0002_ef_core_setup_and_models.md). LINQ operators themselves are on the [LINQ](../standard_library/0002_linq.md) and [LINQ sets, grouping, joining](../standard_library/0003_linq_sets_grouping_joining.md) pages.

## LINQ to Entities

LINQ to Entities is the LINQ provider that turns a LINQ query into SQL.

- `DbSet<T>` implements `IQueryable<T>`. `Where`, `OrderBy`, `Select` on it call `Queryable` methods, not `Enumerable` ones.
- Lambdas become [expression trees](../standard_library/0016_expression_trees.md). EF Core reads the tree and writes SQL.
- Deferred execution: building the query sends nothing. Enumerating it (`foreach`, `ToList`, `ToArray`) or calling a single-value method (`First`, `Count`, `Any`, `Max`) runs it.

```csharp
using (NorthwindDb db = new())
{
    IQueryable<Product> query = db.Products
        .Where(p => p.Stock < 50)
        .OrderBy(p => p.ProductName);      // nothing sent yet
    Console.WriteLine(query.ToQueryString());
    List<Product> lowStock = query.ToList(); // runs now
    Console.WriteLine(lowStock.Count);       // 4
}
```

```sql
SELECT "p"."ProductId", "p"."CategoryId", "p"."UnitPrice", "p"."Discontinued", "p"."ProductName", "p"."UnitsInStock"
FROM "Products" AS "p"
WHERE "p"."UnitsInStock" < 50
ORDER BY "p"."ProductName"
```

- Column names come from the mapping: `Stock` became `"UnitsInStock"`.
- `Microsoft.EntityFrameworkCore` holds the EF-specific operators (`Include`, `AsNoTracking`, `ToQueryString`, `ToListAsync`, ...). Add the `using`.
- Server apps: use the async versions (`ToListAsync`, `FirstAsync`, `SaveChangesAsync`) to avoid blocking threads.

### Projection

`Select` into an anonymous type fetches only the named columns:

```csharp
var names = db.Products
    .Where(p => p.Stock < 50)
    .Select(p => new { p.ProductId, p.ProductName });
Console.WriteLine(names.ToQueryString());
Console.WriteLine(names.First()); // { ProductId = 1, ProductName = Chai }
```

```sql
SELECT "p"."ProductId", "p"."ProductName"
FROM "Products" AS "p"
WHERE "p"."UnitsInStock" < 50
```

## See the SQL

### `ToQueryString()`

Returns the SQL for an `IQueryable`. Does not run it. Captured variables become parameters:

```csharp
short minStock = 100;
Console.WriteLine(db.Products.Where(p => p.Stock >= minStock).ToQueryString());
```

```sql
.param set @minStock 100

SELECT "p"."ProductId", "p"."CategoryId", "p"."UnitPrice", "p"."Discontinued", "p"."ProductName", "p"."UnitsInStock"
FROM "Products" AS "p"
WHERE "p"."UnitsInStock" >= @minStock
```

EF Core 10 names parameters after the variable: `@minStock`. Older versions wrote `@__minStock_0`.

Only works on `IQueryable`. A single-value method has already run:

```csharp
db.Products.Count().ToQueryString();
// error CS1929: 'int' does not contain a definition for 'ToQueryString' and the best extension method overload
// 'EntityFrameworkQueryableExtensions.ToQueryString(IQueryable)' requires a receiver of type 'System.Linq.IQueryable'
```

### `LogTo` (simple logging)

Logs every command EF Core sends. Configure it in `OnConfiguring`:

```csharp
optionsBuilder
    .UseSqlite("Data Source=Northwind.db")
    .LogTo(Console.WriteLine, [RelationalEventId.CommandExecuting]);
```

- `LogTo` takes an `Action<string>`. `Console.WriteLine` is a method group that fits.
- The second argument filters by event ID. `RelationalEventId.CommandExecuting` (ID 20100) is the SQL about to run. Needs `using Microsoft.EntityFrameworkCore.Diagnostics;`.
- Other filters: a minimum `LogLevel` (`LogTo(Console.WriteLine, LogLevel.Information)`) or categories (`[DbLoggerCategory.Database.Command.Name]`). Default: everything at `Debug` and above.
- Parameter values are hidden as `'?'` by default.

| Option | Effect |
|---|---|
| `EnableSensitiveDataLogging()` | Shows parameter values (`@id='1'`) in logs and exceptions. Development only. Logs a warning (event 10400) when on. |
| `EnableDetailedErrors()` | Wraps value reads in try-catch for clearer errors, e.g. a `NULL` where the model forbids it. Costs performance. |

### `TagWith` (query tags)

Adds a SQL comment, to find the query in logs:

```csharp
Console.WriteLine(db.Products.TagWith("Low stock report").Where(p => p.Stock < 20).ToQueryString());
```

```sql
-- Low stock report

SELECT "p"."ProductId", ...
FROM "Products" AS "p"
WHERE "p"."UnitsInStock" < 20
```

## One row: `First` vs `Single`

With `LogTo` on:

```csharp
int id = 1;
Product first = db.Products.First(p => p.ProductId == id);
Product single = db.Products.Single(p => p.ProductId == id);
```

```
dbug: 11/27/2026 11:26:03.712 RelationalEventId.CommandExecuting[20100] (Microsoft.EntityFrameworkCore.Database.Command)
      Executing DbCommand [Parameters=[@id='?' (DbType = Int32)], CommandType='Text', CommandTimeout='30']
      SELECT "p"."ProductId", "p"."CategoryId", "p"."UnitPrice", "p"."Discontinued", "p"."ProductName", "p"."UnitsInStock"
      FROM "Products" AS "p"
      WHERE "p"."ProductId" = @id
      LIMIT 1
dbug: 11/27/2026 11:26:03.723 RelationalEventId.CommandExecuting[20100] (Microsoft.EntityFrameworkCore.Database.Command)
      Executing DbCommand [Parameters=[@id='?' (DbType = Int32)], CommandType='Text', CommandTimeout='30']
      ...
      WHERE "p"."ProductId" = @id
      LIMIT 2
```

| Method | SQL | Why |
|---|---|---|
| `First` | `LIMIT 1` | Takes the first match |
| `Single` | `LIMIT 2` | Must fetch a second row to know whether to throw |

Use `First` (or `FirstOrDefault`) when uniqueness is already guaranteed, e.g. by primary key. Exception rules are on the [LINQ](../standard_library/0002_linq.md) page.

## SQL functions: `EF.Functions`

| Call | SQL |
|---|---|
| `EF.Functions.Like(p.ProductName, "%che%")` | `WHERE "p"."ProductName" LIKE '%che%'` |
| `OrderBy(p => EF.Functions.Random()).Take(2)` | `ORDER BY abs(random() / 9.2233720368547799E+18) LIMIT @p` |

`EF.Functions.Random()` (EF Core 6+) maps to a database function returning a number between 0 and 1.

## Global query filters

A global query filter is a `Where` that EF Core adds to every query for an entity type. Typical uses: soft delete, multi-tenancy.

```csharp
modelBuilder.Entity<Product>().HasQueryFilter(p => !p.Discontinued);
```

Calling `HasQueryFilter` again without a name **replaces** the first filter. Checked: two unnamed calls left only the second filter in the SQL.

Named query filters (EF Core 10+) allow several filters, each disabled separately:

```csharp
modelBuilder.Entity<Product>()
    .HasQueryFilter("NotDiscontinued", p => !p.Discontinued)
    .HasQueryFilter("InStock", p => p.Stock > 0);
```

```csharp
Console.WriteLine(db.Products.Count());                      // 5
Console.WriteLine(db.Products.IgnoreQueryFilters().Count()); // 6
```

| Query | `WHERE` clause in the SQL |
|---|---|
| `db.Products` | `WHERE NOT ("p"."Discontinued") AND "p"."UnitsInStock" > 0` |
| `db.Products.IgnoreQueryFilters(["InStock"])` | `WHERE NOT ("p"."Discontinued")` |

- `IgnoreQueryFilters()` with no names disables all filters.
- Filters also wrap `FromSql` results (see below).
- Before EF Core 10: one filter per entity type. Combine with `&&`. You cannot disable part of it.
- Filters can only be defined on the root type of an inheritance hierarchy.
- Caution: a required navigation to a filtered entity can use an `INNER JOIN`. Parent rows whose related row is filtered out disappear too.

## Raw SQL

| Method | Returns | Use for |
|---|---|---|
| `db.Products.FromSql($"...")` | `IQueryable<Product>` | SQL that returns entities. Only on a `DbSet`. |
| `db.Database.SqlQuery<T>($"...")` | `IQueryable<T>` | Scalars or unmapped types (unmapped types: EF Core 8+) |
| `db.Database.ExecuteSql($"...")` | `int` rows affected | `UPDATE`, `DELETE`, stored procedures with no results |
| `FromSqlRaw`, `SqlQueryRaw`, `ExecuteSqlRaw` | same | Dynamic SQL you build yourself |

```csharp
int productId = 1;
Product? p = db.Products
    .FromSql($"SELECT * FROM Products WHERE ProductId = {productId}")
    .FirstOrDefault();
Console.WriteLine(p?.ProductName); // Chai

List<string> names = db.Database
    .SqlQuery<string>($"SELECT ProductName AS Value FROM Products")
    .Where(n => n.StartsWith("C"))
    .ToList();
Console.WriteLine(string.Join(", ", names)); // Chai, Chang, Chef Anton's Gumbo Mix

int rows = db.Database.ExecuteSql($"UPDATE Products SET UnitsInStock = 0 WHERE ProductId = {productId}");
Console.WriteLine(rows); // 1
```

Logged SQL. Note the subqueries and the `@p0` parameter:

```sql
SELECT "p"."ProductId", "p"."CategoryId", "p"."UnitPrice", "p"."Discontinued", "p"."ProductName", "p"."UnitsInStock"
FROM (
    SELECT * FROM Products WHERE ProductId = @p0
) AS "p"
LIMIT 1

SELECT "s"."Value"
FROM (
    SELECT ProductName AS Value FROM Products
) AS "s"
WHERE "s"."Value" LIKE 'C%'
```

- `FromSql`, `SqlQuery`, `ExecuteSql` take a `FormattableString`. `{productId}` is sent as a database parameter, not pasted into the SQL. Safe from SQL injection.
- The `...Raw` versions take a plain string. You must sanitize anything you paste in. EF Core 10 has an analyzer that warns on string concatenation inside them.
- LINQ after `FromSql` is composed around your SQL as a subquery. So the SQL must be composable: no trailing `;`.
- `FromSql` must return every column of the entity, with the mapped column names.
- `SqlQuery<scalar>` composed with LINQ: name the output column `Value`.
- Global query filters apply to `FromSql` too: EF Core adds the `WHERE` around the subquery.

## Questions

> [!question]
> When does a LINQ to Entities query hit the database?

> [!answer]-
> When it is enumerated (`foreach`, `ToList`, `ToArray`) or when a single-value method runs (`First`, `Count`, `Any`, `Max`). Building the query sends nothing.

> [!question]
> How do you see the SQL for a query without running it? And to see every SQL statement actually sent?

> [!answer]-
> `query.ToQueryString()` for one `IQueryable`, without running it. `optionsBuilder.LogTo(Console.WriteLine)` logs every command sent, optionally filtered to `RelationalEventId.CommandExecuting`.

> [!question]
> Why does `Single` send `LIMIT 2` while `First` sends `LIMIT 1`?

> [!answer]-
> `Single` must throw if more than one row matches, so it fetches a second row to check. `First` only needs one.

> [!question]
> You call `HasQueryFilter` twice on `Product` without names. How many filters apply?

> [!answer]-
> One: the second call replaces the first. Use named filters (EF Core 10+) or combine with `&&`.

> [!question]
> Is `FromSql($"... WHERE ProductId = {id}")` open to SQL injection?

> [!answer]-
> No. It takes a `FormattableString`, and `{id}` is sent as a database parameter. `FromSqlRaw` with pasted strings is the risky one.

## Sources

- [Introduction to LINQ queries](https://learn.microsoft.com/en-us/dotnet/csharp/linq/get-started/introduction-to-linq-queries) (deferred vs immediate execution). `DbSet<Product>` implementing `IQueryable<Product>` checked by reflection.
- [DbFunctionsExtensions.Random](https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.dbfunctionsextensions.random) (0 to 1 exclusive, EF Core 6+)
- [Simple logging](https://learn.microsoft.com/en-us/ef/core/logging-events-diagnostics/simple-logging) (`LogTo`, event ID and category filters, default `Debug` level, `EnableSensitiveDataLogging`, `EnableDetailedErrors`)
- [What's new in EF Core 10](https://learn.microsoft.com/en-us/ef/core/what-is-new/ef-core-10.0/whatsnew) (simplified parameter names, named query filters, raw SQL concatenation analyzer)
- [Global query filters](https://learn.microsoft.com/en-us/ef/core/querying/filters) (overwrite rule, named filters, `IgnoreQueryFilters`, required navigation caution, limitations)
- [SQL queries](https://learn.microsoft.com/en-us/ef/core/querying/sql-queries) (`FromSql` only on `DbSet`, parameterization, composition, `SqlQuery` and `Value` column, unmapped types EF Core 8, `ExecuteSql`, limitations)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 10: LINQ to Entities pp. 543–546; filtering and sorting pp. 548–550; `ToQueryString` pp. 550–551; logging pp. 551–554; query tags p. 554; `First` vs `Single` pp. 554–557; `Like` pp. 557–558; `EF.Functions.Random` p. 558; global filters pp. 559; `FromSql` pp. 560–562. Ch. 11: `IQueryable` and expression trees pp. 592–593; projection pp. 594–596.
- All snippets run with Microsoft.EntityFrameworkCore.Sqlite 10.0.15 on .NET SDK 10.0.115, Linux. SQL and logs copied from the runs; timestamps are from the run.
