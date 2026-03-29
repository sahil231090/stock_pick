"""
main.py — entry point.

Run locally (desktop):
    python main.py

Run via pygbag (web):
    pip install pygbag
    pygbag .          (from inside the brownian_options/ folder)
    then open http://localhost:8000
    
    
    
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pygame-ce",
# ]
# ///

"""
import asyncio
import sys
import pygame

from constants import WIDTH, HEIGHT, FPS, BOT_PAD, PATH_C
from game import Game
from renderer import (
    draw_axes, draw_price_path, draw_boxes_on_chart, draw_result_boxes,
    draw_hud_top, draw_hint, draw_panel,
)

BG = (14, 14, 20)


def handle_events(game: Game, ui_rects: dict) -> bool:
    """
    Process all pygame events for one frame.
    Returns False if the app should quit, True otherwise.
    """
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                return False
            if event.key == pygame.K_SPACE:
                game.release()
            if event.key == pygame.K_RETURN:
                game.next_round()

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            shift  = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)

            if game.state == "betting":
                for i, b in enumerate(game.boxes):
                    if "_minus_r" in b and b["_minus_r"].collidepoint(mx, my):
                        game.sell(i)
                    elif "_plus_r" in b and b["_plus_r"].collidepoint(mx, my):
                        game.buy(i)
                    elif "_chart_r" in b and b["_chart_r"].collidepoint(mx, my):
                        game.sell(i) if shift else game.buy(i)
                if "go" in ui_rects and ui_rects["go"].collidepoint(mx, my):
                    game.release()

            if game.state == "done":
                if "next" in ui_rects and ui_rects["next"].collidepoint(mx, my):
                    game.next_round()

    return True


def render(screen: pygame.Surface, game: Game, fonts: dict, ui_rects: dict) -> None:
    """Draw one complete frame."""
    screen.fill(BG)
    off = -game.slide_offset if game.state == "sliding" else 0

    draw_axes(screen, game.p_min, game.p_max, fonts["sm"], offset_px=off)
    draw_hud_top(screen, fonts["sm"])

    if game.state in ("betting", "revealing", "done", "sliding"):
        draw_boxes_on_chart(screen, game.boxes, game.p_min, game.p_max, offset_px=off)

    if game.state in ("revealing", "done", "sliding"):
        rev      = game.second_half[:game.revealed_step + 1]
        combined = game.first_half + rev[1:]
        draw_price_path(screen, combined, game.p_min, game.p_max, PATH_C, offset_px=off)
        if game.state in ("done", "sliding"):
            draw_result_boxes(screen, game.boxes, game.second_half[-1],
                              game.p_min, game.p_max, offset_px=off)
    else:
        visible = game.first_half[:game.anim_step + 1]
        draw_price_path(screen, visible, game.p_min, game.p_max, PATH_C, offset_px=off)

    ui_rects.clear()
    if game.state != "sliding":
        draw_panel(screen, game.boxes, game.cash, game.round_n,
                   fonts["big"], fonts["med"], fonts["sm"],
                   game.state, ui_rects)

    draw_hint(screen, fonts["sm"], game.state, BOT_PAD)
    pygame.display.flip()


async def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Brownian Options")
    clock  = pygame.time.Clock()

    fonts = {
        "big": pygame.font.SysFont("monospace", 26, bold=True),
        "med": pygame.font.SysFont("monospace", 17, bold=True),
        "sm":  pygame.font.SysFont("monospace", 13),
    }

    game     = Game()
    ui_rects = {}

    running = True
    while running:
        running = handle_events(game, ui_rects)
        game.update()
        render(screen, game, fonts, ui_rects)
        clock.tick(FPS)
        await asyncio.sleep(0)   # yield control — required by pygbag


if __name__ == "__main__":
    asyncio.run(main())
