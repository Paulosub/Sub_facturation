---
name: substances-verification-app
description: "Méthode de vérification des apps de bureau de Substances Architectes (SUBGestion, DeltaSub, Facturation) après toute modification — construction et aperçu isolé, base de test, balayage automatique de tous les écrans, captures, test d'ouverture par double-clic dans un vrai Chrome — avec scripts prêts. Utiliser ce skill systématiquement après avoir modifié ou reconstruit l'une de ces apps, avant d'annoncer qu'une modification « fonctionne », et quand Paulo demande de tester, vérifier, contrôler ou « voir si tout marche »."
---

# Vérifier une app de bureau Substances

But : prouver que la modification fonctionne **sans jamais toucher aux données réelles** (le Chrome de Paulo, son
`localStorage`, sa base IndexedDB), puis montrer des preuves (captures, résultats du balayage).

## 1. Construire et préparer l'aperçu

```bash
.claude/skills/substances-verification-app/scripts/construire_et_previsualiser.sh 3     # ou 2, 1
```
Le script reconstruit la version, la copie dans `/tmp/subgestion_apercu/` avec la base de test la plus récente
(`base_test.json.gz`) et rappelle la configuration `subgestion-apercu` (port 7797) à ajouter à `.claude/launch.json`
si elle manque. Puis `preview_start {name:"subgestion-apercu"}` et naviguer vers `http://localhost:7797/SUBGestion3.html`.

Deux entrées de `.claude/launch.json` (fichier propre à chaque poste, hors git) servent ce dossier sur le port 7797 :
`subgestion-apercu` et `subgestion` — celle que le volet d'aperçu de l'app démarre quand Paulo l'ouvre lui-même (14.11.2026 :
elle pointait sur un dossier supprimé, d'où une page « File not found »). Même port = même base. Une seule tourne à la fois :
faire `preview_list` d'abord et, si l'une tourne déjà, utiliser son onglet (démarrer l'autre donne « Port … already in use »).
Le dossier a une page d'accueil `index.html`, écrite par le script, qui renvoie vers l'app : le volet ouvre la racine, pas l'app.
Le script signale l'entrée qui manque ou qui pointe ailleurs. Quand Paulo demande de « charger l'aperçu » : vérifier que le dossier
existe (`/tmp` est vidé au redémarrage du Mac : relancer le script), démarrer l'aperçu, puis `show_pane {pane:"preview"}`.

L'aperçu a sa propre origine (localhost) : sa base est séparée de celle de Paulo. Pour y charger la base de test :
```js
const b=await (await fetch('/base_test.json.gz')).blob(); await lbImport(new File([b],'base_test.json.gz')); location.reload();
```

## 2. Balayer tous les écrans

Exécuter le contenu de `scripts/verifier_ecrans.js` avec l'outil JavaScript du navigateur (il lance le balayage en
tâche de fond), attendre (~0,5 s par écran), puis lire :
```js
[window.__sgFin, window.__sgRes.length, window.__sgRes.filter(x=>/ERR|NAV |VOILE/.test(x)).join('\n')||'tout OK']
```
Chaque ligne indique si l'écran s'est bien ouvert, son titre, les erreurs JS (page et cadre Facturation) et un voile
de fenêtre resté ouvert. Ne pas lancer deux balayages à la fois, ni recharger pendant un balayage.

## 3. Captures et contrôle visuel

- Taille de bureau : `resize_window` 1280×800 ou 1440×900, puis **remettre `desktop`** à la fin.
- Avec une taille émulée, les clics par coordonnées peuvent être décalés : naviguer par JavaScript (`go('aff-mes')`,
  `go('nx-projet', id)`) plutôt qu'en cliquant.
- Une capture prise juste après une action peut montrer l'état précédent : en reprendre une si le résultat surprend.
- Les messages de console s'accumulent d'une page à l'autre : recharger avant de juger, et ignorer les erreurs
  connues et préexistantes (serveur de sauvegarde 7788 absent, `POST /api/commit` 501 des verrous du moteur).
- Naviguer vers un `.pdf` déclenche un téléchargement : afficher les PDF avec une page pdf.js.

## 3 bis. Documents Substances (PDF des documents types)

Après toute retouche de `subgestion3/sg3_docsub.js` (ou des gabarits `OFFRE_TMPL` / `FA_TMPL` de Facturation.html) : rendre les documents types
hors de l'app, dans Chrome sans fenêtre, et comparer.
```bash
python3 -I subgestion3/docsub_banc/preparer.py <atelier hors du dépôt> <export_base.json.gz>
```
puis `<atelier>/harness/rendre.sh tous <atelier>/sorties/x --texte` (bilan : 0 erreur ; PDF, PNG et textes par document), et
`python3 <atelier>/harness/comparer_base.py <dossier>` après `rendre.sh epreuve,reference <dossier>` pour mesurer en-tête, pied, logo et
numérotation contre une page réelle de contrat (écart attendu : 0 pixel). Mode d'emploi : `subgestion3/docsub_banc/harness/LISEZMOI.md`.

## 3 ter. Affaire de travail 99TST (données complètes, fictives)

Pour vérifier un écran avec une affaire remplie de bout en bout, générer **99TST · Immeuble Les Exemples** dans l'aperçu
(jamais dans `SUBGestion3.html`, jamais sur le NAS) : faisabilité, contrats et avenant, 16 factures, 3 937 h, séances, PV,
contrôle des coûts, soumissions, permis, plannings, 203 fichiers dont 46 courriers.
```js
await new Promise((ok,ko)=>{ const s=document.createElement('script'); s.src='/affaire_travail.js?'+Date.now(); s.onload=ok; s.onerror=ko; document.head.append(s); });
AT.generer().then(r=>window.__r=r);   /* ~1 min : ne pas attendre dans l'outil JavaScript, relire window.__r */
```
Attendu : `__r.err` nul et `AT.ctx.verif.n === 0`. Rejouable : l'affaire précédente est retirée d'abord, les identifiants changent.
Panneau masqué (`document.hidden`) : captures en retard d'une étape, lire le texte avec `innerText` ou reprendre une capture.
Détails : `subgestion3/affaire_travail/LISEZMOI.md` ; écarts de l'app déjà connus : `ECARTS_APP.md`.

## 3 bis. Rendre l'onglet de Paulo à l'endroit de sa demande

Après chaque modification, ne pas seulement recharger son onglet (« seed », aperçu 7797) : exécuter d'abord
`scripts/retour_capture.js` (écran, devis ouvert, fenêtre du document, n° de page, gardés dans sessionStorage), recharger,
puis `scripts/retour_restaurer.js` (rouvre le devis, l'onglet Documents, la fenêtre, la page). Vérifier le résultat.
Demande de Paulo du 08.11.2026 : « reviens toujours à la dernière page de la demande de modification ».

## 3 quater. Essais hors du volet d'aperçu (Chrome sans fenêtre)

Paulo travaille dans le volet d'aperçu et ferme les onglets d'essai qui y apparaissent (15.11.2026) : dès qu'il s'y trouve,
essayer ailleurs. `scripts/chrome_pilote.py` pilote un Chrome sans fenêtre (profil et base à part, origine 127.0.0.1:7811) :
scénario en étapes JavaScript, résultats affichés, captures d'écran PNG — mode d'emploi en tête du script.
```bash
A=<atelier hors du dépôt>; mkdir -p $A/www && cp SUBGestion3.html $A/www/essai.html && cp /tmp/subgestion_apercu/base_test.json.gz $A/www/
(cd $A/www && python3 -m http.server 7811 --bind 127.0.0.1 >/dev/null 2>&1 &)
python3 -I .claude/skills/substances-verification-app/scripts/chrome_pilote.py http://127.0.0.1:7811/essai.html $A/cas.js
```
Regarder les captures avec l'outil de lecture d'images. Les essais qui écrivent (dépôts, PDF) restent dans cette base à part.
À la fin, ne recharger l'onglet de Paulo qu'après avoir regardé son état (fenêtre ouverte, saisie en cours).

## 3 quinquies. Tests automatiques (`tests/`)

```bash
python3 -I tests/lancer.py            # tout ; ou un motif : python3 -I tests/lancer.py nas
```
Trois coutures choisies par Paulo (09.12.2026) : serveur du NAS par HTTP sur copie locale, serveur du Mac par HTTP sur copie locale
(fenêtres du Mac simulées), l'app dans Chrome sans fenêtre. Chaque test crée ses copies, ports et profils hors du dépôt et les retire.
Base de test lue hors du dépôt (`SG_BASE_TEST`) : sans elle, les tests qui en ont besoin sont sautés (normal). Mode d'emploi et outillage :
`tests/LISEZMOI.md`. Pas de test écrit sur les PDF ni sur `nas/nettoyer.py` : ils se vérifient comme avant (3 bis, sonde, `nettoyer.py`).

Profil affiché : sur un port d'aperçu de Claude (7796–7799, 7801–7803) l'app s'ouvre en Concepteur ; ailleurs (7811 de `chrome_pilote.py`,
double-clic) en administrateur. Serveur du Mac (10.12.2026) : le Chrome de `tests/outillage.py` retient tout appel d'une page au port 7788
(`nav.appels_bloques()`) ; pour parler à une copie du serveur du Mac : `nav.vers_mac(outillage.ServeurMac(...).demarrer())`. ⚠ `chrome_pilote.py`
(§ 3 quater) n'a PAS cette garde : une page qui appelle 7788 y joint le vrai serveur s'il tourne (fenêtre possible sur le Mac de Paulo).
Pour un essai qui sollicite le serveur du Mac, passer par l'outillage des tests (ou ajouter à `chrome_pilote.py` les options Chrome
`--host-rules` / `--host-resolver-rules` « MAP *:7788 127.0.0.1:<port d'un puits> », comme `Navigateur` de l'outillage).

## 4. Test du mode réel (double-clic, `file://`)

```bash
.claude/skills/substances-verification-app/scripts/sonde_chrome.sh SUBGestion3.html
```
Lance Google Chrome sans fenêtre, profil neuf et temporaire, et affiche `SONDE {…}` : erreurs, écran de démarrage
(base vide attendue), police Akkurat disponible, cadre Facturation chargé (nombre de contrats/factures : 0 attendu depuis le
09.12.2026, Facturation n'ayant plus de données de départ).

Version servie par le NAS : `python3 -I nas/nettoyer.py SUBGestion3.html <sortie hors du dépôt>` doit passer (traces, sites
externes, données du bureau d'après `nas/controle_donnees.txt`, gabarits PDF approuvés) ; les coordonnées du bureau listées
comme « tolérées » sont attendues (décision de Paulo du 09.12.2026).

## 5. Rendre compte

Résumer en français ce qui a été vérifié (nombre d'écrans, absence d'erreurs, captures montrées), ce qui ne l'a pas
été et pourquoi (ex. données réelles inaccessibles), et les limites. Après les tests, remettre l'aperçu dans un état
neutre (taille `desktop`, écran d'accueil) — Paulo reprend souvent l'aperçu là où il est.
