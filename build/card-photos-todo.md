# Card photos: the real current state (regenerated 15 Dec 2026)

Source: `python3 build/check-cards.py` — currently **0 faults**: every card has media.

Rule: a card that names one model gets that model's real photo; a card that names two or more
models must not show one named model, so it gets its own category tile (a generated
`img/card/tile-*.svg`, one file per card, never shared) until an official photo of the right
thing exists. Tiles are a stand-in, not the goal: replace them with maker photos where the card
names its models, and with two photos side by side for a two-model comparison.

Where photos cannot come from: amazon.eg blocks the cloud browser outright ("we can't work with
Amazon" — do not retry or reach Amazon another way); jumia, noon and raneen refuse server-side
requests; Wikimedia Commons has real photos but they are amateur snapshots with brand logos,
which is worse than a tile. Maker sites that do open over plain requests: samsung.com/eg,
fresh.com.eg, ariston.com/en-eg.

Regenerate tiles: `python3 build/fill-empty-cards.py --apply` (idempotent, skips cards that have media).

## Open faults

- none
