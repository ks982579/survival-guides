# xUnit Fixtures and Parallelism

Setup and teardown in xUnit v2: the constructor and `Dispose`, factory methods, `IAsyncLifetime`, class and collection fixtures, and which tests run in parallel. Basics are in [unit testing with xUnit](0008_unit_testing_xunit.md).

## One test class instance per test

xUnit creates a **new instance of the test class for every test**. There are no `[SetUp]`/`[TearDown]` attributes.

| Need | Put it in | Runs |
|---|---|---|
| Setup | Constructor | Before each test |
| Teardown | `IDisposable.Dispose()` | After each test |
| Async setup or teardown | `IAsyncLifetime.InitializeAsync()` / `DisposeAsync()` | Before / after each test |
| Expensive setup shared by one class | `IClassFixture<T>` | Once for the class |
| Shared by several classes | `ICollectionFixture<T>` | Once for the collection |

So a private field set in the constructor is fresh for every test. Tests in one class cannot share state through fields.

```csharp
public class CalculatorUnitTests : IDisposable
{
    private readonly ITestOutputHelper _output;

    public CalculatorUnitTests(ITestOutputHelper output)
    {
        _output = output;
        _output.WriteLine("ctor");
    }

    [Fact] public void Adding_2_and_2_gives_4() { /* ... */ }

    public void Dispose() => _output.WriteLine("Dispose");
}
```

```
  Standard Output Messages:
 ctor
 Dispose
```

## Prefer factory methods to constructor setup

The book and Microsoft both prefer helper methods to shared setup:

- Each test shows the setup it needs. Why hidden setup is hard to read: [scroll fatigue](../../javascript/testing/0001_setup_and_factory_functions.md#the-problem-scroll-fatigue).
- A change to shared setup cannot break tests that do not need it.
- A constructor that sets up fields for all tests grows and breaks the single responsibility principle.

```csharp
public class CommerceUnitTests
{
    private static Store CreateStore(int productId, int initialInventory)
    {
        Store store = new();
        store.AddInventory(productId, initialInventory);
        return store;
    }

    [Fact]
    public void Checkout_fails_when_inventory_is_low()
    {
        Store store = CreateStore(productId: 1, initialInventory: 10);
        Cart sut = new(store);
        sut.AddItems(productId: 1, quantity: 15);

        bool success = sut.Checkout();

        Assert.False(success);
        Assert.Equal(10, store.Inventory[1]);
    }
}
```

The values (`10`, `15`) stay visible in the test.

## Class fixture: `IClassFixture<T>`

For setup that is slow and safe to share: a database, a web host. xUnit creates `T` before the class's first test, injects it into every test's constructor, and disposes it after the last test.

```csharp
public class DatabaseFixture : IDisposable
{
    public DatabaseFixture() { /* create and seed the database */ }
    public void Dispose() { /* drop it */ }
}

public class ClassFixtureTests(DatabaseFixture db, ITestOutputHelper output) : IClassFixture<DatabaseFixture>
{
    [Fact] public void One() { /* uses db */ }
    [Fact] public void Two() { /* uses db */ }
}
```

Logged run (each test also records a random number set in the test class's constructor):

```
DatabaseFixture 1 created
Two: fixture 1, class instance 390
One: fixture 1, class instance 174
DatabaseFixture 1 disposed
```

One fixture, two test class instances. `WebApplicationFactory` is used this way: see [integration testing](0012_integration_testing_aspnet_core.md).

## Collection fixture: `ICollectionFixture<T>`

Shares one `T` across several classes. A **test collection** is a group of classes that share context.

```csharp
public class SharedServer : IAsyncLifetime
{
    public Task InitializeAsync() => Task.CompletedTask; // start the server
    public Task DisposeAsync() => Task.CompletedTask;    // stop it
}

[CollectionDefinition("Server")]                         // a marker class, no code
public class ServerCollection : ICollectionFixture<SharedServer> { }

[Collection("Server")]
public class ServerTestsA(SharedServer server) { [Fact] public async Task A() { /* ... */ } }

[Collection("Server")]
public class ServerTestsB(SharedServer server) { [Fact] public async Task B() { /* ... */ } }
```

- The `[CollectionDefinition]` class must be in the same assembly as the tests that use it.
- `IAsyncLifetime` gives async setup and teardown. It works on fixtures and on test classes.
- v2's `IAsyncLifetime` uses `Task`. v3's uses `ValueTask` and inherits `IAsyncDisposable`. v3 also adds assembly fixtures: one instance for every test in the assembly.

## Parallelism

| Rule (v2 default) | Effect |
|---|---|
| Each test class is its own collection | Unless `[Collection]` puts classes together |
| Tests in one collection | Run **one after another** |
| Different collections | Run **in parallel**, up to one thread per CPU thread |

Logged run: `B` and `C` overlap. `A` and `B` share the `Server` collection, so `A` waits for `B`.

```
09.256 C start      (class ParallelC: own collection)
09.256 B start      (collection Server)
09.557 C end
09.557 B end
09.562 A start      (collection Server)
09.862 A end
```

The book says xUnit runs tests "in parallel within the same test collection" (p. 423). That is backwards: within a collection tests are sequential. Collections run in parallel.

Turn parallelism off:

| Scope | v2 (and v3 before 4.0) | v3 4.0+ |
|---|---|---|
| Whole assembly | `[assembly: CollectionBehavior(DisableTestParallelization = true)]` | `[assembly: Parallelization(Mode = ParallelMode.None)]` |
| One collection | `[CollectionDefinition("Db", DisableParallelization = true)]` | Same |

With the assembly attribute, the run above became fully sequential. Turn it off when tests share an external resource that is not isolated (one database), or on a small CI machine with little memory.

## Questions

> [!question]
> Two tests are in the same class. Do they share the class's private fields?

> [!answer]-
> No. xUnit creates a new instance of the test class for every test, so the constructor runs before each test and fields are fresh.

> [!question]
> Why prefer factory methods to constructor setup?

> [!answer]-
> Each test shows the setup it needs, tests do not depend on shared setup they do not use, and the constructor does not grow into one fragile place for all tests.

> [!question]
> When is an `IClassFixture<T>` created and disposed?

> [!answer]-
> Created once before the class's first test, injected into each test's constructor, disposed after the class's last test.

> [!question]
> How do several test classes share one fixture?

> [!answer]-
> Make a `[CollectionDefinition("Name")]` class that implements `ICollectionFixture<T>`, in the same assembly. Put `[Collection("Name")]` on each test class and take `T` in their constructors.

> [!question]
> By default, which tests run in parallel?

> [!answer]-
> Tests in different collections (by default, different classes). Tests in the same collection run one after another.

> [!question]
> How do you turn off parallel test runs for a whole v2 test assembly?

> [!answer]-
> `[assembly: CollectionBehavior(DisableTestParallelization = true)]`.

## Sources

- [Shared context between tests](https://xunit.net/docs/shared-context) (new instance per test, constructor and `Dispose`, `IAsyncLifetime`, class, collection and v3 assembly fixtures, collection definitions in the same assembly)
- [Running tests in parallel](https://xunit.net/docs/running-tests-in-parallel) (collection per class, sequential within, parallel between, max threads = CPU threads, disabling, v3 4.0 `Parallelization` attribute)
- [Unit testing best practices: helper methods instead of setup and teardown](https://learn.microsoft.com/en-us/dotnet/core/testing/unit-testing-best-practices#use-helper-methods-instead-of-setup-and-teardown)
- Price (2025), *Tools and Skills for .NET 10*, ch. 11: parallel execution claim p. 423; setup and teardown pp. 435–437; controlling test fixtures and factory methods pp. 437–441. Ch. 12: sharing fixtures p. 465.
- Logs are real output from xUnit 2.9.3 on .NET SDK 10.0.115, Linux x64. The `IClassFixture`, `ICollectionFixture`, `IAsyncLifetime` and parallelism runs, and `DisableTestParallelization`, were checked by running. The factory-method test, `IAsyncLifetime` on a test class, and `DisableParallelization` on a v2 collection definition (compiles) were run too. The v3 `Parallelization` attribute was not run.
