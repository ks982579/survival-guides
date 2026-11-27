# ASP.NET Core Middleware and Static Files

The request pipeline, why middleware order matters, and serving files from `wwwroot`.

## The pipeline

**Middleware** is a component in the app's request pipeline. Each one:

- Chooses whether to call the next middleware.
- Can do work before and after the next one.

Order in `Program.cs` = order on the way in. The response goes back through in reverse. The pipeline is the [Chain of Responsibility](../../../software_design/0002_design_patterns_catalog.md#behavioural) pattern.

```csharp
#:sdk Microsoft.NET.Sdk.Web

var app = WebApplication.CreateBuilder(args).Build();

app.Use(async (context, next) =>
{
    Console.WriteLine("A before");
    await next(context);
    Console.WriteLine("A after");
});

app.Use(async (context, next) =>
{
    if (context.Request.Path == "/blocked")
    {
        context.Response.StatusCode = 403; // short-circuit: next is never called
        return;
    }
    Console.WriteLine("B before");
    await next(context);
    Console.WriteLine("B after");
});

app.MapGet("/", () =>
{
    Console.WriteLine("endpoint");
    return "hi";
});

app.Run();
```

| Request | Console | Response |
|---|---|---|
| `GET /` | `A before`, `B before`, `endpoint`, `B after`, `A after` | `200 hi` |
| `GET /blocked` | `A before`, `A after` | `403` |

- **Short-circuiting**: a middleware does not call `next`. It is then a **terminal middleware**. Later middleware never runs.
- `app.Run(delegate)` adds terminal middleware. It gets no `next`. Anything added after it never runs.
- `app.Run()` with no arguments is different: it starts the server and blocks until it stops.
- Middleware is created once. Scoped services go in `InvokeAsync` parameters, not the constructor: [DI in ASP.NET Core](../packages/0009_dependency_injection.md#in-aspnet-core).

| Method | Adds |
|---|---|
| `app.Use(...)` | Middleware with `next` |
| `app.Run(...)` | Terminal middleware |
| `app.Map("/path", ...)` | A branch of the pipeline for paths that start with `/path` |
| `app.MapGet(...)`, `MapRazorComponents<App>()` | An **endpoint**, matched by routing |

## What `WebApplication` adds for you

| Added | When |
|---|---|
| `UseDeveloperExceptionPage` | First, in Development |
| `UseRouting` | Second, if you did not call it and endpoints exist |
| `UseAuthentication`, `UseAuthorization` | After routing, if those services are registered |
| Your middleware and endpoints | Here |
| `UseEndpoints` | Last, if endpoints exist |

So **route matching happens first**, before your middleware. Endpoints run at the end.

## Recommended order

```csharp
if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Error", createScopeForErrors: true);
    app.UseHsts();
}
app.UseHttpsRedirection();
// app.UseCors();            // before auth
// app.UseAuthentication();
// app.UseAuthorization();
app.UseAntiforgery();        // after auth
app.MapStaticAssets();
app.MapRazorComponents<App>();
app.Run();
```

Why the order matters:

| Middleware | Place it | Why |
|---|---|---|
| Exception handler | Early | It catches exceptions thrown by the middleware after it |
| `UseHttpsRedirection` | Before middleware that uses the URL | |
| `UseCors`, `UseAuthentication`, `UseAuthorization` | In that order | Required order |
| `UseAntiforgery` | After auth, before endpoints | Required. Without it, a Blazor page fails: `Endpoint / (/) contains anti-forgery metadata, but a middleware was not found that supports anti-forgery.` |
| Static files | Early | They short-circuit, so later middleware does no work for them |

## Static files

Static files live in `wwwroot` (the **web root**). Only files there can be requested. `wwwroot/site.css` → `/site.css`.

| API | What | Use |
|---|---|---|
| `app.MapStaticAssets()` (.NET 9+) | **Map Static Assets** endpoint conventions | Default in .NET 9+. Files known at build time |
| `app.UseStaticFiles()` | **Static file middleware** | Default documents, files outside `wwwroot`, files from disk or embedded resources, directory browsing |
| `app.UseDefaultFiles()` | Rewrites `/` to a **default document** | Does not serve the file. Something after it must |

`MapStaticAssets` at build time:

- Compresses assets: gzip in development, gzip and Brotli at publish. Publish writes `site.css.gz` and `site.css.br` next to `site.css`.
- **Fingerprints** each file: a SHA-256 hash of its content. The hash is the `ETag`, so the browser downloads a file again only when it changes.
- Works from a manifest made at build time. Rebuild after adding or changing files in `wwwroot`.

`UseStaticFiles` alone has no build-time compression and no fingerprinting.

```bash
curl -s -D - -o /dev/null -H "Accept-Encoding: gzip" http://localhost:5130/site.css
# Cache-Control: no-cache        (Development: caching turned off)
# Content-Encoding: gzip
# ETag: "dC58lWvG4DxbwuywsTANDyX8bfHy1Rnx2XAPKzV9Pwo="
curl -s -D - -o /dev/null http://localhost:5130/site.css
# ETag: "6RLG7fK/24f3pBRrHsrKMfhgd2De0cJH8DubdZqbNNc="
openssl dgst -sha256 -binary wwwroot/site.css | base64
# 6RLG7fK/24f3pBRrHsrKMfhgd2De0cJH8DubdZqbNNc=
```

The uncompressed `ETag` is the SHA-256 of the file. The gzip response has a different `ETag`.

### Default documents

`UseDefaultFiles` looks for, in order: `default.htm`, `default.html`, `index.htm`, `index.html`.

`wwwroot/index.html` exists. No endpoint maps `/`. Results:

| Pipeline | `GET /` | `GET /index.html` |
|---|---|---|
| `UseStaticFiles(); UseDefaultFiles();` | 404 | 200 |
| `UseDefaultFiles(); UseStaticFiles();` | 200 | 200 |
| `UseDefaultFiles(); MapStaticAssets();` | **404** | 200 |
| `UseDefaultFiles(); UseStaticFiles(); MapStaticAssets();` | 200 | 200 |

- `UseDefaultFiles` must come before the middleware that serves the file.
- With `MapStaticAssets` alone, `/` is a 404 even in the right order. Routing matched the request before `UseDefaultFiles` rewrote it. Add `UseStaticFiles()` after `UseDefaultFiles()`.
- An endpoint for `/` (e.g. a Blazor page with `@page "/"`) wins over `index.html`, even with `UseDefaultFiles(); UseStaticFiles();`.

## Questions

> [!question]
> Middleware A, then B, then an endpoint. In what order do their "before" and "after" parts run?

> [!answer]-
> A before, B before, endpoint, B after, A after. The response goes back through in reverse order.

> [!question]
> What is short-circuiting?

> [!answer]-
> A middleware does not call `next`. Later middleware never runs. That middleware is a terminal middleware.

> [!question]
> What is the difference between `app.Run(context => ...)` and `app.Run()`?

> [!answer]-
> `app.Run(delegate)` adds terminal middleware (no `next`). `app.Run()` starts the server and blocks until it stops.

> [!question]
> A Blazor page returns 500: "contains anti-forgery metadata, but a middleware was not found". Fix?

> [!answer]-
> Add `app.UseAntiforgery()`, after `UseAuthentication`/`UseAuthorization` and before the endpoints.

> [!question]
> `app.UseDefaultFiles(); app.MapStaticAssets();`, and `wwwroot/index.html` exists. What does `GET /` return, and why?

> [!answer]-
> 404. Routing runs first and finds no endpoint for `/`. `UseDefaultFiles` only rewrites the URL; it serves nothing. Add `app.UseStaticFiles()` after it.

> [!question]
> Name two things `MapStaticAssets` does that `UseStaticFiles` does not.

> [!answer]-
> Build-time compression (gzip, plus Brotli at publish) and fingerprinting: a SHA-256 hash of the content, used as the `ETag`.

## Sources

- [ASP.NET Core middleware](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/middleware/?view=aspnetcore-10.0) (pipeline, `Use`/`Run`/`Map`, short-circuit, terminal middleware, middleware added by `WebApplication`, recommended order, Blazor Web App pipeline)
- [Static files](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/static-files?view=aspnetcore-10.0) (web root, Map Static Assets vs static file middleware, compression, ETag, default documents, the 404 with `UseDefaultFiles` + `MapStaticAssets`, development caching)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 13: middleware p. 650; static files and `UseDefaultFiles` order pp. 661–665; `MapStaticAssets` pp. 664–668.
- Run on .NET SDK 10.0.115, Linux. The console order, status codes, the four-pipeline table, headers, and the antiforgery error are real output from `curl` against the running apps. `.gz`/`.br` files seen in `dotnet publish` output.
