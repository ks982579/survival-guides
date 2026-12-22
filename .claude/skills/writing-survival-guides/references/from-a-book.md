# Guides From a Book

How to turn an e-book into guide pages with a small group of agents. Used for every book in `books-covered.md`.

The lead is the session the author talks to. The lead plans, launches agents, checks and commits. Agents only draft.

## Models

| Work | Model | Why |
|---|---|---|
| Drafting from chapters, reviewing | Opus | Must understand a concept to re-explain it correctly |
| Mechanical edits with exact instructions (rename, add links) | Sonnet | Implements well when nothing is left to judge |
| Reading chapters | Not Haiku | Author decision: chapters are too much for it |

## Steps

1. **Pick the book.** Compare tables of contents (`pdftotext -layout -l 26 book.pdf -`). Check `books-covered.md` first. Finish one book before starting the next.
2. **Agree the plan with the author.** Assumptions: directory, branch, languages for examples, chapters to skip. Wait for a yes.
3. **Convert the book** (below).
4. **Map the chapters.** Search the guide for each topic. Give every section one outcome: new page, merge, link or skip. Fix final page names now, so links work from the first draft.
5. **Write the brief.** Fill in the drafting brief below and save it in the scratchpad.
6. **Launch the drafting agents together.** One to four related chapters each, about 20,000 to 35,000 words. Each page, new or existing, has exactly one owner.
7. **Review.** Up to about 15 pages: the lead reads every page. More: use review agents, each owning whole directories.
8. **Check for gaps.** New agents, who did not draft, compare the book with the guide section by section. They report omissions and misquotes. The lead applies them. Tell the author what was left out.
9. **Run the checks.** `scripts/check_pages.py` in this skill. Re-run a sample of the snippets.
10. **Copy to the repo and commit** on the drafts branch. The author pushes.
11. **Log the book** in `books-covered.md`. Report book errors and open questions to the author.

## Converting

```bash
uv run --project ~/Projects/doc2txt doc2txt convert <book.pdf> -o ~/EBooks/ComputerScience/markdown_output
pdftotext -layout -f <first> -l <last> <book.pdf> <scratchpad>/text/chNN.txt
```

| Source | Good for | Weak at |
|---|---|---|
| doc2txt Markdown (`<book>/chapters/*.md`) | Reading prose, figures | Code listings lose line breaks. Pages are per chapter only, and are PDF pages |
| `pdftotext -layout` | Code listings, tables, printed page numbers | Figures |

- Work out the offset between PDF pages and printed pages once. Put it in the brief. Pages cite **printed** numbers.
- Converted books are copyrighted. They never go in this repo. Pages explain in our own words and cite pages.

## Drafting brief (template)

Replace every `<...>`.

```markdown
# Brief: drafting from <title> (<author>, <year>)

You draft survival-guide pages from book chapters. Never edit the repo. Never commit.
Repo (read only): <repo>. Work folder: <work>.

## Read first
1. <repo>/.claude/skills/writing-survival-guides/SKILL.md and these references: <list>.
2. Style examples: <two existing pages>.
3. Existing pages on this topic: <list>. Do not repeat them. Link to them.

## Sources
- Prose: <markdown chapters>. Listings and printed page numbers: <work>/text/chNN.txt.
- Printed page = PDF page - <offset>. Cite printed pages.

## Rules
- Correct, then short, then tone. 100 to 250 lines a page. Tables and small snippets.
- Explain in your own words. Do not copy the book's sentences or listings.
- Write your own examples in <languages>. Run each one in <work>/work/<agent>/. Show real output. Never invent output.
- Keep the author's opinion separate from fact: "Book: ...".
- Check facts about tools and versions against official docs. Report where the book is wrong or outdated, with evidence.
- Every question's answer is stated on the same page. Keep the `-` in `[!answer]-`.
- No usernames, home paths, real emails or employer details, in pages or in web requests.

## Pages and owners
<table: final path, chapters, owner>
Write to <work>/stage/<final path>. Need a change on a page you do not own? Put it in your report.

## Before you report
Run: python3 <skill>/scripts/check_pages.py <repo> --stage <work>/stage <your pages>
Broken links to pages another agent has not written yet are fine. Fix the rest.

## Report (short)
Files and line counts. Book errors with evidence. Anything left out as unverified. Suggested edits to pages you do not own. Open questions.
```

## Review checklist

- One home per topic. Two pages explain it: keep one, link from the other.
- Each claim traced to the book page or doc it cites. Sample several per page.
- Every answer is on its page.
- Over about 270 lines: cut prose that repeats a table or snippet.
- Never edit the author's own notes. Never drop a verified fact to save space.
- The entry page lists every page in reading order.

## Lessons

- Book examples often fail to build, or use old versions. Running them finds this. Reading does not.
- Agents on neighbouring chapters repeat each other. Name the likely overlaps in the brief.
- A guide stands alone. The author's reason for wanting it may add emphasis. It must not decide what is left out.
- Agent reports say what was intended. Check the files.
- Re-check the strongest claims with separate code, not only the agent's own project.
- From the second book on a topic, give one reviewer only duplication and clashing terms, across all old and new pages. The drafting agents each see too little to notice.
- Before writing that a book is wrong, search the whole book. A later chapter or the appendix may correct it.
- Have a reviewer rebuild snippets from the page text alone. It finds missing imports that the drafting agent's own project hides.
- A summary or checklist page is the lead's job: it needs every chapter. Ask each agent for its candidates in the report.
