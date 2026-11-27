# Regular Expressions

`Regex` in `System.Text.RegularExpressions`: match, extract, replace, split, and source-generated regexes.

## Match

```csharp
using System.Text.RegularExpressions;

Regex anyDigit = new(@"\d");
Console.WriteLine(anyDigit.IsMatch("bob30smith")); // True   a digit anywhere
Regex digitsOnly = new(@"^\d+$");
Console.WriteLine(digitsOnly.IsMatch("34"));       // True
Console.WriteLine(digitsOnly.IsMatch("bob30"));    // False  ^ and $ pin start and end
```

- Use a verbatim string literal `@"..."` so `\d` reaches the regex unchanged. In a normal string, `"\d"` fails: `error CS1009: Unrecognized escape sequence`. Without `@`, write `"\\d"`.
- Forgetting `^...$` is the classic bug: `\d` alone accepts any input with one digit in it.

## Syntax

`^` and `$` are anchors. `\d`, `\s`, `\w`, `[...]`, `[^...]` (negation), and `.` (wildcard) are character classes. `\.` and `\^` are character escapes.

| Symbol | Meaning | Symbol | Meaning |
|---|---|---|---|
| `^` | Start of input | `$` | End of input |
| `\d` | Digit | `\D` | Non-digit |
| `\s` | Whitespace | `\S` | Non-whitespace |
| `\w` | Word character | `\W` | Non-word character |
| `[A-Za-z0-9]` | Ranges | `[aeiou]` | Set |
| `[^aeiou]` | Not in set | `.` | Any char except newline |
| `\.` | A literal `.` | `\^` | A literal `^` |

| Quantifier | Meaning | Quantifier | Meaning |
|---|---|---|---|
| `+` | One or more | `*` | Zero or more |
| `?` | Zero or one | `{3}` | Exactly 3 |
| `{3,5}` | 3 to 5 | `{3,}` | 3 or more |
| `{0,3}` | Up to 3 | `{,3}` | **Not** "up to 3". Matches the literal text `{,3}` |

```csharp
Console.WriteLine(Regex.IsMatch("dog", "^d.g$"));               // True
Console.WriteLine(Regex.IsMatch("dog", @"^d\.g$"));             // False  needs a real dot
Console.WriteLine(Regex.IsMatch("dg", "^d.+g$"));               // False  .+ needs one or more
Console.WriteLine(Regex.IsMatch("dg", "^d.*g$"));               // True   .* allows zero
Console.WriteLine(Regex.IsMatch("AB123", @"^[A-Z]{2}\d{3}$"));  // True
Console.WriteLine(Regex.IsMatch("bc", "^a{,3}bc$"));            // False
Console.WriteLine(Regex.IsMatch("a{,3}bc", "^a{,3}bc$"));       // True
Console.WriteLine(Regex.IsMatch("AbC", "^[a-z]+$", RegexOptions.IgnoreCase)); // True
```

## Extract, replace, split

```csharp
Match m = Regex.Match("Order 42 shipped", @"(\d+)");
Console.WriteLine(m.Success);         // True
Console.WriteLine(m.Value);           // 42
Console.WriteLine(m.Groups[1].Value); // 42  group 0 is the whole match
Console.WriteLine(m.Index);           // 6

Match date = Regex.Match("2025-11-20", @"(?<year>\d{4})-(?<month>\d{2})");
Console.WriteLine(date.Groups["month"].Value); // 11  named group

foreach (Match x in Regex.Matches("a1b22c333", @"\d+"))
{
    Console.Write($"{x.Value} ");     // 1 22 333
}
Console.WriteLine();

Console.WriteLine(Regex.Replace("a1b22c333", @"\d+", "#"));          // a#b#c#
Console.WriteLine(string.Join("|", Regex.Split("a1b22c", @"\d+")));  // a|b|c
```

`( )` is a grouping construct: it captures the matched text, numbered from 1. `(?<month>...)` captures into a named group.

| Method | Returns |
|---|---|
| `IsMatch` | `bool` |
| `Match` | First `Match` (check `.Success`) |
| `Matches` | `MatchCollection` of all matches |
| `Replace` | New string |
| `Split` | `string[]` |

Each has an instance form (`regex.IsMatch(input)`) and a static form (`Regex.IsMatch(input, pattern)`).

### Split CSV with quoted commas

`string.Split(',')` breaks `"Monsters, Inc."` in two. A regex can respect the quotes:

```csharp
string films = """
"Monsters, Inc.","I, Tonya","Lock, Stock and Two Smoking Barrels"
""";
Console.WriteLine(films.Split(',').Length); // 6  wrong: split inside quotes
Regex csv = new("(?:^|,)(?=[^\"]|(\")?)\"?((?(1)[^\"]*|[^,\"]*))\"?(?=,|$)");
foreach (Match film in csv.Matches(films))
{
    Console.WriteLine(film.Groups[2].Value);
}
// Monsters, Inc.
// I, Tonya
// Lock, Stock and Two Smoking Barrels
```

This pattern expects no spaces after the commas.

`films` is a raw string literal (`"""`): quotes inside need no escaping. The pattern uses a noncapturing group `(?:...)`, a zero-width positive lookahead assertion `(?=...)`, and the alternation construct `(?(1)yes|no)`: match *yes* if group 1 matched, else *no*.

## Performance: source-generated regex

| Way | Cost |
|---|---|
| `new Regex(pattern)` | Parsed at run time, then interpreted |
| `new Regex(pattern, RegexOptions.Compiled)` | Slower to create (compiled to IL, then JIT). Faster to run many times |
| `[GeneratedRegex]` (.NET 7+) | Code generated at build time by a [source generator](../language/0017_source_generators.md). No run-time parse or compile |

```csharp
using System.Text.RegularExpressions;

partial class Program
{
    [GeneratedRegex(@"^\d+$")]
    private static partial Regex DigitsOnly { get; }   // partial property (C# 13+)

    [GeneratedRegex(@"^\d+$", RegexOptions.IgnoreCase)]
    private static partial Regex DigitsOnlyMethod();   // partial method (.NET 7+)
}
```

```csharp
Console.WriteLine(DigitsOnly.IsMatch("123"));          // True
Console.WriteLine(DigitsOnlyMethod().IsMatch("12a"));  // False
```

- The class must be `partial`. In a top-level-statements file, the implicit class is `Program`.
- Partial properties on C# 12 or earlier fail with `error CS8703: The modifier 'partial' is not valid for this item in C# 12.0.`
- `IsMatch` also takes a `ReadOnlySpan<char>` (.NET 7+).
- `[StringSyntax(StringSyntaxAttribute.Regex)]` (`System.Diagnostics.CodeAnalysis`, .NET 7+) on a `string` field or parameter tells the editor to color and check it as a regex.

## Questions

> [!question]
> Why does `new Regex(@"\d").IsMatch("bob30smith")` return `True`, and how do you accept digits only?

> [!answer]-
> `\d` matches one digit anywhere in the input. Use `^\d+$`: `^` and `$` pin start and end, `+` means one or more.

> [!question]
> Does `{,3}` mean "up to three"?

> [!answer]-
> No. It matches the literal text `{,3}`. Use `{0,3}`.

> [!question]
> What is the difference between `^d.+g$` and `^d.*g$` for input `dg`?

> [!answer]-
> `.+` needs one or more characters, so `False`. `.*` allows zero, so `True`.

> [!question]
> In a `Match`, what is `Groups[0]` vs `Groups[1]`?

> [!answer]-
> `Groups[0]` is the whole match. `Groups[1]` is the first `( )` capture group.

> [!question]
> Which is the preferred way to make a fast, reusable regex on .NET 7+?

> [!answer]-
> `[GeneratedRegex(pattern)]` on a `static partial` method or (C# 13+) property in a `partial` class. The source generator builds the code at build time.

## Sources

- [Regular expression source generators](https://learn.microsoft.com/en-us/dotnet/standard/base-types/regular-expression-source-generators)
- [Regular expression language quick reference](https://learn.microsoft.com/en-us/dotnet/standard/base-types/regular-expression-language-quick-reference) (anchors, character classes, character escapes, grouping and alternation constructs)
- [Verbatim string literal](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/tokens/verbatim) and [raw string literal](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/tokens/raw-string)
- Price (2025), *C# 14 and .NET 10*, ch. 8: digits example p. 423–424; performance p. 424; syntax tables p. 424–426; CSV split p. 426–428; `[StringSyntax]` p. 428–431; compiled and `[GeneratedRegex]` p. 431–433.
- C# 13 requirement for partial properties confirmed by the compiler (`LangVersion=12`). All snippets run on .NET 10 SDK 10.0.115.
