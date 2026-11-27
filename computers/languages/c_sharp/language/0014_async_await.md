# C# `async` and `await`

What `await` does, async return types, why `async void` is dangerous, and how exceptions travel through async code. Async streams and `ConfigureAwait` are in [async streams and ConfigureAwait](0015_async_streams_and_configureawait.md). Starting, combining, and cancelling tasks are in [threads and tasks](../standard_library/0011_threads_and_tasks.md).

## What `await` does

`async` marks a method that may contain `await` (C# 5+). It does not start a thread.

`await t` checks if `t` is complete. If yes, the method continues at once. If no, the method returns an incomplete `Task` to its caller and the rest of the method runs later, when `t` completes. No thread waits in the meantime.

```csharp
Console.WriteLine($"SynchronizationContext: {SynchronizationContext.Current?.GetType().Name ?? "null"}");
Console.WriteLine($"1. caller, thread {Environment.CurrentManagedThreadId}");
Task<int> pending = GetAsync();
Console.WriteLine($"3. caller got a Task, IsCompleted={pending.IsCompleted}");
int value = await pending;
Console.WriteLine($"5. caller resumed, thread {Environment.CurrentManagedThreadId}, value {value}");

int fast = await AlreadyDoneAsync();
Console.WriteLine($"6. completed task: no suspension, thread {Environment.CurrentManagedThreadId}");

static async Task<int> GetAsync()
{
    Console.WriteLine($"2. GetAsync runs synchronously on thread {Environment.CurrentManagedThreadId} until the first await");
    await Task.Delay(100);
    Console.WriteLine($"4. GetAsync resumed on thread {Environment.CurrentManagedThreadId}");
    return 42;
}
static async Task<int> AlreadyDoneAsync()
{
    await Task.CompletedTask;
    return 1;
}
```

```
SynchronizationContext: null
1. caller, thread 1
2. GetAsync runs synchronously on thread 1 until the first await
3. caller got a Task, IsCompleted=False
4. GetAsync resumed on thread 5
5. caller resumed, thread 5, value 42
6. completed task: no suspension, thread 5
```

- The thread after an `await` is a thread pool thread here. Its number varies from run to run.
- Where the code resumes depends on the `SynchronizationContext`. A console app and ASP.NET Core have none (`null`), so code resumes on any thread pool thread. A UI app has one, so code resumes on the UI thread. See [ConfigureAwait](0015_async_streams_and_configureawait.md#configureawait).
- The compiler turns an async method into a state machine. You write it top to bottom like synchronous code.

| Rule | Detail |
|---|---|
| `await` needs an `async` method | Otherwise `error CS4033` (`void` method) or `CS4032` (method returning a value): `The 'await' operator can only be used within an async method` |
| `async Main` | C# 7.1+. Top-level statements that contain `await` become an async `<Main>$` for you |
| `await` in `catch` and `finally` | C# 6+. See [below](#exceptions-in-async-code) |
| `await` in a `lock` body | Not allowed: `error CS1996`. See [synchronization](../standard_library/0013_synchronization.md#lock-and-the-lock-type) |
| `Async` suffix | Naming convention for methods that return an awaitable type |

## Async return types

| Return type | Use for | Notes |
|---|---|---|
| `Task` | No result | The async version of `void` |
| `Task<T>` | Result of type `T` | `return value;` inside; the compiler wraps it |
| `ValueTask<T>` | Hot paths that usually finish synchronously | A struct. Rules below |
| `IAsyncEnumerable<T>` | Async iterator: `yield return` with `await` | See [async streams](0015_async_streams_and_configureawait.md#async-streams-await-foreach) |
| `void` | Event handlers only | Caller cannot await it or catch its exceptions |

### `ValueTask<T>`

`ValueTask<T>` (namespace `System.Threading.Tasks`) can hold the result itself, so a synchronous result needs no `Task` allocation.

```csharp
ValueTask<int> vt = Fast(true);
Console.WriteLine($"{vt.IsCompletedSuccessfully} {await vt}");     // True 42
ValueTask<int> slow = Fast(false);
Console.WriteLine($"{slow.IsCompleted} {await slow}");             // False 7

static ValueTask<int> Fast(bool cached) => cached ? new ValueTask<int>(42) : new ValueTask<int>(FromDbAsync());
static async Task<int> FromDbAsync() { await Task.Delay(50); return 7; }
```

Never do these with a `ValueTask` (the result is undefined):

- Await it more than once.
- Call `AsTask()` more than once.
- Read `.Result` or `.GetAwaiter().GetResult()` before it completes, or more than once.
- Mix these ways of consuming it.

Need any of that, or `Task.WhenAll`? Call `AsTask()` once. Microsoft's default: return `Task`/`Task<T>`; use `ValueTask<T>` only when profiling shows it pays off.

`Task` does not always allocate either. The runtime caches some completed tasks. `ReferenceEquals(Get(1), Get(1))` is `True` for `static async Task<int> Get(int x) => x;`, but `False` for `Get(42)`.

## `async void`

```csharp
try
{
    FireAndForget();          // returns at the first await; nothing to await or catch
}
catch (Exception)
{
    Console.WriteLine("never printed");
}
Console.WriteLine("caller continues");
await Task.Delay(500);
Console.WriteLine("never printed either: the process crashed");

static async void FireAndForget()
{
    await Task.Delay(100);
    throw new InvalidOperationException("from async void");
}
```

```
caller continues
Unhandled exception. System.InvalidOperationException: from async void
   at Program.<<Main>$>g__FireAndForget|0_0() in .../asyncvoid.cs:line 16
   at System.Threading.Tasks.Task.<>c.<ThrowAsync>b__124_1(Object state)
   at System.Threading.ThreadPoolWorkQueue.Dispatch()
```

The exit code is 134: the process aborted. An `async void` method has no `Task` to store the exception, so it is rethrown on the thread pool and crashes the app. Use `async Task`. UI event handlers must be `async void`: put a `try`/`catch` inside them.

## Exceptions in async code

An async method does not throw at the call. It stores the exception in the returned `Task`. It is thrown where the task is awaited.

```csharp
Task failing = FailAsync("A");                 // no throw here: the exception is stored in the task
Console.WriteLine($"Status: {failing.Status}"); // Faulted

try { await failing; }
catch (Exception ex) { Console.WriteLine($"await: {ex.GetType().Name}: {ex.Message}"); }
// await: InvalidOperationException: A failed

try { failing.Wait(); }
catch (Exception ex) { Console.WriteLine($"Wait(): {ex.GetType().Name}: {ex.InnerException?.Message}"); }
// Wait(): AggregateException: A failed

try { failing.GetAwaiter().GetResult(); }
catch (Exception ex) { Console.WriteLine($"GetResult(): {ex.GetType().Name}"); }
// GetResult(): InvalidOperationException

Task both = Task.WhenAll(FailAsync("A"), FailAsync("B"));
try { await both; }
catch (Exception ex)
{
    Console.WriteLine($"await WhenAll: {ex.Message}");  // await WhenAll: A failed
    Console.WriteLine($"both.Exception: {string.Join(", ", both.Exception!.InnerExceptions.Select(e => e.Message))}");
    // both.Exception: A failed, B failed
}

try { await Task.Delay(10); throw new InvalidOperationException("in try"); }
catch (InvalidOperationException) { await Task.Delay(10); Console.WriteLine("await in catch works"); }
finally { await Task.Delay(10); Console.WriteLine("await in finally works"); }

static async Task FailAsync(string name)
{
    throw new InvalidOperationException($"{name} failed");
}
```

| Consumed with | Throws | Blocks the thread |
|---|---|---|
| `await t` | The first inner exception, unwrapped | No |
| `t.Wait()`, `t.Result` | `AggregateException` wrapping all of them | Yes |
| `t.GetAwaiter().GetResult()` | The first inner exception, unwrapped | Yes |

`await Task.WhenAll(...)` throws only the first exception. The others are in `task.Exception.InnerExceptions`. Keep the `Task` in a variable to read them.

Blocking with `Wait()`, `.Result`, or `GetResult()` is **sync-over-async**. It wastes a thread and can deadlock in a UI app: see [ConfigureAwait](0015_async_streams_and_configureawait.md#sync-over-async-deadlock).

## Questions

> [!question]
> An async method reaches `await Task.Delay(100)`. What happens to the thread it was running on?

> [!answer]-
> The method returns an incomplete `Task` to its caller, and the thread goes on with the caller's code. Nothing waits on a thread. The rest of the method runs when the delay completes.

> [!question]
> Does `async` start a new thread?

> [!answer]-
> No. The method runs synchronously on the calling thread until the first `await` of an incomplete task.

> [!question]
> Why avoid `async void`?

> [!answer]-
> The caller cannot await it or catch its exceptions. An exception is rethrown on the thread pool and crashes the process. Use it only for event handlers, with a `try`/`catch` inside.

> [!question]
> Name two things you must never do with a `ValueTask<T>`.

> [!answer]-
> Any two of: await it more than once; call `AsTask()` more than once; read `.Result` or `GetAwaiter().GetResult()` before it completes or more than once; mix these. Call `AsTask()` once if you need more.

> [!question]
> A faulted task is consumed with `await`, then with `.Wait()`. Which exception type does each throw?

> [!answer]-
> `await` throws the original exception (for example `InvalidOperationException`). `.Wait()` throws an `AggregateException` that wraps it.

> [!question]
> Two tasks in `Task.WhenAll` both fail. What does `await` throw, and where are the others?

> [!answer]-
> The first exception only. All of them are in the `WhenAll` task's `Exception.InnerExceptions`.

> [!question]
> Can you `await` inside `catch` and `finally`?

> [!answer]-
> Yes, since C# 6.

## Sources

- [Asynchronous programming with async and await](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/)
- [`await` operator](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/await) (completed operand returns at once, not in a `lock` body, async `Main`)
- [Async return types](https://learn.microsoft.com/en-us/dotnet/csharp/asynchronous-programming/async-return-types) (`Task`, `Task<T>`, `void`, `ValueTask<T>`, `IAsyncEnumerable<T>`)
- [`ValueTask<TResult>`](https://learn.microsoft.com/en-us/dotnet/api/system.threading.tasks.valuetask-1?view=net-10.0) (operations that must never be performed; default to `Task`)
- [Understanding the Whys, Whats, and Whens of ValueTask](https://devblogs.microsoft.com/dotnet/understanding-the-whys-whats-and-whens-of-valuetask/) (Stephen Toub)
- [Async guidance](https://github.com/davidfowl/AspNetCoreDiagnosticScenarios/blob/master/AsyncGuidance.md) (David Fowler: `async void`, sync-over-async)
- Price (2025), *Tools and Skills for .NET 10*, ch. 9: `ValueTask` pp. 359–361; async `Main` pp. 372–373; `async void` in event handlers p. 379; `await` in `catch`/`finally` p. 381.
- CS4032 and CS4033 are real compiler output. Every snippet run on .NET SDK 10.0.115, runtime 10.0.15, Linux x64. Thread numbers vary between runs.
