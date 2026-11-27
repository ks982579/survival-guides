# Identities, Principals and Claims

The types that represent a signed-in user: `IIdentity`, `IPrincipal`, `ClaimsIdentity`, `ClaimsPrincipal`, and `Thread.CurrentPrincipal`. They live in `System.Security.Principal` and `System.Security.Claims`. Checking passwords: [hashing and passwords](0020_hashing_and_passwords.md).

## Authentication vs authorization

| | Question | Example |
|---|---|---|
| **Authentication** | Who are you? | Check username and password, then create an identity |
| **Authorization** | What may you do? | Check a role or claim before running a feature |

Authorize by **role** or group, not by named user, even if one person holds the role. When the person changes, change the role's members, not every access rule (p. 331).

## The types

| Type | Namespace | Holds |
|---|---|---|
| `IIdentity` | `System.Security.Principal` | `Name`, `IsAuthenticated`, `AuthenticationType` |
| `IPrincipal` | `System.Security.Principal` | `Identity`, `IsInRole(string)` |
| `Claim` | `System.Security.Claims` | One fact: `Type`, `Value`, `Issuer` |
| `ClaimTypes` | `System.Security.Claims` | Constant URIs, e.g. `ClaimTypes.Name`, `ClaimTypes.Role`, `ClaimTypes.Email` |
| `ClaimsIdentity : IIdentity` | `System.Security.Claims` | A set of claims plus an authentication type |
| `ClaimsPrincipal : IPrincipal` | `System.Security.Claims` | One or more identities. `Claims`, `IsInRole`, `FindFirst`, `HasClaim` |
| `GenericIdentity : ClaimsIdentity` | `System.Security.Principal` | Name + authentication type |
| `GenericPrincipal : ClaimsPrincipal` | `System.Security.Principal` | Identity + role names |

A principal is the user. An identity is one proof of who they are. Claims are facts the authority states about them.

## `GenericIdentity` and `GenericPrincipal` (book's way)

```csharp
using System.Security.Claims;
using System.Security.Principal;

GenericIdentity identity = new(name: "Bob", type: "PacktAuth");
GenericPrincipal principal = new(identity, roles: ["Sales", "TeamLeads"]);
Console.WriteLine($"{identity.IsAuthenticated} {identity.AuthenticationType} {identity.Name}"); // True PacktAuth Bob
Console.WriteLine($"{principal.IsInRole("Sales")} {principal.IsInRole("Admins")} {principal.IsInRole("sales")}"); // True False True
foreach (Claim c in principal.Claims) Console.WriteLine($"{c.Type}: {c.Value}");
// http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name: Bob
// http://schemas.microsoft.com/ws/2008/06/identity/claims/role: Sales
// http://schemas.microsoft.com/ws/2008/06/identity/claims/role: TeamLeads
```

- The roles become `ClaimTypes.Role` claims; the name becomes a `ClaimTypes.Name` claim.
- `GenericPrincipal.IsInRole` ignored case here: `"sales"` matched `"Sales"`.

## `ClaimsIdentity` and `ClaimsPrincipal` directly

```csharp
ClaimsIdentity anonymous = new([new Claim(ClaimTypes.Name, "Eve")]);
Console.WriteLine($"{anonymous.IsAuthenticated} {anonymous.Name}"); // False Eve  no authentication type

ClaimsIdentity alice = new(
    [new Claim(ClaimTypes.Name, "Alice"), new Claim(ClaimTypes.Role, "Admins"), new Claim(ClaimTypes.Email, "alice@example.com")],
    authenticationType: "Password");
ClaimsPrincipal user = new(alice);
Console.WriteLine($"{user.Identity?.IsAuthenticated} {user.Identity?.Name} {user.IsInRole("Admins")}"); // True Alice True
Console.WriteLine(user.FindFirst(ClaimTypes.Email)?.Value);   // alice@example.com
Console.WriteLine(user.HasClaim(ClaimTypes.Role, "Admins"));  // True
```

- `IsAuthenticated` is `true` only when `AuthenticationType` is not `null` or empty. Claims alone do not make an identity authenticated.
- `user.FindFirstValue(...)` does not compile in a console app: `error CS1061: 'ClaimsPrincipal' does not contain a definition for 'FindFirstValue'`. Use `FindFirst(...)?.Value`.
- ASP.NET Core gives you the request's user as a `ClaimsPrincipal`: `HttpContext.User`, or a `ClaimsPrincipal` handler parameter. See [parameter binding](../asp_net_core/0003_minimal_api_routes_and_binding.md#parameter-binding).

## `Thread.CurrentPrincipal`

A static slot for "the current user" (`IPrincipal?`). Continues the snippets above.

```csharp
Console.WriteLine(Thread.CurrentPrincipal is null); // True  nobody set it (run at program start)

Thread.CurrentPrincipal = principal;  // Bob
await Task.Delay(10);
Console.WriteLine(Thread.CurrentPrincipal?.Identity?.Name); // Bob  flows across await
await Task.Run(() => { Console.WriteLine(Thread.CurrentPrincipal?.Identity?.Name); Thread.CurrentPrincipal = user; }); // Bob
Console.WriteLine(Thread.CurrentPrincipal?.Identity?.Name); // Bob  change inside Task.Run did not leak back
Thread t = new(() => Console.WriteLine($"new thread: {Thread.CurrentPrincipal?.Identity?.Name ?? "null"}"));
t.Start(); t.Join();                                        // new thread: Bob
```

- Default is `null`. The book's "Log in failed." check (p. 336) relies on that.
- The value flows with async calls and into new threads and tasks. A change inside a task does not flow back to the caller.
- **Nothing checks it for you.** The book says it "will be checked when permission is needed to perform a secure action" (p. 334). On .NET 6+ that is not true: code access security (CAS) is not supported, so no runtime feature reads it. Your code must call `IsInRole`, as the book's `SecureFeature` does.

```csharp
// needs: using System.Security;
static void SecureFeature()
{
    if (Thread.CurrentPrincipal is null)
        throw new SecurityException("A user must be logged in to access this feature.");
    if (!Thread.CurrentPrincipal.IsInRole("Admins"))
        throw new SecurityException("User must be a member of Admins to access this feature.");
    Console.WriteLine("You have access to this secure feature.");
}
```

The book calls it inside `try`/`catch`. Alice (Admins) gets access; Bob gets `System.Security.SecurityException: User must be a member of Admins to access this feature.` (p. 338).

## Real apps

Do not build your own authentication system (p. 338). Use a standard such as OAuth 2.0 and OpenID Connect through a product: Microsoft Entra ID (the book calls it Azure Active Directory), or OpenIddict. In ASP.NET Core, use its authentication and authorization middleware and Identity.

## Questions

> [!question]
> Authentication vs authorization?

> [!answer]-
> Authentication checks who you are (credentials). Authorization checks what you may do (roles or claims).

> [!question]
> Why authorize by role even when only one person has it?

> [!answer]-
> When the person changes, you change the role's members. The access rules stay the same.

> [!question]
> A `ClaimsIdentity` has a name claim but no authentication type. Is it authenticated?

> [!answer]-
> No. `IsAuthenticated` is `true` only when `AuthenticationType` is not `null` or empty.

> [!question]
> How do the roles passed to `GenericPrincipal` show up in `Claims`?

> [!answer]-
> As claims of type `ClaimTypes.Role` (`http://schemas.microsoft.com/ws/2008/06/identity/claims/role`), one per role.

> [!question]
> You set `Thread.CurrentPrincipal`. Does .NET block a method if the user lacks a role?

> [!answer]-
> No. Code access security is not supported on .NET 6+. Nothing reads `CurrentPrincipal` for you; your code must call `IsInRole` and refuse.

> [!question]
> Code inside `Task.Run` sets `Thread.CurrentPrincipal`. Does the caller see the change after `await`?

> [!answer]-
> No. The value flows into the task, but changes made there do not flow back.

## Sources

- [Thread.CurrentPrincipal](https://learn.microsoft.com/en-us/dotnet/api/system.threading.thread.currentprincipal?view=net-10.0) (type `IPrincipal?`, role-based security)
- [ClaimsIdentity.IsAuthenticated](https://learn.microsoft.com/en-us/dotnet/api/system.security.claims.claimsidentity.isauthenticated?view=net-10.0) (true when `AuthenticationType` is not null or empty)
- [New name for Azure Active Directory](https://learn.microsoft.com/en-us/entra/fundamentals/new-name) (renamed Microsoft Entra ID in 2023)
- [.NET Framework technologies unavailable on .NET 6+](https://learn.microsoft.com/en-us/dotnet/core/porting/net-framework-tech-unavailable) (code access security not supported)
- Price (2025), *Tools and Skills for .NET 10*, ch. 8: authentication and authorization pp. 331–332; `IIdentity`, `GenericIdentity`, `Claim`, `ClaimTypes` pp. 332–333; `IPrincipal`, `CurrentPrincipal`, `GenericPrincipal` pp. 333–334; `LogIn` pp. 334–335; secure app pp. 335–337; `SecureFeature` pp. 337–338; real-world advice pp. 338–339.
- Outputs from runs on .NET 10 (SDK 10.0.115), Linux x64. Case-insensitive `IsInRole`, async flow of `CurrentPrincipal`, and the CS1061 error observed in runs, not from docs.
