# schema-simple

![Exemple : le courant électrique dans une maison](docs/exemple-scene.png)

**Tu demandes une explication. Claude te rend une image qu'on comprend en quelques secondes.**

Un skill Claude Code qui transforme une explication, un schéma, un avant/après ou une
comparaison en **une seule image PNG**, simple et imagée.

---

## Installer

```
brew install librsvg                                  # moteur de rendu PNG (une fois par machine)
/plugin marketplace add SchallLaurent/schema-simple
/plugin install schema-simple@schema-simple
```

Sans Homebrew : `pip install cairosvg` marche aussi.

## Utiliser

Demande simplement : « explique-moi… », « fais un schéma de… », « avant / après de… »,
« compare… ». Le skill se déclenche tout seul. Ou force-le : `/schema-simple:schema-simple <sujet>`.

Les images vont dans `docs/img/` du dépôt courant si elles le documentent, sinon dans
`~/Documents/schemas/`.

---

## Comment il simplifie

| Étape | Ce que fait Claude |
|---|---|
| **1. Couper** | une phrase à retenir (elle devient le titre), 4 blocs maximum, un seul point fort |
| **2. Choisir la forme** | étapes, avant/après, comparaison, règles, ou scène illustrée |
| **3. Rendre** | le script place texte, icônes et boîtes : rien ne se chevauche |
| **4. Vérifier** | Claude regarde l'image et la refait si l'œil ne trouve pas l'essentiel |

| Avant / après | Comparaison |
|---|---|
| ![](docs/exemple-avant-apres.png) | ![](docs/exemple-comparaison.png) |

---

## Les règles, et d'où elles viennent

Conclusion d'abord · 4 blocs maximum · mot-clé en tête · un seul élément mis en avant ·
images qui montrent l'objet réel, toujours avec un libellé · rien de décoratif.

Issues de la recherche : Nielsen Norman Group, Mayer, Cowan, plainlanguage.gov, C4, Diátaxis.
Détail et sources : [references/principes.md](skills/schema-simple/references/principes.md).

## Icônes

[Tabler Icons](https://tabler.io/icons) (MIT), téléchargées à la première utilisation puis gardées
en cache. Illustrations maison dans [`assets/`](skills/schema-simple/assets/) : Linky, tableau
électrique, poteau et transformateur — Claude en ajoute quand un objet manque.
