# Injecting Dependencies

Ways to hand TypeScript code its clock, store or logger, so a test can hand it something else. "Book" on this page is *The Art of Unit Testing*. Why this matters, and which dependencies hide: [designing for testability](../../../software_testing/0008_designing_for_testability.md#hidden-dependencies). What to pass in: [stubs and mocks](0003_stubs_and_mocks.md).

## The problem

Bread is half price from 17:00:

```ts
export function priceNow(price: number): number {
  return new Date().getHours() >= 17 ? price / 2 : price;
}
```

The function picks its own hour, so the test cannot. A test with `if (new Date().getHours() >= 17)` around its assertion checks one half in the morning and the other half in the evening. It is never the same test twice.

| Term | Meaning |
|---|---|
| **Control** | Who creates and configures the dependency. Above: the function |
| **Inversion of control** | The caller creates it instead |
| **Dependency injection** | Handing the dependency in |
| **Injection point** | Where it goes in: a parameter, a constructor. One kind of [seam](../../../software_testing/0013_legacy_code_and_production.md#seams) |

## Which one?

| Way in | Choose it when | Cost |
|---|---|---|
| [Value](#a-value) | The code needs one fact, once | Every caller must get the fact |
| [Function](#a-function) | It needs the fact later, repeatedly, or must see it fail | One more parameter |
| [Factory function](#a-factory-function) | Many calls share the same dependencies | One more step to call it |
| [Class constructor](#a-constructor) | Several methods share dependencies or state | More code |
| [Object with an interface](#an-object-with-an-interface) | The dependency has several methods | An interface to maintain |
| [Module seam](#a-module-seam) | Callers cannot change | Test-only code in production, shared state |
| [Faking the import](0004_faking_modules.md) | The code cannot change at all | The test knows the file layout |

The idea is the same each time. Only the syntax differs. Book: use what fits the team and codebase. My order: start at the top, and stop at the first one that works.

## A value

```ts
export function priceAt(price: number, hour: number): number {
  return hour >= 17 ? price / 2 : price;
}

expect(priceAt(4, 17)).toBe(2);
expect(priceAt(4, 16)).toBe(4);
```

Now it is a **pure function**: the result depends only on the parameters, and nothing else changes. Pure functions need no doubles.

## A function

```ts
export type GetHour = () => number;
const realHour: GetHour = () => new Date().getHours();

export function priceWith(price: number, getHour: GetHour = realHour): number {
  return priceAt(price, getHour());
}

expect(priceWith(4, () => 17)).toBe(2);
```

The default parameter is not from the book. Existing callers keep writing `priceWith(4)`, so this is a safe first step in old code. The price: a caller who forgets the argument gets the real clock, silently.

A function can also fail on demand. A value cannot:

```ts
const brokenClock = (): number => { throw new Error('no clock'); };
expect(() => priceWith(4, brokenClock)).toThrow('no clock');
```

## A factory function

A function that takes the dependencies and returns the function you want. It is a **higher-order function**.

```ts
export function makePricer(getHour: GetHour): (price: number) => number {
  return (price) => priceAt(price, getHour());
}

export const currentPrice = makePricer(realHour); // production: wired once

const eveningPrice = makePricer(() => 17);        // test: arrange
expect(eveningPrice(4)).toBe(2);                  // act and assert
```

| Name | Means |
|---|---|
| **Partial application** | Fix some arguments now, get a function that takes the rest |
| **Currying** | Turn one function of many arguments into a chain that can take them one by one. Libraries such as lodash do it: `_.curry(fn)` |

The book sometimes uses both names as one (p. 82), but says that a closure like the one above is **not** currying (pp. 93–94). It needs no library.

Not the same as a factory function **in the tests**, which hides how the object is built: see [setup and factory functions](0001_setup_and_factory_functions.md).

## A constructor

```ts
export interface Clock { hour(): number }

export class Till {
  constructor(private readonly clock: Clock) {}
  price(price: number): number { return priceAt(price, this.clock.hour()); }
}
```

- A constructor parameter says: required. A settable property says: optional.
- Configure once, call many times.
- Creating a `Till` in twenty tests? Use one [factory function](0001_setup_and_factory_functions.md#the-fix-factory-functions).
- Frameworks with a container (Angular) inject this way. In a unit test, call `new` yourself, inside that factory function. Book: you do not need the container for good tests, and the author rarely uses one there (p. 77).

Before classes, a **constructor function** did this: `function Till(clock) { this.price = ... }`, called with `new`. You meet it in old code.

## An object with an interface

TypeScript checks the **shape**, not the name. No `implements` is needed, so an object literal will do:

```ts
const till = new Till({ hour: () => 17 });
expect(till.price(4)).toBe(2);
```

Plain JavaScript accepts any object with the right methods too (**duck typing**), but finds a wrong one only at run time. The compiler finds it earlier:

```ts
const wrongHour: Clock = { hour: () => '17' };
// error TS2322: Type 'string' is not assignable to type 'number'.
```

Keep the interface as small as the code needs. Ten methods in the interface are ten methods in every fake: see [large interfaces](0003_stubs_and_mocks.md#large-interfaces).

Book: start the name with `I` (`IClock`) if several classes will implement it. That is a team choice. Follow the codebase.

### Lost `this`

Passing a method as a function cuts it from its object:

```ts
export class ShopClock implements Clock {
  constructor(private readonly offset: number) {}
  hour(): number { return 10 + this.offset; }
}

const clock = new ShopClock(1);
priceWith(4, clock.hour);         // TypeError: Cannot read properties of undefined (reading 'offset')
priceWith(4, () => clock.hour()); // 4
```

It compiles. A test with a fake function never sees it. One test with the real clock does.

## A module seam

The module keeps its imports in an object that a test can swap:

```ts
import { readHour } from './system-hour';

const real = { readHour };
let deps = { ...real };

export function inject(fakes: Partial<typeof real>): () => void {
  deps = { ...deps, ...fakes };
  return () => { deps = { ...real }; };
}

export function price(amount: number): number {
  return deps.readHour() >= 17 ? amount / 2 : amount;
}
```

```ts
import { expect, onTestFinished, test } from 'vitest';

test('half price in the evening', () => {
  onTestFinished(inject({ readHour: () => 17 })); // undo, even when the test fails
  expect(price(4)).toBe(2);
});
```

| Good | Bad |
|---|---|
| No caller changes | `inject` is public, for tests only |
| No test-framework magic | Forget the undo, and the next test gets the fake |
| | The fake copies the API of the import |

For the last one, import your own small wrapper, not the library: [do not mock what you do not own](../../../software_testing/0007_when_to_use_test_doubles.md#do-not-mock-what-you-do-not-own).

## In an existing codebase

| Look for | Means |
|---|---|
| `new Date()`, `Date.now()`, `Math.random()`, `crypto.randomUUID()`, `process.env` inside a function | Hidden input: pass it in |
| `import { db } from './db'` next to business rules | Hard-wired. Pass it in at the function or constructor |
| `if` around an assertion | The test does not control an input |
| `inject` or `setForTesting` exports | A module seam. Check that every test undoes it |

Cannot change the code yet? For time, use [fake timers](0006_timers_events_and_dom.md). For the rest, [fake the module](0004_faking_modules.md).

## Questions

> [!question]
> When is a function a better injection than a plain value?

> [!answer]-
> When the code needs the value later or repeatedly, or when a test must make the dependency fail.

> [!question]
> What does a factory function such as `makePricer(getHour)` return, and what does the test gain?

> [!answer]-
> A function with the dependencies already fixed. The test calls the factory in arrange, and the result in act.

> [!question]
> Why does `{ hour: () => 17 }` work as a `Clock` without `implements`?

> [!answer]-
> TypeScript checks the shape, not the name.

> [!question]
> `priceWith(4, clock.hour)` compiles but throws. Why?

> [!answer]-
> The method is cut from its object, so `this` is undefined. Pass `() => clock.hour()`.

> [!question]
> Name a drawback of a module seam with `inject()`.

> [!answer]-
> One of: a test-only function is public, a forgotten undo leaks the fake into the next test, or the fake copies a library's API.

## Sources

- Osherove (2024), *The Art of Unit Testing*, 3rd ed.: dependency on time and tests that change pp. 64–66; value pp. 66–67; terms p. 68; function and factory pp. 69–70; module seam pp. 70–73 and 91–92; constructor function pp. 73–74; constructor and test factory pp. 74–76; containers p. 77; object and interface pp. 76–81; currying, and a factory without it pp. 92–94; optional properties p. 95; `I` prefix p. 98.
- [TypeScript: type compatibility](https://www.typescriptlang.org/docs/handbook/type-compatibility.html) (structural typing)
- [MDN: `this`](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Operators/this)
- [Vitest: `onTestFinished`](https://vitest.dev/api/hooks#ontestfinished)
- Examples run with Vitest 5.1.2, TypeScript 7.1.2, Node 22.20, Linux x64.
