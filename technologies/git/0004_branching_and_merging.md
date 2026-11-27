# Branching and Merging

Create and switch branches, merge them (fast-forward or merge commit), resolve conflicts, and set work aside with `git stash`.

A branch is a name that points at a commit ([Git basics](0000_git_basics.md)). Creating one is cheap: Git writes one small file. Common uses:

| Branch | For |
|---|---|
| Feature | One new feature, merged into `main` when done |
| Release | Fixes and release prep while `main` moves on |
| Hotfix | An urgent fix from the stable version, merged into both stable and `main` |

## Create and switch

| Command | Does | Older `checkout` form |
|---|---|---|
| `git branch <name>` | Create, stay on the current branch | |
| `git switch <name>` | Switch to an existing branch | `git checkout <name>` |
| `git switch -c <name>` | Create and switch | `git checkout -b <name>` |
| `git branch` | List local branches, `*` = current | |
| `git branch -m <new>` | Rename the current branch | |

`git switch` (git 2.23+) does only branches. `git checkout` does branches and files (`git checkout -- <file>`, now `git restore`). Both work. In git 2.43, `git switch` and `git restore` are marked experimental; git 2.51 dropped that label.

Switching rewrites the working tree to match the branch:

```console
$ git branch configure-console
$ git switch configure-console
Switched to branch 'configure-console'
$ git commit -m "Configure the console"
[configure-console 9f16bdb] Configure the console
 2 files changed, 5 insertions(+)
 create mode 100644 Program.Helpers.cs
$ git switch main
Switched to branch 'main'
$ ls
Calculator.cs
Program.cs
```

`Program.Helpers.cs` is gone from disk on `main`. It is safe in the `configure-console` commit.

## Fast-forward merge

`git merge <branch>` merges `<branch>` into the current branch. A hotfix branched from `main`, and `main` has not moved since:

```console
$ git switch -c calc-hotfix
Switched to a new branch 'calc-hotfix'
$ git commit -a -m "Fix the Add method bug"
[calc-hotfix d8d396e] Fix the Add method bug
 1 file changed, 1 insertion(+), 1 deletion(-)
$ git switch main
Switched to branch 'main'
$ git merge calc-hotfix
Updating 8956e34..d8d396e
Fast-forward
 Calculator.cs | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
```

**Fast-forward**: `main` is an ancestor of `calc-hotfix`, so Git moves `main` forward to `d8d396e`. No new commit.

## Merge commit

Now `main` has the hotfix, and `configure-console` has its own commit. Neither contains the other:

```console
$ git merge configure-console
Merge made by the 'ort' strategy.
 Program.Helpers.cs | 4 ++++
 Program.cs         | 1 +
 2 files changed, 5 insertions(+)
 create mode 100644 Program.Helpers.cs
$ git log --oneline --graph --all
*   293506b (HEAD -> main) Merge branch 'configure-console'
|\  
| * 9f16bdb (configure-console) Configure the console
* | d8d396e Fix the Add method bug
|/  
* 8956e34 Add calculator
```

A **merge commit** has two parents. `ort` is the default merge strategy.

| Situation | Result | Force the other |
|---|---|---|
| Current branch is an ancestor of the other | Fast-forward, no new commit | `--no-ff` always makes a merge commit |
| Branches diverged | Merge commit | `--ff-only` refuses instead |

## Conflicts

Both branches changed the same line:

```console
$ git merge greet-fr
Auto-merging Program.cs
CONFLICT (content): Merge conflict in Program.cs
Automatic merge failed; fix conflicts and then commit the result.
$ git status
On branch main
You have unmerged paths.
  (fix conflicts and run "git commit")
  (use "git merge --abort" to abort the merge)

Unmerged paths:
  (use "git add <file>..." to mark resolution)
	both modified:   Program.cs
...
$ cat Program.cs
ConfigureConsole();
<<<<<<< HEAD
Console.WriteLine($"Result: {Calculator.Add(2, 3)}");
=======
Console.WriteLine($"Résultat : {Calculator.Add(2, 3)}");
>>>>>>> greet-fr
```

| Marker | Section |
|---|---|
| `<<<<<<< HEAD` to `=======` | Your side (current branch) |
| `=======` to `>>>>>>> greet-fr` | Their side (branch being merged) |

Resolve:

1. Edit the file to the final version. Delete all three marker lines.
2. `git add <file>` marks it resolved.
3. `git commit` finishes the merge. Without `-m` it opens the editor with the message filled in; `--no-edit` keeps it.

```console
$ git add Program.cs
$ git status
On branch main
All conflicts fixed but you are still merging.
  (use "git commit" to conclude merge)

$ git commit --no-edit
[main f180f8a] Merge branch 'greet-fr'
```

Give up instead: `git merge --abort` tries to restore the pre-merge state. Commit or stash before merging, so there is nothing to lose.

## Delete branches

```console
$ git branch --merged
  calc-hotfix
  configure-console
* main
$ git branch -d calc-hotfix
Deleted branch calc-hotfix (was d8d396e).
$ git branch -d spike
error: the branch 'spike' is not fully merged.
If you are sure you want to delete it, run 'git branch -D spike'
$ git branch -D spike
Deleted branch spike (was 4b06792).
```

`-d` refuses to delete unmerged work. `-D` forces it.

## Stash

`git stash` saves uncommitted changes (staged and unstaged) and resets the working tree to `HEAD`. Use it to switch branches or pull with a dirty tree.

```console
$ git status -s
 M README.md
?? notes.txt
$ git switch docs
error: Your local changes to the following files would be overwritten by checkout:
	README.md
Please commit your changes or stash them before you switch branches.
Aborting
$ git stash push -m "WIP readme"
Saved working directory and index state On main: WIP readme
$ git status -s
?? notes.txt
$ git stash push -u -m "WIP notes"
Saved working directory and index state On main: WIP notes
$ git stash list
stash@{0}: On main: WIP notes
stash@{1}: On main: WIP readme
```

Untracked files stay behind unless you add `-u` (`--include-untracked`). The newest entry is `stash@{0}`.

| Command | Does |
|---|---|
| `git stash` or `git stash push -m "msg"` | Save changes. `-u` adds untracked files. `git stash push <file>` saves only that file |
| `git stash list` | List entries |
| `git stash apply [stash@{n}]` | Re-apply, keep the entry. Default: `stash@{0}` |
| `git stash pop [stash@{n}]` | Re-apply and drop the entry |
| `git stash drop [stash@{n}]` | Delete one entry. Default: `stash@{0}` |
| `git stash clear` | Delete all entries |

Stashes are local. `git push` does not send them.

## Questions

> [!question]
> When is a merge a fast-forward?

> [!answer]-
> When the current branch is an ancestor of the branch being merged. Git moves the branch pointer forward; no new commit.

> [!question]
> What makes a merge commit different from a normal commit?

> [!answer]-
> It has two parents.

> [!question]
> In a conflict, which side is between `<<<<<<< HEAD` and `=======`?

> [!answer]-
> Your side: the current branch.

> [!question]
> How do you tell Git a conflict is resolved, and how do you finish?

> [!answer]-
> Remove the markers, `git add <file>`, then `git commit`.

> [!question]
> Does `git stash` save untracked files?

> [!answer]-
> No. Add `-u` (`--include-untracked`).

> [!question]
> `git stash apply` vs `git stash pop`?

> [!answer]-
> Both re-apply. `pop` also drops the entry; `apply` keeps it.

> [!question]
> `git branch -d` vs `-D`?

> [!answer]-
> `-d` refuses if the branch is not fully merged. `-D` deletes anyway.

## Sources

- [git-switch](https://git-scm.com/docs/git-switch) (`-c`)
- [git-checkout](https://git-scm.com/docs/git-checkout)
- [git-branch](https://git-scm.com/docs/git-branch) (`-d`, `-D`, `--merged`, `-m`)
- [git-merge](https://git-scm.com/docs/git-merge) (fast-forward, `--no-ff`, `--ff-only`, conflict markers, `--abort`, `ort`)
- [git-stash](https://git-scm.com/docs/git-stash) (`push`, `-u`, `apply`, `pop`, `drop`, `clear`)
- [Git 2.23 release notes](https://github.com/git/git/blob/master/Documentation/RelNotes/2.23.0.adoc) (`switch` and `restore` added); [Git 2.51 release notes](https://github.com/git/git/blob/master/Documentation/RelNotes/2.51.0.adoc) (no longer experimental)
- [Pro Git 3.2: Basic branching and merging](https://git-scm.com/book/en/v2/Git-Branching-Basic-Branching-and-Merging)
- Price (2025), *Tools and Skills for .NET 10*, ch. 3: stashing pp. 144–146; branching uses p. 159; branching and merging walkthrough pp. 159–165; deleting and listing branches p. 165; command summary p. 166.
