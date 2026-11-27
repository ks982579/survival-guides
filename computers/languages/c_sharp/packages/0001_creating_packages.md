# Creating NuGet Packages

Build a class library, pack it into a `.nupkg`, and test it from a local feed. Using packages is in [using NuGet](0000_using_nuget.md).

## Pick the target framework

```bash
dotnet new classlib -o Lib10                            # <TargetFramework>net10.0</TargetFramework>
dotnet new classlib -f netstandard2.0 -o SharedLibrary  # <TargetFramework>netstandard2.0</TargetFramework>
```

The .NET 10 SDK's `classlib` template targets `net10.0` by default.

### .NET Standard vs .NET

**.NET Standard** is an API specification, not a runtime. A `netstandard2.0` library runs on every implementation of that spec, including .NET Framework. There will be no versions after 2.1.

| Target | Runs on | Use when |
|---|---|---|
| `net10.0` | .NET 10 and later | The library is only used by modern .NET. Microsoft's advice for app components |
| `netstandard2.0` | .NET Framework 4.6.1+ (Microsoft recommends 4.7.2+), .NET Core 2.0+, .NET 5+, Mono, Xamarin, Unity | You must also support .NET Framework |
| `netstandard2.1` | .NET Core 3.0+, Mono 6.4. **Not** .NET Framework | Rarely. Microsoft says skip it and target .NET directly |
| `netstandard2.0;net10.0` | Both. The package gets `lib/netstandard2.0/` and `lib/net10.0/` | Wide reach, plus newer APIs for modern apps |

The default C# version follows the target. `netstandard2.0` gets **C# 7.3**:

```text
error CS8370: Feature 'file-scoped namespace' is not available in C# 7.3. Please use language version 10.0 or greater.
```

The book sets `<LangVersion>14</LangVersion>` on a `netstandard2.0` library. Microsoft says a C# version newer than the target's default is **not supported**. Syntax-only features compile. Features that need runtime types fail. A `record` on `netstandard2.0` with C# 14:

```text
error CS0518: Predefined type 'System.Runtime.CompilerServices.IsExternalInit' is not defined or imported
```

Multi-target (`<TargetFrameworks>`, plural) if you want modern C# and .NET Framework reach.

## Package properties

Put them in the library's `.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>netstandard2.0</TargetFramework>
    <PackageId>Demo.SharedLibrary</PackageId>
    <Version>10.0.0.0</Version>
    <Authors>Contoso</Authors>
    <Description>String validation extension methods.</Description>
    <PackageLicenseExpression>MIT</PackageLicenseExpression>
    <PackageReadmeFile>readme.md</PackageReadmeFile>
    <PackageTags>string validation</PackageTags>
  </PropertyGroup>

  <ItemGroup>
    <None Include="readme.md" Pack="true" PackagePath="\" />
  </ItemGroup>

</Project>
```

| Property | Default when left out | Notes |
|---|---|---|
| `PackageId` | Assembly name (`Lib10`) | Must be unique on nuget.org |
| `Version` | `1.0.0` | `PackageVersion` defaults to `Version`. Set one of them |
| `Authors` | Assembly name (`Lib10`) | Learn says "username of the current user". A real pack on SDK 10.0.115 wrote the assembly name |
| `Description` | `Package Description` | |
| `PackageLicenseExpression` | empty | An SPDX id, e.g. `MIT`. Or `PackageLicenseFile` for a custom license |
| `PackageReadmeFile` | empty | Markdown only. The file must also be packed (the `<None ... Pack="true">` item) |
| `PackageIcon` | empty | Path inside the package. Pack the image like the readme. `PackageIconUrl` is deprecated (warning `NU5048`) |
| `PackageProjectUrl`, `RepositoryUrl`, `PackageReleaseNotes`, `Copyright` | empty | Shown on nuget.org |
| `GeneratePackageOnBuild` | `false` | `true`: every `dotnet build` also packs |
| `GenerateDocumentationFile` | `false` | `true`: the XML doc file is packed next to the DLL, so IntelliSense works for package users. See [XML doc comments](../language/0005_functions.md#generate-the-documentation-file) |

`<None>` is a file that is not compiled. `Pack="true"` puts it in the package. `PackagePath="\"` puts it at the package root.

### Gotchas

| Looks right | What happens |
|---|---|
| `<Version>10.0.0.0</Version>` | Package version is **10.0.0**. NuGet drops a zero fourth part |
| `<GeneratePackageOnBuild>` with `true` on its own line | Silently **off**. Build succeeds, no package. Boolean values must not contain whitespace |
| `<PackageLicenseExpression>` with `MIT` on its own line | Fine. The nuspec gets `MIT` |
| Repack with new code, same version | Consumers keep the old copy. See [global packages folder](0000_using_nuget.md#global-packages-folder) |

## Pack

```bash
dotnet pack                            # Release by default (.NET 8+)
dotnet pack -o ../local-feed           # choose the output folder
dotnet pack -p:Version=1.2.3-beta.1    # override a property for this run
```

```text
SharedLibrary -> SharedLibrary/bin/Release/netstandard2.0/SharedLibrary.dll
Successfully created package 'SharedLibrary/bin/Release/Demo.SharedLibrary.10.0.0.nupkg'.
```

A `.nupkg` is a zip. Inside:

```text
Demo.SharedLibrary.nuspec              # metadata, generated from the csproj
lib/netstandard2.0/SharedLibrary.dll   # one folder per target framework
readme.md
```

`-p:Name=Value` sets any MSBuild property from the command line. It works with `build`, `pack`, `publish` and `run`.

| `dotnet pack` | `dotnet publish` |
|---|---|
| Makes a `.nupkg` for other **developers** to reference | Makes a folder or executable for **users** or servers to run. See [publishing](../tooling/0000_publishing_and_aot.md) |

## Test it from a local feed

No upload needed. A folder works as a package source.

```bash
dotnet pack SharedLibrary -o local-feed
cd App
dotnet new nugetconfig
dotnet nuget add source ../local-feed --name local --configfile nuget.config
dotnet package add Demo.SharedLibrary
```

```csharp
using Packt.Shared;

Console.WriteLine("00ffc8".IsValidHex());           // True
Console.WriteLine("00ffc".IsValidHex());            // False
Console.WriteLine("secretsauce".IsValidPassword()); // True
```

The library code (block-scoped namespace, so it compiles with C# 7.3):

```csharp
using System.Text.RegularExpressions;

namespace Packt.Shared
{
    public static class StringExtensions
    {
        public static bool IsValidHex(this string input) =>
            Regex.IsMatch(input, "^#?([a-fA-F0-9]{3}|[a-fA-F0-9]{6})$");

        public static bool IsValidPassword(this string input) =>
            Regex.IsMatch(input, "^[a-zA-Z0-9_-]{8,}$");
    }
}
```

`this string input` makes these **extension methods**. See [extension members](../language/0012_operators_and_extension_members.md).

To publish to nuget.org: `dotnet nuget push <file>.nupkg --api-key <key> --source https://api.nuget.org/v3/index.json`.

## Questions

> [!question]
> What default target framework does `dotnet new classlib` use on the .NET 10 SDK?

> [!answer]-
> `net10.0`.

> [!question]
> When should a library target `netstandard2.0` instead of `net10.0`?

> [!answer]-
> When it must also run on .NET Framework. `netstandard2.0` is the last .NET Standard that .NET Framework supports. Otherwise target .NET directly.

> [!question]
> Which C# version does a `netstandard2.0` library get by default? Is raising `LangVersion` supported?

> [!answer]-
> C# 7.3. A newer version than the target's default is not supported. Syntax-only features compile, but features that need runtime types fail, e.g. records give `CS0518` for `IsExternalInit`.

> [!question]
> You leave out `PackageId` and `Version`. What does `dotnet pack` use?

> [!answer]-
> The assembly name as the id, and version `1.0.0`.

> [!question]
> `<Version>10.0.0.0</Version>`. What is the package file called?

> [!answer]-
> `<PackageId>.10.0.0.nupkg`. NuGet drops a zero fourth part.

> [!question]
> `GeneratePackageOnBuild` is set, but `dotnet build` makes no package. What should you check?

> [!answer]-
> Whitespace around `true`. A boolean value with whitespace (e.g. `true` on its own line) is not `true`, so the setting is silently off.

> [!question]
> What is the difference between `dotnet pack` and `dotnet publish`?

> [!answer]-
> `pack` makes a `.nupkg` for developers to reference. `publish` makes output for users or servers to run.

> [!question]
> How do you test a package without uploading it?

> [!answer]-
> Pack it into a folder (`dotnet pack -o local-feed`), add that folder as a package source in `nuget.config`, then `dotnet package add` it.

## Sources

- [.NET Standard](https://learn.microsoft.com/en-us/dotnet/standard/net-standard) (no versions after 2.1; support table; 4.7.2 recommendation; when to target .NET vs .NET Standard)
- [Configure language version](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/configure-language-version) (newer C# than the TFM default is not supported)
- [NuGet pack and restore as MSBuild targets](https://learn.microsoft.com/en-us/nuget/reference/msbuild-targets) (properties, defaults, `PackageIconUrl` deprecated, packing readme and icon)
- [Package versioning: normalized version numbers](https://learn.microsoft.com/en-us/nuget/concepts/package-versioning#normalized-version-numbers)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 7: .NET Standard pp. 369–372; class library defaults and target tables pp. 370–371; packaging a library pp. 394–397; publishing to nuget.org pp. 397–399.
- All commands run on .NET SDK 10.0.115, Linux. CS8370, CS0518, the package defaults, the `10.0.0.0` → `10.0.0` normalization, the whitespace gotcha, the Release default of `dotnet pack`, the multi-target `lib/` folders and the local-feed test are real runs. `dotnet nuget push` to nuget.org was not run.
