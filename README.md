# AnnotaLint ( In Dev. stage)

A linter for dataset annotation guidelines.

AnnotaLint helps you find ambiguous labels, conflicting rules, and inconsistencies in your annotation guidelines before they affect your training data.

## Installation

```bash
pip install annotalint
```

## Quickstart

```bash
annotalint audit guidelines.yaml
```

## Example

```yaml
labels:
  - name: Positive
    description: A positive customer review

  - name: Neutral
    description: A review without negative emotions
```

AnnotaLint can detect potentially overlapping label definitions and suggest reviewing them.

## Features

- Ambiguity detection
- Contradiction detection
- Dataset validation
- HTML reports

## Development

```bash
git clone https://github.com/rhyzor/annotalint.git
cd annotalint
pip install -e ".[dev]"
pytest
```

## License

MIT
