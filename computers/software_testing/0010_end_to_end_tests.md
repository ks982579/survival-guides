# End-to-End Tests

Which user journeys deserve a browser test, what the test must prove, page objects, test data and waiting. Examples are TypeScript with `@playwright/test`. For .NET, and for the list of locators, see [Playwright setup](../languages/c_sharp/tooling/0016_playwright_setup.md) and [locators and assertions](../languages/c_sharp/tooling/0017_playwright_locators_and_assertions.md).

An **end-to-end test** drives the real frontend, backend and database the way a user does. It is the most realistic test, and the slowest and most fragile.

## Choosing journeys

A **user journey** is a whole interaction that reaches a goal: "hire a tool and see it in My hires". Not "click the button".

Fowler: a system usually has only a few journey tests, often one per use case, on the main success path. Other test types handle the variations.

Rule of thumb. Write one when most answers are yes:

| Question | Yes means |
|---|---|
| Does failure cost money, data, safety or trust? | Worth a slow test |
| Do many users do this, or do they do it often? | A break hurts at once |
| Does it cross frontend, API and database? | Only this level sees the joins |
| Would all lower tests still pass if the parts did not fit? | It adds something new |

| Candidate | Test end to end? |
|---|---|
| Hire a tool, see it listed | Yes: core goal, crosses every layer |
| Sign in | Yes, once. Other tests skip the login screen |
| Days must be 1 to 30 | No: unit tests for the boundaries, one API test for the error |
| Every filter combination in a list | No: query tests |
| About page | No: low cost of failure |

## A journey test

```ts
import { test, expect } from './fixtures';

test('customer hires a tool and finds it in My hires', async ({ page, customer, tool, toolPage }) => {
  await toolPage.goto(tool.id);
  await toolPage.hireFor(3);
  await expect(toolPage.status).toHaveText('Hire confirmed');

  await page.goto('/hires');
  await expect(page.getByRole('listitem')).toHaveText([`${tool.name}, 3 days, €36`]);
});
```

```
npx playwright test journey --repeat-each=5
  5 passed (1.5s)
```

With an array, `toHaveText` checks the text of every match and the number of matches.

### Assert the outcome, not the toast

Same app with a bug: the API answers `201` but stores nothing.

| Test | Result against the bug |
|---|---|
| Stops at "Hire confirmed" | Passes |
| Mocks `/api/hires` with `page.route`, stops at "Hire confirmed" | Passes |
| Opens My hires and checks the tool, days and price | **Fails**: `Received: Array []` |

- Finish the journey: load the page where the result must appear.
- Mock only what you do not control, such as a payment provider. If your own API is mocked, it is a frontend test. That can be useful, but do not count it as end to end.

## Page objects

A **page object** is a class that knows how to use one page. Tests say what the user does. The page object knows the markup.

```ts
export class ToolPage {
  readonly status: Locator;

  constructor(private readonly page: Page) {
    this.status = page.getByRole('status');
  }

  async goto(toolId: number): Promise<void> {
    await this.page.goto(`/tools/${toolId}`);
  }

  async hireFor(days: number): Promise<void> {
    await this.page.getByLabel('Days').fill(String(days));
    await this.page.getByRole('button', { name: 'Confirm hire' }).click();
  }
}
```

| Rule | Why |
|---|---|
| Methods are user actions: `hireFor(3)`, not `clickButton()` | A markup change touches one class |
| No locators in the test for that page | Same reason. A one-off locator is fine |
| Expose locators or values for the test to assert on | The test shows what it proves |

**Assertions inside?** The book and Fowler keep them in the test. Playwright's own example has one inside, to check that navigation finished. Keep the checks that are the point of the test in the test.

The book gives each page object an `isReady()` wait. With Playwright, actions and `expect` already wait.

## Test data

| Strategy | Verdict |
|---|---|
| Click through the UI to create data | Slow. Only for steps the journey is about |
| Create it through the API first | Default |
| Rely on data already in the environment | Breaks when somebody changes it |
| Test-only reset or seed endpoint | Works. Book's warning: it must never reach production |

Give each test its own data. Playwright **fixtures** run the setup for the tests that ask for it:

```ts
export const test = base.extend<{ customer: string; tool: Tool; toolPage: ToolPage }>({
  customer: async ({ context, baseURL }, use) => {
    const customer = `customer-${randomUUID()}`;
    await context.addCookies([{ name: 'customer', value: customer, url: baseURL! }]);
    await use(customer);
  },
  tool: async ({ request }, use) => {
    const response = await request.post('/api/tools', { data: { name: `Drill ${randomUUID()}`, dailyRate: 12 } });
    await use(await response.json());
  },
  toolPage: async ({ page }, use) => use(new ToolPage(page)),
});
```

(The sample app signs in with a plain cookie. For a real login, save the session once with `storageState`.)

The same test, run twice against one server:

| Tool name | Run 1 | Run 2 |
|---|---|---|
| Fixed: `Test drill` | Passes | **Fails**: `Expected: 1`, `Received: 2` |
| Unique: `Drill <uuid>` | Passes | Passes |

Each Playwright test gets a new **browser context**: own cookies and storage. The **server's** data is still shared. If tests change data tied to an account, Playwright recommends one account per parallel worker.

## Waiting

The app answers after 900 ms here.

```ts
// Fails: Expected "Hire confirmed", Received "Not hired yet"
await page.waitForTimeout(500);
expect(await toolPage.status.textContent()).toBe('Hire confirmed');

// Passes: retries until true, up to 5 s by default
await expect(toolPage.status).toHaveText('Hire confirmed');
```

A fixed wait is too short on a slow day and wasted time on a fast one.

| In the test | Problem | Use |
|---|---|---|
| `page.waitForTimeout(...)` | Docs: "Never wait for timeout in production" | `await expect(locator)...` |
| `waitUntil: 'networkidle'` | Docs: "DISCOURAGED" | Assert on what the user sees |
| `expect(await x.textContent()).toBe(...)` | Reads once, no retry | `await expect(x).toHaveText(...)` |
| `expect(await x.isVisible()).toBe(true)` | Reads once, no retry | `await expect(x).toBeVisible()` |
| `expect(x).toHaveText(...)` without `await` | The test does not wait for it | Add `await` |
| `expect(locator).toBeTruthy()` | **Always passes**: a locator is an object, even if nothing matches | `await expect(locator).toBeVisible()` |

In 1.66.1 the missing `await` failed the test with `Test ended.`, even when the text was right. Do not rely on that. Turn on the lint rule `@typescript-eslint/no-floating-promises`.

## Where it runs

- Do not write the base URL in tests. Set `use.baseURL` from an environment variable. The same tests then run locally and in CI.
- Run one browser locally and all supported browsers in CI. List them under `projects` in `playwright.config.ts`. Pick one with `--project=firefox`.

Book p. 254 gives the same advice for Selenium.

## Retries hide flakiness

By default, failing tests are not retried. With retries, a test that fails and then passes is reported as **flaky**, and the run still succeeds. The `waitForTimeout` test above, against a server that is slow only once:

```
npx playwright test waiting -g fixed --retries=1
  1 flaky        # exit code 0
npx playwright test waiting -g fixed --retries=1 --fail-on-flaky-tests
  1 flaky        # exit code 1
```

Use `failOnFlakyTests` (1.52+) in CI, or at least read the flaky count. General causes of flaky tests: [good tests and test smells](0011_good_tests_and_test_smells.md#flaky). What to do with one: [handling a flaky test](0016_maintaining_tests.md#handling-a-flaky-test).

## Locators

Book: give elements stable IDs or a `data-*` attribute. Playwright: prefer what the user sees (role, label, text), then a test ID. User-facing locators also fail when a label or role is lost. IDs do not. Avoid CSS and XPath tied to layout.

## How to recognise a weak one

- The last assertion is a URL, a heading or a toast. Nothing checks the stored result.
- `waitForTimeout`, `networkidle`, or `expect(await ...)` in the code.
- Locators like `div > div:nth-child(3)`.
- Tests must run in order (`mode: 'serial'`), or fail on the second run.
- The API under test is mocked.
- Validation rules are tested one by one in the browser.
- CI shows a steady number of flaky tests.

## Questions

> [!question]
> "Days must be 1 to 30." Should each boundary have an end-to-end test?

> [!answer]-
> No. Use unit tests for the boundaries and one API test for the error. End-to-end tests are for a few core journeys on the main success path.

> [!question]
> A test checks that "Hire confirmed" appears. Which bug does it miss, and how do you fix it?

> [!answer]-
> The API said yes but stored nothing. Go on to the page that lists hires, and assert on the tool, days and price.

> [!question]
> Why does `expect(page.getByText('Saved')).toBeTruthy()` prove nothing?

> [!answer]-
> A locator is an object even when nothing matches, so it is always truthy. Use `await expect(...).toBeVisible()`.

> [!question]
> Playwright gives each test a new browser context. Why can tests still disturb each other?

> [!answer]-
> The context isolates cookies and storage, not the server's data. Give each test its own unique data.

> [!question]
> With retries on, a test fails and then passes. What does Playwright report, and does the run fail?

> [!answer]-
> "Flaky". The run succeeds unless `--fail-on-flaky-tests` or `failOnFlakyTests` is set.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 9: user journeys and page objects pp. 242–251; setting state, clean environment, element names pp. 251–253; visit only the steps under test pp. 253–254; assertions stay in the test p. 254. The book uses Selenium and Java.
- [Playwright: best practices](https://playwright.dev/docs/best-practices) (user-visible behaviour, isolation, third parties, locators, web-first assertions, lint rule)
- [Playwright: assertions](https://playwright.dev/docs/test-assertions), [page object models](https://playwright.dev/docs/pom), [isolation](https://playwright.dev/docs/browser-contexts), [authentication](https://playwright.dev/docs/auth), [API testing](https://playwright.dev/docs/api-testing)
- [Playwright: retries](https://playwright.dev/docs/test-retries), [`failOnFlakyTests`](https://playwright.dev/docs/api/class-testconfig#test-config-fail-on-flaky-tests), [`networkidle`](https://playwright.dev/docs/api/class-page#page-goto). The `waitForTimeout` note is in the doc comments of the package's `types.d.ts`.
- [Fowler: UserJourneyTest](https://martinfowler.com/bliki/UserJourneyTest.html) and [PageObject](https://martinfowler.com/bliki/PageObject.html)
- The journey table and its worked rows are my rule of thumb, built on the two sources above.
- Outputs are real: `@playwright/test` 1.66.1, Chromium, Node.js 22.20, Linux x64, against a small local Node server with an in-memory store.
