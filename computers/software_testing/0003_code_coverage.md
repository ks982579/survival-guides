# Code Coverage

What coverage measures, the criteria from weak to strong, and what 100% does and does not prove. Choosing the inputs comes first: [choosing test cases](0001_choosing_test_cases.md). Checking the assertions comes after: [mutation testing](0004_mutation_testing.md).

## What it measures

Coverage says which code **ran** during the tests. It does not say whether any test checked the result.

| Coverage tells you | Coverage does not tell you |
|---|---|
| This line or branch never ran, so no test can catch a bug in it | The lines that ran are correct |
| Where to look for a missed case | Which important inputs are missing |
| | Whether the assertions are any good |

**Structural testing**: use the source code, helped by coverage, to find cases the requirements did not suggest. It adds to specification-based testing. It does not replace it.

## Criteria, weak to strong

| Criterion | 100% means | Tests for `if (a \|\| b) X(); else Y();` |
|---|---|---|
| **Line** (statement) | Every line ran | 2 |
| **Branch** (decision) | Every decision was true once and false once | 2 |
| **Condition + branch** | Also: every single condition was true once and false once | 3: `T-`, `FT`, `FF`. `b` is not evaluated when `a` is true |
| **MC/DC** | Also: every condition was shown to change the result on its own | 3: `TF`, `FT`, `FF` |
| **Path** | Every route through the code ran | Up to 4: the book counts every combination |

- A stronger criterion **subsumes** the weaker ones: 100% branch implies 100% line. The reverse is false. An `if` without `else` needs 1 test for line and 2 for branch.
- Condition coverage without branch is weak. `TF` and `FT` flip both conditions, but `a || b` is true both times.
- Path coverage grows as $2^n$ for $n$ independent conditions, and has no limit with unbounded loops. Rarely practical.
- Book: aim for all branches by default. Use condition + branch for a complicated expression, MC/DC for a very complex one (p. 88).

### MC/DC

**Modified condition/decision coverage**. For each condition, find two tests where only that condition changes and the result changes too: an **independence pair**.

`isAdmin || (isOwner && !isLocked)` has 8 combinations. Four tests are enough:

| Test | `isAdmin` | `isOwner` | `isLocked` | Allowed | Pairs |
|---|---|---|---|---|---|
| T1 | F | F | F | F | |
| T2 | F | **T** | F | T | T1–T2 proves `isOwner` |
| T3 | F | T | **T** | F | T2–T3 proves `isLocked` |
| T4 | **T** | F | F | T | T1–T4 proves `isAdmin` |

$n$ conditions need at least $n + 1$ tests, and usually no more (book, p. 89). If no pair exists for a condition, the condition may be redundant: `(a && b) || (a && !b)` is just `a`.

### Loops

**Loop boundary adequacy**: run each loop **zero** times, **once**, and **many** times. One test with a three-item list can cover every line and miss the empty list.

## Measuring it in .NET

xUnit v3 runs on Microsoft.Testing.Platform (MTP), set in [`global.json`](../languages/c_sharp/tooling/0008_unit_testing_xunit.md#which-xunit-v2-or-v3). Coverlet's package for MTP is `coverlet.MTP`. ReportGenerator turns its XML into a readable report.

```bash
dotnet add package coverlet.MTP                           # in the test project
dotnet test --coverlet --coverlet-output-format cobertura

dotnet new tool-manifest                                  # once per repo
dotnet tool install dotnet-reportgenerator-globaltool     # local, despite the name
dotnet reportgenerator -reports:"**/coverage.cobertura.*.xml" -targetdir:report -reporttypes:"Html;TextSummary"
```

The XML goes to `bin/Debug/net10.0/TestResults/`, one new file per run. Delete old files first: ReportGenerator merges every file it finds.

Coverlet reports line, branch and method coverage. It does not report MC/DC. Work that out by hand for the few expressions that need it.

| Package | `dotnet test` option | Works with |
|---|---|---|
| `coverlet.MTP` | `--coverlet` | xUnit v3 on MTP. **Use this one** |
| `Microsoft.Testing.Extensions.CodeCoverage` | `--coverage` | xUnit v3 on MTP. Has the third [branch trap](#traps-in-the-branch-number) |
| `coverlet.collector` | `--collect "XPlat Code Coverage"` | VSTest only: xUnit v2, or v3 with `xunit.v3.mtp-off`. On MTP: `Unknown option '--collect'` |

## 100% covered, almost untested

```csharp
public record Quote(decimal Cost);

public static class Shipping
{
    public static Quote GetQuote(decimal orderTotal, int weightKg, bool isMember)
    {
        if (weightKg <= 0)
            throw new ArgumentOutOfRangeException(nameof(weightKg));

        decimal cost = 5m;
        if (weightKg > 10)
            cost += (weightKg - 10) * 0.5m;
        if (orderTotal >= 50m || isMember)
            cost = 0m;

        return new Quote(cost);
    }
}
```

```csharp
[Fact]
public void Heavy_order_gets_a_quote() =>
    Assert.NotNull(Shipping.GetQuote(orderTotal: 60m, weightKg: 20, isMember: false));

[Fact]
public void Light_order_gets_a_quote() =>
    Assert.NotNull(Shipping.GetQuote(orderTotal: 20m, weightKg: 5, isMember: false));

[Fact]
public void Zero_weight_throws() =>
    Assert.ThrowsAny<Exception>(() => Shipping.GetQuote(20m, 0, false));
```

```
  Line coverage: 100%
  Branch coverage: 100% (6 of 6)
```

What this suite never checks:

| Gap | Kind |
|---|---|
| Any price. `GetQuote` could return `-999` | Weak assertion |
| `isMember: true`. Never passed in | Missing input |
| 10 and 11 kg, 49.99 and 50 | Missing boundaries |
| A heavy order that pays the surcharge. The only heavy order ships free | Missing combination |

Deleting every assertion leaves coverage at 100%. Eight better tests also score 100%. So coverage cannot tell the two suites apart. [Mutation testing](0004_mutation_testing.md) can: 28.57% against 92.86%.

## Traps in the branch number

Tools count branches in the compiled code (IL), not in the C# source.

| Trap | What I measured |
|---|---|
| `x \|\| flag`, where `flag` is a plain `bool` parameter | The compiler emits a non-short-circuit `or`: 2 branches, not 4. This is why `isMember: true` is not reported as missing |
| `x \|\| customer.IsMember` | The property call must be skipped when `x` is true: 4 branches |
| `if` without `else`, only ever true | Microsoft's extension 18.12.0 and `coverlet.collector` 6.0.4 report 2 of 2. `coverlet.MTP` 10.1.1 reports 1 of 2, which is right |

The last one matters. With only the heavy-order and zero-weight tests above, `coverlet.MTP` 10.1.1 reports 66.6% branch coverage (4 of 6). Microsoft's extension reports 100%.

> [!warning] Existing projects with `coverlet.collector` 6.0.4
> `dotnet new xunit` (v2) on SDK 10.0.116 still adds 6.0.4, so many projects have it. It reports 100% here too. So do 8.0.1 and 10.0.0. From 10.0.1 it reports 66.6%. Update it before trusting a branch figure.

## Using coverage well

1. Write tests from the requirements first.
2. Run coverage. Look at what is **not** covered.
3. For each gap, ask why it was missed. Then test it, or decide not to.
4. Read the code for more boundaries and loop cases, even where it is already green.

| Why was it missed? | Do |
|---|---|
| The rule is in the specification, and you overlooked it | Add the test |
| The specification does not say what should happen | Ask the owner. Do not copy the current behaviour as the expected value |
| Technical code, such as a cache or a fast path | Test it. The specification will never mention it |

- **Low coverage is a clear signal**: that code is untested. **High coverage is a weak signal**: it only allows the tests to be good.
- Do not make the number the goal. People then write tests that run code and check nothing.
- There is no agreed target. Google calls 60% acceptable, 75% commendable and 90% exemplary, and avoids top-down mandates. Book: start from "everything is covered" and make conscious exceptions (p. 90).
- Research is mixed. Inozemtseva and Holmes (2014) found a low to moderate correlation between coverage and effectiveness once suite size is controlled. Gopinath et al. found statement coverage predicts mutation kills fairly well (both quoted in the book, p. 85).
- Fair exceptions: generated code, trivial properties, a `catch` that only wraps an error that is very hard to trigger.

## Recognising it in an existing suite

| Look for | It means |
|---|---|
| Uncovered branch in important code | A definite gap |
| Covered method, one input set | Line coverage only. Count the [combinations that matter](0002_combining_inputs.md) |
| `Assert.NotNull` or no assertion on a covered method | The number is hollow |
| A `bool` or enum parameter that has one value in every test | Missing input that coverage may not show |
| A loop tested only with a non-empty list | Zero-times case missing |

## Questions

> [!question]
> A method has 100% branch coverage. What do you know for sure?

> [!answer]-
> Only that every branch ran during the tests, as the tool counts branches. Not that results were checked, or that important inputs were used.

> [!question]
> Why is low coverage a stronger signal than high coverage?

> [!answer]-
> Low coverage proves code is untested, because code that never ran cannot be checked. High coverage only shows it ran.

> [!question]
> What is an independence pair in MC/DC?

> [!answer]-
> Two tests where only one condition changes and the result of the whole decision changes too. It proves that the condition matters on its own.

> [!question]
> Which three cases does loop boundary adequacy ask for?

> [!answer]-
> The loop runs zero times, once, and many times.

> [!question]
> `total >= 50 || isMember` shows full branch coverage, but no test passes `isMember: true`. How?

> [!answer]-
> `isMember` is a plain parameter, so the compiler emits a non-short-circuit `or`. The IL has 2 branches for the whole expression, not 2 per condition.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 3: criteria pp. 69–71; MC/DC pp. 72–75, 88–89; loops p. 75; subsumption pp. 75–76; structural testing alone is not enough pp. 82–84; coverage as a number, studies pp. 84–86; what not to cover p. 90.
- [Coverlet](https://github.com/coverlet-coverage/coverlet) (line, branch and method coverage) and [coverlet.MTP](https://github.com/coverlet-coverage/coverlet/blob/master/Documentation/Coverlet.MTP.Integration.md) (options, output files)
- [Code coverage with MTP](https://xunit.net/docs/getting-started/v3/code-coverage-with-mtp), xUnit.net (Microsoft's extension)
- [Use code coverage for unit testing](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-code-coverage), Microsoft (coverlet, ReportGenerator)
- [Code coverage best practices](https://testing.googleblog.com/2020/08/code-coverage-best-practices.html), Google (60/75/90, low against high coverage)
- Coverage figures are real output: .NET SDK 10.0.116, xunit.v3 4.0.4, coverlet.MTP 10.1.1, Microsoft.Testing.Extensions.CodeCoverage 18.12.0, ReportGenerator 5.6.3, Linux x64. `coverlet.collector` 6.0.4 to 10.1.1 ran with xUnit 2.9.3; 6.0.4 and 10.1.1 also with `xunit.v3.mtp-off` 4.0.4. The `or` instruction was read from the compiled IL. The four MC/DC tests were checked against all 8 combinations by script.
