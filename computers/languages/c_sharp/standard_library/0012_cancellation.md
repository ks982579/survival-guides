# Cancellation

Cooperative cancellation with `CancellationTokenSource` and `CancellationToken` (namespace `System.Threading`): timeouts, linked tokens, and what a cancelled task looks like.

## The two types

| Type | Who holds it | Does |
|---|---|---|
| `CancellationTokenSource` | The code that decides to cancel | `Cancel()`, `CancelAfter(timeout)`, `Token`. `IDisposable`: wrap in `using` |
| `CancellationToken` | The code being cancelled (a struct, passed as a parameter) | `IsCancellationRequested`, `ThrowIfCancellationRequested()`, `Register(callback)` |

Cancellation is **cooperative**: nothing stops your code. Your method checks the token, or passes it to APIs that check it.

## A cancellable method

```csharp
using CancellationTokenSource cts = new();
cts.CancelAfter(TimeSpan.FromMilliseconds(350));

Task work = DoWorkAsync(cts.Token);
try
{
    await work;
}
catch (OperationCanceledException ex)
{
    Console.WriteLine($"Caught {ex.GetType().Name}");
    Console.WriteLine($"Task status: {work.Status}, IsCanceled: {work.IsCanceled}");
}

// Linked token: cancelled when either source cancels
using CancellationTokenSource caller = new();
using CancellationTokenSource timeout = new(TimeSpan.FromMilliseconds(100));
using CancellationTokenSource linked = CancellationTokenSource.CreateLinkedTokenSource(caller.Token, timeout.Token);
try { await Task.Delay(1000, linked.Token); }
catch (OperationCanceledException) { Console.WriteLine($"Linked: timeout fired={timeout.IsCancellationRequested}, caller={caller.IsCancellationRequested}"); }

// Throwing anything else from a cancelled operation makes the task Faulted, not Canceled
Task faulted = Task.Run(() => throw new InvalidOperationException("stopped"));
try { await faulted; } catch { }
Console.WriteLine($"Other exception: {faulted.Status}");

// Task.Run with an already-cancelled token never runs the delegate
Task never = Task.Run(() => Console.WriteLine("not printed"), cts.Token);
try { await never; } catch (TaskCanceledException) { Console.WriteLine($"Task.Run(cancelled token): {never.Status}"); }

static async Task DoWorkAsync(CancellationToken token)
{
    for (int i = 1; i <= 10; i++)
    {
        token.ThrowIfCancellationRequested();
        Console.WriteLine($"Working... {i}/10");
        await Task.Delay(100, token); // pass the token down
    }
}
```

```
Working... 1/10
Working... 2/10
Working... 3/10
Working... 4/10
Caught TaskCanceledException
Task status: Canceled, IsCanceled: True
Linked: timeout fired=True, caller=False
Other exception: Faulted
Task.Run(cancelled token): Canceled
```

- `Task.Delay(100, token)` threw here, not `ThrowIfCancellationRequested`: the cancel came during the delay. It throws `TaskCanceledException`, which derives from `OperationCanceledException`. Catch `OperationCanceledException` to handle both.
- How many "Working..." lines print depends on timing: 350 ms against 100 ms steps gives 4 here.
- The task is `Canceled` when it ends with an `OperationCanceledException` (checked for an `async` method and for `Task.Run`). Any other exception gives `Faulted`. So throw only `OperationCanceledException` to signal cancellation.

## Patterns

| Do | Why |
|---|---|
| Take `CancellationToken cancellationToken = default` as the last parameter | Callers that don't cancel pass nothing. `default` is `CancellationToken.None` |
| Pass the token to every API that takes one (`Task.Delay`, `HttpClient`, EF Core `ToListAsync`, ...) | Cancels the wait itself, not only your loop |
| Call `ThrowIfCancellationRequested()` between steps of CPU work | Lets a long loop stop early |
| Check `IsCancellationRequested` when you want to stop without throwing | Then return normally |
| `using` the `CancellationTokenSource` | It holds a timer (`CancelAfter`) and registrations |
| `CreateLinkedTokenSource(a, b)` | One token for "caller cancelled **or** my timeout fired" |

In ASP.NET Core, a handler parameter of type `CancellationToken` binds to `HttpContext.RequestAborted`: it is cancelled when the client disconnects. See [parameter binding](../asp_net_core/0003_minimal_api_routes_and_binding.md#parameter-binding). In a `BackgroundService`, `ExecuteAsync(stoppingToken)` is cancelled when the host stops: see [Generic Host](../packages/0011_generic_host.md).

## Questions

> [!question]
> Which type triggers cancellation, and which type is passed to the method being cancelled?

> [!answer]-
> `CancellationTokenSource` triggers it (`Cancel`, `CancelAfter`). Its `Token`, a `CancellationToken`, is passed to the method.

> [!question]
> Does cancelling a token stop a running method?

> [!answer]-
> No. Cancellation is cooperative. The method must check the token (`ThrowIfCancellationRequested`, `IsCancellationRequested`) or pass it to APIs that check it.

> [!question]
> `Task.Delay(1000, token)` is cancelled. Which exception is thrown, and which type should you catch?

> [!answer]-
> `TaskCanceledException`. Catch `OperationCanceledException`, its base class, to also catch cancellations from `ThrowIfCancellationRequested`.

> [!question]
> A cancelled operation throws `InvalidOperationException`. What is the task's `Status`?

> [!answer]-
> `Faulted`. Only an `OperationCanceledException` gives `Canceled`.

> [!question]
> How do you cancel when either the caller cancels or a timeout fires?

> [!answer]-
> `CancellationTokenSource.CreateLinkedTokenSource(callerToken, timeoutSource.Token)`, then pass the linked source's `Token`.

## Sources

- [Cancellation in managed threads](https://learn.microsoft.com/en-us/dotnet/standard/threading/cancellation-in-managed-threads) (cooperative model, `CancellationTokenSource` and `CancellationToken`, linked tokens, dispose the source)
- [Task cancellation](https://learn.microsoft.com/en-us/dotnet/standard/parallel-programming/task-cancellation) (`Canceled` vs `Faulted`)
- [`TaskCanceledException`](https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.taskcanceledexception?view=net-10.0) (derives from `OperationCanceledException`)
- [Minimal API parameter binding: special types](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/parameter-binding?view=aspnetcore-10.0) (`CancellationToken` bound to `HttpContext.RequestAborted`)
- Price (2025), *Tools and Skills for .NET 10*, ch. 9: cancelling tasks pp. 361–362.
- Snippet and the `Canceled`/`Faulted` cases run on .NET SDK 10.0.115, runtime 10.0.15, Linux x64.
