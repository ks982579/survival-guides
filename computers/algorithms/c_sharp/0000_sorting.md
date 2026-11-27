# Sorting in C#

How it works: [Sorting](../0001_sorting.md).

.NET's built-in sorts first, then bubble, merge and quick sort by hand, then the recursion pitfall.

## Built-ins

| Call | Changes the source? | Algorithm | Stable | Cost |
|---|---|---|---|---|
| `Array.Sort(array)` | Yes, in place | Introsort | No | $O(n \log n)$ |
| `list.Sort()` (`List<T>`) | Yes, in place | Introsort | No | $O(n \log n)$ |
| `source.Order()`, `source.OrderBy(key)` (LINQ) | No: returns a new sorted sequence | Not documented | **Yes** | Deferred: sorts when enumerated |

Introsort, per the docs: insertion sort for partitions of 16 items or fewer; heapsort once the number of partitions exceeds $2 \log n$; otherwise quicksort. So `Array.Sort` never hits quick sort's $O(n^2)$.

```csharp
int[] numbers = [5, 2, 9, 6, 5, 1];
Array.Sort(numbers);
Console.WriteLine(string.Join(", ", numbers)); // 1, 2, 5, 5, 6, 9

List<string> names = ["Pear", "fig", "Apple"];
names.Sort();                                  // default comparer: culture-sensitive
Console.WriteLine(string.Join(", ", names));   // Apple, fig, Pear  (run under en-US)
names.Sort(StringComparer.Ordinal);            // by char code: uppercase first
Console.WriteLine(string.Join(", ", names));   // Apple, Pear, fig
names.Sort((x, y) => x.Length.CompareTo(y.Length)); // Comparison<T> lambda
Console.WriteLine(string.Join(", ", names));   // fig, Pear, Apple

int[] source = [5, 2, 9];
int[] sortedCopy = source.Order().ToArray();
Console.WriteLine($"{string.Join(", ", source)} | {string.Join(", ", sortedCopy)}"); // 5, 2, 9 | 2, 5, 9
```

- A comparison returns negative (x first), zero (equal), or positive (y first). `a.CompareTo(b)` does this for built-in types.
- `Order()` (.NET 7+), `OrderBy`, `ThenBy`: see [LINQ](../../languages/c_sharp/standard_library/0002_linq.md).

### Stability, shown

20 items with key 0 or 1, ids 0–19. Sort by key and list the ids with key 0:

```csharp
Item[] items = Enumerable.Range(0, 20).Select(i => new Item(i % 2, i)).ToArray();
Item[] arraySorted = (Item[])items.Clone();
Array.Sort(arraySorted, (a, b) => a.Key.CompareTo(b.Key));
Console.WriteLine("Array.Sort: " + string.Join(" ", arraySorted.Where(x => x.Key == 0).Select(x => x.Id)));
Console.WriteLine("OrderBy:    " + string.Join(" ", items.OrderBy(x => x.Key).Where(x => x.Key == 0).Select(x => x.Id)));

Item[] small = items.Take(16).ToArray();
Array.Sort(small, (a, b) => a.Key.CompareTo(b.Key));
Console.WriteLine("16 items:   " + string.Join(" ", small.Where(x => x.Key == 0).Select(x => x.Id)));

record Item(int Key, int Id);
// Array.Sort: 0 2 16 4 6 14 8 18 10 12
// OrderBy:    0 2 4 6 8 10 12 14 16 18
// 16 items:   0 2 4 6 8 10 12 14
```

- `Array.Sort` scrambled equal keys. `OrderBy` kept input order.
- At 16 items `Array.Sort` happened to keep order: that size uses insertion sort. Do not rely on it. The docs only promise "unstable".
- Need a stable in-place sort? Add a tie-breaker to the comparison (e.g. the original index), or use `OrderBy(...).ToArray()`.

## By hand

Same input for all three: `[5, 2, 9, 6, 5, 1]`.

```csharp
int[] input = [5, 2, 9, 6, 5, 1];

int[] bubble = (int[])input.Clone();
Sorts.BubbleSort(bubble);
Console.WriteLine($"Bubble: {string.Join(", ", bubble)}"); // Bubble: 1, 2, 5, 5, 6, 9

int[] merged = Sorts.MergeSort(input);
Console.WriteLine($"Merge:  {string.Join(", ", merged)}"); // Merge:  1, 2, 5, 5, 6, 9

int[] quick = (int[])input.Clone();
Sorts.QuickSort(quick, 0, quick.Length - 1);
Console.WriteLine($"Quick:  {string.Join(", ", quick)}"); // Quick:  1, 2, 5, 5, 6, 9
Console.WriteLine($"Input:  {string.Join(", ", input)}"); // Input:  5, 2, 9, 6, 5, 1

static class Sorts
{
    public static void BubbleSort(int[] items)
    {
        for (int pass = 0; pass < items.Length - 1; pass++)
        {
            bool swapped = false;
            for (int i = 0; i < items.Length - 1 - pass; i++)
            {
                if (items[i] > items[i + 1]) // > not >=: equal items never swap, so the sort is stable
                {
                    (items[i], items[i + 1]) = (items[i + 1], items[i]);
                    swapped = true;
                }
            }
            if (!swapped) return; // already sorted: best case O(n)
        }
    }

    public static int[] MergeSort(int[] items)
    {
        if (items.Length <= 1) return items;
        int middle = items.Length / 2;
        int[] left = MergeSort(items[..middle]);
        int[] right = MergeSort(items[middle..]);
        return Merge(left, right);
    }

    private static int[] Merge(int[] left, int[] right)
    {
        int[] result = new int[left.Length + right.Length];
        int l = 0, r = 0, k = 0;
        while (l < left.Length && r < right.Length)
        {
            result[k++] = left[l] <= right[r] ? left[l++] : right[r++]; // <= takes left on ties: stable
        }
        while (l < left.Length) result[k++] = left[l++];
        while (r < right.Length) result[k++] = right[r++];
        return result;
    }

    public static void QuickSort(int[] items, int low, int high)
    {
        if (low >= high) return;
        int pivotIndex = Partition(items, low, high);
        QuickSort(items, low, pivotIndex - 1);
        QuickSort(items, pivotIndex + 1, high);
    }

    // Lomuto partition, last element as pivot
    private static int Partition(int[] items, int low, int high)
    {
        int pivot = items[high];
        int boundary = low;
        for (int scan = low; scan < high; scan++)
        {
            if (items[scan] <= pivot)
            {
                (items[boundary], items[scan]) = (items[scan], items[boundary]);
                boundary++;
            }
        }
        (items[boundary], items[high]) = (items[high], items[boundary]);
        return boundary;
    }
}
```

| C# detail | What it does |
|---|---|
| `(a, b) = (b, a)` | Swap with tuple deconstruction, no temp variable |
| `items[..middle]`, `items[middle..]` | Range operator on an array: **copies** into a new array. Simple, but allocates at every level |
| `MergeSort(input)` | Returns a new array; `input` is unchanged. Bubble and quick sort change the array passed in, hence the `Clone()` |

## Recursion pitfall: naive quick sort on sorted input

Last-item pivot on sorted input: every partition peels off one item, so recursion depth is $n$. Each level is a stack frame. Test: 50,000 items, sorted on `new Thread(..., maxStackSize: 1024 * 1024)` (a 1 MB stack), `dotnet run` (Debug build by default), Linux x64. `NaiveSort` is `QuickSort` above plus a depth counter.

| Input | Version | Result |
|---|---|---|
| 50,000 random ints | Naive (above) | Sorted. Max depth 39 (one run; varies) |
| 50,000 already sorted | Naive | `Stack overflow.` then a repeated `at Quick.NaiveSort(...)` trace; process exit code 134 |
| 50,000 already sorted | Random pivot, recurse into smaller side, loop on larger | Sorted. Max depth 10 |

The safe version's loop:

```csharp
public static void SafeSort(int[] items, int low, int high, int depth)
{
    while (low < high)
    {
        MaxDepth = Math.Max(MaxDepth, depth);
        int randomIndex = Random.Shared.Next(low, high + 1);
        (items[randomIndex], items[high]) = (items[high], items[randomIndex]);
        int p = Partition(items, low, high);
        if (p - low < high - p)
        {
            SafeSort(items, low, p - 1, depth + 1);
            low = p + 1;
        }
        else
        {
            SafeSort(items, p + 1, high, depth + 1);
            high = p - 1;
        }
    }
}
```

- `StackOverflowException` cannot be caught. The process dies.
- Default stack sizes and measured call depths: [stack size table](../../languages/c_sharp/language/0013_value_types_and_nullability.md) ("Stack size" section).
- In real code, call `Array.Sort`. Introsort caps depth and falls back to heapsort.

## Questions

> [!question]
> Is `Array.Sort` stable? What is?

> [!answer]-
> No. It is introsort and documented as unstable. LINQ `OrderBy`/`Order` is stable.

> [!question]
> Why does a 16-item `Array.Sort` seem stable?

> [!answer]-
> Partitions of 16 items or fewer use insertion sort, which kept order in the test. The docs only promise unstable, so do not rely on it.

> [!question]
> `Array.Sort` vs `source.Order()`: which changes the source?

> [!answer]-
> `Array.Sort` sorts in place. `Order()` returns a new sorted sequence and leaves the source alone; it runs when enumerated.

> [!question]
> Why did naive quick sort crash on 50,000 sorted items but not on random ones?

> [!answer]-
> Last-item pivot on sorted input gives recursion depth $n$, overflowing the 1 MB stack. Random input gave depth 39.

> [!question]
> Can you catch the stack overflow?

> [!answer]-
> No. `StackOverflowException` cannot be caught; the process exits (code 134 here).

> [!question]
> What does `items[..middle]` cost in the merge sort?

> [!answer]-
> It copies that part of the array into a new array, an allocation at every recursion level.

## Sources

- [Array.Sort](https://learn.microsoft.com/en-us/dotnet/api/system.array.sort) (introsort: insertion sort ≤ 16, heapsort past $2 \log n$ partitions, quicksort otherwise; unstable; $O(n \log n)$)
- [List&lt;T&gt;.Sort](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.list-1.sort) (same algorithm, unstable)
- [Enumerable.OrderBy](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.orderby) (stable sort, deferred execution)
- [StackOverflowException](https://learn.microsoft.com/en-us/dotnet/api/system.stackoverflowexception) (cannot be caught with `try`/`catch`; process terminated by default)
- All output above is real: .NET SDK 10.0.115, Linux x64.
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Sorting algorithms" and "Recursive algorithms", pp. 680–681. "Recursion ... you can often run out of memory": specifically call-stack space, not heap memory.
