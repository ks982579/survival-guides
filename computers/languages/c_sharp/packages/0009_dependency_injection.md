# Dependency Injection: Lifetimes and Scopes

The built-in DI container (`Microsoft.Extensions.DependencyInjection`): registering and resolving services, the three lifetimes, scopes, captive dependencies and scope validation, and how ASP.NET Core uses scopes. Registration options, disposal, and keyed services are in [DI registration and keyed services](0010_di_registration_and_keyed_services.md). The host that builds the container is in [Generic Host](0011_generic_host.md).

## Terms

| Term | Meaning |
|---|---|
| **Inversion of Control (IoC)** | The framework calls your code, not the other way round |
| **Dependency injection (DI)** | A class gets its dependencies from outside instead of creating them with `new`. A way to do IoC |
| **Service** | Any object registered in the container. Not a web service |
| **Service container** | `IServiceProvider`. Creates services, injects their dependencies, disposes them |
| **Dependency graph** | A service's dependencies, their dependencies, and so on. The container builds the whole graph |

Why: swap an implementation without changing its consumers, and pass mocks in tests.

| Injection kind | Looks like | In .NET |
|---|---|---|
| Constructor injection | `public DataService(INotifier notifier)` | The default, and the recommended one |
| Method injection | `MapGet("/", (INotifier n) => ...)`, middleware `InvokeAsync(HttpContext c, INotifier n)`, `[FromServices]` action parameters | Minimal APIs, controllers, middleware |
| Property injection | `[Inject] public INotifier Notifier { get; set; }` | Blazor components only (`@inject`). The plain container does not set properties |

The built-in container leaves properties alone, even `required` ones: a resolved class had a settable and a `required` property of a registered type, and both were `null`. The book says Autofac 7+ does fill `required` properties (p. 390; not checked).

Avoid the **service locator** pattern: calling `provider.GetService<T>()` inside your class. It hides the dependency and is harder to test.

## Packages

| App | Has DI |
|---|---|
| ASP.NET Core (`Microsoft.NET.Sdk.Web`) | Yes: in the shared framework |
| Console app with a host | `dotnet add package Microsoft.Extensions.Hosting` (brings DI with it). See [Generic Host](0011_generic_host.md) |
| Console app, container only | `dotnet add package Microsoft.Extensions.DependencyInjection` |

File-based app: `#:package Microsoft.Extensions.DependencyInjection@10.0.15`.

## Register, build, resolve

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.15
using Microsoft.Extensions.DependencyInjection;

ServiceCollection services = new();                        // 1. register
services.AddSingleton<INotificationService, ConsoleNotifier>();
services.AddTransient<DataService>();
using ServiceProvider provider = services.BuildServiceProvider(); // 2. build the container

DataService data = provider.GetRequiredService<DataService>();     // 3. resolve: the graph is built for you
data.Process("order 42"); // Notify: processed order 42

interface INotificationService { void Notify(string message); }
class ConsoleNotifier : INotificationService
{
    public void Notify(string message) => Console.WriteLine($"Notify: {message}");
}
class DataService(INotificationService notifier) // constructor injection
{
    public void Process(string item) => notifier.Notify($"processed {item}");
}
```

| Resolve with | Not registered |
|---|---|
| `GetRequiredService<T>()` | Throws `InvalidOperationException: No service for type 'T' has been registered.` |
| `GetService<T>()` | Returns `null` |
| `GetServices<T>()` | All registrations of `T`. See [multiple implementations](0010_di_registration_and_keyed_services.md#multiple-implementations) |

## Lifetimes

| Register with | One instance per | Typical use |
|---|---|---|
| `AddTransient<T>()` | Each time it is requested | Lightweight, stateless helpers |
| `AddScoped<T>()` | Scope. ASP.NET Core: one scope per HTTP request | Per-request state, `DbContext` |
| `AddSingleton<T>()` | Container (the app). Created on first request, or passed in at registration | Shared caches, configuration. Must be thread-safe |

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.15
using Microsoft.Extensions.DependencyInjection;

ServiceCollection services = new();
services.AddSingleton<SingletonCounter>();
services.AddScoped<ScopedCounter>();
services.AddTransient<TransientCounter>();
using ServiceProvider provider = services.BuildServiceProvider();

Compare<SingletonCounter>(provider); // SingletonCounter same in scope: True, across scopes: True
Compare<ScopedCounter>(provider);    // ScopedCounter    same in scope: True, across scopes: False
Compare<TransientCounter>(provider); // TransientCounter same in scope: False, across scopes: False

static void Compare<T>(ServiceProvider provider) where T : notnull
{
    using IServiceScope scope1 = provider.CreateScope();
    using IServiceScope scope2 = provider.CreateScope();
    T a = scope1.ServiceProvider.GetRequiredService<T>();
    T b = scope1.ServiceProvider.GetRequiredService<T>();
    T c = scope2.ServiceProvider.GetRequiredService<T>();
    Console.WriteLine($"{typeof(T).Name,-16} same in scope: {ReferenceEquals(a, b)}, across scopes: {ReferenceEquals(a, c)}");
}

class SingletonCounter { }
class ScopedCounter { }
class TransientCounter { }
```

- A console app has no scopes until you make one: `provider.CreateScope()`, or inject `IServiceScopeFactory` (always a singleton) and call `CreateScope()`.
- Resolve scoped services from `scope.ServiceProvider`, not from the root provider.
- `AddDbContext<T>()` registers the context as **scoped** (printed from the `ServiceDescriptor`'s `Lifetime`). See [EF Core setup](0002_ef_core_setup_and_models.md#configuring-the-connection).

## Captive dependencies and scope validation

A service must not depend on one with a **shorter** lifetime. A singleton that takes a scoped service keeps that one instance forever: a **captive dependency**.

| Consumer | May depend on |
|---|---|
| Singleton | Singleton. A scoped service only through `IServiceScopeFactory` and its own scope |
| Scoped | Singleton, scoped, transient |
| Transient | Singleton, scoped, transient |

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.15
using Microsoft.Extensions.DependencyInjection;

ServiceCollection services = new();
services.AddScoped<RequestData>();
services.AddSingleton<Cache>(); // depends on a scoped service: captive dependency

// Default: no validation. The scoped instance is captured for the app's lifetime.
using (ServiceProvider provider = services.BuildServiceProvider())
{
    using IServiceScope s1 = provider.CreateScope();
    using IServiceScope s2 = provider.CreateScope();
    RequestData d1 = s1.ServiceProvider.GetRequiredService<Cache>().Data;
    RequestData d2 = s2.ServiceProvider.GetRequiredService<Cache>().Data;
    Console.WriteLine($"No validation: same RequestData in two scopes? {ReferenceEquals(d1, d2)}"); // True
    Console.WriteLine($"Scoped from root: {provider.GetRequiredService<RequestData>() is not null}"); // True
}

// ValidateScopes: what Development hosts turn on
using (ServiceProvider provider = services.BuildServiceProvider(new ServiceProviderOptions { ValidateScopes = true }))
{
    using IServiceScope scope = provider.CreateScope();
    Try(() => scope.ServiceProvider.GetRequiredService<Cache>());
    // InvalidOperationException: Cannot consume scoped service 'RequestData' from singleton 'Cache'.
    Try(() => provider.GetRequiredService<RequestData>());
    // InvalidOperationException: Cannot resolve scoped service 'RequestData' from root provider.
}

static void Try(Action action)
{
    try { action(); }
    catch (Exception ex) { Console.WriteLine($"{ex.GetType().Name}: {ex.Message}"); }
}

class RequestData { }
class Cache(RequestData data) { public RequestData Data { get; } = data; }
```

| `ServiceProviderOptions` | Checks | Default |
|---|---|---|
| `ValidateScopes` | No scoped service from the root provider; none injected into a singleton | `false`. The hosts (`Host.CreateApplicationBuilder`, `WebApplication.CreateBuilder`) set it in `Development` |
| `ValidateOnBuild` | Every registration can be constructed, checked at `Build()` instead of first use | Same as above |

So a captive dependency throws in `Development` and silently works wrong in `Production`. Test in `Development`.

## Disposal

The container disposes the `IDisposable` services it created, with their scope (scoped, transient) or with the root provider (singletons). Details and a run: [DI registration](0010_di_registration_and_keyed_services.md#disposal).

## In ASP.NET Core

| Fact | Detail |
|---|---|
| One scope per HTTP request | Scoped services are the same instance for the whole request, new for the next one. Disposed when the request ends |
| `HttpContext.RequestServices` | The request's scoped `IServiceProvider` |
| Scoped service at startup | No request, so no scope: `using IServiceScope scope = app.Services.CreateScope();` after `Build()` |
| Middleware | Created once for the app. Scoped and transient services go in `InvokeAsync(HttpContext context, IMyScoped s)`, not the constructor |
| Minimal API handlers, controller actions | A parameter of a registered service type is injected. `[FromServices]` is optional. See [parameter binding](../asp_net_core/0003_minimal_api_routes_and_binding.md#parameter-binding) |
| Blazor | `@inject`; scoped means per circuit in Interactive Server. See [components](../asp_net_core/0009_blazor_components.md#injecting-services-inject) |

A scoped service in a middleware constructor, run from a file-based web app:

| Environment | Result |
|---|---|
| `Development` | Startup fails: `Cannot resolve scoped service 'RequestId' from root provider.` |
| `Production` | Starts. Every request sees the same instance (id 1 on three requests): a captive dependency |

## Questions

> [!question]
> What are the three lifetimes, and how many instances does each give?

> [!answer]-
> Transient: a new one each time it is requested. Scoped: one per scope (per HTTP request in ASP.NET Core). Singleton: one for the container, created on first request or passed in at registration.

> [!question]
> What is a captive dependency?

> [!answer]-
> A longer-lived service holding a shorter-lived one, for example a singleton that takes a scoped service in its constructor. The scoped instance then lives as long as the singleton.

> [!question]
> A singleton takes a scoped service in its constructor. What happens in `Development` and in `Production`?

> [!answer]-
> `Development`: scope validation throws `Cannot consume scoped service ... from singleton ...`. `Production`: no validation, so it works but captures one scoped instance forever.

> [!question]
> Where do scoped services go in ASP.NET Core middleware?

> [!answer]-
> In the `InvokeAsync` (or `Invoke`) parameters. Middleware is created once, so a scoped service in its constructor is captive. In `Development` startup fails with `Cannot resolve scoped service ... from root provider`.

> [!question]
> Which kind of injection does the built-in container not do for ordinary classes?

> [!answer]-
> Property injection. Only Blazor components get properties set (`[Inject]`, `@inject`).

## Sources

- [Dependency injection in .NET](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/overview) (concepts, scope validation, `IServiceScopeFactory` in hosted services)
- [Service lifetimes](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/service-lifetimes) (definitions; do not resolve scoped from singletons; `AddDbContext` scoped)
- [DI guidelines](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/guidelines) (service locator)
- [`ServiceProviderOptions`](https://learn.microsoft.com/en-us/dotnet/api/microsoft.extensions.dependencyinjection.serviceprovideroptions?view=net-10.0-pp) (`ValidateScopes`, `ValidateOnBuild`)
- [Dependency injection in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/dependency-injection?view=aspnetcore-10.0) (middleware and `InvokeAsync`, resolve at startup, `RequestServices`)
- Price (2025), *Tools and Skills for .NET 10*, ch. 10: DI and IoC pp. 385–387; constructor, property, method injection pp. 387–391; lifetimes pp. 391–392; best practices p. 394; scopes in `GenericHostApp` pp. 398–400; dependency graphs p. 406; ASP.NET Core special cases pp. 406–409.
- Every snippet run on .NET SDK 10.0.115, runtime 10.0.15, `Microsoft.Extensions.DependencyInjection` 10.0.15, Linux x64. Error messages and the middleware table are real output. Both hosts turning on `ValidateScopes` and `ValidateOnBuild` in `Development` (and not in `Production`) was checked by running.
