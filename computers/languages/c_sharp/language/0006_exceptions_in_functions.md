# C# Exceptions in Functions

Which exceptions a function should throw, guard clauses, the call stack, rethrowing, and the try pattern. Basics of `try`/`catch`/`throw` are in [casting and exceptions](0004_casting_and_exceptions.md).

## When to throw, when to catch

| Error kind | Example | Fix |
|---|---|---|
| Usage error | Caller passes a bad argument | Caller fixes their code. Fix all before production |
| Execution error: program | File does not exist | Code can handle it, e.g. create the file |
| Execution error: system | Network down, out of memory | Often cannot be fixed in code. Log, maybe retry |

- A function that cannot do its job should throw.
- Catch only when you have enough information to handle it. Otherwise let it go up the call stack.

## What to throw for bad arguments

Use the built-in types. Rarely define your own.

| Problem | Throw |
|---|---|
| Argument is `null` | `ArgumentNullException` |
| Argument out of range, e.g. `amount <= 0` | `ArgumentOutOfRangeException` |
| Other problems | `ArgumentException`, `NotSupportedException`, `InvalidOperationException` |

Always include a message that says what went wrong.

## Guard clauses

Static `ThrowIf...` methods on the exception types replace `if` + `throw new` (.NET 6+, more in .NET 8). They are .NET methods, not C# syntax.

```csharp
static void Withdraw(string accountName, decimal amount)
{
    ArgumentException.ThrowIfNullOrWhiteSpace(accountName);
    ArgumentOutOfRangeException.ThrowIfNegativeOrZero(amount);
}
```

| Call | Message |
|---|---|
| `Withdraw("  ", 10)` | `The value cannot be an empty string or composed entirely of whitespace. (Parameter 'accountName')` |
| `Withdraw(null!, 10)` | `ArgumentNullException`: `Value cannot be null. (Parameter 'accountName')` |
| `Withdraw("Ada", 0)` | `amount ('0') must be a non-negative and non-zero value. (Parameter 'amount')` then `Actual value was 0.` |

The parameter name is filled in without `nameof`. `null!` uses the **null-forgiving operator** `!`: it suppresses nullable warnings and has no effect at run time.

| Exception | Guard methods |
|---|---|
| `ArgumentException` | `ThrowIfNullOrEmpty`, `ThrowIfNullOrWhiteSpace` |
| `ArgumentNullException` | `ThrowIfNull` |
| `ArgumentOutOfRangeException` | `ThrowIfEqual`, `ThrowIfNotEqual`, `ThrowIfZero`, `ThrowIfNegative`, `ThrowIfNegativeOrZero`, `ThrowIfGreaterThan`, `ThrowIfGreaterThanOrEqual`, `ThrowIfLessThan`, `ThrowIfLessThanOrEqual` |

## The call stack

An uncaught exception goes up through each caller until something catches it. If nothing does, .NET prints it with the stack trace. The trace lists the throwing method first, the entry point last:

```
Unhandled exception. System.InvalidOperationException: boom
   at Program.<<Main>$>g__Gamma|0_2() in .../stack.cs:line 4
   at Program.<<Main>$>g__Beta|0_1() in .../stack.cs:line 3
   at Program.<<Main>$>g__Alpha|0_0() in .../stack.cs:line 2
   at Program.<Main>$(String[] args) in .../stack.cs:line 1
```

## Rethrowing inside `catch`

| Syntax | Effect |
|---|---|
| `throw;` | Rethrows, keeps the original stack trace. Default choice |
| `throw ex;` | Stack trace restarts here. Use only to hide sensitive details. Analyzer rule CA2200 warns |
| `throw new X("...", innerException: ex);` | Wraps it with a better message. Original is in `InnerException` |

```csharp
try { Load(); }
catch (Exception ex)
{
    Console.WriteLine(ex.GetType().Name);                 // InvalidOperationException
    Console.WriteLine(ex.InnerException?.GetType().Name); // FileNotFoundException
}

void Load()
{
    try { File.OpenText("bad file path"); }
    catch (IOException ex)
    {
        throw new InvalidOperationException("Could not load. See inner exception.", innerException: ex);
    }
}
```

## Tester-doer vs try pattern

| Pattern | Shape | Problem |
|---|---|---|
| Tester-doer | `if (!account.IsOverdrawn()) account.Withdraw(x);` | Two calls: extra cost, and another thread can change state between them (race condition) |
| Try | `bool TryX(..., out T value)` | Test and do in one call. Preferred |

On failure: set the `out` parameter to `default` and return `false`.

`out int age` in the call is an **`out` variable declaration**: it declares a new `int age` right there. No separate `int age;` line needed.

```csharp
if (TryParseAge("42", out int age)) Console.WriteLine(age); // 42
Console.WriteLine(TryParseAge("x", out int bad));           // False
Console.WriteLine(bad);                                     // 0

static bool TryParseAge(string? input, out int value)
{
    if (!int.TryParse(input, out int parsed) || parsed < 0)
    {
        value = default;
        return false;
    }
    value = parsed;
    return true;
}
```

The compiler enforces the assignment. Return without setting `value`: `error CS0177: The out parameter 'value' must be assigned to before control leaves the current method`.

## Questions

> [!question]
> Usage error vs execution error?

> [!answer]-
> Usage error: the caller misuses the function, e.g. passes a bad argument. Fixed by changing the calling code. Execution error: something goes wrong at run time that better code cannot prevent, e.g. network down.

> [!question]
> A parameter must not be `null`. What do you throw, and what is the short way?

> [!answer]-
> `ArgumentNullException`. Short way: `ArgumentNullException.ThrowIfNull(arg);`.

> [!question]
> Three ways to rethrow from a `catch`, and what each does to the stack trace?

> [!answer]-
> `throw;` keeps it. `throw ex;` restarts it at the rethrow line. `throw new X(..., innerException: ex)` wraps it; the original stays in `InnerException`.

> [!question]
> Why prefer the try pattern over tester-doer?

> [!answer]-
> One call instead of two, so less overhead. And no race condition where another thread changes state between the test and the action.

> [!question]
> What must a `TryX(..., out T value)` method do on failure? What if it forgets?

> [!answer]-
> Set `value = default` and return `false`. If `value` is not assigned, the compiler gives `CS0177`.

## Sources

- [Method parameters: `out` parameter modifier](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/method-parameters) ("`out` variable declarations")
- [Null-forgiving operator](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/null-forgiving) (no effect at run time)
- Price (2025), *C# 14 and .NET 10*, ch. 4: usage vs execution errors p. 207; common exceptions p. 207; guard clauses (Table 4.2) p. 208; call stack pp. 209–212; where to catch and rethrowing pp. 212–214; tester-doer and try patterns pp. 214–215.
- Guard clause messages, `InnerException`, the stack trace, and CS0177 confirmed by running. Stack trace paths shortened.
- All snippets run on .NET 10.0.15 (SDK 10.0.115).
