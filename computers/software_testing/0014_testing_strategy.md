# Testing Strategy

How to spread tests over the levels: what each level costs, how a mix goes wrong, how to plan the tests of one feature, and which tests may stop a release. What the levels are, and which level fits which code: [principles and levels](0000_testing_principles_and_levels.md#test-levels).

Main source: Osherove, *The Art of Unit Testing*, 3rd ed. (2024), ch. 10. "Book" means this one. It is mostly the author's experience as a consultant, not research. The examples use a tool-hire shop.

## What each level costs

Book's scores, 1 to 5 (pp. 196–199). They are one author's judgement, not measurements. Use them to compare, and change them for your own system.

| Level | Complex | Flaky | Confidence when it passes | Easy to maintain | Fast |
|---|---|---|---|---|---|
| **Unit, component**: in memory, everything controlled | 1 | 1 | 1 | 5 | 5 |
| **Integration**: test calls the code directly, some dependencies are real | 2 | 2–3 | 2–3 | 3–4 | 3–4 |
| **API**: the app runs, the test calls it over the network | 3 | 3–4 | 3–4 | 2–3 | 2–3 |
| **End-to-end, isolated**: through the UI, other systems are faked | 4 | 4 | 4 | 1–2 | 1–2 |
| **End-to-end, system**: through the UI, nothing is faked | 5 | 5 | 5 | 1 | 1 |

High is bad in the first two columns and good in the last three.

- Confidence means "the application works", not "this rule is right". For one rule with many inputs, unit tests prove more.
- No level wins every column. So you need more than one.
- **Isolated or system?** Ask what is real. An end-to-end test that fakes the payment provider is isolated.
- ASP.NET Core's `WebApplicationFactory` sits between two rows: real HTTP pipeline, but in memory, with no network. See [integration testing](../languages/c_sharp/tooling/0012_integration_testing_aspnet_core.md).

## When the mix goes wrong

Three patterns (book pp. 199–205). The cause is usually how teams are organised, not the tools.

| Pattern | What you see | What it costs | Way out |
|---|---|---|---|
| **End-to-end only** | Every variation goes through the browser | Slow, flaky, hard to debug | Keep a few main journeys. Move the variations down |
| **Low-level only** | Fast green unit tests. People still check by hand before each release | Nobody trusts green | Add a few higher tests for the main scenarios |
| **Disconnected** | Many tests at both ends, by two groups, in two pipelines. The same scenarios twice | The costs of both, the benefits of neither | Plan the tests together: a [recipe](#test-recipe) |

Exception for low-level only: a library that callers use the same way your unit tests do (p. 202).

Others call the first one the **ice-cream cone**: the [pyramid](0000_testing_principles_and_levels.md#pyramid-or-trophy) upside down.

### Why the second end-to-end test is worth less

The first one proves that the parts fit: UI, API, database, login. The second usually takes the same path with one different input. It costs as much to write, run and debug, and proves little that is new (pp. 199–200).

| Scenario | Goes through | New knowledge |
|---|---|---|
| Hire a tool for 3 days | Every layer | The parts fit |
| Hire a tool for 30 days | The same layers | One boundary. A unit test shows the same |
| Hire a tool, pay by invoice | A different provider | The new connection works. May be worth a test |

### Signs of trouble

| Sign | Points to |
|---|---|
| One person decides if a red build is "really" red. The book calls this a **build whisperer** (p. 201) | Too many flaky high-level tests |
| Developers do not know that the end-to-end build is red | Tests are owned by another group |
| A release waits for a day of manual checks | Low-level only |
| "We cannot delete them, we spent months on them" | Sunk cost. The time is gone. The upkeep is not (p. 202) |

What to do with one flaky test: [handling a flaky test](0016_maintaining_tests.md#handling-a-flaky-test).

## Test recipe

A **test recipe** is a short, informal list: which scenarios to test for one feature, and at which level (pp. 205–208). It is the book's own term. 5 to 20 lines, kept in the ticket.

Example, for "extend a hire":

```
Extend a hire
E2E          Extend a hire by 2 days, see the new due date and price in My hires
API          Extend somebody else's hire: 403, nothing changed
Integration  Extending stores the new date and keeps the old one in the history
Unit         New total: 0, 1 and 30 extra days. 31 is refused
Unit         Overdue hire cannot be extended
Unit         Next customer has booked the tool: refused
```

| When | Who | How long |
|---|---|---|
| Just before coding starts | Two people: a developer and a tester, or two developers | 5 to 15 minutes |

**Who writes them?** Book: the developer writes the low-level tests and QA the high-level ones, at the same time (p. 207). DORA wants developers to be the main authors of acceptance tests too.

Feature behind a toggle? Tests for a feature that is switched off should not run (p. 207).

The feature is done when every line passes. The list may change on the way. It is not a contract, and not a report for managers.

### Rules

| Rule | In practice |
|---|---|
| **Low first** | Go higher only if a lower test cannot give the confidence |
| **Enough** | Ask: "If all of these pass, do I trust the feature?" If not, add or move a line |
| **Once per scenario** | The main path is tested end to end. Lower levels test the variations |
| **Look at other features** | Login already has a test. Do not test it again |
| **Not every level** | Some features need only unit tests, some only an API test |
| **Many low, few high** | At least five tests for each one a level up. Ten is fine too |

The ratio is a rule of thumb, not a target. It is close to Google's 80/15/5 mix, which works out at about 5 to 1 and 3 to 1.

**Sources differ on repeating.** Aniche tests everything at unit level, then the most important behaviour again in [larger tests](0009_integration_tests.md#when-a-larger-test-is-worth-it). Osherove avoids the repeat. So does the *Practical Test Pyramid* article, with one extra rule: if a high-level test finds a bug and no lower test fails, write the lower test.

The recipe plans **levels**. It does not find the cases. For those, use [partitions and boundaries](0001_choosing_test_cases.md).

## What may stop a release

Not every check gives a yes or no. Split them (pp. 208–209):

| | Delivery pipeline | Discovery pipeline |
|---|---|---|
| **Question** | Can this change go out? | What should we improve? |
| **Holds** | Unit, integration, API, end-to-end, security tests | Load and performance runs, complexity, code quality |
| **Result** | Pass or fail | Numbers on a dashboard, followed over time |
| **When red** | The release stops. Fix it now | It becomes planned work. The release goes on |
| **Runs** | On every commit | All the time, beside the other one |
| **Speed** | Must be fast | May take hours |

The names are the book's. The idea is useful under any name: a slow check that never stops a release should not make people wait.

- **My addition:** the line is not fixed by test type. A load test with an agreed limit ("95% of searches under 300 ms") has a yes or no. If you would really hold the release for it, it blocks.
- The book puts linting in discovery. It takes seconds, so many teams let it block. Both work.
- A check that nobody acts on, in either pipeline, can go.

### Keeping it fast

DORA, the research group behind the best-known delivery metrics, says developers should get test feedback in **under ten minutes**, on their machine and in CI.

| Technique | Note |
|---|---|
| Run stages side by side: unit, API, security | Total time is the slowest stage, not the sum |
| Split one slow suite over several machines | Works only if tests are [independent](0011_good_tests_and_test_smells.md#what-good-tests-have-in-common) |
| Create an environment per run, delete it after | No queue for the one shared test server |
| Move variations to a lower level | Also cuts upkeep. The others only hide it |

The book argues that machines are cheaper than people who wait (p. 210). Check it with your own numbers: minutes waited × people × builds per day.

**Avoid the nightly build** (p. 211). It mixes a day of changes, so you must search for the one that broke it, and you hear about it tomorrow. Run on each commit. If the suite is too slow for that, start it again as soon as the last run ends.

### Judging a release in production

Tests run before release. **Canary analysis** runs after: a small part of the traffic goes to the new version, and a tool compares its metrics with the old one. Netflix and Google published Kayenta for this. A good score promotes the release, a bad one rolls it back. It does not repair a flaky suite. More in [after release](0013_legacy_code_and_production.md#after-release).

## Questions

> [!question]
> Why is the second end-to-end test usually worth less than the first?

> [!answer]-
> The first proves that the parts fit. The second usually takes the same path with one different input, at the same cost.

> [!question]
> All unit tests are green, and the team still tests by hand for a day before each release. Which pattern is this?

> [!answer]-
> Low-level only. Add a few higher tests for the main scenarios.

> [!question]
> What is a test recipe, and when is it written?

> [!answer]-
> A short list of scenarios for one feature, with a level for each. Two people write it just before coding starts.

> [!question]
> The main path is tested end to end. What do the lower levels test?

> [!answer]-
> The variations. Each scenario is tested once, as low as possible.

> [!question]
> When does a load test belong in the delivery pipeline?

> [!answer]-
> When it has an agreed limit, and you would really hold the release if it failed.

## Sources

- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed., ch. 10: scores pp. 196–199; patterns pp. 199–205; recipes pp. 205–208; pipelines pp. 208–209; parallel runs pp. 209–211; nightly builds p. 211. The hire examples and the "signs of trouble" layout are mine.
- Aniche (2022), *Effective Software Testing*: larger tests p. 255
- [The Practical Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html), Ham Vocke (avoid duplication, push tests down)
- [Testing pyramids and ice-cream cones](https://alisterscott.github.io/TestingPyramids.html), Alister Scott
- [Software Engineering at Google, ch. 11](https://abseil.io/resources/swe-book/html/ch11.html) (80/15/5)
- [DORA: test automation](https://dora.dev/capabilities/test-automation/) (under ten minutes, developers as main authors)
- [Introducing Kayenta](https://cloud.google.com/blog/products/gcp/introducing-kayenta-an-open-automated-canary-analysis-tool-from-google-and-netflix) (canary score: promote, ask a person, or roll back)
