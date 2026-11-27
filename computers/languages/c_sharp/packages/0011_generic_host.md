# .NET Generic Host

`Microsoft.Extensions.Hosting`: one object that sets up DI, configuration, and logging, runs hosted services, and shuts down gracefully. ASP.NET Core's `WebApplication` is built on it. The container itself is in [dependency injection](0009_dependency_injection.md).

## Builders

```bash
dotnet add package Microsoft.Extensions.Hosting
```

File-based app: `#:package Microsoft.Extensions.Hosting@10.0.15`.

| Builder | Style | Use |
|---|---|---|
| `Host.CreateApplicationBuilder(args)` returns `HostApplicationBuilder` | Properties: `builder.Services`, `builder.Configuration`, `builder.Logging`, `builder.Environment` | New code. The Worker Service template (`dotnet new worker`) uses it |
| `Host.CreateDefaultBuilder(args)` returns `IHostBuilder` | Callbacks: `builder.ConfigureServices(services => ...)` | Older code. Still supported |
| `WebApplication.CreateBuilder(args)` | Same property style | Web apps. See [ASP.NET Core basics](../asp_net_core/0000_aspnet_core_basics.md) |

Both console builders apply the same defaults:

| Default | Detail |
|---|---|
| Content root | `Directory.GetCurrentDirectory()` |
| Host configuration | Environment variables prefixed `DOTNET_`, command-line arguments |
| App configuration | `appsettings.json`, `appsettings.{Environment}.json`, user secrets (Development only), environment variables, command line |
| Logging providers | Console, Debug, EventSource, and EventLog on Windows only |
| In `Development` | Scope validation and `ValidateOnBuild`: see [scope validation](0009_dependency_injection.md#captive-dependencies-and-scope-validation) |

## Build and run

```csharp
#:package Microsoft.Extensions.Hosting@10.0.15
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

HostApplicationBuilder builder = Host.CreateApplicationBuilder(args);
builder.Services.AddScoped<RequestData>();
using IHost host = builder.Build();

Console.WriteLine($"Environment: {host.Services.GetRequiredService<IHostEnvironment>().EnvironmentName}");
try { host.Services.GetRequiredService<RequestData>(); Console.WriteLine("scoped from root: allowed"); }
catch (Exception ex) { Console.WriteLine(ex.Message); }

class RequestData { }
```

| Run | Output |
|---|---|
| `dotnet run host.cs` | `Environment: Production` / `scoped from root: allowed` |
| `DOTNET_ENVIRONMENT=Development dotnet run host.cs` | `Environment: Development` / `Cannot resolve scoped service 'RequestData' from root provider.` |

`host.Services` is the **root** provider. Resolve scoped services from `host.Services.CreateScope()`.

`host.Run()` / `await host.RunAsync()` start the hosted services and block until shutdown. Without them, the app ends when `Main` ends.

### Setting the environment

| Command (project) | Environment |
|---|---|
| `dotnet run` | `Production` (default) |
| `dotnet run -- --environment Development` | `Development`: after `--`, the argument goes to the app's command-line configuration |
| `dotnet run -e DOTNET_ENVIRONMENT=Development` | `Development`: `-e` sets an environment variable (SDK 9.0.200+) |
| `dotnet run --environment Development` | **`Production`**: `--environment` is `dotnet run`'s own `-e` option, which expects `NAME=VALUE`. The app gets no arguments |

## Services the host registers

| Service | Use |
|---|---|
| `IHostEnvironment` | `EnvironmentName`, `ApplicationName`, `ContentRootPath`; `IsDevelopment()` and friends |
| `IHostApplicationLifetime` | `ApplicationStarted`, `ApplicationStopping`, `ApplicationStopped` (cancellation tokens: `Register` a callback), `StopApplication()` |
| `IHostLifetime` | Infrastructure. Decides when the host starts and stops. Default: `ConsoleLifetime`, which handles Ctrl+C (SIGINT), SIGQUIT, and SIGTERM |
| `ILogger<T>`, `ILoggerFactory`, `IConfiguration` | Logging and configuration |

Inject `ILogger<T>`, not `ILogger`: the non-generic `ILogger` is not registered (`GetService<ILogger>()` returned `null`).

## Hosted services and their lifecycle

An `IHostedService` has `StartAsync` and `StopAsync`. `AddHostedService<T>()` registers it as a singleton. The host starts each one when it starts.

```csharp
#:package Microsoft.Extensions.Hosting@10.0.15
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

HostApplicationBuilder builder = Host.CreateApplicationBuilder(args);
builder.Services.AddHostedService<LifecycleService>();
using IHost host = builder.Build();
Console.WriteLine("0. Build done, before RunAsync");
await host.RunAsync();
Console.WriteLine("6. RunAsync returned");

sealed class LifecycleService : IHostedService
{
    private readonly ILogger<LifecycleService> _logger;
    private readonly IHostApplicationLifetime _lifetime;

    public LifecycleService(ILogger<LifecycleService> logger, IHostApplicationLifetime lifetime)
    {
        _logger = logger;
        _lifetime = lifetime;
        lifetime.ApplicationStarted.Register(() => _logger.LogInformation("2. ApplicationStarted"));
        lifetime.ApplicationStopping.Register(() => _logger.LogInformation("3. ApplicationStopping"));
        lifetime.ApplicationStopped.Register(() => _logger.LogInformation("5. ApplicationStopped"));
    }

    public Task StartAsync(CancellationToken cancellationToken)
    {
        _logger.LogInformation("1. StartAsync");
        _ = Task.Delay(500).ContinueWith(_ => _lifetime.StopApplication()); // instead of Ctrl+C
        return Task.CompletedTask;
    }

    public Task StopAsync(CancellationToken cancellationToken)
    {
        _logger.LogInformation("4. StopAsync");
        return Task.CompletedTask;
    }
}
```

```
0. Build done, before RunAsync
info: LifecycleService[0]
      1. StartAsync
info: LifecycleService[0]
      2. ApplicationStarted
info: Microsoft.Hosting.Lifetime[0]
      Application started. Press Ctrl+C to shut down.
info: Microsoft.Hosting.Lifetime[0]
      Hosting environment: Production
info: Microsoft.Hosting.Lifetime[0]
      Content root path: <current directory>
info: LifecycleService[0]
      3. ApplicationStopping
info: Microsoft.Hosting.Lifetime[0]
      Application is shutting down...
info: LifecycleService[0]
      4. StopAsync
info: LifecycleService[0]
      5. ApplicationStopped
6. RunAsync returned
```

Sending SIGINT (Ctrl+C) instead of calling `StopApplication()` gives the same steps 3 to 6.

- The hosted service is created when the host starts (`RunAsync` or `StartAsync`), after `Build()`. Checked by printing from its constructor.
- `IHostedLifecycleService` adds `StartingAsync`/`StartedAsync` around `StartAsync`, and `StoppingAsync`/`StoppedAsync` around `StopAsync` (order checked by running).
- Graceful stop from code: `IHostApplicationLifetime.StopApplication()`. `Environment.Exit` ends the process without the host's shutdown: code after `Run` does not run.

## `BackgroundService`

`BackgroundService` implements `IHostedService` for you. Override `ExecuteAsync(stoppingToken)`: a long-running loop. `stoppingToken` is cancelled when the host stops.

A hosted service is a singleton. For scoped services (a `DbContext`), inject `IServiceScopeFactory` and create a scope per unit of work:

```csharp
#:package Microsoft.Extensions.Hosting@10.0.15
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;

HostApplicationBuilder builder = Host.CreateApplicationBuilder(args);
builder.Logging.ClearProviders(); // keep output short
builder.Services.AddScoped<UnitOfWork>();
builder.Services.AddHostedService<Worker>();
using IHost host = builder.Build();
await host.RunAsync();

sealed class Worker(IServiceScopeFactory scopeFactory, IHostApplicationLifetime lifetime) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        for (int i = 1; i <= 3 && !stoppingToken.IsCancellationRequested; i++)
        {
            using IServiceScope scope = scopeFactory.CreateScope(); // one scope per unit of work
            UnitOfWork work = scope.ServiceProvider.GetRequiredService<UnitOfWork>();
            Console.WriteLine($"Iteration {i}: UnitOfWork #{work.Id}");
            await Task.Delay(100, stoppingToken);
        }
        lifetime.StopApplication();
    }
}

sealed class UnitOfWork : IDisposable
{
    private static int s_count;
    public int Id { get; } = ++s_count;
    public void Dispose() => Console.WriteLine($"  UnitOfWork #{Id} disposed");
}
```

```
Iteration 1: UnitOfWork #1
  UnitOfWork #1 disposed
Iteration 2: UnitOfWork #2
  UnitOfWork #2 disposed
Iteration 3: UnitOfWork #3
  UnitOfWork #3 disposed
```

`UnitOfWork` injected into `Worker`'s constructor instead: `Build()` in `Development` throws `AggregateException: Some services are not able to be constructed (... Cannot consume scoped service 'UnitOfWork' from singleton 'Microsoft.Extensions.Hosting.IHostedService'.)`. In `Production` it builds, and the one instance is captive.

## Questions

> [!question]
> `Host.CreateApplicationBuilder` or `Host.CreateDefaultBuilder` for new code? How do they differ?

> [!answer]-
> `CreateApplicationBuilder`. It uses properties (`builder.Services`, `builder.Configuration`). `CreateDefaultBuilder` uses callbacks (`ConfigureServices(...)`). The defaults are the same.

> [!question]
> What does the default host turn on only in `Development`?

> [!answer]-
> User secrets, scope validation, and `ValidateOnBuild`.

> [!question]
> `dotnet run --environment Development` prints `Production`. Why, and what works?

> [!answer]-
> `--environment` is `dotnet run`'s own `-e` option (sets an environment variable, `NAME=VALUE`), so the app gets nothing. Use `dotnet run -- --environment Development` or `dotnet run -e DOTNET_ENVIRONMENT=Development`.

> [!question]
> In what order do `StartAsync`, `ApplicationStarted`, `ApplicationStopping`, `StopAsync`, `ApplicationStopped` happen?

> [!answer]-
> `StartAsync`, `ApplicationStarted`, then on shutdown `ApplicationStopping`, `StopAsync`, `ApplicationStopped`.

> [!question]
> How does a `BackgroundService` use a scoped `DbContext`?

> [!answer]-
> Inject `IServiceScopeFactory`. For each unit of work, `using IServiceScope scope = scopeFactory.CreateScope();` and resolve the context from `scope.ServiceProvider`. Not through the constructor: a hosted service is a singleton.

> [!question]
> How do you stop a hosted app gracefully from code?

> [!answer]-
> `IHostApplicationLifetime.StopApplication()`. Not `Environment.Exit`, which skips the host's shutdown.

> [!question]
> Can you inject the non-generic `ILogger`?

> [!answer]-
> No, it is not registered. Inject `ILogger<T>`.

## Sources

- [.NET Generic Host](https://learn.microsoft.com/en-us/dotnet/core/extensions/generic-host) (two builders, which to use, default settings, framework services, `IHostApplicationLifetime`, `IHostLifetime`, `IHostedLifecycleService` order, shutdown signals, `Environment.Exit`)
- [Worker services in .NET](https://learn.microsoft.com/en-us/dotnet/core/extensions/workers) (`BackgroundService`, `ExecuteAsync`)
- [Dependency injection in .NET: scope scenarios](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/overview#scope-scenarios) (`IServiceScopeFactory` in hosted services)
- [`dotnet run`](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-run) (`-e|--environment <KEY=VALUE>`, `--` passes arguments to the app)
- Price (2025), *Tools and Skills for .NET 10*, ch. 10: Generic Host features p. 394; `CreateDefaultBuilder` defaults, Table 10.1 p. 395; `GenericHostApp` pp. 395–400; hosted services p. 400; automatically registered services, Table 10.2 p. 401; `WorkerService` and lifecycle events pp. 401–404; background services and scopes pp. 407–408.
- Every snippet run on .NET SDK 10.0.115, runtime 10.0.15, `Microsoft.Extensions.Hosting` 10.0.15, Linux x64. The environment table was run with a console project. The SIGINT shutdown, the null `ILogger`, and the `Development` build error are real output.
