# `.editorconfig` and `dotnet format`

One file sets code style for every editor on a team. `dotnet format` applies it from the command line.

## The file

```ini
# Top-most .editorconfig: stop searching parent folders.
root = true

# All files
[*]
indent_style = space

# This two-space indent rule only applies to C# files.
[*.cs]
indent_size = 2
dotnet_diagnostic.IDE0005.severity = warning
```

| Syntax | Means |
|---|---|
| `# ...` | Comment |
| `key = value` | One property per line |
| `[*.cs]`, `[*.{cs,vb}]` | Section: the following lines apply to files matching the glob |
| `root = true` | Stop looking in parent folders |

Editors look for `.editorconfig` in the file's folder and every parent, until the drive root or a file with `root = true`.

Which value wins:

| Conflict | Winner |
|---|---|
| Same key twice in one file | The later line |
| Two `.editorconfig` files | The one deeper in the folder tree (closer to the code file) |
| `.editorconfig` vs a global `.globalconfig` | `.editorconfig` |
| `.editorconfig` vs Visual Studio's own Options | `.editorconfig` |

## Common properties

Standard ones, understood by most editors:

| Property | Values |
|---|---|
| `indent_style` | `space`, `tab` |
| `indent_size` | number, or `tab` |
| `tab_width` | number |
| `end_of_line` | `lf`, `cr`, `crlf` |
| `charset` | `utf-8`, `latin1`, ... |
| `trim_trailing_whitespace` | `true`, `false` |
| `insert_final_newline` | `true`, `false` |

.NET adds its own keys:

| Key | Example |
|---|---|
| Rule severity | `dotnet_diagnostic.IDE0005.severity = warning` (IDE0005: unnecessary `using` directive) |
| Code style preference | `csharp_style_expression_bodied_constructors = false:silent` |
| Formatting | `csharp_space_around_binary_operators = before_and_after` |
| Naming rules | `dotnet_naming_rule.<name>.severity` / `.symbols` / `.style` |

| Severity | On build |
|---|---|
| `error` | Build error; the build fails |
| `warning` | Build warning |
| `suggestion` | Build message; IDE suggestion. Called `info` by `dotnet format` |
| `silent` | Not shown, but still used by code cleanup and quick actions |
| `none` | Off |
| `default` | The rule's own default |

## Start from Microsoft's defaults

```bash
dotnet new editorconfig          # 389 lines: .NET code style, formatting, naming defaults
dotnet new editorconfig --empty  # minimal file
```

The default file sets `indent_size = 4` for `*.cs` and `2` for XML, project and JSON files.

## `dotnet format`

Adding an `.editorconfig` does not change existing code. `dotnet format` applies it. It is the CLI equivalent of Visual Studio's **Code Cleanup**.

| Command | Does |
|---|---|
| `dotnet format` | Whitespace, code style and analyzer fixes |
| `dotnet format whitespace` | Whitespace only |
| `dotnet format style` | Code style rules (IDExxxx) only |
| `dotnet format analyzers` | Other analyzers (CAxxxx, third-party) only |
| `--verify-no-changes` | Change nothing. Non-zero exit code if anything would change. For CI |
| `--severity info` | Also fix `suggestion` rules. Default: `warn` and above only |
| `--diagnostics IDE0005` | Fix only these rule IDs |
| `--include ./src/` / `--exclude ./src/gen/` | Limit the files |

With the `.editorconfig` above and this `Program.cs`:

```csharp
using System.Text;

if (args.Length == 0)
{
        Console.WriteLine("hi");
}
```

```text
$ dotnet format --verify-no-changes
Program.cs(5,3): error WHITESPACE: Fix whitespace formatting. Delete 6 characters. [App.csproj]
Program.cs(1,1): warning IDE0005: Using directive is unnecessary. [App.csproj]
$ echo $?
2
$ dotnet format
```

`Program.cs` after:

```csharp
if (args.Length == 0)
{
  Console.WriteLine("hi");
}
```

With `IDE0005` at `suggestion`, `dotnet format style` left the `using` in place. `dotnet format style --severity info` removed it.

## Style warnings on build

In the run, `dotnet build` did not report IDE0005, even at `warning`. `EnforceCodeStyleInBuild` turns code style (IDE) rules on for builds:

```xml
<PropertyGroup>
  <EnforceCodeStyleInBuild>true</EnforceCodeStyleInBuild>
  <GenerateDocumentationFile>true</GenerateDocumentationFile> <!-- IDE0005 needs this -->
</PropertyGroup>
```

With only `EnforceCodeStyleInBuild`, the build warns:

```text
warning EnableGenerateDocumentationFile: Set MSBuild property 'GenerateDocumentationFile' to 'true' in project file to enable IDE0005 (Remove unnecessary usings/imports) on build (https://github.com/dotnet/roslyn/issues/41640)
```

With both: `Program.cs(1,1): warning IDE0005: Using directive is unnecessary.`

## Questions

> [!question]
> Two `.editorconfig` files set `indent_size` differently. Which wins?

> [!answer]-
> The one deeper in the folder tree, closer to the code file. Within one file, the later line wins.

> [!question]
> What does `root = true` do?

> [!answer]-
> Stops the search for `.editorconfig` files in parent folders.

> [!question]
> Set C# files to 4-space indentation.

> [!answer]-
> `[*.cs]`, then `indent_style = space` and `indent_size = 4`.

> [!question]
> How do you fail a CI build when code is not formatted?

> [!answer]-
> `dotnet format --verify-no-changes`. It changes nothing and exits non-zero (2 in the run above) if anything would change.

> [!question]
> A rule is set to `suggestion`. Why does `dotnet format` not fix it?

> [!answer]-
> By default it fixes only `warn` and above. Add `--severity info`.

> [!question]
> IDE0005 is at `warning` but `dotnet build` does not show it. Why?

> [!answer]-
> Set `EnforceCodeStyleInBuild` to `true` so the build runs code style rules. IDE0005 also needs `GenerateDocumentationFile` set to `true`.

## Sources

- [EditorConfig](https://editorconfig.org/) (file search, `root`, standard properties)
- [Configuration files for code analysis rules](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/configuration-files) (precedence table, `.globalconfig`)
- [Configure code analysis rules](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/configuration-options) (severity values; "Info" = `suggestion`)
- [dotnet format](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-format) (subcommands, `--severity` default `warn`, `--verify-no-changes`)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 2: `.editorconfig` pp. 67–69; Table 2.1 p. 68; Visual Studio Code Cleanup and the .NET editorconfig file pp. 84–85.
- All commands, outputs and warnings from runs on .NET SDK 10.0.115, Linux x64.
