# EF Core: Setup and Models

Entity Framework Core (EF Core) setup: packages, `DbContext`, `DbSet<T>`, connection strings, seeding, and `EnsureCreated`. The model below is used on every EF Core page.

EF Core is an object-relational mapper (ORM). An entity class maps to a table. An instance of the class maps to a row.

## Packages

EF Core ships as NuGet packages. See [Using NuGet](0000_using_nuget.md).

| Database | Package | Configure with |
|---|---|---|
| SQL Server, Azure SQL | `Microsoft.EntityFrameworkCore.SqlServer` | `UseSqlServer(connectionString)` |
| SQLite | `Microsoft.EntityFrameworkCore.Sqlite` | `UseSqlite(connectionString)` |
| PostgreSQL | `Npgsql.EntityFrameworkCore.PostgreSQL` (not Microsoft) | `UseNpgsql(connectionString)` |
| Azure Cosmos DB | `Microsoft.EntityFrameworkCore.Cosmos` | `UseCosmos(connectionString, databaseName)` |
| In-memory | `Microsoft.EntityFrameworkCore.InMemory` | `UseInMemoryDatabase(databaseName)` |

- `Use*` methods are extension methods from the provider package. "Method not found" means the package or `using Microsoft.EntityFrameworkCore;` is missing.
- One `DbContext` instance uses exactly one provider.
- The in-memory provider is not for production. For tests, EF Core's docs call it "highly discouraged": see [integration testing with databases](../tooling/0013_integration_testing_databases.md#which-database-to-test-against).
- EF Core 10 is LTS, supported until 2028-11-10. It needs .NET 10. Use the latest 10.0.x patch. These pages use `10.0.15`.
- EF Core 11 needs .NET 11. On `net10.0`, restore fails: `error NU1202: Package Microsoft.EntityFrameworkCore.Sqlite 11.0.0 is not compatible with net10.0 (.NETCoreApp,Version=v10.0). Package Microsoft.EntityFrameworkCore.Sqlite 11.0.0 supports: net11.0 (.NETCoreApp,Version=v11.0)`

| Other package | For |
|---|---|
| `Microsoft.EntityFrameworkCore.Design` | `dotnet ef` tools: migrations, scaffolding. See [Migrations and scaffolding](0008_ef_core_migrations_and_scaffolding.md). |
| `Microsoft.EntityFrameworkCore.Proxies` | Lazy loading with `UseLazyLoadingProxies()`. See [Loading related data](0006_ef_core_loading_related_data.md#lazy-loading). |

## File-based apps need `PublishAot=false`

Without it, the first database call throws:

```
System.InvalidOperationException: Model building is not supported when publishing with NativeAOT. Use a compiled model.
```

File-based apps default to native AOT settings ([general info](../0000_general_info.md#running-the-examples)). EF Core native AOT support is experimental and "not yet suited for production use". Add `#:property PublishAot=false`.

## The model used on these pages

All EF Core pages use this model and seed data. It builds a tiny SQLite database in code.

```csharp
#:package Microsoft.EntityFrameworkCore.Sqlite@10.0.15
#:property PublishAot=false
using System.ComponentModel.DataAnnotations;
using System.ComponentModel.DataAnnotations.Schema;
using Microsoft.EntityFrameworkCore;

using (NorthwindDb db = new())
{
    db.Database.EnsureDeleted();
    Console.WriteLine(db.Database.EnsureCreated()); // True
    Console.WriteLine(db.Products.Count());         // 6
}

public class NorthwindDb : DbContext
{
    public DbSet<Category> Categories { get; set; }
    public DbSet<Product> Products { get; set; }

    protected override void OnConfiguring(DbContextOptionsBuilder optionsBuilder)
        => optionsBuilder.UseSqlite("Data Source=Northwind.db");

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Category>()
            .Property(c => c.CategoryName)
            .HasMaxLength(15);

        modelBuilder.Entity<Category>().HasData(
            new Category { CategoryId = 1, CategoryName = "Beverages" },
            new Category { CategoryId = 2, CategoryName = "Condiments" },
            new Category { CategoryId = 3, CategoryName = "Seafood" });

        modelBuilder.Entity<Product>().HasData(
            new Product { ProductId = 1, CategoryId = 1, ProductName = "Chai", Cost = 18m, Stock = 39 },
            new Product { ProductId = 2, CategoryId = 1, ProductName = "Chang", Cost = 19m, Stock = 17 },
            new Product { ProductId = 3, CategoryId = 1, ProductName = "Sasquatch Ale", Cost = 14m, Stock = 111 },
            new Product { ProductId = 4, CategoryId = 2, ProductName = "Chef Anton's Gumbo Mix", Cost = 21.35m, Stock = 0, Discontinued = true },
            new Product { ProductId = 5, CategoryId = 2, ProductName = "Grandma's Boysenberry Spread", Cost = 25m, Stock = 120 },
            new Product { ProductId = 6, CategoryId = 3, ProductName = "Ikura", Cost = 31m, Stock = 31 });
    }
}

public class Category
{
    public int CategoryId { get; set; }
    public string CategoryName { get; set; } = null!;
    public string? Description { get; set; }
    public ICollection<Product> Products { get; set; } = new List<Product>();
}

public class Product
{
    public int ProductId { get; set; }
    [StringLength(40)]
    public string ProductName { get; set; } = null!;
    [Column("UnitPrice")]
    public decimal? Cost { get; set; }
    [Column("UnitsInStock")]
    public short? Stock { get; set; }
    public bool Discontinued { get; set; }
    public int CategoryId { get; set; }
    public Category Category { get; set; } = null!;
}
```

`db.Database.GenerateCreateScript()` shows the SQL that `EnsureCreated` runs (seed `INSERT`s cut):

```sql
CREATE TABLE "Categories" (
    "CategoryId" INTEGER NOT NULL CONSTRAINT "PK_Categories" PRIMARY KEY AUTOINCREMENT,
    "CategoryName" TEXT NOT NULL,
    "Description" TEXT NULL
);

CREATE TABLE "Products" (
    "ProductId" INTEGER NOT NULL CONSTRAINT "PK_Products" PRIMARY KEY AUTOINCREMENT,
    "ProductName" TEXT NOT NULL,
    "UnitPrice" TEXT NULL,
    "UnitsInStock" INTEGER NULL,
    "Discontinued" INTEGER NOT NULL,
    "CategoryId" INTEGER NOT NULL,
    CONSTRAINT "FK_Products_Categories_CategoryId" FOREIGN KEY ("CategoryId") REFERENCES "Categories" ("CategoryId") ON DELETE CASCADE
);

CREATE INDEX "IX_Products_CategoryId" ON "Products" ("CategoryId");
```

Why the model maps this way: [Model building](0003_ef_core_model_building.md) (attributes, Fluent API) and [Relationships](0004_ef_core_relationships.md) (`CategoryId`, cascade delete).

## `DbContext` and `DbSet<T>`

| Type | Represents |
|---|---|
| `DbContext` (database context) | A session with the database. Builds SQL, runs it, tracks changes. |
| `DbSet<TEntity>` | A table. Query it with LINQ. `TEntity` must be a class. |
| `DbContextOptionsBuilder` | Configures the context: provider, connection string, logging. |
| `ModelBuilder` | The Fluent API, used in `OnModelCreating`. |

- A context is for one unit of work: create, query, change, `SaveChanges`, dispose. Keep it short-lived. Use `using`.
- `DbContext` is not thread-safe. Do not run two operations on one instance in parallel. Always `await` async calls before the next one.
- `DbSet` properties are set by the `DbContext` base constructor. They are never `null`, so `db.Products?` null checks are not needed. EF Core 7+ suppresses the nullable warning on `{ get; set; }`. Older versions: use `=> Set<Product>()`.

## Configuring the connection

Two ways. Both end in a `DbContextOptionsBuilder`.

`OnConfiguring`, used above. Simple, good for console apps.

Constructor options, used by ASP.NET Core (`AddDbContext`) and tests:

```csharp
DbContextOptions<ShopDb> options = new DbContextOptionsBuilder<ShopDb>()
    .UseSqlite("Data Source=Northwind.db")
    .Options;

using ShopDb db = new(options);
Console.WriteLine(db.Database.ProviderName);          // Microsoft.EntityFrameworkCore.Sqlite
Console.WriteLine(db.Database.GetConnectionString()); // Data Source=Northwind.db

public class ShopDb(DbContextOptions<ShopDb> options) : DbContext(options)
{
    public DbSet<Thing> Things { get; set; }
}
public class Thing { public int Id { get; set; } }
```

In ASP.NET Core (fragment, not run here; a run SQLite version is in [Blazor static SSR](../asp_net_core/0007_blazor_static_ssr.md#ef-core-in-a-page)):

```csharp
builder.Services.AddDbContext<ShopDb>(options =>
    options.UseSqlServer(builder.Configuration.GetConnectionString("DefaultConnection")));
```

- `AddDbContext` registers the context as scoped: one instance per HTTP request.
- Take `DbContextOptions<TContext>`, not the non-generic `DbContextOptions`. The generic one resolves the right options when several contexts are registered.
- `OnConfiguring` still runs when options come from the constructor.
- SQLite connection string: `Data Source=<path>`. A relative path is relative to the current directory.
- Keep secrets (passwords) out of source code. Read them from configuration or a secret store.

## Seeding data

| Method | Use for |
|---|---|
| `UseSeeding` / `UseAsyncSeeding` in `OnConfiguring` (EF Core 9+) | General seeding. Microsoft's recommended way. |
| `HasData` in `OnModelCreating` | Fixed data that only changes with migrations. Microsoft calls it "model managed data". |

`HasData` rules:

- Primary key values are required, even for generated keys.
- Related rows need foreign key values (`CategoryId = 1`), not navigation objects.
- Applied by `EnsureCreated` on a new database, or by a migration that contains it. After changing `HasData`, add a new migration.

## `EnsureCreated` and `EnsureDeleted`

| Method | Does | Returns |
|---|---|---|
| `Database.EnsureCreated()` | Creates the database and schema if no tables exist | `true` if it created them |
| `Database.EnsureDeleted()` | Drops the database if it exists | `true` if it dropped it |
| `Database.GenerateCreateScript()` | Returns the `CREATE` SQL, runs nothing | `string` |

- For prototypes, tests, and caches. Not with migrations: see [Migrations and scaffolding](0008_ef_core_migrations_and_scaffolding.md#command-cheatsheet).
- If any table exists, `EnsureCreated` does nothing. It never updates an existing schema.

## Questions

> [!question]
> A file-based EF Core app throws "Model building is not supported when publishing with NativeAOT". Fix?

> [!answer]-
> Add `#:property PublishAot=false`. File-based apps default to native AOT settings, and EF Core native AOT support is experimental.

> [!question]
> What type represents a table in a `DbContext`? Can its property be `null`?

> [!answer]-
> A `DbSet<TEntity>` property. No: the `DbContext` base constructor sets it.

> [!question]
> The database already has some tables. What does `EnsureCreated` do?

> [!answer]-
> Nothing. It never updates an existing schema.

## Sources

- [EF Core releases and planning](https://learn.microsoft.com/en-us/ef/core/what-is-new/) (EF Core 10 targets .NET 10, supported until 2028-11-10; use the latest patch). EF Core 11 target checked on NuGet (`net11.0` only) and by a failed restore.
- [DbContext lifetime, configuration, and initialization](https://learn.microsoft.com/en-us/ef/core/dbcontext-configuration/) (unit of work, not thread-safe, `AddDbContext` scoped, provider table, `DbContextOptions<TContext>`, in-memory warning)
- [EF Core: choosing a testing strategy](https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy) (in-memory provider "highly discouraged" for tests)
- [Working with nullable reference types](https://learn.microsoft.com/en-us/ef/core/miscellaneous/nullable-reference-types) (`DbSet` initialized by base constructor, warning suppressed in EF Core 7+)
- [Data seeding](https://learn.microsoft.com/en-us/ef/core/modeling/data-seeding) (`UseSeeding` recommended, `HasData` limitations)
- [Create and drop APIs](https://learn.microsoft.com/en-us/ef/core/managing-schemas/ensure-created) (`EnsureCreated`, `GenerateCreateScript`)
- [NativeAOT support and precompiled queries](https://learn.microsoft.com/en-us/ef/core/performance/nativeaot-and-precompiled-queries) (experimental)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 10: EF Core vs EF6 pp. 514–515; providers p. 523; connection string and `DbContext` pp. 524–526; Fluent API and `HasData` pp. 529–530; `DbSet` and `OnModelCreating` pp. 534–535. Online extra [ch10-code-first.md](https://github.com/markjprice/cs14net10/blob/main/docs/ch10-code-first.md) (`EnsureCreated`, `EnsureDeleted`, `GenerateCreateScript`).
- All snippets run with Microsoft.EntityFrameworkCore.Sqlite 10.0.15 on .NET SDK 10.0.115, Linux. Outputs copied from the runs.
