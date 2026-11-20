# Strings and Text

`string` methods, comparing strings, `StringBuilder`, `char` helpers, and `SearchValues`.

| Namespace | Type | Use |
|---|---|---|
| `System` | `Char` (`char`) | One UTF-16 character |
| `System` | `String` (`string`) | Text. Immutable |
| `System.Text` | `StringBuilder` | Build text in many steps |
| `System.Text.RegularExpressions` | `Regex` | Pattern matching, see [regex](0005_regex.md) |
| `System.Globalization` | `CultureInfo`, `CompareOptions` | Culture rules for comparing and formatting |
| `System.Buffers` | `SearchValues<T>` | Fast search for a set of values |

## Read and slice

```csharp
string city = "London";
Console.WriteLine(city.Length); // 6
Console.WriteLine(city[0]);     // L
Console.WriteLine(city[^1]);    // n

string full = "Alan Shore";
int space = full.IndexOf(' ');            // 4, or -1 if not found
Console.WriteLine(full.Substring(0, space)); // Alan   (start, length)
Console.WriteLine(full.Substring(space + 1)); // Shore (start to end)
Console.WriteLine(full[..space]);         // Alan   range, same as Substring(0, space)
```

Indexes and ranges: see [arrays](../language/0003_arrays.md#indexes-and-ranges).

## Common members

Strings are immutable. Every method returns a **new** string; the original is unchanged.

| Member | Example | Result |
|---|---|---|
| `Split` | `"Paris,Tehran,New York".Split(',')` | `string[]` of 3 |
| `string.Join` | `string.Join(" => ", parts)` | `Paris => Tehran => New York` |
| `Trim`, `TrimStart`, `TrimEnd` | `"  hi  ".TrimStart()` | `"hi  "` |
| `ToUpper`, `ToLower` | `"abc".ToUpper()` | `ABC` |
| `Insert` | `"abc".Insert(1, "X")` | `aXbc` |
| `Remove` | `"abcdef".Remove(2, 3)` | `abf` (start, count) |
| `Replace` | `"a-b-c".Replace("-", "")` | `abc` |
| `StartsWith`, `EndsWith`, `Contains` | `"Microsoft".StartsWith('M')` | `True` |
| `string.Concat` | `string.Concat("a", "b")` | `ab`, same as `+` |
| `string.IsNullOrEmpty` | `string.IsNullOrEmpty("  ")` | `False` |
| `string.IsNullOrWhiteSpace` | `string.IsNullOrWhiteSpace(" \t\n")` | `True` |
| `string.Format` | `string.Format("{0} cost {1:N2}", "Apples", 0.39m)` | `Apples cost 0.39` |
| `string.Empty` | `string.Empty == ""` | `True` |

```csharp
string s = "abc";
s.ToUpper();          // result thrown away
Console.WriteLine(s); // abc
```

- `string.X` members are static: call them on the type, not on a variable.
- `string.Format` uses composite formatting: `{0}` is a format item for the first argument, `{1:N2}` for the second with format string `N2`.
- `StartsWith`, `EndsWith`, `Contains` take a `char` or a `string`. A `char` search is faster.

## StringBuilder

`+` in a loop makes a new string every time. `StringBuilder` (`System.Text`) edits one buffer.

```csharp
using System.Text;

var sb = new StringBuilder();
for (int i = 0; i < 3; i++)
{
    sb.Append(i).Append(',');
}
sb.Length--;                     // drop the last ','
Console.WriteLine(sb.ToString()); // 0,1,2
```

- Methods chain: `Append`, `AppendLine`, `Insert`, `Replace`, `Remove`. Call `ToString()` at the end.
- `EnsureCapacity(n)` presizes the buffer.

## Comparing strings

`Compare` and `CompareTo` return **negative**, **zero**, or **positive**. Do not test for `-1` or `1`: ordinal compare returns the character difference.

```csharp
using System.Globalization;

CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("en-US");
Console.WriteLine(string.Compare("Mark", "MARK"));                     // -1  culture: lowercase sorts first
Console.WriteLine(string.Compare("Mark", "MARK", ignoreCase: true));   // 0
Console.WriteLine(string.Compare("Mark", "MARK", StringComparison.Ordinal)); // 32  char codes: 'a' - 'A'
Console.WriteLine("Mark" == "MARK");                                   // False  == is ordinal
Console.WriteLine(string.Equals("Mark", "MARK", StringComparison.OrdinalIgnoreCase)); // True
Console.WriteLine("Microsoft".Contains("micro", StringComparison.OrdinalIgnoreCase)); // True

CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("de-DE");
Console.WriteLine(string.Compare("Strasse", "Straße",
    CultureInfo.CurrentCulture, CompareOptions.IgnoreNonSpace));      // 0
Console.WriteLine(string.Compare("Strasse", "Straße",
    StringComparison.InvariantCultureIgnoreCase));                    // -1
```

`ignoreCase: true` is a named argument: matched to the parameter by name, not position.

| `StringComparison` | Rules |
|---|---|
| `Ordinal`, `OrdinalIgnoreCase` | Raw char codes. Fast, culture-free. Use for keys, IDs, file names |
| `CurrentCulture`, `CurrentCultureIgnoreCase` | The current culture's sort rules. Use for text shown to users |
| `InvariantCulture`, `InvariantCultureIgnoreCase` | Fixed culture-neutral rules |

- Culture rules differ: German treats `ß` like `ss` under some options; traditional Spanish treats `ll` as one letter.

### Numeric ordering (.NET 10+)

```csharp
var numeric = StringComparer.Create(CultureInfo.CurrentCulture, CompareOptions.NumericOrdering);
Console.WriteLine(numeric.Equals("07", "7")); // True
string[] oses = ["Windows 10", "Windows 8", "Windows 11"];
Console.WriteLine(string.Join(", ", oses.Order(numeric))); // Windows 8, Windows 10, Windows 11
Console.WriteLine(string.Join(", ", oses.Order()));        // Windows 10, Windows 11, Windows 8
```

## char helpers

Static methods on `char`. Each also has a `(string, int index)` overload.

```csharp
Console.WriteLine(char.IsDigit('7'));       // True
Console.WriteLine(char.IsLetter('7'));      // False
Console.WriteLine(char.IsUpper("aB", 1));   // True
Console.WriteLine(char.IsWhiteSpace('\t')); // True
```

Also: `IsLower`, `IsSeparator`, `IsSymbol`.

## SearchValues

Precompute a set once, search many times. Searches run on spans (`ReadOnlySpan<char>`).

```csharp
using System.Buffers;

SearchValues<char> vowels = SearchValues.Create("AEIOUaeiou");          // (.NET 8+)
Console.WriteLine("Fred".AsSpan().IndexOfAny(vowels));                  // 2

SearchValues<string> names = SearchValues.Create(
    ["Cassian", "Luthen"], StringComparison.OrdinalIgnoreCase);        // strings (.NET 9+)
Console.WriteLine("In Andor, CASSIAN returns".AsSpan().IndexOfAny(names)); // 10
```

## Questions

> [!question]
> `string s = "abc"; s.ToUpper();` What is `s` now?

> [!answer]-
> Still `abc`. Strings are immutable; `ToUpper` returns a new string, which was discarded.

> [!question]
> When use `StringBuilder` over `+`?

> [!answer]-
> When building a string in many steps, e.g. in a loop. `+` makes a new string every time; `StringBuilder` edits one buffer.

> [!question]
> Can you rely on `string.Compare` returning `-1`, `0` or `1`?

> [!answer]-
> No. It returns negative, zero, or positive. `string.Compare("Mark", "MARK", StringComparison.Ordinal)` returns `32`.

> [!question]
> Which `StringComparison` for comparing IDs or file names, and which for sorting text shown to users?

> [!answer]-
> IDs and file names: `Ordinal` or `OrdinalIgnoreCase`. Text for users: `CurrentCulture`.

> [!question]
> How do you sort `"Windows 10"`, `"Windows 8"` so 8 comes first?

> [!answer]-
> Use a comparer with `CompareOptions.NumericOrdering` (.NET 10+): `StringComparer.Create(CultureInfo.CurrentCulture, CompareOptions.NumericOrdering)`.

> [!question]
> `string.IsNullOrEmpty("  ")` vs `string.IsNullOrWhiteSpace("  ")`?

> [!answer]-
> `False` vs `True`. Spaces are not empty, but they are whitespace.

## Sources

- [Best practices for comparing strings in .NET](https://learn.microsoft.com/en-us/dotnet/standard/base-types/best-practices-strings)
- [String.Compare](https://learn.microsoft.com/en-us/dotnet/api/system.string.compare)
- [Composite formatting](https://learn.microsoft.com/en-us/dotnet/standard/base-types/composite-formatting) (format items; index 0 is the first object)
- [Named and optional arguments](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/named-and-optional-arguments)
- [StringBuilder](https://learn.microsoft.com/en-us/dotnet/api/system.text.stringbuilder)
- Price (2025), *C# 14 and .NET 10*, ch. 8: text types p. 413; length, chars, Split, Substring p. 413–415; StartsWith/Contains p. 415–416; comparing p. 416–418; numeric ordering p. 418–419; other members p. 419–420; StringBuilder p. 420–421; char methods p. 421; SearchValues p. 421–422.
- Ordinal `Compare` returning `32` and `IndexOf` returning `-1` confirmed by run. All snippets run on .NET 10 SDK 10.0.115 (Linux, ICU culture data).
