# Testcontainers

Integration tests against a real database (or cache, or broker) in a throwaway Docker container, started from test code.

xUnit itself is in [unit testing with xUnit](0008_unit_testing_xunit.md); fixtures and `IAsyncLifetime` in [xUnit fixtures](0009_xunit_fixtures_and_parallelism.md). Which database to test against: [integration testing with databases](0013_integration_testing_databases.md#which-database-to-test-against). Docker basics: [containers and images](../../../../technologies/docker/0000_containers_and_images.md).

## Why

| Approach | Problem |
|---|---|
| In-memory fake (EF Core in-memory provider, SQLite instead of PostgreSQL) | Behaves differently from the real database |
| Shared test database | Tests interfere; needs setup on every machine |
| **Testcontainers** | Needs Docker. Each run gets a fresh, real server |

Testcontainers for .NET is a library that drives Docker from code: it pulls the image, starts the container, waits until it is ready, maps a random free host port, and removes the container afterwards.

## Packages

```bash
dotnet add package Testcontainers.PostgreSql --version 4.17.0
dotnet add package Npgsql --version 10.0.4    # the normal client library
```

**Modules** are per-service packages with a builder, sensible defaults and a readiness check: `Testcontainers.PostgreSql`, `.MsSql`, `.MySql`, `.Redis`, `.RabbitMq`, `.MongoDb`, and more. Each depends on the core `Testcontainers` package, so you do not add that one yourself.

## A test with its own container

```csharp
using Npgsql;
using Testcontainers.PostgreSql;

public class PostgresTests : IAsyncLifetime
{
    private readonly PostgreSqlContainer _postgres = new PostgreSqlBuilder("postgres:16-alpine").Build();

    public Task InitializeAsync() => _postgres.StartAsync();

    public Task DisposeAsync() => _postgres.DisposeAsync().AsTask();

    [Fact]
    public async Task InsertedRowCanBeReadBack()
    {
        Console.WriteLine(_postgres.GetConnectionString());
        // Host=127.0.0.1;Port=32770;Database=postgres;Username=postgres;Password=postgres

        await using NpgsqlConnection connection = new(_postgres.GetConnectionString());
        await connection.OpenAsync();

        await using NpgsqlCommand create = new(
            "CREATE TABLE customers (id text PRIMARY KEY, name text); " +
            "INSERT INTO customers VALUES ('ALFKI', 'Alfreds Futterkiste');", connection);
        await create.ExecuteNonQueryAsync();

        await using NpgsqlCommand select = new("SELECT name FROM customers WHERE id = 'ALFKI'", connection);
        Assert.Equal("Alfreds Futterkiste", await select.ExecuteScalarAsync());
    }
}
```

```text
[testcontainers.org 00:00:03.93] Docker container ee4b828d8b66 created
[testcontainers.org 00:00:04.04] Execute "pg_isready --host localhost --dbname postgres --username postgres" at Docker container ee4b828d8b66
[testcontainers.org 00:00:05.09] Execute "pg_isready --host localhost --dbname postgres --username postgres" at Docker container ee4b828d8b66
[testcontainers.org 00:00:05.13] Docker container ee4b828d8b66 ready
Host=127.0.0.1;Port=32770;Database=postgres;Username=postgres;Password=postgres
[testcontainers.org 00:00:05.25] Delete Docker container ee4b828d8b66
  Passed PostgresTests.InsertedRowCanBeReadBack [162 ms]
```

- Pass the image to the builder (`"postgres:16-alpine"`). Pin a tag so CI and laptops test the same server version.
- `StartAsync` returns only when the module's **wait strategy** passes. For PostgreSQL that is `pg_isready`, run twice above before the container was "ready".
- The host port (`32770`) is random. Never hard-code it. Use `GetConnectionString()`, or `GetMappedPublicPort(5432)`.
- Total time for this one test run, including starting Docker containers: about 6 s.

## Container per test vs per class

xUnit creates a **new instance of the test class for every test**. So `IAsyncLifetime` on the test class means one container per test:

```text
First:  624f39871539
Second: d4c524c24fb1        <- two tests, two containers
```

To share one container across the tests in a class, move it into a **class fixture**:

```csharp
public sealed class PostgresFixture : IAsyncLifetime
{
    public PostgreSqlContainer Container { get; } = new PostgreSqlBuilder("postgres:16-alpine")
        .WithDatabase("northwind")
        .WithUsername("tester")
        .WithPassword("s3cret")
        .Build();

    public async Task InitializeAsync()
    {
        await Container.StartAsync();
        await Container.ExecScriptAsync("CREATE TABLE products (id int PRIMARY KEY, name text);");
    }

    public Task DisposeAsync() => Container.DisposeAsync().AsTask();
}

public class ProductTests(PostgresFixture fixture) : IClassFixture<PostgresFixture>
{
    [Fact]
    public async Task InsertChang()
    {
        Console.WriteLine(fixture.Container.GetConnectionString());
        // Host=127.0.0.1;Port=32777;Database=northwind;Username=tester;Password=s3cret
        Console.WriteLine($"5432 -> {fixture.Container.GetMappedPublicPort(5432)}"); // 5432 -> 32777
        // ... insert (2, 'Chang') ...
    }

    [Fact]
    public async Task InsertChai() { /* insert (1, 'Chai') into the same table */ }
}
```

| Lifetime | Isolation | Speed |
|---|---|---|
| Per test (`IAsyncLifetime` on the test class) | Full: fresh database each test | One container start per test |
| Per class (`IClassFixture<T>`) | Tests in the class share data. Use distinct keys, or clean up | One start per class |

## Builder and container members

| Member | Does |
|---|---|
| `new PostgreSqlBuilder(image)` | Start configuring. Defaults: database, user and password all `postgres` |
| `.WithDatabase(...)`, `.WithUsername(...)`, `.WithPassword(...)` | Override the defaults |
| `.WithLabel(key, value)` | Docker label. Handy for finding test containers |
| `.Build()` | Create the container object. Nothing runs yet |
| `StartAsync()` | Pull if needed, create, start, wait until ready |
| `GetConnectionString()` | Connection string with the mapped host port |
| `GetMappedPublicPort(containerPort)` | Host port for a container port |
| `ExecScriptAsync(sql)` | Run a SQL script inside the container |
| `StopAsync()` | Stop. The container still exists (`Exited`) |
| `DisposeAsync()` | Stop and **delete** the container |

## Cleanup: Ryuk

The first container of a test run is `testcontainers/ryuk:0.14.0`, the **Resource Reaper**. When the test process ends, even after a crash or failed test, Ryuk removes the containers, networks and volumes that run created. A container left `Exited` by `StopAsync` was gone about 15 s after the run.

Ryuk runs privileged by default. Turn it off with `TESTCONTAINERS_RYUK_DISABLED=true`. Then `DisposeAsync` is your only cleanup.

## Questions

> [!question]
> Why use Testcontainers instead of the EF Core in-memory provider for integration tests?

> [!answer]-
> The tests run against the real database server, so SQL, constraints and provider behaviour match production. Each run gets a fresh, isolated instance.

> [!question]
> Why must a test never hard-code `localhost:5432`?

> [!answer]-
> Testcontainers maps the container port to a random free host port (here 32770). Use `GetConnectionString()` or `GetMappedPublicPort(5432)`.

> [!question]
> A test class implements `IAsyncLifetime` and starts a container in `InitializeAsync`. It has two tests. How many containers start, and how do you share one?

> [!answer]-
> Two: xUnit creates a new class instance per test. Put the container in a class implementing `IAsyncLifetime` and use it as an `IClassFixture<T>`.

> [!question]
> `StopAsync` vs `DisposeAsync` on a container?

> [!answer]-
> `StopAsync` stops it but leaves it on the host (`Exited`). `DisposeAsync` stops and deletes it. Ryuk removes anything left over when the test session ends.

> [!question]
> Why does `StartAsync` take a second or two longer than the container start itself?

> [!answer]-
> It waits for the module's readiness check. For PostgreSQL it runs `pg_isready` until the server accepts connections.

## Sources

- [Testcontainers for .NET](https://dotnet.testcontainers.org/) and [PostgreSQL module](https://dotnet.testcontainers.org/modules/postgres/) (`PostgreSqlBuilder(image)`, `GetConnectionString`, `ExecScriptAsync`, `Testcontainers.PostgreSql` package)
- [Resource Reaper](https://dotnet.testcontainers.org/api/resource_reaper/) (removes leftover resources after tests, passed or failed) and [Custom configuration](https://dotnet.testcontainers.org/custom_configuration/) (`TESTCONTAINERS_RYUK_DISABLED`, Ryuk image `testcontainers/ryuk:0.14.0`, privileged default)
- [Testcontainers.PostgreSql 4.17.0 on NuGet](https://www.nuget.org/packages/Testcontainers.PostgreSql/4.17.0) (only dependency: `Testcontainers`)
- [xUnit.net: shared context](https://xunit.net/docs/shared-context) (new test class instance per test; class fixtures)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 15: Testcontainers pp. 588–590.
- Run on .NET SDK 10.0.115, xUnit 2.9.3 (`dotnet new xunit`), Testcontainers.PostgreSql 4.17.0, Npgsql 10.0.4, Docker Engine 29.1.3, Linux x64. Connection strings, ports, logs (trimmed), container IDs, `StopAsync` and Ryuk results are real. The runs also called `.WithLabel("sgdraft", "1")` on each builder.
