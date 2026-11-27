# Using NuGet

What a package is, and how to add, list, update and remove packages. Creating your own package is in [creating packages](0001_creating_packages.md).

NuGet is the package manager for .NET. nuget.org is the public feed.

## Assembly, package, framework

| Term | What it is | Example |
|---|---|---|
| **Assembly** | A compiled `.dll` (or app) holding types. What the runtime loads. See [assemblies](../standard_library/0015_assemblies_metadata_and_loading.md). | `System.Console.dll` |
| **Namespace** | Part of a type's full name. Not tied to one assembly. | `System.Xml.Linq` |
| **NuGet package** | A `.nupkg` file (a zip). Holds assemblies per target framework, plus metadata. | `Newtonsoft.Json` |
| **Shared framework** | Assemblies installed with the .NET runtime. Referenced, not downloaded per app. | `Microsoft.NETCore.App`, `Microsoft.AspNetCore.App` |
| **Target framework (TFM)** | The API set a project compiles against. | `net10.0`, `netstandard2.0` |

One namespace can span many assemblies. One assembly can hold many namespaces.

```csharp
using System.Xml.Linq;

Console.WriteLine(typeof(XDocument).Namespace);                          // System.Xml.Linq
Console.WriteLine(typeof(XDocument).Assembly.GetName().Name);            // System.Private.Xml.Linq
Console.WriteLine(typeof(Dictionary<int, int>).Namespace);               // System.Collections.Generic
Console.WriteLine(typeof(Dictionary<int, int>).Assembly.GetName().Name); // System.Private.CoreLib
Console.WriteLine(typeof(Console).Assembly.GetName().Name);              // System.Console
```

The compiler sees **reference assemblies** (for example `System.Xml.XDocument.dll` in the `Microsoft.NETCore.App.Ref` pack). At run time the types live in implementation assemblies such as `System.Private.Xml.Linq`. So "Go to Definition" and `typeof(...).Assembly` can name different files.

### The base libraries are not packages

`List<T>`, `File`, `HttpClient` and the rest come with the shared framework. Do not add packages like `System.Collections` to a .NET 10 project:

```text
warning NU1510: PackageReference System.Collections will not be pruned. Consider removing this package from your dependencies, as it is likely unnecessary.
```

| Project SDK | Shared frameworks it references |
|---|---|
| `Microsoft.NET.Sdk` | `Microsoft.NETCore.App` |
| `Microsoft.NET.Sdk.Web` | `Microsoft.NETCore.App` and `Microsoft.AspNetCore.App` |

A class library that needs ASP.NET Core types (e.g. `HttpContext`) adds a `FrameworkReference`, not a package. Without it: `error CS0234: The type or namespace name 'AspNetCore' does not exist in the namespace 'Microsoft'`.

## References in the project file

`<PropertyGroup>` holds settings (name-value pairs). `<ItemGroup>` holds lists of items, such as references. Keep them side by side under `<Project>`. Do not nest one in the other.

```xml
<ItemGroup>
  <PackageReference Include="Newtonsoft.Json" Version="13.0.4" />
  <ProjectReference Include="..\Lib10\Lib10.csproj" />
  <FrameworkReference Include="Microsoft.AspNetCore.App" />
</ItemGroup>
```

| Item | Points at | Add it with |
|---|---|---|
| `PackageReference` | A NuGet package | `dotnet package add <id>` |
| `ProjectReference` | Another project in your source tree | `dotnet reference add <path> --project <csproj>` |
| `FrameworkReference` | A shared framework | Edit the `.csproj` |

Circular project references are not allowed. The CLI adds one without complaint. The build then fails: `error MSB4006: There is a circular dependency in the target dependency graph involving target "_GenerateRestoreProjectPathWalk"`.

## CLI cheatsheet

.NET 10 adds noun-first forms. The old verb-first forms still work. Microsoft recommends noun-first.

| Task | Noun-first (.NET 10+) | Verb-first |
|---|---|---|
| Add latest stable | `dotnet package add Newtonsoft.Json` | `dotnet add package Newtonsoft.Json` |
| Add a version | `dotnet package add Newtonsoft.Json@13.0.1` or `--version 13.0.1` | `dotnet add package Newtonsoft.Json -v 13.0.1` |
| List | `dotnet package list` | `dotnet list package` |
| Show newer versions | `dotnet package list --outdated` | `dotnet list package --outdated` |
| Show known vulnerabilities | `dotnet package list --vulnerable` | `dotnet list package --vulnerable` |
| Update | `dotnet package update Newtonsoft.Json` | (none) |
| Remove | `dotnet package remove Newtonsoft.Json` | `dotnet remove package Newtonsoft.Json` |
| Search a feed | `dotnet package search Newtonsoft.Json` | (none) |
| Project reference | `dotnet reference add ../Lib/Lib.csproj --project App.csproj` | `dotnet add reference ../Lib/Lib.csproj` |

`dotnet package add` edits the `.csproj` and restores. **Restore** downloads the packages into the global packages folder.

```text
$ dotnet package list --outdated
   Top-level Package      Requested   Resolved   Latest
   > Newtonsoft.Json      13.0.1      13.0.1     13.0.4

$ dotnet package update Newtonsoft.Json
    Updating Newtonsoft.Json 13.0.1 to 13.0.4.
```

> [!warning] SDK 10.0.115: `dotnet reference` needs `--project`
> Run inside the project folder, `dotnet reference add ../Lib10/Lib10.csproj` fails with an empty project name:
> ```text
> Could not find project or directory ``.
> ```
> Pass `--project App.csproj`, or use `dotnet add reference`. `dotnet package add` does not have this problem.

## File-based apps

The `#:package` directive replaces `PackageReference`. See [general info](../0000_general_info.md) for file-based apps.

```csharp
#:package Humanizer@2.14.1
using Humanizer;

Console.WriteLine("PackageReference".Humanize()); // Package reference
```

| Directive | Result |
|---|---|
| `#:package Humanizer@2.14.1` | That version |
| `#:package Humanizer@*` | Latest version |
| `#:package Humanizer` | `error NU1015: The following PackageReference item(s) do not have a version specified: Humanizer`. Works only with central package management (`Directory.Packages.props`) |

The CLI can write the directive for you: `dotnet package add Humanizer --file app.cs`. It added `#:package Humanizer@3.0.10` (the latest at the time). `--file` also works with `list`, `update` and `remove`.

## Versions and ranges

`Version="13.0.1"` means **13.0.1 or higher**, not "exactly 13.0.1". NuGet then picks the **lowest** version that fits.

| `Version=` | Rule | Resolved (Newtonsoft.Json, latest 13.0.4) |
|---|---|---|
| `13.0.1` | ≥ 13.0.1 | 13.0.1 |
| `[13.0.2]` | = 13.0.2 | 13.0.2 |
| `[13.0.1,14.0.0)` | ≥ 13.0.1 and < 14.0.0 | 13.0.1 |
| `13.0.*` | Floating: highest 13.0.x | 13.0.4 |
| `(,13.0.1]` | ≤ 13.0.1 | **3.5.8** |

`[` `]` are inclusive. `(` `)` are exclusive.

The last row is a trap. With no lower bound, NuGet takes the oldest version on the feed. The build warns: `NU1604` (no lower bound), `NU1701` (restored for .NET Framework, not `net10.0`), and `NU1903` (known high-severity vulnerability).

| Do | Avoid |
|---|---|
| Exact versions without suffixes in production (`13.0.4`) | Floating versions (`13.0.*`, `10.0-*`): the next restore can pull a breaking release |
| Prerelease (`-beta1`, `-rc.2`) only on purpose | Upper bounds on packages you don't own, unless you know a version breaks you. NuGet advises against them |

`dotnet package add` without a version writes the latest stable version as an exact number.

A package can carry builds for several TFMs. The project picks the nearest compatible one. Newtonsoft.Json 13.0.4 ships `net6.0`, `netstandard2.0` and others. A `net10.0` app uses `lib/net6.0`. So a library built for an older .NET still works in a newer app.

## Package sources: `nuget.config`

A **package source** (feed) is a place NuGet looks for packages: nuget.org, a folder, or a private server.

```xml
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources>
    <clear />
    <add key="nuget" value="https://api.nuget.org/v3/index.json" />
    <add key="local" value="../local-feed" />
  </packageSources>
</configuration>
```

NuGet reads several `nuget.config` files, in this order:

1. Computer-level file. Linux: `/etc/opt/NuGet/Config`.
2. User-level file. Linux with the `dotnet` CLI: `~/.nuget/NuGet/NuGet.Config`. Windows: `%appdata%\NuGet\NuGet.Config`.
3. A `nuget.config` in every folder from the drive root down to the current folder.

| Setting kind | When several files set it |
|---|---|
| Single value (e.g. `globalPackagesFolder`) | The closest file wins |
| List (e.g. `<packageSources>`) | Merged from all files |
| List after `<clear />` | Entries from earlier files are dropped |

No config anywhere: nuget.org is the default source.

| Command | Does |
|---|---|
| `dotnet new nugetconfig` | Creates `nuget.config`. It contains `<clear />` and nuget.org only |
| `dotnet nuget add source ../local-feed --name local` | Adds a source. Pass `--configfile nuget.config` to pick the file |
| `dotnet nuget list source` | Lists the sources in effect here |

Put a `nuget.config` at the repository root. Everyone then restores from the same sources.

## Global packages folder

Restored packages live in `~/.nuget/packages` (Windows: `%userprofile%\.nuget\packages`). The `NUGET_PACKAGES` environment variable moves it.

NuGet looks here first. If a package **id and version** is already there, it is not fetched again. Repack a library with new code but the same version: consumers keep the old copy. Real error after adding `IsValidPassword` and repacking 10.0.0:

```text
error CS1061: 'string' does not contain a definition for 'IsValidPassword' ...
```

Fix: bump the version (10.0.1). Or clear the whole folder with `dotnet nuget locals global-packages --clear`. That forces every package to download again.

## Questions

> [!question]
> What is the difference between an assembly and a namespace?

> [!answer]-
> An assembly is a compiled file that holds types. A namespace is part of a type's full name. One namespace can span several assemblies, and one assembly can hold several namespaces.

> [!question]
> You add the `System.Collections` package to a .NET 10 project. What happens, and why?

> [!answer]-
> Warning `NU1510`: the package will not be pruned and is likely unnecessary. `System.Collections` already comes with the shared framework `Microsoft.NETCore.App`.

> [!question]
> A class library needs `HttpContext`. Which reference does it add?

> [!answer]-
> `<FrameworkReference Include="Microsoft.AspNetCore.App" />`. ASP.NET Core is a shared framework, not a package.

> [!question]
> `Version="13.0.1"`. Which versions are allowed, and which one does NuGet pick?

> [!answer]-
> 13.0.1 or higher. NuGet picks the lowest version that fits: 13.0.1.

> [!question]
> Why is `Version="(,13.0.1]"` dangerous?

> [!answer]-
> It has no lower bound. NuGet picks the lowest version on the feed. For Newtonsoft.Json that was 3.5.8, with warnings NU1604, NU1701 and NU1903 (known vulnerability).

> [!question]
> How do you add a package to a file-based app?

> [!answer]-
> `#:package Name@version` at the top of the file, or `dotnet package add Name --file app.cs`. Without a version it fails with `NU1015`, unless central package management is used.

> [!question]
> Two `nuget.config` files both list package sources. Which sources are used?

> [!answer]-
> Both lists are merged. A `<clear />` in the closer file drops the sources from the earlier files.

> [!question]
> You fix a bug in your library, repack it with the same version, and restore the app. The bug is still there. Why?

> [!answer]-
> The global packages folder already has that id and version, so NuGet does not fetch it again. Bump the version, or clear the folder with `dotnet nuget locals global-packages --clear`.

## Sources

- [What's new in the SDK for .NET 10](https://learn.microsoft.com/en-us/dotnet/core/whats-new/dotnet-10/sdk) (noun-first commands, verb-first still works; package pruning)
- [NuGet warning NU1510](https://learn.microsoft.com/en-us/nuget/reference/errors-and-warnings/nu1510) (pruning, `FrameworkReference`)
- [File-based apps](https://learn.microsoft.com/en-us/dotnet/core/sdk/file-based-apps) (`#:package` version rules, `dotnet package add --file`)
- [Package versioning](https://learn.microsoft.com/en-us/nuget/concepts/package-versioning) (range notation, lowest applicable version, avoid upper bounds)
- [Common NuGet configurations](https://learn.microsoft.com/en-us/nuget/consume-packages/configuring-nuget-behavior) (file locations, load order, merging, `<clear />`)
- [Managing the global packages folder](https://learn.microsoft.com/en-us/nuget/consume-packages/managing-the-global-packages-and-cache-folders) (location, `NUGET_PACKAGES`, `dotnet nuget locals`)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 7: assemblies, packages, namespaces pp. 360–364; package sources and `nuget.config` pp. 364–365; frameworks p. 365; `dotnet` commands and noun-first aliases pp. 380–381; referencing a package p. 392; fixing dependencies and version ranges pp. 392–394.
- All commands and snippets run on .NET SDK 10.0.115 (runtime 10.0.15), Linux. Package versions are those on nuget.org on 2026-11-27. NU1510, NU1015, NU1604, NU1701, NU1903, MSB4006, CS0234 and CS1061 are real output. So are the resolved versions in the range table and the `dotnet reference` failure.
