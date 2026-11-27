# Sorting

Bubble sort, merge sort and quick sort: idea, trace, complexity, stability, space. Notation: [complexity and Big O](0000_complexity_big_o.md). Code: [C#](c_sharp/0000_sorting.md).

## Summary

| | Best | Average | Worst | Auxiliary space | Stable | In place |
|---|---|---|---|---|---|---|
| Bubble sort (with early exit) | $O(n)$ | $O(n^2)$ | $O(n^2)$ | $O(1)$ | Yes | Yes |
| Merge sort (arrays) | $O(n \log n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ | Yes | No |
| Quick sort | $O(n \log n)$ | $O(n \log n)$ | $O(n^2)$ | $O(\log n)$ to $O(n)$ stack | No | Yes, except the stack |

- **Stable**: equal keys keep their input order. Matters when sorting records by one field after another.
- **In place**: $O(1)$ extra space.
- No comparison sort beats $\Omega(n \log n)$ comparisons in the worst case (decision-tree argument, MIT lecture 5).

All traces below sort the same 6 items. `5a` and `5b` are equal keys; the letter only tracks input order.

Input: `[5a, 2, 9, 6, 5b, 1]`

## Bubble sort

Idea: walk the array, swap each adjacent pair that is out of order. After pass $k$, the $k$ largest items are at the end. Stop when a pass makes no swap.

```
repeat
    swapped = false
    for i = 0 .. n - 2 - pass
        if a[i] > a[i + 1]           // strict >: equal items never swap, so stable
            swap a[i], a[i + 1]
            swapped = true
until not swapped
```

| Pass | Array after pass | Swaps |
|---|---|---|
| 1 | `[2, 5a, 6, 5b, 1, 9]` | 4 |
| 2 | `[2, 5a, 5b, 1, 6, 9]` | 2 |
| 3 | `[2, 5a, 1, 5b, 6, 9]` | 1 |
| 4 | `[2, 1, 5a, 5b, 6, 9]` | 1 |
| 5 | `[1, 2, 5a, 5b, 6, 9]` | 1 |

- Up to $n - 1$ passes of up to $n - 1$ comparisons: $O(n^2)$.
- Already sorted: one pass, no swaps, stop: $O(n)$. Only with the `swapped` flag.
- Stable, in place. Used for teaching, rarely in practice.

## Merge sort

Idea: split in half, sort each half recursively, merge the two sorted halves with two pointers ("two-finger" merge).

```
mergeSort(a):
    if length(a) <= 1: return a
    left  = mergeSort(first half)
    right = mergeSort(second half)
    return merge(left, right)        // take from left on ties: stable
```

| Step | Merge | Result |
|---|---|---|
| 1 | `[2]` + `[9]` | `[2, 9]` |
| 2 | `[5a]` + `[2, 9]` | `[2, 5a, 9]` |
| 3 | `[5b]` + `[1]` | `[1, 5b]` |
| 4 | `[6]` + `[1, 5b]` | `[1, 5b, 6]` |
| 5 | `[2, 5a, 9]` + `[1, 5b, 6]` | `[1, 2, 5a, 5b, 6, 9]` |

- Recurrence $T(n) = 2T(n/2) + \Theta(n)$: $\log_2 n$ levels, $\Theta(n)$ merge work per level, so $\Theta(n \log n)$ in every case.
- Merging into a new array needs $O(n)$ extra space. Not in place on arrays.
- Stable: on a tie, the merge takes the left item first.

## Quick sort

Idea: pick a pivot. Partition: items $\le$ pivot to the left, larger to the right. The pivot is now in its final place. Recurse on both sides.

Lomuto partition, last item as pivot:

```
partition(a, low, high):
    pivot = a[high]
    boundary = low
    for scan = low .. high - 1
        if a[scan] <= pivot
            swap a[boundary], a[scan]
            boundary = boundary + 1
    swap a[boundary], a[high]
    return boundary                  // pivot's final index
```

| Range | Pivot | Array after partition | Pivot lands at |
|---|---|---|---|
| 0..5 | 1 | `[1, 2, 9, 6, 5b, 5a]` | 0 |
| 1..5 | 5a | `[1, 2, 5b, 5a, 9, 6]` | 3 |
| 1..2 | 5b | `[1, 2, 5b, 5a, 9, 6]` | 2 |
| 4..5 | 6 | `[1, 2, 5b, 5a, 6, 9]` | 4 |

Result `[1, 2, 5b, 5a, 6, 9]`: `5b` now comes before `5a`. The first swap moved `5a` from the front to the end in one jump. **Not stable.**

| Case | When | Cost |
|---|---|---|
| Best/average | Pivots split roughly in half: about $\log n$ levels | $O(n \log n)$ |
| Worst | Pivot is always the smallest or largest: $n$ levels | $O(n^2)$ |

The worst case depends on the **pivot rule**, not just the input. With first- or last-item pivots, already sorted (or reverse sorted) input hits it. Fixes:
- Random pivot, or median-of-three (first, middle, last).
- Recurse into the smaller side, loop on the larger: stack depth stays $O(\log n)$. Without this, worst-case stack depth is $O(n)$, which can overflow the call stack.
- Introsort: quick sort that switches to heapsort when recursion gets too deep, and to insertion sort for small ranges. Worst case $O(n \log n)$. .NET's `Array.Sort` uses it (see the [C# page](c_sharp/0000_sorting.md)).

## Pick one

| Need | Use |
|---|---|
| Just sort | The language's built-in sort |
| Stable result | Merge sort, or a built-in stable sort |
| Little extra memory | Quick sort / introsort, heapsort |
| Guaranteed $O(n \log n)$ | Merge sort, heapsort, introsort. Not plain quick sort |
| Teaching | Bubble sort |

## Questions

> [!question]
> Why is bubble sort's best case $O(n)$, and what does it need?

> [!answer]-
> On sorted input, one pass makes no swaps and it stops. It needs the `swapped` flag; without it, all passes run: $O(n^2)$.

> [!question]
> Why is merge sort $O(n \log n)$ in every case?

> [!answer]-
> It always halves: $\log_2 n$ levels, and merging costs $\Theta(n)$ per level. The split does not depend on the values.

> [!question]
> Why is merge sort stable, and what does it cost in space?

> [!answer]-
> On a tie the merge takes the left item first, so equal keys keep input order. It needs $O(n)$ extra space on arrays.

> [!question]
> When does quick sort hit $O(n^2)$?

> [!answer]-
> When every pivot is the smallest or largest item, so each partition removes only one item. With a first- or last-item pivot, sorted input does this.

> [!question]
> How do you keep quick sort's stack depth at $O(\log n)$?

> [!answer]-
> Recurse into the smaller partition and loop on the larger one.

> [!question]
> Is quick sort stable? Give the evidence from the trace.

> [!answer]-
> No. On `[5a, 2, 9, 6, 5b, 1]` the first partition swaps `5a` to the end, and the result has `5b` before `5a`.

## Sources

- MIT 6.006 Spring 2020, [Lecture 3: Sorting](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec3/) (merge sort, two-finger merge, $T(n) = 2T(n/2) + \Theta(n)$, in place), [Lecture 5: Linear Sorting](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec5/) (comparison sort lower bound)
- [Bubble sort](https://en.wikipedia.org/wiki/Bubble_sort), Wikipedia (stable, $O(1)$ auxiliary, $O(n)$ on sorted input, "primarily an educational tool")
- [Merge sort](https://en.wikipedia.org/wiki/Merge_sort), Wikipedia (most implementations stable, $O(n)$ auxiliary on arrays)
- [Quicksort](https://en.wikipedia.org/wiki/Quicksort), Wikipedia (not stable, Lomuto partition, sorted input worst case, random/median pivot, smaller-side-first $O(\log n)$ space, introsort)
- Traces generated by a script that runs exactly the pseudocode above.
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Sorting algorithms", p. 680. Correct on the complexities. Loose: quick sort's $O(n^2)$ on sorted input holds only for first/last-item pivots, as the book's "without randomization" hints. It does not mention stability.
