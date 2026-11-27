# Publishing and Native AOT

`dotnet publish` turns a project into something you deploy. This page covers framework-dependent vs self-contained, runtime identifiers, single-file, trimming and native AOT.

## Publish modes

Sizes are for a console hello-world on `linux-x64`, .NET 10.0.15.

| Mode | Command | Output | Target needs .NET runtime |
|---|---|---|---|
| **Framework-dependent** (default) | `dotnet publish` | `Everywhere` (apphost) + `Everywhere.dll` + `.deps.json`, `.runtimeconfig.json`, `.pdb`. 112 KB | Yes |
| Framework-dependent, DLL only | `dotnet publish -p:UseAppHost=false` | Same minus `Everywhere`. Run with `dotnet Everywhere.dll` | Yes |
| **Self-contained** | `dotnet publish -r linux-x64 --self-contained` | 192 files, 80 MB. Includes `libcoreclr.so`, `System.Private.CoreLib.dll` | No |
| Single-file, framework-dependent | `dotnet publish -r linux-x64 --no-self-contained -p:PublishSingleFile=true` | `Everywhere` 83 KB + `.pdb` | Yes |
| Single-file, self-contained | `dotnet publish -r linux-x64 -p:PublishSingleFile=true` | `Everywhere` 73.7 MB + `.pdb` | No |
| Single-file, self-contained, trimmed | add `-p:PublishTrimmed=true` | `Everywhere` 14.9 MB + `.pdb` | No |
| **Native AOT** | `dotnet publish` with `<PublishAot>true</PublishAot>` | `AotConsole` 1.1 MB + `AotConsole.dbg` | No |

- `dotnet publish` uses **Release** by default (.NET 8+). Output goes to `bin/Release/net10.0/[<RID>/]publish/`.
- The **apphost** is the platform-specific executable (`myapp.exe` on Windows). Framework-dependent publish makes one by default. Microsoft recommends running the apphost over `dotnet myapp.dll`.
- A framework-dependent app rolls forward to the newest installed patch. Its `runtimeconfig.json` asks for `10.0.0`. With runtime 10.0.15 installed, it ran on 10.0.15. A self-contained app keeps the runtime it shipped with. You patch it by publishing again.
- `-p:Name=Value` sets an MSBuild property for one run. Put settings you always want in the `.csproj`.
- Container images (`dotnet publish -t:PublishContainer`, `runtime-deps` base for self-contained and AOT apps): [containerizing .NET apps](0022_containerizing_dotnet_apps.md).

> [!warning] `-r` alone is not self-contained (.NET 8+)
> `dotnet publish -r linux-x64` gives a framework-dependent app (5 files, 108 KB). Add `--self-contained` for the runtime. `PublishSingleFile`, `PublishTrimmed` and `PublishAot` do imply self-contained during `dotnet publish`.

The book's three names (FDD, FDE, self-contained) map to Learn's: framework-dependent with apphost (default), framework-dependent DLL (`UseAppHost=false`), and self-contained.

## Runtime identifiers (RIDs)

A **RID** names the OS and CPU a build targets. Use the portable ones:

| RID | Target |
|---|---|
| `win-x64`, `win-arm64` | Windows |
| `linux-x64` | Most desktop and server distros (Debian, Ubuntu, Fedora, CentOS Stream) |
| `linux-musl-x64` | Alpine and other musl distros |
| `linux-arm64`, `linux-arm` | 64-bit and 32-bit Arm Linux |
| `osx-arm64`, `osx-x64` | macOS (Apple silicon, Intel) |

```xml
<RuntimeIdentifier>linux-x64</RuntimeIdentifier>                          <!-- one: the build targets it -->
<RuntimeIdentifiers>win-x64;osx-arm64;linux-x64</RuntimeIdentifiers>    <!-- many: restore for each; still pass -r -->
```

One letter apart, easy to mix up. A list in the singular `RuntimeIdentifier` fails with a confusing error:

```text
error MSB4115: The "HasTrailingSlash" function only accepts a scalar value, but its argument "$(OutputPath)" evaluates to "bin\Debug/net10.0/win-x64;linux-x64/" which is not a scalar value.
```

Non-AOT publish can target another OS. From Linux, `-r win-x64` and `-r osx-arm64` both built.

`RuntimeInformation.RuntimeIdentifier` returns the RID the runtime was built for. On a distro-built SDK it reports a distro-specific RID, not `linux-x64`. The same app published self-contained for `linux-x64` reports `linux-x64`.

## Single-file

| Setting | Effect |
|---|---|
| `PublishSingleFile=true` | Bundles the app into one executable. Always OS- and CPU-specific. Without `-r`, the SDK uses the current machine's RID (`linux-x64` in the test) |
| `DebugType=embedded` | Puts the `.pdb` inside. Output is then exactly one file |
| `IncludeNativeLibrariesForSelfExtract=true` | Also bundles native libraries, extracted to disk at start |

This app gave exactly the executable plus `.pdb` for `linux-x64`, `win-x64` (`Everywhere.exe`) and `osx-arm64`. The book (p. 384) says Windows self-contained single-file also leaves `coreclr.dll`, `clrjit.dll`, `clrcompression.dll` and `mscordaccore.dll` beside the exe. With .NET 10 it did not.

`Assembly.Location` returns `""` in a single-file app. Use `AppContext.BaseDirectory` for the app's folder. The analyzer warns: `warning IL3000: 'System.Reflection.Assembly.Location.get' always returns an empty string for assemblies embedded in a single-file app.`

## Trimming

**Trimming** removes code the app does not use. It works only for self-contained apps:

```text
error NETSDK1102: Optimizing assemblies for size is not supported for the selected publish configuration. Please ensure that you are publishing a self-contained app.
```

| `TrimMode` | Trims |
|---|---|
| `full` (default since .NET 7) | All assemblies, including yours |
| `partial` | Only assemblies that opt in with `IsTrimmable`. The framework's do. This was the default before .NET 7 |

Both modes trimmed `System.Console.dll` here from 198,992 to 70,144 bytes. So `partial` is not "assembly-level only", as the book (p. 385) describes it.

The trimmer cannot see code reached only through reflection. That code can be removed and fail at run time. It warns (`ILxxxx` codes) where it cannot tell. Set `<PublishTrimmed>true</PublishTrimmed>` in the `.csproj`, not only on the command line, so `dotnet build` shows the warnings too.

## Native AOT

**Native AOT** compiles IL to native code at publish time. No JIT at run time. Faster startup, less memory. Not higher throughput: a [load test](0019_load_testing_with_bombardier.md#native-aot-vs-jit-measure-do-not-assume) gave AOT about half the JIT's requests per second. The result is self-contained, single-file and trimmed.

```bash
dotnet new console --aot -o AotConsole
```

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <PublishAot>true</PublishAot>
    <InvariantGlobalization>true</InvariantGlobalization>
  </PropertyGroup>
</Project>
```

The book (p. 389) shows this template with `Sdk="Microsoft.NET.Sdk.Web"` and no `OutputType`. The real template uses `Microsoft.NET.Sdk`.

`InvariantGlobalization` makes the app culture-neutral. Without it, the app uses the machine's culture.

### `dotnet run` is JIT, but AOT rules already apply

```csharp
using System.Globalization;
using System.Runtime.CompilerServices;

Console.WriteLine(CultureInfo.CurrentCulture.DisplayName); // Invariant Language (Invariant Country)
Console.WriteLine(RuntimeFeature.IsDynamicCodeSupported);  // False
```

Same output from `dotnet run` and from the native binary. In a normal console project the second line prints `True`. `PublishAot` turns off AOT-incompatible features during development too, and turns on the AOT analyzer.

### Publish

```text
$ dotnet publish
  AotConsole -> AotConsole/bin/Release/net10.0/linux-x64/AotConsole.dll
  Generating native code
  AotConsole -> AotConsole/bin/Release/net10.0/linux-x64/publish/
```

The RID defaults to the current machine. Output: a 1.1 MB native executable. `ldd` lists only `libc`, `libm` and the loader. Debug symbols go in a separate file: `.dbg` (Linux), `.pdb` (Windows), `.dSYM` (macOS).

### Warnings mean run-time failures

```csharp
using System.Reflection;
using System.Reflection.Emit;

AssemblyBuilder ab = AssemblyBuilder.DefineDynamicAssembly(
    new AssemblyName("MyAssembly"), AssemblyBuilderAccess.Run);
```

```text
warning IL3050: Using member 'System.Reflection.Emit.AssemblyBuilder.DefineDynamicAssembly(AssemblyName, AssemblyBuilderAccess)' which has 'RequiresDynamicCodeAttribute' can break functionality when AOT compiling. Defining a dynamic assembly requires dynamic code.
Unhandled exception. System.PlatformNotSupportedException: Dynamic code generation is not supported on this platform.
```

The exception came from both `dotnet run` and the native binary. `[RequiresDynamicCode]` on an API produces `IL3050`. Microsoft: if publish gives no AOT warnings, the AOT app should behave like the JIT app.

### Limits

| Limit | Example |
|---|---|
| No dynamic assembly loading | `Assembly.LoadFile`. `LoadFromAssemblyPath` worked under `dotnet run`, threw in the binary: [assemblies](../standard_library/0015_assemblies_metadata_and_loading.md) |
| No run-time code generation | `System.Reflection.Emit` |
| Requires trimming | Reflection-only members get removed: [reflection](../standard_library/0014_reflection.md#trimming-and-native-aot) |
| Single-file limits apply | `Assembly.Location` is `""` |
| No C++/CLI. No built-in COM on Windows | |
| `System.Linq.Expressions` is interpreted | Slower than compiled expressions. With `PublishAot` on, `Compile()` is interpreted under `dotnet run` too: [expression trees](../standard_library/0016_expression_trees.md#native-aot-and-file-based-apps) |
| Reflection-based `System.Text.Json` is off | Use source generation. See [JSON](../standard_library/0009_json_serialization.md) |
| No cross-OS publish | `-r win-x64` on Linux: `error : Cross-OS native compilation is not supported.` |

| Framework | Native AOT support |
|---|---|
| ASP.NET Core Minimal APIs | Partial. Template: `dotnet new webapiaot` |
| gRPC, JWT authentication, CORS, health checks, output caching, rate limiting | Supported |
| SignalR | Partial |
| MVC (controllers), Blazor Server, Session, other authentication | Not supported |
| EF Core | Experimental (EF 9+). Microsoft: not for production |

The book (p. 387) says there is no EF Core support. EF Core now has experimental support.

A library declares itself AOT-ready with `<IsAotCompatible>true</IsAotCompatible>`. That turns on the trim, single-file and AOT analyzers for it.

### Toolchain

| OS | Needs |
|---|---|
| Ubuntu | `sudo apt-get install clang` |
| Windows | Visual Studio "Desktop development with C++" workload |
| macOS | Xcode Command Line Tools |

The book also lists `zlib1g-dev` for Ubuntu. Learn's current list has only `clang`.

Without clang installed, SDK 10.0.115's ILCompiler fell back to `gcc` and the publish worked. Learn does not document this fallback, so do not rely on it. Cross-architecture publish (`-r linux-arm64` from x64) failed with gcc: `gcc : error : unrecognized command-line option '--target=aarch64-linux-gnu'`.

## Questions

> [!question]
> What does `dotnet publish -r linux-x64` produce on .NET 8 and later: framework-dependent or self-contained?

> [!answer]-
> Framework-dependent. A RID alone no longer implies self-contained. Add `--self-contained`.

> [!question]
> A framework-dependent app targets .NET 10. The server has runtime 10.0.15. Which runtime runs it? And a self-contained app?

> [!answer]-
> The framework-dependent app rolls forward to the newest installed patch, 10.0.15. The self-contained app uses the runtime it was published with.

> [!question]
> `<RuntimeIdentifier>` vs `<RuntimeIdentifiers>`?

> [!answer]-
> Singular: one RID, the build targets it. Plural: a list of RIDs to restore for; you still pick one with `-r`. A list in the singular fails with `MSB4115`.

> [!question]
> Can you trim a framework-dependent app?

> [!answer]-
> No. `NETSDK1102`: trimming needs a self-contained app.

> [!question]
> What does `TrimMode=partial` trim?

> [!answer]-
> Only assemblies that opt in with `IsTrimmable`. The framework assemblies do, so they are still trimmed. `full` (the default) trims all assemblies, including yours.

> [!question]
> In a `PublishAot` project, does `dotnet run` use native code?

> [!answer]-
> No, it uses the JIT. But AOT-incompatible features are already off: `RuntimeFeature.IsDynamicCodeSupported` is `False`, and `Reflection.Emit` throws `PlatformNotSupportedException`.

> [!question]
> Name four limits of native AOT.

> [!answer]-
> Any four: no dynamic assembly loading; no `Reflection.Emit`; requires trimming; single-file limits; no C++/CLI; no built-in COM on Windows; interpreted `System.Linq.Expressions`; no cross-OS publish; reflection-based `System.Text.Json` is off.

> [!question]
> Can an ASP.NET Core MVC app with EF Core be published as native AOT?

> [!answer]-
> No. MVC is not supported. EF Core support is experimental and not for production. Minimal APIs are partially supported.

> [!question]
> Can you publish a native AOT Windows exe from Linux?

> [!answer]-
> No. `error : Cross-OS native compilation is not supported.` Publish on the target OS.

## Sources

- [.NET application publishing overview](https://learn.microsoft.com/en-us/dotnet/core/deploying/) (modes, apphost, `UseAppHost`, Release default, roll forward)
- [Breaking change: RID-specific apps no longer self-contained](https://learn.microsoft.com/en-us/dotnet/core/compatibility/sdk/8.0/runtimespecific-app-default) (.NET 8; which properties imply self-contained)
- [Breaking change: `dotnet publish` uses Release](https://learn.microsoft.com/en-us/dotnet/core/compatibility/sdk/8.0/dotnet-publish-config)
- [RID catalog](https://learn.microsoft.com/en-us/dotnet/core/rid-catalog) (portable RIDs; `RuntimeInformation.RuntimeIdentifier`)
- [Single-file deployment](https://learn.microsoft.com/en-us/dotnet/core/deploying/single-file/overview) (`DebugType=embedded`, native libraries, `Assembly.Location`)
- [Trim self-contained applications](https://learn.microsoft.com/en-us/dotnet/core/deploying/trimming/trim-self-contained) and [Trimming options](https://learn.microsoft.com/en-us/dotnet/core/deploying/trimming/trimming-options)
- [Breaking change: all assemblies trimmed by default](https://learn.microsoft.com/en-us/dotnet/core/compatibility/deployment/7.0/trim-all-assemblies) (`full` default in .NET 7; `partial` = opted-in only)
- [Native AOT deployment](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/) (prerequisites, limitations, debug files, `IsAotCompatible`)
- [ASP.NET Core support for native AOT](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/native-aot) (feature table, `webapiaot`, "no warnings" guidance)
- [EF Core NativeAOT and precompiled queries](https://learn.microsoft.com/en-us/ef/core/performance/nativeaot-and-precompiled-queries) (experimental)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 7: deployment modes pp. 375–376; RIDs pp. 377–378; `-p` switch p. 381; self-contained publish pp. 382–383; single-file p. 384; trimming p. 385; native AOT pp. 387–391.
- All publish runs on .NET SDK 10.0.115, Linux x64, without clang installed. Sizes, file lists, MSB4115, NETSDK1102, IL3000, IL3050, the exception and the cross-OS and cross-arch errors are real output. The `win-x64` and `osx-arm64` outputs were built but not run.
