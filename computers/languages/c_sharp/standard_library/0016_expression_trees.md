# Expression Trees

`System.Linq.Expressions`: code stored as a tree of objects that you can inspect, change, compile and run. This is how `IQueryable` providers such as EF Core turn a lambda into SQL.

LINQ operators themselves: [LINQ](0002_linq.md). EF Core's use of trees: [EF Core querying](../packages/0005_ef_core_querying.md).

## `Func<T>` vs `Expression<Func<T>>`

The same lambda becomes different things depending on the target type:

```csharp
using System.Linq.Expressions;

Func<int, bool> isBigFunc = x => x > 5;           // a delegate: compiled code, opaque
Expression<Func<int, bool>> isBig = x => x > 5;   // a tree: data describing the code

Console.WriteLine(isBig);                 // x => (x > 5)
Console.WriteLine(isBig.Body.NodeType);   // GreaterThan
var body = (BinaryExpression)isBig.Body;
Console.WriteLine($"{body.Left} | {body.Right} | {body.Right.GetType().Name}"); // x | 5 | ConstantExpression
Console.WriteLine(isBig.Parameters[0].Name);  // x
Console.WriteLine(isBig.Compile()(10));       // True
```

- Assigning a lambda to `Expression<TDelegate>` makes the compiler emit code that **builds the tree**, not code that runs the lambda.
- `Compile()` turns the tree into a delegate. Only lambda trees (`LambdaExpression`, base class of `Expression<TDelegate>`) can be compiled and run.
- No implicit conversion either way: `Func<int, int>` to `Expression<Func<int, int>>` and back both give `error CS0029: Cannot implicitly convert type ...`.

### Why `IQueryable` needs trees

Second parameter of each `Where`, printed by reflection:

```text
Queryable.Where:  System.Linq.Expressions.Expression`1[System.Func`2[TSource,System.Boolean]]
Enumerable.Where: System.Func`2[TSource,System.Boolean]
```

`Enumerable.Where` gets a delegate. It can only call it, item by item, in memory. `Queryable.Where` gets a tree. The provider reads it and writes another language, such as SQL.

```csharp
int[] numbers = [1, 5, 10];
IQueryable<int> query = numbers.AsQueryable().Where(x => x > 4);
Console.WriteLine(query.Expression);   // System.Int32[].Where(x => (x > 4))
Console.WriteLine(string.Join(",", query)); // 5,10
```

A captured local is not a constant in the tree. It is a field access on a compiler-generated closure, which EF Core turns into a SQL parameter:

```csharp
int limit = 5;
Expression<Func<int, bool>> overLimit = x => x > limit;
Console.WriteLine(overLimit.Body); // (x > value(Program+<>c__DisplayClass0_0).limit)
```

## Building a tree by hand

`int three = 1 + 2; return three;` as a tree:

```csharp
ParameterExpression three = Expression.Variable(typeof(int), "three");
BinaryExpression assign = Expression.Assign(three,
    Expression.Add(Expression.Constant(1), Expression.Constant(2)));
BlockExpression block = Expression.Block([three], assign, three); // variables, then expressions; last one is the value
Expression<Func<int>> lambda = Expression.Lambda<Func<int>>(block);

Console.WriteLine(lambda);            // () => {var three; ... }
Console.WriteLine(lambda.Compile()()); // 3
```

The book (p. 298) shows `() => {var three; three = (1 + 2); three}` for the first line. .NET 10 prints `() => {var three; ... }`.

| Node type | Represents | Factory |
|---|---|---|
| `ConstantExpression` | A value, `1` | `Expression.Constant` |
| `ParameterExpression` | A parameter or local variable | `Expression.Parameter`, `Expression.Variable` |
| `BinaryExpression` | `a + b`, `a > b`, `a = b` | `Expression.Add`, `GreaterThan`, `Assign` |
| `UnaryExpression` | `-a`, `!a`, a cast | `Expression.Negate`, `Not`, `Convert` |
| `ConditionalExpression` | `c ? a : b`, `if` | `Expression.Condition`, `IfThenElse` |
| `MemberExpression` | Field or property access | `Expression.Property`, `Field` |
| `MethodCallExpression` | Method call | `Expression.Call` |
| `NewExpression` | Constructor call | `Expression.New` |
| `BlockExpression` | Statements with local variables | `Expression.Block` |
| `LambdaExpression`, `Expression<TDelegate>` | A lambda: parameters plus body | `Expression.Lambda` |

## Changing a tree

Trees are **immutable**. To change one, build a copy. `ExpressionVisitor` walks the tree and rebuilds only the nodes you override:

```csharp
Expression<Func<int, bool>> isBig = x => x > 4;
var flipped = (Expression<Func<int, bool>>)new FlipGreaterThan().Visit(isBig);
Console.WriteLine($"{isBig} -> {flipped}");                    // x => (x > 4) -> x => (x < 4)
Console.WriteLine(string.Join(",", numbers.Where(flipped.Compile()))); // 1

class FlipGreaterThan : ExpressionVisitor
{
    protected override Expression VisitBinary(BinaryExpression node) =>
        node.NodeType == ExpressionType.GreaterThan
            ? Expression.LessThan(Visit(node.Left), Visit(node.Right))
            : base.VisitBinary(node);
}
```

## What the compiler cannot put in a tree

Only expression lambdas convert. Some newer syntax is lowered to older forms; some is refused.

| Lambda | Result |
|---|---|
| `x => { return x + 1; }` | `error CS0834: A lambda expression with a statement body cannot be converted to an expression tree` |
| `x => y = x` | `error CS0832: An expression tree may not contain an assignment operator` |
| `s => s?.Length` | `error CS8072: An expression tree lambda may not contain a null propagating operator.` |
| `x => x is > 5` | `error CS8122: An expression tree may not contain an 'is' pattern-matching operator.` |
| `x => [x]` | `error CS9175: An expression tree may not contain a collection expression.` |
| `x => $"{x}"` | Compiles, as `x => Format("{0}", Convert(x, Object))` |

Also not allowed: `async`/`await`, `throw` expressions, tuple literals, `switch` expressions, local functions (full list on Learn). Build those nodes by hand if you need them.

## Native AOT and file-based apps

Without run-time code generation, `Compile()` returns an **interpreter**, not IL. It still works, but slower. One million calls of a compiled `x => x + 1`:

| App | `IsDynamicCodeSupported` | `Compile()` | `Compile(preferInterpretation: true)` |
|---|---|---|---|
| File-based app (`PublishAot` on by default), `dotnet run` | `False` | 89 ms | 77 ms |
| Same with `#:property PublishAot=false` | `True` | 1 ms | 73 ms |
| Native AOT binary of the same file | `False` | 43 ms | 37 ms |

Both are interpreted in the AOT binary. So in a file-based app, `Compile()` is interpreted even under `dotnet run`. `AsQueryable()` warns there too: `IL2026` and `IL3050`. AOT limits: [Publishing and native AOT](../tooling/0000_publishing_and_aot.md).

## Questions

> [!question]
> `Func<int, bool> f = x => x > 5;` vs `Expression<Func<int, bool>> e = x => x > 5;`?

> [!answer]-
> `f` is compiled code you can only call. `e` is a tree of objects describing the code: you can inspect it, change a copy, or `Compile()` it into a delegate.

> [!question]
> Why does `Queryable.Where` take `Expression<Func<T, bool>>` and not `Func<T, bool>`?

> [!answer]-
> The provider must read the condition to translate it, e.g. into SQL. A delegate can only be called. A tree can be read.

> [!question]
> How do you change an expression tree?

> [!answer]-
> You cannot; trees are immutable. Build a changed copy, usually with an `ExpressionVisitor` subclass.

> [!question]
> Can `x => { return x + 1; }` be assigned to `Expression<Func<int, int>>`?

> [!answer]-
> No. `CS0834`: a statement lambda cannot be converted to an expression tree. Only expression lambdas can.

> [!question]
> A captured local `limit` appears in a tree. Is it a `ConstantExpression`?

> [!answer]-
> No. It is a field access (`MemberExpression`) on a compiler-generated closure class: `value(Program+<>c__DisplayClass0_0).limit`.

> [!question]
> In a file-based app, `Compile()` on a tree is much slower than in a normal project. Why?

> [!answer]-
> File-based apps default to `PublishAot=true`, so dynamic code is off (`IsDynamicCodeSupported` is `False`). `Compile()` returns an interpreter instead of generating IL.

## Sources

- [Expression trees](https://learn.microsoft.com/en-us/dotnet/csharp/advanced-topics/expression-trees/) (compiler builds trees from `Expression<TDelegate>`, immutable, visitor, unsupported constructs)
- [Execute expression trees](https://learn.microsoft.com/en-us/dotnet/csharp/advanced-topics/expression-trees/expression-trees-execution) (only lambda trees run)
- [`ExpressionVisitor`](https://learn.microsoft.com/en-us/dotnet/api/system.linq.expressions.expressionvisitor)
- [`LambdaExpression.Compile(Boolean)`](https://learn.microsoft.com/en-us/dotnet/api/system.linq.expressions.lambdaexpression.compile) (`preferInterpretation`)
- [Native AOT deployment](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/) (`System.Linq.Expressions` uses the interpreted form)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 7: expression trees and EF Core p. 297; hand-built `1 + 2` pp. 297–298; why compilers use trees p. 299; Table 7.1 p. 300; compile and run pp. 300–301.
- All snippets run on .NET SDK 10.0.115 as file-based apps; the native AOT row from `dotnet publish` (Linux x64). Timings are one run. All compiler errors and `ToString()` output are real.
