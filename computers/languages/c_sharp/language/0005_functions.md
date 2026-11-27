# C# Functions

Defining functions in a top-level program, parameters and arguments, return values, expression bodies, recursion, and XML doc comments.

## Where functions live in a top-level program

The compiler puts top-level statements in a `<Main>$` method of a generated `partial class Program`.

```csharp
Hello();                                               // hi
Console.WriteLine(Twice(4));                           // 8
Console.WriteLine(typeof(Program).Namespace ?? "null"); // null

void Hello() => Console.WriteLine("hi"); // local function inside <Main>$

partial class Program
{
    static int Twice(int x) => x * 2;    // real member of Program
}
```

| Declared as | Becomes | Notes |
|---|---|---|
| Function among the top-level statements | Local function inside `<Main>$` | Renamed by the compiler, e.g. `<<Main>$>g__Hello\|0_0` in stack traces. No XML doc comments |
| `static` method in your own `partial class Program` | Member of `Program`, next to `<Main>$` | Book's advice: put these in a separate file, e.g. `Program.Functions.cs` |

- The generated `Program` is in no namespace. Do not put your `partial class Program` in a namespace: it becomes a different class and the call fails with `error CS0103: The name 'Twice' does not exist in the current context`.
- Methods are `private` by default.

## Parameters and arguments

- **Parameter**: variable in the function definition (`number`).
- **Argument**: value passed in the call (`7`).

```csharp
TimesTable(7, 3);               // 7 14 21
TimesTable(size: 2, number: 9); // 9 18
TimesTable(5);                  // size defaults to 12

static void TimesTable(byte number, byte size = 12)
{
    for (int row = 1; row <= size; row++) Console.Write($"{row * number} ");
    Console.WriteLine();
}
```

| Feature | Syntax | Rule |
|---|---|---|
| Optional parameter | `byte size = 12` | Must come after required ones. Otherwise: `error CS1737: Optional parameters must appear after all required parameters` |
| Named argument | `size: 2` | Any order if all are named. A named argument out of position cannot be followed by a positional one: `error CS8323: Named argument 'size' is used out-of-position but is followed by an unnamed argument` |

Arguments are type-checked. `TimesTable(5)` works because the constant `5` fits in a `byte`. An `int` variable, or a constant too big like `300`, does not: `error CS1503: Argument 1: cannot convert from 'int' to 'byte'`.

## Return values

Return type goes before the name. `void` returns nothing.

```csharp
Console.WriteLine(CalculateTax(149, "FR")); // 29.8
static decimal CalculateTax(decimal amount, string regionCode) => amount * 0.2M;
```

## Expression bodies and recursion

`=>` replaces `{ return ...; }` for a single expression. This is an **expression body definition**. A recursive function calls itself.

```csharp
Console.WriteLine(Factorial(12).ToString("N0")); // 479,001,600
Console.WriteLine(Fib(10));                      // 34

static int Factorial(int number)
{
    if (number < 0) throw new ArgumentOutOfRangeException(nameof(number));
    if (number == 0) return 1;
    checked { return number * Factorial(number - 1); } // 13! throws OverflowException
}

// Expression-bodied: => replaces { return ...; }
static int Fib(uint term) => term switch
{
    0 => throw new ArgumentOutOfRangeException(nameof(term)),
    1 => 0,
    2 => 1,
    _ => Fib(term - 1) + Fib(term - 2),
};
```

- `Fib`'s body is a **`switch` expression**. `_` is the **discard pattern**: it matches anything. `throw` in an arm is a **`throw` expression**.
- Without `checked`, `13!` wraps silently to `1,932,053,504`. See [overflow](0004_casting_and_exceptions.md).
- Each call uses stack memory. Too deep recursion ends in `Stack overflow.` and the process dies. `try`/`catch` cannot catch it. Prefer a loop when depth can be large. Stack sizes: [stack size](0013_value_types_and_nullability.md#stack-size).
- `uint` parameters reject negative arguments at compile time. `int` plus a thrown exception rejects them at run time.

## XML doc comments

`///` on a type or member. Tools turn them into documentation; editors show them as tooltips.

```csharp
/// <summary>Doubles a number.</summary>
/// <param name="x">Number to double.</param>
/// <returns><paramref name="x"/> times 2.</returns>
public static int Twice(int x) => x * 2;
```

Not allowed on local functions. With `GenerateDocumentationFile` on: `warning CS1587: XML comment is not placed on a valid language element`.

| Tag | Use |
|---|---|
| `<summary>` | What the type or member is. Shown in IntelliSense. The minimum for every public API |
| `<remarks>` | Extra detail beyond the summary |
| `<param name="x">`, `<paramref name="x"/>` | Describe a parameter; refer to one in text |
| `<typeparam name="T">`, `<typeparamref name="T"/>` | Same, for type parameters |
| `<returns>`, `<value>` | Return value; property value |
| `<exception cref="T">` | An exception the member can throw |
| `<example>` with `<code>` | Usage example |
| `<see cref="M"/>`, `<seealso cref="M"/>` | Link to a type or member. `<see href="https://...">text</see>` for a URL, `<see langword="null"/>` for a keyword |
| `<c>`, `<code>` | Inline code; code block |
| `<para>`, `<br/>`, `<list type="bullet\|number\|table">` with `<item>` | Paragraph, line break, list |
| `<b>`, `<i>`, `<u>`, `<a href="...">` | Bold, italic, underline, link |
| `<inheritdoc/>`, `<inheritdoc cref="M"/>` | Reuse the comments of the base or interface member (or of `cref`) |

`<` in text is written `&lt;`. Badly formed XML gives `warning CS1570`.

### Generate the documentation file

```xml
<PropertyGroup>
  <GenerateDocumentationFile>true</GenerateDocumentationFile>
</PropertyGroup>
```

- Writes `bin/<Configuration>/<TFM>/<AssemblyName>.xml` next to the DLL. IntelliSense in other projects reads it from there.
- `DocumentationFile` only sets another path. Setting it alone also turns generation on. The book's `<DocumentationFile>bin\$(Configuration)\$(TargetFramework)\$(AssemblyName).xml</DocumentationFile>` (p. 249) repeats the default.
- `dotnet pack` puts the XML file in the package next to the DLL (`lib/net10.0/PacktLibrary.xml`).
- Turns on `warning CS1591: Missing XML comment for publicly visible type or member 'Utility.WriteLineInColor(string, ConsoleColor)'`. With `TreatWarningsAsErrors` it is `error CS1591`, so the build forces you to document every public member. `<NoWarn>$(NoWarn);CS1591</NoWarn>` turns it off.

The compiler checks the comments it can resolve:

```
warning CS1572: XML comment has a param tag for 'first', but there is no parameter by that name
warning CS1573: Parameter 'x' has no matching param tag in the XML comment for 'Bad.Add(int, int)' (but other parameters do)
warning CS1574: XML comment has cref attribute 'Subtract' that could not be resolved
```

### IDs in the XML file

The compiler writes each `cref` as an ID with a prefix:

```xml
<member name="M:PacktLibrary.Utility.ConfigureConsole(System.String)">
    <summary>
    Sets the culture. Calls <see cref="M:PacktLibrary.Utility.CurrentConsoleCulture"/> to show it.
    </summary>
    <exception cref="T:System.Globalization.CultureNotFoundException">...</exception>
</member>
<member name="M:PacktLibrary.MemoryProductStore.Find(System.Int32)">
    <inheritdoc/>
</member>
```

| Prefix | Kind |
|---|---|
| `N:` | Namespace |
| `T:` | Type (class, interface, struct, enum, delegate) |
| `F:` | Field |
| `P:` | Property or indexer |
| `M:` | Method or constructor |
| `E:` | Event |

- Write `cref="CurrentConsoleCulture"`. The compiler resolves it and writes the `M:` ID. A hand-written ID like `cref="M:Nope.Missing"` (the book's style, p. 252) is **not** checked: no CS1574.
- `<inheritdoc/>` is copied as is. The compiler does not expand it. Tools that read the comments (Visual Studio, DocFX) resolve it. See [DocFX](../tooling/0006_docfx.md).

## Questions

> [!question]
> A function is declared among top-level statements. What does the compiler turn it into?

> [!answer]-
> A local function inside the generated `<Main>$` method of `Program`. The compiler renames it, e.g. `<<Main>$>g__Hello|0_0`.

> [!question]
> Why must your `partial class Program` not be in a namespace?

> [!answer]-
> The generated `Program` is in no namespace. In a namespace, yours is a different class, so its methods are not found (`CS0103`).

> [!question]
> `TimesTable(byte number, byte size = 12)`. Does `TimesTable(5)` compile? Does `int n = 5; TimesTable(n);`?

> [!answer]-
> The first does: the constant `5` fits in a `byte`. The second does not: `CS1503`, cannot convert from `int` to `byte`.

> [!question]
> Can an optional parameter come before a required one?

> [!answer]-
> No. `CS1737`: optional parameters must come after all required parameters.

> [!question]
> What happens when recursion goes too deep? Can you catch it?

> [!answer]-
> `Stack overflow.` and the process dies. `try`/`catch` cannot catch it.

> [!question]
> Can a local function have an XML doc comment?

> [!answer]-
> No. The compiler gives warning `CS1587` when generating docs.

> [!question]
> `GenerateDocumentationFile` is on and `TreatWarningsAsErrors` is on. A public method has no `///` comment. What happens?

> [!answer]-
> The build fails with `error CS1591: Missing XML comment for publicly visible type or member`.

> [!question]
> `cref="Subtract"` and `cref="M:Nope.Missing"` both point to nothing. Which one does the compiler warn about?

> [!answer]-
> Only `cref="Subtract"` (`CS1574`). A hand-written ID with a prefix like `M:` is not checked.

> [!question]
> Does the compiler expand `<inheritdoc/>` into the XML file?

> [!answer]-
> No. It copies `<inheritdoc/>` as is. Visual Studio and DocFX resolve it.

## Sources

- [Named and optional arguments](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/named-and-optional-arguments) (names: named argument, optional parameter)
- [Lambda operator: expression body definition](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/lambda-operator) (allowed on methods and local functions)
- [switch expression](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/switch-expression) (arms, discard pattern)
- [`throw` expression](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/exception-handling-statements) (allowed in an expression-bodied method)
- [Recommended XML documentation tags](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/xmldoc/recommended-tags) (tag list, `<b>`/`<i>`/`<u>`/`<br/>`/`<a>`, `&lt;`, `<see href>`, `<see langword>`, `<inheritdoc>`, compiler checks for `<param>` and `cref`)
- [MSBuild properties: GenerateDocumentationFile, DocumentationFile](https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#generatedocumentationfile) (default path, `DocumentationFile` alone turns generation on, same name and folder as the assembly for IntelliSense)
- [Documentation comment ID strings](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/xmldoc/#id-strings) (`N:`, `T:`, `F:`, `P:`, `M:`, `E:` prefixes)
- Price (2025), *Tools and Skills for .NET 10*, ch. 6: XML comments pp. 241–243 (tags table p. 242); `GenerateDocumentationFile`, `DocumentationFile`, CS1591 pp. 249–250; XML file and ID prefixes pp. 251–252.
- Price (2025), *C# 14 and .NET 10*, ch. 4: top-level functions and generated code pp. 173–176; `partial class Program` and namespace warning pp. 176–178; optional and named parameters pp. 178–180; parameters vs arguments pp. 180–182; return values p. 182; recursion and `checked` pp. 186–189; XML comments pp. 189–190; expression-bodied functions pp. 191–193.
- Compiler errors and warnings shown are real output from the .NET 10 SDK (10.0.115). CS0103, CS1737, CS8323, CS1587, and the stack overflow confirmed by running. CS1570, CS1572, CS1573, CS1574, CS1591 (warning and error), the XML file, `DocumentationFile` alone, and `dotnet pack` contents confirmed with a `classlib` project.
- All snippets run on .NET 10.0.15.
