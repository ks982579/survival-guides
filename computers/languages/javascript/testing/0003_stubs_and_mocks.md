# Stubs and Mocks

How to write stubs, mocks and spies in TypeScript: by hand, then with Vitest's `vi.fn` and `vi.spyOn`. "Book" on this page is *The Art of Unit Testing*. When to use a double at all, and how many: [when to use test doubles](../../../software_testing/0007_when_to_use_test_doubles.md). Jest has most of the same calls under `jest.`: see the [differences](0000_vitest_basics.md#jest-differences).

## Two jobs

A **stub** brings data in: stock count, config, clock. A **mock** stands for a call going out: send mail, tell the kitchen. Assert only on the mock. See [kinds of test double](../../c_sharp/tooling/0007_testing_basics.md#kinds-of-test-double) and [how many mocks](../../../software_testing/0007_when_to_use_test_doubles.md#how-many-mocks).

Name them for their job: `stubStock`, `mockKitchen`. A reader who sees `mock` expects an assertion at the end. The book calls a class used as both `FakeKitchen`. Elsewhere in this guide, a fake is a simple working implementation.

Vitest and Jest call **everything** a mock: `mockReturnValue` makes a stub. The job decides, not the method name.

## The code under test

```ts
export interface Stock { count(item: string): number }
export interface Kitchen { bake(item: string, count: number): void }

export class OrderDesk {
  constructor(private readonly stock: Stock, private readonly kitchen: Kitchen) {}

  order(item: string, count: number): 'ready' | 'waiting' {
    const missing: number = count - this.stock.count(item);
    if (missing <= 0) return 'ready';
    this.kitchen.bake(item, missing);
    return 'waiting';
  }
}
```

## By hand

```ts
test('bakes only what is missing', () => {
  const stubStock: Stock = { count: () => 2 };
  const baked: [item: string, count: number][] = [];
  const mockKitchen: Kitchen = { bake: (item, count) => { baked.push([item, count]); } };

  new OrderDesk(stubStock, mockKitchen).order('rye', 5);

  expect(baked).toEqual([['rye', 3]]);
});
```

No library, nothing to learn, fully typed. For stubs this is often the shortest way. Collect calls in an **array**: a single `let last = ''` hides a second call.

## With `vi.fn`

`vi.fn()` makes a function that records its calls.

```ts
import { expect, test, vi, type Mocked } from 'vitest';

test('bakes only what is missing', () => {
  const stubStock: Stock = { count: vi.fn<Stock['count']>().mockReturnValue(2) };
  const mockKitchen: Mocked<Kitchen> = { bake: vi.fn() };

  new OrderDesk(stubStock, mockKitchen).order('rye', 5);

  expect(mockKitchen.bake).toHaveBeenCalledExactlyOnceWith('rye', 3);
});
```

### Make it answer

| Call | The fake function |
|---|---|
| `vi.fn()` | Returns `undefined` |
| `vi.fn(() => 2)` | Runs your function |
| `.mockReturnValue(2)` | Always returns `2` |
| `.mockReturnValueOnce(1)` | Returns `1` once, then falls back to the default |
| `.mockResolvedValue(x)`, `.mockRejectedValue(err)` | Returns a promise that resolves or rejects |
| `.mockThrow(err)` (Vitest 4.1+) | Throws |
| `.mockImplementation(fn)` | Runs `fn` |

Prefer the permanent forms. `Once` ties the test to how many times, and in what order, the code asks.

Different answers for different arguments (Vitest 5+):

```ts
const priceOf = vi.fn<(item: string) => number>();
vi.when(priceOf, { onUnmatched: 'throw' })
  .calledWith('rye').thenReturn(4)
  .calledWith('bun').thenReturn(1);

priceOf('rye');  // 4
priceOf('cake'); // Error: vi.when: no behavior defined when called with ["cake"]
```

### Check the call

| Assertion | Passes when |
|---|---|
| `toHaveBeenCalledExactlyOnceWith('rye', 3)` | One call, with these arguments |
| `toHaveBeenCalledWith('rye', 3)` | **At least one** call had these arguments. There may be others |
| `toHaveBeenCalledTimes(2)` | Exactly two calls |
| `not.toHaveBeenCalled()` | No call |
| `toHaveBeenNthCalledWith(1, ...)`, `toHaveBeenLastCalledWith(...)` | That call had these arguments |
| `fn.mock.calls` | Not an assertion: the raw list of arguments |

Loosen one argument with an **asymmetric matcher**: `expect.stringContaining('rye')`, `expect.objectContaining({ item: 'rye' })`, `expect.any(Number)`, `expect.anything()`. Loosen only what does not matter: [the assertion accepts anything](../../../software_testing/0007_when_to_use_test_doubles.md#the-assertion-accepts-anything).

Real failure, called with `1` instead of `2`:

```
AssertionError: expected "vi.fn()" to be called once with arguments: [ 'rye', 2 ]

Received:

  1st vi.fn() call:

  [
    "rye",
-   2,
+   1,
  ]
```

### Trap: arguments are kept by reference

```ts
const send = vi.fn<(items: string[]) => void>();
const items = ['rye'];
send(items);
items.push('bun');                                   // after the call
expect(send).toHaveBeenCalledWith(['rye', 'bun']);   // passes!
```

The mock holds the same array, not a copy. If the code changes an object after sending it, copy it at the call: `vi.fn((items: string[]): void => { sent.push([...items]); })`.

## Typed fakes

A bare `vi.fn()` fits any function type. The compiler then stops helping:

| Written | `cancel(item: string): boolean` faked as returning `'yes'` |
|---|---|
| `vi.fn().mockReturnValue('yes')` | **Compiles** |
| `vi.fn<Kitchen['cancel']>().mockReturnValue('yes')` | `error TS2345: Argument of type 'string' is not assignable to parameter of type 'boolean'.` |

| Tool | Use |
|---|---|
| `vi.fn<Stock['count']>()` | Type one function from the interface |
| `Mocked<Kitchen>` | Type a whole fake. Its methods keep `mockReturnValue` and friends |
| `vi.mocked(fn)` | Tell TypeScript that an imported function is a mock. Changes nothing at run time |

### Large interfaces

The code logs one line. `Logger` has four methods:

```ts
const aLogger = (): Mocked<Logger> => ({ debug: vi.fn(), info: vi.fn(), warn: vi.fn(), error: vi.fn() });
```

| Way | When `Logger` gets a new method |
|---|---|
| Literal in every test | Every test stops compiling |
| One factory, as above | One line to change |
| `{} as Logger`, then set `info` | Compiles. A method you did not set fails at run time: `TypeError: log.warn is not a function` |
| Ask for less: `Pick<Logger, 'info'>` in the constructor | Nothing changes |

The last one is [interface segregation](../../../software_design/0000_solid_principles.md#i-interface-segregation), and the best. Which interfaces to fake: [do not mock what you do not own](../../../software_testing/0007_when_to_use_test_doubles.md#do-not-mock-what-you-do-not-own).

Libraries can generate a typed fake from an interface: `vitest-mock-extended` does it for Vitest. The book uses `substitute.js` (`@fluffy-spoon/substitute`); its last npm release is a beta from March 2024. You may also meet **Sinon** and **testdouble.js**, which are stand-alone and work with any runner.

## Spies and partial mocks

`vi.spyOn(object, 'method')` wraps a method of a **real** object. By default the real code still runs:

```ts
class Bill {
  tax(net: number): number { return net * 0.2; }
  total(net: number): number { return net + this.tax(net); }
}

const bill = new Bill();
const tax = vi.spyOn(bill, 'tax');
bill.total(10);                          // 12: the real tax ran
expect(tax).toHaveBeenCalledWith(10);

tax.mockReturnValue(0);
bill.total(10);                          // 10: now it is a stub
tax.mockRestore();
bill.total(10);                          // 12: real again
```

"Spy" has several meanings:

| Source | A spy is |
|---|---|
| Vitest, Jest | A wrapper that records calls. Real code runs until you replace it |
| Book | The same: tracking without changing behaviour |
| Meszaros, *xUnit Test Patterns* | A double that records calls for the test to check later |

An object that is part real and part fake is a **partial mock**. The same by inheritance is **extract and override**: move the awkward line into its own method, and override that in a test subclass.

```ts
export class Till {
  price(amount: number): number { return this.hour() >= 17 ? amount / 2 : amount; }
  protected hour(): number { return new Date().getHours(); }
}

class EveningTill extends Till { protected override hour(): number { return 17; } }
expect(new EveningTill().price(4)).toBe(2);
```

The method must be `protected` or public. A subclass cannot override `private` or `#hour`. The book names such a class `TestableTill`: part real, part fake (p. 102).

Both are for [legacy code](../../../software_testing/0013_legacy_code_and_production.md). The real half can still open a file or call a network, and the test knows the inside of the class. In new code, [inject the dependency](0002_injecting_dependencies.md).

Restoring spies between tests: [clean-up](0004_faking_modules.md#clean-up).

## In an existing suite

| Look for | Problem |
|---|---|
| `expect(stub...).toHaveBeenCalled` on a method that returns data | Checks a stub. The result already shows it |
| `toHaveBeenCalled()` with no arguments | Wrong values pass |
| `as any`, `as unknown as` on a fake | The fake can drift from the real type |
| `vi.spyOn` on the class under test | Tests the inside. Is a class hiding in there? |
| `mockReturnValueOnce` chains | Tied to the order of calls |

## Questions

> [!question]
> Stub or mock: which one do you assert on?

> [!answer]-
> The mock. It stands for a call going out. A stub only brings data in.

> [!question]
> `toHaveBeenCalledWith('rye', 3)` passes. Was the function called once?

> [!answer]-
> Not proven. It needs at least one matching call. Use `toHaveBeenCalledExactlyOnceWith`.

> [!question]
> What is wrong with a bare `vi.fn()` in a typed fake?

> [!answer]-
> It fits any function type, so a wrong return type compiles. Give it the type: `vi.fn<Kitchen['cancel']>()`.

> [!question]
> A mock received `['rye']`, but the assertion sees `['rye', 'bun']`. Why?

> [!answer]-
> The mock keeps the array by reference. The code changed it after the call.

> [!question]
> Does `vi.spyOn(bill, 'tax')` change what `tax` returns?

> [!answer]-
> No. The real method runs until you call something like `mockReturnValue`.

## Sources

- Osherove (2024), *The Art of Unit Testing*, 3rd ed.: terms pp. 62–64 and 84; by hand and naming pp. 87–88; `Fake` classes p. 96; large interfaces and interface segregation pp. 98–101; partial mocks, extract and override pp. 101–103; framework styles pp. 105–106; `jest.fn` pp. 109–112; `substitute.js` pp. 112–117; return values p. 114; spies pp. 241–242.
- Vitest: [`vi`](https://vitest.dev/api/vi), [mock functions](https://vitest.dev/api/mock), [`expect`](https://vitest.dev/api/expect)
- [`@fluffy-spoon/substitute`](https://www.npmjs.com/package/@fluffy-spoon/substitute) and [`vitest-mock-extended`](https://www.npmjs.com/package/vitest-mock-extended) on npm (release data checked December 2026; neither was run here)
- Outputs are real: Vitest 5.1.2, TypeScript 7.1.2, Node 22.20, Linux x64.
