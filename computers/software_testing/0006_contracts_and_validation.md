# Contracts and Validation

What a method requires and promises (its contract), how each part turns into a test, and where input validation belongs in a .NET web API.

## The three parts of a contract

Design by contract comes from Bertrand Meyer. Caller keeps the pre-conditions, method keeps the rest.

| Part | Must hold | Who breaks it when it fails |
|---|---|---|
| **Pre-condition** | Before the call | The caller |
| **Post-condition** | After the call, if the pre-conditions held | The method |
| **Invariant** | Before and after every public call. May break briefly inside one | The class |

```csharp
public sealed class PointsAccount
{
    public PointsAccount(int openingBalance)
    {
        ArgumentOutOfRangeException.ThrowIfNegative(openingBalance);
        Balance = openingBalance;
    }

    public int Balance { get; private set; }

    public bool CanRedeem(int points) => points <= Balance;

    public int Redeem(int points)
    {
        ArgumentOutOfRangeException.ThrowIfNegativeOrZero(points);                              // pre
        if (!CanRedeem(points)) throw new InvalidOperationException("Not enough points.");      // pre

        int before = Balance;
        Balance -= points;

        Debug.Assert(Balance == before - points, "post-condition");
        Debug.Assert(Balance >= 0, "invariant");
        return Balance;
    }
}
```

`private set` protects the invariant: outside code cannot set a negative balance.

## From contract to tests

| Contract part | Test it by | Example |
|---|---|---|
| Pre-condition | Values on both sides of its [boundary](0001_choosing_test_cases.md) | `0` throws, `1` works |
| Post-condition | Assert the exact promise, not a part of it | Balance is `99`, not "is positive" |
| Invariant | Check it after calls that push at it, and after a call that **failed** | Redeem all 100. Redeem 101: balance is still 100 |

```csharp
[Theory]
[InlineData(0)]
[InlineData(-1)]
public void Redeem_rejects_non_positive_points(int points)
{
    PointsAccount account = new(openingBalance: 100);
    Assert.Throws<ArgumentOutOfRangeException>(() => account.Redeem(points));
    Assert.Equal(100, account.Balance);
}

[Fact]
public void Redeem_rejects_more_than_the_balance_and_changes_nothing()
{
    PointsAccount account = new(openingBalance: 100);
    Assert.Throws<InvalidOperationException>(() => account.Redeem(101));
    Assert.Equal(100, account.Balance);
}

[Theory]
[InlineData(1, 99)]
[InlineData(100, 0)]
public void Redeem_lowers_the_balance_by_exactly_the_points(int points, int expected)
{
    PointsAccount account = new(openingBalance: 100);
    Assert.Equal(expected, account.Redeem(points));
    Assert.Equal(expected, account.Balance);
}
```

Compare a weak test: `Redeem(10)` on a balance of 100, then `Assert.True(result >= 0)`. I put three bugs in `Redeem`, one at a time:

| Bug | Weak test | Contract tests |
|---|---|---|
| Accepts `0` (`ThrowIfNegative`) | Passes | **Fail**: `points: 0` |
| Refuses the exact balance (`<` for `<=`) | Passes | **Fail**: `points: 100` |
| Changes the balance, then throws | Passes | **Fail**: "changes nothing" |

For many random call sequences against an invariant, use [property-based testing](0005_property_based_testing.md).

Contracts do not replace tests. `Balance >= 0` can hold while the balance is wrong. A contract stops the program close to the bug. A test checks that the value is right.

## Exception or `Debug.Assert`?

| | Guard that throws | `Debug.Assert` |
|---|---|---|
| Release build | Runs | Call is compiled out |
| On failure, app | Exception, can be handled | Process ends: `Process terminated. Assertion failed.` (Debug build) |
| On failure, under `dotnet test` | Exception | Test fails: `Trace/Debug.Assert() Failure: <message>` (Debug build) |
| Good for | Pre-conditions of public methods | Post-conditions and invariants: "only a bug gets here" |

- `dotnet test -c Release` skips every `Debug.Assert`. A test that failed on one in Debug passed in Release.
- Never put work inside the condition: `Debug.Assert(list.Remove(x))` removes nothing in Release.
- Book: exceptions for libraries, and when you are not sure the data was checked. Asserts for business classes behind a validated edge. Java's `assert` is a run-time switch; C#'s is decided at compile time.
- Code Contracts (`Contract.Requires`, `Contract.Ensures`) is not supported on .NET 5+. Microsoft points to nullable reference types instead.
- Guard helpers: [exceptions in functions](../languages/c_sharp/language/0006_exceptions_in_functions.md).

Book: rarely write tests for the assertions themselves; tests of the behaviour run them. **Do** write tests for validation. A guard on a public method is documented behaviour, so I test it.

### Throw, or return a soft value?

| Choice | Use when | Test |
|---|---|---|
| Throw | It should never happen, or the caller can do nothing useful | The exception |
| Soft value, e.g. an empty string for null | The caller can safely carry on | The exact value |

Trap: a soft value that is also a real answer. If `0` means both "no tax" and "bad input", the caller cannot tell them apart. Book pp. 100–101, 113.

## Changing a contract

| Change | Pre-condition | Post-condition |
|---|---|---|
| **Stronger** (stricter) | Breaks callers | Safe |
| **Weaker** (looser) | Safe | Breaks callers |

Subclasses and interface implementations follow the same rule: see [Liskov substitution](../software_design/0000_solid_principles.md#l-liskov-substitution). A caller's stubs still promise the old contract, so its tests stay green: see [stale doubles](0007_when_to_use_test_doubles.md#the-double-that-lies).

### One contract, several implementations

Write the tests once against the interface. Run them against each implementation. Google's book calls these **contract tests**.

```csharp
public interface ITagStore
{
    void Add(string tag);          // throws InvalidOperationException if the tag exists
    IReadOnlyList<string> All();   // alphabetical
}

public abstract class TagStoreContract
{
    protected abstract ITagStore CreateStore();

    [Fact]
    public void Adding_a_tag_twice_throws()
    {
        ITagStore store = CreateStore();
        store.Add("a");
        Assert.Throws<InvalidOperationException>(() => store.Add("a"));
    }
}

public class SqliteTagStoreTests : TagStoreContract { protected override ITagStore CreateStore() => new SqliteTagStore(); }
public class InMemoryTagStoreTests : TagStoreContract { protected override ITagStore CreateStore() => new InMemoryTagStore(); }
```

My first `InMemoryTagStore` used `HashSet.Add` and ignored its `false`. SQLite has a primary key. Result: `SqliteTagStoreTests` passed, `InMemoryTagStoreTests` failed. Without the shared test, every test using that fake would accept duplicates.

## Validation is not a contract

| | Validation | Contract |
|---|---|---|
| Guards against | Bad input from outside. Expected | A bug in our code. Not expected |
| On failure | Tell the user, list **all** problems | Stop. Log it |
| HTTP result | `4xx` | `500` |
| Lives | At the edge: endpoint, message handler, file import | In the domain class |

You need both. Book: avoid checking everything twice; repeat a check only when breaking it would do real damage.

### Where each check goes in a web API

| Check | Example | Where | Result |
|---|---|---|---|
| Shape | `"abc"` for an `int`, no body | Model binding | `400` |
| Range, length, format | `points` from 1 to 10 000 | Validation on the request type | `400` with field names |
| Rule that needs stored data | Enough points? | Use case or domain, mapped by the endpoint | `409` here. `404` or `422` elsewhere |
| Must never happen | Negative balance | Guard or assert in the domain | `500`, and a bug to fix |

React form checks help the user. They protect nothing: anyone can call the API directly. OWASP: validate on the server even when the browser checks the same fields.

```csharp
app.MapPost("/redemptions", (RedeemRequest request, PointsAccount account) =>
    account.CanRedeem(request.Points)
        ? Results.Ok(account.Redeem(request.Points))
        : Results.Problem(title: "Not enough points.", statusCode: StatusCodes.Status409Conflict));

public record RedeemRequest([Range(1, 10_000)] int Points);
```

Setup and its traps are in [responses and validation](../languages/c_sharp/asp_net_core/0004_minimal_api_responses_and_validation.md#validation-net-10). Same requests, balance 100, with validation on and off (`.DisableValidation()`):

| Body | Validation on | Validation off |
|---|---|---|
| `{"points":0}` | `400`, `"errors":{"Points":[...]}` | **`500`**: the domain guard threw |
| `{"points":101}` | `409` | `409` |

A `500` for bad input means the edge let it through and the contract caught it.

### Testing it

Test the rule list in fast tests, and the wiring through HTTP: validation can be silently off, and only a request shows it.

```csharp
[Theory]
[InlineData(0)]
[InlineData(-1)]
[InlineData(10_001)]
public async Task Points_outside_the_range_give_400_and_name_the_field(int points)
{
    await using WebApplicationFactory<Program> factory = new();
    HttpResponseMessage response = await factory.CreateClient().PostAsJsonAsync(
        "/redemptions", new { points }, TestContext.Current.CancellationToken);

    Assert.Equal(HttpStatusCode.BadRequest, response.StatusCode);
    Assert.Contains("\"Points\"", await response.Content.ReadAsStringAsync(TestContext.Current.CancellationToken));
    Assert.Equal(100, factory.Services.GetRequiredService<PointsAccount>().Balance); // nothing changed
}
```

`TestContext.Current` is new in xUnit v3. Without the token, analyzer `xUnit1051` gives a warning.

**Environment trap.** `WebApplicationFactory` runs as `Development`. There, a binding failure throws `BadHttpRequestException` ([why](../languages/c_sharp/asp_net_core/0003_minimal_api_routes_and_binding.md#parameter-binding)). With `app.UseExceptionHandler()` on, `{"points":"abc"}` gave `500` in Development and `400` in Production. Fix (ASP.NET Core 9+), then both gave `400`: set `StatusCodeSelector` in `ExceptionHandlerOptions` to return `bad.StatusCode` when `ex is BadHttpRequestException bad`, else `500`.

## In an existing suite

| Look for | Good sign | Bad sign |
|---|---|---|
| Guards (`throw`, `ThrowIf...`) | Each has a test with a value that trips it | Only valid values are used |
| Result assertions | Exact value from the promise | `NotNull`, `>= 0` |
| Failed calls | State checked afterwards | Only the exception is checked |
| Validated request fields | One test per rule: `400`, field name, nothing saved | Only the happy path. Or it accepts any failure status |
| Stored-data rules | A `409`/`404` test each | Missing |
| Interfaces with a hand-written fake | Fake and real share contract tests | Fake has no tests |

## Questions

> [!question]
> A pre-condition fails. A post-condition fails. Who has the bug in each case?

> [!answer]-
> Pre-condition: the caller. Post-condition: the method itself.

> [!question]
> `Redeem(101)` throws on a balance of 100. What else must the test check?

> [!answer]-
> That the balance is still 100. A bug that changes state and then throws passes a test that only checks the exception.

> [!question]
> Why can a test that fails on a `Debug.Assert` pass in CI?

> [!answer]-
> CI may run `dotnet test -c Release`. `Debug.Assert` calls are compiled out of Release builds.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 4: pre- and post-conditions pp. 98–99; asserts pp. 99–100; strong and weak pp. 100–101, 110; invariants pp. 102–105; changing contracts and LSP pp. 105–109; contracts and testing p. 109; validation or contracts pp. 110–112; asserts or exceptions pp. 112–113; tests for contracts and validation p. 114.
- [Debug.Assert](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.debug.assert?view=net-10.0)
- [Code Contracts](https://learn.microsoft.com/en-us/dotnet/framework/debug-trace-profile/code-contracts) (not supported in .NET 5+)
- [Parameter binding: binding failures](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/minimal-apis/parameter-binding?view=aspnetcore-10.0), [StatusCodeSelector](https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.builder.exceptionhandleroptions.statuscodeselector?view=aspnetcore-10.0) (ASP.NET Core 9+)
- [OWASP Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) (server-side validation required)
- [Software Engineering at Google, ch. 13](https://abseil.io/resources/swe-book/html/ch13.html) (contract tests for fakes)
- Every example run on .NET SDK 10.0.116, xunit.v3 4.0.4, Linux x64. The three bugs were put in `Redeem` and the tests run each time.
