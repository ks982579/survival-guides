# Reflection

`System.Reflection`: getting a `Type`, listing members, creating objects and calling members by name, what it costs, and why trimming and native AOT break it.

**Reflection** is code that inspects types and members at run time and uses them without knowing them at compile time. Serializers, ORMs, DI containers and test frameworks use it. Assemblies, versions and loading plugins are on [Assemblies](0015_assemblies_metadata_and_loading.md). Reading attributes is on [Attributes](../language/0016_attributes.md).

## Getting a `Type`

| Way | When the type is known | Example |
|---|---|---|
| `typeof(T)` operator | Compile time | `typeof(Dog)` |
| `obj.GetType()` | Run time, from an object | `new Dog().GetType()` |
| `Type.GetType("Name")` | Run time, from a string. Returns `null` if not found | `Type.GetType("Dog")` |
| `assembly.GetType("Ns.Name")` | From a loaded assembly | see [Assemblies](0015_assemblies_metadata_and_loading.md) |

Common `Type` properties: `Name`, `FullName`, `Namespace`, `BaseType`, `Assembly`, `IsClass`, `IsValueType`, `IsGenericType`.

## Listing members

```csharp
using System.Reflection;

Type t = typeof(Dog);
foreach (MemberInfo m in t.GetMembers())
    Console.WriteLine($"{m.MemberType}: {m.Name} ({m.DeclaringType?.Name})");

public class Dog
{
    private string _secret = "bone";
    public string Name { get; set; } = "";
    public string Speak(string how) => $"{Name} says Woof {how}";
}
```

```text
Method: get_Name (Dog)
Method: set_Name (Dog)
Method: Speak (Dog)
Method: GetType (Object)
Method: ToString (Object)
Method: Equals (Object)
Method: GetHashCode (Object)
Constructor: .ctor (Dog)
Property: Name (Dog)
```

- A property is a `PropertyInfo` **and** two methods, `get_Name` and `set_Name` (its accessors).
- `GetMembers()` with no arguments returns **public** instance and static members, including inherited ones (`DeclaringType` is `Object`).
- `MemberInfo` is the base class. Subclasses: `Type`, `MethodInfo`, `PropertyInfo`, `FieldInfo`, `ConstructorInfo`, `EventInfo`.

### `BindingFlags`

Pass `BindingFlags` to choose. Once you pass any, pass `Instance` or `Static` too, or nothing matches.

```csharp
BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic
                 | BindingFlags.Instance | BindingFlags.DeclaredOnly;
foreach (MemberInfo m in typeof(Dog).GetMembers(all))
    Console.WriteLine($"{m.MemberType}: {m.Name}");
```

```text
Method: get_Name
Method: set_Name
Method: Speak
Constructor: .ctor
Property: Name
Field: _secret
Field: <Name>k__BackingField
```

`DeclaredOnly` drops inherited members. `NonPublic` shows private fields, including the compiler-generated backing field of the auto-property.

## Creating objects and calling members

```csharp
Type t = typeof(Dog);
object dog = Activator.CreateInstance(t)!;            // calls the parameterless constructor

PropertyInfo name = t.GetProperty("Name")!;
name.SetValue(dog, "Fido");
Console.WriteLine(name.GetValue(dog));                // Fido

MethodInfo speak = t.GetMethod("Speak")!;
Console.WriteLine(speak.Invoke(dog, ["loudly"]));     // Fido says Woof loudly

FieldInfo secret = t.GetField("_secret", BindingFlags.NonPublic | BindingFlags.Instance)!;
Console.WriteLine(secret.GetValue(dog));              // bone  (private, still readable)

Console.WriteLine(t.GetMethod("Bark") is null);       // True: no such method, no exception
```

This is **late binding**: the member is chosen at run time by name.

| Mistake | Result |
|---|---|
| Wrong argument type: `speak.Invoke(dog, [42])` | `ArgumentException: Object of type 'System.Int32' cannot be converted to type 'System.String'.` |
| The invoked method throws | `TargetInvocationException`. The real exception is in `InnerException` (`InvalidOperationException` in the test) |
| Member name typo | `GetMethod`/`GetProperty` return `null`. The `!` above then gives a `NullReferenceException` later |

## Cost

One run, 10,000,000 calls of `int Add(int, int)`, Release, Linux x64:

| Call | Time |
|---|---|
| Direct `calc.Add(i, 1)` | 3 ms |
| `MethodInfo.Invoke`, `MethodInfo` cached | 283 ms |
| `GetMethod` + `Invoke` every time | 352 ms |
| `add.CreateDelegate<Func<int, int, int>>(calc)`, then call the delegate | 11 ms |

- `Invoke` boxes the arguments and the result into `object`, and checks them each call.
- Look up `MethodInfo` once and keep it.
- For a hot path, turn it into a typed delegate once with `CreateDelegate`.

## Compiler-generated types

`GetTypes()` on a top-level program with one lambda:

```csharp
Func<int, int> sq = x => x * x;
foreach (Type type in typeof(Dog).Assembly.GetTypes())
    Console.WriteLine($"{type.FullName} generated={type.IsDefined(typeof(CompilerGeneratedAttribute))}");
```

```text
Program generated=True
Dog generated=False
Program+<>c generated=True
```

- `Program+<>c` holds the lambda. `<>` in a name means compiler-generated. These names are undocumented and can change.
- The top-level `Program` class is also `[CompilerGenerated]`. Skipping every `[CompilerGenerated]` type (the book's challenge, p. 288) skips `Program` too.
- `CompilerGeneratedAttribute` is in `System.Runtime.CompilerServices`.

## Trimming and native AOT

The trimmer removes code that nothing references statically. Reflection by a string it cannot see then fails at run time. Native AOT always trims. Limits and publish settings: [Publishing and native AOT](../tooling/0000_publishing_and_aot.md).

```csharp
string typeName = Console.ReadLine() ?? "";   // "Cat"
Type? t = Type.GetType(typeName);
Console.WriteLine(t?.FullName ?? "null");
Console.WriteLine(t?.GetMethod("Purr")?.Name ?? "no method");

public class Cat { public string Purr() => "purr"; }
```

```text
warning IL2057: Unrecognized value passed to the parameter 'typeName' of method 'System.Type.GetType(String)'. It's not possible to guarantee the availability of the target type.
```

| Run | Output |
|---|---|
| `dotnet run trim.cs` (JIT) | `Cat`, `Purr` |
| Native AOT binary from `dotnet publish trim.cs` | `null`, `no method` |

File-based apps default to `PublishAot=true`, so `dotnet run` already shows these `IL` warnings. It still runs on the JIT, so the reflection itself works there. Only the published binary loses the type. A normal console project gave the same output and no warnings.

### `[DynamicallyAccessedMembers]`

Tells the trimmer which members of a `Type` value are used, so it keeps them. Put it on the `Type` parameter, field or return value.

```csharp
using System.Diagnostics.CodeAnalysis;
using System.Reflection;

string methodName = Console.ReadLine() ?? "";   // "Speak"
Console.WriteLine(Find(typeof(Cat), methodName)?.Name ?? "null");
Console.WriteLine(FindUnannotated(typeof(Dog), methodName)?.Name ?? "null");

static MethodInfo? Find(
    [DynamicallyAccessedMembers(DynamicallyAccessedMemberTypes.PublicMethods)] Type type,
    string name) => type.GetMethod(name);

static MethodInfo? FindUnannotated(Type type, string name) => type.GetMethod(name);

public class Cat { public string Speak() => "purr"; } // a different Cat from the snippet above
public class Dog { public string Speak() => "woof"; }
```

| Run | `Find(Cat)` | `FindUnannotated(Dog)` |
|---|---|---|
| JIT | `Speak` | `Speak` |
| Native AOT | `Speak` | `null` |

`FindUnannotated` warns at build time: `warning IL2070: 'this' argument does not satisfy 'DynamicallyAccessedMemberTypes.PublicMethods' in call to 'System.Type.GetMethod(String)'.` Microsoft: if publish gives no trim or AOT warnings, the AOT app should behave like the JIT app. Or replace reflection with a [source generator](../language/0017_source_generators.md).

## Questions

> [!question]
> `typeof(Dog)` vs `dog.GetType()` vs `Type.GetType("Dog")`?

> [!answer]-
> `typeof` needs the type at compile time. `GetType()` gets it from an object at run time. `Type.GetType` finds it by name at run time and returns `null` if not found.

> [!question]
> Why does `GetMembers()` list `get_Name` and `set_Name`?

> [!answer]-
> A property's accessors are methods. The property itself is listed too, as a `PropertyInfo`.

> [!question]
> You pass `BindingFlags.NonPublic` alone to `GetMembers`. Why do you get nothing?

> [!answer]-
> You must also pass `BindingFlags.Instance` or `BindingFlags.Static` once you pass any flags.

> [!question]
> A method called with `MethodInfo.Invoke` throws `InvalidOperationException`. What does the caller catch?

> [!answer]-
> `TargetInvocationException`. The original exception is in `InnerException`.

> [!question]
> How do you make repeated reflection calls fast?

> [!answer]-
> Cache the `MethodInfo`, and turn it into a typed delegate once with `CreateDelegate`. In the test that was 11 ms vs 283 ms for `Invoke`, for 10 million calls.

> [!question]
> `Type.GetType(input)` finds `Cat` under `dotnet run` but returns `null` in the native AOT binary. Why?

> [!answer]-
> The trimmer saw no static reference to `Cat` and removed it. The build warned with `IL2057`.

> [!question]
> What does `[DynamicallyAccessedMembers(DynamicallyAccessedMemberTypes.PublicMethods)]` on a `Type` parameter do?

> [!answer]-
> Tells the trimmer that public methods of any type passed there are used by reflection, so it keeps them.

## Sources

- [Reflection in .NET](https://learn.microsoft.com/en-us/dotnet/fundamentals/reflection/overview)
- [`Type.GetMembers`](https://learn.microsoft.com/en-us/dotnet/api/system.type.getmembers) and [`BindingFlags`](https://learn.microsoft.com/en-us/dotnet/api/system.reflection.bindingflags) (must specify `Instance` or `Static`)
- [`MethodBase.Invoke`](https://learn.microsoft.com/en-us/dotnet/api/system.reflection.methodbase.invoke) (`TargetInvocationException`, `ArgumentException`)
- [Prepare .NET libraries for trimming](https://learn.microsoft.com/en-us/dotnet/core/deploying/trimming/prepare-libraries-for-trimming) (`DynamicallyAccessedMembers`, IL2070, IL2026)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 7: benefits of reflection p. 280; enumerating types and members pp. 286–288; compiler-generated types p. 288; late binding pp. 289, 293–294; reflection and native AOT pp. 295–296.
- All snippets run on .NET SDK 10.0.115. Member lists, exceptions and the cost table are from a normal console project; the cost numbers are one run. The `IL` warnings and the JIT vs native AOT tables are from file-based apps and their `dotnet publish` output (native AOT, Linux x64).
