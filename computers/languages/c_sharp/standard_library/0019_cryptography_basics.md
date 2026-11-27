# Cryptography Basics

Words, algorithm choices, key sizes and secure random numbers in `System.Security.Cryptography`. Later pages: [hashing and passwords](0020_hashing_and_passwords.md), [encryption](0021_encryption_aes.md), [digital signatures](0022_digital_signatures.md).

> [!warning]
> These pages show the primitives. For real apps, prefer a tested higher-level library or service (TLS, ASP.NET Core Identity, Data Protection). Small mistakes break security silently. The book says the same (p. 309).

## Vocabulary

| Term | Meaning |
|---|---|
| **Plaintext** / **ciphertext** | Data before / after encryption. The book says "cleartext" |
| **Encryption** | Two-way: plaintext → ciphertext → plaintext, with a key |
| **Symmetric** encryption | One secret key encrypts and decrypts (AES). Fast, any size of data |
| **Asymmetric** encryption | Key pair: public key encrypts, private key decrypts (RSA). Slow, small data only |
| **Hash** (verb) / **digest** (noun) | One-way. Any input → fixed-size output. Cannot be reversed |
| **MAC** (message authentication code) | Keyed hash, e.g. HMAC. Proves data was not changed by someone without the key |
| **Signature** | Made with a private key, checked with the public key. Proves who sent the data and that it is unchanged |
| **Key** | Secret (or key pair) the algorithm uses. A `byte[]` |
| **IV** (initialization vector) / **nonce** | Random or unique per message. Not secret. Sent with the ciphertext |
| **Salt** | Random bytes mixed into a password hash or key derivation. Not secret. Stored with the result |
| **KDF** (key derivation function) | Turns a password or other secret into key bytes. PBKDF2 here |
| **Authentication** | Who are you? Check credentials |
| **Authorization** | What may you do? Check roles or claims. See [identities and principals](0023_identities_and_principals.md) |

Combined in practice: a symmetric key encrypts the data, and an asymmetric algorithm agrees or protects that key. TLS works this way (p. 311).

## Which algorithm

| Job | Use | Avoid |
|---|---|---|
| Symmetric encryption | `AesGcm` (authenticated). Or `Aes` CBC plus HMAC | DES, 3DES (`TripleDES`), RC2, AES without an integrity check |
| Hash | `SHA256`, `SHA384`, `SHA512` | `MD5`, `SHA1` |
| MAC | `HMACSHA256` or stronger | Plain hash of `key + data` |
| Password storage | PBKDF2 with many iterations, or ASP.NET Core Identity's `PasswordHasher` | One fast hash, even salted |
| Signature | `RSA` (3072-bit, PSS padding) or `ECDsa` (P-256 or P-384) | `DSA` |
| Random bytes | `RandomNumberGenerator` | `System.Random` |

Microsoft SDL: AES is required for block encryption, other block ciphers must be replaced, SHA-2 for hashing, RSA ≥ 2048 bits (3072 recommended), ECDSA on P-256 minimum (P-384 recommended).

### Obsolete types

Use the abstract class and its `Create()` factory: `Aes.Create()`, `RSA.Create()`, `SHA256.Create()`. Derived provider types are obsolete. Compiler warnings on .NET 10:

```
DESCryptoServiceProvider   warning SYSLIB0021: 'Derived cryptographic types are obsolete. Use the Create method on the base type instead.'
RC2CryptoServiceProvider   warning SYSLIB0021
RijndaelManaged            warning SYSLIB0022: 'The Rijndael and RijndaelManaged types are obsolete. Use Aes instead.'
RandomNumberGenerator.Create("...")  warning SYSLIB0045: 'Cryptographic factory methods accepting an algorithm name are obsolete. Use the parameterless Create factory method on the algorithm type instead.'
new Rfc2898DeriveBytes(...)  warning SYSLIB0060: 'The constructors on Rfc2898DeriveBytes are obsolete. Use the static Pbkdf2 method instead.'
```

The book lists `DESCryptoServiceProvider`, `RC2CryptoServiceProvider` and `RijndaelManaged` as common symmetric algorithms (p. 314). Do not use them.

### Who does the maths

.NET calls the OS crypto library: CNG on Windows, OpenSSL on Linux. OS security fixes reach .NET apps at once. But an algorithm works only where the OS supports it. Example: SHA-3 needs Windows 11 build 25324+ or OpenSSL 1.1.1+, and is not available on macOS. Check `SHA3_256.IsSupported`, `AesGcm.IsSupported`.

## Key sizes

| Algorithm | Key size | Note |
|---|---|---|
| AES | 128, 192 or 256 bits (16, 24, 32 bytes) | `Aes.Create()` default: 256 |
| RSA | 2048 minimum, 3072 recommended | `RSA.Create()` default: 2048 |
| ECDSA | Curve P-256, P-384, P-521 | Much shorter keys and signatures than RSA |

Sizes in bits ≠ bytes. AES-256 uses a **32-byte** key.

```csharp
using System.Security.Cryptography;

using Aes aes = Aes.Create();
foreach (KeySizes k in aes.LegalKeySizes)
    Console.WriteLine($"{k.MinSize}-{k.MaxSize} step {k.SkipSize}"); // 128-256 step 64
aes.Key = RandomNumberGenerator.GetBytes(256);
// throws CryptographicException: Specified key is not a valid size for this algorithm.
```

## Random numbers for security

`System.Random` is predictable. For keys, IVs, nonces, salts, tokens and one-time codes use `RandomNumberGenerator`. Its static methods are the preferred way (Learn). They need no instance and no `Dispose`.

```csharp
using System.Security.Cryptography;

byte[] key = RandomNumberGenerator.GetBytes(32);    // new array
Span<byte> iv = stackalloc byte[16];
RandomNumberGenerator.Fill(iv);                      // fill an existing buffer
int die = RandomNumberGenerator.GetInt32(1, 7);      // 1 to 6, max exclusive
string hex = RandomNumberGenerator.GetHexString(16, lowercase: true);           // e.g. ba89da47f435dca5
string code = RandomNumberGenerator.GetString("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", 8); // e.g. C3UBCSG3
string[] picks = RandomNumberGenerator.GetItems<string>(["red", "green", "blue"], 4);  // e.g. red,green,red,red
int[] deck = [1, 2, 3, 4, 5];
RandomNumberGenerator.Shuffle<int>(deck);            // in place, e.g. 1,5,3,2,4
```

| Method | Returns | Since |
|---|---|---|
| `GetBytes(int count)` | New `byte[]` | .NET 6 |
| `Fill(Span<byte>)` | Fills the span | .NET Core 2.1 |
| `GetInt32(min, max)` | `int`, max exclusive | .NET Core 3.0 |
| `GetHexString(length)` | `length` hex characters (= `length / 2` bytes) | .NET 8 |
| `GetString(choices, length)`, `GetItems`, `Shuffle` | Random picks / in-place shuffle | .NET 8 |

The book's instance style still works. The instance is `IDisposable`, so dispose it:

```csharp
using (RandomNumberGenerator rng = RandomNumberGenerator.Create())
{
    byte[] salt = new byte[16];
    rng.GetBytes(salt);
}
```

The output is cryptographically strong, not "truly random" as the book says (pp. 330, 340). It is still the right tool.

## Questions

> [!question]
> Hash vs encryption: which one can be reversed?

> [!answer]-
> Encryption, with the key. A hash is one-way: any input gives a fixed-size digest that cannot be turned back into the input.

> [!question]
> MAC vs signature: what key does each use, and who can verify?

> [!answer]-
> A MAC (e.g. HMAC) uses one shared secret key; only holders of that key can create or verify it. A signature is made with a private key and verified by anyone with the public key.

> [!question]
> Are an IV and a salt secret?

> [!answer]-
> No. Both are random and stored or sent next to the ciphertext or hash. They must be unique, not secret.

> [!question]
> You call `RandomNumberGenerator.GetBytes(256)` for an AES-256 key. What goes wrong?

> [!answer]-
> 256 is bits, not bytes. AES-256 needs 32 bytes. A 256-byte key throws `CryptographicException: Specified key is not a valid size for this algorithm.`

> [!question]
> Why use `Aes.Create()` and not `new RijndaelManaged()` or `new AesCryptoServiceProvider()`?

> [!answer]-
> Derived provider types are obsolete (SYSLIB0021, SYSLIB0022). The abstract class's `Create()` returns the OS-backed implementation.

> [!question]
> Why can't you rely on SHA-3 in a cross-platform app?

> [!answer]-
> .NET uses the OS crypto library. SHA-3 needs Windows 11 build 25324+ or OpenSSL 1.1.1+ and is not on macOS. Check `SHA3_256.IsSupported`.

## Sources

- [Cross-platform cryptography in .NET](https://learn.microsoft.com/en-us/dotnet/standard/security/cross-platform-cryptography) (OS libraries, SHA-3 and AES-GCM platform tables)
- [Microsoft SDL cryptographic recommendations](https://learn.microsoft.com/en-us/security/sdl/cryptographic-recommendations) (AES required, replace 3DES, SHA-2, RSA 2048 minimum and 3072 recommended, ECDSA curves, use `RandomNumberGenerator`, `System.Random` insecure)
- [RandomNumberGenerator class](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.randomnumbergenerator?view=net-10.0) ("static members ... preferred", `Create(String)` obsolete, method list)
- [RandomNumberGenerator.GetHexString](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.randomnumbergenerator.gethexstring?view=net-10.0), [GetString](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.randomnumbergenerator.getstring?view=net-10.0), [Shuffle](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.randomnumbergenerator.shuffle?view=net-10.0) (.NET 8+)
- [SYSLIB0060](https://learn.microsoft.com/en-us/dotnet/fundamentals/syslib-diagnostics/syslib0060)
- Price (2025), *Tools and Skills for .NET 10*, ch. 8: warning p. 309; techniques pp. 310–311; keys and key sizes p. 311; IVs and salts p. 312; OS implementations and algorithm list pp. 313–314; random numbers pp. 329–331.
- Warnings, exception and outputs from runs on .NET 10 (SDK 10.0.115, runtime 10.0.15), Linux x64 with OpenSSL 3.0. Random outputs are one run's values.
