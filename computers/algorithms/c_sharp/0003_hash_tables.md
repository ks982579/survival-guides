# Hash Tables in C#

How it works: [Hash tables](../0004_hash_tables.md).

How `Dictionary<TKey,TValue>` and `HashSet<T>` use `GetHashCode` and `Equals`, what a bad `GetHashCode` costs, and a small chaining table by hand. Day-to-day use of both types: [collections](../../languages/c_sharp/standard_library/0000_collections.md).

## How Dictionary finds a key

1. Call `GetHashCode()` on the key (via the dictionary's `IEqualityComparer<TKey>`; default `EqualityComparer<TKey>.Default`).
2. Map the hash to a bucket: hash mod bucket count.
3. Walk that bucket's chain. For each entry with the same hash code, call `Equals`.

Shown with a key type that logs its calls:

```csharp
Dictionary<LoudKey, string> dict = new();
dict[new LoudKey(1)] = "one";       // GetHashCode(1)
dict[new LoudKey(2)] = "two";       // GetHashCode(2)
Console.WriteLine(dict[new LoudKey(2)]);
// GetHashCode(2)
// Equals(2, 2)
// two

record LoudKey(int Id)
{
    public virtual bool Equals(LoudKey? other)
    {
        Console.WriteLine($"Equals({Id}, {other?.Id})");
        return other is not null && Id == other.Id;
    }

    public override int GetHashCode()
    {
        Console.WriteLine($"GetHashCode({Id})");
        return Id;
    }
}
```

- Inserting 1 and 2 called no `Equals`: different buckets, nothing to compare.
- The lookup hashed once and compared once. That is the $O(1)$ path.
- A `record` generates `Equals` and `GetHashCode` from all its properties. Writing them yourself (as here) replaces the generated ones.

### Inside (.NET 10 source; `HashSet<T>` is built the same way)

| Detail | Value |
|---|---|
| Collision handling | Separate chaining. Chains are not linked lists: entries live in one `Entry[]` array, each with a `next` index |
| Buckets | `int[]`, same length as the entry array |
| Resize when | The entry array is full (`count == entries.Length`): load factor 1.0 |
| New size | Smallest prime $\ge 2 \times$ count, from a table of primes |
| Bucket index | Hash mod bucket count (a fast-modulo multiply on 64-bit) |

Capacity as items are added (`Capacity` property, .NET 9+):

```csharp
Dictionary<int, int> growing = new();
int lastCapacity = -1;
for (int i = 0; i < 200; i++)
{
    growing[i] = i;
    if (growing.Capacity != lastCapacity)
    {
        Console.Write($"{growing.Count}->{growing.Capacity} ");
        lastCapacity = growing.Capacity;
    }
}
// 1->3 4->7 8->17 18->37 38->89 90->197 198->431
```

Each resize roughly doubles, so `Add` is $O(1)$ amortized. Know the size up front? `new Dictionary<K, V>(capacity)` skips the resizes.

## Rules for your own keys

| Rule | Break it and |
|---|---|
| Override `Equals` and `GetHashCode` together | Equal keys land in different buckets: lookups miss |
| Equal keys must return equal hash codes | Same |
| Hash only fields that never change while the key is stored | The item is stranded in its old bucket (below) |
| Use `HashCode.Combine(a, b)` for several fields | `a ^ b` gives `(5, 8)` and `(8, 5)` the same hash: more collisions |
| Never persist hash codes | `string` hashes differ per process |

A mutated key:

```csharp
MutableKey key = new() { Id = 1 };
HashSet<MutableKey> set = [key];
key.Id = 99;
Console.WriteLine(set.Contains(key));      // False: looks in the bucket for hash 99
Console.WriteLine(set.Count);              // 1: the item is still there, unreachable
Console.WriteLine(set.Any(k => k == key)); // True: linear scan finds it

class MutableKey
{
    public int Id { get; set; }
    public override bool Equals(object? obj) => obj is MutableKey other && other.Id == Id;
    public override int GetHashCode() => Id;
}
```

Combining fields, and string hashes:

```csharp
Console.WriteLine(HashCode.Combine(5, 8) == HashCode.Combine(8, 5)); // False
Console.WriteLine((5 ^ 8) == (8 ^ 5));                               // True
Console.WriteLine("abc".GetHashCode()); // 658391609 on one run, -1001262797 on the next
```

`string` hashing is randomized per process. It also guards against attackers sending many colliding strings: in the .NET source, a `Dictionary<string, ...>` with the default, `Ordinal` or `OrdinalIgnoreCase` comparer starts with a faster non-randomized string comparer and switches to the randomized one after more than 100 collisions on one insert.

## A bad GetHashCode, measured

Two key classes, identical except for the hash: `GoodKey.GetHashCode() => Id`, `BadKey.GetHashCode() => 1`. Both implement `IEquatable<T>` comparing `Id`. The bad one is legal (equal keys still get equal hashes), but every key lands in one bucket. The benchmark looks up the middle key in a dictionary of `N` keys. BenchmarkDotNet 0.15.8, `[InProcess]`, .NET 10.0.15, Linux x64, one machine:

| Method | N | Mean | Ratio |
|---|---|---|---|
| GoodHash | 100 | 3.571 ns | 1.00 |
| BadHash | 100 | 134.188 ns | 37.58 |
| GoodHash | 1000 | 3.560 ns | 1.00 |
| BadHash | 1000 | 1,325.151 ns | 372.24 |
| GoodHash | 10000 | 3.590 ns | 1.00 |
| BadHash | 10000 | 13,229.901 ns | 3,685.67 |

Good hash: flat, $O(1)$. Bad hash: 10× the keys, 10× the time, $O(n)$: each lookup walks one long chain calling `Equals`. Building the bad dictionary is $O(n^2)$ for the same reason. Benchmark setup: [BenchmarkDotNet](../../languages/c_sharp/tooling/0018_benchmarking_with_benchmarkdotnet.md).

## Chaining by hand

For learning only. Use `Dictionary` in real code.

```csharp
ChainedTable<string, int> ages = new();
ages.Set("Ann", 31);
ages.Set("Bob", 25);
ages.Set("Cy", 40);
ages.Set("Ann", 32); // replaces
Console.WriteLine($"Count={ages.Count} Buckets={ages.BucketCount}"); // Count=3 Buckets=4
Console.WriteLine(ages.TryGet("Ann", out int ann) ? ann : -1);       // 32
Console.WriteLine(ages.TryGet("Dee", out int dee) ? dee : -1);       // -1
for (int i = 0; i < 10; i++) ages.Set($"k{i}", i);
Console.WriteLine($"Count={ages.Count} Buckets={ages.BucketCount}"); // Count=13 Buckets=16

class ChainedTable<TKey, TValue> where TKey : notnull
{
    private const double MaxLoadFactor = 1.0;
    private List<(TKey Key, TValue Value)>[] buckets = NewBuckets(4);

    public int Count { get; private set; }
    public int BucketCount => buckets.Length;

    public void Set(TKey key, TValue value)
    {
        List<(TKey Key, TValue Value)> chain = buckets[IndexFor(key, buckets.Length)];
        for (int i = 0; i < chain.Count; i++)
        {
            if (EqualityComparer<TKey>.Default.Equals(chain[i].Key, key))
            {
                chain[i] = (key, value);
                return;
            }
        }
        chain.Add((key, value));
        Count++;
        if ((double)Count / buckets.Length > MaxLoadFactor) Resize();
    }

    public bool TryGet(TKey key, out TValue value)
    {
        foreach (var (k, v) in buckets[IndexFor(key, buckets.Length)])
        {
            if (EqualityComparer<TKey>.Default.Equals(k, key))
            {
                value = v;
                return true;
            }
        }
        value = default!;
        return false;
    }

    // Every item moves: its bucket index depends on the bucket count
    private void Resize()
    {
        var bigger = NewBuckets(buckets.Length * 2);
        foreach (var chain in buckets)
        {
            foreach (var item in chain) bigger[IndexFor(item.Key, bigger.Length)].Add(item);
        }
        buckets = bigger;
    }

    // Mask the sign bit: GetHashCode can be negative, and % of a negative is negative in C#
    private static int IndexFor(TKey key, int bucketCount) =>
        (key.GetHashCode() & 0x7FFFFFFF) % bucketCount;

    private static List<(TKey Key, TValue Value)>[] NewBuckets(int size) =>
        Enumerable.Range(0, size).Select(_ => new List<(TKey Key, TValue Value)>()).ToArray();
}
```

Buckets went 4 → 8 → 16 as the load factor passed 1.0 at the 5th and 9th item.

## Questions

> [!question]
> In what order does `Dictionary` call `GetHashCode` and `Equals` on a lookup?

> [!answer]-
> `GetHashCode` once to pick the bucket, then `Equals` on entries in that bucket's chain with the same hash code.

> [!question]
> When does `Dictionary` resize, and to what?

> [!answer]-
> When its entry array is full (load factor 1.0). The new size is the smallest prime at least twice the count: 3, 7, 17, 37, 89, ...

> [!question]
> `GetHashCode() => 1` is legal. What does it cost?

> [!answer]-
> Every key shares one bucket, so lookup is a linear scan: $O(n)$. Measured: 134 ns at 100 keys, 13,230 ns at 10,000, vs about 3.6 ns with a good hash.

> [!question]
> A key's hashed field changes after it is added to a `HashSet`. What happens?

> [!answer]-
> `Contains` looks in the bucket for the new hash and returns `false`. The item is still counted, stranded in its old bucket.

> [!question]
> Why `HashCode.Combine(x, y)` instead of `x ^ y`?

> [!answer]-
> XOR is symmetric: `(5, 8)` and `(8, 5)` get the same hash, so more collisions. `HashCode.Combine(5, 8)` and `HashCode.Combine(8, 5)` differ.

> [!question]
> Why mask with `& 0x7FFFFFFF` before `%` in the hand-written table?

> [!answer]-
> `GetHashCode` can be negative, and `%` of a negative number is negative in C#: an invalid array index.

## Sources

- [Dictionary&lt;TKey,TValue&gt;](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.dictionary-2) (hash table, close to $O(1)$, speed depends on the key's hash; key must not change while stored; `IEqualityComparer<T>`, `EqualityComparer<T>.Default`), [Dictionary.Capacity](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.dictionary-2.capacity) (.NET 9+)
- [Object.GetHashCode](https://learn.microsoft.com/en-us/dotnet/api/system.object.gethashcode) (override with `Equals`; equal objects equal hashes; mutable keys; `HashCode.Combine` vs XOR symmetry; poor hash $O(n)$; malicious collisions)
- [String.GetHashCode](https://learn.microsoft.com/en-us/dotnet/api/system.string.gethashcode) (can differ between runs; never persist)
- .NET 10 source: [Dictionary.cs](https://github.com/dotnet/runtime/blob/release/10.0/src/libraries/System.Private.CoreLib/src/System/Collections/Generic/Dictionary.cs) (`_buckets`, `_entries`, `next`; resize when full; switch to randomized string comparer past `HashCollisionThreshold`), [HashHelpers.cs](https://github.com/dotnet/runtime/blob/release/10.0/src/libraries/System.Private.CoreLib/src/System/Collections/HashHelpers.cs) (`ExpandPrime` = prime $\ge 2 \times$ size; `HashCollisionThreshold = 100`; prime table), [HashSet.cs](https://github.com/dotnet/runtime/blob/release/10.0/src/libraries/System.Private.CoreLib/src/System/Collections/Generic/HashSet.cs) (same `_buckets`/`_entries` layout and `ExpandPrime`)
- [Arithmetic operators: remainder](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/arithmetic-operators#remainder-operator-) (sign of `%` follows the left operand)
- All output above is real: .NET SDK 10.0.115, Linux x64. Benchmark table: BenchmarkDotNet 0.15.8, one machine.
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Hashing algorithms", p. 681. Price, ch. 8, on not implementing cryptographic algorithms: see [hashing and passwords](../../languages/c_sharp/standard_library/0020_hashing_and_passwords.md).
