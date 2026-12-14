# Working with the Terracotta fork

## Roles

- **DHI/terracotta** is upstream.
- **VehpuS/terracotta** is a fork kept close to upstream. Its `main` tracks upstream `main` with no
  demo-specific commits, so it can always produce clean upstream PRs.
- **VehpuS/gis-demo** (this repo) is the application. It depends on Terracotta and never copies
  Terracotta code.

## How the dependency is pinned

`backend/pyproject.toml` installs Terracotta from the fork by commit:

```toml
"terracotta @ git+https://github.com/VehpuS/terracotta.git@<commit-sha>"
```

Pin a full commit SHA, not a branch, so builds are reproducible. For local work on both repos at
once, install the fork in editable mode over the pin:

```sh
pip install -e ../terracotta
```

## When the demo needs a Terracotta change

1. Branch the fork from its `main`, for example `feat/expression-functions`.
2. Make the change there as a general improvement, with tests, as if for upstream.
3. Pin the demo to that branch's commit SHA and note the branch in the change's `design.md`.
4. Open a PR from the fork branch to DHI/terracotta.
5. Once upstream merges it, sync the fork's `main` and move the pin back to a `main` commit.

If upstream declines, keep the branch in the fork, rebase it on `main` when syncing, and keep the
pin on it. Prefer solving things in the studio layer first; only go to Terracotta when the change is
clearly useful beyond this demo.

## Syncing the fork

```sh
git remote add upstream https://github.com/DHI/terracotta.git
git fetch upstream
git checkout main && git merge --ff-only upstream/main && git push origin main
```

Then bump the pin here and run the backend tests.
