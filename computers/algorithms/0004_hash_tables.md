# Hash Tables

Store and find items by key in $O(1)$ average time: hash functions, collisions (chaining vs open addressing), load factor and resizing, and why the worst case is $O(n)$. Notation: [complexity and Big O](0000_complexity_big_o.md). Code: [C#](c_sharp/0003_hash_tables.md).

## Idea

1. A **hash function** turns a key into an integer, the hash code.
2. Reduce it to a slot index: `index = hash mod m`, where $m$ is the number of slots (buckets).
3. Store the item in that slot. To find it, hash the key again and look in that one slot.

No scan of the other items, so lookup does not depend on $n$, if the slots stay short.

| Operation | Average | Worst |
|---|---|---|
| Find, insert, delete | $O(1)$ | $O(n)$ |
| Insert including resizes | $O(1)$ amortized | $O(n)$ for the insert that resizes |
| Find min/max, items in order | $O(n)$ | $O(n)$ |

Hash tables keep no order. For sorted order or range queries, use a sorted array or a balanced tree.

## Collisions

Keys outnumber slots, so two different keys can get the same index: a **collision**. Collisions are normal. The table must handle them.

| | Separate chaining | Open addressing |
|---|---|---|
| Where colliding items go | A list (chain) per slot | Another slot in the same array |
| Lookup | Hash to the slot, scan its chain | Probe slots in a fixed sequence until found or empty |
| Probe sequence | n/a | Linear probing: next slot, then the next. Others: quadratic, double hashing |
| Load factor can exceed 1 | Yes | No: one item per slot |
| Typical max load factor | About 1–3 | About 0.6–0.75 |
| Delete | Remove from the chain | Mark the slot "deleted" (or move later items back). A plain empty slot would stop later lookups too early |

Chaining example, $m = 4$, hash = key, index = key mod 4. Insert 5, 9, 2, 13:

| Slot | Chain |
|---|---|
| 0 | |
| 1 | 5 → 9 → 13 |
| 2 | 2 |
| 3 | |

Finding 13 hashes to slot 1, then compares with 5, 9, 13: three key comparisons.

## Load factor and resizing

**Load factor** $\alpha = n / m$: items per slot.

- Average chain length is about $\alpha$. Keep $\alpha$ bounded by a constant and lookup is $O(1)$ on average.
- As items are added, $\alpha$ grows. When it passes a threshold, allocate a bigger array (e.g. about double) and **rehash**: move every item, because `hash mod m` changes when $m$ changes.
- Rehashing one table costs $O(n)$. Done when size grows by a constant factor, it is $O(1)$ amortized per insert, the same argument as dynamic array append ([amortized cost](0000_complexity_big_o.md)).

## Why $O(1)$ average but $O(n)$ worst

- **Average** assumes the hash spreads keys evenly over the slots. Then each chain holds about $\alpha = O(1)$ items. MIT proves this in expectation for a hash function chosen at random from a *universal* family.
- **Worst**: every key hashes to the same slot. One chain holds all $n$ items, and lookup is a linear search: $O(n)$. Causes:
  - A bad hash function, e.g. one that returns a constant, or ignores most of the key.
  - An attacker choosing keys that collide on purpose, to slow the application down.

Defences: a hash function that uses all of the key and mixes it well; randomized (per-process seeded) hashing for untrusted input. .NET does this for strings ([C# page](c_sharp/0003_hash_tables.md)).

## Hash function rules

| Rule | Why |
|---|---|
| Equal keys must give equal hashes | Otherwise lookup checks the wrong slot and misses the key |
| Unequal keys may share a hash | Collisions are allowed; the table compares keys to tell them apart |
| A key's hash must not change while it is in the table | The item sits in the slot for its old hash and becomes unreachable |
| Spread keys evenly; cheap to compute | Short chains, fast lookups |

## Table hash vs cryptographic hash

Same word, different jobs.

| | Hash table hash function | Cryptographic hash (SHA-256) |
|---|---|---|
| Output | Small integer (e.g. 32 bits) | Fixed-size digest (e.g. 32 bytes) |
| Goal | Speed, even spread | Collision and preimage resistance |
| Collisions | Expected, handled | Must be infeasible to find |
| Write your own? | Normal: you define it for your key types | Never. Use a vetted library |

Never roll your own cryptographic hash. See [hashing and passwords](../languages/c_sharp/standard_library/0020_hashing_and_passwords.md). A table hash function is not cryptographic, and writing one for your own key type is routine.

## Questions

> [!question]
> What is the load factor, and why keep it bounded?

> [!answer]-
> $\alpha = n / m$, items per slot. Average chain length is about $\alpha$, so a bounded $\alpha$ keeps lookups $O(1)$ on average.

> [!question]
> Why must every item move when a hash table resizes?

> [!answer]-
> The slot is `hash mod m`. When $m$ changes, the slot changes.

> [!question]
> What makes a hash table lookup $O(n)$?

> [!answer]-
> All keys in one slot: a bad hash function (e.g. a constant) or keys chosen by an attacker to collide. The lookup becomes a linear scan of one chain.

> [!question]
> Chaining vs open addressing: where does a colliding item go?

> [!answer]-
> Chaining: into a list for that slot. Open addressing: into another slot of the same array, found by probing (e.g. the next slot).

> [!question]
> Two unequal keys have the same hash. Is the hash function broken?

> [!answer]-
> No. Collisions are allowed. Equal keys must have equal hashes; the reverse is not required.

> [!question]
> What happens if a key's hash changes while it is in the table?

> [!answer]-
> It stays in the slot for its old hash. Lookups go to the new slot and miss it.

> [!question]
> "Never implement your own hashing algorithm." When is that right?

> [!answer]-
> For cryptographic hashes. Writing a hash function for your own key type in a hash table is normal and expected.

## Sources

- MIT 6.006 Spring 2020, [Lecture 4: Hashing](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/mit6_006s20_lec4/) (collisions, chaining vs open addressing, constant hash gives $\Theta(n)$ chains, universal hashing, load factor, rebuild amortized, hash table operations table)
- [Hash table](https://en.wikipedia.org/wiki/Hash_table), Wikipedia (load factor $n/m$; chaining; open addressing, linear probing; resize at a max load factor; typical thresholds 1–3 chaining, 0.6–0.75 open addressing); [Open addressing](https://en.wikipedia.org/wiki/Open_addressing), Wikipedia (lookups stop at an empty slot; mark deleted slots)
- [Object.GetHashCode](https://learn.microsoft.com/en-us/dotnet/api/system.object.gethashcode) (equal objects equal hashes, not the reverse; $O(1)$ vs $O(n)$ with a poor hash; malicious input increasing collisions; not for cryptographic use)
- Price (2025), *Tools and Skills for .NET 10*, ch. 17, "Hashing algorithms", p. 681. Loose: "encode data into a fixed-size string of bytes" describes cryptographic digests, not hash-table hashes (an `int` in .NET). "Never implement your own cryptographic algorithms, so you should never need to learn how to implement hashing algorithms" conflates the two: you do write hash functions for your own key types (`GetHashCode`).
