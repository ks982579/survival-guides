# Testing Basics

Test types, the words used about tests, what makes a test good, and test-driven development (TDD). The tools come next: [xUnit](0008_unit_testing_xunit.md). What to test and how to judge tests: [software testing guide](../../../software_testing/0000_testing_principles_and_levels.md).

## Test types

| Type | Checks | Typical .NET tools | Page |
|---|---|---|---|
| **Unit** | One unit of behaviour, in isolation, fast | xUnit, NUnit, MSTest | [xUnit](0008_unit_testing_xunit.md) |
| **Integration** | Parts working together: database, other services, layers | Same frameworks, plus `WebApplicationFactory` | [Integration testing](0012_integration_testing_aspnet_core.md) |
| **End-to-end** | A subtype of integration. The system from the user's point of view | Playwright, Selenium | [Playwright](0016_playwright_setup.md) |
| **Security** | Vulnerabilities, authentication, authorization | OWASP checklists, ZAP, analyzers | [Security testing](0021_dev_tunnels_and_security_testing.md) |
| **Performance, load, stress** | Response time and throughput under load | BenchmarkDotNet, k6, JMeter | [Benchmarking](0018_benchmarking_with_benchmarkdotnet.md), [load testing](0019_load_testing_with_bombardier.md) |
| **Functional, usability** | Requirements, workflows, user experience | Playwright, Selenium, Appium | [Playwright](0016_playwright_setup.md) |

An integration test is any coded test that fails one of the unit-test rules: one unit, fast, isolated.

**Test pyramid**: many unit tests at the bottom, fewer integration tests, fewest end-to-end tests at the top.

## Terms

| Term | Meaning |
|---|---|
| **System under test (SUT)** | The type being tested. Name the variable `sut` |
| **Method under test (MUT)** | The method on the SUT being tested |
| **Test double** | Any test-only stand-in for a dependency. Named after the stunt double, not the `double` type |
| **Regression** | Code that worked stops working after a change |
| **Coverage metric** | How much code the tests execute, 0–100%. Aim high in core business logic. Do not make it a target |
| **Test fixture** | Fixed state or object a test needs, so it gives the same result each run |

### Kinds of test double

| Double | Used for | Note |
|---|---|---|
| **Mock** | Outgoing interactions (commands: side effects, no return value). The test checks the call was made | Made by a mocking framework |
| **Spy** | Same as a mock | A mock written by hand |
| **Stub** | Incoming interactions (queries: return a value, no side effects). Gives canned answers | |
| **Fake** | A simple working implementation | E.g. an in-memory repository. Book: a stub for a dependency that does not exist yet |
| **Dummy** | Fills a parameter. Never used | |

Mock vs stub follows **Command Query Separation (CQS)**: every method is a command or a query, not both.

The words are used loosely. Microsoft Learn uses "fake" as the umbrella term, and calls a fake a mock only once the test asserts against it.

## Test outcomes

**Positive** = the test reports a defect (it fails). **Negative** = no defect reported (it passes). True/false says whether that report is right.

| | Code has a bug | Code is correct |
|---|---|---|
| **Test fails** | True positive: good | **False positive** (false alarm): bad |
| **Test passes** | **False negative** (missed bug): bad | True negative: good |

A test that fails after a refactoring that did not change behaviour gives a false positive. It is not **resistant to refactoring**.

## What makes a test good

| Rule | Why |
|---|---|
| Tests important code: domain model, business logic | Testing trivial getters and setters costs more than it gives |
| Checks the result, not the implementation | Survives refactoring |
| Runs automatically in CI | Catches regressions early |
| Unit test: one unit, fast, isolated from other tests | Otherwise it is an integration test |

Book's rule: no test is better than a bad test. Every line is maintenance cost.

Test public methods. Non-public methods are covered through them and are implementation details.

**How isolated?** Two schools:

| School | Dependencies |
|---|---|
| Classical | Real dependencies. A bug in a dependency fails this test too. Tests are isolated from each other |
| Mockist | Replaced with test doubles. Only the MUT is tested |

## Arrange, Act, Assert

| Part | Holds | Red flag |
|---|---|---|
| **Arrange** | Inputs, expected value, the SUT | Usually the biggest part. Too big: move it into private factory methods |
| **Act** | One call to the MUT | More than one call: the public API may need a redesign, or it is an integration test |
| **Assert** | Compare expected with actual | Many outputs: consider returning one `record` |

- No `if` or `switch` in a test. Branches mean several tests in one: split them.
- Keep positive and negative cases (checkout succeeds, checkout fails) in separate test methods.
- Separate the three parts with blank lines, comments, or `#region`.

## Naming tests

The two sources disagree.

| Source | Style | Example |
|---|---|---|
| Microsoft Learn | `Method_Scenario_ExpectedBehavior` | `Add_SingleNumber_ReturnsSameNumber` |
| Book | Plain-language phrase with underscores. No method-name prefix | `Checkout_fails_when_item_is_out_of_stock` |

The book's reason: a domain expert should understand the name, and a method-name prefix ties the test to the implementation. In the book's example, `Checkout` is a feature, not a method name.

## Test-driven development (TDD)

Write the test before the code. Cycle: **Red-Green-Refactor**.

1. **Red**: write a test for the next bit of behaviour. It fails: the code does not exist yet (or throws `NotImplementedException`).
2. **Green**: write the least code that makes it pass.
3. **Refactor**: clean up. All tests still pass.

| Pros | Cons |
|---|---|
| Better, more modular design | Hard for a team to adopt: a change of mindset |
| Tests document the behaviour | Slower at first. Hard to sell to management |
| Bugs found early cost less | The tests themselves need maintenance |
| Change code without fear | Harder for integration tests and large features than for unit tests |

## Questions

> [!question]
> What three rules must a unit test meet? What is a test that breaks one of them?

> [!answer]-
> One unit of behaviour, as fast as possible, isolated from other tests. A coded test that breaks one is an integration test.

> [!question]
> Mock vs stub: which is for commands and which for queries?

> [!answer]-
> A mock is for outgoing interactions (commands with side effects); the test checks the call happened. A stub is for incoming interactions (queries that return a value); it gives canned answers.

> [!question]
> The code is correct but the test fails. What outcome is that, and what often causes it?

> [!answer]-
> A false positive (false alarm). Often a test tied to implementation details, so it is not resistant to refactoring.

> [!question]
> A test has three method calls in its Act section. What does that suggest?

> [!answer]-
> The public API needs several calls for one unit of behaviour, so it may need a redesign. Or it is an integration test.

> [!question]
> What do Red, Green and Refactor mean in TDD?

> [!answer]-
> Red: write a failing test for new behaviour. Green: write the least code to pass it. Refactor: clean up while all tests stay green.

## Sources

- [Unit testing best practices for .NET](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-best-practices) (good-test traits, coverage is not a goal, fake/mock/stub wording, `Method_Scenario_ExpectedBehavior` names, AAA, no logic in tests, one Act, test private methods through public ones)
- [Mocks Aren't Stubs](https://martinfowler.com/articles/mocksArentStubs.html), Martin Fowler (classic vs mockist, kinds of double)
- Price (2025), *Tools and Skills for .NET 10*, ch. 11: test types pp. 414–415; terms table 11.1 p. 416; good tests pp. 416–417; outcomes tables 11.2–11.3 pp. 417–418; doubles and CQS p. 418; TDD pp. 419–420; isolation and naming pp. 421–422; AAA p. 425; positive and negative results p. 433; red flags pp. 433–434. Ch. 12: integration test definition and test pyramid p. 462.
