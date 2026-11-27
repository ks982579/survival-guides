# EF Core: Loading Related Data

When navigation properties get filled: no loading, eager loading with `Include`, filtered include, explicit loading, and lazy loading.

Snippets use the model and seed data from [Setup and models](0002_ef_core_setup_and_models.md#the-model-used-on-these-pages). SQL is logged with `LogTo`, as on [Querying](0005_ef_core_querying.md#logto-simple-logging).

## Three patterns

| Pattern | How | Round trips |
|---|---|---|
| Eager loading | `Include`, `ThenInclude` in the query | One query |
| Explicit loading | `db.Entry(x).Collection(...).Load()` later | One extra query per `Load` |
| Lazy loading | Proxy loads on first access | One extra query per navigation accessed |

## No loading

Navigations stay empty unless loaded:

```csharp
foreach (Category c in db.Categories)
    Console.WriteLine($"{c.CategoryName}: {c.Products.Count}");
// Beverages: 0
// Condiments: 0
// Seafood: 0
```

Exception: navigation fix-up. If related entities are already tracked by the same context, EF Core links them in, even without `Include`.

## Eager loading: `Include`

```csharp
var withProducts = db.Categories.Include(c => c.Products);
foreach (Category c in withProducts)
    Console.WriteLine($"{c.CategoryName}: {c.Products.Count}");
// Beverages: 3
// Condiments: 2
// Seafood: 1
```

```sql
SELECT "c"."CategoryId", "c"."CategoryName", "c"."Description", "p"."ProductId", ...
FROM "Categories" AS "c"
LEFT JOIN "Products" AS "p" ON "c"."CategoryId" = "p"."CategoryId"
ORDER BY "c"."CategoryId"
```

- `ThenInclude` goes one level deeper: `.Include(b => b.Posts).ThenInclude(p => p.Author)`.
- Including a collection in one query can cause performance issues (a "cartesian explosion" with several collections). See [split queries](https://learn.microsoft.com/en-us/ef/core/querying/single-split-queries).

## Filtered include (EF Core 5+)

Filter or sort the included collection inside `Include`. Allowed: `Where`, `OrderBy`, `OrderByDescending`, `ThenBy`, `ThenByDescending`, `Skip`, `Take`.

```csharp
short minStock = 100;
var filtered = db.Categories.Include(c => c.Products.Where(p => p.Stock >= minStock));
foreach (Category c in filtered)
    Console.WriteLine($"{c.CategoryName}: {string.Join(", ", c.Products.Select(p => p.ProductName))}");
// Beverages: Sasquatch Ale
// Condiments: Grandma's Boysenberry Spread
// Seafood:
```

```sql
.param set @minStock 100

SELECT "c"."CategoryId", "c"."CategoryName", "c"."Description", "p0"."ProductId", ...
FROM "Categories" AS "c"
LEFT JOIN (
    SELECT "p"."ProductId", ...
    FROM "Products" AS "p"
    WHERE "p"."UnitsInStock" >= @minStock
) AS "p0" ON "c"."CategoryId" = "p0"."CategoryId"
ORDER BY "c"."CategoryId"
```

Caution: in a tracking query, entities already tracked are fixed up into the result, even if they fail the filter:

```csharp
db.Products.ToList(); // tracks all products
foreach (Category c in db.Categories.Include(c => c.Products.Where(p => p.Stock >= 100)))
    Console.WriteLine($"{c.CategoryName}: {c.Products.Count}");
// Beverages: 3    (expected 1)
// Condiments: 2   (expected 1)
// Seafood: 1      (expected 0)
```

Fix: use a new context or `AsNoTracking()`.

## Explicit loading

Load a navigation later, on demand. `CollectionEntry<TEntity, TProperty>` is in `Microsoft.EntityFrameworkCore.ChangeTracking`.

```csharp
Category beverages = db.Categories.First();
CollectionEntry<Category, Product> products = db.Entry(beverages).Collection(c => c.Products);
Console.WriteLine(products.IsLoaded);                         // False
Console.WriteLine(products.Query().Count(p => p.Stock > 20)); // 2
products.Load();
Console.WriteLine($"{products.IsLoaded} {beverages.Products.Count}"); // True 3
```

- `Query()` returns an `IQueryable` over the related rows. Count or filter them in SQL without loading them all. It ran `SELECT COUNT(*) ... WHERE "p"."CategoryId" = @p AND "p"."UnitsInStock" > 20`.
- Reference navigations: `db.Entry(product).Reference(p => p.Category).Load()`.

## Lazy loading

Needs the `Microsoft.EntityFrameworkCore.Proxies` package, `UseLazyLoadingProxies()`, and `virtual` navigations on non-sealed classes:

```csharp
#:package Microsoft.EntityFrameworkCore.Proxies@10.0.15

protected override void OnConfiguring(DbContextOptionsBuilder optionsBuilder)
    => optionsBuilder
        .UseLazyLoadingProxies()
        .UseSqlite("Data Source=Lazy.db");

public class Category
{
    public int CategoryId { get; set; }
    public string CategoryName { get; set; } = null!;
    public virtual ICollection<Product> Products { get; set; } = new List<Product>();
}
```

With two categories, one product each:

```csharp
foreach (Category c in db.Categories)
    Console.WriteLine($"{c.CategoryName} has {c.Products.Count} products.");
Console.WriteLine(db.Categories.First().GetType().Name); // CategoryProxy
```

```
      SELECT "c"."CategoryId", "c"."CategoryName"
      FROM "Categories" AS "c"
      SELECT "p"."ProductId", "p"."CategoryId", "p"."ProductName"
      FROM "Products" AS "p"
      WHERE "p"."CategoryId" = @p
Beverages has 1 products.
      SELECT "p"."ProductId", "p"."CategoryId", "p"."ProductName"
      FROM "Products" AS "p"
      WHERE "p"."CategoryId" = @p
Seafood has 1 products.
```

(log trimmed to the SQL)

- One query for the list, then one per category: the N+1 problem.
- EF Core returns proxy subclasses (`CategoryProxy`), which is why the class must be inheritable and the navigation `virtual`.
- A non-`virtual` navigation throws on the first use of the context, when the model is built: `Property 'Category.Products' is not virtual. ... 'UseLazyLoadingProxies' requires only the navigation properties be virtual.`
- EF Core 8+: lazy loading also works on `AsNoTracking()` results. Checked: `db.Products.AsNoTracking().First().Category.CategoryName` loaded `Beverages`.

## Questions

> [!question]
> What is the difference between eager and explicit loading?

> [!answer]-
> Eager loading fetches related data in the same query with `Include`. Explicit loading fetches it later, on demand, with `db.Entry(x).Collection(...).Load()` (or `Reference(...)`), one extra query each time.

> [!question]
> A filtered include returns products that fail the filter. Why?

> [!answer]-
> Those products were already tracked by the context, and navigation fix-up adds tracked entities to the navigation. Use a new context or `AsNoTracking()`.

> [!question]
> What does lazy loading need, and what is its main risk?

> [!answer]-
> The `Microsoft.EntityFrameworkCore.Proxies` package, `UseLazyLoadingProxies()`, and `virtual` navigation properties on inheritable classes. Risk: one extra query per navigation accessed, the N+1 problem.

## Sources

- [Eager loading](https://learn.microsoft.com/en-us/ef/core/querying/related-data/eager) (`Include`, `ThenInclude`, filtered include operators and tracking caution, fix-up)
- [Single vs. split queries](https://learn.microsoft.com/en-us/ef/core/querying/single-split-queries) (cartesian explosion)
- [Explicit loading](https://learn.microsoft.com/en-us/ef/core/querying/related-data/explicit) (`Entry`, `Collection`, `Reference`, `Query`)
- [Lazy loading](https://learn.microsoft.com/en-us/ef/core/querying/related-data/lazy) (proxies package, `virtual`, N+1 warning)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 10: LINQ to Entities and `Include` pp. 543–546; filtered includes pp. 546–548. Online extra [ch10-loading-tracking.md](https://github.com/markjprice/cs14net10/blob/main/docs/ch10-loading-tracking.md) (eager, lazy, explicit loading; lazy loading with no tracking, EF Core 8).
- All snippets run with Microsoft.EntityFrameworkCore.Sqlite 10.0.15 and Proxies 10.0.15 on .NET SDK 10.0.115, Linux. SQL and logs copied from the runs.
