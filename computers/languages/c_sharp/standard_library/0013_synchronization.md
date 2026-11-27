# Synchronization

Protecting shared state between threads (namespace `System.Threading`): `lock` and the `Lock` type (.NET 9+), `Monitor`, deadlocks, `Interlocked`, `SemaphoreSlim`, and the other primitives. Tasks themselves are in [threads and tasks](0011_threads_and_tasks.md).

## A race on shared state

Two tasks append to one string. Each `+=` is read, concatenate, write.

```csharp
using System.Diagnostics;

Stopwatch watch = Stopwatch.StartNew();
Task a = Task.Run(() => Append("A"));
Task b = Task.Run(() => Append("B"));
await Task.WhenAll(a, b);
Console.WriteLine($"No lock: {Shared.Message} in {watch.ElapsedMilliseconds:N0}ms");

Shared.Message = ""; watch.Restart();
a = Task.Run(() => AppendLocked("A"));
b = Task.Run(() => AppendLocked("B"));
await Task.WhenAll(a, b);
Console.WriteLine($"lock:    {Shared.Message} in {watch.ElapsedMilliseconds:N0}ms");

static void Append(string letter)
{
    for (int i = 0; i < 5; i++)
    {
        Thread.Sleep(Random.Shared.Next(200));
        Shared.Message += letter;
    }
}
static void AppendLocked(string letter)
{
    lock (Shared.Conch)
    {
        Append(letter);
    }
}
static class Shared
{
    public static string Message = "";
    public static readonly Lock Conch = new();
}
```

Three runs:

```
No lock: BAABABABBA in 570ms
lock:    BBBBBAAAAA in 1,289ms
No lock: AAAAABBBBB in 361ms
lock:    BBBBBAAAAA in 700ms
No lock: AABABBAABB in 552ms
lock:    BBBBBAAAAA in 664ms
```

Without the lock the letters interleave, differently each run (run 2 happened not to). With it, one method finishes before the other starts, and it takes longer. Which letter goes first can vary.

The lock protects nothing by itself. It works only if **every** piece of code that touches `Message` takes the same lock. The book calls the lock object a "conch": only the holder may speak.

## `lock` and the `Lock` type

`lock (x) { ... }` is the **lock statement**. At most one thread runs inside a lock on `x` at a time. Others wait.

| `x` is | The compiler emits |
|---|---|
| `System.Threading.Lock` (.NET 9+, C# 13+) | `using (x.EnterScope()) { ... }` |
| Any other reference type (`object`) | `Monitor.Enter(x, ref lockTaken)` in `try`, `if (lockTaken) Monitor.Exit(x)` in `finally` |

The choice depends on the static type of `x`, not on the C# version. A `Lock` stored in an `object` variable falls back to `Monitor`, with a warning:

```text
warning CS9216: A value of type 'System.Threading.Lock' converted to a different type will use likely unintended monitor-based locking in 'lock' statement.
```

| Rule | Detail |
|---|---|
| Lock on a dedicated `private readonly Lock` (or `object` before .NET 9) | Not `this`, a `Type`, or a `string`: other code can lock on those too |
| No `await` inside `lock` | `error CS1996: Cannot await in the body of a lock statement`. The thread that enters must exit, and code after `await` may run on another thread. Use `SemaphoreSlim` (below) |
| Value types cannot be locked | `Monitor` needs a reference type |
| Re-entrant | The thread that holds the lock can enter it again (recursion) |
| Keep the body short | Others wait for the whole body |

`Lock` methods: `Enter()`/`Exit()`, `TryEnter()`, `TryEnter(TimeSpan)`, `EnterScope()`, `IsHeldByCurrentThread`.

## Deadlocks and timeouts

Thread X holds lock A and waits for B. Thread Y holds B and waits for A. Both wait forever. Fixes: always take locks in the same order, or use a timeout with `TryEnter`.

`try`/`finally` must go **inside** the success branch. Calling `Exit()` without holding the lock throws:

```csharp
Lock conch = new();
Task holder = Task.Run(() => { lock (conch) { Thread.Sleep(1000); } });
Thread.Sleep(100); // let holder take the lock first

// Book's pattern (p. 368): Exit in finally even when TryEnter failed.
try
{
    try
    {
        if (conch.TryEnter(TimeSpan.FromMilliseconds(200))) Console.WriteLine("entered");
        else Console.WriteLine("timed out");
    }
    finally
    {
        conch.Exit();
    }
}
catch (Exception ex) { Console.WriteLine($"{ex.GetType().FullName}: {ex.Message}"); }

// Fix: try/finally only inside the success branch.
if (conch.TryEnter(TimeSpan.FromSeconds(2)))
{
    try { Console.WriteLine("entered after waiting"); }
    finally { conch.Exit(); }
}
await holder;
```

```
timed out
System.Threading.SynchronizationLockException: The calling thread does not hold the lock.
entered after waiting
```

`Monitor.Exit(obj)` without `Enter` throws the same type: `Object synchronization method was called from an unsynchronized block of code.`

## Atomic operations: `Interlocked`

`x++` is three steps: load, add, store. Two threads can both load the same value, and one increment is lost.

```csharp
int plain = 0, interlocked = 0;
Parallel.For(0, 1_000_000, _ =>
{
    plain++;                                // load, add, store: not atomic
    Interlocked.Increment(ref interlocked); // one atomic operation
});
Console.WriteLine($"plain++: {plain:N0}");                         // plain++: 282,228 (varies: 292,802 next run)
Console.WriteLine($"Interlocked.Increment: {interlocked:N0}");     // Interlocked.Increment: 1,000,000

int value = 5;
int original = Interlocked.CompareExchange(ref value, 10, comparand: 5); // set to 10 only if it is 5
Console.WriteLine($"{original} -> {value}");                       // 5 -> 10
int old = Interlocked.Exchange(ref value, 99);
Console.WriteLine($"{old} -> {value}");                            // 10 -> 99
```

| Method | Types |
|---|---|
| `Increment`, `Decrement`, `Add` | `int`, `uint`, `long`, `ulong` |
| `And`, `Or` | `int`, `uint`, `long`, `ulong` |
| `Read` | `long`, `ulong` (a 64-bit read is not atomic on 32-bit platforms) |
| `Exchange`, `CompareExchange` | The above, plus `float`, `double`, `nint`, `nuint`, `object`, reference types `T`. .NET 9+: also `byte`, `sbyte`, `short`, `ushort`, and generic `T` for primitives and enums |

`Interlocked.Increment(ref shortValue)` does not compile: `error CS1503: Argument 1: cannot convert from 'ref short' to 'ref int'`. `Interlocked.Exchange(ref shortValue, (short)2)` does (.NET 9+).

`Interlocked` is not a lock. It makes one operation atomic. Inside a `lock` that already guards the variable, it is not needed.

## Async-friendly throttling: `SemaphoreSlim`

A semaphore has a number of slots. `SemaphoreSlim.WaitAsync()` waits for a free slot without blocking a thread, and you may `await` while holding it.

```csharp
using System.Diagnostics;

SemaphoreSlim gate = new(initialCount: 2); // 2 slots
Stopwatch timer = Stopwatch.StartNew();

await Task.WhenAll(Enumerable.Range(1, 6).Select(async id =>
{
    await gate.WaitAsync();   // waits without blocking a thread
    try
    {
        Console.WriteLine($"job {id} starts at ~{(timer.ElapsedMilliseconds + 50) / 100 * 100}ms");
        await Task.Delay(200); // await is allowed here, unlike inside lock
    }
    finally
    {
        gate.Release();
    }
}));
```

```
job 1 starts at ~0ms
job 2 starts at ~0ms
job 3 starts at ~200ms
job 4 starts at ~200ms
job 5 starts at ~400ms
job 6 starts at ~400ms
```

Two at a time. Times are rounded to the nearest 100 ms. The order inside each pair can vary. `new SemaphoreSlim(1)` is an async mutual-exclusion lock. Always `Release()` in `finally`.

## Other primitives

| Type | Use |
|---|---|
| `Monitor` | What `lock` uses for `object`. Also `Monitor.TryEnter(obj, timeout)`, `Wait`/`Pulse` |
| `ReaderWriterLockSlim` | Many readers at once, or one writer. Upgradeable read mode |
| `Mutex` | Exclusive access, like `Monitor`, but a **named** mutex works across processes |
| `Semaphore` | Like `SemaphoreSlim`; a named one works across processes |
| `AutoResetEvent`, `ManualResetEvent`(`Slim`) | One thread signals, others wait for the signal |
| `System.Collections.Concurrent` types | Thread-safe collections: see [collections](0000_collections.md) |

Events: raising with `Shout?.Invoke(this, EventArgs.Empty)` reads the delegate once, so a handler removed by another thread between the check and the call cannot cause a `NullReferenceException`. See [events](../language/0011_generics_delegates_events.md#events).

## Questions

> [!question]
> What does `lock (x)` compile to when `x` is a `System.Threading.Lock`? And when it is an `object`?

> [!answer]-
> `Lock`: `using (x.EnterScope()) { ... }`. `object`: `Monitor.Enter(x, ref lockTaken)` in a `try`, and `Monitor.Exit(x)` in `finally` if the lock was taken.

> [!question]
> A `Lock` is stored in an `object` field and locked. What happens?

> [!answer]-
> The compiler uses `Monitor`, not the `Lock` API, and warns `CS9216`.

> [!question]
> Why can't you `await` inside a `lock` body? What do you use instead?

> [!answer]-
> `CS1996`. The thread that enters must exit, and code after `await` may run on another thread. Use `SemaphoreSlim` with `await WaitAsync()` and `Release()` in `finally`.

> [!question]
> `TryEnter(timeout)` returns `false`, and `Exit()` runs in a `finally` anyway. What happens?

> [!answer]-
> `SynchronizationLockException`: the calling thread does not hold the lock. Put the `try`/`finally` inside the `if (TryEnter(...))` branch.

> [!question]
> Is `x++` atomic? What do you use instead?

> [!answer]-
> No: it is load, add, store. Use `Interlocked.Increment(ref x)`. In the run, 1,000,000 parallel `x++` gave about 282,000.

> [!question]
> Can `Interlocked` work on a `short` in .NET 10?

> [!answer]-
> `Exchange` and `CompareExchange`: yes, since .NET 9. `Increment`, `Decrement`, and `Add`: no, only `int`, `uint`, `long`, `ulong`.

> [!question]
> When use `Mutex` instead of `Monitor`?

> [!answer]-
> When the lock must work across processes: a named `Mutex`.

## Sources

- [The lock statement](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/lock) (`EnterScope` vs `Monitor` translation, by type; CS9216 warning; no `await`; what not to lock on)
- [`System.Threading.Lock`](https://learn.microsoft.com/en-us/dotnet/api/system.threading.lock?view=net-10.0) (.NET 9+, methods, recursion, lock order and deadlocks)
- [`Interlocked.Exchange`](https://learn.microsoft.com/en-us/dotnet/api/system.threading.interlocked.exchange?view=net-10.0) (overloads: `byte`/`sbyte`/`short`/`ushort` since .NET 9; generic `T` primitive or enum since .NET 9)
- [Overview of synchronization primitives](https://learn.microsoft.com/en-us/dotnet/standard/threading/overview-of-synchronization-primitives) (`Monitor`, `Mutex`, `SemaphoreSlim`, `ReaderWriterLockSlim`, event wait handles)
- [Member access operators: null-conditional](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/member-access-operators#thread-safe-delegate-invocation) (`?.` evaluates the delegate once)
- [Managed threading best practices](https://learn.microsoft.com/en-us/dotnet/standard/threading/managed-threading-best-practices)
- Price (2025), *Tools and Skills for .NET 10*, ch. 9: shared resources and the conch pp. 363–365; `lock` pp. 365–366; lock statement and `Lock` pp. 366–368; deadlocks pp. 368–369; events pp. 369–370; `Interlocked` pp. 370–371; Table 9.4 p. 371.
- Compiler errors and warnings (CS1996, CS9216, CS1503) and both `SynchronizationLockException` messages are real output. Every snippet run on .NET SDK 10.0.115, runtime 10.0.15, Linux x64.
