# Choosing Test Cases

How to get test cases from a specification: partitions, boundaries, on and off points. This page handles one input at a time. For several parameters together, see [combining inputs](0002_combining_inputs.md).

**Specification-based testing** (also: black-box testing) takes tests from what the code **should** do. The specification can be a user story, API docs, or an answer from the product owner. You do not need to see the code.

## Seven steps

Book's process (pp. 45–46). Repeat steps when you find something new.

| Step | Do | Result |
|---|---|---|
| 1. Understand | Read the rule. Name inputs, outputs and their types | List of inputs and outputs |
| 2. Explore | Code you did not write: call it with a few inputs | A mental model. Not tests yet |
| 3. Partition | Split each input, each relation between inputs, and each output into groups | Partitions |
| 4. Find boundaries | Look where one partition turns into the next | On and off points |
| 5. Devise cases | Combine partitions. Drop combinations that add nothing | [Case list](0002_combining_inputs.md) |
| 6. Automate | One concrete input and one exact expected output per case | Tests |
| 7. Augment | Use experience: what else could break? | A few extra cases |

The steps work for a method, an endpoint or a whole feature (pp. 27, 57). A larger part has more inputs and outputs, such as stored rows and calls to other systems.

The specification does not say what should happen? Ask. See [why a case was missed](0003_code_coverage.md#using-coverage-well).

## Partitions

A **partition** (equivalence class) is a set of inputs that the program should treat the same way. One value stands for the whole set.

Example used below: a group discount.

> Groups of 1 to 9 people get 0%. 10 to 24 get 10%. 25 to 50 get 20%. Any other size is rejected.

| Partition | Values | Expected |
|---|---|---|
| Too small | 0 and below | Exception |
| Small group | 1–9 | 0 |
| Medium group | 10–24 | 10 |
| Large group | 25–50 | 20 |
| Too large | 51 and above | Exception |

Five partitions. A suite that tests 12, 15 and 18 people has three tests but covers **one** partition.

### Three places to look

1. **Each input alone.** What kinds of value can it be?
2. **Inputs together.** Can one limit or change the meaning of another? Start date and end date: before, same day, after.
3. **Outputs.** What kinds of result exist? Empty list, one item, many, error. An output you cannot produce with your inputs shows a missing input partition.

### Common partitions by type

| Type | Try |
|---|---|
| String | null, empty, one character, many characters, spaces or special characters |
| Text with a format (postcode, email) | Valid. Too short, too long. Wrong case. Right characters, wrong order. Spaces around it |
| Number | Below, inside and above each range. Zero. Negative |
| Collection | null, empty, one item, many items. Different order. Duplicates. All items the same |
| `bool` | true, false |
| Enum | Each value, or each group with the same rule. An undefined value: `(Zone)99` is legal C# |
| Date and time | Before, same moment, after. End of month, leap day, time zone change |
| Optional value | Present, absent |

The string, number and collection rows are from the book (pp. 8–10, 35–36, 43–45). The rest is mine.

C# nullable reference types are a compile-time feature only. A `string` parameter can still be null at run time.

**When to skip null tests.** Book: close to the UI, test more bad input. Deep inside, where earlier code guarantees clean data, you may skip them (p. 56). See [contracts and validation](0006_contracts_and_validation.md).

### Hidden inputs

A parameter list does not show every input.

| Hidden input | Example partitions |
|---|---|
| Object state (book pp. 57–58) | Cart is empty, has one item, has many |
| Stored data | Row exists, does not exist, belongs to someone else |
| Caller | Not signed in, signed in without the right, with the right |
| Clock | Before and after the deadline |

The last three are mine. They matter most for endpoints, where few inputs are method parameters.

## Boundaries

A **boundary** is where the behaviour changes from one partition to the next. Bugs gather there: `>` instead of `>=` is wrong for exactly one value.

| Term | Meaning | For `people >= 10` |
|---|---|---|
| **On point** | The value on the boundary: the number in the condition | 10 |
| **Off point** | The closest value in the **other** partition | 9 |
| **In point** | Any value that makes the condition true | 10, 11, 30 |
| **Out point** | Any value that makes the condition false | 9, 5, 0 |

The on point does not always make the condition true:

| Condition | On point | Off point | On point result |
|---|---|---|---|
| `x >= 10` | 10 | 9 | true |
| `x > 10` | 10 | 11 | **false** |
| `x <= 10` | 10 | 11 | true |
| `x < 10` | 10 | 9 | **false** |
| `x == 10` | 10 | 9 **and** 11 | true |

"Closest" depends on the smallest step: 1 for `int`, 0.01 for money with two decimals.

Boundaries are not only numbers. A list goes from empty to one item. A search goes from no match to one match.

### Worked example

This code has a bug:

```csharp
public static int Percent(int people) => people switch
{
    < 1 or > 50 => throw new ArgumentOutOfRangeException(nameof(people)),
    > 25 => 20,
    >= 10 => 10,
    _ => 0,
};
```

One value from the middle of each valid partition:

```csharp
[Theory]
[InlineData(5, 0)]
[InlineData(15, 10)]
[InlineData(40, 20)]
public void Middle_of_each_partition(int people, int expected) =>
    Assert.Equal(expected, GroupDiscount.Percent(people));
```

```
Test run summary: Passed!
  total: 3
  failed: 0
```

Both sides of each boundary:

```csharp
[Theory]
[InlineData(1, 0)]
[InlineData(9, 0)]
[InlineData(10, 10)]
[InlineData(24, 10)]
[InlineData(25, 20)]
[InlineData(50, 20)]
public void Each_side_of_each_boundary(int people, int expected) =>
    Assert.Equal(expected, GroupDiscount.Percent(people));

[Theory]
[InlineData(0)]
[InlineData(51)]
public void Rejects_group_sizes_outside_1_to_50(int people) =>
    Assert.Throws<ArgumentOutOfRangeException>(() => GroupDiscount.Percent(people));
```

```
failed Fees.GroupEdges.Each_side_of_each_boundary(people: 25, expected: 20)
  Assert.Equal() Failure: Values differ
  Expected: 20
  Actual:   10

Test run summary: Failed!
  total: 8
  failed: 1
```

25 finds it: `> 25` should be `>= 25`. Eight values test all four boundaries and all five partitions. No middle value is needed.

### Are two points enough?

| Source | Says |
|---|---|
| Book (pp. 38, 55) | On and off points are usually enough. In and out points are extra, but fine |
| ISTQB | Two versions: 2-value (on and off) and 3-value (the boundary and both neighbours). 3-value is stricter |

ISTQB's example: `x <= 10` is coded as `x == 10`. Testing 10 and 11 passes. Testing 9 fails and finds the bug.

A partition with a boundary at **each** end gets this check for free. In the discount example, 24 would catch `people == 10` in place of `people >= 10`. Add a third point when the partition is open on one side, or when a failure is expensive.

## Pick the concrete values

- **Simplest that works.** Small numbers, short strings. Easier to debug (p. 56).
- **Realistic for inputs that do not matter.** They must not cause a second effect (p. 56).
- **Vary one base input.** Change only what the case is about. Then a failing test is easy to compare with a passing one (p. 55).

## How far to go

- Book: decide by the cost of failure. High cost: more corner cases, more techniques. Low cost: less is fine (p. 55).
- Domain knowledge still matters. The book adds two numbers held as lists of digits. The specification never says "carry", but carry cases find the bug (pp. 46–52).
- That bug was **missing** code. Four casual tests had already reached 100% branch coverage, ignoring the input checks (pp. 47–48, 54).
- While coding, write corner cases down and keep going. Test them systematically afterwards (pp. 14–15).
- Stop when you have repeated the steps and find no new case.
- Simple code has fewer bugs, not none. It still needs tests.

## Recognise it in a test suite

For one method, list the partitions and boundaries first. Then read the tests.

| Ask | Good sign | Bad sign |
|---|---|---|
| Is each partition tested? | Can match a test to each row | Several tests, one partition |
| Is each boundary tested on both sides? | 9 and 10 | 5 and 15 |
| Is rejected input tested? | Below and above the range | Only valid input |
| Is each kind of output produced? | Empty, one, many, error | Only "many" |
| Is the expected value exact? | `Assert.Equal(20, result)` | `Assert.NotNull(result)` |

An input that reaches a partition proves nothing without a check on the result. See [good tests and test smells](0011_good_tests_and_test_smells.md).

## Questions

> [!question]
> Three tests use 12, 15 and 18 people. The 10% discount is for 10 to 24. How many partitions do they cover?

> [!answer]-
> One. All three values are in the same partition, so the program should treat them the same way.

> [!question]
> What are the on and off points of `x > 10` for an `int`?

> [!answer]-
> On point: 10, which makes the condition false. Off point: 11, the closest value in the other partition.

> [!question]
> Why does `x == 10` need three tests?

> [!answer]-
> It has a boundary on both sides: on point 10, off points 9 and 11.

> [!question]
> When can on and off points miss a bug?

> [!answer]-
> When `x <= 10` is coded as `x == 10`: 10 and 11 both pass. A third point, 9, finds it.

> [!question]
> Name inputs that a parameter list does not show.

> [!answer]-
> Object state, stored data, who the caller is, and the clock.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 2: partitions pp. 35–37; boundaries, on, off, in and out points pp. 37–39; seven steps pp. 45–46; digit-list example pp. 46–54; how far, on and off points, input choice, nulls pp. 55–56; state pp. 57–58. Ch. 1: list partitions pp. 5–10.
- [ISTQB Foundation Level syllabus v4.0.1](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf), sections 4.2.1 and 4.2.2 (equivalence partitioning, 2-value and 3-value boundary value analysis)
- [Nullable reference types](https://learn.microsoft.com/en-us/dotnet/csharp/nullable-references) (compile-time only, run-time behaviour unchanged)
- Tests run with xunit.v3 4.0.4 on .NET SDK 10.0.116, Linux x64. Output is shortened: file paths, stack trace, timing and some counts removed.
