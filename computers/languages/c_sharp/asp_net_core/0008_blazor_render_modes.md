# Blazor Render Modes

Where a Blazor component runs, how to choose with `@rendermode`, and the Blazor Web App template that hosts server and browser components.

## The four render modes

| Render mode | `@rendermode` value | Runs on | Interactive |
|---|---|---|---|
| Static server-side rendering (**static SSR**) | none: the default | Server, once per HTTP request | No |
| **Interactive Server** (interactive SSR) | `InteractiveServer` | Server. UI events travel over a SignalR connection called a **circuit** | Yes |
| **Interactive WebAssembly** (client-side rendering, CSR) | `InteractiveWebAssembly` | Browser. The .NET runtime and app are downloaded and run on WebAssembly | Yes |
| **Interactive Auto** | `InteractiveAuto` | Server on the first visit. Browser on later visits, once the WebAssembly bundle is downloaded and cached | Yes |

In static SSR, event handlers such as `@onclick` are not called. See [static SSR](0007_blazor_static_ssr.md).

## Applying a render mode

```razor
@* On the component definition: the @rendermode Razor directive *@
@page "/counter"
@rendermode InteractiveServer

@* On one instance: the @rendermode directive attribute *@
<Where Label="wasm" @rendermode="InteractiveWebAssembly" />

@* Whole app: in App.razor *@
<Routes @rendermode="InteractiveServer" />
```

- Short names like `InteractiveServer` come from `@using static Microsoft.AspNetCore.Components.Web.RenderMode` in the template's `_Imports.razor`. Without it, write `RenderMode.InteractiveServer`.
- The directive needs a static render mode instance. The directive attribute takes any instance, e.g. `new InteractiveWebAssemblyRenderMode(prerender: false)`.
- No `@rendermode` means the component inherits its parent's mode. The root `App` component is always static, so by default everything is static SSR.
- A routable page (`@page`) uses the `Router`'s mode, so `<Routes @rendermode=...>` sets the whole app.

## Seeing where a component runs

`RendererInfo.Name` (.NET 9+) is `Static`, `Server`, `WebAssembly` or `WebView`. `RendererInfo.IsInteractive` is `false` during prerendering and static SSR.

```razor
@* Demo.Client/Where.razor *@
<p id="@Label">@Label: @RendererInfo.Name, interactive: @RendererInfo.IsInteractive, count: @count
    <button @onclick="() => count++">+1</button></p>

@code {
    [Parameter] public string Label { get; set; } = "";
    private int count;
}
```

```razor
@* Demo/Components/Pages/Modes.razor: a static SSR page *@
@page "/modes"

<Where Label="none" />
<Where Label="server" @rendermode="InteractiveServer" />
<Where Label="wasm" @rendermode="InteractiveWebAssembly" />
<Where Label="auto" @rendermode="InteractiveAuto" />
```

| Instance | HTML response (curl) | In the browser, after one click on each button |
|---|---|---|
| `none` | `Static, interactive: False, count: 0` | `Static, interactive: False, count: 0` |
| `server` | `Static, interactive: False, count: 0` | `Server, interactive: True, count: 1` |
| `wasm` | `Static, interactive: False, count: 0` | `WebAssembly, interactive: True, count: 1` |
| `auto` | `Static, interactive: False, count: 0` | `WebAssembly, interactive: True, count: 1` |

- The HTML response shows **prerendering**: interactive components are first rendered to static HTML on the server, then become interactive in the browser.
- `auto` picked WebAssembly here because the `wasm` instance already loaded the runtime. Auto prefers the mode of interactive components already on the page.
- `auto` alone on a page, browser cache cleared: first visit `Server`, next visit `WebAssembly`.
- Auto decides once per component. It never switches a component that is already on the page.

## Prerendering

On by default for all three interactive modes. Turn it off per instance:

```razor
<UsesClientClock @rendermode="new InteractiveWebAssemblyRenderMode(prerender: false)" />
```

`InteractiveServerRenderMode(prerender: false)` works the same way. Side effect of prerendering: `OnInitialized{Async}` runs twice. See [components](0009_blazor_components.md#lifecycle).

A WebAssembly component is prerendered **on the server**. Its services must be registered in the server's `Program.cs` too. Registered only in `Demo.Client/Program.cs`:

```
System.InvalidOperationException: Cannot provide a value for property 'Clock' on type 'Demo.Client.UsesClientClock'. There is no registered service of type 'Demo.Client.ClientClock'.
```

Fix: register the service in both projects, or turn off prerendering for that component. With `prerender: false`, the page above renders `client clock` in the browser.

## Rules

| Rule | Error when broken |
|---|---|
| A child can't use a different interactive mode than its parent | Server page with a WebAssembly child: `System.NotSupportedException: Cannot create a component of type 'Demo.Client.Where' because its render mode 'Microsoft.AspNetCore.Components.Web.InteractiveWebAssemblyRenderMode' is not supported by interactive server-side rendering.` The circuit is terminated. |
| A static parent passes only JSON-serializable parameters to an interactive child. No child content, no `RenderFragment` | `System.InvalidOperationException: Cannot pass the parameter 'ChildContent' to component 'Box' with rendermode 'InteractiveServerRenderMode'. This is because the parameter is of the delegate type 'Microsoft.AspNetCore.Components.RenderFragment', which is arbitrary code and cannot be serialized.` |
| WebAssembly and Auto components are built from the `.Client` project, so they are in the downloaded bundle | |

Different interactive modes on **sibling** components are fine (the `/modes` page above).

## Streaming rendering

Without it, the server finishes `OnInitializedAsync` before it sends any HTML. `@attribute [StreamRendering]` (static SSR or prerendering) sends the page at once with placeholder content, then streams the finished content over the same response.

The template's `Weather.razor` uses it. It has no `@rendermode`, so it is static SSR, not Interactive Server. Its curl output has `Loading...` first, then a `<blazor-ssr>` block with the table later in the same response.

## Blazor Web App template

`dotnet new blazor` is the **Blazor Web App** template (.NET 8+). `dotnet new blazorwasm` is the **Blazor WebAssembly Standalone App** (client only). On SDK 10.0.115, `dotnet new list blazor` shows only these two. The old Blazor Server templates are not installed.

| `--interactivity` (`-int`) | Projects created | `AddRazorComponents()` is followed by |
|---|---|---|
| `None` | `App` | nothing |
| `Server` (default) | `App` | `.AddInteractiveServerComponents()` |
| `WebAssembly` | `App`, `App.Client` | `.AddInteractiveWebAssemblyComponents()` |
| `Auto` | `App`, `App.Client` | both |

- `--all-interactive` (`-ai`): puts the render mode on `<Routes>` and `<HeadOutlet>` in `App.razor`. Without it, interactivity is per page or component.
- `--empty` (`-e`): no sample pages.

`dotnet new blazor --interactivity Auto -o Demo`:

```
Demo/                          # server project, Microsoft.NET.Sdk.Web
├── Program.cs                 # WebApplication; registers render modes
├── Components/
│   ├── App.razor              # root component: <html>, <Routes />, blazor.web.js
│   ├── Routes.razor           # Router over the server and .Client assemblies
│   ├── Layout/                # MainLayout, NavMenu, ReconnectModal (new in .NET 10)
│   └── Pages/                 # Home, Weather, Error, NotFound: static SSR
Demo.Client/                   # Microsoft.NET.Sdk.BlazorWebAssembly
├── Program.cs                 # WebAssemblyHostBuilder
└── Pages/Counter.razor        # @rendermode InteractiveAuto
```

Server `Program.cs`, Blazor parts:

```csharp
builder.Services.AddRazorComponents()
    .AddInteractiveServerComponents()       // services for Interactive Server
    .AddInteractiveWebAssemblyComponents(); // services for Interactive WebAssembly

// ...
app.MapRazorComponents<App>()
    .AddInteractiveServerRenderMode()
    .AddInteractiveWebAssemblyRenderMode()
    .AddAdditionalAssemblies(typeof(Demo.Client._Imports).Assembly); // pages in .Client
```

Client `Program.cs`:

```csharp
var builder = WebAssemblyHostBuilder.CreateDefault(args);
await builder.Build().RunAsync();
```

- `App.razor` loads `_framework/blazor.web.js`, Blazor's script. It starts interactivity: the circuit to the server and the WebAssembly download. When it failed to load, every component stayed `Static`.
- `ReconnectModal.razor`: dialog shown when an Interactive Server component loses its connection.

## Questions

> [!question]
> Name the four render modes and where each runs.

> [!answer]-
> Static SSR: server, not interactive. Interactive Server: server, events over a SignalR circuit. Interactive WebAssembly: browser. Interactive Auto: server on the first visit, browser on later visits once the WebAssembly bundle is cached.

> [!question]
> A component has no `@rendermode` and no ancestor sets one. How is it rendered?

> [!answer]-
> Static SSR. A component without a render mode inherits its parent's, and the root `App` component is static.

> [!question]
> What is the difference between `@rendermode` on a component definition and on an instance?

> [!answer]-
> On the definition it is a Razor directive and needs a static render mode instance. On an instance it is a directive attribute and takes any instance, e.g. `new InteractiveWebAssemblyRenderMode(prerender: false)`.

> [!question]
> What does the HTML response contain for an interactive component, and why?

> [!answer]-
> Static HTML of the component (`RendererInfo.Name` is `Static`). Interactive modes prerender on the server by default, then become interactive in the browser.

> [!question]
> A WebAssembly component injects a service registered only in `.Client/Program.cs`. The page fails with "There is no registered service". Why, and what are the fixes?

> [!answer]-
> The component is prerendered on the server, where the service is not registered. Register it in the server's `Program.cs` too, or turn off prerendering with `new InteractiveWebAssemblyRenderMode(prerender: false)`.

> [!question]
> Can an Interactive Server page contain an Interactive WebAssembly child?

> [!answer]-
> No. A child can't switch to a different interactive mode: `NotSupportedException`. Siblings with different modes are fine.

> [!question]
> A static SSR page passes child content to `<Box @rendermode="InteractiveServer">`. What happens?

> [!answer]-
> `InvalidOperationException`. Parameters from a static parent to an interactive child must be JSON-serializable, and a `RenderFragment` is a delegate.

> [!question]
> The template's Weather page shows `Loading...` and then a table. Which render mode is it?

> [!answer]-
> Static SSR with streaming rendering (`[StreamRendering]`). It has no `@rendermode`. The table is streamed later in the same response.

> [!question]
> Which `dotnet new blazor --interactivity` values create a `.Client` project?

> [!answer]-
> `WebAssembly` and `Auto`. `None` and `Server` (the default) create only the server project.

## Sources

- [Blazor render modes](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/render-modes?view=aspnetcore-10.0) (render mode table and names, directive vs directive attribute, inheritance, `App` can't be interactive, Auto choice rules, propagation rules and error texts, `RendererInfo`)
- [Prerender Razor components](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/prerender?view=aspnetcore-10.0) and [Blazor dependency injection: client-side services that fail during prerendering](https://learn.microsoft.com/en-us/aspnet/core/blazor/fundamentals/dependency-injection?view=aspnetcore-10.0)
- [Razor component rendering: streaming rendering](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/rendering?view=aspnetcore-10.0#streaming-rendering)
- Price (2025), *C# 14 and .NET 10*, ch. 14: Blazor Web App template and the two projects pp. 689–693; `App.razor`, `Routes.razor`, `ReconnectModal` pp. 693–697; Weather and Counter pp. 697–700; running the template pp. 703–704; `[StreamRendering]` p. 715; render mode question p. 723.
- Run on .NET SDK 10.0.115, Linux, template `dotnet new blazor --interactivity Auto`. HTML responses fetched with curl. Browser results observed in headless Chrome 151 driven over the DevTools protocol. All error texts are copied from the server log or response.
- Book corrections (checked by run): p. 704 calls the Weather page a Blazor Server component; it is static SSR with streaming rendering. p. 704 calls Counter (`InteractiveAuto`) a WebAssembly component running in the browser; on a first visit it runs on the server.
