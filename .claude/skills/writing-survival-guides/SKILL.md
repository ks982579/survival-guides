---
name: writing-survival-guides
description: How to write or extend a survival guide page in this repo (any topic, e.g. a programming language, algorithms, maths). Use when creating a new guide directory, adding a numbered page, writing cheatsheets, or adding question/answer blocks to a guide.
---

# Writing Survival Guides

Survival guides are the author's personal notes, made public. Pages are read in Obsidian.

## Priorities, in order

1. **Correct.** Every claim is checked against an official source or by running it. If unsure, say so or leave it out.
2. **Short.** Write less by default. The author asks for more when needed. Cutting text costs the author more review time than adding it.
3. **Tone.** Follow `references/smart-caveman.md`. Tone never overrides correctness.

## Before writing, load the reference for the page type

| Writing about | Load |
|---|---|
| Any page | `references/smart-caveman.md` |
| A programming language | `references/programming-language.md`, then `references/languages/<language>.md` |
| Algorithms | `references/algorithms.md` |
| Pages drafted from a book | `references/from-a-book.md` (process and agent briefs), `references/books-covered.md` (what is done) |

If no reference fits, ask the author before inventing a structure.

## Files and directories

- Directory names: lowercase snake_case, no symbols (`c_sharp/`, not `c#/`).
- Pages inside a directory are numbered with four digits, starting at `0000`, in reading order (basic to advanced): `0000_general_info.md`, `0001_collections.md`.
- Each directory numbers its own pages from `0000`. Subdirectories are not numbered.
- `0000_*.md` in a guide's top directory is the entry page. It says what the topic is and lists the subdirectories in reading order.
- Existing three-digit files (ML, networking notes) stay as they are. Do not rename them.
- Do not leave gaps or renumber existing pages without asking. Insert new pages at the end.

## One home per topic

Do not repeat information across pages. Before writing, search the guide for the topic.

- Topic has a page: add the new facts to that page, or link to it.
- Topic has no page: write a new page.
- A new source (another book) that covers known topics is merged in, not written again.
- Exception: the same algorithm or example in a **new programming language** is new information. Write it. See `references/algorithms.md`.

## Page shape

```markdown
# <Page title>

<One or two sentences: what this page covers.>

## <Section>
...

## Questions
...

## Sources
- [Title](https://...)
```

- Prefer tables and short snippets over paragraphs.
- `## Sources` lists where claims were checked. Official docs first.
- Math uses LaTeX: `$inline$`, `$$block$$`.

## Question and answer blocks (optional)

Add a few at the end of a page if they help the author self-test. Use the repo's Obsidian callout format:

```markdown
> [!question]
> What does `var` do?

> [!answer]-
> Lets the compiler infer the type from the right-hand side. The type is still fixed at compile time.
```

- **Hard rule:** every answer must be stated in this page's text. If the page does not say it, do not ask it.
- `[!answer]-` keeps the answer collapsed. Keep the `-`.
- Optional `> [!hint]` goes between question and answer.
- Fewer good questions beat many weak ones.

## Before finishing a page

- Every claim checked; sources listed.
- Every question's answer is on the page.
- Nothing added that the author did not ask for.
- Nothing repeated from another page. Link instead.
- `python3 scripts/check_pages.py <repo> <pages>` (in this skill) reports no problems.
