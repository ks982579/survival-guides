# Playwright: Locators, Actions, Assertions, Emulation

Finding elements, acting on them, asserting with auto-retry, and emulating devices. Install and the test class setup are in [Playwright setup](0016_playwright_setup.md).

The tests below ran against a small local page: a title `Catalog - Shop`, `Brand` and `Type` dropdowns inside `<label>`s, an `Apply` button that filters a product list after a 500 ms delay (like a slow API call), two `<p class="pager">` elements, a cart badge `<span title="Items in cart" data-testid="cart-count">`, and a login form.

## Locators

A **locator** (`ILocator`) describes how to find elements. It does not search until you act or assert, and it searches again on every use.

| Method | Finds | Example |
|---|---|---|
| `GetByRole` | Accessibility role and accessible name | `GetByRole(AriaRole.Button, new() { Name = "Apply" })` |
| `GetByLabel` | Form control by its label text | `GetByLabel("Brand")` finds `<label>Brand <select>` |
| `GetByPlaceholder` | Input by placeholder | `GetByPlaceholder("name@example.com")` |
| `GetByText` | Element by text content | `GetByText("Showing 4 of 4 products")` |
| `GetByAltText` | Image by `alt` | `GetByAltText("playwright logo")` |
| `GetByTitle` | Element by `title` attribute | `GetByTitle("Items in cart")` |
| `GetByTestId` | Element by `data-testid` | `GetByTestId("cart-count")` |
| `Locator` | CSS or XPath (`css=`/`xpath=` prefixes optional) | `Locator(".pager")` |

Playwright's priority: user-facing first (role, text, label, placeholder, alt, title), then test ID. CSS and XPath last: they break when markup changes.

`GetByTestId` uses `data-testid` by default. To use another attribute: `playwright.Selectors.SetTestIdAttribute("id")` (the book does this because its sample site has no `data-testid`).

Narrowing:

| Method | Does |
|---|---|
| `.Filter(new() { HasText = "Azure Mug" })` | Keep matches that contain the text (case-insensitive, descendants included) |
| `parent.GetByRole(...)` | Search inside another locator |
| `.And(other)`, `.Or(other)` | Both match / either matches |
| `.First`, `.Last`, `.Nth(i)` | Pick by position. Playwright advises against: when the page changes you may hit the wrong element |

```csharp
await _page.GetByRole(AriaRole.Listitem).Filter(new() { HasText = "Azure Mug" })
    .GetByRole(AriaRole.Button, new() { Name = "Add to basket" }).ClickAsync();
```

## Strict mode

An action that targets one element throws if the locator matches more than one:

```csharp
await _page.Locator(".pager").TextContentAsync(); // the page has two pagers
```

```
Microsoft.Playwright.PlaywrightException : Error: strict mode violation: Locator(".pager") resolved to 2 elements:
    1) <p class="pager">Showing 4 of 4 products</p> aka GetByText("Showing 4 of 4 products").First
    2) <p class="pager">Showing 4 of 4 products</p> aka GetByText("Showing 4 of 4 products").Nth(1)
```

Fix: a more specific locator, or `.First` if the elements are really equivalent. Operations on many elements (`CountAsync`, `ToHaveCountAsync`) are fine.

## Actions

| `ILocator` method | Does |
|---|---|
| `ClickAsync`, `DblClickAsync`, `TapAsync`, `HoverAsync` | Mouse/touch |
| `FillAsync("text")` | Replace an input's value |
| `PressAsync("Enter")`, `PressSequentiallyAsync("abc")` | Keys |
| `CheckAsync`, `UncheckAsync` | Checkbox or radio |
| `SelectOptionAsync(".NET")` | `<select>` option by value or label |
| `FocusAsync`, `ScrollIntoViewIfNeededAsync`, `SelectTextAsync` | Focus, scroll, select text |
| `ScreenshotAsync(new() { Path = "x.png" })` | Screenshot of the element. `IPage.ScreenshotAsync` for the page |

Actions **auto-wait** for **actionability checks**. `ClickAsync`: visible, stable, receives events, enabled, not inert. `FillAsync`: visible, enabled, editable, not inert.

Older `IPage` methods that take a selector string (`page.FillAsync("input#username", ...)`, `page.ClickAsync(...)`, `IsVisibleAsync`, `InnerTextAsync`, `TextContentAsync`, `WaitForSelectorAsync`) are marked **Discouraged** in the API docs. The book's login and SPA examples (pp. 542–545) use them. Use locators and assertions instead.

## Assertions: `Expect`

`using static Microsoft.Playwright.Assertions;` then `await Expect(locator).ToXxxAsync(...)`. These are **web-first assertions**: they retry until true or until the timeout (default 5 s).

```csharp
await _page.GetByLabel("Brand").SelectOptionAsync(".NET");
await _page.GetByLabel("Type").SelectOptionAsync("Mug");
await _page.GetByRole(AriaRole.Button, new() { Name = "Apply" }).ClickAsync();

await Expect(_page.Locator(".pager").First).ToHaveTextAsync("Showing 1 of 4 products");     // passes
await Expect(_page.GetByRole(AriaRole.Listitem)).ToHaveCountAsync(1);                       // passes: GetByRole skips the hidden <li>s
```

The book's style reads the text once and uses a plain `Assert.Equal`. Same page, same clicks:

```csharp
string? pager = await _page.Locator(".pager").First.TextContentAsync();
Assert.Equal("Showing 1 of 4 products", pager);
```

```
Assert.Equal() Failure: Strings differ
Expected: "Showing 1 of 4 products"
Actual:   "Showing 4 of 4 products"
```

The filter had not run yet. `TextContentAsync` waits for the element, not for the text. Use `Expect` for anything that changes after an action.

| Assertion | On |
|---|---|
| `ToBeVisibleAsync`, `ToBeHiddenAsync`, `ToBeEnabledAsync`, `ToBeCheckedAsync`, `ToBeFocusedAsync` | Locator state |
| `ToHaveTextAsync`, `ToContainTextAsync`, `ToHaveValueAsync` | Locator text and input value |
| `ToHaveCountAsync`, `ToHaveAttributeAsync`, `ToHaveClassAsync` | Locator structure |
| `ToHaveTitleAsync`, `ToHaveURLAsync` | Page |

Timeout: `ToBeVisibleAsync(new() { Timeout = 10_000 })`, or `SetDefaultExpectTimeout(10_000)` (in the constructor for xUnit).

More passing tests from the same run:

```csharp
await Expect(_page.GetByTestId("cart-count")).ToHaveTextAsync("1");   // after Add to basket
await Expect(_page.GetByTitle("Items in cart")).ToBeVisibleAsync();

await _page.GetByPlaceholder("name@example.com").FillAsync("admin@example.com");
await _page.GetByLabel("Password").FillAsync("Pass@word1");
await _page.GetByRole(AriaRole.Button, new() { Name = "Log in" }).ClickAsync();
await Expect(_page).ToHaveTitleAsync("Welcome");
await Expect(_page.Locator("#welcome")).ToContainTextAsync("admin@example.com");
```

## Emulation

Set on the browser context:

```csharp
#:package Microsoft.Playwright@1.65.1
#:property PublishAot=false
using Microsoft.Playwright;

using IPlaywright playwright = await Playwright.CreateAsync();
await using IBrowser browser = await playwright.Chromium.LaunchAsync(new() { Channel = "chrome" });

IBrowserContext context = await browser.NewContextAsync(new()
{
    Permissions = ["geolocation"],
    Geolocation = new() { Latitude = 41.890221F, Longitude = 12.492348F }, // Colosseum, Rome
    Locale = "de-DE",                // navigator.language and Accept-Language
    TimezoneId = "Europe/Berlin",
    ColorScheme = ColorScheme.Dark,  // prefers-color-scheme
});
IPage page = await context.NewPageAsync();
await page.GotoAsync("http://localhost:5810/");

Console.WriteLine(await page.EvaluateAsync<string>("""
    new Promise(ok => navigator.geolocation.getCurrentPosition(p =>
        ok(`lat ${p.coords.latitude.toFixed(2)}, long ${p.coords.longitude.toFixed(2)}`)))
    """));                                                                                  // lat 41.89, long 12.49
Console.WriteLine(await page.EvaluateAsync<string>("navigator.language"));                  // de-DE
Console.WriteLine(await page.EvaluateAsync<string>("Intl.DateTimeFormat().resolvedOptions().timeZone")); // Europe/Berlin
Console.WriteLine(await page.EvaluateAsync<bool>("matchMedia('(prefers-color-scheme: dark)').matches")); // True

BrowserNewContextOptions iphone = playwright.Devices["iPhone 13"];
Console.WriteLine($"{iphone.ViewportSize?.Width}x{iphone.ViewportSize?.Height} mobile={iphone.IsMobile}"); // 390x664 mobile=True
```

The JavaScript calls read the emulated values back from inside the page.

| Also | How |
|---|---|
| Device | `browser.NewContextAsync(playwright.Devices["iPhone 13"])` |
| Viewport | `page.SetViewportSizeAsync(640, 480)` |
| Change later | `context.SetGeolocationAsync(...)`, `page.EmulateMediaAsync(new() { ColorScheme = ColorScheme.Dark })` |
| Other options | `UserAgent`, `JavaScriptEnabled = false`, `Offline = true` |

The book (p. 544) swaps latitude and longitude: `Longitude = 41.890221F, Latitude = 12.492348F`. Run with the book's values, the page reported `lat 12.49, long 41.89`: not Rome. Its Eiffel Tower example has the same swap. So does Playwright's own emulation page (`Longitude = 41.890221, Latitude = 12.492348`).

File-based app: without `#:property PublishAot=false`, `Playwright.CreateAsync()` throws `InvalidOperationException: Reflection-based serialization has been disabled`.

## Questions

> [!question]
> Which locators should you prefer, and which should you avoid?

> [!answer]-
> Prefer user-facing ones: `GetByRole` first, then text, label, placeholder, alt text, title, then `GetByTestId`. Avoid CSS/XPath and `First`/`Last`/`Nth`: they break or hit the wrong element when the page changes.

> [!question]
> A locator matches two elements and you call `TextContentAsync` or `ClickAsync`. What happens?

> [!answer]-
> It throws a `PlaywrightException`: strict mode violation, listing the matched elements.

> [!question]
> Why did `Assert.Equal(expected, await locator.TextContentAsync())` fail after clicking Apply, while `Expect(locator).ToHaveTextAsync(expected)` passed?

> [!answer]-
> The page updated the text 500 ms after the click. `TextContentAsync` read it once, immediately. `Expect` retries until the text matches or 5 s pass.

> [!question]
> What does `GetByTestId` match by default, and how do you change it?

> [!answer]-
> The `data-testid` attribute. Change it with `playwright.Selectors.SetTestIdAttribute("id")`.

> [!question]
> What is wrong with `Geolocation = new() { Longitude = 41.890221F, Latitude = 12.492348F }` for the Colosseum?

> [!answer]-
> Latitude and longitude are swapped. Rome is latitude 41.89, longitude 12.49.

## Sources

- [Playwright .NET: Locators](https://playwright.dev/dotnet/docs/locators) (priority, strict mode, auto-waiting, `SetTestIdAttribute`, `Filter`/`HasText`, advice against `First`/`Last`/`Nth`)
- [Playwright .NET: Assertions](https://playwright.dev/dotnet/docs/test-assertions) (auto-retry, 5 s default, `SetDefaultExpectTimeout`, assertion list)
- [Playwright .NET: Actionability](https://playwright.dev/dotnet/docs/actionability) (checks before actions)
- [Playwright .NET: Emulation](https://playwright.dev/dotnet/docs/emulation) (devices, viewport, locale, time zone, permissions, geolocation, color scheme, user agent, JavaScript, offline; its geolocation example swaps latitude and longitude)
- [Playwright .NET: Page class](https://playwright.dev/dotnet/docs/api/class-page) (`FillAsync`, `ClickAsync`, `IsVisibleAsync`, `InnerTextAsync`, `TextContentAsync`, `WaitForSelectorAsync` marked Discouraged)
- Price (2025), *Tools and Skills for .NET 10*, ch. 14: locator methods pp. 531–532; locator actions and strict mode p. 532; eShopOnWeb markup pp. 535–536; interacting pp. 540–542; login p. 542–543; emulation pp. 543–545; SPA waits p. 545.
- Test outputs and error messages real: Microsoft.Playwright 1.65.1 with the installed Google Chrome (`Channel = "chrome"`), xunit 2.9.3, .NET 10.0.15, Linux x64.
