# C# Casting and Exceptions

Implicit and explicit casts, overflow checking, and handling exceptions.

## Implicit and explicit casts

Implicit: allowed when no data can be lost. Explicit: `(type)value`, when data might be lost.

```csharp
int i = 10;
long big = i;         // implicit
double d = i;         // implicit

int whole = (int)3.9;   // 3   truncates, does not round
int neg = (int)-3.9;    // -3  toward zero

long huge = 5_000_000_000;
int wrapped = (int)huge; // 705032704  extra bits are dropped, no error
```

Casting an `object` to the wrong type throws `InvalidCastException`:

```csharp
object o = "text";
string s = (string)o; // ok
int n = (int)o;       // InvalidCastException
```

Safer: `o is int n` or `o as string` (see [operators](0001_operators.md)).

## Overflow

Integer overflow wraps silently by default:

```csharp
int max = int.MaxValue;
max++;
Console.WriteLine(max); // -2147483648
```

`checked` throws instead:

```csharp
checked
{
    int m = int.MaxValue;
    m++; // OverflowException: Arithmetic operation resulted in an overflow.
}
int c = checked((int)huge); // OverflowException
```

- Constant expressions are checked at compile time: `int x = int.MaxValue + 1;` gives `error CS0220: The operation overflows at compile time in checked mode`.
- `unchecked(...)` turns that off: `unchecked(int.MaxValue + 1)` is `-2147483648`.
- Floating point does not throw: `10.0 / 0` is `∞`. Integer `10 / 0` throws `DivideByZeroException`.

## Exceptions

```csharp
try
{
    Console.WriteLine(10 / zero);
}
catch (DivideByZeroException ex)
{
    Console.WriteLine(ex.Message); // Attempted to divide by zero.
}
finally
{
    Console.WriteLine("always runs"); // runs whether or not an exception was thrown
}
```

- Catch the most specific type first. `catch (Exception)` catches everything.
- `when` filters a catch:

```csharp
catch (ArgumentException ex) when (ex.ParamName == "age")
```

Throw:

```csharp
throw new ArgumentException("Must be >= 0", nameof(age));
```

Rethrow inside a `catch`:

| Syntax | Stack trace |
|---|---|
| `throw;` | Kept: still points to where the exception started |
| `throw ex;` | Reset: now points to this line |

Use `throw;`.

## Questions

> [!question]
> What is `(int)3.9`?

> [!answer]-
> `3`. Casting truncates, it does not round.

> [!question]
> What happens by default when an `int` goes past `int.MaxValue`?

> [!answer]-
> It wraps silently to `-2147483648`. Use `checked` to throw `OverflowException` instead.

> [!question]
> What is `10.0 / 0`, and what is `10 / 0` with integers?

> [!answer]-
> `10.0 / 0` is `∞`. Integer `10 / 0` throws `DivideByZeroException`.

> [!question]
> When does a `finally` block run?

> [!answer]-
> Always, whether or not an exception was thrown.

> [!question]
> Why use `throw;` instead of `throw ex;` to rethrow?

> [!answer]-
> `throw;` keeps the original stack trace. `throw ex;` resets it to the rethrow line.

## Sources

- Price (2025), *C# 14 and .NET 10*, ch. 3: casting numbers p. 150; handling exceptions p. 161; checking for overflow p. 166.
- `throw;` vs `throw ex;` confirmed by running: the stack trace kept the original method with `throw;` and lost it with `throw ex;`.
- Compiler errors shown are real output from the .NET 10 SDK.
- All snippets run on .NET 10.0.15.
