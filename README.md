# recipes

An Obsidian recipe vault, plus a script that converts a recipe PDF into a note using the [Recipe template](Templates/Recipe.md).

The text is extracted with Apple's **on-device foundation model** (the model behind Apple Intelligence). Nothing is downloaded and nothing leaves your Mac.

## Requirements

- macOS 26+ on a Mac with Apple Intelligence enabled
- Xcode Command Line Tools (`xcode-select --install`), used to compile a small Swift helper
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

The first run compiles `recipe_llm.swift` into `.build/` (about 20 seconds). Later runs reuse it.

## How it works

1. `pdf_to_recipe.py` extracts the PDF text with PyPDF2.
2. `recipe_llm.swift` sends it to the on-device model using guided generation and returns structured JSON.
3. The script fills in the template's frontmatter and sections.

## Notes

- PDFs must contain text; scanned images are not OCR'd.
- The on-device model is small. Review the result, especially quantities and times.
- `apple-fm-sdk` (Apple's Python package) is not used because it requires a full Xcode install.
