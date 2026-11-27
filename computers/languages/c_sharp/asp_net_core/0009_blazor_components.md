# Blazor Components

Building interactive components: parameters, event handling, data binding, lifecycle methods, `StateHasChanged` and injected services.

Event handlers and binding need an interactive render mode. Examples below use `@rendermode InteractiveServer`. See [render modes](0008_blazor_render_modes.md).

## Component files

- A component is a `.razor` file. Its name is the class name and the tag: `Greeting.razor` → `<Greeting />`.
- The name must start with an uppercase letter. `widget.razor`: `error RZ10011: Component 'widget' starts with a lowercase character. Component names cannot start with a lowercase character.`
- C# members go in an `@code { }` block. Or in a code-behind `Greeting.razor.cs` with `public partial class Greeting`.
- Components inherit `ComponentBase` by default. Lifecycle methods below are its members.

## Parameters

A **component parameter** is a public auto-property with `[Parameter]`. The parent sets it like an HTML attribute.

```razor
@* Greeting.razor *@
<p>Hello, @Name! <button id="greet" @onclick="Greet">Greet</button></p>

@code {
    [Parameter] public string Name { get; set; } = "world";
    [Parameter] public EventCallback<string> OnGreeted { get; set; }

    private Task Greet() => OnGreeted.InvokeAsync(Name);
}
```

```razor
<Greeting Name="Ada" OnGreeted="Log" />  @* Hello, Ada! *@
<Greeting />                             @* Hello, world! *@
```

| Rule | Detail |
|---|---|
| Must be `public` | Private: `error BL0004: Component parameter 'Demo.Components.Priv.Name' should be public.` |
| Initial value = default | Used when the parent doesn't set it (`world` above) |
| `[EditorRequired]` | Build warning when missing: `warning RZ2012: Component 'Priv' expects a value for the parameter 'Name', but a value may not have been provided.` Not enforced at run time |
| Don't write to your own parameters after the first render | The parent's next render overwrites them |
| No text mixed with C# in a component attribute | `Name="Hi @country"`: `error RZ9986: Component attributes do not support complex content (mixed C# and markup).` Use one expression: `Name="@($"Hi {country}")"` |

RZ9986 also hits attributes passed through a component, e.g. `<NavLink href="customers/@country">`. `href="@($"customers/{country}")"` works.

Route parameters (`@page "/customers/{country}"`) bind to `[Parameter]` properties too.

## Event handling

Syntax: `@on{DOM EVENT}="{DELEGATE}"`, a Razor directive attribute. E.g. `@onclick`, `@onchange`, `@oninput`.

```razor
<button @onclick="IncrementCount">Click me</button>   @* method group *@
<button @onclick="() => count++">+1</button>           @* lambda *@
```

- Handler returns `void` or `Task`. It may take the event args type, e.g. `MouseEventArgs` for `@onclick`.
- After the handler finishes (or its `Task` completes), the component rerenders. No `StateHasChanged` needed.

### Child to parent: `EventCallback`

`OnGreeted` above is an `EventCallback<string>`. The child calls `InvokeAsync`. The parent's handler runs, then the **parent** rerenders automatically.

```razor
<Greeting Name="Ada" OnGreeted="Log" />
<p id="log">@log</p>

@code {
    private string log = "";
    private void Log(string name) => log = $"greeted {name}";
}
```

Click Greet → `log` shows `greeted Ada`.

## Data binding: `@bind`

`@bind` sets the element's `value` and updates the field when the element raises an event.

```razor
<input id="a" @bind="text" />                         @* updates on change *@
<input id="b" @bind="text" @bind:event="oninput" />   @* updates on every input *@
<p id="text">@text</p>
```

Starting with `text = "start"`, in the browser:

| Action | `<p>` shows |
|---|---|
| Type `typed` in `a` (input event only) | `start` |
| Leave `a` (change event) | `typed` (and `b` shows `typed`) |
| Type `live` in `b` | `live` |

`change` fires when the element loses focus after its value changed. `input` fires on every change to the value.

### Binding to a component parameter: `@bind-Value`

The child needs a parameter `Value` and an `EventCallback<T>` named `ValueChanged`. The convention is `{PARAMETER NAME}Changed`.

```razor
@* Stepper.razor *@
<button id="step" @onclick="Step">@Value</button>

@code {
    [Parameter] public int Value { get; set; }
    [Parameter] public EventCallback<int> ValueChanged { get; set; }

    private Task Step() => ValueChanged.InvokeAsync(Value + 1);
}
```

```razor
<Stepper @bind-Value="quantity" />
<p id="qty">@quantity</p>
@code { private int quantity = 1; }
```

Two clicks → button and `<p>` both show `3`.

## Lifecycle

| Method (`ComponentBase`) | Runs |
|---|---|
| `OnInitialized` / `OnInitializedAsync` | Once per component instance, after it gets its first parameters |
| `OnParametersSet` / `OnParametersSetAsync` | After `OnInitialized{Async}`. Again each time the parent rerenders with changed parameters (always, if any parameter is a complex type) |
| `OnAfterRender(bool firstRender)` / `OnAfterRenderAsync` | After each render. `firstRender` is `true` the first time. Not called during prerendering or static SSR |
| `ShouldRender()` | Return `false` to skip rerenders. The first render always happens |
| `StateHasChanged()` | Call it to queue a rerender |
| `InvokeAsync(...)` | Run code on the renderer's synchronization context |

The sync method runs before the async one. If an async method returns an incomplete `Task`, the component renders what it has, then rerenders when the `Task` completes. So render a placeholder (e.g. `Loading...`) while data is still `null`.

Logging each method on an `InteractiveServer` page, with `RendererInfo.Name`:

```
curl (HTML only)               browser
OnInitialized (Static)         OnInitialized (Static)
OnParametersSet (Static)       OnParametersSet (Static)
                               OnInitialized (Server)
                               OnParametersSet (Server)
                               OnAfterRender firstRender=True (Server)
```

`OnInitialized` runs **twice**: once for the prerender, once when the component becomes interactive. Data loaded there is loaded twice.

A child with `[Parameter] public int N`, parent button does `n++` twice:

```
child OnInitialized N=0     (prerender)
child OnParametersSet N=0
child OnInitialized N=0     (interactive)
child OnParametersSet N=0
child OnParametersSet N=1   (after click 1)
child OnParametersSet N=2   (after click 2)
```

Use `OnParametersSet{Async}` for work that depends on parameter values, e.g. reloading data when a route parameter changes.

## `StateHasChanged`

Not needed after event handlers, `EventCallback`s or lifecycle methods: `ComponentBase` rerenders then. Needed when state changes from outside Blazor:

- a timer callback
- a C# event from a service
- intermediate points of a handler with several `await`s (Blazor renders only at the start and at the end)

```razor
@* Ticker.razor *@
@implements IDisposable

<p id="@Id">@Id: @ticks</p>

@code {
    [Parameter] public string Id { get; set; } = "";
    [Parameter] public bool Notify { get; set; }

    private int ticks;
    private System.Threading.Timer? timer;

    protected override void OnInitialized() =>
        timer = new(_ => Tick(), null, 1000, 1000);

    private void Tick()
    {
        ticks++;
        // Timer callbacks run outside Blazor's sync context, so InvokeAsync is required
        if (Notify) InvokeAsync(StateHasChanged);
    }

    public void Dispose() => timer?.Dispose();
}
```

```razor
<Ticker Id="with" Notify="true" />
<Ticker Id="without" />
```

After about 4 seconds: `with: 4`, `without: 0`. Both fields count up. Only one rerenders.

`StateHasChanged` called from another thread without `InvokeAsync` throws `InvalidOperationException: The current thread is not associated with the Dispatcher. Use InvokeAsync() to switch execution to the Dispatcher when triggering rendering or component state.` (from Learn, not run).

## Injecting services: `@inject`

```csharp
// Program.cs, before builder.Build()
builder.Services.AddScoped<Demo.Services.Greeter>();
```

```razor
@page "/inject"
@inject Greeter Greeter

<p>@Greeter.Hello("Ada")</p>   @* Hello, Ada! *@
```

- `@inject {TYPE} {PROPERTY}`. The compiler creates the property and marks it `[Inject]`.
- In a C# class, e.g. a component base class, put `[Inject]` on the property yourself.
- Injected properties are set before `OnInitialized` runs.

`AddScoped` differs from a normal web app ([service lifetimes](../packages/0009_dependency_injection.md#lifetimes)). Interactive Server: one instance per circuit, not per component. WebAssembly: no DI scopes, so it acts like a singleton.

A WebAssembly component's services must also be registered on the server when it prerenders. See [render modes](0008_blazor_render_modes.md#prerendering).

## Questions

> [!question]
> You add `customers.razor`. The build fails. Why?

> [!answer]-
> Component names must start with an uppercase letter: `RZ10011`. Rename it `Customers.razor`.

> [!question]
> What makes a property a component parameter?

> [!answer]-
> It is a public auto-property with `[Parameter]`. A private one gives error `BL0004`.

> [!question]
> `<Greeting Name="Hi @country" />` fails with `RZ9986`. Fix?

> [!answer]-
> A component attribute can't mix text and C#. Pass one expression: `Name="@($"Hi {country}")"`.

> [!question]
> How does a child component tell its parent that something happened?

> [!answer]-
> With an `EventCallback` or `EventCallback<T>` parameter. The child calls `InvokeAsync`. The parent's handler runs and the parent rerenders automatically.

> [!question]
> `<input @bind="text" />`. When is `text` updated? How do you update it as the user types?

> [!answer]-
> On the `change` event: when the input loses focus after an edit. Add `@bind:event="oninput"`.

> [!question]
> What must a component define so a parent can write `<Stepper @bind-Value="quantity" />`?

> [!answer]-
> A `[Parameter] Value` and a `[Parameter] EventCallback<T> ValueChanged`, raised with the new value.

> [!question]
> Why does `OnInitializedAsync` run twice on an `InteractiveServer` page?

> [!answer]-
> Prerendering. It runs once to render static HTML on the server, then again when the component becomes interactive.

> [!question]
> A parent changes a child's parameter. Which runs again in the child: `OnInitialized` or `OnParametersSet`?

> [!answer]-
> `OnParametersSet`. `OnInitialized` runs once per instance.

> [!question]
> Is `OnAfterRender` called during prerendering?

> [!answer]-
> No. Only after renders in the interactive phase.

> [!question]
> A timer increments a field, but the page doesn't change. Why, and what is the fix?

> [!answer]-
> Blazor doesn't know about the timer, so it doesn't rerender. Call `InvokeAsync(StateHasChanged)`. `InvokeAsync` is needed because the callback runs outside Blazor's synchronization context.

> [!question]
> A service is registered with `AddScoped`. How long does one instance live in an Interactive Server app?

> [!answer]-
> For the circuit (the user's SignalR connection). Not per component.

## Sources

- [Razor components](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/?view=aspnetcore-10.0) (uppercase names, component parameters, `[EditorRequired]`, don't write to own parameters, RZ9986 and the expression workaround, partial classes)
- [Event handling](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/event-handling?view=aspnetcore-10.0) (`@on{DOM EVENT}` syntax, handlers only called in interactive render modes, automatic render, `EventCallback`)
- [Data binding](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/data-binding?view=aspnetcore-10.0) (`@bind` uses `onchange` by default, `@bind:event`, `{PARAMETER NAME}Changed` convention)
- [Component lifecycle](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/lifecycle?view=aspnetcore-10.0) (order, `OnParametersSet` conditions, `OnInitializedAsync` twice with prerendering, `OnAfterRender` not called during prerendering, `firstRender`)
- [Component rendering](https://learn.microsoft.com/en-us/aspnet/core/blazor/components/rendering?view=aspnetcore-10.0) (when `ComponentBase` rerenders, when to call `StateHasChanged`, `InvokeAsync` and the Dispatcher exception text)
- [Blazor dependency injection](https://learn.microsoft.com/en-us/aspnet/core/blazor/fundamentals/dependency-injection?view=aspnetcore-10.0) (`@inject`, generated `[Inject]` property, service lifetimes on server and client)
- Price (2025), *C# 14 and .NET 10*, ch. 14: route parameters and `OnParametersSet` p. 701; `ComponentBase` methods, Table 14.1 pp. 702–703; component with a parameter, uppercase file names pp. 705–706; `@inject` and `OnParametersSetAsync` pp. 712–714; `EventCallback` parameter pp. 717–718; mixed text and `@` in attributes p. 723.
- Run on .NET SDK 10.0.115, Linux. Components built in a `dotnet new blazor --interactivity Auto` app. Compiler errors and warnings (RZ10011, RZ9986, BL0004, RZ2012) are real build output. Browser behaviour and lifecycle logs observed in headless Chrome 151 over the DevTools protocol.
