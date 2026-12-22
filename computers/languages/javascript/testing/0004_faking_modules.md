# Faking Modules and Globals

How to replace an imported module, a global or an environment variable in a Vitest test, and how to put it back. "Book" on this page is *The Art of Unit Testing*.

**Last resort.** Book: these tests are harder to read and break more often than tests of code that takes its dependencies as parameters. Try [injecting](0002_injecting_dependencies.md) first.

| Use it for | Not for |
|---|---|
| Code you cannot change | Your own code that could take a parameter |
| Legacy code, to get a first test in before refactoring | A library used all over the code. [Wrap it](../../../software_testing/0007_when_to_use_test_doubles.md#do-not-mock-what-you-do-not-own), then fake the wrapper |
| A module that does work when it is imported | HTTP: fake `fetch` ([async code](0005_async_code.md)) or use [MSW](0007_react_components.md#network-mock-service-worker) |

## The code under test

```ts
// rates.ts
export async function rateFor(currency: string): Promise<number> {
  throw new Error(`network call for ${currency}`); // stands for a real call
}
export const cents = (amount: number): number => Math.round(amount * 100) / 100;

// convert.ts
import { cents, rateFor } from './rates';

export async function convert(amount: number, currency: string): Promise<number> {
  return cents(amount * await rateFor(currency));
}
```

## Replace a module: `vi.mock`

```ts
import { expect, test, vi } from 'vitest';
import { convert } from './convert';
import { rateFor } from './rates';

vi.mock(import('./rates'), async (importOriginal) => ({
  ...(await importOriginal()), // keep the real cents()
  rateFor: vi.fn(),
}));

test('converts with the current rate', async () => {
  vi.mocked(rateFor).mockResolvedValue(1.255);
  expect(await convert(10, 'USD')).toBe(12.55);
});

test('passes a failed lookup on', async () => {
  vi.mocked(rateFor).mockRejectedValue(new Error('timeout'));
  await expect(convert(10, 'USD')).rejects.toThrow('timeout');
});
```

Declare the fake once, at the top. Set its answer in each test.

| Form | The module becomes |
|---|---|
| `vi.mock(import('./rates'))` | **Automock**: functions return `undefined`, arrays are empty, primitives keep their value |
| `vi.mock(import('./rates'), () => ({ ... }))` | Exactly what the factory returns |
| Same, with `...(await importOriginal())` | The real module, with some exports replaced |
| `vi.mock(import('./rates'), { spy: true })` | The real code, with every export recorded |

- `import('./rates')` instead of `'./rates'` gives type checks and survives a file move.
- A default export needs a `default` key in the factory.
- `vi.mock` works for `import`, not for `require`.
- Automock is enough when you only want a noisy module out of the way.

An export missing from the factory fails clearly:

```
Error: [vitest] No "cents" export is defined on the "./rates" mock. Did you forget to return it from "vi.mock"?
```

**`__mocks__` folders.** `vi.mock('./rates')` without a factory uses `__mocks__/rates.ts` next to the module, if it exists. Book: avoid them. The data the test depends on sits in another file.

## Hoisting

Vitest moves `vi.mock` to the top of the file, **above the imports**. It must: the fake has to be there before `convert.ts` loads `rates.ts`. So the factory cannot use ordinary variables of the file:

```ts
const rateFor = vi.fn(async () => 2);
vi.mock('./rates', () => ({ rateFor })); // runs before the line above
// ReferenceError: Cannot access 'rateFor' before initialization
```

`vi.hoisted` moves the variable up too:

```ts
const { rateFor } = vi.hoisted(() => ({
  rateFor: vi.fn<(currency: string) => Promise<number>>(),
}));
vi.mock(import('./rates'), async (importOriginal) => ({ ...(await importOriginal()), rateFor }));
```

`vi.mock` inside a `test` or `describe` would be moved too. Vitest 5 refuses it:

```
Error: 1 call in "mod/nested.test.ts" was defined outside of the module's top level scope
```

## A different module per test

A module runs once, then comes from a cache. This one reads its setting at that moment:

```ts
// tax.ts
import { region } from './config';
const rate: number = region === 'EU' ? 0.2 : 0; // read once, at import
export const withTax = (amount: number): number => amount * (1 + rate);
```

Changing the fake later is too late. Load the module again in each test. The book calls the steps **Clear, Fake, Require, Act**:

```ts
beforeEach(() => { vi.resetModules(); });            // clear the cache

test.each([['EU', 12], ['US', 10]])('tax in %s', async (region, expected) => {
  vi.doMock(import('./config'), () => ({ region })); // fake. Not hoisted
  const { withTax } = await import('./tax');         // require
  expect(withTax(10)).toBe(expected);                // act
});
```

Without `resetModules`, the second test gets the first module: `expected 12 to be 10`.

Need this often? Make it a function: `withTax(amount, region)`.

In old CommonJS code you may see the same done by editing `require.cache`, or with `proxyquire`. Jest ignores `require.cache`.

## Calls inside one file

```ts
// menu.ts
export const base = (): number => 4;
export const total = (): number => base() + 1;
```

```ts
import * as menu from './menu';

vi.spyOn(menu, 'base').mockReturnValue(100);
menu.base();  // 100
menu.total(); // 5: still calls the real base()
```

`total` calls `base` directly, not through the module's exports. No module fake can reach that. `{ spy: true }` recorded no call to `base` either. Move `base` to another file, or pass it in.

## Globals

Changing a global at run time is **monkey-patching**. By hand, it leaks:

```ts
test('patched by hand', () => {
  const original = Date.now;
  Date.now = () => 0;
  expect(Date.now()).toBe(1); // fails, so the next line never runs
  Date.now = original;
});
test('next test', () => { expect(Date.now()).toBeGreaterThan(0); }); // fails too: 0
```

One bug, two red tests. Let Vitest do it, and undo it in `afterEach`, which runs even when the test fails:

```ts
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

test('offline in the US', () => {
  vi.spyOn(Date, 'now').mockReturnValue(0);      // a method of a global
  vi.stubGlobal('navigator', { onLine: false }); // a whole global
  vi.stubEnv('REGION', 'US');                    // process.env and import.meta.env
  // ...
});
```

**Faking `Date.now` does not change `new Date()`.** In that test `Date.now()` was `0` and `new Date().getFullYear()` was still `2026`. For time, use [fake timers](0006_timers_events_and_dom.md), which replace both.

Globals are shared by every test in one file, so clean up. Other files do not see them, unless `isolate: false` is set: see [parallel tests](0001_setup_and_factory_functions.md#do-parallel-tests-overwrite-a-shared-let).

Do not patch globals in `test.concurrent`: those tests run at the same time. Two of them set `REGION` to `EU` and `US`. The first read back the other's value: `expected 'US' to be 'EU'`.

## Clean-up

Three names that look alike. Each ran on fakes set with `mockReturnValue('stub')`:

| Call | Recorded calls | `vi.fn(() => 'given')` returns | `vi.spyOn(box, 'n')` returns |
|---|---|---|---|
| `vi.clearAllMocks()` | Erased | `'stub'` | `'stub'` |
| `vi.resetAllMocks()` | Erased | `'given'` | `'real'`, still recorded |
| `vi.restoreAllMocks()` | Kept | `'stub'` | `'real'`, no longer a spy |

- `resetAllMocks` makes a bare `vi.fn()` return `undefined` again.
- Jest differs: see [Jest differences](0000_vitest_basics.md#jest-differences).
- A module faked with `vi.mock` stays fake after all three.

| Config | Before each test | Default |
|---|---|---|
| `clearMocks` | `clearAllMocks` | **On** since Vitest 5 |
| `mockReset` | `resetAllMocks` | Off |
| `restoreMocks` | `restoreAllMocks` | Off |
| `unstubGlobals`, `unstubEnvs` | `unstubAllGlobals`, `unstubAllEnvs` | Off |

Turn on the last three in `vitest.config.ts`, and nobody has to remember the `afterEach`. Vitest warns that these options can disturb concurrent tests.

## In an existing suite

| Look for | Do |
|---|---|
| Many `vi.mock` calls at the top of one file | The code under test imports too much. Inject, or split it |
| The same `vi.mock` in many files | Wrap that library once |
| `vi.mock` of your own business rules | Use the real ones |
| `globalThis.x =`, `process.env.X =`, `Date.now =` | Use `stubGlobal`, `stubEnv`, fake timers |
| `spyOn`, `stubGlobal` or `stubEnv`, and no clean-up | Turn on the config options |

## Questions

> [!question]
> Why does Vitest move `vi.mock` above the imports?

> [!answer]-
> The fake must exist before the code under test loads the module.

> [!question]
> A `vi.mock` factory uses a `const` from the same file and throws a `ReferenceError`. What is the fix?

> [!answer]-
> Create the variable in `vi.hoisted`. It is moved up with `vi.mock`.

> [!question]
> A module reads its config at import. How do you test two configs in one file?

> [!answer]-
> Clear, fake, require, act: `vi.resetModules()`, `vi.doMock(...)`, `await import(...)`, then call it.

> [!question]
> `vi.spyOn(menu, 'base')` has no effect on `menu.total()`. Why?

> [!answer]-
> Both are in one file. `total` calls `base` directly, not through the module's exports.

> [!question]
> Which call puts the real method back after `vi.spyOn`: clear, reset or restore?

> [!answer]-
> `restoreAllMocks` removes the spy. `resetAllMocks` runs the real code again but keeps recording. `clearAllMocks` only erases the recorded calls.

## Sources

- Osherove (2024), *The Art of Unit Testing*, 3rd ed.: `jest.mock` pp. 106–109; wrapping direct dependencies p. 109; when to patch at all p. 238; globals and parallel tests pp. 239–241; `spyOn` pp. 241–242; ignoring a module pp. 242–243; Clear-Fake-Require-Act pp. 243–245; the Jest version pp. 246–247; manual mocks p. 247.
- Vitest: [mocking modules](https://vitest.dev/guide/mocking/modules), [`vi`](https://vitest.dev/api/vi), [migration to 5.0](https://vitest.dev/guide/migration) (`clearMocks`, top-level `vi.mock`), [`restoreMocks`](https://vitest.dev/config/restoremocks), [`unstubGlobals`](https://vitest.dev/config/unstubglobals), [`isolate`](https://vitest.dev/config/isolate)
- Outputs are real: Vitest 5.1.2, TypeScript 7.1.2, Jest 30.5.2 for the comparison, Node 22.20, Linux x64. `__mocks__` and default exports are from the docs, not run.
