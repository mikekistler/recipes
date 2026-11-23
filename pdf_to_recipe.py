#!/usr/bin/env python3
"""Convert a PDF recipe to an Obsidian note using Apple's on-device model."""

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from PyPDF2 import PdfReader

ROOT = Path(__file__).parent
HELPER_SRC = ROOT / "recipe_llm.swift"
HELPER_BIN = ROOT / ".build" / "recipe_llm"


def build_helper() -> Path:
    """Compile the Swift helper if the binary is missing or stale."""
    if HELPER_BIN.exists() and HELPER_BIN.stat().st_mtime >= HELPER_SRC.stat().st_mtime:
        return HELPER_BIN
    print("Compiling Swift helper (first run only)...")
    HELPER_BIN.parent.mkdir(exist_ok=True)
    result = subprocess.run(
        ["swiftc", "-parse-as-library", "-O", str(HELPER_SRC), "-o", str(HELPER_BIN)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.exit(
            f"Failed to compile {HELPER_SRC.name}. Needs macOS 26+ and the Xcode "
            f"Command Line Tools (xcode-select --install).\n{result.stderr}"
        )
    return HELPER_BIN


def extract_pdf_text(pdf_path: Path) -> str:
    reader = PdfReader(pdf_path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_recipe(text: str) -> dict:
    result = subprocess.run([str(build_helper())], input=text, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(result.stderr.strip() or "Apple on-device model failed")
    recipe = json.loads(result.stdout)
    # The small on-device model sometimes writes a placeholder instead of an empty string
    placeholders = {"not stated", "not specified", "n/a", "none", "unknown"}
    return {
        key: "" if isinstance(value, str) and value.strip().lower().rstrip(".") in placeholders else value
        for key, value in recipe.items()
    }


def yaml_value(value: str) -> str:
    return f'"{value}"' if re.search(r"[:#]", value) else value


def render_frontmatter(template: str, recipe: dict) -> str:
    fm = template.split("---")[1]
    meals = [m.strip().lower() for m in recipe["meal"] if m.strip()] or ["dinner"]

    fm = fm.replace("tags:\n  - recipe", "tags:\n  - recipe" + "".join(f"\n  - {m}" for m in meals))
    fm = fm.replace("meal:\n  - dinner", "meal:" + "".join(f"\n  - {m}" for m in meals))
    fm = re.sub(r'date_added:\n\s+"\{ date \}":', f"date_added: {date.today()}", fm)

    scalars = {
        "cuisine": recipe["cuisine"],
        "servings": recipe["servings"],
        "prep_time": recipe["prepTime"],
        "cook_time": recipe["cookTime"],
        "total_time": recipe["totalTime"],
    }
    for key, value in scalars.items():
        if value.strip():
            fm = re.sub(rf"^{key}:.*$", f"{key}: {yaml_value(value.strip())}", fm, flags=re.M)
    return f"---{fm}---"


def render_body(template: str, recipe: dict) -> str:
    groups = recipe["ingredients"]
    ingredients = []
    for group in groups:
        if len(groups) > 1:
            ingredients.append(f"### {group['name']}\n")
        ingredients.append("\n".join(f"- [ ] {item}" for item in group["items"]) + "\n")

    steps = "\n".join(f"{i}. {s}" for i, s in enumerate(recipe["instructions"], 1))
    source = recipe["source"].strip() or template.split("## Where It's From", 1)[-1].strip()

    return "\n".join([
        f"> {recipe['description']}\n",
        "## Ingredients\n",
        *ingredients,
        "## Instructions\n",
        steps + "\n",
        "## Notes\n",
        f"- **Substitutions:** {recipe['substitutions']}",
        f"- **Make-ahead / storage:** {recipe['storage']}",
        "- **Tweaks for next time:** \n",
        "## Where It's From\n",
        source,
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_file", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="Output path (default: Recipes/<title>.md)")
    parser.add_argument("-t", "--template", type=Path, default=ROOT / "Templates" / "Recipe.md")
    parser.add_argument("-f", "--force", action="store_true", help="Overwrite an existing note")
    args = parser.parse_args()

    if not args.pdf_file.exists():
        sys.exit(f"PDF not found: {args.pdf_file}")

    print(f"Reading {args.pdf_file}...")
    text = extract_pdf_text(args.pdf_file)
    if not text.strip():
        sys.exit("No text found in PDF (scanned image?)")

    print("Extracting recipe with Apple's on-device model...")
    recipe = extract_recipe(text)

    template = args.template.read_text()
    note = f"{render_frontmatter(template, recipe)}\n\n{render_body(template, recipe)}\n"

    output = args.output or ROOT / "Recipes" / f"{re.sub(r'[/:\\\\]', '-', recipe['title'])}.md"
    if output.exists() and not args.force:
        sys.exit(f"{output} already exists (use --force to overwrite)")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(note)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
