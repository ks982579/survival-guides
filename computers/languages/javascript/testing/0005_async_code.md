# Testing Async Code

How to wait for async code in a test, two ways to take the waiting out (Extract Entry Point, Extract Adapter), and how to fake `fetch`. "Book" means Osherove, *The Art of Unit Testing*.

Why rules and infrastructure belong apart is in [designing for testability](../../../software_testing/0008_designing_for_testability.md#separate-rules-from-infrastructure). This page shows how.

## Waiting for the act

The test must stay alive until the work is done.

| The code | The test |
|---|---|
| Returns a promise | `async` test, `await` the call |
| Must reject | `await expect(promise).rejects.toThrow('...')` |
| Takes a callback | Wrap it: `const value: string = await new Promise<string>((resolve) => load(resolve));` |
| Returns nothing to wait for | Change it to return its promise. If you cannot: `await vi.waitFor(() => { expect(...)... })` |

The book waits for callbacks with Jest's `done` argument. Vitest has none ([Jest differences](0000_vitest_basics.md#jest-differences)). Calling it gave `Error: done() callback is deprecated, use promise instead`.

In a wrapped callback, only `resolve` inside it. Assert after the `await`. An assertion that failed inside the callback gave a timeout and a separate "Uncaught Exception", not a clean failure.

A test that never finishes fails after 5 s by default:

```
TestTimeoutError: Test timed out in 5000ms.
```

A longer timeout is rarely the fix. Usually the promise never settles.

### Tests that do not wait

`load()` resolves to `'wrong'` after a delay. Every test below should fail:

| In the test | Result |
|---|---|
| `load().then((v) => { expect(v).toBe('right'); });` not returned | **Passes**, if the file ends first. Otherwise an "Unhandled Rejection", which can be reported beside another test |
| `expect(load()).toBeTruthy()` | **Passes**. A promise is an object |
| `try { await load(); } catch (e) { expect(e)... }`, expecting an error | **Passes**. Nothing was thrown, so nothing was checked |
| `expect(load()).resolves.toBe('right')` without `await` | Fails in Vitest 5: `was not awaited` |
| `expect(load()).toBe('right')` | Fails: it compares the promise |

- Use `rejects.toThrow`, not `try`/`catch`: see [errors](0000_vitest_basics.md#errors).
- `expect.hasAssertions()` at the start of a test makes it fail when no assertion ran.
- The lint rule `@typescript-eslint/no-floating-promises` finds a missing `await`.

The same trap in C#: [assertions that cannot fail](../../../software_testing/0011_good_tests_and_test_smells.md#assertions-that-cannot-fail).

## The code to test

```ts
interface Parcel { stopsLeft: number }

export async function parcelMessage(id: string): Promise<string> {
  try {
    const response: Response = await fetch(`https://parcels.example/api/parcels/${id}`);
    if (response.status === 404) return 'Unknown parcel';
    if (!response.ok) return 'Try again later';
    const parcel: Parcel = await response.json();
    return parcel.stopsLeft === 0 ? 'At your door' : `${parcel.stopsLeft} stops away`;
  } catch {
    return 'Try again later';
  }
}
```

Four rules, one network call. A test against the real service is slow and flaky, and cannot ask for a 500 or a parcel with 0 stops left. When it fails, the cause may be the network, the service or your code (Book p. 125).

Keep one or two such tests to prove the parts fit. Test the rules without the network.

## Extract Entry Point

Move the logic that runs **after** the wait into its own function. Tests call that function directly.

```ts
export function messageFor(status: number, parcel?: Parcel): string {
  if (status === 404) return 'Unknown parcel';
  if (parcel === undefined) return 'Try again later';
  return parcel.stopsLeft === 0 ? 'At your door' : `${parcel.stopsLeft} stops away`;
}

export async function parcelMessage(id: string): Promise<string> {
  try {
    const response: Response = await fetch(`https://parcels.example/api/parcels/${id}`);
    return messageFor(response.status, response.ok ? await response.json() : undefined);
  } catch {
    return 'Try again later';
  }
}
```

```ts
test.each([
  { status: 200, parcel: { stopsLeft: 3 }, expected: '3 stops away' },
  { status: 200, parcel: { stopsLeft: 0 }, expected: 'At your door' },
  { status: 404, parcel: undefined, expected: 'Unknown parcel' },
  { status: 500, parcel: undefined, expected: 'Try again later' },
])('status $status, $parcel: $expected', ({ status, parcel, expected }) => {
  expect(messageFor(status, parcel)).toBe(expected);
});
```

No `async`, no doubles. Return a value from the new function. The book prefers that to a callback, because the test is simpler (p. 145).

Not covered here: the URL, the `catch`, and the order of the steps. The book also moves the error handling into its own function and tests that (pp. 127–131).

## Extract Adapter

The other way round. Move the **async part** behind a small function of your own, and replace that in tests.

```ts
export type FindParcel = (id: string) => Promise<Parcel | null>; // null: no such parcel

export const findParcel: FindParcel = async (id) => {
  const response: Response = await fetch(`https://parcels.example/api/parcels/${id}`);
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`Parcel service answered ${response.status}`);
  return response.json();
};

export async function parcelMessage(id: string, find: FindParcel = findParcel): Promise<string> {
  try {
    const parcel: Parcel | null = await find(id);
    if (parcel === null) return 'Unknown parcel';
    return parcel.stopsLeft === 0 ? 'At your door' : `${parcel.stopsLeft} stops away`;
  } catch {
    return 'Try again later';
  }
}
```

```ts
test('counts the stops left', async () => {
  const find: FindParcel = async () => ({ stopsLeft: 3 });
  expect(await parcelMessage('42', find)).toBe('3 stops away');
});

test('service down: asks the user to try later', async () => {
  const find: FindParcel = async () => { throw new Error('timeout'); };
  expect(await parcelMessage('42', find)).toBe('Try again later');
});
```

- The adapter speaks your language: a parcel or `null`, not status codes. It has only what the caller needs (**interface segregation**, Book pp. 131–133).
- The test still needs `await`, because the function returns a promise. Nothing real is waited for.
- Only the adapter knows `fetch`. Why that helps: [do not mock what you do not own](../../../software_testing/0007_when_to_use_test_doubles.md#do-not-mock-what-you-do-not-own).

The book shows three ways to swap the adapter:

| Style | In the test | More |
|---|---|---|
| Module | `vi.mock(import('./parcelApi'))`, then `vi.mocked(findParcel).mockResolvedValue({ stopsLeft: 3 })` | [Faking modules](0004_faking_modules.md#replace-a-module-vimock) |
| Function parameter (above) | Pass a function | [Injecting a function](0002_injecting_dependencies.md#a-function) |
| Interface and constructor | `new ParcelTracker(stub)` | [Injecting an object](0002_injecting_dependencies.md#an-object-with-an-interface) |

The parameter needs the least set-up: no module to fake, nothing to reset.

### Which one?

| | Extract Entry Point | Extract Adapter |
|---|---|---|
| You extract | The logic | The waiting |
| Test calls | The new function | The original function |
| Doubles | None | One stub |
| Also covers error handling around the call | Only if you extract that too | Yes |
| Good for | Rules on data that has arrived | Several calls, retries, error handling |

They combine: an adapter for the network, a plain function for the rules.

## Faking `fetch`

The adapter needs a test too. Node 22 has `fetch` and `Response` built in. Replace `fetch`, and return a **real** `Response`, so status and JSON handling really run:

```ts
afterEach(() => { vi.unstubAllGlobals(); });

test('asks for the right parcel and reads the JSON', async () => {
  const fetchStub = vi.fn<typeof fetch>(async () => Response.json({ stopsLeft: 3 }));
  vi.stubGlobal('fetch', fetchStub);

  expect(await findParcel('42')).toEqual({ stopsLeft: 3 });
  expect(fetchStub).toHaveBeenCalledWith('https://parcels.example/api/parcels/42');
});
```

| To simulate | Stub |
|---|---|
| JSON answer | `async () => Response.json({ stopsLeft: 3 })` |
| 404 or 500 | `async () => new Response(null, { status: 500 })` |
| No network | `async () => { throw new TypeError('fetch failed'); }` |

- `fetch` does **not** reject on 404 or 500. It resolves with `ok: false`. Test that your code checks it.
- A body can be read once. `mockResolvedValue(Response.json(...))` gives every call the same object, and the second read failed: `TypeError: Body is unusable: Body has already been read`. Create the `Response` inside the function, as above.
- The body is still your guess at what the service sends.

Many endpoints, or a component that calls `fetch` somewhere below? Use [Mock Service Worker](0007_react_components.md#network-mock-service-worker).

## Questions

> [!question]
> `expect(load()).toBeTruthy()`, where `load` is async. What does it prove?

> [!answer]-
> Nothing. A promise is an object, so it is always truthy. `await` it and check the value.

> [!question]
> Extract Entry Point and Extract Adapter: what does each take out?

> [!answer]-
> Entry Point takes out the logic, and tests call it directly. Adapter takes out the async part, and tests replace it.

> [!question]
> All tests of `messageFor` pass. What can still be broken in `parcelMessage`?

> [!answer]-
> The URL, the `catch`, and the order of the steps. Keep one or two tests of the whole.

> [!question]
> Does `fetch` reject on a 500?

> [!answer]-
> No. It resolves with `ok: false`. The code must check it.

## Sources

- Osherove with Khorikov (2024), *The Art of Unit Testing*, 3rd ed., ch. 6: waiting and `done` pp. 121–125; problems of integration tests p. 125; Extract Entry Point pp. 125–131; Extract Adapter pp. 131–138; prefer return values p. 145. Faking `fetch` and "tests that do not wait" are not from the book.
- [Vitest: `test`](https://vitest.dev/api/test) (5 s timeout, `done`), [migrating from Jest](https://vitest.dev/guide/migration/jest) (done callback), [`vi`](https://vitest.dev/api/vi) (`waitFor`, `stubGlobal`), [mocking requests](https://vitest.dev/guide/mocking/requests)
- [MDN: using fetch](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch), [typescript-eslint: no-floating-promises](https://typescript-eslint.io/rules/no-floating-promises/)
- Results are real: Vitest 5.1.2, TypeScript 7.1.2, Node 22.20, Linux x64. The lint rule was not run.
