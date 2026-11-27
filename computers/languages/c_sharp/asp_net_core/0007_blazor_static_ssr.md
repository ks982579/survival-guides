# Blazor Static SSR

Server-rendered pages with Razor components: routing with `@page`, layouts, `_Imports.razor`, and EF Core through DI.

## What static SSR is

**Static server-side rendering (static SSR)**: the server runs the component, sends finished HTML, and is done. No connection stays open. Buttons with `@onclick` do nothing.

A component with no render mode set uses static SSR. The other render modes (Interactive Server, Interactive WebAssembly, Interactive Auto) add interactivity.

Next, in reading order: [render modes](0008_blazor_render_modes.md), [components](0009_blazor_components.md) (parameters, events, binding, lifecycle), and [forms](0010_blazor_forms.md) (including [static SSR forms](0010_blazor_forms.md#static-ssr-form)).

Blazor (ASP.NET Core 3+) builds UI from **Razor components**: `.razor` files that mix HTML and C#.

| File | Extension | Used by |
|---|---|---|
| Razor component | `.razor` | Blazor |
| Routable component (a page) | `.razor` with `@page "/path"` | Blazor |
| Razor Page | `.cshtml` with `@page` | Razor Pages |
| Razor view | `.cshtml` | MVC |

Same Razor syntax, different frameworks. `.razor` and `.cshtml` are not interchangeable.

## Add it to an empty web project

```
Northwind.Web/
├── Program.cs
├── wwwroot/site.css
└── Components/
    ├── _Imports.razor      # @using lines for every component in this folder tree
    ├── App.razor           # root component: <html>, <head>, <body>
    ├── Routes.razor        # router
    ├── Layout/
    │   ├── MainLayout.razor
    │   └── NavMenu.razor
    └── Pages/
        ├── Index.razor     # @page "/"
        └── Suppliers.razor # @page "/suppliers"
```

`Program.cs`:

```csharp
using Northwind.Web.Components; // App

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddRazorComponents();

var app = builder.Build();
app.UseHttpsRedirection();
app.UseAntiforgery();
app.MapStaticAssets();
app.MapRazorComponents<App>();
app.Run();
```

| Call | Does |
|---|---|
| `AddRazorComponents()` | Registers Razor component services |
| `UseAntiforgery()` | Required. See [middleware order](0001_middleware_and_static_files.md#recommended-order) |
| `MapRazorComponents<App>()` | Finds routable components and sets `App` as the root component |

`_Imports.razor`:

```razor
@using Microsoft.AspNetCore.Components.Routing
@using Microsoft.AspNetCore.Components.Web
@using Northwind.Web
@using Northwind.Web.Components
@using Northwind.Web.Components.Layout
@using Northwind.EntityModels
```

The **imports file** applies its directives to all `.razor` files in its folder and subfolders.

`App.razor`:

```razor
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <link href="site.css" rel="stylesheet" />
    <HeadOutlet />
</head>
<body>
    <Routes />
</body>
</html>
```

`<HeadOutlet />` renders what pages put in `<head>`, such as `<PageTitle>`.

`Routes.razor`:

```razor
<Router AppAssembly="typeof(Program).Assembly">
    <Found Context="routeData">
        <RouteView RouteData="routeData" DefaultLayout="typeof(MainLayout)" />
    </Found>
</Router>
```

The `Router` finds components with `@page` in the assembly. `DefaultLayout` wraps every page in `MainLayout`. A URL with no match returns 404.

## A page

`Pages/Index.razor`:

```razor
@page "/"
<PageTitle>Northwind B2B</PageTitle>
<h1>Welcome to Northwind B2B</h1>
<p>It's @DayName! Our customers include restaurants, hotels, and cruise lines.</p>
@* Razor comment: not sent to the browser. *@

@code {
    private string DayName { get; set; } = DateTime.Now.ToString("dddd");
}
```

```bash
curl -s http://localhost:5130/
# <!doctype html>
# <html lang="en"><head><meta charset="utf-8">
#     <link href="site.css" rel="stylesheet">
#     <title>Northwind B2B</title></head>
# <body><nav><a href="/" class="active" aria-current="page">Home</a>
#     <a href="suppliers">Suppliers</a></nav>
# <main>
# <h1>Welcome to Northwind B2B</h1>
# <p>It&#x27;s Friday! Our customers include restaurants, hotels, and cruise lines.</p></main></body></html>
```

| Syntax | Name | Does |
|---|---|---|
| `@page "/"` | `@page` directive | Makes the component routable at that URL |
| `@DayName` | Implicit Razor expression | Writes the value, HTML-encoded |
| `@code { }` | `@code` block | C# members of the component class |
| `@if`, `@foreach` | Control structures | C# control flow around markup |
| `@* ... *@` | Razor comment | Removed on the server, never sent |
| `@inject T Name` | `@inject` directive | Gets a service from DI into property `Name` |

- The file name is the class name. Naming rules: see [components](0009_blazor_components.md#component-files).
- `wwwroot/index.html` and `@page "/"` can both exist. See [default documents](0001_middleware_and_static_files.md#default-documents).

## Layouts

`Layout/MainLayout.razor`:

```razor
@inherits LayoutComponentBase
<NavMenu />
<main>
    @Body
</main>
```

`Layout/NavMenu.razor`:

```razor
<nav>
    <NavLink href="/" Match="NavLinkMatch.All">Home</NavLink>
    <NavLink href="suppliers">Suppliers</NavLink>
</nav>
```

- A **layout component** inherits `LayoutComponentBase`. `@Body` is where the page renders.
- `NavLink` renders an `<a>`. It adds `class="active"` when the URL matches. `NavLinkMatch.All` = match the whole URL, so `/` is not active on `/suppliers`.

| Set layout with | Scope | Precedence |
|---|---|---|
| `@layout MyLayout` in a page | That page | Highest |
| `@layout MyLayout` in a folder's `_Imports.razor` | Pages in that folder | Middle |
| `DefaultLayout` on `RouteView` | All pages | Lowest |

Do not put `@layout` in the root `_Imports.razor`: the layout gets applied to itself, an infinite loop. Keep layouts in their own folder.

## EF Core in a page

Register the `DbContext` in DI:

```csharp
builder.Services.AddDbContext<NorthwindContext>(options =>
    options.UseSqlite(builder.Configuration.GetConnectionString("Northwind")));
```

`appsettings.json`: `"ConnectionStrings": { "Northwind": "Data Source=northwind.db" }`. `GetConnectionString("Northwind")` reads `ConnectionStrings:Northwind`.

`Pages/Suppliers.razor`:

```razor
@page "/suppliers"
@using Microsoft.EntityFrameworkCore
@inject NorthwindContext Db

<PageTitle>Suppliers</PageTitle>
<h1>Suppliers</h1>
<table>
    <tr><th>Company</th><th>Country</th></tr>
    @foreach (Supplier s in _suppliers)
    {
        <tr><td>@s.CompanyName</td><td>@s.Country</td></tr>
    }
</table>

@code {
    private List<Supplier> _suppliers = [];

    protected override async Task OnInitializedAsync() =>
        _suppliers = await Db.Suppliers.OrderBy(s => s.Country).ThenBy(s => s.CompanyName).ToListAsync();
}
```

```bash
curl -s http://localhost:5130/suppliers | grep -o "<table>.*</table>"
# <table><tr><th>Company</th><th>Country</th></tr><tr><td>Tokyo Traders</td><td>Japan</td></tr><tr><td>Exotic Liquids</td><td>UK</td></tr><tr><td>Bigfoot Breweries</td><td>USA</td></tr></table>
```

- The demo database is seeded with `HasData` and created by `Database.EnsureCreated()` at startup. Not shown.
- `OnInitializedAsync` runs when the component is initialized. Static SSR sends the HTML after the task completes, so the rows are in the response.
- Without `@using Microsoft.EntityFrameworkCore`: `error CS1061: 'IOrderedQueryable<Supplier>' does not contain a definition for 'ToListAsync'`.

### Lifetime

`AddDbContext` registers the context as **scoped** (see [service lifetimes](../packages/0009_dependency_injection.md#lifetimes)). Setup of the context itself: [EF Core setup](../packages/0002_ef_core_setup_and_models.md).

| Rendering | One scope = | Scoped `DbContext` |
|---|---|---|
| Static SSR | One HTTP request | Fine. Layout and page share one instance per request; the next request gets a new one |
| Interactive Server | One circuit (a user's live connection) | Shared by all components of that user, possibly at the same time. `DbContext` is not thread safe. Use `AddDbContextFactory` and create a context per operation |

## Questions

> [!question]
> What is static SSR? Which render mode does a component get if none is set?

> [!answer]-
> Static server-side rendering: the server renders the component to HTML and sends it. No interactivity, no open connection. With no render mode set, the component uses static SSR.

> [!question]
> Which three calls in `Program.cs` enable Razor components?

> [!answer]-
> `builder.Services.AddRazorComponents()`, `app.UseAntiforgery()`, `app.MapRazorComponents<App>()`.

> [!question]
> What does `_Imports.razor` do?

> [!answer]-
> Its directives (e.g. `@using`) apply to every `.razor` file in its folder and subfolders.

> [!question]
> What makes a component a layout? Where does the page go?

> [!answer]-
> It inherits `LayoutComponentBase` (`@inherits LayoutComponentBase`). The page renders where `@Body` is.

> [!question]
> A page sets `@layout A`, its folder's `_Imports.razor` sets `@layout B`, and `RouteView` has `DefaultLayout="typeof(C)"`. Which layout is used?

> [!answer]-
> `A`. A page's own `@layout` beats the imports file, which beats `DefaultLayout`.

> [!question]
> Is a scoped `DbContext` safe in static SSR? In Interactive Server?

> [!answer]-
> Static SSR: yes, one per HTTP request. Interactive Server: the scope is the circuit, so components share it, possibly at the same time, and `DbContext` is not thread safe. Use `AddDbContextFactory`.

## Sources

- [Blazor render modes](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/render-modes?view=aspnetcore-10.0) (static SSR, the four render modes, no render mode = static, `AddRazorComponents`, `MapRazorComponents`)
- [Blazor layouts](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/layouts?view=aspnetcore-10.0) (`LayoutComponentBase`, `@Body`, `@layout`, imports file, `DefaultLayout`, precedence, infinite loop warning)
- [Blazor dependency injection](https://learn.microsoft.com/en-us/aspnet/core/blazor/fundamentals/dependency-injection?view=aspnetcore-10.0) (`@inject`, scoped per HTTP request vs per circuit)
- [Blazor with EF Core](https://learn.microsoft.com/en-us/aspnet/core/blazor/blazor-ef-core?view=aspnetcore-10.0) (`AddDbContext` is scoped, `DbContext` not thread safe, `AddDbContextFactory`)
- [ASP.NET Core middleware](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/middleware/?view=aspnetcore-10.0) (`UseAntiforgery`, Blazor Web App pipeline)
- Price, M. J. (2025). *C# 14 and .NET 10*: ch. 12, file types table p. 613, `AddNorthwindContext` and lifetime pp. 637–639; ch. 13, Blazor hosting models pp. 670–671, components and Razor pp. 671–672, enabling static SSR pp. 672–675, page code pp. 675–676, layouts pp. 677–678, suppliers page pp. 679–680, EF Core pp. 683–685.
- Run on .NET SDK 10.0.115 with EF Core SQLite 10.0.15, Linux. HTML shown is real `curl` output. `CS1061` is a real compiler error. Per-request scope checked by injecting a scoped service into the layout and the page: same ID within a request, new ID on the next.
