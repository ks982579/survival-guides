# C# Files and Paths

Build paths, manage directories and files, and read file info. All types here live in `System.IO` (implicit using directive) except `Environment` (`System`).

## Paths: `Path`

Separators differ by OS. Windows uses `\`, Linux and macOS use `/`. Never hard-code them. Build paths with `Path.Combine`.

```csharp
string dir = Path.Combine("data", "out");
string file = Path.Combine(dir, "notes.txt");
Console.WriteLine(file);                                  // data/out/notes.txt  (Linux)
Console.WriteLine(Path.DirectorySeparatorChar);           // /  (Linux; \ on Windows)
Console.WriteLine(Path.GetDirectoryName(file));           // data/out
Console.WriteLine(Path.GetFileName(file));                // notes.txt
Console.WriteLine(Path.GetFileNameWithoutExtension(file)); // notes
Console.WriteLine(Path.GetExtension(file));               // .txt  (dot included)
Console.WriteLine(Path.ChangeExtension(file, ".bak"));    // data/out/notes.bak
```

| Member | Does |
|---|---|
| `GetRandomFileName()` | Returns a random name like `ffxxyfa1.cbe`. Creates nothing. |
| `GetTempFileName()` | Creates a zero-byte file in the temp folder and returns its path. |
| `GetTempPath()` | Temp folder path. |
| `GetFullPath(p)` | Absolute path, resolved against the current directory. |
| `Exists(p)` (.NET 7+) | True if a file or directory exists at `p`. |

`Combine` vs `Join` when a later part is rooted:

```csharp
Console.WriteLine(Path.Combine("a", "/b")); // /b   earlier parts dropped
Console.WriteLine(Path.Join("a", "/b"));    // a/b
```

Use `Join` when later parts come from user input.

## Special folders: `Environment`

```csharp
string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
string cwd = Environment.CurrentDirectory; // same as Directory.GetCurrentDirectory()
```

`SpecialFolder.Personal` and `SpecialFolder.MyDocuments` returned the same path in a run on .NET 10, Linux.

## Directories: `Directory`

```csharp
Console.WriteLine(Directory.Exists(dir)); // False
Directory.CreateDirectory(dir);           // creates "data" and "data/out"
Directory.CreateDirectory(dir);           // already exists: no error
Console.WriteLine(Directory.Exists(dir)); // True
```

| Call | Does |
|---|---|
| `CreateDirectory(p)` | Creates every missing directory in `p`. |
| `GetFiles(p)` / `GetDirectories(p)` | Arrays of paths. |
| `EnumerateFiles(p)` | Like `GetFiles`, but returns `IEnumerable<string>`. |
| `Delete(p)` | Deletes an empty directory. Not empty: `IOException: Directory not empty`. |
| `Delete(p, recursive: true)` | Deletes the directory and everything inside. |

## Files: `File`

Static helpers. Each takes a path string.

```csharp
File.WriteAllText(file, "Hello, C#!\n");           // create or overwrite
File.AppendAllText(file, "Line 2\n");              // create if missing, else append
File.AppendAllLines(file, ["Line 3", "Line 4"]);
Console.WriteLine(File.ReadAllLines(file).Length); // 4
Console.WriteLine(File.Exists(file));              // True
File.Copy(file, Path.ChangeExtension(file, ".bak"), overwrite: true);
```

`["Line 3", "Line 4"]` is a collection expression. `overwrite: true` is a named argument.

| Method | Returns | Note |
|---|---|---|
| `ReadAllText` / `ReadAllLines` | `string` / `string[]` | Loads the whole file into memory. |
| `ReadLines` | `IEnumerable<string>` | Can start enumerating before the whole file is read. Better for big files. |
| `WriteAllText` / `WriteAllLines` | `void` | Creates or overwrites. |
| `AppendAllText` / `AppendAllLines` | `void` | Creates if missing, else appends. |
| `Copy(src, dst)` | `void` | `dst` exists: `IOException`. Pass `overwrite: true` to replace. |
| `Move(src, dst)` | `void` | Move or rename. |
| `Delete(p)` | `void` | Missing file: no exception. |
| `OpenText` | `StreamReader` | Read text. |
| `CreateText` | `StreamWriter` | Overwrites and truncates. |
| `AppendText` | `StreamWriter` | Creates if missing. |
| `Open` | `FileStream` | Byte access; takes `FileMode`, `FileAccess`, `FileShare`. |
| `OpenRead` / `OpenWrite` | `FileStream` | `OpenWrite` overwrites from the start but does not truncate. |
| `Create` | `FileStream` | Overwrites and truncates. |

Streams returned by these must be disposed. See [streams](0008_streams_and_compression.md).

## Open options: `FileMode`, `FileAccess`, `FileShare`

```csharp
using FileStream fs = File.Open(file, FileMode.Open, FileAccess.Read, FileShare.Read);
```

This is a using declaration: `fs` is disposed at the end of the enclosing scope.

| Enum | Controls | Example values |
|---|---|---|
| `FileMode` | What to do with the file | `Open`, `Create`, `CreateNew`, `OpenOrCreate`, `Append`, `Truncate` |
| `FileAccess` | What this code may do | `Read`, `Write`, `ReadWrite` |
| `FileShare` | What other processes may do while it is open | `None`, `Read`, `Write`, `ReadWrite` |

`FileMode.CreateNew` on an existing file throws `IOException`.

## File info: `FileInfo` and `DirectoryInfo`

Instance classes. Make one object, then call many members on it. Both inherit from `FileSystemInfo`.

```csharp
var info = new FileInfo(file);
Console.WriteLine(info.Length);     // 32  (bytes)
Console.WriteLine(info.Name);       // notes.txt
Console.WriteLine(info.Extension);  // .txt
Console.WriteLine(info.IsReadOnly); // False
```

| Class | Extra members (examples) |
|---|---|
| `FileSystemInfo` (both) | `Exists`, `FullName`, `Name`, `Extension`, `CreationTime`, `LastAccessTime`, `LastWriteTime`, `Attributes`, `Delete()`, `Refresh()` |
| `FileInfo` | `Length`, `Directory`, `DirectoryName`, `IsReadOnly`, `CopyTo`, `MoveTo`, `OpenRead`, `OpenText`, `CreateText`, `AppendText` |
| `DirectoryInfo` | `Parent`, `Root`, `Create`, `CreateSubdirectory`, `GetFiles`, `EnumerateFiles`, `GetDirectories`, `MoveTo` |

Gotcha: the object caches its state. Call `Refresh()` to see changes on disk.

```csharp
File.Delete(file);
Console.WriteLine(info.Exists); // True   stale
info.Refresh();
Console.WriteLine(info.Exists); // False
```

## `File` vs `FileInfo`

| | `File` / `Directory` | `FileInfo` / `DirectoryInfo` |
|---|---|---|
| Kind | Static methods | Instance object |
| Path | Passed on every call | Stored once in the object |
| Good for | One-off operations | Many operations on the same file |

## Questions

> [!question]
> Why use `Path.Combine` instead of `"data" + "\\" + "out"`?

> [!answer]-
> The directory separator differs by OS: `\` on Windows, `/` on Linux and macOS. `Path.Combine` uses the right one.

> [!question]
> What does `Path.Combine("a", "/b")` return, and what does `Path.Join` return?

> [!answer]-
> `Combine` returns `/b`: a rooted later part drops the earlier parts. `Join` returns `a/b`.

> [!question]
> What is the difference between `Path.GetTempFileName()` and `Path.GetRandomFileName()`?

> [!answer]-
> `GetTempFileName` creates a zero-byte file in the temp folder and returns its path. `GetRandomFileName` only returns a name and creates nothing.

> [!question]
> `Directory.Delete(p)` throws `IOException: Directory not empty`. Fix?

> [!answer]-
> `Directory.Delete(p, recursive: true)`.

> [!question]
> You read `info.Exists` after deleting the file. It says `True`. Why?

> [!answer]-
> `FileInfo` caches its state. Call `info.Refresh()` first.

> [!question]
> `File.ReadAllLines` vs `File.ReadLines` for a large file?

> [!answer]-
> `ReadAllLines` loads the whole file into memory before returning. With `ReadLines` you can start enumerating before the whole file is read, so it is better for big files.

## Sources

- [Path.Combine](https://learn.microsoft.com/en-us/dotnet/api/system.io.path.combine) (rooted later argument resets the path; use `Join` for user input)
- [File.ReadLines](https://learn.microsoft.com/en-us/dotnet/api/system.io.file.readlines) (vs `ReadAllLines`)
- [File.Delete](https://learn.microsoft.com/en-us/dotnet/api/system.io.file.delete) (missing file: no exception)
- [using statement](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/using) (using declaration disposes at end of scope)
- [using directive](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/using-directive) (implicit `global using` directives)
- [Collection expressions](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/collection-expressions)
- [Named and optional arguments](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/named-and-optional-arguments)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 9: separators p. 466; `Directory`, `Path.Exists` .NET 7+ pp. 468–469; `File` pp. 470–471; `Path` methods, `GetTempFileName` vs `GetRandomFileName` p. 472; `FileInfo`/`DirectoryInfo` Table 9.1 pp. 472–473; `FileMode`/`FileAccess`/`FileShare`, `File` Table 9.2 pp. 473–475.
- All snippets run on .NET 10 (SDK 10.0.115), Linux. Run-verified: `Combine` vs `Join`, `CreateDirectory` twice, non-empty `Delete` error, `Copy` without `overwrite` throws `IOException`, `Delete` on a missing file does not throw, `CreateNew` on an existing file throws, stale `Exists` until `Refresh()`, `Personal` == `MyDocuments`.
