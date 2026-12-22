# Setup and Factory Functions

Where test setup belongs: hooks such as `beforeEach`, or small functions that each test calls. "Book" means Osherove with Khorikov, *The Art of Unit Testing*, 3rd ed. Syntax basics are in [Vitest basics](0000_vitest_basics.md). The same choice in C#: [factory methods](../../c_sharp/tooling/0009_xunit_fixtures_and_parallelism.md#prefer-factory-methods-to-constructor-setup).

The examples test a small class: `new LibraryDesk(maxLoans)`, `lend(member, title): boolean`, `loansOf(member)`.

## Hooks

| Hook | Runs |
|---|---|
| `beforeEach`, `afterEach` | Around every test in its `describe`, or in the file |
| `beforeAll`, `afterAll` | Once for the `describe` or file |
| `onTestFinished(fn)` | Called **inside** a test: cleans up after that test, also when it fails |

Real order for a test inside a nested `describe`, with two hooks of each kind outside:

```
outer1 outer2 inner T1 after2 after1 cleanup
```

Outer before inner. `afterEach` runs last one first. `cleanup` is a function that the inner `beforeEach` returned.

## The problem: scroll fatigue

Setup in hooks removes repeated lines. It also moves the story out of the test:

```ts
describe('LibraryDesk', () => {
  let desk: LibraryDesk;
  beforeEach(() => {
    desk = new LibraryDesk(2);
  });

  describe('member at the limit', () => {
    let accepted: boolean;
    beforeEach(() => {
      desk.lend('ann', 'Emma');
      desk.lend('ann', 'Dune');
      accepted = desk.lend('ann', 'Ulysses');
    });

    it('refuses the loan', () => {
      expect(accepted).toBe(false); // accepted what? limit of what?
    });
  });
});
```

The reader must scroll up through two hooks to understand one line. The book calls this **scroll fatigue** (p. 47). It grows with each scenario.

| Setup in `beforeEach` | Problem |
|---|---|
| Objects that only some tests use | Nobody knows who needs what. The hook becomes the file's "garbage bin" (p. 49) |
| Mocks and stubs | The test does not show that a fake is in play, or what it answers (p. 191) |
| The act step | The test is only an assertion. What was called? |
| `let` variables, filled later | They can hold old values if a hook forgets to reset them |

A hook also cannot take parameters or return a value to the test. So it must be general, while tests need specific things (p. 176).

## The fix: factory functions

A **factory function** builds the object a test needs. Defaults cover what does not matter. The test names what does.

```ts
interface DeskOptions {
  maxLoans?: number;
  annHas?: readonly string[];
}

function makeDesk({ maxLoans = 5, annHas = [] }: DeskOptions = {}): LibraryDesk {
  const desk = new LibraryDesk(maxLoans);
  for (const title of annHas) desk.lend('ann', title);
  return desk;
}

test('lend, member at the limit, refuses', () => {
  const desk = makeDesk({ maxLoans: 2, annHas: ['Emma', 'Dune'] });

  const accepted: boolean = desk.lend('ann', 'Ulysses');

  expect(accepted).toBe(false);
});

test('lend, member below the limit, accepts', () => {
  const desk = makeDesk({ maxLoans: 2, annHas: ['Emma'] });

  expect(desk.lend('ann', 'Dune')).toBe(true);
});
```

- The whole story is in the test: limit 2, has 2, refused.
- No `let`. Each test owns its state.
- The constructor changes? [Edit one function](../../../software_testing/0016_maintaining_tests.md#one-place-that-creates-the-object).
- `describe` is now optional (p. 52).
- Fakes work the same way: `const mailer = makeMailer()` in the test, not in a hook (p. 192). See [stubs and mocks](0003_stubs_and_mocks.md).

**Keep the values that decide the result in the test.** `makeFullDesk()` hides the limit again. This is the same idea as a [test data builder](../../../software_testing/0011_good_tests_and_test_smells.md#smells-that-waste-time).

Helpers can also hold a repeated act or assertion. A hook cannot do that (pp. 175–176).

## Where setup belongs

| Setup | Put it in |
|---|---|
| Values that decide the result | The test |
| Building objects and fakes | A factory function, called by the test |
| Reset of state shared by all tests: module cache, clock, globals | `beforeEach` or `afterEach` |
| Clean-up of something one test made: file, server | `onTestFinished`, inside the factory |
| Slow resource shared on purpose: database, container | `beforeAll`, in integration tests |

The book avoids `beforeAll` and `afterAll` in unit tests (p. 45), and has almost stopped using setup hooks (p. 176). Kent C. Dodds also prefers functions to nested hooks, but keeps hooks for clean-up. Clean-up at the end of a test body does not run when an assertion fails first.

### Reset shared state in a hook

`holdCache.ts` keeps a `Set` at module level. Without a reset, the second test fails, because the first one left a hold:

```ts
beforeEach(() => {
  clearHolds(); // module state outlives each test
});

test('hold is recorded', () => { addHold('Emma'); expect(isOnHold('Emma')).toBe(true); });
test('no hold by default', () => { expect(isOnHold('Emma')).toBe(false); });
```

This hook applies to every test and hides nothing they need to show. The book does the same (p. 173).

Another test **file** did not see the hold. By default Vitest gives each file its own copy of the modules.

### Clean up in the factory

```ts
function makeTempFolder(): string {
  const folder: string = mkdtempSync(join(tmpdir(), 'loans-'));
  onTestFinished(() => rmSync(folder, { recursive: true }));
  return folder;
}
```

The folder was gone after a passing test and after a failing one. In concurrent tests, take `onTestFinished` from the test context instead.

### Vitest fixtures

`test.extend` puts a factory behind a parameter. It runs only for tests that ask for it:

```ts
import { expect, test as base } from 'vitest';

const test = base.extend('desk', () => new LibraryDesk(2));

test('lend, new desk, accepts', ({ desk }) => {
  expect(desk.lend('ann', 'Emma')).toBe(true);
});
```

Good for resources with clean-up. For plain objects, a function is simpler and its arguments stay visible in the test.

## Traps

### An arrow without braces

In Vitest, a function returned from `beforeEach` is clean-up code. An assignment returns its value:

```ts
let refuses: number = 0;
let refuse: () => boolean;
beforeEach(() => (refuse = () => { refuses++; return false; })); // returns the function!

test('first', () => { expect(refuses).toBe(0); });  // passes
test('second', () => { expect(refuses).toBe(0); }); // fails: expected 1 to be +0
```

No test called `refuse`. Vitest did, after the first test. Use braces: `beforeEach(() => { refuse = ...; });`.

### Do parallel tests overwrite a shared `let`?

The book warns that it can happen in Jest (p. 46). Its appendix is more exact: only **files** run in parallel, and the tests **inside** one file run one after another (p. 240). Vitest does the same by default. Each file has its own modules.

Three async tests shared `let desk`, reset in `beforeEach`, and each added one loan:

| Run as | Result |
|---|---|
| Default, Jest 30 and Vitest 5 | All pass |
| `describe.concurrent` (Vitest) | All fail: `expected 3 to be 1` |

So a shared `let` is safe until somebody adds `.concurrent`. State made inside each test is safe in both. State outside the process (one database, one file) is shared by parallel files too.

## Recognise it

| In the test file | Means |
|---|---|
| A test of one line: `expect(result).toBe(true)` | Arrange and act are hidden in hooks |
| `let` list at the top of `describe` | State shared through hooks |
| `beforeEach` with fakes that one test uses | Move them into that test |
| Three levels of `describe`, each with a `beforeEach` | Flatten, use a factory |
| One `beforeEach` that resets a clock or cache | Fine |

## Questions

> [!question]
> What is scroll fatigue?

> [!answer]-
> The reader must scroll through hooks and outer blocks to understand one test, because its setup is not in the test.

> [!question]
> What can a factory function do that `beforeEach` cannot?

> [!answer]-
> Take parameters and return a value. So each test asks for exactly what it needs, and shows it.

> [!question]
> When is `beforeEach` the right place?

> [!answer]-
> To reset state that all tests share: a module cache, the clock, globals.

> [!question]
> Why put clean-up in `onTestFinished` and not on the last line of the test?

> [!answer]-
> A failed assertion stops the test, so the last line never runs. `onTestFinished` runs also when the test fails.

> [!question]
> Do two tests in the same file run at the same time?

> [!answer]-
> Not by default. Files run in parallel; tests in one file run in order, unless marked `concurrent`.

## Sources

- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed.: `beforeEach` and scroll fatigue pp. 45–49; factory functions pp. 49–51; without `describe` p. 52; resetting a shared resource p. 173; files run in parallel, tests in a file do not p. 240; limits of setup methods pp. 175–176; fakes in setup pp. 191–192.
- Vitest docs: [hooks](https://vitest.dev/api/hooks), [parallelism](https://vitest.dev/guide/parallelism), [test context and fixtures](https://vitest.dev/guide/test-context), [migrating from Jest: hooks](https://vitest.dev/guide/migration/jest#hooks)
- [Jest: setup and teardown](https://jestjs.io/docs/setup-teardown#order-of-execution) (tests in a file run serially)
- [Kent C. Dodds: Avoid nesting when you're testing](https://kentcdodds.com/blog/avoid-nesting-when-youre-testing)
- Outputs are real: Vitest 5.1.2, Jest 30.5.2, TypeScript 7.1.2, Node 22.20, Linux x64.
