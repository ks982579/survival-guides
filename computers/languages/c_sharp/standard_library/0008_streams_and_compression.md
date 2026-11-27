# C# Streams and Compression

Read and write bytes and text with streams, dispose them with `using`, and compress with gzip and Brotli.

## What a stream is

A stream is a sequence of bytes you read from or write to. `Stream` (`System.IO`) is abstract. Concrete streams inherit from it. All streams implement `IDisposable`.

| Kind | Type | Namespace | Holds or does |
|---|---|---|---|
| Storage | `FileStream` | `System.IO` | Bytes in the filesystem |
| Storage | `MemoryStream` | `System.IO` | Bytes in memory |
| Storage | `NetworkStream` | `System.Net.Sockets` | Bytes over a network connection |
| Function | `GZipStream`, `DeflateStream`, `BrotliStream` | `System.IO.Compression` | Compress / decompress |
| Function | `CryptoStream` | `System.Security.Cryptography` | Encrypt / decrypt. See [AES encryption](0021_encryption_aes.md) |
| Helper | `StreamReader`, `StreamWriter` | `System.IO` | Text |
| Helper | `BinaryReader`, `BinaryWriter` | `System.IO` | .NET types as bytes (`ReadInt32` reads 4 bytes) |
| Helper | `XmlReader`, `XmlWriter` | `System.Xml` | XML |

Function streams cannot exist alone. They wrap another stream. Helpers wrap a stream too. Chain them into a pipeline: `StreamWriter` → `GZipStream` → `FileStream`. Wrapping a stream in a stream is the [Decorator pattern](../../../software_design/0003_design_patterns_in_csharp.md#decorator).

## Text: `StreamWriter` and `StreamReader`

```csharp
string[] callsigns = ["Husker", "Starbuck", "Apollo", "Boomer"];

using (StreamWriter writer = File.CreateText("callsigns.txt"))
{
    foreach (string s in callsigns) writer.WriteLine(s);
}

using (StreamReader reader = File.OpenText("callsigns.txt"))
{
    string? line;
    while ((line = reader.ReadLine()) is not null)
        Console.Write(line + " "); // Husker Starbuck Apollo Boomer
}
```

`reader.ReadToEnd()` returns the rest of the stream as one `string`.

## `Stream` members

| Member | Does |
|---|---|
| `CanRead`, `CanWrite`, `CanSeek` | What this stream supports |
| `Length`, `Position` | Total bytes; current position. May throw `NotSupportedException` if `CanSeek` is false. |
| `Read`, `ReadAsync`, `ReadByte` | Read bytes, advance `Position` |
| `Write`, `WriteAsync`, `WriteByte` | Write bytes |
| `Seek` | Move `Position` (random access) |
| `Flush` | Write buffered bytes to the underlying stream |
| `Close`, `Dispose` | Release resources. Same thing: `Dispose` calls `Close`. |

```csharp
using (FileStream fs = File.Open("callsigns.txt", FileMode.Open, FileAccess.Read, FileShare.Read))
{
    Console.WriteLine($"{fs.CanRead} {fs.CanWrite} {fs.CanSeek}"); // True False True
    Console.WriteLine((char)fs.ReadByte());  // H
    fs.Seek(2, SeekOrigin.Begin);
    Console.WriteLine((char)fs.ReadByte());  // s
    Console.WriteLine(fs.Position);          // 3
}
```

Writing to a read-only stream: `NotSupportedException: Stream does not support writing.`

## Dispose: `using`

Files are unmanaged resources. Release them when done. `using` generates a `try`/`finally` that calls `Dispose`, even if an exception is thrown.

```csharp
using (var w = new StreamWriter("a.txt"))   // using statement: disposed at the closing brace
{
    w.WriteLine("x");
}

{
    using var w2 = new StreamWriter("b.txt"); // using declaration (C# 8+): disposed at end of enclosing scope
    w2.WriteLine("x");
}
```

Forget to dispose and the text can stay in the writer's buffer:

```csharp
StreamWriter leaky = File.CreateText("leaky.txt");
leaky.Write("buffered");
Console.WriteLine(new FileInfo("leaky.txt").Length); // 0
leaky.Dispose();
Console.WriteLine(new FileInfo("leaky.txt").Length); // 8
```

Disposing a helper also disposes the stream it wraps. Pass the named argument `leaveOpen: true` to keep it open:

```csharp
var ms = new MemoryStream();
using (var w3 = new StreamWriter(ms, leaveOpen: true)) w3.Write("abc");
Console.WriteLine(ms.CanRead); // True   still open
using (var w4 = new StreamWriter(ms)) w4.Write("d");
Console.WriteLine(ms.CanRead); // False  disposed with the writer
```

`using` has two meanings: `using System.IO;` (using directive) imports a namespace. `using (x) { }` (using statement) disposes `x`.

## Compression

`GZipStream` and `BrotliStream` (`System.IO.Compression`) wrap a stream. `CompressionMode.Compress` to write, `CompressionMode.Decompress` to read. A `CompressionLevel` also works when writing.

```csharp
using System.IO.Compression;

string text = string.Join('\n', Enumerable.Repeat("<callsign>Husker</callsign>", 20));
File.WriteAllText("plain.xml", text);

using (FileStream file = File.Create("data.gz"))
using (GZipStream gz = new(file, CompressionMode.Compress))
using (StreamWriter w = new(gz))
{
    w.Write(text);
}

using (FileStream file = File.Create("data.br"))
using (BrotliStream br = new(file, CompressionLevel.SmallestSize))
using (StreamWriter w = new(br))
{
    w.Write(text);
}

Console.WriteLine($"{new FileInfo("plain.xml").Length} {new FileInfo("data.gz").Length} {new FileInfo("data.br").Length}");
// 559 54 40

using (GZipStream gz = new(File.OpenRead("data.gz"), CompressionMode.Decompress))
using (StreamReader r = new(gz))
{
    Console.WriteLine(r.ReadToEnd() == text); // True
}
```

Stacked `using` statements without braces each cover the next statement. Disposal runs inner to outer.

`new(file, ...)` with no type name is target-typed `new`: the type comes from the declared variable.

ZIP archives: `ZipFile` and `ZipArchive`, same namespace. .NET 10 adds async versions such as `ZipFile.ExtractToDirectoryAsync` and `ZipFile.CreateFromDirectoryAsync`.

## Random access without a stream (.NET 6+)

`File.OpenHandle` returns a `SafeFileHandle` (`Microsoft.Win32.SafeHandles`). `RandomAccess` (`System.IO`) reads and writes at a byte offset.

```csharp
using System.Text;
using Microsoft.Win32.SafeHandles;

using SafeFileHandle handle = File.OpenHandle("coffee.txt", FileMode.OpenOrCreate, FileAccess.ReadWrite);
RandomAccess.Write(handle, Encoding.UTF8.GetBytes("Café £4.39"), fileOffset: 0);
RandomAccess.Write(handle, Encoding.UTF8.GetBytes("5"), fileOffset: 9);
byte[] buffer = new byte[RandomAccess.GetLength(handle)];
RandomAccess.Read(handle, buffer, fileOffset: 0);
Console.WriteLine(Encoding.UTF8.GetString(buffer)); // Café £4539
```

Offsets count bytes, not characters. `é` and `£` take 2 bytes each in UTF-8, so offset 9 is the `.`, not the `3`. See [text encoding](0006_text_encoding.md).

## Questions

> [!question]
> What is the difference between a storage stream, a function stream, and a helper?

> [!answer]-
> A storage stream holds bytes somewhere (`FileStream`, `MemoryStream`). A function stream cannot exist alone; it wraps another stream to add work like compression (`GZipStream`). A helper wraps a stream to read or write text, .NET types, or XML (`StreamWriter`, `BinaryReader`, `XmlWriter`).

> [!question]
> What is the difference between `Close` and `Dispose` on a stream?

> [!answer]-
> None in effect. `Dispose` calls `Close`.

> [!question]
> You write to a `StreamWriter` and never dispose it. The file is 0 bytes. Why?

> [!answer]-
> The text is still in the writer's buffer. `Dispose` (or `Flush`) writes it out. Use `using`.

> [!question]
> When is a `using var w = ...;` declaration disposed?

> [!answer]-
> At the end of the enclosing scope. A `using (...) { }` statement disposes at its closing brace.

> [!question]
> You dispose a `StreamWriter` that wraps a `MemoryStream`. Is the `MemoryStream` still usable?

> [!answer]-
> No. Disposing the writer disposes the stream it wraps, unless you pass `leaveOpen: true`.

> [!question]
> Which `CompressionMode` do you pass to `GZipStream` to read a `.gz` file?

> [!answer]-
> `CompressionMode.Decompress`.

## Sources

- [CompressionLevel](https://learn.microsoft.com/en-us/dotnet/api/system.io.compression.compressionlevel)
- [using statement](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/using) (using statement vs using declaration)
- [using directive](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/using-directive)
- [new operator](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/new-operator) (target-typed `new`)
- [Named and optional arguments](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/named-and-optional-arguments)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 9: `Stream` members Table 9.3 pp. 475–476; storage, function, helper streams Tables 9.4–9.6 pp. 476–477; pipeline p. 478; `Close`/`Dispose` pp. 478, 482–483; `using` pp. 483–485; gzip and Brotli pp. 485–489; async ZIP APIs (.NET 10) pp. 489–490; `RandomAccess` (.NET 6+) pp. 490–491.
- All snippets run on .NET 10 (SDK 10.0.115), Linux. Run-verified: unflushed writer leaves the file at 0 bytes, `leaveOpen`, `NotSupportedException` on write to a read-only stream, compressed sizes, byte offsets in `RandomAccess`.
