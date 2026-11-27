# ASP.NET Core Basics

What ASP.NET Core is, how `Program.cs` builds and runs a web app, Kestrel, launch profiles, environments, configuration, and HTTPS in development.

## What it is

ASP.NET Core is the .NET framework for websites and web services. It runs on Windows, Linux, and macOS.

It ships as a **shared framework**, `Microsoft.AspNetCore.App`, not as a NuGet package. The .NET SDK installs it next to the base runtime:

```bash
dotnet --list-runtimes
# Microsoft.AspNetCore.App 10.0.15 [/usr/lib/dotnet/shared/Microsoft.AspNetCore.App]
# Microsoft.NETCore.App 10.0.15 [/usr/lib/dotnet/shared/Microsoft.NETCore.App]
```

A project gets it from the **Web SDK**. No `PackageReference` needed:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>
</Project>
```

| Ships as | Examples | How a project gets it |
|---|---|---|
| Shared framework | `Microsoft.AspNetCore.*`, `Microsoft.Extensions.*` (hosting, DI, config, logging) | `Sdk="Microsoft.NET.Sdk.Web"` |
| NuGet package | EF Core, `Microsoft.AspNetCore.OpenApi` | `dotnet add package` |

A class library that needs ASP.NET Core types uses a `FrameworkReference`: see [using NuGet](../packages/0000_using_nuget.md#the-base-libraries-are-not-packages).

After `dotnet publish`, the output has no `Microsoft.AspNetCore.*.dll` files. `*.runtimeconfig.json` lists `Microsoft.AspNetCore.App` as a framework the machine must have. EF Core DLLs are copied, because EF Core is a package.

`dotnet new web` creates the **ASP.NET Core Empty** template.

## `Program.cs`: builder, then app

```csharp
var builder = WebApplication.CreateBuilder(args);      // 1. host with defaults
// builder.Services.AddX(...);                          // 2. register services (DI)
var app = builder.Build();                             // 3. build: services now read-only

if (!app.Environment.IsDevelopment())
{
    app.UseHsts();
}
app.UseHttpsRedirection();                             // 4. middleware pipeline + endpoints
app.MapGet("/", () => "Hello World!");
app.MapGet("/data", () => Results.Json(new { firstName = "John", lastName = "Doe", age = 30 }));
app.MapGet("/env", () => $"Environment is {app.Environment.EnvironmentName}");

app.Run();                                             // 5. blocks until the server stops
Console.WriteLine("This executes after the web server has stopped!");
```

| Object | Type | Holds | Used for |
|---|---|---|---|
| `builder` | `WebApplicationBuilder` | `Services`, `Configuration`, `Environment`, `Logging` | Registering services. Before `Build()` |
| `app` | `WebApplication` | The middleware pipeline and endpoints | `Use...` middleware, `Map...` endpoints. After `Build()` |

Adding a service after `Build()` throws `System.InvalidOperationException: The service collection cannot be modified because it is read-only.`

`CreateBuilder` sets up Kestrel as the web server, configuration (below), logging, and DI.

`Results` (namespace `Microsoft.AspNetCore.Http`) builds responses: `Results.Json`, `Results.Content`, `Results.NotFound`, `Results.Ok`, and more.

### Service lifetimes

| Register with | One instance per |
|---|---|
| `AddSingleton<T>()` | App |
| `AddScoped<T>()` | HTTP request |
| `AddTransient<T>()` | Each time it is requested |

`AddDbContext<T>()` registers the context as **scoped**. See [EF Core setup](../packages/0002_ef_core_setup_and_models.md#configuring-the-connection).

### File-based app

A minimal API runs as one file with `dotnet run app.cs`:

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
```

File-based apps default to AOT settings ([general info](../0000_general_info.md#running-the-examples)). Without `PublishAot=false`, one endpoint that returns an anonymous type breaks **every** endpoint: each request gets `500` with an empty body. Log from a run with `app.MapGet("/user", () => new { FirstName = "Bob", Age = 45 })`:

```
System.NotSupportedException: JsonTypeInfo metadata for type '<>f__AnonymousType0`2[System.String,System.Int32]' was not provided by TypeInfoResolver of type '[]'.
```

## Running it

```bash
dotnet run --launch-profile https
curl -si http://localhost:5130/
# HTTP/1.1 307 Temporary Redirect
# Server: Kestrel
# Location: https://localhost:5131/
curl -sk https://localhost:5131/data
# {"firstName":"John","lastName":"Doe","age":30}
```

Ctrl+C stops the server. Then `app.Run()` returns and the next line runs.

### Kestrel

Kestrel is the cross-platform web server in ASP.NET Core. It is configured by default. IIS hosting is still supported.

Set the URLs with `--urls http://localhost:5100` or the `ASPNETCORE_URLS` environment variable.

### `Properties/launchSettings.json`

```json
"https": {
  "commandName": "Project",
  "applicationUrl": "http://localhost:5130;https://localhost:5131",
  "environmentVariables": {
    "ASPNETCORE_ENVIRONMENT": "Development"
  }
}
```

- `dotnet run` uses it too, not only IDEs: it prints `Using launch settings from .../launchSettings.json...`.
- With no `-lp`, `dotnet run` uses the first profile whose `commandName` is `Project`.
- `-lp https` (`--launch-profile`) picks a profile. `--no-launch-profile` ignores the file.
- Local development only. `dotnet publish` does not copy it.
- `commandName: Project` means the project hosts itself on Kestrel.
- `applicationUrl` sets `ASPNETCORE_URLS`.

### HTTPS development certificate

The SDK installs a self-signed `localhost` certificate. It is not trusted until you trust it:

| Command | Does |
|---|---|
| `dotnet dev-certs https --check --trust` | Says if a trusted cert exists |
| `dotnet dev-certs https --trust` | Trusts it. Windows and macOS. Linux: officially Ubuntu and Fedora only |

Untrusted, Kestrel logs `The ASP.NET Core developer certificate is not trusted.` and `curl` fails with `SSL certificate problem: self-signed certificate`. `curl -k` skips the check.

## HTTPS redirection and HSTS

| Middleware | Does | Notes |
|---|---|---|
| `UseHttpsRedirection()` | Redirects HTTP to HTTPS | `307 Temporary Redirect` by default. No HTTPS port known: logs `Failed to determine the https port for redirect.` and does not redirect |
| `UseHsts()` | Adds the `Strict-Transport-Security` header: the browser then uses only HTTPS for the site | Not in Development: browsers cache it. Skips `localhost`, `127.0.0.1`, `[::1]` |

## Environments

The environment is a string. Built-in names: `Development`, `Staging`, `Production`.

| Set by | Result |
|---|---|
| Nothing set | `Production` |
| `ASPNETCORE_ENVIRONMENT` | Recommended for web apps |
| `DOTNET_ENVIRONMENT` and `ASPNETCORE_ENVIRONMENT` both set | `DOTNET_ENVIRONMENT` wins |
| Launch profile `environmentVariables` | Wins over the shell's environment variables |
| `dotnet run -e ASPNETCORE_ENVIRONMENT=Staging` | Wins over the launch profile (SDK 9.0.200+) |

Check it in code: `app.Environment.IsDevelopment()`, `IsStaging()`, `IsProduction()`, `EnvironmentName`. Use `builder.Environment` while registering services.

In Development, `WebApplication` adds the developer exception page itself (ASP.NET Core 6+). No `UseDeveloperExceptionPage()` call needed.

## Configuration

`CreateBuilder` loads these **configuration providers**. A later row overrides an earlier one:

| Order | Source |
|---|---|
| 1 | `appsettings.json` |
| 2 | `appsettings.{Environment}.json`, e.g. `appsettings.Development.json` |
| 3 | User secrets (Development only) |
| 4 | Environment variables |
| 5 | Command-line arguments |

Run with `Greeting` set in both JSON files:

| Run | `config["Greeting"]` |
|---|---|
| `dotnet run --no-launch-profile` (Production) | `from appsettings.json` |
| `dotnet run -lp http` (Development) | `from appsettings.Development.json` |
| `Greeting="from env var" dotnet run -lp http` | `from env var` |
| Same, plus `--Greeting "from command line"` | `from command line` |

Nested keys use `:` in code (`config["Smtp:Host"]`). In environment variables use `__`: `Smtp__Host=env-host`.

Changes to the JSON files apply while the app runs (`reloadOnChange` is `true`).

## Questions

> [!question]
> Is ASP.NET Core a NuGet package? How does a project reference it?

> [!answer]-
> No. It is the shared framework `Microsoft.AspNetCore.App`, installed with the SDK. A project gets it with `Sdk="Microsoft.NET.Sdk.Web"`. Publish output has no `Microsoft.AspNetCore.*.dll` files.

> [!question]
> What goes on `builder.Services` and what goes on `app`?

> [!answer]-
> `builder.Services`: service registrations (DI), before `Build()`. `app`: middleware (`Use...`) and endpoints (`Map...`), after `Build()`. Adding services after `Build()` throws: the collection is read-only.

> [!question]
> A file-based web app returns `500` with an empty body on every endpoint. What is the likely fix?

> [!answer]-
> Add `#:property PublishAot=false`. File-based apps default to AOT settings, and reflection-based JSON (for example, an anonymous type) fails at run time.

> [!question]
> Nothing sets the environment. Which one runs?

> [!answer]-
> `Production`.

> [!question]
> Does `dotnet run` read `launchSettings.json`? Is it deployed?

> [!answer]-
> Yes, `dotnet run` reads it (first `Project` profile, or `-lp name`). No, `dotnet publish` does not copy it.

> [!question]
> `Greeting` is in `appsettings.json`, `appsettings.Development.json`, and an environment variable. The app runs in Development. Which value wins?

> [!answer]-
> The environment variable. Order, lowest to highest: `appsettings.json`, `appsettings.{Environment}.json`, user secrets, environment variables, command line.

> [!question]
> How do you write the config key `Smtp:Host` as an environment variable?

> [!answer]-
> `Smtp__Host`. Environment variables use `__` where code uses `:`.

> [!question]
> Why not call `UseHsts()` in Development?

> [!answer]-
> Browsers cache HSTS settings. It also skips `localhost` by default.

## Sources

- [Microsoft.AspNetCore.App shared framework](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/metapackage-app?view=aspnetcore-10.0) (shared framework, implicit reference from `Microsoft.NET.Sdk.Web`)
- [WebApplication and WebApplicationBuilder](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/webapplication?view=aspnetcore-10.0) (`--urls`, `ASPNETCORE_URLS`)
- [Kestrel web server](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel?view=aspnetcore-10.0)
- [Runtime environments](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/environments?view=aspnetcore-10.0) (variable precedence, default `Production`, `launchSettings.json`, `-lp`, `-e`)
- [Configuration](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/configuration/?view=aspnetcore-10.0) (default sources and priority, `__`, `reloadOnChange`)
- [Enforce HTTPS](https://learn.microsoft.com/en-us/aspnet/core/security/enforcing-ssl?view=aspnetcore-10.0) (307 default, missing port warning, HSTS, `dev-certs` on Linux)
- [ASP.NET Core middleware](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/middleware/?view=aspnetcore-10.0) (developer exception page added automatically)
- [File-based apps](https://learn.microsoft.com/en-us/dotnet/core/sdk/file-based-apps) (AOT defaults)
- [Blazor with EF Core](https://learn.microsoft.com/en-us/aspnet/core/blazor/blazor-ef-core?view=aspnetcore-10.0) (`AddDbContext` is scoped)
- Price, M. J. (2025). *C# 14 and .NET 10*: ch. 12, Kestrel and classic ASP.NET p. 611; ch. 13, architecture p. 650; project file and `launchSettings.json` pp. 651–652; `Program.cs` steps pp. 653–655; starting the site and dev certificate pp. 655–658; HSTS and 307 redirect pp. 658–659; environments pp. 660–661.
- Run on .NET SDK 10.0.115, runtime 10.0.15, Linux. Responses, errors, and the environment and configuration tables are real output from `curl` against the running app. `AddDbContext` lifetime printed from `builder.Services`.
