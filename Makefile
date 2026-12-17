check:
	export UV_OFFLINE=1 UV_NO_SYNC=1; \
	sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run pytest && \
	uv run ruff check . && uv run ruff format --check . && \
	uv run mypy --strict src && uv run python scripts/check_dashes.py
