# C# Operators

Arithmetic, comparison, logical, bitwise, null, and other operators.

## Arithmetic

```csharp
Console.WriteLine(7 / 2);   // 3    int / int = int, truncated
Console.WriteLine(7.0 / 2); // 3.5
Console.WriteLine(7 % 2);   // 1    remainder
Console.WriteLine(-7 / 2);  // -3   truncates toward zero
Console.WriteLine(-7 % 2);  // -1   sign follows the left side
```

Increment: prefix changes then returns; postfix returns then changes.

```csharp
int a = 5;
int b = a++; // b = 5, a = 6
int c = ++a; // c = 7, a = 7
```

Compound assignment: `+=`, `-=`, `*=`, `/=`, `%=`, and the same for bitwise operators.

## Comparison

`==`, `!=`, `<`, `>`, `<=`, `>=`. `==` on `string` compares the text, not the reference.

## Logical

| Operator | Meaning | Short-circuits? |
|---|---|---|
| `&&` | AND | Yes: skips the right side if the left is `false` |
| `\|\|` | OR | Yes: skips the right side if the left is `true` |
| `&` | AND | No: always evaluates both sides |
| `\|` | OR | No |
| `^` | XOR | No |
| `!` | NOT | |

```csharp
static bool Loud(string label, bool value) { Console.Write(label); return value; }

Console.WriteLine(Loud("A", false) && Loud("B", true)); // AFalse
Console.WriteLine(Loud("A", false) & Loud("B", true));  // ABFalse
```

## Bitwise and shift

```csharp
Console.WriteLine(0b0110 & 0b0011); // 2   AND
Console.WriteLine(0b0110 | 0b0011); // 7   OR
Console.WriteLine(0b0110 ^ 0b0011); // 5   XOR
Console.WriteLine(~0);              // -1  complement
Console.WriteLine(1 << 3);          // 8   left shift
Console.WriteLine(-16 >> 2);        // -4  keeps the sign
Console.WriteLine(-16 >>> 28);      // 15  unsigned right shift (C# 11+): fills with zeros
```

## Null operators

| Operator | Name | Meaning |
|---|---|---|
| `a ?? b` | Null-coalescing | `a` if not null, else `b` |
| `a ??= b` | Null-coalescing assignment | Assign `b` to `a` only if `a` is null |
| `a?.B` | Null-conditional (member access) | `null` if `a` is null, else `a.B` |
| `a?[i]` | Null-conditional (element access) | `null` if `a` is null, else `a[i]` |
| `a?.B = x` | Null-conditional assignment (C# 14+) | Assign only if `a` is not null |

```csharp
string? name = null;
Console.WriteLine(name ?? "unknown"); // unknown
Console.WriteLine(name?.Length ?? 0); // 0
name ??= "Ada";
Console.WriteLine(name);              // Ada

Person? p = null;
p?.Name = "Bob"; // skipped: p is null, no exception
```

## Conditional (ternary)

`?:` is the **conditional operator**, also called the ternary conditional operator.

```csharp
string group = age >= 18 ? "adult" : "minor";
```

## Type and name operators

| Syntax | Name | Example | Result |
|---|---|---|---|
| `nameof(x)` | `nameof` expression | `nameof(age)` | `"age"` |
| `typeof(T)` | `typeof` operator | `typeof(string)` | `System.String`. A `Type` object: see [reflection](../standard_library/0014_reflection.md) |
| `sizeof(T)` | `sizeof` operator | `sizeof(long)` | `8` |
| `x is T` | `is` operator (type-testing) | `o is string` | `true` if `o` is that type |
| `x as T` | `as` operator | `o as string` | The converted value, or `null` if it is not that type |
| `(T)x` | Cast expression | `(string)o` | The converted value, or throws `InvalidCastException` |

## Questions

> [!question]
> What is `7 / 2` in C#, and why?

> [!answer]-
> `3`. Both operands are `int`, so the result is `int`, truncated.

> [!question]
> What is the difference between `++a` and `a++`?

> [!answer]-
> `++a` increments then returns the new value. `a++` returns the old value, then increments.

> [!question]
> What is the difference between `&&` and `&` on `bool`?

> [!answer]-
> `&&` short-circuits: it skips the right side if the left is `false`. `&` always evaluates both sides.

> [!question]
> What does `name ??= "Ada"` do?

> [!answer]-
> Assigns `"Ada"` to `name` only if `name` is null.

> [!question]
> What does `p?.Name = "Bob"` do when `p` is null?

> [!answer]-
> Nothing. The assignment is skipped, with no exception. Null-conditional assignment needs C# 14+.

## Sources

- [C# version history](https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/csharp-version-history) (`??=` C# 8, null-conditional assignment C# 14)
- Operator names: [null-coalescing](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/null-coalescing-operator), [null-conditional](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/member-access-operators), [conditional](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/conditional-operator), [type-testing and cast](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/type-testing-and-cast), [nameof](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/nameof), [sizeof](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/sizeof)
- Price (2025), *C# 14 and .NET 10*, ch. 3: operators p. 113; null-coalescing p. 118; null-conditional assignment p. 119; logical pp. 120–121; bitwise and shift p. 122; miscellaneous p. 124.
- `>>>` as C# 11+ confirmed by the compiler: `error CS8936: Feature 'unsigned right shift' is not available in C# 10.0.`
- All snippets run on .NET 10.0.15.
