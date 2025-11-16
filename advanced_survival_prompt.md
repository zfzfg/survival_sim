# Coding-AI Prompt: Erweiterte Multi-Agent Überlebens-Simulation mit Pygame Visualisierung

## Projekt-Übersicht
Erstelle eine vollständige Reinforcement Learning Umgebung für multiple KI-Agenten mit Pygame-Visualisierung, Crafting-System, Raubtieren und Überlebens-Mechaniken.

---

## Teil 1: Projekt-Setup und Abhängigkeiten

**Dateistruktur erstellen:**
```
survival_simulation/
├── main.py                 # Hauptprogramm
├── environment.py          # Spielwelt und Physik
├── entities.py            # Agent, Tiere, Ressourcen
├── ai_agent.py            # RL-Agent (PPO/DQN)
├── crafting_system.py     # Crafting und Inventar
├── renderer.py            # Pygame Visualisierung
├── config.py              # Konfigurationen
└── requirements.txt       # Dependencies
```

**requirements.txt:**
```
torch>=2.0.0
numpy>=1.24.0
pygame>=2.5.0
gymnasium>=0.29.0
stable-baselines3>=2.0.0
matplotlib>=3.7.0
```

---

## Teil 2: Konfigurationsdatei (config.py)

Erstelle eine zentrale Konfigurationsdatei mit folgenden Parametern:

```python
# Weltparameter
WORLD_WIDTH = 1200
WORLD_HEIGHT = 800
TILE_SIZE = 20

# Agent-Parameter
NUM_AGENTS = 3
AGENT_SPEED = 3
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
```

---

## Teil 3: Entity-System (entities.py)

Implementiere folgende Klassen mit vollständiger Logik:

### 3.1 Basis-Entity-Klasse
```python
class Entity:
    def __init__(self, x, y, entity_type):
        self.x = x
        self.y = y
        self.type = entity_type
        self.alive = True
        self.velocity = [0, 0]
        
    def update(self, world):
        pass
    
    def render(self, screen, camera_offset):
        pass
```

### 3.2 Agent-Klasse
- **Eigenschaften:** position, health, hunger, thirst, inventory (dict), equipped_weapon
- **Inventory-System:** max 20 Items, Stacking für gleiche Items
- **Zustandsmanagement:** Automatischer Health-Verlust bei Hunger/Durst < 20
- **Methoden:**
  - `move(direction)` - Bewegung in 8 Richtungen
  - `pickup_item(item)` - Item aufsammeln
  - `craft(recipe_name)` - Gegenstand herstellen (prüfe Inventar)
  - `equip_weapon(weapon_name)` - Waffe ausrüsten
  - `attack(target)` - Angriff mit/ohne Waffe
  - `eat(food_item)` - Nahrung konsumieren
  - `drink(water_source)` - Trinken
  - `use_fire(food_item)` - Rohes Essen kochen (requires 'fire' in inventory)

### 3.3 Prey-Klasse (Beutetiere)
- **Verhalten:** Wandern, bei Agent-Nähe fliehen
- **Eigenschaften:** nutrition_value (roh: 15, gekocht: 30), flee_speed
- **AI-Logic:**
  ```
  if agent_distance < FLEE_DISTANCE:
      flee_direction = normalize(self.pos - agent.pos)
      self.velocity = flee_direction * flee_speed
  else:
      random_wander()
  ```

### 3.4 Predator-Klasse (Raubtiere)
- **Verhalten:** Jagt nächsten Agent, greift an
- **Eigenschaften:** attack_damage, attack_cooldown
- **AI-Logic:**
  ```
  nearest_agent = find_nearest_agent()
  if distance_to_agent < VISION_RANGE:
      chase_agent()
      if distance_to_agent < ATTACK_RANGE:
          attack_agent()
  else:
      patrol_area()
  ```

### 3.5 Ressourcen-Klassen
Erstelle separate Klassen für:
- **Food (raw):** Spawn-Position, nutrition, kann aufgehoben werden
- **WaterSource:** Position, quality (0.0-1.0), poisoned (Boolean)
  - Quality-Indikatoren: Farbe (RGB), Transparenz, Partikel
  - Vergiftetes Wasser: Dunkler, trüber, schadet -20 Health
- **Stone:** Für Werkzeugbau, stapelbar
- **Wood:** Für Feuer und Werkzeuge, stapelbar
- **Vine:** Für Bogen, selten

---

## Teil 4: Crafting-System (crafting_system.py)

### 4.1 Crafting-Logik
```python
def craft_item(agent, recipe_name):
    """
    Überprüfe Inventar, entferne Materialien, gib Item zurück
    """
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
```

### 4.2 Feuer-System
- Feuer bleibt 500 Frames aktiv nach Erstellung
- Agent kann rohes Fleisch in der Nähe (distance < 50) kochen
- Gekochtes Fleisch: +30 Hunger statt +15

### 4.3 Waffen-System
Implementiere Waffen-Stats:
```python
WEAPONS = {
    'bare_hands': {'damage': 5, 'range': 20, 'cooldown': 30},
    'knife': {'damage': 12, 'range': 25, 'cooldown': 20},
    'spear': {'damage': 20, 'range': 50, 'cooldown': 40},
    'bow': {'damage': 15, 'range': 200, 'cooldown': 60, 'requires': 'arrow'}
}
```

---

## Teil 5: Umgebung (environment.py)

### 5.1 World-Klasse
```python
class SurvivalWorld:
    def __init__(self):
        self.agents = []  # Liste von Agent-Objekten
        self.prey = []
        self.predators = []
        self.resources = {'food': [], 'water': [], 'stone': [], 'wood': [], 'vine': []}
        self.fires = []  # Aktive Feuer
        self.time_step = 0
        
    def spawn_resources(self):
        # Spawne alle Ressourcen-Typen random in der Welt
        
    def update(self):
        # Update alle Entities
        # Collision Detection
        # Respawn tote Ressourcen nach RESPAWN_TIME
        # Update Fires (reduziere Brennzeit)
        
    def get_observations(self, agent):
        # Für jeden Agent: Erstelle Beobachtungs-Vektor
        # [eigener Zustand, nächste N Entities mit Typ und relative Position]
```

### 5.2 Observation Space (für RL-Agent)
Erstelle einen Vektor mit:
- Agent-Status: [hunger, thirst, health, has_weapon, has_fire] (5 Werte)
- Nächste 5 Prey: [rel_x, rel_y, distance] × 5 = 15 Werte
- Nächste 3 Predators: [rel_x, rel_y, distance] × 3 = 9 Werte
- Nächste 3 Food: [rel_x, rel_y] × 3 = 6 Werte
- Nächste 3 Water: [rel_x, rel_y, quality] × 3 = 9 Werte
- Nächste 5 Stones: [rel_x, rel_y] × 5 = 10 Werte
- Nächste 5 Woods: [rel_x, rel_y] × 5 = 10 Werte
- Andere Agents: [rel_x, rel_y, health] × 2 = 6 Werte

**Total:** 70-dimensionaler Observation Vector

### 5.3 Action Space
Definiere Aktionen (Discrete oder MultiDiscrete):
```python
ACTIONS = {
    0-7: 'move_direction',  # 8 Richtungen
    8: 'pickup',
    9: 'attack',
    10: 'eat',
    11: 'drink',
    12: 'craft_fire',
    13: 'craft_spear',
    14: 'craft_bow',
    15: 'craft_knife',
    16: 'equip_weapon',
    17: 'cook_food',
    18: 'idle'
}
```

---

## Teil 6: KI-Agent (ai_agent.py)

### 6.1 PPO-Agent mit Stable-Baselines3
```python
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv

class MultiAgentWrapper(gym.Env):
    """Wrapper für Gymnasium-Kompatibilität"""
    
    def __init__(self):
        super().__init__()
        self.world = SurvivalWorld()
        
        # Definiere Spaces
        self.observation_space = spaces.Box(
            low=-1, high=1, shape=(70,), dtype=np.float32
        )
        self.action_space = spaces.Discrete(19)
    
    def reset(self):
        # Reset Welt, return observations für alle Agents
        
    def step(self, actions):
        # actions ist Liste von Actions für jeden Agent
        # Return: observations, rewards, dones, infos
```

### 6.2 Reward-Funktion
Implementiere detaillierte Rewards:
```python
def calculate_reward(agent, action, result):
    reward = 0
    
    # Überlebens-Basis
    reward += 0.1  # Pro Zeitschritt
    
    # Bedürfnisse
    if agent.hunger < 30:
        reward -= 0.5
    if agent.thirst < 30:
        reward -= 0.8
    if agent.health < 50:
        reward -= 0.3
    
    # Erfolge
    if action == 'ate_food':
        reward += 15 if result['cooked'] else 8
    if action == 'drank_water':
        reward += 12 if not result['poisoned'] else -25
    if action == 'crafted_item':
        reward += 20
    if action == 'killed_prey':
        reward += 25
    if action == 'killed_predator':
        reward += 50
    
    # Kooperation (wenn Agent anderem Agent hilft)
    if action == 'shared_food':
        reward += 10
    
    # Tod
    if agent.health <= 0:
        reward -= 200
    
    return reward
```

---

## Teil 7: Visualisierung (renderer.py)

### 7.1 Pygame-Renderer
Erstelle vollständige Visualisierung mit:

**Kamera-System:**
- Folgt dem ersten Agent (agent[0])
- Zeigt Minimap in Ecke

**Rendering:**
- Agents: Verschiedene Farben pro Agent, Gesundheitsbalken über Kopf
- Prey: Braun, flieht mit Partikeleffekt
- Predators: Rot, Zähne-Animation
- Ressourcen:
  - Food: Grüne Beeren
  - Water: Blau (hell=sauber, dunkel=vergiftet)
  - Stone: Grau
  - Wood: Braun
  - Vine: Grün-gelb
- Feuer: Orange-gelbe Animation mit Partikeln
- Waffen: Zeige equipped weapon als Icon neben Agent

**UI-Elemente:**
```
- Oben links: Agent-Stats (Health, Hunger, Thirst)
- Oben rechts: Inventar (Icons mit Anzahl)
- Unten links: Aktuelle Action
- Unten rechts: Episode, Score, Time
- Minimap: 150x150px, zeige alle Entities als Punkte
```

### 7.2 Debug-Visualisierung
Toggle mit 'D'-Taste:
- Zeige Vision-Range als Kreis
- Zeige Observation-Vektoren als Text
- Zeige Reward in Echtzeit
- Zeige Neural Network Aktivierungen (optional)

---

## Teil 8: Hauptprogramm (main.py)

### 8.1 Training-Loop
```python
def train():
    env = DummyVecEnv([lambda: MultiAgentWrapper()])
    
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=LEARNING_RATE,
        n_steps=2048,
        batch_size=64,
        gamma=GAMMA,
        verbose=1,
        tensorboard_log="./logs/"
    )
    
    # Training mit Callbacks für Checkpoints
    model.learn(
        total_timesteps=1_000_000,
        callback=CheckpointCallback(save_freq=10000, save_path="./models/")
    )
    
    model.save("survival_agent_final")
```

### 8.2 Visualisierungs-Mode
```python
def run_with_visualization():
    env = MultiAgentWrapper()
    model = PPO.load("survival_agent_final")
    renderer = PygameRenderer(env.world)
    
    obs = env.reset()
    clock = pygame.time.Clock()
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        
        # Hole Actions von allen Agents
        actions = [model.predict(obs[i])[0] for i in range(NUM_AGENTS)]
        
        obs, rewards, dones, infos = env.step(actions)
        
        renderer.render()
        clock.tick(30)  # 30 FPS
```

---

## Teil 9: Multi-Agent Kooperation

### 9.1 Kommunikations-System
Füge zu Agent hinzu:
```python
class Agent:
    def __init__(self):
        # ...
        self.communication_range = 150
        self.shared_knowledge = []  # [resource_pos, danger_pos]
    
    def share_info(self, other_agent):
        if distance(self, other_agent) < self.communication_range:
            # Teile bekannte Ressourcen-Positionen
            other_agent.shared_knowledge.extend(self.shared_knowledge)
```

### 9.2 Kooperations-Rewards
```python
# Reward wenn Agents nah beieinander sind (Safety in numbers)
nearby_agents = count_agents_in_range(agent, 100)
reward += nearby_agents * 2

# Reward für Ressourcen-Sharing
if agent.shared_food_with_other:
    reward += 15
```

---

## Teil 10: Erweiterte Features (Optional)

### 10.1 Tag/Nacht-Zyklus
- Nacht: Dunkler, Predators aggressiver (+50% damage)
- Benötigt Feuer für Sicherheit

### 10.2 Wetter-System
- Regen: Wasserstellen füllen auf, Feuer erlischt
- Dürre: Weniger Wasser spawnt

### 10.3 Leveling-System
- Agent sammelt XP durch Überleben
- Unlocks: Schnellere Bewegung, größeres Inventar, bessere Waffen

---

## Implementierungs-Reihenfolge

1. **Phase 1:** Basis-Entities, einfache Welt ohne RL (manuell steuerbar)
2. **Phase 2:** Pygame-Visualisierung, alle Grafiken
3. **Phase 3:** Crafting-System, Feuer, Waffen
4. **Phase 4:** Prey/Predator AI (regelbasiert)
5. **Phase 5:** RL-Agent für einen Agent (Single-Agent)
6. **Phase 6:** Multi-Agent System
7. **Phase 7:** Kooperations-Mechaniken
8. **Phase 8:** Optimierung und Balancing

---

## Testing & Debugging

Erstelle Szenarien zum Testen:
```python
# Test 1: Agent lernt Feuer machen
# Test 2: Agent lernt Predator vermeiden
# Test 3: Agent lernt Prey jagen
# Test 4: Agent lernt vergiftetes Wasser erkennen
# Test 5: Multi-Agents lernen Kooperation
```

---

## Finale Hinweise

- **Performance:** Optimiere Collision Detection mit Spatial Hashing
- **Balancing:** Tune Rewards nach 1000 Episodes
- **Speichern:** Implementiere Checkpoint-System alle 10k steps
- **Logging:** Nutze TensorBoard für Training-Metriken
- **Code-Qualität:** Type Hints, Docstrings, Unit Tests

**Erwartete Dateigröße:** ~2000-3000 Zeilen Code total

**Geschätzte Entwicklungszeit:** 15-25 Stunden für vollständige Implementierung

## Projekt-Übersicht
Erstelle eine vollständige Reinforcement Learning Umgebung für multiple KI-Agenten mit Pygame-Visualisierung, Crafting-System, Raubtieren und Überlebens-Mechaniken.

---

## Teil 1: Projekt-Setup und Abhängigkeiten

**Dateistruktur erstellen:**
```
survival_simulation/
├── main.py                 # Hauptprogramm
├── environment.py          # Spielwelt und Physik
├── entities.py            # Agent, Tiere, Ressourcen
├── ai_agent.py            # RL-Agent (PPO/DQN)
├── crafting_system.py     # Crafting und Inventar
├── renderer.py            # Pygame Visualisierung
├── config.py              # Konfigurationen
└── requirements.txt       # Dependencies
```

**requirements.txt:**
```
torch>=2.0.0
numpy>=1.24.0
pygame>=2.5.0
gymnasium>=0.29.0
stable-baselines3>=2.0.0
matplotlib>=3.7.0
```

---

## Teil 2: Konfigurationsdatei (config.py)

Erstelle eine zentrale Konfigurationsdatei mit folgenden Parametern:

```python
# Weltparameter
WORLD_WIDTH = 1200
WORLD_HEIGHT = 800
TILE_SIZE = 20

# Agent-Parameter
NUM_AGENTS = 3
AGENT_SPEED = 3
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
```

---

## Teil 3: Entity-System (entities.py)

Implementiere folgende Klassen mit vollständiger Logik:

### 3.1 Basis-Entity-Klasse
```python
class Entity:
    def __init__(self, x, y, entity_type):
        self.x = x
        self.y = y
        self.type = entity_type
        self.alive = True
        self.velocity = [0, 0]
        
    def update(self, world):
        pass
    
    def render(self, screen, camera_offset):
        pass
```

### 3.2 Agent-Klasse
- **Eigenschaften:** position, health, hunger, thirst, inventory (dict), equipped_weapon
- **Inventory-System:** max 20 Items, Stacking für gleiche Items
- **Zustandsmanagement:** Automatischer Health-Verlust bei Hunger/Durst < 20
- **Methoden:**
  - `move(direction)` - Bewegung in 8 Richtungen
  - `pickup_item(item)` - Item aufsammeln
  - `craft(recipe_name)` - Gegenstand herstellen (prüfe Inventar)
  - `equip_weapon(weapon_name)` - Waffe ausrüsten
  - `attack(target)` - Angriff mit/ohne Waffe
  - `eat(food_item)` - Nahrung konsumieren
  - `drink(water_source)` - Trinken
  - `use_fire(food_item)` - Rohes Essen kochen (requires 'fire' in inventory)

### 3.3 Prey-Klasse (Beutetiere)
- **Verhalten:** Wandern, bei Agent-Nähe fliehen
- **Eigenschaften:** nutrition_value (roh: 15, gekocht: 30), flee_speed
- **AI-Logic:**
  ```
  if agent_distance < FLEE_DISTANCE:
      flee_direction = normalize(self.pos - agent.pos)
      self.velocity = flee_direction * flee_speed
  else:
      random_wander()
  ```

### 3.4 Predator-Klasse (Raubtiere)
- **Verhalten:** Jagt nächsten Agent, greift an
- **Eigenschaften:** attack_damage, attack_cooldown
- **AI-Logic:**
  ```
  nearest_agent = find_nearest_agent()
  if distance_to_agent < VISION_RANGE:
      chase_agent()
      if distance_to_agent < ATTACK_RANGE:
          attack_agent()
  else:
      patrol_area()
  ```

### 3.5 Ressourcen-Klassen
Erstelle separate Klassen für:
- **Food (raw):** Spawn-Position, nutrition, kann aufgehoben werden
- **WaterSource:** Position, quality (0.0-1.0), poisoned (Boolean)
  - Quality-Indikatoren: Farbe (RGB), Transparenz, Partikel
  - Vergiftetes Wasser: Dunkler, trüber, schadet -20 Health
- **Stone:** Für Werkzeugbau, stapelbar
- **Wood:** Für Feuer und Werkzeuge, stapelbar
- **Vine:** Für Bogen, selten

---

## Teil 4: Crafting-System (crafting_system.py)

### 4.1 Crafting-Logik
```python
def craft_item(agent, recipe_name):
    """
    Überprüfe Inventar, entferne Materialien, gib Item zurück
    """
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
```

### 4.2 Feuer-System
- Feuer bleibt 500 Frames aktiv nach Erstellung
- Agent kann rohes Fleisch in der Nähe (distance < 50) kochen
- Gekochtes Fleisch: +30 Hunger statt +15

### 4.3 Waffen-System
Implementiere Waffen-Stats:
```python
WEAPONS = {
    'bare_hands': {'damage': 5, 'range': 20, 'cooldown': 30},
    'knife': {'damage': 12, 'range': 25, 'cooldown': 20},
    'spear': {'damage': 20, 'range': 50, 'cooldown': 40},
    'bow': {'damage': 15, 'range': 200, 'cooldown': 60, 'requires': 'arrow'}
}
```

---

## Teil 5: Umgebung (environment.py)

### 5.1 World-Klasse
```python
class SurvivalWorld:
    def __init__(self):
        self.agents = []  # Liste von Agent-Objekten
        self.prey = []
        self.predators = []
        self.resources = {'food': [], 'water': [], 'stone': [], 'wood': [], 'vine': []}
        self.fires = []  # Aktive Feuer
        self.time_step = 0
        
    def spawn_resources(self):
        # Spawne alle Ressourcen-Typen random in der Welt
        
    def update(self):
        # Update alle Entities
        # Collision Detection
        # Respawn tote Ressourcen nach RESPAWN_TIME
        # Update Fires (reduziere Brennzeit)
        
    def get_observations(self, agent):
        # Für jeden Agent: Erstelle Beobachtungs-Vektor
        # [eigener Zustand, nächste N Entities mit Typ und relative Position]
```

### 5.2 Observation Space (für RL-Agent)
Erstelle einen Vektor mit:
- Agent-Status: [hunger, thirst, health, has_weapon, has_fire] (5 Werte)
- Nächste 5 Prey: [rel_x, rel_y, distance] × 5 = 15 Werte
- Nächste 3 Predators: [rel_x, rel_y, distance] × 3 = 9 Werte
- Nächste 3 Food: [rel_x, rel_y] × 3 = 6 Werte
- Nächste 3 Water: [rel_x, rel_y, quality] × 3 = 9 Werte
- Nächste 5 Stones: [rel_x, rel_y] × 5 = 10 Werte
- Nächste 5 Woods: [rel_x, rel_y] × 5 = 10 Werte
- Andere Agents: [rel_x, rel_y, health] × 2 = 6 Werte

**Total:** 70-dimensionaler Observation Vector

### 5.3 Action Space
Definiere Aktionen (Discrete oder MultiDiscrete):
```python
ACTIONS = {
    0-7: 'move_direction',  # 8 Richtungen
    8: 'pickup',
    9: 'attack',
    10: 'eat',
    11: 'drink',
    12: 'craft_fire',
    13: 'craft_spear',
    14: 'craft_bow',
    15: 'craft_knife',
    16: 'equip_weapon',
    17: 'cook_food',
    18: 'idle'
}
```

---

## Teil 6: KI-Agent (ai_agent.py)

### 6.1 PPO-Agent mit Stable-Baselines3
```python
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv

class MultiAgentWrapper(gym.Env):
    """Wrapper für Gymnasium-Kompatibilität"""
    
    def __init__(self):
        super().__init__()
        self.world = SurvivalWorld()
        
        # Definiere Spaces
        self.observation_space = spaces.Box(
            low=-1, high=1, shape=(70,), dtype=np.float32
        )
        self.action_space = spaces.Discrete(19)
    
    def reset(self):
        # Reset Welt, return observations für alle Agents
        
    def step(self, actions):
        # actions ist Liste von Actions für jeden Agent
        # Return: observations, rewards, dones, infos
```

### 6.2 Reward-Funktion
Implementiere detaillierte Rewards:
```python
def calculate_reward(agent, action, result):
    reward = 0
    
    # Überlebens-Basis
    reward += 0.1  # Pro Zeitschritt
    
    # Bedürfnisse
    if agent.hunger < 30:
        reward -= 0.5
    if agent.thirst < 30:
        reward -= 0.8
    if agent.health < 50:
        reward -= 0.3
    
    # Erfolge
    if action == 'ate_food':
        reward += 15 if result['cooked'] else 8
    if action == 'drank_water':
        reward += 12 if not result['poisoned'] else -25
    if action == 'crafted_item':
        reward += 20
    if action == 'killed_prey':
        reward += 25
    if action == 'killed_predator':
        reward += 50
    
    # Kooperation (wenn Agent anderem Agent hilft)
    if action == 'shared_food':
        reward += 10
    
    # Tod
    if agent.health <= 0:
        reward -= 200
    
    return reward
```

---

## Teil 7: Visualisierung (renderer.py)

### 7.1 Pygame-Renderer
Erstelle vollständige Visualisierung mit:

**Kamera-System:**
- Folgt dem ersten Agent (agent[0])
- Zeigt Minimap in Ecke

**Rendering:**
- Agents: Verschiedene Farben pro Agent, Gesundheitsbalken über Kopf
- Prey: Braun, flieht mit Partikeleffekt
- Predators: Rot, Zähne-Animation
- Ressourcen:
  - Food: Grüne Beeren
  - Water: Blau (hell=sauber, dunkel=vergiftet)
  - Stone: Grau
  - Wood: Braun
  - Vine: Grün-gelb
- Feuer: Orange-gelbe Animation mit Partikeln
- Waffen: Zeige equipped weapon als Icon neben Agent

**UI-Elemente:**
```
- Oben links: Agent-Stats (Health, Hunger, Thirst)
- Oben rechts: Inventar (Icons mit Anzahl)
- Unten links: Aktuelle Action
- Unten rechts: Episode, Score, Time
- Minimap: 150x150px, zeige alle Entities als Punkte
```

### 7.2 Debug-Visualisierung
Toggle mit 'D'-Taste:
- Zeige Vision-Range als Kreis
- Zeige Observation-Vektoren als Text
- Zeige Reward in Echtzeit
- Zeige Neural Network Aktivierungen (optional)

---

## Teil 8: Hauptprogramm (main.py)

### 8.1 Training-Loop
```python
def train():
    env = DummyVecEnv([lambda: MultiAgentWrapper()])
    
    model = PPO(
        "MlpPolicy",
        env,
        learning_rate=LEARNING_RATE,
        n_steps=2048,
        batch_size=64,
        gamma=GAMMA,
        verbose=1,
        tensorboard_log="./logs/"
    )
    
    # Training mit Callbacks für Checkpoints
    model.learn(
        total_timesteps=1_000_000,
        callback=CheckpointCallback(save_freq=10000, save_path="./models/")
    )
    
    model.save("survival_agent_final")
```

### 8.2 Visualisierungs-Mode
```python
def run_with_visualization():
    env = MultiAgentWrapper()
    model = PPO.load("survival_agent_final")
    renderer = PygameRenderer(env.world)
    
    obs = env.reset()
    clock = pygame.time.Clock()
    
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        
        # Hole Actions von allen Agents
        actions = [model.predict(obs[i])[0] for i in range(NUM_AGENTS)]
        
        obs, rewards, dones, infos = env.step(actions)
        
        renderer.render()
        clock.tick(30)  # 30 FPS
```

---

## Teil 9: Multi-Agent Kooperation

### 9.1 Kommunikations-System
Füge zu Agent hinzu:
```python
class Agent:
    def __init__(self):
        # ...
        self.communication_range = 150
        self.shared_knowledge = []  # [resource_pos, danger_pos]
    
    def share_info(self, other_agent):
        if distance(self, other_agent) < self.communication_range:
            # Teile bekannte Ressourcen-Positionen
            other_agent.shared_knowledge.extend(self.shared_knowledge)
```

### 9.2 Kooperations-Rewards
```python
# Reward wenn Agents nah beieinander sind (Safety in numbers)
nearby_agents = count_agents_in_range(agent, 100)
reward += nearby_agents * 2

# Reward für Ressourcen-Sharing
if agent.shared_food_with_other:
    reward += 15
```

---

## Teil 10: Erweiterte Features (Optional)

### 10.1 Tag/Nacht-Zyklus
- Nacht: Dunkler, Predators aggressiver (+50% damage)
- Benötigt Feuer für Sicherheit

### 10.2 Wetter-System
- Regen: Wasserstellen füllen auf, Feuer erlischt
- Dürre: Weniger Wasser spawnt

### 10.3 Leveling-System
- Agent sammelt XP durch Überleben
- Unlocks: Schnellere Bewegung, größeres Inventar, bessere Waffen

---

## Implementierungs-Reihenfolge

1. **Phase 1:** Basis-Entities, einfache Welt ohne RL (manuell steuerbar)
2. **Phase 2:** Pygame-Visualisierung, alle Grafiken
3. **Phase 3:** Crafting-System, Feuer, Waffen
4. **Phase 4:** Prey/Predator AI (regelbasiert)
5. **Phase 5:** RL-Agent für einen Agent (Single-Agent)
6. **Phase 6:** Multi-Agent System
7. **Phase 7:** Kooperations-Mechaniken
8. **Phase 8:** Optimierung und Balancing

---

## Testing & Debugging

Erstelle Szenarien zum Testen:
```python
# Test 1: Agent lernt Feuer machen
# Test 2: Agent lernt Predator vermeiden
# Test 3: Agent lernt Prey jagen
# Test 4: Agent lernt vergiftetes Wasser erkennen
# Test 5: Multi-Agents lernen Kooperation
```

---

## Finale Hinweise

- **Performance:** Optimiere Collision Detection mit Spatial Hashing
- **Balancing:** Tune Rewards nach 1000 Episodes
- **Speichern:** Implementiere Checkpoint-System alle 10k steps
- **Logging:** Nutze TensorBoard für Training-Metriken
- **Code-Qualität:** Type Hints, Docstrings, Unit Tests

**Erwartete Dateigröße:** ~2000-3000 Zeilen Code total

**Geschätzte Entwicklungszeit:** 15-25 Stunden für vollständige Implementierung