# Data360 demo materials (WS-H)

| Artifact | Path |
|---|---|
| Demo runbook | [`DEMO_PLAN.md`](./DEMO_PLAN.md) |
| Business deck | [`Data360_Mashreq_Business_Deck.pptx`](./Data360_Mashreq_Business_Deck.pptx) |
| Deck builder | [`build_business_deck.py`](./build_business_deck.py) |

## Rebuild the PPTX

Requires screenshot PNGs (project store `media/demo-screenshots/` by default):

```bash
uv sync --group dev
uv run python docs/demo/build_business_deck.py
```

Override screenshot location:

```bash
DATA360_SCREENSHOT_DIR=/path/to/demo-screenshots \
  uv run python docs/demo/build_business_deck.py
```

## Run the live demo

See `DEMO_PLAN.md` — short path: `make demo` then open http://127.0.0.1:3000/login.
