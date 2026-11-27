# Threads and Tasks

Processes, threads, the thread pool, and `Task` (namespace `System.Threading.Tasks`): starting tasks, waiting for them, continuations, child tasks, and ready-made tasks. The `async`/`await` keywords are in [async and await](../language/0014_async_await.md). Cancellation is in [cancellation](0012_cancellation.md). Shared state is in [synchronization](0013_synchronization.md).

## Terms

| Term | What it is |
|---|---|
| **Process** | A running program: its own virtual address space, threads, handles, security credentials. The OS isolates processes from each other |
| **Thread** | Runs code inside a process. Threads share the process's memory, so they can race on it |
| **Thread pool** | A pool of reusable background threads (`ThreadPool`). `Task.Run` queues work to it |
| **`Task`** | An asynchronous operation. Not a thread: it may run on a pool thread, or be pure I/O with no thread at all |
| **Concurrency** | Many operations in progress at once, interleaved, even on one core. Typical: `async`/`await` over I/O |
| **Parallelism** | Many operations running at the same instant on several cores. Typical: CPU-bound work with `Parallel`, `Task.Run`, PLINQ |

The OS gives each thread a time slice, then switches (preemptive multitasking). Switching costs time. More threads do not always mean faster: measure.

A .NET console app is not one thread. At startup this app reported `Process.GetCurrentProcess().Threads.Count` = 9 (threads the runtime starts), with your code on managed thread 1.

## Starting tasks

```csharp
using System.Diagnostics;

Info("Main");
Stopwatch timer = Stopwatch.StartNew();
Work("A", 3000); Work("B", 2000); Work("C", 1000);
Console.WriteLine($"Sync: {timer.ElapsedMilliseconds:N0}ms");

timer.Restart();
Task taskA = new(() => Work("A", 3000)); taskA.Start();
Task taskB = Task.Factory.StartNew(() => Work("B", 2000));
Task taskC = Task.Run(() => Work("C", 1000));
Console.WriteLine($"Started: {timer.ElapsedMilliseconds:N0}ms");
Task.WaitAll(taskA, taskB, taskC);
Console.WriteLine($"WaitAll: {timer.ElapsedMilliseconds:N0}ms");

static void Work(string name, int ms)
{
    Info($"Start {name}");
    Thread.Sleep(ms);
    Console.WriteLine($"End {name}");
}
static void Info(string label)
{
    Thread t = Thread.CurrentThread;
    Console.WriteLine($"{label}: Id {t.ManagedThreadId}, Background {t.IsBackground}, Name {t.Name ?? "null"}");
}
```

```
Main: Id 1, Background False, Name null
Start A: Id 1, Background False, Name null
End A
Start B: Id 1, Background False, Name null
End B
Start C: Id 1, Background False, Name null
End C
Sync: 6,000ms
Started: 1ms
Start A: Id 4, Background True, Name .NET TP Worker
Start B: Id 6, Background True, Name .NET TP Worker
Start C: Id 7, Background True, Name .NET TP Worker
End C
End B
End A
WaitAll: 3,001ms
```

The "Start" lines can come in any order, and the thread IDs vary from run to run. `End C`, `End B`, `End A` follows the sleep lengths.

| Way to start | Notes |
|---|---|
| `Task.Run(action)` | Use this by default. Queues to the thread pool |
| `Task.Factory.StartNew(action, options)` | For special options, such as `TaskCreationOptions.AttachedToParent` or `LongRunning` |
| `new Task(action)` + `Start()` | Rarely needed. A task that is never started never completes |
| `new Thread(...)` + `Start()` | A dedicated foreground thread by default (`IsBackground` is `false`) |

Pool threads are **background** threads: the process does not wait for them. Without a wait, `Task t = Task.Run(() => { Thread.Sleep(100); Console.WriteLine("task done"); });` followed by the end of `Main` prints nothing from the task. A foreground `Thread` keeps the process alive until it ends.

## Waiting for tasks

| Blocks the thread | Awaitable (does not block) | Completes when |
|---|---|---|
| `t.Wait()` | `await t` | `t` completes |
| `Task.WaitAll(tasks)` | `await Task.WhenAll(tasks)` | All complete. `WhenAll<T>` returns `T[]` in input order |
| `Task.WaitAny(tasks)` returns an index | `await Task.WhenAny(tasks)` returns the first `Task` | The first completes |
| none | `await foreach (Task<T> t in Task.WhenEach(tasks))` (.NET 9+) | Returns an `IAsyncEnumerable<Task<T>>` that yields each task as it completes |

```csharp
using System.Diagnostics;
Stopwatch timer = Stopwatch.StartNew();

int[] all = await Task.WhenAll(Delayed(3, 300), Delayed(1, 100), Delayed(2, 200));
Console.WriteLine($"WhenAll: {string.Join(",", all)} after ~{Rounded(timer)}ms");
// WhenAll: 3,1,2 after ~300ms

timer.Restart();
Task<int> first = await Task.WhenAny(Delayed(3, 300), Delayed(1, 100));
Console.WriteLine($"WhenAny: {first.Result} after ~{Rounded(timer)}ms");
// WhenAny: 1 after ~100ms

timer.Restart();
List<Task<int>> tasks = [Delayed(3, 300), Delayed(1, 100), Delayed(2, 200)];
await foreach (Task<int> done in Task.WhenEach(tasks))
{
    Console.WriteLine($"WhenEach: {await done} at ~{Rounded(timer)}ms");
}
// WhenEach: 1 at ~100ms
// WhenEach: 2 at ~200ms
// WhenEach: 3 at ~300ms

static long Rounded(Stopwatch t) => (t.ElapsedMilliseconds + 50) / 100 * 100; // nearest 100 ms
static async Task<int> Delayed(int value, int ms)
{
    await Task.Delay(ms);
    return value;
}
```

- Times are rounded to the nearest 100 ms. Exact times vary from run to run.
- `WhenAny` returns the finished task. Its `.Result` does not block. A faulted task still needs `await` (or `.Exception`) to see the error.
- `WhenEach` replaces the old loop: `while (tasks.Count > 0) { var t = await Task.WhenAny(tasks); tasks.Remove(t); ... }`.
- `WhenAll` exceptions: see [async and await](../language/0014_async_await.md#exceptions-in-async-code).

## Continuations: `ContinueWith`

`ContinueWith` runs a delegate when a task completes. It receives the previous task.

```csharp
string text = await Task.Run(() => 89.99M)
    .ContinueWith(previous => $"12 products cost more than {previous.Result}");
Console.WriteLine(text); // 12 products cost more than 89.99
```

The same with `await`: `decimal amount = await Task.Run(() => 89.99M); string text = $"... {amount}";`. Prefer `await`: `ContinueWith` also runs after a fault or cancel, and then `previous.Result` throws.

## Nested and child tasks

A task started inside another task is **nested**. By default the outer task does not wait for it. `TaskCreationOptions.AttachedToParent` makes it a **child**: the parent completes only after the child does.

```csharp
Run("Nested (detached)", TaskCreationOptions.None);
Run("Child (AttachedToParent)", TaskCreationOptions.AttachedToParent);

static void Run(string title, TaskCreationOptions options)
{
    Console.WriteLine($"*** {title}");
    Task outer = Task.Factory.StartNew(() =>
    {
        Console.WriteLine("Outer starting");
        Task.Factory.StartNew(() =>
        {
            Console.WriteLine("Inner starting");
            Thread.Sleep(500);
            Console.WriteLine("Inner finished");
        }, options);
        Console.WriteLine("Outer finished");
    });
    outer.Wait();
    Console.WriteLine($"outer.Wait() returned, status {outer.Status}");
    Thread.Sleep(700);
}
```

```
*** Nested (detached)
Outer starting
Outer finished
Inner starting
outer.Wait() returned, status RanToCompletion
Inner finished
*** Child (AttachedToParent)
Outer starting
Outer finished
Inner starting
Inner finished
outer.Wait() returned, status RanToCompletion
```

The order of "Outer finished" and "Inner starting" varies. "Inner finished" before `Wait()` returns is guaranteed only for the child.

`Task.Run` creates its task with `DenyChildAttach`. A task started inside `Task.Run(...)` with `AttachedToParent` is not attached: the outer task completes without waiting (checked by running).

## Ready-made tasks

For a method that must return a task but already has the result, for example a synchronous implementation of an async interface, or a test stub:

| Member | Returns | `Status` |
|---|---|---|
| `Task.CompletedTask` | `Task` | `RanToCompletion` |
| `Task.FromResult(value)` | `Task<T>` | `RanToCompletion` |
| `Task.FromException<T>(ex)` | `Task<T>` | `Faulted` |
| `Task.FromCanceled<T>(token)` | `Task<T>`. The token must be cancelled | `Canceled` |

## Parallel loops

`Parallel` (namespace `System.Threading.Tasks`) splits CPU-bound work across pool threads.

| Method | Notes |
|---|---|
| `Parallel.For(0, n, i => ...)`, `Parallel.ForEach(items, x => ...)` | Block until all iterations finish |
| `await Parallel.ForEachAsync(items, options, async (x, token) => ...)` (.NET 6+) | Async body. Limit with `new ParallelOptions { MaxDegreeOfParallelism = 4 }` |
| `await Parallel.ForAsync(0, n, async (i, token) => ...)` (.NET 8+) | Async `for` |

Mix of both: `await Task.WhenAll(urls.Select(url => Task.Run(() => DownloadAndProcess(url))))`. `Task.Run` adds nothing for I/O that is already async: `await Task.WhenAll(urls.Select(DownloadAsync))`.

## Questions

> [!question]
> Is a `Task` a thread?

> [!answer]-
> No. A `Task` is an asynchronous operation. `Task.Run` work runs on a thread pool thread, but an I/O task can have no thread at all while it waits.

> [!question]
> Concurrency vs parallelism: what is the difference?

> [!answer]-
> Concurrency: many operations in progress at once, interleaved, even on one core (`async`/`await` over I/O). Parallelism: many operations running at the same instant on several cores (CPU-bound work with `Parallel` or `Task.Run`).

> [!question]
> `Main` calls `Task.Run(...)` and returns without waiting. Does the task finish?

> [!answer]-
> Not necessarily. Thread pool threads are background threads, so the process can exit first.

> [!question]
> `Task.WaitAll` vs `Task.WhenAll`?

> [!answer]-
> `WaitAll` blocks the current thread. `WhenAll` returns a task you `await`, so no thread is blocked. `WhenAll<T>` gives results in input order.

> [!question]
> What does `Task.WhenEach` (.NET 9+) return?

> [!answer]-
> An `IAsyncEnumerable<Task<T>>` that yields each task as it completes. Consume it with `await foreach`.

> [!question]
> How do you make a nested task a child task? Does it work inside `Task.Run`?

> [!answer]-
> Start it with `TaskCreationOptions.AttachedToParent`. Not inside `Task.Run`: that task denies child attachment, so the outer task does not wait.

> [!question]
> A method must return `Task<int>` but has the value already. What do you return?

> [!answer]-
> `Task.FromResult(value)`. For a plain `Task`: `Task.CompletedTask`. For an error: `Task.FromException<int>(ex)`.

## Sources

- [Task-based asynchronous programming](https://learn.microsoft.com/en-us/dotnet/standard/parallel-programming/task-based-asynchronous-programming) (`Task.Run` vs `StartNew`, `ContinueWith`, attached child tasks, `DenyChildAttach`, `FromResult`)
- [The managed thread pool](https://learn.microsoft.com/en-us/dotnet/standard/threading/the-managed-thread-pool) (background threads)
- [`Task.WhenEach`](https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.task.wheneach?view=net-10.0) (.NET 9+)
- [`Parallel.ForAsync`](https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.parallel.forasync?view=net-10.0) and [`Parallel.ForEachAsync`](https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.parallel.foreachasync?view=net-10.0)
- Price (2025), *Tools and Skills for .NET 10*, ch. 9: processes and threads pp. 344–345; concurrency vs parallelism, Table 9.1 pp. 345–347; running methods synchronously pp. 347–350; starting tasks pp. 350–351; waiting, Table 9.2 pp. 351–352; `Task.WhenEach` pp. 352–354; continuations pp. 354–355; nested and child tasks pp. 355–357; `FromResult` etc., Table 9.3 pp. 357–359.
- Every snippet run on .NET SDK 10.0.115, runtime 10.0.15, Linux x64. The thread count, background-thread exit, `Task.Run` with `AttachedToParent`, and the `Status` values in the table were checked by running.
