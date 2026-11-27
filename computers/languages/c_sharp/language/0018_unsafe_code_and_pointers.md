# C# Unsafe Code and Pointers

Pointers, `stackalloc`, and the `unsafe` context. Most code never needs them: `Span<T>` covers the common case safely.

## Safe vs unsafe

Normal C# is **verifiably safe code**: .NET tools can check it never touches memory it should not. It uses managed objects, not raw memory.

In an `unsafe` context you can use pointers. That code is **unverifiable**: not necessarily wrong, but the tools cannot prove it safe.

| Needs | How |
|---|---|
| Allow it in the project | `<AllowUnsafeBlocks>true</AllowUnsafeBlocks>` in the `.csproj`, or `#:property AllowUnsafeBlocks=true` in a file-based app |
| Mark the code | `unsafe { ... }` block, or the `unsafe` modifier on a type or member |

Without the property: `error CS0227: Unsafe code may only appear if compiling with /unsafe`.

## Pointer syntax

`int*` is "pointer to `int`": a variable holding the address of an `int`.

| Operator | Name | Example |
|---|---|---|
| `*` (in a type) | Pointer type | `int* p;` |
| `&` | Address-of operator | `int* p = &x;`. Only on a fixed variable, such as a local. A field or array element must be pinned with `fixed` first |
| `*` (in an expression) | Pointer indirection (dereference) operator | `*p = 20;` reads or writes the `int` at the address |
| `->` | Pointer member access operator | `pp->X` is `(*pp).X` |
| `p[i]` | Pointer element access operator | Same as `*(p + i)`. No bounds check |
| `+`, `-`, `++`, `--` | Pointer arithmetic | `p + 1` moves by `sizeof(int)` bytes, not 1 |
| `stackalloc` | | Allocates a block on the stack |

```csharp
#:property AllowUnsafeBlocks=true
unsafe
{
    int x = 10;
    int* px = &x;            // px holds x's address
    *px = 20;                // write through the pointer
    Console.WriteLine(x);    // 20

    Point pt = new() { X = 1 };
    Point* pp = &pt;
    pp->X = 5;
    Console.WriteLine(pt.X); // 5
}

struct Point { public int X; }
```

Multiple pointers in one declaration: `int* p1, p2;` (both are pointers). `int *p1, *p2;` is invalid in C#.

## `stackalloc` and pointer arithmetic

The book's example: sum 1 to 5 in a block on the stack.

```csharp
#:property AllowUnsafeBlocks=true
unsafe
{
    const int size = 5;
    int* numbers = stackalloc int[size]; // pointer to the first of 5 ints on the stack

    for (int i = 0; i < size; i++)
    {
        *(numbers + i) = i + 1;          // same as numbers[i] = i + 1
    }

    int sum = 0;
    for (int* ptr = numbers; ptr < numbers + size; ptr++)
    {
        sum += *ptr;
    }
    Console.WriteLine($"The sum is: {sum}"); // The sum is: 15
    Console.WriteLine(sizeof(int*));         // 8   (64-bit process)
}
```

`stackalloc` memory is freed when the method returns. Pointer element access does not check bounds: `numbers[5]` is past the block.

## Prefer `Span<T>` (C# 7.2+)

`stackalloc` assigned to a `Span<T>` needs no `unsafe` and no project setting. It is bounds-checked.

```csharp
Span<int> numbers = stackalloc int[5];
for (int i = 0; i < numbers.Length; i++) numbers[i] = i + 1;
int sum = 0;
foreach (int n in numbers) sum += n;
Console.WriteLine(sum); // 15
try { numbers[5] = 0; } catch (IndexOutOfRangeException ex) { Console.WriteLine(ex.GetType().Name); } // IndexOutOfRangeException
```

With `LangVersion=7.1`: `error CS8302: Feature 'ref structs' is not available in C# 7.1. Please use language version 7.2 or greater.`

## When pointers are used

| Use | Why |
|---|---|
| Calling native functions (P/Invoke) | Native APIs take pointers and raw buffers |
| COM interop | Pointers to COM interfaces and shared data |
| Hot loops over large arrays | Skipping bounds checks |
| Memory-mapped files, hardware | Direct memory access |

The GC does not track pointers. A pointer to something on the managed heap needs the object pinned (the `fixed` statement) while the pointer is used.

Risks: memory corruption, buffer overruns, security holes. Less portable code.

The book (p. 193) says unsafe code needs "full trust security permissions". That is .NET Framework's Code Access Security. .NET 6+ does not support CAS; there is no such permission check.

## Questions

> [!question]
> What two things must you do to use a pointer in C#?

> [!answer]-
> Turn on `AllowUnsafeBlocks` for the project (or `#:property AllowUnsafeBlocks=true`), and put the code in an `unsafe` block, type or member. Without the property: `CS0227`.

> [!question]
> `int* p = &x; *p = 20;` What is `x` now, and what are `&` and `*` called?

> [!answer]-
> `20`. `&` is the address-of operator. `*` in an expression is the pointer indirection operator: it writes to the `int` at the address.

> [!question]
> `p` is an `int*`. How many bytes does `p + 1` move?

> [!answer]-
> `sizeof(int)`, 4 bytes. Pointer arithmetic moves by the size of the referent type.

> [!question]
> How do you use `stackalloc` without `unsafe`?

> [!answer]-
> Assign it to a `Span<T>`: `Span<int> s = stackalloc int[5];` (C# 7.2+). The span is bounds-checked.

> [!question]
> When is `stackalloc` memory freed?

> [!answer]-
> When the method that allocated it returns.

## Sources

- [Unsafe code, pointers to data, and function pointers](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/unsafe-code) (verifiably safe code, `AllowUnsafeBlocks`, pointer operators table, declaring several pointers, `Span<T>` with `stackalloc` in safe code, pinning)
- [Pointer-related operators](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/pointer-related-operators) and [stackalloc expression](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/stackalloc)
- [.NET Framework technologies unavailable on .NET 6+](https://learn.microsoft.com/en-us/dotnet/core/porting/net-framework-tech-unavailable) (Code Access Security)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 4: unsafe code and `stackalloc` p. 190; pointers pp. 190–192; other uses pp. 192–193.
- All snippets, CS0227 and CS8302 from runs on .NET SDK 10.0.115, Linux x64. `(C# 7.2+)` checked by compiling with `LangVersion=7.1` and `7.2`.
