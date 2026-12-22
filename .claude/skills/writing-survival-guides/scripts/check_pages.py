#!/usr/bin/env python3
"""Check guide pages for broken links, unpaired questions, private details and length.

Usage: check_pages.py REPO [--stage DIR] PATH [PATH ...]

PATHs are repo-relative Markdown files or directories. DIR mirrors the repo;
a page found there is used instead of the repo's copy.
"""
import argparse
import os
import re
import sys
from pathlib import Path

MAX_LINES = 270
FENCE = re.compile(r"^([ >]*)(```+|~~~+).*?^[ >]*\2[ ]*$", re.MULTILINE | re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6} +(.+?)\s*$", re.MULTILINE)
CALLOUT = re.compile(r"^> \[!(question|answer)\](-?)", re.MULTILINE | re.IGNORECASE)
PRIVATE = re.compile(
    r"/(?:home|Users)/\w+|\b(?!git@)[\w.+-]+@(?!example\.)[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b"
)


def without_fences(text: str) -> str:
    return FENCE.sub("", text)


def anchors(text: str) -> set[str]:
    found: set[str] = set()
    for heading in HEADING.findall(without_fences(text)):
        kept = re.sub(r"[^\w\- ]", "", heading.lower())
        base = kept.strip().replace(" ", "-")
        slug, repeat = base, 0
        while slug in found:
            repeat += 1
            slug = f"{base}-{repeat}"
        found.add(slug)
    return found


class Pages:
    def __init__(self, repo: Path, stage: Path | None) -> None:
        self.roots: list[Path] = [root for root in (stage, repo) if root]

    def locate(self, relative: str) -> Path | None:
        return next((r / relative for r in self.roots if (r / relative).exists()), None)

    def expand(self, relative: str) -> set[str]:
        pages: set[str] = set()
        for root in self.roots:
            target = root / relative
            files = target.rglob("*.md") if target.is_dir() else [target]
            pages |= {str(f.relative_to(root)) for f in files if f.is_file()}
        return pages


def link_problems(page: str, text: str, pages: Pages) -> list[str]:
    problems: list[str] = []
    for link in LINK.findall(INLINE_CODE.sub("", without_fences(text))):
        if re.match(r"[a-z][a-z0-9+.-]*:", link, re.IGNORECASE):
            continue
        path, _, anchor = link.partition("#")
        relative = os.path.normpath(os.path.join(os.path.dirname(page), path)) if path else page
        target = pages.locate(relative)
        if target is None:
            problems.append(f"broken link: {link}")
        elif anchor and target.suffix == ".md" and anchor.lower() not in anchors(target.read_text()):
            problems.append(f"broken anchor: {link}")
    return problems


def question_problems(text: str) -> list[str]:
    problems: list[str] = []
    waiting = False
    for kind, collapsed in CALLOUT.findall(without_fences(text)):
        is_question = kind.lower() == "question"
        if is_question == waiting:
            problems.append("question without an answer" if is_question else "answer without a question")
        if not is_question and not collapsed:
            problems.append("answer is not collapsed: use [!answer]-")
        waiting = is_question
    return problems + (["question without an answer"] if waiting else [])


def check(page: str, pages: Pages) -> list[str]:
    located = pages.locate(page)
    if located is None:
        return ["file not found"]
    text = located.read_text()
    problems = link_problems(page, text, pages) + question_problems(text)
    problems += [f"private detail: {match}" for match in sorted(set(PRIVATE.findall(text)))]
    if "NNNN_" in text:
        problems.append("placeholder file name: NNNN_")
    line_count = len(text.splitlines())
    if line_count > MAX_LINES:
        problems.append(f"long page: {line_count} lines")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("paths", nargs="+")
    args = parser.parse_args()

    pages = Pages(args.repo, args.stage)
    selected: set[str] = set()
    for path in args.paths:
        selected |= pages.expand(path) or {path}
    failed = 0
    for page in sorted(selected):
        for problem in check(page, pages):
            failed += 1
            print(f"{page}: {problem}")
    print(f"{len(selected)} pages checked, {failed} problems")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
