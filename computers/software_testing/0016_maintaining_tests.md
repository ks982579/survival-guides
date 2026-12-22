# Maintaining Tests

A test costs time each time you have to change it. This page: what to do when a test fails, how to stop one code change from breaking many tests, and how to handle a flaky test. "Osherove" is *The Art of Unit Testing*, 3rd edition. The smells themselves are in [good tests and test smells](0011_good_tests_and_test_smells.md).

## True and false failures

| Failure | Meaning |
|---|---|
| **True failure** | The test found a bug in the production code |
| **False failure** | It failed for any other reason |

These are the true and false positives from [test outcomes](../languages/c_sharp/tooling/0007_testing_basics.md#test-outcomes).

**Measure it:** write down each false failure and its reason. Many false failures over time mean tests that are hard to maintain (p. 166).

## A test fails: what now?

| Reason | How it looks | Do | Prevent |
|---|---|---|---|
| **Real bug** | The requirement still says what the test says | Fix the code | That is the test's job |
| **Bug in the test** | You debugged the code and it is right. Wrong expected value, wrong input, wrong call | [Fix it, then see it fail](#fix-a-buggy-test) | Test first. No [logic in tests](0011_good_tests_and_test_smells.md#logic-in-the-test) |
| **Out of date** | The feature changed on purpose | Change the test, or write a new one and delete the old | You cannot |
| **Conflict** | Two tests want different results from the same call | Ask who owns the requirement. Delete the wrong test | No need. Osherove calls it healthy |
| **API changed** | Same behaviour, new constructor or signature. In C#, the build fails | Update the call | [Factory method](#one-place-that-creates-the-object) |
| **Another test** | Fails alone, or only in the full run | Reset or separate the [shared state](#shared-state) | Each test makes its own data |
| **Flaky** | Red, then green, with no change | [Fix, convert or delete](#handling-a-flaky-test) | Control time, randomness, threads, network |

Only the first is a good reason to fail (pp. 150–153, 166–173).

- Decide the reason **before** you edit. Changing the expected value until it is green can hide a real bug.
- Conflict with a **feature toggle**: both behaviours exist, so both tests can stay (p. 166). My addition: a unit test sets the toggle it needs. A test against a deployed system runs only if the feature is on there.

### Fix a buggy test

A green test after your fix proves little. See it in both states (pp. 151–152):

1. Fix the test. It passes.
2. Put an obvious bug in the production code, one this test should catch.
3. Run it. It must **fail**. If not, the test is still wrong: go back to 1.
4. Remove the bug. It must pass. Commit.

Test-first gives you the red state for free.

## One place that creates the object

`SeatFinder` gets a second constructor parameter, a clock. Three tests, no behaviour change:

| The tests call | Build errors |
|---|---|
| `new SeatFinder([...])` in each test | 3, one per test |
| `MakeFinder(...)` | 1, in the factory method |

```
error CS7036: There is no argument given that corresponds to the required parameter 'clock' of 'SeatFinder.SeatFinder(IReadOnlyList<Seat>, TimeProvider)'
```

```csharp
private static SeatFinder MakeFinder(params Seat[] seats) => new(seats, TimeProvider.System); // the only line that changed

[Fact]
public void Counts_a_seat_at_the_limit() =>
    Assert.Equal(1, MakeFinder(new Seat("A1", 20m)).Count(20m));
```

- A **factory method** makes the object under test. A [test data builder](0011_good_tests_and_test_smells.md#smells-that-waste-time) makes its input. Same idea.
- Give doubles a factory method too. Their interfaces also change.
- **Object Mother**: a class of such methods, shared by many test classes.
- Factory method or setup method? See [xUnit fixtures](../languages/c_sharp/tooling/0009_xunit_fixtures_and_parallelism.md#prefer-factory-methods-to-constructor-setup) and [setup in JavaScript](../languages/javascript/testing/0001_setup_and_factory_functions.md).

## Shared state

Best: no shared state. If the code has a `static` cache you cannot remove yet, reset it before **each** test (p. 173). In xUnit, that is the constructor:

```csharp
[Collection("Holds")] // xUnit runs classes in parallel by default: they would reset each other's data
public class HoldTests
{
    public HoldTests() => Holds.Reset(); // runs before each test

    [Fact]
    public async Task One_hold()
    {
        Holds.Add("A1");
        await Task.Delay(50, TestContext.Current.CancellationToken); // stands for real work
        Assert.Equal(1, Holds.Count);
    }
}
```

A second class, `CheckoutTests`, uses the same static `Holds`. Both classes reset it. Three tests in total:

| | Result of 8 runs |
|---|---|
| Reset only | 2 of 3 tests failed, every run |
| Reset, and both classes in one `[Collection]` | All passed, every run |

**Never call one test from another.** If the first breaks, the second breaks too, for a reason nobody can see. Move the common steps to a helper method (pp. 169, 172).

## Private methods

A private method is an internal agreement. It may change at any time, and nothing outside should notice. Its test would notice (pp. 173–174).

Test it through the public method that uses it. That also shows that the caller uses it correctly. Is that hard?

| Situation | Do |
|---|---|
| Reachable with a few inputs | Test the public method |
| Much logic of its own, or its own fields | Extract a class with a clear job. Test that |
| No state | Make it `static` with a clear name, and public or `internal` |
| Other code would rely on it | Make it public. Now it is a promise: others may use it |
| Nothing public reaches it | Dead code. Delete it |

The last row is mine. `internal` needs `<InternalsVisibleTo Include="Cinema.Tests" />` in the project file. [Reflection](0008_designing_for_testability.md#signs-in-the-tests) is a sign that the class should be split.

The fee rule was a private method of `SeatFinder`. As its own class, each case is one line:

```csharp
public static class BookingFee
{
    public static decimal For(decimal price) => Math.Min(price * 0.10m, 3m);
}

[Theory, InlineData(29.90, 2.99), InlineData(30, 3), InlineData(31, 3)]
public void Fee_is_ten_percent_up_to_3_euro(decimal price, decimal expected) =>
    Assert.Equal(expected, BookingFee.For(price));
```

Keep one test that the total from `SeatFinder` includes the fee.

## Overspecification

An **overspecified** test checks *how* the code works, or details nobody asked for. It breaks when the behaviour is still right (p. 177).

| Looks like | Check this instead |
|---|---|
| Asserts private or internal state | The return value, or state a caller can see |
| Verifies that an internal method was called | The result that method helps to make |
| [Verifies a call to a stub](0007_when_to_use_test_doubles.md#check-the-result-or-check-the-call) | The result that uses the stub's answer |
| Many mocks in one test | One outcome per test. [Which style survives a refactoring](0007_when_to_use_test_doubles.md#the-test-that-copies-the-code) |
| Exact order, when order was not promised | The items, sorted by the test |
| Every field, when the test is about one | That field |
| Exact text | [The part that matters](0011_good_tests_and_test_smells.md#smells-that-cause-false-alarms) |

Osherove prefers to check a return value where there is one. Otherwise check visible state, or use a mock for a call that leaves your code (p. 179).

### Order and extra fields

`UpTo(20m)` returns the seats a customer can afford. Nobody promised an order. Three assertions against four versions of the code:

```csharp
// 1. Exact list
Assert.Equal([new Offer("C7", 13m), new Offer("A1", 10m)], offers);

// 2. Only the fields that matter, sorted by the test
Assert.Equal([("A1", 10m), ("C7", 13m)], offers.Select(o => (o.Id, o.Total)).OrderBy(o => o.Id));

// 3. Ignores order and extra fields
Assert.Equivalent(new[] { new { Id = "A1", Total = 10m }, new { Id = "C7", Total = 13m } }, offers);
```

| Version | 1. Exact list | 2. Chosen fields, sorted | 3. `Equivalent` |
|---|---|---|---|
| Original | Passes | Passes | Passes |
| Harmless: other order | **Fails** | Passes | Passes |
| Harmless: new `Row` field | **Fails** | Passes | Passes |
| **Bug**: also returns a seat over the limit | Fails | Fails | **Passes** |

Use 2. `Assert.Equivalent` also ignores extra **items**, unless you pass `strict: true`. Strict then rejects the extra field as well.

Is order part of the requirement ("cheapest first")? Then assert it.

**The sources pull in different directions.** Aniche: assert [everything the call changes](0011_good_tests_and_test_smells.md#strength-ladder). Osherove: assert only what this test is about. My way to have both: every promised field is checked exactly in **some** test, and the other tests leave it alone.

## Handling a flaky test

Causes are in [flaky](0011_good_tests_and_test_smells.md#flaky). This is what to do with one.

**1. Define and find.** Agree what "flaky" means. Osherove's example: run the suite 10 times with no code change. Any test with mixed results is flaky (p. 163).

```bash
for i in {1..10}; do
  dotnet test --no-build > /dev/null && echo pass || echo FAIL
done | sort | uniq -c
```

I ran this four times on a test that is flaky on purpose:

| Batch | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Failed runs of 10 | 0 | 2 | 1 | 1 |

The first batch looks healthy. A test that fails 1 run in 100 passes ten runs in a row about 90% of the time ($0.99^{10} \approx 0.90$). Ten clean runs prove little.

**2. Quarantine.** Take it out of the build that decides a release. Run it separately, so people still trust a red build:

```csharp
[Fact, Trait("Category", "Flaky")]
```

```bash
dotnet test --filter-not-trait "Category=Flaky"   # the main build
dotnet test --filter-trait "Category=Flaky"       # its own pipeline
```

The filters need Microsoft.Testing.Platform mode in [`global.json`](../languages/c_sharp/tooling/0008_unit_testing_xunit.md#which-xunit-v2-or-v3). Without it: `MSB1001: Unknown switch`. A test in quarantine protects nothing. Fowler: set a limit, such as 8 tests or one week.

**3. Fix, convert or kill** (p. 163):

| Choice | Means | Example |
|---|---|---|
| **Fix** | Control what varies | Insert the row the test needs. Pass in the clock |
| **Convert** | Test it at a lower level, with fewer real parts | Replace the remote service with a stub |
| **Kill** | Delete it | A newer test covers it, or it costs more than it gives |

- Look at the code before you kill. My flaky test made 50 voucher codes and expected no repeats. The code picks 4 random digits and never checks for repeats. The test was right: a real bug.
- The work already spent on a test is no reason to keep it.

### Keep a safe green zone

Put fast, stable tests in their own project, away from integration tests. There, people take red seriously. Mixed together, every failure can be blamed on the network (p. 158). CI runs the rest.

### Higher-level tests

More real dependencies mean more ways to fail: network, configuration, permissions, load, other systems (pp. 161–164).

- Undo what the test changed in shared systems.
- Do not rely on data from another test.
- Be able to recreate the environment from code.
- System of another company? Use a dummy you control, or a test account.
- Lower tests already cover it? Remove the high one. See [testing strategy](0014_testing_strategy.md).

## Questions

> [!question]
> You fixed a bug in a test and it is green. What is left to do?

> [!answer]-
> Put an obvious bug in the production code and see the test fail. Remove the bug and see it pass.

> [!question]
> Two xUnit classes reset the same static cache in their constructors. Why can they still fail?

> [!answer]-
> Classes run in parallel by default, so they reset each other's data. Put both in one `[Collection]`.

> [!question]
> A private method has a lot of logic. How do you test it?

> [!answer]-
> Extract it into a class with a clear job and test that class. If a few inputs reach it, test it through the public method.

> [!question]
> What can `Assert.Equivalent` miss when you compare lists?

> [!answer]-
> Extra items in the actual list. It ignores them unless `strict: true`.

> [!question]
> What are the three choices for a test in quarantine?

> [!answer]-
> Fix it, convert it to a lower-level test, or delete it.

## Sources

- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed.: why tests fail pp. 150–153; safe green zone p. 158; flaky tests pp. 161–164; false failures p. 166; API changes and factory functions pp. 166–169; test order and shared state pp. 169–173; private methods pp. 173–175; overspecification pp. 177–183.
- [Martin Fowler: Eradicating Non-Determinism in Tests](https://martinfowler.com/articles/nonDeterminism.html) (quarantine and its limits)
- [xUnit: Microsoft Testing Platform](https://xunit.net/docs/getting-started/v3/microsoft-testing-platform) (`--filter-trait`, `--filter-not-trait`), [running tests in parallel](https://xunit.net/docs/running-tests-in-parallel)
- Outputs and result tables are real: .NET SDK 10.0.116, xunit.v3 4.0.4, Linux x64.
