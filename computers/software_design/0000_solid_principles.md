# SOLID Principles

Five object-oriented design principles, each with a small before/after in C#. C# features used here (interfaces, `abstract`, `override`) are explained in [Inheritance and Interfaces](../languages/c_sharp/language/0010_inheritance_and_interfaces.md).

Pages in this guide, in reading order:

1. SOLID principles (this page)
2. [Design principles](0001_design_principles.md): DRY, KISS, YAGNI, Law of Demeter, composition over inheritance
3. [Design patterns catalog](0002_design_patterns_catalog.md): the 23 Gang of Four patterns
4. [Design patterns in C#](0003_design_patterns_in_csharp.md)
5. [Software architecture](0004_software_architecture.md): styles, DDD, CQRS
6. [Clean Architecture](0005_clean_architecture.md)
7. [Mermaid diagrams](0006_mermaid.md): where they render, flowcharts
8. [Mermaid sequence and class diagrams](0007_mermaid_sequence_and_class.md)

## Overview

| Letter | Principle | Statement | From |
|---|---|---|---|
| S | Single Responsibility Principle (SRP) | A module should have one, and only one, reason to change | Robert C. Martin |
| O | Open/Closed Principle (OCP) | Software entities should be open for extension, but closed for modification | Bertrand Meyer (1988) |
| L | Liskov Substitution Principle (LSP) | Code that uses a base type must work with any subtype, without knowing which | Barbara Liskov (1987) |
| I | Interface Segregation Principle (ISP) | Clients should not be forced to depend on methods they do not use | Robert C. Martin |
| D | Dependency Inversion Principle (DIP) | High-level modules should not depend on low-level modules. Both depend on abstractions. Abstractions do not depend on details | Robert C. Martin |

- Martin collected the five in his 2000 paper *Design Principles and Design Patterns*. Michael Feathers coined the acronym later (about 2004).
- They are principles, not rules: you judge how far to apply them. Too many tiny classes and interfaces is also a design smell.

## S: Single Responsibility

"Reason to change" means a **person or group** that asks for changes (Martin calls it an actor). It does not mean "does one thing".

```csharp
// Before: one class, two reasons to change (storage rules, email rules).
class UserOperations
{
    public void SaveUser(string userName, string email) { }
    public void SendEmail(string email, string message) { }
}

// After: one reason to change each.
class UserRepository { public void Save(string userName, string email) { } }
class EmailSender { public void Send(string email, string message) { } }
```

Martin's summary: gather together things that change for the same reasons; separate things that change for different reasons.

## O: Open/Closed

Add behaviour by adding code, not by editing working code.

```csharp
// Before: every new report type means editing Generate.
class ReportGenerator
{
    public void Generate(string reportType)
    {
        if (reportType == "PDF") Console.WriteLine("PDF report");
        else if (reportType == "Excel") Console.WriteLine("Excel report");
    }
}
```

```csharp
// After: a new format is a new class. Nothing existing is edited.
IReportGenerator[] generators = [new PdfReport(), new ExcelReport(), new WordReport()];
foreach (var g in generators) g.Generate(); // PDF report / Excel report / Word report

interface IReportGenerator { void Generate(); }
class PdfReport : IReportGenerator { public void Generate() => Console.WriteLine("PDF report"); }
class ExcelReport : IReportGenerator { public void Generate() => Console.WriteLine("Excel report"); }
class WordReport : IReportGenerator { public void Generate() => Console.WriteLine("Word report"); }
```

- Meyer's original form extends a class by inheriting from it. The common form today (Martin, 1996) closes an **abstraction** (interface or abstract class) and adds new implementations.
- Apply it where change is likely. Making everything extensible is over-engineering.

## L: Liskov Substitution

A subtype must keep the base type's contract. Formal rules (Liskov and Wing, 1994):

| Rule | Example of a break |
|---|---|
| Preconditions cannot be strengthened | Base accepts any string; override rejects short ones |
| Postconditions cannot be weakened | Base `Read` returns up to `count` bytes; override ignores `count` |
| Invariants must be kept | `Square` forces `Width == Height`, which `Rectangle` never promised |

Before: `Square : Rectangle` compiles, but breaks callers.

```csharp
Console.WriteLine(StretchTo5x2(new Rectangle())); // 10
Console.WriteLine(StretchTo5x2(new Square()));    // 4

// Written against Rectangle's contract: width and height change independently.
static double StretchTo5x2(Rectangle r)
{
    r.Width = 5;
    r.Height = 2;
    return r.Area;
}

class Rectangle
{
    public virtual double Width { get; set; }
    public virtual double Height { get; set; }
    public double Area => Width * Height;
}

class Square : Rectangle
{
    public override double Width { get => base.Width; set => base.Width = base.Height = value; }
    public override double Height { get => base.Height; set => base.Height = base.Width = value; }
}
```

After: siblings under a base type that promises only what both can keep.

```csharp
Shape[] shapes = [new Rectangle(5, 2), new Square(2)];
foreach (var s in shapes) Console.WriteLine(s.Area); // 10 / 4

abstract record Shape { public abstract double Area { get; } }
record Rectangle(double Width, double Height) : Shape { public override double Area => Width * Height; }
record Square(double Side) : Shape { public override double Area => Side * Side; }
```

"Is-a" in the real world does not make a safe subtype. Behaviour decides.

## I: Interface Segregation

Before: a fat interface forces a simple printer to implement scan and fax. The mistake shows up at run time.

```csharp
IMultiFunctionDevice device = new BasicPrinter();
device.Print("report"); // Printing report
device.Fax("report");   // Unhandled exception. System.NotSupportedException: No fax

interface IMultiFunctionDevice
{
    void Print(string doc);
    void Scan(string doc);
    void Fax(string doc);
}

class BasicPrinter : IMultiFunctionDevice
{
    public void Print(string doc) => Console.WriteLine($"Printing {doc}");
    public void Scan(string doc) => throw new NotSupportedException("No scanner");
    public void Fax(string doc) => throw new NotSupportedException("No fax");
}
```

After: small interfaces. A class implements the ones it supports. The mistake becomes a compile error.

```csharp
IPrinter printer = new BasicPrinter();
printer.Print("report"); // Printing report
// printer.Fax("report"); // error CS1061: 'IPrinter' does not contain a definition for 'Fax'

interface IPrinter { void Print(string doc); }
interface IScanner { void Scan(string doc); }
interface IFax { void Fax(string doc); }

class BasicPrinter : IPrinter { public void Print(string doc) => Console.WriteLine($"Printing {doc}"); }
class OfficeMachine : IPrinter, IScanner, IFax
{
    public void Print(string doc) { }
    public void Scan(string doc) { }
    public void Fax(string doc) { }
}
```

.NET trade-off: `Stream` is one wide abstract class. Streams that cannot seek say so with `CanSeek` and throw on `Seek`:

```csharp
using System.IO.Compression;

using var gzip = new GZipStream(new MemoryStream(), CompressionMode.Compress);
Console.WriteLine($"{gzip.CanWrite} {gzip.CanRead} {gzip.CanSeek}"); // True False False
gzip.Seek(0, SeekOrigin.Begin); // System.NotSupportedException: This operation is not supported.
```

## D: Dependency Inversion

Before: the high-level service creates its low-level detail with `new`.

```csharp
new CustomerService().Register("Ann"); // SQL: INSERT Ann

class SqlCustomerRepository { public void Add(string name) => Console.WriteLine($"SQL: INSERT {name}"); }

class CustomerService
{
    private readonly SqlCustomerRepository _repository = new(); // cannot swap it or fake it in a test
    public void Register(string name) => _repository.Add(name);
}
```

After: both depend on an interface. The caller passes the implementation in.

```csharp
var fake = new InMemoryCustomerRepository();
new CustomerService(fake).Register("Ann");
Console.WriteLine(string.Join(",", fake.Names));                  // Ann
new CustomerService(new SqlCustomerRepository()).Register("Bob"); // SQL: INSERT Bob

interface ICustomerRepository { void Add(string name); }

class CustomerService(ICustomerRepository repository)
{
    public void Register(string name) => repository.Add(name);
}

class SqlCustomerRepository : ICustomerRepository
{
    public void Add(string name) => Console.WriteLine($"SQL: INSERT {name}");
}

class InMemoryCustomerRepository : ICustomerRepository
{
    public List<string> Names { get; } = [];
    public void Add(string name) => Names.Add(name);
}
```

- **Inversion**: at run time the service still calls the repository. At compile time the repository depends on an interface the high-level side owns. The source dependency points against the call.
- **DIP is not dependency injection.** DI is one way to supply the implementation ([Dependency Injection](../languages/c_sharp/packages/0009_dependency_injection.md)). Injecting a concrete class still breaks DIP.
- `CustomerService(ICustomerRepository repository)` is a primary constructor ([Properties and Records](../languages/c_sharp/language/0009_properties_and_records.md)).

## Questions

> [!question]
> What does "one reason to change" mean in Martin's SRP?

> [!answer]-
> One person or group (an actor) whose requests can change the module. It does not mean "does one thing".

> [!question]
> Why does `Square : Rectangle` with linked `Width`/`Height` setters break LSP?

> [!answer]-
> Callers written for `Rectangle` expect width and height to change independently. Setting width 5 then height 2 gives area 10 for a `Rectangle` but 4 for a `Square`. The subtype breaks the base type's contract.

> [!question]
> A class gets its repository through the constructor, typed as the concrete `SqlCustomerRepository`. Does it follow DIP?

> [!answer]-
> No. It uses dependency injection, but still depends on a low-level detail. DIP needs both sides to depend on an abstraction.

> [!question]
> How does splitting a fat interface change when a misuse is caught?

> [!answer]-
> With the fat interface, calling an unsupported method throws `NotSupportedException` at run time. With small interfaces, the call does not compile (`CS1061`).

> [!question]
> Who first stated OCP, and how does the common modern form differ?

> [!answer]-
> Bertrand Meyer (1988), by extending classes through inheritance. The modern form (Martin, 1996) closes an abstraction and adds new implementations of it.

## Sources

- [The Single Responsibility Principle](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html), Robert C. Martin, 2014 ("reasons for change are people"; gather/separate)
- [SOLID](https://en.wikipedia.org/wiki/SOLID) (statements; Martin 2000 paper; Feathers coined the acronym)
- [Open–closed principle](https://en.wikipedia.org/wiki/Open%E2%80%93closed_principle) (Meyer 1988, inheritance; Martin 1996, polymorphic form)
- [Liskov substitution principle](https://en.wikipedia.org/wiki/Liskov_substitution_principle) (OOPSLA '87 keynote; Liskov and Wing 1994; precondition, postcondition, invariant rules; rectangle/square)
- [Architectural principles](https://learn.microsoft.com/en-us/dotnet/architecture/modern-web-apps-azure/architectural-principles), Microsoft Learn (dependency inversion: B depends on an interface controlled by A; DI is made possible by DIP)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 17: SOLID pp. 644–660 (SRP pp. 644–646, OCP pp. 647–649, LSP pp. 649–653, ISP pp. 653–657, DIP pp. 657–660).
- All snippets run on .NET SDK 10.0.115, Linux x64. Output and error messages are real.
