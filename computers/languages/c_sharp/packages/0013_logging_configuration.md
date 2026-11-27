# Logging Configuration: Filters and Formatters

Setting minimum levels per category and provider, in code or in `appsettings.json`, and choosing a console formatter. Basics: [logging](0012_logging.md).

## In code

```csharp
#:package Microsoft.Extensions.Logging.Console@10.0.15
using Microsoft.Extensions.Logging;

using ILoggerFactory factory = LoggerFactory.Create(builder =>
{
    builder.SetMinimumLevel(LogLevel.Debug);
    builder.AddFilter("Noisy", LogLevel.Warning);
    builder.AddSimpleConsole(o =>
    {
        o.IncludeScopes = true;
        o.SingleLine = true;
        o.TimestampFormat = "HH:mm:ss.fff ";
        o.UseUtcTimestamp = true;
    });
});
ILogger logger = factory.CreateLogger("Shop.Orders");
ILogger noisy = factory.CreateLogger("Noisy.Library");

using (logger.BeginScope("Order {OrderId}", 1042))
{
    logger.LogDebug("Checking stock for {ProductId}", 31);
    logger.LogInformation("Order placed by {Customer}", "ALFKI");
}
noisy.LogInformation("Filtered out: Noisy is at Warning");
noisy.LogWarning("Shown: Warning passes the Noisy filter");
```

```
13:23:04.497 dbug: Shop.Orders[0] => Order 1042 Checking stock for 31
13:23:04.502 info: Shop.Orders[0] => Order 1042 Order placed by ALFKI
13:23:04.503 warn: Noisy.Library[0] Shown: Warning passes the Noisy filter
```

Without `SingleLine`, each entry takes two or three lines: header, `=> Order 1042`, message.

| Console formatter | Register with | Config name | Output |
|---|---|---|---|
| Simple (default) | `AddSimpleConsole` | `simple` | Text, colours, optional single line |
| Systemd | `AddSystemdConsole` | `systemd` | One line, no colours, syslog levels. For containers |
| JSON | `AddJsonConsole` | `json` | One JSON object per entry, with `State` and `Scopes` |

## In `appsettings.json`

Hosts (`Host.CreateApplicationBuilder`, `WebApplication.CreateBuilder`) read the `Logging` section. A change needs no rebuild.

```json
{
  "Logging": {
    "LogLevel": {
      "Default": "Information",
      "Microsoft": "Warning",
      "Shop.Orders": "Debug"
    },
    "Console": {
      "FormatterName": "simple",
      "FormatterOptions": {
        "IncludeScopes": true,
        "TimestampFormat": "yyyy-MM-dd HH:mm:ss.fff ",
        "UseUtcTimestamp": true
      }
    }
  }
}
```

```csharp
#:package Microsoft.Extensions.Hosting@10.0.15
#:property PublishAot=false
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Shop.Orders;

HostApplicationBuilder builder = Host.CreateApplicationBuilder(args); // reads appsettings.json
builder.Services.AddSingleton<OrderService>();
using IHost host = builder.Build();

host.Services.GetRequiredService<OrderService>().Place(1042);
ILogger other = host.Services.GetRequiredService<ILoggerFactory>().CreateLogger("Other");
other.LogDebug("Not shown: Default is Information");
other.LogInformation("Shown");

namespace Shop.Orders
{
    public class OrderService(ILogger<OrderService> logger)
    {
        public void Place(int id)
        {
            using IDisposable? scope = logger.BeginScope("Order {OrderId}", id);
            logger.LogDebug("Category {Category}: Debug shown, rule Shop.Orders matches by prefix",
                typeof(OrderService).FullName);
        }
    }
}
```

```
2026-11-27 13:23:33.849 dbug: Shop.Orders.OrderService[0]
      => Order 1042
      Category Shop.Orders.OrderService: Debug shown, rule Shop.Orders matches by prefix
2026-11-27 13:23:33.856 info: Other[0]
      Shown
```

| Key | Effect |
|---|---|
| `Logging:LogLevel:Default` | Minimum level for categories with no rule |
| `Logging:LogLevel:<prefix>` | Minimum level for categories starting with `<prefix>`. Longest match wins |
| `Logging:<Provider>:LogLevel:...` | Same, for one provider only (`Console`, `Debug`, `EventSource`, `EventLog`). Overrides `Logging:LogLevel` |
| No level set anywhere | `Information` |

- Environment variables work too: `Logging__LogLevel__Microsoft=Information`. `__` stands for `:`.
- Book's `appsettings.json` (pp. 207–208) puts `"IncludeScopes": true` directly under `Console`, next to `FormatterOptions`. Run on .NET 10: scopes are **not** shown. Inside `FormatterOptions` they are. On its own, without `FormatterOptions`, the top-level `Console:IncludeScopes` works.

## Questions

> [!question]
> A category is `Shop.Orders.OrderService`. Rules exist for `Shop` (Warning) and `Shop.Orders` (Debug). Which applies?

> [!answer]-
> `Shop.Orders`: the longest matching prefix wins. `Debug` and above are logged.

> [!question]
> `appsettings.json` has `Console:IncludeScopes = true` and a `Console:FormatterOptions` section. Scopes do not appear. Why?

> [!answer]-
> With `FormatterOptions` present, the formatter reads `IncludeScopes` from `FormatterOptions`. Move it there.

> [!question]
> Which console formatter writes one JSON object per log entry?

> [!answer]-
> The JSON formatter: `AddJsonConsole()`, or `"FormatterName": "json"`.

## Sources

- [Logging in C# and .NET](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/overview) (configuration keys, provider aliases, provider overrides, filter rule algorithm: longest prefix, last rule wins; default `Information`; environment variables with `__`)
- [Console log formatting](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/console-log-formatter) (Simple, Systemd, Json; `FormatterName`, `FormatterOptions`, `IncludeScopes` inside `FormatterOptions`)
- Price (2025), *Tools and Skills for .NET 10*, ch. 5: `appsettings.json` example and explanation pp. 207–208; `AddFilter`, `AddConfiguration` comments p. 210.
- All snippets run on .NET 10 (SDK 10.0.115), Linux x64, packages `Microsoft.Extensions.Logging.Console` 10.0.15 and `Microsoft.Extensions.Hosting` 10.0.15. The `IncludeScopes` placement was tested three ways: book's layout (no scopes), inside `FormatterOptions` (scopes), top-level with no `FormatterOptions` (scopes).
