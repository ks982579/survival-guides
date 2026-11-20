# LINQ: Sets, Grouping, and Joining

Set operators, `Zip`, `GroupBy` vs `ToLookup`, `CountBy`/`AggregateBy`, and joins (inner, group, left, right).

## Sets and combining

```csharp
string[] c2 = ["Jack", "Stephen", "Daniel", "Jack", "Jared"];
string[] c3 = ["Declan", "Jack", "Jack", "Jasmine", "Conor"];
string[] c1 = ["Rachel", "Gareth", "Jonathan", "George"];
```

| Call | Result |
|---|---|
| `c2.Distinct()` | Jack, Stephen, Daniel, Jared |
| `c2.DistinctBy(n => n.Substring(0, 2))` | Jack, Stephen, Daniel (Jared dropped: `Ja` already seen) |
| `c2.Union(c3)` | Jack, Stephen, Daniel, Jared, Declan, Jasmine, Conor |
| `c2.Concat(c3)` | Jack, Stephen, Daniel, Jack, Jared, Declan, Jack, Jack, Jasmine, Conor |
| `c2.Intersect(c3)` | Jack |
| `c2.Except(c3)` | Stephen, Daniel, Jared |
| `c1.Zip(c2, (a, b) => $"{a}+{b}")` | Rachel+Jack, Gareth+Stephen, Jonathan+Daniel, George+Jack |
| `c2.Append("Zed").Prepend("Abe")` | Abe, Jack, Stephen, Daniel, Jack, Jared, Zed |

- `Union`, `Intersect`, `Except`, `Distinct` return sets: no duplicates, even if the inputs had them.
- `Concat` keeps duplicates. `Union` removes them.
- `Zip` pairs by position. Extra items in the longer sequence are dropped (Jared above).
- `...By` variants (`DistinctBy`, `UnionBy`, `IntersectBy`, `ExceptBy`, `MinBy`, `MaxBy`) compare by a key instead of the whole item (.NET 6+).

## Grouping

```csharp
Product[] products =
[
    new("Chai", "Beverages", 18m), new("Chang", "Beverages", 19m),
    new("Konbu", "Seafood", 6m), new("Ikura", "Seafood", 31m), new("Tofu", "Produce", 23.25m),
];

foreach (var g in products.GroupBy(p => p.Category))
    Console.WriteLine($"{g.Key}: {string.Join(", ", g.Select(p => p.Name))}");
// Beverages: Chai, Chang
// Seafood: Konbu, Ikura
// Produce: Tofu

var summary = from p in products
              group p by p.Category into g
              select new { g.Key, Count = g.Count(), Total = g.Sum(p => p.Price) };
// { Key = Beverages, Count = 2, Total = 37 }
// { Key = Seafood, Count = 2, Total = 37 }
// { Key = Produce, Count = 1, Total = 23.25 }

record Product(string Name, string Category, decimal Price);
```

Each group is an `IGrouping<TKey, TElement>`: a `Key` plus the items.

`into g` declares `g`, one group per category. This is a continuation: the range variable `p` ends there. The `p` in `g.Sum(p => p.Price)` is a new lambda parameter.

### `GroupBy` vs `ToLookup`

```csharp
ILookup<string, Product> lookup = products.ToLookup(p => p.Category);
Console.WriteLine(string.Join(", ", lookup["Seafood"].Select(p => p.Name))); // Konbu, Ikura
Console.WriteLine(lookup["Dairy"].Count()); // 0  missing key gives an empty sequence
```

| | `GroupBy` | `ToLookup` |
|---|---|---|
| Returns | `IEnumerable<IGrouping<TKey, T>>` | `ILookup<TKey, T>` |
| Runs | Deferred. Regroups on every enumeration | Immediately. Built once, kept in memory |
| Index by key | No | Yes: `lookup[key]` |
| Use for | One pass, chaining more LINQ | Repeated lookups by key |

`ToDictionary` needs unique keys. `products.ToDictionary(p => p.Category)` throws `ArgumentException: An item with the same key has already been added. Key: Beverages`. Use `ToLookup` when a key has many items.

### `CountBy` and `AggregateBy` (.NET 9+)

Shortcut for "group, then count or reduce each group". Return `KeyValuePair<TKey, TValue>` items.

```csharp
foreach (var kv in products.CountBy(p => p.Category))
    Console.WriteLine($"{kv.Key}={kv.Value}"); // Beverages=2, Seafood=2, Produce=1

foreach (var kv in products.AggregateBy(p => p.Category, 0m, (sum, p) => sum + p.Price))
    Console.WriteLine($"{kv.Key}={kv.Value}"); // Beverages=37, Seafood=37, Produce=23.25
```

## Joining

```csharp
Category[] categories = [new(1, "Beverages"), new(2, "Seafood"), new(3, "Dummy")];
Product[] products = [new("Chai", 1), new("Chang", 1), new("Konbu", 2), new("Orphan", 9)];

record Category(int Id, string Name);
record Product(string Name, int CategoryId);
```

`categories` is the outer sequence, `products` the inner. Arguments: inner sequence, outer key, inner key, result selector.

```csharp
// Inner join: only matches
categories.Join(products, c => c.Id, p => p.CategoryId, (c, p) => $"{p.Name} in {c.Name}");
// Chai in Beverages, Chang in Beverages, Konbu in Seafood

// Same in query syntax
from c in categories
join p in products on c.Id equals p.CategoryId
select $"{p.Name} in {c.Name}";

// Group join: one result per outer item, with all its matches
categories.GroupJoin(products, c => c.Id, p => p.CategoryId, (c, ps) => $"{c.Name} has {ps.Count()}");
// Beverages has 2, Seafood has 1, Dummy has 0

// Left join (.NET 10+): every outer item; p is null when no match
categories.LeftJoin(products, c => c.Id, p => p.CategoryId, (c, p) => $"{c.Name}:{p?.Name ?? "[NONE]"}");
// Beverages:Chai, Beverages:Chang, Seafood:Konbu, Dummy:[NONE]

// Right join (.NET 10+): every inner item; c is null when no match
categories.RightJoin(products, c => c.Id, p => p.CategoryId, (c, p) => $"{c?.Name ?? "[NONE]"}:{p.Name}");
// Beverages:Chai, Beverages:Chang, Seafood:Konbu, [NONE]:Orphan
```

In query syntax, `join p in products` declares a second range variable `p`. Keys are compared with the `equals` keyword, not `==`. `join ... into` makes a group join (`GroupJoin`).

| Join | Keeps unmatched outer (Dummy) | Keeps unmatched inner (Orphan) |
|---|---|---|
| `Join` | No | No |
| `GroupJoin` | Yes, with an empty group | No |
| `LeftJoin` (.NET 10+) | Yes, inner is `null` | No |
| `RightJoin` (.NET 10+) | No | Yes, outer is `null` |

Before .NET 10, a left join needs `GroupJoin` + `SelectMany` + `DefaultIfEmpty`:

```csharp
categories
    .GroupJoin(products, c => c.Id, p => p.CategoryId, (c, ps) => new { c, ps })
    .SelectMany(x => x.ps.DefaultIfEmpty(), (x, p) => $"{x.c.Name}:{p?.Name ?? "[NONE]"}");
// Beverages:Chai, Beverages:Chang, Seafood:Konbu, Dummy:[NONE]
```

## Questions

> [!question]
> What is the difference between `Concat` and `Union`?

> [!answer]-
> `Concat` appends and keeps duplicates. `Union` returns a set: duplicates removed.

> [!question]
> `Zip` gets sequences of 4 and 5 items. How many results?

> [!answer]-
> 4. `Zip` pairs by position. The extra item has no partner and is dropped.

> [!question]
> When pick `ToLookup` over `GroupBy`?

> [!answer]-
> When you need repeated lookups by key. `ToLookup` builds once, immediately, and supports `lookup[key]`. `GroupBy` is deferred and regroups on every enumeration.

> [!question]
> What does `lookup["missing"]` return?

> [!answer]-
> An empty sequence. No exception.

> [!question]
> A category has no products. Which joins still include that category?

> [!answer]-
> `GroupJoin` (with an empty group) and `LeftJoin` (with `null` for the product). `Join` and `RightJoin` drop it.

> [!question]
> Which .NET versions added `CountBy`/`AggregateBy` and `LeftJoin`/`RightJoin`?

> [!answer]-
> `CountBy` and `AggregateBy`: .NET 9. `LeftJoin` and `RightJoin`: .NET 10.

## Sources

- [Introduction to LINQ queries](https://learn.microsoft.com/en-us/dotnet/csharp/linq/get-started/introduction-to-linq-queries) (`GroupBy` and `Join` deferred, `ToLookup` immediate)
- [into](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/into) (temporary identifier, continuation) and [Query expression basics](https://learn.microsoft.com/en-us/dotnet/csharp/linq/get-started/query-expression-basics) (range variable scope ends at a continuation)
- [join clause](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/keywords/join-clause) (`equals` keyword; `join ... into` is a group join, translates to `GroupJoin`)
- API "Applies to" ranges on learn.microsoft.com: [CountBy](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.countby) and [AggregateBy](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.aggregateby) from .NET 9; [LeftJoin](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.leftjoin) and [RightJoin](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.rightjoin) from .NET 10; [DistinctBy](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.distinctby) and [MinBy](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.minby) from .NET 6.
- Price (2025), *C# 14 and .NET 10*, ch. 11: `...By` methods, `CountBy`/`AggregateBy` (.NET 9), `LeftJoin`/`RightJoin` (.NET 10) in Table 11.1 p. 570; sets, `DistinctBy`, `Zip` pp. 583–585; `Join`, `GroupJoin`, `ToLookup` pp. 596–602; `GroupBy` vs `ToLookup` pp. 603–604; left and right joins pp. 604–605.
- All snippets run on .NET 10 SDK 10.0.115. Outputs and the `ToDictionary` exception message copied from the run.
