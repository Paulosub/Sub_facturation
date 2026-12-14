# Architecture détaillée

Sommaire : 1. Données et stockage · 2. Moteur DeltaSub · 3. Facturation · 4. SUBGestion 3 (référence) · 5. Constructeurs · 6. Profils d’accès… · 7. Sécurité

## 1. Données et stockage

- Tout vit dans le navigateur. En `file://`, Chrome partage `localStorage` **et** IndexedDB entre tous les fichiers
  (vérifié) : `Facturation.html`, `DeltaSub.html` et les `SUBGestion*.html` d'un même Chrome voient les mêmes données.
- **Facturation** : `localStorage` `sa_*` (`sa_contrats`, `sa_factures5`, `sa_affaires`, `sa_heures`, `sa_collaborateurs`,
  `sa_adr`, `sa_pv_data`…) ; plus de données de départ dans le HTML (retirées le 09.12.2026, copie hors git
  `facturation_data_depart_20261209.json`). Sauvegardes disque via `fact_backup_server.py` (port 7788, 127.0.0.1, clé
  `X-SG-Cle` par origine, voir § 7) ; export/import JSON `facturation_data_*.json`.
- **Moteur (DeltaSub)** : IndexedDB « DeltaSub », magasin `rec` clé `[t,id]` → `{t,id,s,v}` (index `t`), magasin `meta`
  (`info` {seq, source, imported}, `ids`, `tables`). Modèle = celui de Deltaproject : une collection par table Derby
  en minuscules (`project`, `contactowner`, `contact`, `staff`, `timelog`, `projectmember`, `projectphase`,
  `projectcost`, `projectcontract`, `costestimate`, `costcontrol`, `costplanning`, `modele`…), champs en MAJUSCULES.
  `CONTACTOWNER` = entité (personne : NAME1 nom, NAME2 prénom), `CONTACT` = adresse. ⚠ `TIMEMONTH`, `DATEMONTH`,
  `TARGETHOURS0..11` : mois **0 à 11**. `PROJECTSTATECODE` 1 Configuration · 2 En cours · 3 En attente · 4 Terminée · 5 Archivée.
- Clés de session : Facturation `sa_ui_state` ; v1 `sa_ui_state_sg` + `ds_view` ; v2 `nx_view`, `nx_pins`, `nx_recent`,
  `nx_open`, `nx_mini`, `nx_arg` ; v3 `sg3_view`, `nx_pins3`, `nx_recent3`, `nx_open3`, `nx_mini3`, `nx_arg3`, et
  Facturation embarquée `sa_ui_state_sg3`.

## 2. Moteur DeltaSub (`DeltaSub.html`, script unique `'use strict'`)

- Données : `DS.all(t)`, `DS.get(t,id)`, `DS.by(t,champ,valeur)` (index mis en cache), `DS.save(t,rec)`, `DS.del(t,id)`,
  `DS.commit(ops)`, `await DS.need([tables])` pour les collections lourdes (`HEAVY` : costestimate, costcontrol,
  costplanning, modele, modeledocument, image, arriereplan…), `DS.on(fn(tables))` pour réagir aux changements,
  `DS.seq`, `DS.linfo`. Base du bureau (`DSB`) : seuls le premier chargement et le relevé (`poll`) avancent `DS.seq` ; `DS.need` ne le touche
  pas, sinon les modifications des autres postes seraient perdues. Import/export : `lbImport(file)`, `lbImportDlg(first)`, `lbExport()`.
- **Version lue (10.12.2026)** : chaque enregistrement rendu par `DS` porte la version lue (`DS_LU`, clé Symbol jamais enregistrée ni envoyée) et la
  transmet à ses copies `{...r}` et `Object.assign({}, r)` ; `DS.commit` l'envoie (`bseq`). Si un autre poste — ou un autre onglet en base locale — a enregistré
  entre-temps : conflit annoncé (`e.conflict`), version à jour affichée, rien n'est écrasé. **Une copie par `JSON.parse(JSON.stringify(r))` (ou
  `structuredClone`) perd la marque** : sans elle, c'est la version COURANTE qui part et l'autre poste est écrasé en silence. Après une telle copie :
  `dsLu(copie, r)`, ou donner `bseq` (version notée à l'ouverture : `DS.S[t][id]`). Document ouvert qui s'enregistre au fil de la saisie : un envoi à la fois ; sans
  réponse du serveur (`dsSansReponse(e)`), `dsAttendre(t, id, libellé, valeur, renvoyer)` garde la saisie et la renvoie au relevé suivant.
- Relevé automatique d'une page (minuterie) : l'ajouter à `CH08_RELEVES` (`serveur_deltasub.py`), sinon il compte comme une activité et la session d'un poste
  laissé ouvert ne se ferme jamais.
- Navigation : `go(id, arg)` ; `VIEWS[id] = {render(main, arg, id), refresh(tables), leave(), tools(), search(q)}` ;
  `VIEW = {id, v, arg}` (vue courante) ; `NAV` (arbre d'origine, masqué dans SUBGestion).
- Composants : `h(tag, attrs, ...enfants)`, `esc`, `num(v, déc)` (1'234.50), `dfr` (JJ.MM.AAAA), `diso`, `today()`,
  `toast(msg, err)`, `dialog({title, body, buttons:[{t, pri, fn}]})`, `confirmDlg(msg)`, `popMenu(ancre, items)`,
  `closeMenus()`, `phead(boutons, {count, search})`, `grid(el, {cols, rows, sel, onSel, onDbl, sort})`, `ibtn({i,t,fn,menu})`,
  `icon(nom)` (jeu `ICO`, viewBox 16), `seg(libellés, actif, fn)`.
- Référentiels : `ME.u` / `ME.staff`, `staffName`, `staffList(tous)`, `ownerName`, `contactName`, `projLabel`, `projState`,
  `projMO`, `PSTATE`, `ROLES`/`teamRole`, `OWNER_T`, `ADR_T`, `tlDate`, `tlKey`, `dayKey`, `mondayOf`, `isoWeek`, `MOIS`,
  `MOISL`, `pcAmount` (frais).
- Fenêtres métier : `editProject(p?)`, `cfgMembers(p)`, `cfgPhases(p)`, `cfgActivities(p)`, `cfgRates(p)`,
  `cfgSubprojects(p)`, `editOwner(o?, type)`, `editContact(c?, owner)`, `editCost(r?, pre)`.
- Barre de menus d'origine (Fichier, Réglages, Aide) : `ch10aModel(ch10aCtx(false))` → éléments, `ch10aRun(action, arg)`.
- **Base du bureau (NAS, 07.10.2026)** : si la page est servie par `serveur_deltasub.py` (`/api/ping` → `bureau:true`),
  `dsBureau()` remplace les méthodes de `DS` par `DSB` (serveur partagé, conflits 409, `DS.poll` toutes les 4 s, comptes CH-08) ;
  tester avec `dsEstBureau()`. SUBGestion 3 : `SGKV` (fin de `sg3_plus.js`) synchronise les données Facturation (`/api/kv`) : écriture du cadre notée au moment même
  (`sgKvCadreEcrit`, par l'enveloppe de stockage posée à la naissance du cadre, `sgCadreNe`), envoi 0,7 s après, relevé toutes les 5 s ; l'événement `storage`
  n'envoie rien.
  Depuis le 09.12.2026, ouverture de session toujours exigée pour la base du bureau (§ 7).
  Installation et exploitation : `nas/LISEZMOI.md`. Test local : config `nas-test` (port 7796, base dans /tmp/nas_test).
- Restes « serveur » : verrous `POST /api/commit` (CH-10c), dépôt de fichiers `/api/file`, PDF `/api/pdf`, modèles
  `/api/modeles/zip` — inactifs en mode local (erreurs 501 en aperçu http : préexistantes).

## 3. Facturation (`Facturation.html`, script classique non strict)

- Panneaux `#panel-<onglet>`, `goTab(onglet)`, `goBack()`, `currentView`, `VIEW_PARENT`, `VIEW_TITLE`, en-tête `#hdr`.
- Onglets : `contrats`, `calchono` (calcul d'honoraires / contrat), `factures`, `saisie`, `cockpit`, `cockpit2`, `backup`,
  `pv-chantier`, `carnet`, `controle-cout`, `devis`, `feuille-heures`, `rapport`, `affaires`, `collaborateurs`, `heures`,
  `import-delta`, `analyse-globale`, `affaire-detail`, `collab-detail`, hubs `hub-*`, `home`.
- Globales : `contrats`, `factures` (`let`), `editContratCalc(id)`, `newContratCalc()`, `newFacture()`,
  `editFactureSaisie(id)`, `chConfirm`, `toast`, `uiSaveState`. Facture : `num`, `type`, `date`, `ech`, `statut`
  (`Payée`/`Impayée`…), `date_paiement`, `contrat_id`, `cl_nom`, `_ttc`, `_fttc`. Contrat : `id`, `affaire` (code = numéro
  d'affaire), `nom`, `projet`, `httc`, `envoye`, `signe`, `annule`, `termine`.
- Numéro de facture (21.10.2026) : `updateInvNum` ne numérote que les NOUVELLES factures ; facture déjà enregistrée
  (`faFactureEnregistree()`) : numéro et description gardés, un type choisi dans la liste ne change que le code final.
  Confirmations de suppression : `chMsgSupprContrat(c)` (contrats), `deleteFacture` (une seule facture retirée).
- Cockpits (21.10.2026) : plus de données écrites dans le code ; `ckCompute(Y)` (Cockpit) et `ck2Compute(Y)` (Cockpit analytique) partagent
  `ckBase()` {F factures comptées, parC facturé par contrat}, `ckFactOk`, `ckTTC`, `ckPayee`, `ckContratTTC`, `ckEnCours`, `ckEngage`,
  `ckReste`, `ckYM` — toute nouvelle carte doit passer par eux (mêmes chiffres partout). Couleurs d'années : `ckYC(y)`.

## 4. SUBGestion 3 (`subgestion3/`)

- `construire.py` : DeltaSub.html → feuille de style remplacée par `sg3.css`, cadre remplacé par la coquille (menu
  `#nx-side`, en-tête `#nx-head`, barre contextuelle `#nx-sub` contenant `#bar/#tools/#search`, `#body` avec `#main` et
  `#fx-layer`), `#top` et `#side` conservés mais masqués (le moteur y écrit). Facturation embarquée gzip + base64
  (`#fx-src`) avec `SG_EMBED`, sans `#hdr`, pont `goTab → parent.sgFxOnTab`. Logo : `logo_substances.svg` (`__LOGO__`).
- `sg3.js` :
  - `SG_DOM` = domaines `{k, t, ico, d, items:[{v, t, ico, d, hero?, reg?, hide?}]}` → menu (`sgSide`), en-tête
    (`sgNav`), vues d'ensemble `dom-<k>` (tuiles + chiffres `sgFigs(k)`), palette ⌘K (`nxPalIndex`). `NX_VIEW[v]` = {d, t, it}.
  - `go` enveloppé : historique (`NX.hist`, `nxHist(±1)`), arguments des fiches mémorisés (`nx_arg3`), `sgNav()`.
  - Écrans propres : `nx-home`, `dom-<k>`, `nx-projet` (arg = ID projet), `nx-contact` (ID entité), `nx-collab` (ID
    membre), `nx-data`. Aides : `nxPage(main, html)` (+ `data-go`, `data-ref="p:ID"`, `data-fn` → `page._fn`), `nxCard`,
    `nxKpi`, `nxBars`, `nxMiniBar`, `sgIntro`, `nxSvg(icône)` (jeu `NXI`, viewBox 24).
  - Facturation : vues `fx-<onglet>` créées pour chaque élément `v:'fx-…'` de `SG_DOM` ; arguments `new`, `c:<id>`,
    `f:<id>`, `sync` ; `fxEnsure()` (charge le cadre), `fxData()` → {c: contrats, f: factures}, `sgFxReload()`.
  - Barres d'outils : `ibtn` enveloppé (libellé `SG_LBL` sous l'icône ; masqué si la barre < 560 px via `@container`).
  - Favoris `nxTogglePin(k,id)`, récents `nxRecent`, menu réduit `nxMini()`.
  - Fonctionnement commun : `sgConfirm(message, onYes, opts)` et `sgAlert(m)` (fenêtres du moteur) ; dans le cadre,
    `toast`/`chConfirm`/`alert` de Facturation y sont redirigés (pont `FX_PONT` de `construire.py`) ; bouton « Fiche »
    `#sg-ctx` (`sgCtxSync`, `sgLigneRef` : ligne `tr[data-k]` reconnue comme projet / entité / membre).
  - Graphisme commun de Facturation : `subgestion3/fx_theme.css` (préfixe `html body`, `!important` contre les styles en
    ligne ; jamais `.offre-page` ni les aperçus PDF).
- `sg3_plus.js` (concaténé après `sg3.js`) : améliorations 1–10, chacune dans un bloc `/* ═══ N. … */`. Elles s'ajoutent
  en **enveloppant** les fonctions existantes (`go`, `grid`, `ibtn`, `popMenu`, `dialog`, `fxEnsure`, `nxFoot`, `sgSide`,
  `nxPalIndex`, `nxNewMenu`, `VIEWS[…].render`) : garder ce principe, une enveloppe = un `{ const x0=x; x=function(){…} }`.
  - Données propres : IndexedDB « SUBGestion » (`SGDB.get/put/cles`, magasins `reglages`, `fichiers`) ; serveur de
    sauvegarde `SG_SRV` (`sgSrv()` → `SAUV.srv`), routes `/gestion/sauver|liste|lire`, `/fichiers/ranger|lire`, `/html2pdf`.
  - Sauvegarde : `sgSauver(manuel)` (destination vérifiée d'abord), `sgSauvAJour()`, `sgSauvEchec()` (échec + modifications en attente →
    étiquette rouge du pied du menu, point « Sauvegarde en échec » de `sgATraiter`, carte d'accueil `#sg-at`), `sgSauvAff()`.
- `sg3_visuel.js` (bloc 22, après `sg3_plus.js`) : visuels de l'app à l'essai (`SG_VISUELS`, `sgVisuelAppliquer`, jeux d'icônes) ; feuilles
  `visuels_jetons.css`, `visuels.css`, `visuels_variantes.css`, `fx_visuels.css` (règles limitées à `html[data-visuel]`).
- `sg3_annuaire.js` (bloc 23) : Contacts ▸ Annuaire (`adr-entites`) ET Fiche contact (`nx-contact`) = même écran — fiche
  pleine page + liste escamotable (`SGA`, `sgaRendre`, `sgaFiche`, `sgaTiroir`, `sgaMenu`, `sgaSections`) ; styles `.sga-*` en fin de
  `sg3.css`. Les fonctions du moteur (editOwner, editContact, delOwner…) restent celles de DeltaSub.html.
- `sg3_affaire.js` (bloc 24) : `sgEpOrga(p,{numero,equipe})` — phases, activités et tarifs d'une affaire en tableaux modifiables
  sur place, sur brouillon (`brancher`, `valider`, `ops`, `majEquipe`, `majNumero`) ; styles `.sg-epo-*`. **Non branché** depuis le
  23.10.2026 (retiré de « Éditer l'affaire » à la demande) : gardé et testé pour d'autres chapitres, mode d'emploi en tête du fichier.
- `sg3_temps.js` (bloc 25) : chapitre Temps, visuel « épuré » — colonne des collaborateurs refaite (`sgtDecorer`, `sgtStats`,
  `sgtIni`, MutationObserver sur `#main`), lignes de total `.sgt-tot` ; styles `html[data-vdom="temps"]` et `.sgt-*` en fin de `sg3.css`.
- `sg3_controle.js` (bloc 26, en dernier) : Temps ▸ Contrôle des heures (`VIEWS['nx-controle']`, entrée de menu ajoutée après la Feuille
  d'heures, `SG_VUE_DROIT['nx-controle']`) — semaine | mois, par collaborateur | par projet (`sgcPeriode`, `sgcJours`, `sgcEngage`,
  `sgcCompte`, `sgcCellule`, `sgcEtatHtml`, `SGC_ETAT` : 0 Saisi et 2 Corrigé = à contrôler, 1 Refusé, 3 Approuvé), prévues `hrMaps`,
  approbation en bloc (`DS.commit` TIMELOGSTATECODE 3 après `sgConfirm`), redessin `dessiner()` / `refresh(ts)` ; fenêtre du moteur
  `ctlTimeCheck(p,o)` (DeltaSub.html) : sans affaire avec `o.staffs`, `o.peut(r)`, `o.staff`, `o.date`, `o.titre`, `o.boutons` ; sans
  options = fenêtre d'origine du Controlling. Réglages `sg3_controle` {mode, d, vue} ; styles `.sgc-*` en fin de `sg3.css`.
- `sg3_feuille.js` (bloc 27, en dernier) : Temps ▸ Feuille d'heures, nouvelle présentation — `VIEWS['h-saisie'].render` / `draw` remplacés
  (outils et `refresh` du moteur gardés) : semaine = `hsWeek` du moteur habillé par `sgfhHabiller` / `sgfhBloc` (gestes intacts : `.tlb`, `.tlrs`,
  glisser, ⌥ copie, `hsOverlap`), mois = `hsMonth`, Journal = `sgfhJournal` (`sg3_fh_vue`) ; en-tête `sgfhTete` (▾ `ch08bMyStaffs`), chiffres
  `sgfhKpis`, couleurs `sgfhCouleurs` (`SGFH_PAL`, `SGFH_COL`), couloirs `sgfhCouloirs`. L'archive `h-saisie-archive` a été supprimée le
  24.10.2026 (l'enveloppe de `go` la ramène vers `h-saisie`). Styles `.sgfh-*` en fin de `sg3.css`.
- `sg3_inscription.js` (bloc 28, en dernier) : fenêtre de saisie d'une inscription d'heures redessinée — enveloppe de `hsEdit` (moteur) puis
  `sgieHabiller(dlg)` : éléments du moteur déplacés tels quels (listes `grid`, champs, boutons radio cachés), sections 1 Quand, 2 Projet et
  activité, 3 Phase, 4 Détails, résumé tenu à jour (`maj`), choix en cours et « obligatoire » au-dessus des listes. Styles `.sgie-*` en fin de `sg3.css`.
- `sg3_docsub.js` (bloc 30, concaténé en dernier, après `sg3_contacts.js`) : Bibliothèque ▸ Documents Substances. `sgDsPdf(R, rep, o)` =
  moteur PDF autonome (pdf-lib ; aucune variable extérieure, recréé dans le cadre Facturation par `w.Function('return ('+sgDsPdf.toString()+')')()`) :
  partie A papier (en-tête, pied, logo noir / gris, numérotation, constantes `PAP`, `ctx.nouvellePage`), partie B contenu (toutes les bandes .dpdoc,
  `SG_DS_CHAMPS`) ; partie app sous garde `typeof SG_DOM!=='undefined'` : vue `nx-docsub`, `SGDS`, `SGDS_REGLES` (familles), styles
  `#sg-docsub-css` / `.sgds-*`. Chargé seul (banc), le fichier n'ajoute que `sgDsPdf`. Banc : `subgestion3/docsub_banc/` (`preparer.py`, puis
  `harness/rendre.sh`). Option `o.jobs` (bloc 31) : exemplaires avec données (champs, tableaux, montants en rouge, numérotation par exemplaire).
- `sg3_impressions.js` (bloc 31, après `sg3_docsub.js`) : impressions au papier des contrats. Enveloppe `svDpHTML` (repère `/*sgimp:<id>*/`,
  `SGIMP.memo`), `ch03bView` (PDF dans le cadre), `ch03aApi('/api/pdf')` (PDF du document repéré), `svDpPrint`, `svbDpPrint`, `mgPrint` ;
  `sgImpPreparer` met les valeurs en texte dans l'app, `sgDsPdf` dessine. La vue `tpl-documents` n'est pas touchée.
- `sg3_avancement.js` (Avancement des prestations, `imDomain` enveloppé) puis `sg3_offres.js` (bloc 32,
  concaténé en dernier) : page du projet ▸ Offres d'honoraires (toutes les offres de Facturation de l'affaire), Contrats honoraires (signés
  seulement), Factures (factures de l'affaire, chiffres, situation par rapport aux heures en lecture seule ; PDF d'une facture
  `fx-factures fv:<id>`). `feDomain`, `ctDomain`, `ivDomain` enveloppés (écrans d'origine `anc-*` retirés le 09.12.2026, données gardées dans la base). Créer un contrat = `fx-calchono newaff:<n°>` (jamais `ctEdit`). `window.SGOF`.
  ⚠ `c.hht` d'un contrat de Facturation est NET (rabais et arrondi compris) ; `calcF` (saisie de facture) applique encore `c.rabais`.
  Depuis le 01.11.2026 au soir, ces actions posent le cadre Facturation SUR la page du projet (`allerFx` → `dans` : `#fx-layer.sgof-dans`
  placé sous une barre `.sgof-emb-bar`, état `EMB`) au lieu d'ouvrir les écrans fx-* ; `go`, `sgFxOnTab`, `sgFxHome`, `sgVerrouiller` enveloppés
  (le cadre est retiré à toute navigation). Offres d'honoraires (toutes les offres de l'affaire) et Contrats honoraires (signés) = liste de
  Facturation filtrée par `window.SG_CONTRATS_FILTRE` {f, vide}
  (respecté par `renderContratsTable` de Facturation.html, remplace le filtre des archivés). Dans le cadre : `newContratCalc`, `closeOffre`,
  `renderContratsTable` enveloppés une fois (`w._sgofDans`).
  - Clés : `sg3_sauvegarde`, `sg3_liens`, `sg3_heures_reprises`, `sg3_reunion`, `sg3_renta_tous`, `sg3_fiche_onglet`,
    `sg3_fiche_per`, `sg3_minuteur`, `sg3_acces` (+ `sessionStorage` `sg3_ouvert`).
  - Utiles : `sgRenta(p, fxData(), sgTaux())`, `sgContratsDuProjet(p, D)`, `sgProjetDuContrat(c)`, `sgInterne(p)`,
    `sgSaisieRapide({projet, staff, debut, fin})`, `sgAjouterFichiers(p)`, `sgVisionneuse(blob, nom)`, `sgDeverrouiller()`,
    `sgFinVerrou()` (montants à masquer), `sgLib(texte)` (Affaire → Projet), `sgDomDe(vue)` (clé du domaine :
    `NX_VIEW[v].d` est l'OBJET domaine ; `nxDomVue(vue)` de sg3.js tient compte de `it.dom`, domaine d'origine d'un écran rangé dans
    le menu d'un autre chapitre — ex. les modules Temps du sous-menu Réglages ▸ Temps : droits, code d'accès et `data-vdom` d'origine).
  - pdf-lib vit dans le cadre Facturation (`FX.w.PDFLib`) : lui passer des tableaux du cadre (`w.Array.of(…)`,
    `new w.Uint8Array(…)`), sinon « must be of type Array ».

## 5. Constructeurs

Chaque `construire.py` fait des remplacements exacts (`remplacer(s, old, new, n)`), s'arrête avec un message si un point
d'ancrage a disparu (la source a changé), puis écrit le fichier généré à la racine. Après une modification de
`DeltaSub.html`, lancer les trois ; après `Facturation.html`, v1 et v3.

## 6. Profils d'accès, validation, CCT, contrats, RH, français seulement (07.10.2026)

- `sg3_plus.js` bloc 11 : `SG_DROITS` / `SG_DEFAUTS` (⚠ identiques à `serveur_deltasub.py`), `SG_ACC` (profil de la session,
  `/api/session` → `acces`), `sgDroit(k, niveau)`, `sgAdmin()`, `sgVueOk(v)` (menu, palette, et remplace `ch08bViewOk`
  quand les profils sont actifs), `sgMesProjets()`, `sgSalairesVisibles()` / `sgBancaireVisible()` / `sgSelonCout(avec, sans)` (montants liés aux salaires,
  IBAN : règle dans `CLAUDE.md`, « Sécurité et données »), `sgControleVoir|Perim|Peut|Ligne` (contrôle des heures et des frais), validation (`sgEnAttente`, `sgDecider`,
  `nx-valider`, `sgFxValidation` dans le cadre), `nx-situation`, `nx-profils`, `sgCouleur`, `sgPvAuteur`.
  Bloc 12 : coût de revient (`sgCrParam`, `sgCrStaff`, `sgCrTout`, `nx-coutrevient`). Bloc 13 : CCT vaudoise (`SG_CCT`,
  `SG_FERIES_VD`, `sgFeriesVd`, `sgCctAnnee`, `sgCctAuto`, `nx-cct`, `sgBoucler`, `nx-bouclement`).
- Serveur NAS (`serveur_deltasub.py`, section « Profils d'accès SUBGestion ») : `sg_contexte(h, c)` (None = administrateur, ou
  base d'essai du Mac sans mot de passe), `SG_IDX` (enregistrement → projet / collaborateur, tenu à jour dans `commit()`),
  `sg_garder` (filtre de `dump_json(…, garder=)`), `sg_refus_ecriture`, `sg_kv_lire` / `sg_kv_ecrire` (fusion hors
  périmètre, `_validation`), `sg_valider`, `sg_couts` (administrateur seulement). Collections réservées : `SG_T_SALAIRES`, `SG_T_PLANIF` et `SG_T_OFFRES` (Concepteur seulement ; champs servis aux autres : `SG_PLANIF_LUS`), `SG_T_BANQUE`, `SG_T_BANQUE_DOC`.
- Bloc 14 : contrats de travail (`sgCtrAll`, `sgCtrEnVigueur`, `sgOccAu`, `sgPreavis`, `sgDecompteSortie`, documents).
  Bloc 15 : domaine « Ressources humaines » (`SG_DOM` « rh », protégé par le code : « rh » dans `SG_ACC_DEF`, `rhVu`) —
  `sgEngagement`, `sgEngageAu`, `sgOccMois`, `sgRhEcheances`, `sgRhChiffres` (vue d'ensemble), `nx-occupation`.
  Bloc 16 : français seulement — `sgFrSeul(mode)` (« auto » au démarrage, « manuel » depuis Réglages ▸ Données),
  `sgFrReste()`, `sgSauverAvant(motif)` (NAS : `POST /api/sauvegarder` ; local : `sgSauver(true)`), `SG_FR_ADM_T` (comptes et
  fonctions sautés sans le droit « gestion des utilisateurs »), marque `sg_meta/francais`.
  Bloc 17 : apports de projets — `SG_COMM_DEF` / `sgCommDe` (paliers du contrat de travail, aussi `sgDocPc` / `sgDocMt` pour son
  texte), `sgCommCond(sid, date)`, `sgCommTaux`, `sgTravauxTTC(contrats)`, `sgApportCalc(a, D, taux)` (sur `sgRenta`),
  `sgApportsParStaff`, `sgApportSerie` + `sgCourbeCHF` (évolution), `nx-apports`, `sgApportDlg`, `sgVersementDlg` ;
  `sgATraiter` enveloppé (« Commissions d'apport à verser ») ; collection `sgapport` dans `SG_T_SALAIRES` du serveur.
- Contrôle des coûts (moteur) : éditeur `ccEditor` (sections `CC_SECS`, `draw()` par chapitre, état `CCV` ; `CCV.docs` = volet « Documents »
  d'une section, ouvert depuis le menu léger sous DOCUMENTS : `ch01aDocNode(s, side, redraw, CC_SEC_LIB[s])`, 13.10.2026), chapitre DOCUMENTS =
  `ccDocsDraw(pane,E,G)` + `CC_DOC_SOUS` (dépôt CH-03 : `ch03aDossier/ch03dCocoDossier`, `ch03aFichiers`, `ch03aDeposer`, `ch03aOuvrir`,
  `ch03aTelecharger`, `ch03cSupprimerDlg`, `ch03cSuivre`, lecture seule `ch03dLecture`) ; `G` = grille du menu Fonctions, tri/sélection
  dans `CCV.docsSt` / `CCV.docsSel` ; sans dépôt possible (`ch10cLocal()` sans `window.SG3_FICHIERS`) : lecture seule.
- Navigation SG3 (18.10.2026) : chapitre Affaires (`affd-*` = copies `Object.create` des écrans du moteur), Projets ▸ Mes projets =
  `nx-mesprojets` (liste) → `nx-pdom` (domaines en tuiles, puis domaine en pleine page via `domainView`) ; `sgCatProjet` (titre) pour
  les chiffres de la vue d'ensemble Projets (`VIEWS['dom-projets']` du bloc 20 : tuiles `SG_CATS`, ligne des tâches à carrés de couleur
  `.sg-pv-tch .k` / `.sg-patch` — vert ouvertes, rouge urgentes —, modules sans le groupe « Tâches »).
- Controlling des affaires (moteur, 18.10.2026) : `VIEWS['aff-controlling']` (liste | tuiles `CTL_TILES`, barre `tools()`), fenêtres
  `ctlTimeCheck` (agenda semaine en revue, `CTL_W`), `ctlCostCheck` (mois en revue, `CTL_F`), `ctlAnalyse(p,t)` (six listes, filtres, pied à
  trois menus) ; rapports `ctlSummary` / `ctlGroupRows` / `ctlSumCols`, `ctlReport` → `ctlJournal` / `ctlCostReport`, `ctlStaffReport`,
  `ctlDocHTML` ; statuts `ctlFlag`, commentaire `ctlComment(o,t)`, document d'analyse `ctlPrint` (modèle) ; `CT.live` + `DS.on` pour
  redessiner la fenêtre ouverte. Préfixe `ctl` (le préfixe `ct` appartient aux contrats).
- Appels d'offres (moteur, lot 3a `svd*`) : chapitres / articles libres (`svdChapterRuleLibre`, `svdResPos(ctx,{libre:true})`) et
  bibliothèque d'articles `svbiblio` (`SVB_T`, `svbUnit` = pseudo-unité, `svbMerge` / `svbSave` / `svbSaveSafe`, `svbFill`, `svbRemove`,
  `svbImportDlg` / `svbInsert`) ; catalogue « Perso » sur la bibliothèque par défaut. Menu « + » : Nouveau chapitre, Nouvel article,
  puis la réserve. Pas de numéro d'ordre ni de choix du standard (18.10.2026).
- Visionneuse SG3 `sgVisionneuse(blob, nom, {interne})` : liste blanche (PDF, images `<img>`, texte en cadre `sandbox`) ; HTML seulement
  `interne` (documents de l'app, `sgDocOuvrir`) en cadre `sandbox="allow-same-origin allow-modals"`. Ne jamais afficher un fichier
  déposé dans un cadre de même origine sans `sandbox` (il lirait la base et la session). `sgDossierLib(dossier)` = titre lisible.
- Sécurité de la version servie (10.10.2026) : bibliothèques PDF intégrées dans `Facturation.html` (blocs `data-vendor`, copies de
  référence dans `subgestion3/vendor/`, empreintes SHA-256 `VENDOR_SHA256` vérifiées par les deux `construire.py` ; pdf.js :
  `isEvalSupported:false` + worker partagé + `pdf.destroy()` après chaque aperçu), `nas/nettoyer.py` (`RETRAITS`, `RENOMMAGES`, `controle_traces`, `HOTES_ADMIS`), serveur `ip_client` / `acces_ok` /
  `relais_https`. Vérifier la page NETTOYÉE (et pas seulement la source) : sonde file:// + aperçu + balayage sur
  `/tmp/subgestion_apercu/SUBGestion3_nas.html`.
- Bloc 18 : vidé le 09.12.2026 (chapitres provisoires « (ancien) » retirés ; la collection `sganalyse` reste dans la base). Bloc 19 : clic droit — `sgMenuAt(x, y, items, ligne)`, `sgMenuPanneau(items)` (items `{t, fn, dis, chk, danger,
  sub}`), `sgCtxMenuDe(cible)`, `sgCtxBarre`, `sgCtxBoutons`, `sgCtxActionsLigne`, `sgCtxRef`, `sgCtxCopie`, `sgCtxCadre(w)` ; `ibtn`
  enveloppé (`el._sgB` = définition du bouton) ; `closeMenus` enveloppé (retire le contour de la ligne).
- 19.10.2026 (`sg3_plus.js`) : vue d'ensemble Projets — menu déroulant « Tâches » (`.sg-pv-tk`, tuiles comme les modules, pastilles
  `sg-pt` verte / rouge, listes En cours / Urgent / Réglé) ; collaborateur : `sgCollabSeul()`, `SG_ETATS_COLLAB` (projets en cours seulement),
  `SG_ONGLETS_COLLAB` (onglets du tableau de bord) ; `sgPhaseActuelle(p)` / `sgPhaseLib` (phase d'après la feuille d'heures) ;
  `sgPhasesGraph(p)` (Vue d'ensemble : heures prévues / effectuées, échelle `sgEchelle`, libellés `sgPhNom`) ; `sgMoisGraph(months)` (heures par mois en HTML, moyenne) ; `sgHr` (heures entières) ; `sgContratParPhase(p)` (contrat HT / TTC par phase SIA, `sgSiaGroupe`) ;
  onglet « Phases contrat » (`dessiner(C)` dans `sgOnglet`, marge, honoraires / h, coût de revient / h, comparaison `.sg-db` ; coût et marge
  selon `sgSalairesVisibles`) ; `sgMontantsVisibles` (honoraires, facturé, encaissé des cartes) ; « Français seulement » sans confirmation (`sgFrSeul`) ; `sg3.js` : dernier écran rouvert avec son
  paramètre (`sg3_vue_arg`).
- Bloc 21 (20.10.2026) : page du projet ▸ modules **Projet** et **Faisabilité** (`SG_PMOD`, `SG_PMOD_G`, `sgPdomModules`, `sgPdomModuleCompte`,
  `sgPdomModulePage` → `sgOnglet(p,'projet'|'faisa')`, arg `<id>|Projet|<rubrique>`) ; **Parcelle & règlements** `nx-faisa` (arg = ID projet) :
  collections `sgfaisa` (ID = ID projet) et `sgfaisatexte` (`<projet>:<source>`, dans `HEAVY`), `sgFzRec` / `sgFzSave`, relais `sgFzRelaisFetch` (`/api/proxy` en mode bureau, sinon `/proxy` du Mac par `sgMac`) /
  `sgFzFetch` (direct pour *.geo.admin.ch), `sgFzChercherAdresse`, `sgFzIdentify`, `sgFzParcelle`, `sgFzGeoAdmin` (`SG_FZ_COUCHES`), `sgFzRdppf`
  (XML OeREB 2.0 : `sgFzXe/Xc/Xt/Lt`), `sgFzDocsRdppf`, `sgFzTelecharger(Dlg)`, `sgFzTraiterPdf` (dépôt `Faisabilité/Règlements` + `sgFzPdfTexte`
  par pdf.js du cadre), `sgFzArticles`, `sgFzScanner` / `sgFzPreRemplir` (`SG_FZ_MOTS`, `SG_FZ_RDPPF_TH`), `sgFzRechercher`, `sgFzContrainteDlg`,
  `sgFzDessiner`, `sgFaisaFiche` (document `SG_FZ_DOC_CSS` → `sgDocOuvrir`). Serveurs : `/proxy` (fact_backup_server.py, par `sgMac`) et
  `/api/proxy` (serveur_deltasub.py), même bloc « relais commun » recopié à l'identique entre ses deux repères (`proxy_lire`) ; `sg_refus_ecriture` : `sgfaisa` / `sgfaisatexte` = règle de `depotfichier`.
- Moteur : `nmFr`, `trFr`, `TRAD_FR` (français seulement) ; `frSeulOps()` → {ops, n} et `frSeul(ops)` (lots de 400) :
  nettoyage de la base (libellés, modèles, documents types, gabarits, catalogues ; `FR_CAT_DE` / `FR_CAT_NOM` pour eBKP-T) ;
  `holidayDate` TYPECODE 3 = Lundi du Jeûne fédéral ;
  `pubHolidays(y)`, `hrMaps`, `hrHoliday`, `targetFor` (soldes d'heures et de vacances, sémantique Deltaproject :
  `TARGETTIMEREDUCTION` = report d'heures sup., `HOLIDAYBALANCE` = droit de `HOLIDAYBALANCEYEAR`).

- **Refonte d'ensemble du 15.11.2026** (référence = le devis général ; détail daté dans CLAUDE.md) — outils communs à réemployer plutôt que de refaire :
  `sgTete(lbl, titre, texte, extra, mono)` / `sgMono(titre)` (`sg3.js`) = bandeau des listes + chiffres pour une page de l'app (remplace `sgIntro`, gardé pour le
  Cockpit, les vues d'ensemble et la page du projet) ; `SGSV.outils` (`sg3_suivi.js` : `monter(C,p,cle,besoin,M)` page de liste, `tete`, `kpi`, `btn`, `menuSous`,
  `E`, `pl`, `trouve`, `moT`) ; bloc 54 `sg3_ecrans.js` (`SGMV.LISTE` : écrans de l'ancien logiciel sous bandeau, attribut `data-vep` sur `<html>` = présentation
  épurée ; `SGMV.DOMS` : domaines du moteur dans la page du projet) ; estimations (`sg3_estimation.js`, second bloc, `SGEE` : liste `ESTIM` par `monter`, estimation
  ouverte `habiller` — même recette que `habillerEd` du contrôle des coûts : éléments du moteur déplacés, menu de gauche masqué mais cliqué par les onglets) ;
  contrats d'entreprise (`sg3_contrats_ent.js`, `SGCE`) : `ouvrirDossier(p,c,seul)` = fenêtre des documents avec volet de pièces (`SGDE.vue` + `dialog` + faux cadre,
  comme `tableVue` de `sg3_coco_docs.js`), `dossierOctets` (pièces assemblées par pdf-lib), `PA` (formulaire de préadjudication : une description pour l'onglet et le
  PDF) ; `SGDP.cahierOctets(X|null, {seul, projet})`, `SGDP.pdfArticles(X, plus, et)`, `SGDP.pdfDe(X, cle)` = PDF des conditions générales, du descriptif par articles
  (étape au choix) et du descriptif en texte, en octets, sans visionneuse — `X` peut être un contexte de lecture réduit `{id, p, doc, S, ro:true, …}` ;
  `sgDsPdf` : modes `o.contratEnt` (+ `parties {garde, contrat}`), `o.preadj`, `o.pvmo`. Avant de créer un bloc : vérifier par grep que son préfixe de classes ET son
  identifiant de `<style>` sont libres (collision `sgce-css` du 15.11.2026).
  **Imprimer un tableau au graphisme du devis** (bloc 56, `sg3_docs_heures.js`, `SGDH`) : `SGDH.ouvrir({cle, titre, p, meta, cols:[{t, r}], rows:[{c, g}], hier, droite,
  sous, format})` ouvre la fenêtre « Document PDF » (Réglages : Format, Page de garde ; choix par poste) avec page de garde et tableau bleu nuit — `g` : '' ligne,
  'g' titre de groupe, '1' sous-ligne, 's' sous-total, 't' total, 'x' commentaire sous sa ligne ; `sgDocTableau({titre, p, table, meta, sous})` reprend un `table.nx-tbl`
  affiché. À employer pour toute nouvelle impression de liste plutôt que `sgImprimer`. Écrans à catégories de l'ancien logiciel : `SGMV.CATS` (catégories en onglets),
  `SGMV.CHIFFRES` (chiffres du bandeau, calculés par les fonctions des tableaux du moteur), `SGMV.habiller`.

### Navigation et paramètres d'une page (15.11.2026)

Ordre de toute page de SUBGestion 3, calqué sur le devis général ouvert : bandeau jaune sans bouton encadré (seul « ‹ … » de retour), une rangée de chiffres,
la ligne des onglets (onglets à gauche, choix en texte à droite), la barre en texte (actions à gauche, « Fonctions ▾ » à droite). Pour une page écrite avec
`sgTete` : passer `sgKpis([sgKpi(…)])` (ou les `sg-figs`) puis `sgPageNav({cle, onglets, choix, gauche, droite})` dans l'argument `extra` ; les blocs d'un onglet
sans `fn` se déclarent avec `sgOngBloc(k, cur, html)`. Les pages plus anciennes qui posent des boutons dans un bandeau `.sgfh-tete` sont corrigées à l'affichage
par `sgBandeauVersBarre` (MutationObserver sur `#main`) : ne pas en ajouter de nouvelles.

### Tableaux : présentation des colonnes, pas de tri, même visuel (15.11.2026, bloc 57 `sg3_tableaux.js`)

Règles pour TOUT tableau de SUBGestion 3 (hors Archives) : 1) pas de tri par un clic sur les titres (les listes du moteur `grid` gardent l'ordre par défaut de
l'écran, `noSort` forcé par une enveloppe ; le tri commun des `.nx-tbl` est retiré) ; 2) même visuel (titres gris en gras 11 px sur filet noir de 2 px, filet fin
entre les lignes, ligne choisie jaune pâle) — ne pas redonner de style propre aux titres d'un nouveau tableau ; 3) colonnes au choix par un bouton « Présentation ▾ »
de la barre en texte. Pour un nouveau tableau : déclarer son catalogue avec `sgtabDef(cle,{titre,std:[k…],cat:{k:{t,l,cat,f(r,ctx),v(r,ctx),r,c,nw,w,nd}}})`
(colonnes de l'écran, champs du modèle de données de l'ancien logiciel, colonnes calculées) ; dessiner l'en-tête et les lignes avec `sgtabCols(cle)`,
`sgtabEntete(cols)`, `sgtabCellules(cols,r,ctx)` ; bouton « Présentation » → `sgtabMenu(cle,bouton,redessiner)` ; Imprimer → `sgtabImprimer(cle,lignes,ctx,o)`
(SGDH.ouvrir) ; CSV → `sgtabCsv`. Présentations enregistrées : collection `sgpresentation` (communes) ; choix par poste : `localStorage` `sg3_tab`. Modèle :
Affaires ▸ Liste des affaires (`VIEWS['affd-gestion']`, catalogue `affaires`). ⚠ Pas de classe `nx-row` sur un `<tr>` (elle met la ligne en `display:flex`).
Colonnes fixes autour des colonnes choisies (case à cocher, boutons, champs de saisie) : `sgtabTableauX(cle,lignes,ctx,{tr,cls,avant,apres:{th,td},tot:{lib},totLignes})`
(exemples : Coût de revient, Apports de projets, Analyse des heures) ; colonne proposée selon le cas : `ok:()=>…` dans le catalogue ; ligne Total : `sum(lignes)` sur
les colonnes et `tot:{lib:'Total'}` ; impression d'un tableau aux colonnes choisies : `sgtabCols(cle)` + `sgtabTexte(cols,ligne)` (+ `sgtabTotal`) dans `SGDH.ouvrir`.
Plusieurs lignes de total (Occupation et effectif : « Effectif », « Équivalents plein temps ») : `totaux:[{lib,k}]` dans `sgtabTableauX` et `tots:{k:(lignes,ctx)=>…}`
sur les colonnes. Tableau croisé (colonnes tirées des données, Situation des heures ▸ Collaborateur × phase) : une pseudo-colonne du catalogue (« Phases ») que le
rendu déploie lui-même (`sgSitCroise`) ; les clés restent stables d'un projet à l'autre. Tableau imprimé par `sgDocTableau` (lecture du tableau affiché) : il suit
la présentation sans autre code.

### Chapitre « Proposition » (21.11.2026, bloc 58 `sg3_proposition.js`)

Les propositions que Paulo valide « pour y travailler avant de les appliquer » vont dans le chapitre `proposition` de `SG_DOM` (avant Archives ;
administrateur seulement : `sgVueOk` refuse `nxDomVue(v)==='proposition'` aux autres profils). Premier écran : `nx-carte` « Carte des projets »
(proposition 1 « Carte et panneau » pour le Cockpit). La zone est indépendante de la page (`SGCARTE.zone(el)` = `sgCarteZone`) : l'appliquer au
Cockpit = la poser dans `VIEWS['nx-home']` (avant `#sg-at`) puis retirer l'item du chapitre — seulement sur demande. Ne rien écrire dans la base
depuis une page de ce chapitre sans le dire à Paulo ; positions de la carte = cache du poste `sg3_carte_geo` (géocodage geo.admin.ch).
Fond de la carte : « Encre » seul (`dessinerEncre` : couches WMS de swisstopo recolorées sur un canevas, eau hachurée en `BLEU_LAC` #1F5FA8), choisi par
Paulo le 21.11.2026 parmi cinq fonds graphiques ; les autres fonds et la carte grise / photo aérienne du premier jet sont dans le commit ebc2462.

## 7. Sécurité (audit du 09.12.2026)

Règles et décisions : section « Sécurité et données » de `CLAUDE.md` ; contrats détaillés dans les docstrings des serveurs.
- Serveur NAS : `MODE_BUREAU` (`DELTASUB_MODE=bureau` ou page ≠ `DeltaSub.html`) → session obligatoire ; réglages `CH08_*` (durées,
  essais, code d'activation `CH08_CODE_*`), `CH08_BLOQUES` (`DELTASUB_COMPTES_BLOQUES`) ; routes `/api/login`, `/api/logout`,
  `/api/session`, `/api/password`, `/api/activation[/code|/annuler]`, `/api/comptes`, `/api/sessions[/reject]`, `/api/journal` ;
  commandes locales `--importer-base FICHIER [--remplacer]`, `--mot-de-passe USERID [--administrateur]`.
- Coquille : `sgMac(chemin, init, o)` / `sgMacErreur(r)` (seule voie vers 7788 ; `o.auto` = jamais de nouvelle demande après un refus),
  `sgSrv` lit `/info` ; « Accès des comptes » dans `nx-utilisateurs` (codes d'activation) ; `sgDeconnecter`, `sgPurgerPoste`,
  `SG_POSTE_CLES` (clés effacées du poste), `sgKvAttente` ; essai : `sgCadreNe` (stockage du cadre enveloppé avant son code),
  `sgKvLibreEssai`, `sgKvCadreEcrit` ; `NX_CMD_ADMIN`, `sgAdminHorsEssai` (commandes de base réservées), `NX_CMD_VUE`
  (commande du moteur qui ouvre la fenêtre d'un écran de Réglages → droit de cet écran : y ajouter toute nouvelle commande de ce genre) ; `sgProfilDe` (profil d'un
  compte, sans exception par nom) ; tâches `sgTacheOuverte` / `sgTacheReglee` (`sg3.js`, règle et usages dans leur commentaire) ; `sgKvEnvoi`
  (suit `permanent` des refus de `/api/kv`).
- Facturation : `srv7788(chemin, o)`, `srv7788Attente` (bandeau « En attente du Mac… Répondez à sa fenêtre s'il en ouvre une. », `#srv7788-attente`, 10.12.2026 ;
  règle dans le commentaire de `srv7788`), `srv7788Toast`, `srv7788Rechoisir` ; échappement `escH`, `escJ`, `sanHtml`, `sansBalise`.
- Moteur : `esc` ; dates `dfr` (HTML, valeur qui n'est pas une date échappée) / `dfrT` (texte brut ; règle dans le commentaire de `dfr`) ;
  `ch03dAnnexeMac` ; mots de passe `CH08D_MDP_MIN` / `CH08D_MDP_MAX` (8 / 200), messages `CH08D_MDP_COURT`, `CH08D_MDP_DEUX`,
  refus du serveur lus par `ch08dPwErr` (`old`, `new`, `identique`, `faible`, `droits`) ;
  `hsControle` (approbation dans la feuille), `hsLigneControle` (par ligne : appelle `sgControleLigne` de la coquille ; DeltaSub.html seul : le contrôle suffit), `hsControleSel` ;
  `ctlCan` (contrôler) / `ctlVoir` (voir les analyses), 6e élément de `CTL_TILES` = `'controle'` (`ctlCan`) | `'analyse'` (`ctlVoir`) ; verrous d'ouverture (CH-10c) pendant
  l'essai d'un profil : `CH10C_MEM` (en mémoire de l'onglet), `CH10C_DIFF` (levées en attente), `ch10cSortieEssai` (par `ch10cAfterGo` : vrai verrou, sinon `ch10cFermer`),
  `CH10C_DOCS` (`ouvert()` / `fermer()` par type de document : seul endroit où déclarer un document à verrou) —
  règle : « Essai des profils » de `CLAUDE.md`.
- Serveur du Mac : clés et chemins choisis dans `~/Library/Application Support/SUBGestion` (`SG_CLE_DIR`), `--oublier` ; dossiers
  d'annexes `SG_ANNEXES_RACINES` ; origines d'essai `SG_ORIGINES` ; port d'essai `FACT_BACKUP_PORT`.
- Version servie : `nas/nettoyer.py` (`controle_donnees`, `PDF_APPROUVES`, `--extraire-donnees`, `--empreintes-pdf`, `--serveur`, `--compose`,
  `--relais`) ; `nas/preparer.sh` (`serveur_subgestion.py`, lanceur de transition, `--retirer-ancien`).
- Tests : `tests/outillage.py` (`ServeurNAS`, `ServeurMac`, `App`, `Navigateur`, `PosteBureau`, `PageFacturation`, `ReseauSimule`,
  `ServeurPages`, `AiguillageMac`),
  `tests/lancer.py` ; mode d'emploi : `tests/LISEZMOI.md`.
