"""
renderer.py — all pygame drawing; no game-state mutation.
"""
import pygame

from constants import (
    WIDTH, HEIGHT, TOP_PAD, BOT_PAD, LEFT_PAD, CHART_W,
    STEPS_HALF, STEPS_FULL, NUM_BOXES, PANEL_W,
    BG, GRID_C, AXIS_C, PATH_C, BOX_COLS,
    WHITE, DIM, GOOD, BAD, GOLD, PANEL_BG, PANEL_BOR,
)


# ── Coordinate helpers ────────────────────────────────────────────────────────

def price_y(price: float, p_min: float, p_max: float) -> int:
    """Map a price value to a canvas Y pixel."""
    chart_h = HEIGHT - TOP_PAD - BOT_PAD
    frac    = (price - p_min) / (p_max - p_min)
    return int(TOP_PAD + chart_h * (1.0 - frac))


def step_x(step: int, total_steps: int, offset_px: int = 0) -> int:
    """Map a time-step index to a canvas X pixel."""
    frac = step / (total_steps - 1)
    return int(LEFT_PAD + frac * CHART_W + offset_px)


# ── Chart elements ────────────────────────────────────────────────────────────

def draw_axes(surf: pygame.Surface, p_min: float, p_max: float,
              font_sm: pygame.font.Font, offset_px: int = 0) -> None:
    chart_h = HEIGHT - TOP_PAD - BOT_PAD
    n_lines = 6
    for i in range(n_lines + 1):
        frac = i / n_lines
        p    = p_min + frac * (p_max - p_min)
        y    = int(TOP_PAD + chart_h * (1.0 - frac))
        x0   = LEFT_PAD + offset_px
        x1   = LEFT_PAD + CHART_W + offset_px
        pygame.draw.line(surf, GRID_C, (x0, y), (x1, y), 1)
        lbl = font_sm.render(f"${p:.1f}", True, DIM)
        surf.blit(lbl, (offset_px + 2, y - 8))

    mid_x = step_x(STEPS_HALF, STEPS_FULL, offset_px)
    pygame.draw.line(surf, AXIS_C, (mid_x, TOP_PAD), (mid_x, HEIGHT - BOT_PAD), 1)


def draw_price_path(surf: pygame.Surface, prices: list, p_min: float, p_max: float,
                    color: tuple, offset_px: int = 0, width: int = 2) -> None:
    pts = [(step_x(i, STEPS_FULL, offset_px), price_y(p, p_min, p_max))
           for i, p in enumerate(prices)]
    if len(pts) >= 2:
        pygame.draw.lines(surf, color, False, pts, width)
    if pts:
        pygame.draw.circle(surf, color, pts[-1], 5)


def draw_boxes_on_chart(surf: pygame.Surface, boxes: list,
                        p_min: float, p_max: float, offset_px: int = 0) -> None:
    """Draw semi-transparent option bands and cache screen rects for clicking."""
    x0 = step_x(STEPS_HALF,    STEPS_FULL, offset_px)
    x1 = step_x(STEPS_FULL - 1, STEPS_FULL, offset_px)
    w  = max(1, x1 - x0)
    overlay = pygame.Surface((w, HEIGHT), pygame.SRCALPHA)

    for i, b in enumerate(boxes):
        y_top = price_y(b["hi"], p_min, p_max)
        y_bot = price_y(b["lo"], p_min, p_max)
        col   = BOX_COLS[i]
        alpha = min(160, 55 + b["owned"] * 20)
        pygame.draw.rect(overlay, (*col, alpha),  (0, y_top, w, y_bot - y_top))
        pygame.draw.rect(overlay, (*col, 200),    (0, y_top, w, y_bot - y_top), 1)
        b["_chart_r"] = pygame.Rect(x0, y_top, w, y_bot - y_top)

    surf.blit(overlay, (x0, 0))


def draw_result_boxes(surf: pygame.Surface, boxes: list, final_price: float,
                      p_min: float, p_max: float, offset_px: int = 0) -> None:
    """Highlight the winning band after the path is fully revealed."""
    x0 = step_x(STEPS_HALF,    STEPS_FULL, offset_px)
    x1 = step_x(STEPS_FULL - 1, STEPS_FULL, offset_px)
    w  = max(1, x1 - x0)
    overlay = pygame.Surface((w, HEIGHT), pygame.SRCALPHA)

    for i, b in enumerate(boxes):
        y_top = price_y(b["hi"], p_min, p_max)
        y_bot = price_y(b["lo"], p_min, p_max)
        col   = BOX_COLS[i]
        won   = b["lo"] <= final_price <= b["hi"]
        if won:
            pygame.draw.rect(overlay, (*col, 180), (0, y_top, w, y_bot - y_top))
            pygame.draw.rect(overlay, (255, 255, 255, 220), (0, y_top, w, y_bot - y_top), 2)
        else:
            pygame.draw.rect(overlay, (*col, 30),  (0, y_top, w, y_bot - y_top))
            pygame.draw.rect(overlay, (*col, 80),  (0, y_top, w, y_bot - y_top), 1)

    surf.blit(overlay, (x0, 0))


# ── HUD elements ──────────────────────────────────────────────────────────────

def draw_hud_top(surf: pygame.Surface, font_sm: pygame.font.Font) -> None:
    bar = pygame.Surface((WIDTH, TOP_PAD - 4), pygame.SRCALPHA)
    bar.fill((10, 10, 16, 210))
    surf.blit(bar, (0, 0))
    title = font_sm.render(
        "BROWNIAN OPTIONS  --  buy before t=0.5, collect at t=1", True, DIM)
    surf.blit(title, (LEFT_PAD, 20))


def draw_hint(surf: pygame.Surface, font_sm: pygame.font.Font,
              state: str, bot_pad: int) -> None:
    hints = {
        "animating_first": "Watch the price path unfold to t=0.5 ...",
        "betting":         "Click a band to buy (+1), Shift+click to sell (-1), or use +/- buttons. SPACE to release.",
        "revealing":       "Price revealing to t=1 ...",
        "done":            "See your P&L above -- press ENTER or NEXT ROUND to continue.",
        "sliding":         "",
    }
    text = font_sm.render(hints.get(state, ""), True, DIM)
    surf.blit(text, (LEFT_PAD, HEIGHT - bot_pad + 18))


# ── Side panel ────────────────────────────────────────────────────────────────

def draw_panel(surf: pygame.Surface, boxes: list, cash: float, round_n: int,
               font_big: pygame.font.Font, font_med: pygame.font.Font,
               font_sm: pygame.font.Font, state: str, ui_rects: dict) -> None:
    """
    Draw the right-hand betting / results panel.
    Populates ui_rects with {"go": Rect, "next": Rect} as needed.
    """
    px = LEFT_PAD + CHART_W + 16
    py = TOP_PAD
    pw = PANEL_W
    ph = HEIGHT - TOP_PAD - 10

    panel = pygame.Surface((pw, ph), pygame.SRCALPHA)
    panel.fill((*PANEL_BG, 230))
    pygame.draw.rect(panel, PANEL_BOR, (0, 0, pw, ph), 1)

    # ── Header ────────────────────────────────────────────────────────────────
    panel.blit(font_sm.render("CASH", True, DIM), (14, 10))
    cash_col = GOOD if cash >= 100 else BAD
    panel.blit(font_big.render(f"${cash:.2f}", True, cash_col), (14, 26))

    rnd = font_sm.render(f"ROUND {round_n}", True, DIM)
    panel.blit(rnd, (pw - rnd.get_width() - 14, 10))
    pygame.draw.line(panel, PANEL_BOR, (0, 60), (pw, 60), 1)

    # ── Betting state ─────────────────────────────────────────────────────────
    if state == "betting":
        panel.blit(font_sm.render("BUY OPTIONS  (click +/-)", True, WHITE), (14, 70))
        panel.blit(font_sm.render("Payout: $1 x qty if price lands", True, DIM),  (14, 86))
        panel.blit(font_sm.render("in that region at t=1", True, DIM),            (14, 100))

        y = 120
        for i, b in enumerate(reversed(boxes)):
            col = BOX_COLS[NUM_BOXES - 1 - i]
            pygame.draw.rect(panel, col, (14, y, 8, 48))
            panel.blit(font_sm.render(f"${b['lo']:.2f} - ${b['hi']:.2f}", True, WHITE), (28, y))
            panel.blit(font_sm.render(f"prob {b['prob']*100:.1f}%",        True, DIM),   (28, y + 16))
            panel.blit(font_sm.render(f"fair: ${b['price']:.4f}",          True, GOLD),  (28, y + 30))

            qty_x   = pw - 100
            minus_r = pygame.Rect(qty_x,      y + 10, 26, 26)
            plus_r  = pygame.Rect(qty_x + 60, y + 10, 26, 26)
            for r in (minus_r, plus_r):
                pygame.draw.rect(panel, PANEL_BOR, r, 1)
            panel.blit(font_med.render("-", True, WHITE), (minus_r.x + 6, minus_r.y + 2))
            panel.blit(font_med.render("+", True, WHITE), (plus_r.x  + 5, plus_r.y  + 2))
            panel.blit(font_med.render(str(b["owned"]), True, WHITE), (qty_x + 32, y + 12))

            # Store global-space rects for hit-testing in main
            b["_minus_r"] = minus_r.move(px, py)
            b["_plus_r"]  = plus_r.move(px, py)
            y += 62

        # Cost summary
        total_cost = sum(b["owned"] * b["price"] for b in boxes)
        pygame.draw.line(panel, PANEL_BOR, (0, y + 4), (pw, y + 4), 1)
        panel.blit(font_sm.render(f"Total cost: ${total_cost:.4f}", True, DIM), (14, y + 12))

        # Release button
        go_y = ph - 54
        go_r = pygame.Rect(14, go_y, pw - 28, 40)
        pygame.draw.rect(panel, (40, 100, 60), go_r, border_radius=6)
        go_t = font_med.render("RELEASE  ->", True, WHITE)
        panel.blit(go_t, (go_r.x + (go_r.w - go_t.get_width())  // 2,
                          go_r.y + (go_r.h - go_t.get_height()) // 2))
        ui_rects["go"] = go_r.move(px, py)

    # ── Results state ─────────────────────────────────────────────────────────
    elif state in ("revealing", "done"):
        y            = 70
        total_payout = 0.0
        total_cost   = 0.0

        for i, b in enumerate(reversed(boxes)):
            col = BOX_COLS[NUM_BOXES - 1 - i]
            pygame.draw.rect(panel, col, (14, y, 8, 40))
            panel.blit(font_sm.render(f"${b['lo']:.2f}-${b['hi']:.2f}", True, WHITE), (28, y))

            if b["owned"] > 0:
                cost   = b["owned"] * b["price"]
                payout = b.get("payout", 0.0)
                total_cost   += cost
                total_payout += payout
                net     = payout - cost
                net_col = GOOD if net >= 0 else BAD
                panel.blit(font_sm.render(f"x{b['owned']}  cost ${cost:.3f}", True, DIM), (28, y + 18))
                panel.blit(font_sm.render(
                    f"payout ${payout:.2f}  net {'+' if net>=0 else ''}{net:.3f}",
                    True, net_col), (28, y + 32))
                y += 54
            else:
                y += 44

        pygame.draw.line(panel, PANEL_BOR, (0, y + 4), (pw, y + 4), 1)
        net_total = total_payout - total_cost
        panel.blit(font_med.render(
            f"Net: {'+' if net_total>=0 else ''}${net_total:.3f}",
            True, GOOD if net_total >= 0 else BAD), (14, y + 12))

        if state == "done":
            next_y = ph - 54
            next_r = pygame.Rect(14, next_y, pw - 28, 40)
            pygame.draw.rect(panel, (40, 60, 110), next_r, border_radius=6)
            next_t = font_med.render("NEXT ROUND  ->", True, WHITE)
            panel.blit(next_t, (next_r.x + (next_r.w - next_t.get_width())  // 2,
                                next_r.y + (next_r.h - next_t.get_height()) // 2))
            ui_rects["next"] = next_r.move(px, py)

    surf.blit(panel, (px, py))
