# Gate targets — Python / uv.
#
# `check` is THE gate: ci.yml runs it, and so does the `guard.py ci` pre-push
# hook via [ci] gate in .claude/guard.toml. One list, two callers.
#
# Order matters. format first, so a formatting-only diff never masquerades as a
# lint failure; test last, because it is the slowest and the most informative.
.PHONY: check format lint typecheck test

check: format lint typecheck test

format:
	uv run ruff format --check .

lint:
	uv run ruff check .

typecheck:
	uv run pyright

test:
	uv run pytest -q

# `format` above CHECKS rather than rewrites, because the gate must be a
# question, not an action — a target that edits the tree would make CI and the
# pre-push hook disagree about what they were even testing. Use `make fix` to
# actually apply changes.
.PHONY: fix
fix:
	uv run ruff format .
	uv run ruff check --fix .
