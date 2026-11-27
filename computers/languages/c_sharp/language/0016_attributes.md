# C# Attributes

Applying attributes, attribute targets, declaring a custom attribute with `AttributeUsage`, `[Obsolete]`, and reading attributes at run time.

An **attribute** adds metadata to an assembly, type, member, parameter or return value. The compiler, tools, or your own code (through reflection) read it later. App models use them a lot: `[Required]` in [validation](../asp_net_core/0004_minimal_api_responses_and_validation.md), mapping attributes in [EF Core](../packages/0003_ef_core_model_building.md), `[GeneratedRegex]` in [regex](../standard_library/0005_regex.md).

## Applying

```csharp
[Serializable]                                   // on a type
public class Person
{
    [Obsolete("Use Run instead.")]               // on a member
    public void Walk() { }
}
```

| Rule | Example |
|---|---|
| The class name ends in `Attribute`. The suffix is optional when applying | `[Obsolete]` = `[ObsoleteAttribute]` |
| Positional arguments (constructor parameters) come first, in order | `[Coder("Mark", "22 June 2024")]` |
| Named arguments (public properties or fields) come after, in any order | `[Coder("Mark", "22 June 2024", Note = "review")]` |
| Several attributes: separate brackets or one bracket with commas | `[A][B]` = `[A, B]` |

Arguments must be compile-time constants, `typeof(...)`, or arrays of those:

| Wrong | Error |
|---|---|
| Constructor parameter of type `DateTime` | `error CS0181: Attribute constructor parameter 'when' has type 'DateTime', which is not a valid attribute parameter type` |
| `[Note(DateTime.Now.ToString())]` | `error CS0182: An attribute argument must be a constant expression, typeof expression or array creation expression of an attribute parameter type` |

So the book's `CoderAttribute` takes the date as a `string` and parses it.

## Attribute targets

By default an attribute applies to the declaration after it. A **target** (`[target: ...]`) picks another element.

| Target | Applies to |
|---|---|
| `assembly` | The whole assembly |
| `module` | The module |
| `type` | Class, struct, interface, enum, delegate |
| `method` | Method, constructor, property accessor |
| `property`, `field`, `event` | That member |
| `param` | A parameter |
| `return` | The return value |

```csharp
[assembly: Note("assembly")]                      // after usings, before everything else

public class Book
{
    [Note("property")]
    [field: Note("field")]                        // the compiler-generated backing field
    public string Title { get; set; } = "";

    [return: Note("return")]
    public string Shout([Note("param")] string s) => s.ToUpper();
}
```

Each `Note` was read back by reflection from its own element: the assembly, the property, the `<Title>k__BackingField` field, the method's `ReturnParameter`, and the parameter. `Shout` itself has none.

An `assembly:` attribute after a statement fails:

```text
error CS1730: Assembly and module attributes must precede all other elements defined in a file except using clauses and extern alias declarations
```

## Declaring a custom attribute

Inherit from `System.Attribute`. Control where it may go with `[AttributeUsage]`.

```csharp
using System.Globalization;

[AttributeUsage(AttributeTargets.Class | AttributeTargets.Method, AllowMultiple = true)]
public class CoderAttribute(string coder, string lastModified) : Attribute
{
    public string Coder { get; } = coder;
    public DateTime LastModified { get; } = DateTime.Parse(lastModified, CultureInfo.InvariantCulture);
    public string? Note { get; set; }   // settable: usable as a named argument
}
```

`DateTime.Parse` without a culture uses the current culture. `InvariantCulture` makes `"22 June 2024"` parse the same everywhere.

| `AttributeUsage` setting | Default | Breaking it |
|---|---|---|
| `ValidOn` (first argument) | `AttributeTargets.All` | `error CS0592: Attribute 'OnlyMethod' is not valid on this declaration type. It is only valid on 'method' declarations.` |
| `AllowMultiple` | `false` | `error CS0579: Duplicate 'Once' attribute` |
| `Inherited` | `true`: derived classes inherit it | (no error) |

### Generic attributes (C# 11+)

```csharp
public class TagAttribute<T> : Attribute { }

[Tag<int>]
public class Animal { }
```

On C# 10: `error CS8936: Feature 'generic attributes' is not available in C# 10.0. Please use language version 11.0 or greater.`

## `[Obsolete]`

Marks a type or member for removal. Callers get a diagnostic with your message.

```csharp
[Obsolete($"use {nameof(SpeakBetter)} instead.")]   // constant interpolated string + nameof
public void Speak() { }

[Obsolete("removed", error: true)]
public void Gone() { }
```

| Call | Result |
|---|---|
| `Speak()` | `warning CS0618: 'Animal.Speak()' is obsolete: 'use SpeakBetter instead.'` |
| `Gone()` | `error CS0619: 'Animal.Gone()' is obsolete: 'removed'` |

## Reading attributes

Extension methods in `System.Reflection` (`CustomAttributeExtensions`). They work on `Assembly`, `MemberInfo` (`Type`, `MethodInfo`, ...), and `ParameterInfo`. How to get those objects: [Reflection](../standard_library/0014_reflection.md).

```csharp
MethodInfo speak = typeof(Animal).GetMethod(nameof(Animal.Speak))!;

foreach (CoderAttribute c in speak.GetCustomAttributes<CoderAttribute>()
                                  .OrderByDescending(c => c.LastModified))
    Console.WriteLine($"{c.Coder} {c.LastModified:yyyy-MM-dd} {c.Note}");
// Johnni Rasmussen 2024-07-13 review
// Mark Price 2024-06-22

Console.WriteLine(speak.GetCustomAttribute<ObsoleteAttribute>()?.Message); // use SpeakBetter instead.
Console.WriteLine(speak.IsDefined(typeof(ObsoleteAttribute)));            // True
```

| Method | Returns |
|---|---|
| `GetCustomAttribute<T>()` | One `T`, or `null`. More than one: `AmbiguousMatchException: Multiple custom attributes of the same type 'CoderAttribute' found.` |
| `GetCustomAttributes<T>()` | All `T`s (`IEnumerable<T>`) |
| `GetCustomAttributes()` | All attributes |
| `IsDefined(typeof(T))` | `bool`. Does not create the attribute objects |

- Each call creates **new** attribute objects. Two calls returned instances where `ReferenceEquals` was `False`. Cache them if you read often.
- On a `MemberInfo`, these methods include inherited attributes by default. `class Dog : Animal` with `[Coder]` on `Animal`: `GetCustomAttributes<CoderAttribute>()` found 1; with `inherit: false`, 0.

## Questions

> [!question]
> Can an attribute constructor take a `DateTime`?

> [!answer]-
> No. `CS0181`: not a valid attribute parameter type. Arguments must be constants, `typeof`, or arrays of those. Pass a `string` and parse it.

> [!question]
> How do you put an attribute on the backing field of an auto-property?

> [!answer]-
> With the `field:` target: `[field: Note("x")] public string Title { get; set; }`.

> [!question]
> Where must `[assembly: ...]` attributes go in a file?

> [!answer]-
> After `using` directives and `extern alias`, before everything else. Otherwise `CS1730`.

> [!question]
> What are the `AttributeUsage` defaults?

> [!answer]-
> `AttributeTargets.All`, `AllowMultiple = false`, `Inherited = true`.

> [!question]
> `[Obsolete("x")]` vs `[Obsolete("x", true)]`?

> [!answer]-
> The first gives warning `CS0618` at each use. The second gives error `CS0619`.

> [!question]
> A method has two `[Coder]` attributes. What does `GetCustomAttribute<CoderAttribute>()` do?

> [!answer]-
> Throws `AmbiguousMatchException`. Use `GetCustomAttributes<CoderAttribute>()`.

> [!question]
> Does `GetCustomAttribute<T>()` return the same object each time?

> [!answer]-
> No. Each call creates new attribute instances. Cache them if needed.

## Sources

- [Attributes and reflection](https://learn.microsoft.com/en-us/dotnet/csharp/advanced-topics/reflection-and-attributes/) (suffix rule, positional and named parameters, target table)
- [Attributes interpreted by the compiler: Miscellaneous](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/attributes/general) (`AttributeUsage` defaults, `field:` target, `Obsolete` with `true`, `nameof` in the message)
- [Generics and attributes](https://learn.microsoft.com/en-us/dotnet/csharp/advanced-topics/reflection-and-attributes/generics-and-attributes)
- [`DateTime.Parse`](https://learn.microsoft.com/en-us/dotnet/api/system.datetime.parse) (current culture by default)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 7: attribute levels p. 280; `CoderAttribute`, `AttributeUsage`, `Animal` pp. 285–286; reading `Coder` attributes pp. 286–287; `[Obsolete]` pp. 288–289.
- All snippets run on .NET SDK 10.0.115 as file-based apps (`dotnet run file.cs`). CS0181, CS0182, CS0579, CS0592, CS0618, CS0619, CS1730, CS8936 and the `AmbiguousMatchException` are real output.
