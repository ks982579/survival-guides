# Graph and Tree Traversal in C#

How it works: [Graph and tree traversal](../0003_graph_and_tree_traversal.md).

Same tree and graphs as the concept page. .NET has no built-in tree or graph type, so the shapes are hand-written; the queue, stack and priority queue are built in. `Queue<T>`, `Stack<T>`, `PriorityQueue<TElement,TPriority>` basics: [collections](../../languages/c_sharp/standard_library/0000_collections.md).

All snippets on this page are parts of one program, run together.

## Tree

```csharp
Node root = new("F",
    new("B", new("A"), new("D", new("C"), new("E"))),
    new("G", null, new("I")));

record Node(string Value, Node? Left = null, Node? Right = null);
```

`Node?` is a nullable reference: a missing child is `null`. Optional parameters (`= null`) keep leaf construction short: `new("A")`.

### Pre-, in-, post-order: recursion

```csharp
public static void PreOrder(Node? node, List<string> output)
{
    if (node is null) return;
    output.Add(node.Value);       // node first
    PreOrder(node.Left, output);
    PreOrder(node.Right, output);
}
```

`InOrder` moves `output.Add` between the two calls; `PostOrder` moves it after both.

```
Pre:   F B A D C E G I
In:    A B C D E F G I
Post:  A C E D B I G F
```

### Level-order: `Queue<T>`

```csharp
public static List<string> LevelOrder(Node root)
{
    List<string> output = [];
    Queue<Node> queue = new();
    queue.Enqueue(root);
    while (queue.TryDequeue(out Node? node))
    {
        output.Add(node.Value);
        if (node.Left is not null) queue.Enqueue(node.Left);
        if (node.Right is not null) queue.Enqueue(node.Right);
    }
    return output;
}
// Level: F B G A D I C E
```

`TryDequeue` returns `false` when empty, so it doubles as the loop condition. Inside the loop `node` is not null: `TryDequeue` is annotated `[MaybeNullWhen(false)]`, so the compiler gives no warning.

## Graph: adjacency list

```csharp
Dictionary<string, string[]> graph = new()
{
    ["A"] = ["B", "C"],
    ["B"] = ["A", "D", "E"],
    ["C"] = ["A", "F"],
    ["D"] = ["B"],
    ["E"] = ["B", "F"],
    ["F"] = ["C", "E"],
};
```

Undirected: each edge is listed at both ends.

### BFS: `Queue<T>` + `HashSet<T>`

```csharp
public static List<string> Bfs(Dictionary<string, string[]> graph, string start)
{
    List<string> order = [];
    HashSet<string> seen = [start];
    Queue<string> queue = new();
    queue.Enqueue(start);
    while (queue.TryDequeue(out string? vertex))
    {
        order.Add(vertex);
        foreach (string next in graph[vertex])
        {
            if (seen.Add(next)) queue.Enqueue(next); // mark on enqueue, so no vertex is queued twice
        }
    }
    return order;
}
// BFS:   A B C D E F
```

`HashSet<T>.Add` returns `false` if the item was already there: test and mark in one call.

### DFS: `Stack<T>`, and recursion

```csharp
public static List<string> Dfs(Dictionary<string, string[]> graph, string start)
{
    List<string> order = [];
    HashSet<string> seen = [];
    Stack<string> stack = new();
    stack.Push(start);
    while (stack.TryPop(out string? vertex))
    {
        if (!seen.Add(vertex)) continue;
        order.Add(vertex);
        // Push in reverse so the first neighbour is popped first, matching the recursive order
        for (int i = graph[vertex].Length - 1; i >= 0; i--)
        {
            if (!seen.Contains(graph[vertex][i])) stack.Push(graph[vertex][i]);
        }
    }
    return order;
}

public static void DfsRecursive(Dictionary<string, string[]> graph, string vertex, HashSet<string> seen, List<string> order)
{
    seen.Add(vertex);
    order.Add(vertex);
    foreach (string next in graph[vertex])
    {
        if (!seen.Contains(next)) DfsRecursive(graph, next, seen, order);
    }
}
// DFS:   A B D E F C
// DFS r: A B D E F C
```

| | `Dfs` (stack) | `DfsRecursive` |
|---|---|---|
| Marks seen | On pop (a vertex can be pushed twice) | On entry |
| Depth limit | Heap memory | Call stack: deep graphs can overflow. See [sorting, recursion pitfall](0000_sorting.md) |

## Dijkstra: `PriorityQueue<TElement,TPriority>`

```csharp
Dictionary<string, (string To, int Weight)[]> weighted = new()
{
    ["s"] = [("a", 10), ("c", 3)],
    ["a"] = [("b", 2), ("c", 1)],
    ["b"] = [("d", 7)],
    ["c"] = [("a", 4), ("b", 8), ("d", 2)],
    ["d"] = [("b", 5)],
};
Dictionary<string, int> distances = Graph.Dijkstra(weighted, "s");
Console.WriteLine(string.Join(" ", distances.OrderBy(d => d.Key).Select(d => $"{d.Key}={d.Value}")));
```

```csharp
public static Dictionary<string, int> Dijkstra(Dictionary<string, (string To, int Weight)[]> graph, string source)
{
    Dictionary<string, int> distance = new() { [source] = 0 };
    PriorityQueue<string, int> queue = new();
    queue.Enqueue(source, 0);
    while (queue.TryDequeue(out string? vertex, out int queuedDistance))
    {
        // No decrease-key in PriorityQueue: old entries stay queued, so skip stale ones
        if (queuedDistance > distance[vertex])
        {
            Console.WriteLine($"skip {vertex} {queuedDistance} (stale)");
            continue;
        }
        Console.WriteLine($"settle {vertex} {queuedDistance}");
        foreach (var (to, weight) in graph[vertex])
        {
            int candidate = queuedDistance + weight;
            if (!distance.TryGetValue(to, out int current) || candidate < current)
            {
                distance[to] = candidate;
                queue.Enqueue(to, candidate);
            }
        }
    }
    return distance;
}
```

Output:

```
settle s 0
settle c 3
settle d 5
settle a 7
settle b 9
skip b 10 (stale)
skip a 10 (stale)
skip b 11 (stale)
a=7 b=9 c=3 d=5 s=0
```

Same settle order and distances as MIT's table on the concept page.

- `PriorityQueue` is a min-heap with 4 children per node (a quaternary heap): lowest priority value out first. Enqueue sifts up and dequeue sifts down one root-to-leaf path: $O(\log n)$.
- It has no decrease-key. `Remove` (.NET 9+) scans the whole heap. So this version enqueues a vertex again with the better distance and skips the stale copy when it comes out ("lazy deletion"). The queue holds up to $O(\lvert E \rvert)$ entries, so time is $O(\lvert E \rvert \log \lvert E \rvert)$, which equals $O(\lvert E \rvert \log \lvert V \rvert)$ since $\lvert E \rvert \le \lvert V \rvert^2$.
- `"a"` is missing from `distance` until first reached: `TryGetValue` failing means "infinity".
- Dictionary order is not guaranteed, so the output is sorted by key with `OrderBy`.

## Questions

> [!question]
> Which .NET type gives BFS its order, and which gives DFS?

> [!answer]-
> BFS: `Queue<T>` (first in, first out). DFS: `Stack<T>` (last in, first out), or the call stack in the recursive version.

> [!question]
> How does `seen.Add(next)` both test and mark?

> [!answer]-
> `HashSet<T>.Add` returns `false` if the item was already present, `true` if it added it.

> [!question]
> `PriorityQueue` has no decrease-key. How does the Dijkstra here cope?

> [!answer]-
> It enqueues the vertex again with the shorter distance. When an older, larger entry is dequeued later, it is skipped as stale.

> [!question]
> Why does the stack-based `Dfs` check `seen` on pop, not only on push?

> [!answer]-
> A vertex can be pushed twice before it is visited (C was). The check on pop skips the second copy.

> [!question]
> Which DFS version can overflow the call stack on a deep graph?

> [!answer]-
> `DfsRecursive`: one stack frame per level. The `Stack<T>` version keeps its pending vertices on the heap.

## Sources

- [PriorityQueue&lt;TElement,TPriority&gt;](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.priorityqueue-2) (array-backed quaternary min-heap; lowest priority first; no FIFO for equal priorities; methods: no decrease-key, `Remove`). [PriorityQueue.cs](https://github.com/dotnet/runtime/blob/release/10.0/src/libraries/System.Collections/src/System/Collections/Generic/PriorityQueue.cs) (`Arity = 4`, `MoveUp` on enqueue, `MoveDown` on dequeue)
- [Queue&lt;T&gt;.TryDequeue](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.queue-1.trydequeue) (`[MaybeNullWhen(false)] out T` in [Queue.cs](https://github.com/dotnet/runtime/blob/release/10.0/src/libraries/System.Private.CoreLib/src/System/Collections/Generic/Queue.cs)), [HashSet&lt;T&gt;.Add](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.hashset-1.add) (returns `false` if already present)
- MIT 6.006 Spring 2020, [Lecture 8: Binary Heaps](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec8/) ($O(\log n)$ insert and delete), [Lecture 13: Dijkstra](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec13/) (example graph; binary heap gives $O(\lvert E \rvert \log \lvert V \rvert)$)
- All output above is real, from one run of the full program: .NET SDK 10.0.115, Linux x64.
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Data structure algorithms", p. 681.
