# schema-simple

![Example: electric current in a house](docs/exemple-scene.png)

**You ask for an explanation. Claude gives you back an image anyone gets in a few seconds.**

A Claude Code skill that turns an explanation, a diagram, a before/after or a
comparison into **a single PNG image**, simple and visual.

---

## Install

```
brew install librsvg                                  # PNG rendering engine (once per machine)
/plugin marketplace add SchallLaurent/schema-simple
/plugin install schema-simple@schema-simple
```

No Homebrew? `pip install cairosvg` works too.

## Use

Just ask: "explain…", "make a diagram of…", "before / after of…",
"compare…". The skill triggers on its own. Or force it: `/schema-simple:schema-simple <topic>`.

Images go to `docs/img/` in the current repo if they document it, otherwise to
`~/Documents/schemas/`.

---

## How it simplifies

| Step | What Claude does |
|---|---|
| **1. Cut** | one sentence to remember (it becomes the title), 4 blocks max, a single highlight |
| **2. Pick the shape** | steps, before/after, comparison, rules, or illustrated scene |
| **3. Render** | the script places text, icons and boxes: nothing overlaps |
| **4. Check** | Claude looks at the image and redoes it if the eye can't find the key point |

| Steps | Steps (vertical) |
|---|---|
| ![](docs/exemple-steps-bike.png) | ![](docs/exemple-steps-bottle.png) |

| Cards | Cards |
|---|---|
| ![](docs/exemple-cards-sleep.png) | ![](docs/exemple-cards-phishing.png) |

| Before / after | Before / after |
|---|---|
| ![](docs/exemple-before-after-drip.png) | ![](docs/exemple-before-after-password.png) |

| Comparison | Comparison |
|---|---|
| ![](docs/exemple-compare-train-lights.png) | ![](docs/exemple-compare-cafe.png) |

| Scene | Scene |
|---|---|
| ![](docs/exemple-scene-web.png) | ![](docs/exemple-scene-parcel.png) |

---

## The rules, and where they come from

Conclusion first · 4 blocks max · keyword up front · only one highlighted element ·
images that show the real object, always labeled · nothing decorative ·
everyday color codes (Nutri-Score, energy label, traffic lights), never color alone.

Drawn from research: Nielsen Norman Group, Mayer, Cowan, plainlanguage.gov, C4, Diátaxis.
Details and sources: [references/principes.md](skills/schema-simple/references/principes.md) (in French).

## Icons

[Tabler Icons](https://tabler.io/icons) (MIT), downloaded on first use then cached.
Custom illustrations in [`assets/`](skills/schema-simple/assets/): Linky smart meter, electrical
panel, utility pole and transformer — Claude adds more when an object is missing.
