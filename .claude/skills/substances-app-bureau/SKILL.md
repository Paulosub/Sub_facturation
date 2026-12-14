---
name: substances-app-bureau
description: "Développement des apps de bureau de Substances Architectes — Facturation.html, DeltaSub.html et SUBGestion (versions 1, 2, 3 générées par construire.py) : règles du projet, carte des fichiers, recettes pour ajouter ou modifier un module, un écran, une fiche, un menu, et pour produire une nouvelle version. Utiliser ce skill dès qu'une demande touche à l'une de ces apps (modifier, corriger, redessiner, étendre, ajouter un module, « nouvelle version », menu, écran, fiche projet, contrats, factures, heures, devis, Deltaproject…), même si le fichier n'est pas nommé."
---

# Apps de bureau Substances Architectes

Trois familles d'apps HTML autonomes (ouvertes par double-clic dans Chrome, sans serveur ; SUBGestion 3 est aussi servie par
le NAS, avec ouverture de session obligatoire), pour Paulo et l'équipe de Substances Architectes. Interface, code commenté et
réponses **en français**.

| Fichier | Rôle | Se modifie… |
|---|---|---|
| `Facturation.html` | contrats d'honoraires SIA, factures, cockpit, PV de chantier, registres Admin — données `localStorage` `sa_*` (aucune donnée de départ dans le fichier depuis le 09.12.2026) | à la main (source) |
| `DeltaSub.html` | moteur de gestion, reproduction de Deltaproject : 45 écrans, base IndexedDB « DeltaSub » | à la main (source) |
| `SUBGestion.html` (v1) | Facturation + DeltaSub en cadre | `python3 subgestion/construire.py` |
| `SUBGestion2.html` (v2) | DeltaSub seul, interface violette « NX » | `python3 subgestion2/construire.py` |
| `SUBGestion3.html` (v3, **référence**) | charte Substances, menu à gauche, moteur DeltaSub + Facturation en cadre | `python3 subgestion3/construire.py` |

Les `SUBGestion*.html` sont **générés** : ne jamais les éditer, modifier leurs sources (`subgestionN/*`, `DeltaSub.html`,
`Facturation.html`) puis reconstruire. Une modification de `DeltaSub.html` ou `Facturation.html` se propage à toutes les
versions qui les embarquent : reconstruire chacune.

Détails techniques (API du moteur, globales de Facturation, clés de session, internes de SUBGestion 3) :
`references/architecture.md`. Enregistrement entre postes, droits et montants (à lire avant de toucher à un envoi, un droit ou un calcul) :
`references/regles-enregistrement.md`. Recettes pas à pas : `references/recettes.md`.

## Règles du bureau (et pourquoi)

1. **Sauvegarder avant toute modification** : copie `<Fichier>_backup_AAAAMMJJ_HHMM.html` (ignorée par git) ; pour une
   refonte de SUBGestion, copier aussi les sources dans `subgestionN/_backup_…/`. Le dossier est sur le NAS et les apps
   tiennent dans un seul fichier : une erreur de remplacement peut tout casser, la copie permet de revenir en arrière.
2. **Ne jamais committer de données clients** (`facturation_data_*.json`, `deltasub/`, `extraction_deltaproject*/`,
   `Sauvegarde *`, PDF réels, `FA<année>.*`, `<code d'affaire>_*`…) : le dépôt GitHub ne transporte que le code. Le code et les documents
   versionnés (`CLAUDE.md`, skills, modes d'emploi) n'en contiennent aucune : ni données de départ, ni texte de client dans les gabarits PDF ; un
   exemple s'écrit avec l'affaire fictive 99TST, « une affaire » ou « un collaborateur » (décision de Paulo, 10.12.2026). Ni mention
   de l'ancien logiciel : `nas/nettoyer.py` le contrôle et refuse le déploiement (audit du 09.12.2026, section « Sécurité et
   données » de `CLAUDE.md`). Les outils qui exécutent du code de l'ancien logiciel vivent dans `_hors_git/` ; son app installée
   n'est jamais ouverte (licence).
3. **Les PDF reproduisent exactement les documents papier du bureau** (police AkkuratDoc, filets 0,25 pt…) : ne pas
   « améliorer » typographie ou espacements sans demande explicite.
4. **Ne pas fusionner les fichiers sources** Facturation et DeltaSub : l'assemblage se fait par construction (cadre
   embarqué), ce qui évite les conflits de noms entre ~1250 et ~2050 fonctions globales et leurs feuilles de style.
5. **Confirmations : `chConfirm(message, onYes, opts)`** dans Facturation, `confirmDlg` / `dialog` dans le moteur —
   jamais `confirm()` natif (renvoie `false` silencieusement dans certains contextes).
6. **Garder chaque version** quand Paulo demande « une nouvelle version » : nouveau dossier `subgestionN/`, nouveau fichier
   `SUBGestionN.html`, clés de session propres (sinon deux versions ouvertes dans le même Chrome se rouvrent mutuellement
   sur des écrans qu'elles n'ont pas). Quand il demande de « reprendre » ou « modifier » l'app, modifier la version de
   référence après sauvegarde.
7. **Identité visuelle et fonctionnement uniformes** : toute interface suit la charte Substances (skill `substances-charte`),
   Akkurat pour tous les textes ; tout module (moteur, Facturation, écrans propres) utilise les mêmes boutons (bleu nuit /
   contour noir / rouge), les mêmes fenêtres de confirmation (`sgConfirm`, `dialog`), les mêmes messages (`toast`) et les
   mêmes raccourcis (⌘K, « / », ⌥←/→). Un nouveau module de Facturation se règle dans `subgestion3/fx_theme.css`.
   Depuis le 21.10.2026, SUBGestion 3 propose À L'ESSAI les propositions de refonte comme visuels au choix (Papier et
   encre, Brume, Signalétique, Studio nocturne, et Mac depuis le 23.10.2026 ; Réglages ▸ Visuel de l'app ; `subgestion3/visuels_jetons.css`, `visuels.css`,
   `visuels_variantes.css`, `fx_visuels.css`, `sg3_visuel.js`) : tant que Paulo n'a pas choisi le visuel définitif, vérifier
   chaque retouche graphique dans tous les visuels (`sgVisuelAppliquer('<visuel>', true)`) — la charte reste le défaut.
8. **Sécurité des pages** : toute donnée insérée en HTML passe par l'échappement (`esc` dans le moteur et la coquille ;
   `escH`, `escJ`, `sanHtml` dans Facturation) ; le serveur du Mac (127.0.0.1:7788) ne s'appelle que par la fonction de l'app
   qui porte la clé (`sgMac` coquille, `srv7788` Facturation, `ch03dAnnexeMac` moteur) ; un droit de profil se vérifie aussi côté
   serveur du NAS (`serveur_deltasub.py`) — menu et serveur doivent dire la même chose.

## Déroulé d'une modification

1. Comprendre la demande ; si elle est ambiguë sur un point qui change le résultat (quelle version, garder l'ancienne ?),
   demander — sinon choisir le défaut raisonnable et le dire.
2. Sauvegarde (règle 1).
3. Modifier les sources. Remplacements dans de gros fichiers : par script Python avec `assert old in s` (échoue
   bruyamment si la source a changé) plutôt que des `sed` aveugles.
4. Reconstruire (`construire.py` vérifie lui-même ses points d'ancrage et s'arrête s'ils ont bougé).
5. **Vérifier** avec le skill `substances-verification-app` : balayage automatique de tous les écrans, captures, test
   `file://` dans Chrome, et `python3 -I tests/lancer.py`. Un défaut de comportement des serveurs, des droits ou d'un écran se
   corrige test d'abord (skill tdd, coutures de `tests/LISEZMOI.md`). Ne jamais toucher aux données du Chrome de Paulo pendant
   les tests.
6. Documenter : `CLAUDE.md` (architecture, décisions datées) et la mémoire du projet.
7. Résumer à Paulo en français : ce qui change pour lui, ce qui a été testé, les limites — sans jargon inutile.

## Pièges déjà rencontrés

- **Classe CSS `ov`** = voile modal du moteur (`$$('.ov')` détecte une fenêtre ouverte) : ne jamais l'utiliser ailleurs.
  Plus généralement, préfixer les classes de la coquille (`sg-`, `nx-`).
- **Clés de session** : `ds_view` (DeltaSub), `sa_ui_state` (Facturation) sont partagées entre fichiers ouverts dans le
  même Chrome (`file://` = même stockage) : chaque version de SUBGestion remplace ces clés à la construction.
- **`location.reload()`** dans un document écrit dans un cadre (`document.write`) recharge… toute l'app dans le cadre : le
  constructeur le redirige vers la coquille (`parent.sgFxReload`, `parent.sgDsReload`).
- Fonctions du moteur déclarées `function x(){}` = globales réassignables (`go=function…`, `ibtn=…`, `icon=…`) ; les
  `const`/`let` de haut niveau sont visibles par nom depuis un autre script mais pas via `window`.
- Mises en page : la zone de travail dépend du menu → requêtes de conteneur (`@container`), pas de `@media`.
- Polices : Akkurat via `local()` (installée sur les Mac du bureau), jamais embarquée (licence desktop Lineto).
- **Commentaire `//` inséré au milieu d'une ligne** du moteur (fonctions écrites sur une seule ligne) : il avale la suite
  de la ligne et casse tout le script (l'app ne démarre plus). Utiliser `/* … */`, puis vérifier la syntaxe du plus grand
  `<script>` de DeltaSub.html (JavaScriptCore : `osascript -l JavaScript`, `new Function(source)`).
- **Règles jumelles** (écrites deux fois : le serveur du NAS contrôle, la page affiche ; elles doivent dire la même chose) — les
  modifier ensemble et marquer chaque côté « ⚠ JUMELLE de … (fichier) : les modifier ensemble » :
  serveur ↔ `sg3_plus.js` : `SG_DROITS` / `SG_DEFAUTS` ; `_sg_interne` ↔ `sgInterne` ; `sg_contexte` ↔ `sgMesFiches` / `sgMesProjets` / `sgProjetsAssignes` /
  `sgProjetModifiable` ; `sg_refus_ecriture` (documents du chantier) ↔ `sgChantierModifiable` ; `sg_controleur` ↔ `sgControleLigne` ; `sg_tache_droit` / `sg_tache_libre` ↔ `sgTacheDroit` / `sgTacheLibre`, `sg_refus_tache` ↔ `sgTacheCreer` (création) et `figee` de `ptEditCourt` (état, DeltaSub.html), `sg_refus_note_tache` ↔ `ptNotesEditor` (DeltaSub.html), `sg_tache_auteur` (PROPRE) ↔ `ptEditCourt` / `ptEditFull` (DeltaSub.html) ; `sg_salaires` ↔ `sgSalairesVisibles` ; `sg_bancaire` ↔ `sgBancaireVisible` ; `SG_URL_WEB` ;
  `sg_kv_ecrire` (« Suppression d'un élément validé ») ↔ `sgSupprimable`, (clés `SG_KV_LECTURE` et `SG_KV_AFFAIRES` : `sa_affaires`, `sa_affaires_statut` — lues selon le périmètre, écrites avec la validation des contrats ou des factures) ↔ `sgKvMarquesOk` ;
  serveur ↔ `sg3_analyse_heures.js` : `sg_refus_ecriture` (heures et frais) ↔ `ecritContenu` et `sgSaisieProjets` (`sg3_plus.js`) ;
  période bloquée `sg_heures_bloquees` ↔ `hsFrozen` / `tlGelee` (DeltaSub.html) et `bloquee` ; serveur ↔ `sg3_coco.js` : `_sg_fichier_bancaire`,
  `SG_FICHIERS_MOTS` ↔ `SGCC.fichierBancaire`, `FT_MOTS` ; serveur ↔ `sg3_essai.js` : données retirées pendant l'essai
  (`SG_T_SALAIRES`, `SG_T_COUTS`, `SG_T_BANQUE`, `SG_T_BANQUE_DOC`, `SG_BANQUE_CLES`, `SG_COCO_LISTES`, `_sg_fichier_droit` ↔ `fichierOk`) ; serveur ↔ DeltaSub.html : `CH08_MINLEN` /
  `CH08_MAXLEN` ↔ `CH08D_MDP_MIN` / `CH08D_MDP_MAX`, `CH08_SET_DROITS` ↔ `CH08A_RIGHTS`, `SG_T_VERROU` ↔ `CH10C_DOCS`,
  `SG_PROJET_CONTENU` ↔ `PROJ_CONTENU`,
  `RE_DOSSIER_PROJET` et `_sg_fichier_droit` ↔ dossiers de `ch03aDossier` ; serveur ↔ Facturation.html : `RE_NUM_FACTURE` / `sg_numeros_libres` ↔ `nextSeqForYear` / `faNumeroPris`, `_sg_impayee_auto` ↔ marquage de `renderFacturesList`, `_sg_refus_pv` ↔
  `pvSupprimable` / `pvAjoutDe` / `pvSecDel` / `pvLineDel` / `pvMarque` / `pvMarqueEnt`, `_sg_offre_marquee` ↔ `chSetContratFlag` ; `_sg_portee` ↔ `facturesDe` (`sg3_offres.js`) ; page de connexion (`LOGIN_PAGE`) ↔ `SG_POSTE_CLES` ;
  Facturation.html ↔ `sg3_plus.js` : `ckNoteDeFrais` / `ckTTC` ↔ `sgNoteDeFrais` / `sgFactHon`, `faFiger` / `faTvaLegale` ↔ `sgTauxFacture`, `cfcRow` / `cfcPartialRow` ↔ `sgTravauxTTC` ;
  `sans_noms_internes.py` ↔ `FR_TRACES`. Liste à jour : `grep -rn JUMELLE` dans ces fichiers.
- **Dates du moteur : `dfr` pour du HTML, `dfrT` pour du texte brut** (nœud de `h()`, attribut, `textContent`, document, CSV, valeur
  passée ensuite à `esc`) : `dfr` échappe ce qui n'est pas une date, l'échapper de nouveau affiche « &amp; ». Vaut aussi dans la
  coquille ; catalogue de tableau (`sgtabDef`) : `f` = HTML → `dfr`, `v` = texte → `dfrT`. Exceptions : `sg3_avancement.js`, `sg3_icc.js` et
  `sg3_surfaces.js` ont leur propre `dfr`, local.
- **Préfixe de classes et identifiant de `<style>` uniques par bloc** : deux blocs de SUBGestion 3 ont porté le même `<style id="sgce-css">` et les mêmes classes `sgce-*`
  (contrats d'entreprise et contrôle des coûts) — le premier écran ouvert privait l'autre de ses styles. Avant de créer un bloc : `grep` du préfixe et de l'identifiant
  dans `subgestion3/*.js|css`, `DeltaSub.html` et `Facturation.html`.
