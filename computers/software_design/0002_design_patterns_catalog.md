# Design Patterns Catalog

The 23 Gang of Four (GoF) patterns: intent, when to use, and where .NET already uses them. C# sketches of the common ones are in [Design Patterns in C#](0003_design_patterns_in_csharp.md).

## What a pattern is

A named, reusable solution to a recurring design problem. It is a template, not finished code. The names give a team a shared vocabulary.

Source: *Design Patterns: Elements of Reusable Object-Oriented Software*, Gamma, Helm, Johnson, Vlissides ("Gang of Four"), 1994. Two principles from its introduction run through the catalogue:

- "Program to an interface, not an implementation."
- "Favor object composition over class inheritance." ([Composition over inheritance](0001_design_principles.md#composition-over-inheritance))

| Kind | About | Count |
|---|---|---|
| Creational | How objects are created | 5 |
| Structural | How classes and objects are composed into larger structures | 7 |
| Behavioural | How objects communicate and share responsibilities | 11 |

Do not force a pattern onto a problem. A pattern answers a problem you have, not one you might have ([YAGNI](0001_design_principles.md#kiss-and-yagni)).

## Creational

| Pattern | Intent | Use when | In .NET |
|---|---|---|---|
| **Singleton** | One instance, one global access point | Exactly one shared object is needed (config, cache) | Prefer a DI singleton: `AddSingleton<T>()` |
| **Factory Method** | A method creates the object; subclasses decide which class | The caller should not know the concrete type | `DbProviderFactory.CreateConnection()`; `WebRequest.Create(uri)` returned `HttpWebRequest` (now obsolete) |
| **Abstract Factory** | Create families of related objects without naming concrete classes | Objects must match each other (same provider, same theme) | `DbProviderFactory`: `CreateConnection`, `CreateCommand`, `CreateParameter` for one provider |
| **Builder** | Build a complex object step by step, apart from its representation | Many optional parts; avoid long constructors | `WebApplication.CreateBuilder()` → `Build()`; `UriBuilder`; `StringBuilder` |
| **Prototype** | Create objects by copying an existing one | Copying is cheaper or simpler than building | `ICloneable.Clone()`; record `with` expressions |

`ICloneable` does not say whether the copy is deep or shallow. Microsoft recommends not implementing it in public APIs.

## Structural

| Pattern | Intent | Use when | In .NET |
|---|---|---|---|
| **Adapter** (Wrapper) | Convert one interface into the one a client expects | Reusing a class whose interface does not fit | COM interop's Runtime Callable Wrapper (RCW) |
| **Bridge** | Split an abstraction from its implementation so both vary | Two independent dimensions of variation | — |
| **Composite** | Treat single objects and trees of objects the same way | Part-whole hierarchies | `FileSystemInfo` → `FileInfo` (leaf), `DirectoryInfo` (holds more) |
| **Decorator** | Add behaviour by wrapping an object with the same interface | Add features per object, at run time, in any combination | `BufferedStream`, `GZipStream`, `CryptoStream` wrap another `Stream` |
| **Facade** | One simple interface over a complex subsystem | Callers need the common case only | `File.ReadAllText` hides `FileStream` and `StreamReader` |
| **Flyweight** | Share many fine-grained objects instead of duplicating them | Huge numbers of equal, immutable objects | `string.Intern` |
| **Proxy** | A stand-in that controls access to the real object | Lazy loading, remote calls, access checks | EF Core lazy-loading proxies; `System.Reflection.DispatchProxy` |

Adapter vs Decorator: an adapter **changes** the interface; a decorator **keeps** it and adds behaviour.

## Behavioural

| Pattern | Intent | Use when | In .NET |
|---|---|---|---|
| **Chain of Responsibility** | Pass a request along a chain; each handler handles it or passes it on | Several handlers, decided at run time | ASP.NET Core middleware; `DelegatingHandler` for `HttpClient` |
| **Command** | Wrap a request in an object | Queue, log, or undo operations | `System.Windows.Input.ICommand` |
| **Interpreter** | Represent a grammar and evaluate sentences in it | A small language to evaluate | — |
| **Iterator** | Walk a collection without exposing its structure | Any sequence | `IEnumerable<T>`/`IEnumerator<T>`, `foreach`, `yield return` |
| **Mediator** | Objects talk through a mediator, not to each other | Many-to-many coupling between objects | MediatR's `IMediator` (third-party package) |
| **Memento** | Capture and restore an object's state without breaking encapsulation | Undo, snapshots | — |
| **Observer** | When one object changes, notify its dependents | One-to-many change notification | `event`; `IObservable<T>`/`IObserver<T>`; `INotifyPropertyChanged` |
| **State** | An object changes behaviour when its internal state changes | Many `if (state == ...)` branches | — |
| **Strategy** | A family of interchangeable algorithms | Callers choose the algorithm | `IComparer<T>` and `Comparison<T>` in `Array.Sort`, `List<T>.Sort` |
| **Template Method** | Base class fixes the algorithm's steps; subclasses fill some in | Same process, varying steps | `Stream.ReadByte()` calls your `Read` override |
| **Visitor** | Add operations to an object structure without changing its classes | Many operations over a stable class hierarchy | `ExpressionVisitor` for expression trees |

Strategy vs Template Method: Strategy swaps the **whole** algorithm by **delegation** (pass an object). Template Method varies **steps** by **inheritance** (override methods).

"—": no .NET type checked for this page. The book's examples for these rows are wrong or unclear (see below).

## The book's .NET examples: corrections

| Book (Tables 17.1–17.3) | Problem | Use instead |
|---|---|---|
| Singleton: `SqlConnection` "for connection pooling" | You create a new `SqlConnection` per use and close it. The **pooler** reuses physical connections. `SqlConnection` is also in the `Microsoft.Data.SqlClient` package, not the base class library | DI singleton, `Lazy<T>` |
| Factory Method: `WebClient` | `WebClient` is not a factory. Both it and `WebRequest.Create` are obsolete since .NET 6 (`SYSLIB0014`) | `DbProviderFactory.CreateConnection()` |
| Builder: `WebHostBuilder` | Obsolete in .NET 10 (`ASPDEPR004`) | `WebApplicationBuilder`, `HostApplicationBuilder` |
| Adapter: `StreamAdapter` (BCL) | No such type in the .NET API reference | RCW |
| Decorator: `Stream` (`FileStream`, `MemoryStream`) | Those are the wrapped components. The decorators are the streams that wrap a stream | `BufferedStream`, `GZipStream`, `CryptoStream` |
| State: `StateServerMode` in ASP.NET | Real name `SessionStateMode.StateServer`, in .NET Framework's `System.Web`. A session storage setting, not the State pattern | — |
| Template Method: `Task`/`Task<TResult>` | Misleading for users: the overridable steps (such as `InnerInvoke`) are `internal`, for the runtime's own subclasses. Your code can override only `Dispose(bool)` | `Stream` |
| Behavioural list has 10 patterns | GoF has 11. Interpreter is missing | — |

## Questions

> [!question]
> Name the three kinds of GoF patterns and what each is about.

> [!answer]-
> Creational (how objects are created), structural (how classes and objects are composed), behavioural (how objects communicate and share responsibilities).

> [!question]
> What is the Strategy pattern? Give a .NET example.

> [!answer]-
> A family of interchangeable algorithms; the caller picks one. `Array.Sort` and `List<T>.Sort` take an `IComparer<T>` or `Comparison<T>` that decides the order.

> [!question]
> Adapter and Decorator both wrap an object. What is the difference?

> [!answer]-
> An adapter changes the interface to the one the client expects. A decorator keeps the same interface and adds behaviour.

> [!question]
> Strategy vs Template Method?

> [!answer]-
> Strategy swaps the whole algorithm by delegation (pass an object). Template Method fixes the algorithm in a base class and lets subclasses override steps (inheritance).

> [!question]
> Why is `BufferedStream` a decorator, but `FileStream` is not?

> [!answer]-
> `BufferedStream` is a `Stream` that wraps another `Stream` and adds buffering. `FileStream` is a concrete stream; it is what gets wrapped.

> [!question]
> Why does Microsoft recommend not implementing `ICloneable` in public APIs?

> [!answer]-
> It does not say whether `Clone` makes a deep or shallow copy, so callers cannot rely on what they get.

## Sources

- [Design Patterns (book)](https://en.wikipedia.org/wiki/Design_Patterns) (authors, 1994, the 23 patterns by category, the two principles)
- [Discover the Design Patterns You're Already Using in the .NET Framework](https://learn.microsoft.com/en-us/archive/msdn-magazine/2005/july/discovering-the-design-patterns-you-re-already-using-in-net), Rob Pierry, MSDN Magazine, 2005 (Observer via events, Iterator, Decorator via `BufferedStream`/`CryptoStream`, Adapter via RCW, Factory via `WebRequest.Create`, Strategy via `IComparer`, Template Method; Strategy vs Template Method; Adapter vs Decorator)
- [SQL Server connection pooling](https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/sql-server-connection-pooling) (pooler owns physical connections; always close connections; `Microsoft.Data.SqlClient`)
- [SYSLIB0014](https://learn.microsoft.com/en-us/dotnet/fundamentals/syslib-diagnostics/syslib0014) (`WebRequest`, `WebClient` obsolete since .NET 6)
- [WebHostBuilder, IWebHost, and WebHost are obsolete](https://learn.microsoft.com/en-us/aspnet/core/breaking-changes/10/webhostbuilder-deprecated) (.NET 10, `ASPDEPR004`)
- [ICloneable](https://learn.microsoft.com/en-us/dotnet/api/system.icloneable) (deep vs shallow unspecified; not for public APIs)
- [BufferedStream](https://learn.microsoft.com/en-us/dotnet/api/system.io.bufferedstream) ("Adds a buffering layer to read and write operations on another stream")
- [.NET API browser](https://learn.microsoft.com/en-us/dotnet/api/) searched for `StreamAdapter` (0 results) and `StateServer` (`System.Web.SessionState.SessionStateMode.StateServer` only)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 17: design patterns pp. 660–663 (Tables 17.1–17.3), creational p. 663, structural p. 666, behavioural p. 669; exercise 17.3 p. 683.
- Checked by running on .NET SDK 10.0.115, Linux x64: `WebRequest.Create` returns `HttpWebRequest` with warning `SYSLIB0014`; reflection lists `Task`'s declared virtual methods: `protected Dispose(bool)` plus internal ones such as `InnerInvoke`; `Stream.ReadByte` calls an overridden `Read`; `string.Intern` returns the literal's instance; `ICommand` is in `System.ObjectModel`.
