from __future__ import annotations

from typing import Tuple

try:
    import pygame
except Exception:
    pygame = None

from config import WORLD_WIDTH, WORLD_HEIGHT


class PygameRenderer:
    def __init__(self, world):
        self.world = world
        if pygame:
            pygame.init()
            self.screen = pygame.display.set_mode((WORLD_WIDTH, WORLD_HEIGHT))
            pygame.display.set_caption("Survival Simulation")
            self.font = pygame.font.SysFont("Arial", 14)
        else:
            self.screen = None
            self.font = None

    def render(self) -> None:
        if not pygame or not self.screen:
            return

        self.screen.fill((20, 20, 20))

        # Draw agents
        for i, a in enumerate(self.world.agents):
            color = (50 + i * 50, 150, 220)
            pygame.draw.circle(self.screen, color, (int(a.x), int(a.y)), 10)
            # health bar (proportional)
            bar_w = 30
            filled = int(bar_w * max(0.0, min(1.0, a.health / 100.0)))
            pygame.draw.rect(self.screen, (40, 40, 40), (int(a.x) - bar_w // 2, int(a.y) - 18, bar_w, 5))
            pygame.draw.rect(self.screen, (200, 50, 50), (int(a.x) - bar_w // 2, int(a.y) - 18, filled, 5))
            # agent id text
            if self.font:
                txt = self.font.render(f"A{i}", True, (220, 220, 220))
                self.screen.blit(txt, (int(a.x) + 12, int(a.y) - 8))
        
        # Draw prey
        for p in self.world.prey:
            pygame.draw.circle(self.screen, (150, 100, 50), (int(p.x), int(p.y)), 6)

        # Draw predators
        for pr in self.world.predators:
            pygame.draw.circle(self.screen, (200, 50, 50), (int(pr.x), int(pr.y)), 7)

        # Draw resources
        for f in self.world.resources['food']:
            pygame.draw.circle(self.screen, (50, 200, 80), (int(f.x), int(f.y)), 4)
        for w in self.world.resources['water']:
            color = (50, 120, 220) if not w.poisoned else (30, 60, 120)
            pygame.draw.circle(self.screen, color, (int(w.x), int(w.y)), 6)
        for s in self.world.resources['stone']:
            pygame.draw.rect(self.screen, (120, 120, 120), (int(s.x)-3, int(s.y)-3, 6, 6))
        for wd in self.world.resources['wood']:
            pygame.draw.rect(self.screen, (160, 110, 60), (int(wd.x)-3, int(wd.y)-3, 6, 6))
        for v in self.world.resources['vine']:
            pygame.draw.rect(self.screen, (170, 180, 60), (int(v.x)-2, int(v.y)-2, 4, 4))

        # overlay: timestep
        if self.font:
            ttxt = self.font.render(f"t={self.world.time_step}", True, (220, 220, 220))
            self.screen.blit(ttxt, (10, 10))

        pygame.display.flip()