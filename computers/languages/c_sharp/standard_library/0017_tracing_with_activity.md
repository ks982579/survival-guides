# Distributed Tracing: Activity and ActivitySource

Tracing with `System.Diagnostics.Activity`: trace and span IDs, parent links, the W3C `traceparent` header, and listening to activities.

## Names

| .NET | OpenTelemetry | What it is |
|---|---|---|
| `ActivitySource` | Tracer | Creates activities. One per library or component, with a unique dotted name |
| `Activity` | Span | One timed operation: name, start, duration, tags, status |
| Trace ID (`TraceId`) | Trace ID | 128-bit ID shared by every span of one request, across services |
| Span ID (`SpanId`) | Span ID | 64-bit ID of one operation |
| Parent span ID (`ParentSpanId`) | Parent span ID | Span ID of the caller. Links spans into a tree |
| Tag (`SetTag`) | Attribute | Key-value data on a span |

Ships with .NET 5+ (`System.Diagnostics.DiagnosticSource`). No package needed.

## Create activities

```csharp
using System.Diagnostics;

ActivitySource source = new("Northwind.Shop", "1.0");

Activity? none = source.StartActivity("NoListener");
Console.WriteLine($"Without a listener: {(none is null ? "null" : "Activity")}");

using ActivityListener listener = new()
{
    ShouldListenTo = s => s.Name == "Northwind.Shop",
    Sample = (ref ActivityCreationOptions<ActivityContext> _) => ActivitySamplingResult.AllDataAndRecorded,
    ActivityStopped = a => Console.WriteLine(
        $"stopped {a.DisplayName,-12} span {a.SpanId} parent {a.ParentSpanId} {a.Status}"),
};
ActivitySource.AddActivityListener(listener);

using (Activity? order = source.StartActivity("PlaceOrder", ActivityKind.Server))
{
    order?.SetTag("order.id", 1042);
    Console.WriteLine($"TraceId  {order?.TraceId}");
    Console.WriteLine($"Id       {order?.Id}");
    await CheckStock();
    using (Activity? pay = source.StartActivity("TakePayment", ActivityKind.Client))
    {
        pay?.SetStatus(ActivityStatusCode.Error, "Card declined");
        Console.WriteLine($"pay.TraceId same as order: {pay?.TraceId == order?.TraceId}");
    }
}

async Task CheckStock()
{
    using Activity? activity = source.StartActivity(); // name defaults to the calling member
    await Task.Delay(20);
    Console.WriteLine($"Activity.Current after await: {Activity.Current?.DisplayName}");
}
```

```
Without a listener: null
TraceId  d93aae3baf9bbe605ea643fb3d5456a1
Id       00-d93aae3baf9bbe605ea643fb3d5456a1-2762d02e11aebd69-01
Activity.Current after await: <Main>$
stopped <Main>$      span cc7aeb8600b7d15e parent 2762d02e11aebd69 Unset
pay.TraceId same as order: True
stopped TakePayment  span 07850d9faa80360f parent 2762d02e11aebd69 Error
stopped PlaceOrder   span 2762d02e11aebd69 parent 0000000000000000 Unset
```

| Fact | Seen above |
|---|---|
| `StartActivity` returns `null` when no listener wants the source | `Without a listener: null`. Always use `?.` on the result |
| A new activity's parent is `Activity.Current` | Both children have parent `2762d02e11aebd69` |
| `Activity.Current` flows across `await` | Still set after `Task.Delay` |
| Disposing stops the activity | `using` → `stopped ...`, inner ones first |
| A root activity has no parent | `0000000000000000` |
| `StartActivity()` with no name uses `[CallerMemberName]` | A local function in top-level code is inside `<Main>$`, so the name is `<Main>$`, not `CheckStock`. Pass a name |

- `ActivityKind`: `Internal` (default), `Server`, `Client`, `Producer`, `Consumer`.
- `ActivityStatusCode`: `Unset` (default), `Ok`, `Error`.
- `activity?.AddEvent(new ActivityEvent("..."))` adds a timestamped event. For many messages, use `ILogger`: logs carry the current trace and span IDs.
- `activity.IsAllDataRequested` is `false` when no listener reads tags. Skip expensive tags then.
- Create each `ActivitySource` once (static field) and reuse it.
- `ActivityListener` is low-level. Apps normally use OpenTelemetry, which listens via `AddSource("Northwind.Shop")`. See [OpenTelemetry](../packages/0015_opentelemetry.md).

## W3C trace context: `traceparent`

`Activity.Id` uses the W3C format by default (.NET 5+). It is the value of the `traceparent` HTTP header:

```
00-d93aae3baf9bbe605ea643fb3d5456a1-2762d02e11aebd69-01
│  │                                │                └ trace flags: 01 = sampled (recorded)
│  │                                └ parent ID: span ID of the caller, 16 hex digits = 64 bits
│  └ trace ID: 32 hex digits = 128 bits
└ version
```

`HttpClient` adds `traceparent` to outgoing requests. ASP.NET Core reads it and makes its request activity a child of the caller's span. So the trace ID stays the same across services. Real run with OpenTelemetry: [OpenTelemetry](../packages/0015_opentelemetry.md#one-trace-across-a-call).

## Questions

> [!question]
> `source.StartActivity("X")` returns `null`. Why, and how should code handle it?

> [!answer]-
> No listener (for example OpenTelemetry with `AddSource`) wants that source, so no activity is created. Use `activity?.SetTag(...)` and similar null-conditional calls.

> [!question]
> What links a child activity to its parent?

> [!answer]-
> `Activity.Current`. A new activity takes it as its parent: same trace ID, and `ParentSpanId` = the parent's span ID. It flows across `await`.

> [!question]
> What are the four parts of `00-d93a...56a1-2762...bd69-01`?

> [!answer]-
> Version `00`, 128-bit trace ID, 64-bit parent (span) ID, trace flags (`01` = sampled).

> [!question]
> In top-level code, a local function calls `source.StartActivity()` with no name. What is the activity called?

> [!answer]-
> `<Main>$`. The name defaults to `[CallerMemberName]`, and the local function lives inside the generated `<Main>$` method. Pass the name explicitly.

> [!question]
> What are the OpenTelemetry names for `ActivitySource`, `Activity` and tags?

> [!answer]-
> Tracer, span and attributes.

## Sources

- [Add distributed tracing instrumentation](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/distributed-tracing-instrumentation-walkthroughs) (Tracer/Span names, create the source once, `StartActivity` returns `null` without listeners, dispose stops, tags, `IsAllDataRequested`, events vs `ILogger`, `ActivityStatusCode`, `ActivityKind` default `Internal`)
- [Distributed tracing concepts](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/distributed-tracing-concepts) (W3C default in .NET 5+, 16-byte trace ID, 8-byte span ID, `Activity.Current` flows through async calls and becomes the parent, ASP.NET Core and `System.Net.Http` encode and decode IDs on HTTP automatically)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/) (`traceparent` layout)
- [ActivitySource.StartActivity](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.activitysource.startactivity) (returns `null` without listeners; `name` defaults to `""` in the docs signature. The `[CallerMemberName]` behaviour is from the run above, not from the docs page)
- Price (2025), *Tools and Skills for .NET 10*, ch. 5: trace, span and parent IDs pp. 229, 232–233; `traceparent` header p. 233.
- Snippet run on .NET 10 (SDK 10.0.115), Linux x64.
