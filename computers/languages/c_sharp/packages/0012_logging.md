# Logging with ILogger

`ILogger` from `Microsoft.Extensions.Logging`: packages, levels, categories, message templates and scopes. Filters and formatters: [logging configuration](0013_logging_configuration.md).

## Packages

`ILogger` is an abstraction. **Providers** decide where logs go. Swap providers without changing the logging calls.

| Package | Contains |
|---|---|
| `Microsoft.Extensions.Logging.Abstractions` | `ILogger`, `ILogger<T>`, `ILoggerFactory`, `LogLevel` |
| `Microsoft.Extensions.Logging` | `LoggerFactory`, filtering, default implementations |
| `Microsoft.Extensions.Logging.Console` | Console provider. Pulls in the two above |
| `Microsoft.Extensions.Logging.Debug` | Debug provider: `System.Diagnostics.Debug.WriteLine`, only with a debugger attached |

- ASP.NET Core apps (`Microsoft.NET.Sdk.Web`) have all of these. Console apps add `Microsoft.Extensions.Logging.Console`.
- `Host.CreateApplicationBuilder` (Generic Host, package `Microsoft.Extensions.Hosting`) adds the Console, Debug, EventSource and EventLog (Windows only) providers. `builder.Logging.ClearProviders()` removes them.
- Third-party providers (Serilog, NLog, log4net) plug in the same way: add the package, call its `Add...` method on the logging builder.

## First log

```csharp
#:package Microsoft.Extensions.Logging.Console@10.0.15
using Microsoft.Extensions.Logging;

using ILoggerFactory factory = LoggerFactory.Create(builder => builder.AddConsole());
ILogger logger = factory.CreateLogger<Program>();

logger.LogInformation("Logging is {Description}", "cool!");
logger.LogWarning("Product ID: {ProductId}, Product Name: {ProductName}", 1, "Chai");
logger.LogDebug("Not shown: below the default minimum level");
logger.LogError(new EventId(4000, "NotFound"), "Product {Id} not found", 99);
try { throw new InvalidOperationException("Boom"); }
catch (Exception ex) { logger.LogError(ex, "Failed to save {Id}", 7); }
```

```
info: Program[0]
      Logging is cool!
warn: Program[0]
      Product ID: 1, Product Name: Chai
fail: Program[4000]
      Product 99 not found
fail: Program[0]
      Failed to save 7
      System.InvalidOperationException: Boom
         at Program.<Main>$(String[] args) in .../first.cs:line 11
```

- `Program` is the **category**. `[0]`, `[4000]` is the **event ID**.
- The `LogDebug` line is missing: the default minimum level is `Information`.
- The exception goes first, before the template. The provider prints it after the message.
- With DI or a host, inject `ILogger<T>` instead of creating a factory.

## Log levels

| `LogLevel` | Value | Method | Console prefix | Use for |
|---|---|---|---|---|
| `Trace` | 0 | `LogTrace` | `trce` | Most detail. May hold sensitive data. Off in production |
| `Debug` | 1 | `LogDebug` | `dbug` | Development and debugging |
| `Information` | 2 | `LogInformation` | `info` | General flow of the app |
| `Warning` | 3 | `LogWarning` | `warn` | Unexpected, but the app goes on |
| `Error` | 4 | `LogError` | `fail` | Current operation failed |
| `Critical` | 5 | `LogCritical` | `crit` | Needs immediate attention: data loss, disk full |
| `None` | 6 | none | | Turns logging off for a category |

A minimum level of `Warning` logs `Warning`, `Error` and `Critical`.

## Categories

- `ILogger<T>` and `CreateLogger<T>()` use the full type name of `T` as the category, e.g. `Shop.Orders.OrderService`.
- `CreateLogger("Any.String")` sets the category by hand.
- Filter rules match categories by **prefix**. A rule for `Shop.Orders` also covers `Shop.Orders.OrderService`. See [logging configuration](0013_logging_configuration.md).

## Message templates

The first string is a **message template**, not a message. The parameter is named `message`, but placeholders in `{}` are filled from the remaining arguments.

```csharp
logger.LogInformation("Parameter values: {P2}, {P1}", "param1", "param2");      // Parameter values: param1, param2
logger.LogInformation("Price {Price:N2} on {Date:yyyy-MM-dd}", 18.5m, new DateTime(2026, 1, 2)); // Price 18.50 on 2026-01-02
logger.LogInformation("{{Number}}: {Number}", 3);                             // {Number}: 3
```

- Placeholders are filled **by position**, not by name.
- Format strings work after `:`. `{{` and `}}` escape braces.
- Use names (`{OrderId}`), not numbers (`{0}`).

### Structured logging: template vs interpolation

A provider gets the template and each value separately. It can store the values as fields to query later. An interpolated string loses that.

```csharp
#:package Microsoft.Extensions.Logging.Console@10.0.15
using Microsoft.Extensions.Logging;

using ILoggerFactory factory = LoggerFactory.Create(b => b.AddJsonConsole());
ILogger logger = factory.CreateLogger("Shop");
int orderId = 1042;
logger.LogInformation("Order {OrderId} placed", orderId);
logger.LogInformation($"Order {orderId} placed");
```

```
{"EventId":0,"LogLevel":"Information","Category":"Shop","Message":"Order 1042 placed","State":{"OrderId":1042,"{OriginalFormat}":"Order {OrderId} placed"}}
{"EventId":0,"LogLevel":"Information","Category":"Shop","Message":"Order 1042 placed","State":{"{OriginalFormat}":"Order 1042 placed"}}
```

The interpolated call has no `OrderId` field. It also builds a new string on every call, even when the level is off. Keep a small set of constant templates. See [high-performance logging](0014_high_performance_logging.md).

## Scopes

`BeginScope` attaches data to every log written until the scope is disposed. Use it for a request or transaction ID.

```csharp
using (logger.BeginScope("Order {OrderId}", 1042))
{
    logger.LogInformation("Order placed by {Customer}", "ALFKI");
}
```

The console provider shows scopes only when `IncludeScopes` is on. See [logging configuration](0013_logging_configuration.md).

## HTTP request logging

ASP.NET Core's HTTP logging middleware logs requests and responses through `ILogger`. See [HTTP logging](../asp_net_core/0005_openapi_scalar_and_http_files.md#http-logging).

## Questions

> [!question]
> What is the default minimum log level when nothing is configured?

> [!answer]-
> `Information`. `Trace` and `Debug` messages are dropped.

> [!question]
> `logger.LogInformation("{P2}, {P1}", "a", "b")`. What is logged?

> [!answer]-
> `a, b`. Placeholders are filled by position, not by name.

> [!question]
> Why use `"Order {OrderId} placed", id` instead of `$"Order {id} placed"`?

> [!answer]-
> The template keeps `OrderId` as a separate field that structured providers can store and query. The interpolated string is plain text, and it builds a new string on every call, even when the level is off.

## Sources

- [Logging in C# and .NET](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/overview) (packages, levels and values, default `Information`, categories, event IDs, message templates by position, format and escaping, scopes)
- [Logging providers](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/providers) (providers added by `CreateApplicationBuilder`, Debug provider only with debugger, third-party providers)
- [Code analysis rule CA2254](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca2254)
- Price (2025), *Tools and Skills for .NET 10*, ch. 5: strategies p. 206; `ILogger` overview pp. 207–208; packages table p. 209; `LoggerApp` and message templates pp. 209–211.
- Book p. 206 calls Serilog a "centralized logging system". Serilog is a logging library that sends logs to sinks; the central store is the sink's target (e.g. Elasticsearch).
- All snippets run on .NET 10 (SDK 10.0.115), Linux x64, package `Microsoft.Extensions.Logging.Console` 10.0.15. `{Price:N2}` is used instead of `:C`: file-based apps print `¤` as the currency symbol.
