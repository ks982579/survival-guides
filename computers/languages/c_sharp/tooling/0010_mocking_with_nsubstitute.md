# Mocking with NSubstitute

Replacing a dependency with a test double made by NSubstitute: return values, argument matchers, checking calls, async members, and exceptions. The kinds of double (mock, stub, fake) are in [testing basics](0007_testing_basics.md#kinds-of-test-double).

A double can only replace a dependency the class receives from outside. That is what constructor injection gives you: see [dependency injection](../packages/0009_dependency_injection.md).

## Libraries

| Library | Licence | Style | Note |
|---|---|---|---|
| **NSubstitute** | BSD-3-Clause | `sub.Method(1).Returns(2)` | Used by the book |
| Moq | BSD-3-Clause | `mock.Setup(m => m.Method(1)).Returns(2)`, pass `mock.Object` | See below |
| FakeItEasy | MIT | `A.CallTo(() => fake.Method(1)).Returns(2)` | |

**Moq and SponsorLink.** Moq 4.20.0 (August 2023) added SponsorLink (PR #1363), a closed-source dependency meant to thank the project's sponsors. Developers objected to what it did during the build; the book quotes a complaint that it "scrapes your Git email and phones it home". Days later it was removed: the 4.20.2 release notes say "Remove SponsorLink since it breaks MacOS restore", and 4.20.69 lists "Removed SponsorLink". The book says many organisations moved to NSubstitute after this.

Package: `dotnet add package NSubstitute` (6.2.0 here). Add `NSubstitute.Analyzers.CSharp` too: it catches mistakes at build time (below).

## Create a substitute and set return values

The book's SUT: `UserService` takes an `IEmailSender` and sends a welcome email in `CreateUser`.

```csharp
public interface IEmailSender { bool SendEmail(string to, string subject, string body); }

public class UserService(IEmailSender emailSender)
{
    public bool CreateUser(string email, string password)
        => emailSender.SendEmail(to: email, subject: "Welcome!", body: "Your account is created.");
}
```

```csharp
using NSubstitute;

[Fact]
public void Creating_a_user_sends_one_welcome_email()
{
    IEmailSender emailSender = Substitute.For<IEmailSender>();
    emailSender.SendEmail(Arg.Any<string>(), Arg.Any<string>(), Arg.Any<string>()).Returns(true);
    UserService sut = new(emailSender);

    bool result = sut.CreateUser("user@example.com", "password");

    Assert.True(result);
    emailSender.Received(1).SendEmail("user@example.com", "Welcome!", Arg.Any<string>());
    emailSender.DidNotReceive().SendEmail("other@example.com", Arg.Any<string>(), Arg.Any<string>());
}
```

To configure a call, make the call on the substitute, then chain `.Returns(...)`.

| Member | Does |
|---|---|
| `Substitute.For<IThing>()` | Creates a substitute. For an abstract class with constructor parameters: `Substitute.For<Named>("box")` |
| `.Returns(value)` | Value to return for that call. `.Returns(1, 2, 3)` returns them in order, then repeats the last: `1, 2, 3, 3` |
| `.Returns(call => ...)` | Computes the value. `call.ArgAt<string>(0)` reads an argument |
| `.Received(n).Method(...)` | Asserts the call happened exactly `n` times. `Received()` means at least once |
| `.DidNotReceive().Method(...)` | Asserts the call never happened |
| `.When(x => x.Method(...)).Do(call => ...)` | Runs code when the call happens. For `void` members and side effects |

A call nobody configured returns the default: `SendEmail(...)` on a fresh substitute returned `false`.

## Argument matchers

| Matcher | Matches |
|---|---|
| A plain value: `"user@example.com"` | That value (`Equals`) |
| `Arg.Any<string>()` | Anything of that type. `null` matched too, in a run |
| `Arg.Is<string>(s => s.EndsWith("example.com"))` | Values for which the predicate is `true` |
| `Arg.Is("x")` | Same as a plain value. Needed only when NSubstitute cannot tell which matcher goes with which argument |

The book writes `Args.Any<T>` and `Args.Is<T>` (pp. 444–445). The class is `Arg`.

```csharp
emailSender.When(x => x.SendEmail(Arg.Is<string>(s => s.EndsWith("example.com")), Arg.Any<string>(), Arg.Any<string>()))
    .Do(call => output.WriteLine($"Email to {call.ArgAt<string>(0)}"));
```

## Failure messages

A `Received` that does not match lists the calls that did happen, with `*` around the arguments that differ:

```
NSubstitute.Exceptions.ReceivedCallsException : Expected to receive exactly 1 call matching:
	SendEmail("b@x.com", any String, any String)
Actually received no matching calls.
Received 1 non-matching call (non-matching arguments indicated with '*' characters):
	SendEmail(*"a@x.com"*, "Hi", "body")
```

## Async members and exceptions

```csharp
using NSubstitute;
using NSubstitute.ExceptionExtensions; // Throws, ThrowsAsync

public interface IUserRepository { Task<User?> FindAsync(int id); }

public class Greeter(IUserRepository repository)
{
    public async Task<string> GreetAsync(int id)
        => await repository.FindAsync(id) is User user ? $"Hello, {user.FirstName}" : "Who?";
}

[Fact]
public async Task Async_member_returns_configured_value()
{
    IUserRepository repository = Substitute.For<IUserRepository>();
    repository.FindAsync(1).Returns(new User { FirstName = "Ann" }); // no Task.FromResult needed
    Greeter sut = new(repository);

    Assert.Equal("Hello, Ann", await sut.GreetAsync(1));
    Assert.Equal("Who?", await sut.GreetAsync(2)); // not configured: a completed Task with null
}

[Fact]
public async Task Throwing_dependency()
{
    IUserRepository repository = Substitute.For<IUserRepository>();
    repository.FindAsync(Arg.Any<int>()).ThrowsAsync(new TimeoutException("db down"));

    var ex = await Assert.ThrowsAsync<TimeoutException>(() => new Greeter(repository).GreetAsync(1));
    Assert.Equal("db down", ex.Message);
}
```

- `.Returns(value)` on a `Task<T>` member wraps the value in a completed task.
- `.Throws(ex)` for sync members, `.ThrowsAsync(ex)` for async ones. Both are in `NSubstitute.ExceptionExtensions`. The book's alternative: `.Returns(x => { throw new Exception(); })`.

## Substitute interfaces, not classes

NSubstitute can only intercept interface members and `virtual`, `abstract` or `override` members. A non-virtual class member runs the real code.

```csharp
public class Clock { public int Hour() => DateTime.Now.Hour; }

Clock clock = Substitute.For<Clock>();
clock.Hour().Returns(9);
```

```
warning NS1000: Member Hour can not be intercepted. Only interface members and virtual, overriding, and abstract members can be intercepted.
NSubstitute.Exceptions.CouldNotSetReturnDueToNoLastCallException : Could not find a call to return from.
```

The warning is from `NSubstitute.Analyzers.CSharp`, at build time. The exception is at run time.

Code that reads `DateTime.Now` directly cannot be controlled from a test. Microsoft's fix is to make a [seam](../../../software_testing/0013_legacy_code_and_production.md#seams): hide the static call behind an interface and inject it.

## Questions

> [!question]
> How do you make a substitute's method return a value in NSubstitute?

> [!answer]-
> Call the method on the substitute with the arguments (or matchers), then chain `.Returns(value)`: `calc.Add(2, 3).Returns(5)`.

> [!question]
> How do you assert that `SendEmail` was called exactly once with a given address?

> [!answer]-
> `emailSender.Received(1).SendEmail("user@example.com", Arg.Any<string>(), Arg.Any<string>());`

> [!question]
> What does an unconfigured call on a substitute return?

> [!answer]-
> The default value: `false` for `bool`, and for `Task<User?>` a completed task with `null`.

> [!question]
> `Substitute.For<Clock>()` and `clock.Hour().Returns(9)`, where `Hour` is not virtual. What happens?

> [!answer]-
> The analyzer warns `NS1000` (cannot be intercepted). At run time `Returns` throws `CouldNotSetReturnDueToNoLastCallException`. Substitute an interface, or make the member virtual.

> [!question]
> How do you make an async member throw?

> [!answer]-
> `.ThrowsAsync(exception)` from `NSubstitute.ExceptionExtensions`.

## Sources

- [NSubstitute: getting started](https://nsubstitute.github.io/help/getting-started/), [return values](https://nsubstitute.github.io/help/set-return-value/), [argument matchers](https://nsubstitute.github.io/help/argument-matchers/), [checking received calls](https://nsubstitute.github.io/help/received-calls/), [throwing exceptions](https://nsubstitute.github.io/help/throwing-exceptions/), [how NSubstitute works (virtual members)](https://nsubstitute.github.io/help/how-nsub-works/)
- [NSubstitute on nuget.org](https://www.nuget.org/packages/NSubstitute) (6.2.0, BSD-3-Clause)
- [Moq releases](https://github.com/devlooped/moq/releases) (SponsorLink added in 4.20.0 by PR #1363, removed in 4.20.2 by PR #1375; 4.20.69 lists "Removed SponsorLink"), [PR #1363](https://github.com/devlooped/moq/pull/1363)
- Licences from nuget.org: [Moq](https://www.nuget.org/packages/Moq) BSD-3-Clause, [FakeItEasy](https://www.nuget.org/packages/FakeItEasy) MIT
- [Unit testing best practices: seams](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-best-practices#handle-stub-static-references-with-seams)
- Price (2025), *Tools and Skills for .NET 10*, ch. 11: mocking concepts p. 442; libraries and the Moq warning pp. 443–444; NSubstitute API table 11.5 pp. 444–445; `UserService` example pp. 445–447; exercise 11.2 pp. 457–458.
- Every snippet run with NSubstitute 6.2.0, NSubstitute.Analyzers.CSharp 1.0.17, xUnit 2.9.3, .NET SDK 10.0.115, Linux x64. The messages shown are real output. `Returns(1, 2, 3)`, `Arg.Any` with `null`, and an abstract class with constructor arguments were run too.
