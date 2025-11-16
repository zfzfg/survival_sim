from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, List, Tuple

import math
import random

from config import (
    MAX_HEALTH,
    MAX_HUNGER,
    MAX_THIRST,
    HUNGER_DECAY,
    THIRST_DECAY,
    PREY_FLEE_DISTANCE,
)


class Entity:
    def __init__(self, x: float, y: float, entity_type: str):
        self.x = x
        self.y = y
        self.type = entity_type
        self.alive = True
        self.velocity: List[float] = [0.0, 0.0]

    def update(self, world) -> None:
        # Base entities have no default behavior
        pass

    def render(self, screen, camera_offset: Tuple[int, int]) -> None:
        # Implemented in renderer; here we keep a stub to avoid pygame dependency
        pass


class Agent(Entity):
    def __init__(self, x: float, y: float, agent_id: int):
        super().__init__(x, y, "agent")
        self.id = agent_id
        self.health: float = MAX_HEALTH
        self.hunger: float = MAX_HUNGER
        self.thirst: float = MAX_THIRST
        self.inventory: Dict[str, int] = {}
        self.equipped_weapon: str = "bare_hands"
        self.max_inventory_items: int = 20
        self.attack_cooldown: int = 0

        # Cooperation
        self.communication_range: float = 150.0
        self.shared_knowledge: List[Tuple[float, float]] = []

    def move(self, direction: Tuple[int, int]) -> None:
        dx, dy = direction
        self.x += dx
        self.y += dy

    def pickup_item(self, item: Entity) -> bool:
        name = item.type
        total_items = sum(self.inventory.values())
        if total_items >= self.max_inventory_items:
            return False
        self.inventory[name] = self.inventory.get(name, 0) + 1
        item.alive = False
        return True

    def craft(self, recipe_name: str) -> Tuple[bool, str]:
        from crafting_system import craft_item

        return craft_item(self, recipe_name)

    def equip_weapon(self, weapon_name: str) -> bool:
        if self.inventory.get(weapon_name, 0) > 0 or weapon_name == "bare_hands":
            self.equipped_weapon = weapon_name
            return True
        return False

    def attack(self, target: Entity) -> bool:
        # Placeholder: simple health reduction if in range handled in world update
        return True

    def eat(self, food_item: "Food") -> bool:
        # Deprecated path: inventory-based eating is handled in environment.apply_action
        if self.inventory.get("food", 0) <= 0 and self.inventory.get("food_cooked", 0) <= 0:
            return False
        if self.inventory.get("food_cooked", 0) > 0:
            self.inventory["food_cooked"] -= 1
            self.hunger = min(MAX_HUNGER, self.hunger + 30)
            return True
        else:
            self.inventory["food"] -= 1
            self.hunger = min(MAX_HUNGER, self.hunger + 15)
            return True

    def drink(self, water_source: "WaterSource") -> bool:
        self.thirst = min(MAX_THIRST, self.thirst + (40 * water_source.quality))
        if water_source.poisoned:
            self.health -= 20
        return True

    def use_fire(self, food_item: "Food") -> bool:
        if self.inventory.get("fire", 0) <= 0:
            return False
        food_item.cooked = True
        return True

    def share_info(self, other_agent: "Agent") -> None:
        dist = math.dist((self.x, self.y), (other_agent.x, other_agent.y))
        if dist < self.communication_range:
            other_agent.shared_knowledge.extend(self.shared_knowledge)

    def update(self, world) -> None:
        # Natural decay of needs
        self.hunger = max(0, self.hunger - HUNGER_DECAY)
        self.thirst = max(0, self.thirst - THIRST_DECAY)

        if self.hunger < 20 or self.thirst < 20:
            self.health -= 0.5
        if self.health <= 0:
            self.alive = False


class Prey(Entity):
    def __init__(self, x: float, y: float):
        super().__init__(x, y, "prey")
        self.nutrition_value_raw = 15
        self.nutrition_value_cooked = 30
        self.flee_speed = 2.5

    def update(self, world) -> None:
        # Flee if an agent is nearby
        nearest_agent = None
        nearest_dist = float("inf")
        for a in world.agents:
            if not a.alive:
                continue
            d = math.dist((self.x, self.y), (a.x, a.y))
            if d < nearest_dist:
                nearest_dist = d
                nearest_agent = a

        if nearest_agent and nearest_dist < PREY_FLEE_DISTANCE:
            dx = self.x - nearest_agent.x
            dy = self.y - nearest_agent.y
            length = math.hypot(dx, dy) or 1.0
            self.x += (dx / length) * self.flee_speed
            self.y += (dy / length) * self.flee_speed
        else:
            # Random wander
            self.x += random.uniform(-1, 1)
            self.y += random.uniform(-1, 1)


class Predator(Entity):
    def __init__(self, x: float, y: float, damage: float = 15, attack_range: float = 30):
        super().__init__(x, y, "predator")
        self.damage = damage
        self.attack_range = attack_range
        self.speed = 2.0
        self.cooldown = 0

    def update(self, world) -> None:
        # Chase nearest agent
        nearest_agent = None
        nearest_dist = float("inf")
        for a in world.agents:
            if not a.alive:
                continue
            d = math.dist((self.x, self.y), (a.x, a.y))
            if d < nearest_dist:
                nearest_dist = d
                nearest_agent = a

        if nearest_agent:
            dx = nearest_agent.x - self.x
            dy = nearest_agent.y - self.y
            length = math.hypot(dx, dy) or 1.0
            self.x += (dx / length) * self.speed
            self.y += (dy / length) * self.speed

            if nearest_dist < self.attack_range and self.cooldown <= 0:
                nearest_agent.health -= self.damage
                self.cooldown = 60
        if self.cooldown > 0:
            self.cooldown -= 1


class Food(Entity):
    def __init__(self, x: float, y: float):
        super().__init__(x, y, "food")
        self.cooked = False


class WaterSource(Entity):
    def __init__(self, x: float, y: float, quality: float = 1.0, poisoned: bool = False):
        super().__init__(x, y, "water")
        self.quality = quality
        self.poisoned = poisoned


class Stone(Entity):
    def __init__(self, x: float, y: float):
        super().__init__(x, y, "stone")


class Wood(Entity):
    def __init__(self, x: float, y: float):
        super().__init__(x, y, "wood")


class Vine(Entity):
    def __init__(self, x: float, y: float):
        super().__init__(x, y, "vine")