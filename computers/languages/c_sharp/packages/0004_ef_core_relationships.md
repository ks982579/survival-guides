# EF Core: Relationships

Foreign keys, navigation properties, and how EF Core finds relationships by convention.

Examples refer to `Category` and `Product` from [Setup and models](0002_ef_core_setup_and_models.md#the-model-used-on-these-pages).

## Navigation properties

A relationship is a foreign key. Navigation properties sit on top of it.

| Name | Example | Side |
|---|---|---|
| Reference navigation | `Product.Category` | The "one" side, on the dependent |
| Collection navigation | `Category.Products` | The "many" side, on the principal |
| Foreign key property | `Product.CategoryId` | On the dependent |
| Principal / dependent | `Category` / `Product` | The dependent holds the foreign key |

Pairing decides the type:

| Navigations | Relationship |
|---|---|
| Collection + reference | One-to-many |
| Reference + reference | One-to-one |
| Collection + collection | Many-to-many (EF creates a join table, `<Left><Right>`, e.g. `PostTag`) |

Foreign key conventions. The property type must match the principal key type (or its nullable version):

- `<navigation name><principal key name>`
- `<navigation name>Id`
- `<principal type name><principal key name>`
- `<principal type name>Id`

| FK type | Relationship | Cascade delete by convention |
|---|---|---|
| `int CategoryId` | Required | Yes (`ON DELETE CASCADE` in the [setup page's SQL](0002_ef_core_setup_and_models.md#the-model-used-on-these-pages)) |
| `int? CategoryId` | Optional | No |
| No FK property | EF adds a nullable shadow property, e.g. `SupplierId` | No (optional) |

Collection navigations:

- Any type that implements `ICollection<T>` and has a working `Add`. `List<T>` or `HashSet<T>`. Not arrays: `Add` throws.
- `List<T>`: efficient for small numbers, stable order. `HashSet<T>`: faster lookups for large numbers, no stable order.
- A `HashSet<T>` navigation must use reference equality: `new HashSet<Product>(ReferenceEqualityComparer.Instance)`.
- Initialize it inline: `= new List<Product>();`. Then it is never `null`.
- Do not write `=> new List<Product>()`. That makes a new empty list on every access.
- Do not initialize a reference navigation to a new object. That claims a related row exists when it may not. `= null!` silences the warning.

`virtual` on navigations is only needed for lazy-loading or change-tracking proxies. See [lazy loading](0006_ef_core_loading_related_data.md#lazy-loading).

## Questions

> [!question]
> What represents the "many" side of a one-to-many relationship, and how should it be initialized?

> [!answer]-
> A collection navigation, typically `ICollection<T>`. Initialize it inline with `= new List<T>();`, not `=> new List<T>()`, which makes a new empty list on every access.

> [!question]
> `Product` has `int CategoryId` and `Category Category`. Is the relationship required, and what happens to products when a category is deleted?

> [!answer]-
> Required, because the foreign key is non-nullable. Required relationships cascade delete by convention, so the products are deleted.

> [!question]
> Do navigation properties need to be `virtual`?

> [!answer]-
> Only for lazy-loading or change-tracking proxies.

## Sources

- [Relationship navigations](https://learn.microsoft.com/en-us/ef/core/modeling/relationships/navigations) and [Conventions for relationship discovery](https://learn.microsoft.com/en-us/ef/core/modeling/relationships/conventions) (navigation kinds, collection types, `ReferenceEqualityComparer`, FK naming, cascade delete, shadow FK, `virtual`)
- [Working with nullable reference types](https://learn.microsoft.com/en-us/ef/core/miscellaneous/nullable-reference-types) (`= null!` for navigations)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 10: entity classes and navigation properties pp. 531–534.
- Run with Microsoft.EntityFrameworkCore.Sqlite 10.0.15 on .NET SDK 10.0.115, Linux. `ON DELETE CASCADE` from the setup page's `GenerateCreateScript` output.
