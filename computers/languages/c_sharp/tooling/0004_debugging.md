# Debugging

How to approach a bug, where to put breakpoints, the stepping commands, and attributes that control what a debugger shows.

## Strategy first

The biggest mistake is fixing before you understand the problem.

| Step | What to do |
|---|---|
| Reproduce | Make the bug happen every time, in a dev or staging environment. Then cut the steps down to the fewest that still fail |
| Gather | Error messages, logs, stack traces. Do not trust a bug report's "expected behaviour" without checking |
| Look at recent changes | `git bisect` finds the commit that broke it. `git blame` shows who changed a line and when |
| Expected vs actual | Write both down. Then you know you are fixing the right thing |
| Hypothesize and test | When the expected result is clear, write a failing unit test first ([xUnit](0008_unit_testing_xunit.md)). Debug the test, not the app |
| Change one thing at a time | Several changes at once: if it is fixed, you do not know which change fixed it. If it is not, one change may have undone another |
| Verify the fix | Rerun the original repro. Run the other tests to catch regressions |

Other tools from the same list: static analysis (Roslyn analyzers, see [.editorconfig](0001_editorconfig_and_dotnet_format.md)), profilers (see [memory tools](0005_memory_and_gc_tools.md)), and logging.

Start at the beginning. A failure in checkout may come from bad initialization (connection strings, user setup).

Sometimes giving up is right: a cosmetic UI glitch may not be worth the time.

## Where to put breakpoints

A **breakpoint** pauses the program at a line. The paused state is **break mode**.

| Place | Why |
|---|---|
| Recently changed code | New bugs usually live there |
| Start of the method where the problem shows | Step through it and watch inputs become outputs |
| Before and after calls to databases, APIs, services | Check what is sent and what comes back |
| Where user input arrives | Input handling bugs |
| Inside `catch` blocks | See the state when the exception was caught |
| Every line that changes a suspect variable | Find who changed it |
| In a failing unit test | See why the assertion fails |

A **conditional breakpoint** pauses only when an expression is true.

## Stepping

Visual Studio and VS Code use the same keys.

| Command | Key | Does |
|---|---|---|
| Start / Continue | F5 | Runs until the next breakpoint or the end |
| Stop | Shift+F5 | Ends the debug session |
| Restart | Ctrl+Shift+F5 | Stops and starts again with the debugger attached |
| Step Over | F10 | Runs the whole method call, then pauses on the next line. The method still runs |
| Step Into | F11 | Goes into the method and pauses on its first line |
| Step Out | Shift+F11 | Runs the rest of the current method, then pauses in the caller |
| Hot Reload | | Applies code changes without restarting |

Step Over vs Step Into only differs when the current line calls a method.

## Debug windows

| Window | Shows |
|---|---|
| Locals (VS Code: VARIABLES) | Every local variable: name, value, type. Filled in automatically |
| Watch | Only the variables and expressions you type in |
| Call Stack | The chain of calls that led here |
| Breakpoints | All breakpoints. Enable, disable, add conditions |
| Immediate Window (VS Code: DEBUG CONSOLE) | Evaluate expressions live, e.g. `1+2` or a variable name |

## Control what the debugger shows

By default, a variable window shows the result of `ToString()`. If the type does not override it, that is the type name, e.g. `{Northwind.EntityModels.Product}`.

Attributes in `System.Diagnostics` change this. They only affect debuggers, not the program.

```csharp
using System.Diagnostics;

Product p = new() { ProductId = 1, ProductName = "Chai" };
Console.WriteLine(p); // Product   (the attribute does not change ToString)
Config c = new();
c.OutputAll();        // secret length 6

[DebuggerDisplay("{ProductId}: {ProductName,nq}")] // debugger shows: 1: Chai
public class Product
{
    public int ProductId { get; set; }
    public string ProductName { get; set; } = "";
}

public class Config
{
    [DebuggerBrowsable(DebuggerBrowsableState.Never)] // hidden in Locals/Watch
    public string Secret { get; set; } = "hunter";

    [DebuggerStepThrough] // F11 on a call to it acts like F10
    public void OutputAll() => Console.WriteLine($"secret length {Secret.Length}");
}
```

| Attribute | Applies to | Effect |
|---|---|---|
| `[DebuggerDisplay("...")]` | Types (classes, structs, enums, delegates), properties, fields | Text in `{ }` is evaluated as a field, property or method. Strings get quotes: `1: "Chai"`. `,nq` (no quotes) removes them: `1: Chai` |
| `[DebuggerBrowsable(...)]` | Properties, indexers, fields only | `Never`: not shown. `Collapsed`: shown, not expanded. `RootHidden`: member hidden, but a collection's items shown |
| `[DebuggerStepThrough]` | Classes, structs, constructors, methods | Debugger steps over instead of into. The code still runs |

- `DebuggerDisplay` wins over an overridden `ToString()`.
- Expressions in `DebuggerDisplay` are re-evaluated on every display. They can be slow and can change state. Microsoft's pattern: a private `DebuggerDisplay` property that builds the string, used as `[DebuggerDisplay("{DebuggerDisplay,nq}")]`.
- On a class: `error CS0592: Attribute 'DebuggerBrowsable' is not valid on this declaration type. It is only valid on 'property, indexer, field' declarations.`
- Visual Studio ignores `DebuggerDisplay` if **Show raw structure of objects in variables windows** is on.
- `DebuggerStepThrough` and breakpoints in Visual Studio: with Just My Code on, a breakpoint inside the method is not hit. With it off, it is.

## Questions

> [!question]
> Why should you change only one thing at a time while fixing a bug?

> [!answer]-
> If several changes fix it, you do not know which one did. If they do not, one change may have cancelled out the one that would have fixed it.

> [!question]
> F10 vs F11 on a line that calls a method?

> [!answer]-
> F10 (Step Over) runs the whole method and pauses on the next line. F11 (Step Into) pauses on the method's first line. Both run the method.

> [!question]
> Locals vs Watch window?

> [!answer]-
> Locals shows every local variable automatically. Watch shows only the variables and expressions you enter.

> [!question]
> `[DebuggerDisplay("{Name}")]` shows `"Chai"` with quotes. How do you remove them?

> [!answer]-
> Add `,nq` (no quotes): `{Name,nq}`.

> [!question]
> How do you hide a connection-string property from the debugger's variable windows?

> [!answer]-
> `[DebuggerBrowsable(DebuggerBrowsableState.Never)]` on the property.

## Sources

- [DebuggerDisplay attribute](https://learn.microsoft.com/en-us/visualstudio/debugger/using-the-debuggerdisplay-attribute) (braces, `,nq`, precedence over `ToString`, private property pattern, "raw structure" option)
- [DebuggerBrowsableState](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.debuggerbrowsablestate) (`Never`, `Collapsed`, `RootHidden`)
- [DebuggerStepThroughAttribute](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.debuggerstepthroughattribute) (targets, Just My Code behaviour)
- [git bisect](https://git-scm.com/docs/git-bisect)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 4: strategies pp. 169–173; breakpoint placement pp. 176–177; toolbar and keys pp. 179–180; debug windows p. 180; Table 4.1 debugger attributes pp. 180–183.
- The snippet, its output and CS0592 are from runs on .NET SDK 10.0.115, Linux x64. What the debugger windows display was not checked: no interactive debugger was run.
