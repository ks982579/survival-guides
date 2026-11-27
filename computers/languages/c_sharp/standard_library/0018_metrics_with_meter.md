# Metrics: Meter, Counter and Histogram

Recording metrics with `System.Diagnostics.Metrics`, getting a `Meter` from DI with `IMeterFactory`, and watching metrics with `dotnet-counters`.

## Names

| Term | Meaning |
|---|---|
| **Metric** | A number measured over time: requests per second, error rate, queue length |
| **Alert** | A notification when a metric crosses a threshold, e.g. error rate > 5% |
| `Meter` | A named group of instruments. Factory for them |
| **Instrument** | One kind of measurement: `Counter<T>`, `Histogram<T>`, ... |
| **Measurement** | One value recorded on an instrument, with optional tags |

`System.Diagnostics.Metrics` is in the box for apps that target .NET 8+. No package needed. It is cross-platform and works with OpenTelemetry and `dotnet-counters`. Do not use `System.Diagnostics.PerformanceCounter`: an older API, Windows only (book p. 218).

## Instruments

| Create with | Record with | For | Tools usually show |
|---|---|---|---|
| `CreateCounter<T>` | `Add(n)`, `n` ≥ 0 | Things that only go up: requests, orders | Total, or rate |
| `CreateUpDownCounter<T>` | `Add(n)`, `n` may be negative | Things that go up and down: active carts, queue size | Current total |
| `CreateHistogram<T>` | `Record(v)` | Distributions: request duration, payload size | Percentiles |
| `CreateGauge<T>` (.NET 9+) | `Record(v)` | A current value you set | Last value |
| `CreateObservableCounter<T>`, `CreateObservableUpDownCounter<T>`, `CreateObservableGauge<T>` | Callback you pass at creation | Values you already keep in a variable | Value the callback returns |

`T` can be `byte`, `short`, `int`, `long`, `float`, `double` or `decimal`.

## Record and listen

```csharp
using System.Diagnostics.Metrics;

using Meter meter = new("Northwind.Shop", "1.0");
Counter<int> ordersPlaced = meter.CreateCounter<int>("northwind.orders.placed", unit: "{order}",
    description: "Number of orders placed.");
Histogram<double> orderDuration = meter.CreateHistogram<double>("northwind.order.duration", unit: "s");
UpDownCounter<int> activeCarts = meter.CreateUpDownCounter<int>("northwind.carts.active", unit: "{cart}");
int queueLength = 7;
meter.CreateObservableGauge("northwind.queue.length", () => queueLength);

ordersPlaced.Add(1); // nobody listens yet: measurement is dropped

using MeterListener listener = new();
listener.InstrumentPublished = (instrument, l) =>
{
    if (instrument.Meter.Name == "Northwind.Shop") l.EnableMeasurementEvents(instrument);
};
listener.SetMeasurementEventCallback<int>(Print);
listener.SetMeasurementEventCallback<double>(Print);
listener.Start();

ordersPlaced.Add(1, new KeyValuePair<string, object?>("customer.country", "Germany"));
orderDuration.Record(0.042);
activeCarts.Add(1);
activeCarts.Add(-1);
listener.RecordObservableInstruments(); // pull: calls the gauge callback

static void Print<T>(Instrument instrument, T value, ReadOnlySpan<KeyValuePair<string, object?>> tags, object? state)
{
    string tagText = tags.Length == 0 ? "" : " " + string.Join(",", tags.ToArray().Select(t => $"{t.Key}={t.Value}"));
    Console.WriteLine($"{instrument.GetType().Name,-20} {instrument.Name} = {value} {instrument.Unit}{tagText}");
}
```

```
Counter`1            northwind.orders.placed = 1 {order} customer.country=Germany
Histogram`1          northwind.order.duration = 0.042 s
UpDownCounter`1      northwind.carts.active = 1 {cart}
UpDownCounter`1      northwind.carts.active = -1 {cart}
ObservableGauge`1    northwind.queue.length = 7
```

- The first `Add(1)` is not printed. With no listener, a measurement is thrown away. `Add` costs under 10 ns then.
- Observable instruments are pulled: their callback runs only when a collector asks.
- `MeterListener` is low-level. Apps use OpenTelemetry (`AddMeter("Northwind.Shop")`) or `dotnet-counters`.
- **Tags** (OpenTelemetry: attributes) split a metric by dimension. Keep the number of tag-value combinations small (under about 1000 per instrument). A customer ID as a tag is too many.

Naming, from the OpenTelemetry conventions that Microsoft recommends:

| Thing | Convention | Example |
|---|---|---|
| Meter name | Dotted, unique; assembly or namespace name | `Northwind.Shop` |
| Instrument name | Lowercase, dotted, `_` between words | `northwind.orders.placed` |
| Unit | UCUM. `{...}` for a counted thing | `s`, `By`, `{request}` |
| Durations | Seconds, as `double` | `Record(0.042)` with unit `s` |

## `IMeterFactory` with DI

In DI apps, do not `new Meter(...)`. Inject `IMeterFactory` and call `Create`. Hosts register it (.NET 8+). Plain `ServiceCollection`: call `services.AddMetrics()`. The factory disposes its meters with the container, and keeps meters in different containers apart (useful in parallel tests).

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:property PublishAot=false
using System.Diagnostics;
using System.Diagnostics.Metrics;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<ShopMetrics>();
var app = builder.Build();

app.Use(async (context, next) =>
{
    long start = Stopwatch.GetTimestamp();
    await next(context);
    var metrics = context.RequestServices.GetRequiredService<ShopMetrics>();
    metrics.RecordRequest(Stopwatch.GetElapsedTime(start).TotalSeconds);
});
app.MapGet("/api/products", async () => { await Task.Delay(Random.Shared.Next(10, 60)); return "ok"; });
app.Run("http://localhost:5410");

public class ShopMetrics
{
    private readonly Counter<int> _requests;
    private readonly Histogram<double> _duration;

    public ShopMetrics(IMeterFactory meterFactory)
    {
        Meter meter = meterFactory.Create("Northwind.WebApi.Metrics", "1.0");
        _requests = meter.CreateCounter<int>("northwind.requests", unit: "{request}");
        _duration = meter.CreateHistogram<double>("northwind.request.duration", unit: "s");
    }

    public void RecordRequest(double seconds)
    {
        _requests.Add(1);
        _duration.Record(seconds);
    }
}
```

ASP.NET Core already publishes its own request metrics (meter `Microsoft.AspNetCore.Hosting`, e.g. `http.server.request.duration`). Custom metrics are for app-specific numbers.

## `dotnet-counters`

A .NET CLI tool that shows live metrics of a running process.

| Command | Does |
|---|---|
| `dnx dotnet-counters ...` | Run without installing (.NET 10 SDK+) |
| `dotnet tool install -g dotnet-counters` | Install as a global tool |
| `dotnet-counters ps` | List .NET processes and their IDs |
| `dotnet-counters monitor -n web --counters Northwind.WebApi.Metrics` | Watch one meter of process `web` (or `-p <PID>`) |
| `--counters System.Runtime[dotnet.gc.collections]` | One instrument of a meter |
| `dotnet-counters collect --format csv -p <PID>` | Write values to a file instead |

With no `--counters`, it shows `System.Runtime`. `dotnet-counters` must run as the same user as the app. GC and memory counters, and the other diagnostic tools: [memory and GC tools](../tooling/0005_memory_and_gc_tools.md).

Output while the app above served requests:

```
Press p to pause, r to resume, q to quit.
    Status: Running

Name                                                               Current Value
[Northwind.WebApi.Metrics]
    northwind.request.duration (s)
        Percentile
        ----------
        50                                                                 0.05
        95                                                                 0.052
        99                                                                 0.052
    northwind.requests ({request})                                         3
```

- A histogram shows as the 50th, 95th and 99th percentiles.
- The unit appears in brackets.
- The counter showed the running total: it rose 3, 6, 8, 11 ... 23 over 10 seconds.

## Questions

> [!question]
> Counter, UpDownCounter or Histogram: which for request duration, active carts, and orders placed?

> [!answer]-
> Histogram for duration, UpDownCounter for active carts, Counter for orders placed.

> [!question]
> You call `counter.Add(1)` before any tool listens. What happens to the value?

> [!answer]-
> It is dropped. Measurements are only aggregated while a listener (OpenTelemetry, `dotnet-counters`, a `MeterListener`) is enabled for the instrument.

> [!question]
> In an ASP.NET Core app, how should a class get its `Meter`?

> [!answer]-
> Inject `IMeterFactory` and call `meterFactory.Create("Name")`. The host registers `IMeterFactory` (.NET 8+) and disposes the meters with the container.

> [!question]
> Why not tag a metric with the customer ID?

> [!answer]-
> Each tag-value combination needs its own storage in the collector. Millions of customers means millions of combinations. Keep combinations under about 1000 per instrument.

> [!question]
> How do you watch meter `Northwind.WebApi.Metrics` in process `web` without installing a tool?

> [!answer]-
> `dnx dotnet-counters monitor -n web --counters Northwind.WebApi.Metrics`.

## Sources

- [Creating metrics](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/metrics-instrumentation) (older APIs `EventCounters` and `PerformanceCounter`, instrument types, allowed `T`, naming, units UCUM and seconds, `IMeterFactory`, `AddMetrics`, meter lifetime, tags and cardinality, `Add` < 10 ns when not collected, percentiles in `dotnet-counters`)
- [dotnet-counters](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/dotnet-counters) (`dnx`, install, `ps`, `monitor`, `collect`, `--counters` syntax, same user)
- [MeterListener](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.metrics.meterlistener); [Gauge<T>](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.metrics.gauge-1) (applies to .NET 9+)
- [ASP.NET Core built-in metrics](https://learn.microsoft.com/en-us/aspnet/core/metrics/built-in) (`Microsoft.AspNetCore.Hosting`, `http.server.request.duration`)
- Price (2025), *Tools and Skills for .NET 10*, ch. 5: metrics and alerts pp. 216–218; `Meter`, `Counter<T>`, `Histogram<T>`, `PerformanceCounter` warning p. 218; `IMeterFactory` p. 219; `MetricsService` and middleware pp. 219–222; `dotnet-counters` pp. 223–224.
- Book p. 219 adds `<PackageReference Include="System.Diagnostics.PerformanceCounter" />`, one page after warning not to use that API. The code only uses `System.Diagnostics.Metrics`, which needs no package. The web app above builds without it.
- Book p. 220 uses unit `"ms"` and names like `request_count`. Microsoft's guidance: seconds as `double`, lowercase dotted names.
- Book pp. 223–224 finds the PID in Task Manager. `dotnet-counters ps` lists it, and `-n <name>` avoids the PID.
- Console snippet and web app run on .NET 10 (SDK 10.0.115, ASP.NET Core 10.0.15), Linux x64. `dotnet-counters` 10.0.750501 via `dnx`. Output trimmed to one screen refresh.
