# C# Generics, Delegates, and Events

Type parameters, method references as values, and the `event` keyword.

## Generics

A generic type takes types as parameters: `List<T>`, `Dictionary<TKey, TValue>`. Type checks happen at compile time. No casts on the way out.

```csharp
System.Collections.Hashtable table = new(); // non-generic: keys and values are object
table.Add(1, "Alpha");
table.Add("oops", 2.5);                     // any object accepted
string s = (string)table[1]!;               // cast needed on the way out

Dictionary<int, string> dict = new();
dict.Add(1, "Alpha");
Console.WriteLine(dict[1]);                 // Alpha  no cast
dict.Add("four", "Delta");                  // error CS1503: Argument 1: cannot convert from 'string' to 'int'
```

- Avoid `System.Collections` (non-generic). Use `System.Collections.Generic`.
- Naming: one type parameter is `T`. Several get a `T` prefix: `TKey`, `TValue`.

A generic method with a **generic type constraint** (`where` clause):

```csharp
Console.WriteLine(Largest([3, 9, 4]));       // 9
Console.WriteLine(Largest(["b", "c", "a"])); // c

static T Largest<T>(T[] items) where T : IComparable<T>
{
    T best = items[0];
    foreach (T item in items)
        if (item.CompareTo(best) > 0) best = item;
    return best;
}
```

`where T : IComparable<T>` lets the body call `CompareTo`. A type that breaks it fails: `Largest([new object()])` gives `error CS0311: The type 'object' cannot be used as type parameter 'T' ... There is no implicit reference conversion from 'object' to 'System.IComparable<object>'.`

## Delegates

A delegate is a type-safe method reference. Its signature fixes the parameter types and return type. Parameter names need not match.

```csharp
LengthOf d = CountChars;              // point the delegate at a method
Console.WriteLine(d("Frog"));         // 4
Console.WriteLine(d.Invoke("Toad!")); // 5  same as d(...)

static int CountChars(string text) => text.Length;

delegate int LengthOf(string s);      // a type: goes after top-level statements
```

Delegates are multicast (a **multicast delegate**). One delegate can hold several methods (its invocation list). `+=` (addition assignment operator) adds a method; `-=` (subtraction assignment operator) removes one.

```csharp
Notify n = A;
n += B;
n();   // AB  called in order added
n -= A;
n();   // B
n = A; // = replaces the whole list
n();   // A

static void A() => Console.Write("A");
static void B() => Console.Write("B");
delegate void Notify();
```

If a method in the list throws, the rest are not called. With a return value, the delegate returns the last method's result.

## Events

An event is a delegate field with the `event` keyword. Outside the declaring type, only `+=` and `-=` are allowed. So a subscriber cannot wipe other subscribers with `=` or raise the event itself.

.NET's standard event delegates:

```csharp
public delegate void EventHandler(object? sender, EventArgs e);
public delegate void EventHandler<TEventArgs>(object? sender, TEventArgs e);
```

- `sender`: the object raising the event.
- `e`: extra data. `EventArgs.Empty` when there is none. Use `EventHandler<TEventArgs>` with your own args type when there is.
- Handler naming convention: `ObjectName_EventName`.

```csharp
Person harry = new() { Name = "Harry" };
harry.Shout += Harry_Shout;
harry.Shout += Harry_Shout_2;
for (int i = 0; i < 4; i++) harry.Poke();
// Harry is this angry: 3.
// Stop it!
// Harry is this angry: 4.
// Stop it!

static void Harry_Shout_2(object? sender, EventArgs e) => Console.WriteLine("Stop it!");

static void Harry_Shout(object? sender, EventArgs e)
{
    if (sender is not Person p) return;
    Console.WriteLine($"{p.Name} is this angry: {p.AngerLevel}.");
}

class Person
{
    public string? Name { get; set; }
    public int AngerLevel { get; private set; }
    public event EventHandler? Shout; // null until something subscribes

    public void Poke()
    {
        AngerLevel++;
        if (AngerLevel >= 3) Shout?.Invoke(this, EventArgs.Empty);
    }
}
```

`sender is not Person p` is a negated (`not`) declaration pattern. It declares `p`, assigned only when `sender` is a `Person`, so `p` is usable after the `return`.

`?.Invoke` (null-conditional operator) skips the call when there are no subscribers. It reads the delegate once, so it is thread-safe: see [synchronization](../standard_library/0013_synchronization.md#other-primitives). Events are the [Observer pattern](../../../software_design/0003_design_patterns_in_csharp.md#observer). `harry.Shout = Harry_Shout;` or `harry.Shout(...)` from outside `Person` gives `error CS0070: The event 'Person.Shout' can only appear on the left hand side of += or -= (except when used from within the type 'Person')`.

## Questions

> [!question]
> Why use `Dictionary<int, string>` over `Hashtable`?

> [!answer]-
> Types are checked at compile time (wrong key type is CS1503) and values need no cast. `Hashtable` stores `object`, accepts anything, and needs casts.

> [!question]
> What does `where T : IComparable<T>` allow inside a generic method?

> [!answer]-
> Calling `CompareTo` on `T` values. Type arguments that do not implement `IComparable<T>` fail to compile (CS0311).

> [!question]
> A delegate holds `A` then `B`. You run `n = A;`. What is in the list now?

> [!answer]-
> Only `A`. `=` replaces the whole invocation list; `+=` and `-=` add and remove.

> [!question]
> What does the `event` keyword add to a delegate field?

> [!answer]-
> Outside the declaring type, only `+=` and `-=` are allowed. Assigning with `=` or invoking it gives CS0070.

> [!question]
> What are the two parameters of `EventHandler`, and what do you pass when there is no extra data?

> [!answer]-
> `object? sender` (who raised it) and `EventArgs e` (extra data). Pass `EventArgs.Empty`.

## Sources

- [Using delegates](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/delegates/using-delegates) (multicast order, exceptions, return value of last method; `+=`/`-=` operator names)
- Microsoft Learn names: [where (generic type constraint)](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/where-generic-type-constraint), [multicast delegates](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/delegates/how-to-combine-delegates-multicast-delegates), [negation `not` pattern and declaration pattern](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/patterns), [null-conditional operator with delegate `Invoke`](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/member-access-operators)
- Price (2025), *C# 14 and .NET 10*, ch. 6: generics pp. 303–306; delegates pp. 306–309; `EventHandler` and `EventArgs.Empty` pp. 308–309; handling delegates pp. 309–312; `event` keyword and `+=` pp. 312–313.
- All snippets and errors from runs on .NET SDK 10.0.115.
