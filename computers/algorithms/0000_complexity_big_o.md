# Complexity and Big O

How cost grows with input size: Big O, Ω and Θ, the common classes, time vs space, best/average/worst case, and amortized cost. Algorithm pages: [sorting](0001_sorting.md), [searching](0002_searching.md), [graph and tree traversal](0003_graph_and_tree_traversal.md), [hash tables](0004_hash_tables.md). Implementations per language: [C#](c_sharp/0000_sorting.md).

## Why count steps, not seconds

Seconds depend on the machine. Count fixed-time operations instead, as a function of input size $n$. Then drop constant factors and lower-order terms: $3n^2 + 5n + 7$ grows like $n^2$.

$n$ is not always the item count. A graph's input size is $|V| + |E|$ (vertices plus edges).

## O, Ω, Θ

| Notation | Bound | $g(n)$ is in it when (for some constant $c > 0$ and all $n \ge n_0$) |
|---|---|---|
| $O(f(n))$ | Upper | $g(n) \le c \cdot f(n)$ |
| $\Omega(f(n))$ | Lower | $c \cdot f(n) \le g(n)$ |
| $\Theta(f(n))$ | Tight | Both: $g(n)$ is $O(f(n))$ and $\Omega(f(n))$ |

- Big O is an upper bound on a **function**. It says nothing about which case. "Worst case is $O(n^2)$" and "best case is $O(n)$" are both valid sentences.
- An upper bound need not be tight. Binary search is $O(n)$ too, just not usefully. Say $\Theta$ when you mean "exactly this growth".
- Ω is not "best case". It is a lower bound on whichever function you are describing. Example: any comparison-based search in a sorted array needs $\Omega(\log n)$ comparisons in the worst case.
- Writing $g(n) = O(f(n))$ is convention. It means $g(n) \in O(f(n))$, set membership.

## Common classes

| Class | Name | Example |
|---|---|---|
| $O(1)$ | Constant | Read an array element by index |
| $O(\log n)$ | Logarithmic | Binary search in a sorted array |
| $O(n)$ | Linear | Linear search in an unsorted array |
| $O(n \log n)$ | Linearithmic (log-linear) | Merge sort; heapsort |
| $O(n^2)$ | Quadratic | Bubble sort (worst and average case) |
| $O(n^c)$ | Polynomial | Any fixed power $c$ |
| $2^{\Theta(n)}$ | Exponential | Naive recursive Fibonacci |

Naive recursive Fibonacci (`fib(n) = fib(n-1) + fib(n-2)`) is exponential. It is not exactly "doubles per extra element". The call count grows by a factor near $\varphi \approx 1.618$ per step (counted: 2,692,537 calls for `fib(30)`, ratio to `fib(29)` 1.618). MIT bounds it as $\Omega(2^{n/2})$; it is also $O(2^n)$.

Growth, with $\log$ base 2 (computed):

| $n$ | $\log_2 n$ | $n \log_2 n$ | $n^2$ | $2^n$ |
|---|---|---|---|---|
| 1 | 0 | 0 | 1 | 2 |
| 2 | 1 | 2 | 4 | 4 |
| 5 | 2.32 | 11.61 | 25 | 32 |
| 20 | 4.32 | 86.44 | 400 | 1,048,576 |
| 50 | 5.64 | 282.19 | 2,500 | 1,125,899,906,842,624 |

The log base does not matter inside Big O: $\log_a n = \log_b n / \log_b a$, a constant factor. It matters only when you print numbers. In algorithms, $\log$ usually means $\log_2$.

At $n = 1000$, one operation per nanosecond (MIT lecture 1): $\log n \approx 10$ ns, $n$ = 1 µs, $n \log n \approx 10$ µs, $n^2$ = 1 ms, $2^n \approx 10^{281}$ millennia.

## Time and space

- **Time complexity**: operations as a function of $n$.
- **Space complexity**: extra memory as a function of $n$. Usually means **auxiliary** space: memory beyond the input.
- Recursion uses space: each pending call holds a stack frame. Recursion depth $d$ costs $O(d)$ stack space.

| Algorithm | Time (worst) | Auxiliary space |
|---|---|---|
| Binary search, loop | $O(\log n)$ | $O(1)$ |
| Binary search, recursive | $O(\log n)$ | $O(\log n)$ stack |
| Merge sort on an array | $O(n \log n)$ | $O(n)$ |
| Bubble sort | $O(n^2)$ | $O(1)$ |

**In place**: a sort is in place if it uses $O(1)$ extra space (MIT's definition). Some texts also count quick sort's $O(\log n)$ stack as "in place".

## Best, average, worst case

The same algorithm can cost different amounts on different inputs of size $n$.

| Case | Meaning | Linear search for $x$ in $n$ items |
|---|---|---|
| Best | Cheapest input of size $n$ | $x$ is first: $O(1)$ |
| Worst | Most expensive input of size $n$ | $x$ is last or absent: $\Theta(n)$ |
| Average | Expected cost over some input distribution | $x$ present, every position equally likely: about $n/2$ checks, $\Theta(n)$ |

Average case needs an assumption (e.g. "all orders equally likely"). State it.

## Amortized cost

An operation has amortized cost $T(n)$ if any sequence of $k$ operations costs at most $k \cdot T(n)$. A single operation may still be expensive.

Example: append to a dynamic array. When full, allocate a bigger array (say double) and copy everything. One append can cost $\Theta(n)$. But copies are rare:

| Append # | Capacity before | Copies |
|---|---|---|
| 1 | 1 | 0 |
| 2 | 1 → 2 | 1 |
| 3 | 2 → 4 | 2 |
| 4 | 4 | 0 |
| 5 | 4 → 8 | 4 |
| 6–8 | 8 | 0 |

8 appends, 7 copies. In general fewer than $n$ copies for $n$ appends, so append is $\Theta(1)$ **amortized**. Any constant growth factor works; Python lists grow by about one eighth (MIT recitation 2).

Amortized is not average case. Amortized is a guarantee over a sequence, for every input. Average case is an expectation over random inputs.

## Questions

> [!question]
> "Big O describes the worst case." What is wrong with this?

> [!answer]-
> Big O is an upper bound on a function. You can give a Big O for the best, average or worst case. Worst case is just the most common use.

> [!question]
> What does $\Theta$ add over $O$?

> [!answer]-
> A lower bound as well. $\Theta(f(n))$ means both $O(f(n))$ and $\Omega(f(n))$: a tight bound.

> [!question]
> Why does the log base not matter in $O(\log n)$?

> [!answer]-
> Logs in different bases differ by a constant factor, $\log_a n = \log_b n / \log_b a$. Big O ignores constant factors.

> [!question]
> Dynamic array append sometimes copies the whole array. Why is it still $O(1)$?

> [!answer]-
> Amortized. Capacity grows by a constant factor, so copies are rare: fewer than $n$ copies over $n$ appends. Any sequence of $n$ appends costs $O(n)$.

> [!question]
> Amortized vs average case?

> [!answer]-
> Amortized: a guarantee for every sequence of operations. Average case: expected cost over an assumed input distribution.

> [!question]
> What space does recursive binary search use, and why?

> [!answer]-
> $O(\log n)$: one stack frame per halving. The loop version uses $O(1)$.

## Sources

- MIT 6.006 Spring 2020, [Lecture 1 notes](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec1/) (upper, lower, tight bounds; growth table at $n = 1000$), [Recitation 1](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_r01/) (formal O, Ω, Θ; input size $|V| + |E|$), [Lecture 2](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec2/) and [Recitation 2](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_r02/) (amortized cost, dynamic arrays, Python growth), [Lecture 3](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec3/) (in place = $O(1)$ extra space), [Lecture 4](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec4/) (comparison search $\Omega(\log n)$), [Lecture 15](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec15/) (naive Fibonacci $\Omega(2^{n/2})$)
- [Big O notation](https://en.wikipedia.org/wiki/Big_O_notation), Wikipedia (only an upper bound; log base equivalent up to a constant)
- Course outline: [basic_algo.md](basic_algo.md)
- Price (2025), *Tools and Skills for .NET 10*, ch. 13, "Big O notation", Tables 13.1–13.2, pp. 490–491. Corrections: Table 13.2 uses $\log_{10}$ (0.3, 0.7, 1.3, 1.7) while CS uses $\log_2$; $\log 1 = 0$, not "-"; $2^{50}$ ends in ...624, not ...620. "Upper bound ... in the worst-case scenario" ties Big O to one case; Ω as "minimum time for any input" confuses lower bound with best case. Values above recomputed.
