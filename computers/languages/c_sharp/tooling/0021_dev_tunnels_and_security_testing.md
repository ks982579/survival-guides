# Dev Tunnels and Security Testing

Dev tunnels (a public URL for a service on localhost), and what security testing covers: the OWASP Top 10:2025, scanners, and threat modelling. Integration tests themselves are in [integration testing ASP.NET Core](0012_integration_testing_aspnet_core.md).

## Dev tunnels

A **dev tunnel** gives a local web app a public HTTPS URL. Requests to the URL go through Microsoft's relay service to your machine. No deployment needed.

Use it to:

- Receive webhooks or callbacks from a third-party service.
- Test the app from a phone or tablet.
- Show work in progress to someone else.

| Term | Meaning |
|---|---|
| Tunnel | Remote access to one host through the relay. Has a unique DNS name, ports, and access control |
| Tunnel relay service | The cloud service that connects clients and host. Works when the host is behind a firewall |
| Tunnel host | Your machine. Takes connections from the relay and forwards them to local ports |
| Tunnel port | A port allowed through the tunnel. Each port can have its own protocol and access control |

**A login is required.** Hosting needs a Microsoft Entra ID, Microsoft, or GitHub account: "Dev tunnels doesn't support hosting tunnels anonymously." Not run for this page for that reason; the commands below are from the docs and the book.

```bash
curl -sL https://aka.ms/DevTunnelCliInstall | bash   # Linux, macOS. Windows: winget install Microsoft.devtunnel
devtunnel user login                                 # once
devtunnel echo http -p 8080                          # test server that echoes requests
devtunnel host -p 8080                               # prints the public URL and an "inspect" URL
```

| Access | Who can connect |
|---|---|
| Private (the CLI default) | Only the account that created the tunnel. The browser asks you to log in |
| Organization | Accounts in the same organisation. For a personal Microsoft account, same as Private. Not supported for GitHub accounts |
| Public | Anyone. No authentication |

| Tunnel type | URL |
|---|---|
| Temporary | New URL each time Visual Studio starts |
| Persistent | Same URL each time. Good for webhook registrations. Still works only while the project runs |

- Visual Studio 2022 17.6+: debug dropdown, **Dev Tunnels**, **Create a Tunnel**. It sets the environment variable `VS_TUNNEL_URL` to the tunnel URL when it starts the project.
- A private tunnel blocks API clients without credentials. Send the token from **Copy Tunnel Access Token** as header `X-Tunnel-Authorization: tunnel <TOKEN>`.
- Exposing localhost is a risk. Keep tunnels private unless the app is safe for anyone on the internet.
- Response times through a tunnel include the relay, so they are not real performance numbers.

## Security testing

Security testing looks for flaws an attacker can exploit: authentication, authorization, encryption, input handling, error handling. The book's minimum list for a .NET developer:

| Area | Start with |
|---|---|
| Known risks | The OWASP Top 10 (below) |
| Secure coding | Validate input; parameterised queries; ASP.NET Core authentication and authorization; encrypt sensitive data. See [hashing and passwords](../standard_library/0020_hashing_and_passwords.md), [cryptography basics](../standard_library/0019_cryptography_basics.md) |
| Automated tools | **SAST** (Static Application Security Testing): analyse source code. **DAST** (Dynamic Application Security Testing): attack the running app, e.g. **ZAP**. Run both in CI |
| Vulnerable packages | `dotnet package list --vulnerable`. See [Using NuGet](../packages/0000_using_nuget.md#cli-cheatsheet) |
| Threat modelling | Microsoft Threat Modeling Tool, OWASP Threat Dragon |
| Compliance | GDPR (personal data), HIPAA (health), PCI DSS (card payments), as the domain requires |

ZAP (Zed Attack Proxy) is a free, open-source web app scanner. The book calls it "OWASP ZAP". Its site now names it "ZAP by Checkmarx".

Integration tests can check authorization too. With `builder.Services.AddAuthentication().AddBearerToken()` and `app.MapGet("/admin", ...).RequireAuthorization()`:

```csharp
[Fact]
public async Task Admin_requires_authentication()
{
    HttpResponseMessage response = await factory.CreateClient().GetAsync("/admin");

    Assert.Equal(HttpStatusCode.Unauthorized, response.StatusCode); // passes
}
```

To test as a signed-in user, Learn registers a fake `AuthenticationHandler` under a `TestScheme` in `ConfigureTestServices` (not run here).

### OWASP Top 10:2025

OWASP (Open Web Application Security Project) is a non-profit foundation. Its **Top 10** is an awareness document: the most critical web application security risks. The OWASP site now presents the 2025 edition as the release. The book, written in November 2025, calls 2021 current and 2025 a release candidate. Search for "OWASP Top 10 2025": older lists are everywhere.

| ID | Risk | .NET mitigation (book) |
|---|---|---|
| A01:2025 | Broken Access Control | `[Authorize]`, authorization policies, least privilege |
| A02:2025 | Security Misconfiguration | Custom error pages, no detailed errors in production, audit configuration |
| A03:2025 | Software Supply Chain Failures | Update .NET and packages; scan dependencies |
| A04:2025 | Cryptographic Failures | HTTPS everywhere, `UseHsts()`, `UseHttpsRedirection()`, Data Protection API |
| A05:2025 | Injection | Parameterised queries (EF Core does this), validate input, HTML-encode output |
| A06:2025 | Insecure Design | Secure by design, threat modelling |
| A07:2025 | Authentication Failures | ASP.NET Core Identity, strong password policy, MFA |
| A08:2025 | Software or Data Integrity Failures | Verify signatures of third-party code and data |
| A09:2025 | Security Logging and Alerting Failures | Log security events without sensitive data, and monitor the logs |
| A10:2025 | Mishandling of Exceptional Conditions | Handle errors where they occur; fail into a known, safe state |

The names are from the OWASP site. The book's A08 says "and" for "or", and its A09 drops "Security".

- The Top 10 is not a testing standard. Some risks, such as Insecure Design, cannot be tested by a tool. For a verifiable standard OWASP points to the **Application Security Verification Standard (ASVS)**.
- **Microsoft Security Development Lifecycle (SDL)**: Microsoft's process and guidance for building secure software, for every phase, threat modelling included.

## Questions

> [!question]
> What does a dev tunnel do, and can you host one without an account?

> [!answer]-
> It gives a service on localhost a public URL, routed through a relay service to your machine. No: hosting needs a Microsoft Entra ID, Microsoft, or GitHub account.

> [!question]
> Who can open a dev tunnel URL by default?

> [!answer]-
> Only the account that created it (Private, the CLI default). Organization and Public widen access.

> [!question]
> SAST vs DAST?

> [!answer]-
> SAST analyses the source code without running it. DAST attacks the running app, for example with ZAP.

> [!question]
> What is A01 in the OWASP Top 10:2025, and what is new at A10?

> [!answer]-
> A01 is Broken Access Control. A10, new in 2025, is Mishandling of Exceptional Conditions.

> [!question]
> Why is the OWASP Top 10 not a good testing standard, and what does OWASP suggest instead?

> [!answer]-
> It ranks risks for awareness, and some risks (Insecure Design) cannot be tested by a tool. OWASP points to the Application Security Verification Standard (ASVS).

## Sources

- [Create and host a tunnel](https://learn.microsoft.com/en-us/azure/developer/dev-tunnels/get-started) (install, login required, no anonymous hosting, `echo`, `host`, private by default)
- [Dev tunnels in Visual Studio 2022](https://learn.microsoft.com/en-us/aspnet/core/test/dev-tunnels?view=aspnetcore-10.0) (use cases, VS 17.6+, Private/Organization/Public, temporary vs persistent, `VS_TUNNEL_URL`, `X-Tunnel-Authorization`)
- [OWASP Top 10:2025](https://top10.owasp.org/2025) (category names)
- [ZAP](https://www.zaproxy.org/) ("ZAP by Checkmarx", free and open source)
- [Integration tests in ASP.NET Core: mock authentication](https://learn.microsoft.com/en-us/aspnet/core/test/integration-tests?view=aspnetcore-10.0) (`TestScheme` handler)
- Price (2025), *Tools and Skills for .NET 10*, ch. 11: security testing intro p. 415. Ch. 12: dev tunnels pp. 470–477; security testing list pp. 477–478; OWASP and the Top 10 pp. 479–482; threat modelling and SDL pp. 483–484; exercise 12.1 (ASVS) p. 484.
- The `401` test was run with `Microsoft.AspNetCore.Mvc.Testing` 10.0.15, xUnit 2.9.3, .NET SDK 10.0.115, Linux x64. Dev tunnel commands were not run (they need an account login).
