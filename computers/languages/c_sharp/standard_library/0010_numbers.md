# Numbers, Random and Guid

Number types beyond `int` and `double`, big multiplication, random numbers, and GUIDs.

## Number types

| Namespace | Types | What |
|---|---|---|
| `System` | `SByte`, `Int16`, `Int32`, `Int64`, `Int128` | Signed integers |
| `System` | `Byte`, `UInt16`, `UInt32`, `UInt64`, `UInt128` | Unsigned integers |
| `System` | `Half`, `Single`, `Double` | Floating point |
| `System` | `Decimal` | Accurate reals (money) |
| `System.Numerics` | `BigInteger`, `Complex`, `Quaternion` | Huge integers, complex numbers |

- `Half` (.NET 5+) and `Int128`/`UInt128` (.NET 7+) have no C# keyword alias. Write `Half`, `Int128`.
- Keyword aliases (`int`, `double`, ...): see [syntax](../language/0000_syntax.md#built-in-types).

## BigInteger

```csharp
using System.Numerics;

Console.WriteLine(ulong.MaxValue);   // 18446744073709551615
BigInteger big = BigInteger.Parse("123456789012345678901234567890");
Console.WriteLine($"{big:N0}");      // 123,456,789,012,345,678,901,234,567,890
Console.WriteLine(BigInteger.Pow(2, 100)); // 1267650600228229401496703205376
```

- `:N0` is a standard numeric format string: `N` (number, with group separators), precision specifier `0` (no decimal places).
- No fixed max like `ulong`. Since .NET 9, length is capped at $2^{31}-1$ bits (about 256 MB).

## BigMul: multiply without overflow

```csharp
int a = 2_000_000_000, b = 2;
Console.WriteLine(a * b);                  // -294967296  overflow, wraps
Console.WriteLine(Math.BigMul(a, b));      // 4000000000  returns long
Console.WriteLine(int.BigMul(a, b));       // 4000000000  returns long
Console.WriteLine(long.BigMul(1L, 2L).GetType()); // System.Int128
```

- `_` in `2_000_000_000` is a digit separator. It does not change the value.
- Integer arithmetic runs in an unchecked context by default: overflow discards the high bits instead of throwing.
- `int.BigMul`, `long.BigMul`, ... (.NET 9+) return the next larger type.

## Complex

```csharp
Complex c1 = new(real: 4, imaginary: 2);
Complex c2 = new(real: 3, imaginary: 7);
Console.WriteLine(c1 + c2);        // <7; 9>
Console.WriteLine((c1 + c2).Real); // 7
```

## Random (not for security)

```csharp
Random r = Random.Shared;             // shared instance (.NET 6+)
int die = r.Next(1, 7);               // 1 to 6: max is exclusive
double d = r.NextDouble();            // >= 0.0 and < 1.0
byte[] bytes = new byte[4];
r.NextBytes(bytes);                   // fills the array

string[] picks = r.GetItems(["a", "b", "c"], 5); // 5 random picks, repeats allowed (.NET 8+)
int[] deck = [1, 2, 3, 4, 5];
r.Shuffle(deck);                      // in place (.NET 8+)

Random seeded1 = new(Seed: 42), seeded2 = new(Seed: 42);
Console.WriteLine(seeded1.Next(1, 7) == seeded2.Next(1, 7)); // True  same seed, same sequence
```

| Method | Returns |
|---|---|
| `Next(min, max)` | `int`, `min` inclusive, `max` **exclusive** |
| `NextInt64` | `long` |
| `NextDouble` / `NextSingle` | `double` / `float` in `[0.0, 1.0)` |
| `NextBytes(byte[])` | Fills the array |

- `Random` is pseudo-random. For cryptography use `RandomNumberGenerator` (`System.Security.Cryptography`). See [random numbers for security](0019_cryptography_basics.md#random-numbers-for-security).
- `Seed: 42` is a named argument. The constructor parameter is `Seed`, capital S. It breaks the camelCase convention.

## Guid

`System.Guid` is a 128-bit struct. `NewGuid` creates a Version 4 UUID (RFC 4122). `CreateVersion7` follows the Version 7 format (RFC 9562).

```csharp
Console.WriteLine(Guid.Empty);    // 00000000-0000-0000-0000-000000000000
Guid g4 = Guid.NewGuid();         // random (UUID v4)
Console.WriteLine(g4.Version);    // 4
Guid g7 = Guid.CreateVersion7();  // timestamp first (UUID v7, .NET 9+)
Console.WriteLine(g7.Version);    // 7
Console.WriteLine(Guid.TryParse("not a guid", out _)); // False

Guid early = Guid.CreateVersion7(DateTimeOffset.UtcNow);
Guid later = Guid.CreateVersion7(DateTimeOffset.UtcNow.AddMilliseconds(5));
Console.WriteLine(early.CompareTo(later) < 0); // True  v7 sorts by time
```

- v7 starts with a 48-bit Unix-epoch millisecond timestamp. Good for database keys: new rows sort last.
- `Parse` / `TryParse` turn a string into a `Guid`. `out _` is a discard: the parsed value is not needed.

## Questions

> [!question]
> What range does `Random.Shared.Next(1, 7)` return?

> [!answer]-
> 1 to 6. The max is exclusive.

> [!question]
> `int a = 2_000_000_000; a * 2` prints what, and how do you get the right answer?

> [!answer]-
> `-294967296` (overflow wraps). Use `Math.BigMul(a, 2)` or `int.BigMul(a, 2)`, which return a `long`: `4000000000`.

> [!question]
> Which namespace holds `BigInteger` and `Complex`?

> [!answer]-
> `System.Numerics`.

> [!question]
> Why use `Guid.CreateVersion7` over `Guid.NewGuid` for database keys?

> [!answer]-
> v7 starts with a timestamp, so values sort by creation time. `NewGuid` (v4) is random.

> [!question]
> Is `Random` fine for generating passwords or keys?

> [!answer]-
> No. It is pseudo-random. Use `RandomNumberGenerator` from `System.Security.Cryptography`.

## Sources

- [Guid.CreateVersion7](https://learn.microsoft.com/en-us/dotnet/api/system.guid.createversion7)
- [Random class](https://learn.microsoft.com/en-us/dotnet/api/system.random)
- [Guid.NewGuid](https://learn.microsoft.com/en-us/dotnet/api/system.guid.newguid) (Version 4 UUID)
- [Standard numeric format strings](https://learn.microsoft.com/en-us/dotnet/standard/base-types/standard-numeric-format-strings) (`N`, precision specifier)
- [Integral numeric types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/integral-numeric-types) (digit separator)
- [Arithmetic operators](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/arithmetic-operators) (unchecked context is the default; overflow truncates)
- [Named and optional arguments](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/named-and-optional-arguments)
- [Discards](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/patterns/discards) (`out _`)
- Price (2025), *C# 14 and .NET 10*, ch. 8: number types p. 405–406; BigInteger p. 406–407; BigMul p. 407–408; Complex p. 408; Random p. 408–411; Guid p. 411–413.
- All snippets run on .NET 10 SDK 10.0.115. `long.BigMul` returning `Int128` and `Guid.Version` values confirmed by run.
