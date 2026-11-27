# Solution Structure for Web Projects

How the book lays out a multi-project web solution, the `.slnx` solution format, and Central Package Management.

## Layout

One solution, one name prefix, one project per job:

```
ModernWeb/
├── ModernWeb.slnx
├── Directory.Packages.props        # package versions for every project below
├── Northwind.EntityModels/         # classlib: entity classes only
├── Northwind.DataContext/          # classlib: DbContext + EF Core provider package
├── Northwind.Web/                  # Sdk.Web: references DataContext
└── Northwind.UnitTests/            # xUnit
```

| Project | Why separate |
|---|---|
| Entity models | Clients (Blazor WebAssembly, mobile) can use them without the database provider |
| Data context | Only the server needs it, and the provider package with it |

Unit tests: [xUnit](../tooling/0008_unit_testing_xunit.md). Layering a solution by dependency direction: [clean architecture](../../../software_design/0005_clean_architecture.md).

Each web project needs its own ports to run side by side. The book uses `5130`/`5131` for `Northwind.Web`, set in its `launchSettings.json`.

## `.slnx` solution files

```bash
dotnet new sln -n ModernWeb
dotnet sln add Northwind.Web
cat ModernWeb.slnx
# <Solution>
#   <Project Path="Northwind.Web/Northwind.Web.csproj" />
# </Solution>
```

- .NET 10 SDK: `dotnet new sln` creates `.slnx` (XML) by default. Before: `.sln`. Templates can differ: `aspire new aspire-starter` (Aspire 17) still creates a `.sln` ([Aspire basics](../tooling/0023_aspire_basics.md#create-a-solution)).
- Old format: `dotnet new sln --format sln`.
- The SDK reads `.slnx` since 9.0.200.

## Central Package Management (CPM)

Versions live in one `Directory.Packages.props`. Projects list packages without versions.

```bash
dotnet new packagesprops
```

```xml
<Project>
  <PropertyGroup>
    <ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>
    <Net10>10.0.15</Net10>
  </PropertyGroup>
  <ItemGroup Label="For EF Core.">
    <PackageVersion Include="Microsoft.EntityFrameworkCore.Sqlite" Version="$(Net10)" />
  </ItemGroup>
</Project>
```

`Northwind.DataContext.csproj`, after `dotnet add package Microsoft.EntityFrameworkCore.Sqlite`:

```xml
<ItemGroup>
  <PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" />
</ItemGroup>
```

| Item | Where | Has `Version`? |
|---|---|---|
| `<PackageVersion>` | `Directory.Packages.props` | Yes |
| `<PackageReference>` | `.csproj` | No. With one: `error NU1008: The following PackageReference items cannot define a value for Version` |
| `<PackageReference VersionOverride="...">` | `.csproj` | Overrides the central version for this project |

- `$(Net10)` is an MSBuild property. Change it once to update every package that uses it.
- MSBuild uses the `Directory.Packages.props` closest to the project, searching up the folders. Only that one.
- More than one package source configured: warning `NU1507`. Fix with **package source mapping** in `nuget.config`, or use one source.

ASP.NET Core itself needs no entry here: it comes with `Sdk="Microsoft.NET.Sdk.Web"`. See [ASP.NET Core basics](0000_aspnet_core_basics.md).

## Questions

> [!question]
> What does `dotnet new sln` create on the .NET 10 SDK? How do you get the old format?

> [!answer]-
> A `.slnx` file (XML). `dotnet new sln --format sln` gives the old `.sln`.

> [!question]
> Why put entity models and the `DbContext` in different class libraries?

> [!answer]-
> Clients can use the entity models without the database provider. Only the server needs the data context.

> [!question]
> With CPM on, a `.csproj` has `<PackageReference Include="X" Version="1.0.0" />`. What happens?

> [!answer]-
> Restore fails with `NU1008`. Remove `Version`, or use `VersionOverride` to override the central version.

> [!question]
> Which file holds the versions in CPM, and which property turns it on?

> [!answer]-
> `Directory.Packages.props`, with `<ManagePackageVersionsCentrally>true</ManagePackageVersionsCentrally>`.

## Sources

- [Breaking change: `dotnet new sln` defaults to SLNX](https://learn.microsoft.com/en-us/dotnet/core/compatibility/sdk/10.0/dotnet-new-sln-slnx-default) (.NET 10, `--format sln`, SLNX support since SDK 9.0.200)
- [Central Package Management](https://learn.microsoft.com/en-us/nuget/consume-packages/central-package-management) (`Directory.Packages.props`, `PackageVersion`, `VersionOverride`, closest file wins, `NU1507`)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 12: structuring projects and port numbers pp. 618–620; CPM pp. 620–625; package source mapping pp. 625–627; separate entity model and data context libraries pp. 628–631.
- Run on .NET SDK 10.0.115, Linux. `.slnx` content, the `PackageReference` written by `dotnet add package`, and `NU1008` are real output. `VersionOverride` restore succeeded.
