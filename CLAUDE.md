# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Personal study notes and cheatsheets made public (see `README.md`). It holds only Markdown, plus one JSON file. There is no build, lint, test, or package tooling, so there are no commands to run.

The notes are written to be read in **Obsidian**. They use Obsidian callouts (`> [!type]`) and LaTeX math (`$...$`, `$$...$$`), so keep that syntax intact when editing.

When writing new guide pages, use the `writing-survival-guides` skill (`.claude/skills/writing-survival-guides/`).

## Layout

- `computers/`: the bulk of the content.
  - `artificial-intelligence/ml/`: IU course **DLMDSML01 (Machine Learning)**. Each unit's chapter notes are in `NNN_Topic.md` (e.g. `002_Clustering.md`), and each starts with a YAML block giving the course metadata.
    - The per-section `NNN-MM_qa.md` files are currently **empty** placeholders.
    - `009_Questions_File.md` is the live, actively edited question bank for every unit. It is organised by `# Unit N` / `## N.M Section` headings.
  - `machine-learning/`: notes from a different source, *Data Analytics Models and Algorithms*. Files are named `002-09-SS-topic.md` after the chapter-9 section number.
  - `networking/`: unit notes `NNN_Topic.md` with a `NNN_qa.md` beside each. These Q&A files contain fenced JSON quiz blocks; `001_qa.json` is the standalone version.
  - `languages/`, `algorithms/`: assorted cheatsheets. `languages/c_sharp/` is the largest guide.
  - `software_design/`: SOLID, design patterns, architecture, Mermaid.
  - `software_testing/`: what to test and how to judge tests: test cases, coverage, mutation testing, doubles, integration, end-to-end. `0012_test_quality_checklist.md` is the summary. TypeScript examples (Vitest, React) are in `languages/javascript/testing/`.
- `maths/`, `technologies/`, `industry/`: small sections, mostly stubs. `technologies/git/` and `technologies/docker/` hold guide pages.

## Question-file conventions (`009_Questions_File.md`)

Each question is a set of callouts:

```markdown
> [!question]
> Why is SVM a "binary" Classifier?

> [!hint]
> Page 20

> [!answer]-
> ...
```

- The `-` in `[!answer]-` makes the callout collapsed by default, so the answer stays hidden for self-testing. Keep it.
- `[!hint]` (often a page reference) and `[!failure]` are optional. The callout type is sometimes capitalised (`[!Answer]-`).
- Answers left as an empty `> ` are questions the author has not answered yet.
- A bare `#here` line marks where the author stopped reading or answering, sometimes with a page note (e.g. `#here p. 113; ...`). Don't remove or move these markers.
- Page references (`p. 91;`) point to the course book.

## Networking quiz JSON shape

```json
{ "title": "...", "description": "...",
  "questions": { "multiplechoice": [
    { "question": "...", "choices": { "correct": "...", "incorrect": ["...", "...", "..."] }, "order": 0 }
  ] } }
```

Each question has exactly one correct choice and three incorrect ones. `order` starts at 0 and goes up by one per question.
