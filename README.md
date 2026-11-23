# recipes

An Obsidian recipe vault, plus a script that converts a recipe PDF into a note using the [Recipe template](Templates/Recipe.md).

The text is extracted with Apple's **on-device foundation model** (the model behind Apple Intelligence). Nothing is downloaded and nothing leaves your Mac.

## Requirements

- macOS 26+ on a Mac with Apple Intelligence enabled
- Xcode 26+ (installed and opened once to accept the license). The first `uv run` builds Apple's [`apple-fm-sdk`](https://github.com/apple/python-apple-fm-sdk) from source, which needs it.
- [uv](https://docs.astral.sh/uv/)

## Usage

```bash
uv run pdf_to_recipe.py "Foolproof Pancakes.pdf"
```

The note is written to `Recipes/<title>.md`. Options:

| Flag | Purpose |
| --- | --- |
| `-o PATH` | Write to a different path |
| `-t PATH` | Use a different template (default `Templates/Recipe.md`) |
| `-f` | Overwrite an existing note |

## How it works

1. Extract the PDF text with PyPDF2.
2. Send it to the on-device model through `apple-fm-sdk`, using guided generation (`@fm.generable`) to get a structured recipe.
3. Fill in the template's frontmatter and sections.

## Notes

- PDFs must contain text; scanned images are not OCR'd.
- The on-device model is small. Review the result, especially quantities and times.
