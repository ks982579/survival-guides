# Unit Testing with xUnit

xUnit.net (xUnit): project setup, `dotnet test`, `[Fact]` and `[Theory]` with data, the built-in asserts, async tests, and test output. Concepts (AAA, naming, doubles) are in [testing basics](0007_testing_basics.md). Setup, teardown, shared fixtures and parallelism are in [xUnit fixtures](0009_xunit_fixtures_and_parallelism.md).

## Which xUnit: v2 or v3

`dotnet new xunit` on SDK 10.0.115 gives **xUnit v2** (`xunit` 2.9.3). xUnit v2 is in maintenance mode: "Critical bug fixes will be issued, but no new feature work is being done." The current major version is v3 (`xunit.v3` 4.0.4), with its own template (`dotnet new install xunit.v3.templates`, then `dotnet new xunit3`). **New project: choose v3.** It needs .NET 8+ or .NET Framework 4.7.2+, and an SDK-style project. The C# tooling pages use v2, as the built-in template and the book do. Where v3 differs, they say so. The [software testing guide](../../../software_testing/0000_testing_principles_and_levels.md) uses v3.

| | v2 (template) | v3 |
|---|---|---|
| Package | `xunit` | `xunit.v3` |
| Project | Class library | `<OutputType>Exe</OutputType>`. Runs alone with `dotnet run` |
| `ITestOutputHelper` | `using Xunit.Abstractions;` | In `Xunit` (already imported) |
| `IAsyncLifetime` | `Task InitializeAsync()`, `Task DisposeAsync()` | `ValueTask`. Inherits `IAsyncDisposable` |
| `Timeout` on a sync test | Fails: `Tests marked with Timeout are only supported for async tests` | Works. Analyzer `xUnit1069` asks you to use `TestContext.Current.CancellationToken` |
| Skip at run time | No | `Assert.Skip("reason")`, `Assert.SkipWhen(...)`, `Assert.SkipUnless(...)` |
| Current test info | No | `TestContext.Current` (e.g. `.CancellationToken`) |
| Assembly-wide fixture | No | `[assembly: AssemblyFixture(typeof(T))]` |
| `dotnet test` on SDK 10 | Works (VSTest) | Needs MTP mode (below), or the package `xunit.v3.mtp-off` plus the VSTest packages |

`xunit.v3` 4.0.3 under plain `dotnet test` on SDK 10 fails at build:

```
error : Testing with VSTest target is no longer supported by Microsoft.Testing.Platform on .NET 10 SDK and later. If you use dotnet test, you should opt-in to the new dotnet test experience.
```

Fix: a `global.json` next to the solution (the `xunit3` template adds it) switches `dotnet test` to **Microsoft.Testing.Platform (MTP)** mode:

```json
{
  "test": { "runner": "Microsoft.Testing.Platform" }
}
```

## Project setup

```bash
dotnet new classlib -o BusinessLogic
dotnet new xunit -o BusinessLogicUnitTests
dotnet sln add BusinessLogic BusinessLogicUnitTests
dotnet add BusinessLogicUnitTests reference BusinessLogic
```

The template's packages (SDK 10.0.115). It also adds `<Using Include="Xunit" />`, a global using, so test files need no `using Xunit;`.

| Package | Version | Job |
|---|---|---|
| `xunit` | 2.9.3 | The framework: attributes, `Assert` |
| `xunit.runner.visualstudio` | 3.1.4 | Adapter so VSTest (`dotnet test`, Test Explorer) finds and runs the tests |
| `Microsoft.NET.Test.Sdk` | 17.14.1 | The VSTest host |
| `coverlet.collector` | 6.0.4 | Code coverage: `dotnet test --collect "XPlat Code Coverage"` writes `TestResults/<guid>/coverage.cobertura.xml`. Update it: 6.0.4 can [over-report branches](../../../software_testing/0003_code_coverage.md#traps-in-the-branch-number) |

## `dotnet test`

For v2. On v3 in MTP mode, `--logger` and `--collect` fail: use `--output Detailed` and [`--coverlet`](../../../software_testing/0003_code_coverage.md#measuring-it-in-net).

| Command | Does |
|---|---|
| `dotnet test` | Builds and runs every test project in the folder's solution or project |
| `dotnet test --list-tests` | Lists tests without running them |
| `dotnet test --filter "FullyQualifiedName~Calculator"` | Runs tests whose full name contains `Calculator` |
| `dotnet test --filter "Feature=Cart"` | Runs tests with `[Trait("Feature", "Cart")]` |
| `dotnet test --logger "console;verbosity=detailed"` | Also shows `ITestOutputHelper` output for passing tests |

A failing run, with the book's deliberate bug (`Add` multiplies). The exit code is non-zero, so CI fails too:

```
  Failed BusinessLogicUnitTests.CalculatorUnitTests.Adding_inline(expected: 5, number1: 2, number2: 3) [1 ms]
  Error Message:
   Assert.Equal() Failure: Values differ
Expected: 5
Actual:   6
...
Failed!  - Failed:     4, Passed:     5, Skipped:     0, Total:     9, Duration: 20 ms - BusinessLogicUnitTests.dll (net10.0)
```

## `[Fact]` and `[Theory]`

```csharp
using Packt.Shared;

namespace BusinessLogicUnitTests;

public class CalculatorUnitTests
{
    [Fact] // no parameters, runs once
    public void Adding_2_and_2_gives_4()
    {
        Calculator sut = new();

        double actual = sut.Add(2, 2);

        Assert.Equal(4, actual);
    }

    [Theory] // runs once per data row
    [InlineData(4, 2, 2)]
    [InlineData(5, 2, 3)]
    public void Adding_inline(double expected, double number1, double number2)
        => Assert.Equal(expected, new Calculator().Add(number1, number2));
}
```

The test class and methods must be `public`. An `internal` test class is a build error from the xUnit analyzers: `error xUnit1000: Test classes must be public`. Each data row is a separate test in the results: `Adding_inline(expected: 5, number1: 2, number2: 3)`.

## Theory data sources

| Attribute | Points to | Typed? |
|---|---|---|
| `[InlineData(4, 2, 2)]` | Constants in the attribute (`params object[]`) | No. Converted to the parameter types: `int` literals fill `double` parameters |
| `[MemberData(nameof(GetTestData))]` | A `public static` method, property or field on the test class | `IEnumerable<object[]>`: no. `TheoryData<...>`: yes |
| `[ClassData(typeof(AddingNumbersData))]` | A class that implements `IEnumerable<object[]>`, or derives from `TheoryData<...>` | Same as above |

```csharp
public static IEnumerable<object[]> GetTestData() => [[4.0, 2.0, 2.0], [5.0, 2.0, 3.0]];
// TheoryData<T1, T2, T3>: the compiler checks each row's types
public static TheoryData<double, double, double> TypedData => new() { { 4, 2, 2 }, { 5, 2, 3 } };

[Theory, MemberData(nameof(GetTestData))]
public void Adding_member(double expected, double number1, double number2) { /* ... */ }

[Theory, MemberData(nameof(TypedData))]
public void Adding_typed_member(double expected, double number1, double number2) { /* ... */ }

[Theory, ClassData(typeof(AddingNumbersData))]
public void Adding_class(double expected, double number1, double number2) { /* ... */ }

public class AddingNumbersData : TheoryData<double, double, double>
{
    public AddingNumbersData()
    {
        Add(4, 2, 2);
        Add(5, 2, 3);
    }
}
```

The type arguments of `TheoryData<...>` follow the test method's parameter order.

## Attribute properties

| Property | Example | Effect |
|---|---|---|
| `Skip` | `[Fact(Skip = "Not ready")]` | Not run. Reported as `Skipped` |
| `Timeout` | `[Fact(Timeout = 3000)]` | Fails after 3 s: `Test execution timed out after 3000 milliseconds`. v2: async tests only |
| `DisplayName` | `[Fact(DisplayName = "Cart checkout works")]` | Name shown in results and `--list-tests` |
| `[Trait]` | `[Trait("Feature", "Cart")]` | Category for `--filter` |

The book recommends setting `Timeout` on tests, so a slow test cannot hang the run.

## Common asserts

| Assert | Passes when |
|---|---|
| `Assert.Equal(expected, actual)` | Equal. Expected goes **first**: the message prints it as `Expected:` |
| `Assert.True(x)`, `Assert.False(x)` | Boolean |
| `Assert.Null(x)`, `Assert.NotNull(x)` | Null check |
| `Assert.Single(list)` | Exactly one item. Returns it |
| `Assert.All(list, item => ...)` | The inner assert passes for every item |
| `Assert.Contains(x, list)`, `Assert.EndsWith("on", s)` | Collection and string checks |
| `Assert.Throws<T>(() => ...)` | Throws exactly `T` (not a subclass). Returns the exception |
| `Assert.ThrowsAny<T>(() => ...)` | Throws `T` or a subclass |
| `await Assert.ThrowsAsync<T>(() => task)` | Async version. Must be awaited |

```csharp
var ex = Assert.Throws<ArgumentOutOfRangeException>(() => new List<int>()[0]);
Assert.Equal("index", ex.ParamName); // passes

Assert.Throws<ArgumentException>(new Action(() => throw new ArgumentNullException("x")));
// Assert.Throws() Failure: Exception type was not an exact match
// Expected: typeof(System.ArgumentException)
// Actual:   typeof(System.ArgumentNullException)
```

- A bare `() => throw ...` lambda binds to the obsolete `Func<Task>` overload: `error CS0619: 'Assert.Throws<T>(Func<Task>)' is obsolete: 'You must call Assert.ThrowsAsync<T> (and await the result) when testing async code.'` Wrap it in `new Action(...)`, or give the lambda a body that returns a value, as in the first line.
- Not awaiting `Assert.ThrowsAsync` is a build error: `error xUnit2021: Assert.ThrowsAsync is async. The resulting task should be awaited`.

For readable chains (`x.Should()...`), see [assertion libraries](0011_assertion_libraries_and_fake_data.md).

## Async tests

Return `async Task`. `async void` builds with `warning xUnit1048: Support for 'async void' unit tests is being removed from xUnit.net v3.`

```csharp
[Fact]
public async Task Async_test()
{
    int result = await Task.FromResult(42);
    Assert.Equal(42, result);
    await Assert.ThrowsAsync<InvalidOperationException>(
        () => Task.FromException(new InvalidOperationException()));
}
```

See [async and await](../language/0014_async_await.md).

## Test output: `ITestOutputHelper`

`Console.WriteLine` output is not attached to the test. With `verbosity=detailed` it showed up in the raw runner output, between the xUnit lines, not under the test. Ask for an `ITestOutputHelper` in the constructor instead:

```csharp
using Xunit.Abstractions; // v2 only

public class CalculatorUnitTests(ITestOutputHelper output)
{
    [Theory]
    [InlineData(5, 2, 3)]
    public void Adding_inline(double expected, double number1, double number2)
    {
        output.WriteLine($"{number1} + {number2}");
        Assert.Equal(expected, new Calculator().Add(number1, number2));
    }
}
```

```
  Standard Output Messages:
 2 + 3
```

Shown for failed tests by default. For passing tests too: `dotnet test --logger "console;verbosity=detailed"`.

## Questions

> [!question]
> Which xUnit major version does `dotnet new xunit` give on SDK 10.0.115, and what is its status?

> [!answer]-
> v2 (`xunit` 2.9.3). It is in maintenance mode: critical fixes only. v3 (`xunit.v3`) is current.

> [!question]
> What must a `[ClassData]` class be?

> [!answer]-
> A class that implements `IEnumerable<object[]>`, or one that derives from `TheoryData<...>` for typed rows.

> [!question]
> You put `[Fact(Timeout = 100)]` on a synchronous test in xUnit v2. What happens?

> [!answer]-
> The test fails: `Tests marked with Timeout are only supported for async tests`. v3 supports timeouts on sync tests.

> [!question]
> `Assert.Throws<ArgumentException>` and the code throws `ArgumentNullException`. Pass or fail?

> [!answer]-
> Fail. `Throws<T>` needs exactly `T`. Use `ThrowsAny<T>` to accept subclasses.

> [!question]
> How do you write output from an xUnit test, and how do you see it for passing tests?

> [!answer]-
> Inject `ITestOutputHelper` into the test class constructor and call `WriteLine`. Run `dotnet test --logger "console;verbosity=detailed"`.

> [!question]
> A v3 project (`xunit.v3` 4.x) fails `dotnet test` on SDK 10 with "Testing with VSTest target is no longer supported". Fix?

> [!answer]-
> Add `global.json` with `"test": { "runner": "Microsoft.Testing.Platform" }` to use MTP mode.

## Sources

- [xUnit.net home](https://xunit.net/) (latest v2 2.9.3, v3 4.0.3; "Core Framework v2 is in maintenance mode")
- [What's new in v3](https://xunit.net/docs/getting-started/v3/whats-new) (Timeout on sync tests, `Assert.Skip`, `TestContext`, assembly fixtures)
- [Migrating from v2 to v3](https://xunit.net/docs/getting-started/v3/migration) (`xunit.v3` package, `OutputType Exe`, `ITestOutputHelper` moved to `Xunit`, `IAsyncLifetime` uses `ValueTask`)
- [Testing with `dotnet test`](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-with-dotnet-test) (VSTest mode is default; MTP mode via `global.json`)
- [Unit testing C# with xUnit](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-csharp-with-xunit)
- Price (2025), *Tools and Skills for .NET 10*, ch. 11: xUnit benefits pp. 422–423; attributes table 11.4, `Timeout`, `Skip` pp. 423–424; projects pp. 424–425; first tests and `dotnet test` pp. 426–428; theory data pp. 428–433; output pp. 434–437.
- Analyzer messages (`xUnit1000`, `xUnit1048`, `xUnit2021`) and `CS0619` are real build output.
- Every snippet and output run on .NET SDK 10.0.115, Linux x64, with `xunit` 2.9.3, `xunit.runner.visualstudio` 3.1.4. The v3 rows were checked with `xunit.v3` 4.0.3: the `dotnet test` error, MTP mode, sync `Timeout`, `xUnit1069`, `Assert.Skip`, `ITestOutputHelper` in `Xunit`, `ValueTask` in `IAsyncLifetime`, `dotnet run`.
