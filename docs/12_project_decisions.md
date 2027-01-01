# Decisions and Git Workflow

## 1. Main decisions

| Decision | Why | Trade-off |
|---|---|---|
| SQLite | no server, built into Python | one writer at a time |
| Shared `media` table plus type tables | no empty columns | two inserts per item |
| `UNIQUE(user_id, media_id)` | database guarantees one review | must use update to change |
| Factory function | one place creates media | must edit it for new types |
| Alerts saved in a table | CLI runs end immediately | one more table |
| Redis cache-aside with 300 s TTL | faster repeat reads | must delete old entries |
| 5 threads for CSV | handle rows together | writes still take turns |
| Ask for the user ID if missing | commands work as specified | not secure |
| No extra layers | easy to explain | `operations.py` is large |

## 2. Git words

| Word | Meaning |
|---|---|
| Repository | the project and its history |
| Commit | a saved snapshot with a message |
| Branch | a separate line of work |
| Merge | bring a branch's work into another |
| Push | upload commits to GitHub |
| `main` | the branch that should always work |

## 3. How the core features were built

One branch per topic, merged into `main` with a merge commit:

```text
fix/error-handling      friendly errors, ask for user ID
fix/bulk-review         safer CSV import
feature/media-catalog   validation, --add-media, --users, sample data
feature/notifications   alerts with the Observer Pattern
test/core-coverage      cache, recommendation and command tests
docs/beginner-guide     these documents
```

Steps used each time:

```powershell
git switch -c feature/name        # new branch
git add <file>                    # choose files
git commit -m "feat: message"
git push -u origin feature/name
git switch main
git merge --no-ff feature/name    # keep the branch visible in history
git push origin main
```

Show it with `git log --oneline --graph`.

Commit prefixes: `feat` new feature, `fix` bug fix, `test` tests, `docs`
documentation, `refactor` tidying without changing behaviour.

## 4. Questions you may be asked

**Why branches?** `main` stays working while a change is in progress.

**Why small commits?** Easier to understand, review and undo.

**What is a pull request?** A request on GitHub to review a branch before
merging. Here the branches were merged locally; for team work you would open a
pull request instead.

**What is in `.gitignore`?** The virtual environment, caches and the database
file, which should not be shared.

**How do you undo a pushed commit?** `git revert <id>` makes a new commit that
reverses it, without rewriting history.
