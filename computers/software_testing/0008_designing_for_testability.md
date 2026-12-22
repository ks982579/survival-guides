# Designing for Testability

Why some code is hard to test, the signs in the code and in its tests, and small changes that fix it. .NET's `TimeProvider` is the worked example.

## Two questions

| Property | Question | Bad when |
|---|---|---|
| **Controllability** | Can the test put the code in the state it needs? | It creates or fetches its own inputs: clock, database, random |
| **Observability** | Can the test see what happened? | The result stays inside: `void`, private field, swallowed exception |

Hard to test means test cases go missing. Look there first for untested combinations.

## Hidden dependencies

A dependency that is not in the constructor or the parameters. The signature lies about what the code needs.

| In the code | Test cannot | Make it visible |
|---|---|---|
| `DateTime.Now`, `DateTime.UtcNow`, `DateTime.Today` | Choose the day | `TimeProvider`, or a date parameter |
| `Task.Delay(...)`, `Thread.Sleep` | Skip the wait | `Task.Delay(delay, timeProvider)` |
| `Guid.NewGuid()`, `Random.Shared` | Know the value | Pass the value in, or inject the generator |
| `new SqlOrderStore()`, `new HttpClient()` | Replace it | Constructor parameter |
| `File.ReadAllText(path)` | Run without a disk | Take a `Stream`, `TextReader` or the text |
| `Environment.GetEnvironmentVariable` | Set it safely in parallel tests | Options or configuration object |
| Mutable `static` field, singleton | Start clean: the last test's value is still there | Instance, registered as a singleton in DI |
| Static method that does I/O | Replace it | Wrap it in an interface you own |

**Static is not the problem. Hidden state is.** A static method that only uses its parameters is the easiest code to test. Book's rule is broader: avoid static methods, except utilities.

NSubstitute cannot replace statics. Microsoft Fakes **shims** can, but need Visual Studio Enterprise and rewrite code at run time. Keep them for code you cannot change.

## The clock: `TimeProvider`

The book writes its own `Clock` class. .NET 8+ ships one: `TimeProvider`. Older targets: package `Microsoft.Bcl.TimeProvider`.

```csharp
// Before: right answer depends on the day you run it.
public class Coupon(DateOnly lastDay)
{
    public bool IsValid() => DateOnly.FromDateTime(DateTime.Now) <= lastDay;
}

// After
public class Coupon(DateOnly lastDay, TimeProvider clock)
{
    public bool IsValid() => DateOnly.FromDateTime(clock.GetLocalNow().DateTime) <= lastDay;
}
```

Production: `builder.Services.AddSingleton(TimeProvider.System);`. A plain `WebApplication` did not register one. Tests: `FakeTimeProvider` from `Microsoft.Extensions.TimeProvider.Testing`.

```csharp
using Microsoft.Extensions.Time.Testing;

[Theory]
[InlineData("2026-03-31T23:59:59Z", true)]
[InlineData("2026-04-01T00:00:00Z", false)]
public void Coupon_is_valid_through_its_last_day(string now, bool expected)
{
    FakeTimeProvider clock = new(DateTimeOffset.Parse(now));
    Coupon coupon = new(lastDay: new DateOnly(2026, 3, 31), clock);
    Assert.Equal(expected, coupon.IsValid());
}
```

| Member | Does |
|---|---|
| `new FakeTimeProvider()` | Starts at `2000-01-01T00:00:00+00:00`. Local zone is UTC |
| `Advance(TimeSpan)` | Moves time forward. Due timers and delays fire |
| `SetUtcNow(DateTimeOffset)` | Jumps to a later time. Going back throws |
| `SetLocalTimeZone(TimeZoneInfo)` | Changes what `GetLocalNow()` returns |

**Zone bugs hide.** The fake's zone is UTC, so mixing up local and UTC still passes. Add one test in another zone. At 12:00 UTC on 31 March the coupon was valid; after `clock.SetLocalTimeZone(...)` with `Pacific/Auckland` it was not: it is already 1 April there.

### Waiting without waiting

```csharp
public class Poller(Func<bool> isReady, TimeProvider clock)
{
    public async Task<int> WaitAsync()
    {
        int tries = 1;
        while (!isReady()) { await Task.Delay(TimeSpan.FromMinutes(5), clock); tries++; }
        return tries;
    }
}

[Fact]
public async Task Polls_every_five_minutes_without_waiting()
{
    FakeTimeProvider clock = new();
    bool ready = false;
    Task<int> waiting = new Poller(() => ready, clock).WaitAsync();

    clock.Advance(TimeSpan.FromMinutes(4));
    Assert.False(waiting.IsCompleted);

    ready = true;
    clock.Advance(TimeSpan.FromMinutes(1));
    Assert.Equal(2, await waiting); // took 3 ms
}
```

In the browser, Playwright does the same: `await page.clock.setFixedTime(new Date('2026-03-31T10:00:00'))` fixes `Date`; `page.clock.install()` then `fastForward('05:00')` moves timers.

### Inject the clock, or pass the date?

```csharp
public static bool IsValid(DateOnly lastDay, DateOnly today) => today <= lastDay;
```

| | Clock in the constructor | Date as a parameter |
|---|---|---|
| Testing this code | Needs `FakeTimeProvider` | Plain values. No double |
| Callers | Need nothing | Must get the date themselves |

Book: prefer the constructor, because it keeps callers simple. My view: use a parameter for a pure rule, and let the service that calls it own the clock.

## Make results visible

This method saves instalments and returns nothing. The test has to catch them in the substitute `store`:

```csharp
List<Instalment> saved = [];
store.Save(Arg.Do<Instalment>(saved.Add));
planner.Create(total: 300m, count: 3, start: new DateOnly(2026, 1, 31)); // void
Assert.Equal(expected, saved);
```

Return what was made, and the test is one line of act and one of assert:

```csharp
IReadOnlyList<Instalment> plan = planner.Create(300m, 3, new DateOnly(2026, 1, 31));
Assert.Equal(expected, plan); // due 28 Feb, 31 Mar, 30 Apr
```

The returned list does not prove `Save` was called. Keep one test for that.

| Hidden | Make it visible |
|---|---|
| `void` that creates things | Return them |
| State changed, no way to read it | A read-only property: `IsReady` |
| `async void`, `_ = DoAsync()` | Return the `Task` so the test can await it |
| `catch { }` | Return a result, or let it throw |

A property added for tests is fine if it means something to the domain. Making a private field public is not.

## Separate rules from infrastructure

Book's most important advice: domain code (rules) and infrastructure code (SQL, HTTP, files) go in different classes.

| | Mixed | Separated |
|---|---|---|
| Test one rule | Needs a database | Plain objects |
| Ten input combinations | Ten slow tests, so often one | Ten rows in a `[Theory]` |
| Test the SQL | Together with the rules | Alone, against a real database |

The UI counts as outside too (p. 174). A price rule inside a React component needs a rendered page to test. Move it to a plain function and test that.

How: the core owns an interface (a **port**), the outside implements it (an **adapter**). See [clean architecture](../software_design/0005_clean_architecture.md#the-dependency-rule) and [dependency inversion](../software_design/0000_solid_principles.md#d-dependency-inversion). Wiring: [dependency injection](../languages/c_sharp/packages/0009_dependency_injection.md).

Not every class needs an interface. Book: only where there is more than one implementation. A test double counts as a second one in practice.

## Signs in the tests

Tests are the first user of the code. When they hurt, the design often does too. Book: these come from experience, not from research.

| In the test | Points at |
|---|---|
| Many doubles to build one object | Too many dependencies: split the class |
| Many calls before the act | Hard pre-conditions: simplify the API |
| Long digging to find the result | Low observability |
| Huge test class that never stops growing | Several responsibilities. See [SRP](../software_design/0000_solid_principles.md#s-single-responsibility) |
| Test of A fails because of a bug in B | Tight coupling. Or a useful integration test: decide which |
| Reflection to call a private method | That method wants its own class |
| `Thread.Sleep`, real dates, `DateTime.Now` in the expected value | Uncontrolled clock |
| Too many cases for one `if` | Split the condition. The cases remain, but in smaller groups |

## In an existing codebase

```bash
grep -rnE "DateTime(Offset)?\.(Now|UtcNow|Today)" --include=*.cs src    # hidden clock
grep -rnE "Thread\.Sleep|Task\.Delay" --include=*.cs tests              # real waiting in tests
```

| Look for | Good sign |
|---|---|
| Rules that depend on a date | A test at the last valid moment and one at the first invalid one |
| Stores and clients | Come in through the constructor, not `new` inside a method |
| `void` methods | A test reads the new state or the saved objects, not only "did not throw" |

## Questions

> [!question]
> Controllability and observability: what does each ask?

> [!answer]-
> Controllability: can the test put the code in the state it needs? Observability: can the test see what happened?

> [!question]
> Is every static method bad for testing?

> [!answer]-
> No. Hidden state is the problem. A static method that only uses its parameters is the easiest code to test.

> [!question]
> A test uses `new FakeTimeProvider()` and passes. What time zone bug can it miss?

> [!answer]-
> Mixing up local time and UTC. The fake's local zone is UTC, so both are equal. Use `SetLocalTimeZone` in one test.

> [!question]
> How do you test code that waits five minutes?

> [!answer]-
> Use `Task.Delay(delay, timeProvider)` in the code, and `Advance` on a `FakeTimeProvider` in the test.

> [!question]
> A `void` method creates objects and saves them. What small change makes it easier to test?

> [!answer]-
> Return the created objects. Keep one test that checks they were saved.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 7: domain and infrastructure pp. 173–181; injection and controllability pp. 181–184; observability pp. 184–189; constructor or parameter pp. 189–191; signs in tests pp. 191–193; private methods p. 193; statics and singletons p. 194. Ch. 6: clock wrapper pp. 164–166.
- [TimeProvider overview](https://learn.microsoft.com/en-us/dotnet/standard/datetime/timeprovider-overview), [testing with FakeTimeProvider](https://learn.microsoft.com/en-us/dotnet/core/extensions/timeprovider-testing)
- [Microsoft Fakes](https://learn.microsoft.com/en-us/visualstudio/test/isolating-code-under-test-with-microsoft-fakes?view=visualstudio) (Enterprise edition, shims)
- [Playwright: Clock](https://playwright.dev/docs/clock) (not run here)
- C# examples run with Microsoft.Extensions.TimeProvider.Testing 11.1.0, NSubstitute 6.2.0, xunit.v3 4.0.4, .NET SDK 10.0.116, Linux x64.
