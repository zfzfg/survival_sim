from __future__ import annotations

import random
from typing import List, Dict, Tuple

import numpy as np

from config import (
    WORLD_WIDTH,
    WORLD_HEIGHT,
    TILE_SIZE,
    NUM_AGENTS,
    FOOD_SPAWN_COUNT,
    WATER_SPAWN_COUNT,
    STONE_SPAWN_COUNT,
    WOOD_SPAWN_COUNT,
    PREY_COUNT,
    PREDATOR_COUNT,
    RESPAWN_TIME,
    AGENT_SPEED,
    AGENT_VISION_RANGE,
)
from entities import Agent, Prey, Predator, Food, WaterSource, Stone, Wood, Vine
from crafting_system import WEAPONS


class SurvivalWorld:
    def __init__(self):
        self.agents: List[Agent] = []
        self.prey: List[Prey] = []
        self.predators: List[Predator] = []
        self.resources: Dict[str, List] = {
            'food': [],
            'water': [],
            'stone': [],
            'wood': [],
            'vine': [],
        }
        self.fires: List[Dict] = []
        self.time_step: int = 0

        # Initialize agents
        for i in range(NUM_AGENTS):
            self.agents.append(
                Agent(
                    random.uniform(0, WORLD_WIDTH),
                    random.uniform(0, WORLD_HEIGHT),
                    i,
                )
            )

        self.spawn_resources()
        self.spawn_animals()

    def spawn_resources(self) -> None:
        self.resources['food'] = [
            Food(random.uniform(0, WORLD_WIDTH), random.uniform(0, WORLD_HEIGHT))
            for _ in range(FOOD_SPAWN_COUNT)
        ]
        self.resources['water'] = [
            WaterSource(
                random.uniform(0, WORLD_WIDTH),
                random.uniform(0, WORLD_HEIGHT),
                quality=random.uniform(0.5, 1.0),
                poisoned=random.random() < 0.2,
            )
            for _ in range(WATER_SPAWN_COUNT)
        ]
        self.resources['stone'] = [
            Stone(random.uniform(0, WORLD_WIDTH), random.uniform(0, WORLD_HEIGHT))
            for _ in range(STONE_SPAWN_COUNT)
        ]
        self.resources['wood'] = [
            Wood(random.uniform(0, WORLD_WIDTH), random.uniform(0, WORLD_HEIGHT))
            for _ in range(WOOD_SPAWN_COUNT)
        ]
        # Vine rarer
        self.resources['vine'] = [
            Vine(random.uniform(0, WORLD_WIDTH), random.uniform(0, WORLD_HEIGHT))
            for _ in range(max(1, int(WOOD_SPAWN_COUNT * 0.1)))
        ]

    def spawn_animals(self) -> None:
        self.prey = [
            Prey(random.uniform(0, WORLD_WIDTH), random.uniform(0, WORLD_HEIGHT))
            for _ in range(PREY_COUNT)
        ]
        self.predators = [
            Predator(random.uniform(0, WORLD_WIDTH), random.uniform(0, WORLD_HEIGHT))
            for _ in range(PREDATOR_COUNT)
        ]

    def update(self) -> None:
        self.time_step += 1

        for a in self.agents:
            if a.alive:
                a.update(self)

        for p in self.prey:
            if p.alive:
                p.update(self)

        for pr in self.predators:
            if pr.alive:
                pr.update(self)

        # keep agents in bounds
        for a in self.agents:
            a.x = min(max(0, a.x), WORLD_WIDTH)
            a.y = min(max(0, a.y), WORLD_HEIGHT)

        # Simple respawn logic for resources
        if self.time_step % RESPAWN_TIME == 0:
            self.spawn_resources()

        # Update fires lifetimes
        for f in list(self.fires):
            f['lifetime'] -= 1
            if f['lifetime'] <= 0:
                self.fires.remove(f)

        # Remove collected resources
        for key in list(self.resources.keys()):
            self.resources[key] = [r for r in self.resources[key] if r.alive]

    def _nearest(self, agent_pos: Tuple[float, float], items: List, count: int) -> List:
        return sorted(items, key=lambda e: (e.x - agent_pos[0]) ** 2 + (e.y - agent_pos[1]) ** 2)[:count]

    def get_observations(self, agent: Agent) -> np.ndarray:
        # Build 70-dim observation vector
        ax, ay = agent.x, agent.y

        def rel_norm(ex: float, ey: float) -> Tuple[float, float]:
            # normalize to [-1, 1] based on world size
            rx = (ex - ax) / (WORLD_WIDTH / 2)
            ry = (ey - ay) / (WORLD_HEIGHT / 2)
            return float(np.clip(rx, -1, 1)), float(np.clip(ry, -1, 1))

        def dist_norm(ex: float, ey: float) -> float:
            d = np.hypot(ex - ax, ey - ay)
            return float(np.clip(d / AGENT_VISION_RANGE, 0, 1))

        vec: List[float] = []

        # Status 5
        vec.extend([
            agent.hunger / 100.0,
            agent.thirst / 100.0,
            agent.health / 100.0,
            0.0 if agent.equipped_weapon == 'bare_hands' else 1.0,
            1.0 if agent.inventory.get('fire', 0) > 0 else 0.0,
        ])

        # Prey 5 * 3
        for p in self._nearest((ax, ay), self.prey, 5):
            rx, ry = rel_norm(p.x, p.y)
            vec.extend([rx, ry, dist_norm(p.x, p.y)])
        while len(vec) < 5 + 15:
            vec.extend([0.0, 0.0, 0.0])

        # Predators 3 * 3
        for pr in self._nearest((ax, ay), self.predators, 3):
            rx, ry = rel_norm(pr.x, pr.y)
            vec.extend([rx, ry, dist_norm(pr.x, pr.y)])
        while len(vec) < 5 + 15 + 9:
            vec.extend([0.0, 0.0, 0.0])

        # Food 3 * 2
        for f in self._nearest((ax, ay), self.resources['food'], 3):
            rx, ry = rel_norm(f.x, f.y)
            vec.extend([rx, ry])
        while len(vec) < 5 + 15 + 9 + 6:
            vec.extend([0.0, 0.0])

        # Water 3 * 3 (rel x,y, quality)
        for w in self._nearest((ax, ay), self.resources['water'], 3):
            rx, ry = rel_norm(w.x, w.y)
            vec.extend([rx, ry, float(np.clip(w.quality, 0.0, 1.0))])
        while len(vec) < 5 + 15 + 9 + 6 + 9:
            vec.extend([0.0, 0.0, 0.0])

        # Stones 5 * 2
        for s in self._nearest((ax, ay), self.resources['stone'], 5):
            rx, ry = rel_norm(s.x, s.y)
            vec.extend([rx, ry])
        while len(vec) < 5 + 15 + 9 + 6 + 9 + 10:
            vec.extend([0.0, 0.0])

        # Woods 5 * 2
        for wd in self._nearest((ax, ay), self.resources['wood'], 5):
            rx, ry = rel_norm(wd.x, wd.y)
            vec.extend([rx, ry])
        while len(vec) < 5 + 15 + 9 + 6 + 9 + 10 + 10:
            vec.extend([0.0, 0.0])

        # Other agents 2 * 3
        others = [o for o in self.agents if o is not agent and o.alive]
        for o in self._nearest((ax, ay), others, 2):
            rx, ry = rel_norm(o.x, o.y)
            vec.extend([rx, ry, o.health / 100.0])
        while len(vec) < 70:
            # pad remaining
            vec.extend([0.0, 0.0, 0.0])

        return np.array(vec[:70], dtype=np.float32)

    def apply_action(self, agent: Agent, action_id: int) -> Dict:
        """Apply a discrete action to the agent and return an event dict.
        returns: { 'type': <str>, 'result': { ... } }
        """
        # 0-7 movement
        directions = [
            (1, 0), (-1, 0), (0, 1), (0, -1),
            (1, 1), (1, -1), (-1, 1), (-1, -1),
        ]

        if 0 <= action_id <= 7:
            dx, dy = directions[action_id]
            agent.x += dx * AGENT_SPEED
            agent.y += dy * AGENT_SPEED
            return {"type": "move", "result": {}}

        # pickup: nearest resource within radius
        if action_id == 8:
            radius = TILE_SIZE * 1.5
            best = None
            best_key = None
            best_dist = float("inf")
            for key, items in self.resources.items():
                for it in items:
                    d = np.hypot(it.x - agent.x, it.y - agent.y)
                    if d < best_dist and d <= radius:
                        best = it
                        best_key = key
                        best_dist = d
            if best is not None:
                ok = agent.pickup_item(best)
                return {"type": "pickup", "result": {"success": ok, "item": best_key}}
            return {"type": "pickup", "result": {"success": False}}

        # attack: nearest predator or prey in weapon range
        if action_id == 9:
            weapon = WEAPONS.get(agent.equipped_weapon, WEAPONS['bare_hands'])
            rng = weapon['range']
            target = None
            target_kind = None
            best_d = float("inf")
            for lst, kind in [(self.predators, 'predator'), (self.prey, 'prey')]:
                for t in lst:
                    d = np.hypot(t.x - agent.x, t.y - agent.y)
                    if d < best_d and d <= rng:
                        best_d = d
                        target = t
                        target_kind = kind
            if target is not None:
                target.alive = False
                if target_kind == 'predator':
                    return {"type": "killed_predator", "result": {}}
                else:
                    # add food to inventory when prey killed
                    agent.inventory['food'] = agent.inventory.get('food', 0) + 1
                    return {"type": "killed_prey", "result": {}}
            return {"type": "attack", "result": {"success": False}}

        # eat
        if action_id == 10:
            cooked_available = agent.inventory.get('food_cooked', 0) > 0
            raw_available = agent.inventory.get('food', 0) > 0
            if cooked_available:
                agent.inventory['food_cooked'] -= 1
                agent.hunger = min(100.0, agent.hunger + 30)
                return {"type": "ate_food", "result": {"cooked": True}}
            if raw_available:
                agent.inventory['food'] -= 1
                agent.hunger = min(100.0, agent.hunger + 15)
                return {"type": "ate_food", "result": {"cooked": False}}
            return {"type": "ate_food", "result": {"success": False}}

        # drink: nearest water source within radius
        if action_id == 11:
            radius = TILE_SIZE * 2
            nearest = None
            best_d = float("inf")
            for w in self.resources['water']:
                d = np.hypot(w.x - agent.x, w.y - agent.y)
                if d < best_d and d <= radius:
                    nearest = w
                    best_d = d
            if nearest is not None:
                agent.drink(nearest)
                return {"type": "drank_water", "result": {"poisoned": nearest.poisoned}}
            return {"type": "drank_water", "result": {"success": False}}

        # craft fire/spear/bow/knife
        if action_id in (12, 13, 14, 15):
            name_map = {12: 'fire', 13: 'spear', 14: 'bow', 15: 'knife'}
            name = name_map[action_id]
            ok, msg = agent.craft(name)
            if ok and name == 'fire':
                self.fires.append({'x': agent.x, 'y': agent.y, 'lifetime': 500})
            return {"type": "crafted_item", "result": {"success": ok, "item": name}}

        # equip best weapon available
        if action_id == 16:
            for candidate in ('spear', 'knife', 'bow'):
                if agent.inventory.get(candidate, 0) > 0:
                    agent.equip_weapon(candidate)
                    return {"type": "equip_weapon", "result": {"weapon": candidate}}
            agent.equip_weapon('bare_hands')
            return {"type": "equip_weapon", "result": {"weapon": 'bare_hands'}}

        # cook food if near a fire and has raw food
        if action_id == 17:
            if agent.inventory.get('food', 0) > 0:
                near_fire = any(np.hypot(f['x'] - agent.x, f['y'] - agent.y) <= 50 for f in self.fires)
                if near_fire:
                    agent.inventory['food'] -= 1
                    agent.inventory['food_cooked'] = agent.inventory.get('food_cooked', 0) + 1
                    return {"type": "cook_food", "result": {"success": True}}
            return {"type": "cook_food", "result": {"success": False}}

        # idle
        return {"type": "idle", "result": {}}