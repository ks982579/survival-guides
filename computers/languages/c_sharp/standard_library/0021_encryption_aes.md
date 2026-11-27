# Encryption with AES

Symmetric encryption with `AesGcm` and `Aes` (CBC), keys from passwords, and what is wrong with the book's `Protector` class. Terms: [cryptography basics](0019_cryptography_basics.md). PBKDF2 and HMAC: [hashing and passwords](0020_hashing_and_passwords.md).

## Pick a mode

| API | Mode | Integrity check | Use |
|---|---|---|---|
| `AesGcm` | GCM, **authenticated encryption** | Built in: a tag | First choice for new code |
| `Aes` + `EncryptCbc` / `DecryptCbc` (.NET 6+) | CBC with PKCS7 padding | None. Add an HMAC yourself | When a format needs CBC |
| `Aes` + `CreateEncryptor` + `CryptoStream` | CBC by default | None | Large streams. The book's style |

Encryption alone does not stop tampering. Microsoft: decrypting unauthenticated CBC data with padding is no longer safe (**padding oracle attack**). Verify a MAC or tag **before** decrypting.

## `AesGcm`

Later snippets on this page assume the same two `using` directives.

```csharp
using System.Security.Cryptography;
using System.Text;

Console.WriteLine(AesGcm.IsSupported); // True
byte[] key = RandomNumberGenerator.GetBytes(32);           // AES-256 key
byte[] plaintext = Encoding.UTF8.GetBytes("Hello Bob");

byte[] nonce = RandomNumberGenerator.GetBytes(AesGcm.NonceByteSizes.MaxSize); // 12 bytes, new for every message
byte[] ciphertext = new byte[plaintext.Length];          // GCM adds no padding
byte[] tag = new byte[AesGcm.TagByteSizes.MaxSize];      // 16 bytes

using (AesGcm gcm = new(key, tagSizeInBytes: 16))
    gcm.Encrypt(nonce, plaintext, ciphertext, tag);
Console.WriteLine($"{nonce.Length} {ciphertext.Length} {tag.Length}"); // 12 9 16

byte[] decrypted = new byte[ciphertext.Length];
using (AesGcm gcm = new(key, tagSizeInBytes: 16))
    gcm.Decrypt(nonce, ciphertext, tag, decrypted);
Console.WriteLine(Encoding.UTF8.GetString(decrypted)); // Hello Bob

ciphertext[0] ^= 1; // tamper with one bit
try
{
    using AesGcm gcm = new(key, tagSizeInBytes: 16);
    gcm.Decrypt(nonce, ciphertext, tag, decrypted);
}
catch (CryptographicException ex)
{
    Console.WriteLine($"{ex.GetType().Name}: {ex.Message}");
    // AuthenticationTagMismatchException: The computed authentication tag did not match the input authentication tag.
}
Console.WriteLine(Convert.ToHexString(decrypted)); // 000000000000000000  cleared on failure
```

- Send or store `nonce`, `tag` and `ciphertext` together. Only the key is secret.
- **Never reuse a nonce with the same key.** SDL calls nonce reuse in GCM catastrophic. A random 12-byte nonce per message, or a new key per message, avoids it.
- The nonce is always 12 bytes in .NET. The tag can be 12–16 bytes on Windows and Linux; use 16.
- `AuthenticationTagMismatchException` (.NET 8+) derives from `CryptographicException`. A wrong key throws it too.
- `new AesGcm(key)` without a tag size is obsolete: warning SYSLIB0053.

## `Aes` with CBC

```csharp
using Aes aes = Aes.Create();             // abstract class factory method; key is random
Console.WriteLine($"AES-{aes.KeySize}, {aes.Mode}, {aes.Padding}, block {aes.BlockSize} bits");
// AES-256, CBC, PKCS7, block 128 bits
byte[] iv = RandomNumberGenerator.GetBytes(aes.BlockSize / 8); // 16 bytes, new for every message
byte[] plain = Encoding.UTF8.GetBytes("Hello Bob");
byte[] cipher = aes.EncryptCbc(plain, iv);  // PKCS7 padding by default
Console.WriteLine(cipher.Length);           // 16  padded up to one block
Console.WriteLine(Encoding.UTF8.GetString(aes.DecryptCbc(cipher, iv))); // Hello Bob
Console.WriteLine(cipher.AsSpan().SequenceEqual(aes.EncryptCbc(plain, RandomNumberGenerator.GetBytes(16)))); // False
```

The IV makes equal plaintexts give different ciphertexts. It must be random and new per message. It is not secret.

### Wrong key does not always throw

A wrong key usually fails the padding check and throws `CryptographicException`. Not always:

```csharp
int noException = 0;
for (int i = 0; i < 100_000; i++)
{
    using Aes wrong = Aes.Create();
    try { wrong.DecryptCbc(cipher, iv); noException++; }
    catch (CryptographicException) { }
}
Console.WriteLine($"{noException} of 100,000 wrong keys gave no exception"); // 407 (second run: 325)
```

About 1 in 250–300 wrong keys "succeed" and return garbage. So an exception is not a reliable "wrong password" check.

### Encrypt-then-MAC

To use CBC safely: separate MAC key, HMAC over IV + ciphertext, check it in fixed time, then decrypt.

```csharp
byte[] encKey = RandomNumberGenerator.GetBytes(32), macKey = RandomNumberGenerator.GetBytes(32); // separate keys
using Aes aes = Aes.Create();
aes.Key = encKey;

byte[] iv = RandomNumberGenerator.GetBytes(16);
byte[] cipher = aes.EncryptCbc(Encoding.UTF8.GetBytes("Hello Bob"), iv);
byte[] tag = HMACSHA256.HashData(macKey, iv.Concat(cipher).ToArray());

cipher[0] ^= 1; // tamper
byte[] expected = HMACSHA256.HashData(macKey, iv.Concat(cipher).ToArray());
if (!CryptographicOperations.FixedTimeEquals(expected, tag))
    Console.WriteLine("Rejected before decrypting"); // Rejected before decrypting
else
    Console.WriteLine(Encoding.UTF8.GetString(aes.DecryptCbc(cipher, iv))); // Hello Bob  without the tamper line
```

## Encrypt with a password

A password is not a key. Derive the key with PBKDF2 and a random salt. Store salt, nonce and tag with the ciphertext.

```csharp
string packed = PasswordProtector.Encrypt("Hello Bob", "secret");
Console.WriteLine(packed.Length);                                   // 72  53 bytes as Base64
Console.WriteLine(packed == PasswordProtector.Encrypt("Hello Bob", "secret")); // False  new salt and nonce
Console.WriteLine(PasswordProtector.Decrypt(packed, "secret"));      // Hello Bob
try { PasswordProtector.Decrypt(packed, "123456"); }
catch (AuthenticationTagMismatchException) { Console.WriteLine("Wrong password or tampered data"); }

static class PasswordProtector
{
    const int SaltSize = 16, NonceSize = 12, TagSize = 16, KeySize = 32, Iterations = 600_000;

    // Output layout: salt | nonce | tag | ciphertext, as Base64
    public static string Encrypt(string plainText, string password)
    {
        byte[] plain = Encoding.UTF8.GetBytes(plainText);
        byte[] output = new byte[SaltSize + NonceSize + TagSize + plain.Length];
        Span<byte> salt = output.AsSpan(0, SaltSize);
        Span<byte> nonce = output.AsSpan(SaltSize, NonceSize);
        Span<byte> tag = output.AsSpan(SaltSize + NonceSize, TagSize);
        Span<byte> cipher = output.AsSpan(SaltSize + NonceSize + TagSize);

        RandomNumberGenerator.Fill(salt);
        RandomNumberGenerator.Fill(nonce);
        byte[] key = Rfc2898DeriveBytes.Pbkdf2(password, salt.ToArray(), Iterations, HashAlgorithmName.SHA256, KeySize);
        using AesGcm aes = new(key, TagSize);
        aes.Encrypt(nonce, plain, cipher, tag);
        return Convert.ToBase64String(output);
    }

    public static string Decrypt(string packed, string password)
    {
        byte[] input = Convert.FromBase64String(packed);
        byte[] salt = input[..SaltSize];
        ReadOnlySpan<byte> nonce = input.AsSpan(SaltSize, NonceSize);
        ReadOnlySpan<byte> tag = input.AsSpan(SaltSize + NonceSize, TagSize);
        ReadOnlySpan<byte> cipher = input.AsSpan(SaltSize + NonceSize + TagSize);

        byte[] key = Rfc2898DeriveBytes.Pbkdf2(password, salt, Iterations, HashAlgorithmName.SHA256, KeySize);
        byte[] plain = new byte[cipher.Length];
        using AesGcm aes = new(key, TagSize);
        aes.Decrypt(nonce, cipher, tag, plain); // throws AuthenticationTagMismatchException
        return Encoding.UTF8.GetString(plain);
    }
}
```

A wrong password now fails every time, because the tag check fails. Never hardcode the password: disassemblers can read it from the assembly (p. 318).

## What is wrong with the book's `Protector`

The book's `Encrypt`/`Decrypt` (pp. 315–318) use `new Rfc2898DeriveBytes(password, salt, 150_000, SHA256)`, a hardcoded salt `"7BANANAS"`, then `GetBytes(32)` for the key and `GetBytes(16)` for the IV, and a `CryptoStream` in CBC mode.

| Problem | Evidence |
|---|---|
| Does not build as the book says. Step 4–5 (p. 315) turn on warnings as errors | `error SYSLIB0060: 'Rfc2898DeriveBytes.Rfc2898DeriveBytes(string, byte[], int, HashAlgorithmName)' is obsolete` |
| IV comes from the password and a fixed salt, so it is the same every time. Same message + password → same ciphertext. The book's own advice says the IV must be random per message (pp. 312–313) | Output on p. 320 shows `eWt8sgL7aSt5DC9g74ONEPO7mjd55lXB/MmCZpUsFE0=` in both runs. Reproduced exactly on Linux x64 |
| No integrity check. "You entered the wrong password!" relies on a padding exception | 325–407 of 100,000 wrong keys gave no exception |
| Printed output does not match the code. Code and output say SHA256, but the ciphertext is the SHA-1 result | `Hello Bob`, `secret`, 150,000 iterations, UTF-16: SHA-1 gives `eWt8...FE0=`; SHA-256 gives `cfXh3czrkqmL3fx4TZ5qBnJL9guvE9XLwJPgbpmW7m0=` |
| Warning string lacks `$`, so it prints `{minimumMilliseconds}` literally (p. 316). The printed output shows different text (p. 320) | Read from the listing |

Kept from the book: AES-256, PBKDF2 with SHA-256, about 100 ms of key derivation, and recording the algorithm choices (cryptographic agility, p. 320).

## Questions

> [!question]
> What does `AesGcm` give you that `Aes` in CBC mode does not?

> [!answer]-
> An authentication tag. Decrypt checks it and throws `AuthenticationTagMismatchException` if the data, nonce or key is wrong. CBC has no integrity check.

> [!question]
> What must never happen with an AES-GCM nonce?

> [!answer]-
> Reuse with the same key. Use a new random 12-byte nonce per message, or a new key per message.

> [!question]
> Is a `CryptographicException` from `DecryptCbc` a reliable "wrong password" test?

> [!answer]-
> No. About 1 in 250–300 wrong keys still pass the padding check (325–407 of 100,000 in two runs) and return garbage. Use authenticated encryption or check an HMAC first.

> [!question]
> In encrypt-then-MAC, what does the MAC cover, and when is it checked?

> [!answer]-
> The IV and the ciphertext. It is checked with `FixedTimeEquals` before decrypting; tampered data is rejected without decrypting.

> [!question]
> Why does the book's `Protector.Encrypt` give the same ciphertext every run?

> [!answer]-
> Key and IV both come from the password and a hardcoded salt, so they never change. The IV should be random per message.

> [!question]
> Why does the book's `Protector` fail to build on .NET 10 with warnings as errors?

> [!answer]-
> Its `Rfc2898DeriveBytes` constructor is obsolete in .NET 10 (SYSLIB0060). Use `Rfc2898DeriveBytes.Pbkdf2`.

## Sources

- [CBC decryption vulnerability](https://learn.microsoft.com/en-us/dotnet/standard/security/vulnerabilities-cbc-mode) (padding oracle, encrypt-then-sign, constant-time MAC check)
- [Microsoft SDL cryptographic recommendations](https://learn.microsoft.com/en-us/security/sdl/cryptographic-recommendations) (random IVs never reused, AES-GCM nonce reuse, separate encryption and MAC keys)
- [Cross-platform cryptography](https://learn.microsoft.com/en-us/dotnet/standard/security/cross-platform-cryptography) (AES-GCM 12-byte nonce, tag sizes, `IsSupported`)
- [AesGcm.Decrypt](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.aesgcm.decrypt?view=net-10.0) (`AuthenticationTagMismatchException` in .NET 8+, plaintext cleared)
- [SymmetricAlgorithm.EncryptCbc](https://learn.microsoft.com/en-us/dotnet/api/system.security.cryptography.symmetricalgorithm.encryptcbc?view=net-10.0) (.NET 6+, PKCS7 default, IV length)
- [SYSLIB0060](https://learn.microsoft.com/en-us/dotnet/fundamentals/syslib-diagnostics/syslib0060)
- Price (2025), *Tools and Skills for .NET 10*, ch. 8: IVs p. 312; generating keys and IVs p. 313; `Protector` class pp. 315–318; console app and output pp. 318–320; cryptographic agility p. 320.
- All snippets run on .NET 10 (SDK 10.0.115), Linux x64, OpenSSL 3.0. SYSLIB0053 and SYSLIB0060 messages from the compiler. Book ciphertext reproduced by trying SHA-1 and SHA-256 with 1,000–300,000 iterations and UTF-8/UTF-16 plaintext.
