# Decompiling and Lowering

Turn a compiled .NET assembly back into C# or IL, and see how the compiler rewrites high-level C# ("lowering").

## Tools

| Tool | Where | Notes |
|---|---|---|
| ILSpy | Desktop app; extensions for Visual Studio and VS Code | Open source |
| `ilspycmd` | CLI, any OS | ILSpy's engine as a `dotnet` tool |
| dotPeek | JetBrains | |
| IL Viewer | Built into Rider | Shows IL, or **Low-Level C#** (lowered code) |
| SharpLab | sharplab.io, in the browser | Shows the lowered C# for code you paste. No assembly needed |

```bash
dotnet tool install ilspycmd   # local tool; or -g for global
dotnet ilspycmd App.dll                          # whole assembly as C#
dotnet ilspycmd App.dll -t Program               # one type
dotnet ilspycmd App.dll -t Program -il           # IL instead of C#
dotnet ilspycmd App.dll -p -o out/               # a compilable project
dotnet ilspycmd App.dll -lv CSharp1              # only C# 1 syntax: shows more lowering
dotnet ilspycmd App.dll -ds ForEachStatement=false  # turn off one decompiler feature
```

Different decompilers give slightly different code (variable names, for example). The behaviour is the same.

## Three views of the same code

| View | What it is | Use |
|---|---|---|
| C# | The decompiler's best guess at the source | Learn how library code is written |
| Lowered C# | C# with the syntactic sugar removed | See what a feature costs and how it works |
| IL | Intermediate Language: what the compiler really emitted | Exact names, `box` instructions, overloads called |

Source:

```csharp
List<Person> people = [new("Bob", 47), new("Alice", 23)];

foreach (Person person in people)
{
    Console.WriteLine(person);
}

record Person(string FirstName, int Age);
```

Release build, `ilspycmd -t Program -ds ForEachStatement=false`:

```csharp
[CompilerGenerated]
internal class Program
{
	private static void Main(string[] args)
	{
		int num = 2;
		List<Person> list = new List<Person>(num);
		CollectionsMarshal.SetCount(list, num);
		Span<Person> span = CollectionsMarshal.AsSpan(list);
		int num2 = 0;
		span[num2] = new Person("Bob", 47);
		num2++;
		span[num2] = new Person("Alice", 23);
		using List<Person>.Enumerator enumerator = list.GetEnumerator();
		while (enumerator.MoveNext())
		{
			Console.WriteLine(enumerator.Current);
		}
	}
}
```

- The **collection expression** became a `List` with capacity 2, filled through a `Span`. The book (p. 109) shows `new List<Person>()` with no capacity. The .NET 10 SDK passes the capacity.
- `foreach` became `GetEnumerator()` and a `MoveNext()` loop. The `using` disposes the enumerator in a `finally`. `List<T>.Enumerator` is a struct, so there is no heap allocation for it.
- ILSpy's C# view names the method `Main`. The IL shows its real name, `'<Main>$'`. See [top-level programs](../language/0005_functions.md).

## What gets lowered

All from one Release build, decompiled with `-lv CSharp1`:

| You write | Compiler emits |
|---|---|
| `foreach` over a `List<T>` | `GetEnumerator()`, `while (MoveNext())`, `Dispose()` in `finally` |
| `using (r) { }` | `try { } finally { if (r != null) ((IDisposable)r).Dispose(); }` |
| `lock (gate) { }` on an `object` | `Monitor.Enter(gate, ref lockTaken)` in `try`, `Monitor.Exit(gate)` in `finally` |
| Lambda that captures a local | A closure class `<>c__DisplayClass0_0` with the local as a field, and the lambda as its method. Then `new Func<int, int>(...)` |
| `async`/`await` | A state machine type `<<Main>$>d__0 : IAsyncStateMachine` with a `MoveNext()` method. A `struct` in Release, a `sealed class` in Debug |
| `record Person(string FirstName, int Age)` | A class implementing `IEquatable<Person>`, with `init` properties, `EqualityContract`, `ToString`, `PrintMembers`, `==`, `!=`, `GetHashCode`, `Equals`, a copy constructor and `Deconstruct` |

Lambda capture, lowered:

```csharp
// int factor = 3; Func<int, int> times = n => n * factor;
<>c__DisplayClass0_0 obj = new <>c__DisplayClass0_0();
obj.factor = 3;
Console.WriteLine(new Func<int, int>(obj.<<Main>$>b__0)(2));
```

The local `factor` is now a field of a heap object. See [value types and memory](../language/0013_value_types_and_nullability.md).

Record `ToString`, lowered:

```csharp
public override string ToString()
{
	StringBuilder stringBuilder = new StringBuilder();
	stringBuilder.Append("Person");
	stringBuilder.Append(" { ");
	if (PrintMembers(stringBuilder))
	{
		stringBuilder.Append(' ');
	}
	stringBuilder.Append('}');
	return stringBuilder.ToString();
}
```

## Compiler-generated names

The compiler uses names with `<` and `>`. They are legal in IL but not in C#, so they cannot clash with your names.

| Name | Is |
|---|---|
| `<Main>$` | Entry point of a top-level program |
| `<FirstName>k__BackingField` | Backing field of an auto-property |
| `<>c__DisplayClass0_0` | Closure class for captured locals |
| `<<Main>$>b__0` | A lambda's method |
| `<<Main>$>d__0` | `async` (or iterator) state machine |
| `<<Main>$>g__Hello\|0_0` | Local function `Hello` |

Many carry `[CompilerGenerated]`.

## Reading library code: `Enumerable.Count()`

```bash
dotnet ilspycmd <dotnet root>/shared/Microsoft.NETCore.App/10.0.15/System.Linq.dll \
  -m 'M:System.Linq.Enumerable.Count``1(System.Collections.Generic.IEnumerable{``0})'
```

```csharp
public static int Count<TSource>(this IEnumerable<TSource> source)
{
	if (source == null)
	{
		ThrowHelper.ThrowArgumentNullException(ExceptionArgument.source);
	}
	if (source is ICollection<TSource> collection)
	{
		return collection.Count;
	}
	if (source is Iterator<TSource> iterator)
	{
		return iterator.GetCount(onlyIfCheap: false);
	}
	if (source is ICollection collection2)
	{
		return collection2.Count;
	}
	int num = 0;
	using IEnumerator<TSource> enumerator = source.GetEnumerator();
	while (enumerator.MoveNext())
	{
		num = checked(num + 1);
	}
	return num;
}
```

- `Count()` uses the `Count` property when the source is an `ICollection<T>`. Only otherwise does it enumerate.
- The count is `checked`: over `int.MaxValue` items it throws `OverflowException`. `LongCount()` returns a `long`.
- The book (p. 102) shows `IIListProvider<TSource>` as the second check. In .NET 10 it is `Iterator<TSource>`.
- The book says `Count()` does not check for arrays. Arrays implement `ICollection<T>` (`new int[3] is ICollection<int>` is `True`), so the first check catches them. `Length` still skips the type checks. See also `TryGetNonEnumeratedCount` in [LINQ](../standard_library/0002_linq.md).

## You cannot prevent decompilation

The machine has to read the instructions to run them, so a person can too. Obfuscators (e.g. Dotfuscator) make the output harder to read, not impossible. A debugger can attach even without a `.pdb`. Decompiling someone else's code may break its licence.

## Questions

> [!question]
> What is lowering?

> [!answer]-
> The compiler rewriting high-level features (syntactic sugar) into simpler C# constructs before emitting IL. For example, `foreach` becomes `GetEnumerator()` plus a `MoveNext()` loop with `Dispose()` in a `finally`.

> [!question]
> What do `using` and `lock` both lower to?

> [!answer]-
> `try`/`finally`. `using` calls `Dispose()` in the `finally`. `lock` on an `object` calls `Monitor.Enter` in the `try` and `Monitor.Exit` in the `finally`.

> [!question]
> A lambda captures a local `int`. Where does that `int` end up?

> [!answer]-
> In a field of a compiler-generated closure class (`<>c__DisplayClass0_0`). That object is on the heap.

> [!question]
> Why do compiler-generated names contain `<` and `>`?

> [!answer]-
> They are valid in IL but not in C#, so they can never clash with names you write.

> [!question]
> Is `numbers.Count()` on an `int[]` slow because it enumerates the array?

> [!answer]-
> No. Arrays implement `ICollection<T>`, so `Count()` returns the `Count` property. `Length` avoids the type checks.

> [!question]
> Which CLI command shows a type's IL?

> [!answer]-
> `dotnet ilspycmd App.dll -t TypeName -il`.

## Sources

- [ILSpy](https://github.com/icsharpcode/ILSpy) (`ilspycmd` options from `dotnet ilspycmd --help`, version 11.2.0.10050)
- [SharpLab](https://sharplab.io/)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 2: decompiling with ILSpy pp. 97–103; `Count` source pp. 101–103; no protection from decompiling pp. 104–105; lowering pp. 105–111.
- All decompiled output is from `ilspycmd` 11.2 on assemblies built with .NET SDK 10.0.115 (Release unless stated), Linux x64. `System.Linq.dll` is from runtime 10.0.15.
