# Read-only, Immutable and Frozen Collections

Three ways to stop a collection changing, and good practice for passing and returning collections.

| Kind | Namespace | Types | Original changes later? | `Add` does |
|---|---|---|---|---|
| Read-only view | `System.Collections.ObjectModel` | `ReadOnlyCollection<T>`, `ReadOnlyDictionary<TKey, TValue>`, `ReadOnlySet<T>` (.NET 9+) | **View sees it** | Throws `NotSupportedException` |
| Immutable | `System.Collections.Immutable` | `ImmutableList<T>`, `ImmutableDictionary`, `ImmutableArray<T>`, `ImmutableQueue<T>`, ... | Copy, not affected | Returns a **new** collection |
| Frozen (.NET 8+) | `System.Collections.Frozen` | `FrozenDictionary<TKey, TValue>`, `FrozenSet<T>` | Copy, not affected | No public `Add`. Via `IDictionary`: throws `NotSupportedException` |

## Read-only view: AsReadOnly

Wraps the original. No copy.

```csharp
using System.Collections.ObjectModel;

Dictionary<string, string> keywords = new() { ["int"] = "32-bit", ["long"] = "64-bit" };
ReadOnlyDictionary<string, string> view = keywords.AsReadOnly();
IDictionary<string, string> asInterface = view;
try { asInterface.Add("x", "y"); }
catch (NotSupportedException) { Console.WriteLine("read-only"); } // read-only

keywords["float"] = "single";
Console.WriteLine(view.Count); // 3  view sees the change
```

- `List<T>.AsReadOnly()` returns `ReadOnlyCollection<T>`.
- `ICollection<T>.IsReadOnly` tells you at run time: `True` for the view, `False` for a `List<T>`.

## Immutable: Add returns a new collection

```csharp
using System.Collections.Immutable;

ImmutableDictionary<string, string> imm = keywords.ToImmutableDictionary();
ImmutableDictionary<string, string> imm2 = imm.Add("char", "16-bit");
Console.WriteLine($"{imm.Count} {imm2.Count}"); // 3 4  original untouched

keywords["bool"] = "true/false";
Console.WriteLine(imm.Count);                   // 3  copy, not a view

ImmutableList<int> list1 = [1, 2];
ImmutableList<int> list2 = list1.Add(3);
Console.WriteLine($"{list1.Count} {list2.Count}"); // 2 3
```

- `using System.Collections.Immutable;` adds `ToImmutableList()`, `ToImmutableDictionary()`, ... to any `IEnumerable<T>`.
- Ignoring the return value of `Add` is a bug: nothing changes.
- Safe to share between threads: nobody can change it.

## Frozen: slow to build, fast to read (.NET 8+)

For data built once and then only read, such as lookup tables.

```csharp
using System.Collections.Frozen;

FrozenDictionary<string, string> frozen = keywords.ToFrozenDictionary();
Console.WriteLine(frozen["long"]);       // 64-bit
FrozenSet<int> primes = new[] { 2, 3, 5 }.ToFrozenSet();
Console.WriteLine(primes.Contains(3));   // True
```

- Creating one costs more up front. Lookups are faster afterwards.
- Only two types: `FrozenDictionary<TKey, TValue>` and `FrozenSet<T>`.

## Read-only interfaces in APIs

Return `IReadOnlyList<T>` or `IReadOnlyCollection<T>` when callers must not change your data. They can index, count and `foreach`, but there is no `Add`, `Remove`, `Clear`.

```csharp
List<int> internalList = [1, 2, 3];
IReadOnlyList<int> exposed = internalList;
Console.WriteLine(exposed[0]); // 1
```

- Returning a `List<T>` field directly lets callers change your internal state.
- `IReadOnlyList<T>` is a contract, not a wall: a caller can cast it back to `List<T>`. Use `AsReadOnly()` or an immutable copy to block that.

## Passing collections in

| Parameter type | Trade-off |
|---|---|
| `IEnumerable<T>` | Accepts anything. `foreach` allocates an enumerator on the heap |
| `List<T>` (concrete) | `foreach` uses `List<T>.Enumerator`, a struct: no allocation |

Measure before switching for speed.

## Returning collections

Return an empty collection, never `null`. Callers then need no null check.

```csharp
IEnumerable<int> e0 = Enumerable.Empty<int>();
int[] a0 = Array.Empty<int>();
List<int> l0 = [];
Console.WriteLine($"{e0.Count()} {a0.Length} {l0.Count}"); // 0 0 0
Console.WriteLine(ImmutableArray<int>.Empty.Length);       // 0
```

| Expression | Type | Mutable | Allocates |
|---|---|---|---|
| `Enumerable.Empty<T>()` | `IEnumerable<T>` | No | No |
| `new List<T>()`, `ToList()` | `List<T>` | Yes | Yes |
| `new T[] { ... }`, `[]` (collection expression) | `T[]` | Items yes, size no | Yes |
| `ImmutableArray<T>.Empty` | `ImmutableArray<T>` | No | No |

## Presize with EnsureCapacity

Avoids repeated internal resizing when you know the final size.

```csharp
List<string> names = new();
Console.WriteLine(names.EnsureCapacity(10_000)); // 10000  returns the new capacity
```

Available on `StringBuilder`, `List<T>`, `Dictionary`, `HashSet<T>`, `Queue<T>`, `Stack<T>`.

## Questions

> [!question]
> You call `AsReadOnly()` on a dictionary, then add to the original. Does the read-only object see the new item?

> [!answer]-
> Yes. `AsReadOnly()` is a view over the original, not a copy.

> [!question]
> `ImmutableList<int> b = a.Add(3);` What happens to `a`?

> [!answer]-
> Nothing. `Add` returns a new list `b`; `a` is unchanged.

> [!question]
> When pick a frozen collection over an immutable one?

> [!answer]-
> When the data is built once and then only read. Frozen collections cost more to create but are faster to read. They have no `Add` that returns a new copy.

> [!question]
> Which namespaces hold read-only views, immutable, and frozen collections?

> [!answer]-
> `System.Collections.ObjectModel`, `System.Collections.Immutable`, `System.Collections.Frozen`.

> [!question]
> A method finds no results. Return `null` or what?

> [!answer]-
> An empty collection: `[]`, `Array.Empty<T>()`, or `Enumerable.Empty<T>()`. Callers then need no null check.

## Sources

- [System.Collections.Frozen](https://learn.microsoft.com/en-us/dotnet/api/system.collections.frozen)
- [Collection expressions](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/collection-expressions)
- [System.Collections.Immutable](https://learn.microsoft.com/en-us/dotnet/api/system.collections.immutable)
- Price (2025), *C# 14 and .NET 10*, ch. 8: read-only lists p. 438–439; read-only, immutable, frozen p. 449–454; `ReadOnlySet<T>` p. 454; presizing p. 456; passing collections p. 456–457; returning collections p. 457–459 (Table 8.16).
- View vs copy behaviour, `IsReadOnly`, `NotSupportedException` from a frozen dictionary via `IDictionary`, and `EnsureCapacity` return value confirmed by run. All snippets run on .NET 10 SDK 10.0.115.
