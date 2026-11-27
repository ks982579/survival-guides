# Collections

`List<T>`, `Dictionary<TKey, TValue>`, `HashSet<T>`, `Stack<T>`, `Queue<T>`, `PriorityQueue`, sorted and ordered collections, and which to pick.

| Namespace | Types |
|---|---|
| `System.Collections.Generic` | `List<T>`, `Dictionary<TKey, TValue>`, `HashSet<T>`, `Stack<T>`, `Queue<T>`, `PriorityQueue<TElement, TPriority>`, `SortedDictionary`, `SortedList`, `SortedSet`, `OrderedDictionary<TKey, TValue>`, `LinkedList<T>` |
| `System.Collections` | Non-generic interfaces (`IEnumerable`, `ICollection`), `BitArray` |
| `System.Collections.Concurrent` | Thread-safe: `ConcurrentDictionary`, `ConcurrentQueue`, `BlockingCollection`. Locks and other primitives: [synchronization](0013_synchronization.md) |
| `System.Collections.Immutable`, `System.Collections.Frozen`, `System.Collections.ObjectModel` | Immutable, frozen, read-only: see [read-only, immutable, frozen](0001_read_only_immutable_frozen_collections.md) |

- `List<T>`, `Dictionary`, `HashSet<T>`, the sorted collections, and `LinkedList<T>` implement `ICollection<T>`: `Count`, `Add`, `Remove`, `Contains`, `Clear`.
- `Stack<T>` and `Queue<T>` do not implement `ICollection<T>` (no `Add`). They have `Count` and work with `foreach`.
- `PriorityQueue` is not enumerable. `foreach` over its `UnorderedItems`.
- Initialize with collection expressions `[1, 2, 3]` (C# 12+): see [arrays](../language/0003_arrays.md). A `Dictionary` takes only the empty `[]`; items give `error CS9215`. Use a collection initializer with indexed elements: `new() { ["k"] = v }`.

## Pick one

| Need | Use |
|---|---|
| Ordered items, index access, duplicates OK | `List<T>` |
| Fixed size after creation | Array `T[]` |
| Look up a value by a unique key | `Dictionary<TKey, TValue>` |
| Unique items, set maths | `HashSet<T>` |
| Last in, first out (undo) | `Stack<T>` |
| First in, first out (work queue) | `Queue<T>` |
| Lowest priority value out first | `PriorityQueue<TElement, TPriority>` |
| Always sorted by key | `SortedDictionary` / `SortedList` / `SortedSet` |
| Key lookup **and** index position, insertion order kept | `OrderedDictionary<TKey, TValue>` (.NET 9+) |
| Many inserts/removes in the middle | `LinkedList<T>` |
| Shared between threads | `System.Collections.Concurrent` types |

## List&lt;T&gt;

```csharp
List<string> cities = ["London", "Paris", "Milan"];
cities.Add("Rome");                 // at the end
cities.Insert(0, "Sydney");         // at an index; later items shift up
Console.WriteLine(string.Join(",", cities));  // Sydney,London,Paris,Milan,Rome
Console.WriteLine(cities.Count);              // 5  not Length
Console.WriteLine(cities[^1]);                // Rome
cities.RemoveAt(1);                           // by index
Console.WriteLine(cities.Remove("Milan"));    // True   by value
Console.WriteLine(cities.Remove("Oslo"));     // False  not found, no exception
Console.WriteLine(cities.IndexOf("Rome"));    // 2
Console.WriteLine(cities.TrueForAll(c => c.Length > 3)); // True
cities.Sort();                                // in place
Console.WriteLine(string.Join(",", cities));  // Paris,Rome,Sydney
```

- Indexes change after `Insert`, `RemoveAt`, `Sort`. Do not store them.
- Bad index throws `ArgumentOutOfRangeException` (arrays throw `IndexOutOfRangeException`).
- `Sort()` on your own type needs `IComparable<T>` or a comparer.
- Prefer `List<T>` members (`TrueForAll`, `Count`) over the LINQ equivalents (`All()`, `Count()`). Class methods are generally faster.
- `c => c.Length > 3` is a lambda expression: an anonymous function with input parameter `c`.

## Dictionary&lt;TKey, TValue&gt;

Hash table. Keys are unique. Called a hashmap in Java and Python.

```csharp
Dictionary<string, string> keywords = new()
{
    ["int"] = "32-bit integer",
    ["long"] = "64-bit integer",
};
keywords.Add("float", "single precision");
Console.WriteLine(keywords["long"]);               // 64-bit integer
Console.WriteLine(keywords.ContainsKey("char"));   // False
Console.WriteLine(keywords.TryGetValue("char", out string? def) ? def : "none"); // none
keywords["int"] = "overwritten";                   // indexer adds or replaces
Console.WriteLine(keywords.TryAdd("int", "x"));    // False  key exists, no exception

foreach (var (key, value) in keywords)             // items are KeyValuePair<TKey, TValue>
{
    Console.Write($"{key}={value}; ");             // int=overwritten; long=64-bit integer; float=single precision;
}
Console.WriteLine();
```

| Call | Missing key | Existing key |
|---|---|---|
| `dict[key]` (read) | `KeyNotFoundException` | Value |
| `dict[key] = v` | Adds | Replaces |
| `Add(key, v)` | Adds | `ArgumentException` |
| `TryAdd(key, v)` | Adds, `true` | `false` |
| `TryGetValue(key, out v)` | `false` | `true`, sets `v` |

- Not ordered. Do not rely on enumeration order.
- `out string? def` is an `out` variable declaration: it declares `def` inside the argument list. `TryGetValue` assigns it.
- `var (key, value)` is a deconstruction: `KeyValuePair` has a `Deconstruct` method, so each item splits into two new variables.
- `.Keys` and `.Values` give the keys and values.

## HashSet&lt;T&gt;

Unique items. `Add` returns `false` for a duplicate.

```csharp
HashSet<string> names = [];
Console.WriteLine(names.Add("Adam")); // True
Console.WriteLine(names.Add("Adam")); // False

HashSet<int> a = [1, 2, 3], b = [2, 3, 4];
HashSet<int> union = new(a);
union.UnionWith(b);
Console.WriteLine(string.Join(",", union)); // 1,2,3,4
Console.WriteLine(a.Overlaps(b));           // True
```

The `...With` methods **change the set they are called on**. Copy first if you need the original.

| Method | Set `a` = {1,2,3}, `b` = {2,3,4}; `a` becomes |
|---|---|
| `a.UnionWith(b)` | {1,2,3,4} |
| `a.IntersectWith(b)` | {2,3} |
| `a.ExceptWith(b)` | {1} |
| `a.SymmetricExceptWith(b)` | {1,4} (in one, not both) |

| Test | True when |
|---|---|
| `Overlaps(b)` | At least one shared item |
| `SetEquals(b)` | Exactly the same items |
| `IsSubsetOf(b)` | Every item of the set is in `b` |
| `IsProperSubsetOf(b)` | Subset, and `b` has at least one more item. `a.IsProperSubsetOf(a)` is `False` |
| `IsSupersetOf`, `IsProperSupersetOf` | The reverse |

## Stack&lt;T&gt; and Queue&lt;T&gt;

Only the top (stack) or front (queue) item is reachable. `foreach` still reads all items.

```csharp
Stack<string> undo = new();
undo.Push("type"); undo.Push("bold"); undo.Push("delete");
Console.WriteLine(undo.Pop());                // delete  last in, first out
Console.WriteLine(undo.Peek());               // bold    look, do not remove

Queue<string> coffee = new();
coffee.Enqueue("Damir"); coffee.Enqueue("Andrea"); coffee.Enqueue("Ronald");
Console.WriteLine(coffee.Dequeue());          // Damir   first in, first out
Console.WriteLine(coffee.Peek());             // Andrea
Console.WriteLine(new Queue<int>().TryDequeue(out _)); // False  empty, no exception
```

| | Add | Remove | Look |
|---|---|---|---|
| `Stack<T>` | `Push` | `Pop` | `Peek` |
| `Queue<T>` | `Enqueue` | `Dequeue` | `Peek` |

- `Pop`, `Dequeue`, `Peek` on an empty collection throw `InvalidOperationException`. Use `TryPop`, `TryDequeue`, `TryPeek`.
- `out _` is a discard: the value is not needed, only the `bool`.

## PriorityQueue&lt;TElement, TPriority&gt; (.NET 6+)

Min-heap: the **lowest** priority value comes out first.

```csharp
PriorityQueue<string, int> vaccine = new();
vaccine.Enqueue("Rebecca", 3);
vaccine.Enqueue("Pamela", 1);
vaccine.Enqueue("Juliet", 2);
Console.WriteLine(vaccine.Dequeue()); // Pamela
Console.WriteLine(vaccine.Peek());    // Juliet
Console.WriteLine(vaccine.Count);     // 2
```

- Equal priorities: no first-in, first-out guarantee.
- `UnorderedItems` enumerates `(Element, Priority)` pairs in no particular order.
- `Remove(element, out e, out p)` (.NET 9+) scans the whole heap (linear time).

## Sorted and ordered

```csharp
SortedDictionary<string, int> sorted = new() { ["pear"] = 3, ["apple"] = 1, ["fig"] = 2 };
Console.WriteLine(string.Join(",", sorted.Keys));   // apple,fig,pear  sorted by key

OrderedDictionary<string, int> ordered = new() { ["pear"] = 3, ["apple"] = 1, ["fig"] = 2 };
Console.WriteLine(string.Join(",", ordered.Keys));  // pear,apple,fig  insertion order, not sorted
Console.WriteLine(ordered.GetAt(1));                // [apple, 1]
Console.WriteLine(ordered.IndexOf("fig"));          // 2

SortedSet<int> set = [5, 1, 3, 1];
Console.WriteLine(string.Join(",", set));           // 1,3,5
```

| Type | Kept in | Inside |
|---|---|---|
| `SortedDictionary<TKey, TValue>` | Key order | Binary tree. Faster inserts/removes of unsorted data |
| `SortedList<TKey, TValue>` | Key order | Sorted array + binary search. Less memory. Not a list |
| `SortedSet<T>` | Sorted, unique | |
| `OrderedDictionary<TKey, TValue>` (.NET 9+) | Insertion order | Key lookup like `Dictionary`, index access like `List` |

`OrderedDictionary` (.NET 10+) adds `TryAdd(key, value, out int index)` and `TryGetValue(key, out value, out int index)`. Use the index with `GetAt`/`SetAt` to avoid a second lookup:

```csharp
static void Increment(OrderedDictionary<string, int> counts, string key)
{
    if (!counts.TryAdd(key, 1, out int index))
    {
        counts.SetAt(index, counts.GetAt(index).Value + 1);
    }
}
```

## Specialized

| Type | What |
|---|---|
| `LinkedList<T>` | Doubly linked list. Cheap insert/remove in the middle: nothing shifts |
| `BitArray` (`System.Collections`) | Compact array of bits as `bool` |

## Questions

> [!question]
> What happens on `dict["missing"]`, and what should you use instead?

> [!answer]-
> It throws `KeyNotFoundException`. Use `TryGetValue(key, out value)`.

> [!question]
> `dict.Add(key, v)` vs `dict[key] = v` when the key already exists?

> [!answer]-
> `Add` throws `ArgumentException`. The indexer replaces the value.

> [!question]
> After `a.IntersectWith(b)`, what happened to `a`?

> [!answer]-
> `a` itself changed: it now holds only items also in `b`. The `...With` methods modify the set they are called on.

> [!question]
> Which item does `PriorityQueue<string, int>.Dequeue()` return?

> [!answer]-
> The one with the lowest priority value. Equal priorities have no first-in, first-out guarantee.

> [!question]
> Does `OrderedDictionary<TKey, TValue>` keep keys sorted?

> [!answer]-
> No. It keeps insertion order and adds index access. For key order use `SortedDictionary` or `SortedList`.

> [!question]
> `SortedDictionary` or `SortedList`: which uses less memory, and which is faster for inserting unsorted data?

> [!answer]-
> `SortedList` uses less memory (sorted array). `SortedDictionary` is faster for inserting and removing unsorted data (binary tree).

## Sources

- [Collections and data structures](https://learn.microsoft.com/en-us/dotnet/standard/collections/)
- [Object and collection initializers](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/object-and-collection-initializers) ("indexed elements" in a collection initializer)
- [Method parameters](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/method-parameters) ("`out` variable declarations")
- [Deconstructing tuples and other types](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/patterns/deconstruct) (`KeyValuePair` supports deconstruction)
- [Discards](https://learn.microsoft.com/en-us/dotnet/csharp/fundamentals/patterns/discards) (`out _`)
- [Lambda expressions](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/lambda-expressions)
- [PriorityQueue&lt;TElement, TPriority&gt;](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.priorityqueue-2) (min-heap, no FIFO guarantee for equal priorities)
- [OrderedDictionary&lt;TKey, TValue&gt;](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.ordereddictionary-2) (.NET 9+, by key or index)
- Price (2025), *C# 14 and .NET 10*, ch. 8: namespaces p. 433–434; interfaces p. 434–436; lists p. 435–438; dictionaries p. 439–442; sets p. 442–443; stacks and queues p. 443–446; add/remove table p. 447; sorting and sorted collections p. 447–449; specialized p. 449.
- Exceptions (`KeyNotFoundException`, `ArgumentException`, `ArgumentOutOfRangeException`, `InvalidOperationException`), `OrderedDictionary` insertion order, and `IsProperSubsetOf` confirmed by run. All snippets run on .NET 10 SDK 10.0.115.
