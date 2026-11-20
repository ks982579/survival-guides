# C# Arrays

Single-dimensional, multi-dimensional, and jagged arrays, indexes and ranges, and list patterns.

## Single-dimensional

```csharp
int[] a = new int[3];                         // 0,0,0  fixed size, default values
string[] names = { "Kate", "Jack", "Rebecca" };
int[] nums = [1, 2, 3, 4, 5];                 // collection expression (C# 12+)
int[] empty = [];
int[] both = [.. nums, 6];                    // spread: 1,2,3,4,5,6
```

- Size is fixed once created. `names.Length` is `3`.
- Indexes start at 0. Out of range throws `IndexOutOfRangeException`.
- A trailing comma is allowed: `{ "a", "b", }`.

## Indexes and ranges

| Syntax | Result for `[1, 2, 3, 4, 5]` |
|---|---|
| `nums[0]` | `1` |
| `nums[^1]` | `5` (last) |
| `nums[1..3]` | `2, 3` (end is exclusive) |
| `nums[..2]` | `1, 2` |
| `nums[3..]` | `4, 5` |

## Multi-dimensional

Rectangular: every row has the same length.

```csharp
int[,] grid = { { 1, 2, 3 }, { 4, 5, 6 } };
Console.WriteLine(grid[1, 2]);        // 6
Console.WriteLine(grid.GetLength(0)); // 2  rows
Console.WriteLine(grid.GetLength(1)); // 3  columns
Console.WriteLine(grid.Length);       // 6  all elements
```

## Jagged

An array of arrays. Rows can differ in length.

```csharp
int[][] jagged = [[1], [2, 3], [4, 5, 6]];
Console.WriteLine(jagged[2][1]);     // 5
Console.WriteLine(jagged[1].Length); // 2
```

| Declaration | Kind |
|---|---|
| `int[]` | One dimension |
| `int[,]` | Two dimensions |
| `int[,,]` | Three dimensions |
| `int[][]` | Jagged: array of arrays |

## List patterns (C# 11+)

```csharp
static string Match(int[] v) => v switch
{
    [] => "empty",
    [var only] => $"one: {only}",
    [1, 2] => "exactly 1, 2",
    [var first, .., var last] => $"{first}..{last}",
};
Console.WriteLine(Match([7]));       // one: 7
Console.WriteLine(Match([1, 5, 9])); // 1..9
Console.WriteLine(nums is [1, ..]);  // True
```

| Pattern | Matches |
|---|---|
| `[]` | Empty |
| `[_]` | Exactly one item |
| `[1, 2]` | Exactly these items |
| `[1, ..]` | Starts with 1 |
| `[.., var last]` | One or more items; captures the last |
| `[_, _, .. var rest]` | Two or more items; `rest` holds the remaining items |

## Questions

> [!question]
> What is `nums[^1]`?

> [!answer]-
> The last element.

> [!question]
> For `[1, 2, 3, 4, 5]`, what does `nums[1..3]` return?

> [!answer]-
> `2, 3`. The end of a range is exclusive.

> [!question]
> What is the difference between `int[,]` and `int[][]`?

> [!answer]-
> `int[,]` is multi-dimensional: rectangular, every row the same length. `int[][]` is jagged: an array of arrays, rows can differ in length.

> [!question]
> For `int[,] grid` with 2 rows and 3 columns, what are `grid.Length` and `grid.GetLength(1)`?

> [!answer]-
> `grid.Length` is `6` (all elements). `grid.GetLength(1)` is `3` (columns).

> [!question]
> Which list pattern matches any array that starts with 1?

> [!answer]-
> `[1, ..]`

## Sources

- [C# version history](https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/csharp-version-history) (list patterns C# 11, collection expressions C# 12)
- Price (2025), *C# 14 and .NET 10*, ch. 3: single-dimensional p. 140; multi-dimensional p. 142; jagged p. 144; list patterns p. 146; trailing commas p. 148.
- Collection expressions as C# 12+ confirmed by the compiler: `error CS9058: Feature 'collection expressions' is not available in C# 11.0.`
- All snippets run on .NET 10.0.15.
