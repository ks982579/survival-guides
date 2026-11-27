# C# Value Types, Disposal, and Nullability

`struct` vs `class`, boxing, `IDisposable` and `using`, nullable value types, and nullable reference types.

## Reference vs value types

| | Reference type | Value type |
|---|---|---|
| Declared with | `class`, `record` | `struct`, `record struct` |
| Examples | `string`, `object`, arrays | numbers, `bool`, `char`, `DateTime` |
| Assignment copies | The reference (both point to one object) | The whole value |
| Storage | Object on the heap. The variable holds a reference to it | Inline, in the variable itself. Stack or heap depends on where the variable is: see [stack vs heap](#stack-vs-heap) |
| Can be inherited | Yes, unless `sealed` | No |
| Default `Equals` | Same object | All fields equal |

Heap memory is freed later by the garbage collector (see [memory and the GC](../tooling/0005_memory_and_gc_tools.md)). Stack memory is freed when the method returns.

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

- Plain `struct` has no `==`: `error CS0019: Operator '==' cannot be applied to operands of type 'Point' and 'Point'`. `record struct` (C# 10+) adds `==`, `!=`, and a readable `ToString()`.
- `record struct Vec(int X, int Y)` is a positional record struct: each positional parameter becomes a public property (`X`, `Y`). `Point d = default;` uses the `default` literal: the default value of the inferred type (`Point`), so `d.X` is `0`.
- `record struct` is mutable. `readonly record struct` is not: assigning `r.X = 5` gives `error CS8852: Init-only property or indexer 'RVec.X' can only be assigned in an object initializer, ...`.
- Deriving from a struct: `error CS0509: 'Child': cannot derive from sealed type 'Point'`. Price's rule of thumb for `struct`: all fields are value types, total 16 bytes or less, no inheritance needed. Otherwise `class`.

## Stack vs heap

"Value types live on the stack" is a simplification, and Price (*Tools and Skills*, p. 187) states it flatly. A value type is stored **inline, wherever its variable is**. The variable's location decides stack or heap:

| Variable | Where the value is |
|---|---|
| Local or parameter, not captured | Stack frame, or only a CPU register |
| Field of a class | Inside the object, on the heap |
| Array element | Inside the array, on the heap (arrays are reference types) |
| Field of a struct | Inside that struct, wherever it is |
| Local captured by a lambda | A field of a compiler-generated closure object on the heap (`<>c__DisplayClass0_0`) |
| Local used after an `await` | A field of the compiler-generated state machine (`<doubled>5__2`), not a plain local |
| Boxed | In a box object on the heap |

Both compiler-generated rows were confirmed by decompiling with `ilspycmd`; the closure is shown in [decompiling and lowering](../tooling/0002_decompiling_and_lowering.md). A struct field of a reference type holds only the reference. The object is on the heap. Copying the struct copies the reference, so both copies share the object.

The heap side is not fixed either. The JIT can put an object that never leaves its method on the stack (escape analysis; boxes since .NET 9, more cases in .NET 10). Bytes allocated for 1,000 calls of this method, from `GC.GetAllocatedBytesForCurrentThread()`:

```csharp
[MethodImpl(MethodImplOptions.NoInlining)]
static int ClassLocal(int i) { Person p = new() { Age = i }; return p.Age; }
class Person { public int Age; }
```

24,000 bytes per round at first. 0 bytes from the fourth round, once tiered compilation had re-JIT-ted the method with full optimization. With `DOTNET_JitObjectStackAllocation=0` it stayed at 24,000. Where memory goes is a JIT detail. What C# guarantees is the copy behaviour: value types copy the value, reference types copy the reference (Eric Lippert, "The Stack Is An Implementation Detail").

### Stack size

The stack is small, so deep recursion overflows it (see [functions](0005_functions.md)). Measured with a recursive method that `stackalloc`s 1 KB per call:

| Thread | Stack size |
|---|---|
| Linux, main thread | `ulimit -s` (8,192 KB on the test machine). About 7,360 calls before `Stack overflow.` With `ulimit -s 4096`: about 3,648 |
| Linux, `new Thread(...)` | Same as the main thread in this test |
| `new Thread(work, maxStackSize: 1024 * 1024)` | 1 MB: about 896 calls |
| Windows | 1.5 MB, main and secondary threads (.NET team, dotnet/runtime#96347). Not measured here |

## Boxing

Boxing copies a value type to the heap, wrapped in an `object`. Implicit. Unboxing needs a cast. Boxing is slow: up to 20 times slower, per Price. Non-generic collections such as `Hashtable` store `object`, so value types put in them get boxed.

```csharp
int n = 3;
object o = n;            // boxing
n = 4;
Console.WriteLine(o);    // 3  the box holds a copy
int back = (int)o;       // unboxing
Console.WriteLine(back); // 3
```

Composite formatting boxes. String interpolation does not: the compiler lowers it to `DefaultInterpolatedStringHandler`, whose generic `AppendFormatted<T>` takes the value as it is.

```csharp
Console.WriteLine("{0} hired on {1:d} for {2} days.", name, hired, days); // IL: box DateTime, box Int32
Console.WriteLine($"{name} hired on {hired:d} for {days} days.");          // IL: AppendFormatted<DateTime>, AppendFormatted<int>, no box
```

`string` is a reference type, so `name` is never boxed. The JIT can also remove a box that does not escape: `object o = i; return (int)o;` allocated 0 bytes in the run.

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
- The braced form is a `using` statement. The using declaration (no braces) is C# 8+. `IAsyncDisposable` pairs with `await using`.
- A finalizer `~Resource() { }` is the fallback cleanup. Finalizer-only cleanup takes two garbage collections. A full dispose pattern calls `GC.SuppressFinalize(this)` in `Dispose()` so the finalizer is skipped.

## Nullable value types

`int?` is `Nullable<int>`: a different type that can also hold `null`. Plain `int x = null;` gives `error CS0037: Cannot convert null to 'int' because it is a non-nullable value type`.

```csharp
int? maybe = null;
Console.WriteLine(maybe.HasValue);            // False
Console.WriteLine(maybe.GetValueOrDefault()); // 0
Nullable<int> same = 9;
Console.WriteLine(same.Value);                // 9
Console.WriteLine(typeof(int?) == typeof(Nullable<int>)); // True
```

## Nullable reference types (NRT)

With NRT on, `string` means "should not be null" and `string?` means "may be null". The compiler warns. It does not stop null at run time.

| | `int?` | `string?` |
|---|---|---|
| Changes the type | Yes: `Nullable<int>` | No: still `System.String` |
| Effect | Run-time behaviour | Compile-time warnings only |

Turn it on or off (this sets the nullable context). New projects (.NET 6+) and file-based apps have it on.

| Scope | Syntax |
|---|---|
| Project | `<Nullable>enable</Nullable>` or `disable` in the `.csproj` |
| File or region | `#nullable enable` / `#nullable disable` (`#nullable` preprocessor directive) |
| One warning, project | `<NoWarn>CS8600;CS8602</NoWarn>` |
| One warning, some lines | `#pragma warning disable CS8602` ... `#pragma warning restore CS8602` |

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

- Use `is null` / `is not null` (constant pattern / negated constant pattern). `==` and `!=` can be overloaded; `is` cannot. `?.` and `??`: see [operators](0001_operators.md).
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
> "Value types live on the stack." Give three cases where a value type's data is on the heap.

> [!answer]-
> Any three: a field of a class; an array element; a local captured by a lambda (it becomes a field of a closure object); a boxed value. A value type is stored inline wherever its variable is.

> [!question]
> A struct has a `string` field. You copy the struct. What is copied?

> [!answer]-
> The reference to the string, not the string. Both copies share the same heap object.

> [!question]
> Does `Console.WriteLine("{0}", days)` box an `int`? Does `Console.WriteLine($"{days}")`?

> [!answer]-
> The composite format call boxes it (IL `box Int32`). The interpolated string does not: it calls the generic `AppendFormatted<int>`.

> [!question]
> `Street = null!` compiles with no warning. What happens on `address.Street.Length`?

> [!answer]-
> `NullReferenceException` at run time. `!` (the null-forgiving operator) only silences the warning.

## Sources

- Price, *C# 14 and .NET 10*, online section "Managing memory with reference and value types": https://github.com/markjprice/cs14net10/blob/main/docs/ch06-memory.md (stack/heap, struct rules and 16-byte guideline, `record struct` C# 10 and `readonly`, boxing, finalizers, `IDisposable`, `using` as `try`/`finally`, `await using`)
- Microsoft Learn names: [record struct, positional parameters](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/record), [`default` literal](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/default), [boxing and unboxing](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/types/boxing-and-unboxing), [using statement and declaration](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/using), [nullable value types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/nullable-value-types), [nullable reference types and nullable context](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/nullable-reference-types), [`#nullable` preprocessor directive](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/preprocessor-directives), [null-forgiving operator](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/null-forgiving), [constant pattern](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/patterns)
- [Value types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/value-types) ("a variable of a value type contains an instance of the type"; a reference field is shared between copies) and [Choosing between class and struct](https://learn.microsoft.com/en-us/dotnet/standard/design-guidelines/choosing-between-class-and-struct) ("allocated either on the stack or inline in containing types"; value-type arrays inline)
- Eric Lippert, [The Stack Is An Implementation Detail, Part One](https://learn.microsoft.com/en-us/archive/blogs/ericlippert/the-stack-is-an-implementation-detail-part-one) (fields of classes and captured locals are on the heap; copy semantics matter, not location)
- [What's new in the .NET 10 runtime: stack allocation](https://learn.microsoft.com/en-us/dotnet/core/whats-new/dotnet-10/runtime#stack-allocation) (escape analysis; boxes since .NET 9)
- [dotnet/runtime#96347](https://github.com/dotnet/runtime/issues/96347) (1.5 MB on Windows; `ulimit -s` on Linux)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 4: stack and heap pp. 186–189; boxing pp. 193–194.
- Stack vs heap runs on .NET SDK 10.0.115 / runtime 10.0.15, Linux x64: allocation counts from `GC.GetAllocatedBytesForCurrentThread()`; `box` instructions and the closure and state-machine fields from `ilspycmd`; stack depths from a recursive method that `stackalloc`s 1 KB per call, printing its depth until the process died. `IsValueType` checked for `int[]`, `string`, `DateTime`, `char`. All snippets, errors, and warnings from runs on .NET SDK 10.0.115. `(C# 10+)` for `record struct` confirmed: `LangVersion=9` gives `error CS8773: Feature 'record structs' is not available in C# 9.0`. Using declaration is C# 8 (`LangVersion=7.3` gives CS8370). `ThrowIfNull` compiles with `LangVersion=9`, so it is a library API, not a C# 10 feature.
- Price (2025), *C# 14 and .NET 10*, ch. 6: nullable value types pp. 322–325; NRT pp. 325–330; controlling warnings pp. 326–327; checking for null pp. 330–332; `ThrowIfNull` p. 332.
