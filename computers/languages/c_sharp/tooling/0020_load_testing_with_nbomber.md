# Load Testing with NBomber

NBomber: a load testing framework where scenarios are written in C#. Load vs stress testing and percentiles are in [Bombardier](0019_load_testing_with_bombardier.md).

## License

Free for personal and academic use only. Organizations need a Business or Enterprise license, issued per organization. Every run prints:

```
[WRN] THIS VERSION IS FREE ONLY FOR PERSONAL USE. You can't use it for an organization.
```

## Setup

```bash
dotnet new console -o NBomberApp
cd NBomberApp
dotnet add package NBomber --version 6.7.1
dotnet add package NBomber.Http --version 6.2.1
```

`NBomber.Http` 7.0.0 is the latest, but it depends on `System.Net.Http.Json` 11.0.0 and `FSharp.Core` 11.0.101 (the .NET 11 generation). 6.2.1 matches NBomber 6.x.

NBomber warns when the GC is in workstation mode:

```
[WRN] Server GC mode is not enabled. For better performance and more accurate load test results,
enable it by adding <ServerGarbageCollection>true</ServerGarbageCollection> to your .csproj file,
or #:property ServerGarbageCollection=true to the top of your .cs file script.
```

## Building blocks

| Type / method | Does |
|---|---|
| `Scenario.Create(name, async context => ...)` | Defines a scenario: the delegate is one iteration, e.g. one HTTP call. Returns `ScenarioProps` |
| `Response.Ok()` / `Response.Fail()` | Result of an iteration. `Http.Send` returns one for you |
| `Simulation.Inject(rate, interval, during)` | Steady load: `rate` new iterations every `interval`, for `during` |
| `Simulation.RampingInject(rate, interval, during)` | Moves gradually from the previous rate to `rate` over `during`. The docs do not say "linear"; the request count below fits a linear ramp |
| `.WithLoadSimulations(...)` | Sets the load profile. Simulations run one after another |
| `.WithWarmUpDuration(...)` / `.WithoutWarmUp()` | Warm-up phase, not counted. Default 30 s |
| `.WithInit(...)` / `.WithClean(...)` | Before warm-up (seed data, get a token) / after the test |
| `.WithMaxFailCount(n)` | Stops the whole test after `n` failures. Default 5,000 |
| `IScenarioContext` | The `context` parameter: logger, test info, `StopScenario`, `StopCurrentTest` |
| `NBomberRunner.RegisterScenarios(...).Run()` | Runs scenarios, prints stats, writes reports |
| `Step.Run(name, context, ...)` | Optional: measures one user action inside a scenario separately |

## A ramp up, hold, ramp down test

```csharp
using NBomber.Contracts;
using NBomber.CSharp;
using NBomber.Http;
using NBomber.Http.CSharp;

using HttpClient client = new();

LoadSimulation[] loads =
[
    Simulation.RampingInject(rate: 50, interval: TimeSpan.FromSeconds(1), during: TimeSpan.FromSeconds(10)),
    Simulation.Inject(rate: 50, interval: TimeSpan.FromSeconds(1), during: TimeSpan.FromSeconds(10)),
    Simulation.RampingInject(rate: 0, interval: TimeSpan.FromSeconds(1), during: TimeSpan.FromSeconds(10)),
];

ScenarioProps scenario = Scenario.Create("http_scenario", async context =>
    {
        HttpRequestMessage request = Http.CreateRequest("GET", "http://localhost:5801/weatherforecast")
            .WithHeader("Accept", "application/json");
        return await Http.Send(client, request);
    })
    .WithoutWarmUp()
    .WithLoadSimulations(loads);

NBomberRunner
    .RegisterScenarios(scenario)
    .WithWorkerPlugins(new HttpMetricsPlugin([HttpVersion.Version1]))
    .Run();
```

The book's version (pp. 519–520) also adds `PingPlugin` pinging `nbomber.com`, an external host. Left out here.

Final stats (`dotnet run -c Release`, local service, one machine):

```
scenario: http_scenario
  - duration: 00:00:30
load simulations:
  - ramping_inject, rate: 50, interval: 00:00:01, during: 00:00:10
  - inject, rate: 50, interval: 00:00:01, during: 00:00:10
  - ramping_inject, rate: 0, interval: 00:00:01, during: 00:00:10
┌─────────────────────────┬────────────────────────────────────────────────────┐
│      scenario and steps │ ok stats                                           │
├─────────────────────────┼────────────────────────────────────────────────────┤
│           scenario name │ http_scenario                                      │
│                requests │ total = 1000, ok = 1000, fail = 0                  │
│           RPS (req/sec) │ total = 33.33/s, ok = 33.33/s, fail = 0/s          │
│            latency (ms) │ min = 0.06, mean = 0.23, max = 43.65, StdDev =     │
│                         │ 1.45                                               │
│ latency percentile (ms) │ p50 = 0.14, p75 = 0.18, p95 = 0.36, p99 = 0.47     │
│      data transfer (KB) │ min = 0.625, mean = 0.640, max = 0.657, throughput │
│                         │ = 21.338 KB/s, total = 0.625 MB                    │
└─────────────────────────┴────────────────────────────────────────────────────┘
status codes for scenario: http_scenario
┌─────────────┬───────┬─────────┐
│ status code │ count │ message │
├─────────────┼───────┼─────────┤
│          OK │ 1000  │         │
└─────────────┴───────┴─────────┘
```

Why 1,000 requests: ramp 0→50 over 10 s averages 25/s (250), hold 50/s for 10 s (500), ramp 50→0 (250). 1,000 / 30 s = 33.33 RPS.

Reports go to `reports/<session id>/` as `.html`, `.md`, `.csv` and `.txt`, plus a log file.

## NBomber vs Bombardier

| | Bombardier | NBomber |
|---|---|---|
| Written as | Command line | C# console app |
| Load shape | Fixed connections (`-c`) or fixed rate (`-r`) | Any sequence of simulations: ramps, steady, pauses |
| Requests | One URL, one method | Any C# code: several calls, tokens, databases |
| Output | Console, JSON | Console plus HTML/MD/CSV reports |
| License | MIT | Free for personal use only |

## Questions

> [!question]
> What does an NBomber scenario consist of?

> [!answer]-
> A name and a delegate that runs one iteration (e.g. one HTTP request) and returns a `Response`, plus load simulations and settings such as warm-up, init and clean.

> [!question]
> `RampingInject(rate: 50, ...)` over 10 s, then `Inject(rate: 50, ...)` for 10 s, then `RampingInject(rate: 0, ...)` for 10 s. How many requests?

> [!answer]-
> 250 + 500 + 250 = 1,000. The ramps average 25 per second.

> [!question]
> What are the defaults for warm-up and for the maximum fail count?

> [!answer]-
> Warm-up 30 seconds. `MaxFailCount` 5,000; reaching it stops the whole test.

> [!question]
> Can a company use NBomber for free?

> [!answer]-
> No. It is free for personal and academic use. Organizations need a license.

## Sources

- [NBomber: Scenario](https://nbomber.com/docs/nbomber/scenario/) (warm-up default 30 s, `MaxFailCount` default 5,000, `WithInit`, `WithClean`, `Step.Run`)
- [NBomber: Load simulation](https://nbomber.com/docs/nbomber/load-simulation/)
- [NBomber: License](https://nbomber.com/docs/getting-started/license/) (free for personal and academic use; not free for organizational use; per-organization licenses)
- NuGet package metadata for NBomber.Http 7.0.0 (dependencies). Bombardier license from its GitHub repository (MIT).
- Price (2025), *Tools and Skills for .NET 10*, ch. 13: NBomber scenarios and load simulations pp. 516–517; types and methods pp. 517–518; example pp. 518–521.
- Output above is real: NBomber 6.7.1, NBomber.Http 6.2.1, .NET 10.0.15 (SDK 10.0.115), Linux x64.
