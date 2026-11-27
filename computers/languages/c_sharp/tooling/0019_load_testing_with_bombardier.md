# Load and Stress Testing with Bombardier

Load vs stress testing, latency percentiles, and Bombardier: a command-line HTTP load generator. Load tests written in C# are in [NBomber](0020_load_testing_with_nbomber.md). Benchmarking single methods is in [BenchmarkDotNet](0018_benchmarking_with_benchmarkdotnet.md).

Load-test only servers you own. Here: a local Minimal API (see [routes](../asp_net_core/0003_minimal_api_routes_and_binding.md)).

## Load vs stress testing

| | Load testing | Stress testing |
|---|---|---|
| Question | Does the system cope with the traffic we expect? | Where does it break, how does it fail, does it recover? |
| Load | Up to the expected peak | Beyond the peak, until it fails |
| Finds | Bottlenecks, slow responses at peak, leaks under steady load | Breaking point, how gracefully it degrades, recovery |

Loads to test at (book's table, p. 504):

| Load | Meaning |
|---|---|
| Typical | Average day |
| Peak | Maximum expected, e.g. 1,000 home page requests per second |
| Peak + 20% | Margin for unexpected load. Do only some users time out, or all? |
| Overload | The load at which required throughput fails. Finding it is stress testing |

Record a **baseline** first: response times, throughput, CPU, memory. Without one you cannot tell if a change helped.

## Percentiles: P95 and P99

| Metric | Meaning |
|---|---|
| Mean | Average latency. Hides slow outliers |
| P95 | 95% of requests are this fast or faster; 5% are slower |
| P99 | 99% are this fast or faster; the slowest 1% are slower |

SLAs are often written as percentiles: "P99 under 500 ms".

## Installing Bombardier

Bombardier is a single Go binary. No Go toolchain needed: download the release asset.

```bash
curl -sSL -o bombardier https://github.com/codesenberg/bombardier/releases/download/v2.0.2/bombardier-linux-amd64
chmod +x bombardier
./bombardier --help
```

v2.0.2 (March 2025) was still the latest release in November 2026. The Linux x64 binary is 10 MB.

| Switch | Meaning | Default |
|---|---|---|
| `-c`, `--connections` | Concurrent connections (simulated users) | 125 |
| `-n`, `--requests` | Total number of requests | |
| `-d`, `--duration` | Test length, e.g. `10s`. Used when `-n` is not given | 10s |
| `-r`, `--rate` | Rate limit, requests per second | none |
| `-t`, `--timeout` | Socket/request timeout | 2s |
| `-l`, `--latencies` | Print the latency distribution (percentiles) | off |
| `-m`, `--method` / `-b`, `--body` / `-f`, `--body-file` | Method and body | `GET` |
| `-H`, `--header="K: V"` | Header; repeatable. The book (p. 508) writes `--headers`; the binary's help says `--header` | |
| `-p`, `--print` | What to print: `i`ntro, `p`rogress, `r`esult | all |
| `-o`, `--format` | `plain-text` (`pt`) or `json` (`j`) | `pt` |
| `--http1`, `--http2` | Use Go's `net/http` client instead of the default `fasthttp` | `fasthttp` |

`-p r` hides the progress bar. Useful when saving output.

## A run

Service: the `webapi` template's `/weatherforecast` endpoint, JIT build from the next section, published with `dotnet publish` and listening on port 5801.

```bash
./bombardier -c 200 -d 10s -l -p r http://localhost:5801/weatherforecast
```

```
Statistics        Avg      Stdev        Max
  Reqs/sec     41646.62    7994.59  195565.54
  Latency        4.83ms   750.46us    40.02ms
  Latency Distribution
     50%     4.89ms
     75%     5.50ms
     90%     6.15ms
     95%     6.62ms
     99%     7.95ms
  HTTP codes:
    1xx - 0, 2xx - 413553, 3xx - 0, 4xx - 0, 5xx - 0
    others - 0
  Throughput:    24.60MB/s
```

One machine, client and server on the same 8-core x64 desktop, Linux x64. Numbers are only comparable with runs on the same setup.

| Output | Read it as |
|---|---|
| `Reqs/sec` | Throughput in requests per second (RPS). Compare `Avg` with your expected peak |
| `Latency` | Time from sending a request to receiving the response, server work included |
| `Latency Distribution` | Percentiles. Here P95 = 6.62 ms, P99 = 7.95 ms |
| `HTTP codes` | Success rate. Any `5xx` or `others` (timeouts, connection errors) means trouble under load |
| `Throughput` | Bytes per second transferred |

The book's table (p. 515) also lists "connection times". Bombardier 2.0.2 does not print them. Bombardier does not measure server CPU or memory either: watch those separately, e.g. with `dotnet-counters` ([memory and GC tools](0005_memory_and_gc_tools.md)).

## Native AOT vs JIT: measure, do not assume

The book (pp. 508–514) compares a JIT and a native AOT build of the weather service and finds AOT about 10% faster. Here, one `Program.cs` (with `CreateSlimBuilder` and a JSON source-generation context, so both builds run the same code) was published twice: `dotnet publish` (JIT, port 5801) and `dotnet publish -p:PublishAot=true` (port 5802). Same `bombardier -c 200 -d 10s -l` run on each:

| Build | Reqs/sec avg | Latency avg | P99 | Server CPU under load (one `top` sample) | Memory (RSS) after start |
|---|---|---|---|---|---|
| JIT | 41,647 | 4.83 ms | 7.95 ms | 480% | 74 MB |
| Native AOT | 21,319 | 9.36 ms | 15.59 ms | 670% | 31 MB |

A 1,000,000-request run (`-c 125 -n 1000000`) agreed: 42,604 vs 21,329 RPS.

On this machine AOT used less memory but gave about half the throughput. Microsoft Learn lists AOT's benefits as smaller size, faster startup and lower memory. It does not claim higher throughput. AOT publishing and its trade-offs: [publishing and AOT](0000_publishing_and_aot.md).

## Other tools

| Tool | Notes |
|---|---|
| Apache JMeter | Needs Java. GUI and CLI, runs in CI/CD. The book skips it for that reason. Visual Studio's own load test is deprecated |
| [NBomber](0020_load_testing_with_nbomber.md) | Scenarios in C#; ramp-up and ramp-down |

## Questions

> [!question]
> Load testing vs stress testing?

> [!answer]-
> Load testing checks the system copes with expected traffic, up to the peak. Stress testing goes beyond the peak to find where and how it fails and whether it recovers.

> [!question]
> P95 latency is 6.62 ms. What does that mean?

> [!answer]-
> 95% of requests took 6.62 ms or less; 5% took longer.

> [!question]
> Which Bombardier switch prints the percentiles? Which hides the progress bar?

> [!answer]-
> `-l` (`--latencies`) prints the latency distribution. `-p r` prints only the result.

> [!question]
> What does Bombardier not measure that you still need during a load test?

> [!answer]-
> Server CPU and memory. Watch them separately, e.g. with `dotnet-counters`.

> [!question]
> Is a native AOT web service always faster under load than a JIT one?

> [!answer]-
> No. In the run on this page AOT had about half the RPS of JIT, but used less memory. Microsoft claims smaller size, faster startup and lower memory for AOT, not higher throughput. Measure.

## Sources

- [Bombardier on GitHub](https://github.com/codesenberg/bombardier) and its [releases](https://github.com/codesenberg/bombardier/releases) (v2.0.2, 2025-03-04; switches from `bombardier --help`)
- [ASP.NET Core support for Native AOT](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/native-aot?view=aspnetcore-10.0) (benefits: disk footprint, startup time, memory; `CreateSlimBuilder` has no HTTPS or HTTP/3)
- [Apache JMeter](https://jmeter.apache.org/)
- Price (2025), *Tools and Skills for .NET 10*, ch. 13: baselines pp. 488–489; P95/P99 pp. 491–492; load and stress testing pp. 503–505; JMeter pp. 505–506; Bombardier and switches pp. 506–508; AOT vs non-AOT pp. 508–514; interpreting results pp. 515–516.
- All Bombardier output is real: Bombardier 2.0.2 (linux-amd64), services on .NET 10.0.15 (SDK 10.0.115), Linux x64. CPU from `top`, memory (RSS) from `ps`.
