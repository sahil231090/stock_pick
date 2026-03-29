# ── Window & timing ───────────────────────────────────────────────────────────
WIDTH        = 1100
HEIGHT       = 660
FPS          = 60
ANIM_SPEED   = 1       # price steps revealed per frame
SLIDE_SPEED  = 12      # px per frame during round transition

# ── Simulation ────────────────────────────────────────────────────────────────
STEPS_HALF   = 80      # steps rendered before betting pause (t = 0 → 0.5)
STEPS_FULL   = 160     # total steps per round                (t = 0 → 1)
MU           = 0.0     # drift (risk-neutral)
SIGMA        = 0.18    # annualised volatility
DT           = 1.0 / STEPS_FULL
S0           = 100.0   # starting stock price

# ── Options ───────────────────────────────────────────────────────────────────
NUM_BOXES    = 5       # number of digital-option bands per round

# ── Layout ────────────────────────────────────────────────────────────────────
LEFT_PAD     = 60
RIGHT_PAD    = 20
TOP_PAD      = 70
BOT_PAD      = 80
PANEL_W      = 260
CHART_W      = WIDTH - LEFT_PAD - RIGHT_PAD - PANEL_W - 16

# ── Colours ───────────────────────────────────────────────────────────────────
BG           = (14,  14,  20)
GRID_C       = (32,  36,  48)
AXIS_C       = (55,  60,  75)
PATH_C       = (55,  138, 221)

BOX_COLS = [
    (29,  158, 117),   # teal
    (55,  138, 221),   # blue
    (180, 130, 50),    # amber
    (160, 80,  180),   # purple
    (200, 80,  80),    # red
]

WHITE        = (230, 235, 245)
DIM          = (100, 110, 130)
GOOD         = (29,  158, 117)
BAD          = (220, 70,  70)
GOLD         = (220, 180, 60)
PANEL_BG     = (20,  22,  32)
PANEL_BOR    = (45,  50,  68)
