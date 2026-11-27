# Aspire Basics

What Aspire is, installing it, the AppHost and ServiceDefaults projects, running a solution, and the dashboard. Adding databases and caches, and how services find each other: [Aspire resources and service discovery](0024_aspire_resources_and_service_discovery.md).

This guide pins **Aspire 17.0.0**, the current release (November 2026). It ran on .NET SDK 10.0.115. The book covers Aspire 13; differences are listed at the end.

## What it is

Aspire (formerly **.NET Aspire**) describes a distributed app in code and runs it on your machine:

- The **AppHost** starts every part: .NET projects, containers (Redis, PostgreSQL), executables.
- It wires them together: ports, connection strings, URLs of other services, passed as environment variables.
- The **dashboard** shows every resource with its logs, traces and metrics (OpenTelemetry).
- **ServiceDefaults** gives each service telemetry, health checks, resilience and service discovery.

It pays off as soon as there is more than one moving part, e.g. a web app plus an API, or an app plus a database. Production orchestration (Kubernetes) is a different job; Aspire can publish to it but does not replace it.

| Version | When | Notes |
|---|---|---|
| 8.0 | May 2024 | First GA, numbered after .NET 8 |
| 9.x | After 8.0 | Added `WaitFor` |
| 13.0 | Nov 2025 | Dropped ".NET" from the name. Polyglot: Python and JavaScript apps. The book's version |
| **17.0** | Nov 2026 | Minimum .NET 10. `Aspire.AppHost.Sdk` and `AddProject<T>` deprecated. TypeScript AppHosts; Go AppHosts in preview |

## Prerequisites and install

| Need | Detail |
|---|---|
| .NET 10 SDK | For C# AppHosts. The services themselves may target .NET 8 or later |
| Container runtime | Docker (default) or Podman. Podman: `export ASPIRE_CONTAINER_RUNTIME=podman` |

Aspire CLI, any one of:

```bash
curl -sSL https://aspire.dev/install.sh | bash          # macOS, Linux
dotnet tool install -g Aspire.Cli --version 17.0.0     # any OS with the .NET SDK
```

On Windows: `irm https://aspire.dev/install.ps1 | iex` in PowerShell, or `winget install Microsoft.Aspire`.

```bash
aspire --version   # 17.0.0+2d325b13709752ba6d9a943635c5e2940a2530c0
aspire doctor      # checks the SDK, container runtime and dev certificates
```

Templates for `dotnet new` (`aspire new` installs them itself):

```bash
dotnet new install Aspire.ProjectTemplates::17.0.0
```

## Create a solution

```bash
aspire new aspire-starter -n AspireStarter -o AspireStarter --use-redis-cache --test-framework xUnit.net
```

Without options, `aspire new` asks interactively. Templates in 17.0:

| `aspire new` | Creates |
|---|---|
| `aspire-starter` | Blazor web front end + Minimal API + AppHost + ServiceDefaults, optional Redis and test project |
| `aspire-empty` | AppHost only. For C#, a single-file `apphost.cs` (a .NET 10 file-based app) |
| `aspire-ts-cs-starter`, `aspire-py-starter`, `aspire-go-starter`, ... | React, FastAPI or Go front ends; some with TypeScript or Go AppHosts |

`dotnet new` names: `aspire-starter`, `aspire` (AppHost + ServiceDefaults), `aspire-apphost`, `aspire-apphost-singlefile`, `aspire-servicedefaults`, `aspire-xunit`, `aspire-nunit`, `aspire-mstest`.

```
AspireStarter/
├── aspire.config.json           # tells `aspire run` where the AppHost is
├── AspireStarter.sln            # .sln, not .slnx (unlike `dotnet new sln` on SDK 10)
├── AspireStarter.AppHost/       # orchestration: starts everything
├── AspireStarter.ServiceDefaults/
├── AspireStarter.ApiService/    # Minimal API; references ServiceDefaults
├── AspireStarter.Web/           # Blazor; references ServiceDefaults
└── AspireStarter.Tests/         # xUnit v3 + Aspire.Hosting.Testing
```

The general solution layout is in [solution structure](../asp_net_core/0002_solution_structure.md).

## The AppHost

A console app (`OutputType` `Exe`). It does **not** reference ServiceDefaults. Project file, trimmed:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <UserSecretsId>8cbe1f80-1687-4b06-a211-af025bc7598f</UserSecretsId>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Aspire.Hosting.AppHost" Version="17.0.0" />
    <PackageReference Include="Aspire.Hosting.Dotnet" Version="17.0.0" />
    <PackageReference Include="Aspire.Hosting.Redis" Version="17.0.0" />
  </ItemGroup>
</Project>
```

`AppHost.cs`:

```csharp
var builder = DistributedApplication.CreateBuilder(args);

var cache = builder.AddRedis("cache");

var apiService = builder.AddDotnetProject("apiservice", "../AspireStarter.ApiService/AspireStarter.ApiService.csproj")
    .WithHttpHealthCheck("/health");

builder.AddDotnetProject("webfrontend", "../AspireStarter.Web/AspireStarter.Web.csproj")
    .WithExternalHttpEndpoints()
    .WithHttpHealthCheck("/health")
    .WithReference(cache)
    .WaitFor(cache)
    .WithReference(apiService)
    .WaitFor(apiService);

builder.Build().Run();
```

`DistributedApplication` is to the AppHost what `WebApplication` is to a web app. Each `Add...` call adds a **resource** with a name (`cache`, `apiservice`). The names are how resources refer to each other. The methods are explained in [resources and service discovery](0024_aspire_resources_and_service_discovery.md).

The AppHost runs only during development and testing. It is not deployed.

## Run

```bash
aspire run                                     # from the solution folder
dotnet run --project AspireStarter.AppHost     # also works
```

`dotnet run` output (ports were changed in `launchSettings.json`):

```text
info: Aspire.Hosting.DistributedApplication[0]
      Aspire AppHost version: 17.0.0+2d325b13709752ba6d9a943635c5e2940a2530c0
info: Aspire.Hosting.DistributedApplication[0]
      Distributed application starting.
info: Aspire.Hosting.DistributedApplication[0]
      Now listening on: http://localhost:5650
info: Aspire.Hosting.DistributedApplication[0]
      Login to the dashboard at http://localhost:5650/login?t=3f3f4293569bdd32c77e840ab10cc5d8
info: Aspire.Hosting.DistributedApplication[0]
      Distributed application started. Press Ctrl+C to shut down.
```

The AppHost's `launchSettings.json` sets the dashboard URL (`applicationUrl`), the OTLP endpoint where services send telemetry (`ASPIRE_DASHBOARD_OTLP_ENDPOINT_URL`) and the resource service the dashboard reads (`ASPIRE_RESOURCE_SERVICE_ENDPOINT_URL`). Ctrl+C stops everything, and the Redis container is removed.

The starter's `http` profile fails without one more setting:

```text
Microsoft.Extensions.Options.OptionsValidationException: The 'applicationUrl' setting must be an https address unless the 'ASPIRE_ALLOW_UNSECURED_TRANSPORT' environment variable is set to true. This configuration is commonly set in the launch profile.
```

Use the `https` profile (needs a trusted dev certificate: `aspire certs trust`), or set `ASPIRE_ALLOW_UNSECURED_TRANSPORT=true`. The `aspire-empty` template's `http` profile already sets it.

## Dashboard

Open the login URL. The token `t` is required because the dashboard shows environment variables and secrets. After login, a cookie keeps you signed in for three days.

| Page | Shows |
|---|---|
| Resources | Every project, container and executable: state, URLs, health. Start, stop, restart |
| Console logs | Raw stdout of each resource |
| Structured logs | `ILogger` entries with their properties, filterable, linked to traces |
| Traces | Distributed traces across resources, e.g. web → Redis → API → Redis |
| Metrics | Charts per instrument, e.g. `http.server.request.duration` |
| Terminals | Interactive shells for resources configured with `WithTerminal` (17.0) |

Logs, traces and metrics arrive via OpenTelemetry. See [OpenTelemetry](../packages/0015_opentelemetry.md).

## ServiceDefaults

A class library (`<IsAspireSharedProject>true</IsAspireSharedProject>`) with a framework reference to ASP.NET Core and these packages: `Microsoft.Extensions.Http.Resilience`, `Microsoft.Extensions.ServiceDiscovery`, and five `OpenTelemetry.*` packages (1.18.0). Each service references it and calls two methods:

```csharp
builder.AddServiceDefaults();   // in Program.cs, before Build()
// ...
app.MapDefaultEndpoints();
```

| Method in `Extensions.cs` | Does |
|---|---|
| `AddServiceDefaults` | Calls the next two, `AddServiceDiscovery()`, and `ConfigureHttpClientDefaults` with `AddStandardResilienceHandler()` (retries, timeouts, circuit breaker) and `AddServiceDiscovery()` for every `HttpClient` |
| `ConfigureOpenTelemetry` | Logs, metrics (ASP.NET Core, `HttpClient`, runtime) and tracing (ASP.NET Core, `HttpClient`). Health check requests are filtered out of traces |
| `AddOpenTelemetryExporters` | Turns on the OTLP exporter only if `OTEL_EXPORTER_OTLP_ENDPOINT` is set (the AppHost sets it) |
| `AddDefaultHealthChecks` | A `self` check tagged `live` |
| `MapDefaultEndpoints` | `/health` (all checks) and `/alive` (`live` checks). **Development only**, because health endpoints can leak information |

The class is in the `Microsoft.Extensions.Hosting` namespace, so no `using` is needed. It is source code in your solution: edit it to change the defaults. Keep other shared code in a separate library.

## Book (Aspire 13) vs Aspire 17

| Book | Aspire 17.0 |
|---|---|
| `<Project Sdk="Aspire.AppHost.Sdk/13.0.0">` | `Sdk="Microsoft.NET.Sdk"` + `Aspire.Hosting.AppHost` and `Aspire.Hosting.Dotnet` packages. The old SDK still works but warns `ASPIRE012` |
| `<ProjectReference>` from AppHost + `AddProject<Projects.X>("name")` | `AddDotnetProject("name", "../X/X.csproj")`. `AddProject` is `[Obsolete]` |
| `DOTNET_DASHBOARD_OTLP_ENDPOINT_URL`, `DOTNET_RESOURCE_SERVICE_ENDPOINT_URL` | `ASPIRE_DASHBOARD_OTLP_ENDPOINT_URL`, `ASPIRE_RESOURCE_SERVICE_ENDPOINT_URL` |
| `DOTNET_ASPIRE_CONTAINER_RUNTIME=podman` | `ASPIRE_CONTAINER_RUNTIME=podman` |
| `.aspire/settings.json` created by `aspire run` | `aspire.config.json` created by `aspire new` |
| Publish manifest via `dotnet run` | `aspire publish`, `aspire deploy`. `dotnet run --operation publish` now fails |

## Questions

> [!question]
> What are the roles of the AppHost and ServiceDefaults projects?

> [!answer]-
> The AppHost is a console app that defines and starts every resource (projects, containers, executables) and wires them together. ServiceDefaults is a library each service references; `AddServiceDefaults` adds OpenTelemetry, health checks, service discovery and HTTP resilience.

> [!question]
> Does the AppHost reference ServiceDefaults? Is the AppHost deployed?

> [!answer]-
> No to both. Only the service projects reference ServiceDefaults. The AppHost runs only in development and tests.

> [!question]
> In Aspire 17, how do you add a .NET project to the AppHost?

> [!answer]-
> `builder.AddDotnetProject("name", "../Project/Project.csproj")`. `AddProject<Projects.X>` with a `ProjectReference` is obsolete.

> [!question]
> Why are `/health` and `/alive` mapped only in Development?

> [!answer]-
> Exposing health endpoints in other environments has security implications. `MapDefaultEndpoints` checks `IsDevelopment()`.

> [!question]
> The AppHost's `http` profile throws `OptionsValidationException` about `applicationUrl`. Fix?

> [!answer]-
> Set `ASPIRE_ALLOW_UNSECURED_TRANSPORT=true` (e.g. in that launch profile), or use the `https` profile with a trusted dev certificate.

> [!question]
> Why does the dashboard need a login token?

> [!answer]-
> It shows sensitive data such as environment variables. The token in the `login?t=` URL proves you started the AppHost.

> [!question]
> How do you tell Aspire 17 to use Podman?

> [!answer]-
> Set `ASPIRE_CONTAINER_RUNTIME=podman`.

## Sources

- [What's new in Aspire 17](https://aspire.dev/whats-new/aspire-17/) (minimum .NET 10, `Aspire.AppHost.Sdk` deprecated with `ASPIRE012`, `AddDotnetProject`, OpenTelemetry 1.18, `aspire publish`)
- [Prerequisites](https://aspire.dev/get-started/prerequisites/) (.NET 10 SDK for C# AppHosts, Docker or Podman, `ASPIRE_CONTAINER_RUNTIME`) and [Install the CLI](https://aspire.dev/get-started/install-cli/)
- [Explore the dashboard](https://aspire.dev/dashboard/explore/) (pages, token login, three-day cookie)
- Aspire 17.0.0 API checked by reflection: `AddProject` overloads are `[Obsolete]`, `AddDotnetProject(name, path)`.
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 16: what Aspire is pp. 593–596; prerequisites and CLI install pp. 596–597; `aspire new`/`aspire run` pp. 597–598; AppHost and ServiceDefaults roles pp. 599–600; templates pp. 602–603; starter solution pp. 603–609; dashboard pp. 609–610; AppHost project pp. 610–613; ServiceDefaults pp. 613–614, 623–624; Podman p. 640.
- Run on .NET SDK 10.0.115, Aspire CLI and packages 17.0.0, Docker Engine 29.1.3, Linux x64. Generated files, AppHost output, the `ASPIRE_ALLOW_UNSECURED_TRANSPORT` error and the template list are real. `aspire new`, `aspire add` and `aspire doctor` were run; `aspire run` was not tested, `dotnet run` on the AppHost was.
