# Mutation Testing

Break the code on purpose and see if a test fails. This measures whether tests **check** results, which [coverage](0003_code_coverage.md) cannot.

## Idea

1. A tool makes a small change to the production code: a **mutant**. Example: `>=` becomes `>`.
2. It runs the tests against the mutant.
3. A test fails: the mutant is **killed**. Good.
4. All tests pass: the mutant **survived**. No test noticed that the code changed.

| State | Meaning | In the score? |
|---|---|---|
| Killed | At least one test failed | Detected |
| Timeout | The run took too long, e.g. an endless loop | Detected |
| Survived | Tests ran the code, none failed | Undetected |
| No coverage | No test runs that code | Undetected |
| Compile or runtime error, ignored | Not a usable mutant | Left out |

$$\text{mutation score} = \frac{\text{killed} + \text{timeout}}{\text{killed} + \text{timeout} + \text{survived} + \text{no coverage}} \times 100$$

## Stryker.NET

```bash
dotnet new tool-manifest          # once per repo
dotnet tool install dotnet-stryker
cd Shop.Tests                     # run from the unit test project
dotnet stryker -t mtp             # xUnit v3. For xUnit v2: dotnet stryker
```

> [!warning] xUnit v3 needs `-t mtp`
> Stryker's default runner is VSTest. With xUnit v3 it gave a false score: **0.00%** for both suites below, every mutant "survived". It logged `It looks like the test coverage capture failed`. This is a [known open bug](https://github.com/stryker-mutator/stryker-net/issues/3920). Without the VSTest packages it stops at test discovery instead. Stryker calls the MTP runner a preview, so check a result by hand now and then.

- Needs the .NET 10 runtime or newer. The project under test may target an older version.
- Writes an HTML report to `StrykerOutput/`. It shows each mutant in the source.
- For the React side, StrykerJS does the same for JavaScript and TypeScript.

| Option | Does |
|---|---|
| `-t mtp` | Runs tests on Microsoft.Testing.Platform |
| `-m "**/Shipping.cs"` | Mutates only matching files. Start here |
| `--since:main` | Mutates only code changed since `main` |
| `--break-at 60` | Fails the run (non-zero exit code) below 60% |
| `-c 4` | Number of parallel test runs. Default: half the logical processors |

Common C# mutations: `>` to `>=` or `<`, `&&` to `||`, `+` to `-`, `if (x)` to `if (!x)`, `"text"` to `""`, `First()` to `FirstOrDefault()`, a statement removed.

## Same coverage, different score

The method and the weak suite are on the [coverage page](0003_code_coverage.md#100-covered-almost-untested): `Shipping.GetQuote`, three tests, two of them `Assert.NotNull`.

| Suite | Tests | Line | Branch | Killed | Survived | Mutation score |
|---|---|---|---|---|---|---|
| Weak | 3 | 100% | 100% | 4 | 10 | **28.57%** |
| Improved | 8 | 100% | 100% | 13 | 1 | **92.86%** |

Weak suite, mutants from the report:

| Code | Mutant | Weak suite |
|---|---|---|
| `weightKg <= 0` | `weightKg < 0` | Killed |
| `throw ...;` | `;` | Killed |
| `weightKg > 10` | `weightKg < 10` | Survived |
| `cost += ...` | `cost -= ...` | Survived |
| `orderTotal >= 50m` | `orderTotal < 50m` | Survived |
| `orderTotal >= 50m \|\| isMember` | `orderTotal >= 50m && isMember` | Survived |

All 4 kills are in the zero-weight guard. All 10 mutants in the price logic survived. The suite tests one error path and nothing else.

The improved suite asserts exact values, uses both sides of each boundary, and passes `isMember: true`:

```csharp
[Theory]
[InlineData(20, 1, 5)]       // light: base price only
[InlineData(20, 10, 5)]      // last weight with no surcharge
[InlineData(20, 11, 5.5)]    // first weight with a surcharge
[InlineData(20, 20, 10)]     // surcharge grows per kg
[InlineData(49.99, 5, 5)]    // just below free shipping
[InlineData(50, 5, 0)]       // free shipping starts here
public void Non_member_cost(decimal orderTotal, int weightKg, decimal expected) =>
    Assert.Equal(expected, Shipping.GetQuote(orderTotal, weightKg, isMember: false).Cost);

[Fact]
public void Member_ships_free_below_50() =>
    Assert.Equal(0m, Shipping.GetQuote(20m, 20, isMember: true).Cost);

[Fact]
public void Zero_weight_is_rejected()
{
    var ex = Assert.Throws<ArgumentOutOfRangeException>(
        () => Shipping.GetQuote(20m, 0, isMember: false));
    Assert.Equal("weightKg", ex.ParamName);
}
```

## Reading survivors

The survivors are the useful part, not the score. For each one, ask why no test failed:

| Reason | Do |
|---|---|
| Weak assertion | Assert the exact result |
| Missing input or boundary | Add that case |
| The code does not matter | Delete the code |
| Equivalent mutant | Accept it, or mark it |

**Equivalent mutant**: changed code, same behaviour. No test can kill it. The one survivor above is `weightKg > 10` to `weightKg >= 10`. At exactly 10 kg the surcharge is `(10 - 10) * 0.5 = 0`, so both versions give the same price.

A comment can ignore it, with a reason:

```csharp
// Stryker disable once Equality : at exactly 10 kg the surcharge is 0 either way
if (weightKg > 10)
```

The score becomes 100%, but at a price: `Equality` also hides the useful `weightKg < 10` mutant on that line. Use it rarely.

## Pseudo-tested code

A method is **pseudo-tested** when tests run it, but no test fails if its whole body is removed. It is the clearest case of "covered but not tested".

```csharp
public void ApplyVoucher(decimal amount)
{
    Total = Math.Max(0m, Total - amount);
}

[Fact]
public void Voucher_is_applied()
{
    var basket = new Basket(20m);
    basket.ApplyVoucher(5m);
    Assert.NotNull(basket);     // passes with an empty ApplyVoucher too
}
```

- Stryker's score for this class: 0%. Both tested mutants survived.
- Stryker skipped the "empty the block" mutant here, because the block holds other mutants. So look for methods where **every** mutant survived.
- Check by hand in a minute: empty the body (or return a default), run the tests. Still green means pseudo-tested. Undo the change.
- Vera-Pérez et al. (2018) found such methods in every project they studied. For most of the 101 they examined by hand, the developers would not have spent effort on more tests. So check whether the method matters before adding any.

## What a score does not tell you

| Limit | Why |
|---|---|
| The code does the right thing | Mutants start from the code as written. If the rule is wrong and the tests agree with it, the score is still high |
| Missing features | Code that was never written has no mutants. `GetQuote` accepts a negative `orderTotal`, and nothing in the report says so |
| 100% is reachable | Equivalent mutants. Tools cannot reliably find them |
| Which survivor matters | A log message and a price count the same |
| Two scores compare | Tools and settings create different mutants |
| The parts work together | It judges the tests you ran, usually unit tests. See [integration tests](0009_integration_tests.md) |

**Cost**: up to one test run per mutant. Stryker lowers this by running only the tests that cover each mutant (`perTest`, the default). For the short method above `dotnet test` takes about 0.4 s and the whole Stryker run about 8 s. The cost grows with both code size and test time.

- Run it on important logic: prices, permissions, calculations. Not on the whole system.
- In a pull request, use `--since`. Google does the same: it mutates changed, covered lines and shows a few mutants in code review.
- Needs a fast, stable suite. A flaky test kills mutants by accident.
- Poor fit for end-to-end tests: too slow.

There is no standard good score. Stryker's report colours use 80 (high) and 60 (low) by default. Those are defaults, not evidence.

## Recognising it in an existing suite

| Check | Strong | Weak |
|---|---|---|
| Change `>=` to `>` in the method, run the tests | A test fails | All green |
| Empty the method body, run the tests | A test fails | All green: pseudo-tested |
| Survivors in the report | Few, each explained | Whole blocks of price or permission logic |
| Where the kills are | In the main behaviour | Only in guard clauses |

No tool available? The first two checks need only an editor.

## Questions

> [!question]
> What does a surviving mutant tell you?

> [!answer]-
> The code changed and no test failed. Either an assertion is weak, an input is missing, the code does not matter, or the mutant is equivalent.

> [!question]
> What is an equivalent mutant?

> [!answer]-
> A mutant whose code differs but whose behaviour is the same. No test can kill it, so 100% may be out of reach.

> [!question]
> What is a pseudo-tested method, and how do you check for one by hand?

> [!answer]-
> Tests run it, but none fails if its body is removed. Empty the body and run the tests: still green means pseudo-tested.

> [!question]
> Two suites both have 100% coverage. One scores 28.57% and one 92.86% on mutation. What is the likely difference?

> [!answer]-
> The first runs the code but does not check it: weak assertions and missing inputs. The second asserts exact values at the boundaries.

> [!question]
> Can a suite have a high mutation score while the program is wrong?

> [!answer]-
> Yes. Mutants start from the code as written. A wrong rule that the tests agree with, or a feature that was never written, does not lower the score.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 3, pp. 90–93 (idea, useless mutants, cost, use on sensitive parts).
- Stryker docs: [getting started](https://stryker-mutator.io/docs/stryker-net/getting-started/), [configuration](https://stryker-mutator.io/docs/stryker-net/configuration/), [mutations](https://stryker-mutator.io/docs/stryker-net/mutations/), [ignoring mutants](https://stryker-mutator.io/docs/stryker-net/ignore-mutations/), [states and metrics](https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/), [equivalent mutants](https://stryker-mutator.io/docs/mutation-testing-elements/equivalent-mutants/), [StrykerJS](https://stryker-mutator.io/docs/stryker-js/introduction/)
- [A Comprehensive Study of Pseudo-tested Methods](https://arxiv.org/abs/1807.05030), Vera-Pérez et al., 2018
- [State of Mutation Testing at Google](https://research.google/pubs/state-of-mutation-testing-at-google/), Petrović and Ivanković, 2018
- Scores are real output from Stryker.NET 5.2.0 (`-t mtp`) on .NET SDK 10.0.116, xunit.v3 4.0.4, Linux x64. The weak suite scored the same on xUnit 2.9.3 with the default runner. The empty `ApplyVoucher`, the disable comment and `--break-at 60` were run too. `--since` was not run.
