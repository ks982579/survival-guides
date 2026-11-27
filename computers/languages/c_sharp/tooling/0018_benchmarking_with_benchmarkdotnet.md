# Benchmarking with BenchmarkDotNet

Measuring how fast a piece of code runs and how much it allocates, with the BenchmarkDotNet NuGet package. Load testing a whole service is in [load and stress testing](0019_load_testing_with_bombardier.md).

## Why not just `Stopwatch`

Same method, timed three times in a row with `Stopwatch` (file-based app, `dotnet run -c Release stopwatch.cs`):

```csharp
using System.Diagnostics;
using System.Text;

int[] numbers = Enumerable.Range(1, 100).ToArray();

for (int run = 1; run <= 3; run++)
{
    Stopwatch watch = Stopwatch.StartNew();
    string s = Build(numbers);
    watch.Stop();
    Console.WriteLine($"run {run}: {watch.Elapsed.TotalMicroseconds:N1} µs");
}
// run 1: 340.6 µs
// run 2: 1.9 µs
// run 3: 5.6 µs

static string Build(int[] numbers)
{
    StringBuilder builder = new();
    foreach (int n in numbers) builder.Append(n).Append(", ");
    return builder.ToString();
}
```

A second run printed 283.3, 3.0 and 5.7 µs.

BenchmarkDotNet measured the same work at 0.37 µs (table below).

| Problem | Why | BenchmarkDotNet's fix |
|---|---|---|
| First call is slow | The JIT compiles the method on first call (**cold start**) | Warm-up iterations before measuring |
| One timing is noise | OS scheduling, other processes, CPU clocks | Many iterations, then statistics (mean, error, outliers removed) |
| Debug build | No optimizations. BenchmarkDotNet docs: 10–100 times slower | Refuses to run a non-optimized assembly |
| Dead code | The JIT can remove work whose result is unused | Return the result from the benchmark method |

Debug build, real output:

```
//    * Assembly BenchmarkApp which defines benchmarks is non-optimized
Benchmark was built without optimization enabled (most probably a DEBUG configuration). Please, build it in RELEASE.
```

Always: `dotnet run -c Release`. Run from a terminal, no debugger attached, other apps closed.

## A benchmark class

Project: `dotnet new console`, then `dotnet add package BenchmarkDotNet` (0.15.8 here).

```csharp
// Program.cs
using BenchmarkDotNet.Running;

BenchmarkSwitcher.FromAssembly(typeof(StringBenchmarks).Assembly).Run(args);
```

```csharp
// StringBenchmarks.cs
using System.Text;
using BenchmarkDotNet.Attributes;

[MemoryDiagnoser]
public class StringBenchmarks
{
    private int[] numbers = [];

    [Params(10, 100)]
    public int Count { get; set; }

    [GlobalSetup]
    public void Setup() => numbers = Enumerable.Range(1, Count).ToArray();

    [Benchmark(Baseline = true)]
    public string Concatenation()
    {
        string s = "";
        foreach (int n in numbers) s += n + ", ";
        return s;
    }

    [Benchmark]
    public string Builder()
    {
        StringBuilder builder = new();
        foreach (int n in numbers) builder.Append(n).Append(", ");
        return builder.ToString();
    }
}
```

```bash
dotnet run -c Release -- --filter '*StringBenchmarks*'
```

| Attribute / API | Does |
|---|---|
| `[Benchmark]` | Marks a method to measure. Must be `public` |
| `[Benchmark(Baseline = true)]` | Other methods get a `Ratio` against this one |
| `[Params(10, 100)]` | Runs every benchmark once per value of the field or property |
| `[MemoryDiagnoser]` | Adds `Gen0`, `Gen1`, `Allocated`, `Alloc Ratio` columns. Generations: see [memory and GC tools](0005_memory_and_gc_tools.md) |
| `[GlobalSetup]` / `[GlobalCleanup]` | Run once per benchmark method, after `[Params]` values are set. Not timed |
| `[IterationSetup]` | Runs before **each** invocation. Docs: not recommended for microbenchmarks; it forces `InvocationCount=1` |
| `BenchmarkRunner.Run<T>()` | Runs one class |
| `BenchmarkSwitcher...Run(args)` | Runs the classes matching `--filter`. Without a filter it asks which to run |

Use `[GlobalSetup]`, not the constructor, for setup that reads `[Params]`: the constructor runs before the values are set.

## Reading the results

Real run. One machine (8-core x64 desktop, Linux x64, .NET 10.0.15). Your numbers will differ.

```
| Method        | Count | Mean        | Error     | StdDev    | Ratio | RatioSD | Gen0   | Gen1   | Allocated | Alloc Ratio |
|-------------- |------ |------------:|----------:|----------:|------:|--------:|-------:|-------:|----------:|------------:|
| Concatenation | 10    |    75.90 ns |  0.695 ns |  0.580 ns |  1.00 |    0.01 | 0.0348 |      - |     584 B |        1.00 |
| Builder       | 10    |    47.31 ns |  0.752 ns |  0.666 ns |  0.62 |    0.01 | 0.0176 |      - |     296 B |        0.51 |
|               |       |             |           |           |       |         |        |        |           |             |
| Concatenation | 100   | 1,684.76 ns | 25.941 ns | 34.630 ns |  1.00 |    0.03 | 2.4662 | 0.0038 |   41264 B |        1.00 |
| Builder       | 100   |   367.59 ns |  1.164 ns |  1.032 ns |  0.22 |    0.00 | 0.1349 |      - |    2264 B |        0.05 |
```

| Column | Meaning (from BenchmarkDotNet's legend) |
|---|---|
| `Mean` | Arithmetic mean of all measurements, per call |
| `Error` | Half of the 99.9% confidence interval. Differences smaller than this are noise |
| `StdDev` | Standard deviation of all measurements |
| `Ratio` / `RatioSD` | Mean of `[Current]/[Baseline]`, and its standard deviation |
| `Gen0` / `Gen1` | GC collections per 1,000 calls |
| `Allocated` | Managed memory allocated per call (1 KB = 1024 B) |
| `Alloc Ratio` | `Allocated` relative to the baseline |

What the table says: at 10 items `StringBuilder` is 1.6 times faster; at 100 items, 4.6 times faster with 5% of the allocations. `[Params]` shows the gap grows with size: each `+=` copies the whole string.

Other output:
- `// * Hints *` lists outliers that were removed.
- Reports go to `BenchmarkDotNet.Artifacts/results/` as `.csv`, `-report-github.md` and `.html`. Commit them to track changes over time.
- A whole run took 1 min 46 s for 4 benchmarks. Do not cut iteration counts to save time: fewer samples, less reliable results.

## Mistake: setup that the benchmark changes

The book's sorting benchmark (pp. 499–501) fills an array in `[GlobalSetup]` and calls `Array.Sort(array)` in the benchmark. `Array.Sort` sorts in place. `[GlobalSetup]` runs once, so every call after the first sorts already-sorted data.

```csharp
[Benchmark(Baseline = true)]
public void SortSameArray() => Array.Sort(sortedInPlace); // book's version

[Benchmark]
public int[] CloneThenSort()
{
    int[] copy = (int[])data.Clone();
    Array.Sort(copy);
    return copy;
}

[Benchmark]
public int[] CloneOnly() => (int[])data.Clone(); // cost of the copy alone
```

```
| Method        | Mean       | Error     | StdDev    | Ratio | RatioSD |
|-------------- |-----------:|----------:|----------:|------:|--------:|
| SortSameArray | 2,329.2 ns |  45.48 ns |  46.71 ns |  1.00 |    0.03 |
| CloneThenSort | 5,802.9 ns | 116.00 ns | 108.51 ns |  2.49 |    0.07 |
| CloneOnly     |   116.5 ns |   1.49 ns |   1.46 ns |  0.05 |    0.00 |
```

Sorting 1,000 random numbers costs about 5.7 µs (5,803 − 117 ns). The book's version reports 2.3 µs: it measures sorted input.

## Red flags in published benchmarks

| Red flag | Why |
|---|---|
| No hardware, OS, runtime or BenchmarkDotNet version | Results vary across them. Do not extrapolate |
| Difference within `Error` | Not significant |
| Methods do different work | Not a fair comparison |
| Speed only | Memory, readability and maintainability are trade-offs too |
| Rarely run code | E.g. `nameof()` vs `ToString()` on an enum: `nameof` is a compile-time constant, so it "wins", but the gain is irrelevant |

## File-based apps

BenchmarkDotNet's default toolchain builds a separate project from your `.csproj`. A file-based app has none, so the build fails:

```
// Generate Exception: System.NotSupportedException: Unable to find bench in ... and its subfolders.
```

`[InProcess]` runs the benchmarks inside the host process instead. This worked:

```csharp
#:package BenchmarkDotNet@0.15.8
#:property PublishAot=false
using BenchmarkDotNet.Attributes;
using BenchmarkDotNet.Running;

BenchmarkRunner.Run<Clones>();

[InProcess]
public class Clones
{
    private readonly int[] data = new int[1000];

    [Benchmark]
    public int[] Clone() => (int[])data.Clone(); // Mean 118.1 ns
}
```

Run with `dotnet run -c Release bench.cs`. Without `-c Release` the file-based app builds Debug and BenchmarkDotNet refuses it (`non-optimized`).

## Questions

> [!question]
> Why is a single `Stopwatch` timing of a method misleading?

> [!answer]-
> The first call includes JIT compilation (340 µs vs 2–6 µs later). Single timings are noisy. BenchmarkDotNet warms up, runs many iterations and reports statistics.

> [!question]
> What does the `Error` column mean, and why does it matter?

> [!answer]-
> Half of the 99.9% confidence interval. A difference between two methods smaller than this is noise.

> [!question]
> Why put setup in `[GlobalSetup]` instead of the constructor?

> [!answer]-
> It is not timed, it pairs with `[GlobalCleanup]`, and it runs after `[Params]` values are set. The constructor runs before, so it cannot read them.

> [!question]
> The benchmark calls `Array.Sort(field)` on an array filled in `[GlobalSetup]`. What does it really measure?

> [!answer]-
> Sorting already-sorted data. `Array.Sort` sorts in place and `[GlobalSetup]` runs only once, so only the first call sees random data. Clone inside the benchmark and measure the clone separately.

> [!question]
> What does `[MemoryDiagnoser]` add?

> [!answer]-
> The `Gen0`/`Gen1` (collections per 1,000 calls), `Allocated` (bytes per call) and `Alloc Ratio` columns.

> [!question]
> How do you run BenchmarkDotNet in a file-based app?

> [!answer]-
> Put `[InProcess]` on the class and run with `dotnet run -c Release file.cs`. The default toolchain looks for a `.csproj` and fails.

## Sources

- [BenchmarkDotNet: Good practices](https://benchmarkdotnet.org/articles/guides/good-practices.html) (Release build, no debugger, 10–100 times slower in Debug, dead code elimination, close other apps, do not extrapolate)
- [BenchmarkDotNet: Setup and cleanup](https://benchmarkdotnet.org/articles/features/setup-and-cleanup.html) (`GlobalSetup` once per benchmarked method after params; `IterationSetup` not for microbenchmarks, forces `InvocationCount=1`)
- [BenchmarkDotNet overview](https://benchmarkdotnet.org/articles/overview.html)
- Price (2025), *Tools and Skills for .NET 10*, ch. 13: baselines pp. 488–489; BenchmarkDotNet and string example pp. 492–497; Fibonacci p. 497–498; setup/cleanup and sorting example pp. 498–501; "trust the tool", like to like, environment pp. 501–502; red flags pp. 502–503.
- All tables and messages above are real output: BenchmarkDotNet 0.15.8, .NET SDK 10.0.115, runtime 10.0.15, Linux x64.
