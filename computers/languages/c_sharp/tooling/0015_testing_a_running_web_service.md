# Testing a Running Web Service with xUnit and HttpClient

Functional and end-to-end tests that call a web service over real HTTP, from an xUnit project. Hosting the service inside the test process with `WebApplicationFactory` is in [integration testing](0012_integration_testing_aspnet_core.md). xUnit basics: [unit testing with xUnit](0008_unit_testing_xunit.md).

## Ways to test a web service

| Way | Automated | Notes |
|---|---|---|
| xUnit/NUnit/MSTest + `HttpClient` | Yes | This page, and [integration testing](0012_integration_testing_aspnet_core.md) |
| `.http` files (VS Code REST Client, Visual Studio HTTP editor) | No | Manual. See [HTTP files](../asp_net_core/0005_openapi_scalar_and_http_files.md) |
| Postman, Swagger UI, Scalar | Partly | GUI tools |

## In-process vs running service

| | In-process (`WebApplicationFactory<Program>`) | Running service (this page) |
|---|---|---|
| Where the service runs | Inside the test process, on `TestServer`. No port | Its own process: `dotnet run`, a container, staging |
| Network | None; in-memory | Real TCP: Kestrel, proxies, TLS, config of the deployed host |
| Project reference to the service | Needed | Not needed |
| Swap services (fake DB, auth) | Yes, in the factory | No |
| Start-up | Automatic per test class | You start it first, or CI deploys it |
| Use for | Fast tests of your app code | Smoke and E2E tests of what is deployed |

The book's chapter 14 example (pp. 549–552) is the in-process kind. Its two build errors on .NET 10 are in [integration testing](0012_integration_testing_aspnet_core.md#two-build-errors-from-the-webapi-template).

## Tests against a running service

The service is the `webapi` template, started with `dotnet run --no-launch-profile --urls http://localhost:5820`.

```csharp
using System.Net;
using System.Net.Http.Json;

namespace WebServiceTests;

public class RunningServiceTests
{
    // The service must already be running; CI sets SERVICE_URL to the deployed address.
    private static readonly Uri BaseAddress =
        new(Environment.GetEnvironmentVariable("SERVICE_URL") ?? "http://localhost:5820/");

    private static readonly HttpClient Client = new() { BaseAddress = BaseAddress };

    [Fact]
    public async Task Get_WeatherForecasts_ReturnsFiveAsJson()
    {
        HttpResponseMessage response = await Client.GetAsync("weatherforecast");

        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
        Assert.Equal("application/json", response.Content.Headers.ContentType?.MediaType);
        Forecast[]? forecasts = await response.Content.ReadFromJsonAsync<Forecast[]>();
        Assert.Equal(5, forecasts?.Length);
    }

    [Fact]
    public async Task Get_UnknownRoute_Returns404()
    {
        HttpResponseMessage response = await Client.GetAsync("nope");

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    }
}

// Own copy of the response shape: an out-of-process test needs no project reference.
public record Forecast(DateOnly Date, int TemperatureC, string? Summary);
```

```bash
dotnet test --filter RunningServiceTests
# Passed!  - Failed:     0, Passed:     2, Skipped:     0, Total:     2

SERVICE_URL=http://localhost:5820/ dotnet test --filter RunningServiceTests
# Passed!  - Failed:     0, Passed:     2, Skipped:     0, Total:     2
```

Service not started:

```
System.Net.Http.HttpRequestException : Connection refused (localhost:5820)
---- System.Net.Sockets.SocketException : Connection refused
```

- `static readonly HttpClient`: xUnit creates a new instance of the test class per test. A client per instance would open new connections each time. Why that matters: [HttpClient](../asp_net_core/0006_http_client_and_cors.md).
- Relative URIs (`"weatherforecast"`) are combined with `BaseAddress`. Keep the trailing `/`: `http://localhost:5820/api` + `weatherforecast` gives `http://localhost:5820/weatherforecast`; `.../api/` gives `.../api/weatherforecast`.
- The record only needs the properties the test checks. `ReadFromJsonAsync` uses web defaults: camelCase JSON fills PascalCase properties.
- `GetAsync` does not throw on `404` or `500`. Assert on `StatusCode`.

## An end-to-end flow

E2E means several calls in a user's order, each checking the last one's effect. The book's task-API example (p. 526), as a test outline:

| Step | Call | Check |
|---|---|---|
| 1 | `POST /tasks` | `201 Created`, `Location` header |
| 2 | `PUT /tasks/{id}` with new title | `204` or `200` |
| 3 | `PUT /tasks/{id}/complete` | Success |
| 4 | `GET /tasks/{id}` | Title changed and `IsComplete` true |

A functional test of the same API checks one rule: `POST` with a missing field returns `400` with a `ProblemDetails` body. See [validation](../asp_net_core/0004_minimal_api_responses_and_validation.md).

A UI flow through a browser uses Playwright instead: [Playwright setup](0016_playwright_setup.md).

## Questions

> [!question]
> In-process `WebApplicationFactory` tests vs tests against a running service: name two differences.

> [!answer]-
> In-process runs the app on `TestServer` inside the test process, with no network, needs a project reference, and lets you swap services. A running service is called over real TCP, needs no project reference and tests the deployed host, but you must start it first and cannot swap its services.

> [!question]
> Why make the test's `HttpClient` `static`?

> [!answer]-
> xUnit creates a new test class instance per test. A client per instance would open new connections every test. One shared client reuses them.

> [!question]
> What happens when the service under test is not running?

> [!answer]-
> `HttpRequestException: Connection refused (localhost:5820)`. The test fails before any assertion.

> [!question]
> `GetAsync` returns `404`. Does it throw?

> [!answer]-
> No. It returns the `HttpResponseMessage`. Assert on `StatusCode`.

## Sources

- [Integration tests in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/test/integration-tests?view=aspnetcore-10.0) (`WebApplicationFactory`, `TestServer`, in-memory test server)
- [HttpClient guidelines for .NET](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines) (reuse instances)
- [HttpContentJsonExtensions.ReadFromJsonAsync](https://learn.microsoft.com/en-us/dotnet/api/system.net.http.json.httpcontentjsonextensions.readfromjsonasync?view=net-10.0) (web defaults)
- Price (2025), *Tools and Skills for .NET 10*, ch. 14: functional vs E2E examples pp. 525–527; ways to test web services and `WebApplicationFactory` example pp. 549–552.
- URI combination and `ReadFromJsonAsync` camelCase-to-PascalCase checked with a file-based app.
- Test runs real: xunit 2.9.3, .NET 10.0.15 (SDK 10.0.115), Linux x64, service from the SDK's `webapi` template.
