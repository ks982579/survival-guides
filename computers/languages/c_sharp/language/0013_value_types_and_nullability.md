# C# Value Types, Disposal, and Nullability

`struct` vs `class`, boxing, `IDisposable` and `using`, nullable value types, and nullable reference types.

## Reference vs value types

| | Reference type | Value type |
|---|---|---|
| Declared with | `class`, `record` | `struct`, `record struct` |
| Examples | `string`, `object`, arrays | numbers, `bool`, `char`, `DateTime` |
| Assignment copies | The reference (both point to one object) | The whole value |
| Storage | Object on the heap, reference on the stack | Stack, when a local. A reference-type field inside it is on the heap |
| Can be inherited | Yes, unless `sealed` | No |
| Default `Equals` | Same object | All fields equal |

Heap memory is freed later by the garbage collector. Stack memory is freed when the method returns.

```csharp
Point a = new() { X = 1, Y = 2 };
Point b = a;                                            // copies the value
b.X = 99;
Console.WriteLine(a.X);                                 // 1  a unchanged
Console.WriteLine(a.Equals(new Point { X = 1, Y = 2 })); // True  compares fields

Point d = default;
Console.WriteLine(d.X);                                 // 0

Vec v1 = new(1, 2), v2 = new(1, 2);
Console.WriteLine(v1 == v2);                            // True  record struct gets ==
Console.WriteLine(v1);                                  // Vec { X = 1, Y = 2 }

struct Point
{
    public int X;
    public int Y;
}
record struct Vec(int X, int Y);
```

- Plain `struct` has no `==`: `error CS0019: Operator '==' cannot be applied to operands of type 'Point' and 'Point'`.
- `record struct` (C# 10+) adds `==`, `!=`, and a readable `ToString()`.
- `record struct Vec(int X, int Y)` is a positional record struct: each positional parameter becomes a public property (`X`, `Y`).
- `Point d = default;` uses the `default` literal: the default value of the inferred type (`Point`), so `d.X` is `0`.
- `record struct` is mutable. `readonly record struct` is not: assigning `r.X = 5` gives `error CS8852: Init-only property or indexer 'RVec.X' can only be assigned in an object initializer, ...`.
- Deriving from a struct: `error CS0509: 'Child': cannot derive from sealed type 'Point'`.
- Price's rule of thumb for `struct`: all fields are value types, total 16 bytes or less, no inheritance needed. Otherwise `class`.

## Boxing

Boxing copies a value type to the heap, wrapped in an `object`. Implicit. Unboxing needs a cast.

```csharp
int n = 3;
object o = n;            // boxing
n = 4;
Console.WriteLine(o);    // 3  the box holds a copy
int back = (int)o;       // unboxing
Console.WriteLine(back); // 3
```

Boxing is slow: up to 20 times slower, per Price. Non-generic collections such as `Hashtable` store `object`, so value types put in them get boxed.

## `IDisposable` and `using`

Unmanaged resources (files, mutexes) are not controlled by .NET. Release them with `Dispose()`, not by waiting for the garbage collector.

```csharp
using (Resource r = new("A"))
{
    Console.WriteLine("using A");
}                                // Dispose runs here
// using A
// dispose A

try
{
    using Resource b = new("B"); // using declaration: disposed at end of scope
    throw new Exception("boom");
}
catch (Exception ex) { Console.WriteLine(ex.Message); }
// dispose B
// boom

class Resource : IDisposable
{
    private readonly string _name;
    public Resource(string name) => _name = name;
    public void Dispose() => Console.WriteLine($"dispose {_name}");
}
```

- `using` compiles to `try`/`finally`: `Dispose` runs even when an exception is thrown.
- The braced form is a `using` statement. The using declaration (no braces) is C# 8+.
- `IAsyncDisposable` pairs with `await using`.
- A finalizer `~Resource() { }` is the fallback cleanup. Finalizer-only cleanup takes two garbage collections. A full dispose pattern calls `GC.SuppressFinalize(this)` in `Dispose()` so the finalizer is skipped.

## Nullable value types

`int?` is `Nullable<int>`: a different type that can also hold `null`.

```csharp
int? maybe = null;
Console.WriteLine(maybe.HasValue);            // False
Console.WriteLine(maybe.GetValueOrDefault()); // 0
Nullable<int> same = 9;
Console.WriteLine(same.Value);                // 9
Console.WriteLine(typeof(int?) == typeof(Nullable<int>)); // True
```

Plain `int x = null;` gives `error CS0037: Cannot convert null to 'int' because it is a non-nullable value type`.

## Nullable reference types (NRT)

With NRT on, `string` means "should not be null" and `string?` means "may be null". The compiler warns. It does not stop null at run time.

| | `int?` | `string?` |
|---|---|---|
| Changes the type | Yes: `Nullable<int>` | No: still `System.String` |
| Effect | Run-time behaviour | Compile-time warnings only |

Turn it on or off (this sets the nullable context):

| Scope | Syntax |
|---|---|
| Project | `<Nullable>enable</Nullable>` or `disable` in the `.csproj` |
| File or region | `#nullable enable` / `#nullable disable` (`#nullable` preprocessor directive) |
| One warning, project | `<NoWarn>CS8600;CS8602</NoWarn>` |
| One warning, some lines | `#pragma warning disable CS8602` ... `#pragma warning restore CS8602` |

New projects (.NET 6+) and file-based apps have it on.

```csharp
Address address = new()
{
    Building = null, // fine: string?
    Street = null!,  // ! (null-forgiving) silences CS8625; still null at run time
};
Console.WriteLine(address.Building?.Length); // (blank line: null)
Console.WriteLine(address.Street.Length);    // System.NullReferenceException: Object reference not set to an instance of an object.

class Address
{
    public string? Building;
    public string Street = string.Empty;
}
```

Common warnings (real messages):

| Code | Message |
|---|---|
| CS8600 | Converting null literal or possible null value to non-nullable type. |
| CS8602 | Dereference of a possibly null reference. |
| CS8618 | Non-nullable field 'City' must contain a non-null value when exiting constructor. Consider adding the 'required' modifier or declaring the field as nullable. |
| CS8625 | Cannot convert null literal to non-nullable reference type. |

## Null checks

- Use `is null` / `is not null` (constant pattern / negated constant pattern). `==` and `!=` can be overloaded; `is` cannot.
- `?.` and `??`: see [operators](0001_operators.md).
- Check arguments with `ArgumentNullException.ThrowIfNull` (.NET 6+ API). NRT warnings do not stop callers passing null.

```csharp
try { Hire(null!); }
catch (ArgumentNullException ex) { Console.WriteLine(ex.Message); } // Value cannot be null. (Parameter 'manager')

static void Hire(string manager)
{
    ArgumentNullException.ThrowIfNull(manager); // parameter name filled in for you
}
```

## Questions

> [!question]
> `Point b = a;` then `b.X = 99;`. Does `a.X` change if `Point` is a `struct`? If it is a `class`?

> [!answer]-
> `struct`: no, assignment copies the whole value. `class`: yes, both variables reference the same object.

> [!question]
> Why does `v1 == v2` compile for a `record struct` but not a plain `struct`?

> [!answer]-
> `record struct` (C# 10+) generates `==` and `!=`. A plain `struct` has no `==` (CS0019); use `Equals`, which compares fields.

> [!question]
> Does `Dispose` run if an exception is thrown inside a `using` block?

> [!answer]-
> Yes. `using` compiles to `try`/`finally`.

> [!question]
> What is the difference between `int?` and `string?`?

> [!answer]-
> `int?` is a different type, `Nullable<int>`. `string?` is still `string`; the `?` only tells the compiler null is expected, so it stops warning.

> [!question]
> `Street = null!` compiles with no warning. What happens on `address.Street.Length`?

> [!answer]-
> `NullReferenceException` at run time. `!` (the null-forgiving operator) only silences the warning.

> [!question]
> Why prefer `x is null` over `x == null`?

> [!answer]-
> `==` can be overloaded and change behaviour. `is` cannot be overloaded.

## Sources

- Price, *C# 14 and .NET 10*, online section "Managing memory with reference and value types": https://github.com/markjprice/cs14net10/blob/main/docs/ch06-memory.md (stack/heap, struct rules and 16-byte guideline, `record struct` C# 10 and `readonly`, boxing, finalizers, `IDisposable`, `using` as `try`/`finally`, `await using`)
- Microsoft Learn names: [record struct, positional parameters](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/record), [`default` literal](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/default), [boxing and unboxing](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/types/boxing-and-unboxing), [using statement and declaration](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/using), [nullable value types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/nullable-value-types), [nullable reference types and nullable context](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/nullable-reference-types), [`#nullable` preprocessor directive](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/preprocessor-directives), [null-forgiving operator](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/null-forgiving), [constant pattern](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/patterns)
- Price (2025), *C# 14 and .NET 10*, ch. 6: nullable value types pp. 322–325; NRT pp. 325–330; controlling warnings pp. 326–327; checking for null pp. 330–332; `ThrowIfNull` p. 332.
- `IsValueType` checked for `int[]`, `string`, `DateTime`, `char`. All snippets, errors, and warnings from runs on .NET SDK 10.0.115. `(C# 10+)` for `record struct` confirmed: `LangVersion=9` gives `error CS8773: Feature 'record structs' is not available in C# 9.0`. Using declaration is C# 8 (`LangVersion=7.3` gives CS8370). `ThrowIfNull` compiles with `LangVersion=9`, so it is a library API, not a C# 10 feature.
