# C# Inheritance and Interfaces

Deriving classes, `virtual`/`override`/`new`/`abstract`/`sealed`, casting in a hierarchy, and interfaces.

## Inheritance

`class Employee : Person` gets all the members of `Person`. A class with no base derives from `System.Object`.

| Keyword | On | Meaning |
|---|---|---|
| `virtual` | base method/property | Subclasses may override it |
| `override` | derived method/property | Replaces a `virtual`, `abstract`, or `override` member |
| `new` | derived method/property | Hides the base member (the `new` modifier, not the `new` operator). Not polymorphic |
| `abstract` | class | Cannot be instantiated |
| `abstract` | method/property | No body. Non-abstract subclasses must override it |
| `sealed` | class | Cannot be derived from (e.g. `string`) |
| `sealed override` | method | Stops further overriding |
| `base` | inside a class | The base class: `base.ToString()`, `: base(message)` |

## `override` vs `new`

The difference shows when the variable type is the base class.

```csharp
Employee alice = new() { Name = "Alice", Code = "AA1" };
Person asPerson = alice;
alice.Describe();                       // Employee Alice
asPerson.Describe();                    // Person Alice       new: variable type decides
Console.WriteLine(alice.ToString());    // Alice's code is AA1
Console.WriteLine(asPerson.ToString()); // Alice's code is AA1 override: object type decides
Console.WriteLine(new Person { Name = "Bob" }); // Bob is a Person

class Person
{
    public string? Name { get; set; }
    public void Describe() => Console.WriteLine($"Person {Name}");
    public override string ToString() => $"{Name} is a {base.ToString()}";
}

class Employee : Person
{
    public string? Code { get; set; }
    public new void Describe() => Console.WriteLine($"Employee {Name}");
    public override string ToString() => $"{Name}'s code is {Code}";
}
```

- Override is polymorphic. Hide (`new`) is not. Prefer `virtual` + `override`.
- Same signature without `new` still hides, with `warning CS0108: 'Employee.Describe()' hides inherited member 'Person.Describe()'. Use the new keyword if hiding was intended.`
- `object.ToString()` returns the type name. `base.ToString()` above calls it.

## Abstract classes

```csharp
Shape[] shapes = [new Square { Side = 3 }, new Circle { Radius = 1 }];
foreach (Shape s in shapes) Console.WriteLine($"{s.Name}: {s.Area():F2}");
// Square: 9.00
// Circle: 3.14

abstract class Shape
{
    public abstract double Area();                // no body: subclass must override
    public virtual string Name => GetType().Name; // has body: subclass may override
}
class Square : Shape
{
    public double Side { get; init; }
    public override double Area() => Side * Side;
}
class Circle : Shape
{
    public double Radius { get; init; }
    public override double Area() => Math.PI * Radius * Radius;
}
```

## Compiler errors

| Code | Cause |
|---|---|
| `error CS0144: Cannot create an instance of the abstract type or interface 'Shape'` | `new` on an abstract class or interface |
| `error CS0534: 'Square' does not implement inherited abstract member 'Abs.Area()'` | Missing override of an abstract member |
| `error CS0506: ... cannot override inherited member 'Shape.Area()' because it is not marked virtual, abstract, or override` | `override` on a plain method |
| `error CS0509: 'Child': cannot derive from sealed type 'Final'` | Deriving from a sealed class |
| `error CS0239: 'Leaf.Sing()': cannot override inherited member 'Mid.Sing()' because it is sealed` | Overriding a `sealed override` |
| `error CS0238: 'Seal2.M()' cannot be sealed because it is not an override` | `sealed` only goes on an override |

## Constructors are not inherited

A derived class declares its own constructors and chains to the base with `: base(...)`. Custom exceptions get the same three constructors as `Exception`:

```csharp
class PersonException : Exception
{
    public PersonException() : base() { }
    public PersonException(string message) : base(message) { }
    public PersonException(string message, Exception inner) : base(message, inner) { }
}
```

Without them, `new PersonException("x")` fails: `error CS1729: 'PersonException' does not contain a constructor that takes 1 arguments`.

## Casting in a hierarchy

| Direction | Syntax | Name | Risk |
|---|---|---|---|
| Up (derived to base) | `Person p = employee;` | Implicit reference conversion | Implicit. Always safe |
| Down (base to derived) | `Employee e = (Employee)p;` | Cast expression (explicit conversion) | Explicit. `InvalidCastException` if `p` is not an `Employee` |

```csharp
Person p = new Student();
Employee bad = (Employee)p; // System.InvalidCastException: Unable to cast object of type 'Student' to type 'Employee'.
```

Without the cast: `error CS0266: Cannot implicitly convert type 'Person' to 'Employee'. An explicit conversion exists (are you missing a cast?)`. Check first with `is` or `as` (see [operators](0001_operators.md) and [control flow](0002_control_flow.md)).

## Interfaces

An interface is a contract: a type that implements it promises those members.

| Interface | Member | Used for |
|---|---|---|
| `IComparable<T>` | `int CompareTo(T? other)` | Sorting instances of this type |
| `IComparer<T>` | `int Compare(x, y)` | A separate type that sorts another type |
| `IDisposable` | `void Dispose()` | Releasing unmanaged resources (see [value types and nullability](0013_value_types_and_nullability.md)) |
| `IFormattable` | `string ToString(format, provider)` | Culture-aware formatting |

`CompareTo` returns negative if `this` sorts first, `0` if equal, positive if `this` sorts after. `Array.Sort` on a type with no `IComparable` throws `System.InvalidOperationException: Failed to compare two elements in the array.` (inner: `At least one object must implement IComparable.`).

```csharp
Person[] people = [new() { Name = "Simon" }, new() { Name = null }, new() { Name = "Adam" }];
Array.Sort(people);
Console.WriteLine(string.Join(", ", people.Select(p => p.Name ?? "<null>"))); // Adam, Simon, <null>

class Person : IComparable<Person?>
{
    public string? Name { get; set; }

    public int CompareTo(Person? other)
    {
        if (other is null) return -1; // nulls sort last
        if (Name is null) return other.Name is null ? 0 : 1;
        if (other.Name is null) return -1;
        return Name.CompareTo(other.Name);
    }
}
```

## Explicit implementation

Two interfaces with the same member signature. One implementation can be implicit; the other is an **explicit interface implementation**, reachable only through the interface type.

```csharp
Human human = new();
human.Lose();                // Lost a key
((IGamePlayer)human).Lose(); // Lost a game
IGamePlayer player = human;
player.Lose();               // Lost a game

interface IGamePlayer { void Lose(); }
interface IKeyHolder { void Lose(); }

class Human : IGamePlayer, IKeyHolder
{
    public void Lose() => Console.WriteLine("Lost a key");       // implicit: must be public
    void IGamePlayer.Lose() => Console.WriteLine("Lost a game"); // explicit: no access modifier
}
```

| Mistake | Error |
|---|---|
| Access modifier on an explicit implementation | `error CS0106: The modifier 'public' is not valid for this item` |
| Implicit implementation not `public` | `error CS0737: 'Human' does not implement interface member 'IGamePlayer.Lose()'. 'Human.Lose()' cannot implement an interface member because it is not public.` |
| Calling an explicit member through the class type | `error CS1061: 'Human' does not contain a definition for 'Lose' ...` |

## Default interface implementations

Since C# 8, an interface member can have a body: a **default interface member**. Implementers may skip it. Lets you add members to a published interface without breaking implementers. Needs .NET Core 3.0+ / .NET 5+; not on .NET Framework.

```csharp
DvdPlayer dvd = new();
dvd.Play(); // DVD playing
IPlayable p = dvd;
p.Stop();   // Default Stop

interface IPlayable
{
    void Play();
    void Stop() => Console.WriteLine("Default Stop"); // default implementation
}
class DvdPlayer : IPlayable
{
    public void Play() => Console.WriteLine("DVD playing");
}
```

The default member belongs to the interface, not the class: `dvd.Stop()` gives `error CS1061: 'DvdPlayer' does not contain a definition for 'Stop' ...`.

## Interface vs abstract class

| | Interface | Abstract class |
|---|---|---|
| How many per type | Many | One (`error CS1721: Class 'C' cannot have multiple base classes`) |
| Implementation | Default members (C# 8+) | Any, plus `abstract` members |
| Member access | Members are public by default | Any access modifier |
| Example in .NET | `IComparable<T>` | `System.IO.Stream` |

## Questions

> [!question]
> A `Person` variable holds an `Employee`. `Employee` hides `Describe()` with `new` and overrides `ToString()`. Which versions run?

> [!answer]-
> `Describe()` runs the `Person` version: hiding uses the variable type. `ToString()` runs the `Employee` version: override uses the object type.

> [!question]
> Which keyword stops a class being derived from, and which stops a method being overridden further?

> [!answer]-
> `sealed` on the class. `sealed override` on the method; `sealed` only goes on an override.

> [!question]
> Why does a custom exception declare three constructors that call `base(...)`?

> [!answer]-
> Constructors are not inherited. Without them, callers cannot use `new PersonException("msg")` (CS1729).

> [!question]
> `Human` implements `IGamePlayer.Lose()` explicitly. How do you call it?

> [!answer]-
> Through the interface type: `((IGamePlayer)human).Lose()` or an `IGamePlayer` variable. `human.Lose()` does not reach it.

> [!question]
> `IPlayable` has a default `Stop()`. `DvdPlayer` does not implement it. Does `dvd.Stop()` compile?

> [!answer]-
> No (CS1061). The default member is only reachable through the interface: `((IPlayable)dvd).Stop()`.

> [!question]
> What does `CompareTo` return when `this` sorts first?

> [!answer]-
> A negative number. `0` means equal; positive means `this` sorts after.

## Sources

- Price (2025), *C# 14 and .NET 10*, ch. 6: common interfaces p. 314; `IComparable` pp. 314–319; explicit implementation pp. 319–320; default implementations pp. 320–322; inheritance pp. 333–334; hiding with `new` pp. 334–335; `this`/`base` p. 335; overriding pp. 336–337; abstract classes pp. 337–339; `sealed` pp. 339–340; polymorphism pp. 340–341; casting pp. 341–344; inheriting exceptions pp. 344–345.
- Microsoft Learn names: [`new` modifier](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/new-modifier), [explicit interface implementation](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/interfaces/explicit-interface-implementation), [default interface members](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/interface), [cast expression and implicit reference conversion](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/type-testing-and-cast)
- Interface member signatures checked by reflection. All snippets, errors, and the CS0108 warning from runs on .NET SDK 10.0.115.
