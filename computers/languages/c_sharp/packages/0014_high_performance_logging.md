# High-Performance Logging: [LoggerMessage]

Compile-time logging source generation with `[LoggerMessage]`, and the analyzer rules that point you to it.

## Why

`LogInformation(string? message, params object?[] args)` costs something on every call, even when the level is off:

- a new `object[]` for the arguments,
- boxing of value types (`int`, `DateTime`).

`[LoggerMessage]` (namespace `Microsoft.Extensions.Logging`) makes a source generator write the logging method. The generated code (seen with `EmitCompilerGeneratedFiles=true`):

```csharp
private static readonly Action<ILogger, int, string, Exception?> __OrderPlacedCallback =
    LoggerMessage.Define<int, string>(LogLevel.Information, new EventId(1000, nameof(OrderPlaced)),
        "Order {OrderId} placed by {Customer}", new LogDefineOptions() { SkipEnabledCheck = true });

public static partial void OrderPlaced(this ILogger logger, int orderId, string customer)
{
    if (logger.IsEnabled(LogLevel.Information))
    {
        __OrderPlacedCallback(logger, orderId, customer, null);
    }
}
```

The template is parsed once, into a static delegate. Parameters are typed, so no `object[]`. Nothing runs past `IsEnabled` when the level is off. (Shortened: `global::` prefixes and attributes removed.)

Measured: 1000 calls at `Debug` while the minimum level is `Information` (so nothing is written):

```
1000 disabled calls: LogDebug 66,112 bytes, [LoggerMessage] 0 bytes
```

Measured with `GC.GetAllocatedBytesForCurrentThread()` around each loop. Microsoft's docs recommend source-generated logging over the `Log{Level}` extension methods for non-trivial apps.

## Declare logging methods

```csharp
#:package Microsoft.Extensions.Logging.Console@10.0.15
using Microsoft.Extensions.Logging;

using ILoggerFactory factory = LoggerFactory.Create(b => b.AddSimpleConsole(o => o.SingleLine = true));
ILogger<OrderService> logger = factory.CreateLogger<OrderService>();

logger.OrderPlaced(1042, "ALFKI");                 // extension method form
Log.StockChecked(logger, LogLevel.Warning, 31, 0); // level chosen at run time
new OrderService(logger).Ship(1042);               // instance method
try { throw new TimeoutException("Carrier API timed out"); }
catch (Exception ex) { logger.ShipFailed(ex, 1042); }

static partial class Log
{
    [LoggerMessage(EventId = 1000, Level = LogLevel.Information, Message = "Order {OrderId} placed by {Customer}")]
    public static partial void OrderPlaced(this ILogger logger, int orderId, string customer);

    [LoggerMessage(EventId = 1001, Message = "Stock for product {ProductId} is {Units}")]
    public static partial void StockChecked(ILogger logger, LogLevel level, int productId, int units);

    [LoggerMessage(EventId = 1002, Level = LogLevel.Error, Message = "Shipping order {OrderId} failed")]
    public static partial void ShipFailed(this ILogger logger, Exception ex, int orderId);
}

partial class OrderService(ILogger<OrderService> logger)
{
    public void Ship(int orderId) => LogShipped(orderId);

    [LoggerMessage(EventId = 1004, Level = LogLevel.Information, Message = "Order {OrderId} shipped")]
    private partial void LogShipped(int orderId); // logger comes from the primary constructor
}
```

```
info: OrderService[1000] Order 1042 placed by ALFKI
warn: OrderService[1001] Stock for product 31 is 0
info: OrderService[1004] Order 1042 shipped
fail: OrderService[1002] Shipping order 1042 failed System.TimeoutException: Carrier API timed out    at Program.<Main>$(String[] args) in .../gen.cs:line 10
```

The method is a **partial method**: you write the declaration, the generator writes the body.

| Form | Where the `ILogger` comes from |
|---|---|
| `static partial void M(ILogger logger, ...)` | Parameter |
| `static partial void M(this ILogger logger, ...)` | Parameter; callable as `logger.M(...)` (extension method) |
| `partial void M(...)` (instance) | An `ILogger` field of the class, or (.NET 9+) an `ILogger` primary constructor parameter. Field wins if both exist |

| Attribute property | Meaning |
|---|---|
| `EventId` | Event ID shown in `[...]` |
| `Level` | Log level. Omit it and add a `LogLevel` parameter to choose at run time |
| `Message` | Template. Placeholders match parameter names, case-insensitively (`{OrderId}` ↔ `orderId`) |
| `EventName` | Event name. Default: the method name |

Rules:

- Method and class must be `partial`. Method returns `void`.
- Method and parameter names must not start with `_`.
- The first `ILogger`, `LogLevel` and `Exception` parameters are special. They are not template placeholders.
- No `params`, `scoped`, `out`, or `ref struct` parameters.

## Generator diagnostics

The generator reports mistakes as compiler warnings:

```csharp
[LoggerMessage(EventId = 1, Level = LogLevel.Information, Message = "Order placed")]
public static partial void A(ILogger logger, int orderId);

[LoggerMessage(EventId = 2, Level = LogLevel.Error, Message = "Failed {Ex}")]
public static partial void B(ILogger logger, Exception ex);
```

```
warning SYSLIB1015: Argument 'orderId' is not referenced from the logging message
warning SYSLIB1013: Don't include a template for ex in the logging message since it is implicitly taken care of
```

An argument without a placeholder is still stored in the log state. Structured providers see it, the formatted text does not.

## Analyzer rules

Not on by default. Turn them on with `<AnalysisLevel>latest-recommended</AnalysisLevel>`. Output for `logger.LogInformation($"Order {id} placed");`:

```
warning CA1848: For improved performance, use the LoggerMessage delegates instead of calling 'LoggerExtensions.LogInformation(ILogger, string?, params object?[])'
warning CA1873: Evaluation of this argument may be expensive and unnecessary if logging is disabled
warning CA2254: The logging message template should not vary between calls to 'LoggerExtensions.LogInformation(ILogger, string?, params object?[])'
```

| Rule | Says |
|---|---|
| CA1848 | Use `[LoggerMessage]` (or `LoggerMessage.Define`) instead of `Log{Level}` |
| CA2254 | The template should be a constant. Interpolated strings break structured logging |
| CA1873 | An argument is computed even when the level is off |

## `LoggerMessage.Define`

The older, manual way. You call `LoggerMessage.Define<T1, ...>` yourself and keep the delegate in a static field, as the generated code above does. It takes at most six parameters and cannot choose the level at run time. Prefer `[LoggerMessage]`.

## Questions

> [!question]
> What does a `LogDebug("... {Id}", id)` call cost when `Debug` is disabled?

> [!answer]-
> It still allocates the `params object[]` array and boxes value types. 1000 such calls allocated 66,112 bytes. The `[LoggerMessage]` method allocated 0 bytes.

> [!question]
> What must a `[LoggerMessage]` method look like?

> [!answer]-
> `partial`, in a `partial` class, returning `void`. Static methods take the `ILogger` as a parameter; instance methods use an `ILogger` field or primary constructor parameter.

> [!question]
> How do you choose the log level at run time with `[LoggerMessage]`?

> [!answer]-
> Leave `Level` out of the attribute and add a `LogLevel` parameter to the method.

> [!question]
> You put `{Ex}` in the template for an `Exception` parameter. What happens?

> [!answer]-
> Warning SYSLIB1013. The exception is handled implicitly, so it needs no placeholder.

> [!question]
> Which analyzer rule flags `logger.LogInformation($"Order {id}")`, and why?

> [!answer]-
> CA2254: the template varies between calls, so structured logging loses the fields. CA1848 and CA1873 also fire with `latest-recommended`.

## Sources

- [Compile-time logging source generation](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/source-generation) (partial methods, static/extension/instance forms, primary constructor .NET 9+, dynamic level, constraints, special first `ILogger`/`LogLevel`/`Exception`, case-insensitive names, SYSLIB1015, benefits over `LoggerMessage.Define`)
- [Logging in C# and .NET](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/overview) (source generation recommended over `Log{Level}`)
- [SYSLIB1013](https://learn.microsoft.com/dotnet/fundamentals/syslib-diagnostics/syslib1013), [CA1848](https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1848), [CA1873](https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca1873), [CA2254](https://learn.microsoft.com/dotnet/fundamentals/code-analysis/quality-rules/ca2254)
- Price (2025), *Tools and Skills for .NET 10*, ch. 5: "Good practice" on message templates and string allocations p. 210. The book does not cover `[LoggerMessage]`.
- The source-generation page says the exception-in-template warning is `SYSLIB0025`. The compiler reports `SYSLIB1013` (run above).
- All snippets run on .NET 10 (SDK 10.0.115), Linux x64, package `Microsoft.Extensions.Logging.Console` 10.0.15. Diagnostics from `dotnet build`. Allocation figure from one run.
