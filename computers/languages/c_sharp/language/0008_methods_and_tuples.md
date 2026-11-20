# C# Methods and Tuples

Overloading, optional and named arguments, `in`/`ref`/`out`, `params`, tuples, deconstruction, local functions, and `partial`.

## Overloading

Same name, different parameter types. Return type alone is not enough.

```csharp
public string SayHello() => $"{Name} says 'Hello!'";
public string SayHello(string name) => $"{Name} says 'Hello, {name}!'";

int Get() => 1;
string Get() => "";
// error CS0111: Type 'P' already defines a member called 'Get' with the same parameter types
```

## Optional and named arguments

See [functions](0005_functions.md#parameters-and-arguments).

## `in`, `ref`, `out`

| Modifier | Name | Passes | Method can change it? | Caller sees change? |
|---|---|---|---|---|
| none | pass by value | a copy of the value | yes (the copy) | no |
| `in` | `in` parameter modifier | a read-only reference | no | n/a |
| `ref` | `ref` parameter modifier | a reference | yes | yes |
| `out` | `out` parameter modifier | a reference | must assign before returning | yes |

```csharp
int a = 10, b = 20, c = 30;
p.Pass(a, b, ref c, out int d);                // out var declared inline
Console.WriteLine($"a={a} b={b} c={c} d={d}"); // a=10 b=20 c=31 d=101

public void Pass(int w, in int x, ref int y, out int z)
{
    z = 100;
    w++;
    y++;
    z++;
}
```

`out int d` is an **`out` variable declaration**: it declares a new `int d` in the call itself.

```csharp
void InX(in int x) { x++; }
// error CS8331: Cannot assign to variable 'x' or use it as the right hand side of a ref assignment because it is a readonly variable
void OutZ(out int z) { }
// error CS0177: The out parameter 'z' must be assigned to before control leaves the current method
```

## `params`

The **`params` modifier**: variable number of arguments. One per method, and it must be last (`error CS0231: A params parameter must be the last parameter in a parameter list`).

```csharp
Console.WriteLine(p.Sum(3, 6, 1, 2));   // 12
Console.WriteLine(p.Sum([3, 6, 1, 2])); // 12   collection expression
Console.WriteLine(p.Sum());             // 0    empty array passed

public int Sum(params int[] numbers)
{
    int total = 0;
    foreach (int n in numbers) total += n;
    return total;
}
```

`params` on a collection type, not only arrays, is C# 13+: `static int Sum(params List<int> xs)`.

## Tuples

Group several values without a new type. The `( )` syntax uses `System.ValueTuple`.

```csharp
(string, int) fruit = GetFruit();
Console.WriteLine($"{fruit.Item1} {fruit.Item2}"); // Apples 5   default names Item1, Item2

var named = GetNamedFruit();
Console.WriteLine($"{named.Name} {named.Number}"); // Apples 5

var inferred = (bob.Name, bob.Age);                  // names inferred from the source
Console.WriteLine($"{inferred.Name} {inferred.Age}"); // Bob 42

static (string, int) GetFruit() => ("Apples", 5);
static (string Name, int Number) GetNamedFruit() => (Name: "Apples", Number: 5);
```

Inferring element names from the source is called **tuple projection initializers**.

Alias a tuple type with a **using alias directive** (C# 12+). Goes at the top of the file with the other `using` directives:

```csharp
using Fruit = (string Name, int Number);

Fruit aliased = GetNamedFruit();
Console.WriteLine(aliased.Name); // Apples
```

## Deconstruction

```csharp
(string fruitName, int count) = GetFruit();  // split a tuple into variables
Console.WriteLine($"{fruitName} {count}");   // Apples 5
```

This is a **deconstruction declaration**: it declares two new variables, `fruitName` and `count`. `var (a, b) = ...` does the same with inferred types.

Any type can be deconstructed if it has a `Deconstruct` method with `out` parameters. It is called implicitly.

```csharp
var (n, age) = bob;
Console.WriteLine($"{n} {age}");            // Bob 42
var (n2, age2, planet) = bob;
Console.WriteLine($"{n2} {age2} {planet}"); // Bob 42 Earth

class Person
{
    public string? Name;
    public int Age = 42;
    public void Deconstruct(out string? name, out int age) { name = Name; age = Age; }
    public void Deconstruct(out string? name, out int age, out string planet)
    { name = Name; age = Age; planet = "Earth"; }
}
```

Overloads of `Deconstruct` must differ in **number** of parameters. Two with the same count but different types: `error CS0121: The call is ambiguous between the following methods or properties: 'P.Deconstruct(out string, out int)' and 'P.Deconstruct(out int, out string)'`.

## Local functions

A method inside a method. Only callable from the containing method. Can be declared anywhere in it, even after the `return`.

```csharp
Console.WriteLine(Person.Factorial(5)); // 120

public static int Factorial(int number)
{
    if (number < 0) throw new ArgumentException($"{nameof(number)} cannot be less than zero.");
    return LocalFactorial(number);

    int LocalFactorial(int n) => n == 0 ? 1 : n * LocalFactorial(n - 1);
}
```

## `partial`

Splits a type across files. Every part needs `partial`. Used for generated code plus hand-written code.

### Partial methods

One part declares the signature, another part implements it.

```csharp
new MyClass().DoWork();
// Working
// Something happened.
new NoImpl().DoWork();
// NoImpl working        call removed: no implementation

public partial class MyClass
{
    partial void OnSomethingHappened();
    public void DoWork() { Console.WriteLine("Working"); OnSomethingHappened(); }
}
public partial class MyClass
{
    partial void OnSomethingHappened() => Console.WriteLine("Something happened.");
}
public partial class NoImpl
{
    partial void OnSomethingHappened();
    public void DoWork() { Console.WriteLine("NoImpl working"); OnSomethingHappened(); }
}
```

Implementation is optional only if the method has no access modifier, returns `void`, and has no `out` parameters. Otherwise it must be implemented:

```csharp
public partial int Twice(int x);
// error CS8795: Partial method 'C.Twice(int)' must have an implementation part because it has accessibility modifiers.
partial int NoMod();
// error CS8796: Partial method 'C.NoMod()' must have accessibility modifiers because it has a non-void return type.
```

### Partial members

| Member | Since |
|---|---|
| Types | C# 2 |
| Methods | C# 3 |
| Properties, indexers | C# 13 |
| Events, instance constructors | C# 14 |

Not allowed on static constructors, finalizers, or overloaded operators.

The implementing part of a partial property cannot be an auto-property (**automatically implemented property**, `{ get; set; }`). It needs a body, e.g. using `field`:

```csharp
public partial class C { public partial string Name { get; set; } }
public partial class C { public partial string Name { get => field ?? "none"; set => field = value; } }
```

## Questions

> [!question]
> Can two overloads differ only by return type?

> [!answer]-
> No. Overloads must differ in parameter types. Otherwise: CS0111.

> [!question]
> `ref` vs `out`: what must the method do with each?

> [!answer]-
> `ref`: nothing required; the caller's variable is already set. `out`: the method must assign it before returning (CS0177).

> [!question]
> A `params int[]` method is called with no arguments. What does it get?

> [!answer]-
> An empty array.

> [!question]
> `var t = (bob.Name, bob.Age);` What are the field names?

> [!answer]-
> `Name` and `Age`. Names are inferred from the source.

> [!question]
> Can a class have two `Deconstruct` methods with two `out` parameters each, of different types?

> [!answer]-
> It compiles, but deconstructing is ambiguous (CS0121). Overloads must differ in parameter count.

> [!question]
> A `partial void` method is declared but never implemented. What happens to calls to it?

> [!answer]-
> The compiler removes them. No error.

## Sources

- [Method parameters and modifiers](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/method-parameters) (pass by value; `in`, `ref`, `out` parameter modifiers; `out` variable declarations; `params` modifier)
- [Tuple types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/builtin-types/value-tuples) (tuple projection initializers; deconstruction declaration)
- [Deconstructing tuples and other types](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/patterns/deconstruct) (`Deconstruct` overloads must differ in arity)
- [`using` alias directive](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/using-directive) (aliases for tuple types)
- [Properties](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/properties) (automatically implemented property; partial property implementation)
- [Partial members](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/partial-member) (when an implementation is optional; members not allowed; partial property implementation not auto)
- Price (2025), *C# 14 and .NET 10*, ch. 5: methods pp. 249–250; overloading p. 251; optional and named parameters pp. 251–254; `in`/`ref`/`out` pp. 254–256; `params` pp. 256–257; tuples pp. 257–259; tuple aliases p. 260; deconstruction pp. 260–262; local functions pp. 262–263; partial types and methods pp. 263–265; partial members table pp. 272–273.
- Version tags confirmed by compiling with the previous `LangVersion`: params collections (CS9202 on C# 12), tuple alias (CS9058 on C# 11), partial properties (CS8703 on C# 12), partial constructors (CS9260 on C# 13).
- All snippets and errors run on .NET SDK 10.0.115.
