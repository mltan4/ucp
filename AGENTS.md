# Agents

## Cursor Cloud specific instructions

This is a documentation/specification project for the **Universal Commerce Protocol (UCP)**, built with MkDocs Material. There is no backend service or database — the primary "application" is a static documentation site.

### Key services

| Service | Command | Purpose |
|---|---|---|
| MkDocs dev server | `uv run mkdocs serve --dev-addr 0.0.0.0:8000` | Live-reloading docs preview |
| MkDocs strict build | `uv run mkdocs build --strict` | Production-quality build with warnings-as-errors |

### Lint & validation

- **Python (ruff):** `ruff check .` and `ruff format --check .` — config in `pyproject.toml`
- **Schema validation:** `ucp-schema lint source/` — validates JSON schemas under `source/`
- **YAML lint:** `uv run yamllint .` — note: existing CI workflow YAML files have known yamllint warnings (line length, truthy) that are not enforced in CI
- **Pre-commit hooks** (`.pre-commit-config.yaml`): cspell, trailing-whitespace, ruff, markdownlint, stylelint, prettier

### Non-obvious caveats

- The `DOCS_MODE` environment variable controls what MkDocs builds: `root` (default) builds the overview site, `spec` builds only the specification pages. A plain `mkdocs serve` uses `root` mode.
- `ucp-schema` is a Rust crate (`cargo install ucp-schema`). If compilation fails, ensure the Rust toolchain is at least 1.87+ (`rustup default stable`).
- Building `ucp-schema` from source also requires `libssl-dev` and `pkg-config` system packages.
- The `scripts/build_local.sh` script is interactive (prompts on version mismatch) and requires `git worktree` + a `gh-pages` branch — it is not suitable for automated CI-like runs. Use `uv run mkdocs build --strict` for non-interactive builds.
- The `mkdocs-material[imaging]` dependency requires system libraries: `libcairo2-dev`, `libfreetype6-dev`, `libffi-dev`, `libjpeg-dev`, `libpng-dev`, `libz-dev`.
- Node.js / Yarn (`package.json`) is only needed for `json-schema-to-typescript` and `stylelint` — not required for the core docs build.
