# Design Principles

General principles beyond [SOLID](0000_solid_principles.md): DRY, KISS, YAGNI, the Law of Demeter, composition over inheritance, and the principle of least astonishment.

## Summary

| Principle | Says | Watch out for |
|---|---|---|
| **DRY**: Don't Repeat Yourself | Each piece of behaviour has one authoritative place | Merging code that only looks the same |
| **KISS**: Keep It Simple, Stupid | Pick the simplest solution that works | Simple is not naive: it must still solve the problem |
| **YAGNI**: You Aren't (Ain't) Gonna Need It | Build a feature when it is needed, not when it might be | Comes from Extreme Programming (XP) |
| **Law of Demeter (LoD)**, principle of least knowledge | A method talks only to its "immediate friends" | It is about which objects you call, not a dot count |
| **Composition over inheritance** | Reuse by holding other objects, not by subclassing | Inheritance still fits a true, substitutable "is-a" ([LSP](0000_solid_principles.md#l-liskov-substitution)) |
| **Principle of least astonishment (PoLA)**, least surprise | Code and APIs behave the way a reader expects | Magic numbers, misleading names |

## DRY

Duplicated logic drifts: a change lands in one copy and misses the other. Put the logic in one method or class and call it from everywhere.

Microsoft's guidance adds a limit:

> Avoid binding together behavior that is only coincidentally repetitive. [...] Duplication is always preferable to coupling to the wrong abstraction.

Example: two constants that both equal `30` but mean different things (a timeout, a page size) stay separate.

## KISS and YAGNI

| | KISS | YAGNI |
|---|---|---|
| Against | Unneeded complexity in what you build | Building things nobody needs yet |
| Typical smell | Premature optimisation, clever code | Config options, layers, or extension points "for later" |
| Ties to | [OCP](0000_solid_principles.md#o-openclosed): apply it only where change is likely | Same |

## Law of Demeter

A method `M` of object `O` may call methods on:

| Allowed | Example |
|---|---|
| `O` itself | `this.Validate()` |
| `M`'s parameters | `order.Total` |
| Objects `M` creates | `new Invoice(...).Print()` |
| `O`'s own fields | `_account.GetBalance()` |

Not allowed: methods on objects returned by those calls, like `a.GetB().GetC().Do()`.

```csharp
var customer = new Customer(new Wallet(new BankAccount(100m)));
Console.WriteLine(customer.Wallet.Account.Balance); // 100: reaches through two objects (violation)
Console.WriteLine(customer.GetBalance());           // 100: asks its direct friend

class BankAccount(decimal balance) { public decimal Balance { get; } = balance; }

class Wallet(BankAccount account)
{
    public BankAccount Account { get; } = account;
    public decimal GetBalance() => Account.Balance; // talks to its own field
}

class Customer(Wallet wallet)
{
    public Wallet Wallet { get; } = wallet;
    public decimal GetBalance() => Wallet.GetBalance(); // talks to its own field
}
```

The first line couples the caller to `Wallet` **and** `BankAccount`. If `Wallet` changes how it stores money, every such caller breaks.

## Composition over inheritance

From the Gang of Four's *Design Patterns* (1994): "Favor object composition over class inheritance."

```csharp
new OrderService(new ConsoleLogger()).ProcessOrder();         // [console] Processing order
new OrderService(new PrefixLogger("[audit]")).ProcessOrder(); // [audit] Processing order

interface IMessageLogger { void Log(string message); }
class ConsoleLogger : IMessageLogger { public void Log(string message) => Console.WriteLine($"[console] {message}"); }
class PrefixLogger(string prefix) : IMessageLogger { public void Log(string message) => Console.WriteLine($"{prefix} {message}"); }

// Has-a logger: swap it per instance, at run time.
class OrderService(IMessageLogger logger)
{
    public void ProcessOrder() => logger.Log("Processing order");
}

// Is-a BaseService: logging fixed at compile time for every subclass.
abstract class BaseService { protected void Log(string message) => Console.WriteLine(message); }
class InheritedOrderService : BaseService { public void ProcessOrder() => Log("Processing order"); }
```

| | Inheritance | Composition |
|---|---|---|
| Relationship | is-a | has-a |
| Chosen | At compile time | At run time (constructor argument) |
| Change the shared part | Affects every subclass | Swap one implementation |
| Combine several behaviours | C# allows one base class | Hold as many collaborators as needed |

## Principle of least astonishment

```csharp
var surprising = new DataProcessor();
surprising.ProcessData(2); // Saving: what does 2 mean? Read the source to find out

var clear = new ClearDataProcessor();
clear.SaveData();          // Saving

class DataProcessor
{
    public void ProcessData(int mode)
    {
        if (mode == 1) Console.WriteLine("Loading");
        else if (mode == 2) Console.WriteLine("Saving");
    }
}

class ClearDataProcessor
{
    public void LoadData() => Console.WriteLine("Loading");
    public void SaveData() => Console.WriteLine("Saving");
}
```

Fixes, in order of preference: one well-named method per action; an `enum` instead of a magic number if a mode parameter must stay; documentation when behaviour still is not obvious.

## Questions

> [!question]
> Two methods contain the same three lines, but they serve unrelated business rules. Does DRY say to merge them?

> [!answer]-
> No. Microsoft's guidance: avoid binding together behaviour that is only coincidentally repetitive. Duplication is preferable to coupling to the wrong abstraction.

> [!question]
> Under the Law of Demeter, which objects may a method call methods on?

> [!answer]-
> Its own object, its parameters, objects it creates, and its object's own fields. Not objects returned by calls on those.

> [!question]
> Why is `customer.Wallet.Account.Balance` a Law of Demeter violation?

> [!answer]-
> The caller reaches through `Wallet` into `BankAccount`, so it depends on both. A change to how `Wallet` holds the account breaks the caller.

> [!question]
> Give two advantages of composing a logger into `OrderService` over inheriting logging from `BaseService`.

> [!answer]-
> The logger can be swapped per instance at run time (a constructor argument). Changing one logger does not affect every subclass. Also, a class can hold many collaborators but has only one base class.

> [!question]
> Which principle does `ProcessData(int mode)` break, and how do you fix it?

> [!answer]-
> The principle of least astonishment: the magic number hides what the call does. Use one well-named method per action (`LoadData`, `SaveData`), or an `enum` if a mode must stay.

## Sources

- [Architectural principles](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/architectural-principles), Microsoft Learn (DRY and the "coincidentally repetitive" note)
- [You aren't gonna need it](https://en.wikipedia.org/wiki/You_aren%27t_gonna_need_it) (origin in Extreme Programming; Ron Jeffries)
- [Law of Demeter](https://en.wikipedia.org/wiki/Law_of_Demeter) (allowed objects; Ian Holland, Northeastern University, 1987)
- [Design Patterns (book)](https://en.wikipedia.org/wiki/Design_Patterns) (Gamma, Helm, Johnson, Vlissides, 1994; "Favor object composition over class inheritance")
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 17: design principles pp. 671–679 (DRY and KISS p. 672, YAGNI p. 673, LoD pp. 673–675, composition over inheritance pp. 675–677, PoLA pp. 677–679).
- Snippets run on .NET SDK 10.0.115, Linux x64. Output is real.
