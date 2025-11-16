from __future__ import annotations

import argparse

from ai_agent import MultiAgentWrapper, choose_rule_based_action
from config import LEARNING_RATE, GAMMA, NUM_AGENTS
from renderer import PygameRenderer


def train() -> None:
    """Trainings-Skelett: Hier würde SB3 initialisiert und trainiert werden."""
    # Platzhalter, da SB3 und echte Multi-Agent-Policy Setup komplexer ist.
    print("Trainings-Setup ist noch nicht implementiert.")


def run_with_visualization() -> None:
    """Startet die Welt und rendert mit Pygame (Platzhalter)."""
    try:
        import pygame
    except Exception:
        pygame = None

    env = MultiAgentWrapper()
    renderer = PygameRenderer(env.world)

    if not pygame:
        print("Pygame ist nicht installiert. Visualisierung übersprungen.")
        return

    clock = pygame.time.Clock()
    running = True
    obs, _info = env.reset()
    step_count = 0

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # Regelbasierte Aktionen für jeden Agent
        actions = [choose_rule_based_action(a, env.world) for a in env.world.agents]
        obs, rewards, terminated, truncated, infos = env.step(actions)
        step_count += 1
        if step_count % 30 == 0:
            a0 = env.world.agents[0]
            print(f"step {step_count}: actions={actions}, agent0=({a0.x:.1f},{a0.y:.1f}), hunger={a0.hunger:.1f}, thirst={a0.thirst:.1f}")
        renderer.render()
        clock.tick(30)


def main() -> None:
    parser = argparse.ArgumentParser(description="Survival Simulation")
    parser.add_argument("mode", choices=["train", "viz"], help="train oder viz")
    args = parser.parse_args()

    if args.mode == "train":
        train()
    else:
        run_with_visualization()


if __name__ == "__main__":
    main()