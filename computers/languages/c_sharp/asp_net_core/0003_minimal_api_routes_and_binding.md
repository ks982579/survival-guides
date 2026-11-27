# Minimal APIs: Routes and Parameter Binding

Web services with ASP.NET Core Minimal APIs: mapping endpoints, route parameters and constraints, route groups, and where handler parameters come from.

## Minimal APIs vs controllers

| | Minimal API | Controller-based API |
|---|---|---|
| Create | `dotnet new webapi` (.NET 8+ default) | `dotnet new webapi --use-controllers` |
| Endpoint is | A route handler: a delegate passed to `MapGet` etc. | An action method on a class deriving from `ControllerBase` |
| Native AOT template | `dotnet new webapiaot` (Minimal API only) | None |
| Microsoft's advice | Recommended for new projects | For MVC features: `IModelBinder`, `IModelValidator`, application parts, OData |

Book's point: "Minimal APIs only create the DI services each endpoint needs" is not a real advantage. Controllers can also inject per action (**method injection**). In an `[ApiController]`, a parameter whose type is a registered service binds from DI. `[FromServices]` is optional:

```csharp
[HttpGet]
public string[] GetCustomers(string? country, Repo repo) => repo.All(); // repo from DI
```

## Running a Minimal API as a file-based app

All snippets on this page are file-based apps with `#:sdk Microsoft.NET.Sdk.Web` and `#:property PublishAot=false`. Why `PublishAot=false` is needed: see [ASP.NET Core basics](0000_aspnet_core_basics.md#file-based-app).

## Route handlers and route parameters

| Method | HTTP method |
|---|---|
| `MapGet`, `MapPost`, `MapPut`, `MapPatch`, `MapDelete` | One method each |
| `MapMethods(pattern, ["OPTIONS", "HEAD"], handler)` | Any list |

The delegate is the **route handler**. It can be a lambda, a local function, an instance method, or a static method.

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false

var app = WebApplication.Create(args);

app.MapGet("/hello", () => "Hello World");
app.MapGet("/user", () => new { FirstName = "Bob", Age = 45 });
app.MapGet("/weather/{days:int?}", (int days = 5) => $"{days} days");
app.MapGet("/customers/{id:regex(^[A-Z]{{5}}$)}", (string id) => id);
app.MapGet("/age/{age:range(18, 65)}", (int age) => age);
app.MapGet("/days/{days:int:min(5)}", (int days) => days);

app.Run();
```

```
/hello            Hello World                  -> 200 text/plain; charset=utf-8
/user             {"firstName":"Bob","age":45} -> 200 application/json; charset=utf-8
/weather          5 days                       -> 200
/weather/14       14 days                      -> 200
/weather/abc                                   -> 404
/customers/ALFKI  ALFKI                        -> 200
/customers/alfki  alfki                        -> 200
/customers/ALFK                                -> 404
/age/30           30                           -> 200 application/json; charset=utf-8
/age/17                                        -> 404
/days/4                                        -> 404
/days/9           9                            -> 200
```

- `{days:int?}`: `?` makes the parameter optional. The C# default `= 5` gives the value when it is missing.
- The handler parameter `days` binds to the route parameter `{days}` by name.
- A failed constraint is "no route matched": `404`, not `400`.

## Route constraints

| Constraint | Example | Matches |
|---|---|---|
| `int`, `long` | `{id:int}` | Integers |
| `decimal`, `double`, `float` | `{price:decimal}` | Numbers, invariant culture |
| `bool` | `{active:bool}` | `true`/`false`, any case |
| `datetime` | `{dob:datetime}` | `DateTime`, invariant culture |
| `guid` | `{id:guid}` | A `Guid` |
| `minlength(n)`, `maxlength(n)`, `length(n)`, `length(min,max)` | `{name:length(5,25)}` | String length |
| `min(n)`, `max(n)`, `range(min,max)` | `{age:range(18,65)}` | Integer range |
| `alpha` | `{name:alpha}` | One or more letters `a`-`z`, any case |
| `regex(expr)` | `{id:regex(^[A-Z]{{5}}$)}` | The regular expression |
| `required` | `{name:required}` | A value is present during URL generation |
| `file`, `nonfile` | `{path:file}` | Last segment has / has no file extension |

- Chain constraints with colons: `{days:int:min(5)}`.
- `regex`: routing adds `RegexOptions.IgnoreCase | RegexOptions.Compiled | RegexOptions.CultureInvariant`. So `^[A-Z]{{5}}$` matches `alfki` (see run above).
- `regex`: double `{` and `}` inside the template: `{{5}}`. Write `\d` as `\\d` in a normal C# string, or use a verbatim string.
- Microsoft: do not use constraints for input validation. Invalid input should get `400` with a message, not `404`. Constraints are for choosing between similar routes. Validation: see [responses and validation](0004_minimal_api_responses_and_validation.md).

## Route groups and organising endpoints

`MapGroup(prefix)` returns a `RouteGroupBuilder`. Endpoints mapped on it share the prefix. Conventions on the group apply to every endpoint in it: `WithTags`, `RequireAuthorization`, `AddEndpointFilter`. Groups can nest, and a prefix can contain route parameters.

The book puts each set of endpoints in an extension method on `WebApplication`, in a `static partial class Program` (file `Program.Customers.cs`). `Program.cs` then calls `app.MapCustomers();`.

## Parameter binding

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
using Microsoft.AspNetCore.Mvc;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<CustomerStore>();
var app = builder.Build();

app.MapCustomers();
app.Run();

static partial class Program
{
    internal static void MapCustomers(this WebApplication app)
    {
        RouteGroupBuilder customers = app.MapGroup("/customers");

        // id: route. page: query. tenant: header. store: DI service.
        customers.MapGet("/{id}", (string id, int? page,
            [FromHeader(Name = "X-Tenant")] string? tenant, CustomerStore store) =>
            $"id={id} page={page} tenant={tenant} found={store.Exists(id)}");

        // Complex type on POST: body (JSON).
        customers.MapPost("/", (Customer c) => c);

        // Required query parameter.
        customers.MapGet("/", (int page) => $"page {page}");
    }
}

class CustomerStore
{
    public bool Exists(string id) => id == "ALFKI";
}

record Customer(string CustomerId, string CompanyName);
```

```
GET  /customers/ALFKI?page=2  X-Tenant: acme  -> 200 id=ALFKI page=2 tenant=acme found=True
GET  /customers/BONAP                         -> 200 id=BONAP page= tenant= found=False
GET  /customers/ALFKI?page=two                -> 400 (empty body)
POST /customers  JSON body                    -> 200 {"customerId":"ABCXY","companyName":"ABC Corp"}
POST /customers  form body (curl -d)          -> 415 (empty body)
POST /customers  {bad                         -> 400 (empty body)
GET  /customers?page=3                        -> 200 page 3
GET  /customers                               -> 400 (empty body)
```

Sources, with the attribute that forces each:

| Source | Attribute |
|---|---|
| Route values | `[FromRoute]` |
| Query string | `[FromQuery]` |
| Header | `[FromHeader]` |
| Body, as JSON | `[FromBody]` |
| Form values | `[FromForm]` |
| DI services | `[FromServices]` |
| Properties of a struct or class, each bound as a parameter | `[AsParameters]` |

Without an attribute, the source is inferred in this order:

1. Special types: `HttpContext`, `HttpRequest`, `HttpResponse`, `ClaimsPrincipal` ([claims](../standard_library/0023_identities_and_principals.md)), `CancellationToken`, `IFormFile`, `Stream`, and others.
2. A type with a static `BindAsync` method.
3. `string`, or a type with a static `TryParse` method: route if the name is in the route template, otherwise query string.
4. A type registered in DI.
5. Otherwise: body.

- `GET`, `HEAD`, `OPTIONS`, and `DELETE` never infer the body. Use `[FromBody]`.
- Parameters are required unless nullable (`int?`) or given a default (`= 5`).
- A nullable parameter with a bad value (`page=two`) still fails with `400`. The handler does not run.
- Binding failures give an empty `400` in Production. In Development, `RouteHandlerOptions.ThrowOnBadRequest` defaults to `true`: binding throws, and the developer exception page answers `400` with the exception. curl got it as `text/plain`: `BadHttpRequestException: Required parameter "int page" was not provided from query string.` To get ProblemDetails instead, see [responses and validation](0004_minimal_api_responses_and_validation.md#problemdetails).
- A body that is not `application/json` gives `415`.

## Short-circuit routes (ASP.NET Core 8+)

Routing normally lets the rest of the middleware pipeline run before the endpoint. `ShortCircuit()` runs the endpoint at once and ends the request:

```csharp
app.MapGet("/", () => "Hello World").ShortCircuit();
app.MapShortCircuit(404, "robots.txt", "favicon.ico"); // 404 at once for these prefixes
```

Run result: `/` gave `200 Hello World`. `/robots.txt` gave `404` with an empty body.

## Questions

> [!question]
> `dotnet new webapi` on .NET 10. Minimal API or controllers? How do you get the other?

> [!answer]-
> Minimal API (the default since .NET 8). Add `--use-controllers` for controllers.

> [!question]
> `/customers/{id:regex(^[A-Z]{{5}}$)}`. Does `/customers/alfki` match? Does `/customers/ALFK`?

> [!answer]-
> `alfki` matches: routing adds `RegexOptions.IgnoreCase`. `ALFK` does not match, so the response is `404`.

> [!question]
> Why does Microsoft say not to use route constraints for input validation?

> [!answer]-
> A failed constraint gives `404` Not Found. Invalid input should give `400` Bad Request with a message. Constraints are for choosing between similar routes.

> [!question]
> A handler has a parameter `int page` that is not in the route template. Where does it bind from? What happens if it is missing?

> [!answer]-
> The query string (`int` has `TryParse`, and the name is not in the route). Missing: `400`. Make it `int?` or give a default to make it optional.

> [!question]
> A `DELETE` handler takes a `Customer` parameter. Is it read from the body?

> [!answer]-
> No. `GET`, `HEAD`, `OPTIONS`, and `DELETE` do not infer the body. Add `[FromBody]`.

> [!question]
> Does `int? page` let `?page=two` through as `null`?

> [!answer]-
> No. Parsing fails, the response is `400`, and the handler does not run.

## Sources

- [APIs overview](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/apis?view=aspnetcore-10.0) (Minimal APIs recommended for new projects; reasons to use controllers)
- [Route handlers in Minimal API apps](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/route-handlers?view=aspnetcore-10.0) (`Map{Verb}`, `MapMethods`, handler kinds, `MapGroup`)
- [Routing: route constraints](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/routing?view=aspnetcore-10.0#route-constraints) (constraint table, `RegexOptions`, escaping, "don't use constraints for input validation", optional parameters, short-circuit)
- [Parameter binding in Minimal API apps](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/parameter-binding?view=aspnetcore-10.0) (sources, `[FromX]`, precedence, no implicit body for GET/HEAD/OPTIONS/DELETE, optional parameters, 400/415)
- [Handle errors in ASP.NET Core APIs](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/error-handling-api?view=aspnetcore-10.0#customize-bad-request-handling-with-routehandleroptionsthrowonbadrequest) (`ThrowOnBadRequest` defaults: `true` in Development, `false` elsewhere)
- Price (2025), *C# 14 and .NET 10*, ch. 15: `webapi` template and `--use-controllers` p. 731; `webapiaot` p. 732; DI "non-benefit" and method injection pp. 732–734; template code pp. 735–737; `{days:int?}` p. 738; route constraints pp. 739–740; short-circuit pp. 740–741; `MapCustomers` extension method pp. 744–748.
- Template defaults checked with `dotnet new webapi` and `dotnet new webapi --use-controllers` (SDK 10.0.115). Controller method injection run in a file-based app.
- All snippets run on .NET 10 (SDK 10.0.115, ASP.NET Core 10.0.15), Linux. Responses captured with curl.
