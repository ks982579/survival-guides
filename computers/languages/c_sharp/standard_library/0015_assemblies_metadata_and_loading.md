# Assemblies: Metadata, Versions and Loading

Reading an assembly's name, version and metadata attributes with `System.Reflection.Assembly`, setting them from the project file, and loading and unloading an assembly at run time with `AssemblyLoadContext`.

Assemblies vs packages vs namespaces: [Using NuGet](../packages/0000_using_nuget.md). Types and members inside an assembly: [Reflection](0014_reflection.md).

## What an assembly contains

| Part | Holds | Required |
|---|---|---|
| Assembly manifest (assembly metadata) | Name, version, culture, referenced assemblies, assembly-level attributes | Yes |
| Type metadata | Types and their members | No |
| IL code | Method bodies, compiled from C# by Roslyn | No |
| Resources | Images, strings, other files | No |

Learn: only the manifest is required, but an assembly needs types or resources to be useful. (The book, p. 280, calls only resources optional.)

## Reading metadata

```csharp
using System.Reflection;

Assembly? assembly = Assembly.GetEntryAssembly();   // the app's own assembly; nullable
if (assembly is null) return;

Console.WriteLine(assembly.FullName);           // Refl, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null
Console.WriteLine(assembly.EntryPoint?.Name);   // <Main>$
Console.WriteLine(assembly.GetName().Version);  // 1.0.0.0
Console.WriteLine(assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion); // 1.0.0
Console.WriteLine(assembly.GetCustomAttribute<AssemblyCompanyAttribute>()?.Company);                          // Refl
Console.WriteLine(assembly.GetCustomAttribute<AssemblyFileVersionAttribute>()?.Version);                       // 1.0.0.0
foreach (Attribute a in assembly.GetCustomAttributes())
    Console.WriteLine(a.GetType().Name);
```

```text
CompilationRelaxationsAttribute
RuntimeCompatibilityAttribute
DebuggableAttribute
TargetFrameworkAttribute
AssemblyCompanyAttribute
AssemblyConfigurationAttribute
AssemblyFileVersionAttribute
AssemblyInformationalVersionAttribute
AssemblyProductAttribute
AssemblyTitleAttribute
```

- **Full name** = name, version, culture, public key token. It identifies the assembly; the runtime binds references by it.
- Other ways to get an `Assembly`: `typeof(SomeType).Assembly`, `Assembly.GetExecutingAssembly()`.
- `AssemblyVersionAttribute` is in the source the SDK generates, but not in `GetCustomAttributes()`. The version is part of the assembly's identity. Read it with `GetName().Version`.
- `assembly.Location` is the `.dll` path. In a single-file app it is `""`; see [Publishing](../tooling/0000_publishing_and_aot.md).
- More on `GetCustomAttribute<T>`: [Attributes](../language/0016_attributes.md).

## Setting metadata in the project file

The SDK turns project properties into `[assembly: ...]` attributes. It writes them to `obj/Debug/net10.0/<Project>.AssemblyInfo.cs` before compiling (`GenerateAssemblyInfo`, on by default).

```xml
<PropertyGroup>
  <Version>10.0.1-beta.2</Version>
  <Company>Packt</Company>
</PropertyGroup>
```

| Read with | Value | From |
|---|---|---|
| `GetName().Version` (`AssemblyVersion`) | `10.0.1.0` | `Version` without the suffix |
| `AssemblyFileVersionAttribute` | `10.0.1.0` | Same |
| `AssemblyInformationalVersionAttribute` | `10.0.1-beta.2` | `Version` as written |
| `AssemblyCompanyAttribute` | `Packt` | `Company`. Default: the assembly name |

- Not set: `Version` is `1.0.0`, so the assembly version is `1.0.0.0`.
- In a git repo, the SDK (.NET 8+) appends the commit: `InformationalVersion` was `1.0.0+52c239644652c002f7858f1f7d0496641b511dfc`. Turn off with `<IncludeSourceRevisionInInformationalVersion>false</IncludeSourceRevisionInInformationalVersion>`.
- File-based app: `#:property Version=10.0.1` and `#:property Company=Packt` work the same.

### The old way: attributes in source

```csharp
[assembly: AssemblyCompany("Packt Publishing")]
```

In an SDK project this fails, because the generated file has one too:

```text
obj/Debug/net10.0/Refl.AssemblyInfo.cs(13,12): error CS0579: Duplicate 'System.Reflection.AssemblyCompanyAttribute' attribute
```

Turn off generation for that attribute (`<GenerateAssemblyCompanyAttribute>false</GenerateAssemblyCompanyAttribute>`) or for all (`<GenerateAssemblyInfo>false</GenerateAssemblyInfo>`). Then the source attribute works: `Company` read back `Packt Publishing`. The book (p. 285) says the compiler sets these, so the old way cannot be used. It is the SDK, and it can be turned off.

## Version numbers

| Kind | Format | Example |
|---|---|---|
| `System.Version` (assembly and file version) | `major.minor[.build[.revision]]`, 2 to 4 integers | `10.0.1.0` |
| Semantic versioning (package and informational version) | `MAJOR.MINOR.PATCH[-prerelease][+build]` | `10.0.1-beta.2+52c2396` |

SemVer: MAJOR = breaking changes; MINOR = new features, compatible; PATCH = compatible bug fixes. A prerelease suffix (`-beta.2`) marks an unstable version.

`new Version("10.1.4.7628.345")` throws `ArgumentException: Version string portion was too short or too long.` The book's five-part example (p. 281) is not a valid .NET version.

## Loading an assembly at run time

`AssemblyLoadContext` (`System.Runtime.Loader`) loads assemblies that the app does not reference: plugins, optional features. A **collectible** context can be unloaded, with its assemblies.

```csharp
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;

string path = Path.GetFullPath(args[0]);   // ../libout/DogLib.dll
WeakReference contextRef = LoadAndRun(path);

for (int i = 0; contextRef.IsAlive && i < 10; i++)
{
    GC.Collect();
    GC.WaitForPendingFinalizers();
}
Console.WriteLine($"Unloaded: {!contextRef.IsAlive}");   // Unloaded: True

// NoInlining keeps every reference to the context inside this method, so GC can collect it.
[MethodImpl(MethodImplOptions.NoInlining)]
static WeakReference LoadAndRun(string path)
{
    AssemblyLoadContext context = new("Plugins", isCollectible: true);
    Assembly lib = context.LoadFromAssemblyPath(path);             // absolute path, else ArgumentException
    Console.WriteLine(lib.FullName);                               // DogLib, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null
    Console.WriteLine(lib.IsCollectible);                          // True
    Console.WriteLine(Assembly.GetEntryAssembly()!.IsCollectible); // False
    Console.WriteLine(AssemblyLoadContext.GetLoadContext(lib)?.Name); // Plugins

    Type dogType = lib.GetType("DogLib.Dog")!;
    object dog = Activator.CreateInstance(dogType)!;
    Console.WriteLine(dogType.GetMethod("Speak")!.Invoke(dog, ["Fido"])); // Fido says Woof!

    context.Unload();
    return new WeakReference(context);
}
```

`DogLib` is a class library with `public class Dog { public string Speak(string? name) => $"{name} says Woof!"; }`, built with `dotnet build DogLib -o libout`. The app has no reference to it.

- `Unload()` only **starts** unloading. It finishes when the GC finds no references left to the context, its assemblies, types or objects. The `WeakReference` loop waits for that.
- The app's own assembly and the default context are not collectible.
- The plugin's dependencies load into the default context, unless you subclass `AssemblyLoadContext` and override `Load` (for example with `AssemblyDependencyResolver`).

| Run | Result |
|---|---|
| Normal console project | Works, as above |
| File-based app, `dotnet run` (JIT, `PublishAot` on) | Works. Warnings `IL2026` (`LoadFromAssemblyPath`, `Assembly.GetType`), `IL2072`, `IL2075` |
| Native AOT binary | `System.PlatformNotSupportedException: Operation is not supported on this platform.` from `LoadFromAssemblyPath` |

Native AOT cannot load assemblies at run time. See [Publishing and native AOT](../tooling/0000_publishing_and_aot.md).

## Questions

> [!question]
> What are the four parts of an assembly? Which is required?

> [!answer]-
> Manifest (assembly metadata), type metadata, IL code, resources. Only the manifest is required.

> [!question]
> What makes up an assembly's full name?

> [!answer]-
> Name, version, culture and public key token, e.g. `Refl, Version=1.0.0.0, Culture=neutral, PublicKeyToken=null`.

> [!question]
> `<Version>10.0.1-beta.2</Version>`. What are the assembly version and the informational version?

> [!answer]-
> Assembly version `10.0.1.0` (suffix dropped). Informational version `10.0.1-beta.2`, plus `+<commit>` in a git repo.

> [!question]
> `[assembly: AssemblyCompany("X")]` in source gives `CS0579`. Why, and the fix?

> [!answer]-
> The SDK already generates that attribute from project properties. Set `GenerateAssemblyCompanyAttribute` (or `GenerateAssemblyInfo`) to `false`, or set `<Company>` in the project file instead.

> [!question]
> Why does `GetCustomAttributes()` on an assembly not list `AssemblyVersionAttribute`?

> [!answer]-
> The version is part of the assembly's identity, not a normal custom attribute. Read it with `GetName().Version`.

> [!question]
> You call `context.Unload()`. Is the assembly gone?

> [!answer]-
> Not yet. Unloading finishes only when nothing references the context, its assemblies, types or objects, and the GC has run.

> [!question]
> Does `AssemblyLoadContext.LoadFromAssemblyPath` work in native AOT?

> [!answer]-
> No. It throws `PlatformNotSupportedException`. Under `dotnet run` of a file-based app it works, because that still uses the JIT, but it warns `IL2026`.

## Sources

- [Assembly contents](https://learn.microsoft.com/en-us/dotnet/standard/assembly/contents) (four elements; only the manifest is required)
- [Set assembly attributes in project files](https://learn.microsoft.com/en-us/dotnet/standard/assembly/set-attributes-project-file) (property to attribute table, `Generate*Attribute`, suffix dropped from `AssemblyVersion`, `SourceRevisionId` in .NET 8 SDK)
- [`System.Version`](https://learn.microsoft.com/en-us/dotnet/api/system.version) (2 to 4 components)
- [Semantic Versioning 2.0.0](https://semver.org/)
- [How to use and debug assembly unloadability](https://learn.microsoft.com/en-us/dotnet/standard/assembly/unloadability) (cooperative unload, `NoInlining` + `WeakReference` pattern, `Load` override)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 7: assembly parts p. 280; versioning pp. 281–282; reading assembly metadata pp. 282–283; specific attributes and project properties pp. 284–285; dynamic loading pp. 289–295.
- All snippets run on .NET SDK 10.0.115, Linux x64. Metadata output is from a normal console project named `Refl` built outside a git repo, except the commit-hash line. CS0579, the `ArgumentException`, the IL warnings and the `PlatformNotSupportedException` (native AOT `dotnet publish` of the file-based app) are real output.
