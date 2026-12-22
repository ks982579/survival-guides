# Combining Inputs

How many test cases a method with several parameters needs, and how to check an existing suite against that list. Partitions and boundaries are in [choosing test cases](0001_choosing_test_cases.md).

## Short answer

1. Split each parameter into partitions. Multiply the counts. That is the full **Cartesian product**: the upper limit.
2. Test each invalid value **once**, with everything else valid.
3. Test each forbidden combination once. Drop impossible ones.
4. Combine valid values fully only where a rule uses them **together**.
5. Put boundary values into the cases you already have.

What is left is the number that matters. It comes from the rules, not from the number of lines or branches.

| Part | From |
|---|---|
| Multiply partitions, then reduce. Exceptional cases once. Use domain knowledge. Do not combine blindly | Book pp. 39–41, 56 |
| Forbidden pairs, one-condition-off cases, boundary values inside existing cases, the C# example, comparing a suite | My extension |
| Pairwise testing | NIST. The book only names the field (p. 56) |

The book's own example has three strings and one relation between them: $4 \times 4 \times 4 \times 5 = 320$ combinations, reduced to 21 tests. Two more come from experience: 23 (pp. 39–44).

## Worked example

> Delivery fee. Domestic 5, Europe 12, World 25. Over 10 kg: add 8. Express doubles the total.
> Domestic standard orders of 50 or more pay no base fee. The heavy surcharge still applies.
> Rejected: weight of 0 or less, weight over 30 kg, a negative order total, an unknown zone, express to World.
> Weight has one decimal. Money has two.

```csharp
public static decimal Calculate(decimal weightKg, Zone zone, decimal orderTotal, bool express)
{
    if (weightKg is <= 0 or > 30)
        throw new ArgumentOutOfRangeException(nameof(weightKg));
    if (orderTotal < 0)
        throw new ArgumentOutOfRangeException(nameof(orderTotal));
    if (zone == Zone.World && express)
        throw new ArgumentException("No express delivery to this zone.", nameof(express));

    decimal fee = zone switch
    {
        Zone.Domestic => 5,
        Zone.Europe => 12,
        Zone.World => 25,
        _ => throw new ArgumentOutOfRangeException(nameof(zone)),
    };

    if (zone == Zone.Domestic && !express && orderTotal >= 50)
        fee = 0;
    if (weightKg > 10)
        fee += 8;
    if (express)
        fee *= 2;
    return fee;
}
```

### Partitions and boundaries

| Parameter | Valid | Invalid | Count | Boundary values |
|---|---|---|---|---|
| `weightKg` | Light (to 10), heavy (over 10, to 30) | 0 or less, over 30 | 4 | 0, 0.1, 10, 10.1, 30, 30.1 |
| `zone` | Domestic, Europe, World | Undefined | 4 | None |
| `orderTotal` | Low (under 50), high (50 or more) | Negative | 3 | −0.01, 0, 49.99, 50 |
| `express` | false, true | None | 2 | None |

Full product: $4 \times 4 \times 3 \times 2 = 96$. With every boundary value in place of the partitions: $6 \times 4 \times 4 \times 2 = 192$.

### Pruning

| Step | Valid | Rejected | Total |
|---|---|---|---|
| Start | 24 | 72 | **96** |
| 1. Each invalid value once | 24 | 4 | **28** |
| 2. Forbidden pair once | 20 | 4 + 1 | **25** |
| 3. Combine only what interacts | 9 | 5 | **14** |
| 4. Boundary values inside those cases | 9 | 5 | **14** |

**Step 1: invalid values once.** The 4 invalid values appear in 72 combinations. The first check that fails throws, so the other parameters do not matter. Do not put two invalid values in one test: one check can hide that the other is missing.

**Step 2: forbidden pair once.** Express to World is rejected for any weight and total. That is 4 of the 24 combinations. Keep 1. A combination that **cannot** exist, such as an empty string that contains a tag, drops to 0.

**Step 3: combine only what interacts.** Read each rule and see which parameters it uses:

| Rule | Uses | Keep |
|---|---|---|
| Free base fee | zone, total, express | The case where all three hold. Then each condition false alone: Europe, World, low total, express |
| Heavy surcharge | weight | Light and heavy in each zone, not with every total |
| Heavy surcharge stays when the base is free | weight + free rule | Domestic standard: all 4 combinations of weight and total |
| Express doubles the total | weight, zone, express | Express light, express heavy |

One case can serve several rules. 9 cases cover them all.

**Step 4: boundary values.** Any light value will do, so use 0.1 or 10. Any heavy value: 10.1 or 30. This tests all 10 boundary values at no extra cost.

> [!warning]
> Step 3 is a judgement. It assumes weight works the same way in every zone. Write the assumption down. If the code handles a zone separately, combine more.

### The 14 cases as tests

```csharp
public static TheoryData<decimal, Zone, decimal, bool, decimal> ValidCases => new()
{
    // weight, zone,       total,  express, expected
    { 10m,   Zone.Domestic, 49.99m, false,  5m },  // 1
    { 0.1m,  Zone.Domestic, 50m,    false,  0m },  // 2
    { 10.1m, Zone.Domestic, 0m,     false, 13m },  // 3
    { 30m,   Zone.Domestic, 50m,    false,  8m },  // 4
    { 10m,   Zone.Domestic, 50m,    true,  10m },  // 5
    { 10m,   Zone.Europe,   50m,    false, 12m },  // 6
    { 10.1m, Zone.Europe,   49.99m, true,  40m },  // 7
    { 10m,   Zone.World,    49.99m, false, 25m },  // 8
    { 10.1m, Zone.World,    50m,    false, 33m },  // 9
};

[Theory]
[MemberData(nameof(ValidCases))]
public void Charges_the_fee(decimal weightKg, Zone zone, decimal orderTotal, bool express, decimal expected) =>
    Assert.Equal(expected, DeliveryFee.Calculate(weightKg, zone, orderTotal, express));

public static TheoryData<decimal, Zone, decimal, bool, string> RejectedCases => new()
{
    { 5m,    Zone.World,    20m,    true,  "express" },     // 10
    { 0m,    Zone.Domestic, 20m,    false, "weightKg" },    // 11
    { 30.1m, Zone.Domestic, 20m,    false, "weightKg" },    // 12
    { 5m,    (Zone)99,      20m,    false, "zone" },        // 13
    { 5m,    Zone.Domestic, -0.01m, false, "orderTotal" },  // 14
};

[Theory]
[MemberData(nameof(RejectedCases))]
public void Rejects_bad_input(decimal weightKg, Zone zone, decimal orderTotal, bool express, string parameter)
{
    var error = Assert.ThrowsAny<ArgumentException>(
        () => DeliveryFee.Calculate(weightKg, zone, orderTotal, express));
    Assert.Equal(parameter, error.ParamName); // the right check rejected it
}
```

```
Passed!  - Failed:     0, Passed:    14, Skipped:     0, Total:    14
```

## Compare an existing suite

Take this suite for the same method. Nine tests, all green. **100% line and 100% branch coverage** of the class (coverlet).

| Test | weight, zone, total, express | Check |
|---|---|---|
| A | 5, Domestic, 20, no | `Equal(5)` |
| B | 5, Domestic, 80, no | `Equal(0)` |
| C | 5, Domestic, 20, yes | `Equal(10)` |
| D | 15, Europe, 20, no | `fee > 0` |
| E | 5, World, 20, no | `fee > 0` |
| F | 5, World, 20, yes | Throws `ArgumentException` |
| G | 35, Domestic, 20, no | Same |
| H | 5, undefined, 20, no | Same |
| I | 5, Domestic, −1, no | Same |

1. Write the case list from the **specification**, before reading the tests.
2. For each test, write its inputs and what it checks.
3. Match on partitions, not exact values. Give each case one mark:
   - **Checked**: a test uses this combination and checks the exact result or the error.
   - **Touched**: a test runs it, but the check is weak.
   - **Missing**: no test.
4. Mark boundary values separately. These need the exact value.

| Case | Combination | Test | Mark |
|---|---|---|---|
| 1 | Light, Domestic, low, standard | A | Checked |
| 2 | Light, Domestic, high, standard | B | Checked |
| 3 | Heavy, Domestic, low, standard | | **Missing** |
| 4 | Heavy, Domestic, high, standard | | **Missing** |
| 5 | Light, Domestic, high, express | | **Missing** |
| 6 | Light, Europe, high, standard | | **Missing** |
| 7 | Heavy, Europe, low, express | | **Missing** |
| 8 | Light, World, low, standard | E | Touched |
| 9 | Heavy, World, high, standard | | **Missing** |
| 10 | Express to World | F | Checked |
| 11 | Weight 0 or less | | **Missing** |
| 12 | Weight over 30 | G | Checked |
| 13 | Undefined zone | H | Checked |
| 14 | Negative total | I | Checked |

C and D are not on the list. Extra combinations are fine. Before you call a case missing, ask if an extra test already proves the same **rule**. C proves that express doubles a light parcel. It does not prove that express cancels the free base fee, so case 5 stays missing.

| Measure | Score | What is missing |
|---|---|---|
| Partitions used by a test | 12 of 13 | Weight 0 or less |
| Boundary values used | **0 of 10** | All |
| Cases checked | **6 of 14** | 3–7, 9, 11 missing. 8 only touched |
| Line and branch coverage | 100% | Nothing, it says |

ISTQB measures partition and boundary coverage the same way: items exercised, divided by items identified. The case score is mine.

### Does the difference matter?

I put 12 bugs into the method, one at a time, and ran both suites:

| Bug | 14 cases | Existing 9 |
|---|---|---|
| Wrong operator at a boundary: weight 0, 10, 30; total 0, 50 (5 bugs) | 5 caught | 0 caught |
| Free base fee also for Europe; for every zone; for express (3 bugs) | 3 caught | 0 caught |
| Free order also skips the heavy surcharge | Caught | Not caught |
| No heavy surcharge for World | Caught | Not caught |
| Express does not double the surcharge | Caught | Not caught |
| Europe costs 13, not 12 | Caught | Not caught |

12 of 12 against 0 of 12. I chose bugs that the list aims at, so this shows the gap, not a general catch rate. [Mutation testing](0004_mutation_testing.md) plants bugs without that bias.

The list has limits too. A 13th bug, "add 1 for heavy **and** Europe **and** standard", passed all 14 cases. Step 3 dropped that combination.

## Pairwise testing

**Pairwise** (2-way) testing: every pair of values, from any two parameters, appears in at least one test. Tools generate the set. Remove invalid values first. Use it when many options combine and no rule tells you which ones interact: browsers, settings, feature flags.

| NIST SP 800-142 says | So |
|---|---|
| In the systems studied, interactions of at most 4 to 6 parameters triggered all failures | You rarely need the full product |
| One NASA application: 67% of failures from one value, 93% with pairs, 98% with triples | Pairs find a lot |
| Pairwise may miss 10% to 40% or more of bugs | Not enough alone for critical code |

Pairs can miss rules with three conditions. In the example, 6 tests are enough for every allowed pair of valid values. I searched all sets of 6: there are 4, and 2 of them **never test the free base fee**. The 9 valid cases above also cover every pair, plus the three-way rule.

## Still too many cases?

- **Split the method.** Two small methods with few inputs each need fewer cases than one large one (book p. 56). Here: `BaseFee(zone, total, express)` and `Surcharge(weight)`.
- **Generate inputs.** See [property-based testing](0005_property_based_testing.md).
- **Put the combinations in unit tests.** Then an integration or end-to-end test needs only a few of them.

## Questions

> [!question]
> A method has parameters with 4, 4, 3 and 2 partitions. What is the full product, and why not test it all?

> [!answer]-
> 96. Most combinations repeat a check. An invalid value is rejected whatever the other parameters are, and parameters that no rule uses together do not need every combination.

> [!question]
> Why test invalid values one at a time?

> [!answer]-
> The first failed check throws. With two invalid values in one test, one check can hide that the other is missing.

> [!question]
> A rule needs three conditions to be true. Which cases do you keep?

> [!answer]-
> The case where all three hold, and one case for each condition false alone.

> [!question]
> A suite has 100% branch coverage. How can it still miss every boundary bug?

> [!answer]-
> Values far from the boundary, such as 5 and 15 for a limit of 10, run both branches. Only 10 and 10.1 show a wrong operator.

> [!question]
> What can pairwise testing miss?

> [!answer]-
> A failure that needs three or more specific values together. NIST: it may miss 10% to 40% or more of bugs.

## Sources

- Aniche (2022), *Effective Software Testing*, ch. 2: 320 combinations and reducing them pp. 39–41; extra cases pp. 43–44; too many combinations, splitting the method p. 56.
- [NIST SP 800-142, Practical Combinatorial Testing](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-142.pdf) (2010) (pairwise limits, 4-way to 6-way maximum, NASA figures)
- [ISTQB Foundation Level syllabus v4.0.1](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf), sections 4.2.1–4.2.3 (coverage of partitions and boundary values, dropping infeasible combinations)
- [Category-partition method](https://coursys.sfu.ca/2016fa-cmpt-473-d1/pages/CategoryPartition), SFU course notes (the 1988 method the book builds on: error choices tested once, kept out of pairwise sets)
- Tests, coverage, planted bugs and the pairwise search were run on .NET SDK 10.0.116, Linux x64, with xUnit 2.9.3 and coverlet.collector 6.0.4.
