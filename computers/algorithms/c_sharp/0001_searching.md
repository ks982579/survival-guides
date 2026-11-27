# Searching in C#

How it works: [Searching](../0002_searching.md).

.NET's linear and binary search, what a negative `BinarySearch` result means, and a hand-written binary search.

## Built-ins

| Call | Search | Needs sorted input | Cost | Not found returns |
|---|---|---|---|---|
| `Array.IndexOf(array, x)`, `list.IndexOf(x)` | Linear | No | $O(n)$ | `-1` |
| `list.Contains(x)` | Linear | No | $O(n)$ | `false` |
| `Array.BinarySearch(array, x)` | Binary | **Yes** | $O(\log n)$ | Negative: `~insertionIndex` |
| `list.BinarySearch(x)` (`List<T>`) | Binary | **Yes** | $O(\log n)$ | Negative: `~insertionIndex` |
| `HashSet<T>.Contains`, `Dictionary` lookup | Hash | No | $O(1)$ average | `false` |

## BinarySearch

```csharp
int[] sorted = [1, 3, 4, 7, 9, 11, 15, 20];

Console.WriteLine(Array.BinarySearch(sorted, 11));  // 5
int result = Array.BinarySearch(sorted, 8);
Console.WriteLine(result);                          // -5
Console.WriteLine(~result);                         // 4
Console.WriteLine(~Array.BinarySearch(sorted, 99)); // 8

List<int> list = [1, 3, 4, 7, 9, 11, 15, 20];
int index = list.BinarySearch(8);
if (index < 0) list.Insert(~index, 8);
Console.WriteLine(string.Join(", ", list));         // 1, 3, 4, 7, 8, 9, 11, 15, 20
```

### Negative result

Not found returns the **bitwise complement** (`~`, the bitwise complement operator) of the index where the value would go:

| Search | Returns | `~result` | Meaning |
|---|---|---|---|
| 8 | -5 | 4 | First item larger than 8 is at index 4 (the 9) |
| 99 | -9 | 8 | Nothing larger: 8 = `Length`, insert at the end |

- `~i` equals `-i - 1`. So `~0` is `-1`: "not found, would go first" is still negative. Plain `-i` could not say that, since `-0` is `0`.
- `if (index < 0) list.Insert(~index, x)` keeps a list sorted. This is how `SortedList` keeps its order (sorted array + binary search, see [collections](../../languages/c_sharp/standard_library/0000_collections.md)).

### Wrong answers, no errors

```csharp
int[] unsorted = [9, 1, 7, 3];
Console.WriteLine(Array.BinarySearch(unsorted, 9)); // -5  9 is at index 0, but "not found"

int[] duplicates = [2, 2, 2, 2, 2, 2, 2];
Console.WriteLine(Array.BinarySearch(duplicates, 2)); // 3  a match, not the first one
```

- Unsorted input: the docs say the result "can be incorrect", including a negative result for a value that is present.
- The array must be sorted by the **same comparer** you pass to `BinarySearch`. Sorted with `StringComparer.Ordinal`, searched with the default culture comparer: same problem.
- Duplicates: "returns the index of only one of the occurrences, and not necessarily the first one."

## By hand

```csharp
int[] sorted = [1, 3, 4, 7, 9, 11, 15, 20];
Console.WriteLine(Array.IndexOf(sorted, 11)); // 5  linear search
Console.WriteLine(Search.Binary(sorted, 11)); // 5
Console.WriteLine(Search.Binary(sorted, 8));  // -5  same contract as Array.BinarySearch

static class Search
{
    public static int Binary(int[] items, int target)
    {
        int low = 0, high = items.Length - 1;
        while (low <= high)
        {
            int middle = low + (high - low) / 2; // (low + high) / 2 can overflow int
            if (items[middle] == target) return middle;
            if (items[middle] < target) low = middle + 1;
            else high = middle - 1;
        }
        return ~low; // same contract as Array.BinarySearch
    }
}
```

### The overflow

```csharp
int low = 2_000_000_000, high = 2_100_000_000;
Console.WriteLine((low + high) / 2);       // -97483648
Console.WriteLine(low + (high - low) / 2); // 2050000000
```

`int` arithmetic is unchecked by default: `low + high` wraps past `int.MaxValue` (2,147,483,647) to a negative number, with no exception. `low + high` passes `int.MaxValue` only when indexes pass $2^{30}$, so arrays of over about 1.07 billion items. Tests rarely use those, so the bug hides for years. `low + (high - low) / 2` never exceeds `high`.

## Questions

> [!question]
> `Array.BinarySearch` returns -5. What does it mean, and how do you use it?

> [!answer]-
> Not found. `~(-5)` = 4 is the index of the first larger item: insert there to keep the array sorted.

> [!question]
> Why does `BinarySearch` return `~index` and not `-index`?

> [!answer]-
> `~0` is -1, so "would go at index 0" is still negative. `-0` is 0, which would look like "found at 0".

> [!question]
> `Array.BinarySearch([9, 1, 7, 3], 9)` returns -5. Why?

> [!answer]-
> The array is not sorted. The result is undefined: here "not found" for a value at index 0. No exception is thrown.

> [!question]
> Does `BinarySearch` on duplicates return the first match?

> [!answer]-
> Not necessarily. On seven 2s it returned 3.

> [!question]
> What does `(low + high) / 2` print for 2,000,000,000 and 2,100,000,000?

> [!answer]-
> -97483648. The sum overflows `int` and wraps; unchecked arithmetic throws nothing. Use `low + (high - low) / 2`.

## Sources

- [Array.BinarySearch](https://learn.microsoft.com/en-us/dotnet/api/system.array.binarysearch) (bitwise complement of the next larger index or of `Length`; must be sorted; non-sorted input "can be incorrect"; duplicates; $O(\log n)$)
- [List&lt;T&gt;.BinarySearch](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.list-1.binarysearch) (same contract; `~` gives the insertion point; must be sorted by the same comparer)
- [Bitwise and shift operators](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/bitwise-and-shift-operators) (`~`, bitwise complement operator)
- [Arithmetic operators: integer arithmetic overflow](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/arithmetic-operators#integer-arithmetic-overflow) (unchecked by default, result wraps)
- All output above is real: .NET SDK 10.0.115, Linux x64.
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Searching algorithms", p. 680.
