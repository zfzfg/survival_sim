from __future__ import annotations

from typing import List, Tuple, Optional

import numpy as np
import gymnasium as gym
from gymnasium import spaces

from environment import SurvivalWorld
from config import NUM_AGENTS, AGENT_VISION_RANGE, TILE_SIZE
import random


class MultiAgentWrapper(gym.Env):
    """Gymnasium-kompatibler Wrapper für die SurvivalWorld.

    Hinweis: Dies ist ein vereinfachtes Skelett. Für echtes Multi-Agent-Training
    mit SB3 müsste ein geeignetes Wrapper/Policy-Setup verwendet werden.
    """

    metadata = {"render_modes": ["human"], "render_fps": 30}

    def __init__(self):
        super().__init__()
        self.world = SurvivalWorld()

        # Beobachtungs- und Aktionsräume (Platzhalter)
        self.observation_space = spaces.Box(low=-1, high=1, shape=(70,), dtype=np.float32)
        self.action_space = spaces.Discrete(19)

    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self.world = SurvivalWorld()
        obs = [self.world.get_observations(a) for a in self.world.agents]
        info = {}
        return obs, info

    def step(self, actions: List[int]) -> Tuple[List[np.ndarray], List[float], List[bool], List[bool], List[dict]]:
        events = []
        for i, act in enumerate(actions):
            ag = self.world.agents[i]
            events.append(self.world.apply_action(ag, int(act)))

        self.world.update()

        obs = [self.world.get_observations(a) for a in self.world.agents]
        rewards = [calculate_reward(self.world.agents[i], events[i]['type'], events[i].get('result', {})) for i in range(NUM_AGENTS)]
        terminated = [not a.alive for a in self.world.agents]
        truncated = [False for _ in range(NUM_AGENTS)]
        infos = events
        return obs, rewards, terminated, truncated, infos


def calculate_reward(agent, action: str, result: dict) -> float:
    reward = 0.0

    # Überlebens-Basis
    reward += 0.1

    # Bedürfnisse
    if agent.hunger < 30:
        reward -= 0.5
    if agent.thirst < 30:
        reward -= 0.8
    if agent.health < 50:
        reward -= 0.3

    # Erfolge
    if action == 'ate_food':
        if 'cooked' in result:
            reward += 15 if result['cooked'] else 8
    if action == 'drank_water':
        if 'poisoned' in result:
            reward += 12 if not result['poisoned'] else -25
    if action == 'crafted_item':
        if result.get('success'):
            reward += 20
    if action == 'killed_prey':
        reward += 25
    if action == 'killed_predator':
        reward += 50

    # Tod
    if agent.health <= 0:
        reward -= 200

    return reward


# ---------------------------
# Regelbasierte Agenten-Logik
# ---------------------------

def _dir_to_action(dx: float, dy: float) -> int:
    """Mappt einen Richtungsvektor auf eine der 8 Bewegungsaktionen (0-7)."""
    sx = 0 if abs(dx) < 1e-6 else (1 if dx > 0 else -1)
    sy = 0 if abs(dy) < 1e-6 else (1 if dy > 0 else -1)
    mapping = {
        (1, 0): 0,
        (-1, 0): 1,
        (0, 1): 2,
        (0, -1): 3,
        (1, 1): 4,
        (1, -1): 5,
        (-1, 1): 6,
        (-1, -1): 7,
    }
    return mapping.get((sx, sy), 0)


def _nearest_entity(agent, entities: List) -> Optional:
    best = None
    best_d = float("inf")
    for e in entities:
        d = np.hypot(e.x - agent.x, e.y - agent.y)
        if d < best_d:
            best_d = d
            best = e
    return best


def choose_rule_based_action(agent, world: SurvivalWorld) -> int:
    """Einfache Heuristik:
    - Fliehe vor nahen Predatoren
    - Trinke bei Durst, iss bei Hunger
    - Sammle nahe Ressourcen
    - Koche, wenn Feuer in der Nähe und rohes Essen vorhanden
    - Rüste Waffe aus, falls verfügbar
    - Sonst: bewege dich in Richtung nächster nützlicher Ressource
    """

    # 1) Gefahr vermeiden
    pred = _nearest_entity(agent, world.predators)
    if pred is not None:
        d = np.hypot(pred.x - agent.x, pred.y - agent.y)
        if d <= AGENT_VISION_RANGE * 0.8:
            # bewege dich weg vom Predator
            return _dir_to_action(agent.x - pred.x, agent.y - pred.y)

    # 2) Durst stillen
    if agent.thirst < 60:
        water = _nearest_entity(agent, world.resources['water'])
        if water is not None:
            d = np.hypot(water.x - agent.x, water.y - agent.y)
            if d <= TILE_SIZE * 2:
                return 11  # drink
            return _dir_to_action(water.x - agent.x, water.y - agent.y)

    # 3) Hunger stillen
    if agent.hunger < 50 and (agent.inventory.get('food_cooked', 0) > 0 or agent.inventory.get('food', 0) > 0):
        return 10  # eat

    if agent.hunger < 70:
        food = _nearest_entity(agent, world.resources['food'])
        if food is not None:
            d = np.hypot(food.x - agent.x, food.y - agent.y)
            if d <= TILE_SIZE * 1.5:
                return 8  # pickup
            return _dir_to_action(food.x - agent.x, food.y - agent.y)

    # 4) Kochen wenn möglich
    if agent.inventory.get('food', 0) > 0:
        near_fire = any(np.hypot(f['x'] - agent.x, f['y'] - agent.y) <= 50 for f in world.fires)
        if near_fire:
            return 17  # cook

    # 5) Waffe ausrüsten
    if agent.equipped_weapon == 'bare_hands' and any(agent.inventory.get(w, 0) > 0 for w in ('spear', 'knife', 'bow')):
        return 16

    # 6) Sammle Holz/Stein
    targets = world.resources['wood'] + world.resources['stone']
    target = _nearest_entity(agent, targets)
    if target is not None:
        d = np.hypot(target.x - agent.x, target.y - agent.y)
        if d <= TILE_SIZE * 1.5:
            return 8  # pickup
        return _dir_to_action(target.x - agent.x, target.y - agent.y)

    # 7) Zufälliges Wandern
    return random.choice(list(range(0, 8)))