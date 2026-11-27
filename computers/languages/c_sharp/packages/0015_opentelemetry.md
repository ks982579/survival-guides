# OpenTelemetry

Collecting logs, traces and metrics with the OpenTelemetry .NET SDK and sending them to an exporter.

## What it is

**OpenTelemetry (OTel)**: an open standard and set of SDKs for collecting telemetry. **OTLP** (OpenTelemetry Protocol) is its vendor-neutral wire protocol.

.NET already has the instrumentation APIs. OTel only collects and exports:

| Pillar | .NET API (you write) | OTel SDK (you configure) |
|---|---|---|
| Logs | `ILogger` ([logging](0012_logging.md)) | `builder.Logging.AddOpenTelemetry(...)` |
| Traces | `ActivitySource`, `Activity` ([tracing](../standard_library/0017_tracing_with_activity.md)) | `.WithTracing(t => t.AddSource("Name"))` |
| Metrics | `Meter` ([metrics](../standard_library/0018_metrics_with_meter.md)) | `.WithMetrics(m => m.AddMeter("Name"))` |

Libraries depend only on the .NET APIs. Only the app references OTel.

## Packages

| Package | Adds |
|---|---|
| `OpenTelemetry.Extensions.Hosting` | `services.AddOpenTelemetry()`. Pulls in the core `OpenTelemetry` package |
| `OpenTelemetry.Instrumentation.AspNetCore` | `AddAspNetCoreInstrumentation()`: incoming requests |
| `OpenTelemetry.Instrumentation.Http` | `AddHttpClientInstrumentation()`: outgoing `HttpClient` calls |
| `OpenTelemetry.Instrumentation.SqlClient` | `AddSqlClientInstrumentation()`: SQL Server commands |
| `OpenTelemetry.Instrumentation.EntityFrameworkCore` | `AddEntityFrameworkCoreInstrumentation()`. **Prerelease only** (latest `1.21.0-beta.2`) |
| `OpenTelemetry.Exporter.Console` | `AddConsoleExporter()`: prints to stdout. For checking, not production |
| `OpenTelemetry.Exporter.OpenTelemetryProtocol` | `AddOtlpExporter()`: sends OTLP to a collector, Jaeger, Aspire dashboard, ... |
| `OpenTelemetry.Exporter.Prometheus.AspNetCore` | Metrics endpoint for Prometheus to scrape |
| `OpenTelemetry.Exporter.Zipkin` | Traces to Zipkin |

The [OpenTelemetry Registry](https://opentelemetry.io/ecosystem/registry/?component=instrumentation&language=dotnet) lists more instrumentation packages (gRPC, Redis, MassTransit, ...).

## Set up in ASP.NET Core

A Minimal API. `/api/orders/{id}` calls `/api/stock/{id}` on the same app through `HttpClient`, to show a trace crossing an HTTP call.

```csharp
#:sdk Microsoft.NET.Sdk.Web
#:package OpenTelemetry.Extensions.Hosting@1.21.0
#:package OpenTelemetry.Exporter.Console@1.21.0
#:package OpenTelemetry.Instrumentation.AspNetCore@1.21.0
#:package OpenTelemetry.Instrumentation.Http@1.21.0
#:property PublishAot=false
using System.Diagnostics;
using System.Diagnostics.Metrics;
using OpenTelemetry.Logs;
using OpenTelemetry.Metrics;
using OpenTelemetry.Resources;
using OpenTelemetry.Trace;

const string serviceName = "Northwind.WebApi";
ActivitySource shopSource = new("Northwind.Shop");
Meter shopMeter = new("Northwind.Shop");
Counter<int> ordersPlaced = shopMeter.CreateCounter<int>("northwind.orders.placed", unit: "{order}");

var builder = WebApplication.CreateBuilder(args);
builder.Logging.ClearProviders(); // only the OTel console exporter, to keep output short
builder.Logging.AddOpenTelemetry(logging => logging
    .SetResourceBuilder(ResourceBuilder.CreateDefault().AddService(serviceName))
    .AddConsoleExporter());
builder.Services.AddOpenTelemetry()
    .ConfigureResource(resource => resource.AddService(serviceName))
    .WithTracing(tracing => tracing
        .AddSource("Northwind.Shop")
        .AddAspNetCoreInstrumentation()
        .AddHttpClientInstrumentation()
        .AddConsoleExporter())
    .WithMetrics(metrics => metrics
        .AddMeter("Northwind.Shop")
        .AddConsoleExporter((_, reader) => reader.PeriodicExportingMetricReaderOptions.ExportIntervalMilliseconds = 5000));
builder.Services.AddHttpClient("stock", c => c.BaseAddress = new Uri("http://localhost:5420/"));
var app = builder.Build();

app.MapGet("/api/orders/{id:int}", async (int id, IHttpClientFactory factory, ILogger<Program> logger) =>
{
    using Activity? activity = shopSource.StartActivity("PlaceOrder");
    activity?.SetTag("order.id", id);
    string stock = await factory.CreateClient("stock").GetStringAsync($"api/stock/{id}");
    ordersPlaced.Add(1);
    logger.LogInformation("Order {OrderId} placed, stock {Stock}", id, stock);
    return stock;
});
app.MapGet("/api/stock/{id:int}", (int id, HttpRequest request) =>
    $"in stock (traceparent: {request.Headers.TraceParent})");
app.Run("http://localhost:5420");
```

- **Resource**: describes the app sending telemetry. `AddService(serviceName)` sets `service.name`.
- Custom sources and meters are ignored until named with `AddSource` / `AddMeter`.
- Without `ClearProviders()`, the normal console logger also prints each log, as in the book's output.
- The book (p. 226) puts this in an extension method `AddOTelForNorthwind(this WebApplicationBuilder builder)` to keep `Program.cs` short.

## One trace across a call

`curl localhost:5420/api/orders/1042` produced these spans, all with `Activity.TraceId: 9c5043e77aab894072214b646cc8c19d`:

| `DisplayName` | `Kind` | `ActivitySourceName` | `SpanId` | `ParentSpanId` |
|---|---|---|---|---|
| `GET /api/orders/{id:int}` | Server | `Microsoft.AspNetCore` | `235da92e1ee80e34` | none (root) |
| `PlaceOrder` | Internal | `Northwind.Shop` | `12ae6e1575eea06a` | `235da92e1ee80e34` |
| `GET` | Client | `System.Net.Http` | `79c466dbe850e450` | `12ae6e1575eea06a` |
| `GET /api/stock/{id:int}` | Server | `Microsoft.AspNetCore` | `2a9b346a549d876d` | `79c466dbe850e450` |

The response body showed the header the stock endpoint received:

```
in stock (traceparent: 00-9c5043e77aab894072214b646cc8c19d-79c466dbe850e450-03)
```

`HttpClient` sent the trace ID and its own span ID. ASP.NET Core used them as the parent. In separate services, the trace continues the same way.

The client span as printed by the console exporter:

```
Activity.TraceId:            9c5043e77aab894072214b646cc8c19d
Activity.SpanId:             79c466dbe850e450
Activity.TraceFlags:         Recorded, RandomTraceId
Activity.ParentSpanId:       12ae6e1575eea06a
Activity.DisplayName:        GET
Activity.Kind:               Client
Activity.Duration:           00:00:00.0254378
Activity.Tags:
    http.request.method: GET
    server.address: localhost
    server.port: 5420
    url.full: http://localhost:5420/api/stock/1042
    http.response.status_code: 200
    network.protocol.version: 1.1
Instrumentation scope (ActivitySource):
    Name: System.Net.Http
Resource associated with Activity:
    service.name: Northwind.WebApi
    ...
    telemetry.sdk.version: 1.21.0
```

## Logs carry the trace ID

The `logger.LogInformation` call inside `PlaceOrder`:

```
LogRecord.TraceId:                 9c5043e77aab894072214b646cc8c19d
LogRecord.SpanId:                  12ae6e1575eea06a
LogRecord.CategoryName:            Program
LogRecord.Severity:                Info
LogRecord.Body:                    Order {OrderId} placed, stock {Stock}
LogRecord.Attributes (Key:Value):
    OrderId: 1042
    Stock: in stock (traceparent: 00-9c5043e77aab894072214b646cc8c19d-79c466dbe850e450-03)
    OriginalFormat (a.k.a Body): Order {OrderId} placed, stock {Stock}
```

`SpanId` is `PlaceOrder`'s span: the log is linked to the operation that wrote it. Template values arrive as separate attributes. A backend can show all logs of one trace.

## Metrics

Printed every 5 seconds (`ExportIntervalMilliseconds`):

```
Metric Name: northwind.orders.placed, Unit: {order}, Metric Type: LongSum
Instrumentation scope (Meter):
	Name: Northwind.Shop
(2026-11-27T13:27:18.7149297Z, 2026-11-27T13:27:28.7018471Z]
Value: 1
```

## Exporters

The console exporter shows the raw data; real use needs a backend that stores and searches it. Swap `AddConsoleExporter()` for `AddOtlpExporter()` (package `OpenTelemetry.Exporter.OpenTelemetryProtocol`) and point it at Jaeger, Grafana, Prometheus via a collector, or the Aspire dashboard, a local OTLP viewer. Aspire's `ServiceDefaults` project sets OTel up with OTLP by default: [Aspire dashboard and ServiceDefaults](../tooling/0023_aspire_basics.md#dashboard).

## Questions

> [!question]
> Which .NET APIs does OpenTelemetry collect logs, traces and metrics from?

> [!answer]-
> `ILogger` for logs, `ActivitySource`/`Activity` for traces, `Meter` for metrics. OTel collects and exports; it does not replace these APIs.

> [!question]
> Your `ActivitySource("Northwind.Shop")` spans do not appear in the OTel output. What is missing?

> [!answer]-
> `.AddSource("Northwind.Shop")` in `WithTracing`. Custom sources (and meters, with `AddMeter`) must be named.

> [!question]
> Service A calls service B with `HttpClient`. How does B's request span end up in A's trace?

> [!answer]-
> `HttpClient` sends a `traceparent` header with the trace ID and the client span's ID. ASP.NET Core in B reads it and makes its server span a child of that span, with the same trace ID.

> [!question]
> How do you tell, in a backend, which request a log line belongs to?

> [!answer]-
> The log record carries `TraceId` and `SpanId` of the current activity. Search by trace ID.

> [!question]
> What is the console exporter for?

> [!answer]-
> Checking what telemetry is produced. For real monitoring, export (for example with OTLP) to a backend such as Jaeger, Prometheus/Grafana or the Aspire dashboard.

## Sources

- [.NET observability with OpenTelemetry](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/observability-with-otel) (three pillars, .NET APIs vs OTel SDK, OTLP, package table, Aspire `ServiceDefaults`)
- [Logging in C# and .NET](https://learn.microsoft.com/en-us/dotnet/core/extensions/logging/overview) (`AddOpenTelemetry` with `AddOtlpExporter`)
- [Add distributed tracing instrumentation](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/distributed-tracing-instrumentation-walkthroughs) (`AddSource`; library authors use only `System.Diagnostics` APIs)
- [OpenTelemetry .NET exporters](https://opentelemetry.io/docs/languages/net/exporters/)
- Price (2025), *Tools and Skills for .NET 10*, ch. 5: OTel and OTLP pp. 224–225; registry p. 225; packages and `AddOTelForNorthwind` pp. 225–227; console output pp. 227–231; exporters p. 231; trace IDs pp. 229, 232–233.
- Book p. 226 references `OpenTelemetry.Instrumentation.EntityFrameworkCore` with no version (central package management). It has no stable release; `dotnet package search --prerelease` shows `1.21.0-beta.2` as latest.
- Book p. 233 shows trace flags `01`. With OTel 1.21.0 the flags were `03` (`Recorded, RandomTraceId`). Without OTel (plain `ActivityListener`) they were `01`.
- Book p. 228 shows an HTTP/2 request to `/swagger/index.html`. The .NET 10 `webapi` template has no Swagger UI.
- Run on .NET 10 (SDK 10.0.115, ASP.NET Core 10.0.15), Linux x64, OpenTelemetry packages 1.21.0. EF Core and SqlClient instrumentation not run (no SQL Server here).
