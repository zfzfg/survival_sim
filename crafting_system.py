from __future__ import annotations

from typing import Tuple

from config import RECIPES

WEAPONS = {
    'bare_hands': {'damage': 5, 'range': 20, 'cooldown': 30},
    'knife': {'damage': 12, 'range': 25, 'cooldown': 20},
    'spear': {'damage': 20, 'range': 50, 'cooldown': 40},
    'bow': {'damage': 15, 'range': 200, 'cooldown': 60, 'requires': 'arrow'},
}


def craft_item(agent, recipe_name: str) -> Tuple[bool, str]:
    """
    Überprüfe Inventar, entferne Materialien, gib Item zurück
    """
    if recipe_name not in RECIPES:
        return False, f"Unbekanntes Rezept: {recipe_name}"

    recipe = RECIPES[recipe_name]

    # Prüfe ob alle Materialien vorhanden
    for material, count in recipe.items():
        if agent.inventory.get(material, 0) < count:
            return False, f"Benötigt {count}x {material}"

    # Entferne Materialien
    for material, count in recipe.items():
        agent.inventory[material] -= count

    # Füge Item hinzu
    agent.inventory[recipe_name] = agent.inventory.get(recipe_name, 0) + 1
    return True, f"{recipe_name} hergestellt!"