# Graph and Tree Traversal

Binary tree traversals (pre-, in-, post-, level-order), breadth-first search (BFS), depth-first search (DFS), and Dijkstra's shortest paths. Notation: [complexity and Big O](0000_complexity_big_o.md). Code: [C#](c_sharp/0002_graph_and_tree_traversal.md).

## Summary

| Algorithm | Uses | Time | Gives |
|---|---|---|---|
| Pre/in/post-order | Recursion (call stack) | $O(n)$ | Every node once |
| Level-order | Queue | $O(n)$ | Nodes by depth |
| BFS | Queue | $O(\lvert V \rvert + \lvert E \rvert)$ | Shortest paths by **edge count** |
| DFS | Stack or recursion | $O(\lvert V \rvert + \lvert E \rvert)$ | Reachability; not shortest paths |
| Dijkstra, binary heap | Priority queue | $O(\lvert E \rvert \log \lvert V \rvert)$ | Shortest paths by **weight**, weights $\ge 0$ |

A tree is a graph with no cycles. Started at the root, BFS visits a tree in level-order and DFS in pre-order.

## Tree traversals

```mermaid
graph TD
    F --> B
    F --> G
    B --> A
    B --> D
    D --> C
    D --> E
    G --> I
```

`G` has only a right child, `I`.

| Order | Rule | Result |
|---|---|---|
| Pre-order | Node, left, right | F B A D C E G I |
| In-order | Left, node, right | A B C D E F G I |
| Post-order | Left, right, node | A C E D B I G F |
| Level-order | Depth 0, then 1, then 2... (queue) | F B G A D I C E |

- In-order on a binary **search** tree gives keys in sorted order. This tree is one, so in-order is A–I sorted.
- Pre-order: copy a tree (parent created before children); prefix expressions. Post-order: delete a tree (children freed before parent); postfix expressions.
- Recursive traversals use stack space proportional to the tree's height. Level-order uses queue space proportional to the widest level.

Level-order trace:

| Visit | Queue after (front first) |
|---|---|
| F | B G |
| B | G A D |
| G | A D I |
| A | D I |
| D | I C E |
| I | C E |
| C | E |
| E | (empty) |

## Graphs for BFS and DFS

Undirected, neighbours listed in alphabetical order:

```mermaid
graph LR
    A --- B
    A --- C
    B --- D
    B --- E
    C --- F
    E --- F
```

## BFS: breadth-first search

Visit all vertices at distance 1, then distance 2, and so on. A **queue** (first in, first out) keeps that order.

```
mark s as seen; enqueue s
while queue not empty
    v = dequeue
    for each neighbour w of v
        if w not seen: mark w seen; enqueue w     // mark on enqueue, so no vertex is queued twice
```

From A:

| Visit | Enqueue | Queue after |
|---|---|---|
| A | B, C | B C |
| B | D, E | C D E |
| C | F | D E F |
| D | | E F |
| E | | F |
| F | | (empty) |

Order: A B C D E F. Distances in edges: A 0; B, C 1; D, E, F 2. On an unweighted graph BFS gives shortest paths.

## DFS: depth-first search

Follow one path as far as it goes, then back up to the last vertex with an unexplored neighbour. Recursion does this; so does an explicit **stack** (last in, first out).

```
visit(v):
    mark v seen
    for each neighbour w of v
        if w not seen: visit(w)
```

Explicit stack, neighbours pushed in reverse so the first neighbour comes off first (same order as the recursion):

| Pop | Push | Stack after (top last) |
|---|---|---|
| A | C, B | C B |
| B | E, D | C E D |
| D | | C E |
| E | F | C F |
| F | C | C C |
| C | | C |
| C (seen, skip) | | (empty) |

Order: A B D E F C. `C` was pushed twice: the stack version marks on pop, so it skips the stale copy.

- DFS does **not** give shortest paths. It reached C via A–B–E–F–C, four edges, though A–C is one.
- Uses: reachability, cycle detection, topological sort, connected components.
- Deep graphs: recursion depth can reach $\lvert V \rvert$. The explicit stack avoids call-stack overflow.

## Dijkstra: shortest paths with weights

BFS counts edges. With weights, process vertices in order of current best distance, using a **priority queue**. Requires every weight $\ge 0$.

```
d[s] = 0; d[v] = ∞ for every other v
while queue not empty
    u = remove vertex with the smallest d
    for each edge u → v with weight w
        if d[u] + w < d[v]: d[v] = d[u] + w     // relax the edge
```

Directed graph (MIT 6.006 lecture 13):

```mermaid
graph LR
    s -->|10| a
    s -->|3| c
    a -->|2| b
    a -->|1| c
    c -->|4| a
    c -->|8| b
    c -->|2| d
    b -->|7| d
    d -->|5| b
```

Each row shows $d$ when that vertex is removed (bold in MIT's table: the removed vertex's final value).

| Remove | s | a | b | c | d |
|---|---|---|---|---|---|
| s | 0 | ∞ | ∞ | ∞ | ∞ |
| c | | 10 | ∞ | **3** | ∞ |
| d | | 7 | 11 | | **5** |
| a | | **7** | 10 | | |
| b | | | **9** | | |
| Final | 0 | 7 | 9 | 3 | 5 |

- After `c`: a = min(10, 3 + 4) = 7, b = 3 + 8 = 11, d = 3 + 2 = 5.
- After `d`: b = min(11, 5 + 5) = 10. After `a`: b = min(10, 7 + 2) = 9.
- Once removed, a vertex's distance is final. That proof needs non-negative weights. For negative weights use Bellman-Ford.

| Priority queue | Dijkstra time |
|---|---|
| Array | $O(\lvert V \rvert^2)$: good for dense graphs |
| Binary heap | $O(\lvert E \rvert \log \lvert V \rvert)$: good for sparse graphs |
| Fibonacci heap | $O(\lvert E \rvert + \lvert V \rvert \log \lvert V \rvert)$: theory, rarely used |

## Questions

> [!question]
> Which traversal of a binary search tree gives sorted order?

> [!answer]-
> In-order: left subtree, node, right subtree.

> [!question]
> BFS uses a queue and DFS a stack. Why does that matter?

> [!answer]-
> The queue makes BFS finish all vertices at distance $k$ before any at $k + 1$. The stack makes DFS follow one path as deep as it goes before backing up.

> [!question]
> Does DFS find shortest paths?

> [!answer]-
> No. In the example it reached C by four edges (A–B–E–F–C) though A–C is one edge. BFS finds shortest paths in an unweighted graph.

> [!question]
> What are BFS and DFS's time complexity, and why?

> [!answer]-
> $O(\lvert V \rvert + \lvert E \rvert)$: each vertex is visited once and each edge checked a constant number of times.

> [!question]
> Why does Dijkstra need non-negative weights?

> [!answer]-
> It treats a removed vertex's distance as final. A negative edge found later could still shorten it. Use Bellman-Ford instead.

> [!question]
> In the Dijkstra trace, why does `b` end at 9, not 11?

> [!answer]-
> 11 came via c (3 + 8). Later relaxations found shorter paths: via d (5 + 5 = 10), then via a (7 + 2 = 9).

## Sources

- MIT 6.006 Spring 2020, [Lecture 6: Binary Trees](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec6/) (in-order traversal in $O(n)$), [Lecture 9: BFS](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec9/) (levels, $O(\lvert V \rvert + \lvert E \rvert)$, shortest paths), [Lecture 10: DFS](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec10/) (reachability, not shortest paths), [Lecture 13: Dijkstra](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec13/) (example graph and table, non-negative weights, running time by priority queue)
- [Tree traversal](https://en.wikipedia.org/wiki/Tree_traversal), Wikipedia (pre/in/post/level-order definitions; BST in-order is sorted; space by height or width; pre-order to copy, post-order to delete)
- BFS, DFS and level-order traces generated by a script that runs the pseudocode above; Dijkstra values match MIT's table and the [C# run](c_sharp/0002_graph_and_tree_traversal.md).
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Data structure algorithms", p. 681. Names the algorithms only; no claims to check.
