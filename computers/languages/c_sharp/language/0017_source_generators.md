# Source Generators

A **source generator** is a compiler plugin. It runs inside the C# compiler (Roslyn) during the build, reads your code, and adds more C# files to the same compilation. This page: writing an incremental generator, referencing it, and seeing what it generated.

## Why

| Run-time reflection | Source generator |
|---|---|
| Inspects types while the app runs | Inspects them at build time |
| Slower start; breaks under trimming and native AOT ([Reflection](../standard_library/0014_reflection.md)) | Plain compiled code. Works with AOT |
| Errors at run time | Errors at build time |

Generators can only **add** code. They cannot change or remove yours. So they usually fill in a `partial` type or member you declared.

Generators that ship with .NET:

| You write | Generator produces | Page |
|---|---|---|
| `[GeneratedRegex(...)] static partial Regex X { get; }` | The regex matching code | [Regex](../standard_library/0005_regex.md) |
| `partial class Ctx : JsonSerializerContext` with `[JsonSerializable]` | Serialization code, no reflection | [JSON](../standard_library/0009_json_serialization.md) |
| Minimal API with `AddValidation()` | Validation code for `public` types | [Responses and validation](../asp_net_core/0004_minimal_api_responses_and_validation.md) |
| `[LoggerMessage(...)] static partial void Log...(ILogger logger, ...)` | The logging method body | [High-performance logging](../packages/0014_high_performance_logging.md) |

## `ISourceGenerator` is deprecated

The book (pp. 303–304) implements `ISourceGenerator`. Roslyn's spec: "Source generators implementing `ISourceGenerator` have been deprecated in favor of incremental generators." With `Microsoft.CodeAnalysis.CSharp` 5.0.0, a generator written the book's way does not build:

```text
error RS1042:  [GenLib/GenLib.csproj]
error RS1035: The symbol 'GeneratorExecutionContext' is banned for use by analyzers: Non-incremental source generators should not be used, implement IIncrementalGenerator instead
```

The build printed no text for RS1042. Its rule title is "Implementations of this interface are not allowed". Implement `IIncrementalGenerator`.

## The generator project

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>netstandard2.0</TargetFramework>
    <LangVersion>12</LangVersion>
    <Nullable>enable</Nullable>
    <EnforceExtendedAnalyzerRules>true</EnforceExtendedAnalyzerRules>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="Microsoft.CodeAnalysis.CSharp" Version="5.0.0" PrivateAssets="all" />
  </ItemGroup>
</Project>
```

| Setting | Why |
|---|---|
| `netstandard2.0` | The compiler runs on .NET Framework (Visual Studio, `msbuild`) and on .NET (`dotnet build`). `netstandard2.0` loads in both. The app using the generator can target anything |
| `LangVersion` | `netstandard2.0` defaults to C# 7.3. Raising it is officially unsupported, but common in generator projects (the one above uses 12 and builds). Syntax-only features work; features that need runtime types fail, e.g. `record` needs `IsExternalInit`. See [Creating packages](../packages/0001_creating_packages.md) |
| `EnforceExtendedAnalyzerRules` | Turns on the analyzer-author rules (RS1035 and others) |
| `Microsoft.CodeAnalysis.CSharp` | The Roslyn API. It brings `Microsoft.CodeAnalysis.Analyzers` (3.11.0 or later) with it; the book adds that one by hand too |
| `PrivateAssets="all"` | The package does not flow to projects that reference this one. The compiler already supplies Roslyn |

The package version must not be newer than the compiler that runs the generator. SDK 10.0.115 runs compiler 5.0.0. With package 5.12.0, the generator was skipped with only a warning, then the app failed:

```text
warning CS9057: Analyzer assembly '.../GenLib.dll' cannot be used because it references version '5.12.0.0' of the compiler, which is newer than the currently running version '5.0.0.0'.
error CS0246: The type or namespace name 'GenerateToString' could not be found (are you missing a using directive or an assembly reference?)
```

## An incremental generator

Adds a `ToString()` to any `partial` class marked `[GenerateToString]`.

```csharp
using System.Linq;
using Microsoft.CodeAnalysis;

namespace GenLib;

[Generator]
public class ToStringGenerator : IIncrementalGenerator
{
    public void Initialize(IncrementalGeneratorInitializationContext context)
    {
        context.RegisterPostInitializationOutput(static ctx => ctx.AddSource(
            "GenerateToStringAttribute.g.cs", """
            namespace GenLib;

            [System.AttributeUsage(System.AttributeTargets.Class)]
            internal sealed class GenerateToStringAttribute : System.Attribute { }
            """));

        // The transform returns strings, not symbols, so the step's output is equatable and cacheable.
        IncrementalValuesProvider<(string? Namespace, string Name, string Body)> classes =
            context.SyntaxProvider.ForAttributeWithMetadataName(
                "GenLib.GenerateToStringAttribute",
                predicate: static (node, _) => true,
                transform: static (ctx, _) =>
                {
                    INamedTypeSymbol type = (INamedTypeSymbol)ctx.TargetSymbol;
                    string body = string.Join(", ", type.GetMembers().OfType<IPropertySymbol>()
                        .Select(p => $"{p.Name} = {{{p.Name}}}"));
                    string? ns = type.ContainingNamespace.IsGlobalNamespace
                        ? null : type.ContainingNamespace.ToDisplayString();
                    return (ns, type.Name, body);
                });

        context.RegisterSourceOutput(classes, static (spc, c) => spc.AddSource(
            $"{c.Name}.ToString.g.cs", $$"""
            {{(c.Namespace is null ? "" : $"namespace {c.Namespace};")}}

            partial class {{c.Name}}
            {
                public override string ToString() => $"{{c.Name}}({{c.Body}})";
            }
            """));
    }
}
```

| Piece | Does |
|---|---|
| `[Generator]` + `IIncrementalGenerator` | Marks the class as a generator. One method: `Initialize`, which builds a pipeline |
| `RegisterPostInitializationOutput` | Adds fixed source first, before the pipeline. Here: the marker attribute, so users can write `[GenerateToString]` |
| `ForAttributeWithMetadataName` | Finds declarations with that attribute. Roslyn's cookbook: usually far faster than scanning all syntax with `CreateSyntaxProvider` |
| `transform` | Turns each match into a small model |
| `RegisterSourceOutput` | Writes one file per model with `AddSource(hintName, source)`. Convention: `.g.cs` |

**Incremental** means each pipeline step's output is cached. If a step's output equals last build's, later steps are skipped. So the model must have value equality. Use strings, tuples or records. Never keep `ISymbol` or syntax nodes in it; they are never equal across builds. (A `record` on `netstandard2.0` needs `IsExternalInit`; the tuple avoids that.)

`$$"""` is a raw string literal with two `$`: `{{x}}` is a hole, a single `{` is literal text.

## Using it

```xml
<ItemGroup>
  <ProjectReference Include="..\GenLib\GenLib.csproj"
                    OutputItemType="Analyzer"
                    ReferenceOutputAssembly="false" />
</ItemGroup>
```

`OutputItemType="Analyzer"` hands the DLL to the compiler. `ReferenceOutputAssembly="false"` keeps it out of the app's references.

```csharp
using GenLib;

Console.WriteLine(new Person { Name = "Ada", Age = 36 }); // Person(Name = Ada, Age = 36)

[GenerateToString]
partial class Person
{
    public string Name { get; set; } = "";
    public int Age { get; set; }
}
```

Without `partial`: `error CS0260: Missing partial modifier on declaration of type 'Person'; another partial declaration of this type exists`.

A file-based app with `#:project ../GenLib/GenLib.csproj` adds a normal reference, not an analyzer. The generator did not run (`CS0246`). Use a project.

## Seeing the generated code

The generator runs on every build. The files exist only in memory unless you ask:

```xml
<PropertyGroup>
  <EmitCompilerGeneratedFiles>true</EmitCompilerGeneratedFiles>
</PropertyGroup>
```

```text
obj/Debug/net10.0/generated/GenLib/GenLib.ToStringGenerator/GenerateToStringAttribute.g.cs
obj/Debug/net10.0/generated/GenLib/GenLib.ToStringGenerator/Person.ToString.g.cs
```

Path: `generated/<generator assembly>/<generator full type name>/<hint name>`. `Person.ToString.g.cs`:

```csharp
partial class Person
{
    public override string ToString() => $"Person(Name = {Name}, Age = {Age})";
}
```

The book (p. 306) says VS Code needs this property to generate the file. In the test the generator ran without it (same output); the property only writes the files to disk.

`CompilerGeneratedFilesOutputPath` moves them, e.g. to `Generated`. Inside the project folder, the next build compiles them a second time: `CS0101`, `CS0111` and `CS0579` duplicates. Exclude them:

```xml
<ItemGroup>
  <Compile Remove="$(CompilerGeneratedFilesOutputPath)/**/*.cs" />
</ItemGroup>
```

## Questions

> [!question]
> Can a source generator change code you wrote?

> [!answer]-
> No. It can only add source to the compilation. That is why generated code fills in `partial` types and members.

> [!question]
> Which interface should a new generator implement? What happens with `ISourceGenerator`?

> [!answer]-
> `IIncrementalGenerator`, with one method, `Initialize`. `ISourceGenerator` is deprecated; with current Roslyn packages it fails to build with `RS1042` and `RS1035`.

> [!question]
> Why does a generator target `netstandard2.0`?

> [!answer]-
> The compiler runs on .NET Framework (Visual Studio, `msbuild`) and on .NET (`dotnet build`). `netstandard2.0` loads in both.

> [!question]
> The generator references `Microsoft.CodeAnalysis.CSharp` 5.12.0 but the SDK's compiler is 5.0.0. What happens?

> [!answer]-
> Warning `CS9057`: the analyzer is skipped. Code that needs the generated types then fails, e.g. `CS0246`.

> [!question]
> Why must an incremental generator's model not hold an `ISymbol`?

> [!answer]-
> Caching compares each step's output with the last build's. Symbols are never equal across builds, so every later step would rerun. Use strings, tuples or records.

> [!question]
> What do `OutputItemType="Analyzer"` and `ReferenceOutputAssembly="false"` do on the `ProjectReference`?

> [!answer]-
> The first hands the DLL to the compiler as an analyzer/generator. The second stops the app from referencing it as a normal assembly.

> [!question]
> How do you see generated files, and where are they?

> [!answer]-
> Set `EmitCompilerGeneratedFiles` to `true`. They appear in `obj/<config>/<tfm>/generated/<generator assembly>/<generator type>/`. With `CompilerGeneratedFilesOutputPath` inside the project, also add `<Compile Remove=...>` or the next build compiles them twice.

## Sources

- [Source generators design spec](https://github.com/dotnet/roslyn/blob/main/docs/features/source-generators.md) (additive only; `ISourceGenerator` deprecated)
- [Incremental generators](https://github.com/dotnet/roslyn/blob/main/docs/features/incremental-generators.md) (pipeline, caching, `ForAttributeWithMetadataName`, `RegisterPostInitializationOutput`)
- [Incremental generators cookbook](https://github.com/dotnet/roslyn/blob/main/docs/features/incremental-generators.cookbook.md) (use records for models; never put symbols in models)
- [Roslyn discussion #49320](https://github.com/dotnet/roslyn/discussions/49320) (Roslyn maintainers: the compiler runs on .NET Framework and .NET, hence `netstandard2.0`; no restriction on consuming projects). No current Learn page states this.
- [Microsoft.CodeAnalysis.Analyzers rules](https://github.com/dotnet/roslyn/blob/main/src/RoslynAnalyzers/Microsoft.CodeAnalysis.Analyzers/Microsoft.CodeAnalysis.Analyzers.md) (RS1035, RS1042)
- The book's Learn link (`csharp/roslyn-sdk/source-generators-overview`) now redirects to the general [Roslyn SDK](https://learn.microsoft.com/en-us/dotnet/csharp/roslyn-sdk/) page.
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 7: what generators are and the JSON example p. 301; the `Message` example and `netstandard2.0` pp. 302–303; generator project and `ISourceGenerator` pp. 303–304; `ProjectReference` p. 305; `EmitCompilerGeneratedFiles` and `CompilerGeneratedFilesOutputPath` p. 306.
- All code built and run on .NET SDK 10.0.115 (compiler 5.0.0), `Microsoft.CodeAnalysis.CSharp` 5.0.0 from nuget.org. RS1035, RS1042, CS9057, CS0246, CS0260 and the duplicate errors are real output.
