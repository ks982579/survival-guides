# DI Registration and Keyed Services

The ways to register a service, multiple implementations, `TryAdd`, grouping registrations, disposal, keyed services (.NET 8+), and the exceptions the container throws. Lifetimes and scopes are in [dependency injection](0009_dependency_injection.md).

## Registration methods

`{LIFETIME}` is `Transient`, `Scoped`, or `Singleton`.

| Method | Container disposes it | Several implementations of one service | Pass constructor arguments |
|---|---|---|---|
| `Add{LIFETIME}<IMyDep, MyDep>()` | Yes | Yes | No |
| `Add{LIFETIME}<IMyDep>(sp => new MyDep(99))` | Yes | Yes | Yes |
| `Add{LIFETIME}<MyDep>()` | Yes | No | No |
| `AddSingleton<IMyDep>(new MyDep(99))` | No | Yes | Yes |
| `AddSingleton(new MyDep(99))` | No | No | Yes |

- `AddSingleton<MyDep>()` is the same as `AddSingleton<MyDep, MyDep>()`. So the forms without a separate service type cannot register different implementation types for one service.
- Only singletons take a ready-made instance. You created it, so you dispose it.
- The factory `sp => ...` gets the `IServiceProvider`, so it can resolve other services: `sp => new MyDep(sp.GetRequiredService<IClock>())`.
- `IServiceCollection` is a list of `ServiceDescriptor`s. `services.Add(new ServiceDescriptor(typeof(IMyDep), typeof(MyDep), ServiceLifetime.Scoped))` is what the `Add...` methods do. `Add` needs an `IServiceCollection` variable (like `builder.Services`): on a `ServiceCollection` variable it gives `error CS1061`, because `ServiceCollection` implements it explicitly.

## Multiple implementations

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.15
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions; // TryAdd...

ServiceCollection services = new();
services.AddSingleton<IGreeter, English>();
services.AddSingleton<IGreeter, French>();
services.TryAddSingleton<IGreeter, English>(); // no-op: IGreeter is already registered
services.AddSingleton<Greeters>();
using ServiceProvider sp = services.BuildServiceProvider();

Console.WriteLine(sp.GetRequiredService<IGreeter>().Hello()); // Bonjour
Console.WriteLine(string.Join(", ", sp.GetServices<IGreeter>().Select(g => g.Hello()))); // Hello, Bonjour
Console.WriteLine(sp.GetRequiredService<Greeters>().Count);    // 2
Console.WriteLine(services.Count);                             // 3

interface IGreeter { string Hello(); }
class English : IGreeter { public string Hello() => "Hello"; }
class French : IGreeter { public string Hello() => "Bonjour"; }
class Greeters(IEnumerable<IGreeter> all) { public int Count => all.Count(); }
```

| You ask for | You get |
|---|---|
| `IGreeter` | The **last** registration. No exception |
| `IEnumerable<IGreeter>` (parameter) or `GetServices<IGreeter>()` | All of them, in registration order |

| Method (namespace `Microsoft.Extensions.DependencyInjection.Extensions`) | Adds only if |
|---|---|
| `TryAdd{LIFETIME}<IGreeter, English>()` | No registration for `IGreeter` exists yet. Otherwise does nothing, silently |
| `TryAddEnumerable(ServiceDescriptor.Singleton<IGreeter, English>())` | `IGreeter` has no `English` registration yet. For libraries that must not add duplicates |

Same namespace: `services.Replace(ServiceDescriptor.Singleton<IGreeter, German>())` removes the **first** `IGreeter` registration and adds `German`: `English, French` becomes `French, German`. `services.RemoveAll<IGreeter>()` removes all of them. Tests use both to swap services: [integration testing](../tooling/0012_integration_testing_aspnet_core.md).

Registration order matters only for several implementations of the same service.

## Grouping registrations

Put a feature's registrations in one extension method, like the framework's `AddControllers` or `AddRazorComponents`:

```csharp
namespace Microsoft.Extensions.DependencyInjection; // convention: callers need no extra using

public static class NorthwindServiceCollectionExtensions
{
    public static IServiceCollection AddNorthwindFeatures(this IServiceCollection services)
    {
        services.AddScoped<IShoppingCart, InMemoryShoppingCart>();
        services.AddScoped<ICustomerAccount, CustomerAccount>();
        return services; // allows chaining
    }
}
```

`Program.cs`: `builder.Services.AddNorthwindFeatures();`.

## Disposal

The container disposes the `IDisposable` services **it created**.

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.15
using Microsoft.Extensions.DependencyInjection;

ServiceCollection services = new();
services.AddSingleton<SingletonDep>();
services.AddScoped<ScopedDep>();
services.AddTransient<TransientDep>();
services.AddSingleton(new InstanceDep());                 // you created it: container does not dispose it
services.AddSingleton<FactoryDep>(sp => new FactoryDep()); // factory: container disposes it

ServiceProvider root = services.BuildServiceProvider();
root.GetRequiredService<InstanceDep>();
root.GetRequiredService<FactoryDep>();
using (IServiceScope scope = root.CreateScope())
{
    scope.ServiceProvider.GetRequiredService<SingletonDep>();
    scope.ServiceProvider.GetRequiredService<ScopedDep>();
    scope.ServiceProvider.GetRequiredService<TransientDep>();
    Console.WriteLine("-- end of scope");
}
Console.WriteLine("-- disposing root");
root.Dispose();

class Dep : IDisposable { public void Dispose() => Console.WriteLine($"Dispose {GetType().Name}"); }
class SingletonDep : Dep { }
class ScopedDep : Dep { }
class TransientDep : Dep { }
class InstanceDep : Dep { }
class FactoryDep : Dep { }
```

```
-- end of scope
Dispose TransientDep
Dispose ScopedDep
-- disposing root
Dispose SingletonDep
Dispose FactoryDep
```

- Scoped and transient services: disposed with their scope. Singletons: with the root provider.
- `InstanceDep` is never disposed: you created it, you dispose it.
- Never dispose a service you resolved. Other services may still use it.
- A disposable transient resolved from the **root** provider is kept until the root is disposed. Resolving three from the root disposed none of them until `root.Dispose()`. In a long-running app that is a memory leak: resolve from a scope.

## Keyed services (.NET 8+)

A key picks one of several implementations of the same service. The key can be any `object` with a correct `Equals`; strings and enums are common.

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.15
using Microsoft.Extensions.DependencyInjection;

ServiceCollection services = new();
services.AddKeyedSingleton<ICache, BigCache>("big");
services.AddKeyedSingleton<ICache, SmallCache>("small");
services.AddSingleton<BigCacheConsumer>();
ServiceProvider sp = services.BuildServiceProvider();

Console.WriteLine(sp.GetRequiredService<BigCacheConsumer>().CacheName);        // BigCache
Console.WriteLine(sp.GetRequiredKeyedService<ICache>("small").GetType().Name); // SmallCache
Console.WriteLine(sp.GetService<ICache>()?.GetType().Name ?? "null");          // null
Console.WriteLine(sp is IKeyedServiceProvider);                                // True
Console.WriteLine(sp.GetService<IKeyedServiceProvider>()?.ToString() ?? "null"); // null
try { sp.GetRequiredKeyedService<ICache>("huge"); }
catch (Exception ex) { Console.WriteLine($"{ex.GetType().Name}: {ex.Message}"); }
// InvalidOperationException: No keyed service for type 'ICache' using key type 'System.String' has been registered.

interface ICache { }
class BigCache : ICache { }
class SmallCache : ICache { }
class BigCacheConsumer([FromKeyedServices("big")] ICache cache)
{
    public string CacheName => cache.GetType().Name;
}
```

| Register | Resolve |
|---|---|
| `AddKeyedSingleton`, `AddKeyedScoped`, `AddKeyedTransient` | `[FromKeyedServices("big")]` on a constructor parameter, Minimal API parameter, action parameter, or middleware `Invoke` parameter |
| | `provider.GetRequiredKeyedService<ICache>("small")` (extension method on `IServiceProvider`) |
| | Blazor: `[Inject(Key = "big")] public ICache? Cache { get; set; }` |

- A keyed registration is invisible to a plain `GetService<ICache>()`: it returned `null` above.
- The provider implements `IKeyedServiceProvider`, but the interface is not registered as a service. A constructor that asks for `IKeyedServiceProvider` fails: `Unable to resolve service for type 'Microsoft.Extensions.DependencyInjection.IKeyedServiceProvider' while attempting to activate ...`. Prefer `[FromKeyedServices]`.
- `KeyedService.AnyKey` registers a fallback for any key. `.NET 10`: `GetKeyedService<T>(KeyedService.AnyKey)` (singular) throws `InvalidOperationException`; `GetKeyedServices<T>(KeyedService.AnyKey)` lists the services registered with a specific key.

## When resolution throws

| Problem | Exception and message (real output) | When |
|---|---|---|
| Service not registered | `InvalidOperationException: No service for type 'IGreeter' has been registered.` | `GetRequiredService` |
| A constructor parameter not registered | `InvalidOperationException: Unable to resolve service for type 'IGreeter' while attempting to activate 'Consumer'.` | Resolve. At `Build()` with `ValidateOnBuild` |
| Circular dependency | `InvalidOperationException: A circular dependency was detected for the service of type 'A'.` then `A -> B -> A` | Resolve |
| Implementation does not implement the service (non-generic `AddSingleton(typeof(IGreeter), typeof(Plain))`) | `ArgumentException: Implementation type 'Plain' can't be converted to service type 'IGreeter'` | Resolve, not registration or `Build()` |
| Same, generic `AddSingleton<IGreeter, Plain>()` | `error CS0311` at compile time | Compile |
| Two constructors with all parameters resolvable, same count | `InvalidOperationException: Unable to activate type 'Two'. The following constructors are ambiguous:` | Resolve |
| Scoped service in a singleton, or from the root | See [scope validation](0009_dependency_injection.md#captive-dependencies-and-scope-validation) | With `ValidateScopes` |

`ValidateOnBuild = true` moves the first kind to `Build()`: `AggregateException: Some services are not able to be constructed (Error while validating the service descriptor 'ServiceType: Consumer Lifetime: Transient ImplementationType: Consumer': Unable to resolve service ...)`.

Constructor selection: the container uses the public constructor with the **most** parameters that it can all resolve.

## Questions

> [!question]
> `IGreeter` is registered twice, first `English`, then `French`. What does a constructor parameter `IGreeter` get? And `IEnumerable<IGreeter>`?

> [!answer]-
> `IGreeter`: the last one, `French`. No exception. `IEnumerable<IGreeter>`: both, in registration order.

> [!question]
> What does `TryAddSingleton<IGreeter, English>()` do when `IGreeter` is already registered?

> [!answer]-
> Nothing. It adds only if there is no registration for `IGreeter` yet. It does not throw.

> [!question]
> Which registrations does the container dispose?

> [!answer]-
> The ones it creates: from a type or a factory. Not an instance you passed in, such as `AddSingleton(new X())`. Scoped and transient ones go with their scope, singletons with the root provider.

> [!question]
> Why is resolving a disposable transient from the root provider a problem?

> [!answer]-
> The root keeps it until the root is disposed, usually at shutdown. Repeated resolves pile up: a memory leak. Resolve from a scope.

> [!question]
> Two keyed implementations of `ICache` are registered as `"big"` and `"small"`. How does a class ask for the big one?

> [!answer]-
> A constructor parameter `[FromKeyedServices("big")] ICache cache`. Or `provider.GetRequiredKeyedService<ICache>("big")`.

> [!question]
> Can a class inject `IKeyedServiceProvider`?

> [!answer]-
> No. The provider implements it, but it is not registered as a service, so resolving the class throws `Unable to resolve service for type '...IKeyedServiceProvider'`.

> [!question]
> `AddSingleton(typeof(IGreeter), typeof(Plain))` where `Plain` does not implement `IGreeter`. When does it fail?

> [!answer]-
> At resolve time: `ArgumentException: Implementation type 'Plain' can't be converted to service type 'IGreeter'`. Registration and `Build()` succeed. The generic form fails at compile time (`CS0311`).

## Sources

- [Service registration](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/service-registration) (registration methods table, last registration wins, `IEnumerable<T>`, `TryAdd`, `TryAddEnumerable`, `ServiceDescriptor`, `Add{GROUP}` convention)
- [Dependency injection in .NET: keyed services, constructor selection rules](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/overview) (`FromKeyedServices`, any `object` key, `KeyedService.AnyKey`, .NET 10 `AnyKey` change)
- [Dependency injection in ASP.NET Core: keyed services](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/dependency-injection?view=aspnetcore-10.0) (Minimal APIs, `[Inject(Key = ...)]`, middleware; extension methods in the `Microsoft.Extensions.DependencyInjection` namespace; disposal of instances you create)
- [DI guidelines](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/guidelines) (disposal, transient disposables captured by the root)
- Price (2025), *Tools and Skills for .NET 10*, ch. 10: keyed services pp. 392–393; exceptions p. 393; registration methods, Table 10.3 pp. 404–405; `IEnumerable<T>` and `TryAdd` p. 405; disposing services p. 406; extension methods p. 407.
- Every snippet run on .NET SDK 10.0.115, runtime 10.0.15, `Microsoft.Extensions.DependencyInjection` 10.0.15, Linux x64. All messages in the exceptions table are real output. `Replace` and `RemoveAll` checked by running.
