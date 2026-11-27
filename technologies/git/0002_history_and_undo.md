# History and Undo

Read the commit history with `git log`, filter it, and undo commits with `reset`, `revert` and `commit --amend`. Remove untracked files with `git clean`.

## `git log`

Newest commit first. `(HEAD -> main)` shows where `HEAD` and branches point.

```console
$ git log
commit f9b29cc108e625488a04ac20fe2e3ef3b2f395a4 (HEAD -> main)
Author: Example <example@example.com>
Date:   Tue Jan 20 14:00:00 2026 +0000

    Ignore obj folder

commit 9c28a7659ebffed9503bfb1d0ba574fd430f1646
Author: Example <example@example.com>
Date:   Mon Jan 12 11:30:00 2026 +0000

    Say Hello Git and add .gitignore

commit e797d4f7ceead40f6144c3e3162e2aff2faa1462
...
$ git log --oneline
f9b29cc (HEAD -> main) Ignore obj folder
9c28a76 Say Hello Git and add .gitignore
e797d4f Initial version
```

| Option | Shows |
|---|---|
| `--oneline` | Short hash and subject. Same as `--pretty=oneline --abbrev-commit` |
| `-<n>`, e.g. `-3` | Only the last `n` commits |
| `-p` (`--patch`) | The diff of each commit |
| `--stat` | Files changed, with `+`/`-` counts |
| `--shortstat` | Only the `N files changed, ...` line |
| `--name-status` | Files with `A`/`M`/`D` |
| `--pretty=<format>` | `oneline`, `short`, `medium` (default), `full`, `fuller`, or `format:"..."` |
| `--graph` | ASCII graph of branches and merges |
| `--all` | All branches, not only the current one |

```console
$ git log --stat -1
commit f9b29cc108e625488a04ac20fe2e3ef3b2f395a4 (HEAD -> main)
Author: Example <example@example.com>
Date:   Tue Jan 20 14:00:00 2026 +0000

    Ignore obj folder

 .gitignore | 1 +
 1 file changed, 1 insertion(+)
$ git log --name-status --oneline
f9b29cc (HEAD -> main) Ignore obj folder
M	.gitignore
9c28a76 Say Hello Git and add .gitignore
A	.gitignore
M	Program.cs
e797d4f Initial version
A	App.csproj
A	Program.cs
$ git log --pretty=format:'%h %an %ad %s' --date=short
f9b29cc Example 2026-01-20 Ignore obj folder
9c28a76 Example 2026-01-12 Say Hello Git and add .gitignore
e797d4f Example 2026-01-05 Initial version
```

Common placeholders: `%H` full hash, `%h` short hash, `%an` author name, `%ad` author date, `%ai` author date (ISO-like), `%s` subject, `%n` newline, `%Cblue`...`%Creset` colour. A graph example is on [branching](0004_branching_and_merging.md).

### Filter

| Filter | Example |
|---|---|
| After a date | `--since=2026-01-10` or `--after=...`. Relative works: `--since=2.weeks` |
| Before a date | `--until=2026-01-10` or `--before=...` |
| Author / committer | `--author=Example`, `--committer=Example` (pattern match) |
| Touching a path | `git log -- Program.cs`. Path goes last, after `--` |
| Changes the count of a string | `-S Hello` |
| Changed lines match a regex | `-G Hello` |

```console
$ git log --oneline --after=2026-01-10 --before=2026-01-15
9c28a76 Say Hello Git and add .gitignore
$ git log --oneline -- Program.cs
9c28a76 Say Hello Git and add .gitignore
e797d4f Initial version
$ git log --oneline -S Hello
e797d4f Initial version
$ git log --oneline -G Hello
9c28a76 Say Hello Git and add .gitignore
e797d4f Initial version
```

`-S` is not "commits containing the text". Commit `9c28a76` changed `Hello, World!` to `Hello, Git!`. The number of `Hello`s did not change, so `-S Hello` skips it. `-G` finds it.

## Undo a commit

`git reset [--soft | --mixed | --hard] [<commit>]` moves the current branch to `<commit>`. The commit defaults to `HEAD`, so `git reset --soft HEAD` does nothing. To drop the last commit, name its parent: `HEAD~1`.

| Command | Branch moves to | Index | Working tree |
|---|---|---|---|
| `git reset --soft HEAD~1` | Parent | Keeps the commit's changes, staged | Kept |
| `git reset HEAD~1` (`--mixed`, default) | Parent | Reset: changes unstaged | Kept |
| `git reset --hard HEAD~1` | Parent | Reset | **Reset. Uncommitted changes to tracked files are lost** |
| `git reset --hard` | Stays | Reset | Reset: throws away uncommitted changes to tracked files |
| `git reset` (no commit) | Stays | Reset: unstages everything | Kept |

```console
$ git reset --soft HEAD
$ git log --oneline -1
f9b29cc (HEAD -> main) Ignore obj folder
$ git reset --soft HEAD~1
$ git log --oneline -1
9c28a76 (HEAD -> main) Say Hello Git and add .gitignore
$ git status -s
M  .gitignore
```

Same start, `--mixed` and `--hard`:

```console
$ git reset HEAD~1
Unstaged changes after reset:
M	.gitignore
$ git reset --hard HEAD~1
HEAD is now at 9c28a76 Say Hello Git and add .gitignore
```

### Shared history: `revert`. Last commit only: `--amend`

| Command | What it does | Rewrites history? |
|---|---|---|
| `git revert <commit>` | New commit that undoes `<commit>` | No. Safe after pushing |
| `git commit --amend` | Replaces the last commit (new message and/or staged changes) | Yes: new hash |
| `git reset ...` | Moves the branch back | Yes, if the commits were pushed |

```console
$ git revert --no-edit f9b29cc
[main 536e5f0] Revert "Ignore obj folder"
 Date: Wed Jan 21 09:00:00 2026 +0000
 1 file changed, 1 deletion(-)
$ git commit --amend -m "Revert obj ignore"
[main 8c3f42e] Revert obj ignore
 Date: Wed Jan 21 09:00:00 2026 +0000
 1 file changed, 1 deletion(-)
$ git log --oneline
8c3f42e (HEAD -> main) Revert obj ignore
f9b29cc Ignore obj folder
9c28a76 Say Hello Git and add .gitignore
e797d4f Initial version
```

The amend replaced `536e5f0` with `8c3f42e`. Without `--no-edit`, `git revert` opens the editor for the message. After pushing, use `revert`. `--amend` and `reset` change pushed commits, so others' copies no longer match.

## Delete untracked files: `git clean`

Deletes untracked files for good. Git refuses without `-n` or `-f`.

| Option | Meaning |
|---|---|
| `-n` | Dry run: list what would go |
| `-f` | Really delete |
| `-d` | Also untracked folders |
| `-x` | Also ignored files (e.g. `bin/`, `obj/`) |

```console
$ git clean
fatal: clean.requireForce defaults to true and neither -i, -n, nor -f given; refusing to clean
$ git clean -nd
Would remove temp.txt
Would remove tmpdir/
$ git clean -ndx
Would remove bin.log
Would remove temp.txt
Would remove tmpdir/
$ git clean -fd
Removing temp.txt
Removing tmpdir/
```

`bin.log` is ignored, so only `-x` removes it.

## Questions

> [!question]
> Does `git reset --soft HEAD` undo the last commit?

> [!answer]-
> No. It moves the branch to `HEAD`, where it already is. Use `git reset --soft HEAD~1`.

> [!question]
> After `git reset --soft HEAD~1`, where are the last commit's changes? After `git reset HEAD~1`?

> [!answer]-
> `--soft`: staged in the index. `--mixed` (the default): in the working tree, unstaged.

> [!question]
> You pushed a bad commit. `revert` or `reset`?

> [!answer]-
> `revert`. It adds a new commit that undoes it and does not rewrite history.

> [!question]
> What does `git log -S Hello` find?

> [!answer]-
> Commits that change the number of occurrences of `Hello`. A commit that edits a line but keeps the count is skipped; `-G Hello` finds it.

> [!question]
> Where does the path go in `git log` filtering?

> [!answer]-
> Last, after `--`: `git log -- Program.cs`.

> [!question]
> Does `git clean -fd` remove `obj/` if it is in `.gitignore`?

> [!answer]-
> No. Ignored files need `-x`.

## Sources

- [git-log](https://git-scm.com/docs/git-log) (options, `-S` vs `-G`, date filters)
- [Pretty formats](https://git-scm.com/docs/pretty-formats) (placeholders)
- [git-reset](https://git-scm.com/docs/git-reset) (modes; `<commit>` defaults to `HEAD`)
- [git-revert](https://git-scm.com/docs/git-revert)
- [git-commit](https://git-scm.com/docs/git-commit) (`--amend`)
- [git-clean](https://git-scm.com/docs/git-clean) (`-n`, `-f`, `-d`, `-x`, `clean.requireForce`)
- Price (2025), *Tools and Skills for .NET 10*, ch. 3: undoing a commit p. 143; `git clean` p. 144; `git log` options and formats pp. 152–155; filtering pp. 155–156.
