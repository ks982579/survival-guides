# Good Tests and Test Smells

How to judge a test by reading it: is the assertion strong enough, and does the test have a known smell. Each item says what it looks like in C#, why it hurts, and the fix. Basics (Arrange-Act-Assert, naming) are in [testing basics](../languages/c_sharp/tooling/0007_testing_basics.md). What to do when a test fails or is flaky: [maintaining tests](0016_maintaining_tests.md).

**Do you trust the test?** Two signs that you do not: it fails and you ignore it, or it passes and you still check by hand (Osherove, p. 150).

## Weak assertions

A test can run every line and prove almost nothing. Rules: first hour free, then €2.00 per started hour, members get 25% off, VAT is 23%.

```csharp
public record Bill(decimal Net, decimal Vat, decimal Total);

public static Bill Charge(double hours, bool member)
{
    decimal net = (decimal)Math.Ceiling(Math.Max(0, hours - 1)) * 2m;
    if (member) net *= 0.25m;               // bug: members pay 25%, not 75%
    decimal vat = Math.Round(net * 0.23m, 2);
    return new Bill(net, vat, net + vat);
}

[Theory, InlineData(3, true), InlineData(3, false)]
public void Charge_works(double hours, bool member) => Assert.NotNull(Tariff.Charge(hours, member));
```

Both cases pass. Coverage of `Charge`: 100% of lines, 100% of branches. The bug is still there.

### Strength ladder

Each assertion, run against the buggy code with `hours: 3, member: true`. Weakest first:

| Assertion | Result | What it proves |
|---|---|---|
| None | Passes | It did not throw |
| `Assert.NotNull(bill)` | Passes | An object came back |
| `Assert.True(bill.Total > 0)` | Passes | Right sign |
| `Assert.Equal(bill.Net + bill.Vat, bill.Total)` | Passes | The fields agree with each other |
| `Assert.Equal(4m * 0.25m, bill.Net)` | Passes | Nothing: it copies the formula, bug included |
| `Assert.Equal(new Bill(3.00m, 0.69m, 3.69m), bill)` | **Fails** | Every field, against values worked out from the rules |

```
Expected: Bill { Net = 3.00, Vat = 0.69, Total = 3.69 }
Actual:   Bill { Net = 1.00, Vat = 0.23, Total = 1.23 }
```

- Assert **everything the call changes**: all returned fields, stored state, calls to other systems. Check only `Net`, and a VAT bug passes.
- Work out the expected value from the requirement, not from the code. The book also allows named variables, `value * tax` (p. 266). A literal with a comment is safer: `250m // 2500 * 0.1`.
- `Assert.NotNull` is fine as a first line before stronger checks. As the only assertion, it is a smoke test.
- Sometimes a weaker check is right: random output, or a [property](0005_property_based_testing.md) that must hold for all inputs.

### Strong assertion, wrong input

This exact assertion also **passes** against the bug:

```csharp
Assert.Equal(new Bill(4.00m, 0.92m, 4.92m), Tariff.Charge(hours: 3, member: false));
```

Non-members do not touch the broken line. A good test needs both: a strong assertion **and** the inputs that matter. For which inputs, see [combining inputs](0002_combining_inputs.md).

### Assertions that cannot fail

They look strong. All of these passed, though the code under test was wrong:

| In the test | Why it passes | Fix |
|---|---|---|
| `Assert.ThrowsAsync<ArgumentException>(...)` without `await` | Nobody looks at the returned task | `await` it. Analyzer `xUnit2021` makes this a build error by default |
| `try { Open(-1); } catch (ArgumentException e) { Assert... }` | No exception, so no assertion runs | `Assert.Throws<ArgumentException>(() => Open(-1))` |
| `Assert.All(bills, b => ...)` or a `foreach` with asserts | The list is empty | First assert the count, or the exact list |

### Break it on purpose

The fastest check of any test. Change the code (flip a `<`, delete a line, return a default) and run the test. Still green? The test does not check that behaviour. Undo the change. [Mutation testing](0004_mutation_testing.md) automates this.

## What good tests have in common

| Principle | Check in an existing test | Fix if not |
|---|---|---|
| **Fast** | Do people run the suite before each commit? | Move slow tests to their own project |
| **Cohesive** | One behaviour, one reason to fail? | Split |
| **Independent** | Passes alone, and in any order? | Each test builds its own state |
| **Has a reason to exist** | Which bug would it catch? | Delete it |
| **Repeatable** | Same result every run? | See [flaky](#flaky) |
| **Strong assertions** | Checks every outcome, exactly? | See the ladder |
| **Breaks when behaviour changes** | Break it on purpose | Stronger assertion, or missing input |
| **Clear failure** | Is the cause plain from the name and message? | Better name, more specific assertion |
| **Easy to write** | How many lines of setup? | Builders, fixtures, or a [more testable design](0008_designing_for_testability.md) |
| **Easy to read** | Can you see why the expected value is right? | Named values, builder |
| **Easy to change** | Does a refactoring break it? | Test behaviour, [fewer mocks](0007_when_to_use_test_doubles.md) |

**Slow tests still need a schedule** (p. 259). Fast tests: all the time. Slow tests: when you change the code they cover, before you commit, and in CI.

**One assertion per test?** The book strongly disagrees with that rule. Its view: one **behaviour** per test, with as many assertions as it needs. Compare a whole `record`, or use `Assert.Multiple` to report all failures at once.

Osherove is stricter: one **outcome** per test. A method that returns a value and also calls another system gets two tests, each with a clear name. Several asserts on one returned object are fine. His hint: if the first assert fails, do you still care about the next? Then split (pp. 158–160).

## Test smells

A **test smell** is a sign of a deeper problem, not proof of one.

### Smells that hide bugs

| Smell | Looks like | Why it hurts | Fix |
|---|---|---|---|
| **No or weak assertion** | Only `Assert.NotNull`, or no `Assert` | Bugs pass | Exact expected values |
| **Copied formula** | Expected value computed like the code does | Same bug on both sides | Literal value from the requirement |
| **Logic in the test** | `if`, `switch`, `try/catch`, loops, `+` in the expected value | A branch may skip the assert, or [repeat the bug](#logic-in-the-test) | One test per case, or `[Theory]` |
| **Only "does not throw"** | A call, no assert | Wrong results pass | Assert the result. If not throwing is the point, say so in the name, and keep these few (Osherove, p. 157) |
| **Happy path only** | No `Throws`, no empty, null or boundary input | Error paths are untested | Add the missing [partitions](0001_choosing_test_cases.md) |
| **Skipped for good** | `[Fact(Skip = "fix later")]`, `Assert.Skip("fix later")`, `[Fact(Explicit = true)]` (last two: v3) | Looks like a test, checks nothing | Fix or delete |

### Logic in the test

Rule: the first hour is free, 1.0 included. The code says `hours < 1`, a bug. This test **passes**:

```csharp
foreach (double hours in new[] { 0.5, 1, 1.5 })
{
    if (hours < 1) Assert.True(Tariff.IsFree(hours)); // same mistake as the code
    else Assert.False(Tariff.IsFree(hours));
}
```

As a `[Theory]` with `InlineData(0.5, true)`, `InlineData(1, true)`, `InlineData(1.5, false)`, the case `hours: 1` **fails**. Its name also says which input broke.

- Pick inputs so simple that you can write the expected value by hand (Osherove, p. 154).
- Helpers and hand-written fakes hold logic too. If it must be complex, test the helper (Osherove, p. 156).
- A big random or multithreaded test? Add it beside the simple tests, not instead of them, in its own project (Osherove, p. 156).

### Smells that cause false alarms

| Smell | Looks like | Why it hurts | Fix |
|---|---|---|---|
| **Sensitive assertion** | Exact match on a long message, HTML or JSON | A comma breaks it | Assert only the part that matters |
| **Order dependence** | `static` state, tests named `Step1`, `Step2` | Fails alone or in another order | Fresh state per test |
| **Resource optimism** | Assumes a database, file or service is there | Fails with no clear reason | Start it in a fixture, or replace it |
| **Fixed wait** | `Thread.Sleep(2000)`, `Task.Delay(2000)` | Too short on a slow machine | Await the operation, or poll with a time limit |
| **Real clock** | `DateTime.Now` in the code under test | Fails at some hour or date | Pass in a `TimeProvider` |
| **Other changing input** | `Random`, `Guid.NewGuid()`, machine name | Each run is a different test (Osherove, p. 160) | Fixed value, or a [property](0005_property_based_testing.md) with a logged seed |

Sensitive assertion, after somebody edited the greeting:

```csharp
Assert.Equal("Thanks Ada, you pay EUR 36.00. See you soon.", message); // fails: "Thanks Ada! You pay ..."
Assert.Contains("EUR 36.00", message);                                 // passes
```

Strong and sensitive are different. Be exact about what the requirement says, and loose about the rest. The same goes for order and extra fields: [overspecification](0016_maintaining_tests.md#overspecification).

Many tests check the same text? Put the format in one helper. New wording then changes one line:

```csharp
static void AssertShowsTotal(string receipt, decimal total) =>
    Assert.Contains(FormattableString.Invariant($"EUR {total:0.00}"), receipt);
```

Order dependence. `Counter.Tickets` is `static`:

```csharp
[Fact] public void A_first_ticket()  { Counter.Tickets++; Assert.Equal(1, Counter.Tickets); } // passes alone
[Fact] public void B_second_ticket() { Counter.Tickets++; Assert.Equal(2, Counter.Tickets); } // fails alone
```

Run together, the order decides, and xUnit does not go by name. I put this class in two v3 projects. In one, A ran first and both passed. In the other, B ran first and both failed. xUnit gives [each test a new class instance](../languages/c_sharp/tooling/0009_xunit_fixtures_and_parallelism.md#one-test-class-instance-per-test), but `static` state survives.

Real clock: the fix is on [designing for testability](0008_designing_for_testability.md#the-clock-timeprovider).

**Outside service that may be down?** Use a double. If the test must call the real one, skip it when the service is unreachable, and report why (p. 269). A skipped run proves nothing, so watch how often it happens.

### Smells that waste time

| Smell | Looks like | Why it hurts | Fix |
|---|---|---|---|
| **Eager test** | Many acts, many unrelated asserts | The first failure hides the rest | Split by behaviour |
| **Unclear assertion** | `Assert.True(total == 3.69m)` | Says `Expected: True, Actual: False` | `Assert.Equal(3.69m, total)` says `Actual: 1.23` |
| **Mystery guest** | `Load("test4.json")`, a magic ID in a shared database | The reason for the result is not in the test | Build the data in the test, or name what matters |
| **Magic value** | `Quote("xK9!", [], 0)` | What is `0`? Does `xK9!` matter? | Name it: `noExtras`, `sunday`. Say what does **not** matter too: `"any plate"` (Osherove, pp. 189–190) |
| **Act inside the assert** | `Assert.Equal(3m, Charge(3, true).Net)` in a long line | Hard to read and to debug | `Bill bill = Charge(...)` first (Osherove, p. 190) |
| **General fixture** | One big setup, each test uses a bit | Which part matters? Doubles made there are easy to miss (Osherove, p. 191) | A builder with defaults; set only what matters |
| **Duplication** | Same ten lines in every test | One change, many edits | Helper, builder or `[Theory]` |

**Test data builder**: makes a valid object with defaults. The test sets only what matters to its case (pp. 264–266). In C#, optional parameters are enough:

```csharp
static Order AnOrder(decimal total = 100m, string country = "IE", CustomerType customer = CustomerType.Person) =>
    new(total, country, customer);
Order order = AnOrder(customer: CustomerType.Company); // the reader sees what this test is about
```

Do not chase every repeated line. The book accepts a little duplication. Google's testing chapter prefers tests that are descriptive over tests that never repeat ("DAMP, not DRY"). Osherove wants DRY in tests too, through helper methods, but not when it hurts reading (p. 175). When the two clash, trust wins: repeat a literal rather than compute it (p. 155).

## Flaky

A **flaky test** passes and fails with no change to the code. People stop trusting it, then stop reading failures.

Causes in a study of fixes to flaky tests in open source projects (Luo et al., 2014; 161 classified fixes):

| Cause | Share | In .NET |
|---|---|---|
| Not waiting properly for async work | 45% | `Task.Delay`, task not awaited |
| Concurrency | 20% | Shared state, parallel test classes |
| Test order | 12% | `static` fields, shared database rows |

- 78% were flaky from the day they were written. Run a new test many times before merging.
- 24% of the fixes changed the code under test, and most of those fixed a real bug. Do not only retry or delete: find the cause.
- To find order dependence, run the test alone, then with the whole suite.

Browser waiting is in [end-to-end tests](0010_end_to_end_tests.md#waiting). What to do with a flaky test: [handling a flaky test](0016_maintaining_tests.md#handling-a-flaky-test).

## Questions

> [!question]
> A method has 100% line and branch coverage. Its only assertion is `Assert.NotNull`. What is proven?

> [!answer]-
> That it returned an object and did not throw for those inputs. Wrong values still pass.

> [!question]
> Why is `Assert.Equal(4m * 0.25m, bill.Net)` a bad check of a discount?

> [!answer]-
> It copies the formula from the code, so it has the same bug. Work out the value from the requirement: 25% off €4.00 is €3.00.

> [!question]
> An exact assertion on a non-member's bill passes, but members are charged wrongly. What is missing?

> [!answer]-
> The input. A strong assertion only covers the cases you run. Test a member too.

> [!question]
> Why can `Assert.All(items, ...)` pass when the code is broken?

> [!answer]-
> An empty list has nothing to check. Assert the count or the exact list first.

> [!question]
> Strong or sensitive: what is the difference?

> [!answer]-
> Strong is exact about what the requirement says. Sensitive also depends on details that do not matter, so harmless changes break it.

> [!question]
> What is the fastest way to find out whether a test checks anything?

> [!answer]-
> Break the code on purpose and run it. If it stays green, it does not check that behaviour.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 10: principles pp. 259–267 (strong assertions p. 261, break on purpose pp. 261–262, builders pp. 264–266); smells pp. 267–272 (one-assertion rule p. 268, resource optimism and mystery guest pp. 268–269, general fixture p. 269, sensitive assertions pp. 270–272). "Copied formula", "happy path only", "skipped", "logic in the test" and the assertions that cannot fail are not from its smell list.
- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed.: trust p. 150; logic in tests pp. 153–156; false trust pp. 156–161; DRY p. 175; magic values and separate act pp. 189–191; setup pp. 191–192.
- [Luo et al. (2014), An Empirical Analysis of Flaky Tests](https://mir.cs.illinois.edu/marinov/publications/LuoETAL14FlakyTestsAnalysis.pdf) (causes, 78%, 24%)
- [Microsoft Learn: unit testing best practices](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-best-practices) (no logic in tests, one act, clock seams)
- [xUnit2021](https://xunit.net/xunit.analyzers/rules/xUnit2021), [`TimeProvider`](https://learn.microsoft.com/en-us/dotnet/standard/datetime/timeprovider-overview)
- [Software Engineering at Google, ch. 12](https://abseil.io/resources/swe-book/html/ch12.html) (no logic, DAMP)
- Outputs are real: .NET SDK 10.0.116, xunit.v3 4.0.4, coverlet.MTP 10.1.1, Linux x64. The unawaited `ThrowsAsync` test ran with `xUnit2021` suppressed.