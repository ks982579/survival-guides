# C# Guide

Guide lives at `computers/languages/c_sharp/`.

## Target

- C# 14 on .NET 10 (the author's installed SDK).
- Mark newer features with their version when it matters: `(C# 12+)`.
- Official docs: https://learn.microsoft.com/dotnet/csharp/ and https://learn.microsoft.com/dotnet/api/

## Layout

```
c_sharp/
├── 0000_general_info.md
├── language/              # C# itself: keywords, syntax, types, OOP, async
│   └── 0000_syntax.md
├── standard_library/      # .NET runtime libraries: System.*
│   └── 0000_overview.md
└── packages/              # NuGet packages
    └── 0000_using_nuget.md
```

Named `standard_library/`, not `standard/`: ".NET Standard" is a different thing (an older API spec, `netstandard2.0`).

Where a topic goes:

| Test | Goes in | Examples |
|---|---|---|
| Keyword or compiler feature | `language/` | `foreach`, `record`, `async`, pattern matching |
| Needs `using System.X` (ships with .NET) | `standard_library/` | `List<T>`, LINQ, `File`, `DateTime`, `System.Text.Json` |
| Needs `dotnet add package` | `packages/` | Newtonsoft.Json, Dapper, Serilog |

## Ordering

- `language/0000_syntax.md` is a compact cheatsheet. The author mostly knows syntax already.
- `standard_library/`: order by how often it is used, not by namespace. Rough order: collections, LINQ, strings, files and IO, dates and times, then the rest.
- `packages/`: `0000_using_nuget.md` first, then one page per package.

## Running examples

.NET 10 runs a single `.cs` file with no project:

```bash
dotnet run example.cs
```

- Top-level statements are fine. Type declarations (classes, records) go after the statements.
- Packages in a single file: `#:package Humanizer@2.14.1` at the top of the file.
- Run in the scratchpad directory, never in the repo.
- When a page shows a fragment from a larger example, run the full example first.

## Conventions in snippets

- Follow Microsoft's naming: `PascalCase` for types, methods, properties; `camelCase` for locals and parameters; `_camelCase` for private fields.
- Use `var` when the type is obvious from the right-hand side.
- Show output as `// output` comments on the printing line.
