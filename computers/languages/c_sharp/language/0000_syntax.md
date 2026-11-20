# C# Syntax

Program structure, `using`, naming, built-in types, literals, and declaring variables.

## Program structure

A file can start straight with statements. These are **top-level statements**: the compiler wraps them in a `Main` method.

```csharp
Console.WriteLine("Hi"); // Hi
```

- Statements end with `;`. Blocks use `{ }`.
- Top-level statements must come before any type declarations (classes, records) in the file. Otherwise: `error CS8803: Top-level statements must precede namespace and type declarations.`

| Comment | Use |
|---|---|
| `// text` | Single line |
| `/* text */` | Multi-line |
| `/// <summary>text</summary>` | XML doc comment on a type or member |

## Namespaces and `using`

```csharp
using static System.Math;             // use static members without the type name
using Sb = System.Text.StringBuilder; // alias

namespace MyApp;                      // file-scoped (C# 10+): whole file is in MyApp

class Program
{
    static void Main()
    {
        Console.WriteLine(Sqrt(16));                 // 4
        Console.WriteLine(new Sb("ab").Append("c")); // abc
        Console.WriteLine(typeof(Program).FullName); // MyApp.Program
    }
}
```

- A file with top-level statements cannot use a file-scoped namespace. Before the statements: `error CS0116: A namespace cannot directly contain members such as fields, methods or statements`. After them: `error CS8956: File-scoped namespace must precede all other members in a file.` A block-scoped `namespace MyApp { ... }` after the statements is fine.
- `global using System.Text;` (C# 10+) imports the namespace into every file in the project.
- **Implicit usings** (.NET 6+ SDK feature, not a C# feature): new projects get global `using` directives for `System`, `System.Collections.Generic`, `System.IO`, `System.Linq`, `System.Net.Http`, `System.Threading`, `System.Threading.Tasks`. That is why `Console` works without `using System;`. Controlled by the `ImplicitUsings` MSBuild property.

## Naming

Conventions from Microsoft. The compiler does not enforce them.

| Kind | Style | Example |
|---|---|---|
| Types, methods, properties, public fields, constants | PascalCase | `DateOfBirth`, `MaxSize` |
| Interfaces | `I` + PascalCase | `IWorkerQueue` |
| Type parameters | `T` + PascalCase, or just `T` | `TKey`, `T` |
| Local variables, parameters | camelCase | `dateOfBirth` |
| Private/internal instance fields | `_` + camelCase | `_workerQueue` |
| Private/internal static fields | `s_` + camelCase | `s_cache` |

## Built-in types

Keywords are aliases for .NET types: `int` is `System.Int32`.

| Keyword | .NET type | Bytes | Notes |
|---|---|---|---|
| `bool` | `Boolean` | 1 | `true` / `false` |
| `byte` | `Byte` | 1 | 0 to 255 |
| `short` | `Int16` | 2 | |
| `int` | `Int32` | 4 | Default for whole-number literals |
| `long` | `Int64` | 8 | |
| `float` | `Single` | 4 | |
| `double` | `Double` | 8 | Default for real-number literals |
| `decimal` | `Decimal` | 16 | Exact base-10. Use for money |
| `char` | `Char` | 2 | One UTF-16 code unit: `'A'` |
| `string` | `String` | | Reference type |
| `object` | `Object` | | Base of all types |
| `dynamic` | `Object` | | Member checks happen at run time, not compile time |

Unsigned versions: `sbyte` (signed byte), `ushort`, `uint`, `ulong`. Native-sized: `nint`, `nuint`.

`double` is binary floating point. Not every decimal fraction is exact:

```csharp
Console.WriteLine(0.1 + 0.2);           // 0.30000000000000004
Console.WriteLine(0.1 + 0.2 == 0.3);    // False
Console.WriteLine(0.1M + 0.2M == 0.3M); // True
```

## Number literals

```csharp
int million = 1_000_000; // digit separators
int bits = 0b_1010;      // binary: 10
int hex = 0xFF;          // hex: 255
```

| Suffix | Type | Example |
|---|---|---|
| none (whole) | `int` | `5` |
| `L` | `long` | `5L` |
| `U` | `uint` | `5U` |
| `UL` | `ulong` | `5UL` |
| none (real) | `double` | `1.5` |
| `F` | `float` | `1.5F` |
| `M` | `decimal` | `1.5M` |

## String literals

| Kind | Example | Notes |
|---|---|---|
| Regular | `"Tab:\tEnd"` | Escapes: `\n`, `\t`, `\\`, `\"` |
| Verbatim | `@"C:\temp\new"` | No escapes. `""` for a quote |
| Interpolated | `$"{name} is {age}"` | Expressions inside `{ }` |
| Raw (C# 11+) | `"""..."""` | No escapes. Can span lines |
| Raw interpolated (C# 11+) | `$$"""{{name}}"""` | Number of `$` = braces needed for an expression |

```csharp
string name = "Ada";
Console.WriteLine($"{3.14159:F2}|{name,5}|{name,-5}|"); // 3.14|  Ada|Ada  |
```

`{value:format}` sets a format. `{value,5}` pads right-aligned to width 5; `-5` left-aligns.

Raw strings keep quotes and braces as-is. Indentation before the closing `"""` is removed from every line:

```csharp
string json = $$"""
    { "name": "{{name}}" }
    """;
Console.WriteLine(json); // { "name": "Ada" }
```

## Declaring variables

| Syntax | Meaning |
|---|---|
| `int age = 36;` | Explicit type |
| `var age = 36;` | Type inferred (`int`). Still fixed at compile time |
| `List<int> list = new();` | Target-typed `new`: type comes from the left side |
| `int x = default;` | Default value of the type: `0` |
| `const double Pi = 3.14;` | Compile-time constant |
| `int? maybe = null;` | Nullable value type |

Defaults: numbers `0`, `bool` `false`, reference types (`string`, `object`) `null`.

```csharp
Console.WriteLine($"{default(int)} {default(bool)} {default(string) is null}"); // 0 False True
```

## Questions

> [!question]
> Why does `Console.WriteLine` work in a new project without `using System;`?

> [!answer]-
> Implicit usings. New projects get global `using` directives for common namespaces, including `System`. It is a .NET 6+ SDK feature, not a C# feature.

> [!question]
> What prefix does a private static field get, and what does a private instance field get?

> [!answer]-
> Static: `s_` (e.g. `s_cache`). Instance: `_` (e.g. `_workerQueue`).

> [!question]
> Why is `0.1 + 0.2 == 0.3` false for `double` but true for `decimal`?

> [!answer]-
> `double` is binary floating point, so not every decimal fraction is exact. `decimal` is exact base-10.

> [!question]
> What type is the literal `1.5`? How do you make it a `decimal`?

> [!answer]-
> `double`. Add the `M` suffix: `1.5M`.

> [!question]
> In `$$"""{{name}}"""`, why two `$`?

> [!hint]
> Count the braces.

> [!answer]-
> The number of `$` sets how many braces mark an expression. With `$$`, `{{name}}` is an expression and a single `{` is literal text.

> [!question]
> Does `var` make a variable dynamically typed?

> [!answer]-
> No. The type is inferred, then fixed at compile time.

## Sources

- [C# version history](https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/csharp-version-history) (feature versions)
- [Identifier naming rules and conventions](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/coding-style/identifier-names)
- [Built-in types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/built-in-types)
- [.NET project SDKs: implicit using directives](https://learn.microsoft.com/en-us/dotnet/core/project-sdk/overview)
- Price (2025), *C# 14 and .NET 10*, ch. 2: grammar pp. 49–52; importing namespaces p. 57; naming p. 66; raw strings p. 69; numbers pp. 72–76; `dynamic` p. 82; `var` p. 86; target-typed `new` p. 90; defaults p. 91; `using static` p. 101.
- All snippets run on .NET 10.0.15. Byte sizes from `sizeof`.
