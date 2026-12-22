# When to Use Test Doubles

What to replace, what to keep real, what each double costs, and how to spot a test that only tests its own mocks. The kinds of double are in [testing basics](../languages/c_sharp/tooling/0007_testing_basics.md#kinds-of-test-double). The syntax is in [NSubstitute](../languages/c_sharp/tooling/0010_mocking_with_nsubstitute.md) and, for TypeScript, [stubs and mocks](../languages/javascript/testing/0003_stubs_and_mocks.md).

## The trade

| A double gives | A double costs |
|---|---|
| Control: any answer, any exception | Realism: classes that do not fit together still pass |
| Speed: no database, no network | Coupling: the test knows how the code does its job |
| One suspect when the test fails | Upkeep: someone must keep it equal to the real thing |

Default to the real thing. Use a double when the real one is slow, not deterministic, outside your control, or cannot be made to fail on demand.

## Replace or keep?

| Dependency | In a unit test | Because |
|---|---|---|
| Entity, `record`, value object | **Real** | Cheap to create. Mocking one is more work and hides its rules |
| Entity that needs many others to build | Book's exception: a double is fine (p. 161) | Setup would hide the test |
| `List<T>`, `string`, LINQ, pure helper | **Real** | Fast and deterministic |
| Another class with only logic | **Real** by default. Book: double it if it is complex and has its own tests | You test that they fit together |
| Clock | **Fake**: `FakeTimeProvider` | Not deterministic. See [testability](0008_designing_for_testability.md#the-clock-timeprovider) |
| Your own port to a payment API, mail, queue | **Double** | Slow, outside your control, has side effects |
| Repository interface that you own | **Double** in tests of the logic above it | Its queries need their own test on a real database |
| Any dependency, to test its failure | **Stub that throws** | Real timeouts are hard to cause |

A double moves the risk. It does not remove it. **Each thing you replace needs its own [integration test](0009_integration_tests.md).**

### EF Core

Microsoft's advice for `DbContext`:

| Approach | Advice |
|---|---|
| Real database, same engine as production | Start here. Needed in any case |
| Repository interface, stubbed | The recommended double. It must not return `IQueryable` |
| SQLite in memory | Only if a repository is not an option. Behaves differently: SQL Server compares strings case-insensitively by default, SQLite does not |
| EF in-memory provider | "Highly discouraged". No transactions, no raw SQL |
| Mocked `DbSet` for queries | Avoid. LINQ runs in .NET, not as SQL |

Osherove gives the same advice for any in-memory database: harder to set up than a stub, and weaker proof than the real one. Use a stub in unit tests and the real database in integration tests, unless you use only a small, standard part of SQL (p. 16).

Which database to use: [integration testing with databases](../languages/c_sharp/tooling/0013_integration_testing_databases.md#which-database-to-test-against).

## Do not mock what you do not own

A mock of a library says what you **think** the library does. An upgrade changes the library, not the mock.

1. Wrap it in a small interface in your own words: `IRateSource.GetAsync("USD")`.
2. Double that interface everywhere else.
3. Test the wrapper against the real library.

Give the wrapper only the methods your code needs, not a copy of the library ([interface segregation](../software_design/0000_solid_principles.md#i-interface-segregation)). A new version of the library then changes one file, not every test (Osherove, pp. 100–101, 109).

For an `HttpClient` wrapper, keep the real `HttpClient` and replace only its handler. URL building, status handling and JSON parsing then really run:

```csharp
public class StubHandler(HttpStatusCode status, string body) : HttpMessageHandler
{
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
        => Task.FromResult(new HttpResponseMessage(status)
        {
            Content = new StringContent(body, Encoding.UTF8, "application/json")
        });
}

RateClient client = new(new HttpClient(new StubHandler(HttpStatusCode.OK, """{"value":1.25}"""))
{
    BaseAddress = new Uri("http://x/")
});
Assert.Equal(1.25m, await client.GetAsync("USD"));
```

The body is still your guess at what the service sends. Only a call to the real service checks that.

## Check the result, or check the call?

| The code's job is to | Check | How |
|---|---|---|
| Work something out | **State**: return value, or state after | `Assert.Equal` |
| Tell another system something (command) | **Interaction**: the call, with its real arguments | `Received(1).Send("ann@example.com", "...")` |
| Ask for data (query) | Nothing. It is a stub | Its effect shows in the result |

Verifying a query is noise: if the code did not ask, the result is wrong anyway.

One dependency can be both. A payment API takes the charge (command) and answers "declined" (query). In each test, use it as one of the two: stub the answer, or check the call.

**A loop that calls another system needs two more tests** (pp. 152, 157–158). One item fails: the others must still be sent, and the failure reported. Nothing to send: `DidNotReceive()`.

```csharp
billing.When(b => b.Send(second)).Do(_ => throw new TimeoutException());
Assert.Equal([second], sender.SendAll([first, second, third])); // returns the failed ones
billing.Received(1).Send(third);                                // the one after the failure
```

### How many mocks?

A **mock** here is a double the test asserts on. Osherove's rules (pp. 88–89, 118–119):

| Rule | Why |
|---|---|
| Any number of stubs, usually **one mock** per test | Each mock is a separate requirement. If the first check fails, the later ones do not run |
| Mocks in about 2–5% of tests, near zero in functional code | Most code returns a value or changes state. Check that instead |

The 2–5% is one author's experience, not a study. My view: code that mainly sends messages needs more. Aniche allows [several assertions for one behaviour](0011_good_tests_and_test_smells.md); Osherove is stricter when they check calls.

Mocking libraries (Osherove: **isolation frameworks**, because they make stubs too, p. 104) make every check easy, so tests collect checks nobody needs:

| Trap | Instead |
|---|---|
| Checks that one internal method called another | Check what comes out: result, state, or call to another system |
| Checks a call because it can | Name the requirement first. No name, no check |
| Two mocks, and a name like `Order_works` | One test per outcome, each with its own name |
| So many doubles that the test is hard to read | Remove checks, or split the test |

Too many checks on calls is **overspecification**: see [maintaining tests](0016_maintaining_tests.md#overspecification).

## Tests that test the mock

### Nothing real runs

```csharp
IFeeTable fees = Substitute.For<IFeeTable>();
fees.DailyFee("dvd").Returns(0.50m);
Assert.Equal(0.50m, fees.DailyFee("dvd")); // passes. Tests NSubstitute
```

Longer version: the service only passes the stub's value on, and the test asserts that value. Test: **delete the body of the method under test. Does the test fail?** [Mutation testing](0004_mutation_testing.md) asks this for you.

### The assertion accepts anything

This service writes the wrong number in the mail:

```csharp
mailer.Send(email, $"{loan.Title} is {loan.MemberId} days late"); // should be DaysLate
```

| Assertion | Result |
|---|---|
| `mailer.Received(1).Send(Arg.Any<string>(), Arg.Any<string>())` | **Passes** |
| `mailer.Received(1).Send("ann@example.com", "Dune is 3 days late")` | Fails: `Send("ann@example.com", *"Dune is 1 days late"*)` |

### The double that lies

`EmailOf` used to return `null` for a member with no email. Someone changed it to return `""`. The service still checks `if (email is null) continue;`.

| Test | Result |
|---|---|
| Directory stubbed: `members.EmailOf(2).Returns((string?)null)` | **Passes** |
| Same test, real directory | Fails: received `Send("", "Dune is 3 days late")` |

The stub kept the old [contract](0006_contracts_and_validation.md#changing-a-contract). Defences:

- One test above unit level that uses the real pair.
- [Contract tests](0006_contracts_and_validation.md#one-contract-several-implementations) shared by the real class and a hand-written fake.
- When a contract changes, search for every double of that interface: `Substitute.For<IMemberDirectory>`.

### The test that copies the code

I changed the service to look up all emails in one call (`EmailsOf`) instead of one per loan. Same mails sent. Same test, three styles:

| Style | Before | After refactoring |
|---|---|---|
| Mock: `members.Received(1).EmailOf(1)` | Passes | **Fails** |
| Stub `EmailOf`, then check the mails | Passes | **Fails**: `EmailsOf` is not configured |
| Fake directory (a dictionary), then check the mails | Passes | Passes |

Stubs know which method is called. A fake only knows the data.

## Where the experts differ

| Question | Aniche (book) | *Software Engineering at Google* |
|---|---|---|
| Real or double? | Real when practical | Real if fast, deterministic, with simple dependencies |
| Cannot use the real one | Mock or stub. Rarely a fake: it can drift too | Prefer a fake, with its own contract tests |
| Interaction tests | Good when the interaction is the point | Only for calls that change state. Prefer state |

Osherove also starts from return values and state, and uses a mock only when nothing else shows the behaviour (p. 120). That book counts two kinds of double, stub and mock, and calls an in-memory database a stub (p. 64). Here it is a fake.

The classical and mockist schools are in [testing basics](../languages/c_sharp/tooling/0007_testing_basics.md#what-makes-a-test-good). Book: a class that forces many doubles on its tests may be badly designed. See [signs of hard-to-test code](0008_designing_for_testability.md#signs-in-the-tests).

## In an existing suite

| Look for | Bad sign |
|---|---|
| What the assertion reads | A value the test itself put in `.Returns(...)`, unchanged |
| `Arg.Any` inside `Received` | On an argument the code computes |
| `Received` on a method that returns data | Verifies a query |
| `Substitute.For<T>` | `T` is an entity, a `DbSet`, or a library type |
| Lines of `.Returns` against lines of assert | Mostly setup |
| `Received` on several doubles in one test | Several requirements in one test |
| `.Throws`/`ThrowsAsync` | Never used: failure of the dependency is untested |
| Each doubled port | No integration test for the real one |

The first is fatal: the test cannot fail for a real bug. The others weaken it.

## Questions

> [!question]
> Name four reasons to replace a dependency with a double.

> [!answer]-
> It is slow, not deterministic, outside your control, or cannot be made to fail on demand.

> [!question]
> A test stubs a repository. What test must exist somewhere else?

> [!answer]-
> An integration test of the real repository against a real database. A double moves the risk; it does not remove it.

> [!question]
> How do you check quickly whether a test only tests its mocks?

> [!answer]-
> Delete the body of the method under test. If the test still passes, it tests nothing real.

> [!question]
> `Received(1).Send(Arg.Any<string>(), Arg.Any<string>())` passes. What bug can it miss?

> [!answer]-
> Wrong arguments: a wrong address or a wrong text. It only proves that one call happened.

> [!question]
> Why does a fake survive a refactoring that breaks a stub?

> [!answer]-
> A stub is set up per method, so it knows which method the code calls. A fake holds the data and answers any method.

> [!question]
> Why one mock per test, but many stubs?

> [!answer]-
> Each mock checks a separate requirement, and a failed check hides the ones after it. Stubs only bring data in, and nobody asserts on them.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 6: why doubles pp. 141–143; stub queries, mock commands pp. 152–153; exceptions pp. 157–158; disadvantages pp. 159–160; what to mock pp. 160–164; types you do not own pp. 166–168; the Google guidelines and the author's view pp. 168–169.
- Osherove (2024), *The Art of Unit Testing*, 3rd ed.: in-memory databases p. 16; incoming and outgoing dependencies pp. 62–64; one mock per test pp. 88–89; interfaces you own, shaped to your needs pp. 100–101; wrapping a library p. 109; traps of mocking libraries pp. 117–119; summary p. 120.
- [Software Engineering at Google, ch. 13: Test Doubles](https://abseil.io/resources/swe-book/html/ch13.html)
- [EF Core: choosing a testing strategy](https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy)
- Every result in the tables was run: NSubstitute 6.2.0, xunit.v3 4.0.4, .NET SDK 10.0.116, Linux x64.
