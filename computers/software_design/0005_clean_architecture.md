# Clean Architecture

Robert C. Martin's ("Uncle Bob") Clean Architecture: the layers, the dependency rule, and how it maps to .NET projects. Other styles are in [Software Architecture](0004_software_architecture.md).

## Goal

Keep business rules independent of everything that is a detail. Martin lists five properties:

| Independent of | Meaning |
|---|---|
| Frameworks | Frameworks are tools you use, not a structure you must fit into |
| UI | Swap a web UI for a console UI without touching business rules |
| Database | Swap SQL Server for something else; business rules are not bound to it |
| Any external agency | Business rules know nothing about the outside world |
| (and so) Testable | Business rules can be tested without UI, database, or web server |

Same idea, other names: Hexagonal (Ports and Adapters), Onion.

## The layers

```mermaid
flowchart LR
    FD[Frameworks and drivers<br/>ASP.NET Core, EF Core, SQL Server] --> IA[Interface adapters<br/>controllers, presenters, gateways]
    IA --> UC[Use cases<br/>application business rules]
    UC --> E[Entities<br/>enterprise business rules]
```

Arrows are source-code dependencies. From the centre out:

| Circle | Holds | In .NET |
|---|---|---|
| **Entities** | Enterprise-wide business rules | Plain C# classes (POCOs) with no framework dependencies, e.g. `User` validates its email |
| **Use cases** (interactors) | Application-specific rules; drive data to and from entities | Services or command/query handlers, e.g. `RegisterUser` |
| **Interface adapters** | Convert data between use-case format and the outside format | Controllers or endpoints, presenters (map to DTO `record`s), gateways such as repository implementations |
| **Frameworks and drivers** | Tools and glue code | ASP.NET Core, EF Core, the database |

- Martin: "There's no rule that says you must always have just these four." The circles are schematic.
- Book differs: it places EF Core and ADO.NET `SqlClient` in **interface adapters**. Martin puts the database and frameworks in the **outer** circle and keeps the SQL (gateways) in interface adapters. Microsoft puts `DbContext` in the Infrastructure project.

## The dependency rule

> Source code dependencies can only point inwards. Nothing in an inner circle can know anything at all about something in an outer circle.

- An inner layer needs something from outside (storage, email)? It declares an **interface**; an outer layer implements it. That is [dependency inversion](0000_solid_principles.md#d-dependency-inversion).
- Data crossing a boundary is simple: plain structures or DTOs. Do not pass entities or database rows across.

## Why not plain layers

| | N-layer (UI → BLL → DAL) | Clean |
|---|---|---|
| Business logic depends on | Data access | Nothing outside the core |
| Testing business logic | Often needs a test database | Fake the interfaces |
| Who defines the repository interface | The data layer | The core |

## Mapping to .NET projects

Microsoft's eShopOnWeb layout:

| Project | Holds | References |
|---|---|---|
| **ApplicationCore** | Entities, aggregates, interfaces, domain services, specifications, custom exceptions, domain events | Nothing |
| **Infrastructure** | EF Core `DbContext` and migrations, repository implementations, services like `SmtpNotifier` | ApplicationCore |
| **Web** (UI) | Controllers or endpoints, filters, middleware, views, view models, `Program.cs` | ApplicationCore. Infrastructure only to wire up DI |

`Program.cs` is the **composition root**: the only place that maps interfaces to Infrastructure types. Elsewhere, Web code must not create or call Infrastructure types directly.

Built as a solution:

```bash
dotnet new sln -n Shop
dotnet new classlib -n Shop.Core
dotnet new classlib -n Shop.Infrastructure
dotnet new web -n Shop.Web
dotnet add Shop.Infrastructure reference Shop.Core
dotnet add Shop.Web reference Shop.Core Shop.Infrastructure
dotnet sln add Shop.Core Shop.Infrastructure Shop.Web
```

`Shop.Core/Users.cs`:

```csharp
namespace Shop.Core;

// Entity: business rules only, no framework types.
public class User(string email)
{
    public string Email { get; } = email.Contains('@') ? email : throw new ArgumentException("Invalid email");
}

// Port: owned by the core, implemented outside it.
public interface IUserRepository
{
    void Add(User user);
    int Count();
}

// Use case.
public class RegisterUser(IUserRepository users)
{
    public int Execute(string email)
    {
        users.Add(new User(email));
        return users.Count();
    }
}
```

`Shop.Infrastructure/InMemoryUserRepository.cs`:

```csharp
using Shop.Core;

namespace Shop.Infrastructure;

public class InMemoryUserRepository : IUserRepository
{
    private readonly List<User> _users = [];
    public void Add(User user) => _users.Add(user);
    public int Count() => _users.Count;
}
```

`Shop.Web/Program.cs`:

```csharp
using Shop.Core;
using Shop.Infrastructure;

var builder = WebApplication.CreateBuilder(args);
// Composition root: the only place that names Infrastructure types.
builder.Services.AddSingleton<IUserRepository, InMemoryUserRepository>();
builder.Services.AddTransient<RegisterUser>();
var app = builder.Build();

app.MapPost("/users", (string email, RegisterUser register) => Results.Ok(register.Execute(email)));
app.Run();
```

```bash
curl -X POST "http://localhost:5321/users?email=ann@example.com"  # 1
curl -X POST "http://localhost:5321/users?email=bob@example.com"  # 2
```

The compiler enforces the rule, because Core has no reference to Infrastructure:

| Try | Result |
|---|---|
| Use `Shop.Infrastructure.InMemoryUserRepository` in Core | `error CS0234: The type or namespace name 'Infrastructure' does not exist in the namespace 'Shop'` |
| `dotnet add Shop.Core reference Shop.Infrastructure` | The command succeeds. Then `dotnet build` fails: `error MSB4006: There is a circular dependency in the target dependency graph` |

```mermaid
flowchart LR
    Web[Shop.Web<br/>endpoints, Program.cs] --> Core
    Infra[Shop.Infrastructure<br/>DbContext, repositories] --> Core
    Web -. composition root only .-> Infra
    Core[Shop.Core<br/>entities, use cases, interfaces]
```

The book's Northwind solution ([Solution Structure](../languages/c_sharp/asp_net_core/0002_solution_structure.md)) splits entity models from the data context, but the web project uses the `DbContext` directly. It has no core-owned interfaces, so it is layered, not Clean.

## Good practices

| Practice | Means |
|---|---|
| Dependency inversion | Core defines interfaces; outer layers implement them |
| **Persistence ignorance** | Entities do not change for the storage technology |
| Lean controllers or endpoints | Routing and validation only; business logic lives in use cases and entities |
| Test the core | Unit tests need no database or web server |

Persistence ignorance is broken by (Microsoft's list): a required base class; a required interface; classes that save themselves (Active Record); a required parameterless constructor; properties that must be `virtual`; persistence-specific required attributes.

## Questions

> [!question]
> State the dependency rule.

> [!answer]-
> Source code dependencies can only point inwards. Nothing in an inner circle can know anything about something in an outer circle.

> [!question]
> The core needs to save users. How does it do that without depending on Infrastructure?

> [!answer]-
> The core declares an interface (`IUserRepository`). Infrastructure references the core and implements it. The composition root (`Program.cs`) registers the implementation in DI.

> [!question]
> Name the four circles, inside out.

> [!answer]-
> Entities, use cases, interface adapters, frameworks and drivers. Martin says there can be more or fewer; the circles are schematic.

> [!question]
> What is the composition root, and why may the Web project reference Infrastructure?

> [!answer]-
> The place where interfaces are wired to implementations: `Program.cs`. Web references Infrastructure only so it can register those types for DI; other Web code uses the core's interfaces.

> [!question]
> What happens if Core references Infrastructure, which already references Core?

> [!answer]-
> `dotnet add reference` accepts it, but `dotnet build` fails with `MSB4006`, a circular dependency.

> [!question]
> Give three things that break persistence ignorance.

> [!answer]-
> Any three of: a required base class, a required interface, Active Record (classes that save themselves), a required parameterless constructor, required `virtual` properties, persistence-specific attributes.

## Sources

- [The Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html), Robert C. Martin, 2012 (dependency rule; the four circles and their contents; "no rule ... just these four"; DTOs across boundaries, not entities or rows; the independence properties)
- [Common web application architectures](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/common-web-application-architectures), Microsoft Learn (N-layer dependency problem; ApplicationCore, Infrastructure, UI types and references; composition root; UI references Infrastructure only for DI)
- [Architectural principles](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/architectural-principles), Microsoft Learn (persistence ignorance and its violations)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 18: Clean Architecture pp. 696–699 (concepts p. 697, layers pp. 697–698, entities to controllers pp. 698–699, good practices p. 699); exercise 18.3 p. 711.
- Solution built and run on .NET SDK 10.0.115, Linux x64. `curl` responses, `CS0234`, and `MSB4006` are real output. Diagrams rendered with Mermaid CLI 12.2.0 (Mermaid 12.3.0).
