# C# General Info

What C# and .NET are, which versions this guide targets, and how to run the examples.

## What it is

C# is a cross-platform, general-purpose language. It is the most popular language for .NET.

.NET is a free, cross-platform, open-source developer platform. C# code runs on it.

| Piece | What it does |
|---|---|
| C# | The language. The compiler is called Roslyn. |
| .NET Runtime | Runs .NET apps. Minimum needed to run an app. |
| .NET SDK | Builds apps. Includes the runtime, the compilers, and the `dotnet` CLI. |

## Versions

This guide targets **C# 14 on .NET 10**. The C# version comes from the target framework: a project targeting .NET 10 gets C# 14 by default.

| .NET | Type | Released | Support ends |
|---|---|---|---|
| 10 | LTS | 2025-11-11 | 2028-11-14 |
| 11 | STS | 2026-11-10 | 2028-11-14 |

- **LTS** (Long-Term Support): 3 years. Even-numbered releases.
- **STS** (Standard-Term Support): 2 years. Odd-numbered releases.
- Quality is the same. Only the support length differs.
- A new major version ships every November.
- Support requires the latest monthly patch (e.g. 10.0.1 replaces 10.0.0).
- .NET 8 and .NET 9 went out of support on 2026-11-10.

Runtime and SDK version numbers differ. The SDK's third number starts at 100:

| Change | Runtime | SDK |
|---|---|---|
| Initial release | 10.0.0 | 10.0.100 |
| SDK bug fix | 10.0.0 | 10.0.101 |
| Runtime and SDK bug fix | 10.0.1 | 10.0.102 |
| SDK new feature | 10.0.1 | 10.0.200 |

Check what is installed:

```bash
dotnet --list-sdks
dotnet --list-runtimes
dotnet --info
```

## Running the examples

The .NET 10 SDK runs a single `.cs` file with no project. This is called a **file-based app**.

```csharp
// hello.cs
Console.WriteLine("Hello");
```

```bash
dotnet run hello.cs   # Hello
dotnet hello.cs       # same, shorter
```

`#:` directives at the top of the file configure it:

```csharp
#:package Humanizer@2.14.1
using Humanizer;

Console.WriteLine(TimeSpan.FromDays(1).Humanize()); // 1 day
```

| Directive | Example |
|---|---|
| `#:package` | `#:package Humanizer@2.14.1` |
| `#:project` | `#:project ../MyClassLib/MyClassLib.csproj` |
| `#:sdk` | `#:sdk Microsoft.NET.Sdk.Web` |
| `#:property` | `#:property LangVersion=preview` |

Turn it into a normal project: `dotnet project convert hello.cs`.

File-based apps are set up for native AOT by default. Some reflection-based code fails at run time. For example, `JsonSerializer.Serialize` throws `InvalidOperationException: Reflection-based serialization has been disabled for this application`. Fix: `#:property PublishAot=false`. Why reflection breaks under AOT: [reflection](standard_library/0014_reflection.md#trimming-and-native-aot).

## Guide map

Read in this order:

1. `language/`: C# itself. Keywords, syntax, types, object-oriented programming, async/await, attributes, source generators, unsafe code. Start at [0000_syntax.md](language/0000_syntax.md).
2. `standard_library/`: the .NET libraries that ship with .NET (`System.*`). Collections, LINQ, strings, files; threads and tasks, reflection, diagnostics (tracing, metrics), cryptography. Start at [0000_collections.md](standard_library/0000_collections.md).
3. `packages/`: NuGet packages, installed with `dotnet add package`. NuGet itself, EF Core, DI, Generic Host, logging, OpenTelemetry. Start at [0000_using_nuget.md](packages/0000_using_nuget.md).
4. `asp_net_core/`: web apps and services. Ships with .NET as a shared framework, not a package. Start at [0000_aspnet_core_basics.md](asp_net_core/0000_aspnet_core_basics.md).
5. `tooling/`: `dotnet` commands and dev tools. Publishing and native AOT, formatting, decompiling, templates, debugging, testing, benchmarking, Playwright, containers, Aspire. Start at [0000_publishing_and_aot.md](tooling/0000_publishing_and_aot.md).

Related guides: [Git](../../../technologies/git/0000_git_basics.md), [Docker](../../../technologies/docker/0000_containers_and_images.md), [software design](../../software_design/0000_solid_principles.md), [algorithms in C#](../../algorithms/c_sharp/0000_sorting.md).

Where a topic goes:

| If it... | Goes in |
|---|---|
| Is a keyword or compiler feature | `language/` |
| Needs `using System.X` | `standard_library/` |
| Needs `dotnet add package` | `packages/` |
| Is web app or service code (`Microsoft.NET.Sdk.Web`) | `asp_net_core/` |
| Is a `dotnet` command or dev tool | `tooling/` |

## Questions

> [!question]
> What is the difference between the .NET Runtime and the .NET SDK?

> [!answer]-
> The runtime runs .NET apps. The SDK builds them, and includes the runtime, the compilers, and the `dotnet` CLI.

> [!question]
> Which C# version does a .NET 10 project get by default?

> [!answer]-
> C# 14. The default C# version comes from the target framework.

> [!question]
> How long are LTS and STS releases supported, and which numbers are which?

> [!hint]
> Odd and even.

> [!answer]-
> LTS: 3 years, even-numbered releases. STS: 2 years, odd-numbered releases. Quality is the same.

> [!question]
> The SDK is at version 10.0.200. What changed since 10.0.1xx?

> [!answer]-
> The SDK got a new feature. The SDK's third number starts at 100, and its first digit goes up with feature releases.

> [!question]
> How do you add a NuGet package to a file-based app?

> [!answer]-
> With a `#:package` directive at the top of the file, e.g. `#:package Humanizer@2.14.1`.

## Sources

- [A tour of the C# language](https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/overview)
- [Introduction to .NET](https://learn.microsoft.com/en-us/dotnet/core/introduction)
- [.NET support policy](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core) (dates, LTS/STS)
- [C# language versioning](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/configure-language-version)
- [File-based apps](https://learn.microsoft.com/en-us/dotnet/core/sdk/file-based-apps)
- Price, M. J. (2025). *C# 14 and .NET 10 – Modern Cross-Platform Development Fundamentals* (10th ed.). Packt. Ch. 1: support pp. 14–16; runtime vs SDK versions pp. 17–18; file-based apps pp. 34–37. Ch. 2: Roslyn pp. 44–45.
- Default C# 14 on .NET 10 confirmed with the local compiler (`#error version` → `Language version: 14.0`).
