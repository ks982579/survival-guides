# Testing React Components

Rendering a component in a test, finding elements, acting like a user, waiting for the UI, hooks, and the network.

**Not from the book.** This page comes from the official React Testing Library, user-event, Vitest, Mock Service Worker and React docs. DOM basics and `user-event` against `fireEvent`: [timers, events and the DOM](0006_timers_events_and_dom.md).

The rule behind Testing Library: **"The more your tests resemble the way your software is used, the more confidence they can give you."** So a test uses labels, buttons and visible text, not state or component instances.

## Set-up

```bash
npm install -D vitest jsdom @testing-library/react @testing-library/dom @testing-library/user-event @testing-library/jest-dom msw
```

```ts
// vitest.config.ts
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: { environment: 'jsdom', setupFiles: ['./test/setup.ts'] },
});
```

```ts
// test/setup.ts
import '@testing-library/jest-dom/vitest'; // adds toBeInTheDocument, toBeDisabled, toHaveTextContent...
import { cleanup } from '@testing-library/react';
import { afterEach } from 'vitest';

afterEach(() => { cleanup(); });
```

**Why `cleanup`?** Testing Library cleans up by itself only if it finds a global `afterEach`. Vitest has none unless you set `globals: true`. Without it, the first test's component stays on the page, and the second test failed: `Found multiple elements with the role "button"`.

## The component

```tsx
export function ParcelSearch(): ReactElement {
  const [draft, setDraft] = useState<string>('');
  const { message, isLoading, search } = useParcelMessage();

  function submit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    void search(draft);
  }

  return (
    <form onSubmit={submit}>
      <label>Parcel number <input value={draft} onChange={(e) => setDraft(e.target.value)} /></label>
      <button disabled={draft === '' || isLoading}>Track</button>
      {isLoading ? <p>Searching…</p> : <p role="status">{message}</p>}
    </form>
  );
}
```

The hook calls [`parcelMessage`](0005_async_code.md#extract-entry-point), which uses `fetch`:

```ts
export function useParcelMessage(): ParcelSearchState {
  const [message, setMessage] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);

  async function search(id: string): Promise<void> {
    setIsLoading(true);
    setMessage(await parcelMessage(id));
    setIsLoading(false);
  }
  return { message, isLoading, search };
}
```

## A test

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

test('shows how far away the parcel is', async () => {
  const user = userEvent.setup();                                                      // before render
  render(<ParcelSearch />);

  await user.type(screen.getByRole('textbox', { name: 'Parcel number' }), '42');
  await user.click(screen.getByRole('button', { name: 'Track' }));

  expect(await screen.findByText('3 stops away')).toBeInTheDocument();
});
```

The component, the hook, the rules and `fetch` all really run. Only the server's answer is fake ([below](#network-mock-service-worker)). `'42{Enter}'` in `type` submits with the keyboard.

A component that calls back its parent gets a [`vi.fn()`](0003_stubs_and_mocks.md) as the prop. The call is its result: `expect(onSave).toHaveBeenCalledWith('42')`.

## Finding elements

In Testing Library's order of preference:

| Query | For |
|---|---|
| `getByRole('button', { name: 'Track' })` | Almost everything. `name` is the **accessible name**: label, button text or `aria-label` |
| `getByLabelText` | Form fields. Also passwords, which have no role |
| `getByText` | Text outside forms |
| `getByPlaceholderText`, `getByDisplayValue`, `getByAltText`, `getByTitle` | When none of the above fits |
| `getByTestId` | Last choice. The user cannot see it |

If no role fits, the page may be hard to use with a screen reader. Fix the page, not the test. A failed `getByRole` lists the roles that are there. `screen.debug()` prints the DOM.

Avoid `container.querySelector('.btn')`: it breaks when markup changes.

| Start | 0 matches | 1 match | More | Waits |
|---|---|---|---|---|
| `getBy` | Error | Element | Error | No |
| `queryBy` | `null` | Element | Error | No |
| `findBy` | Error | Element | Error | Up to 1 s |

- `getAllBy`, `queryAllBy` and `findAllBy` return arrays.
- To check that something is **not** there: `expect(screen.queryByText('Unknown parcel')).not.toBeInTheDocument()`.
- A string matches the whole text and its case. For part of it, use a regular expression: `/stops away/i`.

## Waiting for the UI

```tsx
test('shows progress, then the answer', async () => {
  server.use(http.get(parcelUrl, async () => { await delay(50); return HttpResponse.json({ stopsLeft: 0 }); }));
  const user = userEvent.setup();
  render(<ParcelSearch />);

  await user.type(screen.getByRole('textbox', { name: 'Parcel number' }), '42{Enter}');

  expect(screen.getByText('Searching…')).toBeInTheDocument();
  await waitForElementToBeRemoved(() => screen.queryByText('Searching…'));
  expect(screen.getByRole('status')).toHaveTextContent('At your door');
});
```

`delay` comes from `msw/utils/delay`. It keeps the progress text on the page long enough to check it.

| Wait for | Use |
|---|---|
| Something appears | `await screen.findBy...` |
| Something disappears | `await waitForElementToBeRemoved(...)`. It must be there first |
| Anything else | `await waitFor(() => { expect(...)... })`. May run many times, so only assert in it |

**`act`** makes React finish its updates before you assert. `render`, `user-event` and `findBy` handle it for you. You need it when the test itself causes an update, such as moving fake timers:

```tsx
act(() => { vi.advanceTimersByTime(3000); });
```

Without `act` there, the page still showed the old text. Fake timers also make `findBy` and `user-event` hang in Vitest: [the fix](0006_timers_events_and_dom.md#testing-library-with-fake-timers).

## Network: Mock Service Worker

**Mock Service Worker** (MSW) catches requests and answers them. The code still calls the real `fetch`. Vitest's docs recommend it.

```ts
// test/server.ts
import { http, HttpResponse } from 'msw/http';
import { setupServer } from 'msw/node';

export const parcelUrl: string = 'https://parcels.example/api/parcels/:id';

export const server = setupServer(
  http.get(parcelUrl, ({ params }) =>
    params.id === '42' ? HttpResponse.json({ stopsLeft: 3 }) : new HttpResponse(null, { status: 404 })),
);
```

```ts
// add to test/setup.ts
beforeAll(() => { server.listen({ onUnhandledFrame: 'error' }); });
afterEach(() => { server.resetHandlers(); });
afterAll(() => { server.close(); });
```

One test needs another answer? Override it there. `resetHandlers` removes the override afterwards.

```tsx
test('service down: asks the user to try later', async () => {
  server.use(http.get(parcelUrl, () => new HttpResponse(null, { status: 503 })));
  // render, type '42{Enter}', then:
  expect(await screen.findByText('Try again later')).toBeInTheDocument();
});
```

No connection at all: `HttpResponse.error()`.

- **MSW 3 changed names.** In version 2: `import { http } from 'msw'` and `onUnhandledRequest`. Many examples online, and Vitest's own page, still show those. In 3.0.13 the old import still works. The old option does not: `tsc` rejects it, and at run time it is ignored, so an unhandled request goes to the **real network** with only a warning.
- **`'error'` may not fail the test.** A request with no handler makes `fetch` reject. This component catches that and shows "Try again later". So a "service down" test with a wrong URL, and no default handler for the right one, still passed. Look for `[MSW] Error: intercepted a request without a matching request handler` in the output.
- **Do not assert that a request was sent.** MSW's advice: check how the UI reacts. Let the handler answer 400 when the request is wrong. Exception: one-way calls such as analytics, which show nothing.

## Hooks

Test a hook through a component that uses it. The test above already covers `useParcelMessage`. `renderHook` is mostly for hooks that are shared as a library:

```tsx
test('hook: ends with the message', async () => {
  const { result } = renderHook(() => useParcelMessage());

  await act(() => result.current.search('42'));

  expect(result.current.message).toBe('3 stops away');
});
```

- Without `act`, `message` was still `''`.
- Read `result.current` each time. A copy taken before the update is old.

## Other cases

| Case | How |
|---|---|
| Needs a context (theme, router, store) | `render(ui, { wrapper: Providers })`. Used everywhere: put it in your own `render` helper |
| Props change | `const { rerender } = render(<Price amount={5} />); rerender(<Price amount={6} />);` |
| Clean-up when it leaves the page | `const { unmount } = render(...)`, `unmount()`, then check |
| Throws while rendering | `expect(() => render(<Broken />)).toThrow('no parcel')` |
| Error boundary | Render a child that throws, and check the fallback text. `onCaughtError: () => {}` as an option silences the log |
| Portal (dialog, tooltip) | `screen` finds it: it searches the whole `document.body` |

## What not to test

| Not this | But this |
|---|---|
| State variables, private functions | What the user sees after an action |
| CSS class names | Role, text, disabled or not |
| Which child components were rendered | Their visible output |
| Every row of a rule, through the UI | The rule as [a plain function](0005_async_code.md#extract-entry-point), plus one or two component tests |
| Layout, real styles, navigation | A real browser: [end-to-end tests](../../../software_testing/0010_end_to_end_tests.md) |

The row on rules is my view.

**Fake the child components?** Testing Library: in general, no. Exception: animations you do not want to wait for. Vitest's guide does it to test a parent alone. Start with the real children.

**jsdom or a real browser?** Vitest's docs recommend its **Browser Mode** for components. It runs them in a real browser, and finds problems with CSS, focus and browser APIs that jsdom misses. jsdom needs no browser. I did not run Browser Mode.

## Questions

> [!question]
> Which query do you try first, and why?

> [!answer]-
> `getByRole` with a `name`. It finds elements the way users and screen readers do.

> [!question]
> `getBy`, `queryBy`, `findBy`: when each?

> [!answer]-
> `getBy`: it must be there now. `queryBy`: to check it is absent. `findBy`: it will appear, so `await` it.

> [!question]
> A second test fails with "Found multiple elements". The component has one button. What is missing?

> [!answer]-
> `cleanup` after each test. It is automatic only when `afterEach` is global.

> [!question]
> No handler matches the request. Why can a "service down" test still pass?

> [!answer]-
> The unhandled request makes `fetch` reject, and the component shows the same error text.

## Sources

- React Testing Library: [API](https://testing-library.com/docs/react-testing-library/api/) (`cleanup`, `renderHook`, `rerender`, `container`), [setup](https://testing-library.com/docs/react-testing-library/setup/) (custom render), [FAQ](https://testing-library.com/docs/react-testing-library/faq/) (thrown errors, error boundaries, mocking components)
- Testing Library: [guiding principles](https://testing-library.com/docs/guiding-principles/), [queries and priority](https://testing-library.com/docs/queries/about/), [`ByRole`](https://testing-library.com/docs/queries/byrole/), [async methods](https://testing-library.com/docs/dom-testing-library/api-async/), [user-event](https://testing-library.com/docs/user-event/intro/)
- React: [`act`](https://react.dev/reference/react/act)
- Vitest: [component testing](https://vitest.dev/guide/browser/component-testing) (Browser Mode, avoid testing internals), [mocking requests](https://vitest.dev/guide/mocking/requests)
- Mock Service Worker: [migrating to 3.x](https://mswjs.io/docs/migrations/2.x-to-3.x), [avoid request assertions](https://mswjs.io/guides/best-practices/avoid-request-assertions)
- Results are real: React 19.3.1, @testing-library/react 16.3.3, user-event 14.6.15, jest-dom 8.0.0, MSW 3.0.13, Vitest 5.1.2, jsdom 29.1.1, Node 22.20, Linux x64.
