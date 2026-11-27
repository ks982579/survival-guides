# Playwright for .NET: Setup and First Test

Functional vs end-to-end testing, installing Playwright and its browsers on Linux without PowerShell, a first UI test, and code generation. Locators and assertions are in [Playwright locators and assertions](0017_playwright_locators_and_assertions.md). xUnit basics are in [unit testing with xUnit](0008_unit_testing_xunit.md).

## Functional vs end-to-end (E2E) testing

| | Functional test | End-to-end test |
|---|---|---|
| Checks | One feature against its requirement | A whole user journey across components |
| Scope | Inputs and outputs, no internals | UI, services, database together |
| Website example | Adding a product updates the cart count and total | Browse, add to cart, check out, see the confirmation page |
| Typical tools | xUnit + `HttpClient`, mocks for other systems | Playwright driving a real browser |

Web API examples of both: [testing a running web service](0015_testing_a_running_web_service.md#an-end-to-end-flow).

## What Playwright is

Microsoft's open-source browser automation library. It drives Chromium, Firefox and WebKit through one API.

| Browser | What Playwright uses |
|---|---|
| `chromium` | Playwright's own build. In 1.65 its `browsers.json` names it "Chrome for Testing" 159 |
| `firefox`, `webkit` | Patched builds. Branded Firefox and Safari do not work |
| Branded Chrome or Edge | Set `Channel = "chrome"` or `"msedge"`. Uses the browser installed on the machine |

vs alternatives: Selenium (oldest, biggest ecosystem, WebDriver per browser, explicit waits common) and Puppeteer (Chromium-focused, no Firefox or Safari). Playwright **auto-waits** for elements before acting.

## Packages

| Package | Use |
|---|---|
| `Microsoft.Playwright` | Core library. Any test framework or a console app. You create the browser yourself |
| `Microsoft.Playwright.Xunit`, `.Xunit.v3`, `.NUnit`, `.MSTest` | Adds a `PageTest` base class with a ready `Page`, `Browser` and `Expect`, and reads `.runsettings` |

The book (p. 529) says the integration packages exist only for NUnit and MSTest. `Microsoft.Playwright.Xunit` (1.50+) and `Microsoft.Playwright.Xunit.v3` (1.55+) now exist too.

```bash
dotnet new xunit -o WebUITests
cd WebUITests
dotnet add package Microsoft.Playwright --version 1.65.1
dotnet build
```

## Installing browsers

The docs say: `pwsh bin/Debug/net10.0/playwright.ps1 install`. Without PowerShell:

```
/bin/bash: line 1: pwsh: command not found
```

`playwright.ps1` only calls `Microsoft.Playwright.Program.Main($args)`. Other ways to run the same command:

| Way | Command | Tested |
|---|---|---|
| C#, e.g. a file-based app | `Microsoft.Playwright.Program.Main(["install", "chromium"])`; returns an exit code | Yes |
| Node driver bundled in the build output | `bin/Debug/net10.0/.playwright/node/linux-x64/node bin/Debug/net10.0/.playwright/package/cli.js install chromium` | Yes (`--dry-run`) |
| Node's `npx`, same version as the NuGet package | `npx playwright@1.65.1 install chromium` | Yes (`--dry-run`; prints a warning box about missing `package.json`, then the same targets) |
| Install PowerShell as a .NET tool (book's tip) | `dotnet tool update --global PowerShell` | No |
| Use a browser already installed | `Channel = "chrome"` at launch. No download | Yes |

```csharp
#:package Microsoft.Playwright@1.65.1
int exitCode = Microsoft.Playwright.Program.Main(["install", "--only-shell", "chromium"]);
Console.WriteLine($"exit code {exitCode}"); // exit code 0
```

| Option | Does |
|---|---|
| `install` | Default browsers: chromium, its headless shell, firefox, webkit, ffmpeg |
| `install chromium` | One browser |
| `--only-shell` / `--no-shell` | Chromium: only the headless shell / skip it |
| `--with-deps` | Also installs OS packages the browsers need (`install-deps` does only that) |
| `--dry-run` | Prints versions, install locations and download URLs only |
| `--no-remove` | Keep old browser versions. By default Playwright deletes browsers no installed Playwright version uses |
| `uninstall` / `uninstall --all` | Remove this version's browsers / every version's |
| `PLAYWRIGHT_BROWSERS_PATH` env var | Custom location for both `install` and tests. Default on Linux: `~/.cache/ms-playwright` |

Playwright 1.65.1 on Linux x64, sizes measured:

| Download | Zip | On disk |
|---|---|---|
| `chromium_headless_shell-1255` (used for headless runs) | 126 MiB | 282 MB |
| `chromium-1255` (full browser, for headed runs and codegen) | 199 MiB | not downloaded |
| `ffmpeg-1013` | 2.2 MiB | 5.1 MB |

The build output also carries the Node driver: `bin/Debug/net10.0/.playwright` is 158 MB.

Missing browsers fail every test with:

```
Microsoft.Playwright.PlaywrightException : Executable doesn't exist at ~/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell
║ Looks like Playwright was just installed or updated.       ║
║ Please run the following command to download new browsers: ║
║     pwsh bin/Debug/netX/playwright.ps1 install             ║
```

Each Playwright version pins its own browser revisions. Upgrading the package means a new download.

## A first test (core package)

The site under test is a small local page on port 5810.

```csharp
using Microsoft.Playwright;
using static Microsoft.Playwright.Assertions; // Expect

namespace WebUITests;

public class ShopUITests : IAsyncLifetime
{
    private IPlaywright _playwright = null!;
    private IBrowser _browser = null!;
    private IPage _page = null!;

    public async Task InitializeAsync()
    {
        _playwright = await Playwright.CreateAsync();
        _browser = await _playwright.Chromium.LaunchAsync(new() { Channel = "chrome" });
        IBrowserContext context = await _browser.NewContextAsync();
        _page = await context.NewPageAsync();
    }

    public async Task DisposeAsync()
    {
        await _browser.DisposeAsync();
        _playwright.Dispose();
    }

    [Fact]
    public async Task HomePage_HasTitle()
    {
        IResponse? response = await _page.GotoAsync("http://localhost:5810/");

        Assert.True(response?.Ok);
        await Expect(_page).ToHaveTitleAsync("Catalog - Shop");
    }
}
```

| Type | Is |
|---|---|
| `IPlaywright` | Entry point. `Chromium`, `Firefox`, `Webkit`, `Devices`, `Selectors` |
| `IBrowser` | A launched browser |
| `IBrowserContext` | An isolated session: own cookies and cache. One per test |
| `IPage` | A tab in a context |
| `IResponse` | HTTP response of a navigation: `Ok`, `Status`, `Headers`, `TextAsync()` |
| `ILocator` | A way to find elements on a page. See [locators](0017_playwright_locators_and_assertions.md) |

- `LaunchAsync()` is headless by default. `new() { Headless = false }` shows the window. These tests ran on a machine with no display.
- `IAsyncLifetime` gives xUnit an async setup and teardown per test ([xUnit fixtures](0009_xunit_fixtures_and_parallelism.md)).
- `IPage` navigation: `GotoAsync`, `GoBackAsync`, `GoForwardAsync` (the book's table, p. 531, has `GotForwardAsync`), `TitleAsync`, `ContentAsync`.

## The same test with `PageTest`

```csharp
using Microsoft.Playwright.Xunit; // package Microsoft.Playwright.Xunit

public class HomeTests : PageTest
{
    [Fact]
    public async Task HomePage_HasTitle()
    {
        await Page.GotoAsync("http://localhost:5810/");
        await Expect(Page).ToHaveTitleAsync("Catalog - Shop");
    }
}
```

`PageTest` reads settings from the command line or a `.runsettings` file:

```bash
dotnet test -- Playwright.LaunchOptions.Channel=chrome   # Passed, uses installed Chrome
```

With only the core package, these settings are ignored: the same command still looked for the bundled headless shell and failed.

## Code generation: Playwright Inspector

`codegen` opens a browser and the Inspector. It records clicks and typing as code, with locators already chosen.

```bash
pwsh bin/Debug/net10.0/playwright.ps1 codegen --target csharp-xunit http://localhost:5810/
```

(Without `pwsh`: same arguments via `Program.Main` or the bundled Node driver.)

| Option | Does |
|---|---|
| `--target` | `csharp`, `csharp-xunit`, `csharp-nunit`, `csharp-mstest`, or other languages |
| `-o file` | Save the script |
| `--viewport-size "800, 600"`, `--device "iPhone 13"` | Emulation while recording |
| `--channel chrome` | Record in the installed Chrome |
| `--test-id-attribute` | Attribute used for `GetByTestId` locators |

The Inspector toolbar has Record, Pick locator, and Assert visibility / text / value / snapshot. Recording starts on launch. Clean up the output: drop extra `ClickAsync` on text boxes and `PressAsync("Tab")`.

Not run here: codegen needs a display and the full Chromium download.

## Questions

> [!question]
> Functional test vs end-to-end test?

> [!answer]-
> A functional test checks one feature against its requirement through inputs and outputs. An E2E test runs a whole user journey across UI, services and data.

> [!question]
> `pwsh` is not installed. How else can you install Playwright's browsers?

> [!answer]-
> Call `Microsoft.Playwright.Program.Main(["install"])` from C#, run the bundled Node driver's `cli.js install`, run `npx playwright@<same version> install`, or skip the download and launch the installed Chrome with `Channel = "chrome"`.

> [!question]
> What can `playwright install` delete without asking?

> [!answer]-
> Browser versions that no installed Playwright version uses. Pass `--no-remove` to keep them.

> [!question]
> Why create a new `IBrowserContext` per test?

> [!answer]-
> A context is an isolated session with its own cookies and cache, so tests do not affect each other.

> [!question]
> `dotnet test -- Playwright.LaunchOptions.Channel=chrome` has no effect. Why?

> [!answer]-
> Only the `PageTest` packages (`Microsoft.Playwright.Xunit`, `.NUnit`, `.MSTest`) read these settings. With the core package you set `Channel` in `LaunchAsync`.

## Sources

- [Playwright .NET: Installation](https://playwright.dev/dotnet/docs/intro) (packages for NUnit, MSTest, xUnit, xUnit v3; `PageTest`; `pwsh` install step)
- [Playwright .NET: Browsers](https://playwright.dev/dotnet/docs/browsers) (`Program.Main(new[] {"install"})`, channels, headless shell, `--only-shell`/`--no-shell`, `--with-deps`, cache locations, stale browser removal, `PLAYWRIGHT_BROWSERS_PATH`, `uninstall`)
- [Playwright .NET: Test generator](https://playwright.dev/dotnet/docs/codegen)
- Price (2025), *Tools and Skills for .NET 10*, ch. 14: functional vs E2E pp. 525–527; Playwright, browsers, channels pp. 527–529; alternatives pp. 529–530; types and page methods pp. 530–531; install and first test pp. 537–540; codegen pp. 545–549; uninstall p. 553.
- All commands and outputs real: Microsoft.Playwright 1.65.1, Microsoft.Playwright.Xunit 1.65.1, xunit 2.9.3 (SDK 10.0.115 `xunit` template), .NET 10.0.15, Linux x64. Options from `cli.js install --help` and `codegen --help`. Download sizes from the CDN `Content-Length`; disk sizes from `du`.
