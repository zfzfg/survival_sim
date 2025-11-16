WORLD_WIDTH = 1200
WORLD_HEIGHT = 800
TILE_SIZE = 20

# Agent-Parameter
NUM_AGENTS = 3
AGENT_SPEED = 6
AGENT_VISION_RANGE = 150
MAX_HEALTH = 100
MAX_HUNGER = 100
MAX_THIRST = 100
HUNGER_DECAY = 0.3
THIRST_DECAY = 0.5

# Ressourcen-Spawning
FOOD_SPAWN_COUNT = 15
WATER_SPAWN_COUNT = 8
STONE_SPAWN_COUNT = 20
WOOD_SPAWN_COUNT = 25
RESPAWN_TIME = 300  # Frames

# Tiere
PREY_COUNT = 10
PREY_SPEED = 2.5
PREY_FLEE_DISTANCE = 100
PREDATOR_COUNT = 3
PREDATOR_SPEED = 2.0
PREDATOR_ATTACK_RANGE = 30
PREDATOR_DAMAGE = 15

# Crafting Rezepte
RECIPES = {
    'fire': {'wood': 3, 'stone': 2},
    'spear': {'wood': 2, 'stone': 1},
    'bow': {'wood': 3, 'vine': 2},
    'arrow': {'wood': 1, 'stone': 1},
    'knife': {'wood': 1, 'stone': 2}
}

# RL Training
LEARNING_RATE = 0.0003
GAMMA = 0.99
EPISODES = 10000
MAX_STEPS_PER_EPISODE = 5000