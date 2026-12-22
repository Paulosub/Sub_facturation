# SUBGestion 4 « Planche » — refonte visuelle à l'essai (22.12.2026)

Demande de Paulo : revoir le design de l'app « comme test », dans une version locale à part. **Les outils et leur fonctionnement ne changent
pas ; seul le visuel des modules change.** `SUBGestion4.html` est généré : `python3 -I subgestion4/construire.py`. SUBGestion 3 et ses sources
ne sont pas modifiées. Mêmes données que SUBGestion 3 dans le même navigateur ; reprise d'écran et encre propres (`sg4_view`, `sg4_vue_arg`, `sg4_encre`).

## L'idée

L'app est une **planche technique** imprimée d'une seule encre sur un papier gris clair, comme un plan ou une planche d'infographie.
Références de Paulo : planches « Anthology / Silicon Route », « System® », Bang & Olufsen, Setio, dépliant « Construire dans les règles de l'art » (SIA Vaud).

- **Papier** `--p-papier` partout (pas de carte blanche posée sur un fond). **Encre** `--p-enc` : filets de structure d'un pixel, aplats, courbes, liens. **Noir** `--p-bk` : ce qu'on lit.
- **Grille de cellules jointives** : chiffres, modules et actions partagent leurs filets (bordure d'encre 1 px, marges de −1 px). Jamais de gouttière entre deux cellules, jamais d'ombre, jamais d'arrondi, jamais de carte dans une carte.
- **Aplat d'encre** = « vous êtes ici » : chapitre ouvert du menu, bandeau de la page (`.sgfh-tete`, `.nx-hero`), action principale. Un seul bouton plein par groupe. Le texte dessus est `--p-wh` (papier), le texte secondaire `--p-sb`, les filets `--p-sep`.
- **Hachure à 45°** `--p-hach` = **prévu** (objectif, budget, contrat) ; **aplat** = **fait**. Dépassement, retard, refus = `--p-rd` (fond) / `--p-rdt` (texte).
- **Drapeau noir** (fond `--p-bk`, texte papier) = une mention posée sur un graphique ou « en cours ».
- **Chiffres clés** : Akkurat Light (`--s-font:var(--p-fin);font-weight:100;font-variant-numeric:proportional-nums`), grands, serrés (letter-spacing −.03 à −.055em).
- **Libellés** : Akkurat normal 12 à 13 px, en minuscules (jamais de capitales espacées, jamais de gras partout). Titres de page 300 (Light), titres de section 15 px normal. Le gras est réservé à un total ou à la ligne choisie.
- **Chasse fixe** `--p-mono` : numéros, codes d'affaire, dates, montants dans les tableaux. Pas pour les mots.
- **Tableaux** : en-têtes gris 11,5 px, filet d'encre dessous, lignes séparées par un filet léger `--p-l2`, survol `--p-g1`, ligne choisie `--p-g1` + trait d'encre de 3 px à gauche, total entre filet d'encre et gras.
- **Champs** : un trait dessous, fond légèrement plus clair ; pas de boîte noire.
- Les **PDF, aperçus de documents et impressions ne changent jamais** (`.offre-page`, lecteur `.sglp-*` : seulement la barre autour).

## Règles techniques

- Tout est sous `html[data-visuel="planche"]{ & .classe{…} }`. Couleurs : uniquement les jetons de `jetons.css` (cinq encres possibles, chacune avec son papier : ne jamais écrire une couleur en dur, sauf #fff pour une feuille de papier réelle).
- Un fichier par famille d'écrans : `modules/<famille>.css` (coquille) ou `fx_modules/<famille>.css` (cadre Facturation). Ne pas toucher au fichier d'une autre famille.
- Beaucoup de styles des modules sont injectés par leur JavaScript (`<style id="sgde-css">`…) APRÈS les nôtres, avec la même spécificité : préfixer par `html[data-visuel="planche"] body …` (l'attribut + body) suffit à passer devant ; `!important` seulement contre un `!important` ou un style écrit dans la balise.
- `sg3.css` impose la police à tous les éléments par `--s-font` : changer la police d'un élément = lui donner `--s-font`, pas `font-family`.
- Rappel des filets noirs de 2 px de la charte (`border-top:2px solid var(--s-noir)`) : ils deviennent `1px solid var(--p-enc)`.
- Le JavaScript de `planche.js` ajoute des dessins en lecture seule par `plApres('<vue>', (m,arg)=>…)`. Il ne retire, ne déplace et ne renomme aucun outil, n'écrit rien dans la base.
- Dessins au trait : `illustrations/*.svg` (Higgsfield, vectoriels, une seule couleur `currentColor`), `plDessin('coupe')`. Heures : diagramme solaire de Cully calculé (`plSoleil`).

## Charte Substances (22.12.2026) — l'emporte sur tout ce qui précède

Paulo : « corriger en prenant en compte la charte graphique de Substances » (« sub-ide_Charte graphique_OFFICIELLE », 44 pages). Les cinq encres d'avant (dont quatre hors
nuancier), la version « Ardoise » et sa police dessinée ont été remplacées.

- **Typographie (p. 22)** : Akkurat Light, Regular, Bold, rien d'autre — plus d'Akkurat Thin, de chasse fixe ni de police dessinée. `--p-mono` = Akkurat ;
  `font-weight:100|300` devient `--p-gr` à la construction (Light sur clair, Bold sur sombre). Chiffres proportionnels (les chiffres alignés d'Akkurat élargissent le point).
- **Couleurs (p. 23-24)** : les deux nuanciers et leurs teintes. Six versions (`data-encre`) : `sombre` (d'office), `nuit`, `noir`, `jaune`, `bleu`, `rouge`.
  Le jaune ne se mélange jamais au bleu nuit (vert parasite) : les teintes passent par `--p-mx`.
- **Sur un aplat, le numéro, le monogramme et le chiffre clé sont jaunes** (`--p-chiffre` ; cartes de visite p. 28, logo sur fonds p. 9 et 11).
- **Logo (p. 2 à 15)** : `--lg-l` lettres, `--lg-g` / `--lg-o` parties décryptées — jaunes sur blanc, à 50 % en monochrome ; jamais déformé ni recoloré autrement.
- **Version sombre** (`sombre.css`, `sombre.js`, `fx_sombre.css`) : composition de la référence de Paulo (tableau de bord en cases), langage de l'étiquette de classeur (p. 30) :
  page noire, cases bleu nuit, grands chiffres gras jaunes, titres en capitales espacées, bande jaune au numéro du projet. Aucun filtre : documents et images intacts.
  Correspondances du Cockpit en tête de `sombre.js` ; les croquis des projets (`illustrations/vignettes/`) sont des dessins d'illustration, pas les bâtiments réels.
- **Rôles de l'encre** (`roles()` de `construire.py`) : aplat `--p-enc`, texte dessus `--p-sur`, filet `--p-fil`, texte accentué `--p-enct`, texte sur alerte `--p-sr`.
  Écrire les modules avec `--p-enc` / `--p-wh` / `--p-bk`, le script sépare les rôles.
