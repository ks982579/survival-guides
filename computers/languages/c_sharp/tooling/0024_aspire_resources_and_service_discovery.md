# Aspire Resources and Service Discovery

Adding containers such as PostgreSQL and Redis to an Aspire AppHost, connecting them to services, what `WithReference` passes, service discovery, and passwords and data volumes. Basics first: [Aspire basics](0023_aspire_basics.md). Aspire 17.0.0.

## Resource types

| Type | Add with | Example |
|---|---|---|
| .NET project | `AddDotnetProject(name, path)` | A Web API |
| Container | `AddContainer(name, image, tag)`, or an integration method | `AddRedis("cache")`, `AddPostgres("postgres")` |
| Executable | `AddExecutable(name, command, workingDirectory, args)` | A Node or Python process |
| Parameter | `AddParameter(name, secret: false)` | A password or setting, read from `Parameters:<name>` in AppHost configuration |
| Connection string | `AddConnectionString(name)` | An existing server you don't run in Aspire |

## Methods on a resource

| Method | Does |
|---|---|
| `WithReference(resource)` | Give this resource the other one's connection string or URLs, as environment variables. Optional `connectionName` |
| `WaitFor(resource)` | Start this resource only when the other is running and healthy |
| `WithHttpHealthCheck("/health")` | Use this HTTP endpoint as the resource's health check (what `WaitFor` waits on) |
| `WithExternalHttpEndpoints()` | Mark the HTTP endpoints as public when deployed |
| `WithHttpEndpoint(port, targetPort, name)` | Add or configure an endpoint |
| `WithEnvironment(name, value)` | Set an environment variable |
| `WithImageTag(tag)` | Pick the container image tag |
| `WithVolume(name, target)`, `WithBindMount(source, target)` | Docker volume or bind mount. See [volumes](../../../../technologies/docker/0002_volumes_and_networks.md) |
| `WithLifetime(ContainerLifetime.Persistent)` | Keep the container running after the AppHost stops |

## Hosting vs client integrations

Each technology has two packages:

| Integration | Package | Goes in | Does |
|---|---|---|---|
| **Hosting** | `Aspire.Hosting.PostgreSQL`, `Aspire.Hosting.Redis` | AppHost | Runs the container, makes the connection string |
| **Client** | `Aspire.Npgsql`, `Aspire.Npgsql.EntityFrameworkCore.PostgreSQL`, `Aspire.StackExchange.Redis.OutputCaching` | The service | Registers the usual client in DI, reads the connection string, adds health checks, logging, metrics and tracing |

The client still is the normal library (Npgsql, StackExchange.Redis, EF Core). The integration only configures it.

```bash
aspire add postgresql                        # from the solution folder
# The package Aspire.Hosting.PostgreSQL::17.0.0 was added successfully.
```

`aspire add postgres` failed: in non-interactive mode the name must match exactly.

## Example: PostgreSQL for a Web API

AppHost (`AppHost.cs`):

```csharp
var builder = DistributedApplication.CreateBuilder(args);

var postgres = builder.AddPostgres("postgres", port: 5662)
    .WithImageTag("16-alpine")
    .WithDataVolume("sgdraft-aspire-pgdata");

var cms = postgres.AddDatabase("cms");

builder.AddDotnetProject("northwind-webapi", "../Northwind.WebApi/Northwind.WebApi.csproj")
    .WithReference(cms)
    .WaitFor(cms);

builder.Build().Run();
```

Web API (`Program.cs`), with `Aspire.Npgsql` 17.0.0 and a reference to ServiceDefaults:

```csharp
using Npgsql;

var builder = WebApplication.CreateBuilder(args);

builder.AddServiceDefaults();
builder.AddNpgsqlDataSource("cms"); // Aspire client integration: reads ConnectionStrings:cms

var app = builder.Build();

app.MapGet("/db", async (NpgsqlDataSource db) =>
{
    await using NpgsqlCommand cmd = db.CreateCommand("SELECT current_database() || ' / ' || current_user");
    return (string?)await cmd.ExecuteScalarAsync();
});

app.MapDefaultEndpoints();

app.Run();
```

```bash
curl http://localhost:5663/db   # cms / postgres
```

- The name passed to the client (`"cms"`) must match the **database resource** name in the AppHost, not the server name (`"postgres"`).
- `AddDatabase(name, databaseName = null)`: the database name defaults to the resource name. `AddDatabase("cms")` made a database called `cms`.
- For EF Core use `builder.AddNpgsqlDbContext<MyContext>("cms")` from `Aspire.Npgsql.EntityFrameworkCore.PostgreSQL`. On 27 November 2026 that package was 13.6.5 stable, 17.0.0 only as a preview (not run here).
- `WithPgAdmin()` adds a pgAdmin container for the server (not run here).

## What `WithReference` passes

Environment variables the Web API process received (password replaced):

```text
ConnectionStrings__cms=Host=localhost;Port=5662;Username=postgres;Password=<generated>;Database=cms
CMS_HOST=localhost
CMS_PORT=5662
CMS_USERNAME=postgres
CMS_PASSWORD=<generated>
CMS_DATABASENAME=cms
CMS_URI=postgresql://postgres:<generated>@localhost:5662/cms
CMS_JDBCCONNECTIONSTRING=jdbc:postgresql://localhost:5662/cms
```

`ConnectionStrings__cms` is configuration key `ConnectionStrings:cms` (`__` = `:`), which is what `GetConnectionString("cms")` and the client integration read. The `CMS_*` variables serve non-.NET apps.

In the starter, `webfrontend` referenced Redis and the API (trimmed, password replaced):

```text
ConnectionStrings__cache=localhost:5655,password=<generated>,ssl=true
services__apiservice__http__0=http://localhost:5653
APISERVICE_HTTP=http://localhost:5653
OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:5651
OTEL_SERVICE_NAME=webfrontend
```

Redis gets TLS (`ssl=true`) and a generated password by default.

## Service discovery

The web front end calls the API by its resource name, not a URL:

```csharp
builder.Services.AddHttpClient<WeatherApiClient>(client =>
{
    // "https+http://": prefer HTTPS, fall back to HTTP.
    client.BaseAddress = new("https+http://apiservice");
});
```

`AddServiceDefaults` adds `Microsoft.Extensions.ServiceDiscovery` to every `HttpClient`. It looks up `apiservice` in configuration (`services:apiservice:http:0` above) and replaces the host and port. A named endpoint: `https+http://_dashboard.apiservice`. These clients also get the standard resilience handler (retries). `HttpClient` and typed clients: [HttpClient and CORS](../asp_net_core/0006_http_client_and_cors.md).

## Ports

Without a `port`, each container endpoint gets a random host port. Aspire's orchestrator (DCP) also runs a proxy in front of most endpoints. From `ss -ltnp` and `docker ps` while the example ran:

```text
127.0.0.1:5662   dcp                      <- port: 5662, what clients use
127.0.0.1:32770  -> container 5432/tcp    <- the container's own published port, random
```

Fix a port when a tool outside Aspire must connect, e.g. `AddPostgres("postgres", port: 5432)` for a SQL client that expects the default port. Projects take their ports from their own `launchSettings.json`.

## `WaitFor`

`WithReference` only passes configuration; the API could start before PostgreSQL accepts connections. `WaitFor(cms)` holds the API until the database resource is healthy. Without it, rely on retries (the resilience handler, or the client's own).

## Passwords and data volumes

`AddPostgres` and `AddRedis` generate a password when you pass none. Aspire 17 saves it in the AppHost's secrets, keyed by `UserSecretsId`:

```text
~/.aspire/secrets/<UserSecretsId>/Development.json
{
  "Parameters:postgres-password": "<generated>",
  ...
}
```

The same password is used on the next run. With `WithDataVolume`, the container is deleted on shutdown but the volume stays. A row inserted in one run was still there after a restart with a new container.

Set your own password with a secret parameter. Its value comes from the AppHost configuration key `Parameters:<name>`: the secrets file, `appsettings.json`, or an environment variable.

```csharp
var password = builder.AddParameter("pg-password", secret: true);
var postgres = builder.AddPostgres("pgparam", password: password, port: 5668)
    .WithImageTag("16-alpine");
```

```bash
env 'Parameters__pg-password=Sg-Test-123' dotnet run --project AspireNew.AppHost
# container environment: POSTGRES_PASSWORD=Sg-Test-123
```

The name has a `-`, so Bash's `export` rejects it (`not a valid identifier`); `env` works. With no value at all, the AppHost started but did not create the container. `aspire secret` manages the secrets file from the CLI.

## Deployment, briefly

The AppHost is not deployed. `aspire publish` generates deployment artifacts and `aspire deploy` deploys them, using hosting packages for the target (Azure packages `Aspire.Hosting.Azure.*`; Kubernetes packages are stable in 17.0). Not tested here.

## Questions

> [!question]
> Hosting integration vs client integration: where does each go, and what does it do?

> [!answer]-
> Hosting (`Aspire.Hosting.PostgreSQL`) goes in the AppHost and runs the container. Client (`Aspire.Npgsql`) goes in the service, registers the normal client in DI from the connection string, and adds health checks and telemetry.

> [!question]
> The AppHost has `AddPostgres("pg").AddDatabase("cms")` and the API calls `AddNpgsqlDataSource("pg")`. What is wrong?

> [!answer]-
> The client must use the database resource name: `"cms"`. `WithReference(cms)` passes `ConnectionStrings__cms`.

> [!question]
> What does `WithReference(apiService)` give the front end, and how does `https+http://apiservice` use it?

> [!answer]-
> Environment variables like `services__apiservice__http__0=http://localhost:5653`. Service discovery in `HttpClient` looks up `apiservice` in that configuration and replaces the host and port, preferring HTTPS, falling back to HTTP.

> [!question]
> `WithReference` vs `WaitFor`?

> [!answer]-
> `WithReference` passes the connection information. `WaitFor` delays starting the resource until the dependency is healthy.

> [!question]
> Why does a PostgreSQL data volume keep working across runs in Aspire 17 without setting a password?

> [!answer]-
> The generated password is saved as `Parameters:postgres-password` in `~/.aspire/secrets/<UserSecretsId>/Development.json` and reused on the next run, so it matches the data in the volume.

> [!question]
> By default, which host port does a PostgreSQL resource get, and how do you fix it?

> [!answer]-
> A random one. Pass `port:`, e.g. `AddPostgres("postgres", port: 5432)`.

## Sources

- [What's new in Aspire 17](https://aspire.dev/whats-new/aspire-17/) (`AddDotnetProject`, optional parameters, `aspire publish`, Kubernetes)
- [Service discovery](https://aspire.dev/fundamentals/service-discovery/) (`services__<name>__<endpoint>__<index>`, `https+http://`, `_endpoint.service` syntax)
- Aspire 17.0.0 API checked by reflection: `AddPostgres(name, userName, password, port)`, `AddDatabase(name, databaseName = null)`, `WithDataVolume(name, isReadOnly)`, `WithPgAdmin`, `WithReference(source, connectionName, optional)`, `WaitFor`, `AddParameter(name, secret)`, `AddConnectionString`, `AddContainer`, `AddExecutable`, `WithImageTag`, `WithLifetime`.
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 16: resource types p. 600; application model methods pp. 600–602; service discovery p. 602, 615–616; Redis with Aspire pp. 616–617; integrations pp. 617–619; `WaitFor` p. 620; new solution with PostgreSQL and SQL Server pp. 622–628; PostgreSQL connection names pp. 628–629; data volumes and passwords p. 630; deployment pp. 638–639.
- Run on .NET SDK 10.0.115, Aspire 17.0.0 (AppHost, `Aspire.Hosting.PostgreSQL`, `Aspire.Hosting.Redis`, `Aspire.Npgsql`), Docker Engine 29.1.3, Linux x64. The `/db` output, environment variables, listening ports, secrets file keys, the restart with a data volume, and `aspire add` output are real. The secret parameter run is real.
