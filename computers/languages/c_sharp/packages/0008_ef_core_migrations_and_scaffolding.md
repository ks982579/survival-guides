# EF Core: Migrations and Scaffolding

The `dotnet ef` command-line tools: scaffold a model from an existing database (database first), and evolve a database from the model with migrations (code first).

## Database first vs code first

| Approach | Start with | Tool |
|---|---|---|
| Database first | An existing database | `dotnet ef dbcontext scaffold` (reverse engineering) |
| Code first | Entity classes | `dotnet ef migrations add`, `dotnet ef database update` |

## Install the tools

```bash
dotnet tool install --global dotnet-ef      # or: dotnet tool update --global dotnet-ef
dotnet add package Microsoft.EntityFrameworkCore.Design
```

- `dotnet-ef` is a .NET tool, not part of the SDK. Install it globally, or locally with a tool manifest (`dotnet new tool-manifest`, then `dotnet tool install dotnet-ef`).
- Pin the version to match the EF Core packages: `--version 10.0.15`.
- The project needs the `Microsoft.EntityFrameworkCore.Design` package. `dotnet add package` adds it with `PrivateAssets="all"`, so it does not flow to projects that reference yours.
- `dotnet ef` needs a project file. Run in a folder with only a file-based app and you get: `No project was found. Change the current working directory or use the --project option.`

Project roles:

| Option | Meaning | Default |
|---|---|---|
| `--project`, `-p` | Target project: where files are added | Current folder |
| `--startup-project`, `-s` | Startup project: built and run to get the model and connection string | Current folder |
| `--context`, `-c` | Which `DbContext` | The only one. Required if there are several. |

Typical split: context and entities in a class library (`-p`), web app that configures it (`-s`).

## Scaffolding (reverse engineering)

Generates a `DbContext` and entity classes from a database schema. Each table needs a primary key.

```bash
dotnet ef dbcontext scaffold "Data Source=Northwind.db" Microsoft.EntityFrameworkCore.Sqlite \
  --table Categories --table Products --output-dir AutoGenModels \
  --namespace WorkingWithEFCore.AutoGen --data-annotations --context NorthwindDb
```

| Argument / option | Meaning |
|---|---|
| `"Data Source=Northwind.db"` | Connection string. Or `Name=ConnectionStrings:Northwind` to read it from configuration. |
| `Microsoft.EntityFrameworkCore.Sqlite` | Provider, usually the package name |
| `--table`, `-t` | Tables to include. Repeat per table. Default: all. |
| `--output-dir`, `-o` | Folder for entity classes |
| `--namespace`, `-n` | Namespace for generated classes |
| `--data-annotations`, `-d` | Use attributes where possible. Default: Fluent API only. |
| `--context`, `-c` | Name of the `DbContext` class. Default: database name + `Context`. |
| `--no-onconfiguring` | Do not generate `OnConfiguring` with the connection string |
| `--no-pluralize` | Turn off the pluralizer (`Categories` table → `Category` class) |
| `--use-database-names` | Keep table and column names as they are in the database |
| `--force`, `-f` | Overwrite existing files |

Input table (from the book's Northwind script):

```sql
CREATE TABLE Categories (
    CategoryId   INTEGER       PRIMARY KEY,
    CategoryName NVARCHAR (15) NOT NULL,
    Description  "NTEXT",
    Picture      "IMAGE"
);
CREATE INDEX CategoryName ON Categories (CategoryName);
```

Generated `AutoGenModels/Category.cs` (`using` lines cut):

```csharp
namespace WorkingWithEFCore.AutoGen;

[Index("CategoryName", Name = "CategoryName")]
public partial class Category
{
    [Key]
    public int CategoryId { get; set; }

    [Column(TypeName = "NVARCHAR (15)")]
    public string CategoryName { get; set; } = null!;

    [Column(TypeName = "NTEXT")]
    public string? Description { get; set; }

    [Column(TypeName = "IMAGE")]
    public byte[]? Picture { get; set; }

    [InverseProperty("Category")]
    public virtual ICollection<Product> Products { get; set; } = new List<Product>();
}
```

Generated `AutoGenModels/NorthwindDb.cs` (`#warning` text cut):

```csharp
public partial class NorthwindDb : DbContext
{
    public NorthwindDb()
    {
    }

    public NorthwindDb(DbContextOptions<NorthwindDb> options)
        : base(options)
    {
    }

    public virtual DbSet<Category> Categories { get; set; }

    public virtual DbSet<Product> Products { get; set; }

    protected override void OnConfiguring(DbContextOptionsBuilder optionsBuilder)
#warning To protect potentially sensitive information in your connection string, ...
        => optionsBuilder.UseSqlite("Data Source=Northwind.db");

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Category>(entity =>
        {
            entity.Property(e => e.CategoryId).ValueGeneratedNever();
        });

        modelBuilder.Entity<Product>(entity =>
        {
            entity.Property(e => e.ProductId).ValueGeneratedNever();
            entity.Property(e => e.UnitPrice).HasDefaultValue(0);
            entity.Property(e => e.UnitsInStock).HasDefaultValue((short)0);
        });

        OnModelCreatingPartial(modelBuilder);
    }

    partial void OnModelCreatingPartial(ModelBuilder modelBuilder);
}
```

What to notice:

- Classes are `partial`. Put your own code in a second partial file. Re-scaffolding overwrites the generated files, not yours.
- `OnModelCreatingPartial` is a partial method. Implement it in your partial `NorthwindDb` file to add or override Fluent API config. It runs after the generated config.
- Even with `--data-annotations`, some config stays Fluent (`ValueGeneratedNever`, `HasDefaultValue`). Attributes cannot express everything.
- Two constructors: the parameterless one uses `OnConfiguring`; the options one is for `AddDbContext`.
- The connection string is hard-coded with a `#warning`. Use `Name=...` or `--no-onconfiguring` instead.
- `[Column(TypeName = ...)]` only matters if you create a database from this model.
- Nullable reference types are used if the project has them on: `string?` for nullable columns, `= null!` for required ones.
- Check the generated types. SQLite types are loose: in a test run, the `"MONEY"` column `UnitPrice` became `int? UnitPrice`, not `decimal?`.
- Scaffold once and then edit freely, or re-scaffold on every schema change and never edit the generated files. Not both.

## Migrations

A migration is a C# class that moves the schema from one model version to the next, keeping existing data.

Model used below: `Category` and `Product` with `NorthwindDb`, as on [Setup and models](0002_ef_core_setup_and_models.md) but without seed data, in a normal console project.

```bash
dotnet ef migrations add InitialCreate
```

```
Build started...
Build succeeded.
Done. To undo this action, use 'ef migrations remove'
```

Files created in `Migrations/`:

| File | Holds |
|---|---|
| `<timestamp>_InitialCreate.cs` | `Up()` applies the change, `Down()` reverts it |
| `<timestamp>_InitialCreate.Designer.cs` | Metadata for EF |
| `NorthwindDbModelSnapshot.cs` | The current model. The next `migrations add` compares against it. Commit it. |

Part of `Up()`:

```csharp
migrationBuilder.CreateTable(
    name: "Categories",
    columns: table => new
    {
        CategoryId = table.Column<int>(type: "INTEGER", nullable: false)
            .Annotation("Sqlite:Autoincrement", true),
        CategoryName = table.Column<string>(type: "TEXT", nullable: false)
    },
    constraints: table =>
    {
        table.PrimaryKey("PK_Categories", x => x.CategoryId);
    });
```

Apply it:

```bash
dotnet ef database update
```

```
Acquiring an exclusive lock for migration application. See https://aka.ms/efcore-docs-migrations-lock for more information if this takes too long.
Applying migration '20261127112023_InitialCreate'.
Done.
```

EF Core records applied migrations in the `__EFMigrationsHistory` table. The next `database update` only applies new ones.

Change the model (add `public bool Discontinued { get; set; }` to `Product`), then:

```bash
dotnet ef migrations add AddDiscontinued
dotnet ef migrations list
```

```
20261127112023_InitialCreate
20261127112035_AddDiscontinued (Pending)
```

The new `Up()`:

```csharp
migrationBuilder.AddColumn<bool>(
    name: "Discontinued",
    table: "Products",
    type: "INTEGER",
    nullable: false,
    defaultValue: false);
```

Script it instead of applying it (for review or a DBA):

```bash
dotnet ef migrations script InitialCreate
```

```sql
BEGIN TRANSACTION;
ALTER TABLE "Products" ADD "Discontinued" INTEGER NOT NULL DEFAULT 0;

INSERT INTO "__EFMigrationsHistory" ("MigrationId", "ProductVersion")
VALUES ('20261127112035_AddDiscontinued', '10.0.15');

COMMIT;
```

### Command cheatsheet

| Command | Does |
|---|---|
| `dotnet ef migrations add <Name>` | Compares model to snapshot, writes a new migration |
| `dotnet ef migrations remove` | Removes the last migration (code only) and reverts the snapshot |
| `dotnet ef migrations list` | Lists migrations, marks unapplied ones `(Pending)` |
| `dotnet ef migrations script [From] [To]` | Writes SQL. `From` defaults to `0` (empty database). |
| `dotnet ef migrations script --idempotent` | SQL that works on a database at any migration. Not supported on SQLite. |
| `dotnet ef migrations bundle` | Builds an executable that applies migrations, for deployment |
| `dotnet ef migrations has-pending-model-changes` | Checks for model changes since the last migration (EF Core 8+) |
| `dotnet ef database update [Migration]` | Applies migrations up to the latest, or to the one named. `0` reverts all. |
| `dotnet ef database update --connection "<cs>"` | Same, against another database |
| `dotnet ef database drop` | Deletes the database |
| `dotnet ef dbcontext info` / `list` | Shows context details / lists contexts |
| `dotnet ef dbcontext scaffold <cs> <provider>` | Reverse engineering (above) |

- `database update <OlderMigration>` reverts every newer migration by running their `Down()` methods.
- `migrations remove --force` also reverts the last migration in the database, not just the code.
- `dotnet ef database update` is fine for local development. For production, Microsoft suggests a migration bundle, or a reviewed SQL script when SQL approval is needed.
- Do not mix with `EnsureCreated` ([setup](0002_ef_core_setup_and_models.md#ensurecreated-and-ensuredeleted)). Microsoft: they "don't work well together", and switching from `EnsureCreated` to migrations is not seamless. Simplest switch: drop the database and recreate it with migrations.
- SQLite cannot do some schema changes in place. EF Core rebuilds the table for those (e.g. `DropColumn`, `AlterColumn`), and throws `NotSupportedException` when it cannot.

## Questions

> [!question]
> Which package must a project reference before `dotnet ef` works on it?

> [!answer]-
> `Microsoft.EntityFrameworkCore.Design`. The `dotnet-ef` tool itself is installed separately with `dotnet tool install`.

> [!question]
> You re-scaffold after a schema change. How do you keep your own code and Fluent API config?

> [!answer]-
> Put them in separate partial class files. Fluent API goes in your implementation of the partial method `OnModelCreatingPartial`. Re-scaffolding overwrites only the generated files.

> [!question]
> Why does `--data-annotations` still leave Fluent API code in `OnModelCreating`?

> [!answer]-
> Attributes cannot express everything, for example `ValueGeneratedNever` and default values. The scaffolder uses the Fluent API for the rest.

> [!question]
> How does `migrations add` know what changed?

> [!answer]-
> It compares the current model to the model snapshot file (`<Context>ModelSnapshot.cs`) written by the previous migration.

> [!question]
> How does `database update` know which migrations to apply?

> [!answer]-
> It reads the `__EFMigrationsHistory` table in the database and applies only migrations not recorded there.

> [!question]
> Why not use `EnsureCreated` and migrations together?

> [!answer]-
> Microsoft says they "don't work well together". Switching from `EnsureCreated` to migrations is not seamless; the simplest way is to drop the database and recreate it with migrations.

## Sources

- [EF Core tools reference (.NET CLI)](https://learn.microsoft.com/en-us/ef/core/cli/dotnet) (install, Design package, target vs startup project, every command and option used here, `0` target, revert warning)
- [Reverse engineering](https://learn.microsoft.com/en-us/ef/core/managing-schemas/scaffolding/) (arguments, `Name=`, `--data-annotations`, pluralizer, `--use-database-names`, partial classes, `OnModelCreatingPartial`, NRT support, scaffold once vs repeated, primary key requirement)
- [Migrations overview](https://learn.microsoft.com/en-us/ef/core/managing-schemas/migrations/) (`migrations add`, `database update`, snapshot, history table, local vs production advice)
- [Create and drop APIs](https://learn.microsoft.com/en-us/ef/core/managing-schemas/ensure-created) (`EnsureCreated` and migrations warning)
- [SQLite provider limitations](https://learn.microsoft.com/en-us/ef/core/providers/sqlite/limitations) (table rebuilds, `NotSupportedException`, no idempotent scripts, migration lock table)
- [Package references: controlling dependency assets](https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files#controlling-dependency-assets) (`PrivateAssets`)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 10: database first vs code first p. 515; `dotnet-ef` tool pp. 535–536; scaffolding pp. 536–541; why scaffolding keeps Fluent API p. 542; T4 templates p. 542; `HasData` with `dotnet ef database update` p. 530. Online extra [ch10-code-first.md](https://github.com/markjprice/cs14net10/blob/main/docs/ch10-code-first.md) (migrations vs `EnsureCreated`).
- All commands run with dotnet-ef 10.0.15 (local tool), Microsoft.EntityFrameworkCore.Sqlite and .Design 10.0.15, .NET SDK 10.0.115, Linux, against a small SQLite database built from the book's `CREATE TABLE` statements. Outputs copied from the runs.
