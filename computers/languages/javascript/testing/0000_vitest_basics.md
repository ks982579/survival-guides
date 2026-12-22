# Vitest Basics

Unit tests in TypeScript with **Vitest**: the first test, matchers, table tests, errors, and running part of a suite. What to test and why is in the [software testing guide](../../../software_testing/0000_testing_principles_and_levels.md). The ideas hold for any test tool.

Main source: Osherove with Khorikov, *The Art of Unit Testing*, 3rd ed. (2024). "Book" means this one. It uses **Jest**. The API is nearly the same: see [Jest differences](#jest-differences).

Pages, in reading order:

1. Vitest basics (this page)
2. [Setup and factory functions](0001_setup_and_factory_functions.md)
3. [Injecting dependencies](0002_injecting_dependencies.md)
4. [Stubs and mocks](0003_stubs_and_mocks.md)
5. [Faking modules](0004_faking_modules.md)
6. [Async code](0005_async_code.md)
7. [Timers, events and the DOM](0006_timers_events_and_dom.md)
8. [React components](0007_react_components.md)

## First test

```bash
npm install -D vitest typescript
npx vitest run
```

Needs Node 22.12+, 24, or 26 and newer (not 23 or 25). The book also installs its tool globally (p. 30). Skip that: a project install gives everyone the same version.

```ts
// src/lateFee.ts
export function lateFee(daysLate: number): number {
  if (daysLate < 0) {
    throw new RangeError(`daysLate must be 0 or more, got ${daysLate}`);
  }
  return Math.min(daysLate * 0.5, 10);
}
```

```ts
// src/lateFee.test.ts
import { describe, expect, test } from 'vitest';
import { lateFee } from './lateFee';

describe('lateFee', () => {
  test('3 days late, charges 0.50 a day', () => {
    const daysLate = 3;

    const fee: number = lateFee(daysLate);

    expect(fee).toBe(1.5);
  });

  test('negative days, throws', () => {
    expect(() => lateFee(-1)).toThrow('0 or more');
  });
});
```

Blank lines separate [Arrange, Act, Assert](../../c_sharp/tooling/0007_testing_basics.md#arrange-act-assert). With `toBe(2)` instead, the failure shows the name, both values and the line:

```
 FAIL  src/lateFee.test.ts > lateFee > 3 days late, charges 0.50 a day
AssertionError: expected 1.5 to be 2 // Object.is equality

- Expected
+ Received

- 2
+ 1.5
```

- A test fails when its function throws. `expect` throws for you. A test with no `expect` passes.
- Default file names: `*.test.ts` or `*.spec.ts` (also `.js`, `.tsx`, `.mts` and so on).
- Beside the code or in a `test/` folder? Book: either, but the same everywhere (p. 31).
- **Vitest does not check types.** `const fee: number = 'free'` ran and passed. Run `npx tsc --noEmit` too.

## `describe`, `test`, `it`

| Function | Does |
|---|---|
| `test(name, fn)` | One test |
| `it(name, fn)` | The same function, other name. Reads well inside `describe` |
| `describe(name, fn)` | Groups tests. Can be nested. Hooks inside it apply only to that group |

A name needs three parts: unit, scenario, expectation (**USE**, see [naming tests](../../c_sharp/tooling/0007_testing_basics.md#naming-tests)). They can sit in one string or in the nesting:

```ts
test('lateFee, 3 days late, charges 0.50 a day', () => { /* ... */ });

describe('lateFee', () => {
  describe('3 days late', () => {
    it('charges 0.50 a day', () => { /* ... */ });
  });
});
```

Book: use the flat form when the context is simple. Nest when one scenario has several results to check (p. 42). The nested form is often called **BDD style** (behaviour-driven development). Real BDD is more than syntax: developers and non-technical people agree on examples of what the app should do. Cucumber was made for that, but the book sees it used mostly by developers alone (p. 43).

## Matchers

`expect(actual).toBe(expected)`. Put `.not` before a matcher to reverse it.

| Matcher | Passes when |
|---|---|
| `toBe(x)` | Same primitive, or the **same object** (`Object.is`) |
| `toEqual(x)` | Same content. Ignores `undefined` properties and the class |
| `toStrictEqual(x)` | Same content, same class, `undefined` counts |
| `toMatchObject(x)` | Has at least these properties |
| `toBeCloseTo(x, digits = 2)` | Floating-point numbers are near enough |
| `toContain(x)` | String contains the text, or array contains the item (compared like `===`) |
| `toContainEqual(x)` | Array contains an item with the same content |
| `toMatch(/re/)` | String matches |
| `toHaveLength(n)` | `.length` is `n` |
| `toBeNull()`, `toBeUndefined()` | Exactly that. Better than `toBeFalsy()`, which also accepts `0` and `''` |

All of these passed:

```ts
expect({ id: 1 }).not.toBe({ id: 1 });                               // two objects
expect({ id: 1, note: undefined }).toEqual({ id: 1 });
expect({ id: 1, note: undefined }).not.toStrictEqual({ id: 1 });
expect(0.1 + 0.2).not.toBe(0.3);
expect(0.1 + 0.2).toBeCloseTo(0.3);
expect([{ id: 1 }]).not.toContain({ id: 1 });                        // use toContainEqual
expect({ id: 'x9', title: 'Emma' }).toEqual({ id: expect.any(String), title: 'Emma' });
```

- **Text for people:** check the part that matters with `toContain` or `toMatch`, not the whole string (p. 40). Why: [sensitive assertions](../../../software_testing/0011_good_tests_and_test_smells.md#smells-that-cause-false-alarms).
- **Several checks in one test:** the first failed `expect` stops the test and hides the rest. `expect.soft(...)` records the failure and goes on, so you see them all. The book splits such checks into separate tests (p. 45), but accepts several checks on one result object (p. 160). How many is right: [good tests](../../../software_testing/0011_good_tests_and_test_smells.md#what-good-tests-have-in-common).
- **Snapshots** (`toMatchSnapshot()`) save the output on the first run and compare later. The book warns about them: they check many unrelated things, break for reasons you do not care about, and say nothing about intent (p. 56). If you use one, keep it small and visible in the test: `toMatchInlineSnapshot()`.

## Parameterized tests

One test body, many rows. Each row is its own test, with its own name.

```ts
test.each([
  [1, 0.5],
  [19, 9.5],
])('below the cap, %i days cost %f', (daysLate, expected) => {
  expect(lateFee(daysLate)).toBe(expected);
});

test.each([20, 21, 400])('at or over the cap, %i days cost 10', (daysLate) => {
  expect(lateFee(daysLate)).toBe(10);
});
```

```
 ✓ demo/each.test.ts > lateFee > below the cap, 1 days cost 0.5 1ms
 ✓ demo/each.test.ts > lateFee > below the cap, 19 days cost 9.5 0ms
 ✓ demo/each.test.ts > lateFee > at or over the cap, 20 days cost 10 0ms
```

**One scenario per table.** Do not mix "below the cap" and "over the cap" rows only because the code fits (pp. 54–55). The name then says nothing. The book's summary is stricter: vary only the inputs, and give each different output its own test (p. 58). Its own example on p. 176 does not follow that. My view: one rule with different numbers is still one scenario. Which rows to choose: [choosing test cases](../../../software_testing/0001_choosing_test_cases.md).

| Form | Row type | Title |
|---|---|---|
| `test.each([[1, 0.5]])` | Array, **spread** into arguments: `(days, fee)` | `%i`, `%f`, `%s` in order |
| `test.each([{ days: 1, fee: 0.5 }])` | Object: `({ days, fee })` | `$days`, `$fee` |
| `test.for([[1, 0.5]])` (Vitest only) | Array, **not** spread: `([days, fee])` | Same as `each` |

`test.for` also passes the test context as a second argument.

## Errors

```ts
expect(() => lateFee(-1)).toThrow(RangeError);   // type
expect(() => lateFee(-1)).toThrow('0 or more');  // message contains
expect(() => lateFee(-1)).toThrow(/got -1$/);    // message matches
```

- Pass a **function**. `expect(lateFee(-1))` throws before `expect` runs, so the test fails with the `RangeError`.
- Do not use `try/catch`. If the code stops throwing, no `expect` runs and the test **passes**. I ran it against broken code: `try/catch` passed. `toThrow(RangeError)` said `expected function to throw an error, but it didn't`.
- Stuck with a `catch`? Put `expect.assertions(1)` first. The same broken code then failed: `expected number of assertions to be 1, but got 0`.

Promises that reject: [async code](0005_async_code.md).

## Run part of the suite

| Want | Command or code |
|---|---|
| Run once, for CI | `vitest run` |
| Watch: rerun what a change affects | `vitest` |
| Files whose path contains `fee` | `vitest run fee` |
| Tests by name (regular expression) | `vitest run -t "lateFee > negative"` |
| The test at one line | `vitest run src/lateFee.test.ts:14` |
| Tests affected by uncommitted changes | `vitest run --changed` |
| By category | Tags: `vitest run --tags-filter="not slow"` |
| Only this test, for now | `test.only` |
| Not now | `test.skip`, or `test.todo('name')` for one not written yet |
| One line per test | `--reporter=verbose` |
| Report for a build server | `--reporter=junit`. Vitest 5 writes `.vitest/junit/output.xml` |

- `-t` that matches nothing skips every test and **exits with 0**. A typo looks like success. A file filter that matches nothing exits with 1.
- `.only` fails the run when the `CI` variable is set: `Unexpected .only modifier`.

### Categories

Keep slow tests apart from fast ones. A file name pattern (`*.integration.test.ts`) works with any tool. Vitest 4.1 and newer also has **tags**. Declare each one, or the run fails:

```ts
// vitest.config.ts
import { defineConfig } from 'vitest/config';
export default defineConfig({ test: { tags: [{ name: 'slow', description: 'Uses a database' }] } });

// in a test file
test('saves a loan', { tags: ['slow'] }, () => { /* ... */ });
```

## Jest differences

The other pages use Vitest. In Jest, read `jest.fn` for `vi.fn`.

| Topic | Vitest 5 | Jest 30 |
|---|---|---|
| `test`, `expect` | Import them, or set `globals: true` | Global |
| Helper object | `vi` | `jest` |
| TypeScript | Works. No type check | Needs Babel or `ts-jest` |
| ES modules | Works | Experimental |
| No command flag | Watches in a terminal | Runs once. Watch: `--watch` |
| `-t` with a `describe` name | `"lateFee > negative"` | `"lateFee negative"` |
| Path filter | `vitest run fee` | `jest fee` or `--testPathPatterns=fee` |
| Categories | Tags | None built in. Use paths or one config per category (pp. 56–57) |
| `toThrowError` | Alias of `toThrow` | **Removed** in 30. Use `toThrow` |
| Several `afterEach` | Last one first | In the order written |
| `beforeEach` returns a function | Runs it as clean-up | Ignores it |
| `done` callback | No. Return a promise | Yes |
| Mock call history | Cleared before each test (since 5) | Kept, unless `clearMocks` is on |
| `expect.soft`, `test.for`, `test.extend`, `onTestFinished` | Yes | Not there |
| `toHaveBeenCalledExactlyOnceWith` | Yes | Not there. Use `toHaveBeenCalledTimes(1)` and `toHaveBeenCalledWith` |
| Answer by argument | `vi.when(fn).calledWith('x').thenReturn(1)` (5+) | `fn.whenCalledWith('x').mockReturnValue(1)` |
| `mockThrow(err)` | Yes (4.1+) | Not there. Use `mockImplementation` |
| `mockReset()`, `resetAllMocks()` | Back to the original implementation | Returns `undefined`, also for spies |
| `mock('./x', factory)` | Factory returns every export, `default` too | Returned value is the module |
| Real module inside a mock | `await vi.importActual` | `jest.requireActual` |

The book's examples use `toThrowError`, `fail()` (p. 55) and `--testPathPattern` (p. 56). In Jest 30.5.2 all three fail: `toThrowError is not a function`, `fail is not defined`, and `was replaced by "--testPathPatterns"`.

## Questions

> [!question]
> Why is `try/catch` a bad way to test for an error?

> [!answer]-
> If the code stops throwing, no `expect` runs and the test passes. `toThrow` fails.

> [!question]
> `expect(lateFee(-1)).toThrow()` fails, though the code throws. Why?

> [!answer]-
> The call throws before `expect` runs. Pass a function: `expect(() => lateFee(-1)).toThrow()`.

> [!question]
> `vitest run -t "lateFe >"` is green. Is that good news?

> [!answer]-
> Not by itself. If the pattern matches nothing, every test is skipped and the exit code is 0. Look at the count.

> [!question]
> What belongs in one `test.each` table?

> [!answer]-
> Rows of one scenario. Different scenarios get their own test and name.

## Sources

- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed., ch. 2: installing p. 30; file locations p. 31; AAA p. 38; USE p. 39; string checks p. 40; `describe` and `it` pp. 40–42; splitting checks pp. 44–45; parameterized tests pp. 52–55; errors pp. 55–56; snapshots p. 56; categories pp. 56–57.
- Vitest docs: [getting started](https://vitest.dev/guide/), [test API](https://vitest.dev/api/test), [expect](https://vitest.dev/api/expect), [filtering](https://vitest.dev/guide/filtering), [test tags](https://vitest.dev/guide/test-tags), [migrating from Jest](https://vitest.dev/guide/migration/jest), [migrating to 5.0](https://vitest.dev/guide/migration)
- Jest docs: [CLI](https://jestjs.io/docs/cli), [upgrading to 30](https://jestjs.io/docs/upgrading-to-jest30), [TypeScript](https://jestjs.io/docs/getting-started#using-typescript), [ES modules](https://jestjs.io/docs/ecmascript-modules)
- Outputs are real: Vitest 5.1.2, TypeScript 7.1.2, Node 22.20, Linux x64. Jest was checked with 30.5.2, except the rows on TypeScript, ES modules, `done` and mocks, which come from the docs. `--changed` was not run.
