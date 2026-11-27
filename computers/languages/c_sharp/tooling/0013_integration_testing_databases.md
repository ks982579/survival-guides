# Integration Testing with Databases

Pointing a `WebApplicationFactory` app at a test database, which kind of database to test against, and keeping data in a known state. The factory itself is in [integration testing ASP.NET Core](0012_integration_testing_aspnet_core.md). A real database in a Docker container is in [Testcontainers](0014_testcontainers.md).

## Swapping the `DbContext` in `WebApplicationFactory`

The app registers `AddDbContext<NorthwindContext>(o => o.UseSqlServer(...))`. Removing `DbContextOptions<NorthwindContext>` and adding a SQLite context is not enough:

```
500 System.InvalidOperationException: Services for database providers 'Microsoft.EntityFrameworkCore.SqlServer', 'Microsoft.EntityFrameworkCore.Sqlite' have been registered in the service provider. Only a single database provider can be registered in a service provider.
```

`AddDbContext` also registers an `IDbContextOptionsConfiguration<NorthwindContext>` (EF Core 9+), which applies the app's `UseSqlServer` configuration. Remove both:

```csharp
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure; // IDbContextOptionsConfiguration<T>

public class SqliteFactory : WebApplicationFactory<Program>
{
    private readonly SqliteConnection _connection = new("DataSource=:memory:");

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        _connection.Open(); // an in-memory SQLite database lives as long as its connection
        builder.ConfigureTestServices(services =>
        {
            services.RemoveAll<DbContextOptions<NorthwindContext>>();
            services.RemoveAll(typeof(IDbContextOptionsConfiguration<NorthwindContext>));
            services.AddDbContext<NorthwindContext>(o => o.UseSqlite(_connection));
        });
    }

    protected override void Dispose(bool disposing)
    {
        base.Dispose(disposing);
        _connection.Dispose();
    }
}
```

The test seeds through `factory.Services`. A `DbContext` is scoped, so create a scope (see [DI scopes](../packages/0009_dependency_injection.md#lifetimes)):

```csharp
using (IServiceScope scope = factory.Services.CreateScope())
{
    NorthwindContext db = scope.ServiceProvider.GetRequiredService<NorthwindContext>();
    db.Database.EnsureCreated();
    db.Categories.Add(new Category { Name = "Beverages" });
    db.SaveChanges();
}
Category[]? categories = await factory.CreateClient().GetFromJsonAsync<Category[]>("/categories");
Assert.Equal("Beverages", Assert.Single(categories!).Name); // passes
```

## Which database to test against

| Option | EF Core docs say |
|---|---|
| Your production database system (e.g. SQL Server in a container) | Recommended. See [Testcontainers](0014_testcontainers.md) |
| Repository layer, mocked | The recommended test double, but costly to build and maintain |
| SQLite in-memory | If a fake is needed. Behaves differently: case-sensitive strings, missing SQL Server functions |
| EF Core in-memory provider | "Highly discouraged". No transactions, no raw SQL |

[EF Core setup](../packages/0002_ef_core_setup_and_models.md#packages) already notes the in-memory provider is not for tests. The book's own advice agrees ("Avoid in-memory database replacements", p. 469), but its example test on p. 463 uses `UseInMemoryDatabase`. Its own comment shows the danger: related `OrderItems` load with the in-memory provider and are `null` against a SQL database.

## Data lifecycle

Tests must set up the data they need, not rely on what is already in the database.

| Reset strategy | Book's verdict |
|---|---|
| Restore a backup before each test | Slow for a big database |
| Transaction per test, rolled back at the end | Production code then runs differently |
| Clean-up script **after** each test | Fast. A failed test can skip it and break the next test |
| Clean-up script **before** each test | Fast, and safe after a failed test. The book's choice |

- Give each developer their own database instance.
- Keep the schema in source control as migrations: see [EF Core migrations](../packages/0008_ef_core_migrations_and_scaffolding.md).
- Put entity factories in one static helper class (the book calls it `ObjectMother`), with default parameter values a test can override.
- Tests that share one database must not run in parallel: put them in one [collection](0009_xunit_fixtures_and_parallelism.md#parallelism).

## Questions

> [!question]
> You remove `DbContextOptions<T>` and add a SQLite `DbContext`. The request fails with "Services for database providers ... SqlServer, ... Sqlite have been registered". Why?

> [!answer]-
> `AddDbContext` also registered an `IDbContextOptionsConfiguration<T>` that applies the app's `UseSqlServer` configuration. Remove that too.

> [!question]
> Why must the test keep the `SqliteConnection` open?

> [!answer]-
> An in-memory SQLite database lives only as long as its connection. If EF Core opened and closed its own connection, the database would vanish between calls.

> [!question]
> What do the EF Core docs recommend testing against, and what do they say about the in-memory provider?

> [!answer]-
> Your production database system (Testcontainers helps). If a test double is needed, a mocked repository layer; SQLite in-memory as a fallback. The in-memory provider is "highly discouraged".

> [!question]
> Why does the book prefer a clean-up script before each test to one after?

> [!answer]-
> If a test fails, an after-test script may not run and the next test starts with dirty data. A before-test script always runs.

## Sources

- [EF Core: choosing a testing strategy](https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy) (test against the real database, Testcontainers, SQLite differences, in-memory "highly discouraged", repository pattern)
- [Integration tests in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/test/integration-tests?view=aspnetcore-10.0) (replace the context in `ConfigureServices`, SQLite `:memory:` with the connection kept open)
- [`IDbContextOptionsConfiguration<TContext>`](https://learn.microsoft.com/en-us/dotnet/api/microsoft.entityframeworkcore.infrastructure.idbcontextoptionsconfiguration-1?view=efcore-10.0) (EF Core 9+, "Configures the options to be used by a DbContext")
- Price (2025), *Tools and Skills for .NET 10*, ch. 12: example test with `UseInMemoryDatabase` pp. 463–465; sharing fixtures p. 465; data stores, developer databases and migrations pp. 466–468; data lifecycle, "Avoid in-memory database replacements" and `ObjectMother` pp. 468–470.
- Run with `Microsoft.AspNetCore.Mvc.Testing`, `Microsoft.EntityFrameworkCore.SqlServer` and `Microsoft.EntityFrameworkCore.Sqlite` 10.0.15, xUnit 2.9.3, .NET SDK 10.0.115, Linux x64. The provider-conflict error is real output (a `500` response; the SQL Server is never contacted).
