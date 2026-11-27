# Blazor Forms

Forms with `EditForm`: model binding, validation with data annotations, built-in input components, and what static SSR forms need extra.

All types are in `Microsoft.AspNetCore.Components.Forms`, imported by the template's `_Imports.razor`.

## Parts

| Component | Does |
|---|---|
| `EditForm` | Renders a `<form>`. Builds an `EditContext` from `Model`, or takes one via `EditContext`. Not both: `InvalidOperationException: EditForm requires a Model parameter, or an EditContext parameter, but not both.` |
| `DataAnnotationsValidator` | Validates the model with its data annotation attributes (`[Required]`, `[StringLength]`, `[Range]`, ...) |
| `ValidationMessage For="() => Model.Id"` | Messages for one field. The lambda selects the property |
| `ValidationSummary` | All messages, in a list |

| Submit callback | Runs |
|---|---|
| `OnValidSubmit` | When the form is submitted and valid |
| `OnInvalidSubmit` | When the form is submitted and invalid |
| `OnSubmit` | On every submit, valid or not. Validate yourself with `EditContext.Validate()` |

## Built-in input components

Bind with `@bind-Value`. Each renders a plain HTML element:

| Component | Renders |
|---|---|
| `InputText` | `<input>` |
| `InputTextArea` | `<textarea>` |
| `InputNumber<TValue>` | `<input type="number">` |
| `InputCheckbox` | `<input type="checkbox">` |
| `InputDate<TValue>` | `<input type="date">` |
| `InputSelect<TValue>` | `<select>` |
| `InputRadioGroup<TValue>` + `InputRadio<TValue>` | Group of `<input type="radio">` |
| `InputFile` | `<input type="file">` |
| `InputHidden` (.NET 10+) | `<input type="hidden">` |

Inside an `EditForm`, an input gets CSS class `valid` or `invalid`. `InputNumber` and `InputDate` turn text they can't parse into a validation error.

## Model

```csharp
using System.ComponentModel.DataAnnotations;

namespace Demo;

public class Person
{
    [Required]
    [StringLength(5, ErrorMessage = "Id is too long.")]
    public string? Id { get; set; }

    [Range(1, 120)]
    public int Age { get; set; }
}
```

## Interactive form

```razor
@page "/interactive-form"
@rendermode InteractiveServer

<EditForm Model="model" OnValidSubmit="Save">
    <DataAnnotationsValidator />
    <InputText id="id" @bind-Value="model.Id" />
    <ValidationMessage For="() => model.Id" />
    <button id="save" type="submit">Save</button>
</EditForm>
<p id="result">@result</p>

@code {
    private Person model = new() { Age = 30 };
    private string result = "";

    private void Save() => result = $"Saved {model.Id}";
}
```

| Action in the browser | Message | `result` |
|---|---|---|
| Type `ABCDEF`, leave the field | `Id is too long.` | empty |
| Click Save | `Id is too long.` | empty: `Save` not called |
| Type `ABCDE`, leave the field, click Save | none | `Saved ABCDE` |

- Validation runs when a field changes, not only on submit.
- No `FormName` needed in an interactive form.
- Watch for invalid fields you don't show. With `new()` instead of `new() { Age = 30 }`, `Age` is `0` and fails `[Range]`. `Save` is never called and no message appears. Add a `ValidationMessage` per validated field, or a `ValidationSummary`.

`OnSubmit` instead of `OnValidSubmit`:

```razor
<EditForm Model="model" OnSubmit="Submit">
...
@code {
    private void Submit(EditContext context) =>
        result = $"Submit called, valid: {context.Validate()}";
}
```

Empty field, click Save: `Submit called, valid: False`, message `The Id field is required.`

## Static SSR form

A static SSR form is a plain HTML form POST. The server renders the page again with the posted values. Three extras:

```razor
@page "/static-form"

<EditForm Model="Model" OnValidSubmit="Save" FormName="person">
    <DataAnnotationsValidator />
    <InputText @bind-Value="Model!.Id" />
    <ValidationMessage For="() => Model!.Id" />
    <InputNumber @bind-Value="Model!.Age" />
    <ValidationMessage For="() => Model!.Age" />
    <button type="submit">Save</button>
</EditForm>
<p id="result">@result</p>

@code {
    [SupplyParameterFromForm]
    private Person? Model { get; set; }

    private string result = "";

    // Null on GET; filled from the POSTed form data on submit
    protected override void OnInitialized() => Model ??= new();

    private void Save() => result = $"Saved {Model!.Id}, {Model.Age}";
}
```

| Extra | Why | Without it |
|---|---|---|
| `FormName="person"` | Tells Blazor which form on the page was posted. Must be unique | POST returns `400`: `The POST request does not specify which form is being submitted. To fix this, ensure <form> elements have a @formname attribute with any unique value, or pass a FormName parameter if using <EditForm>.` |
| `[SupplyParameterFromForm]` on the model property | Binds posted form fields to the property | Posted values are ignored. Posting `Id=ABCDE` gave `The Id field is required.` |
| `Model ??= new()` in `OnInitialized` | The property is `null` on GET. `??=` creates a model only when the POST did not supply one | |

Rendered HTML (curl, token shortened):

```html
<form method="post" action="/static-form"><input type="hidden" name="_handler" value="person" /><input type="hidden" name="__RequestVerificationToken" value="(token)" />
    <input name="Model.Id" class="valid" />
    <input step="any" type="number" name="Model.Age" class="valid" value="0" />
    <button type="submit">Save</button></form>
```

POST results:

| Posted | Response |
|---|---|
| `Model.Id=ABCDEF`, `Model.Age=200` | `<div class="validation-message">Id is too long.</div>` and `<div class="validation-message">The field Age must be between 1 and 120.</div>` |
| `Model.Id=ABCDE`, `Model.Age=30` | `<p id="result">Saved ABCDE, 30</p>` |
| Valid fields, no antiforgery token | `400` |

- **Antiforgery**: `EditForm` adds the `__RequestVerificationToken` hidden field itself. The template's `Program.cs` calls `app.UseAntiforgery()`, which checks it. A plain `<form>` needs `<AntiforgeryToken />` added by hand.
- Validation runs on the server after the POST. In .NET 10, static SSR forms have no client-side validation. It needs a circuit.

## Questions

> [!question]
> What does `<DataAnnotationsValidator />` do?

> [!answer]-
> Validates the form's model with its data annotation attributes, such as `[Required]` and `[StringLength]`.

> [!question]
> `OnValidSubmit` vs `OnSubmit`?

> [!answer]-
> `OnValidSubmit` runs only when the submitted form is valid. `OnSubmit` runs on every submit; you validate yourself with `EditContext.Validate()`.

> [!question]
> How do you show the validation message for one field?

> [!answer]-
> `<ValidationMessage For="() => Model.Id" />`. The lambda selects the property.

> [!question]
> An interactive form with `OnValidSubmit`. The only message shown is clear, but the handler never runs. Likely cause?

> [!answer]-
> Another model property is invalid and has no `ValidationMessage`, e.g. an `int` left at `0` with `[Range(1, 120)]`. Add a message for it, or a `ValidationSummary`.

> [!question]
> A static SSR form POST returns 400 "does not specify which form is being submitted". Fix?

> [!answer]-
> Give the `EditForm` a unique `FormName`.

> [!question]
> A static SSR form posts values, but the model is empty and `[Required]` fails. What is missing?

> [!answer]-
> `[SupplyParameterFromForm]` on the model property.

> [!question]
> Why `Model ??= new()` and not `Model = new()` in `OnInitialized` of a static SSR form?

> [!answer]-
> On POST the model is already filled from the form data. `??=` only creates a model when it is `null`, i.e. on GET.

> [!question]
> Do you have to add an antiforgery token to an `EditForm`?

> [!answer]-
> No. `EditForm` adds it. A plain `<form>` needs `<AntiforgeryToken />`. Without a token, the POST returns 400.

> [!question]
> Can you set both `Model` and `EditContext` on an `EditForm`?

> [!answer]-
> No. `InvalidOperationException`: it requires one or the other, not both.

## Sources

- [Blazor forms overview](https://learn.microsoft.com/en-us/aspnet/core/blazor/forms/?view=aspnetcore-10.0) (`FormName`, `[SupplyParameterFromForm]`, `Model ??= new()`, `OnValidSubmit`/`OnInvalidSubmit`/`OnSubmit`, antiforgery, no client-side validation in static SSR in .NET 10)
- [Blazor input components](https://learn.microsoft.com/en-us/aspnet/core/blazor/forms/input-components?view=aspnetcore-10.0) (component table, `InputHidden` .NET 10+, validation on change, `valid`/`invalid` classes, parsing errors)
- [Blazor forms validation](https://learn.microsoft.com/en-us/aspnet/core/blazor/forms/validation?view=aspnetcore-10.0) (`DataAnnotationsValidator`, `ValidationMessage`, `ValidationSummary`)
- Price (2025), *C# 14 and .NET 10*, ch. 14: `EditForm`, `DataAnnotationsValidator`, `ValidationSummary`, `ValidationMessage` pp. 715–716; customer detail form with `OnValidSubmit` pp. 716–718; create, edit and delete pages with `InteractiveServer` pp. 718–720; testing validation p. 721.
- Run on .NET SDK 10.0.115, Linux, in a `dotnet new blazor --interactivity Auto` app. Static SSR forms tested with curl GET and POST (with and without the antiforgery token). Interactive forms tested in headless Chrome 151 over the DevTools protocol. Error texts copied from responses and the server log.
- Book note (checked by run and Learn): p. 716 shows `OnSubmit="ExtraValidation"` next to `DataAnnotationsValidator` with the comment "Perform any extra validation you want". `OnSubmit` runs even when the form is invalid. The whole form is only validated when the handler calls `EditContext.Validate()`.
