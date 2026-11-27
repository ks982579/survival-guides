# Git Basics

What Git is, how it stores work (working tree, index, commits, branches, `HEAD`), file states, and first-time setup.

Examples run with git 2.43 on Linux x64. Paths in output are shortened to `/path/to`.

Pages in this guide, in reading order:

1. This page.
2. [Recording changes](0001_recording_changes.md): `init`, `status`, `add`, `commit`, `diff`, `restore`, `.gitignore`.
3. [History and undo](0002_history_and_undo.md): `log`, `reset`, `revert`, `commit --amend`, `clean`.
4. [Remotes](0003_remotes.md): `clone`, `remote`, `fetch`, `pull`, `push`.
5. [Branching and merging](0004_branching_and_merging.md): `branch`, `switch`, `merge`, conflicts, `stash`.

## What it is

**Source code management (SCM)**, also called **version control**, records every change to a codebase. You can see who changed what, go back to an old version, and work in parallel with others.

| Type | Where the history lives | Examples |
|---|---|---|
| Centralized (CVCS) | One central server. Single point of failure | Subversion (SVN) |
| Distributed (DVCS) | Every copy has the full history. Commit, branch and merge offline; share by push and pull | Git, Mercurial |

Git is a DVCS, created by Linus Torvalds in 2005.

## The model

| Term | What it is |
|---|---|
| **Working tree** | The files on disk that you edit |
| **Index** (staging area) | The next commit, being built. `git add` copies changes into it |
| **Repository** | The `.git/` directory: all commits, branches and config |
| **Commit** | A snapshot of the whole project, plus author, committer, date, message and parent commit(s). Its ID is a SHA-1 hash: 40 hex digits, often shortened to 7 |
| **Branch** | A name that points at one commit. It moves forward to each new commit you make on it |
| **`HEAD`** | Points at the current branch. The branch points at a commit |

```console
$ cat .git/HEAD
ref: refs/heads/main
$ cat .git/refs/heads/main
f9b29cc108e625488a04ac20fe2e3ef3b2f395a4
$ git rev-parse --short HEAD
f9b29cc
$ git rev-parse --short HEAD~1
9c28a76
$ git cat-file -p HEAD
tree dbd61ef5103628f0ce1a57316d9df7cc6c452930
parent 9c28a7659ebffed9503bfb1d0ba574fd430f1646
author Example <example@example.com> 1768917600 +0000
committer Example <example@example.com> 1768917600 +0000

Ignore obj folder
```

- `HEAD~1` is the parent of `HEAD`. `HEAD~2` is its grandparent.
- A commit stores an **author** (who wrote the change) and a **committer** (who last applied it). They differ when one person applies another person's work.

## File states

| State | Meaning |
|---|---|
| Untracked | In the folder, but Git does not track it |
| Unmodified | Tracked, same as the last commit |
| Modified | Tracked, changed since the last commit, not staged |
| Staged | Change is in the index, goes into the next commit |

```
untracked --git add--> staged --git commit--> unmodified --edit--> modified --git add--> staged
```

`git commit -a` stages every modified **tracked** file, then commits. Untracked files are not included.

## Setup

Set your identity once. Every commit records it.

```bash
git config --global user.name "Your Name"
git config --global user.email you@example.com
```

| Level | Flag | File | Applies to |
|---|---|---|---|
| System | `--system` | The installation's `gitconfig` | All users |
| Global | `--global` | `~/.gitconfig` (or `~/.config/git/config`) | You, every repo |
| Local | `--local` (default when writing inside a repo) | `.git/config` | This repo only |

Git reads system, then global, then local. The last value wins, so local overrides global. Use local settings for a different identity per repo, e.g. work vs personal.

```console
$ git config --local user.name Example
$ git config --show-origin user.name
file:.git/config	Example
```

`git config --list --show-origin` lists every setting and the file it came from.

### Default branch name

With no config, git 2.43 names the first branch `master` and prints a hint:

```console
$ git init
hint: Using 'master' as the name for the initial branch. This default branch name
hint: is subject to change. To configure the initial branch name to use in all
hint: of your new repositories, which will suppress this warning, call:
hint: 
hint: 	git config --global init.defaultBranch <name>
...
Initialized empty Git repository in /path/to/basics/.git/
```

| Want | Command |
|---|---|
| `main` for every new repo | `git config --global init.defaultBranch main` |
| `main` for one repo | `git init -b main` |
| Rename the current branch | `git branch -m main` |

The Git docs say the built-in default changes from `master` to `main` in Git 3.0.

## Help

| Command | Shows |
|---|---|
| `git help <command>` or `git <command> --help` | Full manual. The `man` page by default; `git help -w <command>` opens the web version |
| `git <command> -h` | Short usage and option list in the terminal |

## Questions

> [!question]
> What is the index?

> [!answer]-
> The staging area: the next commit, being built. `git add` copies changes into it.

> [!question]
> What does `HEAD` point at, and what does a branch point at?

> [!answer]-
> `HEAD` points at the current branch (`ref: refs/heads/main`). The branch points at a commit.

> [!question]
> What are the four file states?

> [!answer]-
> Untracked, unmodified, modified, staged.

> [!question]
> Does `git commit -a` commit a new file you never added?

> [!answer]-
> No. It stages modified tracked files only. Untracked files are not included.

> [!question]
> A setting is in both `~/.gitconfig` and `.git/config`. Which wins?

> [!answer]-
> `.git/config` (local). Git reads system, global, then local, and the last value wins.

> [!question]
> What is the default first branch name in git 2.43 with no config, and how do you get `main`?

> [!answer]-
> `master`. Use `git config --global init.defaultBranch main`, or `git init -b main` for one repo.

## Sources

- [git-init](https://git-scm.com/docs/git-init) (`-b`, `init.defaultBranch`, default changes to `main` in Git 3.0)
- [git-config](https://git-scm.com/docs/git-config) (system, global, local files)
- [git-help](https://git-scm.com/docs/git-help) (`man` by default, `help.format`, `-w`)
- [Pro Git 2.2: Recording changes](https://git-scm.com/book/en/v2/Git-Basics-Recording-Changes-to-the-Repository) (file states)
- [Pro Git 2.3: Viewing the commit history](https://git-scm.com/book/en/v2/Git-Basics-Viewing-the-Commit-History) (author vs committer)
- [Pro Git 3.1: Branches in a nutshell](https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell) (branch is a pointer, `HEAD`)
- Price (2025), *Tools and Skills for .NET 10*, ch. 3: SCM features and types pp. 124–125; Git features p. 127; authors and committers p. 128; identity pp. 129–130; default branch and help p. 132; file states p. 135.
