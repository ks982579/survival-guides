# Mermaid Diagrams

Mermaid draws diagrams from text. Where diagrams render, the diagram types, and the flowchart syntax. Sequence, class, and other diagrams are in [Mermaid Sequence and Class Diagrams](0007_mermaid_sequence_and_class.md).

## Where it renders

Put the text in a fenced code block with the language `mermaid`:

````markdown
```mermaid
flowchart LR
    A --> B
```
````

| Tool | Notes |
|---|---|
| Obsidian | Renders in notes. Since 1.15 it draws with its own library, Pele, "compatible with the latest Mermaid 12.1.0 syntax" |
| GitHub | Markdown files, issues, pull requests, discussions, wikis |
| [Mermaid Live](https://mermaid.live) | Edit in the browser, see the result live |
| Mermaid CLI (`mmdc`) | Renders to SVG, PNG, or PDF. `npm install -g @mermaid-js/mermaid-cli` |

`mmdc` also converts a Markdown file: each diagram becomes an SVG, and the blocks are replaced by image links.

```bash
mmdc -i notes.md -o output.md
# Found 2 mermaid charts in Markdown input
#  ✅ ./output-2.svg
#  ✅ ./output-1.svg
#  ✅ output.md
```

Text diagrams live in version control next to the code, so they get reviewed and updated with it.

## Diagram types

| Keyword | Diagram | Use for |
|---|---|---|
| `flowchart` (or `graph`) | Flowchart | Processes, decisions, system boxes and arrows |
| `sequenceDiagram` | Sequence | Messages between parts over time |
| `classDiagram` | Class | Types, members, relationships |
| `stateDiagram-v2` | State | States of one object and transitions |
| `erDiagram` | Entity relationship | Database tables and relationships |
| `C4Context`, `C4Container`, `C4Component`, ... | C4 model | Architecture at several zoom levels |
| `gantt` | Gantt | Project timelines |
| `journey` | User journey | Steps a user takes to reach a goal |
| `gitGraph` | Git graph | Branches and merges |
| `pie`, `mindmap` | Pie chart, mind map | Proportions, brainstorming |

## Flowchart

```mermaid
flowchart LR
    A[Start] --> B{Logged in?}
    B -->|Yes| C[Dashboard]
    B -->|No| D{Password correct?}
    D -->|Yes| C
    D -->|No| E[Show error]
    E --> F{Forgot password?}
    F -->|Yes| G[Reset password] --> D
    F -->|No| D
```

| Syntax | Means |
|---|---|
| `flowchart TB` / `TD` | Top to bottom (`TD` is the same as `TB`). With no direction, it renders top to bottom |
| `BT`, `LR`, `RL` | Bottom to top, left to right, right to left |
| `A` | Node with id `A`, label `A` |
| `A[Text]` | Node with id `A`, label `Text` |
| `A --> B --> C` | Links can chain |

### Node shapes

| Syntax | Shape | Syntax | Shape |
|---|---|---|---|
| `[text]` | Rectangle | `[(text)]` | Cylinder (database) |
| `(text)` | Rounded edges | `((text))` | Circle |
| `([text])` | Stadium (pill) | `(((text)))` | Double circle |
| `[[text]]` | Subroutine | `{text}` | Rhombus (decision) |
| `{{text}}` | Hexagon | `>text]` | Asymmetric |
| `[/text/]`, `[\text\]` | Parallelogram | `[/text\]`, `[\text/]` | Trapezoid |

Mermaid 11.3+ also has `A@{ shape: ... }` for many more shapes.

### Links, groups, styles

```mermaid
flowchart TB
    subgraph Web[Web tier]
        UI[Blazor UI] -- HTTP --> API[Minimal API]
    end
    API ==>|EF Core| DB[(SQL Server)]
    API -.-> Cache[(Redis)]
    API --x Legacy[Old SOAP service]
    classDef store fill:#dfd,stroke:#393;
    class DB,Cache store
    API:::hot
    classDef hot stroke:#c00,stroke-width:3px;
```

| Syntax | Means |
|---|---|
| `-->`, `---` | Arrow, open line |
| `-.->`, `==>` | Dotted, thick |
| `--x`, `--o`, `<-->` | Cross end, circle end, both ends |
| `-->\|text\|` or `-- text -->` | Label on a link |
| `subgraph id [Title]` ... `end` | Group nodes |
| `classDef name fill:#f9f,stroke:#333,stroke-width:4px;` | Define a style |
| `class A,B name` or `A:::name` | Apply it |

Gotchas:

- A node named `end` in lowercase breaks the flowchart, because `end` closes a `subgraph`: `Parse error on line 2: ... got 'end'`. Write `End` or `END`.
- A node starting with `o` or `x` after `---` becomes a circle or cross end: `A---oB`. Add a space or capitalise.

## Questions

> [!question]
> A flowchart has a node called `end` and fails to parse. Why, and what is the fix?

> [!answer]-
> `end` is a keyword (it closes `subgraph`). Write `End` or `END`.

> [!question]
> Which syntax gives a database cylinder and which a decision diamond in a flowchart?

> [!answer]-
> `[(text)]` is a cylinder. `{text}` is a rhombus (decision).

> [!question]
> What is the default direction of a flowchart with no direction keyword?

> [!answer]-
> Top to bottom. `TD` and `TB` mean the same.

## Sources

- [Flowcharts](https://mermaid.js.org/syntax/flowchart.html) (directions, TB = TD, shapes and names, links, subgraphs, `classDef`/`class`/`:::`, `end` and `o`/`x` warnings, `@{ shape }` since v11.3.0)
- [Mermaid diagram types](https://mermaid.js.org/intro/) (list of types; no UML component diagram)
- [Creating diagrams](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams), GitHub Docs (where GitHub renders Mermaid)
- [Obsidian 1.15 changelog](https://obsidian.md/changelog/2026-11-02-desktop-v1.15.0/) (diagrams drawn with Pele, compatible with Mermaid 12.1.0 syntax)
- Price, M. J. (2025). *Tools and Skills for .NET 10*, ch. 6: Mermaid pp. 267–274 (types Table 6.4 p. 268, tools pp. 269–270, flowchart pp. 270–271, `mmdc` pp. 273–274); ch. 18: Mermaid pp. 700–705 (uses p. 700, types p. 701, flowchart syntax Table 18.5 p. 702, shapes p. 703, examples pp. 703–705).
- Every diagram on this page rendered without errors with Mermaid CLI 12.2.0 (Mermaid 12.3.0) on Linux x64. The `end` parse error and the `mmdc -i notes.md` output are real. Default direction checked from node positions in the rendered SVG. Not checked in Obsidian itself.
