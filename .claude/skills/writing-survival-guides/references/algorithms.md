# Algorithms Guides

Applies to `computers/algorithms/`. Author decisions, 2026-11-27.

## Layout

```
computers/algorithms/
├── basic_algo.md              # author's own MIT 6.006 outline: do not edit
├── 0000_complexity_big_o.md   # concept pages, language-neutral
├── 0001_sorting.md
├── ...
├── c_sharp/                   # one folder per language: implementations
│   ├── 0000_sorting.md
│   └── ...
└── python/                    # added when that language is covered
```

| Page | Holds | Does not hold |
|---|---|---|
| Concept page (`computers/algorithms/NNNN_*.md`) | The idea, a worked trace, complexity (time and space, best/average/worst), when to use it, pitfalls | Code in any one language. Pseudocode is fine |
| Language page (`computers/algorithms/<language>/NNNN_*.md`) | Runnable code, real output, and that language's built-in version (e.g. `Array.Sort` in .NET) with how it behaves | The explanation. Link to the concept page instead |

## A new language is new information

- Writing an algorithm in a new language is never duplication. Do not skip a language page because another language already has one.
- Only the explanation is shared. Each language page links to its concept page with one line, e.g. "How it works: [Sorting](../0001_sorting.md)".
- Language folders use the same names as `computers/languages/` (`c_sharp/`, `python/`, `rust/`).

## Concept pages

- Complexity in Big O notation, with LaTeX: `$O(n \log n)$`.
- A worked trace on a small input (5–8 items). Use a table, one row per step.
- Mermaid diagrams for graphs and trees (```mermaid blocks render in Obsidian).
- Check claims against an authoritative source (a textbook, MIT 6.006 notes, or the language docs for built-ins), not memory.

## Language pages

- Follow `programming-language.md` and `languages/<language>.md`: code must run, output is real.
- Show the built-in version first if the language has one, then a hand-written version for learning.
- Measure only with the language's benchmark tool (for C#, BenchmarkDotNet; see `c_sharp/tooling/0018_benchmarking_with_benchmarkdotnet.md`), and label numbers as from one machine.
