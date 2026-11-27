# Memory, the GC, and Memory Tools

How the garbage collector (GC) organizes the heap, the `GC` class, and the CLI tools that show what is on the heap. Stack vs heap and boxing are in [value types](../language/0013_value_types_and_nullability.md).

## Garbage collection in one table

| Term | Meaning |
|---|---|
| Managed heap | Where the GC allocates objects |
| Roots | Where live references start: static fields, locals on a thread's stack, CPU registers, GC handles, the finalize queue |
| Mark | Find every object reachable from a root. The rest is garbage |
| Compact | Move live objects together and fix up references. Removes gaps |
| Generation 0 | New objects. Collected most often |
| Generation 1 | Survived one collection. Buffer between short- and long-lived |
| Generation 2 | Long-lived. A gen 2 collection is a **full** collection: it collects all generations |
| LOH (large object heap) | Objects of 85,000 bytes or more. Logically part of gen 2. Not compacted by default |
| POH (pinned object heap) | For pinned objects (.NET 5+) |

A survivor moves up one generation per collection:

```csharp
object small = new();
Console.WriteLine(GC.GetGeneration(small)); // 0
GC.Collect();
Console.WriteLine(GC.GetGeneration(small)); // 1
GC.Collect();
Console.WriteLine(GC.GetGeneration(small)); // 2
GC.Collect();
Console.WriteLine(GC.GetGeneration(small)); // 2  stays in gen 2

byte[] below = new byte[84_975]; // + 24 bytes array overhead = 84,999 bytes
byte[] at = new byte[84_976];    // = 85,000 bytes: goes on the LOH
Console.WriteLine($"{GC.GetGeneration(below)} {GC.GetGeneration(at)}"); // 0 2
```

The 85,000 counts the whole object, header included. The book (p. 195) says the threshold is hardcoded. It is not: it can be raised (not lowered) with `System.GC.LOHThreshold` in `runtimeconfig.json`, or the `DOTNET_GCLOHThreshold` environment variable in hex. With `DOTNET_GCLOHThreshold=1D4C0` (120,000) the last line printed `0 0`.

## The `GC` class

| Call | Does |
|---|---|
| `GC.Collect()` | Forces a full collection |
| `GC.Collect(0)` | Collects gen 0 only |
| `GC.GetGeneration(obj)` | Generation of `obj` |
| `GC.SuppressFinalize(obj)` | Skip `obj`'s finalizer. Called in `Dispose()`; see [dispose pattern](../language/0013_value_types_and_nullability.md) |
| `GCSettings.LargeObjectHeapCompactionMode = GCLargeObjectHeapCompactionMode.CompactOnce;` then `GC.Collect()` | Compacts the LOH once (`System.Runtime`) |

Microsoft: in almost all cases you do not need `GC.Collect`; it is for unusual situations and testing. The book adds that forcing collections can interfere with the GC's own tuning.

## Tool types

| Kind | Examples | Use for |
|---|---|---|
| Static analysis | Roslyn analyzers, ReSharper | API misuse before you run |
| Counters (live) | `dotnet-counters`, VS Diagnostic Tools | Is memory growing? How often does the GC run? |
| Heap snapshot | `dotnet-gcdump`, VS Memory Usage, dotMemory | Which types, how many, who holds them |
| Process dump | `dotnet-dump`, WinDbg + SOS | Everything, offline: heap, stacks, roots |
| Trace | `dotnet-trace`, PerfView | GC events and allocations over time |
| Benchmark | BenchmarkDotNet with its memory diagnoser ([benchmarking](0018_benchmarking_with_benchmarkdotnet.md)) | Allocations per call |

The book shows Visual Studio's Memory Usage tool (Windows only). The CLI tools below do the same job on Linux, macOS and Windows.

## CLI diagnostic tools

Install as global tools (`dotnet tool install -g dotnet-counters`), or as local tools in a tool manifest:

```bash
dotnet new tool-manifest
dotnet tool install dotnet-counters    # also: dotnet-gcdump dotnet-dump dotnet-trace
dotnet dotnet-counters ps              # local tools run through dotnet
```

| Tool | Command | Output |
|---|---|---|
| `dotnet-counters` | `monitor -n MemoryApp` (live table) or `collect -n MemoryApp --format csv` | GC counts per generation, heap size per generation, allocation rate, working set |
| `dotnet-gcdump` | `collect -p <pid> -o x.gcdump`, then `report x.gcdump` | Object counts per type. Triggers a full gen 2 GC: a long pause when the heap is large |
| `dotnet-dump` | `collect -p <pid>`, then `analyze <file>` | Full process dump. SOS commands without a native debugger |
| `dotnet-trace` | `collect -p <pid> --profile gc-verbose --duration 00:00:00:03` | `.nettrace` file for PerfView or Visual Studio |

All four list processes with `ps`. The tool must run as the same user as the app (or root).

## Example: find who holds 10,000 objects

The book's MemoryApp, plus a `ReadLine` so the tools can attach:

```csharp
List<Person> people = new();
for (int i = 0; i < 10_000; i++)
{
    people.Add(new Person { Name = $"Person {i}", Age = i });
}
Console.WriteLine($"Finished creating people. PID {Environment.ProcessId}");
Console.ReadLine(); // keep the list alive while the tools attach
GC.KeepAlive(people);

class Person
{
    public string? Name { get; set; }
    public int Age { get; set; }
}
```

`dotnet-gcdump report people.gcdump` (lines picked from the output):

```text
        961,910  GC Heap bytes
         20,347  GC Heap objects
        131,096         1  Person[] (Bytes > 100K)  [MemoryApp.dll]
             32    10,000  Person  [MemoryApp.dll]
             22    10,127  System.String  [System.Private.CoreLib.dll]
```

`dotnet-dump analyze people.dmp`, then SOS commands:

```text
> dumpheap -stat -type Person
          MT  Count TotalSize Class Name
7b1bdf434f88      1        32 System.Collections.Generic.List<Person>
7b1bdf438380      2   131,120 Person[]
7b1bdf434f08 10,000   320,000 Person

> gcroot 7afcd10098b0
Thread 12482:
    7ffd1dcc12d0 7b1bdf3833ad Program.<Main>$(System.String[])
        r15:
          -> 7afcd1009878     System.Collections.Generic.List<Person>
          -> 7afcd1400048     Person[]
          -> 7afcd10098b0     Person
```

What this shows:

- Each `Person` is 32 bytes: 16 bytes of object header and type pointer, an 8-byte `string` reference, a 4-byte `int`, and padding.
- `List<Person>` stores its items in a `Person[]`. The list grew its array to 16,384 slots: 16,384 × 8 + 24 = 131,096 bytes. That is over 85,000, so the array is on the LOH. `eeheap -gc` showed it inside the LOH segment.
- The root is the `people` local, held in CPU register `r15` of the main thread. A local reference does not have to live on the stack.
- `dotnet-counters monitor` showed one gen 2 collection, caused by `dotnet-gcdump`. `dotnet-counters collect` showed the LOH at 131,128 bytes.

| SOS command | Shows |
|---|---|
| `dumpheap -stat` | Count and total size per type. Add `-type <name>` to filter |
| `dumpheap -mt <MT>` | Addresses of every object with that method table |
| `dumpobj <addr>` | One object's fields and values |
| `gcroot <addr>` | The reference chain from a root to the object. Answers "why is this not collected?" |
| `eeheap -gc` | GC heap segments and sizes per generation |

A `.gcdump` file opens only on Windows (Visual Studio, PerfView). `dotnet-gcdump report` prints the summary anywhere.

## Questions

> [!question]
> An object survives three garbage collections. Which generation is it in?

> [!answer]-
> Generation 2. Each collection promotes a survivor one generation (0 → 1 → 2). Survivors of a gen 2 collection stay in gen 2.

> [!question]
> Where does a `new byte[100_000]` go, and which generation does `GC.GetGeneration` report for it?

> [!answer]-
> The large object heap, because it is 85,000 bytes or more. `GC.GetGeneration` reports 2: the LOH is collected with gen 2.

> [!question]
> Is the 85,000-byte LOH threshold fixed?

> [!answer]-
> No. It can be raised with `System.GC.LOHThreshold` (`runtimeconfig.json`) or `DOTNET_GCLOHThreshold` (environment variable, hex).

> [!question]
> What are GC roots?

> [!answer]-
> Static fields, locals on a thread's stack, CPU registers, GC handles and the finalize queue. Objects not reachable from a root are garbage.

> [!question]
> Which CLI tool and command show what is keeping an object alive?

> [!answer]-
> `dotnet-dump analyze`, then the SOS command `gcroot <address>`. Get the address with `dumpheap -type <name>` or `dumpheap -mt <MT>`.

> [!question]
> Why be careful running `dotnet-gcdump collect` in production?

> [!answer]-
> It triggers a full (gen 2) garbage collection, which can pause the app for a long time when the heap is large.

## Sources

- [Fundamentals of garbage collection](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/fundamentals) (roots, generations, promotion, full GC, LOH 85,000 bytes, "generation 3", LOH not compacted by default, configurable threshold)
- [GC config: LOH threshold](https://learn.microsoft.com/en-us/dotnet/core/runtime-config/garbage-collector#large-object-heap-threshold) (setting names, hex for env vars, must be larger than the default)
- [Diagnostics tools overview](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/)
- [dotnet-counters](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/dotnet-counters), [dotnet-gcdump](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/dotnet-gcdump) (gen 2 GC warning, `.gcdump` viewers, same user), [dotnet-dump](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/dotnet-dump) (SOS commands, `gcroot`, dump types), [dotnet-trace](https://learn.microsoft.com/en-us/dotnet/core/diagnostics/dotnet-trace)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 4: GC and generations pp. 194–195; LOH and POH p. 195; controlling the GC p. 196; memory tool list pp. 197–198; Visual Studio tools and MemoryApp pp. 199–202.
- Runs on .NET SDK 10.0.115 / runtime 10.0.15, Linux x64, tool versions dotnet-counters, dotnet-gcdump, dotnet-dump and dotnet-trace 10.0.750501. All tool output above is real; addresses differ per run. The POH, `CompactOnce` and BenchmarkDotNet rows were not run.
