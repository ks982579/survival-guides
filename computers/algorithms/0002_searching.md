# Searching

Linear search and binary search: preconditions, trace, complexity. Notation: [complexity and Big O](0000_complexity_big_o.md). Code: [C#](c_sharp/0001_searching.md).

## Summary

| | Precondition | Best | Worst | Auxiliary space |
|---|---|---|---|---|
| Linear search | None | $O(1)$ | $O(n)$ | $O(1)$ |
| Binary search, loop | Sorted, random access by index | $O(1)$ | $O(\log n)$ | $O(1)$ |
| Binary search, recursive | Same | $O(1)$ | $O(\log n)$ | $O(\log n)$ stack |
| Hash table lookup | A hash table built first | $O(1)$ | $O(n)$ | See [hash tables](0004_hash_tables.md) |

## Linear search

Check each item in turn until found or the end.

```
for i = 0 .. n - 1
    if a[i] == target: return i
return not found
```

- Works on anything you can walk: unsorted arrays, linked lists, streams.
- Worst case: target last or absent, $n$ checks.
- Faster than sorting first when you search only once. Sorting costs $O(n \log n)$; one linear search costs $O(n)$.

## Binary search

Keep a range `[low, high]` that must contain the target if it exists. Compare with the middle item and drop the half that cannot hold it.

```
low = 0, high = n - 1
while low <= high
    mid = low + (high - low) / 2     // not (low + high) / 2: see below
    if a[mid] == target: return mid
    if a[mid] < target: low = mid + 1
    else:               high = mid - 1
return not found; low is the insertion point
```

### Trace

`a = [1, 3, 4, 7, 9, 11, 15, 20]` (indexes 0–7).

Search 11:

| Step | low | high | mid | a[mid] | Action |
|---|---|---|---|---|---|
| 1 | 0 | 7 | 3 | 7 | 7 < 11: low = 4 |
| 2 | 4 | 7 | 5 | 11 | Found at 5 |

Search 8 (absent):

| Step | low | high | mid | a[mid] | Action |
|---|---|---|---|---|---|
| 1 | 0 | 7 | 3 | 7 | 7 < 8: low = 4 |
| 2 | 4 | 7 | 5 | 11 | 11 > 8: high = 4 |
| 3 | 4 | 4 | 4 | 9 | 9 > 8: high = 3 |
| end | 4 | 3 | | | low > high: not found |

When the loop ends, `low` is where 8 would go to keep the array sorted (index 4, before 9). Libraries often return this insertion point.

### Complexity

- Each step halves the range: at most $\lfloor \log_2 n \rfloor + 1$ steps. For $n = 8$: 4 steps at most.
- Best case $O(1)$: the first middle is the target.
- No comparison-based search in a sorted array does better than $\Omega(\log n)$ in the worst case (decision tree, MIT lecture 4). Binary search is optimal in that model.

### Preconditions and pitfalls

| Pitfall | What happens |
|---|---|
| Array not sorted | Wrong answer, no error. It can report "not found" for an item that is there |
| Sorted with a different order (comparer) than the search uses | Same: wrong answer |
| Duplicates | Returns **some** matching index, not necessarily the first |
| `mid = (low + high) / 2` | `low + high` can overflow a fixed-size integer on very large arrays. Use `low + (high - low) / 2`. Java's library had this bug for over nine years |
| Linked list | No random access: reaching the middle costs $O(n)$. Binary search needs index access |
| Off by one | `while low <= high`, and `mid ± 1` on update. `low = mid` can loop forever |

## Which search

| Situation | Use |
|---|---|
| Unsorted, search once | Linear search |
| Sorted array, many searches | Binary search |
| Many lookups by key, no order needed | Hash table: $O(1)$ average |
| Need "nearest" or "range" queries | Sorted array + binary search (insertion point), or a balanced tree |

## Questions

> [!question]
> What are binary search's preconditions?

> [!answer]-
> The data is sorted by the same order the search uses, and it supports index access (an array, not a linked list).

> [!question]
> Binary search on an unsorted array: what happens?

> [!answer]-
> It returns a wrong answer without any error. It can say "not found" for an item that is present.

> [!question]
> Why `mid = low + (high - low) / 2` instead of `(low + high) / 2`?

> [!answer]-
> `low + high` can overflow a fixed-size integer for large indexes. `high - low` cannot, since both are valid indexes and `low <= high`.

> [!question]
> Searching for 8 in `[1, 3, 4, 7, 9, 11, 15, 20]` ends with `low = 4`. What does 4 mean?

> [!answer]-
> The insertion point: inserting 8 at index 4 (before 9) keeps the array sorted.

> [!question]
> At most how many steps does binary search take on 8 items?

> [!answer]-
> $\lfloor \log_2 8 \rfloor + 1 = 4$.

> [!question]
> When is linear search the better choice?

> [!answer]-
> Unsorted data searched only once, since sorting first costs $O(n \log n)$. Also for structures without index access, such as linked lists.

## Sources

- MIT 6.006 Spring 2020, [Lecture 3](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec3/) (sorted array, binary search $O(\log n)$), [Lecture 4](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec4/) (comparison search lower bound $\Omega(\log n)$)
- [Binary search](https://en.wikipedia.org/wiki/Binary_search), Wikipedia (works on sorted arrays; $\lfloor \log_2 n \rfloor + 1$ iterations worst case; $O(1)$ space iterative; midpoint overflow and Java library bug)
- [Array.BinarySearch](https://learn.microsoft.com/en-us/dotnet/api/system.array.binarysearch) (unsorted input gives incorrect results; duplicates return any one)
- Trace generated by a script that runs exactly the pseudocode above.
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Searching algorithms", p. 680. Complexities correct. It does not state the "sorted by the same comparer" condition or the duplicate and overflow pitfalls.
