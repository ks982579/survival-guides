# C# Control Flow

`if`, `switch`, switch expressions, pattern matching, and loops.

## `if`

```csharp
if (score >= 90) Console.WriteLine("A");
else if (score >= 70) Console.WriteLine("C");
else Console.WriteLine("F");
```

Guard clause: return early on bad input, so the rest of the method has less nesting.

```csharp
static string Describe(string? input)
{
    if (string.IsNullOrEmpty(input)) return "empty";
    return input.ToUpper();
}
```

## Pattern matching with `is`

`o is int i` is a **declaration pattern**. It does two things:

1. Checks if `o` holds an `int`.
2. If yes, declares a new variable `i` of type `int` and puts `o`'s value in it.

`i` exists because `o` is still typed `object`. You cannot do int maths on an `object`:

```csharp
object o = 42;
Console.WriteLine(o + 1); // error CS0019: Operator '+' cannot be applied to operands of type 'object' and 'int'

if (o is int i)
{
    Console.WriteLine(i + 1); // 43   i is an int holding 42
}
```

Same thing without the pattern: check, then cast.

```csharp
if (o is int)
{
    int i = (int)o;
    Console.WriteLine(i + 1); // 43
}
```

`i` is only assigned when the match succeeds. Using it outside the `if`: `error CS0165: Use of unassigned local variable 'i'`.

Other patterns:

```csharp
if (o is not string) Console.WriteLine("ok");    // ok
if (o is int and > 40) Console.WriteLine("big"); // big
```

| Pattern | Example |
|---|---|
| Declaration | `o is int i` |
| Type | `o is int` |
| Constant | `o is null` |
| Relational | `x is > 40` |
| Logical | `and`, `or`, `not` |
| Property | `o is Circle { Radius: > 1 }` |
| Extended property (C# 10+) | `order is { Customer.Country: "IE" }` |
| Discard | `_` matches anything |

## `switch` statement

```csharp
switch (day)
{
    case 1:
    case 7:
        Console.WriteLine("weekend");
        break;
    case 3:
        Console.WriteLine("midweek");
        break;
    default:
        Console.WriteLine("weekday");
        break;
}
```

- No fall-through from a case with code. Each one needs `break`, `return`, or `throw`. Otherwise: `error CS0163: Control cannot fall through from one case label ('case 1:') to another`.
- Empty cases can stack (`case 1:` `case 7:` above).

Cases can use patterns:

```csharp
switch (shape)
{
    case Circle { Radius: > 1 } big:
        Console.WriteLine($"big circle {big.Radius}");
        break;
    case Circle:
        Console.WriteLine("small circle");
        break;
    case null:
        Console.WriteLine("null");
        break;
}
```

## Switch expression

Returns a value. Arms are checked top to bottom; the first match wins.

```csharp
string Grade(int s) => s switch
{
    < 0 or > 100 => "invalid",
    >= 90 => "A",
    >= 70 => "C",
    _ => "F",
};
Console.WriteLine(Grade(72));  // C
Console.WriteLine(Grade(150)); // invalid
```

Order matters: with `>= 90` first, `Grade(150)` returns `"A"`.

## Loops

```csharp
while (k < 3) k++;                       // checks first
do { k--; } while (k > 10);              // runs at least once
for (int j = 0; j < 3; j++) Console.Write(j); // 012
foreach (var name in names) Console.Write(name);
```

- `break` exits the loop. `continue` skips to the next iteration.
- `foreach` works on any type with a `GetEnumerator()` method, such as arrays and lists.

## Questions

> [!question]
> What does `o is int i` do?

> [!answer]-
> It is a declaration pattern. Checks if `o` holds an `int`. If yes, declares a new `int` variable `i` holding `o`'s value. Needed because `o` is still typed `object`.

> [!question]
> Can a `switch` case with code fall through to the next case?

> [!answer]-
> No. It needs `break`, `return`, or `throw`. Only empty cases can stack.

> [!question]
> A switch expression has `>= 90 => "A"` before `< 0 or > 100 => "invalid"`. What does it return for 150?

> [!hint]
> Arms are checked in order.

> [!answer]-
> `"A"`. The first matching arm wins.

> [!question]
> What is the difference between `while` and `do`?

> [!answer]-
> `while` checks the condition first. `do` runs the body at least once, then checks.

## Sources

- [C# version history](https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/csharp-version-history) (switch expressions C# 8; `and`/`or`/`not` and relational patterns C# 9; extended property patterns C# 10)
- [Patterns](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/patterns) (declaration pattern: "if a match succeeds, assign an expression result to a declared variable")
- Price (2025), *C# 14 and .NET 10*, ch. 3: `if` p. 125; guard clauses p. 127; pattern matching with `if` p. 128; `switch` p. 129; patterns in `switch` p. 132; switch expressions p. 135; loops pp. 136–139.
- All snippets run on .NET 10.0.15.
