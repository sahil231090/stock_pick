"""
game.py — all simulation and state logic, no pygame drawing.
"""
import math
import random
from statistics import NormalDist

_NORM = NormalDist()

def _randn():
    """Box-Muller standard normal sample — no numpy needed."""
    while True:
        u, v = random.random(), random.random()
        if u > 0.0:
            return math.sqrt(-2.0 * math.log(u)) * math.cos(2.0 * math.pi * v)

from constants import (
    STEPS_FULL, STEPS_HALF, S0, MU, SIGMA, DT,
    NUM_BOXES, SLIDE_SPEED,
)


# ── Finance helpers ───────────────────────────────────────────────────────────

def gbm_path(n_steps, s0=S0, mu=MU, sigma=SIGMA, dt=DT):
    """Generate a single GBM price path of length n_steps."""
    prices = [s0]
    for _ in range(n_steps - 1):
        z = _randn()
        prices.append(
            prices[-1] * math.exp((mu - 0.5 * sigma ** 2) * dt
                                  + sigma * math.sqrt(dt) * z)
        )
    return prices


def bs_digital_price(S, K_lo, K_hi, r, sigma, T):
    """
    Risk-neutral probability (= fair price) that a GBM stock with current
    price S ends inside [K_lo, K_hi] at time T.
    """
    if T <= 0:
        return 1.0 if K_lo <= S <= K_hi else 0.0
    sqrt_T = sigma * math.sqrt(T)
    d2_lo = (math.log(S / K_lo) + (r - 0.5 * sigma ** 2) * T) / sqrt_T if K_lo > 0  else  math.inf
    d2_hi = (math.log(S / K_hi) + (r - 0.5 * sigma ** 2) * T) / sqrt_T if K_hi < math.inf else -math.inf
    return max(0.0, min(1.0, _NORM.cdf(d2_lo) - _NORM.cdf(d2_hi)))


def make_boxes(path_so_far, sigma, steps_remaining, dt, p_min, p_max):
    """
    Build NUM_BOXES digital-option bands for the second half of the path.

    - Total coverage = 80 % of the visible Y range.
    - Bands are centred as close as possible to the current price.
    - Each band is at least 10 % of the visible Y range wide.
    - Random gaps separate adjacent bands.
    - Band widths within the pool are randomly unequal (sorted-uniform split).
    """
    S         = path_so_far[-1]
    T_rem     = steps_remaining * dt
    vis_span  = p_max - p_min
    total_span = vis_span * 0.80
    min_band  = vis_span * 0.10

    # Centre around current price, clamp to visible window
    lo_abs = max(p_min + vis_span * 0.10, S - total_span / 2)
    hi_abs = lo_abs + total_span
    if hi_abs > p_max - vis_span * 0.05:
        hi_abs = p_max - vis_span * 0.05
        lo_abs = hi_abs - total_span

    # Random gaps between bands (0 – 25 % of a raw band each)
    raw_band = total_span / NUM_BOXES
    gaps      = [random.uniform(0, raw_band * 0.25) for _ in range(NUM_BOXES - 1)]
    band_pool = total_span - sum(gaps)

    # Random unequal widths via sorted-uniform split
    cuts = sorted(random.random() for _ in range(NUM_BOXES - 1))
    cuts = [0.0] + cuts + [1.0]
    band_widths = [(cuts[i + 1] - cuts[i]) * band_pool for i in range(NUM_BOXES)]

    # Enforce minimum band width iteratively
    for _ in range(20):
        deficit = sum(max(0.0, min_band - w) for w in band_widths)
        if deficit < 1e-9:
            break
        above = sum(w for w in band_widths if w > min_band)
        if above > 1e-9:
            band_widths = [
                min_band if w <= min_band
                else min_band + (w - min_band) * (above - deficit) / above
                for w in band_widths
            ]
        else:
            band_widths = [min_band] * NUM_BOXES
            break

    # Build box dicts
    boxes  = []
    cursor = lo_abs
    for i in range(NUM_BOXES):
        k_lo = cursor
        k_hi = cursor + band_widths[i]
        prob = bs_digital_price(S, k_lo, k_hi, MU, sigma, T_rem)
        boxes.append({
            "lo":    k_lo,
            "hi":    k_hi,
            "prob":  prob,
            "price": round(prob, 4),
            "owned": 0,
        })
        cursor = k_hi + (gaps[i] if i < NUM_BOXES - 1 else 0)
    return boxes


# ── Game state machine ────────────────────────────────────────────────────────

class Game:
    """
    States:
        animating_first  → path draws left to t=0.5
        betting          → player buys/sells options
        revealing        → path draws right to t=1
        done             → results shown, waiting for next-round
        sliding          → screen slides left into new round
    """

    def __init__(self):
        self.cash    = 100.0
        self.round_n = 1
        self._new_round()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _new_round(self):
        self.full_path   = gbm_path(STEPS_FULL)
        self.first_half  = self.full_path[:STEPS_HALF]
        self.second_half = self.full_path[STEPS_HALF - 1:]  # overlaps at midpoint

        all_p      = self.full_path
        spread     = max(all_p) - min(all_p)
        pad        = max(3.0, spread * 0.25)
        self.p_min = min(all_p) - pad
        self.p_max = max(all_p) + pad

        self.boxes = make_boxes(
            self.first_half, SIGMA,
            STEPS_FULL - STEPS_HALF, DT,
            self.p_min, self.p_max,
        )

        self.state         = "animating_first"
        self.anim_step     = 0
        self.revealed_step = 0
        self.slide_offset  = 0
        self.result_msg    = ""

    def _settle(self):
        """Compute payouts and update cash after the path is fully revealed."""
        final        = self.second_half[-1]
        total_payout = 0.0
        total_cost   = sum(b["owned"] * b["price"] for b in self.boxes)
        for b in self.boxes:
            payout      = float(b["owned"]) if b["lo"] <= final <= b["hi"] else 0.0
            b["payout"] = payout
            total_payout += payout
        self.cash      += total_payout
        net             = total_payout - total_cost
        self.result_msg = f"{'+'if net >= 0 else ''}${net:.3f} this round"

    # ── Public API ────────────────────────────────────────────────────────────

    def update(self):
        """Advance one frame of animation / transition."""
        if self.state == "animating_first":
            self.anim_step = min(self.anim_step + 1, STEPS_HALF - 1)
            if self.anim_step >= STEPS_HALF - 1:
                self.state = "betting"

        elif self.state == "revealing":
            self.revealed_step = min(self.revealed_step + 1, len(self.second_half) - 1)
            if self.revealed_step >= len(self.second_half) - 1:
                self._settle()
                self.state = "done"

        elif self.state == "sliding":
            self.slide_offset += SLIDE_SPEED
            if self.slide_offset >= 1100:   # WIDTH — avoid circular import
                self.round_n += 1
                self._new_round()

    def release(self):
        """Player releases — deduct cost and start the reveal."""
        if self.state != "betting":
            return
        self.cash -= sum(b["owned"] * b["price"] for b in self.boxes)
        self.revealed_step = 0
        self.state = "revealing"

    def next_round(self):
        """Trigger the slide transition into the next round."""
        if self.state == "done":
            self.state = "sliding"

    def buy(self, box_idx: int):
        """Buy one contract of the given box (if affordable)."""
        if self.state != "betting":
            return
        b = self.boxes[box_idx]
        if self.cash >= b["price"]:
            b["owned"] += 1

    def sell(self, box_idx: int):
        """Sell (return) one contract of the given box."""
        if self.state != "betting":
            return
        b = self.boxes[box_idx]
        if b["owned"] > 0:
            b["owned"] -= 1