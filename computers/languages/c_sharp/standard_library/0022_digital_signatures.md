# Digital Signatures

Signing and verifying data with `RSA` and `ECDsa`, and sharing the public key as PEM. Terms: [cryptography basics](0019_cryptography_basics.md).

## What a signature proves

The sender signs with the **private** key. Anyone with the **public** key verifies. A valid signature shows the data is unchanged and came from the private key's holder. Anyone with the private key can sign as you, so keep it secret.

Signature algorithms sign a **hash** of the data, not the data itself.

| Method | You pass | Hashing |
|---|---|---|
| `SignData` / `VerifyData` | The data | Done for you |
| `SignHash` / `VerifyHash` | A hash you computed | Yours. Must use the same algorithm you name |

The book hashes first and calls `SignHash` (p. 327). `SignData` does the same in one call.

## RSA

```csharp
using System.Security.Cryptography;
using System.Text;

byte[] data = Encoding.UTF8.GetBytes("The cat sat on the mat.");
byte[] tampered = Encoding.UTF8.GetBytes("Xhe cat sat on the mat.");

using RSA signer = RSA.Create(3072);                 // new key pair
Console.WriteLine(RSA.Create().KeySize);              // 2048  default
byte[] rsaSig = signer.SignData(data, HashAlgorithmName.SHA256, RSASignaturePadding.Pss);
Console.WriteLine(rsaSig.Length);                     // 384  bytes = key size / 8

string publicPem = signer.ExportSubjectPublicKeyInfoPem();
Console.WriteLine(publicPem.Split('\n')[0]);          // -----BEGIN PUBLIC KEY-----
using RSA verifier = RSA.Create();
verifier.ImportFromPem(publicPem);                    // public key only
Console.WriteLine(verifier.VerifyData(data, rsaSig, HashAlgorithmName.SHA256, RSASignaturePadding.Pss));     // True
Console.WriteLine(verifier.VerifyData(tampered, rsaSig, HashAlgorithmName.SHA256, RSASignaturePadding.Pss)); // False

// SignHash: you hash first (book's way)
byte[] hash = SHA256.HashData(data);
byte[] viaHash = signer.SignHash(hash, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
Console.WriteLine(verifier.VerifyData(data, viaHash, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1)); // True
```

- `VerifyData` returns `False` if the data, the hash algorithm or the padding differ from signing. Checked: SHA384 instead of SHA256 → `False`; `Pkcs1` instead of `Pss` → `False`.
- A public-key-only object cannot sign. On Linux: `CryptographicException` (`error:1C880004:Provider routines::RSA lib`).
- Padding: `Pss` is the modern scheme. `Pkcs1` (PKCS #1 v1.5) is what the book uses; SDL allows it for signing in existing code.
- Key size: 2048 bits minimum, 3072 recommended by SDL. The book says to move to "3192-bit keys" after 2030 (p. 311). That number is wrong: the standard size is **3072**.

### Sharing the public key

| Format | Export | Import |
|---|---|---|
| PEM, SubjectPublicKeyInfo (`-----BEGIN PUBLIC KEY-----`) | `ExportSubjectPublicKeyInfoPem()` | `ImportFromPem(string)` |
| DER bytes | `ExportSubjectPublicKeyInfo()` | `ImportSubjectPublicKeyInfo(bytes, out int bytesRead)` |
| XML `<RSAKeyValue>` (book, p. 327) | `ToXmlString(false)` | `FromXmlString(string)` |

`false` in `ToXmlString(false)` excludes the private key. XML still works on .NET 10. PEM is the format OpenSSL and most other tools read.

## ECDSA

Elliptic Curve DSA. Same idea, much smaller keys and signatures. Continues the RSA snippet (`data`, `tampered`).

```csharp
using ECDsa ec = ECDsa.Create(ECCurve.NamedCurves.nistP256);
byte[] ecSig = ec.SignData(data, HashAlgorithmName.SHA256);
Console.WriteLine(ecSig.Length);                      // 64
using ECDsa ecVerifier = ECDsa.Create();
ecVerifier.ImportFromPem(ec.ExportSubjectPublicKeyInfoPem());
Console.WriteLine(ecVerifier.VerifyData(data, ecSig, HashAlgorithmName.SHA256));     // True
Console.WriteLine(ecVerifier.VerifyData(tampered, ecSig, HashAlgorithmName.SHA256)); // False
```

SDL: use P-256 minimum, P-384 recommended. No padding argument: ECDSA has none.

## RSA vs ECDSA

Measured on Linux x64, one thread, 1 second each:

| Operation | RSA-3072 | ECDSA P-256 |
|---|---|---|
| Sign | 1,988 / s | 63,615 / s |
| Verify | 35,906 / s | 23,128 / s |
| Key generation | 166 ms | under 1 ms |
| Signature size | 384 bytes | 64 bytes |

- RSA verifies faster. ECDSA signs much faster and is smaller.
- The book says "ECDSA is slower than RSA" (p. 326). True only for verifying.
- The book's reason to pick RSA over DSA: a signature is made once and verified many times, so fast verification matters (p. 326). The book also says DSA is rarely used today and ECDSA is its improved equivalent.

## Questions

> [!question]
> Which key signs, and which key verifies?

> [!answer]-
> The private key signs. The public key verifies. Anyone with the private key can sign as you.

> [!question]
> `SignData` vs `SignHash`: what do you pass to each?

> [!answer]-
> `SignData` takes the data and hashes it for you. `SignHash` takes a hash you computed; the algorithm you name must match the one you used.

> [!question]
> One character of the data changes. What does `VerifyData` return?

> [!answer]-
> `False`.

> [!question]
> How do you send an RSA public key to another app in a standard format?

> [!answer]-
> `ExportSubjectPublicKeyInfoPem()` gives a `-----BEGIN PUBLIC KEY-----` PEM string. The receiver calls `ImportFromPem`.

> [!question]
> Is ECDSA slower than RSA?

> [!answer]-
> Only for verifying (23,128/s vs 35,906/s here). It signed about 30 times faster than RSA-3072, generates keys almost instantly, and its signature is 64 bytes vs 384.

> [!question]
> What RSA key size does Microsoft SDL recommend?

> [!answer]-
> 2048 bits minimum, 3072 recommended. The book's "3192" is wrong.

## Sources

- [Microsoft SDL cryptographic recommendations](https://learn.microsoft.com/en-us/security/sdl/cryptographic-recommendations) (RSA 2048 minimum, 3072 recommended, PSS, PKCS #1 v1.5 for signing in existing code, ECDSA curves)
- [Cross-platform cryptography](https://learn.microsoft.com/en-us/dotnet/standard/security/cross-platform-cryptography) (PSS and PKCS1 signature support, ECDSA curves per OS)
- Price (2025), *Tools and Skills for .NET 10*, ch. 8: key sizes p. 311; signing, RSA vs DSA, ECDSA pp. 326–327; `GenerateSignature`/`ValidateSignature` pp. 327–328; signing app pp. 328–329.
- Snippets and timings run on .NET 10 (SDK 10.0.115), Linux x64, OpenSSL 3.0. Timings are one run on one machine.
