# Design Patterns in C#

Small C# sketches of seven common patterns. Intent and the full list of 23 are in the [catalog](0002_design_patterns_catalog.md).

| Pattern | Kind | Roles in the sketch |
|---|---|---|
| Singleton | Creational | `Settings` |
| Builder | Creational | Builder `UserProfileBuilder`, product `UserProfile` |
| Adapter | Structural | Target `ITextProcessor`, adaptee `AdvancedTextAnalytics`, adapter `TextAnalyticsAdapter` |
| Decorator | Structural | Component `INotifier`, decorator `LoggingNotifier` |
| Strategy | Behavioural | Context `Array.Sort`, strategy the comparer |
| Template Method | Behavioural | Template `CookingRecipe.CookMeal`, steps `Prepare`/`Cook` |
| Observer | Behavioural | Subject `Stock`, observers the event handlers |

## Singleton

Classic form: private constructor, static instance. `Lazy<T>` makes creation lazy and thread-safe:

```csharp
Console.WriteLine(ReferenceEquals(Settings.Instance, Settings.Instance)); // True

public sealed class Settings
{
    // Lazy<T> is thread-safe by default (ExecutionAndPublication).
    private static readonly Lazy<Settings> s_lazy = new(() => new Settings());
    public static Settings Instance => s_lazy.Value;
    private Settings() { }
}
```

The better way in .NET: an ordinary class, registered as a singleton in the DI container. One instance per container, a public constructor, and tests can swap it.

```csharp
#:package Microsoft.Extensions.DependencyInjection@10.0.15
using Microsoft.Extensions.DependencyInjection;

var services = new ServiceCollection();
services.AddSingleton<ISettings, Settings>();
using var provider = services.BuildServiceProvider();
Console.WriteLine(ReferenceEquals(
    provider.GetRequiredService<ISettings>(),
    provider.GetRequiredService<ISettings>())); // True

interface ISettings { }
class Settings : ISettings { }
```

| | Static singleton | DI singleton |
|---|---|---|
| Callers | Reach for `Settings.Instance` (hidden dependency) | Get `ISettings` through the constructor |
| Tests | Hard to replace | Register a fake |
| Count | One per process | One per container |

Microsoft: "If the app requires singleton behavior, allow the service container to manage the service's lifetime. Don't implement the singleton design pattern and provide code to dispose of the singleton." Either way, a singleton must be thread-safe.

Lifetimes: [Dependency Injection](../languages/c_sharp/packages/0009_dependency_injection.md).

## Builder

The book's builder returns its one internal object from `Build()`. Every "built" object is the same instance:

```csharp
var builder = new UserProfileBuilder().SetFirstName("John").SetAge(30);
UserProfile a = builder.Build();
UserProfile b = builder.SetFirstName("Jane").Build();
Console.WriteLine(ReferenceEquals(a, b)); // True
Console.WriteLine(a.FirstName);           // Jane: the first "built" object changed

class UserProfile { public string? FirstName { get; set; } public int Age { get; set; } }

class UserProfileBuilder
{
    private readonly UserProfile _userProfile = new();
    public UserProfileBuilder SetFirstName(string firstName) { _userProfile.FirstName = firstName; return this; }
    public UserProfileBuilder SetAge(int age) { _userProfile.Age = age; return this; }
    public UserProfile Build() => _userProfile;
}
```

Fix: collect the parts, then create a new, immutable product in `Build()` and validate there.

```csharp
var builder = new UserProfileBuilder().WithName("John").WithAge(30);
UserProfile john = builder.Build();
UserProfile jane = builder.WithName("Jane").Build();
Console.WriteLine(john); // UserProfile { Name = John, Age = 30 }
Console.WriteLine(jane); // UserProfile { Name = Jane, Age = 30 }
new UserProfileBuilder().WithAge(30).Build(); // InvalidOperationException: Name is required

record UserProfile(string Name, int Age);

class UserProfileBuilder
{
    private string? _name;
    private int _age;
    public UserProfileBuilder WithName(string name) { _name = name; return this; }
    public UserProfileBuilder WithAge(int age) { _age = age; return this; }
    public UserProfile Build() =>
        new(_name ?? throw new InvalidOperationException("Name is required"), _age);
}
```

- Methods that `return this` give a **fluent interface**: calls chain.
- GoF's Builder also has a **Director** that runs the steps, and one process can build **different representations**. This fluent form has neither. It is the common modern variant.
- For a few optional values, C# often needs no builder: `required` properties ([Classes and Fields](../languages/c_sharp/language/0007_classes_and_fields.md)), `init` properties, or a record with `with` ([Properties and Records](../languages/c_sharp/language/0009_properties_and_records.md)).

## Adapter

```csharp
ITextProcessor[] processors = [new TextProcessor(), new TextAnalyticsAdapter(new AdvancedTextAnalytics())];
foreach (var p in processors) p.ProcessText("hi");
// Processing: hi
// Complexity of: hi
// Key phrases in: hi

interface ITextProcessor { void ProcessText(string text); }                      // target
class TextProcessor : ITextProcessor { public void ProcessText(string text) => Console.WriteLine($"Processing: {text}"); }

class AdvancedTextAnalytics                                                      // adaptee: different interface
{
    public void AnalyzeComplexity(string text) => Console.WriteLine($"Complexity of: {text}");
    public void FindKeyPhrases(string text) => Console.WriteLine($"Key phrases in: {text}");
}

class TextAnalyticsAdapter(AdvancedTextAnalytics analytics) : ITextProcessor     // adapter
{
    public void ProcessText(string text)
    {
        analytics.AnalyzeComplexity(text);
        analytics.FindKeyPhrases(text);
    }
}
```

## Decorator

Each wrapper has the same type as what it wraps, so wrappers stack in any order.

```csharp
using System.IO.Compression;

var file = new MemoryStream();
using (Stream s = new BufferedStream(new GZipStream(file, CompressionMode.Compress, leaveOpen: true)))
    s.Write(new byte[1000]);    // 1000 zero bytes, buffered then compressed
Console.WriteLine(file.Length); // 35

INotifier n = new LoggingNotifier(new EmailNotifier());
n.Send("hi"); // log: sending / email: hi

interface INotifier { void Send(string message); }
class EmailNotifier : INotifier { public void Send(string message) => Console.WriteLine($"email: {message}"); }
class LoggingNotifier(INotifier inner) : INotifier
{
    public void Send(string message) { Console.Write("log: sending / "); inner.Send(message); }
}
```

Streams: [Streams and Compression](../languages/c_sharp/standard_library/0008_streams_and_compression.md).

## Strategy

```csharp
string[] names = ["bob", "Alice", "carol"];
Array.Sort(names, StringComparer.Ordinal);                 // strategy: ordinal comparison
Console.WriteLine(string.Join(" ", names));                // Alice bob carol
Array.Sort(names, (x, y) => y.Length.CompareTo(x.Length)); // strategy: a lambda
Console.WriteLine(string.Join(" ", names));                // Alice carol bob
```

`Array.Sort` does not change. The comparison is passed in. In C#, a strategy is often just a delegate (`Comparison<T>`, `Func<...>`) instead of a class.

## Template Method

```csharp
CookingRecipe[] recipes = [new PastaRecipe(), new SaladRecipe()];
foreach (var r in recipes) r.CookMeal();
// Boil water. Cook pasta. Serve.
// Chop vegetables. Add dressing. Serve.

abstract class CookingRecipe
{
    // Template method: fixed order; subclasses fill in the steps.
    public void CookMeal() { Prepare(); Cook(); Console.WriteLine("Serve."); }
    protected abstract void Prepare();
    protected abstract void Cook();
}

class PastaRecipe : CookingRecipe
{
    protected override void Prepare() => Console.Write("Boil water. ");
    protected override void Cook() => Console.Write("Cook pasta. ");
}

class SaladRecipe : CookingRecipe
{
    protected override void Prepare() => Console.Write("Chop vegetables. ");
    protected override void Cook() => Console.Write("Add dressing. ");
}
```

`CookMeal` is not `virtual`, so subclasses cannot change the order. `protected` keeps the steps out of callers' reach.

## Observer

C# builds Observer into the language with `event` ([Generics, Delegates, and Events](../languages/c_sharp/language/0011_generics_delegates_events.md)).

```csharp
var stock = new Stock();
stock.PriceChanged += (_, price) => Console.WriteLine($"display: {price}");
stock.PriceChanged += (_, price) => { if (price > 100) Console.WriteLine("alert!"); };
stock.Price = 120; // display: 120 / alert!

class Stock
{
    public event EventHandler<decimal>? PriceChanged; // subject knows no concrete observer
    public decimal Price { get; set { field = value; PriceChanged?.Invoke(this, value); } }
}
```

`field` is the C# 14 `field` keyword ([Properties and Records](../languages/c_sharp/language/0009_properties_and_records.md)).

## Questions

> [!question]
> The Singleton is often written as a class with a private constructor and a static `Instance`. What is a better way in .NET?

> [!answer]-
> Write an ordinary class and register it with `AddSingleton` in the DI container. Callers get it through the constructor, and tests can register a fake. If a static singleton is needed, use `Lazy<T>` for lazy, thread-safe creation.

> [!question]
> What goes wrong when `Build()` returns the builder's single internal object?

> [!answer]-
> Every call returns the same instance, so later builder calls change objects already "built". Create a new (ideally immutable) object in `Build()`.

> [!question]
> What does GoF's Builder have that a fluent builder usually lacks?

> [!answer]-
> A Director that runs the build steps, and the ability for one process to build different representations.

> [!question]
> In the Template Method sketch, why is `CookMeal` not `virtual`?

> [!answer]-
> The base class fixes the order of the steps. Subclasses may only override the steps (`Prepare`, `Cook`), not the algorithm.

## Sources

- [Implementing the Singleton Pattern in C#](https://csharpindepth.com/articles/Singleton), Jon Skeet (thread-safe versions; `Lazy<T>` version)
- [Builder pattern](https://en.wikipedia.org/wiki/Builder_pattern) (GoF intent; Director, Builder, ConcreteBuilder, Product)
- [Discover the Design Patterns You're Already Using in the .NET Framework](https://learn.microsoft.com/en-us/archive/msdn-magazine/2005/july/discovering-the-design-patterns-you-re-already-using-in-net) (Decorator via streams, Strategy via `IComparer`, Observer via events)
- [Service lifetimes](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/service-lifetimes) (singleton created on first request; let the container manage singleton behaviour, don't implement the pattern; must be thread-safe)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 17: Builder pp. 663–666, Adapter pp. 666–669, Template Method pp. 669–671; exercise 17.3 questions 3–4 p. 683.
- All snippets run on .NET SDK 10.0.115, Linux x64, package `Microsoft.Extensions.DependencyInjection` 10.0.15. Output is real.
