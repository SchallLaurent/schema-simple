---
name: schema-simple
description: Turns an explanation, a diagram request, a before/after, a comparison or any documentation into ONE simple PNG a human understands at a glance. Use whenever the user asks to explain something, for a schema/schéma, a diagram, a visual, a summary image, an avant/après (before/after), a comparison, "comment ça marche", "explique-moi", "fais un png", or documentation meant for a human to read — even if they don't say "png". Not for data charts with real numbers over time (use a charting skill for those).
argument-hint: "[sujet à expliquer]"
allowed-tools: Read, Write, Bash, Glob, Grep
---

# schema-simple — rendre simple ce qui est compliqué, en une image

Le plus dur n'est pas de dessiner : c'est de **décider quoi enlever**. Ce skill impose d'abord
la simplification, ensuite seulement le rendu. Le moteur (`scripts/render.py`) garantit une mise
en page propre : texte replié, boîtes dimensionnées, rien ne se chevauche.

## 1. Simplifier avant de dessiner (obligatoire)

Réponds à ces 5 questions par écrit, en une ligne chacune, **avant** d'écrire la spec :

1. **Lecteur** : qui lit, et que sait-il déjà ? (par défaut : l'utilisateur, pressé, intelligent, pas dans ta tête)
2. **Message** : la phrase unique à retenir. Elle devient le **titre**. Un titre dit la
   conclusion (« Une PR passe 4 contrôles »), jamais le sujet (« Le processus de PR »).
3. **Forme** : quelle question l'image répond-elle ? → choisis la mise en page (tableau § 2).
4. **Blocs** : liste-les, puis **coupe jusqu'à 4** (5 au pire). Regroupe ce qui va ensemble.
   Au-delà, fais deux images, ou une image d'ensemble + le détail en texte.
5. **Le point fort** : quel bloc unique mérite d'être mis en avant (`highlight`) ? Zéro ou un.

## 2. Choisir la forme

| La question | Layout | Exemple |
|---|---|---|
| Comment ça se déroule ? | `steps` (horizontal ≤ 4, sinon vertical) | un processus, un pipeline, une procédure |
| Qu'est-ce qui a changé ? | `before_after` | une refonte, une migration, un correctif |
| Lequel choisir ? | `compare` (+ `highlight_column` = le recommandé, **ou** des feux `level` par case ; `column_icons` = une icône par option) | deux outils, trois options |
| Quelles sont les règles / idées clés ? | `cards` (grille sans numéros : idées sans ordre) | principes, conclusions d'une analyse, checklist |
| Où sont les choses, par où ça passe ? (objet physique, lieu, réseau) | `scene` | le courant dans une maison, l'eau dans un circuit, un colis de l'entrepôt au client |

**Imagé par défaut.** Un texte accompagné d'images se comprend nettement mieux que le texte seul, à condition
que l'image **représente** la chose (un compteur, une maison, une prise) — jamais décorative.
Donc : une `icon` sur chaque bloc dès qu'un objet concret existe, et `scene` dès que le sujet
a un lieu ou un trajet. Toujours un libellé visible à côté de l'icône : sans libellé, elle se
devine mal.

### Icônes et illustrations

- `"icon": "<nom>"` sur un item ou un objet de scène : un nom d'icône **Tabler** (MIT, ~5 000,
  téléchargée et mise en cache dans `icons/` ; noms : tabler.io/icons — ex. `home`, `bulb`,
  `plug`, `fridge`, `bolt`, `car`, `truck`, `server`, `database`, `user`, `lock`, `cloud`), ou
  une illustration de `assets/` (sans extension), ou un chemin `.svg`.
- `assets/` : illustrations couleur réutilisables (`linky`, `tableau-electrique`,
  `poteau-transformateur`). Objet reconnaissable que Tabler n'a pas (un appareil précis, une
  marque d'objet du quotidien) → **dessine-le** en SVG plat, `viewBox="0 0 100 100"`, 3-4
  couleurs, formes simples, sans texte sauf s'il identifie l'objet (« Linky »), puis
  enregistre-le dans `assets/` pour la prochaine fois.
  Pour une icône au trait (même style et même couleur que Tabler, ex. `grain-cafe`,
  `capsule-cafe`) : `viewBox="0 0 24 24"`, un `<g fill="none" stroke="currentColor" stroke-width="1.8">`
  autour des formes.
- `compare` : `column_icons` met une icône devant le nom de chaque option dans l'en-tête
  (`""` pour la colonne des critères).
- `compare`, **feux tricolores** : une case peut être `{"text": "environ 5 h", "level": "good | mid | bad"}`
  → fond vert / jaune / rouge clair, texte coloré. À utiliser quand la comparaison porte sur des
  niveaux (rapide/lent, cher/pas cher) ; c'est le format d'étiquette le mieux compris. Alors **pas**
  de `highlight_column` (une seule emphase). Une ligne sans écart net reste sans `level`.
- `steps` avec icônes : grande icône en tête de chaque étape ; `"flow_color"` colore les
  flèches (ex. `#f59e0b` pour de l'énergie, `#0ea5e9` pour de l'eau, `#16a34a` pour de l'argent).

### Scène (`layout: "scene"`)

Coordonnées en pixels dans une zone de 1460 de large (`x` depuis la gauche, `y` depuis le haut de la scène) :

```json
"scene": {
  "height": 520, "ground": 490,
  "zones":   [ { "type": "house | box", "x": 360, "y": 20, "w": 1090, "h": 470, "roof": 160, "label": "Ta maison" } ],
  "flows":   [ { "color": "#f59e0b", "points": [[150, 330], [300, 230], [470, 230]] } ],
  "objects": [ { "icon": "linky", "x": 470, "y": 350, "size": 120, "num": 2, "label": "Compteur Linky",
                 "highlight": false, "backdrop": true } ]
},
"items": [ { "title": "Compteur", "text": "la légende numérotée sous la scène" } ]
```

Règles : le trajet (`flows`) passe **sous** les objets ; un numéro (`num`) par étape,
repris dans la légende `items` ; un seul `highlight` ; étiquettes courtes (2-3 mots), le détail va
dans la légende. Exemple complet : `examples/flux-electrique.json`.

### Rien ne colle

Rien ne colle (architecture avec flèches croisées, carte de systèmes) → écris un SVG à la main
avec les **mêmes règles** (§ 4 : couleurs, tailles, marges), puis convertis-le avec
`rsvg-convert -w 1600 in.svg -o out.png`, et vérifie-le comme au § 3.

## 3. Rendre et vérifier

1. Écris la spec JSON dans le scratchpad de la session (sinon un dossier temporaire) :

```json
{
  "title": "La conclusion, en une phrase",
  "subtitle": "optionnel : le contexte ou la condition, une ligne",
  "layout": "steps | before_after | cards | compare | scene",
  "direction": "horizontal | vertical",
  "items": [ { "title": "Mot-clé d'abord", "text": "une ligne, < 90 caractères", "icon": "bulb", "highlight": false } ],
  "flow_color": "optionnel, couleur des flèches de steps",
  "before": { "label": "AVANT", "items": [ ... ], "verdict": "conséquence en une phrase" },
  "after":  { "label": "APRÈS", "items": [ ... ], "verdict": "..." },
  "columns": ["", "Option A", "Option B"], "rows": [["Critère", "valeur", "valeur"]], "highlight_column": 1,
  "column_icons": ["", "train", "plane"],
  "takeaway": "optionnel : ce qu'il faut faire ou retenir, bandeau du bas",
  "footer": "optionnel : sources, en petit"
}
```

2. Rends (`<dossier du skill>` = le « Base directory » affiché au chargement du skill) :
   `python3 <dossier du skill>/scripts/render.py spec.json <sortie>.png`.
   Les lignes `ATTENTION :` signalent une règle enfreinte (trop de blocs, texte trop long, plus
   d'un surlignage) : **corrige la spec**, ne les ignore pas.
3. **Regarde l'image** (outil Read sur le PNG). Fais le test « où va l'œil ? » : en 5
   secondes, le titre et le bloc mis en avant se lisent-ils ? Un mot coupé, un bloc vide, un
   doublon, une étiquette qui chevauche un trait, un grand vide → corrige et re-rends. Une scène
   demande souvent 2-3 passes d'ajustement des coordonnées : c'est normal, fais-les.

**Sortie** : `docs/img/` si le dépôt courant en a un et que l'image documente ce dépôt ;
sinon `~/Documents/schemas/<sujet-court>.png` (crée le dossier). Ne commite jamais sans
qu'on te le demande.

## 4. Les règles d'écriture (issues de la recherche, voir `references/principes.md`)

- **Conclusion d'abord** : titre = ce qu'il faut retenir ; le bandeau `takeaway` = ce qu'il faut faire.
- **Mot-clé en tête** : chaque titre de bloc commence par le mot qui porte le sens (l'œil lit le
  début des lignes, à gauche, et saute le reste).
- **Une idée par bloc, une ligne de texte** : < 90 caractères. Phrase complète, pas de jargon
  non défini ; un terme technique indispensable s'explique entre parenthèses.
- **Imagé, jamais décoratif** : une icône ou une illustration montre l'objet réel dont on
  parle, et porte un libellé. Pas d'emoji, de dégradé, d'ombre, de logo, d'image d'ambiance.
  Chaque mot et chaque forme sert le message — sinon il sort.
- **Les couleurs que le lecteur connaît déjà** (étiquettes du quotidien, voir `references/principes.md`) :
  bleu = structure (perçu « compétent ») ; vert foncé = bien, rouge-orangé = mal, comme les deux
  bouts du Nutri-Score et de l'étiquette énergie ; vert / jaune / rouge = bon / moyen / mauvais,
  comme un feu ; ambre = le choix recommandé, comme l'étiquette jaune en magasin.
- **Une seule emphase** : un seul `highlight`, ou des feux, jamais les deux. Une mise en avant ne
  marche que si l'écart est net : options équivalentes → aucune mise en avant (une remise faible
  en rouge fait baisser la confiance au lieu de la monter).
- **Jamais la couleur seule** : le texte dit aussi le sens (libellé, valeur), comme la lettre du
  Nutri-Score à côté de sa couleur.
- **Un seul niveau de détail par image** : ne mélange pas vue d'ensemble et détails.
- **Mots du lecteur** : la langue de l'utilisateur, tutoiement s'il tutoie, pas d'anglicisme
  évitable.

## 5. Livrer

Affiche l'image (Markdown `![](chemin)`), donne son chemin complet, puis **2 lignes maximum** :
ce que l'image ne montre pas (ce qui a été coupé) et où trouver le détail. Si on te demande une
explication et qu'elle tient en une phrase, réponds en une phrase : l'image n'est utile que si
le sujet a une structure (étapes, changement, choix, plusieurs idées).
