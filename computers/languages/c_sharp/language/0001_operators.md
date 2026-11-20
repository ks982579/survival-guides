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

| Operator | Meaning |
|---|---|
| `a ?? b` | `a` if not null, else `b` |
| `a ??= b` | Assign `b` to `a` only if `a` is null |
| `a?.B` | `null` if `a` is null, else `a.B` |
| `a?[i]` | `null` if `a` is null, else `a[i]` |
| `a?.B = x` | (C# 14+) Assign only if `a` is not null |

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

```csharp
string group = age >= 18 ? "adult" : "minor";
```

## Type and name operators

| Operator | Example | Result |
|---|---|---|
| `nameof` | `nameof(age)` | `"age"` |
| `typeof` | `typeof(string)` | `System.String` |
| `sizeof` | `sizeof(long)` | `8` |
| `is` | `o is string` | `true` if `o` is that type |
| `as` | `o as string` | The cast value, or `null` if it is not that type |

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
- Price (2025), *C# 14 and .NET 10*, ch. 3: operators p. 113; null-coalescing p. 118; null-conditional assignment p. 119; logical pp. 120–121; bitwise and shift p. 122; miscellaneous p. 124.
- `>>>` as C# 11+ confirmed by the compiler: `error CS8936: Feature 'unsigned right shift' is not available in C# 10.0.`
- All snippets run on .NET 10.0.15.
