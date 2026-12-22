# Legacy Code and Production

What to do when code has no tests and is hard to test, and how to catch the bugs that tests miss.

## The legacy problem

To change code safely, you want tests. To add tests, you often have to change the code first. So take small steps.

| Situation | Technique |
|---|---|
| Must change code, and nobody knows exactly what it does | Characterization tests |
| Must add behaviour to a class that cannot be tested | Sprout |
| A dependency blocks the test | Seam |

The book covers only the second (pp. 278–279). The names and the other two come from Michael Feathers, *Working Effectively with Legacy Code*.

## Characterization tests

A **characterization test** records what the code does **today**, right or wrong. It is a safety net for a refactoring or a move to a new runtime. It is not a test of the requirements.

```csharp
public static decimal Amount(decimal paid, int daysUsed, int daysPaid)
{
    if (daysUsed > daysPaid) return 0;
    decimal rest = paid - paid * daysUsed / daysPaid;
    if (rest < 1) return 0;
    return Math.Round(rest, 2);
}
```

1. Call the code with an input. Assert something you know is wrong, such as `-1`.
2. Run it. The failure shows the real value: `Expected: -1`, `Actual: 0`.
3. Put the real value in the test. Now it passes.
4. Add inputs until every branch and [boundary](0001_choosing_test_cases.md#boundaries) is used. Here [coverage](0003_code_coverage.md) is a good guide.

```csharp
[Theory]
[InlineData(30, 10, 30, 20)]
[InlineData(10, 29, 30, 0)]          // under 1.00: nothing. A rule, or a bug? Ask
[InlineData(30, 31, 30, 0)]
[InlineData(20.25, 15, 30, 10.12)]   // 10.125 rounds down
public void Refund_today(double paid, int used, int days, double expected) =>
    Assert.Equal((decimal)expected, Refund.Amount((decimal)paid, used, days));
```

All pass. Then somebody "cleans up" the rounding to `MidpointRounding.AwayFromZero`:

```
Expected: 10.12
Actual:   10.13
```

The test caught a change that nobody meant to make. By default, `Math.Round` rounds a midpoint to the nearest **even** digit.

- Found a bug? Do not fix it in the same step. Note it, finish the refactoring, then change the code and the test together.
- Replace these tests with tests of the real rules once you know the rules.
- Expected values copied from the output are right **here only**. In a normal test they hide bugs: see [copied formula](0011_good_tests_and_test_smells.md#strength-ladder).

### Moving to a new runtime

Run the same characterization tests on the old and the new runtime. Behaviour can change with no change in your code. Example: since .NET 5, culture-sensitive string methods such as `IndexOf(string)` use a different library on Windows and can return other results. Fix: pass a `StringComparison`.

## Sprout: new behaviour in a new class

Do not add the behaviour inside the untestable class. Write it in a new class, test that, and call it from the old one with one line.

```csharp
// New, and tested
public static class OrderLines
{
    public static IReadOnlyList<OrderLine> Merge(IEnumerable<OrderLine> lines) =>
        lines.GroupBy(line => line.Sku)
            .Select(group => new OrderLine(group.Key, group.Sum(line => line.Quantity)))
            .ToList();
}

// Old, 2,000 lines, not tested. One new line:
lines = OrderLines.Merge(lines);
```

- The new code is fully tested. The old code did not get worse.
- The **call** is still untested. Cover it with one [integration](0009_integration_tests.md) or [end-to-end](0010_end_to_end_tests.md) test.

## Seams

A **seam** is a place where you can change behaviour without editing the code there. Constructor parameters and interfaces are seams. To make one, take the hidden dependency out: see [hidden dependencies](0008_designing_for_testability.md#hidden-dependencies).

No seam possible without a risky change? Test from outside first: through HTTP, or through the browser. These tests are slow, but they need no change to the code. Then refactor behind them.

## Where to start

You cannot test everything at once. Start where these meet:

| Look at | Because |
|---|---|
| Cost of failure | Money, data loss, access rights |
| Use | A break hurts many people |
| Change | Code that changes often breaks often |
| Past bugs | Bugs cluster (book p. 17) |

Old code that works and never changes can wait. This table is my rule of thumb, apart from the last row.

## After release

No test suite finds every bug. The book gives monitoring the same weight as testing (p. 279): find the rest quickly in production.

| Practice | What it gives |
|---|---|
| **Logging rules** for the team: what to log, at which level | Enough to debug, not so much that nobody reads it |
| **Alerts on what matters** | Exceptions that hurt users stand out from harmless ones |
| **Business numbers** | Orders placed against confirmation emails sent. If they differ, something is broken, even with no exception |
| **Gradual release**: a small group first, or blue-green deployment | A bug reaches few users, and going back is quick |

Every bug found in production is a missing test case. Write the test that fails, then fix the bug. Ask which [partition or boundary](0001_choosing_test_cases.md) was missed: it often has neighbours.

.NET tools: [logging](../languages/c_sharp/packages/0012_logging.md), [metrics](../languages/c_sharp/standard_library/0018_metrics_with_meter.md), [OpenTelemetry](../languages/c_sharp/packages/0015_opentelemetry.md).

## Is it the right software?

Tests **verify**: the code does what we expected. They do not **validate**: that users need it. Show working software to real users early (book p. 278).

## What this guide does not cover

The book lists these as next steps (p. 280):

| Topic | Start at |
|---|---|
| Performance and load | [Load testing](../languages/c_sharp/tooling/0019_load_testing_with_bombardier.md) |
| Security | [Security testing](../languages/c_sharp/tooling/0021_dev_tunnels_and_security_testing.md) |
| Static analysis: tools that find bug patterns without running the code | [.editorconfig and dotnet format](../languages/c_sharp/tooling/0001_editorconfig_and_dotnet_format.md) |
| Fuzzing: a tool sends unexpected input and looks for crashes (p. 278) | [Property-based testing](0005_property_based_testing.md) is the nearest idea here |
| Frontend component tests | Not written yet |

## Questions

> [!question]
> What does a characterization test check, and what does it not check?

> [!answer]-
> It checks that the code still does what it does today. It does not check that this is correct.

> [!question]
> You must add a rule to a 2,000-line class with no tests. What is the safe small step?

> [!answer]-
> Sprout: write the rule in a new class, test that class, and call it from the old one. Then cover the call with one larger test.

> [!question]
> While writing characterization tests, you find a bug. Do you fix it now?

> [!answer]-
> Not in the same step. Note it, finish the refactoring, then change the code and the test together.

> [!question]
> A bug is found in production. What do you do before fixing it?

> [!answer]-
> Write a test that fails because of it. Then ask which partition or boundary was missed.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 11: users p. 278; new class for new behaviour pp. 278–279; monitoring p. 279; further topics p. 280. Bugs cluster: ch. 1, p. 17.
- [Characterization testing](https://michaelfeathers.silvrback.com/characterization-testing), Michael Feathers
- [Key points of Working Effectively with Legacy Code](https://understandlegacycode.com/blog/key-points-of-working-effectively-with-legacy-code/) (sprout and wrap)
- [Legacy seam](https://martinfowler.com/bliki/LegacySeam.html), Martin Fowler
- [QA in production](https://martinfowler.com/articles/qa-in-production.html), Rouan Wilsenach (business numbers, alerts)
- [String comparison on .NET 5+](https://learn.microsoft.com/en-us/dotnet/standard/base-types/string-comparison-net-5-plus)
- Refund and order-line examples run with xunit.v3 4.0.4, .NET SDK 10.0.116, Linux x64. The one-line call in the old class is an illustration.
