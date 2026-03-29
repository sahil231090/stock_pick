# Brownian Options Game

A digital-options trading game built with pygame, playable in the browser via pygbag.

## Project layout

```
brownian_options/
├── main.py        # entry point, async game loop (pygbag-compatible)
├── game.py        # GBM simulation, Black-Scholes pricing, Game state machine
├── renderer.py    # all pygame drawing — no state mutation
├── constants.py   # every magic number and colour in one place
└── README.md
```

## Install dependencies

```bash
pip install pygame numpy scipy pygbag
```

> **Note:** pygbag bundles a stripped pygame for the browser, so scipy's
> `norm.cdf` is replaced at runtime with a pure-Python fallback inside
> `game.py` if scipy is unavailable in the Wasm environment.

## Run locally (desktop)

```bash
cd brownian_options
python main.py
```

## Run in the browser (pygbag)

```bash
cd brownian_options
pygbag .
```

Then open **http://localhost:8000** in your browser.
pygbag compiles the project to WebAssembly and serves it automatically.

## Controls

| Input | Action |
|---|---|
| Click a band | Buy 1 contract |
| Shift + click a band | Sell 1 contract |
| `+` / `-` buttons | Buy / sell via panel |
| `Space` | Release (start reveal) |
| `Enter` | Next round |
| `Q` | Quit (desktop only) |

## How to play

1. Watch the stock price (GBM, σ = 18 %) animate from **t = 0 → t = 0.5**.
2. Five price bands appear on the right half of the chart.  
   Each band shows its **fair price** = risk-neutral probability of the stock  
   ending inside it at **t = 1**.
3. Buy contracts on the bands you think the price will hit.  
   Each contract costs its fair price and pays **$1.00** if correct.
4. Press **RELEASE** (or Space) — the price continues to **t = 1**.
5. See your P&L. Repeat.

The game is fair by construction: expected value per contract = 0.  
Profit comes from reading the path and sizing positions well.
