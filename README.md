# python-starter

A Python starter project using [uv](https://docs.astral.sh/uv/) and [ruff](https://docs.astral.sh/ruff/).


## Setup

```bash
uv sync
```

## Usage

```bash
uv run python -c "from app import add; print(add(1, 2))"
```

## Development

```bash
uv run pytest          # run tests
uv run ruff check .    # lint
uv run ruff format .   # format
```
