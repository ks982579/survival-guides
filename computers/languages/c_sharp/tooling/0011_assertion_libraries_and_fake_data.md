# Assertion Libraries and Fake Data

Fluent assertion libraries (FluentAssertions, AwesomeAssertions, Shouldly) and their licences, and Bogus for generating test data. xUnit's own `Assert` is in [unit testing with xUnit](0008_unit_testing_xunit.md#common-asserts).

## Licences: FluentAssertions is paid for commercial use since v8

| Package | Latest (nuget.org, Nov 2026) | Licence | Namespace |
|---|---|---|---|
| FluentAssertions 8.x | 8.11.0 | Xceed licence: free for non-commercial and open-source use. **Commercial use needs a paid licence** | `FluentAssertions` |
| FluentAssertions 7.x | 7.2.2 | Apache 2.0. Xceed: "Version 7 will remain fully open-source indefinitely" and keeps getting fixes | `FluentAssertions` |
| **AwesomeAssertions** | 9.6.0 | Apache 2.0. "A fork of FluentAssertions controlled by the community." The licence "will never change" | `AwesomeAssertions` |
| **Shouldly** | 4.3.0 | BSD-3-Clause | `Shouldly` |

FluentAssertions 8.0.0 was released on 2025-01-14 with the licence change.

The book uses FluentAssertions and pins it below v8 in `Directory.Packages.props`:

```xml
<PackageVersion Include="FluentAssertions" Version="[7.2.0,8.0.0)" />
```

It also names AwesomeAssertions as a drop-in replacement. For a work project, pick AwesomeAssertions or Shouldly, or stay on FluentAssertions 7.

The book's warning quotes the owner as saying v8 "will only require a license when you use it in non-commercial projects" (p. 448). That is backwards: v8 is free for non-commercial use and paid for commercial use.

## AwesomeAssertions (FluentAssertions API)

Same API as FluentAssertions; only the namespace differs. `Should()` starts a chain; `.And` continues it.

```csharp
using AwesomeAssertions;
using AwesomeAssertions.Extensions; // 25.March(2024), 2.Hours()

string city = "Londo";
city.Should().StartWith("Lo").And.EndWith("on").And.HaveLength(6);
// Expected city to end with the same string, but they differ before index 5:
//        ↓ (actual)
//   "Londo"
//      "on"
//        ↑ (expected).

string[] names = ["Alice", "Bob", "Charlie"];
names.Should().HaveCountLessThan(4, "because the maximum items should be 3 or fewer");
names.Should().OnlyContain(name => name.Length <= 6);
// Expected names to contain only items matching (name.Length <= 6), but {"Charlie"} do(es) not match.

DateTime when = new(2024, 3, 25, 9, 30, 0);
when.Should().Be(25.March(2024).At(9, 30));
when.Should().BeAtLeast(2.Hours()).Before(new DateTime(2024, 3, 25, 11, 0, 0));
// Expected when <2024-03-25 09:30:00> to be at least 2h before <2024-03-25 11:00:00>, but it is behind by 1h and 30m.
```

Each comment is the failure message of the line above it, from a run where that line failed. With FluentAssertions 7.2.2, the `EndWith` message is the book's: `Expected city "Londo" to end with "on".`

| Assertion | Checks |
|---|---|
| `x.Should().Be(y)` | Equality |
| `x.Should().BeEquivalentTo(y)` | Property by property, recursively. Types may differ |
| `list.Should().HaveCount(3)`, `.Contain(x)`, `.OnlyContain(pred)` | Collections |
| `act.Should().Throw<T>().WithParameterName("id")` | `act` is an `Action` that must throw `T` |
| `..., "because ..."` | Optional reason, added to the message |

```csharp
var actual = new { Name = "Ann", Age = 30 };
actual.Should().BeEquivalentTo(new { Name = "Ann", Age = 31 });
// Expected property actual.Age to be 31, but found 30.
```

## Shouldly

One method per assertion, named `Should...`:

```csharp
using Shouldly;

string city = "Londo";
city.ShouldEndWith("on");
// Shouldly.ShouldAssertException : city
//     should end with
// "on"
//     but was
// "Londo"
```

## Bogus: fake data

Bogus (MIT licence) generates realistic fake data. `Faker<T>` holds one rule per property.

```csharp
using Bogus;

private static Faker<User> CreateUserFaker() => new Faker<User>()
    .UseSeed(42) // same data on every run
    .RuleFor(u => u.Id, f => f.IndexFaker + 1)
    .RuleFor(u => u.FirstName, f => f.Name.FirstName())
    .RuleFor(u => u.LastName, f => f.Name.LastName())
    .RuleFor(u => u.Email, (f, u) => f.Internet.Email(u.FirstName, u.LastName, "example.com")) // (f, u): uses earlier rules
    .RuleFor(u => u.DateOfBirth, f => f.Date.Past(yearsToGoBack: 30, refDate: DateTime.Now.AddYears(-18)));

[Fact]
public void Generated_adult_is_an_adult()
{
    UserService sut = new(Substitute.For<IEmailSender>());
    List<User> users = CreateUserFaker().Generate(3);
    foreach (User u in users) output.WriteLine($"{u.Id}, {u.FirstName} {u.LastName}, {u.Email}");

    Assert.All(users, u => Assert.True(sut.IsAdult(u)));
}
```

```
 1, Marcel Connelly, Marcel52@example.com
 2, Dewitt Reilly, Dewitt.Reilly@example.com
 3, Darrin Gerhold, Darrin.Gerhold@example.com
```

Two runs printed the same three users. The `"example.com"` provider keeps fake emails off real domains. The dates still move, because the rule uses `DateTime.Now`.

| `Faker<T>` member | Does |
|---|---|
| `RuleFor(prop, f => ...)` | Rule for one property. `(f, obj) => ...` also sees the object being built |
| `Generate()` / `Generate(n)` | One object / a `List<T>` of `n` |
| `GenerateBetween(min, max)` | A `List<T>` of a random length |
| `GenerateLazy(n)`, `GenerateForever()` | An `IEnumerable<T>`, finite or infinite |
| `Clone()` | Copy, so a test can change one rule without touching the original |
| `StrictMode(true)` | Throws if a property has no rule |
| `UseSeed(n)` | Deterministic data for this faker |

| Seed | Scope | Bogus README says |
|---|---|---|
| `Randomizer.Seed = new Random(42)` | Global, static | Easy, but adding code shifts values elsewhere |
| `faker.UseSeed(42)` | One faker | Better for unit tests |

Override one rule for one test with `Clone()`:

```csharp
User child = CreateUserFaker()
    .Clone()
    .RuleFor(u => u.DateOfBirth, f => f.Date.Past(yearsToGoBack: 10, refDate: DateTime.Now.AddYears(-8)))
    .Generate();
Assert.False(sut.IsAdult(child)); // passes
```

`StrictMode(true)` with only an `Id` rule:

```
Bogus.ValidationException: Validation was called to ensure all properties / fields have rules.
There are missing rules for Faker<T> 'User'.
=========== Missing Rules ===========
FirstName
LastName
Email
DateOfBirth
```

Common generators: `f.Name.FirstName()`, `f.Internet.Email()`, `f.Address.City()`, `f.Phone.PhoneNumber()`, `f.Date.Past(years, refDate)`, `f.Commerce.ProductName()`, `f.Finance.Amount()`, `f.Random.Int(18, 65)`, `f.Company.CompanyName()`.

## Questions

> [!question]
> Which FluentAssertions versions are free for commercial use? What are two free alternatives?

> [!answer]-
> Versions below 8 (7.x, Apache 2.0). v8+ needs a paid licence for commercial use. Free alternatives: AwesomeAssertions (Apache 2.0 fork, same API) and Shouldly (BSD-3-Clause).

> [!question]
> What does the book get wrong about the FluentAssertions v8 licence?

> [!answer]-
> It quotes v8 as needing a licence in non-commercial projects. It is the other way round: free for non-commercial use, paid for commercial use.

> [!question]
> How do you make Bogus produce the same data on every run, and which way is better for unit tests?

> [!answer]-
> A seed. `faker.UseSeed(n)` (local) is better than the global `Randomizer.Seed`, because new code elsewhere does not shift the values.

> [!question]
> A test needs one property generated differently from the shared `Faker<T>`. How, without breaking other tests?

> [!answer]-
> Call `Clone()` on the faker, then `RuleFor` the property on the copy.

> [!question]
> What does `StrictMode(true)` do?

> [!answer]-
> `Generate` throws a `ValidationException` listing every property that has no rule.

## Sources

- [FluentAssertions on nuget.org](https://www.nuget.org/packages/FluentAssertions) (8.11.0; free for open-source and non-commercial use, commercial use needs a licence); [Xceed Fluent Assertions FAQ](https://xceed.com/fluent-assertions-faq/) (v8 commercial subscription; "Version 7 will remain fully open-source indefinitely")
- [FluentAssertions releases](https://fluentassertions.com/releases/#800) ("Versions 8 and beyond are/will be free for open-source projects and non-commercial use, but commercial use requires a paid license"). Publish date 2025-01-14 from the NuGet registration API.
- [AwesomeAssertions on nuget.org](https://www.nuget.org/packages/AwesomeAssertions) (9.6.0, Apache-2.0, community fork)
- [Shouldly on nuget.org](https://www.nuget.org/packages/Shouldly) (4.3.0, BSD-3-Clause)
- [Bogus README](https://github.com/bchavez/Bogus) (MIT licence, `Faker<T>`, global vs local seed)
- Price (2025), *Tools and Skills for .NET 10*, ch. 11: FluentAssertions, the licence warning and the version pin pp. 447–448; string, collection and date assertions pp. 449–451; Bogus tables 11.6–11.7 pp. 451–453; Bogus example pp. 453–457.
- Every snippet run with AwesomeAssertions 9.6.0, Shouldly 4.3.0, FluentAssertions 7.2.2, Bogus 35.6.5, xUnit 2.9.3, .NET SDK 10.0.115, Linux x64. Messages are real output. The FluentAssertions 7.x version list is from `dotnet package search`. `GenerateBetween`, `GenerateLazy`, `GenerateForever` and the generator list are from the book and Bogus README, not run.
