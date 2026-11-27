# Remotes

Share commits with other copies of a repo: `remote`, `push`, `clone`, `fetch` and `pull`.

The examples use a local **bare repo** (`git init --bare`: history only, no working tree) as the remote, the way a server stores it. A GitHub URL works the same way, plus sign-in.

## Terms

| Term | Meaning |
|---|---|
| **Remote** | A named URL of another copy. `git clone` names it `origin` |
| **Remote-tracking branch** | `origin/main`: your local record of where `main` was on `origin` at the last fetch. Updated by `fetch`, `pull` and `push` |
| **Upstream** | The remote-tracking branch your branch pushes to and pulls from by default. Set with `git push -u` or by `clone` |

## Add a remote and push

```console
$ git init --bare -b main remote.git
Initialized empty Git repository in /path/to/rem/remote.git/
$ git remote -v
$ git remote add origin ../remote.git
$ git remote -v
origin	../remote.git (fetch)
origin	../remote.git (push)
$ git push origin main
To ../remote.git
 * [new branch]      main -> main
$ git status
On branch main
nothing to commit, working tree clean
```

`git push <remote> <branch>` pushed, but `git status` says nothing about `origin`: no upstream is set. Add `-u` (`--set-upstream`) once:

```console
$ git push -u origin main
Everything up-to-date
branch 'main' set up to track 'origin/main'.
$ git status
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
$ git remote show origin
* remote origin
  Fetch URL: ../remote.git
  Push  URL: ../remote.git
  HEAD branch: main
  Remote branch:
    main tracked
  Local branch configured for 'git pull':
    main merges with remote main
  Local ref configured for 'git push':
    main pushes to main (up to date)
```

Without an upstream, a bare `git push` fails and tells you the fix (here on a new branch `feature`):

```console
$ git push
fatal: The current branch feature has no upstream branch.
To push the current branch and set the remote as upstream, use

    git push --set-upstream origin feature
...
```

## Clone

`git clone` copies the whole history, names the remote `origin`, and sets `main` to track `origin/main`.

```console
$ git clone remote.git bob
Cloning into 'bob'...
done.
$ cd bob
$ git remote -v
origin	/path/to/rem/remote.git (fetch)
origin	/path/to/rem/remote.git (push)
$ git branch -a
* main
  remotes/origin/HEAD -> origin/main
  remotes/origin/main
$ git branch -vv
* main f9b29cc [origin/main] Ignore obj folder
```

`git branch -a` lists remote-tracking branches too. `-vv` shows each branch's upstream.

## Fetch vs pull

| Command | Downloads | Changes your branch and files |
|---|---|---|
| `git fetch` | Yes: updates `origin/*` | No |
| `git pull` | Yes (runs `fetch`) | Yes: integrates `origin/main` into `main` (merge or rebase) |

Another clone pushed `1a3177c Add README`:

```console
$ git status
On branch main
Your branch is up to date with 'origin/main'.
...
$ git fetch
From /path/to/rem/remote
   f9b29cc..1a3177c  main       -> origin/main
$ git status
On branch main
Your branch is behind 'origin/main' by 1 commit, and can be fast-forwarded.
  (use "git pull" to update your local branch)
...
$ git log --oneline main..origin/main
1a3177c Add README
$ git pull
Updating f9b29cc..1a3177c
Fast-forward
 README.md | 1 +
 1 file changed, 1 insertion(+)
 create mode 100644 README.md
```

- `git status` only knows what the last fetch saw. "Up to date" before the fetch was stale.
- `main..origin/main` lists commits on `origin/main` that are not on `main`: what a pull brings in.

## Diverged: push rejected, pull needs a choice

Both clones committed. The other one pushed first:

```console
$ git push
To /path/to/rem/remote.git
 ! [rejected]        main -> main (fetch first)
error: failed to push some refs to '/path/to/rem/remote.git'
...
$ git pull
...
hint: You have divergent branches and need to specify how to reconcile them.
hint: You can do so by running one of the following commands sometime before
hint: your next pull:
hint: 
hint:   git config pull.rebase false  # merge
hint:   git config pull.rebase true   # rebase
hint:   git config pull.ff only       # fast-forward only
...
fatal: Need to specify how to reconcile divergent branches.
$ git pull --no-rebase
Merge made by the 'ort' strategy.
 README.md | 1 +
 1 file changed, 1 insertion(+)
$ git push
To /path/to/rem/remote.git
   fc41a7a..0f911e3  main -> main
```

| Pull option | Config | Result |
|---|---|---|
| `--no-rebase` | `pull.rebase false` | Merge commit, see [merging](0004_branching_and_merging.md) |
| `--rebase` | `pull.rebase true` | Your commits replayed on top of `origin/main` |
| `--ff-only` | `pull.ff only` | Fails unless a fast-forward is possible |

Push never merges. Without `--force`, it only accepts a push that moves the remote branch forward (a fast-forward).

## Command summary

| Command | Does |
|---|---|
| `git remote -v` | List remotes with URLs |
| `git remote add <name> <url>` | Add a remote |
| `git remote show <name>` | Branches, upstreams, push/pull config |
| `git push -u <remote> <branch>` | Push and set upstream |
| `git fetch [<remote>]` | Download, update `origin/*` only |
| `git pull` | Fetch, then merge or rebase into the current branch |

## Questions

> [!question]
> What is `origin/main`?

> [!answer]-
> A remote-tracking branch: your local record of where `main` was on `origin` at the last fetch.

> [!question]
> `git fetch` vs `git pull`?

> [!answer]-
> `fetch` downloads and updates `origin/*` only. `pull` fetches, then merges or rebases into the current branch.

> [!question]
> After `git push origin main`, why does `git status` not mention `origin/main`?

> [!answer]-
> No upstream is set. Use `git push -u origin main` once.

> [!question]
> `git status` says "up to date with 'origin/main'". Is that true?

> [!answer]-
> Only as of the last fetch. Run `git fetch` first.

> [!question]
> Why is a push rejected with `(fetch first)`?

> [!answer]-
> The remote has commits you do not have. Push only accepts fast-forwards. Pull (merge or rebase), then push.

> [!question]
> In git 2.43, `git pull` on diverged branches with no config does what?

> [!answer]-
> Fails: `fatal: Need to specify how to reconcile divergent branches.` Pass `--no-rebase`, `--rebase` or `--ff-only`, or set `pull.rebase` / `pull.ff`.

## Sources

- [git-remote](https://git-scm.com/docs/git-remote)
- [git-push](https://git-scm.com/docs/git-push) (`-u`, fast-forward rule)
- [git-fetch](https://git-scm.com/docs/git-fetch)
- [git-pull](https://git-scm.com/docs/git-pull) (`--rebase`, `--no-rebase`, `--ff-only`, `pull.rebase`)
- [git-clone](https://git-scm.com/docs/git-clone)
- [Pro Git 3.5: Remote branches](https://git-scm.com/book/en/v2/Git-Branching-Remote-Branches) (remote-tracking branches, upstream)
- [gitrevisions](https://git-scm.com/docs/gitrevisions) (`A..B` range)
- Price (2025), *Tools and Skills for .NET 10*, ch. 3: clone p. 133; remotes, `remote -v`, `remote show`, push, fetch and pull pp. 156–158.
