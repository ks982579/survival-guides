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
│   └── 0000_collections.md
├── packages/              # NuGet packages
│   └── 0000_using_nuget.md
├── asp_net_core/          # ASP.NET Core and Blazor (shared framework, via Microsoft.NET.Sdk.Web)
└── tooling/               # SDK and dev tools: publishing, AOT, testing, debugging
```

This adjusts the general layout: two extra directories.

Named `standard_library/`, not `standard/`: ".NET Standard" is a different thing (an older API spec, `netstandard2.0`).

Where a topic goes:

| Test | Goes in | Examples |
|---|---|---|
| Keyword or compiler feature | `language/` | `foreach`, `record`, `async`, pattern matching |
| Needs `using System.X` (ships with .NET) | `standard_library/` | `List<T>`, LINQ, `File`, `DateTime`, `System.Text.Json` |
| Needs `dotnet add package` | `packages/` | Newtonsoft.Json, Dapper, Serilog, EF Core |
| `Microsoft.Extensions.*` (a package in console apps, built in for web apps) | `packages/` | DI, Generic Host, `ILogger` |
| Web app or service code (`Microsoft.NET.Sdk.Web`) | `asp_net_core/` | middleware, minimal APIs, Blazor |
| A `dotnet` CLI command or dev tool, not code you import | `tooling/` | `dotnet publish`, native AOT, `dotnet test` |

## Ordering

- `language/0000_syntax.md` is a compact cheatsheet. The author mostly knows syntax already.
- `standard_library/`: order by how often it is used, not by namespace. Rough order: collections, LINQ, strings, files and IO, dates and times, then the rest. No overview page: starts at `0000_collections.md`.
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
- File-based apps default to AOT settings: reflection-based JSON throws at run time. Add `#:property PublishAot=false` when needed.
- A file with top-level statements cannot use a file-scoped namespace (CS0116 before, CS8956 after). A block-scoped `namespace X { }` after the statements works. To demo file-scoped namespaces, use a `class Program` with `static void Main()`.
- `#:include` (multi-file) needs SDK 10.0.300+. Not available on 10.0.1xx.

## Test examples

- New test examples use **xUnit v3** (author decision, 2026-12-22). Do not write NUnit examples.
- The `tooling/` pages from the second book still use v2 and say where v3 differs.
- v3 needs a `global.json` that selects Microsoft.Testing.Platform. Coverage: `coverlet.MTP`. Mutation testing: `dotnet stryker -t mtp`.

## Checking version tags

Confirm a `(C# N+)` tag by compiling with the version before it:

```csharp
#:property LangVersion=10
Console.WriteLine(-16 >>> 28); // error CS8936: Feature 'unsigned right shift' is not available in C# 10.0
```

Implicit usings can hide this error behind CS8773 on `LangVersion=9` and below. Add `#:property ImplicitUsings=disable` and `using System;` for those.

## Conventions in snippets

- Follow Microsoft's naming: `PascalCase` for types, methods, properties; `camelCase` for locals and parameters; `_camelCase` for private fields.
- Use `var` when the type is obvious from the right-hand side.
- Show output as `// output` comments on the printing line.
