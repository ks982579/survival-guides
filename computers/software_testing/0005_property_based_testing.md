# Property-Based Testing

State a rule that must hold for all inputs. A library generates many inputs and tries to break it.

## Example-based against property-based

| | Example-based | Property-based |
|---|---|---|
| You write | One input, one expected result | A rule, and how to generate inputs |
| Inputs | Chosen by you | Random, 100 or more per run |
| Finds | The cases you thought of | Cases you did not think of |
| Reads as | A clear example | A general statement |
| On failure | Your input | The failing input, then a smaller one (**shrinking**), and a **seed** to repeat it |

Property tests add to [chosen test cases](0001_choosing_test_cases.md). They do not replace them.

## Library: CsCheck or FsCheck

Both are open source and had releases in the last three months (checked December 2026).

| | CsCheck 5.0.2 | FsCheck 3.6.0 |
|---|---|---|
| Written for | C# | F#, with a C# API (`FsCheck.Fluent`) |
| Test framework | Any: call `.Sample(...)` inside a `[Fact]` | Any, plus a `[Property]` attribute from `FsCheck.Xunit.v3` (xUnit v2: `FsCheck.Xunit`) |
| Own types | Build a `Gen<T>`. Shrinking is automatic | Generator and shrinker are separate (an `Arbitrary`) |
| Targets | .NET 10 and later | .NET Standard 2.0, so older projects too |
| Extra packages | None | `FSharp.Core` |
| Tests per run | 100 | 100 |

**This page uses CsCheck**: C# first, little setup, automatic shrinking. Choose FsCheck for projects below .NET 10, or if you want `[Property]` parameters filled in for you.

For TypeScript, fast-check is the same idea.

## A bug that examples miss

Split a bill into equal shares, in cents:

```csharp
public static int[] SplitBuggy(int totalCents, int people) =>
    Enumerable.Repeat(totalCents / people, people).ToArray();
```

These examples pass. Both totals divide evenly, which is easy to do by accident:

```csharp
[Theory]
[InlineData(100, 4)]
[InlineData(90, 3)]
public void Shares_add_up(int total, int people) =>
    Assert.Equal(total, Bill.SplitBuggy(total, people).Sum());
```

The property: for every bill, the shares add up to the total.

```csharp
using CsCheck;    // dotnet add package CsCheck

static readonly Gen<(int Total, int People)> Bills =
    Gen.Select(Gen.Int[0, 100_000], Gen.Int[1, 20]);

[Fact]
public void Shares_add_up_to_the_total() =>
    Bills.Sample((total, people) => Bill.SplitBuggy(total, people).Sum() == total);
```

```
CsCheck.CsCheckException : Set seed: "8XYDaqCbvM66" or -e CsCheck_Seed=8XYDaqCbvM66 to reproduce (10 shrinks, 82 skipped, 100 total).
(557, 3)
```

557 cents between 3 people loses 2 cents. The fix gives the leftover cents out one by one:

```csharp
public static int[] Split(int totalCents, int people)
{
    int share = totalCents / people, leftover = totalCents % people;
    return Enumerable.Range(0, people)
        .Select(i => i < leftover ? share + 1 : share)
        .ToArray();
}
```

One property is rarely enough. Giving the whole bill to one person also adds up. A second property rules that out:

```csharp
[Fact]
public void Shares_differ_by_at_most_one_cent() =>
    Bills.Sample((total, people) =>
    {
        int[] shares = Bill.Split(total, people);
        Assert.Equal(people, shares.Length);
        Assert.InRange(shares.Max() - shares.Min(), 0, 1);
    });
```

`Sample` fails when the lambda returns `false` or throws, so xUnit asserts work inside it.

### Smaller failures, same failure

| Want | Write | Result on the buggy code |
|---|---|---|
| A simpler failing input | `.Sample(..., iter: 100_000)` | Three runs gave `(2, 9)`, `(3, 5)`, `(1, 2)` |
| Exactly the same failure again | `.Sample(..., seed: "7bKwoNGXvh62", iter: 1)` | `(1, 2)` |

CsCheck shrinks by generating more random inputs and keeping smaller failures. More iterations give simpler ones.

When a property fails, add the input as a normal `[InlineData]` row. The next random run may not hit it.

## Finding properties

| Pattern | Rule | Example |
|---|---|---|
| **Invariant** | Something is always true of the result | Shares add up to the total |
| **Round trip** | Undo gives back the original | `Deserialize(Serialize(x)) == x` |
| **Idempotence** | Doing it twice equals doing it once | Normalising a phone number |
| **Oracle** | Same answer as a simpler or older version | New fast query against the old slow one |
| **Metamorphic** | A known input change gives a known output change | Adding an item never lowers the basket total |
| **Known answer** | Build the input around the answer | Insert a value that cannot already be in the list, then search for it |
| **Range rule** | One answer for a whole partition | Every order of 50 or more ships free |
| **Model-based** | Random sequences of operations match a simple model | Add and remove on a basket against a `Dictionary` |

Trap: copying the production formula into the test. Both then share the same bug.

## Traps with random inputs

**Boundaries.** Random values can miss an exact boundary. I looked for a bug at exactly 5000 in `Gen.Int[0, 10_000]`: 6 of 500 runs of 100 inputs found it. FsCheck starts small: the largest `int` it tried in one default run of 100 was 96. Keep boundary cases as normal examples.

**Distribution.** Check that every partition gets enough inputs. Return a string from `Sample` to count them:

```csharp
Bills.Sample((total, people) => total % people == 0 ? "even" : "leftover",
    output.WriteLine, iter: 10_000);    // output: ITestOutputHelper
```

```
 |          | Count |       % |
 |----------|------:|--------:|
 | leftover | 8,226 |  82.26% |
 | even     | 1,774 |  17.74% |
```

(Timing columns removed.) If one partition is rare, write a separate generator and property for it.

**Impossible or slow generators.** Ten unique numbers from 2 to 8 do not exist. Rare inputs take long to find. Build valid values directly. Do not generate anything and filter (p. 138).

**Unreal data.** Inputs far from real use prove little about real use.

## When it is worth it

| Worth it | Not worth it |
|---|---|
| Calculations: money, dates, rounding, allocation | Simple CRUD and mapping |
| Parsers, serializers, encoders | A few fixed cases that a table lists fully |
| Algorithms and data structures | Rules you can only state by repeating the code |
| Code with a simple oracle, such as a rewrite | Slow tests: each property runs 100 times |
| Many inputs that interact | UI journeys and most end-to-end tests |

Book: start with examples, because they are simpler and help you understand the requirement. Add properties when examples do not give enough confidence (pp. 137–138).

## Recognising it in an existing suite

| Look for | Judgement |
|---|---|
| `.Sample(`, `[Property]`, `Prop.ForAll`, `fc.assert` | Property tests exist |
| The property would fail for a wrong result | Strong |
| The property only says "does not throw" or "not null" | Weak, however many inputs it runs |
| `new Random()` in a normal test, with no seed shown | Not property testing. A failure cannot be repeated |
| Past failures kept as example rows | Good practice |

No property tests is not a fault. It is a missed chance only for code in the "worth it" column.

## Questions

> [!question]
> What do you write in a property test instead of an expected value?

> [!answer]-
> A rule that must hold for all inputs, and a generator that describes those inputs.

> [!question]
> What is shrinking?

> [!answer]-
> After a failure, the library looks for a smaller input that still fails, so the bug is easier to understand.

> [!question]
> Why keep boundary examples when you have property tests?

> [!answer]-
> Random inputs can miss an exact boundary. In the run on this page, a bug at one value out of 10,001 was found in 6 of 500 runs.

> [!question]
> Why is "the shares add up to the total" not enough on its own?

> [!answer]-
> A wrong result can satisfy it: one person pays everything. A second property limits the difference between shares to one cent.

> [!question]
> Name three patterns for finding properties.

> [!answer]-
> Any three of: invariant, round trip, idempotence, oracle, metamorphic, range rule, model-based.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 5: idea pp. 117–121; seed and sample output p. 121; distribution pp. 123, 129, 138–139; sequences of actions pp. 129–136; examples or properties pp. 137–138; common issues p. 138.
- [CsCheck](https://github.com/AnthonyLloyd/CsCheck) (shrinking, 100 iterations, `iter`, seed, classify, model-based and metamorphic testing) and its [comparison page](https://github.com/AnthonyLloyd/CsCheck/blob/master/docs/Comparison.md), written by the CsCheck author
- [FsCheck](https://github.com/fscheck/FsCheck), [releases](https://github.com/fscheck/FsCheck/releases) and [quick start](https://fscheck.github.io/FsCheck/QuickStart.html)
- [fast-check](https://github.com/dubzzz/fast-check)
- Targets and dependencies were read from the NuGet packages. Output is real: CsCheck 5.0.2, FsCheck.Xunit.v3 3.6.0, xunit.v3 4.0.4, .NET SDK 10.0.116, Linux x64. The examples in "Finding properties" were not run, apart from the bill invariant.
