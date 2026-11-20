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
- Each call uses stack memory. Too deep recursion ends in `Stack overflow.` and the process dies. `try`/`catch` cannot catch it. Prefer a loop when depth can be large.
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

## Sources

- [Named and optional arguments](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/named-and-optional-arguments) (names: named argument, optional parameter)
- [Lambda operator: expression body definition](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/lambda-operator) (allowed on methods and local functions)
- [switch expression](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/switch-expression) (arms, discard pattern)
- [`throw` expression](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/exception-handling-statements) (allowed in an expression-bodied method)
- Price (2025), *C# 14 and .NET 10*, ch. 4: top-level functions and generated code pp. 173–176; `partial class Program` and namespace warning pp. 176–178; optional and named parameters pp. 178–180; parameters vs arguments pp. 180–182; return values p. 182; recursion and `checked` pp. 186–189; XML comments pp. 189–190; expression-bodied functions pp. 191–193.
- Compiler errors and warnings shown are real output from the .NET 10 SDK (10.0.115). CS0103, CS1737, CS8323, CS1587, and the stack overflow confirmed by running.
- All snippets run on .NET 10.0.15.
