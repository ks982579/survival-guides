# Integration Testing ASP.NET Core

Integration tests for a web app: which systems to use for real, `WebApplicationFactory<TProgram>` (in-memory test server), `public partial class Program` in .NET 10, and swapping services. Databases are in [integration testing with databases](0013_integration_testing_databases.md).

## What an integration test is

Any coded test that breaks a unit-test rule: more than one unit, slower, not isolated from the rest of the system. Same tools as unit tests (xUnit). See [testing basics](0007_testing_basics.md#test-types).

| Book's advice | Why |
|---|---|
| Cover the common real-world scenarios | That is what users hit |
| Touch every external system at least once | Catches wiring and configuration bugs |
| Leave edge cases to unit tests | Cheaper. Only test an edge case here if a unit test cannot |

| External system | Examples | In integration tests |
|---|---|---|
| Under your control | A database only your app uses | Use the real one |
| Not under your control | Email, payment, weather or government APIs | Replace with a test double. See [mocking](0010_mocking_with_nsubstitute.md) |
| A database other systems also use | Shared legacy database | Treat as not under your control |

## `WebApplicationFactory<TProgram>`

Package `Microsoft.AspNetCore.Mvc.Testing`. It starts the app in memory on `TestServer`: no port, no network. `CreateClient()` returns an `HttpClient` wired to it.

```bash
dotnet new xunit -o Northwind.WebApi.Tests
dotnet add Northwind.WebApi.Tests reference Northwind.WebApi
dotnet add Northwind.WebApi.Tests package Microsoft.AspNetCore.Mvc.Testing --version 10.0.15
```

The app under test (`Northwind.WebApi/Program.cs`, trimmed):

```csharp
var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<IClock, SystemClock>();
var app = builder.Build();

app.MapGet("/", () => "Hello World!");
app.MapGet("/time", (IClock clock) => new { hour = clock.Hour, env = app.Environment.EnvironmentName });
app.MapGet("/products/{id:int}", (int id) => id == 1 ? Results.Ok(new Product(1, "Chai")) : Results.NotFound());
app.MapPost("/products", (Product p) => Results.Created($"/products/{p.Id}", p));
app.Run();

public interface IClock { int Hour { get; } }
public class SystemClock : IClock { public int Hour => DateTime.Now.Hour; }
public record Product(int Id, string Name);
```

The tests:

```csharp
using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc.Testing;

public class ApiTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    [Fact]
    public async Task Unknown_product_is_404()
    {
        HttpClient client = factory.CreateClient();

        HttpResponseMessage response = await client.GetAsync("/products/99");

        Assert.Equal(HttpStatusCode.NotFound, response.StatusCode);
    }

    [Fact]
    public async Task Post_returns_201_with_location()
    {
        HttpClient client = factory.CreateClient();

        HttpResponseMessage response = await client.PostAsJsonAsync("/products", new Product(7, "Tofu"));

        Assert.Equal(HttpStatusCode.Created, response.StatusCode);
        Assert.Equal("/products/7", response.Headers.Location?.ToString());
        Assert.Equal(new Product(7, "Tofu"), await response.Content.ReadFromJsonAsync<Product>());
    }
}
```

All passed. For the routes and results, see [Minimal APIs](../asp_net_core/0003_minimal_api_routes_and_binding.md) and [responses](../asp_net_core/0004_minimal_api_responses_and_validation.md). The JSON helpers are in [HttpClient](../asp_net_core/0006_http_client_and_cors.md#json-helper-methods).

| Fact | Detail |
|---|---|
| One app per factory | `IClassFixture` shares one factory, so one app, across the class's tests. See [class fixtures](0009_xunit_fixtures_and_parallelism.md#class-fixture-iclassfixturet) |
| Environment | `Development` unless set. Printed `env` was `Development` |
| `CreateClient()` defaults | `BaseAddress` `http://localhost/`, follows redirects, handles cookies |
| Content root | The package sets it to the app's project folder, so static files and views are found |
| Test project SDK | Learn says the test project must use `Microsoft.NET.Sdk.Web`. These tests used the template's `Microsoft.NET.Sdk` and passed |

## `public partial class Program`: not needed in .NET 10

`WebApplicationFactory<Program>` needs `Program` to be visible to the test project. For top-level statements, the C# compiler generates an `internal` class `Program`: `typeof(Program).IsPublic` printed `False` in a console app, and `True` in the .NET 10 web app.

| .NET | Fix |
|---|---|
| Before 10 | Add `public partial class Program { }` at the end of `Program.cs`, or `<InternalsVisibleTo Include="Northwind.WebApi.Tests" />` in the app's project file |
| 10+ | Nothing. A source generator that ships with ASP.NET Core adds it when you have not declared it |

The generated file (`PublicTopLevelProgram.Generated.g.cs`, from `Microsoft.AspNetCore.SourceGenerators.PublicProgramSourceGenerator`):

```csharp
// <auto-generated />
/// <summary>
/// Auto-generated public partial Program class for top-level statement apps.
/// </summary>
public partial class Program { }
```

The tests above passed with no declaration in `Program.cs`. If you still write one, analyzer `ASP0027` flags it. It is a suggestion, so a normal build shows nothing; raised to a warning in `.editorconfig` it reads:

```
warning ASP0027: Using public partial class Program { } to make the generated Program class public is no longer required in ASP.NET Core apps.
```

### Two build errors from the `webapi` template

The book's ch. 14 test (pp. 551–552) against the `webapi` template does not build as printed:

| Error | Cause | Fix |
|---|---|---|
| `error CS0246: The type or namespace name 'WeatherService' could not be found` | `using WeatherService;`, but the template's `Program.cs` declares no namespace | Delete the `using`. `Program` is in the global namespace |
| `error CS0122: 'WeatherForecast' is inaccessible due to its protection level` | The template declares `record WeatherForecast(...)` with no modifier, so it is `internal` | Make it `public record`, or give the test its own copy of the type |

## Swapping services: `ConfigureTestServices`

`ConfigureTestServices` runs **after** the app's own registrations. For one service type, the last registration wins, so a test can override one: see [multiple implementations](../packages/0010_di_registration_and_keyed_services.md#multiple-implementations).

```csharp
using Microsoft.AspNetCore.Hosting;                         // UseEnvironment
using Microsoft.AspNetCore.TestHost;                        // ConfigureTestServices
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;  // Replace, RemoveAll

public record TimeResponse(int Hour, string Env);
public class FixedClock : IClock { public int Hour => 9; }

[Fact]
public async Task Clock_can_be_replaced()
{
    HttpClient client = factory.WithWebHostBuilder(builder =>
    {
        builder.UseEnvironment("Testing");
        builder.ConfigureTestServices(services =>
            services.Replace(ServiceDescriptor.Singleton<IClock, FixedClock>()));
    }).CreateClient();

    TimeResponse? r = await client.GetFromJsonAsync<TimeResponse>("/time");

    Assert.Equal(new TimeResponse(9, "Testing"), r); // passes
}
```

| Where | Scope |
|---|---|
| `factory.WithWebHostBuilder(b => ...)` | A new factory, for this test only |
| Subclass `WebApplicationFactory<Program>`, override `ConfigureWebHost` | Every test that uses the subclass as its fixture |

`services.Replace(...)` removes the first registration of the service type and adds the new one. A plain `AddSingleton<IClock, FixedClock>()` in a subclass also worked (last wins).

## Databases

Swapping the app's `DbContext` for a test database, which database to test against, and resetting data: see [integration testing with databases](0013_integration_testing_databases.md).

## Questions

> [!question]
> Which external systems should integration tests use for real, and which should they replace?

> [!answer]-
> Use the ones under your control, such as a database only your app uses. Replace those you do not control (email, public APIs) with test doubles. A database other systems also use counts as not under your control.

> [!question]
> Does a .NET 10 web app still need `public partial class Program { }` for `WebApplicationFactory<Program>`?

> [!answer]-
> No. A source generator adds it. Analyzer `ASP0027` says an explicit one is no longer required. Before .NET 10, the generated `Program` was `internal`, so you added the declaration or `InternalsVisibleTo`.

> [!question]
> How does a test replace one service registered by the app?

> [!answer]-
> `factory.WithWebHostBuilder(b => b.ConfigureTestServices(s => s.Replace(ServiceDescriptor.Singleton<IClock, FixedClock>())))`. `ConfigureTestServices` runs after the app's registrations, and the last registration wins.

> [!question]
> What environment does the app run in under `WebApplicationFactory` by default?

> [!answer]-
> `Development`, unless the test sets one, for example with `builder.UseEnvironment("Testing")`.

## Sources

- [Integration tests in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/test/integration-tests?view=aspnetcore-10.0) (what `Microsoft.AspNetCore.Mvc.Testing` does, `TestServer`, default `Development` environment, `CreateClient` defaults, `WithWebHostBuilder`, `ConfigureTestServices`, test project must use the Web SDK, `InternalsVisibleTo` or `public partial class Program`)
- [What's new in ASP.NET Core 10: testing apps with top-level statements](https://learn.microsoft.com/en-us/aspnet/core/release-notes/aspnetcore-10.0?view=aspnetcore-10.0) (source generator, analyzer, `Program` was `internal`)
- [`ServiceCollectionDescriptorExtensions.Replace`](https://learn.microsoft.com/en-us/dotnet/api/microsoft.extensions.dependencyinjection.extensions.servicecollectiondescriptorextensions.replace?view=net-10.0-pp) ("Removes the first service ... with the same service type ... and adds descriptor")
- Price (2025), *Tools and Skills for .NET 10*, ch. 12: integration test basics pp. 462–463; which external systems p. 463; top-level statements and `Program` pp. 465–466. Ch. 14: `WebApplicationFactory` test of the `webapi` template pp. 551–552.
- Every snippet run with `Microsoft.AspNetCore.Mvc.Testing` 10.0.15, xUnit 2.9.3, .NET SDK 10.0.115, Linux x64. The generated `Program` file was dumped with `EmitCompilerGeneratedFiles`. Error messages are real output, including CS0246 and CS0122 from the ch. 14 test built against the SDK's `webapi` template.
