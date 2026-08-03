# Contributing

Thanks for taking a look. Issues and pull requests are welcome.

## Setup

```sh
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env    # then fill in your Bedrock API key
```

## Before opening a PR

```sh
ruff check .
pytest
```

Tests run without credentials or network access. If a change needs either, mock it.

## Guidelines

- Keep the engine document-agnostic. Anything specific to one document type belongs
  in a schema under `examples/schemas/`, not in the code.
- Extraction only. Validation, business rules, and workflow logic are out of scope.
- Coercion must never raise. If a value cannot be converted, return it untouched.
- New behaviour in the deterministic core (source loading, MIME resolution, page
  parsing, prompt building, coercion) needs a test.
- Never commit real credentials, tokens, or customer documents.
