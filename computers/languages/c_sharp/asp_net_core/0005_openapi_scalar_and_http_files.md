# OpenAPI, Scalar, .http Files and HTTP Logging

Describing a web service with an OpenAPI document, trying it out with Scalar or `.http` files, and logging requests and responses.

## Names

| Name | What it is |
|---|---|
| **OpenAPI Specification (OAS)** | The standard, machine-readable (JSON or YAML) description of a REST API. Maintained by the OpenAPI Initiative. Formerly called Swagger |
| **Swagger** | The original framework and tools (Swagger UI, Swagger Editor). Say "OpenAPI" for the spec |
| **Swashbuckle.AspNetCore** | Third-party package. Generated the document and Swagger UI in ASP.NET Core 8 and earlier templates. Removed from the templates in .NET 9, but still released (11.0.1, Nov 2026) |
| **Microsoft.AspNetCore.OpenApi** | First-party package. Generates the document in ASP.NET Core 9+. No UI |
| **Scalar.AspNetCore** | Third-party package. A UI to read and call the API from the document |

ASP.NET Core generates OpenAPI documents only. A UI (Swagger UI, Scalar) must be added separately.

## Generate the document

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:package Microsoft.AspNetCore.OpenApi@10.0.15
#:package Scalar.AspNetCore@3.3.0
#:property PublishAot=false
#:property GenerateDocumentationFile=true
#:property NoWarn=CS1591
using Microsoft.AspNetCore.Http.HttpResults;
using Scalar.AspNetCore;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddOpenApi(documentName: "v2");
var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();                               // /openapi/v2.json
    app.MapOpenApi("/openapi/{documentName}.yaml"); // /openapi/v2.yaml
    app.MapScalarApiReference();                    // /scalar/v2
}

app.MapGet("/weatherforecast/{days:int?}", (int days = 5) => days);

app.MapGet("/a/{id}", IResult (string id) =>
    id == "ALFKI" ? TypedResults.Ok(new Customer(id)) : TypedResults.NotFound());
app.MapGet("/b/{id}", Results<Ok<Customer>, NotFound> (string id) =>
    id == "ALFKI" ? TypedResults.Ok(new Customer(id)) : TypedResults.NotFound());

app.MapGet("/helloUsingMethods", () => "Hello world!")
    .WithSummary("This is a summary.")
    .WithDescription("This is a description.");

app.MapGet("/hello", Handlers.Hello); // method group: XML comments flow into OpenAPI

app.Run();

public record Customer(string Id);

public static class Handlers
{
    /// <summary>Sends a greeting.</summary>
    /// <param name="name">The name of the person to greet.</param>
    public static string Hello(string name) => $"Hello, {name}!";
}
```

Run with `ASPNETCORE_ENVIRONMENT=Development`. Results:

```
GET /openapi/v2.json  -> 200   "openapi": "3.1.1", "info": {"title":"openapi | v2","version":"1.0.0"}
GET /openapi/v1.json  -> 404
GET /openapi/v2.yaml  -> 200 text/plain+yaml;charset=utf-8   openapi: '3.1.1' ...
GET /scalar/v2        -> 200 text/html   loads openapi/v2.json
GET /scalar           -> 302 to /scalar/, which loads openapi/v1.json (does not exist here)
Production: GET /openapi/v2.json -> 404
```

Parts of `v2.json`:

```
/weatherforecast/{days} parameters:
[{"name":"days","in":"path","required":true,"schema":{"pattern":"^-?(?:0|[1-9]\\d*)$","type":["integer","string"],"format":"int32","default":5}}]

/a/{id} responses: {"200":{"description":"OK"}}
/b/{id} responses: {"200":{"description":"OK","content":{"application/json":{"schema":{"$ref":"#/components/schemas/Customer"}}}},"404":{"description":"Not Found"}}

/helloUsingMethods: {"summary":"This is a summary.","description":"This is a description."}
/hello: {"summary":"Sends a greeting.","parameters":[{"name":"name","in":"query","description":"The name of the person to greet.","required":true,"schema":{"type":"string"}}]}
```

| Call | Effect |
|---|---|
| `builder.Services.AddOpenApi()` | Registers a document named `v1` |
| `AddOpenApi(documentName: "v2")` | Document name `v2`. Change it for breaking changes to the API contract |
| `app.MapOpenApi()` | Serves the document at `/openapi/{documentName}.json` |
| `app.MapOpenApi("/openapi/{documentName}.yaml")` | YAML instead (.NET 10+). Suffix `.yaml` or `.yml` |
| `options.OpenApiVersion = Microsoft.OpenApi.OpenApiSpecVersion.OpenApi3_0` | OpenAPI 3.0 (output `"openapi": "3.0.4"`). Default is 3.1 (.NET 10+) |
| `.WithSummary(...)`, `.WithDescription(...)` | Operation summary and description. Attribute form: `[EndpointSummary]`, `[EndpointDescription]` on the lambda |
| `.WithTags(...)` | Groups operations. Default tag is the project name (`openapi`) or the handler's class (`Handlers`) |
| `.WithName("GetWeatherForecast")` | Endpoint name. Becomes the operation's `operationId` |
| `.Produces<string[]>(StatusCodes.Status200OK)` | Declares a response and its schema, for handlers whose return type does not show it |
| `.ExcludeFromDescription()` | Leaves the endpoint out of the document |
| `[ProducesResponseType<T>(200, Description = "...")]` | Response description (.NET 10+). Controllers and Minimal APIs |
| `app.MapScalarApiReference()` | Scalar UI at `/scalar/{documentName}` |

- The template maps OpenAPI only when `IsDevelopment()`. In Production the document is not served.
- With a document name other than `v1`, browse to `/scalar/v2`. Plain `/scalar/` asks for `openapi/v1.json` (Scalar.AspNetCore 3.3.0).
- `/a` returns `IResult`, so OpenAPI shows no schema and no `404`. `/b` uses a `Results<...>` union. See [responses](0004_minimal_api_responses_and_validation.md).
- An optional route parameter `{days:int?}` still shows `"required": true`: OpenAPI path parameters are always required. Its default `5` is shown.
- `.WithOpenApi()` is obsolete in .NET 10: `warning ASPDEPR002: 'OpenApiEndpointConventionBuilderExtensions.WithOpenApi<TBuilder>(TBuilder)' is obsolete: 'WithOpenApi is deprecated and will be removed in a future release.'` The document is generated without it. Book pp. 266–267 still calls it.
- `AddEndpointsApiExplorer()` (which Swashbuckle needs for Minimal APIs), `AddSwaggerGen()`, `UseSwagger()`, `UseSwaggerUI()` and `IncludeXmlComments(...)` are Swashbuckle setup (book pp. 263–266, ASP.NET Core 8 template). The .NET 10 `webapi` template has only `AddOpenApi()` and `MapOpenApi()`.

### XML doc comments (.NET 10+)

`GenerateDocumentationFile=true` (in a project: `<GenerateDocumentationFile>true</GenerateDocumentationFile>`) lets a source generator copy XML comments into the document. It works in a file-based app too (run above).

The compiler does not keep XML comments on lambdas. Put the handler in a method with `///` comments and pass the method group: `app.MapGet("/hello", Handlers.Hello)`.

`GenerateDocumentationFile` also turns on warning `CS1591: Missing XML comment for publicly visible type or member`. `NoWarn=CS1591` hides it.

## `.http` files

A text file of HTTP requests. Click **Send request** above a request to run it. Supported by Visual Studio 2022 17.8+ (HTTP editor), VS Code with the REST Client extension (`humao.rest-client`), and Rider. Not run here: these need an editor.

The `webapi` template creates one: `<ProjectName>.http`.

```http
### Configure a variable for the web service base address.
@base_address = https://localhost:5151/customers/

### Get all customers
GET {{base_address}}

### Get a non-existent customer
GET {{base_address}}abcxy

### Create a customer
POST {{base_address}}
Content-Type: application/json

{
    "customerID": "ABCXY",
    "companyName": "ABC Corp"
}
```

| Syntax | Meaning |
|---|---|
| `###` | Separates requests |
| `#` or `//` at line start | Comment |
| `@name = value`, then `{{name}}` | Variable. Usable in later requests in the file |
| `METHOD URL [HTTP/1.1\|HTTP/2\|HTTP/3]` | Request line |
| Header lines right after the request line | Headers. No blank line between them |
| Blank line, then body | Request body |
| `{{$processEnv NAME}}` | Value of environment variable `NAME`. Keeps secrets out of the file |
| `{{$dotenv NAME}}` | Value from a `.env` file |
| `{{$guid}}`, `{{$randomInt 1 100}}`, `{{$datetime iso8601}}` | Generated values |
| `http-client.env.json` | Named environments of variables (`dev`, `remote`). Per-user overrides in `http-client.env.json.user` |
| `# @name login`, then `{{login.response.body.$.token}}` | Use a value from an earlier response |

Book: the `POST` body uses `"customerID"` but the property is `CustomerId`. It still binds: Minimal APIs read JSON case-insensitively (web defaults). Automated tests of the same requests: [testing a running web service](../tooling/0015_testing_a_running_web_service.md).

## HTTP logging

Middleware that logs requests and responses: properties, headers, body. It can slow the app and can log personal data (PII). Use it for testing and debugging.

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
using Microsoft.AspNetCore.HttpLogging;

var builder = WebApplication.CreateBuilder(args);
builder.Logging.AddFilter("Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware", LogLevel.Information);
builder.Services.AddHttpLogging(options =>
{
    options.LoggingFields = HttpLoggingFields.All;
    options.RequestBodyLogLimit = 4096;
    options.ResponseBodyLogLimit = 4096;
});
var app = builder.Build();
app.UseHttpLogging();
app.MapGet("/customers", () => new[] { new { CustomerId = "ALFKI" } });
app.Run();
```

`curl localhost:5309/customers -H "Authorization: Bearer secret123"` logs:

```
info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[1]
      Request:
      Protocol: HTTP/1.1
      Method: GET
      Scheme: http
      PathBase: 
      Path: /customers
      Accept: */*
      Host: localhost:5309
      User-Agent: curl/8.5.0
      Authorization: [Redacted]
info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[2]
      Response:
      StatusCode: 200
      Content-Type: application/json; charset=utf-8
info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[4]
      ResponseBody: [{"customerId":"ALFKI"}]
info: Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware[8]
      Duration: 7.2362ms
```

- The logs only appear if category `Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware` is at `Information`. The book does this in `appsettings.Development.json`. The snippet uses `AddFilter`.
- Defaults: `LoggingFields` = `RequestPropertiesAndHeaders, ResponsePropertiesAndHeaders` (no bodies). Body limits 32768 bytes each.
- A header value is logged only if its name is in `options.RequestHeaders` / `options.ResponseHeaders`. Others show `[Redacted]`.
- One endpoint only: `.WithHttpLogging(HttpLoggingFields.ResponsePropertiesAndHeaders)`.
- .NET log levels: `Trace`, `Debug`, `Information`, `Warning`, `Error`, `Critical`, `None`. The book's list (p. 760) has `Verbose`. That is not a .NET `LogLevel`: `error CS0117: 'LogLevel' does not contain a definition for 'Verbose'`.

## Questions

> [!question]
> Does `Microsoft.AspNetCore.OpenApi` give you a web page to try out the API?

> [!answer]-
> No. It only generates the OpenAPI document. Add a UI such as Scalar (`Scalar.AspNetCore`, `MapScalarApiReference()`) or Swagger UI.

> [!question]
> Where does `app.MapOpenApi()` serve the document, and what is the default document name?

> [!answer]-
> `/openapi/{documentName}.json`. The default name is `v1`, so `/openapi/v1.json`.

> [!question]
> Which OpenAPI version does .NET 10 generate by default? How do you get 3.0?

> [!answer]-
> 3.1 (output `"openapi": "3.1.1"`). Set `options.OpenApiVersion = Microsoft.OpenApi.OpenApiSpecVersion.OpenApi3_0` in `AddOpenApi`.

> [!question]
> You add XML `///` comments to a lambda handler. They do not appear in the OpenAPI document. Why?

> [!answer]-
> The compiler does not keep XML comments on lambdas. Move the handler into a method, comment the method, and pass the method group to `MapGet`. `GenerateDocumentationFile` must be `true`.

> [!question]
> In a `.http` file, how do you separate requests, and how do you read a secret from an environment variable?

> [!answer]-
> `###` separates requests. `{{$processEnv NAME}}` reads environment variable `NAME`.

> [!question]
> HTTP logging is on, but nothing is logged. What is missing?

> [!answer]-
> The log level. Category `Microsoft.AspNetCore.HttpLogging.HttpLoggingMiddleware` must be at `Information`.

> [!question]
> A .NET 10 build warns `ASPDEPR002` on `.WithOpenApi()`. What do you do?

> [!answer]-
> Remove the call. `WithOpenApi` is obsolete in .NET 10; `AddOpenApi()` and `MapOpenApi()` generate the document without it. Use `WithSummary`, `WithDescription`, `WithTags`, `WithName` for operation details.

## Sources

- [Generate OpenAPI documents](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/openapi/aspnetcore-openapi?view=aspnetcore-10.0) (default name `v1`, `/openapi/{documentName}.json`, YAML route, no UI included)
- [What's new in ASP.NET Core 10](https://learn.microsoft.com/en-us/aspnet/core/release-notes/aspnetcore-10.0?view=aspnetcore-10.0) (OpenAPI 3.1 default, `OpenApiVersion`, YAML, XML doc comments and lambdas, `Description` on `ProducesResponseType`)
- [Use .http files in Visual Studio 2022](https://learn.microsoft.com/en-us/aspnet/core/test/http-files?view=aspnetcore-10.0) (syntax, variables, environment files, `$processEnv`, `$dotenv`, request variables, VS 17.8+)
- [HTTP logging](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/http-logging/?view=aspnetcore-10.0) (performance and PII warnings, log category, default fields, header allowlist, `WithHttpLogging`)
- [LogLevel enum](https://learn.microsoft.com/en-us/dotnet/api/microsoft.extensions.logging.loglevel)
- [OpenAPI Specification v3.1.1](https://spec.openapis.org/oas/v3.1.1) (path parameters: `required` must be `true`)
- Price (2025), *C# 14 and .NET 10*, ch. 15: Swagger/OpenAPI/Swashbuckle pp. 730–731; template OpenAPI code pp. 735–737; `.http` files pp. 751–755; `$processEnv` p. 755; document name and JSON pp. 755–756; summaries and OpenAPI 3.1 pp. 756–757; YAML and XML comments pp. 757–758; Scalar pp. 758–759; HTTP logging pp. 760–762.
- Price (2025), *Tools and Skills for .NET 10*, ch. 6: tools for documenting services pp. 261–262; Swashbuckle warning p. 262; Swashbuckle methods table and `IncludeXmlComments` pp. 263–264; template code and `WithSummary`/`WithDescription`/`WithOpenApi` pp. 265–267. Ch. 5: `ExcludeFromDescription`, `WithName`, `Produces` pp. 213–215.
- Book (*Tools and Skills*) p. 262 says Swashbuckle "is no longer actively maintained". NuGet shows releases 10.3.0 (Oct 2026), 11.0.0 and 11.0.1 (Nov 2026).
- Book p. 756 shows `days` with `"type":"integer"`. .NET 10 writes `"type":["integer","string"]` plus a `pattern` (run above).
- All C# snippets run on .NET 10 (SDK 10.0.115, ASP.NET Core 10.0.15), Linux, packages `Microsoft.AspNetCore.OpenApi` 10.0.15 and `Scalar.AspNetCore` 3.3.0. Scalar checked by its HTML (which document it loads), not in a browser. `OpenApi3_0` output from a separate run. `.http` examples not run. `WithName`, `Produces`, `ExcludeFromDescription` and the ASPDEPR002 warning from a separate run with `Microsoft.AspNetCore.OpenApi` 10.0.15; template contents from `dotnet new webapi` (SDK 10.0.115).
