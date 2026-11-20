# C# Text Encoding

Turn strings into bytes and back with `Encoding` (`System.Text`), and choose the encoding a file is written in.

## Encodings

.NET stores `char` and `string` as UTF-16 internally. Files and networks need bytes, so text is encoded on the way out and decoded on the way in.

| Encoding | Property | Bytes per code point |
|---|---|---|
| ASCII | `Encoding.ASCII` | 1 (7 bits). Only 128 code points. |
| UTF-8 | `Encoding.UTF8` | 1 to 4 |
| UTF-16 | `Encoding.Unicode` | 2 or 4 (one or two 16-bit code units; two = a surrogate pair) |
| UTF-32 | `Encoding.UTF32` | 4. Fixed length. |
| Latin-1 | `Encoding.Latin1` | 1 |
| UTF-7 | `Encoding.UTF7` | Obsolete. Insecure. Compiler warns `SYSLIB0001`. |

`Encoding.Default` is UTF-8 on .NET Core and later. On .NET Framework it was the system's active code page.

## Encode and decode

`GetBytes` encodes. `GetString` decodes.

```csharp
using System.Text;

string message = "Café £4.39";
Console.WriteLine(message.Length); // 10  chars
foreach (Encoding e in new[] { Encoding.ASCII, Encoding.UTF8, Encoding.Unicode, Encoding.UTF32, Encoding.Latin1 })
{
    byte[] bytes = e.GetBytes(message);
    Console.WriteLine($"{e.WebName,-10} {bytes.Length,2} {e.GetString(bytes)}");
}
// us-ascii   10 Caf? ?4.39
// utf-8      12 Café £4.39
// utf-16     20 Café £4.39
// utf-32     40 Café £4.39
// iso-8859-1 10 Café £4.39
Console.WriteLine(Convert.ToHexString(Encoding.UTF8.GetBytes("é"))); // C3A9
```

- ASCII cannot store `é` or `£`. It writes `?` (byte 63). The data is lost.
- UTF-8 needs 2 bytes each for `é` and `£`: 12 bytes for 10 characters.
- `string.Length` counts UTF-16 `char`s (code units), not bytes.
- `{e.WebName,-10}`: `-10` is the width component of the interpolated string. Negative = left-aligned, padded to at least 10 characters.

## Encoding in files

`StreamReader`, `StreamWriter`, and the `File` helpers take an optional `Encoding`. Writing encodes. Reading decodes.

```csharp
using (var w = new StreamWriter("utf16.txt", append: false, Encoding.Unicode)) w.Write("é");
Console.WriteLine(new FileInfo("utf16.txt").Length); // 4  2-byte BOM + 2 bytes
using (var w = new StreamWriter("utf8.txt")) w.Write("é");
Console.WriteLine(new FileInfo("utf8.txt").Length);  // 2  default: UTF-8, no BOM
File.WriteAllText("utf8bom.txt", "é", Encoding.UTF8);
Console.WriteLine(new FileInfo("utf8bom.txt").Length); // 5  3-byte BOM + 2 bytes
Console.WriteLine(File.ReadAllText("utf16.txt"));      // é  BOM detected on read
```

`using (...) w.Write(...);` is a using statement with one statement as its body: the writer is disposed after that statement, before `Length` is read. See [streams](0008_streams_and_compression.md).

| Writer | Encoding | BOM |
|---|---|---|
| `new StreamWriter(path)` | UTF-8 | No |
| `File.WriteAllText(path, text)` | UTF-8 | No |
| Any of the above with `Encoding.UTF8` | UTF-8 | Yes, 3 bytes |
| With `Encoding.Unicode` | UTF-16 | Yes, 2 bytes |

BOM = byte order mark: bytes at the start of a file that mark its encoding.

Pick an encoding the other system expects. If you get to choose, pick the one with the fewest bytes that still stores every character you need. Usually UTF-8.

## Questions

> [!question]
> How many bytes does UTF-8 use per character?

> [!answer]-
> 1 to 4 per code point. `é` and `£` take 2 each.

> [!question]
> What happens to `é` when you encode with `Encoding.ASCII`?

> [!answer]-
> It becomes `?` (byte 63). ASCII has only 128 code points. The character is lost.

> [!question]
> What is `Encoding.Default` on .NET 10?

> [!answer]-
> UTF-8. On .NET Framework it was the system's active code page.

> [!question]
> `new StreamWriter(path)` vs `new StreamWriter(path, false, Encoding.UTF8)`. What differs in the file?

> [!answer]-
> Both write UTF-8. The default writes no BOM. `Encoding.UTF8` writes a 3-byte BOM first.

> [!question]
> Which encoding does .NET use for `string` in memory?

> [!answer]-
> UTF-16.

## Sources

- [Encoding.Default](https://learn.microsoft.com/en-us/dotnet/api/system.text.encoding.default) (UTF-8 on .NET Core and later; active code page on .NET Framework)
- [StreamWriter constructor](https://learn.microsoft.com/en-us/dotnet/api/system.io.streamwriter.-ctor) (default UTF-8 without BOM, unlike `Encoding.UTF8`)
- [Introduction to character encoding in .NET](https://learn.microsoft.com/en-us/dotnet/standard/base-types/character-encoding-introduction) (code unit, surrogate pair)
- [String interpolation](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/tokens/interpolated) (width component: negative = left-aligned)
- [using statement](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/using)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 9: encodings Table 9.7, UTF-7 warning, UTF-16 internal pp. 491–494; encoding in `StreamReader`/`StreamWriter` p. 494.
- All snippets run on .NET 10 (SDK 10.0.115), Linux. Run-verified: byte counts, `?` substitution, BOM sizes, `Encoding.Default.WebName` = `utf-8`, `SYSLIB0001` warning for `Encoding.UTF7`.
