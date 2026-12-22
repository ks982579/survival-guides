# Integration Tests

When a larger test is worth its cost, what it must assert that a unit test cannot, and how to choose rows for a SQL test. Setup lives elsewhere: [`WebApplicationFactory`](../languages/c_sharp/tooling/0012_integration_testing_aspnet_core.md), [test databases](../languages/c_sharp/tooling/0013_integration_testing_databases.md), [Testcontainers](../languages/c_sharp/tooling/0014_testcontainers.md). Browser tests are in [end-to-end tests](0010_end_to_end_tests.md).

The examples use a small tool-hire API on EF Core and PostgreSQL.

## When a larger test is worth it

| Situation | Why a unit test is not enough | Example |
|---|---|---|
| **Behaviour made by several classes together** | Each class is right. The combination can still be wrong | Price rules that are summed into one total |
| **Class called by a framework** | Faking the framework's calls tests your guess about the framework | EF Core query, middleware, model binding, a plugin |
| **Class that talks to something outside** | The logic is in the other system's language | SQL, HTTP, files, queues |

If a unit test can prove it, use a unit test. Book: cover everything at unit level, then the most important behaviour again in larger tests. Kent C. Dodds disagrees on the balance: he puts most effort into integration tests.

Ask before writing one (book's cost check, p. 255):

1. Which bug would this catch that no unit test can?
2. What does it cost to write, run and maintain?
3. Can a smaller slice catch the same bug?

### Component test

A **component test** here runs several real classes together with no database or network. The book does not call it an integration test, because it stays inside the system.

Four unit tests passed: each price rule alone, and the calculator with two stub rules. This one used the app's real registrations:

```csharp
[Fact]
public void Registered_rules_give_the_full_price()
{
    using ServiceProvider services = new ServiceCollection().AddQuoteRules().BuildServiceProvider();

    decimal total = services.GetRequiredService<QuoteCalculator>().Total(new Basket(Days: 3, DailyRate: 20m, Delivered: true));

    Assert.Equal(75m, total); // 3 * 20 + 15
}
```

```
Assert.Equal() Failure: Values differ
Expected: 75
Actual:   60
```

`AddQuoteRules` never registered `DeliveryCharge`. No unit test could see that.

## What it must assert

An integration test earns its cost by checking what crosses the boundary.

| Boundary | Assert | Bug it catches |
|---|---|---|
| HTTP in | Real route, real JSON body, status code | Wrong route, binding, validation not wired |
| HTTP out | Body values and headers, not only the status | Wrong property name, format, missing field |
| Auth | Anonymous gets `401`, wrong user gets `403` | Missing `RequireAuthorization` |
| Write to the database | The row, read back with a **new** context | Never saved, rounded, truncated |
| Rejected request | Error status **and** no row | Half-finished write |
| Read from the database | The exact set of rows | Wrong predicate, join, order |
| Constraint | The database refuses the bad row | Missing unique index or foreign key |

### Status code only is not enough

A handler with a real bug: it never calls `SaveChangesAsync`.

```csharp
db.Hires.Add(hire);
return Results.Created($"/hires/{hire.Id}", new HireCreated(hire.Customer, hire.DueOn, hire.Cost));
```

| Test asserts | Result against the bug |
|---|---|
| `201 Created` | Passes |
| `201 Created` and the full body | Passes |
| `201 Created`, body, and the stored row | **Fails**: `Assert.Single() Failure: The collection was empty` |

```csharp
Assert.Equal(HttpStatusCode.Created, response.StatusCode);
Assert.Equal(new HireCreated("Ada", new DateOnly(2026, 3, 4), 36m), await response.Content.ReadFromJsonAsync<HireCreated>());

await using HireContext db = database.CreateContext();
HireRow row = Assert.Single(await db.Hires.ToListAsync());
Assert.Equal(("Ada", new DateOnly(2026, 3, 4), 36m), (row.Customer, row.DueOn, row.Cost));
```

To keep lines short, these examples leave out `TestContext.Current.CancellationToken`. xUnit v3 then warns (`xUnit1051`).

Reading back through the API (`GET` after `POST`) also works, and does not tie the test to the tables.

### Read back with a new context

A tracking query returns the object EF Core already holds. It does not overwrite it with the database values. The column here is `numeric(8,2)`:

```csharp
db.Hires.Add(new HireRow { Customer = "Ada", Cost = 12.345m });
await db.SaveChangesAsync();

await using HireContext fresh = database.CreateContext();
Console.WriteLine((await db.Hires.SingleAsync()).Cost);    // 12.345  same context: the object in memory
Console.WriteLine((await fresh.Hires.SingleAsync()).Cost); // 12.35   new context: what the database stored
```

Use a new context, `AsNoTracking()`, or `db.ChangeTracker.Clear()`.

## Testing SQL

A query is code with branches. The input is **the rows in the tables plus the parameters**. Choose rows the way you [choose test cases](0001_choosing_test_cases.md).

| Look at | Seed |
|---|---|
| Each predicate in `WHERE`, `JOIN`, `HAVING` | A row that passes everything, and for each predicate one row that fails only that one (this is [MC/DC](0003_code_coverage.md)) |
| `<`, `>=`, `BETWEEN` | A row on the boundary and one just across it |
| Nullable column | A row with `NULL` |
| Subquery | It returns no rows, several values, and a `NULL` (`NOT IN` with a `NULL` matches nothing) |
| `LIKE`, date, string or conversion function | Its own partitions: match at the start, at the end, none |
| Join | A parent with no child, and one with two children (duplicates?) |
| `GROUP BY` | At least two groups |
| `SUM`, `AVG`, `MAX` | Two equal values and one different |
| Whole query | A case where nothing matches |
| Output columns | A case where a selected column is `NULL` |

Adapted from Tuya et al. (2006), as listed in the book (p. 230).

### Worked example

Overdue hires: not returned, due before today, not disputed. `Hold` is nullable.

```sql
SELECT "Customer" AS "Value" FROM "Hires"
WHERE "ReturnedOn" IS NULL AND "DueOn" < {today} AND "Hold" <> 'dispute'
```

One row per reason to be in or out. `Row` is a helper whose defaults make an overdue hire, so each line shows only what matters:

```csharp
await Seed(
    Row("late"),                              // Hold is NULL
    Row("late, other hold", hold: "vip"),
    Row("due today", dueInDays: 0),           // boundary
    Row("returned", returned: true),
    Row("disputed", hold: "dispute"));

List<string> overdue = await queries.Overdue(Today);

Assert.Equal(["late", "late, other hold"], overdue.Order());
```

```
Assert.Equal() Failure: Collections differ at index 0
Expected: "late"
Actual:   "late, other hold"
```

The query loses every hire with no hold. In SQL, `NULL <> 'dispute'` is `NULL`, not true, and `WHERE` drops the row. Fix: `"Hold" IS DISTINCT FROM 'dispute'`. The test then passed.

- A test with only the `vip` and `disputed` rows **passed** against the broken query. The missing input hid the bug.
- The LINQ version, `h.Hold != "dispute"`, was correct: EF Core added `OR h."Hold" IS NULL`. Raw SQL gets no such help.
- Assert the exact set. `Assert.NotEmpty(overdue)` passes against the broken query.

### Use the real database engine

Two tools with the same serial number, on a column with a unique index:

| Database | Result |
|---|---|
| EF Core in-memory provider | Saved both. Count: 2 |
| PostgreSQL | `23505: duplicate key value violates unique constraint "IX_Tools_SerialNumber"` |

The book also prefers the real engine, though its own example uses an in-memory one. See [which database to test against](../languages/c_sharp/tooling/0013_integration_testing_databases.md#which-database-to-test-against).

## Keeping them healthy

| Do | Why |
|---|---|
| Use a database that exists only for tests | Clean-up empties tables. Pointed at a shared or production database, it destroys data (p. 236) |
| Clean the data **before** each test | A crashed test cannot break the next one |
| Seed only the rows this test needs | The reader sees why each row exists |
| Put connection, cleanup and builders in a fixture | Book: if it is hard to write, nobody writes it |
| Build the schema from the app's migrations | The migrations get tested too |
| Keep slow tests in their own project or category | Fast tests stay fast enough to run all the time |

Commit or roll back? Book: commit in each test, because it is an integration test (p. 237). EF Core docs: wrap the test in a transaction and roll it back, unless the code under test manages its own transactions. See [data lifecycle](../languages/c_sharp/tooling/0013_integration_testing_databases.md#data-lifecycle).

Larger tests run more code than they check. Covered is not tested: see [mutation testing](0004_mutation_testing.md).

## How to recognise a weak one

- It asserts only `response.EnsureSuccessStatusCode()` or a status code.
- It writes data and never reads it back, or reads it with the same `DbContext`.
- It mocks the repository or uses the in-memory provider, and claims to test the query.
- The seed has only rows that match.
- No test sends an anonymous or invalid request.
- It repeats every unit-test case through HTTP.

## Questions

> [!question]
> All unit tests pass, but the total price is wrong. How can that be?

> [!answer]-
> Each class is right alone, but the combination is wrong. For example, a price rule was never registered. A component test with the real registrations catches it.

> [!question]
> A `POST` test checks `201` and the response body. Which bug does it miss?

> [!answer]-
> The row was never saved. The body is built from the object in memory. Read the row back.

> [!question]
> Why read back with a new `DbContext`?

> [!answer]-
> A tracking query returns the object already in memory and does not overwrite it with database values. `12.345` stayed `12.345` in the same context, but the database stored `12.35`.

> [!question]
> A query has `WHERE "Hold" <> 'dispute'` and `Hold` is nullable. Which row must the test seed?

> [!answer]-
> A row where `Hold` is `NULL`. `NULL <> 'dispute'` is `NULL`, so SQL drops the row.

> [!question]
> How many rows does a query with three `AND` predicates need, at least, to test each predicate?

> [!answer]-
> Four: one row that passes all three, and for each predicate one row that fails only that one. Boundaries and `NULL` add more.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 9: when to go larger p. 216; component test pp. 221–224; code that depends on a framework pp. 224–229; what to test in SQL pp. 229–230; clean state and boundaries pp. 233–236; test infrastructure pp. 236–238; in-memory or real database p. 239; unit first, cost check, covered but not tested p. 255. Slow tests apart: ch. 10, p. 259.
- [EF Core: testing against your production database system](https://learn.microsoft.com/en-us/ef/core/testing/testing-with-the-database) (rollback, `ChangeTracker.Clear`, clean-up)
- [EF Core: choosing a testing strategy](https://learn.microsoft.com/en-us/ef/core/testing/choosing-a-testing-strategy) (limits of SQLite and the in-memory provider)
- [EF Core: tracking queries](https://learn.microsoft.com/en-us/ef/core/querying/tracking) (existing entity returned, values not overwritten)
- [EF Core: comparisons with null](https://learn.microsoft.com/en-us/ef/core/querying/null-comparisons) and [PostgreSQL: comparison operators](https://www.postgresql.org/docs/current/functions-comparison.html) (`NULL`, `IS DISTINCT FROM`)
- [Kent C. Dodds: Write tests. Not too many. Mostly integration.](https://kentcdodds.com/blog/write-tests)
- Outputs are real: .NET SDK 10.0.116, xunit.v3 4.0.4, Npgsql.EntityFrameworkCore.PostgreSQL 10.0.0, Testcontainers.PostgreSql 4.17.0, `postgres:16-alpine`, Linux x64. The auth row of the assertion table was not run.
