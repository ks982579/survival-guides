# C# Classes and Fields

Defining a class, access modifiers, fields (`const`, `readonly`, `static`, `required`), constructors, and enums.

## Classes and members

```csharp
public class Person { }      // usable from any assembly
class Helper { }             // no modifier: internal
file class Scratch { }       // (C# 11+) only this source file
```

All types inherit from `System.Object` (`object`), even with no `: base` written. That is where `ToString()` comes from. By default it prints the type name, with namespace when there is one.

| Member kind | What it is |
|---|---|
| Field | Variable that belongs to the type. Specialised: constant, read-only, event |
| Method | Runs statements. Specialised: constructor, property, indexer, operator |

## Access modifiers

| Modifier | Accessible from |
|---|---|
| `private` | Inside the type only. **Default for members** |
| `internal` | Any code in the same assembly. **Default for top-level types** |
| `protected` | The type and types derived from it |
| `public` | Everywhere |
| `protected internal` | Same assembly **or** derived types |
| `private protected` | Derived types **in the same assembly** only |
| `file` (C# 11+) | Same source file. Top-level types only, not members |

`protected internal` is the wider one (OR). `private protected` is the narrower one (AND).

```csharp
file class Helper { public file int X; } // error CS0106: The modifier 'file' is not valid for this item
```

## Fields

```csharp
public class Person
{
    public const string Species = "Homo Sapiens";  // compile-time literal
    public readonly string HomePlanet = "Earth";   // set here or in a constructor
    public readonly DateTime Instantiated;
    public string? Name;                            // instance field
}

public class BankAccount
{
    public decimal Balance;               // one per instance
    public static decimal InterestRate;   // one shared by all instances
}
```

| Kind | Set when | Read via | Notes |
|---|---|---|---|
| instance | any time | `bob.Name` | Each object has its own |
| `static` | any time | `BankAccount.InterestRate` | One value for the type |
| `const` | compile time | `Person.Species` | Literal only: string, char, bool, number. Read via the type, not an instance |
| `readonly` | declaration or constructor | `bob.HomePlanet` | Any value, computed at run time. Can also be `static readonly` |

```csharp
Console.WriteLine(bob.Species);
// error CS0176: Member 'Person.Species' cannot be accessed with an instance reference; qualify it with a type name instead

bob.HomePlanet = "Mars";
// error CS0191: A readonly field cannot be assigned to (except in a constructor or init-only setter of the type in which the field is defined or a variable initializer)

public const DateTime Epoch = new DateTime(1970, 1, 1);
// error CS0283: The type 'DateTime' cannot be declared const
```

`const` vs `readonly`: every use of a `const` is replaced with the literal at compile time. If the value changes in a library, callers keep the old value until they are recompiled. A `readonly` field is read live.

## Constructors

Run on `new`, before any object initializer. A type can have several.

```csharp
Person bob = new();
Console.WriteLine(bob);       // Person
Console.WriteLine(bob.Name);  // Unknown

Person gunny = new("Gunny", "Mars");
Console.WriteLine($"{gunny.Name} {gunny.HomePlanet}"); // Gunny Mars

Person alice = new() { Name = "Alice" }; // object initializer
Console.WriteLine(alice.Name);           // Alice

public class Person
{
    public readonly string HomePlanet = "Earth";
    public readonly DateTime Instantiated;
    public string? Name;

    public Person()
    {
        Name = "Unknown";
        Instantiated = DateTime.Now;   // readonly: allowed in a constructor
    }

    public Person(string initialName, string homePlanet)
    {
        Name = initialName;
        HomePlanet = homePlanet;
        Instantiated = DateTime.Now;
    }
}
```

`new()` with no type name is a **target-typed `new` expression**: the type comes from the variable's declared type.

## `required` (C# 11+)

The **`required` modifier**. The caller must set the member (a *required member*) in the object initializer.

```csharp
public class Book
{
    public required string? Isbn;
    public required string? Title;
    public int PageCount;

    public Book() { }

    [SetsRequiredMembers]   // using System.Diagnostics.CodeAnalysis;
    public Book(string? isbn, string? title) { Isbn = isbn; Title = title; }
}
```

```csharp
Book b1 = new() { Isbn = "978", Title = "C#" };     // ok
Book b2 = new("978", "C#") { PageCount = 821 };     // ok: constructor has [SetsRequiredMembers]
Book b3 = new() { Isbn = null, Title = null };      // ok: required ≠ non-null
Book b4 = new();
// error CS9035: Required member 'Book.Isbn' must be set in the object initializer or attribute constructor.
```

- `required` does not mean non-null. It means "must be set explicitly", even to `null`.
- The compiler does not look inside constructors. Without `[SetsRequiredMembers]`, `new Book("978", "C#")` still gives CS9035.
- Needs .NET 7+ (the attribute types it uses ship with .NET 7).

## Enums

Named integer constants. Underlying type `int` by default. Values start at `0`.

```csharp
Wonder fav = Wonder.StatueOfZeus;
Console.WriteLine($"{fav} {(int)fav}"); // StatueOfZeus 2
Console.WriteLine((Wonder)99);          // 99   no matching name: prints the number

enum Wonder { GreatPyramid, HangingGardens, StatueOfZeus }
```

### `[Flags]`: store a combination

Give each option its own bit. Combine with `|`.

```csharp
Wonders list = Wonders.HangingGardens | Wonders.Mausoleum;
Console.WriteLine(list);                            // HangingGardens, Mausoleum
Console.WriteLine((byte)list);                      // 18
Console.WriteLine(list.HasFlag(Wonders.Mausoleum)); // True
Console.WriteLine(sizeof(Wonders));                 // 1

[Flags]
enum Wonders : byte
{
    None           = 0b_0000_0000,
    GreatPyramid   = 0b_0000_0001,
    HangingGardens = 0b_0000_0010,
    StatueOfZeus   = 0b_0000_0100,
    Mausoleum      = 0b_0001_0000,
}
```

Without `[Flags]`, the same combination prints as a number (`6` for `B | C` where `B = 2, C = 4`).

| Base type | Max flag options |
|---|---|
| `byte` / `sbyte` | 8 / 7 |
| `ushort` / `short` | 16 / 15 |
| `uint` / `int` | 32 / 31 |
| `ulong` / `long` | 64 / 63 |

- Allowed base types: `byte`, `sbyte`, `short`, `ushort`, `int`, `uint`, `long`, `ulong`. `Int128` gives `error CS1008: Type byte, sbyte, short, ushort, int, uint, long, or ulong expected`.
- Microsoft's guidance (rule CA1028): keep `int` unless there is a reason (wire protocols, DB column size, more than 31 flags). A smaller type gives no significant speed gain.

## Questions

> [!question]
> What is the default access for a class with no modifier? For a member with no modifier?

> [!answer]-
> Class: `internal`. Member: `private`.

> [!question]
> `protected internal` vs `private protected`: which one is wider?

> [!answer]-
> `protected internal`: same assembly **or** derived types. `private protected` is derived types **and** same assembly.

> [!question]
> Why can't a `DateTime` field be `const`? What to use instead?

> [!answer]-
> `const` needs a literal known at compile time (string, char, bool, number). Use `readonly` (or `static readonly`), which can be set at run time.

> [!question]
> A library changes a `public const` value. Callers are not recompiled. What value do they see?

> [!answer]-
> The old value. A `const` is copied into the calling code at compile time. A `readonly` field would be read live.

> [!question]
> A `required string? Title` is set to `null` in the initializer. Does it compile?

> [!answer]-
> Yes. `required` means it must be set explicitly, not that it is non-null.

> [!question]
> Why put `[Flags]` on an enum that stores combinations?

> [!answer]-
> So `ToString()` prints the combined names (`HangingGardens, Mausoleum`) instead of a number.

## Sources

- [`new` operator: target-typed `new`](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/new-operator)
- [Object and collection initializers](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/object-and-collection-initializers) (object initializer)
- [`required` modifier](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/required) (required members)
- [Access modifiers](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/access-modifiers) (defaults, summary table, `file` for top-level types only)
- [CA1028: Enum storage should be Int32](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca1028) (via book p. 237)
- Price (2025), *C# 14 and .NET 10*, ch. 5: type access modifiers and `file` p. 224; member kinds pp. 224–225; `System.Object` p. 228; fields and member access modifiers pp. 231–232; object initializer p. 233; enums and `[Flags]` pp. 234–238; static fields pp. 240–241; `const` pp. 241–242; `readonly` pp. 242–243; `required` pp. 244–245; constructors pp. 246–249.
- Version tags confirmed by compiling with the previous `LangVersion`: `file` (CS8936 on C# 10), `required` (CS8936 on C# 10).
- All snippets and errors run on .NET SDK 10.0.115.
