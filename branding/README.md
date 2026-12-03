# Charte graphique PVE Center — « Lames »

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="SVG/logo-dark.svg" />
    <img alt="PVE Center" src="SVG/logo-light.svg" width="420" />
  </picture>
</p>

Trois serveurs empilés ; le dernier, plus court, laisse la place à un voyant vert qui dit
« tout fonctionne ». Pas de verre, pas de halo, pas de dégradé : la marque doit rester
lisible à 16 px dans un onglet comme à 1024 px sur une Apple TV.

Tous les fichiers de ce dossier, ainsi que les icônes des applications, sont produits par
[`build_brand.py`](build_brand.py). Ne les retouchez pas à la main : modifiez le script et
relancez-le.

```bash
# depuis pve-center-.github/branding, après `npm install` dans pve-center-website
python3 -m pip install pillow fonttools uharfbuzz
python3 build_brand.py          # kit de marque seulement
python3 build_brand.py --apps   # + icônes Apple, Windows, Linux, Android, panel web et site
```

## Couleurs

| Rôle | Nom | Hex | Usage |
|---|---|---|---|
| Encre | `ink` | `#0B0E14` | Fond sombre, texte sur fond clair |
| Encre 2 | `ink-2` | `#131823` | Surfaces sur fond sombre (cartes) |
| Papier | `paper` | `#F6F7F9` | Fond clair |
| Bleu | `accent` | `#3B76FF` | Fond des icônes, marque sur fond sombre |
| Bleu profond | `accent-deep` | `#2459E0` | Marque, liens et boutons sur fond clair (contraste AA avec le blanc) |
| Sur accent | `on-accent` | `#FFFFFF` | Lames et texte posés sur le bleu |
| Voyant | `dot` | `#46E08A` | Le voyant de la marque et l'état « en ligne », rien d'autre |

Le bleu est la seule couleur de marque. Le vert, l'orange et le rouge restent réservés aux
statuts dans les applications.

## Typographie

- **IBM Plex Sans** — titres et texte. Le mot-symbole « PVE Center » est en graisse 600,
  approche −0,02 em. Titres en 600 ou 700.
- **IBM Plex Mono** — données, chiffres, chemins, étiquettes (« pve · 12 invités · 71,8 % »).

Les deux polices sont libres (SIL OFL) ; le site les sert lui-même (`@fontsource`), sans
appel à un service tiers. Dans les apps Apple, la police système reste la règle ; Plex ne
sert qu'aux supports de marque.

## Le symbole

Grille de 64 × 64 :

```svg
<rect x="10" y="12"   width="44" height="11" rx="5.5"/>
<rect x="10" y="26.5" width="44" height="11" rx="5.5"/>
<rect x="10" y="41"   width="27" height="11" rx="5.5"/>
<circle cx="48.5" cy="46.5" r="5.5" fill="#46E08A"/>
```

| Fichier | Quand l'utiliser |
|---|---|
| [`SVG/mark.svg`](SVG/mark.svg) | Bleu `#3B76FF` + voyant, sur fond sombre |
| [`SVG/mark-on-light.svg`](SVG/mark-on-light.svg) | Bleu profond `#2459E0` + voyant, sur fond clair |
| [`SVG/mark-mono-white.svg`](SVG/mark-mono-white.svg) / [`mark-mono-ink.svg`](SVG/mark-mono-ink.svg) | Une seule couleur (gravure, impression, filigrane) |
| [`SVG/icon-logo.svg`](SVG/icon-logo.svg) | Icône d'application : tuile bleue, rayon 23 %, symbole blanc à 66 % |
| [`SVG/logo-dark.svg`](SVG/logo-dark.svg) / [`logo-light.svg`](SVG/logo-light.svg) | Logo horizontal |
| [`SVG/logo-stacked-dark.svg`](SVG/logo-stacked-dark.svg) / [`logo-stacked-light.svg`](SVG/logo-stacked-light.svg) | Logo empilé (formats carrés) |
| [`SVG/banner-logo-solid.svg`](SVG/banner-logo-solid.svg) / [`banner-logo-light.svg`](SVG/banner-logo-light.svg) | Bannières GitHub 1280 × 360 (variantes `-fr`) |
| [`PNG/avatar-512.png`](PNG/avatar-512.png) | Avatar de l'organisation GitHub |
| [`PNG/social-preview.png`](PNG/social-preview.png) | Aperçu social des dépôts (1280 × 640) |

## Règles d'usage

- **Zone de protection** : laissez autour du logo au moins la hauteur d'une lame (11/64 du symbole).
- **Taille minimale** : symbole 16 px, logo horizontal 96 px de large.
- **Fonds** : encre, papier ou bleu. Sur une photo, posez le logo sur une tuile encre ou papier.
- **Ne pas** : changer la couleur du voyant, ajouter ombre, contour, dégradé ou effet de verre,
  déformer ou pivoter le symbole, réécrire le mot-symbole dans une autre police, changer
  l'ordre ou la longueur des lames.
- **Nom** : « PVE Center » en texte courant. Le nom de dépôt (`pve-panel`, `pve-center-apple`…)
  s'écrit en code.

## Où la marque est appliquée

| Dépôt | Fichiers générés |
|---|---|
| `pve-center-apple` | `AppIcon.appiconset` (iOS 1024, macOS 16 → 1024), icône Apple TV à couches et Top Shelf, `AccentColor` |
| `pve-center-clients` | `src-tauri/icons` (Windows `.ico`, macOS `.icns`, tuiles Store), icônes adaptatives et écrans de démarrage Android, `public/` |
| `pve-panel` | `frontend/public` (favicon SVG, PNG 192/512, maskable, apple-touch-icon) |
| `pve-center-website` | `docs/public` (favicon, symbole de la barre, `og-image.png`) |
