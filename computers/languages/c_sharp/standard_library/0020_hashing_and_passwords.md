# Hashing and Passwords

SHA-2 hashes, HMAC, and storing passwords with PBKDF2 in `System.Security.Cryptography`. Terms: [cryptography basics](0019_cryptography_basics.md).

## Hash algorithms

| Algorithm | Digest | Use? |
|---|---|---|
| `MD5` | 16 bytes | No. Not collision resistant |
| `SHA1` | 20 bytes | No. Public collision in 2017 |
| `SHA256`, `SHA384`, `SHA512` (SHA-2) | 32, 48, 64 bytes | Yes. SHA-256 minimum, SHA-384 recommended by Microsoft SDL |
| `SHA3_256`, `SHA3_384`, `SHA3_512` (.NET 8+) | 32, 48, 64 bytes | Yes, where `IsSupported` is `true`. Not on macOS |
| `Shake128`, `Shake256` (.NET 8+) | Any length you ask for | Extendable-output functions (XOF) |

A good hash has:
- **Collision resistance**: hard to find any two inputs with the same digest.
- **Preimage resistance**: given a digest, hard to find an input that produces it.

## One-shot `HashData`

Static `HashData` is the short way. No instance, no `Dispose`.

```csharp
using System.Security.Cryptography;
using System.Text;

byte[] data = Encoding.UTF8.GetBytes("abc");
Console.WriteLine(Convert.ToHexStringLower(SHA256.HashData(data)));
// ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad
Console.WriteLine(SHA256.HashSizeInBytes);                 // 32
Console.WriteLine(SHA256.HashData(new byte[1_000_000]).Length); // 32  any input, fixed size

using (FileStream fs = File.OpenRead("big.txt"))
    Console.WriteLine(Convert.ToHexStringLower(SHA256.HashData(fs))[..16]); // ba7816bf8f01cfea  file holds "abc"

Console.WriteLine(SHA3_256.IsSupported);                   // True  on Linux with OpenSSL 3.0
```

- Hash **bytes**, so pick the text encoding on purpose. `Encoding.UTF8` and `Encoding.Unicode` give different digests for the same string.
- The digest matches other tools: `printf abc | sha256sum` gives the same hex.
- The book uses `SHA256.Create()` and `ComputeHash` without disposing the instance (pp. 324, 327). `HashData` avoids both problems.

## HMAC: hash with a key

A plain hash proves nothing about who made it. Anyone can recompute it. An **HMAC** needs a secret key. Use it to detect tampering by someone without the key.

```csharp
byte[] key = Encoding.UTF8.GetBytes("shared secret key");
Console.WriteLine(Convert.ToHexStringLower(HMACSHA256.HashData(key, data))[..16]); // 98118407f42cd1cd
```

`openssl dgst -sha256 -hmac "shared secret key"` gives the same value. In real use the key is random bytes: `RandomNumberGenerator.GetBytes(32)`.

Compare MACs and hashes with `CryptographicOperations.FixedTimeEquals`. It takes the same time whatever the contents. `==` on strings stops at the first different character, which leaks timing. `SequenceEqual` is not fixed-time either.

## Passwords: salt and slow hash

Do **not** store passwords, or one fast hash of them.

| Threat | Defence |
|---|---|
| Same password → same digest, so a **rainbow table** (precomputed digests) cracks all of them | **Salt**: random bytes per user, stored with the hash |
| Fast hash → attacker tries billions of guesses | **Key stretching**: a deliberately slow algorithm with a work factor (PBKDF2 iterations) |
| Timing leaks during compare | `FixedTimeEquals` |

Measured on Linux x64, one thread:

```
SHA-256:              2,576,148 guesses per second
PBKDF2-SHA256 600k:        10.9 guesses per second
```

### PBKDF2 with `Rfc2898DeriveBytes.Pbkdf2`

```csharp
using System.Security.Cryptography;

const int SaltSize = 16, HashSize = 32, Iterations = 600_000;
HashAlgorithmName Algorithm = HashAlgorithmName.SHA256;

(byte[] Salt, byte[] Hash) HashPassword(string password)
{
    byte[] salt = RandomNumberGenerator.GetBytes(SaltSize);
    return (salt, Rfc2898DeriveBytes.Pbkdf2(password, salt, Iterations, Algorithm, HashSize));
}

bool VerifyPassword(string password, byte[] salt, byte[] storedHash)
{
    byte[] candidate = Rfc2898DeriveBytes.Pbkdf2(password, salt, Iterations, Algorithm, HashSize);
    return CryptographicOperations.FixedTimeEquals(candidate, storedHash);
}

var alice = HashPassword("Pa$$w0rd");                                // 97-120 ms in two runs
var bob = HashPassword("Pa$$w0rd");
Console.WriteLine(alice.Hash.AsSpan().SequenceEqual(bob.Hash));      // False  different salts
Console.WriteLine(VerifyPassword("Pa$$w0rd", alice.Salt, alice.Hash)); // True
Console.WriteLine(VerifyPassword("secret", alice.Salt, alice.Hash));   // False
```

- `Pbkdf2(string, ...)` encodes the password as UTF-8.
- Supported hashes: SHA1, SHA256, SHA384, SHA512. Never SHA1 for new code.
- Store the salt, iteration count and algorithm with the hash. Then you can raise the count later and still check old hashes. The book calls this **cryptographic agility** (p. 320).
- Iterations: OWASP recommends 600,000 for PBKDF2-HMAC-SHA256 (220,000 for SHA512). The book's rule: aim for about 100 ms on the target machine (p. 313). Both land in the same place here.
- OWASP ranks Argon2id, scrypt and bcrypt above PBKDF2. `System.Security.Cryptography` has no types for them; they need packages. PBKDF2 is the choice when FIPS-140 compliance is needed.
- In ASP.NET Core apps, Microsoft says new apps should use Identity's `PasswordHasher<TUser>`, not raw PBKDF2. Its V3 default is PBKDF2 with 100,000 iterations.
- `new Rfc2898DeriveBytes(...)` is obsolete in .NET 10: warning SYSLIB0060. Use the static `Pbkdf2`.

### What the book's `SaltAndHashPassword` gets wrong

The book's `Protector.Register`/`CheckPassword` (pp. 322–324) hash `password + salt` once with SHA-256 and compare Base64 strings with `==`.

| Book | Problem | Fix |
|---|---|---|
| One SHA-256 | Fast: about 2.5 million guesses per second above. The book itself says simple hashing should not be used for passwords (p. 310) | `Pbkdf2` with 600,000 iterations |
| `saltedHashedPassword == hashedPassword` | Not fixed-time | `CryptographicOperations.FixedTimeEquals` on the bytes |

The random 16-byte salt per user is correct.

Book error (p. 310): it says PBKDF2, bcrypt and scrypt "guarantee that there cannot be two inputs that generate the same digest". They do not. Any fixed-size output has collisions. Their point is to be **slow**, so guessing is expensive.

## Questions

> [!question]
> Why is a plain SHA-256 hash not a MAC?

> [!answer]-
> Anyone can recompute it from the data. An HMAC needs a secret key, so only key holders can create a valid one.

> [!question]
> Two users pick the same password. With salting, are their stored hashes the same?

> [!answer]-
> No. Each user gets a different random salt, so the hashes differ. That defeats rainbow tables.

> [!question]
> Why is one salted SHA-256 still bad for passwords?

> [!answer]-
> It is fast. One thread managed about 2.5 million SHA-256 guesses per second, against about 11 per second for PBKDF2 with 600,000 iterations.

> [!question]
> What must you store next to a PBKDF2 password hash?

> [!answer]-
> The salt, the iteration count and the hash algorithm. They are needed to recompute and check the hash, and let you upgrade later.

> [!question]
> Why compare hashes with `CryptographicOperations.FixedTimeEquals` instead of `==`?

> [!answer]-
> `==` stops at the first different byte, so timing leaks how much matched. `FixedTimeEquals` takes time that depends only on the length.

> [!question]
> How many iterations for PBKDF2-HMAC-SHA256, per OWASP?

> [!answer]-
> 600,000.

## Sources

- [Microsoft SDL cryptographic recommendations](https://learn.microsoft.com/en-us/security/sdl/cryptographic-recommendations) (SHA-2, SHA-384 recommended, HMAC-SHA2)
- [Cross-platform cryptography](https://learn.microsoft.com/en-us/dotnet/standard/security/cross-platform-cryptography) (SHA-3 and SHAKE support per OS)
- [Rfc2898DeriveBytes.Pbkdf2](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.rfc2898derivebytes.pbkdf2?view=net-10.0) (overloads, UTF-8, supported hashes)
- [SYSLIB0060](https://learn.microsoft.com/en-us/dotnet/fundamentals/syslib-diagnostics/syslib0060) (constructors obsolete in .NET 10)
- [CryptographicOperations.FixedTimeEquals](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.cryptographicoperations.fixedtimeequals?view=net-10.0)
- [Hash passwords in ASP.NET Core](https://learn.microsoft.com/en-us/aspnet/core/security/data-protection/consumer-apis/password-hashing?view=aspnetcore-10.0) (new apps should use `PasswordHasher`)
- [PasswordHasherOptions.IterationCount](https://learn.microsoft.com/en-us/dotnet/api/microsoft.aspnetcore.identity.passwordhasheroptions.iterationcount?view=aspnetcore-10.0) (default 100,000)
- [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) (600,000 iterations, algorithm ranking, salts)
- Price (2025), *Tools and Skills for .NET 10*, ch. 8: hashing and passwords p. 310; salts p. 312; iteration rule p. 313; crypto agility p. 320; hash table and SHA-2/SHA-3 pp. 321–322; `Register`/`CheckPassword`/`SaltAndHashPassword` pp. 322–324; hashing app pp. 324–326.
- Outputs from runs on .NET 10 (SDK 10.0.115), Linux x64, OpenSSL 3.0. SHA-256 and HMAC values cross-checked with `sha256sum` and `openssl dgst`.
