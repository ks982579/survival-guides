# Minimal APIs: Responses, Problem Details and Validation

What a route handler's return value turns into, `Results` and `TypedResults`, ProblemDetails error bodies, and built-in validation (.NET 10+).

All snippets are file-based apps with `#:sdk Microsoft.NET.Sdk.Web` and `#:property PublishAot=false`. See [ASP.NET Core basics](0000_aspnet_core_basics.md#file-based-app).

## Return values

| Handler returns | Response |
|---|---|
| `string` | `200`, `text/plain; charset=utf-8`, the string |
| Any other `T` | `200`, `application/json; charset=utf-8`, `T` as JSON |
| `IResult` | Whatever the `IResult` writes (status, headers, body) |

JSON uses web defaults: camelCase names (`FirstName` becomes `firstName`). See [JSON serialization](../standard_library/0009_json_serialization.md).

Minimal APIs do not do content negotiation. They always write JSON. `Accept: application/xml` still gets `application/json` (run below).

## `Results` vs `TypedResults`

Both are static classes with the same helpers (`Ok`, `NotFound`, ...).

| | `Results.Ok(x)` | `TypedResults.Ok(x)` |
|---|---|---|
| Return type | `IResult` | `Ok<T>` (namespace `Microsoft.AspNetCore.Http.HttpResults`) |
| Unit tests ([xUnit](../tooling/0008_unit_testing_xunit.md)) | Cast needed to inspect | Inspect `.Value`, `.StatusCode` directly |
| OpenAPI response metadata | None: add `.Produces<T>()` | Automatic |

A handler with more than one `TypedResults` return needs a **union type** `Results<T1, ..., TN>` as its return type:

```csharp
app.MapGet("/customers/{id}", Results<Ok<Customer>, NotFound> (string id) =>
    id == "ALFKI" ? TypedResults.Ok(new Customer("ALFKI", "Alfreds Futterkiste")) : TypedResults.NotFound());
```

`Results<Ok<Customer>, NotFound> (string id) => ...` is a lambda with an **explicit return type** (C# 10+). Each `TypedResults` value converts implicitly to the union.

Without the union, the error does not point at the cause:

```
error CS1678: Parameter 1 is declared as type 'string' but should be 'Microsoft.AspNetCore.Http.HttpContext'
error CS1661: Cannot convert lambda expression to type 'RequestDelegate' because the parameter types do not match the delegate parameter types
```

Returning a type that is not in the union is a compile error: `error CS0029: Cannot implicitly convert type 'Microsoft.AspNetCore.Http.HttpResults.BadRequest' to 'Microsoft.AspNetCore.Http.HttpResults.Results<...Ok<string>, ...NotFound>'`.

### `IResult` hides the metadata

The book declares its handlers as `async Task<IResult>` and returns `TypedResults`. The return type is then `IResult`, so OpenAPI gets no response types. Generated document for the two styles:

```csharp
app.MapGet("/a/{id}", IResult (string id) =>
    id == "ALFKI" ? TypedResults.Ok(new Customer(id)) : TypedResults.NotFound());
app.MapGet("/b/{id}", Results<Ok<Customer>, NotFound> (string id) =>
    id == "ALFKI" ? TypedResults.Ok(new Customer(id)) : TypedResults.NotFound());
```

```
/a/{id}: {"200":{"description":"OK"}}
/b/{id}: {"200":{"description":"OK","content":{"application/json":{"schema":{"$ref":"#/components/schemas/Customer"}}}},"404":{"description":"Not Found"}}
```

## Status codes, run

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
using Microsoft.AspNetCore.Http.HttpResults;
using Microsoft.AspNetCore.Mvc;

var app = WebApplication.Create(args);

app.MapGet("/customers/{id}", Results<Ok<Customer>, NotFound> (string id) =>
    id == "ALFKI" ? TypedResults.Ok(new Customer("ALFKI", "Alfreds Futterkiste")) : TypedResults.NotFound());

app.MapPost("/customers", (Customer c) =>
    TypedResults.Created($"/customers/{c.CustomerId}", c));

// Book's code, p. 745: no $, so no interpolation.
app.MapPost("/customers-book", (Customer c) =>
    TypedResults.Created(uri: "/customers/{c.CustomerId}", value: c));

app.MapDelete("/customers/{id}", (string id) => TypedResults.NoContent());
app.MapGet("/bad", () => TypedResults.BadRequest("Customer ID mismatch."));
app.MapGet("/problem", () => TypedResults.Problem(
    title: "Customer failed to delete.", statusCode: StatusCodes.Status400BadRequest));
app.MapGet("/bad-pd", () => TypedResults.BadRequest(new ProblemDetails
{
    Status = StatusCodes.Status400BadRequest,
    Title = "Customer failed to delete.",
}));
app.MapGet("/go/{permanent:bool}/{preserveMethod:bool}", (bool permanent, bool preserveMethod) =>
    TypedResults.Redirect("/hello", permanent, preserveMethod));

app.Run();

record Customer(string CustomerId, string CompanyName);
```

```
GET /customers/ALFKI                         -> 200 application/json  {"customerId":"ALFKI","companyName":"Alfreds Futterkiste"}
GET /customers/ALFKI  Accept: application/xml -> 200 application/json  (same body)
GET /customers/XXXXX                         -> 404, empty body
POST /customers                              -> 201  Location: /customers/ABCXY
POST /customers-book                         -> 201  Location: /customers/{c.CustomerId}
DELETE /customers/ABCXY                      -> 204, empty body
GET /bad                                     -> 400 application/json          "Customer ID mismatch."
GET /problem                                 -> 400 application/problem+json  {"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"Customer failed to delete.","status":400}
GET /bad-pd                                  -> 400 application/json          {"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"Customer failed to delete.","status":400}
Redirect(url, permanent: false, preserveMethod: false) -> 302
Redirect(url, permanent: false, preserveMethod: true)  -> 307
Redirect(url, permanent: true,  preserveMethod: false) -> 301
Redirect(url, permanent: true,  preserveMethod: true)  -> 308
```

| Helper | Status | Typical use |
|---|---|---|
| `Ok(value)` | 200 | GET found |
| `Json(value)`, `Content(string, contentType)`, `Bytes`, `File`, `Stream` | 200 | Explicit body format |
| `Created(uri, value)` | 201 + `Location` | POST created now |
| `CreatedAtRoute(value, routeName, routeValues)` | 201 + absolute `Location` built from a named endpoint (`.WithName(...)`) | POST, no hard-coded path |
| `Accepted(uri, value)` | 202 | Queued for later |
| `NoContent()` | 204 | PUT/PATCH/DELETE done |
| `Redirect(url, permanent, preserveMethod)` | 301, 302, 307, 308 | Both flags default to `false`: 302. See run above |
| `BadRequest(error?)` | 400 | `error` is written as JSON |
| `NotFound()` | 404 | Empty body unless status code pages are on (next section) |
| `Conflict()` | 409 | Duplicate key |
| `Problem(...)`, `ValidationProblem(errors)` | Chosen, default 500 / 400 | ProblemDetails body |
| `StatusCode(n)` | n | Anything else |
| `Results.Empty` / `TypedResults.Empty` | 200, empty body | Does nothing |

## ProblemDetails

ProblemDetails is a standard JSON body for HTTP errors (RFC 9457, earlier RFC 7807): `type`, `title`, `status`, `detail`, `instance`, plus extension members.

- `TypedResults.Problem(...)` writes it with content type `application/problem+json`.
- `TypedResults.BadRequest(new ProblemDetails { ... })` writes the same JSON as `application/json`. This is the book's p. 748 code. Prefer `Problem()`.

To get ProblemDetails for empty error responses and exceptions:

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
using System.ComponentModel.DataAnnotations;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddProblemDetails(); // IProblemDetailsService
builder.Services.AddValidation();     // .NET 10+
var app = builder.Build();

app.UseExceptionHandler();  // unhandled exception -> 500 ProblemDetails
app.UseStatusCodePages();   // empty 4xx/5xx body -> ProblemDetails

app.MapGet("/customers/{id}", (string id) => TypedResults.NotFound());
app.MapGet("/boom", () => { throw new InvalidOperationException("db down"); });

app.MapPost("/products", (
    [Range(1, 100, ErrorMessage = "Product ID must be between 1 and 100.")] int productId,
    [Required] string name) => TypedResults.Ok(productId));
app.MapPost("/products-unchecked", ([Range(1, 100)] int productId) =>
    TypedResults.Ok(productId)).DisableValidation();

app.MapPost("/orders", (Order o) => TypedResults.Ok(o));
app.MapPost("/orders-internal", (InternalOrder o) => TypedResults.Ok(o));

app.Run();

public record Order([Required] string Product, [Range(1, 1000)] int Quantity);
record InternalOrder([Required] string Product, [Range(1, 1000)] int Quantity); // not public
```

```
GET /customers/XXXXX -> 404 application/problem+json
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.5","title":"Not Found","status":404,"traceId":"00-b331444754d0dcd5ebdb28171c7c8245-090fea6cbf5d3203-00"}

GET /boom -> 500 application/problem+json
{"type":"https://tools.ietf.org/html/rfc9110#section-15.6.1","title":"An error occurred while processing your request.","status":500,"traceId":"00-2b035695cceba0e778ab219ffc863833-10d3297f28e38a50-00"}
```

In Production the exception message (`db down`) is not sent to the client. It goes to the log.

Book (p. 742) says `NotFound` "automatically populates the ProblemDetails body (requires a compatibility version of 2.2 or later)". That is controller behaviour: an `[ApiController]` action's `NotFound()` gave `application/problem+json` in a run. In a Minimal API, `TypedResults.NotFound()` has an empty body unless you add the pieces above.

## Validation (.NET 10+)

`builder.Services.AddValidation()` turns it on for all endpoints. Rules are `System.ComponentModel.DataAnnotations` attributes (`[Required]`, `[Range]`, `[StringLength]`, ...) or `IValidatableObject`. They run before the handler, on route, query, and header parameters and on the body. Failure gives `400` and the handler does not run.

Output of the app above:

```
POST /products?productId=500&name=pen -> 400 application/problem+json
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"productId":["Product ID must be between 1 and 100."]},"traceId":"00-cabb9c595bbc78fb54d13526fbdff9c3-a6680efcdfffc616-00"}

POST /orders  {"quantity":0} -> 400 application/problem+json
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"One or more validation errors occurred.","status":400,"errors":{"Product":["The Product field is required."],"Quantity":["The field Quantity must be between 1 and 1000."]},"traceId":"00-6f47087dd66221d44447951fffb3fa42-35a95ffb9f5ebd22-00"}

POST /products-unchecked?productId=500 -> 200  500
POST /orders-internal  {"quantity":0}  -> 200  {"product":null,"quantity":0}
POST /products?productId=5             -> 400 application/problem+json
{"type":"https://tools.ietf.org/html/rfc9110#section-15.5.1","title":"Bad Request","status":400,"traceId":"00-276ba2478246472419e4f471168e0e44-24cb5fb909cfc4c6-00"}
```

Without `AddProblemDetails`, the same failure on `/products` is `application/json` with no `type` or `status`:

```
{"title":"One or more validation errors occurred.","errors":{"productId":["Product ID must be between 1 and 100."]}}
```

Gotchas, all from the run above:

- **The type must be `public`.** The `internal` record (`record` with no modifier) was not validated. No error, no warning, no log entry. Microsoft's troubleshooting list says validated types must be "accessible to generated code". Validation metadata comes from a source generator.
- `[Required] string name` with no `name` in the query gives a plain `"Bad Request"`, not a validation error. A non-nullable parameter that is missing fails binding before validation runs.
- `.DisableValidation()` turns it off for one endpoint.
- The generator only sees types in the assembly that calls `AddValidation()`. For endpoint types in another project, call `AddValidation()` from that project too.
- Known .NET 10 limitation: nullable value-type parameters (`int?`) are not validated. Fixed in .NET 11.
- The APIs live in `Microsoft.Extensions.Validation`. Web SDK projects already have it.

## Questions

> [!question]
> A handler returns `"done"`. A second returns `new { Done = true }`. What content types do they get?

> [!answer]-
> `text/plain; charset=utf-8` for the string. `application/json; charset=utf-8` for the object, as `{"done":true}`.

> [!question]
> A client sends `Accept: application/xml` to a Minimal API endpoint that returns `TypedResults.Ok(customer)`. What does it get?

> [!answer]-
> JSON, `200`. Minimal APIs do not do content negotiation.

> [!question]
> Why use `Results<Ok<Customer>, NotFound>` as the return type instead of `IResult`?

> [!answer]-
> The union keeps the OpenAPI response metadata (200 with schema, 404), and the compiler rejects returning any other result type. With `IResult`, OpenAPI only shows `200 OK` with no schema.

> [!question]
> What `Location` header does `TypedResults.Created(uri: "/customers/{c.CustomerId}", value: c)` send?

> [!answer]-
> The literal `/customers/{c.CustomerId}`. The string has no `$`, so nothing is interpolated.

> [!question]
> `TypedResults.Redirect(url)` with the default arguments. Which status code?

> [!answer]-
> `302`. `permanent: true` gives `301`. Adding `preserveMethod: true` gives `307` (temporary) or `308` (permanent).

> [!question]
> `TypedResults.NotFound()` in a Minimal API gives an empty body. How do you make it return ProblemDetails?

> [!answer]-
> `builder.Services.AddProblemDetails()` and `app.UseStatusCodePages()`. `app.UseExceptionHandler()` does the same for unhandled exceptions (500).

> [!question]
> `AddValidation()` is called. A `record Order([Range(1, 1000)] int Quantity)` body with `quantity: 0` reaches the handler. Why?

> [!answer]-
> The record is `internal` (no access modifier). The validation source generator skipped it without any error. Make it `public`.

> [!question]
> `Problem()` vs `BadRequest(new ProblemDetails { ... })`: what differs in the response?

> [!answer]-
> The content type. `Problem()` sends `application/problem+json`. `BadRequest(...)` sends the same JSON as `application/json`.

## Sources

- [Create responses in Minimal API applications](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/responses?view=aspnetcore-10.0) (string → `text/plain`, `T` → JSON, `Results` vs `TypedResults`, `Results<T1, TN>` keeps metadata and gives compile-time checks, `Problem`/`ValidationProblem`)
- [TypedResults class](https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.http.typedresults?view=aspnetcore-10.0) (helper list). `CreatedAtRoute`, `Accepted`, `Problem()` default 500, `ValidationProblem` 400, `Conflict`, `StatusCode(418)` also checked by running.
- [Handle errors in ASP.NET Core APIs](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/error-handling-api?view=aspnetcore-10.0) (`AddProblemDetails`, `UseExceptionHandler`, `UseStatusCodePages`)
- [What's new in ASP.NET Core 10](https://learn.microsoft.com/en-us/aspnet/core/release-notes/aspnetcore-10.0?view=aspnetcore-10.0) (Minimal API validation, `AddValidation`, `DisableValidation`, records, `IProblemDetailsService` customisation, move to `Microsoft.Extensions.Validation`)
- [Validation in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/validation?view=aspnetcore-10.0) (source generator, one assembly only, no error when metadata is missing, "accessible to generated code", nullable value types limitation in .NET 10)
- [Lambda expressions: explicit return type](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/lambda-expressions#explicit-return-type) (C# 10)
- [RFC 9457: Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
- Price (2025), *C# 14 and .NET 10*, ch. 15: return types and `TypedResults` pp. 741–742; Table 15.5 p. 742; customer endpoints pp. 744–748 (`Created` without `$` p. 745); `ProblemDetails` p. 748; validation p. 749.
- Book errors found by running: `Created` URI not interpolated (p. 745); `Ok` "client's preferred format, such as JSON or XML" (p. 742; always JSON); `Redirect` "301, 307, or 308" (p. 742; default is 302); `NotFound` ProblemDetails "compatibility version 2.2" (p. 742; controller behaviour).
- All snippets run on .NET 10 (SDK 10.0.115, ASP.NET Core 10.0.15), Linux, Production environment. Responses captured with curl. The OpenAPI excerpt comes from the full app on the [OpenAPI page](0005_openapi_scalar_and_http_files.md).
