# Test Quality Checklist

Yes/no criteria for judging the tests of one method, endpoint or user journey. Each links to the page that explains it.

The books do not score tests. The criteria come from the sources shown. The split into gates and points, and the way of counting, are mine.

## How to use it

Judge the **code under test**, not each test alone. Ten good tests of one input still leave the rest untested.

1. **List the cases that matter**, from the specification, before reading the tests. Read the tests first, and it is easy to list only what they already do. Include hidden inputs: stored data, caller, clock. See [combining inputs](0002_combining_inputs.md).
2. **Apply the gates** to each test. A test that fails a gate checks nothing, so it does not count.
3. **Count** the listed cases that the remaining tests check.
4. **Answer the points** for each level that applies.

$$\text{case score} = \frac{\text{cases checked}}{\text{cases that matter}}$$

- Keep the case list with the score. Two people can prune differently. Without the list, scores do not compare.
- Mark a question "not applicable" when it is. Do not count it as a no.
- Do not add the coverage percentage to the score. Low coverage proves a gap. High coverage proves little: the example in [combining inputs](0002_combining_inputs.md#compare-an-existing-suite) has 100% branch coverage and 6 of 14 cases checked.

Source column: "p." is a page in Aniche (2022). "O p." is a page in Osherove, *The Art of Unit Testing* (2024). "Guide" means it comes from other sources or test runs on the linked page.

## Gates: does this test count?

One "no" and the test does not count.

| # | Question | How to check | Source |
|---|---|---|---|
| G1 | Does it assert a specific expected result, error or state change? | Read the asserts, also inside helpers. Only `NotNull`, `> 0` or "did not throw" is a no. Exception: the name says that not throwing is the point | p. 261, O p. 157, [ladder](0011_good_tests_and_test_smells.md#strength-ladder) |
| G2 | Can the assertion fail? | Awaited. Not in a `catch`. Not looping over a list that may be empty. No `expect(locator).toBeTruthy()`, no `expect(promise).toBeTruthy()`. Not only inside a callback or event listener | Guide, [cannot fail](0011_good_tests_and_test_smells.md#assertions-that-cannot-fail) |
| G3 | Does it check something the production code did? | Trace the asserted value. A value the test gave to `.Returns(...)`, unchanged, is a no | p. 159, [testing the mock](0007_when_to_use_test_doubles.md#tests-that-test-the-mock) |
| G4 | Does it run in CI? | Search for `Skip =`, `Assert.Skip`, `Explicit = true`, `test.skip` | Guide, [smells](0011_good_tests_and_test_smells.md#smells-that-hide-bugs) |

In doubt? **Break the code and run the test** (pp. 261–262). Still green: it does not count for that behaviour.

Some tests count only for part of what they claim:

| Claim | Counts only if | Source |
|---|---|---|
| "This query works" | It runs on a real database. For raw SQL and constraints, the same engine as production | pp. 20–21, 239, [real engine](0009_integration_tests.md#use-the-real-database-engine) |
| "This endpoint saves" | The stored row is read back: new `DbContext`, or through the API | Guide, [status only](0009_integration_tests.md#status-code-only-is-not-enough) |
| "This journey works end to end" | Your own API is not mocked, and the stored result is checked | Guide, [outcome](0010_end_to_end_tests.md#assert-the-outcome-not-the-toast) |

## Any level: are the right cases there?

Answer from the case list.

| # | Question | How to check | Source |
|---|---|---|---|
| A1 | Is every valid partition of each input used? | Match tests to partitions | pp. 35–37 |
| A2 | Is each boundary tested on both sides? | Look for the exact values: 9 and 10, not 5 and 15 | pp. 37–39 |
| A3 | Is each invalid value tested, one per test? | One bad input, the rest valid | pp. 39–40 |
| A4 | Are inputs that share a rule tested together? | All conditions true, then each one false alone | p. 56, Guide, [pruning](0002_combining_inputs.md#pruning) |
| A5 | Is each kind of output produced? | Empty, one, many, error | pp. 36–37 |
| A6 | Does every `bool` and enum input take each value that matters? | List the arguments across all tests | Guide, [branch traps](0003_code_coverage.md#traps-in-the-branch-number) |
| A7 | Is everything the call changes asserted? | List the [exit points](0000_testing_principles_and_levels.md#entry-points-and-exit-points): returned fields, state, outgoing calls. Match a test to each | p. 261, O pp. 9–12 |
| A8 | Is the expected value worked out from the requirement? | A literal, not a copy of the formula. No loop, `if` or `+` | O pp. 153–156, Guide, [ladder](0011_good_tests_and_test_smells.md#strength-ladder) |

A1 to A6 explain **why** a case score is low. If you add up points, count either the case score or A1 to A6, not both.

## Unit tests

| # | Question | How to check | Source |
|---|---|---|---|
| U1 | Are business rules tested here, without the whole system running? | Find the lowest-level test for each rule | p. 24 |
| U2 | Are loops and lists tested with zero, one and many items? | Read the inputs | p. 75 |
| U3 | After a rejected call, is the state checked as unchanged? | An assert after `Assert.Throws` | Guide, [contracts](0006_contracts_and_validation.md#from-contract-to-tests) |
| U4 | Is the failure of each outside dependency tested? In a loop: do the other items still go out? | Search for `.Throws`, `ThrowsAsync` | pp. 157–158 |
| U5 | Are entities, records and lists real, not mocked? | Search for `Substitute.For<`. An entity that needs many others is an exception | p. 161 |
| U6 | Do checks on outgoing calls use real arguments? | `Arg.Any` inside `Received` on a computed value is a no | Guide, [accepts anything](0007_when_to_use_test_doubles.md#the-assertion-accepts-anything) |
| U7 | Is time controlled? | `TimeProvider`, not `DateTime.Now`. In TypeScript: a parameter, or `vi.useFakeTimers()` | pp. 164–166 |
| U8 | Important logic only: is each surviving mutant explained? | `dotnet stryker -t mtp -m "**/File.cs"` | pp. 90–93, [survivors](0004_mutation_testing.md#reading-survivors) |
| U9 | Are calls checked only where they leave your code, on one double per test? | `Received` or `toHaveBeenCalled` on a method that returns data is a no | O pp. 88–89, 118–119 |

## UI component tests

| # | Question | How to check | Source |
|---|---|---|---|
| C1 | Does the test check what changed on the page? | "The click handler was called" is a no. A callback prop to the parent is fine: check its arguments | O p. 143 |
| C2 | Are loading, error and empty states tested? | Look for a request that fails | Guide, [waiting](../languages/javascript/testing/0007_react_components.md#waiting-for-the-ui) |
| C3 | Are elements found by role, label or text? | `querySelector` or a class name is a no | Guide, [finding elements](../languages/javascript/testing/0007_react_components.md#finding-elements) |

## Integration tests

| # | Question | How to check | Source |
|---|---|---|---|
| I1 | Does each doubled dependency have a test of the real one? | List the doubled interfaces | [Guide](0007_when_to_use_test_doubles.md#replace-or-keep) |
| I2 | Does each validation rule have a `400` test that also checks nothing was saved? | List the rules on the request type | p. 114 (test validation), Guide, [validation](0006_contracts_and_validation.md#testing-it) |
| I3 | Are "not found" and "conflict" results tested? | List the non-2xx returns in the endpoint | [Guide](0006_contracts_and_validation.md#where-each-check-goes-in-a-web-api) |
| I4 | Are anonymous and forbidden callers tested? | Search for `Unauthorized`, `Forbidden` | [Guide](0009_integration_tests.md#what-it-must-assert) |
| I5 | Does each condition in a query have a row that fails only that condition? | Compare the seed with `WHERE` and `JOIN` | pp. 229–230 |
| I6 | Do nullable columns in conditions have a `NULL` row? | Same | p. 230 |
| I7 | Is the exact set of rows asserted, and a case with no match? | `NotEmpty` is a no | [Guide](0009_integration_tests.md#worked-example) |
| I8 | Is data cleaned before each test? | Read the fixture. Run the suite twice | pp. 233–237 |
| I9 | Does at least one test use the app's real registrations? | `WebApplicationFactory`, or the real setup method | [Guide](0009_integration_tests.md#component-test) |

## End-to-end tests

| # | Question | How to check | Source |
|---|---|---|---|
| E1 | Does the page's core journey have a test? | List what users come to do. Match tests | pp. 24–25, 242 |
| E2 | Are only journeys tested here, not every rule? | Validation messages tested one by one is a no | pp. 24–25, [journeys](0010_end_to_end_tests.md#choosing-journeys) |
| E3 | Do assertions wait by themselves? | `waitForTimeout` or `expect(await` is a no | p. 260, [waiting](0010_end_to_end_tests.md#waiting) |
| E4 | Does each test create its own data? | Run twice on one server | pp. 251–252 |
| E5 | Are locators stable? | `div > div:nth-child(3)` is a no | pp. 252–253, [locators](0010_end_to_end_tests.md#locators) |
| E6 | Do flaky tests fail CI? | `failOnFlakyTests`, or no retries | [Guide](0010_end_to_end_tests.md#retries-hide-flakiness) |

## Can the suite be trusted and kept?

These do not find bugs. They decide if people keep using the tests.

| # | Question | How to check | Source |
|---|---|---|---|
| M1 | Does each test pass alone and in any order? | `dotnet test --filter-method "Namespace.Class.Method"`. Faked globals and static state are reset in a hook, not on the last line of the test | p. 259, O pp. 173, 239–240 |
| M2 | Same result every run? No fixed waits? | Search for `Thread.Sleep`, `Task.Delay` | p. 260 |
| M3 | One behaviour per test? | Several asserts on one outcome are fine | pp. 259, 268, O pp. 158–160 |
| M4 | Do name and data show why the result is expected? | Read it without opening other files. The name gives unit, scenario and expectation | pp. 262–264, 269, O pp. 188–189 |
| M5 | Does it survive a refactoring? | Exact long strings, an order nobody promised, or many `Received` checks is a no | pp. 266–267, 270–272, O pp. 177–181 |
| M6 | Are fast, stable tests separate from tests that need a database or network? | Read the project list | O pp. 17, 158 |
| M7 | Are flaky tests out of the main build, with a limit? | Search for the trait. Ask how long each has been there | O p. 163, Fowler (limit), [flaky](0016_maintaining_tests.md#handling-a-flaky-test) |
| M8 | Is a red build believed, by everyone, without one person interpreting it? | Look at the last ten red builds | O p. 201, [signs](0014_testing_strategy.md#signs-of-trouble) |

## Worked example

The nine tests from [combining inputs](0002_combining_inputs.md#compare-an-existing-suite):

| Step | Result |
|---|---|
| Cases that matter | 14 |
| Gates | D and E fail G1: they only assert `fee > 0`. Seven tests count |
| Cases checked | 6 of 14: **43%** |
| Why | A2 is no: 0 of 10 boundary values. A3 is no: weight 0 is never tested. A4 is no: express with a high total is never tested |
| Coverage | 100% line and branch |

## Questions

> [!question]
> A test fails a gate. What happens to it in the count?

> [!answer]-
> It does not count. It checks nothing, so its case is not "checked".

> [!question]
> Why write the case list before reading the tests?

> [!answer]-
> The list comes from the specification. Reading the tests first makes it easy to list only what they already do.

> [!question]
> Why keep coverage out of the score?

> [!answer]-
> High coverage proves little. The example has 100% branch coverage with 6 of 14 cases checked. Low coverage is still useful: it proves a gap.

> [!question]
> An endpoint test checks `201` and the response body. Does it prove that the endpoint saves?

> [!answer]-
> No. It counts for that claim only if the stored row is read back.

## Sources

- Aniche (2022), *Effective Software Testing*. Pages are in the tables.
- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed. Pages marked "O" in the tables.
- "Guide" rows: the linked page lists its own sources.
