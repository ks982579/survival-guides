# Calling Web Services: HttpClient and CORS

Calling a web service from .NET with `HttpClient` and `IHttpClientFactory`, the JSON helper methods, and CORS for browser clients.

## Why not `new HttpClient()` per request

Each `HttpClient` that owns its handler has its own connection pool. Disposing it closes its connections. A closed TCP connection stays in `TIME-WAIT` on the client for a while, holding a local port. At a high request rate the OS can run out of ports (**port exhaustion**).

```csharp
// Count TCP connections to the service after 100 requests, two ways.
for (int i = 0; i < 100; i++)
{
    using HttpClient perRequest = new() { BaseAddress = new Uri("http://localhost:5306/") };
    await perRequest.GetStringAsync("customers");
}
Console.WriteLine("new HttpClient per request done");
Console.ReadLine(); // wait so the shell can count sockets

HttpClient shared = new() { BaseAddress = new Uri("http://localhost:5306/") };
for (int i = 0; i < 100; i++) await shared.GetStringAsync("customers");
Console.WriteLine("shared HttpClient done");
Console.ReadLine();
```

`ss -tan` on port 5306, starting from 0 `TIME-WAIT`:

```
after 100 x new HttpClient:                  100 TIME-WAIT
after 100 more with one shared HttpClient:   100 TIME-WAIT, 2 ESTAB (one connection, both ends)
```

`HttpClient` implements `IDisposable`, but a `using` per request is the bug. The book's rule: one instance per endpoint (base address) for the life of the app.

A long-lived client has its own problem: it resolves DNS only when it opens a connection. It does not see DNS changes.

| Approach | Port exhaustion | DNS changes |
|---|---|---|
| `new HttpClient()` per request, disposed | Yes | Fine |
| One `static`/singleton `HttpClient` | Fine | Missed, unless `SocketsHttpHandler.PooledConnectionLifetime` is set |
| `IHttpClientFactory.CreateClient()` per use (short-lived) | Fine: the factory pools and reuses handlers | Fine: handlers are recycled, default every 2 minutes |

Long-lived client with DNS refresh:

```csharp
HttpClient sharedClient = new(new SocketsHttpHandler
{
    PooledConnectionLifetime = TimeSpan.FromMinutes(2),
});
```

Disposing a factory-created `HttpClient` is fine. It does not dispose the pooled handler.

## `IHttpClientFactory`: named and typed clients

`IHttpClientFactory` (namespace `System.Net.Http`) is registered by `services.AddHttpClient(...)`. ASP.NET Core apps already have it. Console apps add the `Microsoft.Extensions.Http` package.

```csharp
#:package Microsoft.Extensions.Http@10.0.15
#:property PublishAot=false
using System.Net.Http.Json;
using Microsoft.Extensions.DependencyInjection;

ServiceCollection services = new();
services.AddHttpClient("Northwind", client =>
    client.BaseAddress = new Uri("http://localhost:5306/"));
services.AddHttpClient<CustomersClient>(client =>
    client.BaseAddress = new Uri("http://localhost:5306/"));
ServiceProvider provider = services.BuildServiceProvider();

// Named client
IHttpClientFactory factory = provider.GetRequiredService<IHttpClientFactory>();
HttpClient http = factory.CreateClient("Northwind");
Customer[]? all = await http.GetFromJsonAsync<Customer[]>("customers");
Console.WriteLine(all?.Length);   // 1
Console.WriteLine(all?[0]);       // Customer { CustomerId = ALFKI, CompanyName = Alfreds Futterkiste, Country = Germany }

HttpResponseMessage created = await http.PostAsJsonAsync("customers", new Customer("ABCXY", "ABC Corp", "USA"));
Console.WriteLine($"{(int)created.StatusCode} {created.Headers.Location}"); // 201 /customers/ABCXY
HttpResponseMessage again = await http.PostAsJsonAsync("customers", new Customer("ABCXY", "ABC Corp", "USA"));
Console.WriteLine($"{(int)again.StatusCode} {again.IsSuccessStatusCode}");  // 409 False

try { await http.GetFromJsonAsync<Customer>("customers/NOPE1"); }
catch (HttpRequestException ex) { Console.WriteLine($"{ex.StatusCode}: {ex.Message}"); }
// NotFound: Response status code does not indicate success: 404 (Not Found).

// Typed client
CustomersClient typed = provider.GetRequiredService<CustomersClient>();
Console.WriteLine((await typed.GetAsync("abcxy"))?.CompanyName); // ABC Corp

public record Customer(string CustomerId, string CompanyName, string Country);

public class CustomersClient(HttpClient http)
{
    public Task<Customer?> GetAsync(string id) => http.GetFromJsonAsync<Customer>($"customers/{id}");
}
```

The service is a Minimal API on port 5306 with `GET /customers`, `GET /customers/{id}` (`200` or `404`), and `POST /customers` (`201`, or `409 Conflict` for a duplicate ID).

| Pattern | Register | Use | Good for |
|---|---|---|---|
| Basic | `AddHttpClient()` | `factory.CreateClient()` | Replacing `new HttpClient()` in old code |
| **Named client** | `AddHttpClient("name", c => ...)` | `factory.CreateClient("name")` | Several differently configured clients |
| **Typed client** | `AddHttpClient<TClient>(c => ...)` | Inject `TClient` | One class per remote API, no string keys |
| Generated client | e.g. Refit `AddRefitClient<IApi>()` | Inject the interface | Declare the API as an interface |

- `CreateClient` returns a new `HttpClient` each call and runs the configuration action.
- A typed client needs a constructor that takes `HttpClient`. It is registered as **transient**. Do not also register it separately: the later registration wins.
- Do not keep a typed client in a singleton. It is then long-lived and misses DNS changes. In a singleton, inject `IHttpClientFactory` and call `CreateClient` when needed.
- `IHttpClientFactory` pools handlers, so cookies can leak between unrelated callers. If the app needs cookies, Microsoft advises not using the factory.

File-based app: without `PublishAot=false`, `GetFromJsonAsync` throws the same "Reflection-based serialization has been disabled" `InvalidOperationException` as in [general info](../0000_general_info.md#running-the-examples).

## JSON helper methods

Extension methods on `HttpClient` in `System.Net.Http.Json` (.NET 5+). They use `JsonSerializerDefaults.Web`: camelCase, case-insensitive. That is why the server's `customerId` fills the client's `CustomerId` above. See [JSON serialization](../standard_library/0009_json_serialization.md).

| Method | Returns | Non-success status |
|---|---|---|
| `GetFromJsonAsync<T>(uri)` | `T?` | Throws `HttpRequestException`. `ex.StatusCode` holds the code |
| `PostAsJsonAsync(uri, value)` | `HttpResponseMessage` | Does not throw. Check `IsSuccessStatusCode` or call `EnsureSuccessStatusCode()` |

A relative URI (`"customers"`) is combined with `BaseAddress`.

The book's Blazor WebAssembly client registers `builder.Services.AddScoped(sp => new HttpClient { BaseAddress = new Uri("https://localhost:5151/") })` (p. 763) and injects `HttpClient`. That is the Blazor WebAssembly template's registration, not `IHttpClientFactory`, although p. 762 says the factory is "the technique we will use".

## CORS

Browsers apply the **same-origin policy**: a page's script cannot read responses from a different origin. Origin = scheme + host + port, so `https://localhost:5152` and `https://localhost:5151` differ. **Cross-Origin Resource Sharing (CORS)** lets the server tell the browser which other origins may read its responses.

- CORS relaxes security. It is not a security feature. The browser enforces it. The server still runs the request and answers.
- Non-browser clients (`HttpClient`, curl) ignore CORS.

Book's policy (pp. 763–764):

```csharp
builder.Services.AddCors(options =>
{
    options.AddPolicy(name: "allowWasmClient", policy =>
    {
        policy.WithOrigins("https://localhost:5152", "http://localhost:5153");
    });
});
var app = builder.Build();
app.UseCors("allowWasmClient");
```

```
GET /customers  Origin: http://localhost:5153  -> 200  Access-Control-Allow-Origin: http://localhost:5153
GET /customers  Origin: http://evil.example    -> 200  (no Access-Control-* header; the browser hides the response)

OPTIONS /customers  Origin: http://localhost:5153
  Access-Control-Request-Method: POST
  Access-Control-Request-Headers: content-type
-> 204  Access-Control-Allow-Origin: http://localhost:5153
        (no Access-Control-Allow-Methods, no Access-Control-Allow-Headers)
```

The `OPTIONS` request is a **preflight**. The browser sends it first unless the request is "simple": method `GET`, `HEAD`, or `POST`, no custom headers, and `Content-Type` only `application/x-www-form-urlencoded`, `multipart/form-data`, or `text/plain`. A JSON `POST` (`Content-Type: application/json`) is not simple.

With `WithOrigins` alone, the preflight answer does not allow `content-type`. So the browser blocks a JSON `POST` from the Blazor client, for example in the book's exercise 15.2 (create customers). Allow headers and methods:

```csharp
policy.WithOrigins("https://localhost:5152", "http://localhost:5153").AllowAnyHeader().AllowAnyMethod();
```

```
OPTIONS (same preflight) -> 204  Access-Control-Allow-Headers: content-type
                                 Access-Control-Allow-Methods: POST
                                 Access-Control-Allow-Origin: http://localhost:5153
```

- No trailing `/` in an origin. `"https://localhost:5152/"` never matches.
- `AllowAnyOrigin` together with `AllowCredentials` is insecure. The CORS service returns an invalid CORS response for that combination.
- Order: `UseCors` goes after `UseRouting` (if called) and before `UseAuthorization`. See [recommended order](0001_middleware_and_static_files.md#recommended-order).
- Per endpoint instead of global: `.RequireCors("policyName")`.

## Questions

> [!question]
> `HttpClient` implements `IDisposable`. Why not wrap each use in `using`?

> [!answer]-
> Each disposed client closes its connections, which then sit in `TIME-WAIT` holding ports. 100 requests made 100 `TIME-WAIT` sockets. Under load this exhausts ports. Reuse one client, or use `IHttpClientFactory`.

> [!question]
> What problem does a single long-lived `HttpClient` have, and how do you fix it?

> [!answer]-
> It resolves DNS only when it opens a connection, so it misses DNS changes. Set `SocketsHttpHandler.PooledConnectionLifetime`, or use `IHttpClientFactory`, which recycles handlers (default every 2 minutes).

> [!question]
> Named client vs typed client: how is each registered and obtained?

> [!answer]-
> Named: `AddHttpClient("name", ...)`, then `factory.CreateClient("name")`. Typed: `AddHttpClient<TClient>(...)`, then inject `TClient`, whose constructor takes an `HttpClient`.

> [!question]
> Why not inject a typed client into a singleton?

> [!answer]-
> Typed clients are transient and meant to be short-lived. Held by a singleton, the client lives forever and misses DNS changes. Inject `IHttpClientFactory` instead.

> [!question]
> `GetFromJsonAsync<T>` gets a `404`. `PostAsJsonAsync` gets a `409`. What does each do?

> [!answer]-
> `GetFromJsonAsync` throws `HttpRequestException` (`StatusCode` = `NotFound`). `PostAsJsonAsync` returns the `HttpResponseMessage` without throwing; check `IsSuccessStatusCode`.

> [!question]
> A request from a disallowed origin reaches an API with CORS configured. Does the server reject it?

> [!answer]-
> No. The server runs it and answers `200`, without `Access-Control-Allow-Origin`. The browser then hides the response from the page. CORS is enforced by the browser.

> [!question]
> The policy is `WithOrigins("https://localhost:5152")` only. GET from the Blazor client works, JSON POST fails. Why?

> [!answer]-
> A JSON POST is not a simple request, so the browser sends a preflight. The preflight answer has no `Access-Control-Allow-Headers: content-type`, so the browser blocks the POST. Add `AllowAnyHeader()` (or `WithHeaders("content-type")`) and `AllowAnyMethod()`.

## Sources

- [HttpClient guidelines for .NET](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines) (connection pool per handler, TIME-WAIT and port exhaustion, DNS, `PooledConnectionLifetime`, recommended use, cookies warning)
- [Use the IHttpClientFactory](https://learn.microsoft.com/en-us/dotnet/core/extensions/httpclient-factory) (`Microsoft.Extensions.Http`, basic/named/typed/generated, `CreateClient` returns a new instance, typed clients transient, handler lifetime 2 minutes, disposing factory clients is fine, avoid typed clients in singletons)
- [Make HTTP requests using IHttpClientFactory in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/http-requests?view=aspnetcore-10.0)
- [HttpClientJsonExtensions.GetFromJsonAsync](https://learn.microsoft.com/en-us/dotnet/api/system.net.http.json.httpclientjsonextensions.getfromjsonasync?view=net-10.0) (uses `JsonSerializerDefaults.Web`)
- [Enable CORS in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/security/cors?view=aspnetcore-10.0) (same origin, "not a security feature", browser enforces, preflight conditions, `AllowAnyHeader`/`AllowAnyMethod`, trailing slash, `AllowAnyOrigin` + `AllowCredentials`, `UseCors` order, `RequireCors`)
- Price (2025), *C# 14 and .NET 10*, ch. 15: `HttpClient` and `HttpClientFactory` p. 762; Blazor WASM client and `AddScoped(new HttpClient)` p. 763; CORS policy pp. 763–764; `GetFromJsonAsync` and `System.Net.Http.Json` pp. 764–766; exercise 15.2 p. 771.
- Socket counts measured with `ss -tan` on Linux. Client snippet run against a Minimal API service on .NET 10 (SDK 10.0.115, ASP.NET Core 10.0.15), package `Microsoft.Extensions.Http` 10.0.15. CORS responses captured with curl.
