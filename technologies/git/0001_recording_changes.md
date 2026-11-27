# Recording Changes

Start a repo, stage and commit files, see what changed, discard changes, and ignore build output. Terms are on [Git basics](0000_git_basics.md).

## Start a repo

| Way | Command |
|---|---|
| New repo in the current folder | `git init -b main` (creates `.git/`) |
| Copy an existing repo | `git clone <url>`, see [remotes](0003_remotes.md) |

```console
$ git status
fatal: not a git repository (or any of the parent directories): .git
$ git init -b main
Initialized empty Git repository in /path/to/basics/.git/
```

Undo `git init`: delete `.git/`.

## Stage and commit

A new console app plus a solution (`dotnet new console -o RepoDemo`, `dotnet new sln`, `dotnet sln add RepoDemo`):

```console
$ git add RepoDemo
$ git status
On branch main

No commits yet

Changes to be committed:
  (use "git rm --cached <file>..." to unstage)
	new file:   RepoDemo/Program.cs
	new file:   RepoDemo/RepoDemo.csproj
	new file:   RepoDemo/obj/RepoDemo.csproj.nuget.dgspec.json
	new file:   RepoDemo/obj/RepoDemo.csproj.nuget.g.props
	new file:   RepoDemo/obj/RepoDemo.csproj.nuget.g.targets
	new file:   RepoDemo/obj/project.assets.json
	new file:   RepoDemo/obj/project.nuget.cache

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	Chapter03.slnx
```

`git add <folder>` adds the folder recursively. That staged `obj/`, which is generated, not source. Unstage it, then add only source files:

```console
$ git rm --cached -r RepoDemo
rm 'RepoDemo/Program.cs'
...
$ git add RepoDemo/Program.cs RepoDemo/RepoDemo.csproj Chapter03.slnx
$ git status -s
A  Chapter03.slnx
A  RepoDemo/Program.cs
A  RepoDemo/RepoDemo.csproj
?? RepoDemo/obj/
$ git commit -m "Initial version"
[main (root-commit) 9507403] Initial version
 3 files changed, 15 insertions(+)
 create mode 100644 Chapter03.slnx
 create mode 100644 RepoDemo/Program.cs
 create mode 100644 RepoDemo/RepoDemo.csproj
```

- `git rm --cached` removes from the index only. The file stays on disk.
- .NET 10's `dotnet new sln` makes `.slnx` by default, not `.sln`.

### Short status codes

`git status -s` prints two columns: **X** = index (staged), **Y** = working tree.

| Code | Meaning |
|---|---|
| `A ` | New file, staged |
| `M ` | Modified, staged |
| ` M` | Modified, not staged |
| `MM` | Staged, then modified again |
| `??` | Untracked (always both columns) |
| `!!` | Ignored (only with `--ignored`) |
| `UU` | Conflict, both modified |

## See changes: `git diff`

| Command | Compares |
|---|---|
| `git diff` | Working tree vs index: changes not yet staged |
| `git diff --staged` | Index vs last commit: what the next commit holds. `--cached` is the same |

```console
$ git diff
diff --git a/RepoDemo/Program.cs b/RepoDemo/Program.cs
index 3751555..4ec9f4e 100644
--- a/RepoDemo/Program.cs
+++ b/RepoDemo/Program.cs
@@ -1,2 +1,2 @@
 // See https://aka.ms/new-console-template for more information
-Console.WriteLine("Hello, World!");
+Console.WriteLine("Hello, Git!");
$ git diff --staged
$ git add RepoDemo/Program.cs
$ git diff
$ git diff --staged
diff --git a/RepoDemo/Program.cs b/RepoDemo/Program.cs
...
```

Long output opens a **pager**: Space or Page Down for more, `q` to quit. `git --no-pager diff` prints without it.

## Discard and unstage: `git restore`

| Command | Effect |
|---|---|
| `git restore --staged <file>` | Unstage. The change stays in the working tree |
| `git restore <file>` | Discard working-tree changes. **Lost for good** |
| `git rm --cached <file>` | Unstage a new file, or stop tracking a file but keep it on disk |

```console
$ git restore --staged RepoDemo/Program.cs
$ git status -s
 M RepoDemo/Program.cs
$ git restore RepoDemo/Program.cs
$ git status -s
```

The last `git status -s` prints nothing: the tree is clean.

Before the first commit, `git restore --staged` fails: `fatal: could not resolve HEAD`. That is why `git status` suggests `git rm --cached` then.

`git restore` (git 2.23+) splits the file part out of `git checkout`. The older form `git checkout -- <file>` still works.

## Ignore files: `.gitignore`

One pattern per line. Commit the file, so the rules apply to the whole team.

| Rule | Example | Matches |
|---|---|---|
| `#` starts a comment; blank lines ignored | `# build output` | |
| No slash: any folder level | `*.log` | `app.log`, `src/debug.log` |
| Slash at start or middle: relative to the `.gitignore` folder | `/build/`, `doc/**/*.pdf` | `build/` at root only; `doc/x.pdf`, `doc/a/b/y.pdf` but not `src/doc/z.pdf` |
| Trailing slash: folders only | `obj/` | any `obj` folder |
| `*` any chars except `/`; `?` one char; `[abc]` one of | `[Bb]in/` | `bin/`, `Bin/` |
| `**/` in the middle: zero or more folders | `a/**/z` | `a/z`, `a/c/z`, `a/d/e/f/z` |
| `!` re-includes | `!keep.log` | |

```console
$ cat .gitignore
# comment line
*.log
!keep.log
doc/**/*.pdf
/build/
$ git status --ignored -s -uall
?? .gitignore
?? logs/keep.log
?? src/build/out.dll
?? src/doc/z.pdf
!! app.log
!! build/out.dll
!! doc/a/b/y.pdf
!! doc/x.pdf
!! src/debug.log
```

- Patterns are globs, not regular expressions.
- `!` cannot re-include a file if a parent folder is excluded.
- Already tracked files are not affected. In the same repo, `tracked.log` was committed before the rules; after an edit, `git status -s` shows ` M tracked.log`. Stop tracking: `git rm --cached <file>`, then add the pattern.
- Which rule matched: `git check-ignore -v <path>`.

### .NET template

```console
$ dotnet new gitignore
The template "dotnet gitignore file" was created successfully.

$ git check-ignore -v RepoDemo/obj/project.assets.json
.gitignore:34:[Oo]bj/	RepoDemo/obj/project.assets.json
```

482 lines, with `[Bb]in/`, `[Oo]bj/`, `.env` and Visual Studio user files. Review it for your project. More templates: [github/gitignore](https://github.com/github/gitignore).

## Questions

> [!question]
> `git diff` shows nothing, but `git status` says changes are staged. Why?

> [!answer]-
> `git diff` compares the working tree to the index. Staged changes are shown by `git diff --staged` (same as `--cached`).

> [!question]
> What does `MM` mean in `git status -s`?

> [!answer]-
> The file was modified and staged (X = `M`), then modified again in the working tree (Y = `M`).

> [!question]
> `git restore --staged` vs `git restore`?

> [!answer]-
> `--staged` unstages and keeps the change in the working tree. Without it, the working-tree change is discarded for good.

> [!question]
> Why does `git status` suggest `git rm --cached` instead of `git restore --staged` in a new repo?

> [!answer]-
> There is no commit yet, so `HEAD` does not exist. `git restore --staged` fails with `fatal: could not resolve HEAD`.

> [!question]
> Does `doc/**/*.pdf` ignore `src/doc/z.pdf`?

> [!answer]-
> No. A slash at the start or middle makes the pattern relative to the `.gitignore` folder.

> [!question]
> You add `*.log` to `.gitignore`. Why does Git still show changes to a `.log` file?

> [!answer]-
> The file is already tracked. `.gitignore` only affects untracked files. Run `git rm --cached <file>` to stop tracking it.

## Sources

- [git-status](https://git-scm.com/docs/git-status) (short format, X and Y columns)
- [git-diff](https://git-scm.com/docs/git-diff) (`--staged` is a synonym of `--cached`)
- [git-restore](https://git-scm.com/docs/git-restore)
- [git-rm](https://git-scm.com/docs/git-rm) (`--cached`, `-r`)
- [gitignore](https://git-scm.com/docs/gitignore) (pattern format; tracked files not affected)
- [dotnet new templates](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-new-sdk-templates) (`gitignore`; `sln` defaults to `slnx` from .NET 10)
- Price (2025), *Tools and Skills for .NET 10*, ch. 3: starting a repo pp. 133–134; staging and short status pp. 136–139; committing p. 141; `.gitignore` pp. 146–148; `git diff` and pager pp. 149–151.
