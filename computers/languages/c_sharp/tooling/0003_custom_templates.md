# Custom `dotnet new` Templates

Make your own project and item templates, pack them as a NuGet package, and install them. Every editor that uses `dotnet new` sees them.

## Commands

| Task | Command |
|---|---|
| Install from a folder (while developing) | `dotnet new install ./RecordItem/` |
| Install from a `.nupkg` | `dotnet new install ./bin/Release/Demo.ConsolePlus.Template.1.0.0.nupkg` |
| Install from NuGet | `dotnet new install Microsoft.TemplateEngine.Authoring.Templates` |
| Reinstall the same version | add `--force` |
| List installed packages, with uninstall commands | `dotnet new uninstall` |
| Uninstall | `dotnet new uninstall <PackageId>`, or the same folder path used to install |
| Use | `dotnet new consoleplus -n TemplateTest` |
| See a template's options | `dotnet new consoleplus --help` |

Built-in SDK templates cannot be uninstalled. Templates can run code when used: install only from sources you trust.

## Structure

A template is a folder of normal files plus `.template.config/template.json`:

```text
ConsolePlusProject/
├── .template.config/
│   └── template.json
├── ConsolePlusProject.csproj
├── Program.cs
└── Program.Functions.cs
```

The files are used as they are. The template project still builds and runs like any project.

## `template.json`

```json
{
  "$schema": "http://json.schemastore.org/template",
  "author": "Demo",
  "classifications": [ "Console", "Demo" ],
  "identity": "Demo.ConsolePlus.CSharp",
  "name": "Console App Plus",
  "shortName": "consoleplus",
  "sourceName": "ConsolePlusProject",
  "preferNameDirectory": true,
  "tags": {
    "language": "C#",
    "type": "project"
  }
}
```

| Member | Required | Does |
|---|---|---|
| `identity` | Yes | Unique ID |
| `name` | Yes | Display name |
| `shortName` | Yes | What you type after `dotnet new` |
| `$schema` | No | Gives editors IntelliSense for the file |
| `author`, `description` | No | Shown in help and lists |
| `classifications` | No | Shown in the **Tags** column; used by search |
| `sourceName` | No | Text in file names and contents replaced by `-n <name>`. With no `-n`, the output folder's name is used |
| `preferNameDirectory` | No | `true`: with `-n` and no `-o`, create a folder named after `-n` |
| `tags.type` | No | `project`, `item` or `solution` |
| `symbols` | No | Extra parameters, each becomes a CLI option |

The book's table (p. 112) marks `$schema` as required. Learn marks it optional.

### Always set `sourceName`

The book's `template.json` (p. 117) has no `sourceName`. Then the project file keeps the template's name:

```text
$ dotnet new consoleplus -o TemplateTest     # without sourceName
TemplateTest/ConsolePlusProject.csproj

$ dotnet new consoleplus -n TemplateTest     # with sourceName and preferNameDirectory
TemplateTest/TemplateTest.csproj
```

## Item templates and parameters

An item template makes files, not a project. Set `"type": "item"`. A **symbol** adds an option:

```json
{
  "$schema": "http://json.schemastore.org/template",
  "identity": "Demo.RecordItem.CSharp",
  "name": "Record file",
  "shortName": "recordfile",
  "sourceName": "MyRecord",
  "tags": { "language": "C#", "type": "item" },
  "symbols": {
    "namespace": {
      "type": "parameter",
      "datatype": "text",
      "defaultValue": "MyApp",
      "replaces": "MyApp"
    }
  }
}
```

Template file `MyRecord.cs`:

```csharp
namespace MyApp;

public record MyRecord(int Id, string Name);
```

```bash
dotnet new install ./RecordItem/
dotnet new recordfile -n Customer --namespace TemplateTest.Models
# The template "Record file" was created successfully.
```

`Customer.cs`:

```csharp
namespace TemplateTest.Models;

public record Customer(int Id, string Name);
```

`dotnet new recordfile --help` lists it as `-p:n, --namespace <namespace>  Type: text  Default: MyApp`.

Visual Studio shows installed project and solution templates in **Create a new project**. Item templates do not appear in **Add New Item**; use them from the CLI.

## Pack templates into a NuGet package

```bash
dotnet new install Microsoft.TemplateEngine.Authoring.Templates   # gives: templatepack, template.json
mkdir ConsolePlusTemplate && cd ConsolePlusTemplate
dotnet new templatepack -n ConsolePlusTemplate   # no folder of its own: writes into the current folder
```

Put each template folder under `content/` (delete the sample `content/SampleTemplate/`). Key settings in the generated `.csproj`:

| Setting | Why |
|---|---|
| `<PackageType>Template</PackageType>` | Marks it as a template package; `dotnet new search` finds it on nuget.org |
| `<IncludeContentInPack>true</IncludeContentInPack>` | Packs the `content` files |
| `<IncludeBuildOutput>false</IncludeBuildOutput>` | No compiled DLL in the package |
| `<ContentTargetFolders>content</ContentTargetFolders>` | Where `dotnet new` looks inside the package |
| `<Compile Remove="**\*" />` | Do not compile the template sources |

```bash
dotnet pack
# Successfully created package '.../bin/Release/Demo.ConsolePlus.Template.1.0.0.nupkg'.
dotnet new install bin/Release/Demo.ConsolePlus.Template.1.0.0.nupkg
```

```text
Template Name     Short Name   Language  Tags
----------------  -----------  --------  ------------
Console App Plus  consoleplus  [C#]      Console/Demo
```

> [!warning] The current authoring package targets .NET 11
> `Microsoft.TemplateEngine.Authoring.Templates` installed as version 11.0.100. Its `templatepack` project failed to pack on SDK 10.0.115 twice:
> 1. `<TargetFramework>$(BundledNETCoreAppTargetFramework)</TargetFramework>` gave `error NETSDK1013: The TargetFramework value '' was not recognized.` Fix: `net10.0`.
> 2. `<PackageReference Include="Microsoft.TemplateEngine.Authoring.Tasks" Version="*" ... />` restored 11.0.100, which failed with `error MSB4061: The "ValidateTemplates" task could not be instantiated ... Could not load file or assembly 'System.Runtime, Version=11.0.0.0'`. Fix: `Version="10.0.*"`.

The book (p. 114) shows the package as `Microsoft.TemplateEngine.Tasks`. The template now writes `Microsoft.TemplateEngine.Authoring.Tasks`.

## Questions

> [!question]
> Which three `template.json` members are required?

> [!answer]-
> `identity`, `name` and `shortName`.

> [!question]
> You create a project from your template with `-n TemplateTest`, but the `.csproj` keeps the template's name. What is missing?

> [!answer]-
> `sourceName`. Set it to the text to replace, e.g. `"sourceName": "ConsolePlusProject"`.

> [!question]
> What does `preferNameDirectory: true` do?

> [!answer]-
> With `-n` and no `-o`, `dotnet new` creates a folder named after `-n` instead of writing into the current folder.

> [!question]
> How do you test a template without packing it?

> [!answer]-
> `dotnet new install <folder>`, where the folder contains `.template.config/`. Uninstall with the same path.

> [!question]
> Which project template creates a template package project, and which package provides it?

> [!answer]-
> `templatepack`, from `Microsoft.TemplateEngine.Authoring.Templates`.

> [!question]
> How do you declare an item template?

> [!answer]-
> `"tags": { "type": "item" }` in `template.json`.

## Sources

- [.NET templates for authors](https://learn.microsoft.com/en-us/dotnet/core/tools/templates) (structure, `template.json` fields and which are required, symbols, packaging settings, `templatepack`, install and uninstall, Visual Studio integration)
- [dotnet/templating wiki](https://github.com/dotnet/templating/wiki) and [JSON schema](https://json.schemastore.org/template)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 2: custom templates pp. 111–118; Table 2.6 p. 112; `templatepack` project pp. 113–114; `template.json` p. 117; pack and install p. 118.
- All commands run on .NET SDK 10.0.115, Linux x64, with a separate template settings folder (`--debug:custom-hive`) so the user's installed templates were not touched. Outputs and errors are real.
