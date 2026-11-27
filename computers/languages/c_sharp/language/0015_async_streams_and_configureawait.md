# C# Async Streams and `ConfigureAwait`

`await foreach` over `IAsyncEnumerable<T>`, `await using`, and where code resumes after `await`: `SynchronizationContext`, sync-over-async deadlocks, and `ConfigureAwait`. Basics of `await` are in [async and await](0014_async_await.md).

## Async streams: `await foreach`

An **async iterator** is an `async` method that returns `IAsyncEnumerable<T>` and uses `yield return` (C# 8+, .NET Core 3.0+). `await foreach` consumes it: each item can arrive after an `await`.

```csharp
using System.Runtime.CompilerServices; // EnumeratorCancellation

await foreach (int number in GetNumbersAsync(3))
{
    Console.WriteLine($"Number: {number}");
}
// Number: 1
// Number: 2
// Number: 3

using CancellationTokenSource cts = new(TimeSpan.FromMilliseconds(250));
try
{
    await foreach (int number in GetNumbersAsync(10).WithCancellation(cts.Token))
    {
        Console.WriteLine($"Before cancel: {number}");
    }
}
catch (OperationCanceledException) { Console.WriteLine("Stream cancelled"); }
// Before cancel: 1
// Before cancel: 2
// Stream cancelled

// LINQ over IAsyncEnumerable<T> is built in from .NET 10 (System.Linq.AsyncEnumerable)
List<int> evens = await GetNumbersAsync(6).Where(n => n % 2 == 0).ToListAsync();
Console.WriteLine(string.Join(",", evens)); // 2,4,6

static async IAsyncEnumerable<int> GetNumbersAsync(int count,
    [EnumeratorCancellation] CancellationToken token = default)
{
    for (int i = 1; i <= count; i++)
    {
        await Task.Delay(100, token);
        yield return i;
    }
}
```

- `[EnumeratorCancellation]` on the token parameter lets `WithCancellation(token)` pass a token into the iterator.
- `System.Linq.AsyncEnumerable` ships with .NET 10: no package needed. It replaces the community `System.Linq.Async` package. A project that still references that package can get ambiguity errors: remove it.
- `Task.WhenEach` (.NET 9+) returns an `IAsyncEnumerable<Task<T>>`: see [threads and tasks](../standard_library/0011_threads_and_tasks.md#waiting-for-tasks).

## `await using`

`await using` disposes an `IAsyncDisposable` with `await DisposeAsync()`. See [disposal](0013_value_types_and_nullability.md#idisposable-and-using) and the `FileStream` example in [JSON serialization](../standard_library/0009_json_serialization.md#files-and-streams).

## Where code resumes: `SynchronizationContext`

By default, `await` captures `SynchronizationContext.Current` and posts the rest of the method back to it.

| App model | `SynchronizationContext.Current` | After `await`, code runs on |
|---|---|---|
| Console app | `null` | Any thread pool thread |
| ASP.NET Core | `null` | Any thread pool thread |
| WPF, Windows Forms | UI context | The UI thread |
| Classic ASP.NET (.NET Framework) | Request context | The request context |
| Blazor | Renderer's context | One logical thread at a time; see [components](../asp_net_core/0009_blazor_components.md) |

The ASP.NET Core row is from a run: inside a Minimal API handler, `SynchronizationContext.Current` is `null`.

GUI rules: do not run long work on the UI thread, and touch UI elements only from the UI thread. `await` of I/O in a UI event handler keeps the UI responsive, then resumes on the UI thread, so updating controls after the `await` is safe.

## Sync-over-async deadlock

Blocking on a task (`.Wait()`, `.Result`, `.GetAwaiter().GetResult()`) on a thread whose context the task needs to resume on: the task waits for the thread, the thread waits for the task.

The stand-in below is a context that runs posted work only when its thread pumps a queue, like a UI thread. Its thread blocks instead.

```csharp
using System.Collections.Concurrent;

// Stand-in for a UI thread: continuations posted here run only when this thread pumps the queue.
SingleThreadContext ui = new();
SynchronizationContext.SetSynchronizationContext(ui);

Task<string> captured = LoadAsync(continueOnCapturedContext: true);
Console.WriteLine($"Block on await (captures context): finished={captured.Wait(1000)}, queued={ui.Queued}");

Task<string> notCaptured = LoadAsync(continueOnCapturedContext: false);
Console.WriteLine($"Block on ConfigureAwait(false):    finished={notCaptured.Wait(1000)}");

static async Task<string> LoadAsync(bool continueOnCapturedContext)
{
    await Task.Delay(100).ConfigureAwait(continueOnCapturedContext);
    return "data";
}

class SingleThreadContext : SynchronizationContext
{
    private readonly BlockingCollection<(SendOrPostCallback, object?)> _queue = new();
    public int Queued => _queue.Count;
    public override void Post(SendOrPostCallback callback, object? state) => _queue.Add((callback, state));
}
```

```
Block on await (captures context): finished=False, queued=1
Block on ConfigureAwait(false):    finished=True
```

- First call: the continuation sits in the queue. Without the 1-second timeout, `Wait()` would hang forever.
- Second call: `ConfigureAwait(false)` does not post back, so the continuation runs on the thread pool and the task finishes.
- The real fix is to `await` all the way up ("async all the way"), not to block.

## `ConfigureAwait`

`task.ConfigureAwait(false)`: do not queue the continuation back to the captured context (or `TaskScheduler`).

| Code | Use `ConfigureAwait(false)`? | Why |
|---|---|---|
| General-purpose library (NuGet package) | Yes, on every `await` | The caller might be a UI app, or might block on the result |
| UI app code that touches controls after `await` | No | You need to resume on the UI thread |
| ASP.NET Core app code | Not needed | No `SynchronizationContext`, so there is nothing to return to. It does no harm either |

- It does not switch threads by itself. If the task is already complete, the method keeps running synchronously on the current thread.
- It applies to one `await` only. Each `await` decides separately.
- `IAsyncEnumerable<T>` and `IAsyncDisposable` have their own `ConfigureAwait`: `await foreach (var x in source.ConfigureAwait(false))`.
- ASP.NET Core has no context, but custom code can still install a `SynchronizationContext` or `TaskScheduler`. That is why library code still uses `ConfigureAwait(false)`.

## Questions

> [!question]
> What does `[EnumeratorCancellation]` do on an async iterator's `CancellationToken` parameter?

> [!answer]-
> It lets `WithCancellation(token)` pass a token into the iterator, so `await foreach (... in Source().WithCancellation(token))` can cancel it.

> [!question]
> Does an ASP.NET Core app have a `SynchronizationContext`? What does that mean for `ConfigureAwait(false)`?

> [!answer]-
> No, `SynchronizationContext.Current` is `null`. After `await`, code resumes on any thread pool thread. `ConfigureAwait(false)` is not needed in app code there, but does no harm.

> [!question]
> Why does `task.Result` on a UI thread deadlock when `task` awaits something without `ConfigureAwait(false)`?

> [!answer]-
> The `await` posts its continuation to the UI context. The UI thread is blocked in `.Result`, so it never runs the continuation, and the task never completes.

> [!question]
> Where should you use `ConfigureAwait(false)`, and where not?

> [!answer]-
> Use it in general-purpose library code. Do not use it in UI code that touches controls after the `await`. In ASP.NET Core app code it is not needed.

> [!question]
> Does `ConfigureAwait(false)` guarantee the rest of the method runs on another thread?

> [!answer]-
> No. It only stops the continuation from being queued back to the context. If the awaited task is already complete, the method continues synchronously on the same thread.

> [!question]
> Do you need a NuGet package for `Where` and `ToListAsync` on an `IAsyncEnumerable<T>` in .NET 10?

> [!answer]-
> No. `System.Linq.AsyncEnumerable` ships with .NET 10.

## Sources

- [Generate and consume async streams](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/generate-consume-asynchronous-stream) (`[EnumeratorCancellation]`, `WithCancellation`)
- [`await` operator](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/await) (`await foreach`, `await using`)
- [Breaking change: System.Linq.AsyncEnumerable in .NET 10](https://learn.microsoft.com/en-us/dotnet/core/compatibility/core-libraries/10.0/asyncenumerable) (replaces `System.Linq.Async`)
- [ConfigureAwait FAQ](https://devblogs.microsoft.com/dotnet/configureawait-faq/) (Stephen Toub: library vs app code, ASP.NET Core has no context, no effect on completed tasks)
- [Blazor synchronization context](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/synchronization-context?view=aspnetcore-10.0) (single logical thread of execution)
- [Async guidance](https://github.com/davidfowl/AspNetCoreDiagnosticScenarios/blob/master/AsyncGuidance.md) (David Fowler: avoid sync-over-async)
- Price (2025), *Tools and Skills for .NET 10*, ch. 9: async streams pp. 373–374; GUI rules and WPF example pp. 374–380; web scalability p. 380.
- `System.Linq.AsyncEnumerable` assembly location and `SynchronizationContext.Current` in ASP.NET Core checked by running. Every snippet run on .NET SDK 10.0.115, runtime 10.0.15, Linux x64.
