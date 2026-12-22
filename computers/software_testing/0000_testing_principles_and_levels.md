# Testing Principles and Levels

What to test, how much, at which level, and how to judge tests that already exist. This guide holds the ideas. Tool details are in the C# guide: [testing basics](../languages/c_sharp/tooling/0007_testing_basics.md) (terms, doubles, AAA), [xUnit](../languages/c_sharp/tooling/0008_unit_testing_xunit.md), [integration testing](../languages/c_sharp/tooling/0012_integration_testing_aspnet_core.md), [Playwright](../languages/c_sharp/tooling/0016_playwright_setup.md). For TypeScript: [Vitest](../languages/javascript/testing/0000_vitest_basics.md).

Main source: Aniche, *Effective Software Testing* (2022). "Book" means this one. Examples are C# with xUnit v3, and TypeScript for Playwright. The test code itself is nearly the same in v2: see [v2 or v3](../languages/c_sharp/tooling/0008_unit_testing_xunit.md#which-xunit-v2-or-v3).

Second source: Osherove with Khorikov, *The Art of Unit Testing*, 3rd ed. (2024). Cited as "Osherove, p. N".

Pages, in reading order:

1. Testing principles and levels (this page)
2. [Choosing test cases](0001_choosing_test_cases.md): partitions and boundaries
3. [Combining inputs](0002_combining_inputs.md): how many tests a method needs
4. [Code coverage](0003_code_coverage.md): what it proves and does not
5. [Mutation testing](0004_mutation_testing.md): do the tests notice a bug?
6. [Property-based testing](0005_property_based_testing.md): generated inputs
7. [Contracts and validation](0006_contracts_and_validation.md)
8. [When to use test doubles](0007_when_to_use_test_doubles.md)
9. [Designing for testability](0008_designing_for_testability.md)
10. [Integration tests](0009_integration_tests.md)
11. [End-to-end tests](0010_end_to_end_tests.md)
12. [Good tests and test smells](0011_good_tests_and_test_smells.md)
13. [Test quality checklist](0012_test_quality_checklist.md)
14. [Legacy code and production](0013_legacy_code_and_production.md): untested code, monitoring
15. [Testing strategy](0014_testing_strategy.md): which levels to combine, and delivery pipelines
16. [Introducing tests to a team](0015_introducing_tests_to_a_team.md)
17. [Maintaining tests](0016_maintaining_tests.md): why tests fail, and what to do

## Effective and systematic

| Word | Book's meaning (pp. 15–16) | Opposite |
|---|---|---|
| **Effective** | The right tests: most bugs found for the least effort | Many tests that can never fail |
| **Systematic** | Any developer who follows the process gets the same test suite | Ad hoc: test whatever comes to mind |

The second is an ideal. The book admits that two testers may still differ, because experience matters (p. 59).

A framework such as xUnit only **runs** tests. **Designing** test cases is the hard part, and the tool does not do it (p. 16).

## The process

Book's order (pp. 12–14). It is iterative: go back when a step teaches you something.

| Step | Question | Page |
|---|---|---|
| 1. Build with short test-first cycles | Does the code I just wrote work? | [TDD](../languages/c_sharp/tooling/0007_testing_basics.md#test-driven-development-tdd) |
| 2. Test from the specification | Is every rule and boundary checked? | [Choosing test cases](0001_choosing_test_cases.md) |
| 3. Test from the code | What did step 2 not execute? | [Code coverage](0003_code_coverage.md) |
| 4. Write larger tests where needed | Do the parts work together? | [Integration](0009_integration_tests.md), [end-to-end](0010_end_to_end_tests.md) |
| 5. Let tools search | Do the tests catch planted bugs? | [Mutation testing](0004_mutation_testing.md) |

The order of 2 and 3 matters. Coverage only sees code that exists. A rule nobody implemented has no line to cover. Only the specification shows it is missing.

## Principles

Book pp. 16–19, based on the ISTQB list (the software testers' certification body).

| Principle | Consequence |
|---|---|
| **Exhaustive testing is impossible** | 300 on/off flags give $2^{300}$ combinations, more than the atoms in the universe. Choose which inputs matter |
| **Know when to stop** | Too few tests miss bugs. Too many cost time. Use a criterion, not a feeling |
| **Vary the technique** (pesticide paradox) | Each technique leaves bugs it cannot see. Unit tests alone miss integration bugs |
| **Bugs cluster** | Some modules have far more bugs. Test those harder |
| **Tests show bugs, never their absence** | A green suite proves only the cases it checks |
| **Context is king** | A rocket, a web shop and a mobile app need different testing |
| **Verification is not validation** | Verification: the system is built right. Validation: it is the right system. A bug-free system can still be useless |

**Find the clusters** in your own data: past bug reports, and files that are fixed again and again. Poorly covered code is a suspect too (pp. 17–18, 90).

ISTQB's current syllabus (v4.0.1) calls the third one "tests wear out", with a narrower meaning: the same tests, repeated, find fewer new defects. It says repeating them is still useful for regression testing. It also has a principle the book's section leaves out: early testing saves time and money.

## Test levels

| | Unit | Integration | System (end-to-end) |
|---|---|---|---|
| **Runs** | One class or a small group. Nothing external | Your component plus one external part, such as a database | Everything: UI, services, database |
| **Good at** | Business rules, many input combinations | SQL, transactions, HTTP contracts, serialization | Proving a user can finish a task |
| **Speed** | Milliseconds | Slower: needs setup and cleanup | Slowest |
| **Flaky?** | Rarely | Sometimes | Most often |
| **Cannot see** | Bugs between the parts | Bugs elsewhere in the system | Which part is broken |

Book pp. 19–23. My additions: HTTP contracts, serialization, "sometimes" flaky, and the last row for integration and end-to-end.

**What is a unit?** Not always one method. Book: a small set of classes with no dependency on an external system or anything else you do not fully control (p. 20).

Osherove (pp. 6, 21) agrees that size does not matter. The unit is a **unit of work**: everything between one call from outside and a result that can be seen from outside. That can be one function or several modules.

### Entry points and exit points

The **entry point** is what the test calls. An **exit point** is a result someone outside can notice. There are three kinds (Osherove, pp. 10–12):

| Exit point | The test | Effort |
|---|---|---|
| **Return value**, or an error | Calls, then checks what came back | Lowest |
| **State change** that is visible from outside | Calls, then asks again: a property or another method | A little more |
| **Call to a dependency** you do not control | Replaces the dependency with a [mock](0007_when_to_use_test_doubles.md) and checks the call | Highest. Use it least |

One method can have all three:

```csharp
public decimal Return(string title, int daysLate)   // entry point
{
    Shelf.Add(title);                               // exit point: state
    if (daysLate > 0) mailer.Send($"{title} late"); // exit point: call to a dependency
    return daysLate * 0.50m;                        // exit point: return value
}
```

- **To find the tests a method needs, list its exit points.** Osherove writes at least one test for each (p. 9), then varies the inputs. A failure then names the broken result.
- A private method is not an exit point (Osherove, p. 174). See [private methods](0016_maintaining_tests.md#private-methods).

### Where unit ends and integration begins

The two books draw the line in different places.

| | Integration test means |
|---|---|
| Aniche | Your component plus one external part |
| Osherove (pp. 17–18) | Any test without **full control** of its real dependencies: database, network, files, but also the **real clock**, random numbers, threads, another team's code |

By the second definition, a test of one small method that reads `DateTime.Now` is an integration test: its result can change when the code did not. The fix is to [pass the clock in](0008_designing_for_testability.md#the-clock-timeprovider).

Quick check for a unit test. One "no" means it is probably an integration test (shortened from Osherove, pp. 16–17):

- Does it give the same result on any machine, on any day?
- Does it pass with no database, network or deployment?
- Does it pass when another team's code has a bug?
- Can anyone on the team run all of them with one command, in a few minutes?
- Can I delete or move one test without breaking another?

Integration tests are not worse. Keep them **apart** from unit tests (p. 17): [a safe green zone](0016_maintaining_tests.md#keep-a-safe-green-zone).

## Which level for which code

Ask what kind of bug could be there. Then use the lowest level that can show it.

| Code | Level | Why |
|---|---|---|
| Calculation, business rule, validation | Unit | Full control of inputs. Cheap to try every case that matters |
| Repository, SQL query, EF Core mapping | Integration, with a real database | Only the database knows if the query works |
| Client for an external API | Integration, against a sandbox | A mock repeats your own assumption about the API |
| Critical user journey: sign in, pay | End-to-end | A failure here hurts most |
| Business rule that can **only** be tested with everything running | Fix the design | The rule is mixed with infrastructure. See [designing for testability](0008_designing_for_testability.md) |

Book pp. 24–25. End-to-end tests are too expensive to repeat every rule. Pick journeys by risk: which parts would hurt most if they broke?

### Is manual testing still useful?

Yes, to **explore**: use the feature freely and look for surprises (pp. 23, 25). Not to repeat the same checks: automate those. My addition: turn each problem you find into an automated test.

## Pyramid or trophy?

| Shape | Most tests are | Argument |
|---|---|---|
| **Pyramid** | Unit | Fast, easy to write and control |
| **Trophy** | Integration | In many systems the hard part is connecting components, not logic |

- Book prefers the pyramid, and says the choice is largely a matter of taste, experience and context. The author knows of no scientific evidence for or against it (p. 26).
- Book's exception: an app that mostly stores, retrieves and shows data has little logic to unit test. Integration tests for the SQL plus end-to-end tests may be the better choice (pp. 25–26).
- Google suggests about 80% unit, 15% integration and 5% end-to-end, and says each team's mix will differ.
- Fowler: much of the debate comes from people using "unit test" and "integration test" for different things. Ask what they mean first.

How a mix goes wrong, and how to plan one: [testing strategy](0014_testing_strategy.md).

So the ratio alone does not show if a suite is good. Ask if each kind of bug has a test at a level that can catch it.

### Size instead of level

Google also sorts tests by what they may use. This is easier to check than "is this a unit?"

| Size | May use |
|---|---|
| **Small** | One process |
| **Medium** | Several processes and network calls, on one machine only |
| **Large** | Several machines |

A test with `WebApplicationFactory` and an in-memory database is small by process count. The same test with a database in a container is medium.

## Recognise it in a test suite

| Look for | Good sign | Bad sign |
|---|---|---|
| Inputs | Each test has a reason: a rule, a partition, a boundary | Random values, or the same happy path again |
| Level | Rules tested in unit tests. SQL tested on a real database | A query "tested" with a mocked repository |
| End-to-end tests | A few critical journeys | Every validation message checked through the browser |
| Variety | More than one level and technique | 95% coverage, unit tests only |
| Rejected input | Tests for what must **not** work | Only success cases |

## Questions

> [!question]
> What do "effective" and "systematic" mean for tests?

> [!answer]-
> Effective: the right tests, which find the most bugs for the least effort. Systematic: any developer who follows the process gets the same suite.

> [!question]
> Why test from the specification before looking at coverage?

> [!answer]-
> Coverage only sees code that exists. A rule nobody implemented has no line to cover. Only the specification shows it is missing.

> [!question]
> At which level do you test a repository with a complex SQL query, and why?

> [!answer]-
> Integration, with a real database. Only the database knows if the query works.

> [!question]
> What are the three kinds of exit point? Which is the hardest to test?

> [!answer]-
> A return value, a visible state change, and a call to a dependency. The call is the hardest: it needs a mock.

> [!question]
> A test of one method uses the real clock and nothing else. Unit or integration?

> [!answer]-
> Integration, by Osherove's definition: the test does not fully control the time, so its result can change when the code did not.

> [!question]
> A business rule can only be tested with the whole system running. What does that tell you?

> [!answer]-
> The design is the problem: the rule is mixed with infrastructure.

> [!question]
> When does the book prefer integration and end-to-end tests to unit tests?

> [!answer]-
> For an app that mostly stores, retrieves and shows data. It has little logic to unit test; the risk is in the flow from UI to database and back.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 1: process pp. 12–14; effective, systematic, automation pp. 15–16; principles pp. 16–19; levels pp. 19–23; choosing a level pp. 23–25; pyramid, trophy and test sizes pp. 25–27. Ch. 2: role of experience p. 59.
- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed., ch. 1: unit of work p. 6; exit points pp. 6–12; one test per exit point pp. 9–10; unit test checklist pp. 16–17; integration tests pp. 17–18; definition of a unit test p. 21. Ch. 8: private methods p. 174.
- [ISTQB Foundation Level syllabus v4.0.1](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf), section 1.3 (seven principles, "tests wear out")
- [Software Engineering at Google, ch. 11](https://abseil.io/resources/swe-book/html/ch11.html) (80/15/5 mix, small, medium and large tests)
- [On the diverse and fantastical shapes of testing](https://martinfowler.com/articles/2021-test-shapes.html), Martin Fowler (unclear terms behind the pyramid debate)
- My own reasoning, not from a source: coverage cannot show a missing rule as the reason for the step order, the `WebApplicationFactory` sizing, and the "recognise it" table.
