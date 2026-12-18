# Working on DKG-proof-task

Use data/sample for development. A pending correction must preserve the prior value in exports until an operator accepts it. Run the labeled evaluation in README.md after changing policy or extraction.

## Local checks

After the README setup, run from the repository root.

```sh
uv run --frozen ruff check src tests
uv run --frozen pytest -q
```

The [verification workflow](.github/workflows/evidence.yml) retains `quality.json` for seven days after a successful run. Report skipped integration checks separately.
