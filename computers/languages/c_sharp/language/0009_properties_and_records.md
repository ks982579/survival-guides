# C# Properties and Records

Properties, the `field` keyword, indexers, `init`, records, primary constructors, and matching on object types.

## Properties

A property looks like a field to the caller but runs `get`/`set` code. A field exposes a memory address; a property does not, so it can validate or refuse.

```csharp
public string Origin { get { return $"{Name} was born on {HomePlanet}."; } } // read-only, full syntax
public string Greeting => $"{Name} says 'Hello!'";                           // read-only, expression body
public string? FavoriteIceCream { get; set; }                                // auto-property: compiler makes the field
```

The second is an **expression-bodied member**. The third is an **automatically implemented property** (auto-property).

Backing field when `set` needs logic:

```csharp
private string? _favoriteColor;
public string? FavoriteColor
{
    get => _favoriteColor;
    set
    {
        switch (value?.ToLower())
        {
            case "red": case "green": case "blue":
                _favoriteColor = value;
                break;
            default:
                throw new ArgumentException($"{value} is not a primary color.");
        }
    }
}
```

```csharp
sam.FavoriteColor = "Red";
Console.WriteLine(sam.FavoriteColor); // Red
try { sam.FavoriteColor = "Black"; }
catch (ArgumentException ex) { Console.WriteLine(ex.Message); } // Black is not a primary color.
```

Field vs expression-bodied property look alike:

```csharp
public List<string> Kids = new();       // field: one list, created once
public List<string> KidsArrow => new(); // property: new empty list on every get

p.Kids.Add("Ann");
p.KidsArrow.Add("Ann");                                   // added to a throwaway list
Console.WriteLine($"{p.Kids.Count} {p.KidsArrow.Count}"); // 1 0
```

## `field` keyword (C# 14+)

Inside an accessor, `field` is the compiler-made backing field. No need to declare `_favoriteColor`. Learn calls this a **field-backed property**.

```csharp
public string? Color
{
    get => field;
    set => field = value?.ToLower() is "red" or "green" or "blue"
        ? value
        : throw new ArgumentException($"{value} is not a primary color.");
}
```

Breaking change: a local variable named `field` inside an accessor is now an error. Rename it or write `@field`.

```csharp
get { string field = "x"; return field; }
// error CS9273: In language version 14.0, 'field' is a keyword within a property accessor. Rename the variable or use the identifier '@field' instead.
```

## Indexers

A property called with `[]`. Declared as `this[...]`. Can be overloaded by parameter type.

```csharp
public Person this[int index]
{
    get => Children[index];
    set => Children[index] = value;
}
public Person? this[string name] => Children.Find(p => p.Name == name); // read-only

Console.WriteLine(sam[0].Name);        // Charlie
Console.WriteLine(sam["Ella"]?.Name);  // Ella
Console.WriteLine(sam["Zed"] is null); // True
```

Only add one when `[]` has an obvious meaning for the type (like `string` → `char`, `List<T>` → item).

## `init` accessor

Settable in an object initializer or constructor, then read-only. The property is an **init-only property**.

```csharp
public class ImmutablePerson { public string? FirstName { get; init; } }

ImmutablePerson jeff = new() { FirstName = "Jeff" };
jeff.FirstName = "Geoff";
// error CS8852: Init-only property or indexer 'ImmutablePerson.FirstName' can only be assigned in an object initializer, or on 'this' or 'base' in an instance constructor or an 'init' accessor.
```

`init` does not force the caller to set it. Use `required` for that (see [Classes and Fields](0007_classes_and_fields.md)).

## Records

`record` instead of `class`. Two records with the same values are equal. Two class instances are equal only if they are the same object.

```csharp
AnimalClass ac1 = new() { Name = "Rex" };
AnimalClass ac2 = new() { Name = "Rex" };
AnimalRecord ar1 = new() { Name = "Rex" };
AnimalRecord ar2 = new() { Name = "Rex" };
Console.WriteLine($"{ac1 == ac2} {ar1 == ar2}"); // False True
AnimalClass ac3 = ac1;
Console.WriteLine(ac1 == ac3);                   // True   same object

public class AnimalClass { public string? Name { get; set; } }
public record AnimalRecord { public string? Name { get; set; } }
```

A **`with` expression** copies a record and changes some properties (non-destructive mutation):

```csharp
ImmutableVehicle car = new() { Brand = "Mazda", Color = "Red", Wheels = 4 };
ImmutableVehicle repainted = car with { Color = "Grey" };
Console.WriteLine($"{car.Color} {repainted.Color}"); // Red Grey
Console.WriteLine(repainted); // ImmutableVehicle { Wheels = 4, Color = Grey, Brand = Mazda }

public record ImmutableVehicle
{
    public int Wheels { get; init; }
    public string? Color { get; init; }
    public string? Brand { get; init; }
}
```

### Positional records

One line (**positional syntax**) generates `init` properties, a primary constructor, and `Deconstruct`. The parameters are **positional parameters**.

```csharp
public record ImmutableAnimal(string Name, string Species);

ImmutableAnimal oscar = new("Oscar", "Labrador");
var (who, what) = oscar;
Console.WriteLine($"{who} is a {what}."); // Oscar is a Labrador.
Console.WriteLine(oscar);                 // ImmutableAnimal { Name = Oscar, Species = Labrador }
oscar.Name = "Max";
// error CS8852: Init-only property or indexer 'ImmutableAnimal.Name' can only be assigned in an object initializer, or on 'this' or 'base' in an instance constructor or an 'init' accessor.
```

`var (who, what) = oscar;` is a deconstruction declaration: it declares `who` and `what` and calls the generated `Deconstruct`.

## Primary constructors for classes (C# 12+)

Same syntax as a positional record, different result: parameters do **not** become public properties.

```csharp
public class Headset(string manufacturer, string productName);

Headset vp = new("Apple", "Vision Pro");
Console.WriteLine(vp.ProductName);
// error CS1061: 'Headset' does not contain a definition for 'ProductName' and no accessible extension method 'ProductName' accepting a first argument of type 'Headset' could be found (are you missing a using directive or an assembly reference?)
```

Declare the properties yourself. Other constructors must chain to the primary one with `: this(...)`. Otherwise: `error CS8862: A constructor declared in a type with parameter list must have 'this' constructor initializer.`

```csharp
public class Headset(string manufacturer, string productName)
{
    public string Manufacturer { get; set; } = manufacturer;
    public string ProductName { get; set; } = productName;

    public Headset() : this("Microsoft", "HoloLens") { }
}

Headset holo = new();
Console.WriteLine($"{holo.ProductName} is made by {holo.Manufacturer}."); // HoloLens is made by Microsoft.
```

| | `record R(string Name)` | `class C(string name)` |
|---|---|---|
| Public property generated | yes (`init`) | no |
| `Deconstruct` generated | yes | no |
| Value equality | yes | no |

## Matching on object types

Switch on the runtime type, then on properties. Pattern list in [Control Flow](0002_control_flow.md).

```csharp
foreach (Passenger p in passengers)
{
    decimal cost = p switch
    {
        FirstClass { AirMiles: > 35_000 } => 1_500M,
        FirstClass { AirMiles: > 15_000 } => 1_750M,
        FirstClass                        => 2_000M, // type only: no variable needed
        Coach c when c.CarryOnKG < 10.0   => 500M,   // name a variable to use it in `when`
        Coach                             => 650M,
        _                                 => 800M,
    };
    Console.WriteLine($"{p.Name} {cost}");
}
// Lucy 1750    (FirstClass, 16_562 miles)
// Suman 2000   (FirstClass, 1_419 miles)
// Dave 650     (Coach, 25.7 kg)
// Amit 500     (Coach, 0 kg)
```

`p switch { ... }` is a **`switch` expression**. Pattern names: `FirstClass { AirMiles: > 35_000 }` is a **property pattern** with a type check and a nested **relational pattern**. `FirstClass` alone is a **type pattern**. `Coach c` is a **declaration pattern**: it declares `c`. `when ...` is a **case guard**. `_` is the **discard pattern**.

## Questions

> [!question]
> `public List<Person> Children = new();` vs `public List<Person> Children => new();`. What is the difference?

> [!answer]-
> The first is a field: one list, created once. The second is a property that returns a new empty list on every get, so items added to it are lost.

> [!question]
> What does `field` refer to inside a property accessor in C# 14?

> [!answer]-
> The backing field the compiler creates for that property.

> [!question]
> What does `init` allow that `set` does not, and the other way round?

> [!answer]-
> `init` allows setting only in an object initializer or constructor. After that the property is read-only. `set` allows setting any time.

> [!question]
> Two `record` instances and two `class` instances, each pair with the same property values. Which pair is `==`?

> [!answer]-
> The records. Class instances are equal only if they are the same object.

> [!question]
> `class Headset(string productName);` Can callers read `vp.productName` or `vp.ProductName`?

> [!answer]-
> Neither. Primary constructor parameters in a class do not become public properties (CS1061). A positional record would generate them.

> [!question]
> Another constructor in a class with a primary constructor. What must it do?

> [!answer]-
> Chain to the primary constructor with `: this(...)`.

## Sources

- [Properties](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/properties) (automatically implemented property, field-backed property, expression-bodied member)
- [Records](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/record) (positional syntax and parameters, generated primary constructor and `Deconstruct`, init-only property, `with` expression)
- [Tuple types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/value-tuples) (deconstruction declaration)
- [Instance constructors: primary constructors](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/instance-constructors) (other constructors must call `this(...)`)
- [switch expression](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/switch-expression) (case guard)
- [Patterns](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/patterns) (property, relational, type, declaration, discard patterns)
- Price (2025), *C# 14 and .NET 10*, ch. 5: properties vs fields p. 266; read-only and settable properties pp. 266–269; `field` keyword pp. 269–270, 273; indexers pp. 273–275; pattern matching with objects pp. 275–279; `init` pp. 279–280; records and `with` pp. 280–281; equality pp. 281–284; positional records pp. 284–285; primary constructors pp. 285–287; exercise 5.3 q. 9 p. 289.
- Version tags confirmed by compiling with the previous `LangVersion`: `field` (CS0103 on C# 13), primary constructors (CS9058 on C# 11).
- All snippets and errors run on .NET SDK 10.0.115. Record `ToString()` output is from the run, not the book.
