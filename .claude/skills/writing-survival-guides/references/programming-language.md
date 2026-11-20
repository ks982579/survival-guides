# Programming Language Guides

Applies to any language guide under `computers/languages/<language>/`. Language-specific details (version, how to run code, layout) live in `languages/<language>.md`.

## Layout

```
<language>/
├── 0000_general_info.md   # entry page
├── language/              # the language itself: keywords, syntax, compiler features
├── standard_library/      # what ships with the language/runtime
└── packages/              # third-party packages
```

Where a topic goes:

| If it is... | Goes in |
|---|---|
| A keyword, operator, or compiler feature | `language/` |
| Imported from the standard library | `standard_library/` |
| Installed from a package manager | `packages/` |

A language may adjust this layout. Its `languages/<language>.md` says so.

## `0000_general_info.md`

- What the language is and what it is used for (2–3 lines).
- Current version and the version this guide targets.
- How to run the examples.
- Map of the subdirectories, in reading order.

## Cheatsheet pages

Most pages are cheatsheets: tables and short snippets, short explanations.

- One concept per snippet. Keep snippets small.
- Show output as a comment on the line that prints it: `Console.WriteLine(x); // 3`.
- Mark features with the version that added them when it matters: `(C# 12+)`.
- Say when two things look alike but differ. That is where bugs come from.
- Give the official name of operators, patterns, and constructs (e.g. "null-coalescing operator", "declaration pattern"), taken from the language docs. Names make things searchable.
- When syntax introduces a new variable or hides a step (e.g. `o is int i`), say what it declares and why it is needed. Show the longhand equivalent if it helps.
- Skip history and trivia unless it explains current behaviour.

## Code must run

- Every runnable snippet is run before it goes on the page. Shown output is real output, copied from the run.
- Run snippets in the scratchpad directory, never in the repo.
- A fragment that cannot run alone (e.g. a lone method signature) is fine. It must still be valid syntax.
- If a snippet shows an error on purpose, show the real compiler or runtime error message.

## Checking claims

- Official docs first (the language's own documentation site), then running code.
- Do not state behaviour from memory alone. Check it.
- List checked sources in the page's `## Sources`.
