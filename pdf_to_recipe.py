#!/usr/bin/env python3
"""Convert a PDF recipe to an Obsidian note using Apple's on-device model."""

import argparse
import asyncio
import re
import sys
from datetime import date
from pathlib import Path

import apple_fm_sdk as fm
from PyPDF2 import PdfReader

ROOT = Path(__file__).parent

INSTRUCTIONS = (
    "You extract recipes from text. Copy the recipe faithfully: do not invent "
    "ingredients, steps, times or quantities. Use an empty string for anything "
    "the text does not state."
)


@fm.generable
class IngredientGroup:
    name: str = fm.guide("Group name such as 'Bars' or 'Frosting'. Use 'Main' if there is only one group.")
    items: list[str] = fm.guide("Ingredients exactly as written, including quantities.")


@fm.generable
class Recipe:
    title: str = fm.guide("The recipe title.")
    description: str = fm.guide("One-sentence description of the dish.")
    cuisine: str = fm.guide("Cuisine, e.g. 'American'. Empty string if unknown.")
    meal: list[str] = fm.guide("Lowercase meal types such as breakfast, lunch, dinner, dessert, snack.")
    servings: str = fm.guide("Servings or yield exactly as written. Empty string if not stated.")
    prep_time: str = fm.guide("Prep time as written, e.g. '15 minutes'. Empty string if not stated.")
    cook_time: str = fm.guide("Cook time as written, e.g. '20 minutes'. Empty string if not stated.")
    total_time: str = fm.guide("Total time as written. Empty string if not stated.")
    ingredients: list[IngredientGroup] = fm.guide("Ingredient groups in the order they appear.")
    instructions: list[str] = fm.guide("Each step of the method in order, without step numbers.")
    substitutions: str = fm.guide("Ingredient substitutions mentioned in the recipe. Empty string if none.")
    storage: str = fm.guide("Make-ahead or storage advice mentioned in the recipe. Empty string if none.")
    source: str = fm.guide("Where the recipe came from (book, website, author). Empty string if not stated.")


def extract_pdf_text(pdf_path: Path) -> str:
    reader = PdfReader(pdf_path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


async def extract_recipe(text: str) -> dict:
    available, reason = fm.SystemLanguageModel().is_available()
    if not available:
        sys.exit(f"Apple Intelligence model unavailable: {reason}")

    session = fm.LanguageModelSession(instructions=INSTRUCTIONS)
    result = await session.respond(
        f"Extract the recipe from this text:\n\n{text}",
        generating=Recipe,
        options=fm.GenerationOptions(sampling=fm.SamplingMode.greedy()),
    )

    recipe = {key: getattr(result, key) for key in Recipe.__annotations__}
    recipe["ingredients"] = [{"name": g.name, "items": g.items} for g in result.ingredients]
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
        "prep_time": recipe["prep_time"],
        "cook_time": recipe["cook_time"],
        "total_time": recipe["total_time"],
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
    recipe = asyncio.run(extract_recipe(text))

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
