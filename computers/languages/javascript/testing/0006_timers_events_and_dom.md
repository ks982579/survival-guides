# Timers, Events and the DOM

Testing code that waits, code that announces things with events, and code that changes a web page. "Book" means Osherove, *The Art of Unit Testing*. Promises and `fetch` are in [async code](0005_async_code.md).

## Fake timers

**Fake timers** replace `setTimeout`, `setInterval`, `Date` and others with versions that move only when the test says so.

This saves a text 500 ms after the last key press (a **debounce**):

```ts
export function createAutosave(save: (text: string) => void, waitMs: number = 500): (text: string) => void {
  let timer: ReturnType<typeof setTimeout> | undefined;
  return (text: string): void => {
    clearTimeout(timer);
    timer = setTimeout(() => save(text), waitMs);
  };
}
```

```ts
beforeEach(() => { vi.useFakeTimers(); });
afterEach(() => { vi.useRealTimers(); });

test('saves once, 500 ms after the last key', () => {
  const save = vi.fn<(text: string) => void>();
  const type = createAutosave(save);

  type('He');
  vi.advanceTimersByTime(499);
  type('Hello');
  vi.advanceTimersByTime(499);
  expect(save).not.toHaveBeenCalled();

  vi.advanceTimersByTime(1);
  expect(save).toHaveBeenCalledExactlyOnceWith('Hello');
});
```

It checks both sides of the boundary, 499 and 500 ms, and does not wait.

| `vi.` | Does |
|---|---|
| `useFakeTimers()` / `useRealTimers()` | On / off. Turning off discards waiting timers |
| `advanceTimersByTime(ms)` | Moves time and fires what is due |
| `advanceTimersToNextTimer()` | Jumps to the next timer. Good for stepping through `setInterval` |
| `runOnlyPendingTimers()` | Fires the timers waiting now, not the ones they start |
| `runAllTimers()` | Fires until none are left |
| `setSystemTime(date)` | Sets `Date`. Fires no timers |
| `getTimerCount()` | How many timers wait |
| `...Async` versions | Same, and let promises run in between |

The names are the same in Jest, with `jest.` in front. Prefer `advanceTimersByTime`: it also checks **how long** the wait is. "Run all" passes for 5 ms and for 5 hours.

### Promises between timers: use the `Async` version

```ts
export async function pollUntil(isDone: () => Promise<boolean>, everyMs: number): Promise<number> {
  let tries: number = 1;
  while (!(await isDone())) {
    await new Promise<void>((resolve) => setTimeout(resolve, everyMs));
    tries++;
  }
  return tries;
}

test('polls every minute until done', async () => {
  const isDone = vi.fn<() => Promise<boolean>>()
    .mockResolvedValueOnce(false)
    .mockResolvedValueOnce(false)
    .mockResolvedValue(true);
  const result: Promise<number> = pollUntil(isDone, 60_000); // no await yet: time must move first

  await vi.advanceTimersByTimeAsync(120_000);

  expect(await result).toBe(3);
});
```

With plain `advanceTimersByTime(120_000)` this test timed out. The first timer starts only after `await isDone()`, and the plain version gives promises no chance to run.

### Traps

| Trap | What I saw | Fix |
|---|---|---|
| `expect` only inside the timer's callback | Timer never fired, test **passed** | Record with `vi.fn()`, assert at the end |
| `runAllTimers()` with a `setInterval` | `Aborting after running 10000 timers, assuming an infinite loop!` | `advanceTimersByTime` |
| `await` on a real pause in the test | Times out: that timer is fake too | `advanceTimersByTimeAsync` |
| `findBy...` or `user-event` with fake timers | Times out | [Below](#testing-library-with-fake-timers) |
| No `useRealTimers()` after the test | Later tests in the file get fake time | `afterEach` |

The book's two `setTimeout` tests assert inside the callback (pp. 139–140), so they have the first trap. Its `setInterval` test collects the results and asserts at the end (pp. 140–141). The book also names `jest.resetAllTimers` (p. 139). Jest 30 has no such function: use `useRealTimers()`.

**By hand.** You can also replace `globalThis.setTimeout` yourself ([monkey-patching](0004_faking_modules.md#globals)). The book calls it more error-prone, because you must clean up yourself (p. 139).

**Or pass the time in.** A rule about dates needs no fake timers if today is a parameter. See [inject the clock, or pass the date](../../../software_testing/0008_designing_for_testability.md#inject-the-clock-or-pass-the-date).

## Event emitters

An **event emitter** sends named events to whoever subscribed. The event is the result, so the test subscribes:

```ts
import { EventEmitter } from 'node:events';

export class Till extends EventEmitter<{ sold: [item: string, cents: number] }> {
  sell(item: string, cents: number): void {
    if (cents <= 0) return;
    this.emit('sold', item, cents);
  }
}

test('a sale is announced with item and price', () => {
  const till = new Till();
  const onSold = vi.fn<(item: string, cents: number) => void>();
  till.on('sold', onSold);                    // subscribe before the act

  till.sell('tea', 250);

  expect(onSold).toHaveBeenCalledExactlyOnceWith('tea', 250);
});
```

- Assert **outside** the listener. With `expect` only in the listener, a test whose event never came passed.
- The book solves that with Jest's `done`. The spy also catches an event sent twice, and can check that nothing was sent: `expect(onSold).not.toHaveBeenCalled()`.
- `emit` calls listeners synchronously, so there is nothing to wait for.
- Event comes later? `const [value] = await once(emitter, 'ready');` with `once` from `node:events`. Call `once` before the event: it misses earlier ones.

## Click events and the DOM

A click is the entry point. The changed page is the exit point.

| Test | Worth |
|---|---|
| Subscribe to `click`, click, check that the click happened | None (Book p. 143). It tests the browser, not your code |
| Click, check what changed on the page | Proves the handler is connected and works |

Vitest runs in Node, which has no DOM. **jsdom** imitates one. Turn it on per file with a comment, or for all files with `environment: 'jsdom'` in the config:

```ts
// @vitest-environment jsdom
```

```ts
export function wireCupCounter(root: HTMLElement): void {
  const button: HTMLButtonElement = root.querySelector('button')!;
  const status: HTMLElement = root.querySelector('[role=status]')!;
  let cups: number = 0;
  button.addEventListener('click', () => {
    cups++;
    status.textContent = `${cups} in the basket`;
    button.disabled = cups === 2; // two per customer
  });
}

beforeEach(() => {
  document.body.innerHTML = '<button>Add cup</button> <p role="status">Basket is empty</p>';
  wireCupCounter(document.body);
});

test('click adds a cup', () => {
  document.querySelector('button')!.click();
  expect(document.querySelector('[role=status]')!.textContent).toBe('1 in the basket');
});
```

The markup above is a copy, so it can drift from the real page. If the page is a file, load that file, as the book does (p. 144): `document.documentElement.innerHTML = readFileSync('index.html', 'utf8')`.

A function that takes the root is easier to test than a script that wires itself on `window`'s `load` event. For such a script, the test must import it, then send the event: `window.dispatchEvent(new Event('load'))`.

**jsdom is not a browser.** It does no layout: `getBoundingClientRect()` returned all zeros. `innerText` was `undefined`, and setting it did not change the page. Use `textContent`. For layout, styles and navigation, use a real browser: [end-to-end tests](../../../software_testing/0010_end_to_end_tests.md).

## DOM Testing Library

Finds elements the way a user does, by role and text, not by ID or CSS. The React, Vue and Angular versions share its queries.

```ts
import { screen } from '@testing-library/dom';
import userEvent from '@testing-library/user-event';

test('click adds a cup', async () => {
  const user = userEvent.setup();
  await user.click(screen.getByRole('button', { name: 'Add cup' }));
  expect(screen.getByRole('status').textContent).toBe('1 in the basket');
});
```

Which query to use, and `getBy`, `queryBy`, `findBy`: [React components](0007_react_components.md#finding-elements).

**`findBy` returns a promise.** `expect(findByText(root, 'saved')).toBeTruthy()` passed with no such text on the page. The book's last example has this bug (p. 145). Write `await screen.findByText('saved')`.

### `fireEvent` or `user-event`?

`fireEvent` sends one event. `user-event` does what a user does, with every event on the way. The book uses `fireEvent`. Testing Library recommends `user-event`.

| | `fireEvent` | `user-event` |
|---|---|---|
| Type "A" | `input` | `pointerdown mousedown focus click keydown keypress beforeinput input keyup` |
| Click a button with `pointer-events: none` | Handler **ran** | Error: `Unable to perform pointer interaction` |

(The events are the ones I listened for.) Use `fireEvent` for what `user-event` cannot do yet.

### Testing Library with fake timers

`user-event` pauses between inputs with `setTimeout`. With fake timers, that pause never ends. Tell it how to move time:

```ts
const user = userEvent.setup({ advanceTimers: (ms: number) => { vi.advanceTimersByTime(ms); } });
```

`findBy` and `waitFor` hang too. Testing Library moves fake time by itself only when it finds a global called `jest`. In Vitest, let time run on by itself:

```ts
vi.useFakeTimers({ shouldAdvanceTime: true });
```

This also freed `user-event` clicks. With the React version, `advanceTimers` alone still hung, so use `shouldAdvanceTime` there. If a test does not need fake timers, leave them off.

## Questions

> [!question]
> Why prefer `advanceTimersByTime(500)` to `runAllTimers()`?

> [!answer]-
> It also checks how long the wait is. `runAllTimers` passes for any delay, and aborts on a `setInterval`.

> [!question]
> When do you need `advanceTimersByTimeAsync`?

> [!answer]-
> When promises run between the timers, as in a polling loop. The plain version gives them no chance to run.

> [!question]
> A test asserts only inside an event listener. When does it pass wrongly?

> [!answer]-
> When the event is never sent. Subscribe with `vi.fn()` and assert after the act.

> [!question]
> What should a click test check?

> [!answer]-
> What changed on the page. That the click happened proves nothing.

## Sources

- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed., ch. 6: timers pp. 138–141; event emitters pp. 141–142; click events pp. 142–144; DOM Testing Library pp. 144–145.
- [Vitest: timers](https://vitest.dev/guide/mocking/timers), [`vi` fake timers](https://vitest.dev/api/vi#fake-timers), [test environment](https://vitest.dev/guide/environment), [Jest: the `jest` object](https://jestjs.io/docs/jest-object) (same timer names)
- [Node.js: events](https://nodejs.org/api/events.html)
- Testing Library: [firing events](https://testing-library.com/docs/dom-testing-library/api-events/), [async methods](https://testing-library.com/docs/dom-testing-library/api-async/), [user-event](https://testing-library.com/docs/user-event/intro/), [`advanceTimers`](https://testing-library.com/docs/user-event/options/), [fake timers](https://testing-library.com/docs/using-fake-timers/). The check for a `jest` global is in `@testing-library/dom`, `dist/helpers.js`.
- Results are real: Vitest 5.1.2, jsdom 29.1.1, @testing-library/dom 10.4.2, user-event 14.6.15, Node 22.20, Linux x64.
