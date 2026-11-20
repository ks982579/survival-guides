# C# Operator Overloading and Extension Members

Static vs instance methods, defining your own operators, and adding members to types you cannot change.

## Static vs instance

| | Called on | Can use `this` | Example |
|---|---|---|---|
| Instance method | An object: `x.CompareTo(y)` | Yes | `lamech.Marry(adah)` |
| Static method | The type: `string.Compare(x, y)` | No | `Person.Marry(lamech, adah)` |

An instance method can call a static one. A static method cannot call an instance one without an object: `error CS0120: An object reference is required for the non-static field, method, or property 'P.Inst()'`.

## Operator overloading

A user-defined operator is a `public static` method named `operator <symbol>`.

```csharp
Person lamech = new("Lamech"), adah = new("Adah"), zillah = new("Zillah");
lamech.Marry(adah);                                 // instance method
if (lamech + zillah) Console.WriteLine("married");  // married
Person baby = lamech * adah;
Console.WriteLine(baby.Name);                       // Baby of Lamech and Adah
Console.WriteLine(lamech.Spouses.Count);            // 2

class Person
{
    public Person(string name) => Name = name;
    public string Name { get; set; }
    public List<Person> Spouses { get; } = [];

    public static void Marry(Person p1, Person p2) { p1.Spouses.Add(p2); p2.Spouses.Add(p1); }
    public void Marry(Person partner) => Marry(this, partner); // instance reuses static

    public static Person Procreate(Person p1, Person p2) => new($"Baby of {p1.Name} and {p2.Name}");

    public static bool operator +(Person p1, Person p2)
    {
        Marry(p1, p2);
        return p1.Spouses.Count > 0 && p2.Spouses.Count > 0;
    }
    public static Person operator *(Person p1, Person p2) => Procreate(p1, p2);
}
```

- Return type can differ from the operand types (`+` returns `bool` above).
- Binary operators cannot return `void`: `error CS0590: User-defined operators cannot return void`.
- Not `public static`: `error CS0558: User-defined operator 'P.operator +(P, P)' must be declared static and public`.
- Also write a named method for each operator and have the operator call it. Operators are easy to miss, and not every .NET language supports them.

## Extension methods

Add methods to a type you cannot change or inherit from (e.g. sealed `string`). Rules: a `static` class, a `static` method, the `this` modifier before the first parameter.

```csharp
Console.WriteLine("pamela@test.com".IsValidEmail());           // True
Console.WriteLine(StringExtensions.IsValidEmail("ian&test")); // False  plain static call still works
Console.WriteLine("  hi  ".Trim());                            // hi  instance method wins

static class StringExtensions
{
    public static bool IsValidEmail(this string input) => input.Contains('@');
    public static string Trim(this string input) => "extension"; // never called as "x".Trim()
}
```

An extension method cannot replace an instance method. With the same name and signature, the instance method is called.

## Extension blocks (C# 14+)

An `extension(...)` block inside a static class declares the receiver once. Inside, you can write **extension members**: methods, properties, and operators, as instance or static members.

```csharp
List<int> list = [1, 2, 3, 4, 5];
IEnumerable<int> large = list.WhereGreaterThan(3);
Console.WriteLine(string.Join(",", large)); // 4,5
Console.WriteLine(large.IsEmpty);           // False  extension property
Console.WriteLine(string.HasText("hi"));    // True   static extension on string

static class Extensions
{
    extension(IEnumerable<int> source)      // receiver: in scope for every instance member
    {
        public IEnumerable<int> WhereGreaterThan(int threshold) => source.Where(x => x > threshold);
        public bool IsEmpty => !source.Any();
    }

    extension(string)                       // no receiver name: static members only
    {
        public static bool HasText(string? s) => !string.IsNullOrEmpty(s);
    }
}
```

- Static members cannot use the receiver parameter: `error CS9293: Cannot use extension parameter 'string source' in this context.`
- Old `this`-parameter methods and extension blocks compile to the same IL. They can live side by side. No need to rewrite old ones.

## Questions

> [!question]
> Why can't a static method call an instance method directly?

> [!answer]-
> There is no object to call it on (CS0120). An instance method can call a static method, passing `this`.

> [!question]
> What modifiers must a user-defined operator have, and what can it not return?

> [!answer]-
> `public static`. A binary operator cannot return `void` (CS0590).

> [!question]
> What three things turn a method into a classic extension method?

> [!answer]-
> A `static` class, a `static` method, and `this` before the first parameter.

> [!question]
> You write an extension method `Trim(this string s)`. What does `"  hi  ".Trim()` call?

> [!answer]-
> `string`'s own instance `Trim`. Instance methods win over extension methods with the same signature.

> [!question]
> What can an extension block (C# 14+) declare that a classic extension method cannot?

> [!answer]-
> Extension properties, operators, and static members (called like `string.HasText(...)`).

## Sources

- [Extension member declarations](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/extension) (C# 14, member kinds, unnamed receiver for static members, same IL as `this` methods; names: extension block, extension member, `this` modifier)
- [Extension members](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/extension-methods) (`this` modifier on the first parameter; instance member wins over an extension with the same signature)
- [Operator overloading](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/operator-overloading) (operator declaration needs `public` and `static`)
- Price (2025), *C# 14 and .NET 10*, ch. 6: static and instance methods pp. 294–299; operators pp. 299–302; extension methods pp. 345–348; extension members and blocks pp. 350–353.
- All snippets and errors from runs on .NET SDK 10.0.115. `(C# 14+)` confirmed: the extension block does not compile with `LangVersion=13`.
