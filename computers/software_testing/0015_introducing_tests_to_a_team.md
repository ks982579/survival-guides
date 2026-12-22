# Introducing Tests to a Team

How to get a team that does not write tests to start, how to see if it helps, and what to answer when people object. For the code side, see [legacy code](0013_legacy_code_and_production.md).

Main source: Osherove, *The Art of Unit Testing*, 3rd ed. (2024), ch. 11. "Book" means this one. The advice is the author's experience as a consultant. Where a claim rests on research, this page says so.

## Before you start

The book's main point: changing habits is a people problem more than a technical one (p. 213).

| Who | What to do (pp. 214–215) |
|---|---|
| **You** | Accept that people will see you as responsible. It takes time from your normal work |
| **Champions**: open to it, maybe half convinced | Talk to them first. Ask what you missed, and which team could start |
| **Blockers**: likely to resist | Give them a real part: write the test conventions, review tests, choose the training. Do not list what they did wrong |

Read the [hard questions](#hard-questions) before somebody asks them.

## Where to begin

Start with one small pilot (pp. 215–217).

| Look for | Avoid |
|---|---|
| A small team, open to change | The team with the nearest deadline |
| Low risk if it fails | A toy that nobody will use |
| Real code that ships | The hardest component, if the team is new to tests |
| A component that hurts: many bugs, slow to change | Code that never changes |

The right column is partly mine. Which component first: [legacy code](0013_legacy_code_and_production.md#where-to-start).

### Three routes

| Route | How it starts | Risk |
|---|---|---|
| **Bottom-up** | One team does it, shows results, others copy | No support when it gets hard |
| **Top-down** | A manager wants it | People obey, but do not believe |
| **Experiment** | Agreed trial: one team, one or two components, 2 to 3 months | The trial is too short or too small to show anything |

The risk column is mine. The book favours the experiment as a way in (pp. 217–218): it is limited, it ends, and you can go back. That makes it easier to say yes to.

The book accepts starting without permission as a last resort, and prefers not to (p. 217). Writing tests for your own code is normal work. Hiding a cost from the people who plan is not: say what it takes.

### Running the experiment

1. Write down the goal: fewer production bugs, shorter wait for a release.
2. **Measure before you start.** Without that number, you cannot show a change.
3. Agree the end date, and that you go on until then even if the first month is slow. The book asks for three months (p. 222).
4. Get help from somebody who has done it. Bad first tests cost trust (p. 223). An outsider can also say what insiders will not, and has the time (p. 218).
5. Measure again. Keep it, change it, or stop.

### Reviews as teaching

Review the tests together with the code (p. 216). In the first weeks, review every line. Sit together at first: more gets across than in written comments. Let a third person watch, so that you are not the only reviewer for long. The [checklist](0012_test_quality_checklist.md) gives you shared questions to ask.

## Measuring it

| Kind | What it shows | Examples | Weakness |
|---|---|---|---|
| **Lagging** | The result | Bugs in production, time from commit to release | Slow to move |
| **Leading** | What you do each day | Number of tests, coverage, build time | Easy to fake |

Use both (pp. 220–222). Leading numbers say early if you are moving. Lagging numbers say if it mattered.

**DORA metrics** are the common lagging set. DORA now lists five; the book has the older four.

| Metric | DORA's meaning |
|---|---|
| Change lead time | From commit to running in production |
| Deployment frequency | How often you deploy |
| Failed deployment recovery time | How long to recover from a deployment that needs a fix at once |
| Change fail rate | Share of deployments that need a fix at once |
| Deployment rework rate | Share of deployments that are unplanned, because of a production incident |

- **Lead time differs.** The book counts from the feature request, and calls counting from the commit incorrect (p. 220). DORA itself counts from the commit. Say which one you use.
- **Follow the trend, not one number** (p. 222). Compare a team with its own past. DORA warns against comparing teams or very different applications.
- **Do not make a number the goal.** DORA cites Goodhart's law here. [Coverage](0003_code_coverage.md#using-coverage-well) is the usual victim.
- **Ask people too.** The book's survey, 1 to 5, at each retrospective: how sure are you that the tests will find a bug? (p. 222)

Put the numbers where everybody sees them, with the names of people who can help (pp. 219–220).

## Why it fails

| Cause (pp. 222–224) | Sign | Do |
|---|---|---|
| Nobody drives it | It stops when one person is busy | Give somebody real time for it |
| No support from above | "Yes, but no extra time" | Agree the time first. The book calls less than 30% extra unrealistic at the start. That is its estimate |
| Started without knowing how | Slow, fragile tests. People are put off | Training, or an experienced person, first |
| The team was not asked | Silent resistance | Talk to people one by one, then together |

### When somebody still does not do it

Do not assume they are unwilling. The book takes six factors from *Influencer* (Patterson et al.) (pp. 224–225):

| | Can they? | Do they want to? |
|---|---|---|
| **Person** | Do they know how to write a good test? | Do they see the use of it? |
| **People around them** | Does somebody help when they are stuck? | Do colleagues do it, and value it? |
| **Surroundings** | Is the build fast? Is there a CI server? | What is rewarded: working software, or only the date? |

Check all six. More than one can be in the way, and fixing one may change nothing. The book's made-up example: a person who can and wants to do it, with a slow build, and a manager who praises only speed.

## Hard questions

| Question | Short answer |
|---|---|
| **How much longer will it take?** | Coding takes longer. Part of it comes back as less bug fixing. See [the evidence](#what-the-evidence-says) |
| **Is there proof?** | Some, from case studies. See below |
| **Do we still need testers?** | Yes. They spend less time on simple breakage, and more on [exploring](0000_testing_principles_and_levels.md#is-manual-testing-still-useful) and real use (p. 227) |
| **Why do we still find bugs?** | Tests show bugs, never their absence. Unit tests also miss faults between parts. Use [several levels](0014_testing_strategy.md) |
| **We have years of code without tests. Where do we start?** | Not everywhere. See [where to start](0013_legacy_code_and_production.md#where-to-start) |
| **My debugger shows that it works. Why a test?** | It works today, on your machine. A test tells the next person when they break it (p. 229) |
| **How do we know the tests are right?** | See each one fail once. [Break the code on purpose](0011_good_tests_and_test_smells.md#break-it-on-purpose) |
| **Must we do TDD?** | No. The book calls it a choice of style (p. 229). See [TDD](../languages/c_sharp/tooling/0007_testing_basics.md#test-driven-development-tdd) |

Ask what is behind the question. "How long?" may mean: what do I tell my manager when we are late? (p. 226). Also ask: one feature, or the whole release? One feature can take twice as long to code while the release does not.

## What the evidence says

The book says it knows no specific study on whether unit testing improves quality (p. 228). There is at least one, and a well-known one on TDD:

| Study | Compared | Bugs | Time |
|---|---|---|---|
| Williams et al. (2009), Microsoft | One team of 32: version 2 with automated unit tests, version 1 with ad hoc tests | **20.9% fewer** found in testing. Also relatively fewer found by customers in two years | About **30% more** development time |
| Nagappan et al. (2008), Microsoft and IBM | Four TDD teams against similar projects without TDD | **40% to 90% fewer** per line of code, before release | **15% to 35% more** at the start, estimated by managers |
| Book's own pilot (pp. 226–227) | Two similar features, one with unit tests | 11 in production, against 71 | Coding 14 days, against 7. **Total to release 23 days, against 26** |

How far to trust this:

- These are case studies, not controlled experiments. Teams and products differ in more than the tests.
- The pilot is one pair of teams, told by the author. It is a good story to explain **where** time comes back. It is not proof.
- Fair summary: expect more coding time and fewer bugs. The book goes further: the time balances out by the release (p. 227). Its evidence is the pilot, so do not promise a shorter schedule.
- TDD research as a whole is mixed: [what research says](../languages/c_sharp/tooling/0007_testing_basics.md#what-research-says).

### Two claims to use with care

| Claim in the book | What the source says |
|---|---|
| 80% of bugs are in 20% of the code (p. 228) | A fair **rule of thumb**. Shull et al. (2002), one of its sources, reports a discussion among experts. They agreed, but added that it does not hold for every system. One company there reported 40% to 80% of defects in 20% of modules |
| A study showed that most defects come from miscommunication, changing requirements and missing domain knowledge, not from code (p. 229) | Curtis et al. (1988) interviewed people on 17 large projects. It describes how these three problems hurt **productivity and quality**. The abstract gives no share of defects |

The second point still matters: tests check what you believed the requirement was. [They do not check that users need it](0000_testing_principles_and_levels.md#principles).

## Questions

> [!question]
> What must you do before a testing experiment starts, so that you can judge it later?

> [!answer]-
> Measure the thing you want to change. Without a number from before, you cannot show a change.

> [!question]
> What is the difference between a lagging and a leading indicator?

> [!answer]-
> Lagging shows the result, such as bugs in production: slow to move. Leading shows daily work, such as coverage: quick, but easy to fake. Use both.

> [!question]
> A manager asks if unit tests make the project faster. What can you honestly say?

> [!answer]-
> Expect more coding time and fewer bugs. Studies found about 15% to 35% more development time. Part of it comes back as less bug fixing. Do not promise a shorter schedule.

> [!question]
> Somebody knows how to write tests and likes them, but does not. Where do you look?

> [!answer]-
> At the people around them and the surroundings: help, colleagues, build speed, and what is rewarded.

## Sources

- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed., ch. 11: people pp. 213–215; pilot and reviews pp. 215–216; routes and experiment pp. 216–218; outside help p. 218; visible progress and metrics pp. 219–222; failure pp. 222–224; influence factors pp. 224–225; questions pp. 226–229
- [DORA metrics](https://dora.dev/guides/dora-metrics/) (five metrics, definitions, warnings)
- [Williams et al. (2009), On the Effectiveness of Unit Test Automation at Microsoft](https://doi.org/10.1109/ISSRE.2009.32) (abstract only)
- [Nagappan et al. (2008), Realizing quality improvement through test driven development](https://www.microsoft.com/en-us/research/wp-content/uploads/2009/10/Realizing-Quality-Improvement-Through-Test-Driven-Development-Results-and-Experiences-of-Four-Industrial-Teams-nagappan_tdd.pdf)
- [Shull et al. (2002), What We Have Learned About Fighting Defects](https://www.cs.umd.edu/~mvz/pub/eworkshop02.pdf), section 3.4
- [Curtis et al. (1988), A field study of the software design process for large systems](https://doi.org/10.1145/50087.50089) (abstract only)
