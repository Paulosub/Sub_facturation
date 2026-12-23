# Application de facturation — Substances Architectes

Application de facturation et de gestion d'honoraires pour le bureau
Substances Architectes (Paulo, paulo@substances.ch). Interface en français,
montants en CHF, TVA suisse.

## Architecture

- **`Facturation.html`** — TOUTE l'application : une seule page HTML autonome
  (~4 Mo) contenant le CSS, le JavaScript (~400 fonctions) et les gabarits.
  Elle s'ouvre directement dans le navigateur, sans build ni dépendance.
- **Les données ne sont PAS dans le fichier HTML** : elles vivent dans le
  `localStorage` du navigateur, sous des clés préfixées `sa_`
  (`sa_contrats`, `sa_factures5`, `sa_affaires`, `sa_heures`,
  `sa_collaborateurs`, `sa_phases_pct_migrated`, etc.). Depuis le 09.12.2026,
  plus aucune donnée de départ dans le fichier : une app neuve démarre vide
  (voir « Sécurité et données »).
- **`fact_backup_server.py`** — petit serveur local (port 7788, 127.0.0.1
  uniquement) qui permet à l'app d'écrire de vraies sauvegardes `.json` sur le
  disque (export/import + sauvegarde automatique), dossier de base :
  « Sauvegarde Facturation » dans ce dossier. Chaque page s'y appaire une fois
  (clé `X-SG-Cle`, voir « Sécurité et données »). Sur le Mac Studio de l'atelier,
  il démarre automatiquement à l'ouverture de session via
  `~/Applications/Serveur Sauvegarde Facturation.app` (élément d'ouverture, à faire
  lancer avec `python3 -I`) ; sinon : `python3 -I fact_backup_server.py` ou
  `Lancer_serveur_sauvegarde.command`.
  NB : ce dossier est un partage réseau (NAS) — macOS refuse l'accès aux
  processus d'arrière-plan (LaunchAgent impossible, l'app de démarrage doit
  rester en mode visible) et l'aperçu intégré de Claude ne peut pas écrire
  directement dans les dossiers (le bouton 📁 de l'app ne marche que dans un
  vrai Chrome/Edge/Arc/Brave).
- **`serve.py` / `serve_facturation.py`** — petits serveurs HTTP pour servir
  la page localement si besoin.

## Sécurité et données (audit du 09.12.2026)

Demande de Paulo : audit pour les trois profils, plus aucune trace de l'ancien logiciel ni aucune donnée dans le code servi, mot de
passe pour chaque collaborateur. Spec et décisions : `.scratch/audit-securite/spec.md` (lire ses « Comments »). Les règles vivent dans
le code : docstrings de `serveur_deltasub.py`, `fact_backup_server.py`, `nas/nettoyer.py`, `nas/preparer.sh` ; exploitation du NAS :
`nas/LISEZMOI.md` ; tests : `tests/LISEZMOI.md`.

- **Décisions de Paulo (09.12.2026)** : l'app installée de l'ancien logiciel n'est jamais ouverte ni décompilée (licence) — les traces se
  cherchent dans nos fichiers et dans la version servie ; aucune donnée du bureau dans le code ni sur GitHub ; première connexion par
  code d'activation ; essais d'intrusion sur une copie locale seulement, jamais le vrai NAS ; coordonnées du bureau (adresse,
  téléphone, IBAN, courriels, gérant) GARDÉES comme papier à en-tête, PDF identiques ; GitHub : dépôt neuf avec l'état propre seul,
  créé par Paulo quand il le décide (l'ancien historique reste en copie locale) ; ouverture par double-clic gardée, avec sa limite (plus bas).
- **NAS (`serveur_deltasub.py`, déployé sous le nom `serveur_subgestion.py`)** : base du bureau (`DELTASUB_MODE=bureau`, ou page servie ≠
  `DeltaSub.html`) = ouverture de session TOUJOURS exigée ; sans session, le serveur ne sert que sa page de connexion. Plus de mode sans
  mot de passe, plus de « Qui utilise ce poste ? », plus de première connexion libre ; aucun compte n'a de droits d'office (comptes repris
  de l'ancien logiciel : comptes ordinaires, à désactiver ; `SUBGESTION_COMPTES_BLOQUES` dans `app/.env` interdit un nom). Premier
  administrateur : commande locale dans le terminal du conteneur, `python3 /app/serveur_subgestion.py --mot-de-passe <USERID>
  --administrateur`. Premier mot de passe d'un collaborateur : **code d'activation** créé dans Réglages ▸ Gestion des utilisateurs ▸
  « Accès des comptes » (administrateur avec « gestion des utilisateurs »), `XXXX-XXXX-XXXX`, affiché une fois, empreinte seule gardée,
  7 jours, usage unique ; le collaborateur le saisit sur la page de connexion (« Première connexion : j'ai un code d'activation ») et
  choisit son mot de passe. Contrôles : en-tête `Host` (421), origine des POST, connexion comprise (403 ; règle : docstring de
  `origine_ok` — adresse https ou locale : `Origin` et `Sec-Fetch-Site` exigés, donc Safari / iPadOS 16.4 au moins, iPad des PV compris ;
  http du réseau local : `Origin` seul ; même adresse que la requête, port compris, `X-Forwarded-Host` sinon `Host` derrière un relais ;
  question ouverte à Paulo : « Comments » de la spec), essais limités par adresse et par
  compte, HTTPS ou VPN pour se connecter. Données personnelles (AVS, naissance, adresse privée, comptes bancaires, soldes de vacances,
  heures dues…) retirées des réponses aux profils qui n'ont pas le droit ; changements d'état des heures et frais réservés au contrôle ;
  une inscription d'heures ou une note de frais non servie à un profil (absence d'un collègue sur l'affaire interne) n'est pas modifiable par lui (403).
  Base d'essai du Mac (`DeltaSub.html` servie, sans `DELTASUB_MODE`) : session facultative, sinon seuls les appels de 127.0.0.1 sont servis.
  Compléments du 10.12.2026 (détail : contrat `.scratch/audit-securite/contrats/activation.md`) : l'administrateur ne choisit jamais un
  mot de passe — `POST /api/password/reset` toujours refusé sur la base du bureau (403 « activation », même pour son propre compte ;
  mot de passe oublié = nouveau code d'activation, le sien = `POST /api/password`), permis sur la base d'essai du Mac pour un compte
  SANS mot de passe seulement (règle : docstring de `ch08_reset`) ;
  réglage système refusé à qui a « Réglages : administration » sans le droit particulier du réglage, par un message qui nomme ce droit
  (`ch08_refuse`, `CH08_SET_DROITS`) ; refus de `/api/kv` : `lecture_seule` réservé aux refus permanents (la coquille suit
  `permanent` : `sgKvEnvoi`) — page et serveur se déploient ensemble (`nas/LISEZMOI.md`). Règles écrites deux fois (page et serveur) :
  liste des paires dans le skill `substances-app-bureau` (« Règles jumelles »).
- **Montants liés aux salaires (décision de Paulo, 10.12.2026)** : taux internes, coût de revient, marge, part du contrat consommée par le
  coût et alertes qui en découlent, contrats de travail, bouclement, commissions d'apport, écrans Heures dues, Occupation et Planification RH =
  administrateur et Concepteur seulement, quels que soient les droits réglés ; le chef de projet garde les heures, le contrat HT, les
  honoraires / h, le facturé et l'encaissé. Une fonction de chaque côté, jumelles : `sg_salaires` (serveur) et `sgSalairesVisibles`
  (`sg3_plus.js`) ; libellé selon ce droit : `sgSelonCout(avec, sans)`. Serveur : collections `SG_T_SALAIRES` ni servies ni modifiables, coûts
  horaires de la planification `SG_T_COUTS` (dont `planningmonth.INTERNALCOSTFACTOR`) retirés à la lecture et rétablis à l'écriture (`sg_completer`), `/api/couts` = 403 (la page ne
  l'appelle plus). Les passages plus anciens de ce fichier sur le coût et la marge se lisent avec cette règle.
- **IBAN et comptes bancaires (décision de Paulo, 10.12.2026)** : jamais au collaborateur, quels que soient ses droits (`sg_bancaire` /
  `sgBancaireVisible`) : annuaire, QR-factures, `sa_banques` et `sa_banques_ent`, banque copiée dans le contrôle des coûts (`SG_T_BANQUE_DOC`, clés
  `SG_BANQUE_CLES`, remises à l'écriture par `_sg_rendre_banque`), fichiers des dossiers `coco/payments`, `coco/paymentorder` et
  `coco/entrepreneurInvoices` (`RE_DOSSIER_BANQUE`), fichiers déposés dans `coco/documents` de type « Factures d'entreprise » ou « Bons et ordres de
  paiement » (type choisi, sinon sous-dossier, sinon nom : `_sg_fichier_bancaire` ↔ `SGCC.fichierBancaire`). Un fichier caché au profil n'est ni remplacé ni
  supprimé par lui (403, sans sa version). Dans `listeColonnes`, `listePresentations` et `listePresActive`, « comptes » = la liste des entreprises
  (`SG_COCO_LISTES`), servie. Chef de projet : inchangé.
- **Heures et notes de frais sans le contrôle (10.12.2026, `test_serveur_heures_frais`)** : les siennes seulement, quel que soit le niveau des droits
  « heures » et « frais » ; « facturable » (heures), « facturé », « remboursé » et inscriptions facturées réservés au contrôle ; sa note de frais sur une affaire
  quittée reste modifiable (`saisie_p`), sans permettre d'y saisir des heures (`heures_p`) ; « Taguer les heures » = la seule date `TIMELOGCOMPLETEDDATE` de sa
  fiche. **Période bloquée** (`sg_heures_bloquees` ↔ `hsFrozen` / `tlGelee` du moteur ↔ `bloquee` de l'analyse) : ni saisie, ni modification, ni changement d'état,
  sur le serveur, dans la feuille d'heures, au Contrôle des heures et dans l'Analyse ; « facturable » et « facturé » restent au contrôle ; pour approuver des heures
  bloquées, reculer d'abord la date (extension partout : à confirmer par Paulo).
- **Rattachement d'une affaire (10.12.2026, `test_serveur_kv`, `PerimetreDesFactures`)** : un contrat ou un numéro de projet écrit par un chef de projet est refusé
  s'il lui rendait visible un contrat, une facture ou un PV caché (`_sg_decouvre`, `sg_refus_numero`). ⚠ Le réglage « projets modifiables : tous » revient à « tous
  les projets visibles » : ce profil peut s'inscrire dans l'équipe de n'importe quelle affaire.
- **Poste (SUBGestion 3, mode bureau)** : pied du menu ▸ icône de session = « Modifier mon mot de passe … » et **« Se déconnecter »**
  (`sgDeconnecter` : `POST /api/logout`, puis `sgPurgerPoste` — clés `sa_*` et autres données du compte (`SG_POSTE_CLES`), sessionStorage,
  IndexedDB « SUBGestion », caches ; gardés : réglages d'affichage, code d'accès `sg3_acces`, clé `sg_cle_7788`). Session échue ou fermée
  par l'administrateur : même purge, sauf si une modification Facturation attend son envoi (bouton « Ouvrir une session … » gardé, et
  « Effacer ce poste sans les envoyer … »).
- **Serveur du Mac (`fact_backup_server.py`, port 7788)** : toute requête sauf `GET /ping` et `POST /appairer` porte `X-SG-Cle` ; la clé
  est propre à une origine et obtenue par `POST /appairer` après accord dans une fenêtre du Mac (clés dans `~/Library/Application
  Support/SUBGestion`, tout retirer : `python3 -I fact_backup_server.py --oublier`). Origines admises seulement (double-clic `null`, ports
  d'aperçu, adresses du NAS, `SG_ORIGINES`), jamais `*`. `/ping` ne rend que `{"ok":true}` : dossiers et moteur PDF par `/info`. Aucun
  écrasement : un nom pris donne « nom (2) » ; remplacer un PDF = `remplace=1`, l'ancien gardé dans « PDF Devis/Anciennes versions ».
  Annexes : CONTENU seulement d'un fichier choisi dans le Finder ou accepté une fois dans la fenêtre du Mac ; OUVRIR / MONTRER aussi sous
  les dossiers de projets (`/Volumes`, `~/Documents`, `~/Desktop`) ; jamais fichier caché, `~/Library` ni dossier système ; pas
  d'application ni de script ouvert. Un même dossier est reconnu quels que soient la casse, la forme des accents (NFC / NFD) et l'alias
  `/System/Volumes/Data` (`_comparable`). `/html2pdf` : page sans script, Chrome sans réseau. Relais internet : bloc « relais commun »
  identique dans les deux serveurs (`/proxy` ici, `/api/proxy` sur le NAS) — https port 443, une seule résolution DNS, aucune adresse
  locale ou privée, 6 redirections, 30 s, 30 Mo, type d'origine dans `X-Relais-Type`. Côté pages, une fonction par app porte la clé
  (`localStorage` `sg_cle_7788`) : `srv7788` (Facturation), `sgMac` (coquille), `ch03dAnnexeMac` (moteur). Facturation (10.12.2026) : une route d'annexes
  (`/rawpath`, `/copypath`, `/openpath`, `/revealpath`) dont la réponse tarde affiche après 1,5 s « En attente du Mac… Répondez à sa
  fenêtre s'il en ouvre une. » dans un bandeau à part du cadre (`srv7788Attente`, `#srv7788-attente` ; règle dans le commentaire de
  `srv7788`), aussi dans SUBGestion 3 — texte neutre : le serveur ne dit pas si une fenêtre est ouverte ; même texte dans le moteur
  (`ch03dAnnexeMac`). Devis de Facturation (10.12.2026) : coche « PDF disponible » et ligne d'une pièce
  jointe posées seulement si le Mac a enregistré le PDF, sous le nom qu'il rend (`j.name` : « nom (2) » si le nom était pris) ; Mac
  injoignable ou qui refuse : PDF téléchargé, explication affichée, rien de marqué. Toujours lancé par
  `python3 -I`. Les anciennes copies du serveur (failles ouvertes) sont dans `_hors_git/anciennes_copies_serveurs/` : ne jamais les lancer.
  **Limite gardée** : en double-clic, toutes les pages `file://` d'un Chrome partagent l'origine `null`, donc la clé (question à Paulo
  sans réponse ; solution proposée : servir les apps par le serveur du Mac).
- **Facturation sans données de départ** : contrats, factures, heures… retirés de `Facturation.html` ; copie d'avant dans
  `facturation_data_depart_20261209.json` (racine du dossier, hors git) à importer par Sauvegarde Facturation ▸ Importer. Gabarits PDF
  (`OFFRE_TMPL`, `FA_TMPL`, `PG1_TMPL`, `PG2_TMPL`) refaits sans texte de client, papier du bureau seul. Données insérées en HTML échappées
  (Facturation : `escH`, `escJ`, `sanHtml` ; moteur et coquille : `esc` ; dates du moteur, aussi appelées par la coquille : `dfr` pour du
  HTML — une valeur qui n'est pas une date sort échappée —, `dfrT` pour du texte brut — nœud de `h()`, attribut, `textContent`, document,
  CSV, valeur échappée ensuite —, sinon « &amp; » ; règle : commentaire de `dfr`, DeltaSub.html) ; adresses web d'une source de Faisabilité contrôlées par le serveur.
- **Version servie (`nas/nettoyer.py`)** : en plus des traces et des sites externes, contrôle des données du bureau d'après la liste
  locale `nas/controle_donnees.txt` (hors git ; créée par `--extraire-donnees` à partir des exports du bureau ; « ?chaîne » = coordonnée
  du bureau tolérée, listée à chaque passage — décision de Paulo : gardée — et refusée avec `NETTOYER_STRICT=1`) et des gabarits PDF
  approuvés par empreinte (`PDF_APPROUVES` : après tout changement d'un gabarit, `--empreintes-pdf SUBGestion3.html`, contrôler, mettre à
  jour). Sans la liste locale, le script s'arrête.
- **Déploiement (`nas/preparer.sh`)** : reconstruit SUBGestion 3, nettoie page, serveur (`serveur_subgestion.py`, variables
  `SUBGESTION_*`) et `docker-compose.yml`, ne copie rien si un contrôle échoue. `docker-compose.yml` changé → bandeau « CONSTRUIRE »
  (Container Manager ▸ Projet ▸ Action ▸ Construire ; « Redémarrer » suffit si seul le serveur change). Ancien nom du serveur sur le NAS →
  lanceur de transition, retiré après « Construire » par `nas/preparer.sh --retirer-ancien`. Conteneur sans root (`1026:100` par
  défaut), système de fichiers en lecture seule, images figées : marche à suivre dans `nas/LISEZMOI.md`.
- **`_hors_git/`** (ignoré par git) : outils qui exécutent du code de l'ancien logiciel (`outils_deltaproject/` : `extraire.sh` et ses
  programmes, `specs/`), `ANALYSE_DELTAPROJECT.md`, anciennes copies des serveurs, copies de synchronisation du NAS
  (`copies_synchro/`). Chemin de `extraire.sh` écrit seulement dans `reprise_subgestion.py` (constante `EXTRAIRE` ; lancé par `/bin/zsh`,
  raison dans son en-tête) ; `importer_dans_deltasub.sh` le demande par `python3 -I reprise_subgestion.py --outil-extraction`.
- **Écrans** : « Import Deltaproject » de Facturation renommé « Import des heures (CSV) » (`fx-import-heures`, l'ancien identifiant y
  mène) ; chapitres provisoires « Honoraires (ancien) » et « Facturation (ancien) » retirés (bloc 18 vidé ; `sganalyse` reste dans la base) ;
  libellés sans mention de l'ancien logiciel. Droits alignés sur le serveur : Gestion des utilisateurs = administrateur avec « gestion
  des utilisateurs » ; Paramètres système refusés au chef de projet ; Approuver / Refuser / Réinitialiser de la feuille d'heures selon
  la règle du contrôle (par ligne : `sgControleLigne` de `sg3_plus.js`, jumelle de `sg_controleur`, appelée par `hsLigneControle`) ; export / import de base, palette ⌘K et menu « ⋯ »
  limités au profil (`NX_CMD_VUE` de `sg3.js` : une commande du moteur qui ouvre la fenêtre d'un écran de Réglages suit le droit de cet écran). Aucune exception par nom de compte (10.12.2026) : profil enregistré, sinon administrateur par les droits de
  l'ancien logiciel, sinon collaborateur (`sgProfilDe`) ; profil de chaque compte toujours modifiable dans Profils et accès.
- **Essai des profils** : rien n'est écrit — ni base (`DS.commit`), ni données Facturation du cadre (stockage du cadre enveloppé à sa
  création par `sgCadreNe`, seul point d'accroche, appelée par `fxEnsure` avant le code du cadre : aussi les écritures de Facturation pendant son chargement),
  ni envoi au serveur, validation, import ou restauration ; l'administrateur ne se donne pas la vue Concepteur. Verrous d'ouverture
  (10.12.2026) : posés pendant l'essai en mémoire de l'onglet seulement (`CH10C_MEM`) ; la levée d'un vrai verrou posé avant l'essai attend
  (`CH10C_DIFF`) et part au serveur à la sortie de l'essai ou à la fermeture de l'onglet (exception à R8 : question ouverte à Paulo, « Comments »
  de la spec) ; case « Déverrouiller ce document » grisée pendant l'essai ; à la sortie (`ch10cSortieEssai`, par `ch10cAfterGo`),
  un verrou fictif n'est effacé que s'il est encore celui de l'onglet, et un document encore ouvert reçoit un vrai verrou (dialogue
  « Document verrouillé » s'il est tenu ailleurs, y compris par un poste qui l'a ouvert pendant l'essai : jamais pris sans ce dialogue), sinon il est fermé (`ch10cFermer`, « Document fermé : il n’a pas pu être verrouillé après l’essai. »). Documents à verrou : table `CH10C_DOCS`, seul endroit où en déclarer un.
  Limite : le verrou des soumissions (`devisdocument.LOCKUSERID`) est à part et n'a pas ce traitement (pendant l'essai, une soumission s'ouvre en lecture seule).
  Données retirées à la lecture pendant l'essai (10.12.2026, `DS.all` / `DS.by` / `DS.get`) : montants liés aux salaires et coordonnées bancaires, comme
  le serveur ; listes jumelles dans `sg3_essai.js` et `serveur_deltasub.py`. Le reste du poste demeure chargé.
- **Tests** : `python3 -I tests/lancer.py` (skill tdd de Matt Pocock : un test rouge constaté, puis la correction). Coutures choisies par
  Paulo, et seulement elles : serveur du NAS par HTTP sur copie locale, serveur du Mac par HTTP sur copie locale (fenêtres du Mac
  simulées), l'app dans Chrome sans fenêtre. Pas de test sur les PDF ni sur `nas/nettoyer.py`. Aucune donnée réelle dans `tests/`.
  Depuis le 10.12.2026, le Chrome des tests envoie tout appel au port 7788 à l'outillage (retenu, ou transmis à une copie : `nav.vers_mac`) :
  jamais le vrai serveur du Mac. Aides communes (`PosteBureau`, `PageFacturation`, `ServeurMac.page_appairee`, `ServeurNAS.compte_actif` /
  `lier_staff` / `kv`) et règles d'écriture (des gestes plutôt que des appels internes, attendre une condition, jamais une durée) : `tests/LISEZMOI.md`.
  Durée : environ 32 min (746 tests au 11.12.2026, avec `SG_BASE_TEST`). Une suite interrompue laisse ses dossiers `sgtests_*` dans `$TMPDIR` : les effacer.
- **Vague 2 bis (11.12.2026 ; trois tours d'attaque et d'essai, 113 défauts de plus, corrigés test d'abord)** — règles détaillées, à lire avant de toucher à un envoi, un
  droit ou un montant : `references/regles-enregistrement.md` du skill `substances-app-bureau`. L'essentiel :
  - **Écran qui enregistre de lui-même** : `sgEnvoi(table, id, libellé, valeur)`, jamais `DS.save` suivi d'un redessin ; date tapée au clavier : `sgDateSaisie` / `faDate` ;
    fenêtre qui crée : `sgIdsGardes()` à l'ouverture, jamais `DS.newIds` à chaque clic (second clic après une réponse perdue = rien en double).
  - **Données partagées** : `SGKV.fb[k]` = ce que le poste a VRAIMENT (stockage plein : jamais la version du serveur, sinon l'envoi suivant remplace toute la liste du bureau).
  - **Serveur** : nouvelle collection sans `PROJECT_ID` = à déclarer dans `SG_PARENTS` ou `SG_DESIGNE` ; donnée Facturation filtrée par projet = `SG_KV_PARTIELLES` ; affaire
    attribuée ou retirée pendant la séance : arrive ou repart sans rechargement ; numéro d'une facture neuve déjà pris : le serveur donne le suivant (`sg_numeros_libres`).
  - **Chantier** : modifier demande « chantier : écriture » ET un projet modifiable (`sgChantierModifiable`, seule règle de la page).
  - **Montants** : 0 est une valeur (jamais `||` sur un montant ou un taux) ; note de frais = frais partout, cockpits compris ; hors taxe d'une facture : `sgTauxFacture` ;
    « Mettre à jour » un contrat demande confirmation si le montant change sans rien avoir modifié.
- **Vague 2 (11.12.2026 ; intrusion sur copie locale et essais par profil : 120 défauts confirmés, corrigés sauf les questions ouvertes de la spec)** — règles
  à connaître avant de modifier ; détail : contrat `.scratch/audit-securite/contrats/activation.md`, `references/architecture.md` du skill
  `substances-app-bureau`, docstrings :
  - **Version lue** : un enregistrement de `DS` porte la version lue (`DS_LU`), transmise aux copies `{...r}` ; modifié entre-temps ailleurs (autre poste, autre
    onglet en base locale) = conflit annoncé, rien n'est écrasé. ⚠ Une copie par JSON perd la marque : `dsLu(copie, original)` ou `bseq`.
  - **Saisie sans réponse du serveur** (session fermée, réseau) : gardée à l'écran et renvoyée d'elle-même (`dsAttendre`) ; Facturation : marques
    `sg3_kv_att:` / `sg3_kv_base:` sur le poste, « Envoi en attente » au pied du menu ; rien n'est envoyé avant un premier relevé réussi.
  - **Compte de l'onglet** contrôlé toutes les 5 s : autre compte = poste vidé ; profil abaissé = page rechargée ; session échue = voile opaque. La page de
    connexion efface les données du compte précédent, sauf une modification pas encore envoyée.
  - **Session** : cookie `__Host-ds_session` en https (tout le monde se reconnecte une fois au premier dépôt) ; 12 h sans geste = fermée, les relevés
    automatiques ne comptent pas (`CH08_RELEVES` : y ajouter tout nouveau relevé). Jamais de base sans administrateur capable de se connecter.
  - **Identifiants** : échappés dans la page (`nxE`), caractères dangereux refusés par le serveur (`id_refuse`). Données générales du bureau (`SG_T_BUREAU`)
    jamais rattachées à un projet, même si le poste écrit un numéro de projet.
  - **Profils** : contact d'un collègue servi réduit si c'est aussi son adresse privée (`SG_CONTACT_VU`) ; heures et frais sans projet d'un collègue non servis
    sans « toutes » ; droit « heures : les siennes » = la page du projet dit « mes heures » ; « modifiable » se décide par `sgProjetModifiable` seulement.
  - **PV de chantier, droit « saisie »** : seul ce que la personne a ajouté peut disparaître ; le reste est barré, à valider (`_sg_refus_pv` ↔ `pvSupprimable`).
  - **Affaire** : suppression refusée tant qu'elle a un contenu, même caché au profil (`PROJ_CONTENU` ↔ `SG_PROJET_CONTENU` : toute nouvelle collection à
    `PROJECT_ID` s'y ajoute). **À valider** : la décision porte sur la version affichée (`le`).
  - **Factures** : montants d'une facture enregistrée figés (`inv.base`, `faFiger`), recalcul seulement par « Recalculer d'après le contrat actuel… » ; facture
    annulée jamais « Impayée » d'office ; identifiants en double renommés à l'import. **Contrats** : un montant enregistré n'est jamais remplacé par 0.00 sans
    question ; forfait : le total affiché est le calcul, le montant du contrat est le forfait arrêté ; parties d'ouvrage : `chPartieHT` seule règle.
    Stockage plein = fenêtre « NON enregistré ». Dates par `jourLocal`, jamais `toISOString().slice(0,10)`.
  - **Import d'une base (bureau)** : contrats, factures et PV du bureau gardés sauf case cochée. **Premier import de Facturation sur le NAS** : par Facturation ▸
    Importer, jamais par un envoi direct (deux paires de factures ont le même identifiant).
  - **Base reprise sans noms internes** : `outils_deltaproject/sans_noms_internes.py` (à passer sur tout export qui ne vient pas de `reprise_subgestion.py`).
  - **Déploiement** : page et serveur ensemble (`bash nas/preparer.sh`), puis « Construire » : images Docker figées par empreinte, pas encore essayées sur le NAS.

## DeltaSub — app séparée, reproduction de Deltaproject

**Totalement indépendante de `Facturation.html`** (ne jamais fusionner les deux fichiers sources : l'assemblage
se fait uniquement en construisant `SUBGestion.html`, voir plus haut).

- **`DeltaSub.html`** — l'app (fichier autonome). Modules : Adresses, Affaires (Gestion,
  Controlling, Mes affaires, Toutes les affaires), Collaborateurs, Notes de frais, Heures,
  Bâtiment (Devis, Contrôle des coûts, Planification), Management, Administrateur.
- **Sans serveur, pour Paulo seul (décision du 06.10.2026)** : `DeltaSub.html` s'ouvre directement dans Chrome
  (double-clic, `file://`) ; les données vivent dans le navigateur (IndexedDB « DeltaSub », couche `LDB` + `DS`).
  Base vide → écran « Importer une base … » ; sauvegarde : Fichier ▸ Exporter la base locale (`.json.gz`) ;
  restauration : Fichier ▸ Importer une base (REMPLACE la base locale).
  Reprise depuis l'ancienne base : `python3 outils_deltaproject/exporter_base_deltasub.py [<base.sqlite>]` → `.json.gz`.
  **Verrous d'ouverture (07.10.2026)** : en base locale, les verrous des descriptifs, contrôles des coûts et planifications
  (CH-10c, `documentlock`) sont tenus en mémoire de l'onglet (`ch10cLocal()`, plus aucun `POST /api/commit` : la page HTML
  renvoyée à la place du JSON donnait « Ouverture impossible : Unexpected token '<' ») ; verrous hérités d'un autre poste
  (`documentlock`, `devisdocument.LOCKUSERID`) ignorés. Annexes (« Ouvrir / Afficher l'annexe ») → serveur de sauvegarde
  7788 (`/openpath`, `/revealpath`) ; import des modèles .zip → message clair (demande l'ancien serveur).
  Encore à rendre autonomes dans DeltaSub.html seul (déjà faits dans SUBGestion 3) : dépôt de fichiers et PDF (`/api/file`,
  `/api/pdf`) ; et partout : import des modèles (.zip), mots de passe / sessions (CH-08), manuel PDF. Aucun « lien CRB ».
- **`serveur_deltasub.py`** — base partagée (SQLite, port 7790) : reprise Deltaproject (`--importer-deltaproject`) et
  **base du bureau sur le NAS (07.10.2026)**. Base de test : `DELTASUB_DB` ; NAS : `DELTASUB_PAGE` (page servie à « / »,
  `SUBGestion3.html`), `DELTASUB_APP` (dossier des pages), `DELTASUB_SAUVEGARDES`. Ajouts : `/api/ping` → `bureau:true`,
  `/api/kv` (données Facturation partagées, version par clé, 409 si dépassée), `/api/import` (base vide, ou `?remplacer=1`),
  `/api/export` (.json.gz + `kv`), `/fichiers/ranger|lire` (dépôt CH-03 par empreinte).
- **Deux modes, choisis au démarrage** (`dsBureau()`, `dsEstBureau()`) : page servie par ce serveur → méthodes `DSB`
  (snapshot, commit avec conflits 409, `DS.poll` 4 s, comptes CH-08) ; double-clic ou serveur statique → base locale `LDB`.
  SUBGestion 3 (`sg3_plus.js`, fin) : `SGKV` synchronise les clés `sa_*` (+ `sg3_liens`, `sg3_heures_reprises`) — envoi sur
  chaque écriture du cadre Facturation (0,7 s après, `sgKvCadreEcrit` ; l'événement `storage` n'envoie rien), relevé 5 s, fusion à trois par élément (`id`/`num`/`code`), bandeau
  « Actualiser » ; fichiers joints sur le serveur ; sauvegardes = celles du serveur. Installation : `nas/LISEZMOI.md`,
  `nas/preparer.sh`, `nas/docker-compose.yml` (Container Manager, réseau host, image Python figée par empreinte).
  **Version servie nettoyée + accès protégé (07.10.2026)** : `nas/preparer.sh` passe la page par `nas/nettoyer.py` (données de
  départ de Facturation retirées, cockpit anonymisé, commentaires retirés, mentions Deltaproject / DeltaSub / DELTA… / eCCC /
  CRB / CAN renommées — SIA et CFC gardés ; arrêt si un reste ou un nom de client subsiste) ; ne jamais copier les sources
  telles quelles sur le NAS. **Traces et échanges (10.10.2026)** : `nettoyer.py` retire aussi de la version servie les entrées
  SIA451 / `.deltakv` / `.dpdoc` / `manual_fr` (`RETRAITS`), renomme les noms internes du code (`RENOMMAGES` : ecaIsCrb, svCondNpk,
  delta*, …), force `FR_CAT_SANS_FR='supprimer'` (catalogue étranger sans équivalent français supprimé par « Français
  seulement »), puis contrôle (`controle_traces`) qu'il ne reste aucune trace hors `TRACES_ADMISES` (noms du schéma) et aucun
  site externe hors `HOTES_ADMIS` (w3.org, 127.0.0.1, localhost, map.search.ch) ; les blocs `data-vendor` sont intacts.
  Serveur (base du bureau : `DELTASUB_MODE=bureau` ou `DELTASUB_PAGE` ≠ DeltaSub.html) : sans session → page de
  connexion `LOGIN_PAGE` à la place de l'app (toujours depuis le 09.12.2026 : plus de mode sans mot de passe) ; `/api/export` et `/api/import` réservés à `userAdmin` (`nas_admin`) ; ping sans
  chemin ; en-tête `Server: SUBGestion`. SUBGestion 3 en http:// : `sgSha` / `sgHacher` ont un repli JavaScript (pas de
  crypto.subtle hors contexte sécurisé).
  **HTTPS (07.10.2026)** : `https://gestion.substances.ch:7443` — certificat Let's Encrypt RSA (DNS-01 Infomaniak, conteneur
  `subgestion-certificat` = acme.sh, jeton dans `subgestion/certificats/infomaniak.env`, jamais dans git) ; serveur :
  `DELTASUB_TLS_CERT|KEY|PORT`, `DELTASUB_URL` → HTTPS servi par `ServeurTLS` (négociation dans le fil de la requête,
  certificat rechargé toutes les 6 h), HTTP → 308 vers l'adresse https, cookie Secure, HSTS ; `lan_ok` accepte aussi
  100.64.0.0/10 (Tailscale). ⚠ Le Python du Mac (LibreSSL 2.8) ne gère pas les certificats EC : garder RSA.
  **Relais local (10.10.2026)** : requête reçue de 127.0.0.1 (`relais_local`) = Tailscale serve ou proxy DSM → adresse réelle =
  DERNIÈRE de `X-Forwarded-For` (`ip_client`), refus de l'internet public et de Tailscale Funnel (`acces_ok`), cookie « Secure »
  si le relais est en HTTPS (`relais_https`), pas de renvoi vers gestion.substances.ch (`_vers_https`).
  **Hors du bureau (10.10.2026)** : Tailscale (réseau « paulosub.github », `tail7f12b9.ts.net`, HTTPS activé) — NAS =
  machine `nas-substances` ; app **https://nas-substances.tail7f12b9.ts.net** (relais `tailscale serve --bg 7790`, tâche DSM
  « Tailscale serve SUBGestion » au démarrage) ; partage `smb://nas-substances.tail7f12b9.ts.net/subgestion` (déploiement
  `nas/preparer.sh` depuis le MacBook) ; détails dans `nas/LISEZMOI.md`. Icône SUBGestion dans DSM : paquet `nas/paquet_dsm/`
  (`construire.sh` → `nas/a_copier/SUBGestion.spk`, installation manuelle ; la page `ui/index.html` choisit l'adresse de l'app).
- **Modèle de données = celui de Deltaproject** : une collection par table Derby, en
  minuscules (`project`, `contact`, `contactowner`, `staff`, `timelog`…), champs en
  MAJUSCULES comme les colonnes. Côté page : `DS.all(t)`, `DS.get(t,id)`, `DS.by(t,champ,v)`,
  `DS.save(t,rec)`, `DS.commit(ops)` (conflits annoncés, aussi entre deux onglets en base locale : « Version lue », Sécurité et données).
  ⚠ `TIMELOG.TIMEMONTH`, `DATEMONTH`, `TARGETHOURS0..11` : mois **0 à 11**.
  `CONTACTOWNER` = entité (personne : NAME1 = nom, NAME2 = prénom), `CONTACT` = adresse.
- **Reprise des données Deltaproject** (lecture seule, depuis la dernière sauvegarde
  nocturne de `/Volumes/SUBSTANCES/Deltaproject/Backup/`) :
  `outils_deltaproject/importer_dans_deltasub.sh` (REMPLACE les données DeltaSub, **sauf** les
  collections `PROTECTED` de `serveur_deltasub.py` — honoraires, contrats, factures, encaissements,
  QR, avancement, tâches — saisies dans DeltaSub : elles sont gardées, seuls les enregistrements
  manquants sont ajoutés).
  **Collections propres à SUBGestion (18.10.2026)** : `import_deltaproject` (`--importer-deltaproject … --force`, ce script,
  `reprise_subgestion.py`) ne remplace QUE les collections qu'alimente l'extraction (`collections_extraction` : tables de
  `schema.txt` en minuscules — vides et `SKIP_TABLES` comprises —, CSV, collections de `documents/*.json`). Toute autre
  collection (`sgapport`, `sgcontrattravail`, `sgcoutrevient`, `sgbouclement`, `sgacces`, `sganalyse`, `sgfaisa`, `sgfaisatexte`, `sg_meta`, et toute
  nouvelle collection de l'app) est gardée telle quelle, compteur `next_id:` compris, et listée en fin de reprise (meta
  `import_deltaproject` ▸ `propres`). Tables du schéma : inchangé (une table vide dans Deltaproject vide la collection).
  Documents convertis : `image` et `arriereplan` sont `PROTECTED_IF_EDITED` (logos ajoutés, arrière-plans dupliqués ou
  modifiés dans l'app gardés) ; `modeledocument` reste remplacé (seul « Français seulement » le retouche).
  ⚠ Une collection écrite par l'app sous le nom d'une table Deltaproject reste remplacée : l'ajouter à `PROTECTED` ou
  `PROTECTED_IF_EDITED`. Test : base temporaire `DELTASUB_DB` + mini-extraction (schema.txt, tables/APP.*.csv, documents/).
  Les outils utilisent le Java embarqué dans `/Applications/DELTAproject.app`.
- **Reprise de TOUTES les données Deltaproject dans SUBGestion (base locale du navigateur), sans perdre les saisies** :
  `python3 outils_deltaproject/reprise_subgestion.py` (06.10.2026). 1) SUBGestion ▸ Réglages ▸ Données & sauvegarde ▸
  Exporter ; 2) le script (au bureau, volume SUBSTANCES monté : dernière sauvegarde de /Volumes/SUBSTANCES/Deltaproject/Backup,
  ou `--extraction`/`--sauvegarde`) ; 3) Importer `deltasub/subgestion_reprise_*.json.gz`. Provenance déduite de la version `s`
  (plage de la reprise précédente : marque `sg_meta/import` {SEQ_DEBUT, SEQ_FIN}, sinon copie « Sauvegarde DeltaSub »), puis
  `import_deltaproject(force)` sur une base SQLite temporaire ; saisies locales effacées et absentes de Deltaproject → rétablies,
  saisies remplacées → `…_remplaces.json`. Les verrous (`documentlock`) ne sont jamais repris. `deltasub/` est ignoré par git.
- Cahier des charges : `_hors_git/ANALYSE_DELTAPROJECT.md` (hors de git) + manuel de l'ancien logiciel.

## SUBGestion — app unique (Facturation + tous les modules DeltaSub)

**`SUBGestion.html` est GÉNÉRÉ** (décision du 06.10.2026) : `python3 subgestion/construire.py`.
Ne jamais le modifier à la main — modifier `Facturation.html`, `DeltaSub.html` ou `subgestion/*`, puis reconstruire.
Les deux apps d'origine restent séparées et utilisables telles quelles.

- Base = `Facturation.html` (design, en-tête noir, accueil, tous ses modules). `subgestion/shell.css` + `shell.js` :
  accueil par domaines (Projets, Équipe, Finances, Système), un hub par domaine (`panel-sg-<k>`, config `SG_HUBS`),
  onglets du domaine dans l'en-tête (`#sg-tabs`), `goTab`/`goBack` enveloppés, reprise de session `sa_ui_state_sg`.
- DeltaSub est habillé (`subgestion/ds_theme.css`), relié (`ds_embed.js` : `go` signalé à `parent.sgDsOnGo`, menus
  Fichier/Edition… dans la barre d'outils, arbre des modules masqué), puis embarqué compressé (gzip+base64,
  `#sg-ds-src`) et écrit dans le cadre `#sg-ds-frame` (`document.write`, même origine) : aucun conflit de noms
  ni de CSS entre les deux codes. `location.reload()` de DeltaSub → `parent.sgDsReload()` (recrée le cadre).
- Données inchangées et partagées dans le même navigateur : localStorage `sa_*` et IndexedDB « DeltaSub ».
  Import / Export : sauvegarde Facturation + export / import de la base DeltaSub (`sgDsExport`, `sgDsImport`).
- Modules en double gardés et marqués « Registre Facturation » (données distinctes) : Carnet des PV, Contrôle du
  coût, Devis, Feuille d'heures, Rapport d'heures. L'Admin de Facturation reste un hub à part (`hub-admin`).

## SUBGestion 2 — nouvelle app, interface entièrement redessinée (moteur DeltaSub)

**`SUBGestion2.html` est GÉNÉRÉ** (06.10.2026) : `python3 subgestion2/construire.py`. Ne pas le modifier à la main.
Base = DeltaSub.html seul (pas Facturation) : même moteur, mêmes 45 écrans, mêmes données (IndexedDB « DeltaSub »).
SUBGestion v1 (`SUBGestion.html`) reste en place, inchangée.

- `subgestion2/nx.css` REMPLACE la feuille de style de DeltaSub (système de design « NX » : Inter, panneau
  graphite, accent violet #6c47ff, cartes arrondies). Ne ressembler ni à SUB (noir/jaune, Akkurat) ni à DeltaSub.
- Le cadre DeltaSub (#top, #bar, arbre #side) est remplacé par la coquille de `construire.py` (mêmes identifiants
  conservés, #top/#side masqués) + `subgestion2/nx.js` : navigation par flux (`NX_NAV` : Projets, Chantier & coûts,
  Contacts, Temps & dépenses, Équipe, Finances, Bibliothèque, Réglages), libellés renommés, historique ⌥←/→,
  palette ⌘K (`nxPal`), barre contextuelle `#nx-sub` (outils + filtre de l'écran), épinglés/récents (`nx_pins`, `nx_recent`).
- Écrans nouveaux (dans `VIEWS`) : `nx-home` (Aujourd'hui), `nx-projet`, `nx-contact`, `nx-collab` (fiches 360°),
  `nx-data` (sauvegarde). `go` et `icon` sont enveloppés/remplacés ; session propre `nx_view` (au lieu de `ds_view`).

## SUBGestion 3 — charte Substances + Facturation (version de référence au 06.10.2026)

**`SUBGestion3.html` est GÉNÉRÉ** : `python3 subgestion3/construire.py` (v1 et v2 restent en place, inchangées).
- Moteur DeltaSub (même document) + app Facturation embarquée (gzip+base64 `#fx-src`, cadre `#fx-frame` dans `#fx-layer`,
  sans en-tête, `SG_EMBED`, reprise de session désactivée, clé `sa_ui_state_sg3`, `location.reload` → `parent.sgFxReload`).
- Charte « sub-ide_Charte graphique_OFFICIELLE » (01-IDENTITY/00-CHARTE) : Akkurat partout (`local()` — polices installées
  sur le poste, NON embarquées : licence desktop Lineto), nuancier principal noir #1d1d1b / gris #706F6F / jaune #FFF266
  #FEF6B0 / bleu nuit #003346 #636E7E, secondaire (rouge #BD1E42, orange #D7860D, vert #98C21F, turquoise #4CBAB5, bleu
  #3F4193) réservé aux états ; filets noirs 2 px, angles droits. Logo officiel : `subgestion3/logo_substances.svg`.
- Navigation (`SG_DOM` dans `sg3.js`, décision du 06.10 soir : MENU À GAUCHE, organisation de la v2 ; ordre des domaines depuis le
  18.10.2026 : Accueil, Affaires, Temps, Projets, Contacts, Chantier, Équipe, Ressources humaines, Facturation, Finances… ; depuis le 03.12.2026
  (Paulo : « déplacer en dessous ») : Cockpit, Affaires, Projets, Heures, Notes de frais, Contacts… ;
  **Chantier retiré du menu de gauche (20.10.2026)** : domaine gardé dans `SG_DOM` avec `menu:0` (ignoré par `sgSide`) — ses modules
  (Estimations, Descriptifs & devis, Appels d'offres, Contrôle des coûts, PV de chantier) s'ouvrent par la page du projet, le tableau de bord
  du projet ▸ Chantier, la vue d'ensemble `dom-chantier` et ⌘K ; droits et code d'accès inchangés ;
  Projets = Mes projets, Suivi & écarts, Registre, sous-menu dépliable « Tâches » (Urgent, En cours, Réglé — termes de l'ancien logiciel depuis le 19.10.2026, « En traitement » affiché « En cours » : items `grp` / `st`,
  `sgSideItems`, état `nx_sub3`) avec pastilles `sgPastille` (rouge = urgentes, verte = en cours, `sgTachesCompte` = ptModuleRows de
  l'utilisateur) — « Tous les projets » retiré, `sgOuvrirDomaine` → `nx-pdom` ; catégorie « architecture » affichée « Projets ») : menu bleu nuit
  (logo blanc, Rechercher ⌘K, domaines dépliables → modules — depuis le 18.10.2026 le NOM du chapitre ouvre sa vue d'ensemble et le
  déplie, la flèche seule déplie / replie, plus d'entrée « Vue d'ensemble » —, module actif en jaune, fiche ouverte (projet, contact…) juste sous le
  titre de son chapitre (19.10.2026), Favoris, pied
  utilisateur, réduction ⌘\ / auto < 1000 px) + en-tête blanc (historique, rubrique, titre ; boutons « Créer » et « ⋯ » masqués à la demande le 23.10.2026 — `#nx-new` / `#nx-more` gardés pour le
  minuteur et le mode chantier, leurs commandes restent dans ⌘K et Réglages ▸ Données & sauvegarde) + barre contextuelle
  `#nx-sub`. Variante « barres en haut » sauvegardée : `SUBGestion3_backup_20261006_2227_barre_haute.html` et
  `subgestion3/_backup_20261006_2227_barre_haute/`. ⚠ Ne jamais utiliser la classe `ov` (= voile des fenêtres DeltaSub,
  cherché par `$$('.ov')`). Vue d'ensemble par domaine (`dom-<k>`), modules Facturation
  = vues `fx-<onglet>` (arg `new`, `c:<id>`, `f:<id>`, `sync`), le cadre signale ses onglets via `parent.sgFxOnTab`.
  **Bibliothèques PDF intégrées (10.10.2026)** : pdf-lib 1.17.1, fontkit 1.1.1 et pdf.js 3.11.174 (copies du registre npm, empreinte
  sha512 vérifiée au téléchargement, gardées dans `subgestion3/vendor/`) sont intégrées DANS `Facturation.html` même : blocs
  `<script type="text/plain" data-vendor="…" id="vend-…">` (pdf-lib et fontkit dans `<head>`, exécutés par un petit script chargeur ;
  pdf.js et son worker avant `</body>`, exécutés à la demande par `offreLoadPdfJs`, worker fourni par `GlobalWorkerOptions.workerPort`
  à partir d'un blob : marche aussi en file://). Plus aucun appel à unpkg / cdnjs, hors connexion possible, dans Facturation seule comme
  dans SUBGestion v1 et v3. Les deux constructeurs (`subgestion/construire.py`, `subgestion3/construire.py`) vérifient l'empreinte
  SHA-256 de chaque bloc (`VENDOR_SHA256`, identique dans les deux) et qu'aucun site externe ne subsiste (arrêt sinon) ;
  `nas/nettoyer.py` laisse ces blocs intacts (regex `B64`). Mise à jour d'une bibliothèque : télécharger depuis npm (vérifier
  l'empreinte), remplacer dans `vendor/` ET dans les blocs de Facturation.html, puis mettre à jour `VENDOR_SHA256` (deux fichiers).
  **pdf.js (11.10.2026)** : `offreLoadPdfJs` remplace `window.pdfjsLib` par un objet qui hérite du module et dont `getDocument` ajoute
  `isEvalSupported:false` (faille CVE-2024-4367) et un worker unique `PDFWorker.fromPort` ; chaque aperçu appelle `pdf.destroy()`
  après le rendu (mémoire libérée, worker gardé : il n'appartient à aucun document). `pvLogoPng` charge pdf.js lui-même.
  `ibtn` enveloppé : icône + libellé (masqué si colonne < 560 px). Session `sg3_view`, favoris `nx_pins3`.
- **Uniformisation (06.10.2026)** : `subgestion3/fx_theme.css` (injecté en fin de Facturation embarquée) donne aux modules
  Facturation le graphisme commun — cartes à filet noir, boutons réduits à 3 sortes (bleu nuit / contour noir / rouge,
  par classe ou couleur en ligne), tableaux à en-tête blanc, champs, cockpits en version claire, titres en double masqués ;
  les aperçus et documents PDF ne sont pas touchés. Comportement commun : `toast`, `chConfirm`, `alert` de Facturation →
  `parent.toast` / `sgConfirm` / `sgAlert` (fenêtres du moteur), « / » filtre aussi dans Facturation, bouton « Fiche »
  (`#sg-ctx`, `sgCtxSync`) quand un projet, un contact ou un membre est sélectionné dans une liste du moteur.
- **Améliorations 1 à 10 (06–07.10.2026)** : tout dans `subgestion3/sg3_plus.js` (concaténé après `sg3.js` par le
  constructeur ; sauvegarde d'avant : `SUBGestion3_backup_20261006_2333_avant_ameliorations.html` + `subgestion3/_backup_…`).
  1. Sauvegarde automatique de la base de gestion (2 min après une modification, + au démarrage si > 12 h) : serveur 7788
     `POST /gestion/sauver` → dossier « Sauvegarde Gestion » (rotation 48 h / 60 jours / mensuelle ; `GESTION_BACKUP_DIR`),
     sinon dossier choisi dans Chrome (File System Access, 40 fichiers). État `sg3_sauvegarde`, pied du menu, Réglages ▸
     Données (restaurer `/gestion/lire`). IndexedDB « SUBGestion » (`reglages`, `fichiers`).
  2. Un seul registre : Réglages ▸ « Réunir les registres » (`nx-reunir`) — carnet d'adresses Facturation → Annuaire
     (le carnet du PV lit l'Annuaire ∪ reste du carnet), saisies d'heures « fh » → `timelog` (`sg3_heures_reprises`),
     contrats ↔ projets (code d'affaire exact puis préfixe ; liens manuels `sg3_liens`). Doublons Facturation (carnet,
     feuille/rapport d'heures, devis, contrôle du coût) déplacés en « Archives » de Réglages.
  3. Fiche projet = centre de pilotage : onglets Vue d'ensemble, Temps, Phases & budget, Intervenants, Contrats & factures,
     Chantier, Documents, Notes & tâches (`sg3_fiche_onglet`) ; actions Saisir du temps, Facturer (`fx-saisie` arg
     `nf:<contrat>` / `fx-calchono` `newaff:<n°>`), PV (`fx-pv-chantier` arg `pv:<n°>`).
  4. Finances ▸ « Rentabilité des projets » (`nx-renta`, `sgRenta`) : honoraires HT, coût du temps (taux internes
     `staffrate`), facturé, encaissé, marge, alertes (rouge/orange) ; affaires internes exclues (`sgInterne`) ; CSV. Administrateur seulement
     (10.12.2026, « Montants liés aux salaires ») ; `sgRenta` rend `cout`, `marge`, `reste` et `conso` à null sans ce droit.
  5. Accueil « À traiter aujourd'hui » (`sgATraiter`) : factures échues, contrats envoyés non signés > 30 j, jours sans
     saisie, tâches en retard, alertes de rentabilité (chef de projet, 10.12.2026 : « Phases au-delà des heures du contrat »), registres à
     réunir, sauvegarde ancienne ; pastille sur « Accueil ».
  6. Fichiers joints et PDF sans serveur DeltaSub : `ch03aApi/ch03aUrl/ch03aOnglet/ch03aLien` remplacés — contenus en
     IndexedDB (SHA-256) + copie serveur `/fichiers/ranger` ; ancien dépôt lu via `/fichiers/lire` (« Rapatrier ») ;
     PDF HTML → Chrome du serveur `/html2pdf` ; fusion/superposition par pdf-lib du cadre (⚠ tableaux créés avec
     `w.Array.of(…)` : pdf-lib vérifie `instanceof Array` de SON domaine) ; visionneuse intégrée `.sg-visu` (`sgVisionneuse(b,nom,o)`,
     11.10.2026 : n'affiche que des types sans script — PDF (lecteur de Chrome), images par `<img>`, texte brut dans un cadre
     `sandbox` ; HTML seulement pour les documents faits par l'app, `o.interne`, cadre `sandbox="allow-same-origin allow-modals"`
     sans scripts — un fichier déposé HTML / XML ne s'exécute jamais) ; `window.SG3_FICHIERS` = dépôt assuré par SG3 ; version d'un
     nom supprimé (R9, `/api/file?version=`) demandée au serveur du NAS en mode bureau (sinon 409 en recréant le même nom).
  7. Saisie de temps rapide (`sgSaisieRapide`, mêmes règles que la Feuille de temps ; soi seulement, sauf administrateur) + minuteur (`sg3_minuteur`, pastille
     d'en-tête) ; Créer ▸ Saisie de temps, ⌘K.
  8. Libellés « Affaire » → « Projet » à l'affichage (enveloppes de `grid`, `ibtn`, `popMenu`, `dialog` ; les impressions et
     modèles gardent « Affaire ») et dans les textes de la coquille ; émojis de Facturation → icônes au trait (observateur
     dans le cadre, jamais `.offre-page`) ; palettes `PAL` / `YEAR_COLORS` du cockpit → couleurs de la charte (constructeur).
  9. Accès protégé (Réglages ▸ `nx-acces`) : code par poste, empreinte PBKDF2-SHA-256 salée dans `localStorage`
     `sg3_acces` {sel, hash, doms, delai}, déverrouillage par onglet (`sessionStorage` `sg3_ouvert`), reverrouillage après
     inactivité, cadenas au pied du menu ; montants masqués à l'accueil et dans les fiches quand verrouillé. Protection de
     l'interface, pas de chiffrement. **Code oublié** : dans Chrome, sur la page SUBGestion, ⌥⌘J (console) puis
     `localStorage.removeItem('sg3_acces')` et recharger — aucune donnée perdue.
  10. PV de chantier sur tablette : bouton « Mode chantier » (menu masqué, plein écran, formulaire pleine largeur, champs
      16 px, cibles ≥ 40 px, aperçu PDF derrière un bouton) ; présentation tactile d'office sur écran tactile
      (`pointer:coarse`). Limite : sur iPad, il faudra héberger l'app (NAS) et synchroniser les données (chaque navigateur a
      sa propre base).
  `fact_backup_server.py` doit être relancé sur le Mac Studio (`python3 -I`) pour offrir les nouvelles routes (`/gestion/*`, `/fichiers/*`,
  `/html2pdf`) ; depuis le 09.12.2026, toutes par la fonction `sgMac` (clé `X-SG-Cle`, voir « Sécurité et données »).
- **Profils d'accès (07.10.2026)** — Administrateur (tout), Chef de projet, Collaborateur ; droits des deux derniers réglables
  dans Réglages ▸ Profils et accès (`nx-profils`, collection `sgacces` : `role:cdp|collab` {DROITS}, `user:<APPUSER.ID>`
  {PROFIL}, `couleurs` {C:{USERID:#hex}} pour les PV). 14 droits (projets visibles / modifiables, heures, notes de frais,
  chantier, PV, documents, contacts, équipe/taux, contrats, factures, finances, bibliothèque, réglages) — listes `SG_DROITS` /
  `SG_DEFAUTS` identiques dans `serveur_deltasub.py` et `sg3_plus.js` (bloc 11). « Ses projets » (de toutes les fiches de collaborateur liées au compte : `sgMesFiches`) = équipe du projet
  (projectmember RESPCONTACT/CONTACT = PERSON_ID du collaborateur) + projets où il a saisi des heures (depuis le 09.12.2026, pour le
  collaborateur : équipe du projet seulement ; d'un projet où il a des heures sans être dans l'équipe, il ne reçoit que sa configuration de
  saisie et ses propres heures et frais). Compte sans profil : administrateur s'il a superadmin/userAdmin, sinon collaborateur (base sans
  jeux de privilèges : seul un profil administrateur enregistré l'est). **Appliqués par le serveur du NAS** (toujours depuis le 09.12.2026,
  l'ouverture de session y étant obligatoire) : `/api/snapshot` et `/api/changes` filtrés (index `SG_IDX` :
  enregistrement → projet / collaborateur), `/api/kv` filtré (contrats, factures, PV réduits au périmètre ; données RH de
  Facturation cachées), écritures refusées (403 « droits »). Depuis le 10.12.2026, « Équipe : taux » = données du personnel (heures dues,
  vacances, adresses privées) et « Finances » = honoraires, facturé, encaissé : coûts et IBAN, voir « Sécurité et données ». Côté app : menu (`sgVueOk`, qui remplace aussi les droits d'origine Deltaproject), accueil personnel, fiches,
  feuille d'heures (son nom seulement ; admin : tous les collaborateurs actuels), poste changé de main → données
  Facturation de l'utilisateur précédent effacées (`sg3_kv_user`). Fichier ouvert par double-clic : seul, administrateur.
  **Administration masquée au collaborateur (04.12.2026, Paulo : « supprimer administration pour collaborateur »)** : `sgVueOk` refuse au profil `collab`
  `dom-administration` et tout écran listé dans le chapitre Administration de `SG_DOM`, y compris ses sous-menus venus d'autres chapitres (Équipe ▸ Membres…) ;
  le chef de projet garde ce que ses droits permettent. Interface seulement (le serveur filtre déjà les données selon les droits).
  **Administration et Bibliothèque réservées à l'administrateur (05.12.2026, Paulo, essai « Chef de projet », les deux chapitres encadrés : « afficher
  uniquement pour admin »)** : le chef de projet ne les voit plus non plus — menu, vues d'ensemble, ⌘K et `go` (`sgVueOk` : `dom-administration`,
  `dom-biblio`, tout écran du domaine `biblio` et des sous-menus d'Administration). Exception : `SG_FX_PROJET` (`fx-contrats`, `fx-calchono`, `fx-factures`,
  `fx-saisie`) reste permis selon les droits (contrats, factures), parce que la page du projet s'en sert (Offres d'honoraires, Contrats honoraires, Factures :
  `sg3_offres.js`) ; ces quatre écrans sont seulement retirés du menu, des vues d'ensemble et de ⌘K (`sgMenuVu`, lu par `nxCan` de `sg3.js`). Le droit
  « Bibliothèque » des profils (aucune / lecture / écriture) ne règle plus que l'écriture (bibliothèque d'articles des soumissions).
  **Tuiles GRISÉES de la page du projet (23.12.2026, PROVISOIRE ; Paulo, une annotation par tuile : « griser et bloquer pour le moment pour collaborateur et chef de projet », « griser et
  inaccessible par tous sauf admin et concepteur »)** : `SG_TUILES_GRISES` (`sg3_plus.js`, par groupe) = Avancement des prestations ; Séances ; Planning du projet, Surfaces et volumes, Calcul
  des coûts (groupe Projet) ; Soumission, Planning du chantier. Pour tout autre profil que l'administrateur et le Concepteur, la tuile est visible, grisée, avec un cadenas « Réservé à
  l'administrateur » ; ni la tuile ni la page (« ID|Séances »…) ne s'ouvrent (`sgGrise(d, groupe)`), ni les anciens écrans Affaires (enveloppe de `domainView`). Passe avant
  `SG_PDOM_ADMIN` / `SG_PMOD_ADMIN` (tuiles masquées : Frais, Estimations — demande de la griser annulée par Paulo le même jour —, Descriptifs & devis) ; retirer une tuile de la liste la
  ramène à son état d'avant. Faisabilité garde son Calcul des coûts ; une soumission s'ouvre encore depuis Conditions générales. Règle de l'interface : le serveur est inchangé.
  Test : `test_coquille_profils_fonctions` (`GRISEES`).
  **Archives aussi (même jour, essai « Chef de projet » : « supprimer pour chef de projet et collaborateur »)** : `dom-archives` et les écrans du chapitre
  refusés au chef de projet et au collaborateur, sauf `SG_ARCH_GARDE` (Registre `aff-gestion`, Suivi & écarts `aff-controlling` : d'autres écrans les
  ouvrent) — ces deux-là seulement retirés du menu (`sgMenuVu`) et gardent leurs droits propres.
  **Bibliothèque et Archives réservées au Concepteur (09.12.2026, Paulo, essai « Administrateur » : « dans administrateur supprimer Bibliothèque et
  archives »)** : l'administrateur ne les voit plus non plus — menu (le chapitre Archives `vide:1` n'est montré que si `nxCan('dom-archives')`, `sgSide` de
  `sg3.js`), vues d'ensemble, ⌘K et `go` (`sgBiblioArchives` dans `sgMenuVu` et `sgVueOk`) ; liens « Ancienne version » des pages Offres / Contrats / Factures
  du projet masqués d'eux-mêmes (`vueOk`) ; `SG_ARCH_GARDE` (Registre, Suivi & écarts) reste ouvert par les autres écrans. ⚠ Hors des aperçus de Claude,
  l'app s'ouvre en administrateur par double-clic : Bibliothèque et Archives n'y apparaissent plus ; sur le NAS (mot de passe obligatoire depuis le
  09.12.2026), donner le profil Concepteur au compte de Paulo (Réglages ▸ Profils et accès) pour les retrouver.
  **Bibliothèque « Aucun accès » (03.12.2026, Paulo : « ajouter l'option non accessible pour la bibliothèque pour chef de projet et collaborateur »)** :
  niveaux du droit `bibliotheque` = aucune | lecture | ecriture (`SG_DROITS` de `sg3_plus.js` et de `serveur_deltasub.py`, identiques ; défaut inchangé :
  lecture) ; « Aucun accès » → tout le chapitre Bibliothèque (domaine `biblio`, Documents Substances compris) masqué du menu, de ⌘K et refusé par `go`
  (`sgVueOk`) ; les données restent (les impressions utilisent leurs modèles). Serveur du NAS : liste à jour après redémarrage du conteneur.
- **Essai des profils « Tester l'app comme… » (03.12.2026, bloc 62, `subgestion3/sg3_essai.js`, concaténé en dernier ; Paulo : « afin de tester l'app je
  souhaite afficher 3 types de collaborateur afin de vérifier ce que chacun peut voir et définir pour chacun les accès »)** : Réglages ▸ Profils et accès, carte
  en tête — Administrateur, Chef de projet, Collaborateur, chacun avec un membre de l'équipe (d'office : l'utilisateur réel pour l'administrateur, sinon le
  membre d'un compte qui a ce profil) et « Voir l'app comme … ». L'app s'affiche alors comme pour cette personne : `SG_ACC` = profil choisi et ses droits
  (`sgDroitsRole`, `auth:true`, `essai:true`), `ME.staff` = le membre (« ses projets », feuille d'heures), `ME.u` = son propre compte s'il en a un (jamais celui de
  l'utilisateur réel), sinon celui de l'utilisateur réel mais sans les droits d'administration de l'ancien logiciel (`userAdmin`, `admin`, `superadmin` : enveloppe
  de `ch08aCan`) — Gestion des utilisateurs et Paramètres système ne sont donc pas montrés à un chef de projet ou un collaborateur. Bandeau orange en bas de
  l'écran (`#sg-essai`) : profil et membre modifiables, « rien n'est enregistré », « Régler les accès » (quitte l'essai et ouvre Profils et accès), « Quitter
  l'essai ». Pendant l'essai, `DS.commit` est refusé avec un message : c'est une visite (depuis le 09.12.2026, rien n'est écrit non plus dans
  Facturation : voir « Sécurité et données »). Essai gardé pendant la séance de l'onglet (`sessionStorage`
  `sg3_essai`, repris après un rechargement si l'utilisateur réel est administrateur) ; réservé à l'administrateur. Limites : toutes les données restent chargées
  sur ce poste (sur le NAS, le serveur ne transmettrait que le périmètre du profil).
  Vérifié dans l'aperçu (base de test) : chef de projet, collaborateur, administrateur, écriture refusée, retour au profil réel. Débogage : `window.SGESSAI`.
- **Validation des contrats et factures** : modifiés par un profil au niveau « validation » → `_validation` {etat a_valider |
  valide | refuse, par, le, motif} posé par le SERVEUR (jamais par le poste) ; décision `/api/valider` (admin ou niveau
  « édition ») ; Facturation ▸ À valider (`nx-valider`) ; PDF définitif, « envoyé », « signé » bloqués tant que non validé.
- **PV de chantier** (`Facturation.html`) : ajouts / modifications / suppressions d'un collaborateur (droit PV « saisie »)
  marqués à son nom et sa couleur (`ln._a`, `ln._sup`, `sec._a`, `pv._ent` ; `parent.sgPvAuteur()`, `parent.sgCouleur()`) ;
  le validateur (« validation » : chef de projet, admin) valide ; « À envoyer » réservé au validateur, marques retirées
  avant l'envoi (le PDF n'en garde rien). Envoi : `pvEnvoiMail` → serveur de sauvegarde du Mac (`/pdf?mode=pv` dans
  « PDF PV », `/mailpdf?dossier=pv&to=a,b` : brouillon Apple Mail avec le PDF et tous les destinataires « D ») ; sinon
  feuille de partage (iPad) ; sinon PDF téléchargé + mailto.
- **Français seulement** — affichage (DeltaSub.html) : `nmFr` / `trFr` / `TRAD_FR` ; saisie : NAMEFR seulement (nouveaux
  enregistrements, formulaires, fonctions ; import de modèles : pages « fr » seulement ; `LANG_T` / `TPL_LANG` = français).
  **Base (07.10.2026)** : `frSeulOps()` / `frSeul(ops)` (moteur) retirent NAMEGE / NAMEIT / NAMEEN (français manquant complété
  par `trFr`), ne gardent que « fr » des modèles, suppriment documents types, gabarits et catalogues étrangers qui ont une
  version française (catalogue : ≥ 80 % des codes), traduisent provisoirement les autres (eBKP-T → « eCCC-GC (traduction
  provisoire) » : correspondances BKP→CFC / eBKP-H→eCCC-Bât de la base, puis `FR_CAT_DE`), mettent la langue des comptes,
  adresses et documents à 2 et corrigent les Œ / œ mal décodés. SUBGestion 3 (bloc 16 de `sg3_plus.js`) : **fait d'office,
  sans fenêtre de confirmation (19.10.2026, demande de Paulo)**, pour l'administrateur au démarrage dès qu'une autre langue reste ou revient
  (p. ex. après une reprise Deltaproject), et par le bouton de Réglages ▸ Données & sauvegarde ; bilan en message et dans Réglages ; sauvegarde juste avant (NAS : `POST /api/sauvegarder` →
  `avant_francais_<date>.sqlite` dans les sauvegardes, hors rotation ; local : sauvegarde habituelle) ; marque
  `sg_meta/francais` {DATE, N cumulé}. Sur le NAS, comptes et fonctions (`CH08_ADMIN_T`) exigent le droit Deltaproject
  « gestion des utilisateurs » : sans lui, ils sont laissés tels quels (signalé). Facturation : langue du carnet = Français.
  Traces de l'ancien logiciel dans la base (10.10.2026) : `FR_TRACES` + préfixe « DELTA … » (groupes de modèles `modelegroupe.libelle`,
  `formtemplategroup.NAMEFR`, `defaultpath.NAMEFR` → « Substances Originaux » (choix de Paulo, 18.10.2026 ; les 14 groupes de la base du
  NAS renommés le même jour), « Fichiers », …), catalogues « eCCC-… » → « Éléments … »
  (`FR_TRACE_CAT`, test `/^e[C]CC-/` qui survit au nettoyage) ; compteur `traces` ; `sgFrReste()` les détecte. `FR_CAT_SANS_FR` :
  « traduire » (fichier local) / « supprimer » (NAS).
  **Modèles venus de l'ancien logiciel en allemand (19.10.2026)** : `frSeulOps` traduit aussi les textes allemands restés dans la version
  « fr » des modèles d'impression (texte des éléments et des champs, préfixes du `format` « Seite », « Tel », « Dir »…, noms de bandes ;
  `FR_MODELE_TXT`, termes des modèles français de la base, apostrophe droite) et du document type sans version française (« Jahresbericht »,
  `FR_DOC_TXT`) via `frTradContenu` ; donne un libellé français aux modèles qui n'en ont pas (`FR_MODELE_NOM` d'après le nom de fichier,
  sinon `FR_MODELE_TYPE`) ; arrière-plans aux noms allemands ou italiens (`FR_FONDS`, `frFondEtranger`) : remplacés par l'arrière-plan
  français identique ou copiés sous un nom français (« … (vierge) »), références des modèles (« nom.xml ») mises à jour, supprimés si aucun
  modèle ne s'en sert. Compteurs `textesModeles`, `nomsModeles`, `fonds`. Base du NAS (essai à blanc du 19.10) : 1'443 textes, 55 noms,
  28 arrière-plans. ⚠ L'opération exige la route `/api/sauvegarder` du serveur (sinon : arrêt, rien n'est modifié).
- **Coût de revient** (Ressources humaines, `nx-coutrevient`, collection `sgcoutrevient`) : charges sociales, frais généraux par poste,
  temps de travail, marge ; par collaborateur salaire, mois, occupation, vacances, absences, part facturable, frais directs ;
  taux interne = coût annuel ÷ heures de présence → « Appliquer » écrit `staffrate`.
- **CCT vaudoise** (CCT des bureaux d'architectes et ingénieurs vaudois du 1.1.2023 : 42,5 h/sem., 9 fériés VD, 5 semaines de
  vacances, 6 dès 50 ans et avant 20 ans) : fériés vaudois appliqués automatiquement (`publicholiday`, « Lundi du Jeûne » =
  TYPECODE 3 calculé dans `holidayDate`) ; Ressources humaines ▸ Heures dues et vacances (`nx-cct`) : heures dues par mois
  (`stafftargettime`) et droit aux vacances (`staff.HOLIDAYS`, en heures) selon le taux d'occupation (celui du coût de
  revient), l'âge (naissance = contactowner de la personne) et la période d'engagement — créés d'office pour l'année en
  cours et la suivante ; Ressources humaines ▸ Bouclement annuel (`nx-bouclement`, collection `sgbouclement`) : heures sup. et soldes de
  vacances, validation par collaborateur, transfert → `TARGETTIMEREDUCTION` (report) et `HOLIDAYBALANCE` de l'année suivante.
- **Contrats de travail** (Ressources humaines, `nx-contrats-travail`, bloc 14 de `sg3_plus.js`, collection `sgcontrattravail`, réservée
  à l'administrateur sur le NAS) : « contrat » (engagement ; « Nouvel engagement » crée aussi la personne, ses adresses et le
  collaborateur), « avenant » (nouvelles conditions dès une date d'effet), « fin » (résiliation : reçue le, fin légale CCT
  art. 10 — essai 3 mois / 7 jours, puis 1 / 2 / 3 mois pour la fin d'un mois —, dernier jour de travail). Conditions en
  vigueur (`sgCtrEnVigueur`) → coût de revient (salaire, mois, taux : lecture seule là-bas) et heures dues (taux par jour).
  Décompte de sortie (`sgDecompteSortie`) : vacances au prorata, heures sup., jours ouvrés restants, dernier jour conseillé,
  solde à payer (salaire horaire CCT art. 25 = annuel ÷ (h/sem. × 52,14)). Documents au texte du modèle du bureau
  (« 19_Contrat employé », contrat 4 pages ; avenant ; confirmation de fin + décompte) ouverts dans la visionneuse (Imprimer →
  PDF). Grille des salaires minimaux CCT 2026 (`SG_GRILLE`, avenant du 26.11.2025) : contrôle du salaire (annuel, au prorata
  du taux). Contrat du bureau plus favorable que la CCT : 6 semaines de vacances dès le 1er janvier de l'année des 50 ans
  (appliqué au calcul) ; heures sup. positives au 31.12 compensées en vacances (option du bouclement, par défaut).
  Clause de commission sur les mandats apportés : case « Commission » + paliers `COMM_*` (voir Apports de projets).
- **Ressources humaines (07.10.2026)** — domaine `rh` de `SG_DOM` (après Équipe), réservé à l'administrateur (droits
  « équipe : taux » + « réglages ») et protégé par le code d'accès (« rh » dans `SG_ACC_DEF`, ajouté aussi aux réglages
  existants jusqu'au premier choix : `rhVu`). Occupation et effectif (`nx-occupation`, bloc 15) : taux d'occupation mois par
  mois (contrat + avenants en vigueur au 15 du mois ; avant le premier contrat enregistré, son taux ; sinon coût de revient),
  effectif et ETP, arrivées / départs, charge du mois (heures dues CCT, saisies, disponibles / attribuées de la planification),
  échéances RH (fin du temps d'essai, fin d'un CDD, fin des rapports de travail et départ, année des 50 ans, sans contrat,
  avenant de l'année, salaire sous le minimum CCT), export CSV ; puis Contrats de travail, Heures dues et vacances, Bouclement
  annuel, Coût de revient, Planification RH (`mg-planning` : disponibilité, occupation, attribution), Suivi RH (`mg-collab`).
  Équipe garde Membres, Tous les membres, Anciens membres, Temps de l'équipe.
- **Apports de projets (08.10.2026)** — Finances ▸ Apports de projets (`nx-apports`, bloc 17 de `sg3_plus.js`, collection
  `sgapport`, réservée à l'administrateur sur le NAS : lecture et écriture, comme `SG_T_SALAIRES`). Clause du contrat de
  travail (conditions particulières) : commission de x % des honoraires facturés HT (hors frais, acomptes déduits), versée au
  décompte final une fois tous les honoraires encaissés, due aussi après le départ ; x selon le montant des travaux TTC —
  paliers du contrat `COMM_T1` % sous `COMM_S1`, `COMM_T2` % jusqu'à `COMM_S2`, `COMM_T3` % au-delà (modèle 3 / 4 / 5 %, 2 et
  8 mio ; saisis dans le dialogue du contrat, repris dans son texte ; sans contrat : le modèle). « apport » {STAFF_ID,
  PROJECT_ID, DATE, TRAVAUX (vide = CFC 1, 2, 4, 5, 9 du calcul d'honoraires des contrats reliés), TAUX (vide = paliers),
  FINAL, REMARQUE} ; « versement » {STAFF_ID, PROJECT_ID (vide = acompte sur l'ensemble), DATE, MONTANT, REMARQUE}.
  Honoraires / facturé / encaissé = `sgRenta` (contrats Facturation reliés au projet). Acquise = facturé HT × taux ; exigible
  si décompte final saisi, ou tout facturé (ou affaire terminée) et tout encaissé ; solde = acquise − versé. Écran : par
  collaborateur (clic = détail), conditions, projets apportés, évolution (cumuls mois par mois, tableau annuel), versements,
  CSV ; Accueil ▸ À traiter « Commissions d'apport à verser » quand une commission devient exigible.
- **Contrôle des coûts ▸ chapitre DOCUMENTS (10.10.2026, moteur `DeltaSub.html`)** — dernier chapitre de l'éditeur d'un contrôle des
  coûts (`CC_SECS`, sans sous-nœud « Documents » de CH-01) : `ccDocsDraw` liste tous les `depotfichier` du dossier du document
  (`Construction/Costcontrol/<P>/<D>/coco` et sous-dossiers, libellés `CC_DOC_SOUS`), dépôt de tout type de fichier (bouton ou
  glisser-déposer) dans `…/coco/documents` via `ch03aDeposer` (PROJECT_ID de l'affaire → visible aussi dans la fiche projet ▸ Documents),
  Ouvrir (`ch03aOuvrir` → visionneuse SG3 ; le premier fichier choisi ; Entrée), Télécharger, Supprimer (`ch03cSupprimerDlg` ; touche
  Suppr), grille multi-sélection, redessin `ch03cSuivre`. `ccDocsDraw(pane,E,G)` remplit la grille `G` de l'éditeur (menu Fonctions :
  copier, CSV, imprimer) ; tri et sélection gardés dans `CCV.docsSt` / `CCV.docsSel` (clés disparues purgées). Avant l'envoi : nom
  (`ch03aNomValide`) et taille (`CH03A_MAX`) contrôlés, dossiers glissés ignorés (`webkitGetAsEntry`). Filet au-dessus de DOCUMENTS
  dans le menu. **Menu léger de DOCUMENTS (13.10.2026)** : les nœuds « Documents » des sections (documents imprimés et PDF de chaque
  section, `ch01aDocsDraw`) ne sont plus sous chaque section mais regroupés sous DOCUMENTS, un par section, avec son nom (`CC_SEC_LIB` :
  Contrôle du coût, Devis général, Mutations, Adjudications…) ; `ch01aDocNode(s, side, redraw, lib)`, intertitre « Documents · <section> ». Lecture seule si `ch03dLecture(E)` ou profil sans droit « documents : dépôt ».
  DeltaSub seul sans serveur (`ch10cLocal()` et pas `window.SG3_FICHIERS`) : chapitre en lecture seule avec message (pas de dépôt).
  Fiche projet ▸ Documents : titres de groupe lisibles (`sgDossierLib` : « Contrôle des coûts › <document> › Adjudications »…).
- **Chapitres PROVISOIRES « Honoraires (ancien) » et « Facturation (ancien) » (13.10.2026) — RETIRÉS le 09.12.2026** (audit : domaines, sous-menus
  d'Archives, vues `anc-*` et bloc 18 retirés ; la collection `sganalyse` reste dans la base). Description d'avant, pour mémoire — domaines `ancien` et `ancienf` de
  `SG_DOM` (`prov:1` → étiquette « prov. » dans le menu), bloc 18 de `sg3_plus.js` : les deux modules de l'ancien logiciel tels que le
  moteur les reproduit, pour les comparer avec le chapitre Facturation. Honoraires : `anc-offres|contrats|avancement` (`sgAncProjet(domaine)` :
  liste des projets | `domainView`), `anc-mg-contrats`. Facturation : `anc-factures`, `anc-controle` (fact-controle), `anc-heures`
  (aff-controlling : heures et frais facturés, transfert en facture), `anc-mg-factures`, `anc-reglages` (`admPane` : tarifs, gabarits,
  comptes QR). Vues du moteur reprises par `Object.create` ; bandeau jaune en tête (`sgAncBandeau` : équivalent actuel, « Noter une
  remarque » → page du bon chapitre). « Comparer et noter » par chapitre (`sgAncComparer('h'|'f')` → `anc-comparer`, `ancf-comparer`) :
  thèmes `SG_ANC_THEMES` (6 honoraires, 10 facturation ; constat relevé dans le code le 13.10.2026), notes dans la collection `sganalyse`
  {ID = thème | `synthese` | `synthese-fact`, TEXTE, MODIFIE, PAR} (base partagée du NAS ; « Copier toutes les notes »).
  Droits : finances + contrats + factures ; protégés par le code d'accès comme Facturation / Finances (`SG_ACC_DEF`, `ancVu`).
  Ne jamais écrire « Deltaproject » dans ces textes (la version servie le remplacerait) : « ancien logiciel ». Pour les retirer :
  supprimer les domaines `ancien` et `ancienf` de `SG_DOM` et le bloc 18 (les notes restent dans la base).
- **Clic droit dans les tableaux (13.10.2026)** — bloc 19 de `sg3_plus.js` : menu contextuel (`sgMenuAt`, `sgMenuPanneau`, sous-menus,
  classe `menu sg-cmenu`, mêmes filtres de droits `ch08bGuardItems` et libellés `sgLib` que `popMenu`). Grille du moteur : la ligne est
  sélectionnée, puis Ouvrir (double-clic), fiche (`sgLigneRef`), boutons de la barre du panneau (`sgCtxBarre` : `.ph2` le plus proche,
  sinon `#tools` ; `ibtn` garde sa définition dans `el._sgB` → bouton à liste = sous-menu), copie de la ligne / des lignes / du tableau
  (TSV) ; zone vide d'une liste : actions de sa barre. Écrans de la coquille : lignes `data-ref` (`sgCtxRef` : fiche, modifier, saisir du
  temps) et `tr` / `.nx-row` (leurs boutons). Cadre Facturation (`sgCtxCadre`, branché par `fxEnsure`) : boutons et états de la ligne
  (libellé = infobulle, `sgCtxLib`), destructifs en rouge à la fin. Priorité aux menus propres d'un écran (`event.defaultPrevented`) ;
  menu du navigateur : ⌥ + clic droit, champs de saisie, texte sélectionné.
- **Tri des tableaux (20.10.2026, fin de `sg3_plus.js`) — RETIRÉ le 15.11.2026** (bloc 57 ci-dessous ; ancien code dans `subgestion3/_backup_20261115_2225_avant_tableaux/`) : clic sur le titre d'une colonne de tout tableau `.nx-tbl` de la coquille → tri ;
  2e clic → ordre inverse (flèche bleu nuit, `aria-sort`). Premier clic : texte A→Z, nombres et dates du plus grand / plus récent ; dates
  jj.mm.aaaa et « Septembre 2026 » reconnues ; nombres avec ', h, %, CHF, CHF/h, signe − ; cellules vides, « — » et « (sans …) » toujours en bas ;
  lignes « Total » (`tr.tot` ou « Total… ») gardées en tête / en pied ; sous-lignes `tr.sub` triées avec leur ligne parente ; clé de tri
  propre à une cellule : attribut `data-tri` (texte, ex. ordre SIA). Tri retenu pour la session par écran et jeu de colonnes (`SG_TRI`),
  réappliqué quand le tableau est redessiné (MutationObserver). Pas de tri : plusieurs lignes de titres, `colspan`, titre vide (`.sg-notri`)
  ou contenant un contrôle. Les listes du moteur (`grid`) ont leur propre tri.
  **Pas de tri dans le tableau de bord d'un projet** (tableaux de `#sg-onglet` : onglets Heures, Contrat, Factures, Intervenants…), retiré à la
  demande le 20.10.2026 : les tableaux y gardent leur ordre (détail des heures du plus récent au plus ancien, « Par phase » dans l'ordre SIA 102,
  factures de la plus récente…) ; les clés `data-tri` / `sgSiaCle` y restent sans effet. Les autres écrans (Mes projets, Rentabilité, RH…) gardent le tri.
- **Appels d'offres (18.10.2026, moteur)** : « Nouveau document » ouvre directement le formulaire (plus de fenêtre de choix du
  standard : `svNew` → `svEditDoc`) ; formulaire sans « Numéro de l'ordre », « Standard » ni « Catalogue » (ISIFA2018 /
  NORMPOSITIONCATALOGCODE toujours enregistrés d'office par `svNewHeader`) ; numéro d'ordre retiré aussi de la liste (et avec lui les
  vues Adjudication / Commande / Standard de la roue), de la recherche, du titre (sans lot CFC : n° d'affaire + version), de
  l'import des conditions générales et du transfert vers le contrôle des coûts. `ORDERNUMBER` reste dans les données (non affiché).
  **Articles libres et bibliothèque d'articles (18.10.2026, moteur, bloc « Bibliothèque d'articles » après `svdPosBrowser`)** : « + » ▸
  « Nouveau chapitre… » (`svdChapterDlg(ctx,null,{libre:true})`, règles `svdChapterRuleLibre` : 3 chiffres sans 9, pas de x00) et
  « Nouvel article… » (`svdResPos(ctx,{libre:true})` : numéros sans 9 en 2e/3e position, saisie directe 112 / 112.110 / 112.110.01,
  colonne « Bibliothèque », unité et texte repris de la bibliothèque, mot-clé = 1re ligne, « Editer l'article » ouvert si l'article est
  vide) ; les chapitres et articles de réserve restent. « Editer l'article » : case « Enregistrer dans la bibliothèque d'articles »
  (cochée hors réserve) → `svbSaveSafe` : collection `svbiblio` (`SVB_T`), un enregistrement par chapitre {ID = numéro, texte1/2,
  version, articles [{m, u, unite, motCle, motCleAuto, texte, variables, modifie, par}]} — ni quantité, ni prix, ni document ; titres
  parents ajoutés s'ils manquent ; conflit 409 → second essai. Import : Importer ▸ « Bibliothèque d'articles… » (`svbImportDlg`, cases
  par chapitre / article, `svbInsert` : chapitre, titres, QP auto, un seul enregistrement) ; catalogue « Perso » = bibliothèque par
  défaut (`P.doc` null / 'biblio', « Retirer de la bibliothèque… » `svbRemove`). Serveur : `svbiblio` dans `PROTECTED` (ré-import) ;
  écriture si « chantier : écriture » ou « bibliothèque : écriture » (`sg_refus_ecriture`). Aucun texte d'origine livré avec l'app.
- **Affaires ▸ Controlling = Deltaproject 16 (18.10.2026, moteur `DeltaSub.html`, bloc « AFFAIRES · Controlling »)** — reproduction de
  l'écran Controlling de l'ancien logiciel (libellés relevés dans l'ancien logiciel, en lecture seule) : barre « Analyse des heures ▾ »
  (Contrôle des heures, Critères d'analyse, Récapitulatif, Récapitulatif des collaborateurs), « Analyse des frais ▾ », roue, filtre des états
  (`CTL_ETATS`, « En cours » d'office, `ds_ct_etat`) ; liste des affaires | 4 tuiles (`CTL_TILES`, droits `projectTime` / `projectCosts`).
  Chaque tuile ouvre SA fenêtre modale : Contrôle (`ctlTimeCheck` = fenêtre de contrôle des heures : collaborateurs de l'affaire `ctlStaffs` |
  agenda de la semaine en revue, seules les heures de l'affaire — les autres en gris sur option —, clic droit Approuver / Refuser /
  Réinitialiser / Tout sélectionner, réglages `ds_ctw_opts`) ; Contrôle des frais (`ctlCostCheck` = fenêtre de contrôle des frais : mois en
  revue) ; Critères d'analyse des heures / des frais (`ctlAnalyse(p,t)` : six listes avec prévisions et « ✕ Annuler la sélection », filtre
  par date mois ou période, Facturable / Facturé, tableau aux colonnes de l'original, pied roue ▾ / documents ▾ / rapports ▾, « Total … »,
  « N positions de M », Fermer). Rapports : Grouper (`ctlSummary`, regroupements `CTL_GROUPES`), Composer le rapport (`ctlReport` →
  `ctlJournal` « Journal des heures », `ctlCostReport` « Rapport des frais »), document d'analyse des collaborateurs (`ctlStaffReport`),
  impression `ctlDocHTML`. Fenêtre ouverte tenue à jour par `DS.on` (`CT.live`). Même écran pour Projets ▸ Suivi & écarts et
  Facturation (ancien) ▸ heures. Sauvegarde d'avant : `DeltaSub_backup_20261018_2328_avant_controlling.html`.
- **Affaires · Mes projets · page du projet (18.10.2026, bloc 20 de `sg3_plus.js`)** — Chapitre « Affaires » sous Accueil (`SG_DOM`
  `affaires`, icône `briefcase`) : le module Affaires de l'ancien logiciel tel quel (**Liste des affaires**, ex-« Gestion »,
  renommée le 23.10.2026 ; « Mes affaires » et « Toutes les affaires » retirés du menu le 23.10.2026, à la demande — écrans `affd-mes` / `affd-toutes`
  gardés, hors menu ; **« Controlling » déplacé le même jour dans Réglages ▸ Archives** (« Archives · Controlling », `affd-controlling`, gardé pour un
  usage ultérieur)), écrans du moteur repris par `Object.create` sous `affd-*` (droits : `SG_VUE_DROIT` recopiés, regex du moteur `CH08B_AFF`
  et `CH08B_VIEWS` élargies à `affd?-`). Projets ▸ Mes projets = `nx-mesprojets` : liste seule (« ses projets » = `sgMesProjets`, en
  cours / tous, recherche, étiquette Expertise / Faisabilité, mes heures 30 j) ; un clic → `nx-pdom` (arg `ID` ou `ID|Domaine`) : page
  du projet (intro, actions, heures) et domaines d'affaire en groupes REPLIABLES (tout replié à l'arrivée ; clic sur le titre du groupe =
  ses tuiles avec compteurs ; au retour d'un domaine, arg `ID|#n`, son groupe reste ouvert ; `SG_PDOM_G`, `SG_PDOM_GI`, `SG_PDOM`, `sgPdomCompte`,
  domaines permis `sgPdomListe` = `ch08bDomains` + domaines utilisés + profil) ; une tuile = le domaine en pleine page (`domainView`)
  avec la barre des domaines ; « Documents » → fiche projet, onglet Documents. Vue d'ensemble Projets (`sgFigs('projets')`) : total,
  architecture, expertises, faisabilités (avec le nombre en cours), puis les états — catégorie `sgCatProjet` d'après le TITRE (la base
  n'a pas de genre expertise / faisabilité), projets internes (`sgInterne`) hors catégories.
  **Accès (18.10.2026)** : « Mes projets » = projets ATTRIBUÉS (`sgProjetsAssignes` : la personne de l'utilisateur est dans l'équipe
  du projet, sans les projets où il a seulement saisi des heures) ; collaborateur (profil collab, droit « ses projets ») : page du
  projet, fiche projet et ⌘K limités aux projets attribués (`sgProjetPermis`, message `SG_NON_ATTRIBUE`) ; chapitre Affaires réservé à
  l'administrateur et au chef de projet (`SG_VUE_DROIT['affd-*']`). Le serveur du NAS (ouverture de session active) filtre toujours
  sur « équipe + heures » (`sg_contexte`). Vue d'ensemble Projets REFAITE (`VIEWS['dom-projets']`) : total en grand, tuiles par
  catégorie (`SG_CATS` : architecture, expertises, faisabilités, autres — projets internes, « Internes » renommé « Autres » le 19.10.2026 ; jauge « en cours »), tâches ouvertes, modules (sans
  « Tous les projets » ; les données par état ont été retirées à la demande, `SG_ETATS` sert aux filtres de la liste) ; chaque élément ouvre `nx-listeprojets`
  (arg `tous`, `cat:…`, `etat:…` ; filtres, recherche ; projets visibles = `sgProjetsVisibles`).
  **Page du projet (19.10.2026)** : marge bénéficiaire retirée des données à la demande (elle reste au tableau de bord) ; bouton « Modifier le projet » retiré (le tableau de bord du projet reste ouvert à tous, restriction
  aux administrateurs et chefs de projet essayée puis annulée à la demande le même jour).
  **Tableau de bord du projet (19.10.2026)** : « Saisir du temps » (en-tête et onglet Temps) et « Feuille d'heures » retirés ; onglet Temps :
  colonne « Collaborateur » ; onglet « Phases & budget » renommé « Phases contrat » (colonnes Heures contrat = TIMEBUDGET, Heures saisies,
  Écart ; Coût de revient = Σ heures × taux interne `staffrate` à la date, et **Contrat TTC** — remplace « Budget CHF » le 19.10.2026 —
  = montant TTC des contrats Facturation reliés réparti selon les % des prestations SIA du contrat, par phase et sous-phase (`sgContratParPhase`,
  `sgSiaGroupe` : phase reconnue par son nom SIA, sinon par son numéro 3, 4, 5), masqués au collaborateur ; coût : administrateur seulement depuis le 10.12.2026).
  (Une colonne « Facturé HT » servant de base à la marge et aux honoraires / h a été essayée puis retirée à la demande le 19.10.2026 ;
  copie : `subgestion3/_backup_20261019_1627_avant_phases_marge/sg3_plus_avec_facture.js`.)
  **Marge et taux horaires par phase (19.10.2026, même onglet ; depuis le 10.12.2026, administrateur : tout — chef de projet : heures, Contrat HT et
  Honoraires / h seulement)** : tout en HT (la TVA n'est pas un revenu, le
  coût de revient n'en contient pas ; TTC en infobulle) — Contrat HT, Coût de revient, Marge bénéficiaire (contrat HT − coût, vert / rouge),
  Honoraires / h (contrat HT ÷ heures saisies), Coût de revient / h (coût ÷ heures saisies) — noms choisis par Paulo le 19.10.2026 — et
  Comparaison (`.sg-db` : point plein = honoraires / h, rond = coût de revient / h, trait vert = gain / rouge = perte par heure, repère = coût de
  revient moyen des collaborateurs du projet ; échelle plafonnée à 2,5 × le plus haut coût horaire, flèche au-delà ; une version « Gain / perte par
  heure » en barre divergente a été essayée puis retirée à la demande le 19.10.2026, copie dans `subgestion3/_backup_20261019_1627_avant_phases_marge/`), par phase, sous-phase (heures contrat = TIMEBUDGET de la sous-phase) et ligne « Projet » ;
  lignes entièrement vides masquées ; phase en cours surlignée (marge provisoire). Collaborateur : heures seulement.
  Légende (`.sg-db-leg`) tout en bas de la page, sous le tableau, sans le « coût de revient moyen » (retiré le 19.10.2026 : il reste dans
  l'infobulle de chaque comparaison, « trait gris ») ; note « Contrat : … CHF HT … réparti selon les % … Montants hors taxe … »
  retirée à la demande (19.10.2026) — seul l'avertissement « Aucun contrat d'honoraires relié » reste (`.sg-ctr-note`, sans contrat).
  **Chiffres clés sous le titre « Phases contrat » (19.10.2026, `.sg-phks` / `.sg-phk`)**, des heures vers l'argent : Écart des heures (saisies −
  contrat, % consommé), Phases hors budget (même règle que l'en-tête `sgRenta` : phases avec heures au contrat dépassées ; « n sur m »,
  heures au-delà et noms), puis pour l'administrateur seulement (10.12.2026 ; avant, aussi le chef de projet) : Marge bénéficiaire (% du contrat HT, « provisoire » si une
  phase est en cours), Coût de revient moyen (CHF/h), Gain / Perte par heure (honoraires / h − coût de revient / h, valeurs arrondies) ;
  autres profils : les deux chiffres d'heures. Lien « Configurer » de l'en-tête de la carte retiré à la demande (le lien de la carte vide reste).
  Texte gris sous les chiffres retiré à la demande (19.10.2026) : le détail (heures saisies / contrat, phases dépassées, % du contrat…) est en infobulle.
  **Part facturable de la vue d'ensemble (19.10.2026)** : contrat(s) Facturation du projet au forfait ou au forfait relatif (`sgRemuType` =
  `detail.inputs.ch_modecalc_type`, comme `chContratModeCalc`) → les heures facturables (ISCHARGEABLE) d'une phase sont plafonnées à ses heures
  au contrat (TIMEBUDGET) : le dépassement d'une phase (toutes les phases, phase en cours comprise) n'est pas facturable et fait baisser la part
  (« x h facturables · y h au-delà du contrat (forfait) ») ; contrat unitaire, phase sans heures au contrat, heures sans phase : inchangé.
  Contrat sans mode de rémunération enregistré (ancien formulaire : 113 des 140 contrats du NAS au 20.10.2026) = forfait relatif,
  le mode par défaut de Facturation (`sgRemuType(c)||'relatif'`) : la règle s'applique aussi (20.10.2026 ; sur une affaire : 100 % → 40 %). Projet sans contrat relié : inchangé.
  **Tuile « Part facturable » déplacée dans l'onglet Contrats & factures (20.10.2026)**, à droite de « Solde à facturer (TTC) » : calcul dans
  `sgPartFacturable(p,D)` {tot, chg, fact, dep, ty, pct} ; texte « x h sur y h saisies », détail du dépassement en infobulle. La vue d'ensemble
  garde Heures prévues, Heures saisies et Phase actuelle.
  **« Phases contrat » regroupé dans « Contrats & factures » (20.10.2026)** : `SG_ONGLETS` sans « phases » (onglet à la 3e place ; choix
  mémorisé `phases` → `factu`) ; ordre : tuiles financières, indications, Contrats d'honoraires (remontés au-dessus des phases le
  20.10.2026), carte « Phases contrat » (`#sg-oc-ph`, dessinée par `sgOnglet(p,'phases',pg,cible)` — paramètre `cible` = partie d'un onglet
  regroupé). Sans droit de
  lecture des contrats ni des factures (`sgFactuOk`, collaborateur par défaut) : les phases seules (heures). Finances verrouillées : message
  « Déverrouiller » puis les phases en heures seulement. `SG_ONGLETS_COLLAB` = factu, interv, chantier, docs, notes.
  **Le même jour, ensuite** : onglet `factu` renommé **« Contrats »** ; **onglet « Factures »** (`fact`, juste après) = carte Factures (factures des
  contrats reliés ; lien « Toutes les factures » retiré le 20.10.2026 ; colonne **« Contrat »** après le numéro, seulement si les factures relèvent
  de plusieurs contrats — libellé `sgContratPhLib(c)` d'après les phases SIA du contrat, « Étude du projet · 31–33 », « Appel d’offres, Réalisation ·
  41, 51–53 » ; même libellé pour deux contrats → année ajoutée ; code, date et description en infobulle), indication « Facturation en retard (x % facturé / y % consommé) » tout en bas, sous le tableau (`.sg-fact-ret`) ;
  tuiles au-dessus du tableau (`sgFactKpis(x,ah)`, `.sg-fkpis` deux lignes de quatre, choix de Paulo — cinq colonnes depuis l'ajout, le 20.10.2026,
  de **« À facturer selon les heures »** après Solde à facturer : `sgAFacturerHeures(p,D,x)` = heures facturables (cochées « Facturable », plafonnées
  par phase aux heures du contrat pour un forfait, comme la Part facturable) × tarif horaire du contrat (« Tarif horaire moyen » `ch_h` de Facturation
  − rabais du contrat), TTC, − facturé TTC ; plusieurs contrats : chaque heure au contrat qui couvre sa phase partielle (sinon sa phase), à défaut
  au dernier contrat qui a un tarif ; négatif = facturé d'avance (vert `.sg-pos`) ; contrats de l'ancien formulaire sans tarif (113 sur 140) → « — » ;
  détail en infobulle) : Facturé (TTC), Encaissé (TTC), Solde à
  facturer (TTC) — déplacées depuis l'onglet Contrats, qui garde Honoraires (TTC) et Part facturable —, Facturé / consommé (chiffres de « Facturation
  en retard » : facturé HT ÷ honoraires HT, coût de revient ÷ honoraires HT ; jauge, repère rouge si retard ; avec l'indication « Facturation en retard », administrateur seulement depuis le 10.12.2026 : le chef de projet a huit tuiles en quatre colonnes, `.sg-f4`), Ouvert (non payées), Échu (échéance
  passée, rouge), Dernière facture (date, n°, type), Délai moyen de paiement (date de facture → `date_paiement`) ; TTC sans frais comme `sgRenta` ; **Factures par année (20.10.2026)** : choix « Toutes · 2025 · 2024 … » dans le titre de la carte Factures (même présentation
  que les années de l'onglet Heures, `.sg-an`, `data-fan`, mémorisé `sg3_fact_an` ; absent si toutes les factures sont de la même année) ;
  une année choisie → tableau « Factures · 2025 » et tuiles des factures de l'année, année dans le libellé (Facturé, Encaissé, Ouvert, Échu,
  Dernière facture, Délai moyen : `sgFactKpis(x,ah,an)`) ; Solde à facturer, À facturer selon les heures et Facturé / consommé restent sur
  tout le projet ; tuiles alignées d'une tuile à l'autre (`subgrid`, libellé sur deux lignes possible) ; jamais pour le
  collaborateur (absent de `SG_ONGLETS_COLLAB`), droit « factures : lecture », code d'accès comme les finances. Cartes repliables essayées puis
  retirées (« Phases contrat » ne se replie pas, à la demande ; Factures a son onglet).
  **« Ouvrir » un contrat d'honoraires depuis le projet (20.10.2026)** : le contrat en PDF fidèle, lecture seule (`openContratPdf` du cadre),
  DERNIÈRE version seulement — le contrat signé ou, après la signature, le dernier avenant (nouvelle version ; Facturation n'a pas d'avenant
  séparé) — sans le choix des versions ; état à la place du commentaire (Contrat signé / Avenant … non signé, la version n est signée / Envoyé,
  non signé / Non signé / annulé) ; « Fermer » ramène à l'écran d'où l'on venait (`nxHist(-1)`). Vue `fx-contrats`, arg `cv:<id>`
  (`sgVoirContrat(w,id)`, contrats lus par `fxData()` : `contrats` est un `let` du cadre, pas une propriété de window). L'édition reste dans
  Facturation ▸ Contrats (✏️) ; ⌘K garde `fx-calchono` `c:<id>`. NAS au 20.10.2026 : aucun contrat marqué signé, 1 seul avec 2 versions.
  **Tableau des contrats d'honoraires (onglet Contrats, 20.10.2026)** — état final du 20.10.2026 : **Document** (ex-« Nature », placé avant le
  commentaire), **Commentaire** (commentaire de la dernière version, « Commentaire de version » de Facturation, `sgContratInfo(c).com` ; remplace
  la colonne Contrat = code + description), **Type** (rémunération : Forfait relatif / Forfait / Unitaire ; nommée « Rémunération » puis de nouveau
  « Type » le même jour, à la demande), Date du contrat, HT, TTC, État. Première version du même jour : colonnes Contrat, **Nature** (Contrat / Avenant), **Type** (rémunération ;
  Forfait relatif / Forfait / Unitaire, chapitre « Mode de calcul » ; non enregistré = forfait relatif, le défaut de Facturation, signalé en
  infobulle), **Date du contrat** (c.date, sinon date de la dernière version), HT, TTC, **État** (Brouillon / Envoyé / Signé le … / Terminé /
  Annulé, les états de Facturation) ; **Tarif horaire brut** (`ch_tarif_moyen` des données du calcul d'honoraires, tarif avec rabais en infobulle ; « — »
  pour les contrats de l'ancien formulaire, 113 sur 140 au NAS) et **Rabais** (`c.rabais`, %) après « Type » (21.10.2026) ; « Date du contrat » juste à droite de « Document » (21.10.2026) ; colonne Client retirée. « Ouvrir » et « Facturer » de chaque ligne = tuiles à icône comme l'onglet Heures
  (icône `pdf` / `receipt` au-dessus du libellé, `.sg-htls.sg-cacts`, 20.10.2026) ; lien « Tous les contrats » retiré du titre de la carte (20.10.2026). Contrat terminé (`c.termine`, état « Terminé ») : plus de « Facturer », case vide
  (`.sg-cvide`) pour garder « Ouvrir » aligné (20.10.2026). Fiche commune `sgContratInfo(c)` (aussi dans l'aperçu PDF « Ouvrir »). **Facturation.html** (même jour) :
  « signé » coché → `signeLe` (date du jour) sur la dernière version (`chEnsureVersions`), retiré si on décoche ; nouvelle version créée après
  une signature (contrat signé ou avenant déjà en cours, `signedV`) → version marquée `avenant:true`. Avenant = dernière version marquée, sinon
  `signedV.v` < dernière version (avenants antérieurs au 20.10.2026 non signés).
  Phases contrat : montants, Marge bénéficiaire, Coût de revient moyen et Gain / Perte par heure réservés à l'administrateur et au chef de
  projet (`fin = sgAdmin() || profil cdp`, et finances non verrouillées), règle écrite explicitement le 20.10.2026 ; autres profils : heures. Depuis le
  10.12.2026, coût, marge et gain / perte exigent aussi `sgSalairesVisibles()` (administrateur).
  **Collaborateur (20.10.2026)** : jamais de factures — ni onglet Factures, ni tuiles Facturé / Encaissé / Solde à facturer dans Contrats,
  ni indications, ni bouton « Facturer » ; restent Honoraires (TTC), Part facturable, Contrats d'honoraires (« Ouvrir ») et Phases
  contrat (s'il a le droit de lire les contrats ; sinon les phases seules).
  Indications de coût (« Coût au-delà des honoraires », « Coût à n % des honoraires ») retirées de l'onglet Contrats (20.10.2026) ; sous ses
  tuiles ne reste que « Pas de contrat relié » ; « Facturation en retard » est dans l'onglet Factures. Toutes restent dans Rentabilité des
  projets et l'accueil (À traiter).
  **Vue d'ensemble du tableau de bord (19.10.2026)** : tuiles Temps total, **Temps contractuel prévu** (Σ des heures au contrat des phases,
  heures restantes ou au-delà, % du prévu), Part facturable ; Coût de revient, Facturé (HT) et Marge bénéficiaire retirés à la demande (plus de
  tuile « Finances verrouillées » dans cet onglet) — la marge reste dans « Phases contrat », le facturé dans « Contrats & factures ».
  Puis, le même soir : tuiles renommées « Heures saisies » et « Heures prévues » (ordre final : Heures prévues, Heures saisies), tuile « Phase actuelle »
  (numéro en grand, nom en petit, sous-phase en infobulle) à droite de « Part facturable » ; aucun texte gris sous les tuiles (détail en
  infobulle, `kpiT`) ; disposition en deux colonnes (`.sg-pcol` : à gauche « Phases : heures prévues et effectuées » puis « Temps par mois »,
  à droite « Équipe » ; côte à côte jusqu'à 760 px) ; graphique des phases : légende sous le tableau, ligne « Total : … effectuées sur …
  prévues · phase actuelle … » retirée. En-tête du tableau de bord : boutons Facturer, PV de chantier, épingle, « … » et Modifier retirés.
  Phase actuelle affichée SANS son numéro (`sgPhaseLib` : nom — sous-phase ; tuile du tableau de bord et chiffre de la page du projet en
  toutes lettres, classe `.txt`) ; la numérotation reste dans les listes de phases. Filet léger (`--s-filet`) au-dessus des légendes sous les
  tableaux (`.sg-pg-leg`, `.sg-db-leg`).
  **Vue d'ensemble de la fiche projet = calendrier des heures (22.12.2026, bloc 68, `subgestion3/sg3_calendrier.js`, concaténé après `sg3_liste_affaires.js` ; Paulo : « proposer 5 visuel des
  données », puis « valider calendrier » ; maquettes 1 Trajectoire, 2 Calendrier, 3 Cascade, 4 Carrés, 5 Tableau : `subgestion3/_backup_20261222_maquette_fiche_projet/`)** — REMPLACE les tuiles, le
  graphique des phases (`sgPhasesGraph`), les heures par mois (`sgMoisGraph`, qui s'arrêtaient aux 24 derniers mois) et la carte Équipe décrits dans les paragraphes voisins (fonctions, `sgEchelle` et
  styles `sg-pg*`, `sg-mg*`, `sg-eq`, `sg-kq` retirés). `sgcalDessiner(p,box)` : chiffres (saisies, prévues au contrat, « Au-delà du contrat depuis <mois> » ou « Reste au contrat », phase actuelle),
  puis une colonne par mois de la première à la dernière heure (trimestres dès 48 mois ou si la place manque), COMMUNE aux heures par mois, aux phases et à l'équipe ; case plus foncée = plus d'heures ;
  trait rouge « contrat épuisé » au mois où le cumul dépasse les heures prévues, barres rouges ensuite. Sans heures prévues : ni écart ni rouge. `sgHeuresPartielles` : « mes heures », jamais
  comparées au contrat. Clic sur une personne = sa fiche. SVG à la largeur de la page (refait par ResizeObserver) ; infobulle `.sgcal-bu` en position absolue (`.nx-wrap` est un conteneur de requêtes).
  Couleurs par variables `--cal-*` (SUBGestion 4 : `modules/projet.css`). Test : `tests/test_coquille_fiche_projet.py`.
  **Onglet Contrat : graphique « Honoraires, travail et factures depuis le début » (22.12.2026, bloc 69, `subgestion3/sg3_trajectoire.js`, concaténé après `sg3_calendrier.js` ; Paulo :
  « proposition de 5 variantes de monitoring des infos », puis « récupérer uniquement ce graphique et introduire dans la feuille actuelle » ; maquettes 1 Voyants, 2 Trajectoire, 3 Balance,
  4 100 francs, 5 Tableau de contrôle : `subgestion3/_backup_20261222_maquette_contrat/`)** — carte ajoutée entre les tuiles et les contrats, le reste de l'onglet est inchangé. Coût de revient cumulé
  (rouge au-delà des honoraires), facturé HT en escalier (un rond par facture), honoraires HT des contrats en trait, mois du dépassement ; pointillé = rythme des 92 derniers jours (projet non
  terminé, dernière heure de moins de 120 jours). Sans montant de contrat : pas de trait, le travail se compare au facturé. `sgtjVisible` = `sgTauxVisibles()` : administrateur seulement, comme
  la marge. Mêmes montants que `sgRenta`. Infobulle commune aux deux graphiques : `sgcalBulle(z)`. Couleurs `--tj-*`. 
  **Contrats sans montant (même jour, Paulo : « oui, corrige ces deux points » ; 31 des 60 affaires reliées à un contrat dans la base de test)** : « Phases contrat » n'invente plus de marge égale
  à − coût de revient — sans montant HT (`mc`), marge, honoraires / h, comparaison et gain par heure restent vides, « montant du contrat manquant » à la place de la marge ; même règle sans aucun
  contrat relié (« — »). Étiquette de `sgRenta` : « Montant du contrat manquant (n h saisies) » quand des contrats sont reliés mais à 0, « Pas de contrat relié » seulement quand il n'y en a pas
  (aussi Rentabilité des projets). Contrat avec montant mais sans % par phase (4 affaires ; Paulo : « laisse vide la marge par phase ») : seule la
  ligne « Projet » et les chiffres du haut sont calculés, phases à « — », note « Répartition par phase manquante dans le contrat » (`rp`). Pas traité : colonne facultative « Honoraires − coût » de
  Rentabilité.
  **Graphisme de la vue d'ensemble revu (20.10.2026)** : en-tête du tableau de bord réduit au titre + « Maître de l'ouvrage : <nom> » (intervenants
  au rôle 8, `.sg-mo` ; lieu et « Interne » gardés s'il y en a) — numéro, état, date, phase actuelle et indications « Coût au-delà des
  honoraires », « Facturation en retard », « n phases hors budget » retirés de l'en-tête à la demande (`#sg-p-al` supprimé ; ces alertes restent
  dans Rentabilité des projets, l'accueil et l'onglet Contrats & factures). Tuiles (`.sg-pkpis`) toutes au même style (plus de tuile foncée),
  heures entières (`sgHr` ; moins d'une heure au dixième) ; « Heures saisies » porte la jauge saisies / prévues (`.sg-kg` : bleu nuit jusqu'à la
  limite, rouge au-delà, repère) et la pastille du % des heures prévues (`.sg-kq`, rouge au-delà de 100 %) ; plus de barre sous « Heures prévues ».
  Graphique des phases : colonnes n° | phase (`sgPhNom` : soulignés retirés, MAJUSCULES → minuscules) | barre | heures | pastille %, échelle
  graduée commune (`sgEchelle`) avec lignes de repère et axe en heures, colonnes proportionnelles (lisible dès ~1000 px). « Temps par mois » :
  `sgMoisGraph` en HTML (l'ancien SVG `nxBars` étiré déformait les textes), échelle graduée, ligne « moyenne n h » des mois saisis, mois en cours
  hachuré, année sous janvier et sous le premier mois. Équipe : part du temps en barre sous le nom, heures et % à droite (`.sg-eq`). Classes
  préfixées (`sg-mg-*`, `sg-mc`, `sg-gl`, `sg-pg-n|q`) : `.cols`, `.c`… existent déjà dans le moteur. Copie d'avant :
  `subgestion3/_backup_20261020_avant_vue_ensemble/`.
  Onglet « Contrats & factures » : tuile « Coût de revient » retirée à la demande (19.10.2026) ; tuiles en TTC : Honoraires (TTC) (`sgRenta` ▸
  `contratTTC` = httc des contrats, sinon hht × (1 + TVA) ; contrats du moteur : HT × 1,081), Facturé (TTC) (`factTTC`, % des honoraires TTC),
  Encaissé (TTC) (montant seul, sans la marge), **Solde à facturer (TTC)** = honoraires TTC − facturé TTC (% des honoraires). Sous les tuiles, l'indication « n phases hors budget » n'est plus affichée (retirée aussi de l'en-tête le 20.10.2026) ; tableau des
  factures : colonne « Numéro de facture » (au lieu de « Facture »).
  **Projets : « Temps » → « Heures », « Contrats » → « Contrat » (20.10.2026)** : onglets du tableau de bord (`SG_ONGLETS`, clés `temps` / `factu`
  inchangées), carte « Heures par mois », « Aucune heure saisie. », infobulle « % des heures du projet », bouton « Saisir des heures » de la page du
  projet et du clic droit sur un projet (la saisie elle-même garde son titre « Saisie de temps »).
  **Onglet « Heures » au graphisme de la vue d'ensemble (20.10.2026)** : choix « Période » et « Affichage » selon la **variante C6** choisie par
  Paulo parmi 12 (après un essai en texte souligné puis un en menus déroulants, le même jour) — Période sur une règle graduée (`.sg-hreg` :
  1 mois · 3 mois · 12 mois · Tout, repère carré par période, trait bleu nuit jusqu'au choix, repère plein et libellé gras pour le choix),
  Affichage en tuiles à icône (`.sg-htls` : Détail, Collaborateur, Phase, Mois, Activité, Collab. × phase ; icônes `list`, `users`, `escalier`,
  `cal`, `tag`, `grille` — `escalier` et `grille` ajoutées à `NXI` — ; choix souligné en bleu nuit, nom complet en infobulle), deux lignes
  `.sg-hrow` dans `.sg-hbar` (plus de boutons encadrés `.seg`) ; tuiles sans texte gris (Heures saisies, Saisies, Collaborateurs, Dernière saisie ; Coût de revient
  si `sgTauxVisibles()`), carte titrée selon l'affichage avec CSV et Imprimer dans son titre (`.sg-ha`), en-tête du tableau fixe (`.sg-hscroll`) ;
  détail : 400 lignes à l'écran, signalé (`.sg-hplus`), l'export CSV contient toutes les saisies de la période ; colonnes du détail
  (20.10.2026) : Date, Collaborateur (nom complet `staffName`, plus les initiales), Phase, Phase partielle (sous-phase, d'abord nommée « Précision », `projectsubphase`
  `SUBPHASE_ID`), Commentaire (`DESCRIPTION` seul, sans l'activité), Durée — colonnes Facturable et Statut retirées à la demande. Colonnes ajustées
  au contenu (largeurs fixes essayées puis abandonnées le même jour : elles ne s'adaptaient pas) : Date, Collaborateur et Durée à leur largeur, Phase
  (min. 110 px), Phase partielle (min. 150 px) et Commentaire (min. 220 px) se partagent le reste au prorata de leur texte, texte à la ligne si nécessaire ; jusqu'à 5'000 saisies affichées. Tri par Phase / Phase partielle dans l'ordre SIA 102 (clé `data-tri` =
  `sgSiaCle`) ajouté puis retiré le même jour avec le tri des tableaux du projet.
  Affichages regroupés de l'onglet (20.10.2026) : sans la colonne « dont facturables » (`sgSituationHtml(L,g,{hier:1,fact:false})` ; Situation
  des heures du chapitre Temps, appelée sans option, inchangée) ; « Par phase » en arbre (`sgPhasesHier`, `.sg-sit-h`) : phases dans l'ordre
  SIA 102 (numéro de la phase, sinon `sgSiaGroupe`), phases partielles sur les lignes en dessous (`tr.sub`, numéro 31, 32…), « (sans phase
  partielle) » et « (sans phase) » à la fin ; pas de ligne en double quand l'unique phase partielle porte le nom de sa phase. Lignes des phases sur
  une trame bleu nuit pâle (`--s-nuit3`), phases partielles sur fond blanc (20.10.2026). « Par collaborateur » : du plus d'heures au moins d'heures
  (`sgGrouper`, tri par heures décroissantes, déjà en place) ; colonnes Collaborateur, Heures, Part seulement (Collaborateurs et Saisies retirées le
  20.10.2026, `cs` dans `sgSituationHtml`). « Mois » : choix de l'année dans le titre de la carte (`.sg-an`, variante B choisie parmi 5 le
  20.10.2026 : « Période · 2026 · 2025 … » en texte souligné, l'année choisie en gras soulignée bleu nuit ; années où des heures ont été saisies,
  `sg3_fiche_an`) — une année choisie : tout l'onglet la suit (tuiles comprises, titre « Heures par mois · 2025 »), la règle « Période » n'a
  plus de repère actif ; un clic sur la règle revient à la période (année effacée) ; dans les autres affichages, la période s'applique. « Détail » :
  même présentation pour les collaborateurs (« Tous · Paulo Meireles · … », collaborateurs ayant des heures sur la période, du plus d'heures au
  moins d'heures, `sg3_fiche_col`) — un collaborateur choisi : détail, tuiles et titre (« Saisies · <nom> ») ne montrent que ses saisies. La tuile
  « Collaborateurs » est alors retirée (sans intérêt pour un seul collaborateur, 20.10.2026). Tuile « Saisies » (nombre de saisies) retirée de l'onglet
  (20.10.2026) : Heures saisies, Collaborateurs, Dernière saisie, Coût de revient. Tuiles d'affichage dans l'ordre Collaborateur, Détail, Phase, Mois,
  Activité, Collab. × phase (Collaborateur placé avant Détail, 20.10.2026). Clic sur un collaborateur (affichage Collaborateur ou ligne d'un
  collaborateur dans Collab. × phase, `tr[data-colgo]`) → Détail avec ce collaborateur choisi.
  **Taille des données dans toute l'app (20.10.2026)** : valeurs des tuiles `.nx-kpi .v` et chiffres `.sg-fig .n` à 28 px **en gras** (avant 34 et
  30 px légers ; gras demandé le même jour, aucune valeur ne déborde sur les 11 écrans contrôlés) ; **plus de tuile foncée** (`.nx-kpi.hero` sans
  effet depuis le 20.10.2026 : toutes les données sur fond blanc — Facturé, Honoraires, Mon temps, Temps total… ; les tuiles de navigation
  `.sg-tile.hero` des vues d'ensemble ne changent pas), textes
  `.txt` à 22 px, unités `small` à 12 px ; dates en tuile (`.v.dt` : Dernière saisie, Dernière facture) à la même taille que les chiffres — pour
  qu'une date tienne dans sa tuile. Gardés plus grands à dessein : total de la vue d'ensemble Projets (`.sg-pv-k .v` 48 px), numéro du projet
  dans le titre (`.sg-pnum` 34 px). « Collab. × phase » en arbre (20.10.2026, `sgSituationHtml(…,'croise',{hier})`) :
  chaque collaborateur (trame), du plus d'heures au moins d'heures, puis ses phases en lignes dessous dans l'ordre SIA 102 (`sgSiaCle`), « (sans
  phase) » à la fin ; colonnes Heures, Part (des heures de la période), Saisies. Situation des heures (chapitre Temps) garde le tableau croisé. Barres « Part » des tableaux
  regroupés visibles (`.nx-tbl td .nx-mini-bar`, aussi dans Situation des heures).
  **Numéro du projet : grand numéro et filet (20.10.2026, variante C choisie parmi 4 propositions ; la variante D « cartouche », appliquée
  d'abord, a été remplacée le même jour)** : en-tête du tableau de bord, à la place du pavé bleu nuit (numéro tronqué à 5 caractères) — numéro
  complet en grand (34 px, bleu nuit), filet noir vertical de 2 px, puis le titre (`.nx-hero .sg-pnum` ; empilés sous 560 px) ; les autres
  fiches (contact, collaborateur) gardent leur pavé `.ic`. Numéro en gras (20.10.2026, à la demande).
  **En-tête du projet sur fond jaune pâle (20.10.2026, variante F choisie par Paulo parmi 6 pour mieux séparer le titre des onglets)** :
  numéro, titre, maître de l'ouvrage et frise sur `--s-jaune2` (#FEF6B0), filet noir de 2 px gardé en tête, marges intérieures 16 / 22 px ;
  onglets sur fond blanc 8 px dessous (`.nx-hero:has(>.sg-pnum)`, `+ .sg-onglets`) ; autres fiches inchangées. Copie d'avant :
  `subgestion3/_backup_20261020_2141_avant_entete_jaune/`.
  **Frise du mandat (20.10.2026, proposition F choisie parmi 6)** : ligne sous le maître de l'ouvrage (`.sg-mandat`) — mois de la première heure
  introduite dans l'app (timelog du projet), petite frise bleu nuit (`.sg-frise`), mois de la dernière heure ; durée comptée du premier au dernier
  mois (« 1 an 11 mois », « 5 ans 2 mois ») centrée sous la frise (`.sg-frise em`) ; libellé « Mandat » retiré à la demande (20.10.2026) ; dates exactes et nombre de mois en infobulle ; un seul mois : sans frise ; rien
  sans heure. Remplace « Heures saisies : 04.2024 à 12.2026 », placé d'abord à droite du maître de l'ouvrage le même jour.
  **Tableau de bord = analyse seulement (20.10.2026, Paulo : « le tableau de bord sert à analyser le projet uniquement et pas à travailler »)** :
  `SG_ONGLETS` = Vue d'ensemble, Contrat, Heures, Factures, pour tous les projets. Onglets Projet, Chantier, Faisabilité, Intervenants, Notes &
  tâches et Documents retirés le même jour (leur code reste dans `sgOnglet`, clés projet / chantier / faisa / interv / notes : pour les rétablir,
  les remettre dans `SG_ONGLETS` ; `okP` n'affiche jamais un onglet absent de `SG_ONGLETS`, même mémorisé). Ne plus mettre de module de travail
  (dépôt de fichiers, saisie) dans le tableau de bord : le travail se fait dans la page du projet (`nx-pdom`) et ses domaines. Documents du projet :
  page du projet ▸ Documents = `sgDocsModule(C,p)` (le moteur n'a pas de domaine Documents : « Domaine non utilisé… ») — tous les fichiers par
  dossier, « Ajouter des fichiers » (dossier Général). Description ci-dessous des onglets retirés, gardée pour mémoire :
  **Onglets Projet et Faisabilité, nouvel ordre (20.10.2026)** : `SG_ONGLETS` = Vue d'ensemble, Contrat, Faisabilité, Projet, Chantier, Heures,
  Factures, Intervenants, Notes & tâches (**onglet Documents retiré** : module Documents à la fin de Projet ; onglet mémorisé « docs » → Projet).
  **Projet** : un groupe dépliable par phase partielle SIA des études (`SG_PROJ_PH` 31 Avant-projet, 32 Projet de l'ouvrage, 33 Procédure de demande
  d'autorisation ; libellé de la phase partielle du projet s'il existe) ; dans chacun : PV MO, Présentation client (fichiers), Estimations (calcul des
  coûts du moteur) et Descriptifs & devis (devis du moteur ; pas en 31 Avant-projet : `sans`) classés par phase — collection **`sgdocphase`** {ID
  « <table>:<id> », PROJECT_ID, PHASE} (choix « Phase » sur chaque document, droit « chantier : écriture » ; sans phase → groupe « Estimations et devis
  à classer ») — et, pour 33, le **dossier d'enquête** (`SG_ENQUETE`, comme le dossier « Att_CO » des affaires : formulaire Att_CO, questionnaires
  général et particulier, plan de situation, plans, annexes) ; puis le **module Documents** (tous les fichiers du projet par dossier, `sgDossierLib`,
  tuiles « Ajouter des fichiers » → dossier Général, « Domaine Documents » ; la tuile Documents de la page du projet ouvre Projet, groupe déplié).
  **Chantier** (même code que Projet) : phase **41 Appel d'offres** (déplacée de Projet, mêmes rubriques, fichiers toujours sous le dossier
  « Projet »), Contrôles des coûts, PV de chantier (boutons en tuiles à icône). **Faisabilité** (`sgFaisaOk(p)` : projet classé faisabilité, ou
  depuis le 21.10.2026 UNIQUEMENT un projet relié à un contrat de faisabilité, ou
  documents déjà déposés) : documents de base, études, variantes, présentation au
  client (`SG_FAISA_RUB`). **Projet uniquement de faisabilité** (`sgCatProjet` = faisabilité, d'après le titre) : ni Projet ni Chantier ; le module
  Documents est à la fin de Faisabilité. Fichiers : dépôt du moteur (`ch03aDeposer`, droit « documents : dépôt ») sous
  `ProjectDocuments/Documents/<projet>/Documents/Projet/<n° phase>/<rubrique>` ou `…/Faisabilité/<rubrique>`. Onglets permis au collaborateur ;
  droit d'affichage : documents ou chantier en lecture. Module d'étude de faisabilité (PDF complet) : à concevoir avec Paulo (proposition du
  20.10.2026 : fiche parcelle, contraintes, règlement, potentiel et variantes, existant et polluants, conclusion, PDF A3 paysage).
  Onglet « Intervenants » (20.10.2026) : « Entreprises » (rôle 19) et « Directeur des travaux » (rôle 2) échangent leur place dans cet onglet
  (`ordR`, l'ordre `ROLE_ORD` du moteur reste inchangé ailleurs) ; « Gérer les intervenants » et « Liste d'adresses » en tuiles à icône
  (`.sg-htls.sg-iacts`, comme Heures et Contrat) au lieu de boutons encadrés.
  Onglet « Chantier » (20.10.2026) : rubriques Descriptifs & devis, Contrôles des coûts, Estimations, PV de chantier = titres dépliables
  (`.sg-pgrp` comme les groupes de la page du projet, corps `.sg-cgrp-b`, nombre d'éléments à droite, bouton « Ouvrir » / « PV de chantier »
  dans le corps), toutes repliées à l'arrivée ; celles qu'on ouvre restent ouvertes au retour sur l'onglet (`SG_CGRP`, par projet, jusqu'au rechargement).
  **Phase actuelle, marge bénéficiaire, graphique des phases (19.10.2026)** : `sgPhaseActuelle(p)` = phase (groupe 0 à 8 de la base : 1 Relevé,
  2 Faisabilité, 3 Étude du projet, 4 Appel d'offres, 5 Réalisation…) qui totalise le plus d'heures dans les 30 jours avant la dernière saisie du
  projet, + sous-phase la plus saisie ; affichée dans la tuile du tableau de bord (plus dans son en-tête depuis le 20.10.2026), les données de la page du projet (`nx-pdom`) et une colonne
  de Mes projets. Marge bénéficiaire = facturé HT − coût de revient (`sgRenta`), % du facturé : calcul de `sgRenta`,
  plus affiché ici (administrateur : Rentabilité des projets). Tableau de bord ▸ Vue d'ensemble :
  carte « Phases : heures prévues et effectuées » (`sgPhasesGraph`, graphique en barres de type « bullet » : prévu = TIMEBUDGET en fond, effectué
  en bleu nuit, repère de la limite, dépassement en rouge, phase actuelle surlignée, total). Essai du 20.10.2026 retiré le même jour à la demande de
  Paulo (retour au graphique d'origine, phases seules) : phases partielles sous chaque phase (copie dans
  `subgestion3/_backup_20261020_1642_avant_essai_phases_partielles/` = avant l'essai). Démarrage : le dernier écran est rouvert avec
  son paramètre (`sg3_vue_arg`, enveloppe de `go` dans `sg3.js` ; pas pour fx-* ni new / nf: / newaff:).
  **Projet terminé ou archivé (23.10.2026)** : « Terminé » à la place de la phase actuelle (`sgTermine(p)` = états 4 et 5) — tuile du tableau de bord,
  page du projet, Mes projets, Affaires ▸ Gestion (colonne et fiche) — et plus de phase « en cours » surlignée (graphique des phases, Phases contrat).
  « Coût du temps » renommé « Coût de revient » partout dans l'app (fiche projet, Rentabilité des projets, CSV, textes), 19.10.2026.
  **Tableau de bord du projet, collaborateur (19.10.2026)** : onglets `SG_ONGLETS_COLLAB` = Phases contrat, Intervenants, Contrats &
  factures, Chantier, Documents, Notes & tâches (ni Vue d'ensemble ni Temps ; premier onglet permis ouvert d'office) ; les droits s'appliquent
  en plus dans `sgOngletOk` (Contrats & factures : lecture des contrats ou factures — « aucun » par défaut pour le profil collaborateur).
  **Collaborateur : projets « en cours » seulement (19.10.2026)** : `sgCollabSeul()` (profil collab sans droit « projets : tous ») → Mes
  projets sans le choix « Tous mes projets » ni le lien vers la liste complète, toujours filtré sur `SG_ETATS_COLLAB` (configuration, en cours,
  en attente = filtre « En cours ») ; `sgProjetsVisibles` limité aux mêmes états (vue d'ensemble, `nx-listeprojets` sans les filtres Terminés /
  Archivés). Mes projets : numéros sans cadre jaune (`.nx-tbl.sg-mesp .nx-tag.num`).
  **Mes projets, administrateur (21.10.2026)** : tous les projets (« En cours » par défaut, bouton « Tous les projets »), pas seulement ceux de
  son équipe ; chef de projet et collaborateur : projets attribués, comme avant.
  **Puis projets attribués seulement, administrateur compris (05.12.2026, Paulo : « dans mes projets afficher uniquement les projets attribués »)** : Mes
  projets = `sgProjetsAssignes()` pour tous (intervenant « Collaborateurs », rôle 12, de l'affaire) ; tous les projets du bureau : Affaires ▸ Liste des affaires. « Présentation ▾ » de Mes projets réservé à l'administrateur (même jour, « supprimer pour chef de projet et collaborateur ») : barre = Imprimer, Fonctions. Projets ▸ Tâches (Urgent, En cours, Réglé) : « Fonctions ▾ » (copie, CSV) réservé à l'administrateur (même jour, même demande ; `sg3_suivi.js`).
  **Tuiles de la page du projet réservées à l'administrateur (même jour, essai « Collaborateur », une annotation par tuile : « supprimer pour chef de projet et
  collaborateur »)** : `SG_PDOM_ADMIN` (Suivi du projet : Séances, Frais ; Chantier : Soumission, Planning) et `SG_PMOD_ADMIN.Projet` (Planning, Surfaces et
  volumes, Estimations, Descriptifs & devis, Calcul des coûts — groupe Projet seulement, Faisabilité garde son Calcul des coûts) : tuiles retirées, pages des
  domaines refusées (« ID|Séances »…), rubriques Estimations et Descriptifs & devis retirées du module Projet ; PV MO, Devis général et Contrôle des coûts du
  Chantier non touchés.
  Collaborateur (18.10.2026) : Projets = Mes projets + Tâches seulement (Registre et Suivi & écarts masqués même si ses droits le
  permettent : `SG_VUE_DROIT['aff-gestion'|'aff-controlling']`) ; sa vue d'ensemble = ses projets attribués (« mes projets ») et SES
  tâches (« tâches à faire »). Vue d'ensemble : modules sans le groupe « Tâches » (il reste au menu) ; **menu déroulant « Tâches » (19.10.2026)** à la place de la
  ligne des tâches (`.sg-pv-tk`, fermé à l'arrivée) : fermé = intertitre « Tâches » au style de « Modules » + pastilles verte (En cours)
  et rouge (Urgent) — contour seul à zéro (`.sg-pt.zero`) ; ouvert = les trois listes de l'ancien logiciel en tuiles `.sg-tile`, en colonnes
  comme les modules (pastille à droite du titre), mêmes termes que les listes Tâches : En cours
  (« En traitement » de l'ancien logiciel, état 1), Urgent (état 1, marquée urgente), Réglé (état 3), chacune avec son nombre ; tâches des projets visibles en cours (collaborateur :
  les siennes, par `ptModuleRows`) ; un clic ouvre `taches-encours`, `taches-urgent`, `taches-regle`.
  **Tâche ouverte / réglée (10.12.2026)** : règle commune `sgTacheOuverte` (état 1, projet en cours) / `sgTacheReglee` (état 3) de `sg3.js`,
  la date de réglage n'entre pas en compte ; écrans qui s'en servent et ceux qui gardent l'ancienne règle : commentaire de ces fonctions.
- **Modules Projet et Faisabilité de la page du projet, analyse réglementaire de la parcelle (20.10.2026, bloc 21 de `sg3_plus.js`)** —
  demande de Paulo : « dans le projet, ajouter un module Projet, et Faisabilité lorsqu'il y a une phase de faisabilité ; créer un module qui
  permet d'analyser les règlements applicables à la parcelle, avec une automatisation de recherche sur internet ; pour chaque faisabilité, les
  contraintes et les réponses à donner ». Page du projet (`nx-pdom`) : deux groupes de TRAVAIL en tête — **Projet** (PV MO, Présentation client,
  Estimations, Descriptifs & devis, Dossier d'enquête, Documents) et **Faisabilité** (seulement si `sgFaisaOk(p)` — **depuis le 21.10.2026 :
  UNIQUEMENT un projet relié à un contrat d'honoraires de faisabilité** (`sgContratFaisa` : type « Faisabilité » coché, prestations 4.21
  Faisabilité `c.fais`, ou contrat intitulé « … faisabilité … » ; contrats lus dans le cadre Facturation, page redessinée quand il est chargé,
  `sgFaisaPlusTard`), garde-fou : documents déjà déposés dans Faisabilité ; avant : phase de faisabilité, documents déposés, ou analyse de parcelle existante ; projet uniquement de faisabilité : sans le groupe Projet) avec Parcelle &
  règlements, Documents de base, Études, Variantes, Présentation au client, Fiche de faisabilité (`SG_PMOD`, `SG_PMOD_G`, compteurs
  **Ordre des groupes de la page du projet (21.10.2026)** : Honoraires et facturation, Suivi du projet, Faisabilité, Projet, Chantier, puis
  Équipe et adresses (`SG_PMOD_G` : Faisabilité avant Projet ; les groupes du moteur placés dans le rendu de `nx-pdom`). Groupe « Planification »
  (Planification RH, Analyse de planification RH) retiré de la page du projet le 21.10.2026 (`SG_PDOM_G`) : la planification RH reste dans
  Ressources humaines.
  **Frais du projet (21.10.2026)** : page du projet ▸ Suivi du projet ▸ Frais = `sgFraisModule(C,p)` (au lieu du domaine du moteur, qui n'affichait
  qu'un mois) : tous les frais, choix de l'année « Toutes · 2026 · 2025… » dans la barre (`.sg-fr-an`, comme Factures et Heures ; `sg3_frais_an`),
  mêmes colonnes et actions (editCost / delCost), tri par date décroissante, nombre et total. Le chapitre Affaires garde le domaine d'origine.
  Titres des groupes de la page du projet sans le nombre « n domaines / n modules » (21.10.2026).
  **Page du projet et pages des domaines (08.11.2026, demandes de Paulo)** : libellé « Projet <n°> » retiré au-dessus du titre (`sgIntro('',…)`, la ligne
  épaisse reste) et numéro de l'affaire au-dessus du nom, même taille, en bleu nuit (`.sg-pdnum`) ; dates du projet retirées sous le nom (maître de l'ouvrage et lieu gardés) ; filet fin et espace entre le numéro et le nom ; frise des heures (`sgFriseHeures`, première et dernière heure, durée) sous le nom, comme la fiche projet ; dans la page d'un domaine (Devis général, Soumission…),
  la ligne des domaines (Faisabilité, Projet, Enquête…) est retirée et « ‹ Domaines » remplacé par la variante 3 « carré bleu nuit » choisie parmi 5
  (`.sg-pretour` : carré bleu nuit à flèche blanche, « Retour au projet » en petit, n° · nom de l'affaire ; maquettes `subgestion3/_backup_20261108_maquette_retour/`).
  Accueil : mention « Substances Architectes — Gestion » retirée au-dessus de « Bonjour … » (22.10.2026 ; libellé vide de `sgIntro` : la ligne épaisse reste, `.sg-lbl.vide`).
  **Cockpit (05.12.2026, Paulo, essai « Chef de projet »)** : rangée de chiffres (mon temps cette semaine, ce mois, mes projets en cours, temps de
  l'équipe ou de mes projets) tout en haut, au-dessus de la carte des projets et de « À traiter » (« afficher tout en haut » ; `sg3_carte_variantes.js`, après
  la pose de la carte), puis « Mes projets en cours » et « Mes tâches à exécuter » juste dessous, dans une grille à elles (« déplacer en haut sous les
  données »), puis « À traiter aujourd'hui » (« déplacer ») ; le 06.12.2026, projets et tâches redescendus juste avant la carte (« déplacer plus bas avant la carte des projets »), puis « Mes tâches à exécuter » remontée sous les chiffres (« remonter mes tâches à exécuter » ; les deux cartes sur toute la largeur) — ordre : chiffres, Mes tâches à exécuter, À traiter, Mes projets en cours, carte des projets, autres cartes ; « Jours sans heures saisies » sorti de « À traiter » et posé à droite de « Mes tâches à exécuter », sur la même rangée (même jour, « ajouter ici à côté de mes tâches » : carte `#sg-hm`, `sgJoursSansHtml` / `sgHmMaj` / `sgAtMaj` de `sg3_plus.js`, posée par `sg3_carte_variantes.js` ; tâches c7 + jours c5, tâches sur toute la largeur s'il n'y a aucun jour manquant ; « À traiter » masqué s'il ne lui reste aucun groupe, son nombre et la pastille du menu inchangés dans leur calcul — la pastille compte toujours les jours) ; réservés à l'administrateur (« supprimer pour chef de projet et collaborateur ») : carte « Factures à suivre » (`sg3.js`) et, dans
  « À traiter », « Factures échues à relancer » et « Contrats envoyés, non signés depuis 30 jours » (`sgATraiter`) ; part facturable (texte « n % facturable » et jauge) du chiffre « Temps sur mes projets ce mois » (`sg3.js`, « supprimer chez collaborateur et chef de projet »). Carte des 12 semaines retirée pour le chef de projet (« supprimer chez chef de projet »), puis pour le collaborateur avec la carte Favoris (« supprimer pour collaborateur ») : 12 semaines = administrateur seulement ; Favoris = administrateur et chef de projet.
  **Cockpit · propositions 1 à 5 (05.12.2026, maquette, choix de Paulo attendu ; Paulo : « peux-tu me faire des propositions d'organisation de la page et
  améliorer la lecture des éléments, fais-moi 5 propositions »)** : page `proposition_cockpit.html` de l'aperçu (port 7797), onglets « Actuel · 1 Ma journée · 2
  Semaine en frise · 3 Trois colonnes · 4 Fil des priorités · 5 Tuiles » en tête du Cockpit, données réelles de la personne affichée (essai des profils compris),
  rien n'est écrit (prélude qui coupe localStorage et la base). Sources : `subgestion3/_backup_20261205_maquette_cockpit/` (`harnais.js` : données D et
  emplacements carte / actions / factures / favoris / semaines12 / equipe ; `variante_1..5.js` ; `construire_page.py` → page). Écrites par 5 agents en
  parallèle puis relues (workflow) ; vérifiées dans l'aperçu pour collaborateur, chef de projet et administrateur. À intégrer dans `nx-home` une fois choisie.
  **Puis propositions 6 à 10 (même jour, « fais-moi 5 nouvelles propositions »)**, mêmes onglets : 6 Échéancier (frise de 6 semaines, un jour par colonne : jours sans
  heure, heures, délais numérotés ; liste des échéances), 7 Onglets (colonne fixe à gauche : moi, mon temps, actions ; onglets À faire · Mes projets · Mes heures ·
  Équipe / Bureau), 8 Tout sur un écran (grille dense de blocs de tailles différentes, sans défilement à 1440 × 900), 9 Par projet (une fiche par projet avec ses
  tâches, alertes, refus ; bande « Hors projet »), 10 Le point du jour (paragraphe rédigé + liste de contrôle numérotée). `construire_page.py` lit variante_1..10.js.
  **Enregistrées dans l'app, Cockpit actuel gardé (même jour, Paulo : « enregistrer les propositions dans Proposition et garder la version actuelle »)** : bloc 64
  `subgestion3/sg3_cockpit_variantes.js` (concaténé en dernier par `construire.py`, copié de la maquette : harnais sans l'enveloppe de nx-home + variante_1..10.js
  — à refaire de la même façon si la maquette change) ; écrans `nx-ckp-1` à `nx-ckp-10` = Proposition ▸ sous-menu « Cockpit · propositions » (`SG_DOM` de sg3.js) :
  chacun dessine le Cockpit (`VIEWS['nx-home'].render`) puis le remplace par la proposition, barre « Cockpit actuel · 1 … 10 » en tête ; `nx-home` inchangé.
  Concepteur seulement ; pendant l'essai d'un profil par le Concepteur, ces écrans restent ouverts (`sgEssaiConcepteur`, `SGESSAI.etat().reelProfil` de
  sg3_essai.js) pour voir chaque proposition comme un collaborateur ou un chef de projet, mais Proposition n'est jamais dans le menu d'un autre profil
  (`sgMenuVu`). La carte des projets du Cockpit reste sur la proposition quand on l'affiche ou la masque (sg3_carte_variantes.js). Débogage `window.SGCKP`.
  **« Accueil » renommé « Cockpit » (22.10.2026)** : entrée du menu (`SG_DOM` k « accueil », vue `nx-home`), infobulle du logo, lien « Cockpit ▸ À traiter ».
  ⚠ Facturation a aussi un module « Cockpit » (`fx-cockpit`, tableau de bord des honoraires) : deux entrées du même nom.
  **Affaires ▸ vue d'ensemble (22.10.2026)** = `VIEWS['dom-affaires']`, même présentation que la vue d'ensemble Projets (`.sg-pv`) : en-tête et total en
  grand ; « Par état » (en cours, en attente, terminées, archivées — jauge = part du total, affaires actives ces 30 jours ; clic → liste filtrée) ;
  « Activité » (affaires actives, heures du mois, de l'année, part facturable de l'année — tout le bureau) ; « Modules » en dessous. Le 23.10.2026 :
  libellé « Affaires » (et son filet) au-dessus du titre retiré à la demande ; la tuile « Affaires actives » ouvre la Liste des affaires (Controlling archivé).
  **Affaires ▸ Liste des affaires = tableau dépliant (22.12.2026, bloc 67, `subgestion3/sg3_liste_affaires.js`, concaténé après `sg3_tableaux.js` ; Paulo : « proposer 5 nouvelle organisation de la
  fenêtre », puis « activer tableau dépliant version 2 » ; maquettes 1 Liste et fiche, 2 Tableau dépliant, 3 Par phase, 4 Par groupe, 5 Frise :
  `subgestion3/_backup_20261222_maquette_liste_affaires/`)** — REMPLACE la fiche en fenêtre à droite et le bandeau à cinq chiffres décrits dans les paragraphes suivants (gardés pour la fiche complète
  et les contrats). Bandeau jaune : les nombres par statut SONT les filtres (« En cours » d'office), Toutes · Externes · Internes à droite ; barre Nouveau projet, Présentation ▾, Imprimer, recherche,
  Fonctions ▾ ; nombre d'affaires écrit seulement avec une recherche ou un type. Un clic déplie la fiche sous la ligne (une à la fois), un second la referme ; double-clic = éditer ; clic droit ; ⌥↑ ⌥↓.
  Fiche (`sgldFiche`) : Page du projet, Tableau de bord, Éditer le projet, Supprimer ; Heures par phase, Contrats d'honoraires (« Ouvrir » = PDF), Équipe (clic = rapport des heures), Adresses ; « Tous les
  renseignements de l'affaire » = `sgFicheAffaire` + `sgAgContrats`. Retour d'un écran ouvert depuis la fiche : elle est de nouveau dépliée (`V._retour`). Une affaire qui vient d'être créée est montrée,
  le filtre passe à son statut. Colonnes Standard du catalogue `affaires` (bloc 57) : num, `projmo` (projet et maître de l'ouvrage, sinon client du contrat : `ctx.mo`), phase, `heures`, `honor`
  (honoraires TTC des contrats non annulés et % facturé, seulement si les montants sont visibles), `equipe`, dernière saisie ; colonne à plusieurs valeurs : `csv:[[titre, valeur]…]` = une colonne par
  valeur dans l'export. Montants remplis dès que Facturation est lue (attente propre à chaque dessin). Classes `sgld-*` ; SUBGestion 4 : `modules/projet.css`. ⚠ `.ty`, `.ph`, `.gr` existent dans le moteur.
  **Affaires ▸ Gestion amélioré (22.10.2026, choix de Paulo)** = `VIEWS['affd-gestion']` (menu « Liste des affaires » depuis le 23.10.2026) : barre d'outils de l'ancien écran reprise telle quelle — réduite le 23.10.2026 à
  la demande à Nouveau projet, Éditer, Supprimer, Filtre et recherche (Intervenants, Configuration, Subdivisions, Modèles, Documents, Fonctions retirés ; fenêtres du moteur gardées) —,
  colonnes Catégorie, Phase actuelle (feuille d'heures), Dernière saisie, Heures 30 j, point d'activité (au lieu de « Actif ») ; fiche de l'affaire
  sélectionnée à droite (état, MO, dates, phase, heures, équipe, contrats reliés ; Éditer, Intervenants, Page du projet, Tableau de bord).
  Sous le résumé : fiche complète de l'affaire en lecture (`sgFicheAffaire` : Affaire, Genres d'affaire, Délais, Adresses, Références, Paramètres de
  saisie — rubriques de « Éditer l'affaire », champs vides omis ; 22.10.2026). Fiche projet = fenêtre à droite (en-tête bleu nuit, × pour fermer), ouverte en
  choisissant une affaire ou par le bouton « Fiche projet » de l'en-tête, qui dans cet écran ne quitte plus la liste (`SG_AG.ouvrir`).
  **Fiche refaite le 23.10.2026 (« améliorer la fiche affaire »)** : barre bleu nuit (sans numérotation « 84 / 87 », retirée à la demande le même jour) = Éditer,
  Page du projet, Tableau de bord (icônes), × — flèches ‹ › (affaire précédente / suivante) et bouton « Attribuer les intervenants » retirés de la barre à la demande
  le même jour (les intervenants restent dans la barre de la liste ▸ Intervenants ; ⌥↑ ⌥↓ change toujours d'affaire, `SG_AG.aller`, ordre affiché de la liste `AF.g.view`) ;
  en-tête jaune pâle comme le tableau de bord du projet (grand numéro et filet, titre — un clic sur le numéro ou le titre ouvre le projet comme Mes
  projets, page du projet `nx-pdom`, même jour —, statut, catégorie, maître de l'ouvrage, frise des heures —
  `sgFriseHeures(T)`, fonction commune avec le tableau de bord) ; puis, dans l'ordre demandé par Paulo : **fiche de l'affaire juste sous le
  titre** (`sgFicheAffaire` : sans numéro, désignation, statut ni type d'affaire, sans la rubrique Délais — retirés à la demande le même jour —, rubriques vides omises, « identique à l'adresse d'affaire », paramètres de saisie en
  petit tableau), **Contrats d'honoraires** (`sgAgContrats` : par contrat — **étendue à la place de « Contrat »** (`sgContratEtendue`, `SG_ETENDUE`, même jour — d'abord « Enquête · Contrat », puis le mot « Contrat »
  retiré à la demande ; « · Avenant » gardé pour un avenant ; sans étendue : « Contrat » / « Avenant » — : d'abord le **« Statut du contrat »
  de Facturation** (`c.statutContrat` : Faisabilité, Expertise, Avant-projet, Projet, Enquête, Appels d'offre, Exécution, DA = direction
  architecturale, Mandat complet), sinon **« Mandat complet » si les prestations SIA font 100 %** (somme des % ≥ 99,5 ; demande du même jour), sinon dernière
  phase partielle du contrat — 31 Avant-projet, 32 Projet, 33 Enquête, 41 Appel d'offres, 51–53 Exécution ; sans phase : Faisabilité si contrat de
  faisabilité, sinon mots de l'intitulé ou du code — `SG_ETENDUE_MOTS` : expertise, demande d'autorisation / enquête, appel d'offres, concours,
  avant-projet, direction des travaux / « .DT » —, signalé en infobulle ; liste des phases en infobulle, ligne « Phases » retirée), Contrat / Avenant, état Brouillon / Envoyé / Signé le … / Terminé /
  Annulé, date du contrat, « Signé le », type de rémunération, phases SIA, honoraires HT / TTC, tarif horaire brut, rabais, honoraires facturés TTC et % (`_ttc`) et frais facturés TTC (`_fttc`, sinon `fttc`) séparés — demande du même jour —, nombre de factures,
  versions, « Ouvrir » le PDF ; montants masqués si finances verrouillées ; contrats dans l'ordre chronologique — premier contrat, puis le 2e… (date du contrat,
  annulés compris, sans date à la fin ; demande du même jour) ; **chaque contrat se réduit** d'un clic sur son
  en-tête — une ligne de résumé type · TTC, sans la date (retirée à la demande) —, « Tout réduire / Tout déplier » dans le titre dès deux contrats, contrats réduits mémorisés
  `sg3_ag_ctr_red`, même jour), Heures (tuiles : heures saisies avec jauge et % des
  heures prévues, ces 30 jours, phase actuelle, dernière saisie), **Équipe** (`sgEquipeAffaire` : TOUS les collaborateurs attribués à l'affaire —
  intervenants dont la personne est un collaborateur, comme Mes projets —, même sans heure, + « hors équipe » pour ceux qui ont saisi des heures
  sans être attribués ; fonction de l'intervenant ; « a quitté le bureau »); **clic sur une personne = « Rapport des heures »** de ce collaborateur sur l'affaire, en fenêtre (`sgRapportHeuresCollab(p,sid)`,
  même jour) : tuiles heures saisies, dont facturables, ces 30 jours, première et dernière saisie ; affichage Par phase (SIA 102, phases partielles
  dessous) · Par mois · Détail (`sg3_rap_vue`), années « Toutes · 2026… », CSV, Imprimer, bouton « Fiche du collaborateur »). Copie d'avant : `subgestion3/_backup_20261023_avant_fiche_affaire/`.   **Éditer l'affaire refait pour SUBGestion 3 (23.10.2026, « optimiser pour clarifier »)** : `sgEditAffaire(p)` remplace `editProject` du moteur
  (`editProject=sgEditAffaire`, fin du bloc 20 ; DeltaSub.html seul garde l'original) — mêmes valeurs par défaut, contrôles (numéro
  obligatoire et unique, signalé dans le champ) et enregistrement (project + project_projectkind, vérifié : enregistrer sans rien changer ne modifie
  rien) ; un seul formulaire avec sommaire à gauche (rubrique visible surlignée) au lieu de 6 onglets, en-tête jaune pâle (numéro et désignation
  en direct), libellés au-dessus des champs : Identification, Statut (statut seul : type Externe / Interne et « Phase en cours » retirés à la demande le même jour — ISINTERNAL
  et CURRENTPROJECTPHASE_ID inchangés ; la phase actuelle est dans la fiche projet), **Collaborateurs** (même jour, demande de Paulo « attribuer
  les collaborateurs à l'affaire » ; « les autres intervenants du projet seront intégrés plus tard dans le projet » : collaborateurs du bureau
  seulement) — collaborateurs à cocher (initiales, nom, heures déjà saisies sur l'affaire) : **affaire existante = tous les collaborateurs, actuels et
  anciens, en une seule liste par nom** (ancien : « A quitté le bureau » en infobulle) ; **nouvelle affaire = collaborateurs actuels seulement** (demande de
  Paulo, même jour) ; coché = intervenant « Collaborateurs » (rôle 12 : RESPCONTACT_ID = `staff.PERSON_ID`, CONTACT_ID = `staff.COMPANYCONTACT_ID` =
  Substances Architectes), le lien que lisent Mes projets, l'équipe de la fiche affaire, le Controlling (`ctlStaffs`) et le serveur du NAS ;
  décoché = ses enregistrements rôle 12 de l'affaire supprimés ; lié par un autre rôle : coché et grisé (à modifier dans les intervenants) ;
  styles `.sg-ep-col*`), Adresses (**même jour, demande de Paulo** : `sgAdressesAffaire(p,D,o)` — adresse d'affaire et **maître de l'ouvrage** (nouvelle carte)
  repris du contrat ou de l'offre Facturation le plus récent qui les donne (`padr`/`ploc`, client `nom`/`adr`/`loc`), sinon à choisir (adresse d'affaire
  = CONTACT1_ID ; MO = intervenant « Maître d'ouvrage » rôle 8, créé ou mis à jour à l'enregistrement) ; **adresse de facturation automatique** =
  nom du MO + « p.a. Substances Architectes Sàrl » + adresse du bureau (`sgBureauAdresse`, annuaire) ; **adresse de livraison retirée** (= adresse
  d'affaire, CONTACT3_ID inchangé) ; **adresse retour des offres (ex-« lieu de dépôt des offres », renommée à la demande) = Substances Architectes, identique à l'adresse de facturation** (automatique,
  sans MO : adresse du bureau ; CONTACT4_ID plus utilisé ; même jour) ; cartes d'Éditer l'affaire sans étiquette de provenance (retirée
  à la demande ; la note sous l'adresse l'indique) ; mêmes règles dans la fiche de l'affaire, `sgFicheAdresses` ; les modèles
  d'impression gardent les adresses enregistrées `projectContact1..4` ; cartes Choisir… / Retirer ; « Choisir… » = fenêtre `sgChoisirAdresse` du même jour au
  lieu du navigateur d'adresses du moteur : recherche immédiate nom / société / rue / localité, filtre Tous / Sociétés / Personnes, suggestions sans
  recherche — adresses déjà utilisées dans l'affaire, intervenants avec leur rôle —, adresse complète sur chaque ligne, aperçu à droite, ↑ ↓ /
  Entrée / double-clic ; styles `.sg-ca-*`), Genres d'affaire (en deux temps comme dans l'ancien logiciel, même jour : 1. groupe d'affaire — nombre de genres
  cochés ; liste complète des groupes, sans barre de défilement depuis le 23.10.2026 au soir —, 2. genre du groupe à cocher ; étiquettes « groupe · genre » au-dessus, × pour retirer ; la recherche a été retirée), Saisie des heures et
  des frais (petit tableau des champs obligatoires ; champ « Monnaie » retiré à la demande le 23.10.2026 — CURRENCY gardé, nouvelle affaire en CHF,
  `SG_EP_RETIRES`). Styles `.sg-ep-*` (sg3.css). Copie d'avant :
  `subgestion3/_backup_20261023_avant_editer_affaire/`.
  **Rubriques Délais, Caractéristiques, Références et Autres réglages retirées (23.10.2026, demande de Paulo : « pas nécessaire à la création de
  l'affaire », éléments peut-être traités plus tard dans l'affaire ; Délais : on affichera plus tard à la place les éléments du planning du projet,
  avec un planning intentionnel par phase)** : champs gardés dans la base (affaire existante : valeurs inchangées, `readK` ne lit que les champs
  affichés ; nouvelle affaire : vides comme avant), liste `SG_EP_RETIRES` (clé, libellé) gardée pour les réutiliser ailleurs dans l'app. Encore
  affichés sans être modifiables : District (`LOCATION` = lieu de l'affaire : Mes projets, page du projet, en-tête du tableau de bord), début / fin
  du projet, Tri, Caractéristiques et Références de la fiche de l'affaire. Copie d'avant : `subgestion3/_backup_20261023_2101_avant_editer_affaire_collaborateurs/`.
  **Phases, activités et tarifs de l'affaire — module gardé, NON branché (23.10.2026, bloc 24, `subgestion3/sg3_affaire.js`)** : demande de Paulo
  « intègre l'organisation des activités dans la fenêtre d'édition de l'affaire, également les tarifs et la configuration des phases » ; proposition A
  (« tableaux sur place ») choisie sur maquette parmi 3 (A tableaux, B frise SIA + matrice activités × collaborateurs + échelle des tarifs, C modèle du
  bureau), réalisée et testée, puis retirée de « Éditer l'affaire » le même jour à la demande (« ces éléments seront traités dans d'autres chapitres ;
  conserve-les pour pouvoir les réutiliser plus tard »). `sgEpOrga(p,{numero,equipe})` → {brancher(corps,D), valider(), ops(idProjet), majEquipe(),
  majNumero()} : brouillon des tables du moteur (projectphase / projectsubphase, projectactivitygroup / projectactivity / projectactivity_staff,
  projectrategroup / projectrate), rien n'est écrit avant l'enregistrement de la fenêtre qui l'accueille et rien si rien n'a changé ; budget d'une phase
  = somme de ses phases partielles dès qu'on en modifie une ; « Reprendre les budgets du contrat » (honoraires HT répartis selon les % SIA, heures =
  honoraires ÷ tarif net modifiable) ; activités du dossier standard ; autorisations selon la règle de la feuille d'heures (coché sur au moins une
  activité d'un groupe = ne voit que celles-là, sur aucune = les voit toutes) ; taux datés ; suppressions refusées comme le moteur ; nouvelle affaire
  pré-remplie du dossier standard (sans phase ni activité, aucune heure ne peut être saisie). Styles `.sg-epo-*` dans sg3.css. Mode d'emploi en tête du
  fichier. Concaténé par `construire.py` après `sg3_annuaire.js`. Copie d'avant : `subgestion3/_backup_20261023_2131_avant_phases_activites_tarifs/`.
  **Fenêtres du moteur dans le menu de gauche (23.10.2026, demandes de Paulo)** : Équipe ▸ **Gestion des utilisateurs** (`nx-utilisateurs` :
  comptes activés / désactivés, tableau Nom, Identifiant, Collaborateur, Profil SUBGestion, État ; bouton « Gérer les comptes… » = `ch08bUserAdmin`,
  droit « gestion des utilisateurs » `userAdmin`), Réglages ▸ **Paramètres système** (`nx-parametres` → `ch08aSysPrefs`, droit `admin`) et Réglages ▸
  **Préférences** (`nx-preferences` → `ch08cPreferences`, tous). Fabrique commune `sgVueFenetre(o)` (sg3_plus.js, avant Profils et accès) : écran qui
  dit à quoi sert la fenêtre et l'ouvre — d'office quand on vient du menu, pas à la reprise de session au démarrage (`sgFenPret`, 4 s) ; droits du
  menu par `SG_VUE_DROIT`. Liste des affaires : bouton « Fiche projet … » de l'en-tête retiré (enveloppe de `sgCtxSync` pour `affd-gestion` ; un clic
  sur l'affaire déjà choisie rouvre la fiche fermée). Chapitre « Administration » demandé puis remplacé par ces ajouts (Paulo, même soir) ; créé finalement le 24.10.2026 (« Admin », voir plus bas).
  **Chapitre Temps : visuel « épuré » (23.10.2026, bloc 25, `subgestion3/sg3_temps.js` + fin de `sg3.css`)** — demande de Paulo « dans le menu Temps
  revoir le visuel de toutes les pages » ; proposition A choisie sur maquette parmi 3 (A épuré, B fiche du collaborateur, C pleine largeur), « mais
  améliore la colonne collaborateur ». Styles limités à `html[data-vdom="temps"]` (Feuille d'heures, Rapports de temps, Disponibilités, Notes de frais,
  Rapport des notes de frais ; Situation des heures garde son écran) : barre d'outils en texte (choix `.ib.on` souligné en bleu nuit, `.ph2` qui passe à
  la ligne — plus de chevauchement dans Notes de frais), tableaux `table.g` à filet noir, trimestres / semestres / totaux sur trame bleu nuit pâle
  (`.sgt-tot`), résumé du rapport (`.kv`) en tuiles, totaux des frais en pied. Colonne des collaborateurs (300 px) : initiales en pastille (`sgtIni` :
  INITIALS, sinon 1re lettre du prénom + 2 premières du nom), nom, 2e ligne = heures de l'année arrondies et dernière saisie (pages de frais : notes et
  montant de l'année ; `sgtStats`, cache 5 s) ; ancien collaborateur grisé « a quitté le bureau le … ». Contenu des cellules refait après chaque dessin
  du moteur (MutationObserver sur `#main`, `td[data-sgt]`) ; sélection, tri et données inchangés ; l'agenda de la Feuille d'heures n'est pas retouché.
  Vérifié dans la charte, Papier et encre et Studio nocturne. Copie d'avant : `subgestion3/_backup_20261023_2225_avant_temps_epure/`.
  **Temps ▸ Contrôle des heures (24.10.2026, bloc 26, `subgestion3/sg3_controle.js` + styles `.sgc-*` en fin de `sg3.css`)** — demande de Paulo
  « dans temps, ajoute le contrôle des heures » (l'ancien logiciel contrôlait les heures affaire par affaire, dans le Controlling archivé le 23.10.2026).
  Écran `nx-controle`, menu Temps juste après la Feuille d'heures ; droits du Controlling (profil autre que collaborateur et heures « de ses projets » au
  moins, `SG_VUE_DROIT['nx-controle']`). Période Semaine | Mois (‹ ›, Cette semaine / Ce mois), affichage Par collaborateur | Par projet, réglages
  `sg3_controle` {mode, d, vue}. **Par collaborateur** : heures par jour (mois : par semaine ISO, jours du mois seulement) ; cellule rouge = inscription(s)
  refusée(s), verte avec coche = tout approuvé, « vac. » = vacances seules ; jour ouvré passé sans saisie = tiret rouge (entre JOININGDATE et
  QUITTINGDATE, `sgcEngage` ; seulement avec le droit « toutes les heures ») ; mois : semaine soulignée de rouge s'il y manque un jour ; week-ends et fériés
  sur fond gris, aujourd'hui en jaune pâle ; Total, Prévues (jusqu'à hier, `hrMaps` comme les Rapports de temps), Écart (saisies jusqu'à hier − prévues),
  État (n à contrôler = Saisi + Corrigé, n refusée(s), Approuvé) ; sous le nom : « complètes jusqu'au » (TIMELOGCOMPLETEDDATE) et « bloquées jusqu'au »
  (TIMELOGFREEZINGDATE) quand la date touche la période ; boutons **Contrôler** (fenêtre de l'ancien logiciel sur la semaine du collaborateur, toutes
  affaires : clic, Cmd-clic, Maj-clic, puis Approuver / Refuser / Réinitialiser / Tout sélectionner, double-clic = modifier) et **Approuver** (ses
  inscriptions à contrôler de la période, après `sgConfirm`) ; « Tout approuver » dans le titre de la carte ; un clic sur un jour ouvre sa semaine.
  **Par projet** : projets ayant des heures dans la période (collaborateurs, heures, état, dernière saisie) ; « Contrôler » = la fenêtre d'origine, par
  affaire. CSV sans la colonne des boutons, noms en toutes lettres. Zone de travail < 1100 px : boutons réduits à leur icône. Moteur (`DeltaSub.html`,
  reconstruire aussi v1 et v2) : `ctlTimeCheck(p,o)` — sans affaire (`p` null) avec `o.staffs`, `o.peut(r)` (inscriptions contrôlables, les autres en gris),
  `o.staff`, `o.date`, `o.titre`, `o.boutons` (Approuver / Refuser / Réinitialiser / Tout sélectionner dans la barre) ; sans options : fenêtre d'origine
  inchangée (Réglages ▸ Archives · Controlling). États TIMELOGSTATECODE : 0 Saisi, 1 Refusé, 2 Corrigé, 3 Approuvé (le collaborateur ne peut plus la
  modifier). Base de test : 190 inscriptions approuvées sur 37'622 (la validation était peu utilisée). Visuel Mac : filet fin du total, états en capsules
  (`visuels_variantes.css`). Copies d'avant : `subgestion3/_backup_20261024_0949_avant_controle_heures/`,
  `DeltaSub_backup_20261024_0949_avant_controle_heures.html`, `SUBGestion3_backup_20261024_0949_avant_controle_heures.html`.
  **Graphisme de la Feuille d'heures (même jour, demande de Paulo « corriger contrôle des heures pour correspondre à la feuille d'heures
  graphiquement »)** : plus d'introduction ni de cartes ; bandeau jaune (`sgfh-tete` : semaine « S43 » ou mois « Oct » en grand, « Contrôle des heures »,
  « Tout le bureau » / « Heures de mes projets », nombre de collaborateurs et d'inscriptions à contrôler ; à droite la période et Par collaborateur |
  Par projet), chiffres `sgfh-kp` (heures saisies + jauge sur les prévues, heures prévues, écart à ce jour, à contrôler, refusées), barre d'outils du
  moteur sous les chiffres (`VIEWS['nx-controle'].tools()` : Semaine | Mois, Aujourd'hui, ‹ période ›, **Fonctions** à droite = Tout approuver…,
  Exporter en CSV ; `#tools` déplacé comme dans la Feuille d'heures, rendu par `sgfhOutilsRendre`), tableau sous un filet noir (`.sgc-tab`, défile dans
  `.sgc-corps`), jours en tête comme l'agenda (nom, date en grand), pastilles ✓ / ! / ↺ dans les cellules et l'état, légende `sgfh-leg`. Copie d'avant :
  `subgestion3/_backup_20261024_avant_controle_graphisme/`.
  **Fenêtre « Contrôler » au graphisme et à l'organisation de la feuille d'heures (même jour, Paulo : « reproduire le graphisme et l'organisation de
  la feuille d'heures, améliorer si nécessaire »)** : `sgcFenetre(p,o)` (sg3_controle.js) remplace la fenêtre du moteur pour « Contrôler » (par
  collaborateur et par projet ; `ctlTimeCheck` reste tel quel pour Archives · Controlling, ses options SG3 du matin — staffs, peut, staff, date,
  titre, boutons — ne servent plus). À gauche les collaborateurs (initiales, heures de la semaine, à contrôler, refusées ; ⌥↑ ⌥↓) ; à droite en-tête
  jaune (collaborateur, semaine, heures saisies / prévues, à contrôler), barre en texte (Aujourd'hui, « ‹ Semaine › », ‹ année › ; nombre choisi,
  Approuver, Refuser, Réinitialiser, Tout sélectionner ; Réglages), semaine construite comme `hsWeek` puis habillée par `sgfhHabiller` (couleurs par
  projet, pastilles, affaire en entier, heures, phase, remarques) ; légende et gestes dans le pied. Gestes d'origine : clic, Cmd / Maj-clic, clic
  droit (Approuver, Refuser, Réinitialiser, Tout sélectionner, Modifier), double-clic = `hsEdit`, Cmd-A ; pas de glisser. Inscriptions non
  contrôlables en gris (option). Réglages = `CTL_W.o` (`ds_ctw_opts`). Par projet : sans heures prévues ni jours « aucune » (`sgfhDonnees(o)` :
  staff, a, b, filtre, O, prevues). Tenue à jour par `DS.on` (`SGC_F`). Classes `.sgc-f*`, `.dlg.sgc-dlg` (titre de fenêtre masqué, voile à 3vh).
  Mots longs des saisies coupés avec trait d'union (`hyphens:auto`, page `lang="fr"`) au lieu de `overflow-wrap:anywhere` (« Créatio-n »).
  Copie d'avant : `subgestion3/_backup_20261024_1826_avant_fenetre_controle/`.
  **Temps ▸ Feuille d'heures, nouvelle présentation (24.10.2026, bloc 27, `subgestion3/sg3_feuille.js` + styles `.sgfh-*` en fin de `sg3.css`)** —
  demande de Paulo « améliore la feuille d'heures, plus graphique ; la colonne collaborateur n'est pas nécessaire ; le nom du collaborateur en haut puis
  la feuille d'heures ; avant de modifier, fais une copie dans Réglages » ; cinq variantes maquettées, charte seulement (A Agenda, B Grille projets × jours,
  C Frise horaire, D Calendrier du mois, E Journal ; maquette `subgestion3/_backup_20261024_maquette_feuille_heures/proposition_fh.js`, page
  `proposition_fh.html` de l'aperçu) ; choix : **A**, « pouvoir glisser les heures, qu'elles ne se superposent surtout pas, les mêmes fonctions que la
  version actuelle (option-clic pour copier…), pas de nouvelle fonctionnalité », et **garder le Journal** « pour information au collaborateur ».
  **Barre d'outils (même jour, demandes de Paulo)** : placée **sous les chiffres** (l'élément `#tools` est déplacé dans la page, `.sgfh-outils` ; la barre
  du haut `#nx-sub` est masquée par `html.sgfh-on` ; `sgfhOutilsRendre()` remet `#tools` dans `#bar` avant tout changement d'écran, dans l'enveloppe de
  `go`) et **réduite** à Semaine | Mois, Aujourd'hui, semaines, année et **Fonctions tout à droite** (`V.tools` filtre les groupes Nouvelle saisie /
  Modifier / Supprimer et Approuver / Refuser / Réinitialiser — restent glisser, double-clic, clic droit, Suppr ; l'archive garde la barre complète).
  `VIEWS['h-saisie']` garde son `refresh` et toutes les fonctions du moteur : la semaine est dessinée par **`hsWeek` du moteur**
  puis seulement habillée (`sgfhHabiller`, `sgfhBloc`) — glisser sur une plage libre = nouvelle saisie, ⌥ + glisser = copie de la saisie choisie,
  glisser une saisie = la déplacer, bord inférieur (`.tlrs`) = sa fin, Cmd / Maj = sélection, double-clic, clic droit, Suppr, Cmd-A, Échap,
  chevauchements refusés (`hsOverlap`), réglages personnels (titre affaire / durée, activités, phases, commentaires, week-end, agrandir…) ; Mois = `hsMonth`.
  Nouveau rendu (`render` / `draw`) : en-tête jaune pâle au nom du collaborateur (initiales en grand, **trait vertical sur toute la hauteur, de
  « Feuille d'heures » à la ligne d'informations**, demande du même jour ; ▾ = changer de collaborateur, liste `ch08bMyStaffs`, à la place de la colonne ;
  au bureau depuis, heures complètes jusqu'au, saisie bloquée jusqu'au), période, boutons Agenda | Journal (semaine ; `sg3_fh_vue`) ; chiffres de la période
  (heures saisies + jauge, prévues `hrMaps`, écart à ce jour, vacances restantes `hrHoliday`, projets) ; jours (nom, date, total / prévues, jauge, férié,
  coche si tagué) ; saisies colorées par projet (`SGFH_PAL`, couleur gardée d'une semaine à l'autre, projet interne en gris, vacances hachurées), état en
  pastille (✓ approuvée, ! refusée, ↺ corrigée) **à gauche du nom de l'affaire**, **nom de l'affaire toujours en entier** (numéro + désignation, à la
  ligne si besoin — `.nom .nt` ; seules les saisies de moins d'un quart d'heure gardent une ligne coupée ; même jour, demande de Paulo ; idem dans le
  Journal et la répartition), **contenu d'une saisie dans un ordre fixe** (même jour, Paulo : « le nom de l'affaire doit être indiqué tout en haut et
  ensuite les heures, puis la phase et ensuite les remarques » ; `sgfhLignes`, commune avec la fenêtre « Contrôler ») : affaire, heures (de – à, durée
  à droite, à la ligne si la colonne est étroite), phase · phase partielle, remarques ; ce qui dépasse est coupé, l'infobulle donne tout (avec l'activité
  et l'état) ; réglages « Afficher les activités / phases / commentaires » et « Titre : … » retirés du menu Fonctions (`sgfhMenuSans`, l'archive les
  garde) ; `sgfhPhase` passe l'enregistrement à `sgPhNom` (avec un simple nom, la phase s'affichait « Phase », Journal compris). Copie d'avant :
  `subgestion3/_backup_20261024_1652_avant_ordre_saisies/`. Saisie verrouillée atténuée ; saisies qui se chevauchent (anciennes données) côte à côte
  (`sgfhCouloirs`, quart d'heure minimal compris), jamais l'une sur l'autre ; ligne de l'heure actuelle ; répartition par projet à droite + rappel des
  gestes. **Journal** (semaine) : une carte par jour (anneau saisies / prévues, saisies lisibles, + = nouvelle saisie ce jour, clic = `hsEdit`), résumé à
  droite.
  **Rapport des heures dans le chapitre Heures (04.12.2026, Paulo : « ajouter rapport des heures pour tous les utilisateurs comme dans Deltaproject »)** :
  l'écran du moteur `h-rapport` (ex-« Rapports de temps » d'Archives ▸ Heures ; rapports semaine / mois / année / vacances, journal mensuel) remis sous la
  Feuille d'heures, nommé « Rapport des heures », comme le module Heures de l'ancien logiciel (Saisie, Rapport, Disponibilité) ; tous les profils : chacun son
  rapport (`ch08bMyStaffs`), l'administrateur tous les collaborateurs actuels. Vérifié en essai administrateur, chef de projet, collaborateur.
  **Colonnes retirées (même jour, Paulo : « supprimer l'info »)** : rapports hebdomadaire, mensuel et annuel sans Vacances saisies, Heures d'appoint prévues, Heures
  d'appoint, Heures d'appoint prévues cumulées (`sansCols`, enveloppe de `hrModel` dans `sg3_feuille.js`, aussi à l'impression) ; les vacances restent dans l'onglet Vacances. Rapport annuel sans les lignes des trimestres et des semestres (même jour, « supprimer trimestre
  et semestre » : `SGHR_SANS_L`) : les douze mois puis le total. Rapport hebdomadaire sans le graphique « Heures d'affaires » sous le tableau (même jour,
  « supprimer l'info » : `M.chart` vidé). Rapports mensuel et hebdomadaire sans la colonne « Solde cumulé » (même jour, « supprimer la colonne dans mensuel », puis
  dans hebdomadaire ; chiffre du haut gardé ; l'annuel la garde). Rapports hebdomadaire, mensuel et annuel sans les tuiles de vacances du pied (Droit aux vacances annuel, Droit
  aux vacances du collaborateur <année>, Vacances saisies…, Nouveau solde à reporter, Date de la dernière mise à jour du droit aux vacances ; 05.12.2026, Paulo :
  « supprimer les données visibles sur la page rapport hebdo, mensuel, annuel ») : `.kv` du pied masqué dans `maj` (`sg3_feuille.js`), pied entier masqué sauf
  avertissement « Aucune durée prévue … » ; à l'écran seulement — le modèle les garde (chiffre « Vacances restantes », page de garde du document imprimé).
  **Heures à deux décimales dans toute l'app (même jour, Paulo : « pour toutes les heures dans l'app afficher deux décimales »)** : `nxH` (sg3.js) = toujours deux
  décimales (« 2'150.50 », « 66.50 », « 0.00 ») au lieu d'une décimale sans zéro inutile ; `sgHr` (sg3_plus.js : heures entières du tableau de bord du projet, décision du
  20.10.2026) = `nxH` ; vacances des membres (`sg3_tableaux.js`) à deux décimales ; tableau du Rapport des heures : `num(n,2)` (apostrophe droite et « - » comme les
  autres tableaux). Pas touché : les cartes de Proposition (`HR` de sg3_carte_variantes.js).
  **Heures supplémentaires sans les colonnes « dont vacances » et « Cumul <année> »** (même jour, Paulo, à la question posée : « Retirer la colonne », puis « supprimer la
  colonne » sur Cumul ; chiffre « Vacances restantes » de l'onglet retiré, « supprimer » ; le cumul se lit dans « Heures sup. », report compris — « (report compris) » retiré du titre, « supprimer le texte », gardé en infobulle) : les vacances restent comptées dans les
  heures effectives (comme dans tous les rapports), écran et impression.
  **Tableau au graphisme des tableaux de l'app (même jour, Paulo : « revoir le graphisme, plus proche du contrôle du coût ou des tableaux dans projet »)** : le tableau
  du moteur reste dessiné mais masqué (copie, CSV) ; à sa place `sghrTableau(M)` (`sg3_feuille.js`, boîte `.sghr-tab`) — tableau `nx-tbl` fait de `hrModel` : titres gris
  sur filet noir, lignes fines, lignes en gras (totaux, droit, solde) sur trame bleu nuit pâle, nombres à l'apostrophe (« 2’150.50 », signe « − »), Différence / Solde
  négatifs en rouge, plus de chiffres tabulaires dans les textes (espaces trop larges) ; double-clic sur une inscription du journal = `hsEdit`. Tous les onglets sauf
  Heures supplémentaires (déjà `sghsTableau`).
  **Collaborateur fixe dans Heures, choix dans Administration (même jour, Paulo : « modifier le collaborateur uniquement dans concepteur et admin, reste fixe pour les
  collaborateurs », puis « bloquer également ici pour le collaborateur ADMIN, la vision des heures des collaborateurs uniquement dans administration »)** : Heures ▸
  Rapport des heures = toujours le rapport de l'utilisateur (`ME.staff`), sans ▾, pour TOUS les profils (administrateur et concepteur compris ; `sghrChgOk`,
  `sghrFixe`) ; **Administration ▸ Rapport des heures des collaborateurs** (`h-rapport-adm`, entrée après Contrôle des heures collaborateurs, domaine Administration :
  administrateur seulement par `sgVueOk`) = le même écran (`Object.create(VIEWS['h-rapport'])`, fin de `sg3_feuille.js`) avec le ▾ ; les `go('h-rapport')` du moteur
  et des onglets lancés depuis cet écran y restent (drapeau `SGHR_A` posé par les clics et touches dans `#main`, `#tools`, `.menu`, enveloppe de `go`).
  **Graphisme de l'app (même jour, Paulo : « adapter le graphisme en lien avec l'app »)** — fin de `sg3_feuille.js`, enveloppe de `VIEWS['h-rapport'].render` :
  colonne des collaborateurs du moteur masquée ; au-dessus, bandeau jaune de la feuille d'heures (initiales, « Rapport des heures · <sorte de rapport> »,
  nom, ▾ = changer de collaborateur parmi `ch08bMyStaffs`, au bureau depuis, heures complètes jusqu'au ; période à droite), chiffres de la période (heures
  prévues, effectives, différence et solde cumulé en rouge / vert, vacances restantes — champs de `hrModel`), puis la barre du moteur (`#tools` déplacé
  sous les chiffres, `html.sgfh-on`, rendu par `sgfhOutilsRendre`) ; titre du rapport au-dessus du tableau masqué (doublon du bandeau) ; journal mensuel : tuiles
  du pied masquées (mêmes chiffres), autres rapports : détails des vacances gardés. « Imprimer » (`hrPrint` enveloppé) = le rapport affiché au papier des
  documents de l'app (`SGDH.ouvrir` : page de garde avec période, collaborateur et les valeurs du rapport) ; repli : impression d'origine.
  **Rapports en onglets (même jour, Paulo : « ajouter ici les différents rapports », sous la barre)** : Hebdomadaire, Mensuel, Annuel, Journal mensuel, Vacances
  (Trimestriel et Semestriel retirés le même jour, « à supprimer » : un choix enregistré sur l'un d'eux revient au mensuel), puis
  **Heures supplémentaires** (même jour, « ajouter également la situation des heures supplémentaires » ; une restriction de Hebdomadaire / Mensuel / Annuel à
  l'administrateur a été ajoutée puis annulée le même jour) : onglet propre à l'app (`sg3_hr_hs`) — le moteur est dessiné en rapport annuel (année ‹ ›,
  collaborateur), son tableau remplacé par `sghsTableau` : report de l'année précédente (`TARGETTIMEREDUCTION`), mois par mois jusqu'à aujourd'hui (année en
  cours) ou au 31.12 — heures prévues, effectives, dont vacances, différence, cumul, heures sup. report compris — total, état du bouclement (`sgbouclement`) et
  sort des heures sup. positives au 31.12 (`sg3_bcl_mode`) ; chiffres : report, solde de l'année à ce jour, heures sup. à ce jour, heures effectives, vacances
  restantes (`sghsCalc` : même calcul que `sgBoucler`, borné à la DERNIÈRE SAISIE du collaborateur dans l'année — même jour, Paulo : « ne pas mettre de chiffres
  négatifs tant que le mois n'est pas encore en cours » ; le mois de la dernière saisie compté jusqu'à ce jour-là, les mois suivants affichés en gris « pas encore
  saisi » avec « — », hors totaux) ; Imprimer → document au papier de l'app (`SGHR_ONG`, `.sghr-nav` = `.sg-nav` des pages de l'app ; clic = `HR.kind`, `hrKeep`, `go('h-rapport')`) ; dans la barre, les menus
  Récapitulatif / Rapport / Aperçu des vacances remplacés par « Affichage ▾ » (Toutes les colonnes ; Détails du rapport), puis ce menu retiré le même jour
  (« supprimer ») : ces deux réglages gardent leur dernière valeur (`HR.ext`, `HR.det`) ; barre = période ‹ ›, Aujourd'hui, Imprimer, Fonctions — réduit à « Exporter le tableau dans un
  fichier CSV … » (« Copier le contenu du tableau… » retiré le même jour, « supprimer ») (enveloppe de `V.tools`). Texte des cellules et des titres toujours en entier
  (même jour, « toujours afficher le texte en entier ») : passage à la ligne au lieu de « … » (`.sghr-cols`, fin de `sg3.css`). Puis (même jour, « sur une ligne ») : un libellé
  trop long (« Vacances saisies », « Solde de vacances »…) prend les cellules vides à sa droite (colspan posé après chaque dessin, dans `maj`) ; à la ligne
  seulement s'il ne tient toujours pas.
  **Journal annuel (05.12.2026, Paulo : « créer un journal annuel », « avec les mêmes données que le journal mensuel mais par année »)** : onglet après Journal
  mensuel ; ordre des onglets depuis ce jour : Hebdomadaire, Mensuel, Annuel, Journal mensuel, Journal annuel, Heures supplémentaires, Vacances (« Heures
  supplémentaires » placé avant « Vacances », même jour, « déplacer avant vacances »). Comme les heures supplémentaires : drapeau `sg3_hr_ja` (`JA_ON`, jamais
  écrit dans `ds_hr` du moteur ; les deux choix — `sg3_hr_hs`, `sg3_hr_ja` — sont lus une fois au chargement puis tenus en mémoire, `SGHR_M` : relus à
  chaque calcul, un clic dans un autre onglet du navigateur changeait le rapport affiché, relecture du 05.12.2026), le moteur dessiné en rapport annuel (année, ‹ ›), modèle remplacé par `jaModel` (enveloppe de `hrModel`, `sg3_feuille.js`) :
  le journal mensuel du moteur appelé mois par mois (`HR.kind='journal'`, `HR.d` changés le temps de l'appel, rétablis dans `finally`) — mêmes colonnes,
  inscriptions (si « Détails du rapport » `HR.det`) et « Total du jour » —, un « Total <mois> <année> » après chaque mois qui a des heures, le « Total <année> »
  à la fin, calculé sur les durées brutes comme le « Total » du moteur (pas sur les totaux mensuels arrondis) ; en-tête, chiffres et avertissement = ceux du rapport annuel ; tuiles du pied masquées ; Imprimer = document au papier de l'app (« Journal
  annuel », A4 paysage ; année détaillée d'un collaborateur : 1'433 lignes, 227 pages) ; CSV « Journal_annuel ». Passe « sur une ligne » sautée au-delà de
  300 lignes (chaque mesure refaisait la mise en page du tableau : 7 s pour une année). Vérifié sur 99TST / base de test : total de l'année = heures de la base,
  totaux des mois = heures effectives de l'onglet Heures supplémentaires.
  **« Total du jour » = arrêts de travail seulement (05.12.2026, Paulo : « total du jour uniquement visible le total pour les arrêts de travail, comme sur
  l'ancien logiciel »)**, journal mensuel et journal annuel (`jourArret`, `sg3_feuille.js`) : début, fin et durée effacés de la ligne, ligne gardée seulement
  les jours qui ont un arrêt (un collaborateur, 2026 : 142 jours sur 189 ; 1'433 → 1'386 lignes) ; sans « Détails du rapport » (`HR.det` faux) la ligne du jour est
  la seule du jour : gardée entière ; totaux du mois et de l'année inchangés ; écran, impression et CSV.
  **Sélecteur de période (05.12.2026, Paulo : « lorsque je clique sur le sélecteur d'année, semaines, etc. ça ouvre la liste des années disponibles dans les
  données ; si aucune donnée n'existe pour l'année 2023, par exemple, ne pas afficher l'année ; idem pour les semaines »)** : le libellé de la période entre ‹ ›
  de la barre (« 2026 ▾ », « Décembre 2026 ▾ », « Semaine 49 / 2026 … ▾ ») ouvre un menu (`sghrPerMenu`, `sghrPeriodes`, `sg3_feuille.js` ; style `.sghr-per`)
  des seules périodes où le collaborateur a des inscriptions : années, la plus récente d'abord (Annuel, Journal annuel, Heures supplémentaires, Vacances) ;
  mois (Mensuel, Journal mensuel) et semaines ISO (Hebdomadaire) en sous-menus par année quand il y en a plusieurs ; période affichée cochée ; Entrée / Espace
  au clavier. Les flèches ‹ › gardent leur pas d'une période. Heures et Administration ▸ Rapport des heures des collaborateurs. Pas la Feuille d'heures (il
  faut pouvoir y ouvrir une semaine sans heures pour saisir). Vérifié : une collaboratrice (heures en 2022, 2025, 2026) → menu 2026, 2025, 2022.
  **Puis, sélecteurs séparés au lieu du menu en cascade (même jour, Paulo : « ne pas créer un menu déroulant comme celui-ci, mais lorsque annuel est
  sélectionné afficher l'année et cliquer sur l'année pour sélectionner une année avec un menu déroulant ; pour mensuel, idem, mais afficher un sélecteur
  d'année et mois ; idem pour hebdomadaire, afficher un sélecteur semaines, mois et année »)** : `window.sgPerSel(sp,o)` (`sg3_feuille.js`, remplace
  `sghrPerMenu` / `sghrPeriodes`) met entre ‹ › un, deux ou trois sélecteurs `.sghr-seg`, chacun avec sa liste : « 2026 ▾ » (Annuel, Journal annuel, Heures
  supplémentaires, Vacances), « Décembre ▾ 2026 ▾ » (Mensuel, Journal mensuel), « Semaine 49 ▾ Décembre ▾ 2026 ▾ » (Hebdomadaire). Listes = périodes qui ont
  des données + la période affichée (cochée) ; une semaine appartient au mois et à l'année de son jeudi (règle ISO). Autre année : même mois s'il a des
  données, sinon le mois le plus proche qui en a ; autre mois en hebdomadaire : sa première semaine qui a des données. Aussi le Rapport des notes de frais
  (`sg3_rapport_frais.js`, son ancien `perMenu` retiré). Relecture (workflow, 3 défauts confirmés, corrigés) : index des périodes relu à chaque
  ouverture d'une liste (la barre n'est pas refaite quand on change de collaborateur par ▾ ou que les données changent sans `go`) ; rapport trimestriel ou
  semestriel enregistré (`ds_hr`, commun avec DeltaSub.html et v1 / v2 en file://) ramené au mensuel avant la barre (`go` appelle `tools()` avant `render()`) ;
  inscriptions et notes de frais sans année écartées (comme l'ancien menu).
  **Notes de frais ▸ Rapport des notes de frais (05.12.2026, bloc 63, `subgestion3/sg3_rapport_frais.js`, concaténé en dernier ; Paulo : « rapport des notes
  de frais avec le même fonctionnement et classement que les heures »)** : écran `frais-rapport-sg` (chapitre Notes de frais, après « Notes de frais »,
  `dom:'temps'`) — même page que le Rapport des heures, mêmes classes (`sgfh-tete`, `sgfh-kp`, `sgfh-outils`, `sghr-nav`, `sghr-tab`, `sghr-per`) : bandeau
  jaune du collaborateur, chiffres (notes de frais, montant, facturable, remboursable, ristourné ; CHF), barre du moteur déplacée sous les chiffres (‹ période ▾ ›
  avec le sélecteur des seules périodes qui ont des notes de frais, Aujourd'hui, Imprimer, Fonctions ▸ CSV), onglets Hebdomadaire et Mensuel (une ligne par
  jour), Annuel (une ligne par mois) — notes, montant, facturable, remboursable, ristourné, total —, Journal mensuel et Journal annuel (une ligne par note :
  date, n° et nom de l'affaire, ouvrage s'il y en a, groupe et genre de frais, quantité, unité, prix (dans la devise), « Monnaie » (devise · cours,
  seulement si une note est en devise), « Montant CHF », facturable Oui / Non, remboursable Oui / Ristourné / Non, remarque ; « Total <mois> » et « Total <année> » au journal annuel) ; double-clic sur une note = `editCost`. Rapport choisi :
  `sg3_rf_kind` lu une fois au chargement, puis en mémoire. Dans le chapitre, chacun voit son propre rapport (`ME.staff`) ; **Administration ▸ Rapport des notes
  de frais des collaborateurs** (`frais-rapport-sg-adm`, `Object.create` de la même vue, administrateur) : ▾ pour choisir parmi `ch08bMyStaffs`. Droit : celui
  des notes de frais de l'ancien logiciel (« expenses ») — les deux identifiants commencent par « frais » pour passer par la porte du moteur et le menu
  (`CH08B_VIEWS` /^frais/, comme `h-rapport-adm` par /^h-/ ; d'abord nommés `nx-rapport-frais…`, ils y échappaient : relecture du 05.12.2026). Imprimer = `SGDH.ouvrir` (page de garde : période,
  collaborateur, totaux) ; CSV sans séparateur de milliers. Notes de frais ▸ Fonctions ▸ « Rapport mensuel … » ouvre ce rapport (`window.sgRapportFrais` ;
  collaborateur d'un autre : version Administration). Période sans note de frais : « Aucune note de frais pour cette période. », rien à imprimer. Administrateur sans collaborateur lié : le chapitre montre le
  premier collaborateur permis (comme le Rapport des heures), « Rapport mensuel … » ouvre la version Administration. Lecture seule. Le rapport du moteur
  (`frais-rapport`) reste dans Archives ▸ Heures. Relecture par deux relecteurs + vérification adverse (workflow) : 7 défauts confirmés, tous corrigés. Vérifié : l'année
  d'un collaborateur = 38 notes, total égal à la somme de la base ; impression 6 pages ; essai « Collaborateur » : entrée visible, Administration
  refusée. Débogage : `window.SGRF`.
  **Vacances regroupées par mois (même jour, Paulo : « regrouper par mois, mais permettre d'afficher le détail dans le document à imprimer »)** : onglet Vacances
  = une ligne par mois (Mois, Jours, Durée [h], Solde de vacances en fin de mois, Commentaires) entre « Droit aux vacances » et « Vacances saisies » (total sous la
  Durée) / « Solde de vacances » — enveloppe de `hrModel` (`vacMois`, sauf `SGHR_DET`) ; Imprimer : même regroupement, case « Détail des jours » du volet Réglages
  (non cochée d'office, gardée sur le poste) = détail jour par jour du moteur. Bloc 56 (`sg3_docs_heures.js`) : options propres à un document `Dc.options`
  [{k, t, def}] dans le volet (groupe Affichage) et variante `Dc.selon(réglages)` → {cols, rows} appliquée par `octets`. Puis (« ajoute tous les mois ») : les douze mois de
  l'année affichée, mois sans vacances en gris (0 jour, 0.00 h, solde reporté), à l'écran et à l'impression. Chiffres du haut selon l'onglet (même jour, « adapter les données
  au chapitre sélectionné, vacances par exemple ») : Vacances = Droit annuel, Report, Droit <année>, Vacances saisies (jours en infobulle), Solde de vacances
  (`M.H` de `hrModel`) ; Heures supplémentaires : ses propres chiffres ; autres onglets : heures prévues, effectives, différence, solde cumulé, vacances
  restantes. Règle « sur une ligne » : largeur réelle du texte mesurée par un Range (scrollWidth vaut au moins clientWidth et faisait réunir aussi les montants).
  **Imprimer les feuilles d'heures (04.12.2026, Paulo : « dans la feuille d'heures, ajouter une option pour imprimer les feuilles d'heures »)** : bouton
  « Imprimer ▾ » à la fin de la barre (enveloppe de `V.tools`, aussi dans le Journal) — « Feuille d'heures · <collaborateur> · <période> (PDF) » et, si la personne
  voit plusieurs collaborateurs (`ch08bMyStaffs`), « Feuilles d'heures de tous les collaborateurs · <période> (PDF) » (ceux qui ont des heures dans la période) ;
  période = semaine ou mois affiché. `sgfhImpMenu`, `sgfhImprimer` (fin de `sg3_feuille.js`) → `SGDH.ouvrir` (bloc 56 : page de garde — période,
  collaborateur(s), total, heures prévues, écart, vacances restantes —, tableau bleu nuit, fenêtre « Document PDF », Paysage / Portrait, page de garde) :
  un chapitre par collaborateur (« n | NOM », période · heures), une rubrique par jour (jour ouvré passé sans saisie et férié sur une ligne), colonnes
  Horaire, Projet, Activité, Phase, Phase partielle, Heures, commentaire dessous (« > … »), total du jour, total du collaborateur, total général.
  **Bouton réservé à l'administrateur (05.12.2026, Paulo, essai « Chef de projet » : « supprimer imprimer »)** : absent pour le chef de projet et le
  collaborateur, Feuille d'heures et Journal des heures (`sgAdmin()` dans l'enveloppe de `V.tools`).
  **Journal dans le menu de gauche, icônes retirées (24.10.2026 au soir, Paulo : « déplace le journal dans le menu de gauche et supprime les logos de
  la feuille d'heures »)** : Heures = Feuille d'heures + **Journal** (`h-journal` = `Object.create(VIEWS['h-saisie'])`, `journal:true` : même rendu,
  rafraîchissement et clic droit ; en-tête « Journal » ; barre sans Semaine | Mois, `HS.mode` mis à « sem ») ; le choix Agenda | Journal de l'en-tête
  et `sg3_fh_vue` supprimés (la feuille = agenda ou mois) ; les boutons de la barre et les menus du moteur qui rouvrent `go('h-saisie')` restent dans
  le Journal (clic capturé dans `#tools` / `.menu`, drapeau `SGFH.j`, enveloppe de `go`) ; icônes des cinq chiffres (`sgfhKpis`) retirées.
  Copie d'avant : `subgestion3/_backup_20261024_2059_avant_journal_menu/`. Puis (même soir) : entrée et en-tête renommés **« Journal des heures »**. **Déplacé dans Archives ▸ Heures le 24.11.2026** (demande de Paulo, « déplacer dans archives » ;
  `dom:'temps'` garde ses droits, son code d'accès et son visuel). Le même jour, les quatre modules de l'Analyse des heures (Contrôle des heures d'affaires,
  Critères d'analyse des heures, Contrôle des frais, Critères d'analyse des frais) sont retirés du menu de gauche (« supprimer du menu de gauche » : `hide:1`,
  `parent:'nx-ah'` dans `SG_DOM` — écrans, droits et fil d'Ariane gardés, ouverts par les tuiles de la page ; « Analyse des heures » reste surlignée dans le menu,
  `sgSideItems`) : le chapitre Heures = Feuille d'heures, Analyse des heures. Puis (« placer dans la fiche projet lorsque je clique sur un des projets dans Affaires ») :
  les quatre tuiles quittent la page de l'Analyse des heures (une fiche flottante de l'affaire, essayée le même jour, est retirée ; puis un groupe « Analyse des
  heures » dans la page du projet, retiré le lendemain). **Page de l'affaire dans l'Analyse des heures (25.11.2026, Paulo : « je ne souhaite pas créer les tuiles dans
  la page du projet, mais dans analyse des heures ; lorsque je clique sur une affaire, tu ouvres une page analyse de l'heure de cette affaire et tu appliques la
  possibilité de sélectionner les tuiles »)** : un clic sur une affaire du tableau « Affaires » = `go('nx-ah', <ID>)` (`affp`) ; `nx-ah` avec une affaire permise
  (heures ou frais du périmètre) = `pageAff` de sg3_analyse_heures.js (`CUR.mod` 'affaire', `ST.aff`) : bandeau au numéro de l'affaire (« Analyse des heures · <période> »,
  maître de l'ouvrage, dernière saisie, ce qui reste à contrôler sur toute l'affaire ; « ‹ Toutes les affaires »), chiffres de la période, choix de la période, puis
  « Modules » : les quatre tuiles (`MOD_T`, `tuile` ; quatre de front, deux sous 900 px ; contrôles = à contrôler sur toute l'affaire, analyses = heures ou frais de la
  période) ; tuiles des frais seulement avec les frais visibles. **Un clic sur une tuile affiche le module juste en dessous, sur la même page** (même jour, Paulo :
  « lorsque je clique sur une tuile, affiche les données juste en dessous, pas d'ouverture de nouvelle page ») : `ST.amod`, tuile choisie sur jaune pâle (flèche
  tournée vers le bas), second clic ou « Fermer » = refermer ; contenu = celui du module (`corpsCtlh`, `corpsAna`, `corpsCtlf` avec `emb` : sans colonne des affaires,
  bandeau remplacé par un titre de section `ent`/`.sgah-et`, choix de la période des critères pris dans la barre de la page) ; mêmes gestes et écritures ; paramètre de
  l'écran `<ID>|ctlh` (sans entrée d'historique, `majArg`) ; défilement seulement si le module commence trop bas (`voirEmb`). Les pages pleines des modules
  (`nx-ah-ctlh`…, renvois d'Administration) restent ; leur bandeau a « ‹ Analyse de l'affaire » (`retaff` : page de l'affaire, ce module ouvert dessous). Menu :
  « Analyse des heures » reste surlignée. La page du projet n'a plus
  le groupe « Analyse des heures » (sg3_plus.js remis à son état d'avant, `SG_AH_VUES` et `sgAhCompte` retirés). Copie d'avant :
  `subgestion3/_backup_20261125_1025_avant_page_affaire_analyse/`.
  **Chapitre « Notes de frais » (25.11.2026, Paulo : « avec le même principe, créer un menu note de frais » ; choix : saisie + Analyse des frais, les frais retirés
  de l'Analyse des heures)** : domaine `ndf` de `SG_DOM`, juste après Heures (icône `receipt` ; visuel Mac : menthe #00C7BE) = **Notes de frais** (`frais`, l'écran de
  saisie du moteur, sorti d'Archives ▸ Heures — « Rapport des notes de frais » y reste) et **Analyse des frais** (`nx-af`, même code que l'Analyse des heures :
  `KND.f`, pages `fentree` / `faffaire` de sg3_analyse_heures.js) — liste des affaires avec des notes de frais (Frais CHF, notes, à contrôler, refusées, à facturer,
  remboursables, dernière note ; CSV `Analyse_des_frais`), chiffres de la période ; un clic = `go('nx-af', ID)` : page de l'affaire, tuiles Contrôle des frais et
  Critères d'analyse des frais, module affiché dessous (`ID|ctlf`) ; « ‹ Analyse de l'affaire » des pages pleines `nx-ah-ctlf` / `nx-ah-anaf` (parent `nx-af`) y
  ramène. Les quatre entrées portent `dom:'temps'` (droits, code d'accès et visuel épuré du chapitre Heures : la saisie garde sa colonne des collaborateurs).
  Droits : `SG_VUE_DROIT['nx-af']` = ceux des frais du Controlling (jamais le profil collaborateur, qui ne voit que la saisie) — **depuis le 05.12.2026,
administrateur seulement** (Paulo : « uniquement visible pour admin » ; `nx-af`, `nx-ah-ctlf`, `nx-ah-anaf` → `sgAdmin()`, `sg3_plus.js` ; le chef de projet ne
la voit plus ; vérifié en essai « Chef de projet »). **L'Analyse des heures ne parle plus
  que des heures** : plus de colonnes, chiffres ni tuiles des frais ; page de l'affaire = Heures saisies, À contrôler, Refusées, À facturer, Facturées + tuiles
  Contrôle des heures d'affaires et Critères d'analyse des heures (deux de front). Statistiques des frais ajoutées à `statsAff` : `ffa`, `faf`, `frb`. Copie d'avant :
  `subgestion3/_backup_20261125_1037_avant_menu_notes_de_frais/`.
  **Analyse des heures / des frais, suite (même jour)** : 1) **tuiles des modules de retour sur les pages d'entrée** (Paulo : « rajoute les tuiles d'analyse dans
  l'analyse des heures également, j'ai vu que tu avais supprimé », « comme pour les heures les tuiles en lien avec frais ») — sous la barre de la période, « Modules » :
  Contrôle des heures d'affaires + Critères d'analyse des heures (`nx-ah`), Contrôle des frais + Critères d'analyse des frais (`nx-af`) ; pied = à contrôler / heures ou
  frais de la période ; les critères d'analyse avant le contrôle (Paulo, même jour : « déplacer, également pour les frais, les critères devant » ; même ordre dans la page de l'affaire) ; un clic affiche le module juste en dessous, sur la même page (Paulo, même jour : « lorsque je clique sur la tuile, ajouter les données en dessous sans
  changer de page ») — colonne des affaires (sans sa recherche : celle de la barre la filtre ; affaire choisie d'office, `embEntree`) et le module de l'affaire, à la
  place du tableau des affaires, qui revient au second clic ou par « Fermer » ; paramètre de l'écran « |anah » (`majArg`, reprise de session) ; `tuileE` → action
  `amod` (`modgo` reste, plus appelé). La page de l'affaire garde ses tuiles qui affichent le module dessous.
  **Puis (même jour, Paulo : « supprimer la liste, l'affaire doit être sélectionnée dans la liste des affaires dans analyse »)** : plus de colonne des affaires propre
  au module ; avec un module ouvert, la liste des affaires de la page reste (300 px de haut, défilement, titres collés), un clic y choisit l'affaire du module
  (action `affsel`, ligne surlignée ; d'office la première, `selEntree`), le module est dessous. Sans module, un clic ne fait que choisir l'affaire (Paulo,
  même jour : « lorsque je clique, juste sélectionner » ; « affaire choisie : n° » dans le titre) — la page de l'affaire n'est plus ouverte depuis cette liste.
  **Puis (Paulo : « supprimer la liste dans critère »)** : module ouvert = plus de liste au-dessus (pour les deux modules) ; l'affaire choisie avant est dans le titre du
  module ; « Fermer · changer d'affaire » ramène la liste. (La liste limitée en hauteur `sgah-xs` n'est plus utilisée.)
  **Enfin (Paulo : « afficher la liste lorsque les tuiles ne sont pas sélectionnées ; je sélectionne l'affaire, je clique sur la tuile, tu ouvres les critères sans la
  liste des affaires mais uniquement l'affaire sélectionnée »)** : au-dessus du module, la seule ligne de l'affaire choisie (titre « Affaire ») ; **plus de page propre à
  l'affaire** — `nx-ah` / `nx-af` avec « ID » ou « ID|module » = page d'entrée avec cette affaire choisie (et ce module ouvert) : reprise de session, « ‹ Analyse de
  l'affaire » des pages pleines (`retaff`) ; paramètre tenu par `majArg` ; `pageAff`, `entree`, `affp` restent, plus appelés. Barre de la période et des affaires (Mois · Année ·
  12 mois · Tout, ‹ › , état, recherche, CSV) placée sous les tuiles (Paulo, même jour : « déplacer sous les critères »). Module ouvert : le bandeau jaune porte
  l'affaire choisie (numéro en grand, désignation en titre, « Analyse des heures · 2026 » au-dessus, maître de l'ouvrage et dernière saisie dessous ; Paulo : « afficher ici
  le nom de l'affaire avec le numéro ») ; chiffres sous le bandeau et pied des tuiles = ceux de cette affaire sur la période (5e chiffre : Facturées / Remboursables). La ligne « Affaire » au-dessus du module est retirée
  (Paulo : « ne plus afficher ici l'affaire ») : l'affaire n'est plus que dans le bandeau. Critères d'analyse ouverts sur la page d'entrée : sans le titre
  du module ni sa rangée de chiffres (Paulo : « à supprimer car doublon avec l'en-tête ») — le module se referme par sa tuile ; le Contrôle garde les siens. Critères ouverts : la barre de la période et
  des affaires descend entre les listes de critères et « Afficher » (Paulo : « déplacer ») ; puis (« déplacer ») Présentation · Fonctions · Documents · Rapports y prennent
  la place de la recherche : une seule barre = période à gauche, ces quatre boutons à droite (recherche, état des affaires et CSV de la liste retirés avec un module
  ouvert) ; Contrôle ouvert ou aucun module : barre complète sous les tuiles. 2) **« Par affaire · Par collaborateur » — RETIRÉ le même jour** (Paulo, capture annotée de « Par collaborateur · 2026 » : « supprimer » ; titre du tableau =
  « Affaires » ; code gardé, plus appelé : `col=false` dans `pageEntree`, `sg3_ah.par` plus lu) — description d'avant (Paulo, page Analyse des frais : « trier par collaborateur ») : choix dans le titre
  du tableau, gardé par page (`sg3_ah.par` = {h, f}) ; par collaborateur (`statsCol`, `tabCol`, `cellsX`) = une ligne par collaborateur sur trame bleu nuit pâle (initiales,
  nom, nombre d'affaires, ses totaux ; un clic replie / déplie ses affaires, « Tout replier / déplier » ; frais : bouton « Notes de frais » = son écran de saisie au mois
  de sa dernière note, si `ch08bMyStaffs` le permet), ses affaires dessous (un clic = page de l'affaire) ; du plus de frais / d'heures au moins, saisies sans
  collaborateur à la fin ; mêmes affaires (état, périmètre) et même période ; recherche sur l'affaire ou le collaborateur ; 5e chiffre « Collaborateurs » ; CSV avec la
  colonne Collaborateur et une ligne « Total du collaborateur ». 3) Vue d'ensemble Notes de frais (`sgFigs('ndf')`) : notes de frais ce mois, CHF ce mois, dépenses
  à rembourser, CHF à rembourser (les deux derniers quittent la vue d'ensemble Heures, qui garde ma semaine et mon mois). 4) **Tableau « Affaires » des pages d'entrée = simple liste** (Paulo,
  même jour : « affiche la liste des affaires, pas les frais, tant que je n'ai pas sélectionné critère ou contrôle » ; aussi pour les heures) : N°, Affaire, Maître de
  l'ouvrage, Statut, Dernière saisie / note — plus de montants ni d'heures (ils sont dans le bandeau et les modules) ; un clic = page de l'affaire ; `tabAff`. Copie d'avant :
  `subgestion3/_backup_20261125_1514_avant_frais_par_collaborateur/`.
  **Notes de frais ▸ Notes de frais : choix du collaborateur au graphisme de la feuille d'heures (même jour, Paulo : « reprends le design du reste de l'app
  pour la sélection des collaborateurs »)** : fin de sg3_feuille.js (enveloppe de `VIEWS.frais.render`) — colonne des collaborateurs du moteur masquée ; au-dessus,
  `.sgnf-haut` = bandeau jaune de la feuille d'heures (initiales en grand, trait, nom, ▾ = changer de collaborateur parmi `ch08bMyStaffs`, « Au bureau depuis »,
  notes et montant de l'année, mois affiché à droite) et chiffres du mois (Frais du mois, Facturables, Remboursables, À contrôler, Refusées ; `nfTotals`) tenus à
  jour par un observateur des totaux du moteur ; barre du haut (« Fiche membre ») masquée (`html.sgfh-on`). Barre, tableau, totaux, gestes et droits du moteur
  inchangés. « Rapport des notes de frais » (Archives) garde sa colonne. Copie d'avant : `subgestion3/_backup_20261125_1043_avant_notes_de_frais_tete/`.
  **Zone de travail « Épurée » (même jour, Paulo, capture annotée de la barre, du tableau et des totaux : « améliore le visuel », « propose-moi 5 variantes » ;
  proposition 1 choisie parmi 1 Épurée, 2 Frise de l'année, 3 Par affaire, 4 Cartes, 5 Liste et fiche — maquette `subgestion3/_backup_20261125_maquette_notes_de_frais/`,
  page `proposition_ndf.html` de l'aperçu)** : l'écran du moteur reste dessiné, masqué (`.cols` en `display:none` ; son dessin tient en-tête et zone à jour par
  l'observateur des totaux) ; dessous `.sgnf-zone` (fin de sg3_feuille.js, styles `.sgnf-*` de sg3.css) = présentation du devis : une barre en texte collée en
  haut (‹ mois ▾ ›, Ce mois, Nouvelle note, Dupliquer ▾, Modifier, Supprimer, Approuver, Refuser, Réinitialiser, Présentation ▾, Imprimer ; nombre et Fonctions ▾ à
  droite ; icônes des actions retirées sous 1420 px de zone, nombre sous 1240 px), tableau `nx-tbl sgtab-t` (affaire et genre de frais en entier sur deux lignes,
  statut en pastille, Facturable / Rembours. en coches, montant en gras), pied « Total du mois · n notes », « dont facturable », « dont remboursable » sous la
  colonne Montant (sans elle : une ligne de texte) ; le tableau s'arrête à la dernière note, mois vide = message et « Nouvelle note de frais ». Colonnes : catalogue
  `notesfrais` du bloc 57 (Standard = Date, Affaire, Frais, Quantité, Désignation, N° pièce, Statut, Facturable, Rembours., Montant ; + n° et désignation de
  l'affaire, ouvrage, phase, phase partielle, genre, groupe, unité, prix unitaire, TVA, monnaie, facturé, facturé le, ristourné) — remplace « Colonnes
  supplémentaires » du moteur (`NF.plus` plus lu). Mêmes actions et mêmes règles que le moteur (editCost ; duplication, suppression refusée si approuvée ou
  facturée, statut, ristourné ; aucun droit ajouté ni retiré) ; gestes : clic, Cmd / Maj-clic, double-clic = modifier, clic droit = actions, ↑ ↓, Entrée, Suppr,
  Cmd-A, Échap. Fonctions ▾ : ristourné, annuler, copier, CSV (`sgtabCsv`), Rapport mensuel (Archives). **Approuver / Refuser / Réinitialiser : administrateur seulement** (05.12.2026, Paulo : « élément visible uniquement pour admin ») — barre et clic droit (`statOk` de `sg3_feuille.js`) ; les autres profils gardent Nouvelle note, Dupliquer, Modifier, Supprimer. **« Fonctions ▾ » aussi** (même jour, Paulo : « supprimer fonction dans note de frais, uniquement pour les collaborateurs et chef de projet, idem pour rapport des heures ; fonction visible uniquement pour admin ») : bouton de la barre et « Marquer comme ristourné » du clic droit réservés à l'administrateur ; « Imprimer » de la barre aussi (même jour, essai « Chef de projet » : « supprimer ») ; de même pour « Fonctions » (export CSV) du Rapport des heures (`sg3_feuille.js`, enveloppe de `V.tools`) et du Rapport des notes de frais (`sg3_rapport_frais.js`), dans les chapitres comme dans Administration. Imprimer = `sgtabImprimer` (page de garde : collaborateur,
  mois, notes, présentation). Copie d'avant : `subgestion3/_backup_20261125_1450_avant_notes_de_frais_epuree/`.
  **Chapitre « Archives » (24.10.2026, Paulo : « créer un menu archive, laisse-le vide pour le moment »)** : domaine `archives` en bas du menu (après
  Configuration), icône `archive` (ajoutée à `NXI`), `vide:1` = affiché à l'administrateur même sans module (`sgSide`) ; vue d'ensemble « Aucun module
  pour le moment » ; masqué aux autres profils (aucun écran permis). Pas encore dans les domaines protégés par code (à décider quand il aura des
  modules). Visuel Mac #8E8E93, Studio nocturne : carte sable. Les « Archives · … » restent pour l'instant dans Configuration.
  Même soir : **Projets ▸ Suivi & écarts (`aff-controlling`) déplacé dans Archives** (demande de Paulo) ; Projets = Mes projets, Registre, Tâches ;
  droits inchangés alors (`SG_VUE_DROIT['aff-controlling']` ; administrateur seulement depuis le 09.12.2026) ;
  le menu d'actions du projet qui l'ouvre (`go('aff-controlling')`) marche toujours.
  Puis **Projets ▸ Registre (`aff-gestion`) déplacé dans Archives « pour le moment »** (demande de Paulo) : Projets = Mes projets + Tâches ; Archives
  = Suivi & écarts, Registre. Le Registre reste le seul écran du menu qui donne la configuration d'une affaire (phases, activités, tarifs,
  séances, frais), les intervenants, les subdivisions et les modèles (barre complète dans la page) ; droits inchangés (`SG_VUE_DROIT['aff-gestion']`).
  **Contacts ▸ « Toutes les adresses » renommé « Liste des adresses »** (même soir, demande de Paulo ; `adr-liste`, menu, lien du menu de la liste de
  l'Annuaire et son infobulle) ; les autres « toutes les adresses » (CFC / propriétés d'un contact, choix des participants, navigateur du moteur) gardés.
  **Configuration allégée, tout le reste dans Archives (même soir, demandes de Paulo « déplacer dans archives »)** : Configuration = Données &
  sauvegarde, Visuel de l'app, Sauvegarde Facturation, Réunir les registres. Archives = Suivi & écarts, Registre, Controlling (ex-« Archives ·
  Controlling »), sous-menu Heures (Rapports de temps, Disponibilités, Notes de frais — dans le chapitre Notes de frais depuis le 25.11.2026 —, Rapport des notes de frais — `dom:'temps'` : collaborateurs
  toujours servis, le chapitre Archives leur est donc visible), puis les registres F de Facturation (Carnet des PV, Feuille d'heures, Rapport
  d'heures, Devis, Contrôle du coût, Projets, Collaborateurs, Heures, Import Deltaproject — « Import des heures (CSV) » depuis le 09.12.2026 —, Analyse globale ; `dom:'reglages'` : droit
  « Configuration » et code d'accès inchangés ; préfixe « Archives · » retiré des libellés). Copies d'avant :
  `subgestion3/_backup_20261024_2220_avant_archives_registres/`.
  **Chapitres provisoires « Honoraires (ancien) » et « Facturation (ancien) » rangés dans Archives (même soir, demande de Paulo ; retirés le 09.12.2026)** : sous-menus
  dépliables d'Archives (items `grp:'Honoraires (ancien)'|'Facturation (ancien)'`, `dom:'ancien'|'ancienf'`, sans `hero`) ; les domaines `ancien` et
  `ancienf` restent dans `SG_DOM` avec `menu:0` et `items:[]` (vues d'ensemble, `sgFigs`, `SG_ANC_CH` gardés) ; droits (`SG_VUE_DROIT`), code d'accès,
  bandeau `sgAncBandeau` et « Comparer et noter » (`sgAncChDe` = `sgDomDe`) inchangés. Pour les retirer définitivement : supprimer les deux
  sous-menus d'Archives, les deux domaines et le bloc 18. Copie d'avant : `subgestion3/_backup_20261024_2230_avant_anciens_archives/`.
  **Contacts ▸ Favoris (`adr-favoris`) déplacé dans Archives (25.10.2026, demande de Paulo)**, `dom:'contacts'` (droits et visuel de Contacts) ;
  Contacts = Annuaire, Liste des adresses, Listes de diffusion, Catégories ; **Recherche avancée (`adr-chercher`) aussi dans Archives** (même jour,
  `dom:'contacts'`) — le lien « Recherche avancée… » du menu de la liste de l'Annuaire l'ouvre toujours.
  **Retirés d'Archives le 15.11.2026 (Paulo, deux fois « supprimer » sur l'entrée du menu)** : « Favoris » et « Recherche avancée » ne sont plus dans le menu
  (`SG_DOM` de `sg3.js`) ; `go('adr-favoris')` mène à Contacts ▸ Listes de diffusion et `go('adr-chercher')` à l'Annuaire (reprise de session, récents, épinglés ;
  `sg3_plus.js`) ; lien « Recherche avancée… » retiré du menu de la liste de l'Annuaire ; « Mes favoris » de l'utilisateur (`favGroup`) apparaît en tête de la colonne
  des Listes de diffusion dès qu'il contient une adresse (« Ajouter aux favoris » de l'Annuaire et de la Liste des adresses reste). Écrans du moteur gardés dans
  DeltaSub.html, aucune donnée touchée. Copie d'avant : `subgestion3/_backup_20261115_1640_avant_archives_favoris/`.
  **Les quatre tuiles du Controlling recopiées dans Administration (même soir, Paulo : « déplacer dans Administration : Contrôle des heures
  d'affaires, Critères d'analyse des heures, Contrôle des frais, Critères d'analyse des frais — copier ces éléments comme éléments cliquables dans le
  menu de gauche »)** : entrées `adm-ctl-heures`, `adm-ana-heures`, `adm-ctl-frais`, `adm-ana-frais` (ordre : Contrôle des heures, Contrôle des heures
  d'affaires, Critères d'analyse des heures, Situation des heures, Contrôle des frais, Critères d'analyse des frais) ; fin de sg3_controle.js
  (`SG_ADM_CTL`) : chaque écran = liste des affaires (état, En cours d'office, recherche ; heures ou frais, à contrôler, refusées, dernière saisie ;
  de la plus récente activité à la plus ancienne ; réglages `sg3_adm_ctl`) ; clic sur une affaire → `sgcFenetre(p,{date: semaine de sa dernière
  saisie} et son auteur — staff)`, `ctlAnalyse(p,'timelog'|'projectcost')`, `ctlCostCheck(p)` (après `CTL_F.y/m/staff` = mois et auteur de la dernière
  note de frais). Relecture du code par 2 relecteurs + vérification adverse (workflow) : 4 défauts corrigés (collaborateur et mois d'ouverture,
  focus de la recherche gardé au redessin, colonne « Refusées » triée comme nombre — « ! » par CSS `.sg-admctl-ref`). Redessin sur place (`redessiner`, sans `go` : ni historique ni retour en
  haut quand une saisie arrive du bureau). Les tuiles d'origine restent dans Archives ▸ Suivi & écarts. Administrateur seulement (chapitre).
  **« Fonctions » retiré de la barre et passé au clic droit (24.10.2026 au soir, Paulo : « supprimer les Fonctions et les ajouter au clic droit »)** :
  barre = Semaine | Mois, Aujourd'hui, semaines, année ; `sgfhFonctions()` = menu ⚙ du moteur filtré (`sgfhMenuSans`) — clic droit sur une saisie
  de l'agenda : menu du moteur (son `popMenu` remplacé le temps de l'appel par `sgMenuAt`) + sous-menu « Fonctions » ; ligne du Mois : Approuver,
  Refuser, Réinitialiser, Editer, Supprimer, « Fonctions », copie ; carte du Journal : Editer + « Fonctions » ; ailleurs dans la feuille : les
  fonctions elles-mêmes. Le Contrôle des heures garde son bouton Fonctions à droite (règle CSS limitée à `.sgfh.sgc`).
  **L'ancienne feuille d'heures** (Réglages ▸ Archives · Ancienne feuille d'heures, `h-saisie-archive`, rendu d'origine du moteur) :
  **supprimée définitivement le 24.10.2026 au soir (demande de Paulo)** — vue, entrée du menu, drapeau `SGFH.redir`, enveloppe de `hsMark` et
  clavier retirés ; l'enveloppe de `go` de sg3_feuille.js ramène encore `h-saisie-archive` (session, récents) vers `h-saisie`. Aucune donnée
  propre (mêmes heures). « Archives · Feuille d'heures » marqué F (ancien registre de Facturation) est autre chose et reste. Copie du code d'avant :
  `subgestion3/_backup_20261024_1910_avant_suppression_ancienne_feuille/`.
  **Temps ▸ fenêtre « Éditer l'inscription » / « Nouvelle saisie » redessinée (24.10.2026, bloc 28, `subgestion3/sg3_inscription.js` + styles
  `.sgie-*` en fin de `sg3.css`)** — demande de Paulo « revoir le graphisme de Éditer inscription, améliorer et rendre plus intuitif ». Toujours la
  fenêtre du moteur `hsEdit` (enveloppée : `sgieHabiller(dlg)` après son ouverture) : mêmes champs, mêmes six listes, mêmes règles (affaire, groupe et
  activité obligatoires ; phase / ouvrage / commentaire selon l'affaire ; chevauchements ; période verrouillée ; phase partielle terminée ; dernière
  affaire reprise), mêmes boutons (Supprimer — à gauche, en rouge —, Annuler, OK ; « OK & continuer » et « OK & jour suivant » retirés le même jour
  à la demande). Les éléments du moteur sont
  déplacés tels quels (gestionnaires gardés) dans l'ordre de la saisie : en-tête jaune pâle (initiales, trait vertical, collaborateur, **résumé tenu à
  jour** : jour · heures · durée, puis projet › groupe › activité › phase ; « Temps de travail | Vacances » en boutons qui cochent les boutons radio
  d'origine), **1 Quand** (jour ‹ › et date, De – à, Durée), **2 Projet et activité**, **3 Phase** (phase, phase partielle, ouvrage, « Effacer »),
  **4 Détails** (commentaire — indication « obligatoire pour ce projet » —, statut) ; **« Facturable » retiré le même jour** (Paulo : « le
  collaborateur ne doit pas indiquer lui-même si elle est facturable ») : case du moteur cachée — saisie existante inchangée, nouvelle saisie facturable
  (défaut du moteur) ; à changer par le contrôle (Critères d'analyse des heures ▸ « Modifier le statut Facturable ») ; idem dans la Saisie de temps
  rapide (`sgSaisieRapide`, facturable d'office) ; au-dessus de chaque liste, le choix en cours ou
  « à choisir » en rouge et « obligatoire » selon l'affaire choisie ; en-têtes des listes masqués ; Vacances : sections 2 et 3 grisées ; inscription
  verrouillée : lecture seule. ⚠ Ne pas employer les classes du moteur (`.ph`, `.pa`…) : sections `.sgie-qd|pa|ph|dt`. DeltaSub.html seul garde la
  fenêtre d'origine.
  **Remplacée le 22.12.2026 par la fenêtre « en colonnes »** (Paulo : « proposition d'amélioration de la fenêtre heures », « 5 propositions », puis « valider par colonne » :
  proposition 4 parmi 1 Reprendre, 2 Ma journée, 3 En une phrase, 4 Colonnes, 5 Feuille du jour ; maquettes : `subgestion3/_backup_20261222_maquette_saisie/`) — même fichier
  `sg3_inscription.js` (`sgscHabiller`, classes `sgsc-*` de `sg3.css` ; les classes `sgie-*` n'existent plus). La fenêtre du moteur (`hsEdit`) reste dessous, masquée (`.sgsc-x`) :
  chaque choix clique sa ligne ou remplit son champ, donc règles, droits, envoi et conflits = le moteur ; ne jamais y récrire l'enregistrement. Bandeau : jour, de – à
  (8:45, 845, 8h45, 8.75 ; ↑ ↓ = 15 min), durée modifiable et durées usuelles ; colonnes Projet (recherche, derniers projets en tête), Activité (groupes en intertitres s'il y en a
  plusieurs), Phase (partielles sous leur phase, heures saisies / prévues, sauf profil qui ne reçoit que ses heures : `sgHeuresPartielles`), Commentaire (obligatoire signalé, derniers
  commentaires de la personne sur le projet) ; Ouvrage seulement si le projet en a. Un projet choisi reprend la dernière activité et la dernière phase de la personne sur lui ; nouvelle
  saisie sans heure donnée = à la fin de la dernière du jour, une heure (au lieu de 8 h – 12 h). Pied : ce qui manque ; boutons Supprimer, Annuler, **Enregistrer** (ex-« OK ») ;
  Entrée dans le commentaire = enregistrer. Titres : « Nouvelle saisie », « Modifier la saisie », « Saisie verrouillée, lecture seule ». Test : `test_coquille_saisie_heures`.
  **Menu Temps réduit (24.10.2026, demande de Paulo « déplacer dans le menu Réglages »)** : Temps = Feuille d'heures et Contrôle des heures ;
  Rapports de temps, Disponibilités, Situation des heures, Notes de frais et Rapport des notes de frais rangés dans Réglages, sous-menu dépliable
  « Temps » (avant les Archives ; items `grp:'Temps'`, `dom:'temps'`). `nxDomVue(v)` (sg3.js) = domaine d'origine d'un écran rangé ailleurs dans le
  menu (`it.dom`) : il sert aux droits (`sgVueOk` — sinon Réglages exigerait le droit « réglages » et les collaborateurs perdraient leurs notes de
  frais), au code d'accès (`sgDomDe`) et au visuel (`data-vdom` : visuel épuré du chapitre Temps gardé) ; le fil d'Ariane et le menu suivent
  Réglages. Copie d'avant : `subgestion3/_backup_20261024_1835_avant_menu_temps/`.
  **Chapitre « Temps » renommé « Heures » (24.10.2026, demande de Paulo)** : libellé du menu, de la vue d'ensemble, du fil d'Ariane, du sous-menu
  de Réglages et de l'en-tête de Situation des heures ; clé `temps` inchangée (`SG_DOM`, `data-vdom="temps"`, styles, droits, code d'accès).
  Libellés « Temps de l'équipe », « Temps ce mois », « Temps par mois »… (Équipe, Cockpit, fiches) gardés.
  **Chapitre « Admin » (24.10.2026, demande de Paulo « créer un nouveau chapitre admin dans le menu de gauche » ; contenu choisi : administration de
  l'app)** : domaine `admin` de `SG_DOM` juste avant Réglages (icône `wrench`) = Gestion des utilisateurs (ex-Équipe), Profils et accès, Accès
  protégé, Administration (`config`), Paramètres système, Préférences (ex-Réglages). Droits : ceux de Réglages (`sgVueOk` : `dk==='admin'` → droit
  « réglages », en plus des `SG_VUE_DROIT` propres — userAdmin, admin, sgAdmin). Code d'accès : `admin` dans `SG_ACC_DEF.doms` ; réglages déjà
  enregistrés : Admin protégé si Réglages l'est, jusqu'au premier choix (`adminVu`, comme `rhVu`). Vue d'ensemble : comptes activés,
  administrateurs, code d'accès sur ce poste (`sgFigs('admin')`). Libellés des écrans « Admin » (`lbl`, `sgIntro`) ; visuel Mac : gris foncé
  #48484A ; Studio nocturne : carte sable. Réglages garde Données & sauvegarde, Visuel de l'app, Sauvegarde Facturation, Réunir les registres, le
  sous-menu Heures, les archives et les registres Facturation. Copie d'avant : `subgestion3/_backup_20261024_1927_avant_chapitre_admin/`.
  **Chapitre « Réglages » renommé « Configuration » (24.10.2026, demande de Paulo)** : menu, vue d'ensemble, fil d'Ariane, en-têtes des écrans
  (Données & sauvegarde, Visuel de l'app, Réunir les registres), menu « ⋯ », messages « Configuration ▸ … » (sauvegarde, À traiter, contrats non
  reliés, écran « base vide » de `construire.py`), libellé du droit `reglages` dans Profils et accès (« Configuration » : chapitres Configuration et
  Admin ; la liste du serveur n'a que les clés). Clé `reglages` inchangée (`SG_DOM`, `dom-reglages`, `data-vdom`, droits, code d'accès). Gardés :
  « Réglages de facturation » (Facturation (ancien)), bouton « Réglages » de la fenêtre Contrôler, mentions du menu « Réglages » du moteur
  DeltaSub. Dans ce fichier, « Réglages ▸ … » écrit avant cette date désigne désormais « Configuration ▸ … » (sauf les écrans passés dans Admin).
  **Puis (même soir, demande de Paulo) : « Admin » renommé « Réglages »** (clé `admin` inchangée ; libellés des écrans, Profils et accès, Accès
  protégé) — donc aujourd'hui : **Réglages** = Gestion des utilisateurs, Profils et accès, Accès protégé, Administration, Paramètres système,
  Préférences ; **Configuration** = données, sauvegardes, visuel, sous-menu Heures (Rapports de temps, Disponibilités, Notes de frais, Rapport des
  notes de frais), archives, registres F. **Nouveau chapitre « Administration »** (clé `administration`, icône `gauge`, avant Réglages ; Paulo :
  « un menu administration pour l'admin qui contient l'analyse des heures, le contrôle des heures ; les collaborateurs n'auront pas accès à ces
  informations » ; choix : Contrôle des heures + Situation des heures, administrateur seulement) = Contrôle des heures (`nx-controle`, retiré du
  chapitre Heures — qui ne garde que la Feuille d'heures —, ajouté en tête par sg3_controle.js) et Situation des heures (`nx-situation`, retirée
  de Configuration ▸ Heures). Droits : `sgVueOk` refuse tout écran du domaine `administration` à qui n'est pas administrateur (avant les
  `SG_VUE_DROIT` ; `SG_VUE_DROIT['nx-controle']=sgAdmin`) — vérifié pour les profils Chef de projet et Collaborateur. Code d'accès :
  `administration` dans `SG_ACC_DEF.doms` et ajouté aux réglages déjà enregistrés jusqu'au premier choix (`administrationVu`). Barre en texte
  des écrans Heures étendue au domaine (`html:is([data-vdom="temps"],[data-vdom="administration"]) #tools …`). Vue d'ensemble : heures du
  bureau, inscriptions à contrôler et refusées du mois. Visuel Mac #7D7AFF, Studio nocturne : carte menthe. Copie d'avant :
  `subgestion3/_backup_20261024_2031_avant_menu_administration/`.
  **Équipe, Ressources humaines, Facturation et Finances glissés dans Administration (25.10.2026, demandes de Paulo « glisser équipe / ressources
  humaines / facturation dans admin », « également pour finances »)** : quatre sous-menus dépliables (`grp`) après le contrôle des heures ; chaque
  écran garde `dom:'equipe'|'rh'|'facturation'|'finances'` (droits `sgVueOk`, code d'accès `sgDomDe`, couleurs du visuel `data-vdom`) ; les quatre
  chapitres restent dans `SG_DOM` hors menu (`menu:0`, `items:[]`) pour leurs chiffres (`sgFigs`) et le code d'accès. Les droits d'origine sont
  gardés : le chef de projet voit dans Administration Équipe (Membres, Temps de l'équipe), Facturation et Finances selon ses droits, le collaborateur
  Équipe ▸ Membres ; les écrans propres au chapitre (contrôle et analyse des heures, Situation des heures) et ses chiffres restent réservés à
  l'administrateur (`sgVueOk` : `dom-…` jugé sur ses écrans avant la règle `administration`). Vue d'ensemble générique (`VIEWS['dom-'+k]`) :
  tuiles rangées par sous-menu sous un intertitre (vaut aussi pour Archives). Retour à l'accueil de Facturation (`sgFxHome`) → `dom-administration` ;
  palette ⌘K sans les chapitres hors menu et vides. Copie d'avant : `subgestion3/_backup_20261025_1504_avant_admin_regroupe/`.
  **Administration ▸ Heures (17.12.2026, Paulo : « ajouter un menu Heures … la liste des collaborateurs, actuels ou tous, les modules encadrés au-dessus, archiver les très anciens »)** : `adm-heures`, première entrée d'Administration (bloc de fin de `sg3_ecrans.js`, `SGADMH`) ; sa page = les cinq modules des heures en tuiles (Contrôle des heures, Contrôle des heures collaborateurs, Rapport des heures et Rapport des notes de frais des collaborateurs, Situation des heures — retirés du menu de gauche : `hide:1`, `parent:'adm-heures'`), puis la liste des collaborateurs Actuels · Tous · Archivés (recherche, clic = fiche). « Archiver » (collaborateur parti seulement, après confirmation) / « Désarchiver » : collection propre `sgarchive` {ID = ID du collaborateur, ARCHIVE 0|1, DATE, PAR}, jamais effacée ; `staff` n'est pas touché, les autres écrans gardent leurs listes ; administrateur seulement. Copie d'avant : `subgestion3/_backup_20261217_avant_menu_heures_admin/`.
  **Administration, état au soir du 17.12.2026 (remplace ce qui précède sur ses entrées ; `sg3_ecrans.js`, bloc de fin)** : Heures (sous-menu ouvert d'office = Collaborateurs `adm-heures`, Affaires `mg-controlling`),
  Notes de frais (`adm-frais`), Ressources humaines, Facturation, Finances. Clic sur le NOM d'un sous-menu déclaré dans `SG_GRPV` (`sg3.js`) = sa page de modules (`adm-grp-heures`), flèche = déplier / replier.
  - **Collaborateurs** et **Notes de frais** (`fabM`) : un clic choisit la ligne (aucune à l'arrivée), double-clic = contrôle des heures (`nx-ahc`, `<id>|ctlh`) ou des frais (`<id>|ctlf`) du collaborateur ; les tuiles de
    Notes de frais demandent un collaborateur choisi, sauf l'Analyse des frais. Archivage commun (`sgarchive`).
  - **Contrôle d'un collaborateur** : ce qui est approuvé quitte les listes ; boutons « Rapport des heures » / « Rapport des frais » ; frais : listes Période et Contrôle, colonnes `ahfc`, remarque sous la ligne (`o.sous` de `sgtabTableauX`).
  - **Affaires** = le Controlling du moteur, sorti de Finances : listes de critères comme les pages Heures à la place des onglets (`affaires`, `afHtml`, `afChoix`, classes `sgaf-*`) ; elles écrivent l'état du moteur (`MGT`) puis
    redessinent ; « autres critères… » = fenêtre de filtre du moteur. Les cinq chiffres portent sur l'année, tout le bureau.
  - **Rapports** des heures et des frais : annuels à l'arrivée ; heures : liste Période et barre Aujourd'hui · Imprimer · CSV ; frais : clic sur un mois de l'annuel = journal de ce mois.
  - **Retirés** : Contrôle des heures de tout le bureau (`nx-controle` → Collaborateurs), Situation des heures (`nx-situation` → Affaires), Archives ▸ Feuille d'heures (Facturation) et Journal des heures ; « Tous » et « Anciens »
    collaborateurs (onglets de la page). « Membre » s'écrit « Collaborateur » partout. Limite : un collaborateur parti ouvre le rapport d'un autre (`ch08bMyStaffs`).
  - **Quatre propositions pour Affaires** (Portefeuille, Dossier, Matrice, Chronologie) : `subgestion3/_backup_20261217_maquette_affaires/` (hors git), choix de Paulo attendu.
  **Équipe fondue dans Ressources humaines (14.12.2026, Paulo : flèche « déplacer ici »)** : Membres, Tous les membres, Anciens membres et Temps de l’équipe en tête du sous-menu Ressources humaines (droits `dom:'equipe'` inchangés).
  Projets ▸ Registre (aff-gestion) inchangé.
  **Documents et Présentation dans Faisabilité, Projet et Chantier (21.10.2026)** : tuiles « Documents » et « Présentation » dans chacun des trois
  groupes. Faisabilité : « Documents de la faisabilité » (tout le dossier Faisabilité, dépôt à sa racine) ; Chantier : « Présentation du chantier »
  (dossier Chantier ▸ Présentation) et « Documents du chantier » (dossiers Construction/… — contrôles des coûts, devis, calculs des coûts,
  soumissions —, dossier Chantier, phases 41 à 53 du dossier Projet ; dépôt dans Chantier) ; Projet garde « Documents » (tous les fichiers).
  « Présentation au client » (Faisabilité) et « Présentation client » (Projet) affichés « Présentation » (mêmes dossiers). Pages pleines :
  `SG_DOCS_PAGES` → `sgDocsModule(C,p,o)` (o : fil, dos, vide, ajout), compteurs `sgDocsCompte`, noms des tuiles `SG_TUILE_LIB`.
  **Faisabilité ▸ Parcelle & règlements ▸ « Rechercher la parcelle » = fenêtre « Recherche de parcelle » (21.10.2026, `sgFzCarteDlg`)** : choix de
  Paulo « carte intégrée » (un site externe comme geo.vd.ch ne peut pas renvoyer la parcelle cliquée à l'app) — recherche rue / adresse / n° de
  parcelle (geo.admin.ch SearchServer), carte WMS swisstopo (plan cadastral `ch.kantone.cadastralwebmap-farbe` ou orthophoto), glisser / molette /
  + −, clic → `sgFzParcelle` + géométrie (`sgFzParcelleGeom`, identify returnGeometry) surlignée, données à droite ; « Valider » (désactivé sans
  parcelle) copie n°, EGRID, commune, canton, BFS, zone fédérale, service RDPPF, coordonnées du clic, adresse et surface calculée (`sgFzAire`, si
  vide). « Voir sur geo.vd.ch » : `https://www.geo.vd.ch/?center=E,N&scale=…&wkid=2056` (hôte ajouté à `HOTES_ADMIS` de nas/nettoyer.py).
  **Faisabilité ▸ « Application des règles à la parcelle » (21.10.2026, bloc avant `VIEWS['nx-faisa']`)** : carte entre Contraintes et Conclusion
  (`sgFzVolCarte`, `sgFzVolBrancher`). Règles lues dans le texte des contraintes (`SG_FZ_RE` : distance aux limites, entre bâtiments, hauteur à la
  corniche / au faîte, niveaux, COS — fraction, décimal ou % —, IUS/CUS, IM, espaces verts %) ou saisies (`rec.REGLES`, prioritaires) ; forme de la
  parcelle `rec.PARCELLE.GEOM` (anneau extérieur LV95, identify returnGeometry ; reprise aussi depuis la fenêtre « Recherche de parcelle »).
  Calcul `sgFzVolumetrie` : aire d'implantation = cases d'une grille (≈ 260 sur le grand côté) à ≥ distance des limites, contour tracé, simplifié
  (Douglas-Peucker 1,5 case) et lissé (`sgFzInset`, `sgFzLisser`) ; surface de la fiche si elle correspond au plan (± 10 %), sinon celle du plan
  avec avertissement ; emprise max = min(COS × S, aire) ; SPd max = IUS × S ; volume enveloppe = aire × corniche (+ demi-tranche jusqu'au faîte) ;
  espaces verts min. Dessins SVG : plan des contraintes (`sgFzPlanSvg` : bande non constructible hachurée, aire d'implantation, distances, côtés,
  nord, échelle, légende), modèle 3D axonométrique orientable (`sgFzModeleSvg`, curseurs orientation / élévation, faîte en pointillé), coupe
  longitudinale / transversale par le centre (`sgFzAxeCoupe`, axe principal ; terrain : profile.json geo.admin.ch swissALTI3D, `sgFzProfil` ;
  hauteurs depuis le terrain naturel ; distances arrondies à la valeur réglementaire si l'écart vient de la grille). « Appliquer à la parcelle » :
  lit la forme, calcule, remplit la réponse des contraintes d'origine encore vides (statut « à vérifier »), garde `rec.VOLUMETRIE`. Fiche de
  faisabilité, section 5 : tableau des règles et des résultats, plan, 3D et coupe. Indicatif, à vérifier sur le règlement.
  Erreurs de reconnaissance des PDF numérisés corrigées avant la détection (`sgFzOcr` : « 6 rn », « 8 ni », « 800 ni2 » → m / m²), constatées sur un
  règlement communal numérisé de 1985 le 21.10.2026.
  **Phase des fichiers du projet (21.10.2026)** : fenêtre « Ajouter des fichiers » commune (`sgDeposerDlg`) — fichiers choisis ou glissés, **phase**
  SIA (`SG_PH_FICH` : 31, 32, 33, 41, 51, 52, 53, noms des sous-phases du projet ; « sans phase » selon la page) et **rubrique** (PV MO, Présentation
  client, Documents ; en phase 33 aussi les pièces du dossier d'enquête) → dossier « Projet/<n° nom>/<rubrique> ». Utilisée par le module Projet
  (« Ajouter » d'une rubrique : phase et rubrique pré-choisies, modifiables ; chaque phase a maintenant aussi une rubrique « Documents »), par la
  page Documents du projet (sans phase = Général), par Chantier ▸ Documents (41 à 53, sans phase = Chantier) et Chantier ▸ Présentation (41 à
  53, rubrique Présentation client ; la page liste aussi les présentations des phases 41 à 53). Faisabilité : inchangé (pas de phases).
  Phase d'un fichier déjà déposé modifiable dans le module Projet (menu de la ligne, `sgFichierPhase` : nouvel enregistrement dans le dossier de
  la phase, ancien retiré, aucun octet copié).
  **Types de documents (21.10.2026)** : `SG_TYPES_FICH` = Plans, PV (dossier « PV MO »), Présentation (« Présentation client »), Offres, Ingénieur
  civil, Ingénieurs CVSE, Géomètre, Physique du bâtiment, Autorisations, Correspondance, Photos, Autres documents (« Documents ») — sous-dossier
  de la phase. Module Projet : dans chaque phase, Plans, PV MO et Présentation client toujours affichés, les autres types dès qu'ils ont des
  fichiers ; bouton « Ajouter des fichiers » de la phase (type au choix) ; chaque fichier : menus Phase et Type (reclassement). Fenêtre
  d'ajout : champ « Type de document » (même liste ; phase 33 : + dossier d'enquête), aussi dans les pages Documents et Chantier ▸ Documents.
  **Reconnaissance du type et de la phase (21.10.2026)** : la fenêtre d'ajout (`sgDeposerDlg`) a une ligne par fichier (phase et type modifiables) ;
  `sgAnalyserFichier` propose type et phase d'après le nom (poids 3), l'extension (images → Photos sauf « plan »/échelle dans le nom ; pptx/key →
  Présentation ; dwg/dxf/ifc → Plans) et le texte des 3 premières pages d'un PDF (`sgPdfDebut`, pdf.js du cadre) : `SG_TYPE_MOTS` (PV, plans —
  échelle, façades, coupes —, offres, ingénieur civil, CVSE, géomètre, physique du bâtiment, autorisations, correspondance, photos, présentation),
  phase = numéro écrit (« phase 32 », « 4.33 »), sinon `SG_PHASE_MOTS` (enquête → 33, appel d'offres → 41, exécution → 51, séance de chantier → 52,
  réception → 53…), sinon date du document (`sgDateDans`) comparée à la feuille d'heures (`sgPhaseALaDate` : sous-phase la plus saisie dans les 45
  jours). Raison affichée sous chaque fichier ; phase hors de la page signalée. Sans phase : le type reste un sous-dossier (Général ▸ Plans,
  Chantier ▸ Photos…) quand plusieurs types sont proposés.
  **Chantier ▸ Documents (21.10.2026)** = module chantier (`sgPdomModulePage` k « chantier ») : phases 41, 51, 52, 53 avec types (comme Projet, menus
  Phase / Type), Contrôles des coûts, PV de chantier, « Autres fichiers du chantier » (dossier Chantier et fichiers Construction/…, par dossier).
  `sgPdomModuleCompte`). Une tuile ouvre le module en pleine page (arg `<id>|Projet|<rubrique>` ou `<id>|Faisabilité|<rubrique>`,
  `sgPdomModulePage` → le code dormant `sgOnglet(p,'projet'|'faisa')`, rubrique visée dépliée et surlignée `.sg-foc`) ; chips « Projet » /
  « Faisabilité » dans la barre des domaines. Le tableau de bord (`nx-projet`) reste un écran d'analyse (rien n'y est remis) ; `chantier` reste dormant.
  **Parcelle & règlements** (`nx-faisa`, arg = ID du projet, lecture `sgProjetPermis`, écriture droit « documents : dépôt ») : collection
  **`sgfaisa`** (un enregistrement par projet, ID = ID du projet : PARCELLE {ADRESSE, COMMUNE, BFS, NUMERO, EGRID, IDENTDN, SURFACE, E, N (LV95),
  ZONE, ZONE_FED, CANTON, RDPPF_ETAT, RDPPF_SERVICE}, SOURCES [{ID, TYPE geoadmin | rdppf | reglement | lien | manuel, TITRE, URL, DATE, RESUME,
  FICHIER (ID `depotfichier`), PAGES, ARTICLES, TEXTE (booléen), DONNEES}], CONTRAINTES [{ID, THEME, TITRE, REGLE, SOURCE, ARTICLE, VALEUR, REPONSE,
  STATUT a_traiter | a_verifier | conforme | non_conforme, NOTE, AUTO}], CONCLUSION, MODIFIE, PAR) + **`sgfaisatexte`** (texte extrait d'un
  règlement, ID `<projet>:<source>`, 1,5 M caractères au plus, ajoutée à `HEAVY` : chargée à la demande) — collections propres à l'app, gardées par
  les reprises. Écran : Parcelle (adresse → `SearchServer` de geo.admin.ch, puis identify `ch.kantone.cadastralwebmap-farbe` (n°, EGRID),
  `swissboundaries3d` (commune, n° OFS), `ch.swisstopo-vd.stand-oerebkataster` (état du cadastre RDPPF et **adresse du service web cantonal**),
  `ch.are.bauzonen` ; saisie manuelle de tout ; vignettes WMS `wms.geo.admin.ch` plan cadastral + orthophoto, repère rouge au centre ; lien
  « Carte fédérale »), Recherche automatique (« Tout rechercher » = geo.admin.ch → extrait RDPPF → règlements → pré-remplissage ;
  **geo.admin.ch** : identify au point sur `SG_FZ_COUCHES` — zones à bâtir, radon, classes de sols SIA 261, réservoirs aquifères, ISOS, IFP, UNESCO,
  PBC, IVS, inventaires nature, sites pollués fédéraux (OFT, OFAC, DDPS), installations électriques > 36 kV, cours d'eau, RegBL (bâtiments de la
  parcelle) — les couches raster (bruit, dangers, forêt) ne répondent pas à identify ; **extrait RDPPF** : service web OeREB 2.0 du canton
  (`getegrid/xml/?EN=`, `extract/xml/?EGRID=` ; Vaud `https://www.rdppf.vd.ch/ws/RdppfSVC.svc`, autres cantons par l'adresse lue dans la couche
  fédérale) → restrictions (thème, légende, statut, part, office, dispositions juridiques et bases légales avec liens), thèmes non concernés, zone
  d'affectation ; **Télécharger les règlements** : dialogue à cases (règlements cochés d'office) → PDF téléchargés par le relais, déposés dans
  `Faisabilité/Règlements` (dépôt du moteur), texte lu par pdf.js du cadre Facturation (`sgFzPdfTexte`, pas d'OCR), articles repérés
  (`sgFzArticles` : « Art. 12 », table des matières écartée) ; pages web (lois) gardées comme liens ; « Règlement (fichier PDF) » et « Source (lien) »
  à la main), Règlements (recherche d'un mot dans les textes → extraits par article, « + Contrainte »), Contraintes et réponses (tableau par thème
  `SG_FZ_THEMES` — zone, indice, emprise, hauteur, distances, toiture, stationnement, espaces verts, dangers, bruit, sites pollués, patrimoine,
  forêt, eaux, énergie, accès, autres — réponse et statut saisis en ligne, modification / suppression, filtre par statut ; **pré-remplissage**
  `sgFzPreRemplir` : couches fédérales, restrictions RDPPF (`SG_FZ_RDPPF_TH`), repérage par mots-clés `SG_FZ_MOTS` dans les règlements —
  `sgFzScanner` : chapitre de la zone de la parcelle d'abord (titre d'article contenant ses mots), score = titre 3 + phrases, 6 articles par thème
  dans le chapitre, 2 ailleurs (titre seulement) ; sans IA ; rien en double), Conclusion + **Fiche de faisabilité** (`sgFaisaFiche` → `sgDocOuvrir`,
  visionneuse, Imprimer → PDF : fiche de la parcelle et cartes, sources, règlements et restrictions avec extraits cités, contraintes / réponses par
  thème, potentiel et variantes (fichiers déposés), état existant (RegBL) et polluants, conclusion). **Relais internet (CORS)** : `GET /proxy?url=`
  dans `fact_backup_server.py` (clé `X-SG-Cle`) et `GET /api/proxy?url=` dans `serveur_deltasub.py` (session et réseau du bureau) ; depuis le
  09.12.2026, bloc « relais commun » identique dans les deux serveurs (règles : « Sécurité et données ») ; l'app appelle geo.admin.ch en direct
  (CORS) et tout le reste par le relais (`sgFzRelaisFetch` : `/api/proxy` si `dsEstBureau()`, sinon `/proxy` du Mac par `sgMac`) ; relais injoignable →
  message et saisie manuelle.
  `nas/nettoyer.py` : `api3.geo.admin.ch`, `wms.geo.admin.ch`, `map.geo.admin.ch`, `www.rdppf.vd.ch` admis. Serveur du NAS : écriture de
  `sgfaisa` / `sgfaisatexte` = règle du dépôt de documents (`sg_refus_ecriture`). ⚠ `fact_backup_server.py` à relancer sur le Mac Studio
  (route `/proxy`) ; conteneur du NAS à redémarrer un jour pour `/api/proxy` (sur demande). Limites : communes dont le règlement n'est pas lié
  dans l'extrait RDPPF ou pas en ligne (ajouter le PDF à la main), PDF numérisés sans texte, hôtes sans https, pas d'IA (repérage par mots-clés).
- **Page de connexion du NAS** (`LOGIN_PAGE` de `serveur_deltasub.py`) : logo Substances blanc sur noir (comme le
  démarrage de l'app), deux champs groupés « Nom d'utilisateur » / « Mot de passe » et flèche, à la manière d'Apple.
- **Déploiement NAS — sur demande seulement (20.10.2026, remplace la règle du 10.10.2026)** : Paulo : « ne pas changer dans le NAS,
  tant que je ne te demande pas de le faire, pour gagner du temps et économiser de l'énergie » — les modifications sont committées et
  poussées sur GitHub et vérifiées dans l'aperçu local ; le dépôt sur le NAS (`nas/preparer.sh`, partage `subgestion` monté — au bureau ou
  par Tailscale ; depuis le 09.12.2026 seulement par ce script : il copie aussi le serveur nettoyé `serveur_subgestion.py` et exige la liste
  locale `nas/controle_donnees.txt`) se fait quand il le demande. Si `serveur_deltasub.py` a changé, Paulo redémarre le conteneur (DSM ▸
  Container Manager ▸ Projet ▸ subgestion ▸ Action ▸ Redémarrer) ; si `docker-compose.yml` a changé, « Construire » (le script l'annonce).
  Avant de copier : `git fetch` (l'autre poste pousse aussi), vérifier que la version du NAS n'est pas plus récente (dépôt depuis un autre
  poste), et que `nettoyer.py` passe (traces, sites externes, données du bureau, gabarits PDF approuvés).
- **Refonte visuelle « atelier » essayée puis RETIRÉE le 20.10.2026 (Paulo : « revenir au visuel de base »)** : thèmes de couleur (Graphite,
  Ardoise, Encre, Sombre dans `theme.css`), fond papier, menu graphite, capitales espacées, panneaux, boutons noirs, heures par mois en points —
  faite d'après 10 références transmises par Paulo (commit 2a7c210, annulé par le commit suivant). Copie des sources de la refonte :
  `subgestion3/_backup_20261020_2234_refonte_visuelle_retiree/` ; maquettes : canevas https://claude.ai/artifact/LHj8a8Kvd35QvzTG7VqpMD.
  Le graphisme en vigueur reste celui de la charte (bleu nuit, jaune, fond blanc, filets noirs) : ne pas réappliquer la refonte sans demande.
- **Visuel de l'app : la charte ou l'une des cinq propositions de refonte, au choix (21.10.2026, À L'ESSAI ; « Mac » ajouté le 23.10.2026)** — Paulo : « ajouter le visuel
  papier et encre (la version 3), conserver la version actuelle et pouvoir passer de l'une à l'autre ; dès que j'aurai testé, je demanderai de
  passer définitivement sur la version choisie », puis le même soir « ajoute les autres versions que tu as produites ». Les quatre directions du
  canevas https://claude.ai/artifact/DsFX5SWBRTNqVZBUqefc4u : **Papier et encre** (3 : noir #0B0B0B et blanc, filets d'un pixel, libellés en
  chasse fixe et capitales, carte noire pour le chiffre clé, boutons en pilule, onglets du projet en barre noire, rouge #C8321E seul signal),
  **Brume** (1 : fond en dégradé #D6DEE5 → #C3CDD6, cartes de verre blanc à 86 % arrondies à 20 px, en-tête en verre flouté, menu graphite #15181D
  arrondi, une couleur de données — vert d'eau #17755E —, brique #B8432F, ambre #8A5A00, onglets en puces, chiffre clé en grand sur verre),
  **Signalétique** (2 : crème #F3F1EA, menu noir aux domaines en capitales, module ouvert en orange #FF4D00, en-tête = bandeau orange au titre en
  grand, tuiles béton #D5D9D9, en-tête du projet en bande béton au numéro géant, onglets en barre crème, sélection saumon #FFD9C7, angles de 2 px,
  icônes à bouts carrés et trait de 1,25 ; jamais de rouge, vert, jaune ni bleu : le signal est l'orange, texte #B83700), **Studio nocturne** (4 :
  graphite #141414 / #1C1C1C / #242424, texte #EBEBEB, carte pastel à encre noire pour le chiffre clé — rose projets, menthe temps / équipe / RH,
  lavande facturation / finances, sable autres —, onglets en puces, angles de 16 / 10 px), et depuis le 23.10.2026 **Mac** (5, Paulo : « propose-moi
  une interface inspirée du design Mac, texte, logo, typo… ajoute le visuel aux autres visuels » : police du système San Francisco (`-apple-system`,
  rien d'embarqué), fenêtre gris clair #F5F5F7, menu FLOTTANT en verre clair (marge 8 px, angles de 14 px) aux domaines à icône blanche sur carré
  arrondi de couleur comme les Réglages Système — Cockpit bleu, Affaires brun, Temps orange, Projets cyan, Contacts gris, Équipe indigo, RH sarcelle,
  Facturation vert, Finances violet, Bibliothèque rose, Réglages gris (`--v-dk` par `data-tg`, `--v-dom` par `data-vdom` pour les tuiles et les
  chiffres) —, module ouvert en bleu système #007AFF, logo = sigle en icône d'app (carré arrondi graphite, carré jaune) + nom, historique dans une
  capsule, titres en gras, cartes blanches arrondies à 12 px à ombre fine, onglets du projet et `.seg` en contrôle segmenté, listes du moteur à
  lignes alternées et sélection bleue, menus en verre à survol bleu, palette ⌘K façon Spotlight, boutons du Mac (blanc à ombre fine / bleu /
  texte rouge), champs à anneau bleu, étiquettes en capsules teintées (vert en cours, orange en attente, gris terminé, rouge urgent), couleurs du
  système pour les états (`--s-vert`, `--s-orange` retrouvent leur sens), heures par mois en barres arrondies, initiales en pastilles grises comme
  Contacts ; icônes `SG_NXI_MAC` d'après les symboles du Mac — roue dentée des Réglages, carré à flèche du partage…). Polices (non installées, aucune embarquée) : Geist /
  Geist Mono, Inter, Archivo / JetBrains Mono, Inter / IBM Plex Mono si elles sont sur le poste, sinon Helvetica Neue, la police du système et
  Menlo. **Le visuel de la charte reste le défaut et n'a pas changé** (styles calculés comparés avec la copie d'avant : identiques).
  Choix par poste (navigateur) : `localStorage` `sg3_visuel` = `charte` (défaut) | `papier` | `brume` | `signaletique` | `nocturne` | `mac` — Réglages ▸
  **Visuel de l'app** (`nx-visuel`, ouvert à tous les profils, aperçu de chaque visuel), bouton du pied de menu (`#sg-visuel` → liste des visuels,
  `sgVisuelMenu`), ⌘K « Visuel : … ». Mécanisme : attribut `data-visuel="<visuel>"` sur `<html>` de la coquille ET du cadre Facturation, posé avant
  le premier affichage par `VISUEL_SCRIPT` (`subgestion3/construire.py`, liste `VISUELS`) ; `data-vdom` = domaine de l'écran (`NX_VIEW[v].d.k`,
  enveloppe de `go`). Feuilles, toutes limitées à l'attribut : `subgestion3/visuels_jetons.css` (jetons `--p-*` de chaque visuel : encre, gris,
  signal, voile, ombres, `--p-page`, `--p-pill`, `--p-tt` casse des libellés, `--p-lsk` facteur d'espacement des capitales, `--p-font` / `--p-mono` /
  `--p-lblf` polices du texte, des codes et des libellés, `--p-okt` ; `--v-*` couleurs propres ; injectée dans la coquille ET le cadre),
  `subgestion3/visuels.css` (base commune de la coquille et du moteur, ex-visuel_papier.css), `subgestion3/visuels_variantes.css` (traits de
  Brume, Signalétique, Studio nocturne, Mac), `subgestion3/fx_visuels.css` (cadre Facturation : base + traits propres). Les variables de la charte
  (`--s-noir`, `--s-nuit`, `--s-jaune`…) y pointent sur les jetons ; chasse fixe par `--s-font` (sg3.css impose `--s-font` à tous les éléments avec
  !important) ; couleurs écrites dans le code (#003346, #FFF266, #98C21F, #27AE60…) reprises par sélecteurs d'attribut `style`. **Studio nocturne
  = page inversée** : `filter:invert(.92) hue-rotate(180deg)` sur `<html>` de la coquille (cadre Facturation compris) — blanc → #141414, noir →
  #EBEBEB — ; ses jetons sont donc écrits AVANT inversion ; images, `canvas`, cadres de lecture, aperçus « PDF fidèle » (`.offre-page`), aperçus de
  Réglages (`.sg-vis-apercu`), étiquettes « échu / payé » et carte pastel soustraits à l'inversion (`--v-contre` = `hue-rotate(180deg) invert(1)
  contrast(1.1905)`, à peine plus sombre que l'original). PDF et impressions jamais touchés. `subgestion3/sg3_visuel.js` (bloc 22, concaténé après
  sg3_plus.js) : `SG_VISUELS`, `sgVisuel`, `sgVisuelAppliquer(v,redessiner)`, `sgVisuelMenu`, `sgVisuelCadre` (enveloppe de `fxEnsure`),
  `sgVisuelDomaine`, icônes `SG_NXI_PAPIER` (aussi pour Signalétique), `SG_NXI_BRUME`, `SG_NXI_NOCTURNE`, `SG_NXI_MAC` ↔ `SG_NXI_CHARTE` (copie de `NXI`),
  commandes de la palette (enveloppe de `nxPalIndex`), aperçus `sgVisuelApercu(k)`. Contrôles faits : balayage des 109 écrans dans chaque visuel
  (sans erreur), contraste texte / fond mesuré sur 16 écrans. Copies d'avant : `subgestion3/_backup_20261021_1856_avant_visuel_papier/`,
  `subgestion3/_backup_20261021_2000_avant_quatre_visuels/`, `subgestion3/_backup_20261023_2300_avant_visuel_mac/` (+ `SUBGestion3_backup_…` des mêmes heures). **Passer définitivement** (sur demande de
  Paulo seulement) : garder la charte = supprimer les quatre feuilles, `sg3_visuel.js`, `VISUEL_SCRIPT` et les deux `<style>` de `construire.py` ;
  garder une proposition = la mettre par défaut (`sgVisuel`, `VISUEL_SCRIPT`), puis retirer les autres blocs et le choix (ou fondre ses règles dans
  sg3.css / fx_theme.css).
- **Contacts ▸ Annuaire = tableau dépliant (24.12.2026, bloc 70, `subgestion3/sg3_annuaire_liste.js`, concaténé en dernier ; Paulo : « 5 propositions de réorganisation de la
  fenêtre, avec une version comme pour liste des projets », puis « activer le tableau dépliant pour l'annuaire » ; maquettes 1 Liste et fiche, 2 Tableau dépliant, 3 Par métier,
  4 Par projet, 5 Recherche d'abord : `subgestion3/_backup_20261223_maquette_annuaire/`)** — REMPLACE la fiche pleine page et sa liste escamotable (paragraphe suivant, gardé pour
  mémoire). Mêmes gestes et mêmes classes `sgld-*` que la Liste des affaires ; propres à l'écran : `sgal-*`. Bandeau : les nombres (Tous, Sociétés, Personnes, Autres) SONT les
  filtres, recherche à droite (nom, personne, métier, CFC, localité, téléphone). Onglets Tous · Maîtres de l'ouvrage · Entreprises · Mandataires · À compléter (ni téléphone ni
  courriel) ; Trier Nom | Dernier projet ; lettres A–Z. Colonnes : catalogue `annuaire` (bloc 57), courriel retiré de Standard sous 900 px. Un clic déplie la fiche sous la ligne
  (appeler, écrire, coordonnées, personnes, projets, soumissions, catégories, notes ; une partie vide devient « Ajouter … »), un second la referme ; double-clic = modifier ; clic
  droit ; / , ⌥↑ ⌥↓, Échap. `nx-contact` (⌘K, favoris, intervenants) mène ici, contact déplié (`go` de `sg3_plus.js`) ; le contact déplié est le paramètre de l'écran, sans entrée
  d'historique. Export CSV complet inchangé. `sg3_annuaire.js` ne garde que les données, les parties de la fiche, les menus et les actions (`sgaClic(e, o)`). Fait sans test automatique
  propre, poussé sans relancer la suite (demande de Paulo).
- **Annuaire = fiche pleine page + liste escamotable (proposition D, choisie par Paulo le 21.10.2026 ; `subgestion3/sg3_annuaire.js`, bloc 23,
  styles `.sga-*` en fin de `sg3.css`)** — Paulo : « fais-moi d'autres propositions d'organisation pour que l'utilisation soit simple et efficace »,
  six options maquettées (A liste + fiche, B tableau → fiche, C tableau qui se replie, D fiche + liste escamotable, E recherche d'abord, F tableau +
  aperçu ; maquette `proposition_annuaire.js` dans le scratchpad de la session), puis « applique la proposition D ». Contacts ▸ Annuaire
  (`adr-entites`) ET Fiche contact (`nx-contact`, ⌘K, intervenants…) affichent le même écran (`sgaRendre`) : barre du haut (« Contacts » = liste,
  touche /, ‹ › et ⌥↑ ⌥↓ = contact précédent / suivant de la liste filtrée, « n sur N · filtre », « Nouveau contact ▾ ») ; fiche au graphisme du
  tableau de bord du projet — en-tête jaune pâle, grand monogramme (`sgaMono`), type, localité, société de rattachement, IDE, « dans l'annuaire
  depuis », rôles d'intervenant, CFC, dernier projet ; actions en tuiles à icône (Appeler `tel:`, Courriel, Carte map.search.ch, Favori = épingle du
  menu, Modifier, Plus) ; onglets Vue d'ensemble (tuiles, Coordonnées, Personnes, Notes, Projets), Adresses (une carte par adresse et ses actions),
  Personnes (rattachées : CONTACTRELATION_ID = l'entité), Projets (intervenant par ses adresses ou par ses personnes, « par … »), Catégories (retirer,
  ajouter), Notes (nouvelle, modifier, supprimer), Soumissions (`projecttenderer`) ; onglet mémorisé `sg3_annu_onglet`, onglets vides masqués.
  Liste par-dessus la fiche (`sgaTiroir`, voile, Échap) : recherche (nom, localité, CFC, courriel, fonction, personnes rattachées), tuiles Tous /
  Sociétés / Personnes / Autres avec nombres, rôle (Maître d'ouvrage, Entreprise, Architecte, Direction des travaux), regroupement par lettre, index
  A–Z, ↑ ↓ Entrée ; clic droit = menu de l'entité. Menus `sgaMenu` (sections, icônes, rouge pour supprimer) : « Nouveau contact » (Société, Personne,
  Famille, Communauté, Association), « Plus » (Coordonnées : nouvelle adresse, rattacher, coordonnées bancaires, copier l'adresse ; Classer : Mes
  favoris, liste de diffusion, catégories ; Afficher : CFC, propriétés, projets — fenêtres `ownerInfo` ; Imprimer la fiche → visionneuse ; Masquer /
  réafficher ; Supprimer), menu de la liste (entités masquées, export CSV `sgaCsv`, toutes les adresses, recherche avancée). Mêmes fonctions et
  mêmes droits que l'écran d'origine (`ch08aCan` contactNew / contactEdit / contactDelete / contactExport + profil « contacts : écriture »).
  Clavier sur `window` en capture (avant les raccourcis de document : « / » n'ouvre pas la palette ici). État `SGA` : contact `sg3_annu_id`, filtres
  `sg3_annu_type` / `sg3_annu_role`. L'écran d'origine reste dans DeltaSub.html (seul) ; l'ancien `VIEWS['nx-contact']` de sg3.js est remplacé.
  Copie d'avant : `subgestion3/_backup_20261021_2133_avant_annuaire_D/`, `SUBGestion3_backup_20261021_2133_avant_annuaire_D.html`.
  **Fiche sans onglets (15.11.2026, Paulo, capture annotée de la ligne « Vue d'ensemble · Adresses · Personnes · Projets · Catégories · Notes » : « supprimer »)** :
  `sgaPage` (sg3_annuaire.js) — une seule page avec tout le contenu des anciens onglets : chiffres, puis à gauche « Coordonnées » (une adresse) ou « Adresses n »
  (toutes, l'une sous l'autre, chacune avec sa barre en texte Modifier · Copier · Mes favoris · Liste… et Supprimer à droite ; « Nouvelle adresse » et « Rattacher… »
  dans le titre) et « Catégories » (× pour retirer, « Ajouter… »), à droite « Personnes » (toutes) et « Notes » (toutes, modifier / supprimer, « Nouvelle note »),
  dessous « Projets » (tous) et « Soumissions ». Un chiffre cliquable descend à sa partie (`data-sga-sec`, actions `o_*`) ; `sgaOnglet` reste défini (soumissions),
  `sg3_annu_onglet` n'est plus lu. Copie d'avant : `subgestion3/_backup_20261115_2123_avant_annuaire_sans_onglets/`.
  **Actions de la fiche sous les chiffres (même soir, capture annotée des tuiles Appeler … Plus du bandeau, flèche vers le dessous des chiffres : « déplacer »)** :
  `sgaActions(o,c0)` — barre en texte entre les chiffres et les parties (Appeler, Courriel, Carte, Favori, Modifier ; « Fonctions ▾ » à droite = l'ancien « Plus »,
  même menu `sgaSections`) ; mêmes règles (Appeler / Courriel / Carte grisés sans numéro, courriel ou adresse ; Favori souligné et étoile pleine quand la fiche est
  épinglée) ; le bandeau ne garde que le monogramme, le nom et ses informations. Copie d'avant : `subgestion3/_backup_20261115_2129_avant_annuaire_actions/`.
  **Ajouter des contacts à une entité (même soir, Paulo, titre de la carte Personnes sélectionné : « ajouter une option pour ajouter des contacts »)** : dans le
  titre de la carte « Personnes », « Nouvelle personne » (fenêtre du moteur `editOwner(null,1)`, puis son adresse `editContact(null,personne,entité)` : rattachée à
  l'entité — CONTACTRELATION_ID —, adresse de l'entité proposée ; la fiche de l'entité reste ouverte et la personne s'ajoute à la liste) et « Rattacher… »
  (personne ou entité existante, `sgaRattacher`), avec le droit « nouveau contact » ; « Rattacher… » n'est plus dans le titre « Coordonnées » quand la carte
  Personnes est affichée. Vérifié : 22 → 23 personnes, rattachement relu dans la base (essai retiré ensuite).
- **Contacts ▸ Listes de diffusion et Catégories au graphisme de l'app (25.10.2026, bloc 29, `subgestion3/sg3_contacts.js` + styles `.sgd-*` en
  fin de `sg3.css`)** — demandes de Paulo « améliorer la liste de diffusion pour avoir le même graphisme que le reste de l'app », « modifier catégorie
  pour avoir le même graphisme que le reste de l'app ». `VIEWS['adr-groupes']` et `VIEWS['adr-props']` remplacés (page commune `sgdPage`) :
  colonne épurée de 300 px comme les pages Heures (pastille d'initiales, nom, nombre d'adresses ; listes rangées « Toutes les adresses », « Listes
  intelligentes », « Listes statiques » — « Mes favoris » a son écran, Archives ▸ Favoris — ; catégories rangées par groupe de propriétés), bandeau
  jaune pâle de la Feuille d'heures (`sgfh-tete` : monogramme, filet, type ou groupe, nom en grand ; critères d'une liste intelligente en clair,
  `sgdCriteres` ; boutons Nouvelle liste ▾, Modifier la liste, Supprimer la liste), chiffres sans icônes (Adresses, Sociétés, Personnes, Avec
  courriel + jauge, Sans courriel), puis la liste d'adresses du moteur `adrList` inchangée (Modifier, Prévisualisation, Fonctions, recherche,
  sélection multiple, détail de l'adresse) habillée : barre en texte, tableau à filet noir, onglets du détail soulignés. Barre `#nx-sub` masquée
  sur ces pages (`html:has(#main .sgd)`). Choix gardé : `sg3_dif_sel`, `sg3_cat_sel`. Fonctions et données inchangées (création, modification,
  suppression d'une liste comme le moteur ; les adresses ne sont jamais supprimées) ; le bouton « Retirer la propriété des adresses sélectionnées »
  des Catégories du moteur, qui ne faisait rien, n'est pas repris (retrait : détail de l'adresse ▸ Propriétés). DeltaSub.html seul garde les
  écrans d'origine. Copie d'avant : `subgestion3/_backup_20261025_1504_avant_admin_regroupe/` (sg3.css, construire.py).
  **Droits des boutons des listes (même soir, relecture)** : Nouvelle / Modifier la liste = `contactGroupNew`, Supprimer la liste = `contactGroupDelete`
  (gardes CH08B du moteur, via `sgaPeut` : + profil « contacts : écriture ») ; sans « Modifier l'adresse » (`contactEdit`), le double-clic de la liste du
  moteur (et « Ouvrir » du clic droit) est bloqué et les boutons d'écriture du détail masqués (`.sgd-lecture`).
- **Contacts ▸ Liste des adresses = présentation de Projets ▸ Mes projets (25.10.2026, Paulo : « modifier la liste des adresses pour correspondre au
  graphisme de Mes projets » ; fin de `sg3_contacts.js`, styles `.sgl-*`)** : `VIEWS['adr-liste']` remplacé — barre de Mes projets (`.sg-mesp-bar` :
  Toutes · Sociétés · Personnes · Autres, recherche nom / adresse / localité / courriel / téléphone / CFC / catégories, nombre ; `sg3_adrl_type`,
  `sg3_adrl_q`), tableau `.nx-tbl.sg-mesp.sgl-t` (Nom + catégories en étiquettes, Type, Appartient à, Adresse + type d'adresse, Localité, Téléphone,
  Courriel, CFC ; tri commun des tableaux ; adresses masquées exclues) ; un clic = fiche du contact (`nx-contact`, après 250 ms et pas si du texte est
  sélectionné : on peut sélectionner un courriel ou un numéro ; adresse sans contact : Modifier l'adresse) ; retour depuis la fiche à la même position,
  dernière adresse ouverte surlignée (`SGL`). Fonctions de l'écran d'origine : Imprimer ▾ (liste, par CFC), Courriel …, Exporter CSV (colonnes de la
  présentation « Tous » du moteur + type et catégories) — sur les adresses affichées, dans l'ordre affiché — ; clic droit sur une adresse : fiche,
  Modifier l'adresse, favoris, liste de diffusion, catégories, courriel, copier l'adresse / le courriel / le téléphone, copie de la ligne et du tableau.
  Mêmes droits (`contactEdit` ; « Fonctions » = `contactNew` ou `contactExport` ; écritures = profil « contacts : écriture » ; sans « Fonctions » : ni
  courriel, ni CSV, ni copie du tableau). Redessin (autre poste) : défilement, focus et curseur de la recherche gardés. Tri des tableaux : un tableau
  `.sg-sanstot` ne reconnaît les totaux que par `tr.tot` (une adresse « Total … » restait en fin de liste). La liste du moteur (sélection multiple,
  présentations, détail) reste dans Listes de diffusion ▸ Toutes les adresses. **Serveur du NAS** (`serveur_deltasub.py`) : `contactgroup_contact`
  ajouté à `SG_T_CONTACTS` (un chef de projet ne pouvait pas ajouter une adresse aux favoris ou à une liste : 403) — à redéployer sur demande
  (redémarrer le conteneur). Relecture par 2 relecteurs + vérification adverse (workflow) : 8 défauts confirmés, tous corrigés. Copie d'avant :
  `subgestion3/_backup_20261025_1724_avant_liste_adresses/`.
- **Bibliothèque ▸ Documents Substances (25.10.2026, bloc 30, `subgestion3/sg3_docsub.js`, concaténé en dernier par `construire.py` ; banc
  d'essai `subgestion3/docsub_banc/`)** — demande de Paulo : « tous les documents de la bibliothèque, reproduire tous les documents types avec la
  mise en forme de contrat et facture que j'ai créée moi-même avec l'entête, le pied de page etc. […] avec le texte identique pour le moment »,
  « dans un seul endroit qu'il faut nommer Documents Substances ». Fait par une chaîne de 6 agents (mise en page de base, graphiste, relecture et
  application précise, contrôle complet, déploiement, vérification que rien n'a changé), épreuves validées par Paulo à chaque étape.
  **Moteur** `async sgDsPdf(R, rep, o)` → octets d'un vrai PDF (pdf-lib, comme `offrePDFBytes` / `generateInvoicePDF`) : fonction PURE, aucune
  variable extérieure (recréée par `toString()` dans le domaine du cadre Facturation, sinon pdf-lib refuse les tableaux d'un autre domaine) ;
  `R` = {PDFLib, fontkit, polices {light, regular, bold, lightItalic}, gabarits {offre, facture}, styles}, `rep` = `report` d'un document type
  (`modeledocument`), `o` = {titre, date, jeu, type, description}. **Partie A, papier** (identique au pixel à une page courante de contrat) :
  en-tête TITRE (Bold 7,5 pt capitales, x 28.4, base 805.6), trait 0,25 (y 802.1), « CULLY - 25 OCTOBRE 2026 » (Light 7,5 gris 0.4, base 791.6) ;
  pied du contrat (3 colonnes, bases 42.0 / 28.0) ; « n | total » (pw − 87.6 / pw − 82.2, trait vertical pw − 84.6) ; logo vertical de `FA_TMPL`
  (`LOGO_BB` 541 / 83.5 → 568.5 / 236) NOIR en 1re page, GRIS ensuite ; paysage calé sur la page 10 du contrat (annexe 2). Gabarits nettoyés en
  mémoire avant `embedPage` (seules les formes du logo et du pied) : aucun texte caché d'un autre document. Signes absents des polices Light / Bold
  (« | _ @ " ² º · ») pris en Akkurat Regular (décision de Paulo, 25.10.2026), espace insécable → espace. **Partie B, contenu** (système graphique
  du graphiste : module vertical de 5 mm, titres « n° | TITRE » des contrats, tableaux 7,5 pt en portrait / 7 pt en paysage avec 3 lignes vides et
  cadres de total, bloc destinataire de la facture à x 368.6, pagination sans débordement ni titre orphelin, en-tête de colonnes répété) : toutes
  les bandes (GridBand, TableBand, WrappingTextBand, TextBand, LineBand, PageBreakBand), sections dans leur format. Champs = repères
  « ‹ libellé › » en italique gris (dictionnaire `SG_DS_CHAMPS`, 350 couples nom / format) ; remplis : titre, date du jour, numéros de page.
  **Texte identique** = exactement les textes fixes que l'impression actuelle du moteur (`svDpHTML`) montrerait : titre de colonne personnalisé vide →
  nom de la colonne (« Monnaie ») ; cellules en surnombre des grilles selon la place que le moteur leur laisse ; repère trop long → libellé abrégé
  (« ‹ Mon. › »), jamais un texte qui ressemble à une donnée ; sections masquées non imprimées ; textes non français des modèles gardés tels quels
  (« Gewinnspanne », « Dispendio fatturabile », « inkl. MWST », « Text »…). Écarts voulus (décisions du 25.10.2026) : rangées « Total… » gardées
  (le moteur ne les imprime pas à vide) ; devis général du jeu 2 (gabarit « A4 Landscape 2 » absent du modèle) en paysage comme au jeu 1.
  **Écran** `nx-docsub` « Documents Substances » : première entrée et tuile principale (« hero ») de Bibliothèque (choix confirmé par Paulo ;
  « Documents types » reste, inchangé), ⌘K, droits = ceux de `tpl-documents` (`nxCan`) ; documents types (`modeledocument`, langue fr ou vide,
  comme `tpl-documents`) par famille (`SGDS_REGLES`, début du type : 15 familles), recherche, jeux 0 Général / 1 Affaires / 2 SUBSTANCES, bandeau,
  chiffres (pages, format, champs, tableaux, taille), aperçu des pages, Ouvrir (`sgVisionneuse`), Télécharger, Imprimer ; ↑ ↓ Entrée / ; réglages
  `sg3_docsub_sel` / `sg3_docsub_jeu` ; styles `<style id="sg-docsub-css">`, classes `sgds-*`. Ressources du cadre (`fxEnsure` : `w.PDFLib`,
  `w.fontkit`, `AKKU_*`, `OFFRE_TMPL`, `FA_TMPL`), cache mémoire par jour. Aperçu par pdf.js du cadre : `getDocument({…, ownerDocument:document})`
  (sinon polices chargées dans le cadre → carrés) et `render({…, intent:'print'})` (sinon `requestAnimationFrame` du cadre masqué → ~10 s par page),
  puis `pdf.destroy()`. Aucune écriture de données. **Vérifié le 25.10.2026** : 163 documents types de la base de test (164 dans l'app : un modèle
  allemand converti par « Français seulement »), 282 pages, 0 erreur ; texte identique au moteur 163/163 ; papier juste sur toutes les pages ;
  aucun chevauchement ni texte hors zone ; tous les filets à 0,25 pt ; seules les polices Akkurat ; aucun texte caché ni métadonnée indiscrète ;
  PDF de l'app identiques à l'octet à ceux du banc (horloge figée), aussi après `nas/nettoyer.py` ; ancienne et nouvelle version comparées : seuls
  ajouts `sgDsPdf`, `SGDS`, la vue `nx-docsub` et la tuile de Bibliothèque ; PDF des contrats et factures identiques à l'octet ; aucun enregistrement
  de la base modifié. **Banc** : `python3 -I subgestion3/docsub_banc/preparer.py <atelier hors du dépôt> <export_base.json.gz>` puis
  `<atelier>/harness/rendre.sh tous <sortie> --texte` (Chrome sans fenêtre, ~50 s pour tout ; mode d'emploi `harness/LISEZMOI.md`). ⚠ Si
  `OFFRE_TMPL` ou `FA_TMPL` changent dans Facturation.html, revérifier le papier (logo et pied repris des gabarits). Non traités (question posée
  à Paulo) : les ~350 formulaires d'impression des autres rubriques de Bibliothèque (collection `modele`). Copie d'avant :
  `subgestion3/_backup_20261025_1745_avant_documents_substances/`, `SUBGestion3_backup_20261025_1745_avant_documents_substances.html`.
  **Au graphisme des autres documents de l'app (29.11.2026, Paulo, sur « Affaires - Phases » : « corrige et adapte l'ensemble des documents comme les autres
  documents pour devis, et autres » ; à ses questions : « Oui, comme les autres » pour une page de garde, « Noir, comme les autres » pour les montants)** —
  `sgDsPdf` partie B (`sg3_docsub.js`), donc les 163 documents types ET les impressions avec données du bloc 31 (lettres et documents du contrôle des coûts encore
  dessinés par lui, appels d'offres, document des estimations, formulaires de la Bibliothèque, documents de la coquille). Grille du pied (`SYS.grille`) : numéros
  (N°, CFC, chapitres « n | TITRE ») dans la marge à x 85.04, textes, grilles et tableaux dès x 125.72, valeurs des grilles libellé / valeur (libellé `textBold` /
  `smallBold`) à x 222.98, bord droit sur la barre du numéro de page (largeur − 84.6), portrait et paysage ; colonnes fixes des modèles réduites dans la proportion
  de la page (`G.k`, colonnes de 15 mm et moins gardées) ; retrait d'une bande compté depuis la bande la moins décalée de sa section (`G.mlMin`), 20 mm et plus →
  x 222.98 ; marge droite d'un texte réduite sans descendre sous la largeur voulue par le modèle ; adresse toujours à x 368.6. Tableaux « Bleu nuit » (`SYS.nuit`,
  mesures du livret du devis général) : titres Regular 8 blancs sur une bande bleu nuit (passés à la ligne, corps réduit jusqu'à 6 pt, sinon « en escalier »),
  rangées de 15 pt en Light 8 (emphase en Bold), filet gris 0,5 pt, total sur une bande bleu nuit (Bold blanc), 1re colonne « N° / CFC / Position » dans la marge
  (`NUM_COL`), texte trop long qui déborde sur les cellules vides suivantes ; 3 lignes vides et « Total… » des propriétés pour un document type. Montants en noir
  (plus de rouge `C.R`, aussi dans le tableau comparatif du bloc 42). Page de garde des listes et rapports (`gardeListe`, types `LISTE_GARDE` ; jamais pour une
  lettre, une pièce signée, un contrat, un bon, un PV) = `gardeEdito` : titre du document en grand ; dessous, ce qui le suit dans la grille de titre et les autres
  cellules de celle-ci (période, année, mois de référence… ; la date seule, déjà dans l'en-tête, non) ; rubriques = grilles libellé / valeur qui précèdent le
  premier tableau de la première section (libellé vide = suite de la rubrique au-dessus ; valeur posée dans un bloc de texte à part reprise ; repères en italique
  gris, `r.ms`) ; numéro de l'affaire en grand pour un exemplaire avec données ; page comptée sans numéro, logo noir ; trop de rubriques → version serrée
  (`DENS`) ; modèle qui a sa propre page de garde non réductible à des rubriques (devis général) : pas de seconde page de garde. Vérifié au banc : 163 documents,
  0 erreur, 377 pages (282 avant), 8 alertes (18 avant), texte identique (seule la date en double de la grille de titre disparaît) ; essayé avec les données de
  99TST (document d'une estimation : page de garde et 12 pages de tableaux) ; balayage des écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant :
  `subgestion3/_backup_20261129_2055_avant_documents_substances_graphisme/`, `SUBGestion3_backup_20261129_2055_avant_documents_substances_graphisme.html`.
- **Impressions au papier des contrats (30.10.2026, bloc 31, `subgestion3/sg3_impressions.js`, concaténé après `sg3_docsub.js`)** — demande de
  Paulo : « lors de l'impression du document conserver les couleurs des contrats, etc., de l'ensemble des écritures » ; choix « Papier des contrats
  partout » : tout document imprimé depuis l'app sort avec les données réelles, au graphisme des contrats (en-tête, pied, logo noir puis gris, noir des
  contrats, gris de l'en-tête, rouge pour les montants), sans les anciens fonds de page ni images des modèles ; fait par étapes, avec épreuves.
  **Étape 1 (faite, épreuves validées par Paulo le 30.10.2026, « Tous les montants » en rouge)** : documents faits d'un modèle .dpdoc.
  `svDpHTML` enveloppé (repère `/*sgimp:<id>*/` dans la feuille de style ; rep, jobs, o gardés dans `SGIMP.memo`, 40 derniers) ; `sgImpPreparer`
  met en forme dans l'app toutes les valeurs (svFmtVal, cellules comme svDpCell, colonnes svDpCols, styles de rangée du modèle) et `sgDsPdf`
  (bloc 30, option `o.jobs`) dessine le PDF : champs remplis (vides = rien), tableaux de données au pas 5 mm / 4 mm (filet sous chaque ligne,
  « tt » encadré, Regular selon le style de rangée, nombres sans alignement donné à droite, un mot jamais coupé à la lettre : corps réduit à 6,5 pt
  puis gouttières), montants non nuls (deux décimales, colonnes de nombres ou alignées à droite, valeurs des champs) en rouge #E2001A Regular (en noir depuis le 29.11.2026, voir Documents Substances) ;
  en-tête TITRE / « <n°> - <affaire> » / « CULLY - date » ; un exemplaire par job (lettres) : logo noir sur sa 1re page, numérotation propre ;
  signature enregistrée dessinée, images fixes des modèles jamais. `ch03bView` montre ce PDF (cadre sans `sandbox`, zoom masqué ; Imprimer,
  PDF, Partager, « Modifier les textes… » inchangés) ; `ch03aApi('/api/pdf')` rend ce PDF pour tout HTML repéré (Sauvegarder et ouvrir,
  Enregistrer sous forme de fichier PDF, aperçu, Partager, Joindre) et annonce toujours un moteur PDF (les autres HTML demandent encore le
  serveur de sauvegarde) ; `svDpPrint` / `svbDpPrint` ouvrent la visionneuse ; `mgPrint` (rapports Management et Planification RH, 1re section,
  jeu 0) remplacé : mêmes valeurs, rangées mgSt → styles du papier. Couvre contrôle des coûts (14 types), devis général, appels d'offres, honoraires
  et facturation du moteur, rapports Management. Vérifié : 164 documents types identiques à l'octet (Documents Substances inchangés). Inventaire
  de toutes les impressions (familles A à E, ~150 documents) : atelier de la session, `inventaire_impressions.md`.
  **Étape 2 (faite, épreuves validées le 30.10.2026)** : impressions HTML écrites à la main (famille B : séances, rapports d'heures et de
  frais d'affaire du Controlling, disponibilités, descriptifs d'appel d'offres, listes de secours…), qui arrivent toutes dans `ch03bView` par la
  fausse fenêtre `ch03bWin`. `sgImpVueHtml` affiche le HTML comme avant, le LIT au chargement tel que le navigateur l'a mis en page (styles
  calculés : `sgImpLire`) puis le redessine par `sgDsPdf` (`sgImpSynthese` : modèle .dpdoc synthétique + exemplaire) : h1/h2 → titres de
  chapitre, tableau sans rangée de titres (≤ 3 colonnes) et `display:grid` → grille libellé / valeur, tableaux → tableaux de données (rangée en
  gras + filet haut, ou classe « tot » → total encadré ; largeurs d'après le contenu ; 9 colonnes ou plus de 110 signes → paysage), rangées
  `flex` → grille (≥ 11 pt : titre), paragraphes ; valeurs en champs (montants en rouge). `SGIMP.parHtml` : le HTML d'origine reste la source
  du bouton PDF. Pas convertis : `tplpage` (étape 3), SVG / canevas (QR-facture, graphiques), documents sans titre ni tableau. Heures jamais en
  rouge (`SGIMP_HEURES` : colonnes Durée, Heures, Temps, Quantité ; nombre suivi de « h »). `sgDsPdf` (exemplaires) : chaque colonne reçoit au
  moins la largeur de son plus long mot, prise sur les colonnes qui ont de la place.
  **Étape 3 (faite, épreuves validées le 30.10.2026)** : formulaires de la Bibliothèque (`tplPrint`, collection `modele` : rapports de temps,
  notes de frais, listes d'adresses, intervenants, tâches, anciens documents…). `tplPrint` remplacé : document refait à partir de ses données
  et du formulaire choisi (`tplFind` inchangé) — titre → en-tête et titre de chapitre, date du document → en-tête, textes fixes et champs
  (`tplFieldValue`) dans l'ordre de lecture, seulement les lignes qui tiennent dans la hauteur de leur case (« Solde\n\n\nd » → « Solde »),
  ceux d'une même ligne en grille aux largeurs des cases ; tableau principal `o.cols` / `o.rows` (_bold → gras, _bold + _line → total
  encadré) et tableaux secondaires à leur place ; texte coulant (`o.flow`) ; page de garde (`o.cover`) en tête puis saut de page ; numéro
  de page, titre et date du formulaire laissés au papier ; fonds, traits, images jamais ; orientation de la 1re page du formulaire. Les
  rapports de temps (catégorie `timeTemplates`) n'ont aucun rouge. Ancien rendu gardé : page QR jointe (`o.extra`), formulaire introuvable.
  Sortie : petit HTML repéré écrit dans la fenêtre (`o.win` ou fausse fenêtre) → visionneuse avec le PDF.
  **Étape 4, 1re partie (faite, validée le 30.10.2026)** : documents de la coquille. `sgImprimer` (heures du projet, situation des heures, rapport
  d'un collaborateur) et `sgDocOuvrir` (contrat de travail, avenant, fin des rapports de travail, décompte de sortie, fiche contact) remplacés :
  HTML mis en page dans un cadre caché (`sgImpCadre`, largeur A4, contenu posé AVANT l'insertion du cadre), lu par `sgImpLire`, PDF ouvert dans
  `sgVisionneuse` ; pied « maison » `sgPiedDoc` plus mis ; grille à filet en haut → signatures (filet au-dessus de chaque case, 12 mm entre
  elles, 14 mm avant) ; paragraphe « <b>Libellé</b><br>… » → libellé gras + suite collée ; montants « 6'500.- » aussi en rouge. Repli : ancien
  rendu.
  **Étape 4, 2e partie (faite le 30.10.2026)** : fiche de faisabilité — images (`sgImpImages` : PNG / JPEG tels quels, sinon relus par fetch
  CORS — cartes WMS de geo.admin.ch — ou rastérisés au double de leur taille affichée ; dessins SVG sérialisés avec la police du document)
  reprises dans le PDF à leur taille affichée (bande Image, hauteur `b.h` mm, 180 mm au plus ; `sgDsPdf` exemplaires : hauteur de la bande) ;
  image illisible laissée de côté. Ancien livret du devis général (choix de Paulo « Oui, à la fin ») : l'aperçu interactif (`ch02bPreview` :
  sauts de page, pinceau) reste ; `ch02bPrint` (« Imprimer ») remplacé — page de garde, champs de la 1re page, un seul tableau sur toutes les
  pages du livret (rangées « T » encadrées, « O » / « W » / « G » en gras, lignes vides sans filet), sommaire à part ; PDF dans `sgVisionneuse`.
  **Pas convertis** (ancien rendu) : QR-facture et facture DeltaSub avec page QR (norme suisse), `ctPrintOverview` (récapitulatif de contrat,
  ancien document), impressions de Facturation.html (contrats, factures, PV : ce sont les références du papier).
  Copie d'avant : `subgestion3/_backup_20261030_2026_avant_impressions/`, `SUBGestion3_backup_20261030_2026_avant_impressions.html`.
- **Bibliothèque sans « Images » ni « Fonds de page » (30.10.2026, demande de Paulo « supprimer fonds de pages et images »)** : entrées
  `tpl-images` et `tpl-backgrounds` retirées du menu (et leurs chiffres de la vue d'ensemble) ; `go` les ramène à `dom-biblio` (reprise de session,
  récents, favoris). Écrans du moteur gardés dans DeltaSub.html ; données gardées (collections `image` et `arriereplan` : les modèles d'impression
  du moteur et « Français seulement » s'en servent). Copie d'avant : `subgestion3/_backup_20261030_1957_avant_biblio_sans_images/`.
- **Nouveau contrat : prestations de l'architecte seulement (30.10.2026, demande de Paulo « dans nouveau contrat supprimer les types de
  prestations qui ne sont pas celles de l'architecte, comme ingénieurs, etc. »)** — fin du bloc 18 de `sg3_plus.js` : « Type de prestations »
  de « Nouveau contrat » (`ctEdit`) et de « Nouveau contrat d'honoraires » (`feEditFee`) = « Prestations de l'architecte » seulement
  (`HF_SERVICES` réduit ; « garantie des coûts » retirée avec les ingénieurs, le géologue et le paysagiste) ; valeurs Z1 / Z2 du calcul =
  SIA 102 seulement (`FE_Z1`, `FE_Z2`) ; « Contrat selon » de « Choix du mode de calcul des honoraires » (`feNewFee`, enveloppé) sans SIA 1003,
  1004, 1005, 1006, 1008 (`FE_BASEDON` filtré le temps de construire la liste : `feBasedOn` affiche toujours le contrat d'origine des calculs
  existants). Le « Nouveau contrat » de Facturation n'avait que des prestations d'architecte. DeltaSub.html seul : listes d'origine.
- **Contrat d'honoraires du moteur : mode de calcul (30.10.2026, demande de Paulo « impossible lors de la création de contrat basé sur delta
  d'inscrire les prestations qui sont comprises comme les pourcentages des phases »)** — `DeltaSub.html` : seuls les modes 3 « Coût de l'ouvrage »
  et 4 « Temps employé effectif » ont le bouton « Calculer » de la variante (`calcMode`, puis `feTimeParts` → `feSIA` → « Prestations SIA 102 »
  `feSiaSel` : phases et pourcentages) ; le mode était « Global » par défaut et figé à la création (un contrat de test était bloqué).
  Désormais : « Choix du mode de calcul » (`feNewFee`) = « Coût de l'ouvrage » par défaut, avec une phrase d'aide par mode (`feModeChoix`,
  `FE_MODE_AIDE`) ; « Editer le calcul des honoraires » (`feEditFee`) : mode modifiable, confirmation (`feAsk`, OK bloqué pendant la question)
  si des calculs existent (montants gardés) — SAUF en-tête qui a des calculs en mode 3 ou 4 (« Mode figé ») : relecture du 30.10.2026, leurs
  phases, facteurs et lignes resteraient imprimés (`ch11cFeeJob`, `fePrint`) et importables en facture (`fePosFrom`, `ivFeeCalc`) dans un autre
  mode ; les modes 1, 2, 5 n'en ont pas. Calcul en mode 1, 2 ou 5 (`feEditCalc`) : indication « pas de phases, choisir Coût de l'ouvrage ».
  « Nouveau contrat » sans calcul relié (`ctEdit`, `aideCalc`) : où inscrire les phases (Offres d'honoraires ▸ calcul, puis « Nouveau contrat
  basé sur un calcul … »). `feAsk` donne le focus à la question (Échap n'atteint plus la fenêtre de derrière). Copie d'avant :
  `DeltaSub_backup_20261030_2031_avant_mode_calcul.html`.
- **Avancement des prestations = proposition D « Proposé par les heures » (30.10.2026, bloc 31, `subgestion3/sg3_avancement.js`, concaténé
  en dernier ; demande de Paulo « modifier la manière de sélectionner l'avancement des prestations, modifier la représentation », puis
  « applique la proposition D » parmi 4 maquettes — `subgestion3/_backup_20261030_maquette_avancement/`)** : `imDomain` du moteur enveloppé
  (page du projet ▸ Avancement des prestations, Archives ▸ Registre…) ; Archives ▸ Honoraires (ancien) ▸ Avancement (`anc-avancement`) gardait
  l'écran d'origine (retiré le 09.12.2026). Bandeau jaune (projet, contrats, parts SIA comprises, honoraires HT si `sgAdmin()` ou chef de projet et finances non
  verrouillées), date de l'état ; chiffres (effectif, prévu, écart, proposé par les heures, heures saisies / contrat) ; tableau des phases
  partielles 31–53 : heures consommées (rouge au-delà du contrat), avancement PROPOSÉ = heures saisies ÷ heures du contrat par crans de 5 %, au
  plus 95 % (heures épuisées → « à juger »), avancement RETENU au curseur (glisser, clic, flèches, − / +, P / « Reprendre », « Reprendre toutes les
  propositions »), prévu par − / + ; alertes (risque de dépassement, heures dépassées) ; courbe heures / effectif / prévu ; journal des états
  (consultation, « Rouvrir pour modifier », « Supprimer l'état »). Enregistrement en UN `DS.commit` : collection propre **`sgavancement`** {ID,
  PROJECT_ID, DATE, NOM, REMARQUE, EFF, PREV, PROP (par phase partielle), GLOBAL_EFF, GLOBAL_PREV (pondérés par les parts SIA, 1 décimale), IMPL_ID,
  PAR, MODIFIE} + la ligne **`projectimplementation`** de la même date (SCHEDULEDVALUE / CURRENTVALUE = % globaux entiers, lus par le Management) ;
  une seule ligne par (projet, date) : même date → « Remplacer l'état du … ? » (doublons et autres lignes de la date supprimés) ; un seul
  enregistrement à la fois (`u.enCours`). Parts SIA des contrats reliés, sinon parts SIA 102 standard (sans contrat, ou contrats sans parts 31–53 :
  expertises, anciens contrats — l'en-tête le dit) ; contrats pas encore lus → « Enregistrer » désactivé jusqu'au redessin. Droits : modifier =
  administrateur, « projets modifiables : tous », ou « ses projets » pour un projet attribué ; sinon lecture seule (ni curseurs ni boutons).
  Redessin sur place quand la base change (défilement, saisie et focus gardés ; attend la fin d'un glisser). Serveur du NAS : rien à changer
  (`sgavancement` rattachée au projet par PROJECT_ID, collection propre gardée par les reprises ; `projectimplementation` protégée). Relu et vérifié
  par workflow (8 défauts confirmés, corrigés) ; essayé dans l'aperçu sur une affaire de la base de test (enregistrer, remplacer, supprimer, lecture seule, écran d'origine).
  Débogage : `window.SGAV`. Styles `#sgav-css`, classes `sgav-*`.
- **Offres d'honoraires, Contrats honoraires et Factures de l'affaire = calcul d'honoraires et factures du bureau (01.11.2026, bloc 32,
  `subgestion3/sg3_offres.js`, concaténé en dernier ; demandes de Paulo : « dans projets, offre d'honoraires : créer une liste des offres de
  l'affaire, designer selon le reste de l'app ; mettre la version actuelle dans archives, ne pas effacer ; lorsque je crée un contrat, la version
  que j'avais développée et pas la version de Delta », « toutes les offres dans Offres (retenues, annulées…) ; dans Contrats honoraires uniquement
  les contrats signés ; les versions signées restent aussi dans Offres ; sous le titre, le nombre d'offres et d'offres annulées ou refusées »,
  « dans Factures, le module de l'ancienne version que j'avais développée, la version Delta dans archives ; uniquement les factures de l'affaire ;
  en haut des stats : factures ouvertes, contrat, hors contrat, reste à facturer, situation par rapport aux heures — définir les pourcentages en
  analysant les heures depuis la dernière facturation, pour déterminer les honoraires de la prochaine facture »)** : `feDomain`, `ctDomain` et
  `ivDomain` du moteur enveloppés (page du projet, Archives ▸ Registre…) ; Archives ▸ Honoraires (ancien) ▸ Offres d'honoraires / Contrats
  honoraires et Facturation (ancien) ▸ Factures (`anc-offres`, `anc-contrats`, `anc-factures`) gardaient les écrans d'origine — rien n'est effacé
  (`projectfee`, `projectcontract`, `projectinvoice` restent dans la base) ; lien « Ancienne version » en pied de chaque page (écrans et liens
  retirés le 09.12.2026).
  Données = Facturation reliée à l'affaire (`sgContratsDuProjet` : code d'affaire, sinon `sg3_liens`). Même présentation que l'Avancement :
  bandeau jaune (numéro, désignation, maître de l'ouvrage, nombres), chiffres sans icônes (un clic = filtre), tableau `nx-tbl`.
  **Offres d'honoraires** : toutes les offres, dans l'ordre chronologique — en cours (brouillon, envoyée), retenues (signées ou terminées),
  annulées ou refusées (Facturation n'a que « annulé » pour une offre non retenue) ; colonnes étendue (`sgContratEtendue`) + Avenant, date,
  commentaire de la dernière version, type, version, HT, TTC, état ; Ouvrir (PDF, `fx-contrats cv:`), Modifier (`fx-calchono c:`) ;
  « Nouvelle offre d'honoraires » = calcul d'honoraires de Facturation pour l'affaire (`fx-calchono newaff:<n°>`) ; « Relier une offre… »
  (offre sans affaire). **Contrats honoraires** : contrats SIGNÉS seulement (signé ou terminé, jamais annulé ; au NAS le 20.10.2026 aucun contrat
  n'était marqué signé : la page sera vide tant que les offres ne sont pas marquées « signé » dans Facturation ▸ Contrats) ; Ouvrir, Modifier
  (contrat signé = verrouillé : nouvelle version / avenant), Facturer (`fx-saisie nf:`) ; « Nouveau contrat d'honoraires » = calcul de Facturation.
  Tuiles de la page du projet : « n offres · x annulées ou refusées », « n contrats signés », « n factures · x ouvertes » (`sgPdomCompte`
  enveloppé, Facturation lue à la demande).
  **Factures** : factures de Facturation de l'affaire seulement (contrats reliés + factures sans contrat au code de l'affaire, `cl_affaire` ou
  « _<code>. » du numéro) ; chiffres (deux rangées de trois) : Factures ouvertes (TTC, échues en rouge), **Total reçu (TTC)** (factures payées,
  honoraires et frais, nombre et % du facturé ; ajouté le 01.11.2026 à la demande), Contrat (TTC, facturé et %), Hors contrat (factures sans
  contrat), Reste à facturer (contrat − facturé sur contrat ; négatif = facturé au-delà), **Heures à facturer** (total de la situation, honoraires
  TTC correspondants ; une phase partielle comptée une fois, au contrat le plus actuel qui la couvre) ; **Situation par rapport aux heures** — sous le
  tableau des factures (01.11.2026) — par contrat (ni annulé ni terminé, avec prestations SIA et montant ; plusieurs contrats : choix, celui de la
  dernière facture d'office). **Lecture seule depuis le 02.11.2026** (Paulo : « ne doit pas être modifiable, mais uniquement une vue des heures
  actuelles en rapport aux heures facturées et facturables ; supprimer avancement à facturer, etc. ») : par phase partielle 31–53, part du contrat,
  heures au contrat (TIMEBUDGET des phases partielles du projet), heures saisies (jauge sur les heures du contrat, rouge au-delà ; trait noir =
  facturé à ce jour), heures **facturables** (cochées « Facturable », plafonnées aux heures du contrat de la phase pour un forfait — non
  facturables et dépassement signalés), heures **facturées** (part facturée de la phase — pourcentages cumulés de la dernière facture
  d'honoraires du contrat — × heures du contrat), **à facturer** (facturables − facturées ; négatif = « facturé d'avance », en vert), facturé à ce
  jour (% de la phase, % du mandat) ; ligne Total ; légende, avec les honoraires TTC correspondant aux heures à facturer (honoraires de chaque
  phase ÷ ses heures au contrat). Ancienne facture sans pourcentages : facturées / à facturer « inconnu ». Retirés : avancement proposé et à
  facturer (− / +, saisie), « Reprendre les propositions », décompte de la prochaine facture, « Préparer la facture » (`preparer`, `remplirNfp`,
  route `fx-saisie nfp:`) ; « Nouvelle facture » (en-tête) et « Modifier » restent. Copie d'avant : `subgestion3/_backup_20261102_avant_situation_heures/`.
  (Version du 01.11.2026, retirée : avancement proposé par les heures, crans de 5 %, au plus 95 %, avancement à facturer modifiable, pied
  honoraires cumulés / déjà facturé / à facturer / frais, « Préparer la facture » qui reportait les pourcentages dans la saisie de Facturation.)
  ⚠ **La saisie de facture de Facturation (`calcF`) applique encore le rabais du contrat (`f_rabais` = `c.rabais`) à `c.hht`, qui le comprend
  déjà** (`applyCalcHono` : `hht = htFinal`, après rabais et arrondi) — relevé avec « Préparer la facture », la saisie) sans rien corriger — question posée à Paulo le 01.11.2026. Tableau des factures (années, contrat ou « Hors contrat », honoraires,
  frais, total, échéance, état ; Ouvrir = PDF de la facture, `fx-factures fv:<id>`, retour à la page en fermant ; Modifier = `fx-saisie f:<id>`).
  Droits : tuiles selon `sgPdomListe` (contrats / factures : lecture) ; créer, modifier, relier = `SG_VUE_DROIT['fx-calchono']` ; Facturer,
  Préparer = `fx-saisie`, jamais pour le profil collaborateur ; montants masqués si `sgFinVerrou()` (« Déverrouiller » si code d'accès).
  **Honoraires et frais séparés partout (01.11.2026, demande de Paulo « séparer les honoraires contractuels des frais, idem pour les factures ;
  voir le montant des honoraires TTC sans les frais »)** : montants en grand = honoraires TTC SANS les frais, frais sur la ligne du dessous
  (`frl`) — Factures : « Factures ouvertes · honoraires TTC », « Total reçu · honoraires TTC », « Contrat · honoraires TTC » (frais contractuels
  et %), « Hors contrat », « Reste à facturer » (frais restants = frais contractuels − frais facturés), « Heures à facturer » ; tableau des
  factures : Honoraires TTC (gras), Frais TTC, Total TTC. Offres et Contrats : colonnes Honoraires HT, Honoraires TTC, **Frais TTC** (% de frais
  du contrat `c.frais` × honoraires TTC, comme Facturation ; « facturés … » dessous), Honoraires facturés TTC ; chiffres avec frais contractuels,
  frais facturés, frais restants. **Notes de frais** (type « Note de frais… », numéro …NF01 / …NFF : montant enregistré dans `_ttc`) comptées en
  FRAIS (`estNF`, `ttcF` / `fraisF`), aussi dans le « déjà facturé » de la situation (honoraires seuls ; dernière facture d'honoraires = la
  dernière qui n'est pas une note de frais ; factures annulées exclues). Vérifié sur une affaire : honoraires facturés = contrat, note de
  frais finale = frais contractuels (3 %).
  Débogage : `window.SGOF`. Styles `#sgof-css`, classes `sgof-*`. Copie d'avant : `subgestion3/_backup_20261101_1801_avant_offres_honoraires/`,
  `SUBGestion3_backup_20261101_1801_avant_offres_honoraires.html`.
  **Facturation DANS la page du projet (01.11.2026 au soir, Paulo : « ce n'est pas la bonne version pour la création des offres ; charge la méthode
  de calcul d'honoraires de l'app actuelle, puis crée la liste des contrats de l'affaire comme Contrats d'honoraires de l'app ; charge tout ça dans
  projet » — choix : liste des offres gardée + calcul dans le projet ; Contrats = liste de l'app, contrats signés ; Archives inchangées)** : avant,
  « Nouvelle offre », « Modifier », « Ouvrir », « Facturer » ouvraient les écrans fx-* (menu basculé sur Administration ▸ Facturation). Désormais le
  cadre Facturation (`#fx-layer`, classe `sgof-dans`, position recalculée par ResizeObserver) est posé SUR la page du projet, sous la barre des
  domaines et une barre jaune pâle (`.sgof-emb-bar` : numéro, rubrique, « Fermer » / « Retour à la liste » / « Offres d'honoraires ») ; menu, en-tête
  et barre des domaines restent sur le projet (`allerFx`, `dans`, `poser`, `fermer`, état `EMB`). **Offres** : nouvelle offre (`newContratCalc`
  enveloppé dans le cadre : code d'affaire repris), Modifier (`editContratCalc`), Ouvrir (`sgVoirContrat`) ; retour à la liste des offres, redessinée,
  par « Fermer », à l'enregistrement ou la suppression du contrat (Facturation passe à sa liste des contrats) et à la fermeture du PDF. **État d'une
  offre** changé depuis la liste (bouton de la colonne État → `chSetContratFlag` de Facturation : envoyée, signée — elle devient un contrat —,
  annulée ou refusée, terminée ; mêmes confirmations, verrou et validation qu'ailleurs ; liste redessinée par l'enveloppe de `renderContratsTable`).
  **Contrats honoraires** = la liste « Contrats d'honoraires » de Facturation elle-même (colonnes, cases, Ouvrir, Modifier, Archiver, Supprimer),
  limitée aux contrats SIGNÉS de l'affaire (terminés compris) : `renderContratsTable` de **Facturation.html** respecte un filtre facultatif
  `window.SG_CONTRATS_FILTRE` {f, vide} qui remplace celui des archivés (sans effet ailleurs : Facturation seule, SUBGestion v1) ; « Afficher
  archivés » et « Nouveau contrat » masqués (`html.sgof-liste` du cadre) ; Modifier → calcul dans le projet, « Retour à la liste ». Sans droit
  `fx-contrats` ou finances verrouillées : la liste en lecture d'avant (`dessiner`). **Factures** : Ouvrir (PDF), Modifier, Nouvelle facture,
  dans le projet ; retour aux factures de l'affaire par « Fermer », à
  l'enregistrement ou la suppression (Facturation passe à sa liste des factures) et à la fermeture du PDF. Domaine protégé par code : déverrouillage
  demandé comme par `go` ; `sgVerrouiller` retire le cadre. Toute navigation (`go` enveloppé) retire le cadre ; un écran fx-* le rouvre en plein,
  sans filtre. Onglet de Facturation inattendu ou accueil (`sgFxOnTab`, `sgFxHome` enveloppés) → retour à la page de l'affaire. Vérifié : aucune
  donnée modifiée par l'ouverture / la fermeture (un contrat, 363 factures). Copies d'avant : `Facturation_backup_20261101_2114_avant_contrats_dans_projet.html`,
  `subgestion3/_backup_20261101_2114_avant_facturation_dans_projet/`, `SUBGestion3_backup_20261101_2114_avant_facturation_dans_projet.html`.
  **Offres d'honoraires = la liste de l'app aussi (même soir, précision de Paulo : « une liste identique à Contrats d'honoraires, uniquement les
  offres en lien avec l'affaire, la même mise en page avec les icônes »)** : la page Offres d'honoraires pose elle aussi la liste « Contrats
  d'honoraires » de Facturation, limitée à TOUTES les offres de l'affaire (archivées comprises — annulées et terminées le sont d'office —, grisées
  comme dans l'app) ; « + Nouveau contrat » (et l'assistant) = nouvelle offre pour l'affaire ; Modifier → calcul dans le projet, « Retour à la
  liste » ; barre : « n offres · x annulées ou refusées », « Relier une offre… ». Classes du cadre : `sgof-liste` (« Afficher archivés » masqué) et
  `sgof-signes` (Contrats honoraires : « Nouveau contrat » masqué). L'ancienne liste de la coquille (`dessiner`, bouton d'état → `chSetContratFlag`)
  ne sert plus que sans droit `fx-contrats` ou finances verrouillées. Copie d'avant : `subgestion3/_backup_20261101_2128_avant_offres_liste_app/`.
  **Liste des offres sans recherche ni filtres (même soir, Paulo : « pas nécessaire dans la liste des offres »)** : Rechercher, Type, Rémunération
  et « À définir uniquement » masqués (`html.sgof-offres` du cadre) ; leurs valeurs (celles de Administration ▸ Facturation ▸ Contrats d'honoraires)
  sont vidées le temps de la page (`EMB.filtres`) et rétablies en la quittant (`fermer`). Contrats honoraires garde la recherche et les filtres.
  Copie d'avant : `subgestion3/_backup_20261101_2134_avant_offres_sans_filtres/`.
- **Planning du projet et du chantier (02.11.2026, bloc 33, `subgestion3/sg3_planning.js`, concaténé en dernier ; demandes de Paulo « dans mes
  projets, projet ajoute planning », « dans chantier aussi »)** : page du projet ▸ Projet ▸ **Planning** (« Planning du projet ») et Chantier ▸
  **Planning** (« Planning du chantier », en tête du groupe) ; `SG_PLAN_PAGES` (sg3_plus.js) → `sgPlanningModule(C,p,'projet'|'chantier')`, compteur
  `sgPlanningCompte` (« n étapes · fin mm.aaaa », « à créer »). Le moteur n'avait que la planification RH ; les contrats de Facturation n'ont qu'un
  planning d'intention (chapitre 4 : `detail.planDelais` en texte, `detail.planGantt` en mois). Collection propre **`sgplanning`** (gardée par les
  reprises ; serveur du NAS : règle « projet modifiable » par PROJECT_ID, rien à changer) : {ID `<projet>:projet|chantier`, PROJECT_ID, TYPE,
  LIGNES [{id, t tache | jalon | titre, lib, d, f (ISO ; jalon : d), pp (phase partielle SIA liée), ent (entreprise / intervenant), rouge, rem}],
  MODIFIE, PAR}. Écran : bandeau jaune, chiffres (Début, Fin prévue, Durée, En cours, Prochaine échéance), barre (Échelle **Tout** — ajustée à la
  largeur, d'office — · Semaines · Mois · Trimestres, Aujourd'hui, Heures réelles ; Tâche, Jalon, Titre, Créer ▾), diagramme (étapes à gauche,
  barres bleu nuit, jalons en losange, échéance importante en rouge, titre = accolade sur ses étapes, ligne pointillée d'aujourd'hui, barre fine
  grise = heures saisies sur la phase partielle liée — période principale, de 5 % à 95 % des heures, pour écarter les heures isolées). Glisser une
  barre = la déplacer, ses bords = début / fin (par semaines à petite échelle) ; clic = « Modifier l'étape » (sorte, libellé, phase partielle,
  début / durée en semaines / fin, entreprise avec la liste des intervenants, échéance importante, remarque ; Supprimer) ; clic droit = Modifier,
  Insérer tâche / jalon / titre, Monter, Descendre, Dupliquer, Supprimer. **Créer** : phases SIA (celles des contrats reliés, sinon 31–33 /
  41–53) — phases déjà travaillées aux dates de la feuille d'heures (période principale ; fin réelle si la phase est finie, sinon au moins la durée
  type), les autres à la suite (durées types `DUREE`), jalons « Dépôt de la demande de permis de construire » (début de 33), « Permis de construire »
  (rouge), « Début des travaux », « Réception de l'ouvrage » (rouge) ; chantier sans étape : à la suite du planning du projet ; planning d'intention
  graphique du contrat (`planGantt` → titres et tâches datées) ; entreprises du projet (intervenants rôle 19, sous un titre « Travaux par
  entreprise », aux dates de l'exécution) ; Effacer tout. Délais du contrat (`planDelais`) rappelés en bas (droit « contrats : lecture »).
  **Imprimer** : tableau des étapes + diagramme SVG → `sgImprimer` (papier des contrats, visionneuse). Droits : lecture = qui voit le projet ;
  écriture = projet modifiable (`sgAdmin`, « projets modifiables : tous », ou « ses projets » attribués). Débogage `window.SGPL`, styles `#sgpl-css`.
  **Page du projet, même jour** : groupe **Enquête** entre Projet et Chantier (Paulo : « entre chantier et projet ajouter enquête » ; `SG_PMOD_G`,
  icône `tampon`) = Dossier d'enquête (retiré du groupe Projet ; ouvre toujours le module Projet sur sa rubrique, « Domaines » revient au groupe
  Enquête ; chip « Enquête » → même rubrique) ; groupe Projet = PV MO, Présentation, Planning, Documents, puis **à la ligne** Estimations et
  Descriptifs & devis (Paulo : « estimations, descriptif & devis mettre à la ligne » ; `SG_TUILE_BR` → classe `.sg-tile.br`, `grid-column-start:1`).
  Copie d'avant : `subgestion3/_backup_20261102_avant_planning/`.
  **Indices et archives du planning (02.11.2026, même bloc ; Paulo : « la mise à jour des plannings fait partie de notre travail, mais il est
  important de conserver une archive des plannings précédents » ; choix : indices en NOMBRES, copies automatiques gardées 3 mois, un indice émis
  ne peut être supprimé par PERSONNE, liste limitée au planning du projet et de la phase ouverts — pas de liste des plannings du bureau)** :
  collection propre **`sgplanningarch`** — indice émis {ID `<projet>:<sorte>:i<n>`, SORTE `indice`, INDICE, DATE, MOTIF (obligatoire),
  DEST, REM, LIGNES, EMIS, PAR} ; copie automatique {ID `<projet>:<sorte>:a<MODIFIE en chiffres>`, SORTE `auto`, DATE = jour de l'état, MODIFIE,
  LIGNES, CREE}. Copie automatique dans le même `DS.commit` que la modification : à la première modification d'une journée (état de la veille ou
  plus ancien), et toujours avant « Effacer tout » et « Repartir de cette version » ; pas de copie si l'état est déjà le dernier indice ou la
  dernière copie ; copies de plus de 92 jours (`AUTO_JOURS`) retirées au prochain enregistrement. Bandeau : liste déroulante des versions
  (`menuVersions` : « Indice n · en cours », Indices émis, Copies automatiques, « Émettre l'indice n… »), bouton « Émettre l'indice n » (date,
  motif — « Planning initial » proposé pour l'indice 1 —, destinataire, remarque ; `enregistrerIndice`, création seule `bseq:0`). Archive ouverte
  = lecture seule, bandeau « Archive · Indice n du … » (motif, destinataire, émis le), « Revenir à la version en cours », « Repartir de cette
  version… » (`repartir`). Barre : « Comparer avec » (version en cours depuis une archive, indices, copies ; d'office le dernier indice s'il diffère
  de la version en cours) → barres de l'autre version en pointillé (`.sgpl-gh`), glissement à droite du nom de chaque étape (fin, sinon
  « début … » ; rouge = repoussée, vert = avancée, « nouvelle »), Fin prévue comparée, étapes retirées sous le diagramme (`apparier` : même
  identifiant, sinon même sorte, libellé et phase). Imprimer : version dans le PDF (« Indice 2 du … · motif », « État du … (copie automatique) »,
  « Version de travail du … (indice n non émis) ») ; version en cours non émise → « Imprimer sans émettre » ou « Émettre l'indice n… » puis
  imprimer. Tuile : « … · indice n ». **Serveur du NAS** : `sg_refus_fige` (`serveur_deltasub.py`, appelé avec `sg_refus_ecriture`, avec ou sans
  ouverture de session) refuse toute modification ou suppression d'un enregistrement `sgplanningarch` de SORTE `indice` (403) ; actif après
  redémarrage du conteneur. En fichier local (sans serveur), seule l'app protège les indices (aucune action de suppression). Copie d'avant :
  `subgestion3/_backup_20261102_avant_indices_planning/`.
- **Permis de construire (02.11.2026, bloc 34, `subgestion3/sg3_permis.js`, concaténé en dernier ; demande de Paulo « dans enquête ajouter un module
  permis de construire »)** : page du projet ▸ groupe Enquête ▸ tuile « Permis de construire » après « Dossier d'enquête » (`SG_PMOD` 'dom', `SG_PMOD_G`,
  compteur `sgPermisCompte` dans `sgPdomModuleCompte`, page `sgPermisModule` dans `drawC` de `nx-pdom`, icône `NXI.permis`). Collection propre
  **`sgpermis`** (gardée par les reprises ; serveur du NAS : règle « projet modifiable » par PROJECT_ID, rien à changer), une DEMANDE par
  enregistrement {ID `<projet>:<identifiant aléatoire>` (jamais réutilisé : la base du NAS garde la trace d'un identifiant supprimé et
  refuserait sa recréation par un 409), PROJECT_ID, N (numéro d'ordre), LIB, PROC `enquete` | `dispense` | `autre`, AUTORITE (d'office « Municipalité de <commune> » :
  commune de Parcelle & règlements, sinon lieu de l'affaire), NUM_COMMUNE, NUM_CANTON (n° CAMAC), PARCELLES, FAO, OBJET, REM, DATES {depot, enq_d,
  enq_f, synthese, decision, notif, recours, debut, habiter, peremption}, DECISION `delivre` | `refuse`, RECOURS {etat depose | retire | rejete |
  admis, date, fin, rem}, VALIDITE (ans, 2), PROLONG (mois), OPPOSITIONS [{id, date, sorte opposition | observation, auteur, motifs, suite suspens |
  reponse | levee | retiree | maintenue, rem}], CONDITIONS [{id, num, source, texte, quand avant | pendant | habiter | autre, resp, etat regler | cours
  | reglee, le, rem}], MODIFIE, PAR}. Écran : bandeau jaune, choix de la demande (+ Nouvelle demande : demande complémentaire, reprend autorité,
  numéros, parcelle), chiffres (État, Enquête publique, Oppositions, Conditions à régler, Validité du permis — rouge à moins de 90 jours), frise
  de la procédure (dépôt → enquête → synthèse CAMAC → décision → notification → fin du délai de recours → début des travaux → permis d'habiter ;
  carré plein = fait, jaune = en cours ; un clic = « Dates et décision »), fiche de la demande, oppositions et observations, conditions et charges
  (filtre À régler / Toutes ; « Coller une liste… » avec aperçu : une condition par élément numéroté — 1. / 1.1 / a) / tiret, sous-éléments 1a,
  1b…, titres « … : » ou « 1. Généralités » placés devant leurs sous-éléments, introduction « … : » retirée — sinon par paragraphe ; numéros
  jamais en double), documents du permis = dossier
  « Projet/33 …/Autorisations » du dépôt (`sgDocsModule` + `sgDeposerDlg` phase 33, type Autorisations : les mêmes fichiers que le module Projet).
  Dates PROPOSÉES si non saisies (gris italique, « reprendre » dans la fenêtre, recalculées pendant la saisie) : fin de l'enquête = début + 29 j
  (30 jours) ; fin du délai de recours = 30 jours dès la notification (sinon la décision), aussi après un refus, féries non comptées (Pâques
  ± 7 j, 15.07–15.08, 18.12–02.01, LPA-VD) et report au premier jour ouvrable (samedi, dimanche, fériés vaudois : table `publicholiday` du
  bureau, sinon liste vaudoise ; `finDelai`) ; péremption = décision (après un recours rejeté / retiré : décision sur recours) + validité +
  prolongation − 1 j, aucune pendant un recours ni après un recours admis — indicatives, à vérifier sur l'avis d'enquête et le permis. Une fin
  de délai de recours seulement proposée et passée → « Délai de recours échu ? (à vérifier) » : la saisir (« reprendre ») pour « Permis en
  force ». Changer de procédure ne supprime aucune date (fusion des seules dates de la fenêtre) ; dates PRÉVUES = jalons du planning du projet / du chantier (dépôt, permis, début des travaux,
  permis d'habiter). État (`etat`) : En préparation, Demande déposée, Enquête annoncée / en cours, En attente de la décision, Délai de recours,
  Délai de recours échu ?, Recours en cours, Permis en force, Permis périmé ?, Travaux commencés (début des travaux passé, pas prévu),
  Permis d'habiter délivré, Permis refusé (· délai de recours), Recours contre le refus en cours, Refus annulé par le recours, Recours admis :
  permis annulé, Permis en force ? (date de la décision sur recours à saisir). Un recours ne vise que la décision antérieure à sa décision sur
  recours (sinon à son dépôt) : une nouvelle décision après un recours admis est suivie normalement (`recEff`), le recours reste dans la fiche
  (« contre la décision précédente »). Frise : étape passée sans date saisie = carré gris. Les fenêtres renvoient la promesse de
  l'enregistrement : elles restent ouvertes s'il échoue (saisie gardée), et n'écrivent que les champs changés depuis leur ouverture (`modifs`)
  sur la version la plus récente : la saisie d'un autre poste n'est pas écrasée, même après un 409 ; une opposition ou une condition supprimée
  ailleurs n'est pas recréée. « Coller une liste » : un numéro n'est reconnu que s'il suit la numérotation (« 2.5 m », « 15.07 » en début de
  ligne repliée restent dans le texte). Défilement gardé au redessin (rétabli après la liste des documents). Tuile : état de
  la dernière demande (nommée s'il y en a plusieurs), conditions à régler. Imprimer : `sgImprimer` (papier des contrats). Droits : lecture = qui
  voit le projet ; écriture = projet modifiable (comme le planning) ; documents = droit du dépôt. Débogage `window.SGPC`, styles `#sgpc-css`,
  classes `sgpc-*`. Copie d'avant : `subgestion3/_backup_20261102_2159_avant_permis/`, `SUBGestion3_backup_20261102_2159_avant_permis.html`.
- **Suivi du projet : Séances, Notes, Tâches, Frais au graphisme de l'app (04.11.2026, bloc 35, `subgestion3/sg3_suivi.js`, concaténé après `sg3_permis.js` ; Paulo :
  « proposer une autre mise en page des modules séances, plus proche du design du reste de l'app », « applique la version B », « adapte notes également à l'app »,
  « idem pour tâches », « idem pour note frais »)** — maquette des variantes A Liste puis page, B Colonne + procès-verbal, C Fil de la série :
  `subgestion3/_backup_20261104_maquette_seances/`. Mêmes données et mêmes fenêtres du moteur ; DeltaSub.html seul garde les écrans d'origine. Instance commune `monter(C,p,cle,besoin,M)`
  (état `ETAT` par projet, défilement et focus de la recherche rétablis : la page du projet redessine à chaque changement de la base). **Séances** (`mtDomain` remplacé) :
  colonne des séries et procès-verbaux (classes `.sgd-*` de Listes de diffusion ; sélection dans `MT.seq` / `MT.mtg`, ses fenêtres y posent ce qu'elles créent ; ↑ ↓ ; clic droit), à droite le
  procès-verbal : bandeau jaune, chiffres (participants, points, décisions, ouverts, en retard), vues Procès-verbal · Points ouverts de la série · Présences (8 dernières séances).
  État affiché : Diffusé (pas brouillon), Prévue (brouillon à venir), Brouillon. Point ouvert : non réglé, et Tâche, Point ouvert ou délai ; dans la série, la dernière occurrence d'un
  point fait foi (points copiés sans lien : reconnus par titre, sinon texte). Carré = réglé (`ISDONE`, direct). **Notes** (branche « Notes » de `domainView` enveloppée) : colonne par
  année + recherche, note à droite ; fenêtre `noteEd`. **Tâches** (`ptDomain` remplacé) : colonne par état (En traitement, Brouillons, Réglées, Annulées) + recherche, chiffres, fiche, description, notes de
  la tâche ; fenêtres du moteur (`ptPickCatalog`, `ptEditFull`, `ptDelete`, `ptPrintTask`, `ptPrintList`, `ptExport`). **Frais** (`sgFraisModule`, défini ici ; sg3_plus.js n'a plus que sa déclaration) :
  bandeau, chiffres (total, facturables, à facturer, facturés, à rembourser), années (`sg3_frais_an`), recherche, tableau `.nx-tbl` trié par le tri commun (pas de `colspan` dans le total : il désactiverait le
  tri), clic = `editCost`, clic droit = supprimer. Droits : modifier = projet modifiable, comme le Planning ; Frais : règles de `editCost` / `delCost`. Styles `#sgsv-css`, classes `sgsv-*`, débogage `window.SGSV`.
  **Fenêtres des tâches (14.12.2026, `sg3_taches.js`, bloc 66, styles `sgpt-*`)** : « Nouveau / Edition » et la fenêtre courte au graphisme de l'app (en-tête jaune au numéro du projet, sections numérotées, mêmes champs, règles et boutons du moteur) ; plus de fenêtre « Sélection des tâches » (catalogue) : « Nouvelle tâche » ouvre directement la saisie (Paulo : « supprimer la première fenêtre, garder la deuxième »).
  **Cockpit ▸ bouton « Tâches » (ouvre « Nouvelle tâche », 14.12.2026, Paulo : « ce n'est pas une note mais une tâche à définir au collaborateur ou chef de projet »)** : administrateur et chef de projet → responsable (et « peut la régler et la commenter »), ses projets en cours en liste (recherche, « Tous les projets »), phase et phase partielle (seulement celles qui ont des heures au contrat ou saisies ; sinon toutes), date de fin (`DEADLINE`), priorité, urgent, concerne, description avec « Rédiger (textes types) » (sans IA, `sgNoteTypes`) ou « Rédiger avec l’IA du Mac » (Ollama 127.0.0.1:11434, non installé par l’app ; rien ne sort du poste) ; **Textes types du bureau** (collection `sgtextes`, écrite par l’administrateur : « Textes types … » et « Enregistrer comme texte type » ; `{entreprise}`, `{metier}`, `{delai}`) : pris d’abord par « Rédiger (textes types) », et donnés comme exemples à l’IA du Mac avec des tâches passées proches ; tâche « En traitement » (`projecttask`, champs ajoutés `PHASE_ID`, `SUBPHASE_ID`). Collaborateur : la fenêtre courte, pour lui-même.
  La base de test n'a aucune séance et presque ni notes ni tâches : données d'essai dans la base de l'aperçu seulement. Copie d'avant : `subgestion3/_backup_20261104_avant_suivi_projet/`,
  `SUBGestion3_backup_20261104_avant_suivi_projet.html`.
- **Projet ▸ PV MO = Séances pour les questions du maître de l'ouvrage et les décisions (04.11.2026, `sg3_suivi.js`, Paulo : « reproduit séance dans pv MO, la structure de présentation mais pour des question de MO et
  décision »)** : même page que Séances (`sgPvMoModule`, `SG_PMOD['PV MO']` 'dom'), mêmes tables du moteur. Séries du genre « PV MO » (`RX_MO` : aussi « Maître de l'ouvrage » ; `projectmeetingtype` créé à la première séance),
  une série par phase SIA (`NUMBER` = 31, 32…, `SG_PH_FICH`), numérotation continue des séances ; ces séries n'apparaissent plus dans Séances (`seriesDe(p,mo)`). Point (`meetingitem`) : Question = catégorie 4 (`TITLE` = question,
  `TEXT` = réponse, `ISDONE` = répondu, réglé), Décision = catégorie 2, le reste = Information ; numéros d'affichage Q1, D1, I1 ; fenêtre `pmPoint`. « Nouveau PV MO » (`pmNouveau`) : phase, date, lieu, reprise des
  participants et des questions ouvertes du dernier procès-verbal. Vues Procès-verbal · Questions ouvertes (`questionsMO` : toutes phases, la dernière occurrence fait foi) · Décisions (registre du projet, imprimable) · Fichiers
  (dossiers « PV MO » des phases déjà déposés : `sgDocsModule`, `docsMO`). Impression `pmImprimer` : papier des contrats (`sgImprimer`), pas `mtPrint`. Tuile : « n PV · x questions ouvertes ».
- **Chantier ▸ PV de chantier (04.11.2026, Paulo : « dans chantier il manque pv de chantier basé sur l'app de pv actuel »)** : l'app de PV de Facturation posée dans la page du projet, limitée à l'affaire (fin de
  `sg3_offres.js`, `sgPvChantierModule`, mode `pv` du cadre posé `EMB` ; « ← Affaires » et « ✚ » masqués par `html.sgof-pv`), mêmes données (`sa_pv_data`, clé retrouvée par `sgCle`), mêmes fonctions, droit « PV : lecture ». Sans PV :
  page d'accueil, l'affaire n'est créée dans `sa_pv_data` qu'à la demande. `sgPvVue` compte aussi ce cadre posé (présentation tactile). L'écran `fx-pv-chantier` reste.
- **PV de chantier au graphisme de l'app (15.11.2026, Paulo : « adapte le design au reste de l'app » ; refonte d'ensemble, lot 1, fait dans une copie privée des sources puis
  intégré)** — `subgestion3/fx_theme.css`, bloc « PV de chantier au graphisme de l'app » : tous les écrans de `#panel-pv-chantier` (liste, « Général » de l'affaire, éditeur,
  PV envoyé, mode chantier) ont les titres de carte et de section sur filet noir de 2 px (plus de barres bleu nuit), champs carrés à libellé au-dessus, cases et boutons
  radio dessinés (bleu nuit cochés), tableaux de saisie en grille fine, boutons `.pv-mini` en texte (rouge pour supprimer), « À envoyer » en bouton principal, états en
  étiquettes carrées, « Général | PV » en onglets ; fenêtres « Navigateur d'adresses » (carnet) et « Ajouter une affaire » aux angles droits. Mêmes fonctions et données ;
  aperçus « PDF fidèle » et PDF non touchés (trois PV identiques à l'octet avant / après, horloge figée ; la barre bleu nuit de l'aperçu, commune aux contrats et factures,
  est gardée). `Facturation.html` : seuls les sept titres `<h4>` des cartes PV sont écrits en minuscules (son style les met en capitales : rendu inchangé hors SUBGestion 3 ;
  v1 reconstruite). **Police du cadre Facturation** : `@font-face` de `fx_theme.css` alignés sur `sg3.css` (`AkkuratLLTT-Regular / -Bold`, « Akkurat LL TT … ») — sans
  eux, les graisses 400 et 700 n'étaient pas trouvées sur les postes où la police s'appelle « Akkurat LL TT » et tout le cadre (contrats, factures, cockpit, PV) s'affichait
  en Arial. Pas vérifié : vraie tablette.
- **PV MO au style des PV de chantier (15.11.2026, Paulo : « adapter pv mo avec le style de pv de chantier, exemple de pv mo » ; exemple client, jamais dans le dépôt ;
  même chantier)** — `sg3_suivi.js` (`PVMO`, classes `sgpm-*`, `window.SGPM`) : liste des PV (n°, référence `<projet>.PVMO.nn`, séance, phase, statut, questions, Ouvrir ·
  Aperçu PDF · Convocation) avec les onglets Questions ouvertes · Décisions · Fichiers ; PV ouvert = séance, participants, rubriques numérotées et points n.m à gauche,
  aperçu « PDF fidèle » à droite (`sgLecteurPdf` gardé d'un dessin à l'autre, PDF refait si `pmDonnees` change). Mêmes tables du moteur : rubrique = `meetingitem` de
  niveau 0 sans catégorie (`estRub`), point = niveau 1 (Information 1, Décision 2, Question 4) ; points sans rubrique des PV d'avant rangés par sorte (`pmStruct`), rien
  n'est réécrit. Fenêtres `pmPoint` (rangé à la fin de sa rubrique), `pmRubrique` (nouvelle avant « Divers » / « Points bloquants », supprimée avec ses points), `pmNouveau`
  (rubriques du PV précédent, sinon sept rubriques types `PM_RUB` ; questions ouvertes dans « Questions en suspens »). Document (procès-verbal, convocation) : `pmOctets` →
  `sgDsPdf`, option `o.pvmo` (`contenuPvMo` de `sg3_docsub.js`, en-tête propre par `sansEntete`), mesures relevées sur l'exemple : en-tête à 4 puis 2 lignes, titre Bold 10
  et « PVMO - nn », date / lieu / heure, tableau des participants, ordre du jour tiré des rubriques hors rubriques fixes (`RX_FIXE`), rubriques entre deux filets de 0,5 pt,
  points Light 8 à l'interligne 9,6, puces pour les lignes en « - », responsable et délai en gris à droite ; pied et logo = papier de l'app (trois colonnes ; l'exemple en a
  deux). `pmImprimer` (ancien rendu `sgImprimer`) supprimé ; le registre des décisions garde `sgImprimer`. Pas fait : saisie directe dans le tableau (un clic ouvre la
  fenêtre du point), gras en tête de puce et césure de l'exemple. Pas vérifié : mode bureau, profil en lecture seule, suppression d'un PV ou d'une rubrique par clic.
  Copies d'avant : `subgestion3/_backup_20261115_1551_avant_pv_chantier_pvmo/`, `Facturation_backup_20261115_1551_avant_pv_chantier.html`.
- **Soumission au graphisme de l'app + exemple (04.11.2026, bloc 36, `subgestion3/sg3_soumission.js`, concaténé après `sg3_suivi.js` dont il reprend `SGSV.outils` ; Paulo : « adapte le module soumission au reste de l'app et
  créer une version de soumission comme exemple pour un cfc pour que je puisse comprendre le fonctionnement […] qu'on puisse travailler ensemble comment corriger et adapter à nos besoins »)** : moteur inchangé (`DeltaSub.html`, 9 étapes).
  Page du projet ▸ Chantier ▸ Soumission (`svDomain` remplacé) : bandeau, chiffres, stades, recherche, tableau (`resume` : entreprises, proposée, offre nette de `detail.offre`) ; clic = `ouvrirDoc` (« ‹ Liste » revient à la page du projet : `SV_UI.back`),
  clic droit = en-tête, dupliquer, supprimer. Fenêtre (`svEditor` et `svNodeFn` enveloppés, `habiller`) : bandeau jaune + parcours Appel d'offres → Soumissionnaires → Comparatif → Contrat → Métré (`parcours`, clic = étape) + habillage CSS de la barre et de l'arbre ;
  **Visuel des appels d'offres (même jour, Paulo : « adapte le visuel des appels d'offre pour correspondre au reste de l'app »)** : mêmes menus, gestes et données. Descriptif de toutes les étapes (`svdBuildRows`, `svdColumns` enveloppés) :
  une ligne de quantité sans subdivision est fondue dans son article, n° de chapitre dans la colonne Art., colonnes sans donnée masquées (Genre Q. et Genre P. aussi s'ils ne valent que A), prix et montants nuls masqués (lignes d'article au comparatif), totaux nuls retirés hors
  comparatif, titres de colonnes en clair (`TITRES_COL`, `LARG_COL`), description à la largeur de la colonne (les retours à 30 signes restent dans « Editer l'article » et les impressions), niveaux `svd-n1` (X00) et `svd-n2` (XY0). CSS : `html .svd-tb…`
  (après le CSS du moteur), `.sgsm-ed` pour les 24 écrans (barres en texte, `table.g`, panneaux), `.sgsm-tot` pour les totaux ; arbre en minuscules (`SV_LIB`, patch de `SV_TREE`). Les fenêtres (Éditer l'article, Prix, Conditions…) gardent leur rendu.
  ⚠ `#main` sert à tous les écrans : `go()` vide son contenu, jamais ses classes. Ne rien y poser : l'habillage de la fenêtre est dans une enveloppe `.sgsm-ed` (bug du 04.11.2026 : la classe sur `#main` écrasait la première colonne de toutes les pages à 220 px). `svOpenDoc` enveloppé : toute ouverture depuis la page du projet y revient (aussi « Nouvelle soumission »). En-tête compacté si la fenêtre fait moins de 860 px de haut.
  Appels d'offres (`VIEWS.soum` sans document ouvert) : même page que la liste du projet, tous les projets (`p.GLOBAL` : colonne Projet, Toutes · Mes soumissions, « Nouvelle soumission » choisit l'affaire ; remplace la colonne des affaires). Copie d'avant : `subgestion3/_backup_20261104_avant_visuel_appels_offres/`.
  **Exemple** (`sgSoumExemple(p)`, liste ▸ ⋯ ou page vide ; un seul par projet, version « EXEMPLE ») : CFC 271 Plâtrerie, chapitre libre, 9 articles de quantité, conditions rabais / escompte / TVA, critères et notes,
  trois entreprises fictives (`contactowner` masqués, `ISHIDDEN`, jamais de faux prix sur de vraies entreprises), prix, comparatif créé par le transfert du moteur (`svcTransferDoc`), entreprise proposée. Textes écrits pour l'exemple, aucun texte de catalogue.
  **Soumission ouverte = présentation du devis général et du contrôle des coûts (14.11.2026, Paulo : « modifie le visuel de la page soumission lorsque l'on sélectionne un
  cfc, pour être identique à celui de devis général ou contrôle des coûts »)** : `habiller` refait (`sg3_soumission.js`), mêmes fonctions et mêmes données ; elle remplace le
  bandeau au CFC, le parcours à carrés, la barre « ‹ Liste · Fichier · Paramètres » et le menu de gauche décrits ci-dessus. Bandeau jaune comme le devis : numéro du PROJET en
  grand, « Soumission · stade · statut », titre = CFC et lot, projet · maître de l'ouvrage · version · modification ; à droite « ‹ Soumissions du projet » (`svClose`, toujours
  vers la page du projet ▸ Soumission si le projet est permis) et « Lecture seule » (raison en infobulle). Chiffres (`chiffres(X)`, sept par articles, cinq pour un descriptif) :
  Devis général du lot (`appelOffres.montantDG`, lien « définir » → `svDlgMontantDG`), Appel d'offres (articles ou lignes du descriptif, date de dépôt des offres), Entreprises
  (offres chiffrées), Offre proposée (net de l'entreprise proposée, `netEnt` : comparatif choix des articles s'il a été modifié, sinon comparatif des offres — négocié s'il existe
  —, sinon comparatif bref), Écart au devis (rouge = dépassement, vert = économie), Contrat et Métré nets (`svdTotals` des étapes D et I) ; tenus à jour pendant la saisie des
  prix (500 ms après un changement). **Onglets = étapes de l'arbre** (`SV_TREE` tel que la soumission ouverte le règle : 10 étapes par articles, 3 pour un descriptif) : un clic
  ouvre « Éditer » de l'étape (`noeudPrincipal`), étape sans contenu atténuée (`etVide`). Dessous, la **ligne des éléments de l'étape** (Conditions générales · Soumission ·
  Documents ; Éditer · Documents · Négociation · Courriers de refus · Descriptif…) et, à droite, le plein écran du devis (toute la soumission, bandeau masqué, chiffres réduits,
  Échap ; `box._plein`, état `ED`) — celui du moteur, limité au tableau, est masqué (`SVD_UI.full` reste faux). Le menu de gauche et la barre du moteur sont masqués, pas
  retirés (l'arbre est toujours redessiné ; un onglet appelle `X.go(clé)`). « Fichier » (Enregistrer, Fermer…) n'est pas repris, comme dans le devis et le contrôle des coûts :
  chaque modification est enregistrée, le retour ferme la soumission, ⌘S enregistre toujours ; « Paramètres » (Présentation… : aucune commande livrée, entrée grisée) ne revient
  que si une de ses commandes existe. Onglets à 16 px d'écart : dix étapes sur une ligne dès 1040 px de zone, deux lignes en dessous et dans les visuels à l'essai ; aide au
  clavier de la barre (`.sgcp-aide`) à la ligne si la place manque. Écrans Documents des étapes : mis à la mise en forme des documents du devis le lendemain (paragraphe
  suivant). Vérifié le 14.11.2026 sur 99TST (aperçu de travail) : les 27 écrans de la soumission 201.1, une soumission sous forme de descriptif, plein écran, retour, lecture seule,
  saisie d'un prix, six visuels, balayage des 121 écrans, `nas/nettoyer.py`. Copie d'avant : `subgestion3/_backup_20261114_1836_avant_soumission_onglets/`,
  `SUBGestion3_backup_20261114_1836_avant_soumission_onglets.html`.
  **Documents de la soumission à la mise en forme des documents du devis (15.11.2026, bloc 53, `subgestion3/sg3_soum_docs.js`, concaténé en dernier ; Paulo : « Oui, les
  Documents »)** : les 16 écrans de documents d'une soumission (Documents de chaque étape, Lettres d'accompagnement, Négociation, Courriers de refus, Descriptif par entreprise)
  = un titre de section sur filet noir, une ligne par document — titre, état (« Pas encore créé » / « Document créé » · « sans PDF » / « PDF créé : nom » · situation de
  l'offre · expédition · remarque), actions en texte (Ouvrir ou Créer le document, Créer le PDF, Ouvrir le PDF, Note d'expédition…, Informations de l'entreprise…, Utiliser pour
  tous, Supprimer le document ; mêmes colonnes d'actions sur toutes les lignes) —, puis « Fichiers PDF » avec le registre daté du devis (Créé le, Validé le, Par, Commentaire,
  Valider ▾, Archivés, Effacés) ; « Fonctions ▾ » du titre = fonctions de tout l'écran (copier, CSV, supprimer tous les documents). Le moteur garde tout : son écran est dessiné
  puis masqué (`.sgsd-x`), `lire(X)` reconnaît ses trois formes de tableau à leurs titres de colonnes (F « Désignation | Document disponible | Indications », T « Type de
  document », E « Entité » ou « Contact »), `lignes` en tire les lignes, et chaque action appelle la sienne : double-clic de la ligne du tableau (ouvrir, créer), entrée de ses
  menus Editer / Effacer / Fonctions pour la ligne choisie (droits de l'ancien logiciel : `ch08bGuardItems`). ⚠ Bloc piloté par les LIBELLÉS du moteur (titres de colonnes,
  « Editer », « Effacer le document », « Note d'expédition… », « Informations de l'entreprise », « Utiliser ce document pour tous ») : les changer dans `DeltaSub.html` demande
  d'adapter `lire` et `RE` ; écran non reconnu → celui du moteur reste. **PDF enregistrés (nouveau : le moteur les annonçait « au lot 4 »)** : « Créer le PDF » → nom proposé
  « <CFC> <document>[ - <entreprise>].pdf » et commentaire (`ch03bNouveauPdfDlg`), document fait sans être affiché (`capturer` : visionneuse du moteur ouverte masquée
  `.ov.sgsd-cap` puis refermée — cadre `_sgimp` du bloc 31 —, ou visionneuse commune `sgVisionneuse` interceptée : cahier complet, conditions générales, tableau comparatif,
  descriptif d'une soumission écrite ; un message du moteur, « Vous devez préalablement définir une entreprise. », reste affiché et arrête la création ; une création à la fois,
  `U.occ`), dépôt par `ch03aDeposer` dans `Construction/Devis/devis18/<projet>/<soumission>/<clé de l'élément>` (`ch03aDossier('soumission', …)` du moteur ; clé =
  `tenderDocuments`, `tenderingLetters`, `priceComparisonDocuments`, `travailNego`…) avec `GENRE_DOC` = « soum:<ligne> » (`desc`, `order`, `work`, `cg`, `cahier`, type du
  document, `ent:<contactId>`). « Ouvrir le PDF » : le validé le plus récent de la ligne, sinon le plus récent en cours. Registre daté et archive définitive : ceux du devis,
  étendus dans `sg3_devis.js` (`PDF_SOUM` dans `M.reg()` et `PDF_FIGE` ; `SGDE.pdf` = {SGPDF, pdfEtat}) — un nom déjà pris donne « (2) », ni remplacement ni suppression
  (Effacés). « Supprimer le document » : règle et question du devis (`effacer` : refusé si la ligne a un PDF en cours ; « La ligne repassera sur « Créer le document »… »).
  Conditions générales et cahier complet : états « Conditions enregistrées » / « Modèle du bureau », « Disponible » / « Conditions : modèle du bureau » (`sgCgDoc`). Page du
  projet ▸ Documents : titres « Soumissions › 201.1 Terrassements › Appel d'offres › Documents » (`sgDossierLib`, `SGSD.libNoeud`). Droits : actions du moteur = ses règles
  (lecture seule, `svCanEdit`) ; PDF = « documents : dépôt » et soumission non verrouillée. Serveur du NAS : rien à changer (`depotfichier`, règle du dépôt par `PROJECT_ID`).
  Le champ `soumissiondoc.pdf` du moteur reste vide (rempli, le moteur refuserait d'ouvrir le document). ⚠ `nas/nettoyer.py` : ne pas écrire dans ce bloc les termes de
  l'ancien logiciel qu'il refuse (arrêt « traces »). Vérifié le 15.11.2026 dans l'aperçu de travail (99TST, exemple 271) : 16 écrans par articles et soumission sous forme
  de descriptif, PDF de tous les types de documents (1 à 10 pages), registre (valider, nom libre « (2) »), suppression puis recréation d'un document, message du moteur, lecture
  seule, six visuels, affichage étroit, version servie (page nettoyée, base de test), balayage des 121 écrans. Copie d'avant :
  `subgestion3/_backup_20261115_0847_avant_documents_soumission/`, `SUBGestion3_backup_20261115_0847_avant_documents_soumission.html`.
  **Contrôle des coûts ▸ Documents : « Devis général » et « Contrôle du coût » de nouveau proposés (15.11.2026, défaut vu en vérifiant le registre)** : depuis que l'onglet
  « Devis général » passe avant « Contrôle du coût » (`SECS` trié, 11.11.2026), `habillerEd` (`sg3_coco.js`) associait les documents de chaque section par leur RANG dans le
  menu du moteur : les deux premiers n'étaient plus reconnus, donc plus proposés dans la ligne de choix de l'onglet Documents ni dans Imprimer ▸ « Documents · … » (ils restaient
  ouverts par Imprimer ▸ « Contrôle des coûts (PDF) » / « Devis général (PDF) »). Association par libellé désormais (`docsIts.find`).
  **Fenêtres ouvertes par « Imprimer » du contrôle des coûts : barre « Document PDF » du devis général (15.11.2026, Paulo : « lorsque je clique sur imprimer dans contrôle des
  coûts, ordres, et arrêté de compte, etc. je souhaite la même barre de fenêtre que devis général »)** : `vueDocG(D,cfg)` (`sg3_devis.js`) accepte `cfg.barre:'pdf'` — en-tête de
  la visionneuse commune (`.sglv-tete` de `sg3_lecteur.js` : n° du projet, « Document PDF », « <document> <n°> <désignation> », « n pages · format · taille », chiffre Pages,
  Imprimer, Télécharger, Fermer) à la place du bandeau des documents (État, PDF ▾, Partager ▾) ; le volet Réglages reste (son bouton Fermer est masqué : `.sgdv.sgdv-pdf`),
  « Télécharger » = le PDF affiché, « <titre>.pdf » (`courant`, tenu à jour après chaque réglage). Demandé par `o.sgBarre` du descripteur du document ou `E.sgBarre` (`vueCoco`
  de `sg3_coco_docs.js`), par `X.sgde.barre` (document du devis ouvert depuis le contrôle des coûts : `dgDuDevis`), et d'office pour `comptesVue` / `tableVue`. Concerne
  Imprimer ▸ « Contrôle des coûts (PDF) », « Devis général (PDF) », « Liste des mutations (PDF) », « Liste des adjudications (PDF) », « Rapport des paiements (PDF) », « Comptes
  d'entreprise (PDF) », « Ordres de paiement (PDF) », « Arrêtés de compte (PDF) », « Ordre de paiement n° … (PDF) », « Bon de paiement n° … (PDF) ». Les mêmes documents ouverts
  par l'onglet Documents ▸ Ouvrir gardent la barre des documents (État, PDF ▾, Partager ▾), comme dans le devis (choix fait sans demande : à confirmer). Vérifié dans les six visuels.
  **Ordre de paiement : statut « Débité » retiré de la liste (15.11.2026, « supprimer de la liste débité »)** : fenêtre « Ordre de paiement » de l'onglet Ordres de paiement
  (`edO` de `ccOrders`, moteur) — enveloppe de `dialog` dans `sg3_coco.js` (fenêtre de ce titre dont une liste contient `enTraitement` et `debite`) : En traitement, Contrôlé,
  Transmis ; un ordre déjà « Débité » garde l'option (sinon l'ouvrir changerait son statut). Le statut « débité » des paiements (`PAY_ST`) n'est pas touché. DeltaSub.html seul :
  liste d'origine.
  **Chiffre « Variation TTC » (15.11.2026, « remplacer mutation TTC par variation TTC »)** : bandeau du contrôle des coûts ouvert, ex-« Mutations TTC » (somme des mutations :
  transferts, modifications, renchérissement = DG révisé − devis général) ; la colonne « Mutations TTC » du tableau et la liste des mutations gardent leur nom.
  **Colonnes par onglet : Ordres de paiement, Arrêtés de compte, Comptes d'entreprise (15.11.2026, Paulo : « dans la fenêtre affichage, adapter aux colonnes par éléments, dans
  ordres, arrêté de comptes, contrôle du coût, etc. ; les colonnes qui peuvent s'afficher ne sont pas les mêmes ; adapte par éléments selon les colonnes possibles dans delta
  project »)** — dans ces trois onglets, « Présentation » ouvrait encore la fenêtre du contrôle du coût (ses 177 colonnes, couleurs des écritures), sans effet sur leur tableau.
  (Ordres de paiement : menu « Présentation » retiré le même jour à la demande, colonnes fixes au Standard — paragraphe « Onglet Ordres de paiement allégé » plus bas.)
  Ils ont maintenant le menu des listes des écritures (Standard · présentations enregistrées · Personnalisée (non enregistrée) · Personnalisé … · Enregistrer la présentation … ·
  Gérer les présentations … · Récupérer d'un autre projet …) et chacun son catalogue (`LCLE`, `LSIG`, `LDEF`, `LVAL`, `LENT`, `SOMME` de `sg3_coco.js` ; fenêtre `ccAffichage`
  option `liste`, onglet Colonnes seul) : les colonnes que l'ancien logiciel propose pour ce tableau (relevé du 15.11.2026), plus celles que l'écran de l'app avait déjà.
  **Ordres de paiement** — tableau des paiements de l'ordre choisi (la liste des ordres, à gauche, reste fixe comme dans l'ancien logiciel) : N° du lot, Bénéficiaire,
  N° Paiement, Paiements à ce jour, Contrats + avenants TTC, Paiements TTC (les six colonnes de l'ancien logiciel, ni HT ni TVA) ; ses options d'affichage sont ici des
  colonnes (Lot d'adjudication, Date pmt, Compte d'entreprise = IBAN du bénéficiaire) ; Statut (écran de l'app). Paiements à ce jour et Contrats + avenants = valeurs de
  l'ordre imprimé (`ch01dPrevPays`, `ch01dCtrSum`, même arrondi). **Arrêtés de compte** : N° (numéro de la garantie = n° de l'arrêté), N° du lot, Lot d'adjudication,
  Entreprise, Statut, Genre, Montant, Début et Échéance de la garantie (ancien logiciel) ; Date et Facture finale nette (écran de l'app). **Comptes d'entreprise** : l'app a une
  ligne par entreprise, l'ancien logiciel détaille le compte de l'entreprise choisie (contrats, avenants, paiements, totaux) — repris : N° du lot, Lot d'adjudication, CFC,
  Numéro du contrat (listes), Compte d'entreprise, et les 24 montants du compte (contrats, avenants, contrats + avenants, paiements, sur contrat, hors contrat, renchérissement,
  contrat − paiements sur contrat ; TTC, HT, TVA) ; pas repris, faute de lignes d'écriture : ouvrage, localisation, dates, statuts, niveau des prestations, descriptifs,
  n° et genre de paiement, n° d'ordre, n° de facture. **Standard = celui de l'ancien logiciel pour les ordres et les arrêtés** (Paulo, 15.11.2026, à la question posée :
  « Oui, par défaut » ; `LSTD`, `lstd(sec)`) : paiements de l'ordre — N° du lot, Bénéficiaire, N° Paiement, Paiements à ce jour, Contrats + avenants TTC, Paiements TTC (plus
  de « Statut » d'office) ; arrêtés — N° du lot, Entreprise, Genre, Montant, Début et Échéance de la garantie (plus de n° de l'arrêté, Date, Statut ni Facture finale nette
  d'office : colonnes à cocher dans « Personnalisé … ») ; un contrôle des coûts sans colonnes enregistrées prend ce Standard, les anciennes colonnes de l'écran choisies à la
  main sont une présentation personnalisée ; comptes d'entreprise : colonnes d'origine de l'écran. Enregistrement comme les
  listes : `C.listeColonnes.ordres | arretes | comptes` (clés dans l'ordre), `C.listePresentations`, `C.listePresActive`. Pied du tableau : « Total » sous chaque colonne de
  montant (Ordres : remplace la carte « Total … CHF » du moteur ; Paiements à ce jour et Contrats + avenants ne sont pas additionnés). `grid` enveloppé : un tableau déjà réglé
  et redessiné par un tri sur un titre de colonne est reconnu (`o._sgL`) — le pied restait absent après un tri dans les listes aux colonnes personnalisées ; l'ordre choisi dans
  la liste de gauche le reste quand l'onglet est redessiné (`OSEL`, `ordreGarde` : le moteur repartait sans ordre choisi après chaque modification). Les documents PDF
  gardent leurs colonnes ; copie et CSV suivent les colonnes affichées. Devis général et Contrôle du coût : menus inchangés (ils avaient déjà leurs colonnes). Vérifié le
  15.11.2026 dans un onglet à part (base de test, un décompte final : 19 ordres et 239 paiements — valeurs égales à celles de l'ordre imprimé —, 22 arrêtés, 51 entreprises : TTC = HT +
  TVA, totaux = chiffres du bandeau) et sur 99TST ; enregistrer / gérer / reprendre une présentation ; balayage des 121 écrans ; `nas/nettoyer.py` ; `sonde_chrome.sh`.
  **Onglet Ordres de paiement allégé (15.11.2026, trois annotations « supprimer » de Paulo)** : barre du haut sans « Nouvelle écriture » ni « Présentation »
  (`.sgce.ord` : `.sgce-new`, `.sgce-pres` et leurs séparateurs masqués ; un ordre se crée par le « + » de la liste, ses paiements par « Nouveau ») — il reste Imprimer,
  Fonctions, plein écran ; le tableau des paiements de l'ordre a donc des colonnes fixes, toujours le Standard (`LFIXE` : des colonnes enregistrées avant sont ignorées ;
  le catalogue reste dans `LDEF`, il fournit « Paiements à ce jour » et « Contrats + avenants TTC »). Le bénéficiaire prend la place restante et les montants 120 px : les six colonnes
  et le total tiennent dans le panneau. Bouton « Documents ▾ » du panneau des paiements (anciens documents du
  moteur) retiré : « Imprimer ▾ » prend sa place (`ordImp` : `bD.replaceWith(b)`). Clic droit dans cet onglet : menu commun des tableaux (boutons du panneau, copie) — les
  entrées « Éditer / Supprimer l'écriture » et « Nouvelle écriture » ne s'appliquaient ni à un ordre ni à ses paiements.
  **Fonctions de cet onglet (même jour, Paulo : « Oui, retirer »)** : plus d'« Éditer l'écriture » ni de « Supprimer l'écriture… » (un ordre se modifie et se supprime
  par les boutons de sa liste, ses paiements par « Supprimer » du panneau) ; le menu = Copier la liste des ordres, Copier les paiements de l'ordre n° …, Exporter la liste des
  ordres en CSV …, Exporter les paiements de l'ordre n° … en CSV … (`ordFonctions` de `sg3_coco.js` ; entrées des paiements grisées sans ordre choisi ; fichiers
  « Ordres_de_paiement_<projet>_<date>.csv », « Paiements_ordre_<n°>_<projet>_<date>.csv »). Les entrées « Copier le tableau » et « Exporter en CSV » du moteur visaient la
  grille de l'éditeur, vide dans cet onglet, et ne faisaient rien : les deux tableaux du dernier dessin sont gardés (`OSEL.g` liste des ordres, `OSEL.gp` paiements de
  l'ordre choisi) et passés à `copyTable` / `csvTable` — copie et CSV suivent donc les colonnes et le tri affichés. Les autres onglets gardent leur menu.
  **Arrêtés de compte ▸ Imprimer : la liste et l'arrêté choisi (15.11.2026, Paulo : « ajouter l'impression de la liste et les arrêtés de compte individuels lorsqu'un
  arrêté est sélectionné »)** : menu Imprimer de l'onglet = « Liste des arrêtés de compte (PDF) » (ex-« Arrêtés de compte (PDF) » : même document, `TABLE_SEC` → `tableVue` ;
  son titre dans le PDF reste « Arrêtés de compte ») et, quand un arrêté est choisi dans le tableau (`CCV.detSel` de sorte `arr`), « Arrêté de compte n° … · <entreprise>
  (PDF) » (`arrImp`, `arrChoisi`, `arrLib`, `ouvrirArrete` de `sg3_coco.js`) : le document de cet arrêté — celui de Documents ▸ Arrêtés de compte, `cocodoc`
  <id>/finalpayment/<réf>_<contact>, dessin « Grand chiffre » — dans la fenêtre à la barre « Document PDF », volet Réglages : Arrondir les conditions, Afficher le total
  arrondi, Inclure le paiement final (coché d'office ; la question que le moteur pose avant l'ouverture n'est pas posée ici). Pas encore créé : créé d'office sous le nom
  « Arrêté de compte » (`ch01aNew`, `fixe`, premier modèle), comme l'ordre de paiement ; en lecture seule : message, rien n'est créé (document déjà créé : il s'ouvre).
  Sans arrêté choisi : la liste seule (pas d'entrée grisée). L'onglet Ordres de paiement garde « Ordres de paiement (PDF) ». Vérifié le 15.11.2026 hors de l'aperçu (base de
  test, un décompte final, 22 arrêtés) : menu sans et avec choix, fenêtre (2 pages), solde avec et sans le paiement final, seconde ouverture sans nouvelle création, lecture seule,
  liste, autres onglets, `nas/nettoyer.py`, `sonde_chrome.sh`. Défaut ancien relevé, non corrigé : Fonctions ▸ « Copier le contenu du tableau » des arrêtés, quand
  Outils ▸ Adresses est sur deux lignes ou complètes — la cellule Entreprise garde ses retours à la ligne et chaque arrêté est copié sur plusieurs lignes (`tableText` du
  moteur ne met entre guillemets que pour le CSV, qui est juste).
  **Ordre de paiement et bons de paiement dans un seul document à imprimer (15.11.2026, Paulo : « activer l'impression des bons de paiement de l'ensemble des bons de
  paiement de l'ordre de paiement », « regrouper les deux dans un seul document à imprimer », « ajoute une option ordre et une option bon »)** : Imprimer ▾ du panneau des
  paiements = « Ordre de paiement n° … et bons de paiement (PDF) » (plus « Bon de paiement n° … (PDF) » seulement quand un paiement est choisi ; plus d'entrée grisée
  « choisir un paiement »). Fenêtre de l'ordre (barre « Document PDF », descripteur `o.sgLot`) : l'ordre de paiement, puis le bon de chaque paiement de l'ordre dans
  l'ordre des numéros de paiement, chacun avec sa propre numérotation de pages (documents signés séparément) ; même dessin que l'ordre et le bon ouverts seuls (`decOctets`),
  assemblés par pdf-lib (`lotOctets`, `bonsOctets`, `lotDe` de `sg3_coco_docs.js`). Réglages ▸ Affichage : « Ordre de paiement », « Bons de paiement » — cochés d'office, au
  moins l'un des deux reste coché ; enregistrés dans le document de l'ordre (`cocodoc.options.sgPdf.lotOrdre`, `lotBons`). Rien d'autre n'est écrit : un bon dont le document
  n'est pas encore créé est dessiné avec le modèle qu'« Ouvrir » prendrait (`ch01aTplPick`, sans question), à défaut sans modèle. L'ordre ouvert par l'onglet Documents reste
  l'ordre seul (et « Créer le PDF » aussi). Durée : environ 0,3 s et 60 Ko par bon (ordre de 2 paiements : 2 s ; cas extrême de la base de test, 169 paiements : 45 s,
  183 pages, 10 Mo — chaque bon porte ses polices ; à dessiner en une seule passe si le besoin se présente).
  **Onglet Documents du contrôle des coûts (15.11.2026, six annotations de Paulo ; `sg3_coco.js`, section « Onglet Documents », et `sg3_coco_docs.js`)** —
  **Fichiers déposés** (« ne comprend que les fichiers importés hors de l'app ; ne pas afficher les documents se trouvant dans les sections ; le cas échéant créer des titres
  par type de document ») : la liste du moteur (`ccDocsDraw`) montrait tout le dossier du contrôle des coûts, documents `.dpdoc` et PDF de chaque rubrique compris. Gardés
  (`ftGarde`) : le dossier `coco/documents` (dépôts faits ici) et `coco/entrepreneurInvoices/<n° de paiement>` (factures d'entreprise jointes aux paiements, reprises de l'ancien
  logiciel ; colonne « Rattaché à » : paiement et entreprise). Un titre par type (`ftType`, `FT_TYPES` : Garanties, Factures d'entreprise, Contrats et avenants, Offres, Bons et
  ordres de paiement, Arrêtés de compte, Correspondance, Procès-verbaux, Plans, Photos, Autres documents) : type choisi à la main (clic droit ▸ Type de document, champ
  `depotfichier.TYPE_DOC`, aussi pour plusieurs fichiers choisis), sinon sous-dossier de `documents`, sinon reconnu au nom du fichier (`FT_MOTS` ; « Plan de situation » → Plans),
  sinon Autres documents ; ordre fixe (type, nom), plus de colonne « Dossier ». Les documents et PDF des rubriques restent dans leur rubrique.
  **Tableau de la rubrique sous la ligne de son document** (« déplacer sous liste d'adjudications », « déplacer sous liste des paiements ») : dans toute rubrique où le
  document de liste vient en premier (Adjudications, Paiements, Mutations, Arrêtés de compte), l'ordre est : ligne du document, titre et tableau, « Fichiers PDF · <document> »,
  puis le document de la ligne choisie. Le panneau du moteur se redessine en vidant son contenu : rien n'y est déplacé, l'ordre d'affichage est donné par CSS
  (`decoDocs` pose `.sgce-fr`, `.sgce-p1` — `display:contents` —, `.sgce-o2`, `.sgce-o3` ; `order`). Ordres de paiement et Comptes d'entreprise (tableau en premier) : inchangés.
  **« Liste des paiements »** (« remplacer par liste des paiements ») : ex-« Rapport des paiements » — ligne de l'onglet Documents, Imprimer ▸ « Liste des paiements (PDF) », nom
  des nouveaux documents, titre du PDF, sujet d'un envoi (`LISTE_DOC`, enveloppe de `ch01aPanel`, `CH03D_SUJET`, `titreDe`) ; un document déjà créé sous l'ancien nom par défaut
  est affiché et imprimé sous le nouveau, sans rien réécrire (`NOM_ALIAS`, `aliasDoc`) ; son nom de fichier PDF proposé reste l'ancien.
  **« Bons de paiement »** (« modifier le nom de rapport de paiement par bon de paiement », « je souhaite créer des fichiers pdf des bons de paiement individuels ou groupe de
  bons ») : tableau des paiements de Documents ▸ Paiements, à choix multiple (Cmd-clic, Maj-clic) ; boutons Ouvrir (les bons choisis dans la visionneuse, un seul document),
  Créer le PDF (un paiement : fenêtre « Nom du fichier » avec commentaire ; plusieurs : « Un seul PDF pour les n bons … » ou « Un PDF par bon (n fichiers) », noms « Bon de
  paiement n° <n°> - <entreprise>.pdf »), Ouvrir le PDF (validé le plus récent, sinon le dernier). PDF rangés dans `coco/payments/bons` avec `GENRE_DOC` « bon:<id> » ou
  « bons:<id>,<id>… » ; registre daté « Fichiers PDF · Bons de paiement » sous le tableau (Valider ▾, Archivés, Effacés ; archive définitive : nom déjà pris → « (2) ») ;
  colonnes Bon de paiement PDF (✓ et date du dernier), Validé le, Commentaire ; colonne « Annexe PDF à la facture » (toujours vide) retirée. Un bon est dessiné pour l'ordre qui
  contient le paiement ; paiement hors de tout ordre : bon sans ordre (`bonOctets`, `bonsPdf`, `assembler` de `sg3_coco_docs.js`). Droit : « documents : dépôt » et contrôle des
  coûts modifiable. **Comptes d'entreprise** (« indiquer dans les colonnes si le document a été créé, commentaires, etc. ») : colonnes Document (✓ et nom, ou « pas encore
  créé »), PDF créé le, Validé le, Commentaire (du PDF le plus récent : `colsPdf`, `pdfRecent`) pour chaque entreprise. Vérifié le 15.11.2026 dans un Chrome sans fenêtre
  (`chrome_pilote.py` du skill de vérification, base de test) : dépôts et types, PDF groupé et un par bon, doublon « (2) », document « ordre + bons », captures des cinq
  écrans, six visuels, balayage des 121 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`.
  ⚠ Le relevé du 15.11.2026 a lu le code du logiciel installé (fichiers de travail supprimés ensuite, rien dans le dépôt) : à rapprocher du plan de conformité du 25.10.2026
  (`MISE_EN_CONFORMITE_DELTAPROJECT.md`, non versionné) — signalé à Paulo. Copies d'avant : `subgestion3/_backup_20261115_1148_avant_barre_impression_colonnes/`,
  `SUBGestion3_backup_20261115_1148_avant_barre_impression_colonnes.html`.
- **Descriptifs & devis au graphisme de l'app (05.11.2026, bloc 37, `subgestion3/sg3_devis.js`, concaténé en dernier ; Paulo : « reproduire graphiquement ce chapitre comme tout le reste de l'app, améliore pour rendre plus lisible et simple à utiliser »)** :
  moteur inchangé, DeltaSub.html seul garde ses écrans. Liste (`VIEWS.devis` sans document ouvert, tous les projets, et `ch02dDomain`, page du projet) : page `monter` comme la Soumission — bandeau, chiffres, Tous · Mes devis (tous les projets), statuts, recherche, tableau
  où le total TTC est visible ; clic = ouvrir (`ch02dOpen`, retour à l'écran d'origine ; le 2e clic d'un double-clic d'habitude est ignoré, 450 ms), clic droit = en-tête, dupliquer, dupliquer et modifier la subdivision, supprimer ; ⋯ = documents supprimés, importer, copie, CSV ; un devis créé s'ouvre aussitôt. Devis ouvert (`dvEditor` enveloppé,
  `habiller` : éléments du moteur déplacés tels quels dans `.sgde`, enveloppe ; #main ne porte aucune classe) : bandeau jaune (projet, statut, version, retour), chiffres (Total TTC, HT, TVA, Soumis aux honoraires, Positions chiffrées), onglets **Devis · Documents** (« Positions » renommé « Devis » le 07.11.2026, à la demande). Devis : tableau sur toute la largeur (`deco` après chaque dessin, MutationObserver sur `X.rp` : largeurs `LARG_POS`, niveaux `sgde-n1..4`, % ; N° et Désignation restent visibles au défilement horizontal), **CFC** Tout · 3 · 2 · 1 chiffres (libellé « Détail » renommé « CFC » le 07.11.2026, à la demande) (`sg3_devis_niv`, remplace « Seulement positions de 1 à 3
  chiffres » ; lignes masquées par classe, Copier et CSV ne prennent que les lignes affichées ; une position masquée perd la sélection, sauf si elle vient d'être choisie dans le plan CFC : le détail repasse alors sur Tout, sans changer le réglage mémorisé), barre réduite : **Liste CFC** (ex-« Ajouter une position », renommé le 07.11.2026 ; ouvre le plan CFC, fermé d'office sauf devis vide, coche sur les CFC déjà présents), Présentation, Imprimer (ex-Documents ▾, sans « [Ancien
  document] » ; depuis le 20.11.2026 : « Devis général (PDF) » seulement), Paramètres, Fonctions (jamais grisé, seul Exporter l'est sur un devis vide ; sous-menus Modifier les montants, **Filtre des ouvrages** (seulement si le devis a des ouvrages : menu du moteur `ch02aFilterMenu`, sinon `ch02aFilterDialog`), Exporter ; `fonctions()` reprend les menus du moteur par `_sgB`) ; boutons Modifier, Supprimer et Filtre retirés de la barre le 07.11.2026 (« supprimer », annotations de Paulo ; `X.bFil` reste hors de la page, tenu à jour par le moteur) : double-clic = calcul, **clic droit sur une position** = Ouvrir le calcul, Supprimer la position… (confirmation du moteur), Liste CFC ; ↑ ↓ et Entrée dans le tableau. Documents (`docsLignes` après `ch02cDocPane`) : une ligne par document avec ses actions, puis Fichiers PDF. **« Supprimer le document » direct (10.11.2026, Paulo : « lorsque le document est créé, je souhaiterais
  pouvoir le supprimer pour que tu affiches créer document à nouveau », choix « bouton direct »)** : lignes Devis descriptif et Honoraires — bouton dans la ligne (grisé tant
  que le document n'est pas créé) au lieu de Supprimer ▾ ▸ « Effacer le document … » ; `supDoc` = ch02cErase avec un message clair (« La ligne repassera sur « Créer le
  document » … Les fichiers PDF déjà créés sont gardés »), refusé s'il reste le PDF du document ; « Supprimer le PDF » à côté seulement si ce PDF existe. **Puis « appliquer à
  Devis général » (même jour)** : même cycle sur la ligne Devis général — état gardé dans le devis (`reglages.dgDoc` : true créé, false supprimé ; sans choix, un
  document de l'ancien logiciel enregistré pour la ligne 0 compte comme créé : `dgCree`) ; « Pas encore créé » → « Créer le document » (`dgCreerDoc` : enregistre
  l'état puis ouvre le document ; « Créer le PDF » grisé avant) → « Document créé », « Ouvrir » ; « Supprimer le document » (`supDG`, même message) → de nouveau
  « Créer le document ». Rien d'autre n'est écrit (le document reste dessiné par l'app) ; Imprimer ▸ « Devis général (PDF) » de l'onglet Devis n'en dépend pas ; un
  profil en lecture seule ne peut plus ouvrir un devis général « pas encore créé » depuis cette ligne (comme les deux autres lignes). Fenêtre « Calcul pour <CFC> »
  (`ch02aCalc` enveloppé, `habCalc`, classes `sgdc-*`) — **proposition 2 « Tableur » (07.11.2026, Paulo : « modifier le design de la fenêtre, 5 versions », puis « applique proposition 2 » ; maquettes : `subgestion3/_backup_20261107_maquette_calcul/`)** : bandeau jaune avec le total TTC en grand (HT, TVA au taux des lignes, coût fixé dessous ; totaux lus dans la boîte du moteur, cachée), réglages de la position dans une bande grise sous le bandeau (sous les onglets d'ouvrages : ils sont propres à l'ouvrage), barre Insérer · Effacer | Haut · Monter · Descendre · Bas | Fonctions · Fixer le coût (`OUT_CALC`, icônes au trait) et à droite la cellule active (`.sgdc-ref` : L<n> · colonne · contenu), grille de tableur (numéros de ligne par compteur CSS dans la 1re cellule, en-têtes groupés Quantité formule → résultat · unité / Prix HT · TTC · TVA, `TH_CALC` : Formule, Résultat, HT, TTC, TVA %, Montant TTC ; champs pleine cellule sans cadre, cellule active encadrée de bleu nuit, résultat et montant calculés sur fond gris, ligne choisie sur jaune pâle et numéro en bleu nuit, variante en gris et montant barré), pied du tableau Total HT / TVA / Total TTC (+ coût fixé) avec « n lignes · variantes », descriptif, aide au clavier dans le pied de la fenêtre ; bouton ◂ des honoraires = chevron (pourcentages usuels 100 / 90 / 50 / 0 %). Aucun changement de fonctionnement (mêmes éléments du moteur, mêmes gestionnaires). Relecture contradictoire du 07.11.2026 (9 défauts confirmés, corrigés) : réglages déplacés dans le DOM avant la barre (`host.insertBefore(opts,out)`, ordre de Tab = ordre affiché), cellule active ignorant le champ détaché et rafraîchie après chaque redessin, coût fixé en grand (« Coût fixé TTC », lignes dessous) et ouvrage nommé (« Total TTC · RE »), tableau en `border-collapse:separate` (filets de l'en-tête figé gardés au défilement ; 2e rangée de titres figée sous la 1re, hauteur mesurée), barre sans retour à la ligne (cellule active qui rétrécit), flèche de la liste des unités au survol, titres sans capitales ni chasse fixe dans tous les visuels, couleurs par jetons. Avant : bandeau jaune avec les totaux, tableau qui tient dans la fenêtre, Fonctions et Fixer le coût avec les outils, options groupées ; **le curseur reste dans le tableau** (le moteur redessine tout à chaque modification : Tab, Entrée, clic gardent le champ suivant, `rep` ; la quantité calculée n'a pas de champ, on passe à la cellule suivante), une ligne insérée reçoit le focus, la ligne choisie suit le curseur (« Effacer la ligne » agit sur la ligne où l'on est), les outils valident d'abord la saisie en cours sans perdre le clic, le clavier et Échap restent dans la fenêtre ; position vide : focus sur « Insérer une ligne ».
  Filtre, Paramètres, Remarques préliminaires, fiche du devis, Navigateur : fenêtres du moteur inchangées. Styles `#sgde-css`. Débogage `window.SGDE`. Copies d'avant : `subgestion3/_backup_20261105_avant_devis/`, `SUBGestion3_backup_20261105_avant_devis.html`.
  **Lignes de calcul (07.11.2026, Paulo : « le calcul des prix ne s'affiche pas »)** : Présentation ▸ « Toutes les colonnes avec le calcul de prix » (mode 3) — le moteur écrit
  chaque ligne de calcul dans les colonnes Commentaire et Descriptif, hors de l'écran depuis la nouvelle mise en page ; `deco` (`calc`) la montre sous sa position : texte de la ligne
  (et ouvrage s'il y en a plusieurs) dans la désignation, en retrait, puis « quantité unité × prix unitaire HT » dessous, alignés à gauche, en gris italique (demande de Paulo),
  montants HT / TVA / TTC dans leurs colonnes (`dvLine`, arrondi du devis) ; Commentaire et Descriptif vides sur ces lignes. Copie, CSV et impressions inchangés (données du moteur).
  **Signe « > » devant chaque ligne de calcul (11.11.2026, Paulo : « ajouter > », comme les écritures du contrôle des coûts)** : « > » dans la désignation, la
  formule « quantité × prix » alignée sur le texte dessous (`.sgde-ddv .m`, grille) ; écran seulement (PDF du devis : filet de calcul inchangé).
  **Plein écran (07.11.2026, « un bouton comme dans soumission »)** : icône au bout de la barre (`.sgde-pl`, après Fonctions) ; le devis couvre la fenêtre (`.sgde.sgde-plein`,
  fixe, z-index 800 comme la soumission — fenêtres et menus du moteur au-dessus), bandeau masqué, chiffres réduits ; gardé pendant la séance (`PLEIN`) ; Échap (écouté en capture :
  une fenêtre ouverte se ferme d'abord, sans quitter le plein écran) ou le même bouton pour revenir.
  **Icône du plein écran dans toute l'app (07.11.2026, Paulo : « modifie le logo plein écran dans toute l'app, fais 5 propositions » ; choix : 1 « Coins de cadrage »)** :
  `NXI.plein` (coins ouverts = entrer) et `NXI.pleinq` (coins repliés = bouton actif, quitter), sg3.js, au lieu du petit carré plein `today` (qui reste pour « Aujourd'hui »).
  Boutons : Devis général (`.sgde-pl`, sg3_devis.js), Soumission (bouton du moteur `{i:'today',t:'Plein écran'}` remplacé dans l'enveloppe d'`ibtn` selon `b.on`),
  bascule « ⤢ » de la fenêtre du carnet d'adresses de Facturation (`sgEmoInstaller`, `.sg-plbtn`, état `#adr_pick_w[data-max="1"]` dans fx_theme.css). Icône seule, sans libellé.
  Propositions (12 dessinées par 3 agents, 5 retenues) : `subgestion3/_backup_20261107_maquette_plein_ecran/`. DeltaSub.html seul garde le carré.
  **Colonnes (07.11.2026)** : « Toutes les colonnes » et « Toutes les colonnes avec le calcul de prix » sans les colonnes Descriptif ni Commentaire (Paulo, deux demandes ;
  « Toutes les colonnes » montre donc les mêmes colonnes qu'« Avec colonnes honoraires » ; plus aucun défilement horizontal ; `ch02aDraw` enveloppé, `grid` filtré le temps
  du dessin ; copie et CSV suivent) ; plus de colonne Descriptif : dans « Toutes les colonnes », « … avec le calcul de prix » et « Avec le descriptif », le descriptif de chaque
  position est une ligne juste sous elle, avant ses lignes de calcul (Paulo : « sous le CFC concerné, et pas dans une colonne », puis « ajoute le descriptif sous le CFC » ; lignes
  `dsc` ajoutées aux rangées, texte dans la désignation en gris italique, retours à la ligne gardés, « Desc. » dans la colonne N° à droite, à la hauteur de la première ligne
  (demande du même jour), copie et CSV le gardent ; pas de tri par colonne dans ces trois présentations) ;
  **« Avec le descriptif et le calcul de prix »** (Paulo, 07.11.2026), entre « Toutes les colonnes avec le calcul de prix » et « Avec le descriptif » dans Présentation
  (`presMenu`) : colonnes de « Avec le descriptif », sous chaque position son descriptif puis ses lignes de calcul (rangées ajoutées par l'enveloppe de `ch02aDraw`, mêmes
  colonnes et montants que le mode 3) ; enregistré displayMode 4 + `reglages.affichage.sgCalc` (DeltaSub.html seul : « Avec le descriptif » ; enveloppe de `ch02aSetMode`
  : `sgCalc` retiré quand on choisit une autre présentation).
  Standard et « Avec colonnes honoraires » : sans descriptif ; tous les textes de la désignation (positions de tous niveaux, descriptifs, lignes de calcul) au même bord gauche,
  celui du titre de la colonne « Désignation » (Paulo, 07.11.2026 : plus de retrait par niveau ; la hiérarchie se lit au gras et à la trame des chapitres) ; colonnes fixes N° et Désignation opaques sur toutes les lignes (la règle des lignes alternées de
  sg3.css les rendait transparentes : les montants se voyaient au travers au défilement horizontal), lignes de niveau 1 sur trame bleu nuit pâle sur toute la ligne.
  **Montant saisi encadré (07.11.2026, Paulo : d'abord « une couleur différente pour les chiffres qui peuvent être modifiés », puis, écran de l'ancien logiciel à l'appui, « un
  rectangle pour le montant HT uniquement, adapté au design de l'app »)** : montant HT (sans colonne HT : TTC) des positions qui ont un calcul (`n.leaf`) dans un cadre au filet
  bleu nuit 35 % sur fond bleu nuit 7 % (`td.sgde-saisi::before`), infobulle « double-cliquez » ; autres chiffres en noir ; seulement avec le droit d'écrire (`ecrit()` et
  `ch02aCanEdit`) ; légende « Montant saisi, modifiable (double-clic) » ajoutée puis retirée le même jour à la demande (l'infobulle du cadre le dit).
  **Lignes de calcul dans les colonnes (relecture du 07.11.2026)** : `ligneCalc(X,r)` donne texte, formule et montants (facteur du filtre d'ouvrage comme `dvCompute` ; variante
  et partie « Exclure » entre parenthèses, en italique, mention ; coût fixé signalé) aux colonnes elles-mêmes (enveloppe de `ch02aDraw`) : copie et CSV les contiennent.
  **Plan CFC en groupes de CFC à 1 chiffre (07.11.2026, Paulo : « créer des groupes de CFC à 1 chiffre, permettre de réduire ou agrandir »)** : ordre du plan (0, 00, 000, 01…, 1, 10…),
  flèche sur chaque CFC à 1 chiffre (nombre de CFC du groupe à côté), groupes réduits d'office, ouverts gardés (`sg3_devis_cfc_ouv`), « Tout agrandir · Tout réduire » dans le titre ;
  recherche = tous les CFC trouvés ; double-clic inchangé ; enveloppe permanente de `grid` pour le seul panneau marqué `pane._sgdeX` (`planGroupes`, une seule fois par dessin,
  pas de tri par colonne, CFC choisi puis masqué oublié). Échap en plein écran : vide la recherche du plan, puis quitte le plein écran. **Double-clic dans la liste CFC = ajouter ou retirer, sans fenêtre (07.11.2026, Paulo : « si je clique deux fois dans la liste des CFC je ne veux pas que
  cette fenêtre s'affiche, il faut uniquement copier dans le devis ou supprimer du devis » ; remplace la version du même jour qui ouvrait la fenêtre de calcul)** : CFC absent → ajouté
  (parents manquants compris, `X.dvAdd` du moteur, fenêtre de calcul neutralisée par `SANS_CALC` dans l'enveloppe de `ch02aCalc`), message « Position … ajoutée au devis » ; CFC présent →
  retiré (`ch02aDelPosCalc`, mêmes règles que « Supprimer la position ») : tout de suite si rien ne serait perdu, sinon confirmation « Retirer « … » du devis ? Montant retiré : … CHF TTC »
  (lignes de calcul, coût fixé, descriptif, commentaire ou sous-positions). « + » du plan : ajoute ou choisit, sans fenêtre. Double-clic reconnu par l'app (deux clics sur le même CFC
  en moins de 500 ms, `brancherGroupes`), double-clic natif neutralisé. La fenêtre de calcul s'ouvre par un double-clic sur la position dans le devis ou clic droit ▸ Ouvrir le calcul.
  **Soumis aux honoraires, règle du bureau (07.11.2026, Paulo : « définir tous les postes à 100 % pour les honoraires hormis le CFC 5 et les honoraires ; doit être compris dans le
  montant le CFC 583 »)** : `honRegle(cfc)` = 100 % partout, 0 % pour le CFC 5 et les honoraires (CFC 09, 19, 29, 39, 49, 99 — second chiffre 9 ; 59 est dans le 5), 583 (réserves pour
  imprévus) à 100 %. D'office pour les positions ajoutées depuis la liste CFC (`dvNewParts` enveloppé, `CODE_NEUF`) ; sur demande pour tout le devis : Fonctions ▸ Modifier les montants ▸
  « Soumis aux honoraires selon la règle du bureau … » (entrée retirée le même soir, « supprimer »), ou lien « appliquer la règle » sous le chiffre « Soumis aux honoraires » quand des positions s'en écartent (`horsRegle`) —
  confirmation avec le nombre de positions et le montant soumis avant → après. Les pourcentages restent modifiables position par position (fenêtre de calcul).
  **Honoraires d'architecte repris du contrat signé (07.11.2026, Paulo : « reprends le principe que l'on avait travaillé sur le devis classé dans archives », choix « tout le
  principe »)** : même règle que le devis de Facturation (Archives ▸ Devis : `dvHonContrat`, `dvHonSync`, `dvHonReinit`) — contrats de l'affaire non annulés (`sgContratsDuProjet`),
  version courante si signée, sinon dernière version signée ; contrat partiel (somme des % des phases entre 0 et 100) → extrapolé à 100 % et arrondi au franc. Position CFC 291 tenue à
  jour à l'ouverture du devis (`honSync`) par UNE ligne de calcul marquée `l.sgHon = {v}` (« Contrat d’honoraires signé », TTC du contrat, HT = TTC ÷ (1 + TVA du devis)) : créée si la
  position manque (`honCreer`, `p.sgHon`) ou n'a aucune ligne, mise à jour si la ligne n'a pas été changée (tolérance 0.06 pour l'arrondi du moteur). Jamais : devis validé ou annulé
  (STATECODE 2 / 3 : « figé »), montant modifié à la main (ligne changée, autres lignes ou coût fixé), devis à ouvrages, 291 à sous-positions, profil sans droit d'écriture. Plus de contrat
  signé : ligne reprise retirée si inchangée (et la position créée par l'app si vide). Chiffre **« Honoraires HT »** (après « Soumis aux honoraires ») = montant HT pour 100 % des
  prestations des contrats de l'affaire (comme Facturation : signés ou non), sinon total des chapitres d'honoraires du devis ; sous-titre contrat signé / non signé, % → 100 %, « figé (devis
  validé) », lien « reprendre le contrat » (`honReprendre`, confirmation si des lignes saisies à la main sont remplacées), aussi au clic droit sur la position 291. Essai 99TST (base de test) :
  contrats signés 567'957.40 + 14'539.50 = 582'496.90 TTC ; Devis général validé → figé ; Devis estimatif (ligne saisie à la main) → lien ; brouillon → position 291 créée.
  **Relecture contradictoire du même jour (21 défauts confirmés sur 27, corrigés)** : extrapolation (`honExtra`) — contrats aux phases SIA toutes distinctes = un seul mandat, somme ÷ somme des
  % (exemple : 431–433 + 441–453 → le montant HT du mandat au lieu du double), une phase commune = mandats distincts, chacun ramené à 100 % ; Facturation (`dvHonSync`) garde l'ancien calcul.
  Contrats lisibles seulement (`honOk` : administrateur ou « contrats : lecture », finances non verrouillées) ; `honContrat` = null si les données manquent (jamais lu comme « aucun
  contrat ») ; ligne reprise retirée seulement si un contrat visible n'est plus signé. Aucune écriture sans projet modifiable (`honPeut`, règle du planning). Pas de reprise si la 291 a
  des sous-positions, plusieurs parties, ou si un CFC parent (29) est chiffré (`honAnc`) ; ni si d'autres lignes, un coût fixé ou « Var » sont dans la 291. Ligne ou position retirée à
  la main : pas recréée (`pt.sgHonPose`, `E.sgHon.pose`), lien « reprendre le contrat ». `l.sgHon.k` = montant du contrat (comparaison sans boucle d'écriture). Devis annulé : « figé (devis
  annulé) ». Liens des chiffres visibles en plein écran et sur petit écran (`.s:has(.sgde-hreg)`). Chiffre sans contrat : montant propre de chaque position d'honoraires (sans ses
  enfants). Liste CFC : retrait avec sous-positions toujours confirmé ; clic droit = « Ajouter au devis » / « Retirer du devis ». Débogage : `SGDE.honContrat`, `SGDE.honEtat`.
  **Taux de TVA du document (07.11.2026, Paulo : « affiche la TVA du document »)** : chiffre « TVA 8.1 % » — taux des lignes chiffrées et des coûts fixés (variantes et parties
  « Exclure » non comptées), plusieurs taux listés (« TVA 7.7 · 8.1 % ») ; lignes à 0 % (taxes, émoluments, CFC 51…) hors du libellé, signalées dans l'infobulle ; devis vide : taux par défaut (`ch02aVat`).
  Montant soumis aux honoraires = hors taxe (% × montant HT, `dvCompute`) : chiffre « Montant soumis HT » (d'abord « Soumis aux honoraires HT »), colonne « Montant soumis HT » (07.11.2026, Paulo : « indiquer si HT ou TTC »).
  **Précision du devis (07.11.2026, Paulo : « ajoute le degré de précision du devis devant le total TTC »)** : premier chiffre, étroit (colonne de 86 px), « Précision ±10 % » = « Marge
  d'approximation du DG » des Paramètres (`E.reglages.marge`, textes « [...] » ignorés), sans sous-ligne (« du devis » retiré à la demande) ; vide → « — » et lien « définir »
  (Paramètres, `ch02aSettings`). Texte d'aide sous la recherche du
  plan CFC retiré (« supprimer », même jour). « figé » sous Honoraires HT, la raison en infobulle. Chiffre « Positions » : sous le nombre de positions chiffrées, « sur <total> » en gris toujours visible (« chiffrées » retiré le même soir, « supprimer »), aussi sur écran bas et en plein écran (Paulo, 07.11.2026 : « pour identifier si j'ai des positions vides » ; nombre sans montant en infobulle ; les autres sous-lignes restent masquées sur écran bas). Plus de « CHF » sous les chiffres du devis (« supprimer le CHF dans le devis général », même jour) : seules restent les
  indications utiles (montants exclus, filtre, contrat signé, liens). Chiffre « Soumis aux honoraires HT » renommé « Montant soumis HT » (une seule ligne, comme la colonne) ; « figé » retiré sous
  Honoraires HT (« supprimer », même jour), devis validé ou annulé signalé dans l'infobulle du chiffre.
  **Chiffres toujours sur une seule ligne (même jour, « toujours sur une ligne, pas de renvoi à la ligne »)** : rangée en colonnes fixes (`grid-auto-flow:column`, 1re colonne
  86 px), libellés et sous-lignes sans retour (points de suspension au besoin), montants à taille qui suit la largeur (`container-type:inline-size`, `clamp(11px, 2.4cqi − 5.6px, 22px)` ;
  17 px en plein écran, 18 px sur écran bas) : 13 signes tiennent dans une colonne ; lien « reprendre le contrat » seul sur sa ligne. Vérifié à 800, 1000 et 1440 px.
  **Retour à la page des devis du projet (même jour, « retour à la page des devis du projet »)** : bouton « ‹ Devis du projet » du bandeau et toute fermeture du devis (`ch02aClose`
  enveloppé) → page du projet ▸ Devis général (`nx-pdom` « ID|Devis général »), d'où que le devis ait été ouvert (liste de tous les devis, reprise de session) ; projet non permis
  au profil (`sgProjetPermis`) ou sans projet : retour du moteur (`DV.back`, sinon liste des devis).
  **Réglages dans la fenêtre du document (même jour, « ajouter ce menu pour configurer le devis dans la fenêtre d'affichage PDF »)** : DeltaSub.html — `ch03bView` accepte
  `o.outils(maj)` (boutons ajoutés après « Partager », reçoivent `maj(src)` pour redessiner), `ch01aView` le transmet, `ch02cView` y met « Réglages ▾ » (`ch02cPrefItems`, cases cochées
  « ✓ », enregistrées par `ch02cSetOpt`) puis recalcule le document (`ch02cRender`) : le PDF se redessine aussitôt, « PDF » enregistre la version à jour. Devis général, Honoraires,
  Devis descriptif ; v1 et v2 reconstruites. Onglet Documents : titre de section « Devis » au-dessus des trois documents, comme « Fichiers PDF » (`.sgde-dh`).
  **Documents du devis : ordre, commentaire et groupes des PDF (08.11.2026, Paulo : « modifier l'ordre, et même ordre dans la liste des fichiers PDF »,
  « lorsque je crée le PDF, ajouter une cellule commentaire ; ajouter commentaire dans la liste des PDF », « créer des groupes de type de fichier : Devis,
  honoraires, descriptif », « supprimer [Fonctions] et ajouter la fonction au bouton de droite »)** : documents dans l'ordre Devis général, Devis descriptif,
  Honoraires (`ORDRE_DOCS`, indices du moteur gardés) ; fenêtre « Nom du fichier » de « Créer le PDF » (`ch03bNouveauPdfDlg` enveloppé : toutes les listes de
  PDF de l'app) avec un champ « Commentaire », prérempli par celui du fichier du même nom ; enregistré dans le fichier (`depotfichier.COMMENTAIRE`) avec le
  document d'origine (`GENRE_DOC` devis | descriptif | honoraires, posé par « Créer le PDF » des documents du devis, enveloppe de `ch02cGenPdf` posée en
  dernier) dans le même `DS.commit` (enveloppe de `ch03aEnregistrer`) ; un PDF remplacé autrement garde son commentaire et son document. Listes « Fichiers
  PDF » (`ch03cPdfZone` enveloppé, `grid` pour les zones `el._sgPdf`) : colonne « Commentaire » (double-clic dessus ou clic droit ▸ « Modifier le
  commentaire… », `pdfCommentaire`, droit « documents : dépôt ») ; devis : groupes Devis · Descriptif · Honoraires (« Aucun PDF » si vide) + Autres (PDF
  importés, fusionnés ; anciens PDF reconnus au nom par défaut du moteur), bouton « Fonctions » de la liste retiré (même menu au clic droit, `popMenu`
  enveloppé pour y ajouter « Modifier le commentaire… »). Classes `.sgpdf*`. Visuel (même jour, « améliore le visuel pour correspondre au visuel de l'app ») : icône PDF au trait devant le nom, colonne du nom à 300 px et Commentaire juste à côté, « Dernière modification » (ex-« Date de dernière modification ») à 170 px à droite ; groupes en intertitres bleu nuit sur filet noir avec « n fichier(s) » (groupe vide : titre seul, « aucun PDF » retiré le même jour).
  **Fenêtre d'aperçu des documents du devis = proposition 2 « Réglages en panneau », état comme la proposition 1 (08.11.2026, Paulo : « lorsque je
  clique sur une option ne pas redémarrer l'aperçu et laisser sur la page sur laquelle je me situe », « revoir le graphisme de la fenêtre, 5 visuels »,
  « je vais choisir la variante 2 mais je souhaite la représentation de l'état de la version 1 » ; maquettes `subgestion3/_backup_20261108_maquette_apercu/`)** :
  `vueDoc` (sg3_devis.js, enveloppe de `ch02cView` pour les devis SUBGestion) rhabille la fenêtre du moteur (`ch03bView`, gardée dessous) — bandeau jaune
  (n° du projet, « Descriptifs & devis · Documents », titre, désignation · n pages · format), chiffres « Pages » et « État ■ <statut du devis> » (`DV_STATE`),
  Imprimer (`vueImprimer` : le PDF dans un cadre caché puis impression du navigateur), PDF ▾ et Partager ▾ = boutons du moteur déplacés ; lecteur de
  l'app (pdf.js du cadre Facturation, `ownerDocument:document`, rendu `intent:'print'`, calque de texte pour sélectionner et chercher) : pages l'une
  sous l'autre rendues à la demande (file, jetons `V.tok` / `V.rt`, pages lointaines libérées), barre ‹ Page n / N ›, zoom −/+ (25 à 300 %), « Ajuster à la
  largeur » (d'office), « Mise à jour… » ; un réglage coché refait le document (`D.maj` → `sgImpMontrer` → crochet `ifr._sgVue(blob)` de
  sg3_impressions.js, le PDF n'est plus chargé dans le cadre du moteur) et la page affichée est gardée (`position` / `poser` : pages visibles rendues
  d'abord, puis échange — même page, même position, aussi au zoom et au redimensionnement) ; panneau « Réglages · appliqués aussitôt » à droite (300 px) :
  cases de `ch02cPrefItems` rangées en Positions, Calcul, Montants, Affichage, Sauts de page (`vueGroupe`, `VUE_ORDRE`, retraits `VUE_RETRAIT`),
  « Arrondir à » et « Sauts de page » en boutons segmentés, dernière case changée surlignée (d'abord avec le mot « appliqué », retiré le 10.11.2026 à la demande : « supprimer le texte »), pied « Enregistrés dans le devis » + Fermer. « Bases de prix » retiré des réglages (panneau et menu de la ligne ; gardé seulement s'il est coché, pour le décocher ; « supprimer », même jour). « Afficher le calcul » coche ou décoche aussi « Quantités et prix » et « Commentaire du calcul » (`dgBasculer`, même jour ; toujours cliquable ; décoché, ses deux cases sont grisées et non cliquables — `dis` de dgPrefItems, 08.11.2026 ; « Quantités et prix » s'imprime aussi sans « Afficher les montants » (ligne « Quantité … Prix … » sans montant ; enveloppe de ch02bDetail pendant DG_ACTIF, 08.11.2026) ; « Afficher le calcul » (et ses deux cases) actif seulement si le devis a des lignes de calcul, « Variantes » seulement s'il a des variantes (plus lié à « Afficher
  les montants ») — sinon grisés, décochés, non cliquables ; « Descriptif » en tête du groupe Positions (`vueGroupe`, `VUE_ORDRE`) ; **descriptif sous le CFC** (Paulo, 08.11.2026, « déplacer le descriptif sous le cfc ») : dans le PDF, le descriptif d'une position suit
  directement sa rangée, avant son commentaire et ses lignes de calcul (le moteur l'écrit après) ; plusieurs ouvrages sans « Assembler les descriptifs » : sous la rangée de
  l'ouvrage ; « Assembler les descriptifs » : sous la position (`dgDescEnTete`, enveloppe de `ch02bDocRows` pendant `DG_ACTIF` ; mêmes rangées, mêmes pages, seul l'ordre change ; les lignes vides du début et de la fin d'un descriptif restent à leur place, après les calculs — relecture du 08.11.2026) ;
  **« Tous les montants détaillés » fusionné dans « Afficher les montants »** (Paulo, 08.11.2026), placé dans le groupe Calcul sous « Commentaire du calcul », en retrait (ordre du groupe depuis le 10.11.2026, « déplacer » : Afficher le calcul, Commentaire du calcul,
  Quantités et prix, Afficher les montants — `VUE_ORDRE` et `DG_MENU`) :
  montants des lignes de calcul, mêmes règles que les deux autres cases (absente sans ligne de calcul, grisée et décochée sans « Afficher le calcul » — `dgOptions` le force à faux —,
  cochée avec le calcul comme les deux autres — Paulo, 08.11.2026 : « en activant Afficher le calcul, activer toutes les options ») ; **depuis le 10.11.2026 (Paulo : « afficher les montants devant le
  commentaire du calcul, afficher les montants même lorsque les calculs ne sont pas affichés »)** : « Afficher les montants » entre « Commentaire du calcul » et « Quantités et prix », en retrait (essayée
  d'abord en tête du groupe, sans retrait) ; indépendante quelques heures, puis de nouveau grisée et sans effet sans « Afficher le calcul », qui coche ou décoche ses
  trois options (« griser toutes les sélections si Afficher le calcul n'est pas activé », même jour) ; « Afficher les montants » exige aussi « Commentaire du calcul » (même jour, Paulo : « afficher les montants uniquement si commentaire est actif sans quoi grisé et pas possible de cliquer ») : sans commentaire, grisée, décochée, non cliquable et sans effet sur le PDF (`dgOptions`, `dgPrefItems`) ; le choix reste enregistré dans le devis et revient quand le commentaire est recoché ; le montant de chaque ligne de calcul est TOUJOURS sur la
  rangée de son commentaire (« montant toujours en face du commentaire de calcul », même jour : avec « Quantités et prix », la rangée « Quantité … Prix … » reste dessous
  sans montant ; sans commentaire, le montant reste sur la rangée des quantités) ; sans « Quantités et prix » (enveloppe de `ch02bDetail` : règle « same » du moteur), sans commentaire sur une rangée à lui ; colonne = celle
  de la rangée « Quantité … Prix … » (« à 3 chiffres » pour une position à 3 chiffres), donc visible aussi avec « Seulement positions de 1 à 3 chiffres » (avant : rangée
  à part dans la colonne « à 4 chiffres », masquée dans ce mode) ; case placée par `grp` / `ind` (vueDoc) ; « Pourcentages sur le total général » dans le groupe Positions, après « Afficher les positions sans montant » (Paulo, 08.11.2026 ; panneau
  et menu de la ligne) ; décocher « Quantités et prix » ne décoche plus « Afficher le calcul » (règle de l'ancien logiciel retirée le 08.11.2026 : rien ne se grise tant que le calcul est affiché)).
  Autres visionneuses inchangées. Classes `.sgdv-*`.
  **Icône « Ajuster à la largeur » du lecteur PDF (08.11.2026, proposition 3 « Cadrage horizontal » choisie par Paulo parmi 5 ; maquettes
  `subgestion3/_backup_20261108_maquette_icone_largeur/`)** : deux crochets, de la famille du bouton plein écran (`NXI.plein`), et une flèche double entre eux (`SGLP_I.larg`). Icône seule, sans libellé (Paulo, 08.11.2026 : « supprimer le texte » ; nom en infobulle) ; « appliqués aussitôt » retiré du titre du panneau Réglages. Sauts de page (même jour, Paulo : « supprimer [Standard], activer ou désactiver Sans sauts de page, blanc si pas sélectionné et bleu si
  sélectionné ») : « Sans sauts de page » est un interrupteur (`bascule`, `.sgdv-tgl`, `role=switch`) ; désactivé, la présentation choisie avant revient (sinon celle par défaut) ;
  boutons des présentations seulement si le devis en a plusieurs (panneau et menu de la ligne). Sous l'interrupteur, « Remettre à zéro les sauts de page » (Paulo, 08.11.2026) : retire tous
  les sauts de la présentation choisie après confirmation (`dgSautsRaz`, `sgConfirm`), grisé s'il n'y en a aucun, nombre en infobulle ; « Sans sauts de page » n'est pas touché. « Arrondir à » : boutons aucun / 10 / 100 / 1000 sur la ligne sous le libellé
  (`seg(…, pile)`, « déplacer », même jour).
  **Lecteur commun et fenêtre PDF (08.11.2026, bloc 48, `subgestion3/sg3_lecteur.js`, concaténé en dernier ; Paulo : « améliore la fenêtre PDF lorsque je
  clique sur PDF, adapte le design au reste de l'app »)** : `sgLecteurPdf(o)` = le lecteur de cette fenêtre, rendu commun (barre ‹ Page n / N ›, zoom,
  Ajuster à la largeur, pages rendues à la demande, texte sélectionnable ; `charger(blob)`, `attendre()`, `echec(e)`, `imprimer()`, `fini()` ; o.surInfo,
  o.surEchec ; classes `.sglp-*`) ; `vueDoc` s'en sert. `sgVisionneuse(b,nom,o)` (déplacée de sg3_plus.js) = même graphisme : bandeau jaune (n° de l'affaire
  trouvé dans le titre ou le nom, sinon type du fichier en grand ; « Aperçu du … à … » pour les aperçus du moteur, titre = titre du document — `pdf._sgTitre`
  posé par le POST `/api/pdf` aperçu de sg3_impressions.js, sinon titre du PDF —, pages · format · taille), chiffre Pages, Imprimer, Télécharger (aperçu :
  « <titre>.pdf »), Fermer ; PDF dans le lecteur, images, texte brut et HTML de l'app comme avant (mêmes règles de sécurité) ; renvoie {fermer, imprimer,
  telecharger, lecteur} (Documents Substances ▸ Imprimer s'en sert). Corrections de la relecture du 08.11.2026 (6 défauts confirmés sur 7) : échec d'une
  mise à jour signalé (message, ancienne version gardée, plus de « appliqué »), indicateur et Imprimer qui attendent la dernière version, canevas plafonnés
  à 16 Mpx, focus gardé (réglage, Page + Entrée, impression ; Échap ferme la fenêtre même si le focus en est sorti), panneau inactif en lecture seule
  (« Lecture seule : réglages non modifiables »), barre réduite à ses icônes sous 600 px.
  Seconde relecture (même jour, 7 défauts confirmés sur 7, corrigés) : une image s'imprime dans un cadre SANS scripts qui ne contient qu'un `<img>`
  (`sglpImprimerImage` ; un SVG déposé n'est jamais chargé comme document) ; pendant une mise en page en cours, la position demandée fait foi (`V.cible` :
  deux zooms rapides ne sautent plus de page) ; erreurs de pdf.js en français (`sglpErreur`), PDF protégé par mot de passe : message « utilisez Télécharger »,
  pas d'impression invisible ; Bleu nuit : un bloc = tête + détails (D, X), suites (k) et ouvrages (rangée S à CFC vide), rangées D / X vides comprises, un
  seul filet en fin de bloc, bleu nuit si la tête est un CFC à 1 chiffre ; frise de la page du projet et de la fiche de l'affaire à 120 px aussi dans les
  visuels à l'essai (`html body …`). Vérifié sur un devis de 75 pages : page 10 gardée après Variantes, « Seulement positions de 1 à 3
  chiffres » (75 → 34 pages), zoom.
  Bouton « Modifier les textes… » retiré de cette fenêtre (« supprimer », même jour ; `ch02cView` / `ch01aView` enveloppés dans sg3_devis.js, sans l'option `edit`) ; les autres
  visionneuses le gardent, DeltaSub.html seul aussi.
  **Devis général en PDF (bloc 46, 07.11.2026, Paulo : « voici à quoi devrait ressembler le DG pdf », un devis général imprimé par l'ancien logiciel)** : Imprimer ▸ « Devis
  général (PDF) » (première entrée ; les présentations de l'ancien livret restaient dessous — **retirées du menu le 20.11.2026**, Paulo : « supprimer » sur Document Standard …, Ajouter une présentation par défaut, Renommer la présentation …, Honoraires … et Feuille de position … : Imprimer = « Devis général (PDF) » seulement, comme l'onglet Devis général du contrôle des coûts ; les présentations enregistrées restent dans le devis (sauts de page, choix « Sauts de page » du volet Réglages), DeltaSub.html seul garde le menu d'origine). `dgPdf` / `dgCreer` (sg3_devis.js) : livret du moteur `ch02bBook` avec des gabarits de
  pages synthétiques (tableau 728 × 388 pt, Information 402 pt, rangées 15 pt) et la présentation de la référence `DG_PRESET` (page de garde, Information si remarques
  préliminaires, récapitulatif à 2 chiffres, document principal ; colonnes CFC, Texte, Commentaire, à 4 / 3 / 2 / 1 chiffres TTC, [%] ; lignes « Quantité … Prix … » + commentaire
  + montant ; descriptif ; une rangée sur deux grisée ; 1 et 2 chiffres en gras 10 pt, positions 9 pt, détails 8 pt) ; sauts de page et filtre de la présentation favorite repris ;
  texte mesuré aux vraies polices (Akkurat Light / Bold intégrées). Page de garde : « titre de garde - état du projet » (placeholder « [...] » ignoré), marge d'approximation
  (« ±20% »), Ouvrage (description du projet), Maître de l'ouvrage (contrat Facturation, sinon intervenant), Architecte (bureau), Direction des travaux (intervenant rôle 2, sinon
  bureau), signatures. Dessin `contenuLivret` (sg3_docsub.js, `o.livretDG`) au papier des contrats A4 paysage, positions relevées sur la référence (en-tête du tableau 8 pt entre
  deux filets à 100,5 / 116,5 pt du haut, rangées dès 122 pt, filet noir 0,75 au-dessus des CFC à 1 chiffre et du total, textes trop longs coupés par « … ») ; montants en noir
  comme la référence ; page de garde sans numéro mais comptée (`nonum` ; Paulo, 08.11.2026 : « commencer la numérotation par le 2 à la page 2 » — pages « 2 | n » à « n | n », n = toutes les pages). « Quantité 1500 = 1500.0 » (formule réduite à un nombre) montrée une fois.
  Corrections après relecture (07.11.2026) : ouvrages affichés dès que le devis en a (`displaySubprojects:ch02bHasSub(E)`, sinon les lignes des parties manquaient) ; devis vide sans
  document principal (un seul total) ; pages vides retirées (sauts posés pour une autre mise en page) ; textes modèles « [...] … » de l'ancien logiciel ignorés (titres, état, marge) ;
  ligne de calcul trop longue : formule retirée (quantité et prix gardés ; débordement sur la colonne voisine vide retiré avec le modèle du bureau, voir plus bas) ; filtre d'ouvrages actif signalé (« Filtre : … » sur la
  page de garde, dans l'en-tête et le nom du fichier) ; titre de garde coupé au besoin, marge limitée à 150 pt ; accents décomposés recomposés (`prep` : `normalize('NFC')`, tous les
  PDF de sgDsPdf). Limite connue : les montants des lignes de calcul suivent l'ancien logiciel (sans facteur du filtre ni parenthèses d'une partie exclue ; le total de la position,
  lui, en tient compte). Vérifié sur 99TST et cinq devis de quatre autres affaires : toutes les lignes de calcul imprimées, aucune page vide.
  **Documents ▸ Devis général = ce modèle (07.11.2026, Paulo : « modifier cette page par ce modèle », un autre devis général imprimé par l'ancien logiciel)** : la ligne
  « Devis général » de l'onglet Documents (Ouvrir, fenêtre du document — Imprimer, PDF, Partager, Réglages —, Créer le PDF) montre et enregistre le livret paysage du bloc 46 au
  lieu du document portrait du modèle .dpdoc (`ch02cRender`, `ch02cPrefItems`, `ch02cOpen`, `ch02cGenPdf`, `ch02cNewItems` enveloppés pour la ligne 0 d'un devis SUBGestion ;
  `dgRendu` : page repérée `/*sgimp:id*/` dont le PDF est déjà fait, servie par `sgImpPdf` du bloc 31 ; `dgOuvrir` / `dgGenPdf` : mêmes étapes que le moteur — PDF officiel
  existant, mode filtre, message d'arrondi selon les réglages du modèle — mais AUCUNE écriture dans la base, pas d'enregistrement `costestimatedpdoc` : consultation possible avec un
  profil en lecture seule, pas de faux conflit au double-clic, DeltaSub.html / v1 / v2 gardent leur propre choix de modèle). Honoraires et Devis descriptif inchangés. **Réglages** de la fenêtre et du menu de la ligne (`DG_MENU`, mêmes libellés que le moteur) = options du
  livret de l'ancien logiciel, choix enregistrés dans le devis (`E.reglages.dgPdf`), valeurs de la référence tant que rien n'est choisi, mêmes dépendances que sa fenêtre
  « Paramètres » ; « Pourcentages sur le total général » (`E.reglages.pourcentageSur`, réglage du devis) ; « Sauts de page : <présentation> » / « Sans sauts de page »
  (`dgPresSel` : rang et nom de la présentation, une présentation sans nom comprise ; « Sans sauts de page » = `sansSauts`, garde les options de base de la présentation par
  défaut). Comme le modèle : ventilation par ouvrage des positions totalisatrices à 2 chiffres et plus (`dgAgreger`, pendant la création seulement : somme des ouvrages des
  sous-positions ; pourcentages sur la même base que le moteur ; en « Assembler les descriptifs » le descriptif propre de la totalisatrice est gardé), noms des ouvrages, page
  Information refaite depuis les remarques et les ouvrages (`ch02bIntro`, titre souligné, rangées alternées, ligne vide avant chaque remarque nommée et avant les ouvrages, lignes
  vides d'une remarque en paragraphes gardées, 23 lignes par page, textes coupés à 229 pt : 298 pt moins 15 % moins les 25 pt de `ch02bWrap`), page Information aussi sans
  remarque quand le devis a des ouvrages (`dgOuvInfo`), textes des positions recollés (`dgTexte` / `ch01bDbl` : « con- duites » → « conduites »), « Quantité 1500 = 1500.0 » tel
  quel, texte trop long coupé au bord de sa colonne par « ... » (plus de débordement sur la colonne voisine ; formule d'une ligne de calcul retirée si elle ne tient pas dans la
  colonne Texte). Jamais plus de 25 rangées par page de tableau (avec un filtre d'ouvrages, le moteur ne garde pas une position et ses ouvrages ensemble : la suite part sur une
  page insérée, coupée avant une position si possible). En-tête : papier des contrats (le modèle a l'en-tête de l'ancien logiciel). Écarts qui restent : l'ancien logiciel ne ventile pas certains totalisateurs (CFC 2, 51),
  sauts de page de sa propre mise en page, « ... » au lieu de « … » (glyphe absent d'Akkurat).
  **Retouches du 08.11.2026 (Paulo)** : page Information sans rangées grises alternées, libellés en gras ; contenu décalé (« déplacer le tout ») : libellés
  à l'aplomb de la 2e colonne du pied (x 125.72) et texte de la 3e (x 222.98) — `livretDG.infoDx` 97.37, `colsI` 97.26 + reste, sans retrait de 2 pt ; titre
  « Information » et son filet à la marge ; en-tête de la page de garde = nom du document seul
  (`tt('document')`, comme les autres pages ; le grand titre de la garde garde la phase).
  **Page de garde = celle du devis descriptif (08.11.2026, Paulo : « applique à l'ensemble de l'app la mise en page du descriptif », puis « première page uniquement pour
  le devis et le descriptif », « page de garde seulement »)** : `gardeEdito(cx, G, ori)` de sg3_docsub.js, commune au devis descriptif et au devis général
  (`livretDG.couverture.edito`) ; le document Honoraires aussi depuis le 10.11.2026 (Paulo : « reprendre le graphisme de devis », « les mises en page sont identiques à
  devis ; pour les deux derniers uniquement document portrait » : titre du document, rubriques `deGardeRub`, signatures ; avant : ancienne page de garde `garde`) ; le devis
  descriptif sans la désignation sous le titre (même jour, comme le devis général). Devis général : état « ■ PROVISOIRE » / « ANNULÉ » (rien s'il est
  validé), numéro de l'affaire, titre de garde (« DEVIS GÉNÉRAL », `reglages.titres.garde`), désignation, ligne d'information en bleu nuit « <phase> – PRÉCISION ±10 % »
  (état / phase du devis et marge d'approximation, « Précision » ajouté seulement s'il manque, textes modèles « [...] » écartés), filtre, rubriques (`deGardeRub`, communes avec le descriptif), signatures. Portrait :
  comme le descriptif. Paysage : même grille, contenu de x 124.4 à 732.1 (barre du numéro de page − 25 pt), rubriques à gauche (jusqu'à x 464.4), signatures à droite
  (485.5–600.8 et 616.8–732.1) à la hauteur du premier filet des rubriques. Page de garde toujours non numérotée mais comptée. Copie d'avant :
  `subgestion3/_backup_20261108_avant_garde_devis/`.
  **Retouche du 10.11.2026 (Paulo : « texte en noir, ligne aussi », « même espace pour les deux, copie l'espace en bas en haut »)** : numéro, titre, ligne d'information
  et filet sous le bloc du titre en noir (`C.N`, noir des contrats ; plus de bleu nuit sur la page de garde, l'état « PROVISOIRE » / « ANNULÉ » reste rouge) ; numéro
  remonté : du filet de tête (bas à y 101) au haut du numéro = du pied du titre au haut de la désignation = 20,77 pt (`HC` 0,723 = hauteur des capitales et chiffres
  d'Akkurat mesurée, `ECART` = 28 − 10 × HC ; numéro à la ligne de base 143,46 au lieu de 160 en corps 30). Puis (« déplacer le bloc en laissant un espace x comme avant ») :
  rubriques remontées, premier filet gris à `ECART` sous le filet noir du titre (`yR0 = yN + 0,75 + ECART`, au lieu de y 350 au plus tôt, paysage 300 ; 99TST :
  267 pt) ; signatures inchangées en portrait (y 610, plus bas si besoin), en paysage toujours à la hauteur du premier filet des rubriques. Puis (« supprimer ») :
  plus de filet gris au-dessus de la première rubrique ni sous la dernière, filets seulement entre les rubriques ; puis (« espace x ») : du bas du filet du titre
  au haut du texte de la première rubrique = `ECART` (`yR0 = yN + 0,75 + ECART + HC × 9 − 16`, 1re ligne de base à 273,5 pt sur 99TST) — trois espaces égaux de
  20,77 pt : filet de tête → numéro, titre → désignation, filet du titre → rubriques. Puis (« déplacer ±10% devant devis général en alignant à droite ») :
  devis général — précision (`couverture.marge`, marge d'approximation sans le mot « Précision ») sur la dernière ligne du titre, alignée à droite sur le bord des
  filets (x 485.5 en portrait) — puis la ligne d'information (phase du devis) retirée de la page de garde (« supprimer », 10.11.2026 : `info` vide ; la
  désignation est directement suivie du filet noir), puis la désignation aussi (« supprimer » : `sous` vide, elle est dans la rubrique Ouvrage ; titre
  directement suivi du filet noir, à `ECART` sous sa ligne de base ; propositions de justification montrées avant, sans suite) —, même typo que le titre (Akkurat Bold, même corps ; « même typo que devis général », essayée d'abord en Light) ; essai sur le
  Devis estimatif de 99TST : « DEVIS ESTIMATIF » et « ±15% » sur une ligne, 38 pt d'écart ;
  paysage (« glisser le bloc en dessous », puis « ne pas passer sous le logo ») : signatures SOUS les rubriques, filet à `ECART` sous leur dernière ligne,
  deux rangées sur la largeur du bloc (x 124.4–485.5) : maître de l'ouvrage, puis l'architecte DESSOUS (« déplacer dessous, ligne inférieure alignée sur la
  ligne y alignée au logo » ; avant, le même jour : architecte à droite, x 510.68–732.1) — filets « Lieu, date » / « Signature » de la rangée du bas alignés
  sur le bas du logo (bas du filet à 509.4, « aligner les lignes de date et signature au logo » ; légendes dessous, à 517.9),
  ECART entre les rangées, filet d'écriture à +56 sous le libellé ou moins (30 au plus bas) pour que la rangée du haut reste à ECART sous les rubriques (99TST : +43) ; « largeur
  identique à la mise en page portrait » : titre et rubriques de la page de garde paysage à la largeur du portrait, x 124.4 → 485.5, au lieu de 732.1 ; « Lieu, date » (40 % de la colonne) et « Signature » côte à côte sur un même filet à +56
  (moins si la place manque) ; rien sous le bas du logo (`LIM` = hauteur − 85.9 en paysage, − 83.5 en portrait, alerte sinon) ; 99TST : textes à 497 pt, logo à 509 ;
  portrait inchangé (+56, +126) ; le titre se coupe avant elle (12 pt d'écart) ; la ligne d'information ne garde que la phase ; sans
  titre, la précision reste dans la ligne d'information. Vaut pour le devis
  général et le devis descriptif (même fonction).
  **Base de toutes les mises en page du devis général = celle de 99TST (09.11.2026, Paulo : « cette mise en page devient la base de toutes les mises en page de
  devis »)** : `DG_BASE` (sg3_devis.js) — format **portrait par défaut** (`dgPortrait` : paysage seulement si choisi ; avant, paysage par défaut), descriptif, calcul
  complet (quantités et prix, commentaire du calcul, montants), positions sans montant ; le reste comme `DG_PRESET` (ni variantes, ni « 1 à 3 chiffres », ni commentaire en
  colonne, ni décimales masquées, ni arrondi). Vaut pour tout devis dont les cases du PDF n'ont jamais été réglées (`dgPdf.modeSync` absent : `dgModeOuBase`, dans
  `dgOptions` et `dgBasculer`) ; un devis réglé garde ses cases (format compris s'il l'a choisi) ; une présentation choisie ensuite dans le devis fait suivre le PDF comme
  avant (`dgSuivreMode`). « Pourcentages sur le total général » reste un réglage du devis (écran et PDF), déjà la base des nouveaux devis depuis le 08.11.2026. Copie
  d'avant : `subgestion3/_backup_20261109_avant_base_devis/`.
  **Graphisme « Bleu nuit » du tableau (08.11.2026, variante 4 choisie par Paulo parmi 5 ; maquettes `subgestion3/_backup_20261108_maquette_dg/`)** :
  `livretDG.style:'nuit'` (au lieu de `zebra`) dans `contenuLivret` ▸ `tableau` (sg3_docsub.js) : titres des colonnes en blanc (Regular 8) sur une bande bleu
  nuit #003346 ; CFC à 1 chiffre (styles O, F) en bleu nuit, CFC à 2 chiffres (W) en noir, pourcentage compris (d'abord en bleu nuit ; « texte en noir », même jour), filet bleu nuit sous les CFC à 1 chiffre (0,75 pt ; d'abord 0,5) ; filet gris (#d8d8d4, 0,5 pt ; d'abord 0,25, « épaissir légèrement les lignes ») — pas de filet gris sous la dernière position d'une page (Paulo, 08.11.2026 : « supprimer la ligne lorsqu'il n'y a plus de texte en dessous » ; le trait bleu nuit sous un CFC à 1 chiffre reste)
  sous chaque position, après ses lignes de calcul (D) et son descriptif (X), rien entre une position et ses détails ; lignes de calcul et descriptif en gris
  #706F6F ; pourcentages en bleu nuit ; total (T) sur une bande bleu nuit, texte blanc ; plus de rangées grises ni de filet noir. Montants en noir. Sans
  `style`, l'ancien rendu (zébrage, filets noirs) reste. Page Information : ni grisé ni filets.
  **Document « Honoraires » au dessin du devis général (08.11.2026, Paulo : « corriger le design pour correspondre au design du devis »)** : ligne 1 de Documents
  (`hoOctets`, `hoRendu`, enveloppe de `ch02cRender` pour i = 1) — mêmes données et réglages que le modèle du moteur (`ch02cJob` → honorarTable), dessinés comme le devis
  général (sgDsPdf, `livretDG`, style Bleu nuit, portrait) : page de garde au titre du document (« Soumis à honoraires ») avec ouvrage, maître de l'ouvrage (celui de l'ouvrage
  filtré s'il en a un), architecte, direction des travaux ; tableau CFC | Texte | [OUV | Loc. | Commentaire] | Montant HT | % soumis (bleu nuit) | Honoraires, CFC dans la
  marge, CFC à 1 chiffre en bleu nuit, à 2 chiffres en gras (montants Regular), totalisatrices à 3 chiffres en Light (montants Regular), total sur bande bleu nuit, montants en
  noir, textes passés à la ligne ; colonne Commentaire seulement avec « Base et commentaire de la position » + « … dans colonne séparée ». Relecture du 08.11.2026 (8 défauts, 5
  corrections) ; le filtre est signalé d'après son effet réel (`dgFiltreTexte`, aussi pour le devis général : filtre rapide d'un seul ouvrage compris). Lecteur PDF : plus de
  trait sous l'icône « Ajuster à la largeur » (même jour).
  **État des PDF du devis = registre daté (10.11.2026, variante D choisie par Paulo parmi 10 — deux séries de 5 maquettes,
  `subgestion3/_backup_20261110_maquette_statut_pdf/` ; Paulo : « définir le statut du fichier : archiver, validé, supprimer »)** : champs du fichier (`depotfichier`)
  `ETAT_PDF` valide | archive | supprime (absent = créé), `VALIDE_LE`, `ARCHIVE_LE`, `SUPPRIME_LE`, `ETAT_PAR` (initiales), `ETAT_LE` ; liste « Fichiers PDF » du devis :
  colonnes Nom du fichier, Créé le (date du fichier), Validé le, Archivé le, Supprimé le — date de l'état actuel en couleur et en gras (bleu nuit, vert #4E6B0F, gris,
  rouge) —, Par, Commentaire, action à droite (« Valider ▾ » : `pdfActions`) et mêmes actions au clic droit. Créé → Valider, Archiver, Supprimer ; Validé → Archiver,
  Annuler la validation ; Archivé → Rétablir, Supprimer ; Supprimé → Rétablir (état précédent = date restante la plus récente, sinon Créé) ; `pdfChanger` (« Supprimer »
  confirmé). « Supprimé » ne retire jamais le fichier (ligne barrée ; « Supprimer » du menu du moteur retiré de cette liste). « Ouvrir le PDF » d'une ligne Documents :
  le PDF validé du document, sinon le plus récent en cours (`pdfLigne`). Plusieurs versions validées possibles (question posée à Paulo). Droit : documents : dépôt.
  **Puis, même jour (Paulo : « lorsque je valide supprimer, supprimer le fichier ; ajoute un menu archivé et un menu effacé, pour stocker les devis, descriptif et
  honoraires », puis « déplacer archivé et effacé » sous la liste)** : « Fichiers PDF » = PDF en cours seulement (créés, validés ; colonnes Archivé le / Supprimé le
  retirées : `o._sgAll` filtré) ; sous la liste, deux rubriques repliables **Archivés** et **Effacés** avec leur nombre (`pdfStock`, ouvertes gardées pendant la séance
  `SGPDF.ouv`), rangées par Devis · Descriptif · Honoraires, mêmes colonnes que le registre (+ Archivé le, Supprimé le), Rétablir / Supprimer, double-clic = ouvrir, clic
  droit = actions ; un PDF supprimé quitte la liste (confirmation « va dans Effacés ») ; « Supprimer » aussi pour un PDF validé ; messages « rangé dans Archivés /
  Effacés », « remis dans Fichiers PDF ». (Essai du même jour, retiré : choix Fichiers PDF · Archivés · Effacés en onglets dans l'en-tête de la liste.)
  **Variante C « Vignettes » gardée (Paulo : « conserve-la, elle peut m'intéresser visuellement, sauvegarde-la dans Archives »)** : Archives ▸ Maquettes ▸ Vignettes des
  PDF (`mq-vignettes-pdf`, `dom:'reglages'`, fin de sg3_devis.js) — maquette avec données d'exemple, rien n'est lu ni écrit.
  **Bouton « Réglages ▾ » retiré des lignes Documents (10.11.2026, Paulo : « supprimer »)** : les réglages des trois documents sont dans le panneau de leur fenêtre
  (Ouvrir) ; lignes = Ouvrir / Créer le document, Créer le PDF, Ouvrir le PDF, Supprimer le document.
  **PDF enregistrés du devis = archive définitive (10.11.2026, Paulo : « une fois les documents sauvés, le fichier ne peut plus être modifié », choix « PDF figé, ni
  remplacé ni supprimé »)** : tout `.pdf` des dossiers d'un devis (`Construction/Costestimate/<P>/<D>/documents` et sous-dossiers ; `PDF_FIGE`) — un nom déjà pris
  n'écrase jamais l'existant : nouveau fichier « <nom> (2).pdf » (enveloppe de `ch03aEnregistrer`, message ; le commentaire saisi suit le nouveau nom) ; fenêtre « Nom
  du fichier » préremplie avec un nom libre (`pdfLibre`) et question « remplacer ? » réécrite (`CH03A_MSG.existe` le temps de la fenêtre) ; suppression refusée
  (`ch03aSupprimer`, `ch03cSupprimerDlg` : message ; menu « Supprimer (archive : impossible) » grisé, `ch03cMenuPdf`) ; boutons « Supprimer le PDF » retirés des lignes
  Documents ; un document qui a son PDF officiel ne peut plus être supprimé (message). Commentaire toujours modifiable. Règle de l'app seulement (le serveur du NAS
  ne bloque pas) ; fichiers `.dpdoc` non concernés.
  **Sauts de page des documents Honoraires et Devis descriptif (10.11.2026, Paulo : « ajouter les sauts de page », sur le modèle du devis général)** :
  `reglages.sautsDoc` = { honoraires | descriptif : { cfc:[clés], sans } } (clé = n° CFC de la position ; titre sans numéro, p. ex. « Remarques » : « · » + texte) — nouvelle
  page AVANT la position ; Réglages ▸ Sauts de page : interrupteur « Sans sauts de page » (ignore la liste sans l'effacer) et « Remettre à zéro les sauts de page »
  (`sdItems`, enveloppe de `ch02cPrefItems` pour les lignes 1 et 2) ; clic droit sur une position du PDF = menu du devis général (`sdMenu` → `dgSpOuvrir` avec `geo` :
  rangée surlignée donnée en pt) ; repères rouges à l'écran seulement (`sdMarquer`, MutationObserver). Carte des positions par page (`SD_CARTE`, `sdCarte`) : Honoraires
  posée par `hoOctets` (rangées de 15 pt dès y 122 ; coupure forcée dans la répartition des rangées), Devis descriptif renvoyée par `contenuDescDG` de sg3_docsub.js
  (`D.sauts`, tableau `D.carte` fourni par `deOctets` : { p, cle, n, t, y, h, suite }, fiche coupée = deux parties). Un saut posé alors que « Sans sauts de page » est
  allumé l'éteint (message). Vérifié sur 99TST (224 Couverture des Honoraires, 2 Bâtiment du descriptif, interrupteur, remise à zéro).
  **Document « Devis descriptif » au dessin du descriptif du bureau (08.11.2026, Paulo : « voici à quoi doit ressembler le descriptif, reproduis celui-ci ici », modèle :
  descriptif d'une affaire — client, jamais dans le dépôt)** : ligne 2 de Documents (`deOctets`, `deRendu`, enveloppe de `ch02cRender` pour i = 2 ; dessin `contenuDescDG`
  de sg3_docsub.js, `o.descDG`) — mêmes données et réglages que le modèle du moteur (`ch02cJob` → descTable). **Page de garde = variante 3 « Grand titre éditorial »**
  (choisie par Paulo parmi 5 le 08.11.2026, « la version 3 » ; maquettes et mesures `subgestion3/_backup_20261108_maquette_garde/`, entrée vC de `variantes.json`) : filet noir
  1 pt à y 100 ; à droite, état en rouge #BD1E42 précédé d'un carré de 5 pt (« PROVISOIRE » devis non validé, « ANNULÉ » annulé, rien s'il est validé ; la date, d'abord
  à gauche, retirée le même soir à la demande — elle est dans l'en-tête) ; numéro de l'affaire Light 30 bleu nuit puis « DESCRIPTIF GÉNÉRAL DE LA CONSTRUCTION » Bold 30 bleu nuit (coupé à 340 pt, 24 pt au-delà de 4 lignes) ; désignation
  de l'affaire en capitales Regular 10, lignes équilibrées (300 pt) ; filtre d'ouvrage éventuel en Light 8 gris ; filet bleu nuit 0,75 ; rubriques Ouvrage, Maître de
  l'ouvrage (celui de l'ouvrage filtré s'il a le sien : `deMoFiltre`, règle du moteur `ch02cMoOuv`, appliquée aussi au devis général), Architecte, Direction des travaux
  en tableau à filets gris (libellé Regular 7,5 en capitales à la marge, nom Regular 9 en lignes équilibrées puis adresse Light 9 à x 222.98, nom et adresse séparés par
  `deNomAdr` / `sgNomAdresse` — `SG_SALUT` reconnaît aussi « Monsieur, », « Madame, Monsieur, » — ; adresse de l'ouvrage pas répétée quand la désignation la contient,
  rue saisie dans le nom de l'adresse gardée ; maître de l'ouvrage de l'ouvrage filtré : lignes cochées du filtre seulement ; rubrique vide omise ; rien n'est coupé ;
  désignation et noms en lignes équilibrées « en pyramide », jamais un mot coupé ; seconde relecture du même soir : localité gardée quand seule la rue est dans la
  désignation, nom de contrat sans lettre — « - » des anciens contrats — ignoré par `sgAdressesAffaire` au profit de l'intervenant « Maître d'ouvrage ») ; signatures sur deux colonnes à place fixe (x 124.4–296 et 312–485.5, y 610, plus bas seulement si les rubriques
  l'exigent, signalé au journal). Marges = celles de la page de garde du devis général et des honoraires, x 124.4 → 485.5 (Paulo, même soir : « alignement », « marges »,
  choix « Comme le devis général ») ; le corps garde les siennes (CFC x 85.04, texte x 125.72, barre x 510.68). Corps (remplacé le même jour par la **variante 5 « Sommaire et fiches »**, choisie par Paulo parmi 5 pour correspondre aux autres documents ; maquettes
  `subgestion3/_backup_20261108_maquette_descriptif/`) : bande bleu nuit « CFC · Désignation » (« Montant » avec la case) répétée sur chaque page ; CFC à 1 chiffre Bold
  bleu nuit + filet bleu nuit 0,75 ; CFC à 2 chiffres Bold noir ; chaque position à 3 chiffres et plus = fiche entre deux filets gris (un seul entre deux fiches) : numéro
  Regular bleu nuit à x 85, titre Regular noir à x 125.7, descriptif Light 7,5 interligne 9,5 jusqu'à x 460 ; descriptif d'un CFC à 1 ou 2 chiffres = fiche sans titre ;
  remarques du devis à la fin (« Remarques », une fiche par remarque, telles qu'imprimées partout : `remImpr`, nom de l'affaire automatique compris, regroupées comme dans
  les Paramètres — `remGroupes` —, sans la ligne de tirets, jamais en sous-titres) ; sous-titres (lignes en capitales soulignées) = lignes courtes faites de mots seulement (pas de puce, parenthèse, montant, sigles seuls ni
  phrase) ; titres de CFC gardés avec les titres qui les suivent et le début (ou toute) la fiche suivante (`besoinTitre`, `hGarde`) ; fiche coupée seulement au-delà de 4
  lignes de texte, devant une ligne de texte, 2 au moins de chaque côté (lignes vides non comptées : `nTx`), jamais juste après un sous-titre ou une ligne d'ouvrage
  suivis de leur texte, ni entre deux têtes qui se suivent (« REZ-DE-CHAUSSÉE » puis « CUISINE », 3 au plus) (`tete`, `points`) ; suite de titres plus haute qu'une page : chaque titre gardé seulement avec ce qui le suit (`libre`) ; position sans désignation : numéro et montant gardés ;
  devis sans position ni remarque : page de garde seule (`deFiches`, `contenuDescDG` ; relecture du 08.11.2026). Réglages ▸ Montants ▸
  **« Afficher les montants »** (Paulo, même jour ; `reglages.descMontants`, décoché par défaut) : montant à droite de chaque CFC et ouvrage ; descriptifs assemblés sans
  montants : lignes d'ouvrage masquées. Case placée par `rang` (tri du panneau).
  **Le PDF suit la présentation du devis (08.11.2026, Paulo : « dans PDF, afficher les options selon affichage sélectionné dans devis »)** : choisir une présentation
  (Présentation ▾ du devis) règle aussi le PDF — Standard et Avec colonnes honoraires : sans descriptif ni calcul ; Toutes les colonnes et Avec le descriptif : descriptif ;
  Toutes les colonnes avec le calcul de prix et Avec le descriptif et le calcul de prix : descriptif et calcul (ses trois cases) — enveloppes de `ch02aSetMode` et de `presMenu`,
  `dgSuivreMode`, `dgModeOpts` ; présentation suivie gardée dans `dgPdf.modeSync` ; toujours, y compris pour un devis dont la présentation n'a jamais été
  choisie (Paulo : « c'est plutôt le PDF qui suit les réglages du devis ») ; les cases restent modifiables dans les Réglages du PDF pour la présentation en cours (`dgOptions`, `dgBasculer`).
  **Saut de page au clic droit dans la fenêtre du document (08.11.2026, Paulo : « en cliquant avec le bouton droit sur le pdf et sur la ligne que je sélectionne, je souhaite
  pouvoir mettre un saut de page »)** : clic droit sur une ligne du tableau → « Saut de page avant « <CFC> <texte> » » (la position de la ligne : le moteur ne coupe qu'avant une
  position) ou « Retirer le saut de page avant … » (et, ailleurs sur une page qui commence par un saut, « Retirer le saut de page de cette page ») ; niveau selon la série de la
  page (document principal « tous », récapitulatifs « 2 » / « 1 », règle de `ch02bUb`) ; enregistré dans la présentation choisie (`sautsDePage`), « Sans sauts de page » choisi :
  la présentation par défaut est choisie et reçoit le saut (message) ; aucune présentation : « Standard » créée (`ch02dStdPres`). Ligne repérée par la carte du dernier PDF
  (`DG_CARTE`, posée par `dgOctets` : série et position de chaque rangée), PDF refait aussitôt, page gardée ; lecture seule : message ; ⌥ + clic droit = menu du navigateur
  (`dgSautMenu`, `dgSaut`). **Menu « version 1 — Menu net et explicite »** (choisie par Paulo parmi 5, même jour ; maquettes conçues par 5 designers :
  `subgestion3/_backup_20261108_maquette_menu_saut/`) : en-tête « Saut de page · Document principal / Récapitulatif … », action avec icône au trait, CFC en gras bleu nuit et
  nom de la position, effet écrit en clair ; sur la page, rangée de la position surlignée en jaune très pâle et coupure tracée au-dessus (pointillé « Nouvelle page » / trait
  plein « Saut de page », étiquette dans la marge droite) ; Échap, clic ailleurs, défilement : fermé ; ↑ ↓ Entrée (`dgSpOuvrir`, `dgSpFermer`, classes `sgsp-*`).
  **Sauts de page visibles à l'écran, jamais imprimés** (même jour, Paulo : « indique visuellement sur le pdf, mais ne sera pas imprimé, les sauts de page ») : chaque page
  qui commence par un saut de la présentation porte le trait plein, le repère de marge et « Saut de page », en rouge #BD1E42 (« afficher en rouge », même jour ; la proposition « Nouvelle page » du menu reste en pointillé bleu nuit) — éléments posés sur la page du lecteur, absents du PDF
  (Imprimer, PDF, Partager) ; reposés à chaque mise en page (`dgSautsMarquer`, MutationObserver sur `.sglp-pages`) ; aucun avec « Sans sauts de page ».
  **Hiérarchie « Filet de calcul » (08.11.2026, variante E choisie par Paulo parmi 5 ; Paulo : « tout est au même niveau d'information … passer en italique comme dans le devis » ;
  maquettes `subgestion3/_backup_20261108_maquette_hierarchie/`)** : descriptif en Akkurat Light Italic gris ; lignes de calcul (rangées repérées `cal` par l'enveloppe de
  `ch02bDetail` pendant `DG_ACTIF`) en retrait de 7 pt (`DG_CALR`, `livretDG.calRetrait`) derrière un filet vertical bleu nuit de 0,75 pt à l'aplomb du texte (3 pt en retrait
  en haut et en bas, coupé en fin de page) ; libellé du calcul en gris droit (en italique depuis le 10.11.2026, Paulo : « italic » ; mesuré en italique pour la coupure), rangée « Quantité … Prix … » (`q`, `dgQte`) et montants du calcul en italique gris. Descriptif
  recoupé à la largeur réelle de la colonne (portrait et paysage) : pendant `DG_ACTIF`, `ch02bWrap` ne coupe qu'aux retours à la ligne voulus, `etaler` coupe en mesurant en
  italique. Vérifié : mêmes caractères qu'avant sur 3 devis × portrait / paysage × avec / sans montants.
  Relecture du 08.11.2026 (8 défauts confirmés, 5 corrections) : descriptif limité à la colonne Texte (plus de débordement sur OUV / Localisation / Commentaire) ; rangée
  « Quantité … Prix … » repérée par sa place (dernière rangée du moteur), jamais par son texte (« Prix bloc selon offre … » reste un libellé droit) ; italique de cette rangée
  limité à la colonne Texte (libellé de la colonne Commentaire droit) ; filet le long des seules rangées de calcul écrites dans la colonne Texte ; pages qui commencent par un
  saut de la présentation (`pg.saut`) : le surplus de la page précédente n'y est jamais collé devant (une page est insérée).
  **Textes jamais coupés (08.11.2026, Paulo : « toujours écrire complet, ne pas couper les textes »)** : `etaler` (dgOctets, sg3_devis.js) — un texte plus large que
  sa colonne déborde sur les colonnes de texte vides à sa droite (`livretDG.deborde`, dessin compris), sinon passe à la ligne sur des rangées de suite (`k:1`, même
  style, pas de filet entre une rangée et sa suite ; mot trop long coupé à la lettre), avant la répartition sur les pages ; Information : la suite d'un libellé va sur
  les rangées suivantes de la même remarque. Ligne de calcul complète (formule gardée, `court` retiré). Écart de mesure de quelques points au dessin : corps à peine
  réduit plutôt que « … ». **Corps du texte (même jour)** : `DG_TXT` 8 pt pour TOUT le texte du tableau — titres des colonnes (`livretDG.corpsTitres`),
  CFC à 1 et 2 chiffres et total (gras), positions, lignes de calcul, descriptif, page Information et son titre (d'abord 7,5 pt, puis « taille des textes 8 pt, mais
  ne pas changer les en-têtes et les pieds de page ») ; en-tête et pied du papier à 7,5 pt ; page de garde inchangée.
  **Format Paysage | Portrait (08.11.2026, Paulo : « conserver la possibilité de créer une version verticale ou horizontale du devis » ; maquette
  `subgestion3/_backup_20261108_maquette_dg/proposition_portrait.js`)** : Réglages ▸ Format (boutons en tête du panneau, aussi dans le menu Réglages de la
  ligne), `E.reglages.dgPdf.format` ('portrait' ; paysage par défaut). Portrait : même papier des contrats (en-tête, pied et logo identiques au paysage),
  pages du moteur à la hauteur `DG_HP` 630 pt, tableau de x 28.35 sur `DG_WP` 490 pt ; les quatre colonnes de montants deviennent **Montant** (positions à 3 et
  4 chiffres, lignes de calcul) et **Total** (CFC à 1 et 2 chiffres) ; colonne vide dans sa série retirée (récapitulatif : Total et % seulement) ; lignes d'un
  descriptif réunies en un paragraphe puis repassées à la ligne ; `livretDG.orientation` / `x0` dans contenuLivret.
  **Portrait : « Montant HT » et « Montant TTC » (10.11.2026 au soir, Paulo : « pour la version portrait, afficher que la version 1 chiffre TTC et HT et supprimer
  3 chiffres et 2 chiffres TTC », choix « deux colonnes HT et TTC » ; remplace l'essai DG_P4 du même jour et la présentation Montant / Total du 08.11.2026)** : deux
  colonnes de 62 pt (`DG_WM`), chacune avec le montant de chaque rangée (CFC à 1, 2, 3, 4 chiffres, ouvrages, lignes de calcul, total), le niveau se lisant à la
  graisse (CFC à 1 chiffre et total gras, 2 et 3 chiffres Regular, 4 chiffres et détails Light) ; récapitulatifs et document principal. HT = seconde passe du livret
  (`DG_PASSE_HT` : `dgEnHT` remplace dans l'arbre de ch02bCalc chaque TTC par son HT, ch02bDetail prend le HT de chaque ligne de calcul), rapprochée rangée par
  rangée avec la passe TTC (page, style, CFC, texte hors calcul) ; au moindre écart, « Montant TTC » seule (avertissement dans la console). **Option « Montants de
  1 à 4 chiffres »** (Réglages ▸ Affichage, après « Récapitulatif CFC à 2 chiffres », clé `sgNiveaux` de `dgPdf`, non cochée par défaut ; Paulo : « ajouter une
  option qui permet d'afficher de 1 à 4 chiffres, mais uniquement lorsque l'option est activée ») : en portrait, une colonne TTC par niveau comme le paysage
  (« 4 chiffres TTC », « 3 chiffres TTC », « 2 chiffres TTC », « 1 chiffre TTC », 56 pt ; colonne vide dans sa série retirée ; la colonne Texte vise 120 pt :
  Commentaire réduite jusqu'à 60 pt, montants 46 pt — titres alors « 4 ch. TTC » —, OUV / Localisation 24 pt, [%] 22 pt) ; en paysage, toujours de 1 à 4
  chiffres (case cochée et grisée). Relecture contradictoire du 10.11.2026 (workflow, 5 défauts confirmés, corrigés ou expliqués) : devis « TVA non séparée »
  (`ch02aSep` faux : prix saisis TTC, TVA 0) → pas de passe HT, « Montant TTC » seule ; rapprochement des deux passes par clé (série, style, position, ouvrage,
  CFC, texte, rang d'apparition ; lignes de total sans position) au lieu de l'index : une position « sans montant » d'un seul côté (TTC nul et HT non nul,
  cas vu sur un devis) ne fait plus perdre toute la colonne HT ; un montant trop large pour sa colonne est imprimé en corps réduit (jusqu'à 5,5 pt), jamais coupé par
  « … » (`contenuLivret`, sg3_docsub.js). Limite connue : avec « Arrondir à 10 / 100 / 1000 », le moteur arrondit le HT et le TTC chacun vers le haut (règle de
  l'ancien logiciel en TVA séparée) : petites positions à HT = TTC possibles. Essais : 186 devis × portrait HT / TTC, 1 à 4 chiffres, paysage ; 173 devis à
  calculs × 4 variantes (calcul et descriptif, arrondi 1000 + positions vides masquées + 1 à 3 chiffres, commentaire en colonne, récapitulatif à 2 chiffres et
  filtre d'ouvrages) ; aucune erreur, aucun chevauchement.
  **Option « Récapitulatif CFC à 1 chiffre » (10.11.2026, Paulo : « dans Positions ajoute une option CFC 1 chiffre »)** : case du groupe Positions (sous « Seulement
  positions de 1 à 3 chiffres ») et du menu Réglages de la ligne = `includeKvOneDigit` du livret (`DG_MENU`, `VUE_ORDRE` ; `vueGroupe` reconnaît « chiffre » au
  singulier et « récapitulatif ») : ajoute le récapitulatif des CFC à 1 chiffre avant celui à 2 chiffres ; non coché par défaut (`DG_PRESET`), enregistré dans le devis.
  Puis (même jour, « dans Positions ajouter récapitulatif CFC à 2 chiffres ») : case « Récapitulatif CFC à 2 chiffres » juste dessous = `includeKvTwoDigit` (cochée
  par défaut, `DG_PRESET`) ; les deux décochées : pas de récapitulatif, le document principal suit l'Information. Essai sur 99TST : 1 + 2 → 18 pages, 1 seul → 17,
  aucun → 16, 2 seul → 17.
  **Puis (même jour, Paulo : « le récapitulatif à CFC 1 chiffre sera toujours visible sur les documents ; le récapitulatif à 2 chiffres uniquement en activant la
  visualisation ; VB, etc. uniquement visible dans le récapitulatif CFC 1 chiffre »)** : case « Récapitulatif CFC à 1 chiffre » retirée, récapitulatif à 1 chiffre
  toujours imprimé (`dgOptions` : `includeKvOneDigit` toujours vrai) ; « Récapitulatif CFC à 2 chiffres » décochée par défaut (`DG_PRESET` ; un devis où elle a été
  cochée la garde) ; volume et prix au m³ sur le seul récapitulatif à 1 chiffre.
  Ordre des Réglages (même jour, annotations de Paulo) : Positions = Afficher les positions sans montant (en tête ; essayée un moment en tête d'Affichage), Seulement
  positions de 1 à 3 chiffres, Descriptif (`VUE_ORDRE`) ; Affichage = Pourcentages sur le total général (en tête, `rang:-1`, déplacé de Positions), Volume SIA 416
  et prix au m³ (`rang:-0.5`), Récapitulatif CFC à 2 chiffres (`grp:'Affichage'`), Commentaire dans colonne séparée ; même ordre dans le menu Réglages de la ligne (`DG_MENU`, « Pourcentages… » inséré avant « Volume SIA 416 et prix au m³ »).
  **Récapitulatifs (10.11.2026, Paulo : « ajouter un titre récapitulatif », « afficher uniquement CFC 1 et CFC 2 chiffres »)** : titre « RÉCAPITULATIF » en
  Akkurat Bold blanc DANS la bande bleu nuit des titres des colonnes, à la place de « Texte » (variante 2 choisie par Paulo parmi 5 — maquettes
  `subgestion3/_backup_20261110_maquette_recap/` : 1 comme « Information », 2 dans la bande, 3 double bande, 4 onglet, 5 grand titre ; essais d'avant le même jour :
  titre au-dessus de la bande, puis à la hauteur de « INFORMATION » avec le tableau descendu de 14 pt) ; tableau à sa hauteur habituelle, sur toutes les pages du
  récapitulatif (`pg.recapTitre`, posé dans `dgOctets` après la répartition ; `rT` dans `contenuLivret` ▸ `tableau`) ; toujours « Récapitulatif », en minuscules comme
  les autres titres de colonnes, sans préciser 1 ou 2 chiffres (« ne pas préciser, indiquer uniquement Récapitulatif », « en minuscule », même jour). En paysage aussi, colonnes de montant vides dans la série d'un récapitulatif retirées (2 chiffres : « à 2 chiffres » et
  « à 1 chiffre » seulement), largeur rendue à la colonne Texte.
  **Tableau d'un récapitulatif aligné en bas sur le logo (10.11.2026, « le bas du tableau aligné avec le bas du logo »)** : bas de la bande du total = bas de
  l'encre du logo (paysage 595.28 − 85.9 = 509.38, portrait 841.89 − 89.25 = 752.64, mesurés au rendu) ; `pg.dy` calculé dans `dgOctets` (jamais négatif : un
  tableau plein reste en haut), suivi par `contenuLivret` (`dyR`) et la carte des clics (`y0`). Page de garde : `LIM` portrait corrigé à 752.64 (avant 758.39).
  **Alignement sur le papier (même jour, portrait et paysage ; Paulo : « les CFC doivent être alignés à la colonne info@substances », « la dernière colonne doit
  être alignée à la barre verticale entre la page et le nombre de pages », « déplacer le texte », « déplacer les numéros de CFC »)** : numéros CFC dans la marge à x 85.04 (comme les numéros de chapitre des contrats ; `livretDG.x0Tab`,
  colonne CFC `DG_CFC` 40.68 pt), désignations, lignes de calcul et descriptif à x 125.72 (2e colonne du pied) ;
  la dernière colonne ([%]) finit sur la barre du numéro de page (largeur − 84.6 : 757.29 paysage, 510.68 portrait) — largeurs `DG_WL` 674.25, `DG_WP` 427.64 ;
  textes à gauche sans retrait (`livretDG.aligne`, bandes et filets 2 pt de part et d'autre) ; paysage : place reprise sur les montants (66 pt), [%] (32), Commentaire (90), puis Texte ; portrait : CFC 40.68, Commentaire 84,
  OUV / Localisation 30, Montant 56, Total 60, % 26. Page Information refaite (même jour, « ajouter une ligne et le texte en dessous ») comme les rubriques de la page de garde — titre « INFORMATION » en Regular 8
  capitales souligné d'un filet noir (`livretDG.infoGarde`), à x 125.72 comme les libellés — : libellé en Light, tel que saisi (d'abord en gras), à x 125.72 souligné
  d'un filet jusqu'à x 485.5, texte en dessous à x 125.72 (repassé à la ligne à cette largeur, paragraphes gardés) ; ouvrages sous un libellé « Ouvrages », une ligne
  « code – description » chacun ; jamais de libellé seul en bas de page. Relecture du portrait
  (3 défauts confirmés sur 5, corrigés) : colonnes repérées par leur POSITION (ordre de ch02bCols, `K`), pas par leur titre ; colonne Localisation gardée ;
  lignes du descriptif plus réunies (retours à la ligne voulus gardés ; etaler recoupe seulement ce qui dépasse) ; niveau d'un montant lisible à la graisse
  (`r.cf`) : Montant — 4 chiffres Light, sous-total à 3 chiffres Regular ; Total — 2 chiffres Regular, 1 chiffre gras ; calculs Light. **« Base et commentaire de la position »
  retiré des Réglages (même jour)** : `displayComment` toujours vrai, « Commentaire dans colonne séparée » (libellé raccourci le même jour) seul choisit leur place ; « Afficher les positions saisies et les
  totalisateurs » regroupé dans « Seulement positions de 1 à 3 chiffres » (même jour : `displayNoTitlePositions` toujours vrai) (colonne ou sous la
  position).
  (Bloc 46, 07.11.2026, suite) Relecture contradictoire du 07.11 : 14 défauts confirmés sur 18, corrigés ;
  seconde relecture des corrections : le surplus d'une page trop pleine passe en tête de la page suivante de la même série (récapitulatif, document principal, page du total),
  pages complétées jusqu'en bas (zébrage) ; en « Assembler les descriptifs », une totalisatrice qui a son propre descriptif n'est pas ventilée.
  **Onglet « Paramètres » (07.11.2026, Paulo : « glisser Paramètres après Documents, sous forme de page comme Documents, pas une fenêtre ; l'ensemble des éléments par catégorie, le
  titre, dessous les éléments »)** : onglets Devis · Documents · Paramètres ; bouton « Paramètres » retiré de la barre ; lien « définir » de la Précision = onglet Paramètres,
  curseur dans la marge. `parPage` / `parChange` / `parIndice` (sg3_devis.js) : catégories de la fenêtre du moteur l'une sous l'autre (« Générale », ex-Information, renommée à la demande — date en tête, « Phase du
  devis » à la place de l'état du projet : liste des phases SIA 102 11 à 53 (`PH_SIA`), code dans `reglages.phaseSia`, nom écrit dans `etatProjet` → page de garde « Devis
  général - <phase> » et anciens modèles ; un état saisi avant qui n'est pas une phase n'est plus proposé dans la liste (« supprimer », même jour) : « — à définir — » jusqu'au choix d'une phase, l'ancien état reste dans le devis et sur sa page de garde tant qu'aucune phase n'est choisie —, marge d'approximation, indice, **date des plans** (même jour,
  « ajoute une cellule date des plans » : `reglages.datePlans` ; choisie → écrite en toutes lettres — « 26 février 2026 », « 1er mars » — dans le texte Information à la place de
  « [date à compléter] » ou de l'ancienne date des plans, `datePlansChange` ; effacée → « [date à compléter] » ; absente du texte → message ; reprise avec le texte par un nouveau
  devis du projet) ; « Etat de planification » retiré à la demande, valeur gardée dans le devis ; phrase d'aide de l'arrondi retirée ; Affichage — pourcentage (**« Pourcentage sur le total général » = réglage de base de tout nouveau devis**, 08.11.2026, Paulo : « définir en standard pour tous les devis », « comme base de tout devis, comme discuté plus haut » — enveloppe de `ch02dNewContent` ; modifiable par devis ; une copie garde le réglage de l'original ; devis existants inchangés), arrondi ; dernière section « Information » (Paulo : « voici ce que je souhaiterais écrire dans Information », page Information d'un de ses devis généraux) = les remarques préliminaires
  du devis (`E.remarques` {nom, texte}, mêmes données que Fonctions ▸ Remarques préliminaires, qui ouvrait cette section — entrée « Informations pour le devis » retirée du menu Fonctions le même soir, « supprimer ») : une ligne par remarque, libellé à gauche,
  texte à droite (hauteur selon le contenu ; une cellule par libellé : le libellé et les entrées sans libellé qui le suivent regroupés en un texte de plusieurs lignes,
  `remGroupes`, enregistrés ainsi à la première modification — le PDF imprime chaque ligne sur sa rangée, même page qu'avec une entrée par ligne), au graphisme des autres sections (libellé en gris comme leurs libellés, cadre au survol et en saisie ; texte dans un champ encadré ; filets entre les lignes ;
  pas les rangées grises du PDF, à la demande), ↑ ↓ × au survol (suppression confirmée si la ligne a du texte), « + Ajouter une ligne » ; lignes vides
  retirées à l'enregistrement (comme la fenêtre du moteur) ; ouvrages du devis en gris à la fin (ajoutés d'office par le PDF) ; **texte type** (Paulo, même jour, choix
  « texte type des nouveaux devis », texte de son DG : `REM_TYPE`, `remType`) — Devis général / {ouvrage} (description du projet, sinon titre), réserves (prix des
  matières, inflation, autorités / MO, imprévus, expérience Substances), « plans datés du [date à compléter] », « (TVA {taux par défaut}%) », Réserve CFC 583, Subventions,
  trois cellules ; **nom de l'affaire automatique** (Paulo, même jour : « ce texte est automatique car il s'agit du nom de l'affaire ») : « Devis général | <désignation de
  l'affaire, `project.TITLE`> » n'est plus saisi — `reglages.infoAffaire` (posé à la création, par le texte type d'un devis vide ou à la première modification d'un devis reconnu),
  ajouté à l'impression (`remImpr` : PDF du devis général, ancien livret par l'enveloppe de `ch02bBook`, documents Honoraires / Devis descriptif par celle de `ch02cRender`),
  première ligne fixe de la cellule « Devis général » (même texte que les cellules : 13 px, noir, aligné sur leur texte ; d'abord en gras bleu nuit, changé à la demande),
  texte modifiable dessous ; **trait sous le titre** (même jour, « ajouter un trait sous le titre du
  projet ») automatique aussi : filet noir sous le nom dans la page, ligne de tirets du modèle du bureau (`TRAIT`) imprimée sous le nom ; une ligne de tirets saisie juste après le
  nom est retirée du texte modifiable et du texte type (`sansTrait`) ; devis plus ancien dont la 1re remarque est « Devis général » suivie de la
  désignation ou de la description de l'affaire : reconnu (`remAuto`), imprimé et affiché de même, converti à la première modification —
  posé à la création d'un devis sans remarques (enveloppe de `ch02dCommit` ; une copie garde les remarques de l'original), **repris du projet** (Paulo, même jour :
  « conserver ce texte type pour tous les projets, celui-ci peut être modifié par projet », choix « repris du projet ») : un nouveau devis reprend le texte du dernier devis du
  même projet qui en a un (`remProjet` : date de modification puis numéro, corbeille exclue, nom de l'affaire automatique compris), le texte type du bureau seulement pour le
  premier devis d'un projet ; **texte de base** (Paulo, même soir : « voici le texte que le devis doit avoir à la création de devis ; ce texte peut être adapté pour chaque
  devis et projet, mais c'est le texte de base » ; `REM_TYPE` = ce texte) : seul un texte tenu dans l'app est repris (`remSg` : `reglages.infoSg` — posé à la création et
  quand le TEXTE change dans les Paramètres (`remCanon` : texte tel qu'affiché, une cellule par libellé ; pas pour une ligne vide ajoutée puis retirée, ni pour la seule date
  des plans), texte type inséré, date écrite dans le texte —, ou devis créé dans l'app avant ce drapeau : `infoAffaire` + `indiceIcc`) ; le plus récemment adapté d'abord
  (`reglages.infoSgLe`, sinon date du devis) ; texte vidé non repris ; lignes modèles « [...] … » écartées (`remModele`) ; les textes des devis venus de l'ancien logiciel ne sont jamais repris (variantes, phrases propres à un ancien devis, « [...] Information sur niveau de
  précision ») : un nouveau devis de ces projets reçoit le texte de base. Un « Devis provisoire » vide de 99TST (base de l'aperçu de Paulo, supprimé) avait été créé avec une
  version plus ancienne de la page (ni titres, ni indice, ni texte) ; création réelle vérifiée le 07.11.2026 (99TST et quatre autres affaires : texte de base ; texte
  adapté dans l'app repris par le devis suivant du même projet ; relecture contradictoire : 6 défauts confirmés, corrigés). « Phase du devis » : ancien état comparé sans
  tenir compte des apostrophes ni des espaces (`phDe` + `normTxt` : « Projet de l'ouvrage » des anciens devis = 32) ; chaque devis reste modifiable pour lui seul, un devis existant n'est jamais modifié ; bouton « Insérer le texte type » pour un devis
  existant (à la suite, confirmation s'il y a déjà des lignes) — retiré le même soir (« supprimer » ; code `remAction` 'type' gardé, plus appelé), ainsi que le texte d'aide gris sous « + Ajouter une ligne » ; textes libres 1 à 5 et « Commentaire » retirés
  de la page, valeurs gardées dans le devis ; « Titres » retiré à la
  demande : les titres des documents — page de garde, 1 chiffre, 2 chiffres, document principal — prennent le nom de la version du devis à sa création, enveloppe de
  `ch02dCommit` : en-tête et contenu créés ensemble, nouveau devis, Dupliquer, Dupliquer et modifier, import ; devis existants : titres inchangés ; un champ modifié dans
  l'onglet ne réécrit plus les titres par défaut), un titre et une phrase d'aide par champ ; même enregistrement que la fenêtre (`ch02aPrefInit`,
  `ch02aPrefApply`, `X.touch`) à chaque champ modifié (change, Entrée), arrondi changé → lignes recalculées (message) ; sans droit (`ecrit()` et `ch02aCanEdit`) : champs grisés ;
  page redessinée quand les valeurs enregistrées diffèrent de celles affichées (signature `parSig`, posée avant chaque enregistrement fait dans l'onglet : le curseur et le clic
  suivant ne sont jamais perdus ; un conflit 409 ou un autre poste redessine la page, le champ qui avait le curseur le garde) ; « Arrondi » demande confirmation (recalcule le TTC de
  toutes les lignes de calcul) ; en plein écran, les onglets Documents et Paramètres gardent le bouton de sortie. La fenêtre du moteur (`ch02aSettings`) reste, plus appelée par SUBGestion 3.
  **Indice des prix de la construction automatique (07.11.2026, bloc 47, `subgestion3/sg3_icc.js`, concaténé en dernier ; Paulo : « un indice que tu mets à jour toi
  automatiquement, que je ne souhaite pas modifier manuellement ; qu'il se mette à jour lors de la création du devis et que tu indiques sur la base de quel indice avec l'année »)** :
  Indice suisse des prix de la construction de l'OFS, région lémanique (VD, VS, GE), bâtiment — tableau `cc-t-05.05.01` (« Évolution des prix de la construction (multibases),
  valeurs par grande région et par type d'objet », codes `<REG_02>` / `<OBJ_03>`, une feuille par base : 1998, 2010, 2015, 2020, 2025 = 100), publié en juin (valeurs d'avril) et
  en décembre (valeurs d'octobre). Lu sur `https://dam-api.bfs.admin.ch/hub/api/dam/assets?orderNr=cc-t-05.05.01` puis `/assets/<id>/master` (accès ouvert depuis une page
  web, aussi en file:// ; xlsx décompressé par `dezip` + `DecompressionStream`, lu par `lireXlsx`), 15 s après le démarrage puis tous les 3 jours, fichier téléchargé seulement si
  l'OFS en a publié un nouveau ; copie dans le navigateur (`localStorage` `sg3_icc`) ; valeurs intégrées `ICC_INT` (tableau du 18.06.2026, jusqu'à avril 2026 : 100.3 en base
  octobre 2025, 116.1 en base octobre 2020) si l'OFS est injoignable. Création d'un devis (`ch02dNewContent`, `ch02dCopy` : nouveau, Dupliquer, Dupliquer et modifier, import) :
  dernière valeur publiée dans la base la plus récente → `reglages.indiceIcc` {v, p (AAAA-04|10), base, le, serie} et `reglages.indice` (valeur lue par les anciens modèles,
  `constructionIndex`). Devis créé avant : indice d'après la date du devis (`ch02aDate`), base en vigueur à cette date (base B dès juin B+1) et dernière publication à cette date
  (avril → 20 juin, octobre → 20 décembre), rien n'est écrit. Jamais saisi : Paramètres ▸ Indice en lecture seule (valeur, « avril 2026, base octobre 2025 = 100 », série,
  origine, source) ; fenêtre du moteur : champ en lecture seule ; `ch02aPrefApply` remet toujours l'indice calculé. `nas/nettoyer.py` : `dam-api.bfs.admin.ch` admis.
  Relecture du même jour : relecture aussi toutes les 6 heures (app restée ouverte), toutes les 6 heures au lieu de 3 jours quand une publication est attendue
  (`attendu()`), et juste avant la création d'un devis (enveloppe de `ch02dHeadDialog`, attendue au plus 4 s après OK) ; fichier relu aussi si l'OFS l'a remplacé sous le même
  numéro (`bfs.lastUpdatedVersion`, `maj`) ou si la lecture a changé (`ICC_FMT`) ; la source affichée est la publication d'où vient l'indice enregistré (`indiceIcc.src`).
  DeltaSub.html seul : champ manuel d'origine. Débogage `window.SGICC` (`actuel()`, `a(date)`, `devis(E,doc)`, `rafraichir(true)`).
- **Documents des estimations (05.11.2026, bloc 38, `subgestion3/sg3_estimation.js`, concaténé en dernier ; Paulo : « dans Détermination des coûts - Estimation avant-projet (2) il n'est pas possible de créer un fichier pdf du document »)** :
  le lot 4 n'avait jamais été construit (`ec4SectionDocuments`, `ec4PrintOld`, `ec4PrintRefQuantities` n'existaient pas ; le moteur les appelle par leur nom, `ecExt`). Ils sont définis ici, DeltaSub.html inchangé. Calcul des coûts ▸ ELEMENTS ▸ Documents : ligne « Estimation des coûts »
  (état, Ouvrir / Créer le document, Créer le PDF, Ouvrir le PDF, Réglages ▾ — options du cahier des charges dans `P.impressionDoc`, par estimation —, Supprimer ▾), puis Fichiers PDF (zone du moteur, dossier `Construction/Costplanning/<P>/<D>/documents/archive`). Document = copie du modèle
  `costPlanningDocument`, collection propre **`sgestimdoc`** (ID `<document>/element`, `doc:null` = effacé, dans `HEAVY`), préparée par `ch02cPrep`, remplie ici, puis `svDpHTML` : papier des contrats et PDF sans serveur par le bloc 31. Consulter n'écrit rien ; « Créer le PDF » ne crée le document qu'après
  confirmation du nom. Page de garde + 7 tableaux (Grandeurs référentielles, Vue d'ensemble, Eléments, Descriptif, CFC, Chiffres-clés, Ecologie), avec les fonctions de l'écran (`ecaOverview`, `ecqQrRows`, `ecqCostPerQ`, `ecqVolumeRows`, `ecqKfRows`, `ecGv`) ; seule la liste CFC détaillée est recomposée
  (`ec4Kag`, mêmes règles que `ecBooked`, total = `res.cfc.total`). Porte sur la liste filtrée de l'éditeur (filtre signalé sur le document et sous la ligne). Arrondi 1 / 100 / 1000 : Vue d'ensemble et Eléments seulement (`D.rd`), reste sur le calcul exact. Montants en rouge (bloc 31) ; pourcentages, volumes,
  chiffres-clés et valeurs écologiques en noir (`sansRouge`). Section sans donnée non imprimée. Écarts voulus à l'original : sections Ecologie et Descriptif masquées sans données, champ Filtre rempli, colonnes Ouv. / SE / Comp. retirées si vides, libellé « Total » de la liste CFC, élément éventuel retiré si l'option est décochée,
  arrondi corrigé pour les montants négatifs. Reste à faire (hors périmètre, messages du moteur inchangés) : `ec4CreateEstimate`, `ec4ExportSia451`, `ec4ExportFiles`, `ec4ImportSia451`, `ec4ObjectData`. Limites : k4 et k5 de la vue d'ensemble, images et lignes CAN non traités ; duplication et suppression d'une estimation ne suivent pas `sgestimdoc`
  (orphelin sans effet) ; `sgestimdoc` dans `SG_T_CHANTIER` (corrigé le 10.12.2026 ; côté NAS : « chantier : écriture » et projet modifiable, comme la page). Styles `#sgec-css`, débogage `window.SGEC`. Copie d'avant : `subgestion3/_backup_20261105_avant_documents_estimation/`, `SUBGestion3_backup_20261105_avant_documents_estimation.html`.
  **Essai du 06.11.2026 sur un NAS local (page nettoyée, `serveur_deltasub.py`, mot de passe et profils)** : mode bureau, fichiers sur le serveur, `sgestimdoc` filtré par périmètre (document d'un projet hors périmètre non servi). Chef de projet : document et PDF sur ses projets. Collaborateur (« chantier : lecture », « documents : dépôt ») : consulte le document, peut créer le PDF (dépôt, accepté par le serveur), ne crée pas le document et n'a pas les réglages (grisés depuis ce jour, le serveur les refusait en 403).
  **Descriptifs & devis, même jour** : ligne d'un document (`docsLignes`, sg3_devis.js) : état et « Ouvrir le PDF » tiennent compte du PDF créé par « Créer le PDF » (dossier `archive`, nom proposé, `pdfLigne`) ; le moteur ne connaît que le PDF officiel `documents/<genre>.pdf`, la ligne restait « sans PDF » juste après la création. Règles du moteur (`ch02cPdfHas`) inchangées.
- **Contrôle des coûts au graphisme des devis (bloc 50, `subgestion3/sg3_coco.js`, concaténé en dernier par `construire.py`)** — **Liste** (écrite le
  09.11.2026, Paulo : « corriger le design de la liste, reprend le principe de devis » ; restée hors de l'app jusqu'au 10.11.2026 : `window.VIEWS` / `window.VIEW` sont
  des `const` / `let` du moteur, pas des propriétés de window — le bloc s'arrêtait d'office ; tests remplacés par `typeof VIEWS` / `typeof VIEW`) : page du projet ▸
  Contrôle des coûts (`ccDomain`) et liste de tous les projets (`VIEWS.coco` sans document ouvert) = page `SGSV.outils.monter` comme les devis (bandeau, chiffres,
  statuts, recherche, tableau Variante / N° / Statut / Remarque / Coût probable TTC / État du coût TTC / Modifié / Par ; clic = ouvrir, clic droit = en-tête,
  dupliquer, supprimer). **Éditeur ouvert (10.11.2026, Paulo : « modifier la présentation comme pour le devis, ajouter les documents dans la barre du haut, etc. »)** :
  `ccEditor` enveloppé (`habillerEd`), éléments du moteur déplacés tels quels — bandeau jaune (numéro, statut, variante, désignation, maître de l'ouvrage, version,
  modification ; « ‹ Contrôles du projet » = page du projet ▸ Contrôle des coûts), chiffres (Devis général, Mutations, DG révisé, Contrats + avenants, Paiements,
  Coût probable, État du coût — TTC, une rangée ; état du coût rouge si dépassement, vert si économie), **onglets = sections du moteur** (menu de gauche masqué, ses
  éléments servent toujours : un onglet clique l'élément) **puis Documents** : choix sous les onglets « Fichiers déposés » (`ccDocsDraw`) et les documents de chaque
  section (`ch01aDocNode`) ; chaque document (panneau `ch01aPanel`) en ligne comme l'onglet Documents du devis — titre, état (Pas encore créé / Document créé),
  actions Ouvrir ou Créer le document, Créer le PDF, Renommer…, Supprimer le document (celles du menu « Document » du moteur), puis ses fichiers PDF (`decoDocs`,
  refait quand un panneau se redessine). Barre : Nouvelle écriture, Présentation (sans « 1 à 3 chiffres »), **CFC Tout · 3 · 2 · 1** (Contrôle du coût et Devis
  général ; `sg3_coco_niv` ; copie, CSV et impression du tableau = lignes affichées, `tableText` filtré le temps de l'appel), Imprimer ▾ (tableau A4 paysage,
  documents de la section, fichiers déposés — **depuis le 20.11.2026 : le document PDF de l'onglet seulement**, « Documents · <section> » et « Fichiers déposés » retirés de tous les onglets à la demande de Paulo (« supprimer » ; ils sont dans l'onglet Documents), `sg3_coco.js` bImp), Paramètres (légende des couleurs des écritures retirée de la barre le 14.11.2026, Paulo : « supprimer »), Fonctions ▾ (éditer, supprimer,
  copier, exporter, enregistrer), plein écran (Échap). Tableau au graphisme du devis : CFC à 1 chiffre sur trame bleu nuit pâle, 1re et 2e colonnes fixes au
  défilement horizontal, total général encadré ; clic droit sur une ligne = Éditer / Supprimer l'écriture (lignes de détail ; toutes les lignes des autres
  sections), Nouvelle écriture ▸ ; ↑ ↓ Entrée. Classes `sgce-*` (liste : `sgcc-*`), `window.SGCC` (`SGCC.ed` = état de l'éditeur). DeltaSub.html seul garde ses écrans.
  **Colonnes du contrôle du coût = celles de Deltaproject (10.11.2026, Paulo : « dans le contrôle du coût reprends les colonnes identiques à Deltaproject », choix
  « Standard de l'ancien logiciel »)** — moteur `DeltaSub.html` (v1, v2, v3 reconstruites) : **colonne CFC fixe et toujours la première** (Deltaproject ne la met
  pas dans ses présentations : les présentations reprises ne l'avaient pas) ; **présentation par défaut de tous les contrôles des coûts = « Standard » de
  Deltaproject** (manuel ▸ Contrôle des coûts ▸ Disposition des colonnes ; titres des colonnes de l'ancien logiciel) : CFC,
  Désignation, Entreprise, DG TTC, Mutations TTC (à la place de « Transferts TTC » depuis le 11.11.2026, demande de Paulo), Modifications TTC (titre de la colonne des variations de coût, ex-« Variations TTC », 11.11.2026 ; famille HT / TVA et mutations 2 renommées de même ; menu « Variation … » et fenêtre « Variation de coût » inchangés ; « Plus-/moins-values » essayé puis annulé le même jour), DG rév. TTC, Contrats + avenants TTC, Paiements TTC, Coût probable TTC, Etat du coût TTC
  (`CC_PRES_DEF.Standard`, titres standards `CC_COL` — les titres propres du document, `titresColonnes`, ne valent que pour ses présentations) ; les présentations
  du document restent dans « Présentation » (« Standard (du document) » si le nom est le même ; celle d'un document créé dans l'app, identique, n'est pas répétée ; **depuis le 20.11.2026, la présentation « Standard » du document n'est plus proposée** — menu Présentation, Gérer, Récupérer d'un autre projet (`cpCache` de `sg3_coco.js`), Réglages ▸ Colonnes du PDF (sauf si elle est encore le choix enregistré du document) — ; Paulo : « supprimer » ; elle reste dans les données) ;
  `CCV.pres` = rang de la présentation du document choisie, null = Standard. L'impression du document « Contrôle du coût » (`ch01aFlex`) suit toujours la
  présentation favorite du document. Colonnes inconnues du moteur encore écartées : OUV (`og`), équations (`equ1`…), DG indexé (`kvTotInclFac`), montants par m² /
  m³, contrat/DG rév. − paiements (`contractKvMinusAccordPayment`). Copie d'avant : `DeltaSub_backup_20261110_1810_avant_colonne_cfc.html`. Liste : « -0.00 » évité,
  rendu même sans contrôle des coûts dans la base (relecture du 10.11.2026).
  **Onglets et titres (11.11.2026, annotations de Paulo)** : onglet « Devis général » placé avant « Contrôle du coût » (`SECS` de `sg3_coco.js` ; la section ouverte
  d'office reste le Contrôle du coût) ; titres des colonnes du tableau : « Contrats + avenants TTC » passe à la ligne avant « avenants » (espaces insécables avant « + » et
  avant l'unité HT / TVA / TTC, affichage seulement, `deco`). Onglet Devis général = base du contrôle, affichée seulement (Paulo : « il sert uniquement comme base au contrôle et doit uniquement être affiché, pas de
  modification possible ») : « Nouvelle écriture », « Paramètres » et « Fonctions » masqués (classe `dg` de `.sgce`), clic droit sans menu ; Présentation, CFC et Imprimer restent
  (« Attribuer le devis général validé » et « Configuration » : dans « Paramètres » des autres onglets).
  **Onglet Devis général ▸ Imprimer ▸ « Devis général (PDF) » (11.11.2026, Paulo : « identique à devis général avec les mêmes options, vertical, etc. et calcul »)** :
  seule entrée du menu Imprimer de cet onglet (« Imprimer le tableau (A4 paysage) » et « Fichiers déposés » retirés) ; ouvre le document « Devis général » du devis d'origine, exactement comme Descriptifs & devis ▸ Documents
  (même fenêtre `vueDocG`, mêmes réglages enregistrés dans ce devis : format, descriptif, lignes de calcul, montants, sauts de page…) — `dgDuDevis` de `sg3_coco.js` :
  contexte de devis réduit (`ch02aCtx` : E, en-tête, projet ; `touch` = `ch02aSave`) puis `ch02cOpen(X,0)` (→ `dgOuvrir`). Devis d'origine : `C.devisSourceId` (noté par
  `ccAssignDG` du moteur depuis ce jour), sinon le devis du projet dont le total TTC est celui du devis du contrôle (validé et le plus récent d'abord) ; aucun : message.
  Titre de la fenêtre « Contrôle des coûts · Devis général » (`X.sgde.lb`, lu par `vueDoc`).
  **Onglet Devis général = tableau du devis d'origine, en lecture seule (11.11.2026, Paulo : « ajoute les options d'affichage comme dans devis général : calcul,
  commentaires, etc. »)** : `dgVue` (`sg3_coco.js`, appelé par `deco`) remplace le tableau du moteur par celui de Descriptifs & devis — `ch02aDraw` sur un contexte réduit
  du devis d'origine (`devisSource`), puis `SGDE.deco` (styles `SGDE.cssD`) : présentations Standard, Avec colonnes honoraires, Toutes les colonnes, … avec le calcul de prix,
  Avec le descriptif et le calcul de prix, Avec le descriptif, subdivisions, positions sans montant (menu Présentation de l'onglet : `dgPresMenu`) — sans « Avec colonnes
  honoraires » ni les colonnes d'honoraires (% soumis, Montant soumis HT, Définitif : `grid` filtré pendant `ch02aDraw`), dans le contrôle des coûts seulement (même jour) ; choix du poste
  `sg3_coco_dgv`, sinon la présentation enregistrée dans le devis ; rien n'est écrit (pas de double-clic de calcul ; `deco` de sg3_devis.js ne pose plus le « montant
  saisi » quand `X.sgde.ro`). Sans devis d'origine : tableau du moteur (montants du contrôle). **CFC Tout · 3 · 2 · 1 à droite de la ligne des onglets**, comme le devis
  (`ong.append(ongL,niv)`), pour l'onglet Contrôle du coût comme pour Devis général (masqué ailleurs).
  **Onglet « Liste des écritures » (11.11.2026, Paulo : « regrouper [Mutations, Adjudications, Paiements] dans une liste qui s'appelle liste des écritures », choix : un
  onglet, trois sous-listes)** : un seul onglet à la place des trois (`ECR`), puis la ligne « Liste des écritures · Mutations · Adjudications · Paiements » (`esub`,
  comme le choix des documents) ; chaque liste garde ses colonnes, totaux et fonctions ; l'onglet rouvre la dernière sous-liste choisie (`ED.ecr`).
  **Imprimer d'une liste des écritures (même jour, Paulo : « reproduire les mises en page de devis général ou contrôle du coût pour les listes des paiements, mutations,
  adjudications »)** : « Liste des mutations (PDF) », « Liste des adjudications (PDF) », « Rapport des paiements (PDF) » remplacent « Imprimer le tableau (A4 paysage) »
  (`LISTE_DOC`, `ouvrirListe` de `sg3_coco.js`) : le document de la liste (Documents ▸ <liste>, même enregistrement `cocodoc`) dans la fenêtre au graphisme du devis
  général (bloc 52 : page de garde, tableaux bleu nuit, réglages) ; pas encore créé : créé d'office sous son nom par défaut (`ch01aNew`, `fixe`). Le moteur expose le
  contexte de l'éditeur (`CCV.cur = {C, p, doc, id, touch}`).
  **Barre et colonnes propres à chaque liste des écritures (11.11.2026, Paulo : « adapter la liste des éléments selon les éléments visibles dans le tableau paiement,
  adjudication… ; dans affichage adapter les colonnes possibles selon l'ancien logiciel, pour chaque type de tableau ; ne pas tout mettre dans affichage »)** —
  `sg3_coco.js` : **Nouvelle écriture** réduit aux écritures de la liste (`NOUV`, `nouv`, aussi au clic droit) : Mutations = transfert, variation, renchérissement ;
  Adjudications = contrat, avenant ; Paiements = sur contrat, hors contrat ; « Avenant (contrat n) » et « Paiement sur contrat (contrat n) » prennent le contrat de la ligne
  choisie dans la liste (avenant lié : son contrat ; paiement : son contrat), sinon la règle du moteur (CFC choisi dans le contrôle du coût, sinon grisé).
  **Présentation** d'une liste = Standard (colonnes d'origine) · Personnalisée · « Affichage … (colonnes) » (`listePresMenu`) — sans les présentations ni les couleurs du
  contrôle du coût. Fenêtre = `ccAffichage` du moteur avec l'option `liste` {titre, cat, def, std, cols, set} (DeltaSub.html : sans onglet Couleurs, sans colonne fixe,
  mêmes recherche, cases par catégorie et glisser pour l'ordre). Catalogues par liste (`LDEF(sec,C)`) d'après les colonnes de l'ancien logiciel pour ce type de
  tableau : **Mutations** (Mutation : n°, date, genre, centre 1 / 2, statut, remarque, commentaire ; Positions : origine, entreprise d'origine, destination,
  entreprise, contreparties ; Montants : HT, TVA, taux, TTC, transferts, modifications, renchérissement), **Adjudications** (lot, entreprise, genre, n°, date,
  statut, désignation, description, niveau des prestations, délai de garantie, prioritaire, lié au contrat, ouvrage, localisation ; HT, TVA, TTC, contrats, avenants,
  contrats + avenants HT / TTC ; paiements TTC, contrat − paiements, nombre de paiements, paiement final), **Paiements** (lot, entreprise, n°, date, genre, statut,
  ordre, n° du contrat, n° et date de facture, commentaire, description, dernier paiement, niveau des prestations ; brut, HT, TVA, TTC, sur contrat, hors contrat,
  renchérissement, retenue de garantie, paiements à ce jour ; compte d'entreprise, bénéficiaire, compte du MO). Choix enregistré dans le contrôle des coûts
  `C.listeColonnes` = {mutations, adjudications, paiements} (clés dans l'ordre ; Standard = clé retirée). `grid` enveloppé : seul le tableau de la liste (signature des
  colonnes d'origine `LSIG`) reçoit ses colonnes ; les colonnes d'origine gardent leur définition (tri, valeurs). Les PDF des listes ne changent pas. Essai 99TST :
  toutes les colonnes des trois listes affichées sans erreur (133 paiements, 33 contrats et avenants, 13 mutations).
  **Paiements toujours par numéro de paiement (11.11.2026, Paulo : « supprimer le tri et laisser trier par numéro de paiement »)** : `ch01dOpt` enveloppé
  (`sg3_coco.js`, tri enregistré ignoré) — écran (bouton « Tri » du moteur retiré, pas de tri par les titres de colonnes : `payNum`) et PDF « Rapport des paiements »
  (choix « Tri » retiré des réglages, `sg3_coco_docs.js`). Filtre et récapitulatif de TVA inchangés. DeltaSub.html seul garde son tri.
  **Listes des mutations, des adjudications et des paiements en PDF : n° de CFC comme le devis général (même jour, Paulo : « aligner CFC à info et ramener le n° de
  CFC comme pour les devis général », « corriger pour mutation et adjudication »)** : `listeOctets` (`LISTES_DG`, géométrie `geo` passée à `sortie`) — n° de CFC dans
  la marge à x 85.04 (largeur `DG_CFC`), désignation et textes dès x 125.72 (colonne « +41… / info@ » du pied), bord droit sur la barre du numéro de page (largeurs
  `SGDE.livret.DG_WL` / `DG_WP`) ; tableau sans n° de CFC (totaux par genre, « Montant des contrats »…) : 1re colonne vide, libellés à x 125.72. Les autres documents du
  contrôle des coûts gardent le CFC à la marge (x 28.35, décision du 10.11.2026). `ch01bIds` enveloppé : n° de CFC toujours dans les listes des mutations et des
  adjudications, même si la présentation favorite n'a pas la colonne CFC (99TST : la liste des mutations n'avait aucun n°).
  **Liste des écritures sans « Paramètres » (même jour, Paulo : « supprimer des listes des écritures »)** : bouton masqué dans les trois listes (`.sgce.ecr .sgce-par`) ;
  « Attribuer le devis général validé » et « Configuration » restent dans l'onglet Contrôle du coût.
  Même jour (« supprimer du menu Fonctions, garder dans le bouton de droite ») : dans les trois listes, « Fonctions » = copier, exporter CSV, enregistrer ;
  « Éditer l'écriture » et « Supprimer l'écriture… » seulement au clic droit sur une ligne (et double-clic = éditer). Contrôle du coût : Fonctions inchangé.
  **Rapport des paiements ▸ « Récapitulatif de la TVA » visible (même jour, Paulo : « l'activation de ce bouton ne fait rien »)** : le moteur ajoutait les lignes
  « Total TVA x % » après le « Total » du tableau des paiements, en dernière page (rien ne changeait à l'écran ouvert) ; `listeOctets` les place sur la page du
  récapitulatif, sous « Total paiements » : intertitre « Récapitulatif de la TVA », puis une ligne « TVA x % » par taux (CHF, HT, TVA, TTC ; `ch01dVat` sur les
  paiements filtrés) ; retirées du tableau des paiements seulement une fois placées.
  **Pied des trois listes à l'écran, montants sous leurs colonnes (même jour, Paulo : « aligner les montants avec les colonnes en lien », « pour les 3 listes »)** :
  `piedListe` (`sg3_coco.js`, après chaque dessin de la liste par l'enveloppe de `grid`) ajoute un `tfoot` au tableau ; colonnes additionnées = `SOMME(sec,C)` (montants
  d'origine et colonnes « Affichage » qui portent un montant), libellé sur les colonnes qui précèdent le premier montant. **Paiements** : « Récapitulatif de la TVA »
  (si la case du moteur est cochée ; remplace sa carte séparée sous le tableau) — une ligne par taux (HT, TVA, TTC) —, puis « Total ». **Mutations** :
  Modifications, Renchérissement, (Autres), Transferts (montants déplacés, sans effet sur le DG révisé), « Total des mutations » = modifications + renchérissement
  (= Mutations TTC du bandeau). **Adjudications** : Montant des contrats, Montant des avenants, Total des adjudications (= Contrats + avenants TTC). Essai 99TST :
  totaux égaux aux chiffres du bandeau, montants alignés au pixel sous leurs colonnes.
  **Ordres de paiement sans « Paramètres » ; Comptes d'entreprise dans Liste des écritures (même jour, Paulo : « supprimer paramètre dans ordres paiement »,
  « à glisser dans listes »)** : classe `ord` de `.sgce` (bouton masqué) ; `ECR` = Mutations, Adjudications, Paiements, Comptes d'entreprise (plus d'onglet « Comptes
  d'entreprise » ; quatrième liste de la ligne « Liste des écritures », sans Paramètres, Fonctions sans éditer / supprimer) ; clic droit sur une entreprise : menu du
  moteur (« Synchroniser l'adresse … »), jamais « Éditer / Supprimer l'écriture » (une ligne = une entreprise). Onglets (ordre du même jour, « déplacer ») : Devis
  général, Contrôle du coût, Ordres de paiement, Arrêtés de compte, Liste des écritures, Documents.
  **Plus d'« Enregistrer » dans Fonctions (même jour, Paulo : « à quoi sert enregistrer », puis « supprimer partout »)** : chaque modification du contrôle des coûts
  est déjà enregistrée (`touch` → `save`) ; le bouton ne faisait que réécrire l'état et changer « modifié le … par … ». Fonctions = (Éditer, Supprimer l'écriture
  hors listes des écritures) + Copier le tableau, Exporter en CSV.
  Clic droit dans les listes des écritures (même jour, « supprimer ») : Éditer / Supprimer l'écriture seulement, plus de « Nouvelle écriture » (reste dans la barre) ;
  onglet Contrôle du coût : clic droit inchangé (Nouvelle écriture sur une position).
  Ligne des listes sans le libellé « Liste des écritures » (même jour, « supprimer texte »), alignée sur les onglets ; ordre (même jour, signe d'interversion) :
  Mutations, Paiements, Adjudications, Comptes d'entreprise (`ECR`).
  Listes des écritures sans « Nouvelle écriture » (même jour, « supprimer ») : barre = Présentation, Imprimer, Fonctions ; les écritures se créent dans l'onglet
  Contrôle du coût (le filtre `NOUV` du menu reste en place, sans effet visible).
  **Présentations enregistrées des listes (même jour, Paulo : « personnalisé ; une option permettant d'enregistrer une présentation selon les colonnes et
  éléments affichés ; dès que j'enregistre, la vue s'enregistre sous Standard ; récupérer les présentations depuis une autre affaire »)** — menu Présentation de
  Mutations, Paiements, Adjudications : Standard, puis les présentations enregistrées (cochée = colonnes affichées identiques ; `lpActive`), « Personnalisée (non
  enregistrée) » si les colonnes ne correspondent à aucune ; « Personnalisé … » (ex-« Affichage … (colonnes) » ; fenêtre « Présentation personnalisée · <liste> »,
  `ccAffichage` option `liste.titreDlg`, DeltaSub.html) ; « Enregistrer la présentation … » (nom, même nom = remplacée ; colonnes et, pour les paiements, récapitulatif
  de TVA) ; « Gérer les présentations … » (renommer, supprimer) ; « Récupérer d'un autre projet … » (contrôles des coûts des projets permis qui ont des présentations
  ou des colonnes personnalisées, la plus récente d'abord ; cases par liste, celles de la liste ouverte cochées ; nom déjà pris : « nom (n° du projet) »).
  Données du contrôle des coûts : `C.listePresentations` = {mutations|paiements|adjudications: [{nom, cols, recap}]}, `C.listePresActive` = {clé: nom}
  (`lpL`, `lpSetCols`, `lpAppliquer`, `lpEnregistrer`, `lpGerer`, `lpRecuperer`). Libellés écrits « projet » (sgLib change « affaire » en « projet » et donnait
  « une autre projet »). Essai 99TST : enregistrer, appliquer, Standard, renommer, reprendre d'une autre affaire ; données d'essai retirées.
  Onglet Documents : ligne des documents sans le libellé « Documents » (même jour, « supprimer texte ») ; « Fichiers déposés » en tête, aligné sur les onglets.
  **Documents du contrôle des coûts conformes au devis général (même jour, Paulo : « revoir la mise en forme des tableaux, reprendre le principe des tableaux pour
  l'impression des documents conforme au devis général »)** : registre daté des PDF du devis (`sg3_devis.js`) étendu aux PDF des documents du contrôle des coûts —
  `PDF_COCO` (dossiers `…/Costcontrol/<projet>/<document>/coco/<section>…`, sauf `documents` = fichiers déposés), `M.reg()` (= devis ou PDF_COCO) à la place de
  `M.devis()` pour les colonnes Créé le / Validé le / Par / Commentaire / action « Valider ▾ », la vue des PDF en cours, le clic droit d'état et les rubriques
  Archivés / Effacés sous chaque liste (`pdfStock` appelé après le dessin de la liste ; groupes Devis · Descriptif · Honoraires seulement pour le devis) ; PDF
  enregistrés = archive définitive aussi (`PDF_FIGE` : nom déjà pris → « (2) », suppression refusée → « Supprimer » = rangé dans Effacés) ; styles des listes
  (`#sgde-css`) injectés par `pdfEtCss`. `sg3_coco.js` (`decoDocs`) : ligne du document = Ouvrir / Créer le document, Créer le PDF, **Ouvrir le PDF** (validé le
  plus récent, sinon le dernier créé), Renommer…, Supprimer le document ; bouton « Fichiers PDF ▾ » masqué (`.sgce-dpdf.reg`, même menu au clic droit sur la liste).
  Essai 99TST (PDF fictif, retiré) : Créé → Validé → Archivé ; devis général inchangé. Copie d'avant : `subgestion3/_backup_20261111_avant_docs_coco_registre/`.
  Toutes les rubriques (même jour, « pour l'ensemble des onglets ») : `decoDocs` pose `M.coco` sur chaque liste de PDF d'un document (aussi un document de ligne —
  Mutation, Document d'adjudication, Arrêté de compte, Entreprise, Ordre de paiement — encore sans dossier faute de ligne choisie) et la redessine au registre ;
  tableaux des sections : « x » des colonnes Document, PDF, Bon de paiement PDF, Annexe PDF à la facture → coche bleu nuit (`.sgce-ok`). Les listes « Facture
  d'entrepreneur » et « Autres annexes au paiement » (pièces jointes d'un paiement) ne sont pas des documents de l'app : inchangées.
  **Mise en forme de l'onglet Documents = celle du devis général (même jour, Paulo : « faire correspondre contrôle du coût à devis général pour tous les onglets
  documents »)** : pleine largeur (cadre du moteur à 780 / 980 px annulé), sans panneaux encadrés ; chaque document = ligne au filet noir de 2 px (titre, état
  « Document créé · sans PDF » / « … · PDF créé : <nom> » comme `ETAT_DOC`, actions) ; « Fichiers PDF » en titre gras sous un filet noir, liste sans cadre et sans
  hauteur fixe ; tableaux des sections (`.sgce-dgb` : bloc qui contient directement un table.g) sans cadre, 420 px au plus, et leur titre (`.sgce-dhd` : élément
  juste avant) au même style que « Fichiers PDF ». Repérés par `decoDocs`, donc valables pour toutes les rubriques quelle que soit leur forme dans le moteur.
  Fenêtre des documents du contrôle des coûts sans « Modifier les textes… » (même jour, « supprimer », comme le devis) : lettres (contrat, avenant, mutation, bons,
  ordre de paiement, arrêté) avec Imprimer, PDF, Partager seulement (`sg3_coco_docs.js`, `actions` vide).
  Onglet Ordres de paiement : bouton « Imprimer ▾ » à côté de « Documents » (même jour, « ajouter imprimer » ; `ordImp`, appelé par `deco`) — « Ordre de paiement n° … (PDF) »
  (ordre choisi à gauche ; document `paymentorder/<ref>` ouvert, sinon créé d'office sous son nom) et « Bon de paiement n° … (PDF) » (paiement choisi à droite,
  `ch01dBonOpen`), dans la fenêtre des documents au graphisme du devis général.
  Onglet Arrêtés de compte : « Nouvelle écriture » = « Nouvel arrêté de compte … » seulement (même jour, « supprimer » ; `NOUV['ARRÊTÉS DE COMPTE']`, aussi au clic droit).
  **Comptes d'entreprise ▸ Imprimer = « Comptes d'entreprise (PDF) » (même jour, Paulo : « impression de la liste des comptes des entreprises, même design que pour
  les autres documents comme adjudications »)** : le moteur n'a pas de document pour cette liste ; `comptesOctets(E)` (`sg3_coco_docs.js`, `SGCD.comptesOctets`) fait le
  PDF au graphisme des listes (`sortie` : page de garde, en-tête, tableau bleu nuit, paysage ; texte dès x 125.72, bord droit sur la barre) — colonnes de l'écran
  (Entreprise, Contrats, Avenants, Contrats + avenants, Paiements, Contrat − paiements sur contrat, TTC), entreprises par nom, total en pied ; ouvert dans la
  fenêtre des documents (même jour, « ajouter la fenêtre d'option à droite » : `SGCD.comptesVue`, `SGDE.vue` avec un dialogue du moteur et un faux cadre — lecteur,
  Imprimer, PDF = téléchargement, volet Réglages Format Paysage / Portrait et Page de garde, enregistrés dans la fiche `cocodoc` <id>/entrepreneur-liste, sans document
  du moteur ; type `costControlEntrepreneurList` ajouté à `LISTES`). ⚠ `num` de `sg3_coco_docs.js` lit un nombre : formater
  avec `window.num` (moteur).
  Sans colonne CFC (même jour, « supprimer l'élément qui dépasse ») : tableau et bande bleu nuit dès x 125.72 (`geo.x0 = DG_X0T + DG_CFC`), plus de colonne vide dans la marge.
  **Ordre fixe, plus de tri par les titres de colonnes (10.11.2026, Paulo : « pas possible de changer la liste, celle-ci ne doit pas être modifiable, supprimer
  l'organisation des colonnes » ; puis pour le devis : « supprimer la possibilité de modifier l'organisation du devis, les CFC doivent rester dans l'ordre »)** :
  option `noSort` de `grid` (DeltaSub.html : clic sur un titre sans effet, curseur normal, tri mémorisé ignoré), posée sur le tableau CFC du contrôle du coût
  (sections Contrôle du coût et Devis général) et sur le tableau des positions du devis (`ch02aDraw`, toutes les présentations ; avant, seulement « avec le calcul de
  prix »). Les listes (mutations, adjudications, paiements…) gardent leur tri. Copie d'avant : `DeltaSub_backup_20261110_1840_avant_tri_fixe.html`.
  **Signe des écritures « > » (11.11.2026, Paulo : « remplacer - par > »)** : à l'écran, les lignes d'écriture du tableau CFC (contrats, situations,
  paiements, mutations, provisions) commencent par « > » suivi d'une espace (« > Contrat 10.02.25[5] » ; espace demandée le même jour), au lieu de « - » (DeltaSub.html, lignes
  `ent:'> '+d.txt` du tableau du contrôle du coût ; v1, v2, v3 reconstruites). Les documents PDF gardent leurs règles (signe retiré).
  **Présentation ▸ Affichage … (colonnes et couleurs) (11.11.2026, moteur `DeltaSub.html`, après `CC_PRES_DEF` ; Paulo : « dans une option affichage, ajoute toutes les
  colonnes possibles qui se trouvent dans le contrôle du coût de l'ancien logiciel », puis « changer les couleurs de ces éléments [légende Mutations, Contrats,
  Paiements, Provisions / coût probable], cette nouvelle couleur devra intégrer le tableau du contrôle ; une palette de 256 couleurs pour chaque élément »)** :
  `CC_CAT` = catalogue complet de l'ancien logiciel (175 colonnes, identifiants `CH01A_IDD`, titres des colonnes de l'ancien logiciel : court = en-tête, long = liste), par catégorie :
  Subdivision, Devis général, Mutations du DG, DG révisé, Mutations 2 du DG révisé, DG révisé 2, Renchérissement ICC, Adjudication, Paiements, Garantie, Différences,
  Coût probable, Équations, Libres, Honoraires ; fusionné dans `CC_COL` (entrées existantes gardées ; `kvValue` = DG HT, affichait le TTC). Valeurs : HT =
  `ccCalc(ch01aHT(C))`, TVA = TTC − HT ; `ccExtra(C,R)` (mutations du centre 2, écritures icc / montantPlafonne / metre / libre1-3, paiements de renchérissement et
  paiements finaux, cumulés aux parents) ; `fx` (différences, DG révisé 2, par m² = `project.AREA`, par m³ = `sgVolumeSIA416` sinon `project.VOLUME`, bénéfice
  d'adjudication) ; équations 1 à 6 du document (`ccEval`, variables de deux lettres `CC_VARS`, avec ou sans crochets : « kc-cc », « [Ki]-[cc] ») ; colonnes
  d'information (`ccInfo` : n° d'adresse, entreprise et CFC, ouvrage, localisation, lot, n° / statut / remarque / genre / date / contrepartie de la mutation, n° /
  date / statut / genre / niveau des prestations / descriptif du contrat, genre / n° / date / statut / ordre / facture / description / compte / bénéficiaire du paiement,
  garantie de l'arrêté de compte) sur les lignes d'entreprise et d'écriture ; 14 colonnes sans données dans l'app (`nd` : indice de base, infos des mutations 2,
  honoraires) grisées. `ccAffichage(C,o)` : onglet **Colonnes** (recherche, cases par catégorie, « détails » pour les colonnes à écritures, liste ordonnée : cliquer et glisser une colonne pour la déplacer (11.11.2026, à la demande ; flèches ↑ ↓ retirées, repère bleu nuit à l'endroit du dépôt, défilement près des bords), ✕ pour la retirer,
  « Colonnes Standard » ; CFC toujours première, ni déplacée ni retirée) — « Standard » n'est jamais modifiée : une présentation **« Personnalisée »** du document
  (`app:true`, titres du catalogue) est créée ou mise à jour et choisie ; une présentation du document est modifiée en place ; onglet **Couleurs des écritures** :
  Mutations, Contrats et avenants, Paiements, Provisions / coût probable, palette `CC_PALETTE` de 256 couleurs (16 gris + 15 teintes × 16 clartés), « d'origine »,
  aperçu — enregistrées dans le document (`C.parametres.couleursDetails`, `ccCouleurs(C)`, défaut `CC_DEF_COUL` de l'ancien logiciel) et appliquées au tableau
  (`COLOR`) et au PDF « Contrôle des coûts » (`sg3_coco_docs.js`). SUBGestion 3 (`sg3_coco.js`) : la légende des couleurs de la barre (un clic ouvrait la palette sur l'élément,
  `CCV.affichage(tab, el)`) a été retirée le 14.11.2026 à la demande ; couleurs réglables par Présentation ▸ Affichage … ▸ Couleurs des écritures. Repli PDF `ch01aOvVal` : `fx` et `m` (HT / TVA) gérés, colonnes d'information et
  complémentaires vides. Copies d'avant : `DeltaSub_backup_20261111_avant_affichage_colonnes.html`, `subgestion3/_backup_20261111_avant_affichage_colonnes/`.
  **Contrôle du coût : menu Présentation comme les listes, fenêtre des colonnes seules (14.11.2026, Paulo : « ajoute dans contrôle des coûts le menu comme dans
  liste des écritures et la possibilité d'enregistrer dans présentation ; créer également la fenêtre pour la sélection des colonnes du tableau, uniquement pour le
  contrôle du coût ; vérifie les colonnes possibles de Deltaproject et crée-les dans cette fenêtre »)** — `sg3_coco.js` (`cpPresMenu`, onglet Contrôle du coût
  seulement) : Standard, présentations enregistrées, « Personnalisée (non enregistrée) », Personnalisé … (`cpAffichage` → `CCV.affichage('colonnes',null,{seul:
  'colonnes',titreDlg,setCols:cpSetCols,note})` : fenêtre « Présentation personnalisée · Contrôle du coût », onglet Colonnes seul, catalogue complet), Enregistrer la
  présentation … (`cpEnregistrer` : nom, même nom = remplacée, « Standard » refusé), Gérer les présentations … (`cpGerer` : renommer, supprimer ; « Standard » du
  document : nom fixe), Récupérer d’un autre projet … (`cpRecuperer` : contrôles des coûts des projets permis, ceux qui ont des présentations propres d'abord),
  puis Couleurs des écritures … (fenêtre des couleurs seule, `seul:'couleurs'`) et Afficher les détails. Présentations enregistrées = présentations du document
  (`C.presentations.controle` : {nom, app:true, travail:false, colonnes, options}), celles de l'ancien logiciel comprises, donc proposées aussi par le PDF « Contrôle
  des coûts » (Réglages ▸ Colonnes). Présentation de travail = entrée {travail:true} (« Personnalisée » ; une « Personnalisée » `app` d'avant compte comme telle) :
  « Personnalisé … » la crée ou la met à jour à partir des colonnes affichées, sans jamais modifier une présentation enregistrée ; « Enregistrer » la transforme
  en présentation nommée. Présentation affichée (`CCV.pres`, rang) retenue par poste et par contrôle des coûts (`localStorage` `sg3_coco_pres` : nom, « * » =
  présentation de travail ; `cpRestaurer` avant `ccEditor`, `ccOpen` enveloppé) ; choisir une présentation n'écrit rien dans le document (`CCV.cur.draw`).
  Entrées d'écriture grisées en lecture seule (`ch03dLecture`). Moteur (`DeltaSub.html`, v1 / v2 / v3 reconstruites) : `CCV.cur` = {C, p, doc, id, touch, pres,
  draw} ; `CCV.affichage(tab, el, x)` et `ccAffichage(C,o)` avec `o.seul` ('colonnes' | 'couleurs'), `o.titreDlg`, `o.note` (colonnes seules : rien n'est écrit sans
  changement) ; le menu du moteur seul (« Affichage … (colonnes et couleurs) ») reste, aussi dans les onglets Ordres de paiement et Arrêtés de compte.
  **Colonnes vérifiées sur l'ancien logiciel le même jour** (titres des colonnes
  et les 182 réglages d'affichage des colonnes de l'ancien logiciel) : le catalogue `CC_CAT` les couvrait sauf deux, ajoutées (177 colonnes) —
  `desc` « Descriptif » (id 230 ; Subdivision ; `ccPosDesc` : descriptif de la position, sinon celui du devis général d'origine — `C.devisSourceId`, sinon
  `SGCC.devisSource(C)` de SUBGestion 3 —, sur une ligne) et `finalPaymentStatus` « Statut de la garantie » (id 138 ; Garantie ; statut de l'arrêté de compte,
  `ARR_ST`). Pas reprises : `internRef`, `contractComment`, `paymentComment` (réglages sans titre de colonne dans l'ancien logiciel), colonnes WIR et colonnes des
  conditions (`cond…` : autres tableaux). Alias de l'ancien logiciel déjà couverts : genealPayment = generalPayment, workprocess = progress, paymentKind = payKind,
  garantyNumber = finalPaymentNr, kv2MinusKv2 = kv2MinusKv1, honor… = honorar…. Copies d'avant : `DeltaSub_backup_20261114_0931_avant_presentation_controle.html`,
  `subgestion3/_backup_20261114_0931_avant_presentation_controle/`, `SUBGestion3_backup_20261114_0931_avant_presentation_controle.html`.
  **Onglet Contrôle du coût ▸ Imprimer = « Contrôle des coûts (PDF) » (14.11.2026, Paulo : « lorsque je clique imprimer le tableau, je souhaite avoir la même mise en
  page que dans documents, et ouvrir la fenêtre du même type avec les options »)** : remplace « Imprimer le tableau (A4 paysage) » ; ouvre le document « Contrôle des
  coûts » de Documents ▸ Contrôle du coût (même enregistrement `cocodoc` <id>/overview) dans la fenêtre des documents (bloc 52 : page de garde, récapitulatif, tableau
  bleu nuit, volet Réglages — format, colonnes, parties, positions, écritures, sauts de page) ; pas encore créé : créé d'office sous son nom par défaut (`CC_DOC`,
  `ouvrirListe('CONTRÔLE DU COÛT')` de `sg3_coco.js`, comme les listes des écritures). Le document garde ses propres réglages (les présentations
  enregistrées sont proposées dans Réglages ▸ Colonnes).
  **Le PDF suit l'écran (même jour, Paulo : « Oui, suivre l'écran »)** : ouvert par Imprimer, le document prend la présentation affichée (`suivreEcran` de
  `sg3_coco.js` : réglage « Colonnes » `cocodoc.options.sgPdf.pres` mis sur la présentation de l'écran s'il diffère, enregistré dans le document — lecture seule : en
  mémoire pour la séance) ; ouvert depuis l'onglet Documents, il garde son dernier réglage. Sans présentation choisie (Standard), les écritures imprimées par défaut
  sont toutes celles du Standard de l'écran (`detDefaut(P,k)`, avant : celles de la présentation favorite du document). Niveau de CFC et « Afficher les détails » de
  l'écran : pas repris (réglages du document).
  **Mêmes valeurs qu'à l'écran** : moteur `ccValeurs(C,p,R,H)` (DeltaSub.html) = calcul des cellules partagé par le tableau (`ccEditor`) et le document
  (`ch01aOverviewJob`) : équations du document, montants complémentaires (`ccExtra`), calculs `fx` du catalogue — avant, ces colonnes sortaient vides ou sans les
  montants complémentaires dans le PDF. « Bénéfice d'adjudication » garde le calcul du document (DG révisé − contrats), de signe opposé à celui de l'écran : à trancher.
  Colonnes de texte du catalogue (n° du contrat, descriptif, statut…) et colonnes sans données : pas imprimées (`ovOctets` les écarte).
  **Fenêtre du Contrôle du coût = mêmes rubriques et mêmes cases que celle du Devis général (même jour, Paulo : « la fenêtre de l'impression du contrôle du coût est
  semblable à celle de devis général, avec les mêmes options ; corrige »)** — `items` de `sg3_coco_docs.js`, ordre `GROUPES` = Format, Colonnes, Positions, Écritures,
  Montants, Affichage, Sauts de page (rubrique « Parties » renommée « Affichage » pour tous les documents du contrôle des coûts) : Format Paysage | Portrait (portrait
  toujours possible ; au-delà de 5 colonnes, montants en corps réduit et titres abrégés `ABREV3`) ; Positions — « Afficher les positions sans montant » (`vides` →
  `options.sgPosVides` lu par le travail du moteur), « Seulement positions de 1 à 3 chiffres » (`niv` '3' | 'tout', à la place du choix CFC Tout · 3 · 2 · 1 ; un
  réglage '2' ou '1' d'avant reste honoré), « Descriptif » (`desc` : descriptif de la position sous sa ligne, style X italique gris, `ccPosDesc(C,cfc,true)` = texte de
  la position, sinon du devis général d'origine), « Afficher les entreprises » ; Écritures (le « calcul » du contrôle : inchangé) ; Montants — « Masquer les décimales »
  (`sansDec`) et « Arrondir à » aucun | 10 | 100 | 1000 (`arr`) : chaque montant imprimé arrondi pour lui-même (`mt`), pourcentages et chiffres clés non arrondis ;
  Affichage — « Volume SIA 416 et prix au m³ » (`chif` : VB du module Surfaces et volumes, coût probable TTC au m³ des CFC 2 et 1 à 9, au-dessus du récapitulatif à
  1 chiffre, `pg.chiffres`), « Récapitulatif CFC à 2 chiffres », « Contrôle du coût détaillé », « Page de garde », « Signatures ». Non repris du devis général (sans
  objet pour un contrôle des coûts) : calcul du devis (quantités et prix), variantes, pourcentages sur le total, montants de 1 à 4 chiffres, commentaire en colonne.
  Valeurs par défaut inchangées (aucune nouvelle case cochée), sauf les écritures du Standard.
  **Arrêtés de compte et Ordres de paiement ▸ Imprimer (même jour, « produis la même fenêtre dans arrêtés de compte et ordres de paiement »)** : « Arrêtés de compte
  (PDF) » et « Ordres de paiement (PDF) » remplacent « Imprimer le tableau (A4 paysage) » — plus aucun onglet n'a l'ancienne impression. `TABLES`, `tableOctets(E,k)`,
  `tableVue(E,k)` de `sg3_coco_docs.js` (`SGCD.tableVue`, appelé par `imprimerTable` de `sg3_coco.js`) : liste de l'onglet au graphisme des listes (page de garde, bande
  bleu nuit, total sur bande), fenêtre des documents avec Réglages (Format, Page de garde ; `cocodoc` <id>/finalpayment-liste et <id>/paymentorder-liste, sans document
  du moteur). Arrêtés : N°, Entreprise, Date, Statut, Garantie, Début et Échéance de garantie, Montant de garantie, Facture finale nette (liste et ordre de l'écran,
  `ch01cGarList`), totaux. Ordres : chaque ordre en gras (n°, date, maître de l'ouvrage, nombre de paiements, statut, total) puis ses paiements (CFC, bénéficiaire, n° de
  paiement, statut, montant), du plus récent au plus ancien, total général. Les documents eux-mêmes (bon de paiement, ordre de paiement, arrêté de compte) : maquettes
  demandées par Paulo le même jour (reproduction des documents du bureau + 5 variantes), `subgestion3/_backup_20261114_maquette_bon_arrete/` — choix fait le même jour (paragraphe suivant).
  Copies d'avant : `subgestion3/_backup_20261114_1001_avant_fenetre_controle_reglages/`, `DeltaSub_backup_20261114_1001_avant_fenetre_controle_reglages.html`.
  **Bon de paiement et arrêté de compte = variante 2 « Grand chiffre » (14.11.2026, Paulo : « j'aime bien la version 4 que je souhaite garder dans archives et appliquer
  la version 2 pour le moment », puis, deux documents du bureau à l'appui — un bon de paiement et un arrêté de compte, clients, jamais dans le dépôt : « voici les bons de paiement
  avec les données qui doivent apparaître sur le bon et l'arrêté de compte, ajoute et adapte la version actuelle », « il est possible d'avoir les documents sur deux pages
  si nécessaire »)** — dessin : `contenuDecompte` de `sgDsPdf` (`sg3_docsub.js`, option `o.decompte` = {etat, num, titre, no, chiffre {lib, sous, monnaie, montant}, blocs,
  sig}) : papier des contrats en portrait, colonne de x 125.72 à 510.68 ; filet noir de 1 pt à 100 pt du haut, état en rouge à droite, numéro en Light 26, titre en Bold 26
  (« Ordre de paiement n° … » / « N° … » à droite sur sa ligne), filet, puis le chiffre (libellé en capitales, ligne grise, montant en Bold 26 précédé de « CHF ») ;
  rubriques séparées par des filets gris, libellé en capitales à x 125.72, contenu dès x 222.98, interligne 12,5 ; blocs `rub` (lignes ; préfixe gris `p`, deux moitiés
  `p2` / `x2`, texte à droite `d`), `tab` (colonnes aux largeurs des valeurs, colonne de texte `flex` passée à la ligne, titres gris 7 pt sur deux lignes, `large` = dès la
  colonne des libellés, le libellé tenant lieu de titre à la 1re colonne ; rangées `s` : '' ligne, 'p' palier gras, 'q' Regular, 't' total gras à filet noir, 'i' gris, 'h'
  intertitre, 'v' espace), `par` (paragraphe) ; signatures en deux colonnes (libellé, nom, adresse, place, filet, « Lieu, date » / « Signature, tampon »), en bas de la
  première page sur le bas du logo, à 40 pt sous le texte sur une page de suite. Deux pages si nécessaire : tableau coupé = libellé « (suite) » et titres répétés, un total
  ne part jamais seul, les blocs `fin` (décompte du bon ; déclaration et garantie de l'arrêté) restent avec les signatures. Données (`sg3_coco_docs.js` : `DEC_TYPES`,
  `bonDonnees`, `arrDonnees`, `decOctets`, genre 'bon' / 'arrete' de `ch01aRender`) = tableaux du moteur (`ch01dBonJob`, `ch01cGuaranteeJob` : mêmes valeurs, mêmes
  arrondis et mêmes libellés du modèle que le document d'avant). **Bon** : entreprise ; banque et IBAN de l'entreprise (`banque.iban`, sinon compte, sinon texte du
  compte) ; affaire (description du projet) ; banque / compte du maître de l'ouvrage (`ch01dBankMO`) ; « L'architecte confirme que le versement suivant peut être effectué »
  + lot, dates de facture et de paiement ; tableau CFC (adjudication brute / nette, paiement brut / net, total ; hors contrat : paiement brut / net) ; décompte (conditions,
  total HT, TVA, total TTC, arrondi — sans la 1re ligne « Total brut », qui est le total du tableau) ; état = commentaire du paiement (« acompte 02 »), sinon son genre ;
  numéro `<affaire>.BOP.<n°>` ; date de l'en-tête = date de l'ordre de paiement ; signatures architecte / maître de l'ouvrage (celui de l'ordre, sinon de l'affaire).
  **Arrêté** : adjudication (contrat et avenants), récapitulatif par CFC, facture finale (décompte brut, conditions, total HT, TVA, total net TTC), paiements (à ce jour,
  total, solde à verser, autres paiements, montant total ; colonne « Date pmt » = colonne 4 du tableau du moteur, celle du document du bureau, décision F1), déclaration
  (`ARR_DECL`, texte du bureau avec l'art. 156 SIA 118, coquille « au sera versé » corrigée), « Certificat de garantie d'assurance » + montant ; numéro
  `<affaire>.AC.<n° CFC du lot>` (sans lot : n° de l'arrêté), « N° <arrêté> » à droite du titre, état « Facture finale », chiffre = solde à verser ; signatures architecte /
  entreprise. Renvoi « (1) », « (2) » entre une position et sa condition quand le paiement en a (deux taux de TVA). Fenêtre : titre « Bon de paiement n° … » / « Arrêté
  de compte n° … » (`decNom`, au lieu du nom technique « <n°>_<id>_payment ») ; Réglages = « Arrondir les conditions », « Afficher le total arrondi » (déjà là) et, pour un
  arrêté qui a un paiement final, « Inclure le paiement final » (`o.final`, la question que le moteur pose à l'ouverture ; vaut pour cette ouverture). Création : plus de
  fenêtre « Choisir le modèle » pour ces deux documents (`ch01aTplPick` enveloppé : premier modèle de la liste, celui proposé d'office — le dessin ne dépend plus du
  modèle, seuls quelques libellés en viennent). Échec du nouveau dessin : rendu d'avant (bloc 31). L'ordre de paiement : même dessin depuis le même jour (paragraphe suivant). Vérifié le 14.11.2026 : le bon
  et l'arrêté donnés en exemple = mêmes chiffres que les PDF du bureau ; 440 documents en série (tous les bons et arrêtés d'un grand décompte final et de 99TST, arrêtés avec et sans
  paiement final) : aucune erreur, 393 sur une page, 47 sur deux (des arrêtés), aucun tableau trop large ; essai d'un bon de 38 lignes (deux pages) ; « Créer le PDF » =
  même dessin ; balayage des 121 écrans ; `nas/nettoyer.py` passe (rien déposé). Débogage : `SGCD.bonDonnees(o,rec)`, `SGCD.arrDonnees`, `SGCD.decOctets`.
  **Ordre de paiement, même dessin (14.11.2026, Paulo : « Oui, l'ordre aussi »)** — `ordDonnees` (`sg3_coco_docs.js`, `DEC_TYPES.costControlPaymentOrder = 'ordre'`), mêmes
  informations que le document d'avant (modèle du bureau : fiche de l'ordre puis lettre à la banque, 3 pages), prises dans `ch01dOrderJob` : numéro `<affaire>.OP.<n°>`
  (code « OP » choisi par analogie avec BOP et AC, confirmé par Paulo le 14.11.2026 : « Oui, garder OP »), « Date valeur jj.mm.aaaa » en rouge à droite du filet de tête, chiffre = total des paiements
  (« n paiements · Ordre du … ») ; rubriques Affaire, Maître de l'ouvrage (adresse, téléphone · courriel), Banque du maître de l'ouvrage (banque, IBAN, contact),
  Architecte et direction des travaux (une seule rubrique s'ils sont les mêmes, sinon deux), Ordre (« Nous vous prions d'effectuer les paiements suivants à partir du compte
  du maître d'ouvrage et d'en retourner un exemplaire à l'architecte. », date et date valeur), Totaux (avant paiement, des paiements, après paiement) ; tableau Paiements
  (libellé sur sa propre ligne : option `lib1`) — CFC, Bénéficiaire, N° pmt, puis les colonnes de la présentation des ordres (« Paiements à ce jour », « Contrats +
  avenants », « Paiements »… titres sur deux lignes, `titre2`), total ; bénéficiaire = le texte du moteur (`ch01dBenef`) redécoupé par `benefLignes` : nom en Regular,
  adresse sur une ligne, lignes de la banque en gris, IBAN en noir (cellule à plusieurs lignes `[{t, f, g}]` de `contenuDecompte`) ; « L'ordre de paiements est validé
  par : » puis deux signatures (« Architecte et direction des travaux », maître de l'ouvrage) ou trois (`contenuDecompte` : jusqu'à trois colonnes). Fenêtre : « Ordre de
  paiement n° … » ; pas de réglage propre. Une colonne fixe placée avant la colonne de texte a sa gouttière à droite (n° de CFC devant le bénéficiaire). Vérifié : les
  43 ordres du même décompte final et de 99TST sans erreur (10 sur une page, 27 sur deux, 5 sur trois, 1 de 169 paiements sur 14), bons et arrêtés revérifiés en série. Copie
  d'avant : `subgestion3/_backup_20261114_1545_avant_ordre_grand_chiffre/`.
  **Archives ▸ Maquettes ▸ « Bon de paiement et arrêté · Deux colonnes »** (`mq-bon-arrete-4`, fin de `sg3_coco_docs.js`, `dom:'reglages'`) : la variante 4 (à gauche qui
  et quoi, à droite le décompte sur bande bleu nuit et les signatures), gardée pour plus tard — pages et feuille de style produites par le script de la maquette
  (`maquette.py`, fonctions `v4_bon` / `v4_arrete`), données fictives de 99TST, racine fantôme, rien n'est lu ni écrit ; un clic agrandit une page. Copies d'avant :
  `subgestion3/_backup_20261114_1500_avant_bon_arrete_grand_chiffre/`, `SUBGestion3_backup_20261114_1500_avant_bon_arrete_grand_chiffre.html`.
  **Paiements sur contrat et hors contrat : deux couleurs (11.11.2026, Paulo : « ajoute une couleur pour les paiements sur contrat et hors contrat »)** : `CC_DEF_COUL.payh`
  (hors contrat ; tant qu'elle n'est pas choisie : la couleur des paiements), `coulDe(d)` dans l'éditeur (écriture `pay` sans `contratId` → `payh`), libellés « Paiements sur
  contrat » / « Paiements hors contrat » dans la fenêtre des couleurs, PDF : `pk` des lignes d'écriture du travail du moteur (`detRow`) lu par `sg3_coco_docs.js`.
  **Fenêtres des écritures = proposition B « Tableur » (10.11.2026, bloc 51, `subgestion3/sg3_ecritures.js`, concaténé après `sg3_coco.js` ; Paulo : « proposer un
  autre graphisme pour correspondre à la section devis, fais 5 propositions » — paiement, situation sur contrat, mutation —, puis « version B » ; maquettes A étapes,
  B tableur, C décompte, D rubriques, E chiffres et onglets : `subgestion3/_backup_20261110_maquette_ecritures/`)** : `ccPayment` (situation, paiement hors contrat),
  `ccContract` (contrat, avenant), `ccMut` (transfert, variation, renchérissement) et `ccEntry` (provision, coût probable perso) enveloppés ; mêmes champs, contrôles et
  enregistrement (le moteur garde tout ; éléments déplacés tels quels ; `linesGrid` / `condTable` remplacés le temps de la construction pour repérer le document et ses
  tableaux). Même mise en page que la fenêtre « Calcul pour <CFC> » du devis : bandeau jaune (numéro en grand, filet, « Paiement n° 19 · Situation · débité », entreprise,
  lot · contrat · facture ; total net TTC en grand à droite, « dont TVA »), réglages dans une bande grise (libellés au-dessus des champs : entreprise, lot, n°, genre,
  statut, facture, dates, dernier paiement ; contrat : désignation, date, délai de garantie, contrat prioritaire), une seule barre (Position, Condition, TVA, Arrondi,
  Paiements à ce jour, Effacer la ligne, Saisie du brut | du net) avec la cellule active à droite (L<n> · colonne · contenu), tableaux de tableur (lignes numérotées à la
  suite d'un tableau à l'autre, cellule active encadrée de bleu nuit, ligne active en jaune, cases calculées sur fond gris, total en pied ; bouton « − » des lignes
  retiré, gardé pour « Effacer la ligne » ; conditions : titres en clair — Niv., Réf., Taux, Appl. —, lettre de l'ancien logiciel retirée, colonne **Sous-total** = brut
  des positions + conditions jusqu'à ce niveau), pied (commentaire, description, annexes ; brut des positions, conditions hors TVA, net HT, TVA, net TTC, « montant
  enregistré » s'il diffère). Mutation et provision : grille Sens | CFC | Entreprise | Montant HT | TVA | Montant TVA | Montant TTC — transfert : origine (−, calculée) et
  destination (+, saisie), « Effet sur le devis général révisé » au pied (0.00 ; variation : + le montant) ; barre « Choisir l’entreprise », « Aucune entreprise » (ligne du
  curseur). Clavier : le moteur redessine ses tableaux à chaque modification — Tab, Entrée (ligne suivante), ↑ ↓ et le clic gardent la cellule visée ; Échap rétablit la
  saisie en cours, sinon ferme la fenêtre comme avant. Vérifié sur 99TST (situation n° 19, contrat, avenant, paiement hors contrat, mutations, provision, coût probable,
  créations ; Annuler ne modifie rien, OK enregistre). DeltaSub.html seul garde ses fenêtres. Classes `sgew-*`, `<style id="sgew-css">`, débogage `window.SGEW`.
  **Remplacée le 11.11.2026 par la proposition B « Liste des positions »** (Paulo : « fais-moi de nouvelles propositions de design des fenêtres mutations, paiement,
  contrat, etc. ; reprends les éléments des fenêtres de l'ancien logiciel », 5 maquettes — A avant / après, B liste des positions, C le document, D saisie express,
  E cascade : `subgestion3/_backup_20261111_maquette_ecritures2/` —, puis « variante B, ajoute la version A dans archives pour plus tard » ; copie de la version
  « Tableur » : `subgestion3/_backup_20261111_avant_ecritures_liste/`). Même fichier, mêmes enveloppes (`envelopper`), mêmes champs, contrôles et enregistrement du
  moteur. Organisation de l'ancien logiciel, épurée : **à gauche la liste des CFC** du contrôle des coûts (`navPos` : codes de `ccPosSelect`, montants de `ccCalc`
  avant l'écriture, recherche, « Seulement les positions comptabilisées » `sg3_ew_compta`, ↑ ↓ Entrée) — paiement : Adjugé / Payé, double-clic ou Entrée = ajouter la
  position au paiement (« Ajouter une position » du moteur, puis CFC choisi ; déjà présente = curseur sur son montant), CFC du paiement marqués ✓, ceux du contrat
  « contrat » ; contrat / avenant : Devis révisé / Adjugé, même ajout ; mutation : Devis révisé / Mutations, clic = CFC du cadre encadré (origine tant qu'elle est vide,
  puis destination ; ⌥ + clic = destination) ; provision, coût probable perso : Devis révisé / Coût probable, clic = CFC. **À droite la fiche** : bandeau jaune
  (inchangé), entreprise et lot, « Positions du … » (contrat prioritaire, Ajouter une position, Saisie du brut | du net), tableau, « Conditions du … » (Condition,
  TVA, Arrondi, Paiements à ce jour), tableau avec Sous-total, bouton × de chaque ligne gardé, numéros et dates groupés (paiement : commentaire, genre, statut,
  dernier paiement, n° de paiement, dates et n° de facture ; contrat : désignation, numéro, date, statut), description (+ délai de garantie, annexes) et totaux.
  Mutation : cadres « Origine de la mutation » / « Mutation » (HT, TVA, TTC) / « Destination de la mutation » (variation, renchérissement : « Position » + « Mutation »),
  avant / mutation / après · TTC du devis révisé de la position (une mutation déjà enregistrée en est retirée), « Effet sur le devis général révisé ». Provision /
  coût probable perso : cadres « Position » (devis révisé, coût probable) et écriture. Plus de numéros de ligne ni de cellule active ; Tab, Entrée, ↑ ↓ et le maintien
  du curseur au redessin sont gardés. Vérifié sur 99TST (situation n° 19 : ajout du CFC 102 par double-clic, montant, ×, saisie du net, Annuler ; contrat n° 5 ;
  transfert n° 4 avec avant / après ; variation n° 5, OK sans changement ; coût probable perso).
  **Archives ▸ Maquettes ▸ « Fenêtres des écritures · Avant / après »** (`mq-ecritures-a`, fin de `sg3_ecritures.js`, `dom:'reglages'`) : la proposition A
  (mutation, paiement, contrat) en maquette, données d'exemple de 99TST, rien n'est lu ni écrit ; dessinée dans une racine fantôme (shadow DOM) pour que ses
  classes ne touchent pas l'app.
- **Documents du contrôle des coûts au graphisme du devis (10.11.2026, bloc 52, `subgestion3/sg3_coco_docs.js`, concaténé en dernier ; Paulo, document « Contrôle
  des coûts » ouvert : « créer le même visuel que pour devis, fenêtre identique et document également, adapte les options du volet à droite » ; choix : colonnes
  Standard comme l'écran, paysage par défaut, état du coût rouge / vert, listes aussi redessinées)** :
  **Fenêtre** : `vueDoc` du devis devenue `vueDocG(D,cfg)` (sg3_devis.js, exportée `SGDE.vue`, avec `SGDE.cssD` et `SGDE.livret` = constantes DG_*, `deGardeRub`) ;
  `vueDoc` (devis) n'en est qu'un adaptateur — fenêtre identique, vérifiée sur les trois documents du devis. `cfg` = {p, lb, titre, etat, peut(), items(), rendre(), pied,
  groupes, groupe, rang, retrait, actions [{t, ico, fn}], installer} ; réglage `asy` (enregistre lui-même ; fn rend false = pas de dessin tout de suite) ; réglages au
  même `seg` = bouton segmenté ; option `dis` d'un bouton segmenté grisée. `ch01aOpen` enveloppé : TOUS les documents ouverts depuis Contrôle des coûts ▸ Documents
  (bouton principal, Ouvrir, après création, bons de paiement, arrêtés de compte) ont cette fenêtre (bandeau « Contrôle des coûts · Documents », état = statut du
  contrôle des coûts `CC_STATE`, Imprimer, PDF ▾, Partager ▾, lecteur de l'app, volet Réglages, pied « Enregistrés dans le document ») ; « Modifier les textes… » en
  bouton d'en-tête pour les lettres. Lecture seule : sans « chantier : écriture » ou contrôle verrouillé (`ch03dLecture`).
  **Documents redessinés** (`ch01aRender` enveloppé → page repérée dont le PDF est fait ici, comme le devis général : même PDF pour la fenêtre, « Créer le PDF »,
  « Sauvegarder et ouvrir », « Partager » — vérifié à l'octet) : « Contrôle des coûts » (`ovOctets` : page de garde éditoriale — signatures seulement pour un décompte final : nom du document contenant « décompte
  final », case « Signatures » du volet pour un autre choix (Paulo, 10.11.2026) —, page « Centres de coût » retirée le même soir (« supprimer » ; code gardé) ;
  **colonnes et ordre de l'exemple de Paulo** (10.11.2026, contrôle des coûts d'une affaire, document client gardé hors du dépôt : « ajoute les colonnes dans le
  pdf contrôle du coûts ») : Standard du PDF = Standard de l'écran + « Provision TTC » après « Contrats + avenants » (`PDF_STD`) ; colonne **Entreprise** en paysage
  (nom sans la localité ; désignation ≥ 96 pt, montants 40 à 62 pt, sinon l'entreprise repasse dans la désignation) ; position avec son entreprise sur la même ligne
  quand elle n'en a qu'une, puis mutations et provisions sous la désignation, puis chaque entreprise et ses contrats et paiements dans la colonne Entreprise ;
  **écritures aux couleurs de l'écran** (choix de Paulo, plutôt que celles de l'exemple) : mutations #993300, contrats #FF6633, paiements #003366, provisions et coût
  probable #555555 (`COUL_ECR`, couleur de cellule `r.cc` « #rrggbb » de `contenuLivret`), en italique (`r.ital`), **sans trait vertical, ligne claire dessous**
  (`r.filet` : 0,3 pt #d8d8d4) ; titres abrégés pour les colonnes étroites (`ABREV2` : « Contr. + av. », « État coût »…, « Désignation · TTC ») ;
  **sauts de page** (« ajouter l'option saut de page ») dans le contrôle détaillé et le devis général détaillé : `sgPdf.sauts` {cfc, sans}, nouvelle page avant la
  position, clic droit sur une position du PDF = menu du devis (`SGDE.saut.ouvrir` = `dgSpOuvrir`), repères rouges à l'écran seulement (observateur des pages avec
  sous-arbre), Réglages ▸ Sauts de page (interrupteur, remise à zéro). **Tableaux élargis** (même soir, Paulo : « élargir le tableau, aligner le CFC à gauche sur la
  marge ») : dans tous les documents redessinés du contrôle des coûts, le CFC part de la marge de la page (x 28.35, comme l'en-tête) et non de la colonne du pied (x 85.04
  du devis) ; même bord droit ; 56,69 pt de plus (paysage 730.94, portrait 484.33 : `MARGE_G`, `DG_X0T` / `DG_WL` / `DG_WP` redéfinis dans sg3_coco_docs.js) ; le devis
  n'est pas touché. **Colonne Entreprise réduite** (même soir, « réduire la largeur de la colonne entreprise ») : 43 % de la place laissée par les montants (84 pt au moins) au lieu d'une moitié ; les écritures (contrats, paiements, mutations, provisions) et les lignes d'entreprise débordent sur les colonnes de montants vides à leur droite plutôt que de passer à la ligne (`r.debR` de `contenuLivret`, sg3_docsub.js ; `place` d'`etaler`) — 99TST : 15 pages comme avant. Texte du moteur gardé tel quel : « 31.03.25[12] » sans espace pour les contrats et mutations, « 31.10.25 [37] » pour les paiements (format de l'ancien logiciel, `ch01aDetTxt`). ⚠ Aperçu masqué : Chrome freine les minuteries et pdf-lib attend (même cause que pour l'affaire
  de travail) — essais dans un onglet visible ou minuteries 0 ms passées par une file de messages. Récapitulatif CFC à 1 chiffre toujours, à 2 chiffres sur demande, contrôle du coût détaillé — positions, entreprises (nom dans la désignation),
  écritures en italique gris derrière un filet comme les lignes de calcul du devis, sans le signe « > » —, colonnes de la présentation Standard par défaut, titres
  sans « TTC » quand tous le sont (« Désignation · montants TTC ») et abrégés s'ils ne tiennent pas, colonne « État du coût » en rouge #BD1E42 si dépassement / vert
  #4E6B0F si économie, `r.cc` de `contenuLivret`), « Devis général » du contrôle (`kvOctets`, portrait par défaut, récapitulatif, devis, Montant HT / TVA / TTC / %,
  OUV et Loc. avec les subdivisions, DG indexé sur demande si facteur ≠ 1), listes des contrats et avenants, des mutations, des paiements, compte d'entreprise, liste
  des garanties (`listeOctets` : tableaux du modèle mis en texte par le bloc 31 — `SGIMP.preparer` —, largeurs d'après le contenu, total sur bande bleu nuit, page de
  garde sans signatures ; échec → PDF du bloc 31). Données = jobs du moteur sur une copie de travail (présentation choisie, propriétés des tableaux réglées par le
  volet) : rien n'est écrit dans le contrôle des coûts. Mots coupés de l'ancien logiciel recollés (« inté- rieures »). Lettres (contrat, avenant, mutation, bons,
  ordre, arrêté) : rendu du bloc 31 inchangé — sauf, depuis le 14.11.2026, le bon de paiement et l'arrêté de compte, dessinés en « Grand chiffre », ainsi que l'ordre de paiement (voir plus haut).
  **Réglages** : `cocodoc.options.sgPdf` du document (`optsDe` / `optsSet` : gardés en mémoire pendant l'envoi, envois à la suite, refus → message et retour) ;
  Contrôle des coûts : Format (portrait grisé au-delà de 5 colonnes de montants), Colonnes (Standard · présentations du document), Parties (page de garde, centres de
  coût, récapitulatif à 2 chiffres, contrôle détaillé), Positions (CFC Tout · 3 · 2 · 1, entreprises, subdivisions par ouvrage), Écritures (case principale, puis
  mutations, contrats et avenants, paiements, provisions et coût probable — défaut : détails de la présentation favorite —, date et n° des mutations, date de facture,
  dernier paiement « + ») ; Devis général : Format, Parties, Positions, Montants (sans décimales, pourcentages sur le total, DG indexé) ; listes : Format, page de
  garde ; réglages existants à leur place d'origine : tri et récapitulatif TVA des paiements (`ch01dSetOpt` + `E.touch`), tri et adresses des garanties
  (`ch01cSetPref`), arrondis des lettres (`cocodoc.options` de la section, comme la roue `ch01aGear`). Débogage `window.SGCD`. Essais (99TST, base de travail) :
  6 documents créés et ouverts, réglages, aucune écriture à l'ouverture, « Créer le PDF » identique, lecture seule, balayage 119 écrans. Relecture contradictoire
  (workflow, 5 défauts confirmés et une quinzaine signalés, corrigés) : compte d'entreprise — entreprise en rubrique de la page de garde et dans l'en-tête
  (« Entreprise · <nom> », `entDe`) ; rapport des paiements filtré — « Filtre : … » sur la page de garde, « Filtré » dans l'en-tête, maître de l'ouvrage des ouvrages
  filtrés (`filtreDe`) ; réglages du moteur (tri, TVA, garanties) par `moteurSet` — version du contrôle lue à l'ouverture, modifié ailleurs ou enregistrement non
  retrouvé → fenêtre fermée et message ; réglages du document en attente par clés (`PP`, `envoi` : envois à la suite sur la version la plus récente, refus → retour de
  la seule clé) ; arrondis seulement pour les documents qui les lisent (`ARR_TYPES` : contrat, avenant, bons, arrêté — pas l'ordre de paiement), état en attente
  affiché aussitôt (`PA`) ; Devis général : défauts du moteur (`ch01aKvPref` : pourcentages sur le total, sans décimales), désignation d'au moins 150 pt, subdivisions
  du récapitulatif = modèle ; défauts tirés de la présentation choisie et des propriétés du modèle ; présentation enregistrée par nom et rang, « Standard » du document
  identique non répétée ; colonnes nombreuses (15+) : désignation ≥ 120 pt ; « Récapitulatif · montants TTC » ; marque du dernier paiement selon la présentation
  (« FF ») et montant ainsi marqué réduit plutôt que coupé ; adresses des garanties sur leurs lignes ; « pré- et post-… » non recollé ; échec du nouveau dessin →
  PDF du bloc 31 ; rappel d'un réglage sans effet après la fermeture de la fenêtre. Copies d'avant :
  `subgestion3/_backup_20261110_2144_avant_documents_coco/`, `SUBGestion3_backup_20261110_2144_avant_documents_coco.html`.
- **Surfaces et volumes (10.11.2026, bloc 49, `subgestion3/sg3_surfaces.js`, concaténé en dernier ; Paulo : « le volume doit être entré quelque part dans
  le logiciel dans un module de calcul de surface et volume, ajoute ce module dans Projet et ajoute uniquement le volume pour l'affaire 99TST ; on regardera
  ensemble comment créer le module de calcul de surface et volume, pour réaliser des métrés »)** : page du projet ▸ Projet ▸ tuile « Surfaces et volumes »
  (icône `NXI.volume`, première de la 2e ligne avant Estimations : `SG_TUILE_BR`), compteur « VB 12'000 m³ » / « Volume à saisir ». Première étape : volume bâti
  (VB) SIA 416 seulement — surfaces SIA 416, calcul des volumes et métrés à concevoir avec Paulo. Collection propre **`sgsurfaces`** {ID = ID du projet,
  PROJECT_ID, VB (m³), MODIFIE, PAR} (gardée par les reprises ; NAS : règle « projet modifiable » par PROJECT_ID) ; sans valeur saisie, le volume des
  caractéristiques de l'affaire (`project.VOLUME`, ancien logiciel, remplacé à chaque reprise) est repris et signalé. `window.sgVolumeSIA416(p)` pour le devis
  général. Droits : écriture = projet modifiable. 99TST : VB 12'000 m³ (volume de sa référence, `REF.volume`, aussi dans le générateur : module 90). Prix au m³ des
  récapitulatifs du devis général (même jour, **variante 1 « Liste »** choisie par Paulo parmi 4 — maquette `subgestion3/_backup_20261110_maquette_recap/proposition_chiffres.js`
  — puis « déplacer » juste au-dessus du tableau ; « ne pas intégrer dans le tableau ») : sur la PREMIÈRE page du récapitulatif CFC à 1 chiffre (d'abord aussi sur celui à 2 chiffres ;
  jamais le document principal), trois lignes au-dessus de la bande bleu nuit — Volume SIA 416 (m³), Prix au m³ SIA 416, CFC 2, Prix au m³ SIA 416, CFC 1
  à 9 (CHF/m³ TTC ou HT selon le titre de la colonne « à 1 chiffre ») ; prix = totaux des CFC à 1 chiffre du devis ÷ volume (`CHIF` dans `dgOctets`, sg3_devis.js,
  lus avant le retrait des colonnes vides ; le CFC 0 n'entre pas dans « 1 à 9 ») ; sans volume (`sgVolumeSIA416` = 0) : rien. Dessin (`pg.chiffres` = [[repère, libellé, valeur, unité]], `tableau`
  de sg3_docsub.js) = **variante 5 « Dans la grille du tableau »**, choisie par Paulo parmi 5 propositions inspirées de la page de garde (« améliore l'intégration »
  puis « propose-moi 5 variantes, inspire-toi aussi de la page de garde » ; maquette `subgestion3/_backup_20261110_maquette_recap/proposition_chiffres2.js` : 1 rubriques
  de la garde, 2 grands chiffres, 3 titre gras et filet noir, 4 ligne d'état à carrés, 5 grille) : rangées de 15 pt dans les colonnes du tableau — repères VB, 2, 1–9
  en bleu nuit Regular 8 dans la colonne CFC, libellés Light 8 « Volume SIA 416 », « Prix au m³ SIA 416 » à la colonne Texte, valeur Regular 8 sur la colonne « à 1
  chiffre » (paysage x 712.3, portrait 484.7), unité Light 7,5 grise dans la colonne [%], les unités alignées à gauche les unes sous les autres, la plus longue finissant au bord droit de la colonne
  (« ajuster m³ à gauche de CHF », même jour) (« m³ », « CHF/m³ » ; en portrait « CHF/m³ » n'y tient pas :
  « CHF », le libellé dit « au m³ » ; TTC ou HT = titre de la colonne « à 1 chiffre ») ; filet bleu nuit 0,75 au-dessus du bloc, filet gris 0,5 sous chaque rangée,
  sur toute la largeur du tableau ; dernière ligne de base à `ECART` (20,77 pt) du haut de la bande. Versions d'avant du même jour : libellés en capitales 7,5 et
  valeur 9 suivie de l'unité (« M³ » en capitales), puis rangées sans repère avec l'unité après le libellé ; **case « Volume SIA 416 et prix au m³ »** (Paulo, même jour : « ajouter une option dans Affichage pour afficher VB et prix / m³ ») dans Réglages ▸ Affichage du PDF
  et le menu Réglages de la ligne (`DG_MENU` `sgChiffres`, `DG_PRESET` : cochée ; enregistrée dans `dgPdf`) : décochée, aucun chiffre clé ; grisée et décochée sans
  volume dans Surfaces et volumes ; le bloc suit le tableau descendu sur le logo (`pg.dy`) ; à la répartition, la première page d'un récapitulatif garde la place du bloc (`capChif` : bande jamais au-dessus
  de 101 + 20,77 + 2 × 15 pt). 99TST : 12'000 m³, 293.80 et 317.31 CHF/m³ TTC.
- **Veille retirée de SUBGestion 3 (05.11.2026, Paulo : « supprimer de toute l'app, icône pas nécessaire »)** : plus de bouton lune dans les documents ouverts (devis, contrôle des coûts, estimations, soumission), `ch10dIsDoc` neutralisée dans `sg3.js`, `ch10dStart` sans effet ; la barre vide au-dessus du document disparaît. DeltaSub.html, v1 et v2 inchangés.
- **Fenêtre « Editer l'article » au graphisme de l'app (04.11.2026, `sg3_soumission.js`, `habArticle`, Paulo : « améliorer la fenêtre, pour adapter le design au reste de l'app »)** : `svdEditArticle`
  enveloppé, DeltaSub.html inchangé ; éléments du moteur déplacés tels quels (gestionnaires, contrôles et enregistrement inchangés). Bandeau jaune `sgfh-tete` (numéro de l'article, étape, chapitre, mot-clé tenu à jour),
  champs Mot-clé et Unité à libellé au-dessus, options, onglets soulignés (`.sgsa-tabs`), barre en texte, tableau des quantités à filet noir aux titres en clair (`TH_QP` : Code calc., Rem. prix, Genre Q., Genre P., N° courant,
  Prix unitaire ; `MutationObserver` sur le contenu : le moteur redessine le tableau) ; colonnes Code calc., Rem. prix et N° courant masquées si vides, elles reviennent dès qu'une ligne a une valeur (menu Fonctions). Styles `.sgsa-*`.
  Les autres fenêtres de la soumission (Prix, Conditions, Quantités, métré) gardent le graphisme du moteur. Copie d'avant : `subgestion3/_backup_20261104_avant_fenetre_article/`.
- **Comparatif ▸ Éditer : entreprises en colonnes ou en lignes, prix saisis dans le tableau (06.11.2026, bloc 39, `subgestion3/sg3_comparatif.js`, concaténé en dernier ; Paulo : « dans comparatif éditer je souhaite que les
  entreprises soient indiquées par colonne et par ligne », « les montants des articles je souhaite pouvoir le faire directement dans le fichier affiché sans avoir besoin d'entrer les données dans une fenêtre qui s'ouvre »)** : moteur inchangé,
  DeltaSub.html seul garde son écran (`svdBuildRows`, `svdColumns`, `svdTableHtml`, `svcRows`, `svcEdit`, `svcDescMenus`, `svEdRefresh` enveloppés). Choix « Affichage : En colonnes · En lignes » dans la barre (par poste, `sg3_cmp_ent`, colonnes d'office).
  En colonnes : un article par ligne, Prix unitaire + Montant par entreprise, en-tête à deux étages (nom en vert et (+) = proposée, clic = entreprise courante), Art. et Description fixes au défilement horizontal, 3 entreprises sans défilement à 1440 px ;
  copie et CSV suivent la vue (colonnes « entreprise · Prix unitaire »). Les deux vues : total de chaque chapitre par entreprise (le moteur affichait 0.00). Prix unitaire = un champ dans chaque case : Tab = entreprise suivante, Entrée / ↓ = article suivant,
  ↑ = précédent, Échap = valeur d'avant, I = compris dans l'offre, N = non compris (aussi au clic droit), vide = pas de prix ; le montant se calcule (pas de saisie du montant). Mêmes règles que la fenêtre « Prix » (qui reste, seule à changer une quantité) :
  pas de champ en lecture seule, sans droit de modifier, ni pour un prix fixé par le concepteur (`svcSync` le réécrirait) ; « Prix identique » ; 999'999'999 au plus. Plusieurs cellules collées d'un tableur : refusées (`RX_PRIX`). Enregistrement sans redessiner : mémoire, cases et pied mis à jour sur place (`maj`, `pied`), `X.commit` de tout le
  contenu, un seul envoi à la fois, ce qui arrive pendant un envoi part juste après (`enregistrer`, `envoyer`, `VOL`) ; `X.commit`, `svClose`, `svSaveAll` attendent la fin de l'envoi (sinon faux conflit 409) ; `svEdRefresh` aussi (un relevé du serveur rechargerait le contenu pendant la
  saisie). Journal des saisies non confirmées `VOL.jour` : conflit → le moteur relit, les saisies sont reposées dessus puis renvoyées (3 essais) ; 401 → elles restent à l'écran et partent après la reconnexion (`apresReconnexion`, `CH08D.exp`) ; 403 → retirées ; réseau coupé → gardées en mémoire, repartent à la
  saisie suivante. Un redessin venu d'ailleurs garde le texte et le curseur de la case sans rien enregistrer (`surRedraw`, `ETAT.garde`) : jamais un nombre à moitié tapé. Rang (Paulo : « toujours déplacer le 1 en premier et suivi du 2, 3 et 4 ») : tableau du pied, colonnes, lignes et totaux dans l'ordre des documents (`svbSorted` : tri automatique sur le net, ou ordre manuel de « Affichage et tri »), `enOrdre` ; le pied se réordonne aussitôt, les colonnes et les lignes au dessin suivant (`ETAT.rendu`, `ETAT.fige`). En lignes, colonnes Prix unitaire et Montant toujours présentes. Largeur des colonnes d'après le contenu (à la prochaine mise en page).
  ⚠ Classes `sgcp-*` : `sgc-` est pris par le Contrôle des heures et `col` par le moteur (`.col` = display:flex, le tableau perdait ses colonnes). Styles `#sgcp-css`, débogage `window.SGCP`. Essayé en mode bureau sur un serveur
  local (réseau ralenti, conflit). Copie d'avant : `subgestion3/_backup_20261106_1939_avant_comparatif_colonnes/`, `SUBGestion3_backup_20261106_1939_avant_comparatif_colonnes.html`.
- **Quantités dans le tableau (06.11.2026, même bloc 39 ; Paulo : « appels d'offres, permettre de modifier les quantités dans le tableau directement sans devoir ouvrir une fenêtre »)** : champ dans la colonne Quantité aux étapes d'avant le contrat (`QTE_ET` : Appel d'offres, Comparatif,
  Offre, Descriptif type, Estimatif ; Contrat et Métré gardent la fenêtre « Quantités »). Mêmes règles que `svdQtyInput` : pas de champ si un métré calcule la quantité ni pour une quantité « par » (`gq` W), 3 décimales, 9'999'999'999 au plus ; article de quantité sans ligne de quantité : la saisie la crée (`svdNewQP`).
  Montants, totaux de chapitre et pied mis à jour sur place (`maj`, `piedDesc`), même enregistrement et même journal que les prix. `svdDesc` enveloppé : toutes les étapes y passent (`brancher(X,et)`). Au comparatif, Tab saute les quantités (tabindex -1) : le passage d'une entreprise à l'autre reste direct.
- **Nouvel article, nouveau chapitre (06.11.2026, même bloc 39 ; Paulo : « impossible d'ajouter de nouvel article… idem pour nouveau chapitre »)** : rien n'était cassé, mais la fenêtre du moteur exigeait une ligne déjà choisie (entrée grisée), un double-clic dans une liste de 729 numéros, une unité dans un menu caché, OK gris sans explication.
  `svdResPos` (libre) → `nouvelArticle` : Chapitre, Numéro proposé (modifiable : 112 ou 112.110, `proposer`), Description, Unité (bibliothèque ou dernière choisie), Quantité, message clair, Entrée = Ajouter, « Ajouter et continuer », puis curseur dans la quantité ; mêmes règles et primitives (`svdEnsureArticle` — titres parents créés —, `svbFill`, `svdAutoDivs`) ;
  « Liste des numéros… » = fenêtre d'origine (groupes, variables, bibliothèque). « Article de réserve » inchangé. Nouveau chapitre (`svdChapterDlg` enveloppé) : numéro proposé (`prochainCh`), curseur sur le titre, ce qui manque est écrit. Sans ligne choisie, le premier chapitre l'est d'office (enveloppe de `svdDesc`). Toutes les étapes.
- **Soumission sous forme de descriptif (06.11.2026, bloc 40, `subgestion3/sg3_descriptif.js`, concaténé après `sg3_comparatif.js` ; Paulo : « créer la possibilité de créer une soumission sur la base d'articles de soumission et la possibilité de créer une soumission sous forme de descriptif ; voici un descriptif possible que je souhaiterais éditer ici pour le sanitaire », descriptif du CFC 250 d'une affaire)** : « Nouvelle soumission » (`svNew` enveloppé) propose Par articles (le moteur, inchangé) ou Sous forme de descriptif. Données dans le contenu de la soumission : `S.mode='descriptif'`, `S.descriptif` = {entete:{g1,g2,d1,d2}, lettre, titre, blocs:[{id,t,x,b}]} ; t = sec (titre du lot), sou (rubrique soulignée), gr (groupe), pu (tiret), txt, pjt, pj (petits titre et tiret) ; b = emphase (Regular au PDF, comme l'original).
  Éditeur = la feuille elle-même, sans fenêtre (`rendre`, `svNodeFn('tenderEdit')` enveloppé) : lignes `contenteditable="plaintext-only"`, Entrée = ligne suivante (tiret vide + Entrée = rubrique), Retour arrière en début de ligne = fusion, ↑ ↓ entre lignes, Cmd-B emphase, Cmd-↑ ↓ déplace, collage de plusieurs lignes (`classer` : tiret, MAJUSCULES = groupe, ligne courte = rubrique, sinon texte), clic droit ; barre : styles, Gras, Monter, Descendre, Supprimer, Importer ▾ (PDF : `lirePdf`, pdf.js du cadre, position, corps et police de chaque ligne ; autre descriptif de la base), Ouvrir en PDF. Nouveau descriptif : préambule type du bureau (`modele`). Enregistrement 600 ms après la dernière frappe (`planifier` → `SGCP.enregistrer`).
  PDF : `sgDsPdf` options `o.enteteLibre` (en-tête à quatre champs) et `o.descriptif` (`contenuDescriptif`, mesures relevées sur le PDF de Paulo : corps 9,12 Light, tirets x 67,2, texte x 85, bande noire 18 pt) ; sans ces options, sortie inchangée. Appel d'offres ▸ Documents ▸ Descriptif / Descriptif en PDF → ce PDF (`svdPrint` enveloppé). Étapes réduites à Descriptif, Soumissionnaires, Comparatif bref (`SV_TREE` réduit par `svEditor` ; offre globale ; ligne du CFC créée d'office). Liste : étiquette « Descriptif ». Espacement rendu uniforme (12,4 pt), le préambule d'origine était un peu plus aéré (15,8 pt).
- **« Descriptif en PDF » (06.11.2026, DeltaSub.html, `svcStepDocs`)** : la ligne affichait « prévu au lot 4 » ; elle ouvre désormais le même document que « Descriptif » (au papier des contrats dans SUBGestion 3), de même que les lignes PDF de la Commande et du Début de préparation (étape Contrat).
- **Contrats d'entreprise (06.11.2026, bloc 41, `subgestion3/sg3_contrats_ent.js`, concaténé après `sg3_descriptif.js` ; Paulo : « dans chantier ajouter un module contrat d'entreprise »)** : page du projet ▸ Chantier, tuile après Soumission (`SG_PDOM_G`, `SG_PDOM`, `sgPdomCompte`, `sgPdomListe`, `drawC` ; droit « chantier : lecture »). Collection propre `sgcontratent` {ID <projet>:<aléatoire>, PROJECT_ID, N, DOC_ID, CFC, LOT, CONTACT_ID, ETAT brouillon|envoye|signe|resilie, DATE, SIGNE_LE, GENRE, HT, TVA, DEBUT, FIN, RETENUE, REMARQUE, AVENANTS:[{id,n,date,objet,ht,signe}], TEXTE:[blocs]} (gardée par les reprises ; NAS : `sgcontratent` est dans `SG_T_CHANTIER` — « chantier : écriture » et projet modifiable par PROJECT_ID ; passage corrigé le 10.12.2026).
  Liste : chiffres, lots adjugés sans contrat (`lots` : entreprise proposée d'une soumission, articles ou descriptif, offre négociée si elle existe, `offre`) avec « Établir le contrat », tableau. Fiche sur place, sans fenêtre : état, données, avenants, clauses (feuille commune `SGDP.feuille`). Signé ou résilié : données et clauses verrouillées, avenants ouverts ; rouvrir demande confirmation. Enregistrement 500 ms après la dernière modification (`planif`, `envoi`). PDF : papier des contrats, `blocsAuto` (parties, montants, délais, toujours à jour), clauses, signatures (`sgDsPdf`, types `kv`, `signatures`). ⚠ Clauses de départ (`CLAUSES`) = ébauche : à remplacer par le modèle du bureau.
  **Refait le 15.11.2026 (Paulo, fiche d'un contrat annotée et contrat du bureau joint — document client, jamais dans le dépôt : « corriger et adapter selon la présentation
  des autres pages déjà créées. ajoute également la mise en page des contrats d'entreprises »)** — `sg3_contrats_ent.js` réécrit, `contenuContratEnt` ajouté à `sgDsPdf`
  (`sg3_docsub.js`, option `o.contratEnt`). **Défaut corrigé** : le module et l'éditeur du contrôle des coûts (`sg3_coco.js`) partageaient l'identifiant `<style id="sgce-css">`
  et le préfixe de classes `sgce-` ; le premier des deux écrans ouvert privait l'autre de ses styles (fiche du contrat nue après un contrôle des coûts ; contrôle des coûts
  cassé — boutons bruts, menu du moteur visible — après les contrats d'entreprise). Le module a désormais ses styles `#sgcn-css`, classes `sgcn-*` (débogage toujours
  `window.SGCE`). ⚠ Avant de créer un bloc : vérifier par grep que son préfixe de classes ET son identifiant de style sont libres.
  **Fiche = présentation des documents de l'app** : bandeau jaune au numéro du PROJET (« Contrat d'entreprise · <état> », titre « <CFC> <lot> », projet · maître de
  l'ouvrage · entreprise · modifié le …, bouton « ‹ Contrats du projet »), sept chiffres sur une ligne (Contrat brut HT, Conditions, Contrat HT, TVA, Contrat TTC, Avenants
  TTC, Total TTC), onglets **Contrat** (état, parties et objet, offre et délais, remarque) · **Positions et conditions** · **Avenants** · **Clauses**, barre Imprimer ▾
  (« Contrat d'entreprise (PDF) ») / Fonctions ▾ (« Supprimer le contrat… », brouillon seulement), mention « verrouillé » à droite ; tout se recalcule sur place (`maj`,
  `corps`), enregistrement différé inchangé. **Données ajoutées** : `POSITIONS` [{id, cfc, lib, ouv, brut}] (montants bruts HT), `CONDITIONS` [{id, lib, pct | '' et m}]
  (taux signé appliqué sur le montant restant, ou montant fixe), `OFFRE_DU`, `CONFIRME`, `DEBUT_TXT`, `FIN_TXT` (texte libre : « De suite » ; une date saisie remplit aussi
  `DEBUT` / `FIN`) ; `HT` = total HT après conditions, tenu à jour (`calc(c)` : brut, conditions arrondies aux 5 centimes, HT, TVA, TTC, net de chaque position = sa part du
  TTC). Contrat d'avant (ni positions ni conditions) : une position au CFC et au lot pour son montant HT, écrite à la première modification seulement. Lot adjugé d'une
  soumission (`creer`, `offre`) : position = brut de l'offre (négociée si elle existe), conditions de l'offre sans la TVA (en montants fixes si le total recalculé s'écarte),
  taux de TVA, date de l'offre (« Offre reçue, jj.mm.aaaa »), début et fin des travaux de l'appel d'offres. **Clauses** : l'ébauche du 06.11.2026 (`EBAUCHE`, jamais validée)
  n'est plus posée ; restée telle quelle dans un contrat, elle n'est ni affichée ni imprimée (`estEbauche`) ; des clauses saisies s'impriment à la suite, sous « Conditions
  particulières ». **PDF = mise en page du contrat du bureau** (mesures relevées sur le modèle avec pdf.js, pt depuis le haut, posées sur le papier des contrats : colonne de
  x 125.72 à 510.68) — 1re page : rubriques Ouvrage, Maître de l'ouvrage, Architecte, Direction des travaux (celles de la page de garde du devis, `SGDE.livret.deGardeRub` :
  libellé Regular 8 en capitales, filet, valeur Light 8 ; pas de 50 pt dès 120), titre du lot en Bold 14 entre deux filets (n° CFC à x 70), « Montant total brut (après
  rabais) · HT (après rabais) · Fr. », « Montant total net · TVA incl. · Fr. », ligne en gras du genre (« A prix unitaires », « A prix forfaitaire », « A prix global » :
  `GENRE_DOC`), « Adjudicataire » en gras, « Selon offre du », « Confirmation du mandat le », « Début des travaux » (+ « Fin des travaux », « Retenue de garantie » s'ils sont
  remplis), « SIGNATURE ET TAMPONS » : l'entreprise, l'architecte, le maître de l'ouvrage, chacun sur une ligne pointillée (pas de 71 pt, resserré si la page manque) ;
  2e page : tableau CFC · Ouvrage · Contrat brut · Contrat net (rangées de 15 pt alternées gris 234, titres gras, filet noir de 1 pt sous les titres, sous « Total HT » et
  sous « Total TTC »), rangée vide, Contrat brut, conditions (taux à droite de la 2e colonne), Total HT, TVA, Total TTC, puis « Avenants » et « Total avec avenants » s'il y
  en a ; remarque en Regular 8 à 620 pt. Rien n'est coupé (texte long : à la ligne, la rangée grandit ; tableau long : page suivante, titres répétés). En-tête du papier :
  « CONTRAT D'ENTREPRISE », « <n°> <affaire> », « CULLY - <date du contrat> » ; numérotation des pages du papier gardée (le modèle n'en a pas). Ouvert dans la visionneuse
  commune (barre « Document PDF »). Vérifié le 15.11.2026 hors de l'aperçu (99TST généré dans le banc) : contrat établi du lot 201.1 = offre négociée (115'091.05 TTC),
  positions et conditions ajoutées, avenant, ancien contrat signé ouvert sans rien écrire, positions des textes du PDF relevées, cinq visuels à l'essai, largeur étroite,
  contrôle des coûts ouvert avant et après, `nas/nettoyer.py`, `sonde_chrome.sh`. Pas fait : onglet Documents avec PDF enregistrés (registre), lien avec le contrat du
  contrôle des coûts (adjudication), dont le document « Contrat » garde l'ancien rendu.
  Copie d'avant : `subgestion3/_backup_20261115_1518_avant_contrats_entreprise/`, `SUBGestion3_backup_20261115_1518_avant_contrats_entreprise.html`.
  **Dossier du contrat à imprimer et PV de préadjudication (15.11.2026, Paulo, fenêtre du PDF annotée — un cadre à droite, à la place du volet Réglages des documents :
  « ajoute une fenêtre d'option pour imprimer la page de garde, contrat, soumission, conditions générales, PV de préadjudication »)** — `sg3_contrats_ent.js`,
  `sg3_docsub.js`, `sg3_descriptif.js`. **Fenêtre** : Imprimer ▸ « Contrat d'entreprise (PDF) » ouvre la fenêtre des documents de l'app (`ouvrirDossier` → `SGDE.vue`,
  barre « Document PDF », lecteur) avec le volet « Réglages · Pièces du dossier » : Page de garde, Contrat, Soumission, Conditions générales, PV de préadjudication —
  une case par pièce, le PDF se recompose à chaque choix ; au moins une pièce reste cochée ; « Soumission » grisée (« aucune soumission liée ») pour un contrat sans
  soumission. Choix gardé dans le contrat (`IMPRESSION` {garde, contrat, soumission, cg, preadj} ; défaut : page de garde et contrat, comme avant) ; contrat signé,
  résilié ou lecture seule : gardé pour la séance seulement (`ETAT.imp`), rien n'est écrit. « PV de préadjudication (PDF) » du même menu : la fenêtre avec cette seule
  pièce, choix non gardé. **Pièces** (`dossierOctets`, assemblées dans cet ordre par pdf-lib — `fusion` —, chacune avec sa numérotation) : page de garde = 1re page du
  contrat, contrat = positions, conditions, totaux, avenants, remarque, clauses (`o.contratEnt.parties` {garde, contrat} de `contenuContratEnt`) ; soumission
  (`soumissionOctets`, contexte de lecture `ctxSoum` sur une copie de la soumission, rien n'est enregistré) — soumission par articles : descriptif de l'étape Contrat
  (`SGDP.pdfArticles(X,plus,et)`, étape au choix depuis ce jour), sinon prix et conditions de l'entreprise DU CONTRAT repris du comparatif par le transfert du moteur
  exécuté en mémoire (`svcTransferDoc` sur la copie : comparatif choix des articles et grisage compris), à défaut le cahier de l'appel d'offres sans prix (signalé) ;
  soumission sous forme de descriptif : le descriptif (`SGDP.pdfDe`) ; conditions générales = celles du CFC (`SGDP.cahierOctets(X,{seul:true})`), sinon celles du
  projet (`cahierOctets(null,{seul:true,projet:p})`, comme « Aperçu en PDF » du module) — `creerCahier` a l'option `octets` (octets rendus, visionneuse non ouverte) ;
  soumission et conditions générales ne sont fabriquées qu'une fois par ouverture de la fenêtre. Une pièce qui échoue est signalée, les autres sont imprimées.
  **PV de préadjudication** = le formulaire « Séance pré-adjudication » du bureau (modèle lu dans le dossier du contrat donné en exemple, document client, jamais dans
  le dépôt ; libellés et phrases du formulaire repris tels quels, deux coquilles corrigées) : `PA` de `sg3_contrats_ent.js` = une seule description pour l'onglet et pour
  le PDF — Données générales (date, lieu ; entreprise, travaux, date de l'offre repris de l'onglet Contrat), Participants (maître de l'ouvrage proposé), Entreprise
  (assurance, montant assuré par cas / par personne, association, sous-traitants, obligations légales), Planning & effectifs (programmes, durée, effectif, vacances ;
  début et fin des travaux adjugés proposés d'après le contrat), Projet, Prix et validités, Conditions de paiements, Garanties, Divers (questions Oui / Non,
  précisions), Questions & précisions sur offre (texte libre : ligne à tiret = question, ligne suivante = réponse, ligne en MAJUSCULES = intertitre), Documents pour
  séance de préadjudication (un par ligne), Récapitulatif offre (`recapPa` : Offre reçue et Dernières conditions = offre et offre négociée de l'entreprise dans la
  soumission liée, Montant final = le contrat ; une ligne par condition du contrat), déclaration, lieu et date, signatures Entreprise · Architecte · Ingénieur
  spécialisé. **Onglet « Préadjudication »** de la fiche (cinquième onglet) : saisie dans `PREADJ` {clé: valeur} du contrat (`data-pa`, Oui / Non `data-pon` : un second
  clic efface la réponse ; verrouillé comme le reste quand le contrat est signé). **PDF** : `contenuPreadj` de `sgDsPdf` (`o.preadj`), papier des contrats — titre du lot
  entre deux filets comme la 1re page du contrat, rubriques en capitales sur filet, rangées au pas de 17 pt sur filet gris, cases Oui / Non (case pleine = choisie),
  pointillés pour tout ce qui n'est pas saisi : le formulaire s'imprime vide ou à moitié rempli pour être complété en séance ; un titre de rubrique ne reste pas seul en
  bas de page, un champ vide en bas de page se réduit à une ligne. Vérifié le 15.11.2026 hors de l'aperçu (99TST généré dans le banc) : contrat 201.1 lié à sa
  soumission — 2 pages par défaut, 6 avec le PV, 14 avec les conditions générales, 16 avec la soumission (étape Contrat, total 115'091.05 = offre négociée) ; choix
  enregistré ; contrat signé sans soumission : case grisée, conditions du projet, rien écrit ; onglet (saisie, enregistrement), PV rempli relu page par page ; visuels
  Mac, Studio nocturne, Papier ; balayage des 119 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Pas fait : registre des PDF enregistrés du contrat (onglet Documents),
  numérotation continue des pièces, saisie des participants depuis l'annuaire. Copie d'avant : `subgestion3/_backup_20261115_1720_avant_dossier_contrat/`,
  `SUBGestion3_backup_20261115_1720_avant_dossier_contrat.html`.
- **Appel d'offres : « Soumission » ou « Descriptif », Conditions générales (07.11.2026, `sg3_descriptif.js`, demande de Paulo)** : dans l'arbre, « Éditer » de l'étape Appel d'offres s'appelle **Soumission** (par articles) ou **Descriptif** (`S.mode='descriptif'`) ; nouvelle entrée **Conditions générales** (`tenderConditions`), en tête de l'étape (avant la Soumission, et en tête de ses Documents ; `svdCheck` enveloppé : un contrôle qui échoue renvoie à la Soumission), dans les deux modes : cahier qui accompagne le cahier de soumission, même feuille que le descriptif (`rendre(X,CG)`, `S.conditionsGenerales`, plan vide `modeleCG`, ⌘Z, Importer ▾ depuis un PDF ou une autre soumission, enregistrement `planifier(X,cle)`, journal `noterDesc(X,cle)`), PDF au papier des contrats avec « Lu et approuvé, l'entreprise » ; lignes dans Appel d'offres ▸ Documents (`svcStepRows` enveloppé, `sgCgPdf` ; « Document disponible » = `sgCgDoc`, texte écrit). Tant que rien n'est saisi, la feuille est un brouillon hors du contenu (`BR`, `attacher`) : consulter ou ouvrir le PDF n'écrit rien. Copie de secours `sg3_desc_sec:<id>:<clé>` = {v (version du document), t, d}, écrite aussi pour les frappes non confirmées par le serveur, reprise à l'ouverture du document (`reprendreSecours` : sans question si la version n'a pas changé, sinon demande), jamais effacée en lecture seule. Texte des conditions à donner par Paulo.
- **Cahier de soumission : conditions puis cahier des charges, en un seul PDF (07.11.2026, bloc 44 : `sg3_descriptif.js` + `contenuCahier` de `sg3_docsub.js` ; Paulo : « voici à quoi ressemble le cahier complet avec les conditions au départ et en dernier le cahier des charges », choix « cahier rempli d'office » et « modèle pour toutes les soumissions »)** — modèle = cahier du CFC 250 d'une affaire, donné par Paulo le 06.11.2026. Conditions générales (module du projet, voir ci-dessous ; partie avant du cahier) : `MODELE_CG` (modèle livré, texte du bureau ; ce qui était propre à cette affaire — description du projet, valeurs du site — est à compléter ou rempli d'office ; l'article 9 a perdu son renvoi « voir aussi art. 2.6, page 7 », propre à l'ancienne mise en page), remplacé par le **modèle du bureau** de la collection `sgcgmodele` (ID `bureau` ; Importer ▸ « Enregistrer comme modèle du bureau… » / « Reprendre le modèle du bureau… » ; `PROTECTED` et règle d'écriture « chantier » ou « bibliothèque : écriture » dans `serveur_deltasub.py`, à redéployer sur demande). Éléments de la feuille : Section (`ban`, « C 2 Informations… » : bande noire, nouvelle page ; une section sans contenu imprimable n'est pas imprimée), Rubrique, Titre, Texte (« 1. » en tête = liste numérotée à retrait), Tiret, Libellé : valeur (`kv`, « Commune : {commune} »), et dans « Plus » : À remplir / à signer, Ligne à remplir (`fl`), Encadré (`cad`), Insérer : page de garde, coordonnées de l'entreprise, résumé de l'offre, organisation du projet (`auto`, remplis d'office), signature, saut de page, plan joint (`annexe` : PDF — première page — ou image, rangé par `sgFichierRanger`) ; bouton Retrait (`r`). Lignes non éditables (`OBJ`) : Entrée = ligne dessous, Retour arrière / Suppr = la retirer, ⌘↑/↓ = la déplacer. Rempli d'office : page de garde (`calcGarde` : ouvrage = titre + adresse d'affaire, maître de l'ouvrage, architecte = bureau, direction des travaux = intervenant rôle 2 sinon bureau, CFC et titre du lot, début des travaux et date de dépôt des « Informations d'appel d'offres », adresse de retour = lieu de dépôt sinon bureau, collaborateur = responsable de l'affaire (rôle 6) sinon collaborateurs ; « Modifier… » = textes propres à la soumission, `v`), résumé de l'offre (`calcResume` : conditions de l'appel d'offres, taux vide = à remplir, TVA en dernier ; défaut rabais, escompte, prorata, TVA 8.1 %), organisation (`calcOrga` : projet, adjudicateur, mandataires = bureau + intervenants hors MO, entreprises et rôles du bureau), jetons `{commune}` (localité de l'adresse d'affaire, commune de Parcelle & règlements entre parenthèses), `{rue}`, `{parcelle}` (Parcelle & règlements), `{bureau}`, `{dt}`, `{mo}`, `{ouvrage}`, `{projet}`, `{cfc}`, `{lot}`. PDF (`ouvrirCahier`) : papier des contrats, mesures relevées sur ce cahier (corps 8.4, interligne 10.1, colonne 127.7, retrait 142, bandes 29 → 518), page de garde sans en-tête (`sansEntete`), en-tête à quatre champs ensuite ; mode descriptif : conditions et descriptif dans un seul document, numérotation continue ; soumission par articles : conditions + impression « Descriptif » du moteur (bloc 31) récupérée sans l'afficher (`pdfArticles`, classe `sgdp-capture`) et assemblée par pdf-lib (`fusionner` : chaque partie garde sa numérotation). Boutons « Conditions en PDF » et « Cahier complet » de la feuille ; Appel d'offres ▸ Documents : « Cahier complet (conditions et cahier des charges) » en tête (`sgCgPdf(X,g)`, `sgCgDoc(X,g)`, hook g = cg | cahier de `svcStepDocs`). Le plan vide de la première version (titres « Généralités »… et tirets vides) est remplacé par le modèle (`ancienPlan`).
- **Conditions générales du projet, modifiables par CFC (07.11.2026, bloc 45 de `sg3_descriptif.js` ; Paulo : « ajouter le module conditions générales des soumissions pour créer le cahier de base à mettre dans toutes les soumissions ; déplace les conditions générales éditables dans le module, dans Chantier ; dans la soumission affiche uniquement les conditions générales ; modifier par CFC, mais uniquement dans le CFC où la modification a eu lieu, et reproduire dans tous les CFC les conditions éditées dans le module »)** — Page du projet ▸ Chantier ▸ **Conditions générales** (`sgCgModule`, tuile `sgCgCompte`, `domPropre`) : la base de toutes les soumissions du projet, collection propre `sgcgprojet` {ID = projet, PROJECT_ID, entete, blocs, MODIFIE, PAR} (règle « projet modifiable » du NAS par PROJECT_ID) ; tant qu'elle n'est pas enregistrée, brouillon du modèle du bureau (`BRP`) ; liste des soumissions et de leurs modifications propres ; Importer ▸ PDF, modèle du bureau, enregistrer comme modèle du bureau ; « Aperçu en PDF » sans les données d'un CFC. Appel d'offres ▸ Conditions générales (`rendreCG`) : la base en lecture ; « Modifier pour ce CFC » enregistre la base si besoin (identifiants stables), puis l'écart dans `S.conditionsGenerales` = {v:2, modifs {id: ligne}, suppr [id], ajouts {id d'ancrage ('' = en tête): [lignes]}} (`diffCG` ; ligne du projet déplacée = copie « id~m ») ; affichage `resoudreCG` : base, sauf lignes modifiées, retirées ou déplacées dans le CFC ; lignes propres surlignées en jaune (`data-loc`) ; « Rétablir la ligne du projet », « Revenir aux conditions du projet ». Ancien format (feuille complète de la première version du 07.11.2026) : gardé comme copie propre au CFC. Le cahier complet prend les conditions résolues du CFC (`cgSoumission`). Vérifié sur 99TST : modification du module reprise dans 221.1 et 211.6, ligne propre de 211.6 gardée.
- **Cahier de soumission, corrections après relecture (07.11.2026, `contenuCahier` de `sg3_docsub.js`, `sg3_descriptif.js`)** : mise en page — un titre (section à
  remplir, rubrique, titre) part à la page suivante avec ce qui le suit (titres suivants + deux lignes, ou la place d'une pièce, d'un plan, d'une signature) ; encadré
  gardé avec la signature qui le suit ; bloc plus haut qu'une page coupé page après page (encadré fermé et rouvert) ; « Saut de page » ouvre la page au prochain élément
  imprimé (`aOuvrir` : jamais de page blanche avant une section, après deux sauts ni en fin de cahier) ; ligne numérotée avec retrait : numéro à base − 5,7, texte à
  base + 14,3 ; petits tirets / petits titres importés d'un PDF imprimés (tiret, souligné) ; résumé de l'offre : place réservée exacte, signe « + » pour un supplément,
  ligne de TVA toujours présente (taux `svdVatDefault`) ; organisation : libellé, adresse et téléphone / courriel coupés dans leur colonne, titre sans valeur gardé avec
  la ligne suivante. Plans joints : moins de 70 % de leur taille pleine page faute de place → page suivante (jamais d'échelle nulle ou négative) ; PDF pris à sa zone
  visible (CropBox) et dans son sens d'affichage (/Rotate) ; PDF chiffré ou abîmé → première page rendue en image par pdf.js (`annexePrete`) ; fichier illisible :
  message et section non imprimée. Données — une seule règle pour les responsables (rôle 6, sinon collaborateurs rôle 12, personnes parties du bureau écartées :
  `responsables`), mandataires = liste blanche des rôles (`ROLES_MANDAT` : ingénieurs, spécialistes, experts, planificateurs, économiste, garant, paysagiste, BIM) ;
  rue et localité ({rue}, {commune}, en-tête) d'après l'adresse d'affaire du contrat, sinon CONTACT1_ID (`adrAffaire`) ; lieu de dépôt avec responsable seul reconnu ;
  page de garde du module du projet : adresse de retour et collaborateur seulement (titre du lot, début des travaux, date de retour = propres au CFC) ; titre du lot
  modifié repris dans le résumé, {lot} et le nom du PDF ; cadre Facturation chargé avant les adresses. Par articles : impression « Descriptif » du moteur à la suite des
  conditions avec le même en-tête, logo gris et pages numérotées à la suite (`window.SGIMP_PLUS` lu par `sgImpPdf` du bloc 31 ; options `logoGris`, `numDebut`,
  `numTotal`, `numTotalPlus` de `sgDsPdf`) ; filtre de la soumission ignoré pour le cahier (message) ; une seule création à la fois (« Le PDF est en cours de
  création… ») ; seule la fenêtre ouverte par la capture est masquée et fermée (`.ov.sgdp-cap`). Éditeur — styles, suite et classement propres aux conditions
  (`OPT_CG` : Entrée après un titre numéroté = texte en retrait, « libellé : valeur » reconnu au collage) ; retrait reporté sur les lignes créées ; collage sur une
  pièce : lignes ajoutées dessous ; Retour arrière maintenu : la pièce n'est pas retirée (confirmation si plan choisi ou page de garde modifiée) ; plage Maj + clic
  copiée / coupée recollée telle quelle (`PRESSE`) ; Maj + clic dans la même ligne = sélection de texte ; frappes notées au journal à chaque modification (un
  rechargement ne les perd plus) ; copie de secours au format v:2 relue ; modèle du bureau enregistré → brouillons des autres projets refaits ; « Reprendre le modèle »
  et import PDF du module : lignes identiques gardent leur identifiant, modifications des CFC perdues annoncées, titre du PDF gardé en tête. Débogage : `SGDP.annexePrete`,
  `SGDP.ouvrirCahier`, `SGDP.calcGarde|calcResume|calcOrga|jetons|adrAffaire`.
- **Soumissionnaires ▸ Éditer : suivi des offres (07.11.2026, fin de `sg3_soumission.js` ; Paulo : « ajoute : si rendu, relancer le, renonce, etc. »)** : colonnes Invitée le, Rendue (case + date), Relancer le (rouge quand la date est passée sans offre ni renoncement), Renonce (case), saisies dans le tableau du moteur (`svTenderingEdit` enveloppé, `grid` intercepté le temps de l'appel) ; `e.suivi` {invite, rendu, renduLe, relance, renonce, auto} ; sans suivi enregistré, état déduit de la situation de l'offre (« Offre reçue, 23.01.2025 » = rendue, « Pas offert » / « Refusé » / « Annulée » = renonce) et de la note d'expédition (date d'invitation), rien n'est écrit avant un changement ; situation de l'offre remplie d'office si vide ; résumé au-dessus du tableau (rendues, renoncent, en attente, à relancer, dépôt des offres) ; copie et CSV avec les dates. Styles `#sgts-css`.
- **Ordre des modules du groupe Chantier (07.11.2026, deux annotations de Paulo)** : une ligne par étape — Devis général, Contrôle des coûts ; Conditions générales, Soumission, Contrats d'entreprise ; Planning, PV de chantier, Présentation ; Documents (`SG_PDOM_G` ; passages à la ligne par `SG_TUILE_BR` : Conditions générales, Planning du chantier, Documents du chantier).
- **Tableau des articles du CFC à gauche (07.11.2026, bloc 43, `subgestion3/sg3_articles_cfc.js` ; Paulo : « ajoute un tableau à gauche avec les articles qui concernent le CFC, pour les sélectionner comme pour devis ; on le remplira plus tard », « numérotation basée sur le principe de numérotation des articles »)** : à la place du catalogue « Perso » (`svdPersoPanel`), étape B en mode articles. Source = bibliothèque `svbiblio` (chapitre, article, sous-article : même numérotation que le descriptif). Un chapitre concerne le CFC par son champ `CFC` facultatif (code ou liste, pour l'import à venir), sinon par son numéro. Vide pour l'instant (« Aucun article pour ce CFC pour le moment »). Recherche, clic, double-clic ou Entrée = ajouter (`svbInsert` ; un titre ou un chapitre avec ses articles, confirmation au-delà de 30), ✓ = déjà présent, × ferme, bouton « Articles du CFC » rouvre (`sg3_soum_art`). Après toute insertion depuis la bibliothèque (aussi Importer ▸ Bibliothèque d'articles), avant l'enregistrement (`svdTouch` enveloppé) : mots-clés donnés à l'article 000 et aux titres créés (sinon Documents et transferts bloqués), quantités d'un article devenu titre reportées sur son nouveau sous-article. Redessin quand `svbiblio` change (`DS.on`), recherche par document, focus gardé. Visuel (07.11.2026, Paulo : « améliore le visuel, l'intégration du tableau à gauche ») : panneau de 300 px séparé du tableau par un filet gris, en-tête de la hauteur des titres de colonnes (34 px, filet noir de 2 px aligné), recherche au trait noir, lignes de 30 px, chapitres sur `--s-nuit3`, coche dessinée dans la cellule (`.sgar-d td.c::after`, comme le plan CFC des devis). Importer ▸ Catalogue « Perso » garde l'original. **À faire quand Paulo donnera les articles : les importer dans `svbiblio`.**
- **Comparatif des offres figé, comparatif choix des articles, tableau comparatif (07.11.2026, bloc 42, `subgestion3/sg3_travail.js` + `contenuComparatif` dans `sg3_docsub.js` ; demandes de Paulo)** — **Comparatif des offres** (ex-Comparatif) : basé sur l'appel d'offres, articles et quantités non modifiables (`o.ro` passé à `svdDesc`), on y saisit seulement les prix et les conditions des entreprises. **Comparatif choix des articles** (étape `travail` de `SV_TREE`, nœuds `travailEdit`, `travailNego`, `travailDocs` ; Négociation déplacée ici) : comparatif de travail ; `S.travail` = {unite (copie de C1), detail {cid: copie de e.detail}, base (signature), emp (empreinte), modifie, le, par}. Non modifié : copie refaite à chaque entrée, jamais enregistrée (`svSoumVal`, branché dans `svSoumOp` de DeltaSub.html) : le comparatif des offres est utilisé tel quel. Modifié (constaté à l'enregistrement par l'empreinte) : il est enregistré et **définit le contrat** (`svcTransferDoc` enveloppé, `retenus`) et les montants du module Contrats d'entreprise et de la liste. Écran : le moteur et `sg3_comparatif.js` travaillent tels quels sur une vue : `X.S` (getter redéfini, `instr`) rend sur ces nœuds un Proxy de S (`vue` : unites.C1 = T.unite, e.detail = T.detail[cid], tout le reste = le vrai S) ; `X.commit` enregistre toujours le vrai S ; journal : `j.tr`. **Griser** (Paulo : « ne pas les enlever de la soumission, mais les griser et surtout ne pas les additionner ») : colonne « Réal. » (case seulement sur les articles qui portent des quantités ; chapitre, titre et total de chapitre gris quand toutes leurs lignes le sont, à l'écran et dans le tableau comparatif — demande du 07.11.2026), `q.sgNon` (grisé par choix) sur T.unite, `svdCounted` enveloppé (ni brut, ni net, ni rang) ; variante non principale grisée d'office ; cochée seule → `q.sgOui` (comptée) et les autres variantes du groupe `q.sgVarNon` ; une case de titre, de chapitre ou « Tout réaliser » ne change jamais de variante ; menu « − » et clic droit = griser, jamais supprimer. Au contrat, les lignes grisées et les titres vidés par le grisage ne sont pas repris (`retenus`). Bandeau : état, « Mettre à jour depuis le comparatif des offres » (prix, quantités, conditions d'offre repris ; grisage, variantes et conditions négociées gardés), « Repartir du comparatif des offres ». Garde-fous (relecture contradictoire du 07.11.2026, 30 défauts corrigés) : la copie n'est refaite que si elle est intacte (`intacte` : empreinte inchangée, aucune saisie en attente) ; l'empreinte ignore filtre, tri, titre et date ; contrat ou offre créés depuis une copie modifiée alors que le comparatif des offres a changé (signature `sigBase` : prix, quantités, conditions, entreprises) → confirmation (`svcTransfer` enveloppé), refus si la proposée n'a aucun prix dans la copie ; « Transférer vers le contrôle des coûts » prend la même source (`svcCostSource`) ; `svbSyncAbbr` et `svRemap` (« Actualiser l'adresse ») suivent dans la copie ; la liste des entreprises de la vue est un Proxy du vrai tableau ; journal des saisies : `j.tr` comparé ; fenêtre « Prix » du comparatif des offres : quantité en lecture (`sgQteFixe`, lu par `svcPriceInput` de DeltaSub.html). **Tableau comparatif** : 1re ligne de Documents du comparatif des offres et du comparatif de travail (`SVC_DOCS`, `svcOpenDoc` enveloppé, `donnees`) : PDF paysage au papier des contrats, synthèse (rang, brut, net, négocié, écart, prix les plus bas, sans prix), récapitulatif par chapitre, tous les articles avec prix unitaire et montant par entreprise dans l'ordre du rang (5 entreprises par bande), prix le plus bas sur fond jaune pâle, montants en rouge, lignes grisées en gris. Tableau : conditions d'offre une ligne par niveau (taux dans la colonne « Prix unit. »), écart = `svbGapBid` (référence de l'écran), entreprises masquées (« Affichage et tri ») exclues, filtre actif signalé et chapitres vides omis, titres gardés avec l'article suivant, noms et titres coupés par « ... », signes absents des polices remplacés (≥ → >=…). Styles `#sgct-css`, débogage `window.SGCT`.
- **Plan CFC de l'affaire chargé comme dans l'ancien logiciel (09.12.2026, bloc 65, `subgestion3/sg3_plan_cfc.js`, concaténé en dernier ; Paulo : « charger les CFC
  dans devis comme dans Deltaproject dans l'app qui sera déployée dans le NAS », « afficher la liste des CFC lorsque je crée un nouveau devis »)** : l'ancien logiciel
  copie le plan CFC standard (`catalog` ISSTANDARDCATALOG français, 796 positions `catalogpos`) dans chaque affaire (`projectcatalog` CATALOGTYPECODE 0 + `projectcatalogpos`,
  base de test : 45 affaires) ; le devis (Liste CFC), le choix du CFC d'une soumission (`svPickCfc`), l'attribution CFC des estimations (`ecCfcCatalog`) et l'import d'un
  devis lisent ce plan — une affaire créée dans l'app n'en avait pas (Liste CFC vide, « Aucun catalogue n'a été attribué. »). Copie du plan standard (en-tête « CFC » /
  « CFC standard », positions sans unité ni aide, comme 99TST) : à la création d'une affaire (`sgEditAffaire`, même enregistrement ; bouton grisé pendant l'enregistrement,
  rien n'est écrit si la fenêtre est fermée pendant le chargement) et, pour une affaire qui n'en a pas, juste avant d'ouvrir un devis (`dvOpen`), une soumission
  (`svOpenDoc`), une estimation (`ecOpen`), le choix du CFC d'une nouvelle soumission ou l'import d'un devis (enveloppes ; message « Plan CFC standard chargé dans
  l'affaire … »). Écrit seulement avec « chantier : écriture » et projet modifiable (`sgPlanCfcPeut`), jamais pendant l'essai d'un profil ; plan présent : rien n'est
  chargé ni écrit ; tables chargées : plan standard, plus les plans des affaires (~18 Mo) seulement en base locale sans compteur d'identifiants (`sgPlanCfcBesoin`).
  Serveur : `projectcatalog` / `projectcatalogpos` ajoutés à `PROTECTED_IF_EDITED` (plan copié ou adapté dans l'app gardé à la reprise ; `REF_CLE` signale une collision),
  actif sur le NAS après dépôt et redémarrage. Limite : un plan déjà présent n'est jamais complété. Vérifié dans un Chrome sans fenêtre (base de test) : nouveau devis sur
  une affaire sans plan → plan copié, Liste CFC ouverte avec les groupes 0 à 9 ; seconde ouverture sans recopie ; soumission d'une autre affaire ; profil collaborateur : rien d'écrit ; nouvelle affaire
  (triple clic : une seule affaire, un seul plan) ; relecture par agents (3 défauts confirmés, corrigés). Débogage `window.SGPCFC`.
- **Calcul des coûts déplacé de Chantier dans Projet et Faisabilité (04.11.2026, demande de Paulo)** : tuile du module (`SG_PMOD` 'dom', `SG_PMOD_G`), mêmes droits qu'avant (`sgCalcOk`), page = domaine du moteur.
- **Urgences de l'audit du 20.10.2026 (corrigées le 21.10.2026, graphisme inchangé)** — copies d'avant : `Facturation_backup_20261021_0724.html`,
  `subgestion3/_backup_20261021_0724_avant_urgences/`.
  1. **Le numéro d'une facture enregistrée n'est plus jamais recalculé** (`Facturation.html`, `faFactureEnregistree()` en tête de `updateInvNum`).
     Bug présent depuis le premier commit : ouvrir une facture (Modifier, « Ouvrir » le PDF, dernière facture chargée au démarrage) passait par
     `fillFacture` → `onSelectContrat` → `updateInvNum`, qui réécrivait « FA<année en cours>.<n° suivant>_<affaire du contrat>.<type> » (vidait le
     numéro sans code d'affaire ; codes absents de la liste — NF01, NFF… — : numéro tronqué et description vidée) ; « Mettre à jour » l'enregistrait
     et le PDF l'imprimait. Désormais : numéro ET description gardés ; seule la liste des types est refaite (`buildTypeDropdown` garde tout code
     existant ; numéro sans code : aucun type affiché) ; choisir un autre type dans la liste (action explicite) ne remplace que le code final
     (…AC03 → …FF, si ce code est AC.., F ou FF) et la description ; changer de contrat garde le numéro ; autre numéro : case « Manuel » (décochée,
     le numéro affiché reste). Numérotation automatique (année en cours, n° suivant) pour une NOUVELLE facture seulement. Brouillon de reprise
     (`uiApplyFactDraft`) : sans « Manuel », un numéro d'une autre année / d'un autre n° d'ordre est remplacé par le numéro enregistré.
     Données de départ (363 factures, seed du 28.09.2026 ; retirées de Facturation.html le 09.12.2026) : aucune renumérotée (identifiant = numéro d'origine partout) ; année du numéro ≠ année
     de la date : une facture ; sans date : une ; deux paires de factures DIFFÉRENTES ont le même
     identifiant (la 2e de chaque paire ne peut pas être ouverte) et un numéro d'ordre sert deux fois (numéros : copie hors git
     `_hors_git/CLAUDE_avant_anonymisation_20261210.md`).
  2. `sgVoirContrat` (`sg3_plus.js`) : le test « Contrat introuvable » était avalé par le commentaire `//` de sa ligne (erreur technique avec un
     contrat supprimé) ; plus aucun code après un `//` dans `sg3.js` / `sg3_plus.js` (contrôle par analyse des commentaires, 21.10.2026).
  3. Suppressions : `chMsgSupprContrat(c)` — code d'affaire, projet, factures reliées (elles restent, mais sans client ni projet dans leur PDF),
     IRRÉVERSIBLE — pour la corbeille de la liste des contrats (`chDeleteContratRow`), le bouton du calcul d'honoraires (`chDeleteContrat`) et
     l'ancien formulaire masqué (`deleteContrat`, plus de `confirm()` natif). Facture (`deleteFacture`) : numéro, description, affaire, date ; UNE
     seule facture retirée (`splice`), même si deux partagent l'identifiant ; facture pas encore enregistrée : « Abandonner la saisie ».
  4. **Sauvegarde en échec** (bloc 1 de `sg3_plus.js`) : `sgSauvEchec()` = dernière tentative ratée (aucune destination, refus, erreur) +
     modifications en attente, jamais pour la base du bureau → étiquette rouge « Sauvegarde en échec » au pied du menu (`.who span.echec`, clic →
     Réglages ▸ Données ; menu réduit : filet rouge autour des initiales, `#nx-who.sg-echec`), point « Sauvegarde en échec » dans À traiter (carte
     de l'accueil `#sg-at` et pastille rafraîchies dès que l'état change) ; Réglages ▸ Données : état selon la destination RÉELLE (serveur
     joignable, ou dossier choisi et autorisé) — plus de « prochaine automatiquement » sans destination ; `sgSauver` vérifie la destination avant
     de préparer la copie ; nouvel essai toutes les 5 min pendant l'échec et dès que Chrome rend l'accès au dossier.
  5. **Cockpit calculé** (décision de Paulo le 21.10.2026 : « calculer le cockpit ») — `const cockpitData` (exemple recopié du tableau Excel,
     graphique mensuel synthétique `ckSampleMonthly`) supprimé ; `ckCompute(Y)` calcule tout depuis les contrats et factures ; copie d'avant :
     `Facturation_backup_20261021_0843_avant_cockpit.html`. **Définitions communes** aux deux cockpits (`ck2Compute` réécrit sur les mêmes
     fonctions : `ckBase`, `ckFactOk`, `ckTTC`, `ckPayee`, `ckContratTTC`, `ckEngage`, `ckReste`, `ckYM`) et à `sgRenta` : facture comptée = non
     annulée ; montant = honoraires TTC sans les frais (`_ttc`) ; année / mois = date de la facture ; encaissée = « Payée » ou date de paiement
     (reçue à la date de paiement, sinon à celle de la facture) ; ouverte = non encaissée ; « à envoyer » = statut « En attente » ; contrat compté
     = non annulé, montant TTC = httc sinon hht × (1 + TVA). **Honoraires engagés** (ex-« signé ») = chaque contrat non annulé au plus élevé de son
     montant et de son facturé (70 anciens contrats sans maître de l'ouvrage, 90 sans montant dans les données de départ) + factures sans contrat,
     « dont signés » à part (marquage depuis le 20.10.2026). **Reste à facturer** = contrats en cours (ni annulés, ni terminés, ni archivés),
     montant − facturé si positif (aussi le « Carnet de commandes » du Cockpit analytique, avant : tous les contrats). Section « Factures ouvertes et
     honoraires restant à facturer » : reste à facturer + factures ouvertes du mois / du mois suivant et plus tard / à envoyer / des mois précédents
     (légende sous la barre). Exercice (sélecteur, défaut = année en cours) : croissance « à date » pour l'année en cours (1er janvier → même jour),
     année entière sinon ; CA annuel, S1, S1 / meilleur S1 ; croissance annuelle moyenne (taux composé) depuis la première année complète, sur 5 et
     3 ans, jusqu'à la dernière année complète (remplace « Après COVID », « Depuis l'arrivée des nouveaux collaborateurs », textes sans source) ;
     comparaison mensuelle = facturé moyen par mois (Y, Y−1, Y−2 ; année en cours : mois écoulés) ; anneaux Y / Y−1 / Y−2 à l'échelle du meilleur
     mois, % = Y comparé à Y−1 ; reçu / facturé par mois sur 7 ans. Top 10 maîtres de l'ouvrage = facturé depuis la création ; contrats sans nom
     (vide ou « - ») et factures orphelines « non attribués », hors classement (idem « Top clients » du Cockpit analytique). Échelles calculées
     (`ckEchelle`), infobulles de définition sur les cartes et les barres, couleurs d'années complétées (`ckYC`, `CK_YC_PLUS`). **Charges &
     dépenses** : aucune source dans l'app (seul le coût de revient RH de SUBGestion 3 a des salaires et frais généraux, estimés) → section sans
     chiffres, en attente de la décision de Paulo (masquer, ou saisir les charges annuelles dans un petit tableau).
- **Affaire de travail 99TST (05.11.2026, `subgestion3/affaire_travail/`)** — Paulo : « une affaire de toutes pièces […] cette affaire devient une affaire de travail pour développer l'app ».
  Affaire ENTIÈREMENT fictive, **générée par script dans l'aperçu seulement** : le générateur n'est pas dans `SUBGestion3.html`, `construire.py` ne le lit pas, il ne va pas sur le NAS. **99TST · Immeuble Les Exemples**, Fondation
  Exemple, Exempleville, 18 logements et parking, 3,5 mio HT, de la faisabilité (02.2023) au décompte final (11.2026). `ref.js` = référence unique (identité, calendrier, montants, lots, équipe, récit) ; `socle.js` = `AT.mod`, `AT.commit`,
  dates, purge, `AT.generer()` ; `m10…m99` = un module par domaine (annuaire et 7 collaborateurs, affaire, contrats, estimations, 18 soumissions, contrôle des coûts, avenant, 3 937 h et 56 frais, 16 factures, tables Finances et RH, faisabilité,
  plannings à 4 indices, permis, avancement, apports, 40 séances dont 15 PV MO, notes, tâches, 36 PV de chantier, 203 fichiers dont 46 courriers, contrôle `ctx.verif`) ; 5'847 enregistrements dans 77 tables. Facturation est remplie en
  pilotant ses propres formulaires dans le cadre (`hht`, `httc` calculés par l'app). Rejouable : registre `sg_meta/affaire_travail` (`AT.purger`). `banc/banc.py` = essai dans Chrome sans fenêtre, sur une copie. Pendant la génération, `setTimeout(0)` passe
  par une file de messages (`A.sansFrein`) : sinon, panneau masqué, pdf-lib attend à chaque enregistrement (296 s → 56 s). `construire_et_previsualiser.sh` réassemble le générateur dans l'aperçu ; régénération : skill de vérification, § 3 ter.
  `ECARTS_APP.md` = 27 écarts de l'app relevés avec l'affaire, **non corrigés**, à présenter à Paulo.
  **Activités comme les affaires du bureau (26.11.2026, Paulo : « Oui, régénérer » 99TST avec les prestations du bureau)** : relevé sur la base reprise, 106 affaires
  sur 108 n'ont que le groupe d'activités « Affaire » (Projet, Image de synthèse, Maquette ; parfois Secrétariat ; DT depuis 2025), budget sur « Projet » seulement ;
  99TST a désormais ce seul groupe : Projet (budget = celui des phases), Secrétariat, Image de synthèse, Maquette, DT ; plus de projectactivity_staff. Les activités
  détaillées du dossier standard (« Séance › avec l'entreprise »…) ne sont plus créées : elles restent des catégories pour le choix des commentaires (`ctx.act`), et
  chaque inscription reçoit l'activité de l'affaire par `ctx.prestationDe` (m20) : Maquette, Image de synthèse, Secrétariat d'après la catégorie ; DT en 52–53 pour la
  directrice des travaux et le travail de chantier ; sinon Projet. Maquette et images de synthèse ajoutées en 31, 32, 33 (textes dans m60). Résultat au banc : Projet
  ≈ 2'770 h, DT ≈ 1'060 h, Maquette ≈ 50 h, Image de synthèse ≈ 40 h, Secrétariat ≈ 15 h ; prestations : Projet ≈ 3'840 h, Maquette, Images 3D ; 0 écart.
- Aperçu de travail `/tmp/subgestion_dev` (port 7802, config `subgestion-dev`, 05.11.2026) : base et origine distinctes de l'aperçu de Paulo, pour tester sans déranger son onglet.
- **Dossier de l'aperçu `/tmp/subgestion_apercu` (port 7797) nettoyé le 24.10.2026 (demande de Paulo)** : seulement `SUBGestion3.html`, `affaire_travail.js` (05.11.2026, générateur de 99TST) et
  `base_test.json.gz` ; les maquettes (`proposition_*.html`, copies complètes de l'app) et l'ancienne copie NAS supprimées, leurs scripts gardés dans
  `subgestion3/_backup_20261024_maquettes_apercu/` (ignoré par git) — pour remontrer une maquette, recopier SUBGestion3.html sous un autre nom et y
  injecter le script. Le stockage du navigateur intégré peut être vidé (fermeture de l'app) : recharger la base de test (skill de vérification).
  **Volet d'aperçu ouvert par Paulo (14.11.2026, « charger l'aperçu »)** : l'app démarre alors l'entrée `subgestion` de `.claude/launch.json` (fichier hors
  git, propre à chaque poste), qui pointait encore sur le dossier supprimé d'une ancienne session (port 7796 : page « File not found ») ; elle sert désormais le
  même dossier sur le même port 7797 que `subgestion-apercu` (même base ; une seule à la fois, démarrer l'autre donne « Port … already in use »). Le dossier a
  aussi une page d'accueil `index.html` qui renvoie vers l'app (le volet ouvre la racine) : écrite par `construire_et_previsualiser.sh`, qui contrôle les deux entrées.
- Essais des profils : `.claude/launch.json` « profils-test » (port 7798, base de test et comptes de test dans le scratchpad
  de la session) ; le serveur tourne depuis une copie (le partage NAS est refusé à l'aperçu).
- **Refonte d'ensemble demandée le 15.11.2026** (Paulo : « modifier toute l'app pour reprendre les éléments que nous avons créés ainsi que le design : impression de pdf,
  mise en forme des pages, cohérence dans les logos, manière de naviguer ; modifie toute l'app hormis les éléments dans archives ; refonte complète … identique aux
  éléments définis dans l'app notamment dans devis »). Référence = le devis général (liste : bandeau jaune, chiffres, tableau ; document ouvert : bandeau au numéro du
  projet, chiffres, onglets, barre en texte ; impressions au papier des contrats, fenêtre « Document PDF »). **Inventaire du 15.11.2026** (banc d'essai, 85 écrans du menu
  hors Archives + modules de la page du projet), quatre familles : (1) déjà à la référence — feuille et journal des heures, contrôle des heures, listes de diffusion,
  catégories, devis, appels d'offres, contrôle des coûts, Documents Substances ; dans le projet : séances, tâches, frais, avancement, factures, devis général, contrôle des
  coûts, soumission, contrats d'entreprise, plannings, PV MO, permis ; (2) pages de l'app à la colonne d'introduction `sgIntro` ; (3) écrans de l'ancien logiciel encore
  tels quels (`table.g`, `.ph2` : Équipe — membres, temps de l'équipe —, Tâches, Bibliothèque `tpl-*`, Finances `mg-*`, `fact-controle`, planification RH, suivi RH,
  estimations, intervenants, soumissionnaires, liste d'adresses du projet, calcul des coûts, `config`) ; (4) écrans de Facturation dans leur cadre (contrats, calcul,
  factures, saisie, cockpits, sauvegarde, PV de chantier). **Ordre des lots accepté par Paulo (« Oui, cet ordre »)** : 1) demandes du 15.11 (contrats d'entreprise, PV de
  chantier, PV MO, analyse des heures) ; 2) en-têtes des pages de l'app ; 3) écrans de l'ancien logiciel, chapitre par chapitre ; 4) écrans de Facturation ; 5) impressions
  restantes, icônes, navigation. Ne pas toucher aux écrans d'Archives. Méthode : plusieurs chantiers de front possibles, chacun dans une copie privée des sources avec son
  banc d'essai (dossier de travail, ports distincts), intégrés ensuite fichier par fichier.
  **Lot 2 — en-têtes des pages de l'app (15.11.2026)** : `sgTete(lbl,title,txt,extra,mono)` et `sgMono(titre)` (`sg3.js`, après `sgIntro`) — mêmes arguments que `sgIntro`,
  mais la page reçoit le bandeau des listes (`.sgfh-tete` : monogramme de deux lettres tiré du titre, chapitre, titre, texte de présentation sur deux lignes au plus et
  entier en infobulle), ses boutons « acts » à droite du bandeau (même fond, même filet) et ses chiffres « sg-figs » convertis en chiffres des listes (`.nx-kpis.sg-tkp`,
  cinq colonnes : `nx-kpi` avec libellé puis valeur, donc habillés par les six visuels) ; `.sg-split:has(>.sg-tete)` passe sur une colonne ; sous 860 px de zone, boutons
  sous le bandeau et chiffres sur deux colonnes (styles en fin de `sg3.css`). Pages passées de `sgIntro` à `sgTete` (21 écrans) : Rentabilité des projets, Apports de
  projets, À valider, Occupation et effectif, Contrats de travail, Heures dues et vacances, Bouclement annuel, Coût de revient, Situation des heures, les quatre écrans
  `adm-ctl-*` / `adm-ana-*`, Gestion des utilisateurs, Paramètres système, Préférences (`sgVueFenetre`), Profils et accès, Accès protégé, Données & sauvegarde, Visuel de
  l'app, Réunir les registres. **Gardent `sgIntro`** (pages d'orientation, déjà réglées avec Paulo) : Cockpit, vues d'ensemble `dom-*`, page du projet, et
  « Comparer et noter » (Archives). Vérifié : 21 pages sans erreur ni débordement, cinq visuels à l'essai (bandeau et boutons au même fond), largeur étroite, balayage
  des 121 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant : `subgestion3/_backup_20261115_1540_avant_entetes_pages/`.
  **Lot 3, première étape — bandeau au-dessus des écrans de l'ancien logiciel (15.11.2026, bloc 54, `subgestion3/sg3_ecrans.js`, concaténé en dernier)** : 25 écrans du
  moteur (`SGMV.LISTE` : Membres, Tous les membres, Anciens membres, Temps de l'équipe, Planification RH, Suivi RH, Controlling, Contrats des projets, Facturation des
  projets, Suivi des factures, Clients, Indicateurs, Types de projets, les trois écrans de Tâches, Documents types et les sept autres écrans `tpl-*` de Bibliothèque,
  `config`) reçoivent le bandeau des listes par `sgTete` — monogramme, chapitre (« Administration · Équipe »…), titre et présentation repris du menu (`SG_DOM` : `t`,
  `d`, `grp`), chiffres simples lus dans la base (`CHIFFRES` : membres actuels / anciens / arrivées / départs de l'année ; tâches en cours / urgentes ; documents types).
  Le bandeau est posé AVANT la barre contextuelle (`#sg-mv`, inséré devant `#nx-sub`), hors de `#main` que le moteur vide et redessine : ordre de la page = bandeau,
  chiffres, barre d'outils, contenu ; il est retiré dès que l'écran n'est plus dans la liste (enveloppe de `go`, `DS.on`). Fonctions et données inchangées ; le contenu
  de ces écrans (colonnes, tableaux du moteur) reste à reprendre chapitre par chapitre. Pas dans cette étape : Estimations (`coplan`, liste et document ouvert à refaire
  ensemble), intervenants / soumissionnaires / liste d'adresses / calcul des coûts de la page du projet. Vérifié : bandeau sur les 25 écrans et sur aucun autre.
  **Lot 3, deuxième étape — présentation épurée de ces 25 écrans (même jour)** : tant que le bandeau est posé, `<html>` porte `data-vep` (`sg3_ecrans.js`) et les
  règles `html[data-vep]` (fin de `sg3.css`) leur donnent la présentation épurée du chapitre Heures : barre contextuelle et barres `.ph2` en texte (choix souligné en
  bleu nuit), contenu aligné sur le bandeau (24 px), colonnes `.col` sans cadre sous un filet noir de 2 px, tableaux `table.g` à titres gris sur filet noir et lignes
  fines, ligne choisie en jaune pâle. Les règles propres aux pages Heures (colonne des collaborateurs, tuiles du rapport) ne sont pas reprises. Vérifié : six écrans dans
  la charte, trois visuels à l'essai, balayage des 121 écrans. Copie d'avant : `subgestion3/_backup_20261115_*_avant_ecrans_epures/`.
  **Lot 3, troisième étape — domaines de l'ancien logiciel dans la page du projet (même jour)** : Intervenants, Soumissionnaires, Liste d'adresses et Calcul des coûts
  (`SGMV.DOMS`) reçoivent le bandeau du projet (numéro, domaine, désignation, maître de l'ouvrage) et des chiffres simples (intervenants et entreprises ;
  soumissionnaires), comme les autres modules de la page du projet : `domainView` enveloppé dans `sg3_ecrans.js`, seulement dans `nx-pdom` — le domaine du moteur est
  dessiné dessous dans `.sgmv-corps`, à la présentation épurée (`:is(html[data-vep] #main,.sgmv-corps)` dans `sg3.css`). Le chapitre Affaires et les Archives gardent
  l'écran d'origine. Vérifié sur 99TST (quatre domaines, les autres modules inchangés).
  **Lot 3, quatrième étape — Estimations à la présentation du devis (même jour, second bloc de `subgestion3/sg3_estimation.js`, styles `#sgee-css`, classes `sgee-*`,
  `window.SGEE`)** — **Liste** : page du projet ▸ Calcul des coûts (`ecDomain` remplacé) et liste de tous les projets (`VIEWS.coplan` sans estimation ouverte) = page des
  listes de l'app (`SGSV.outils.monter`, comme les devis et les contrôles des coûts) : bandeau jaune, chiffres (estimations, validées, coût d'investissement et coût de
  l'ouvrage de l'estimation de référence — la dernière validée, sinon la plus récente —, dernière modification ; tous les projets : nombre de projets), filtres (Toutes ·
  Mes estimations, statuts, recherche), tableau (Version, N°, Statut, Note, Coût d'investissement, Modifié, Par ; calcul du moteur gardé par contenu, `totaux`). Un clic
  ouvre l'estimation ; clic droit : ouvrir, modifier l'en-tête, dupliquer, supprimer (estimation supprimée : rétablir, supprimer définitivement) ; ⋯ : afficher les
  estimations supprimées, importer un calcul des coûts d'un autre projet, valeurs référentielles, copie, CSV. « Calcul des coûts » est donc retiré de `SGMV.DOMS`
  (`sg3_ecrans.js` : la liste a son propre bandeau). **Estimation ouverte** : `ecEditor` enveloppé (`habiller`), éléments du moteur déplacés tels quels (calcul, fenêtres
  et enregistrement inchangés) — bandeau au numéro du projet (« Estimation des coûts · statut », version, projet · maître de l'ouvrage · modifié le … ; « ‹ Estimations du
  projet » = page du projet ▸ Calcul des coûts, `ecOpen` enveloppé : le moteur passait à la page du projet un argument qu'elle ne lit pas), chiffres (Précision, Coût
  d'investissement, Coût de réalisation, Coût de l'ouvrage, TVA, Attribution CFC — verte « terminée », rouge avec le reste à attribuer), onglets = les sections du moteur
  (Grandeurs référentielles · Éléments · Aperçu · Chiffres-clés · Calcul des résultats, puis Documents ; menu de gauche masqué, ses éléments servent toujours), à droite
  « Paramètres ▾ » (Configuration…, Document : titre, date, précision, textes… = l'ancien bouton « Affichage… », Importer les présentations…) et le plein écran (Échap) ;
  barres des sections en texte, « Documents » / « Liste » devenu « Imprimer » (« Estimation des coûts (PDF) », sans les entrées pas encore livrées), « Affichage du
  tableau » libellé « Affichage » ; tableaux à titres gris sur filet noir, groupes principaux sur trame bleu nuit pâle, valeur référentielle saisie encadrée comme le
  montant saisi du devis, ligne choisie en jaune pâle. Pas fait : page « Paramètres » en onglet comme le devis (fenêtres du moteur gardées), couleurs du graphique de
  l'aperçu, fenêtre du document à la barre « Document PDF ». Vérifié sur 99TST hors de l'aperçu (liste du projet et de tous les projets, six onglets, menus, plein écran,
  retour), balayage des 119 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant : `subgestion3/_backup_20261115_1625_avant_estimations/`.
  **Lot 3, cinquième étape — tâches du bureau (même jour, `sg3_suivi.js`, `TACHESG`)** : les trois listes du menu Projets ▸ Tâches (`taches-urgent`, `taches-encours`,
  `taches-regle`) quittent l'écran du moteur (colonne des collaborateurs + grille) pour la page des listes de l'app (`monter`) : bandeau aux initiales du collaborateur,
  chiffres (Urgentes, En cours, En retard, Réglées, Projets), choix Urgent · En cours · Réglé (= les trois entrées du menu : un clic change d'écran), collaborateur
  (ceux qui sont liés à l'utilisateur, `ptStaffs` ; d'office le sien, comme les pastilles du menu ; choix gardé pour la séance, sans toucher à `ds_h_staff` de la
  Feuille d'heures), recherche, tableau (Projet, Tâche et première ligne de sa description, Entité, Priorité, Début, Délai ou Réglée le, Créée par ; tri commun des
  tableaux). Mêmes tâches que le moteur (`ptModuleRows` : responsable = le collaborateur, projets « En cours » seulement), même fenêtre au clic (`ptEditReduced`), clic
  droit : Ouvrir la tâche, Voir dans le projet (page du projet ▸ Tâches), Imprimer la tâche (`ptPrintTask`) ; ⋯ : copie et CSV (`ptExport`, colonnes `PT_MCOLS`). Ces
  trois écrans sont retirés de `SGMV.LISTE` (`sg3_ecrans.js`). DeltaSub.html seul garde l'écran d'origine. Vérifié hors de l'aperçu (99TST : 2 en cours, 1 urgente,
  réglées ; fenêtre, clic droit, changement de collaborateur, cinq visuels), balayage des 120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant :
  `subgestion3/_backup_20261115_1730_avant_taches_bureau/`.
  **Lot 3, sixième étape — membres de l'équipe (même jour, fin de `sg3_ecrans.js`, `EQUIPE`)** : Administration ▸ Équipe ▸ Membres, Tous les membres, Anciens membres
  (`collab-actuels`, `collab-tous`, `collab-anciens`) = page des listes de l'app (`monter`) à la place de la grille du moteur : bandeau, chiffres (membres actuels,
  anciens, arrivées et départs de l'année), choix Actuels · Tous · Anciens (= les trois entrées du menu, selon les droits ; absent si une seule liste est permise),
  recherche, tableau (initiales en pastille, membre et fonction, appartient à, téléphone, mobile, courriel, engagement, départ, heures bloquées jusqu'au ; anciens en
  gris dans « Tous » ; ordre du moteur `SORTORDER`). Un clic = fiche du membre (`nx-collab`) ; clic droit = les fonctions de la barre du moteur pour ce membre —
  Modifier (`editStaff`), Coût de revient (`staffRates`), Durée prévue (`staffTargets`), Vacances (`staffHolidays`), Disponibilité (`staffProjectTimes`), Verrouillage
  des heures (`staffFreeze`), Courriel (`mailList`), Supprimer (`delStaff`) ; « Nouveau membre » dans le bandeau ; ⋯ : courriel aux membres affichés, copie, CSV.
  Droits (`peutEq`) : fonctions d'écriture seulement avec « équipe : taux » du profil ET le droit de l'ancien logiciel (`staffNew`, `staffEdit`, `staffDelete`) ;
  collaborateur et chef de projet (équipe : liste) : membres actuels, fiche et courriel seulement. Pas repris : la sélection multiple de la grille (courriel et
  verrouillage des heures de plusieurs membres choisis à la fois — le courriel se fait sur la liste affichée, le verrouillage membre par membre). Ces trois écrans
  sont retirés de `SGMV.LISTE`. Vérifié hors de l'aperçu (trois listes, recherche, clic droit, fenêtre du coût de revient, fiche, profils collaborateur et chef de projet
  simulés avec leurs droits, cinq visuels), balayage des 120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant : `subgestion3/_backup_20261115_1745_avant_membres/`.
  **Lot 3, septième étape — écrans « à catégories » en onglets, listes de choix avec recherche, chiffres de la sélection (même jour, `sg3_ecrans.js`, `CATS`, `HAB`,
  `CHIFFRES` ; styles `.sgmv-ong`, `.sgmv-x`, `.sgmv-q`, `.sgmv-ch` de `sg3.css`)** : les écrans de l'ancien logiciel qui avaient une liste « Catégorie » (ou « Domaine »)
  à gauche — Suivi RH, Controlling, Contrats des projets, Facturation des projets, Suivi des factures, Indicateurs, Planification RH, Administration (`config`) — reçoivent
  des ONGLETS sous le bandeau, comme le devis, le contrôle des coûts et la soumission (jamais de menu d'étapes à gauche). La liste du moteur reste dessinée, masquée
  (`.sgmv-x`) : un onglet clique sa ligne (`onglets`), donc même mémoire du dernier choix (`ds_mg_<id>`), mêmes catégories permises, mêmes fonctions ; onglets sur deux
  lignes quand ils sont nombreux (Suivi RH : 10, Administration : 12). Écrans à liste de CHOIX : Temps de l'équipe (projets), Clients (maîtres de l'ouvrage), Types de
  projets (genres) gardent la liste à gauche, avec une recherche (`recherche`, lignes masquées à l'écran, sélection inchangée, gardée pendant la séance) ; Temps de l'équipe :
  choix du tableau « Activités · Phases · Collaborateurs » en texte à la place de la liste déroulante (`enTexte`), liste « Ouvrage » masquée quand le projet n'en a pas.
  **Chiffres du bandeau** (cinq colonnes, calculés avec les fonctions des tableaux du moteur, donc mêmes totaux ; gardés en mémoire jusqu'au prochain changement de la base :
  `memo`, `ver`) : Temps de l'équipe — projets en cours, heures prévues, heures saisies, solde (vert / rouge comme la colonne), facturable du projet choisi (`mghModels`) ;
  Suivi RH — membres actuels, heures saisies, durée prévue, solde, vacances saisies de l'année affichée (`mgcModel`) ; Clients — maîtres de l'ouvrage, projets, heures
  prévues, facturable, coût de revient du maître de l'ouvrage choisi (`mgmModel`) ; Types de projets — groupes, genres, projets classés, projets du genre ; Suivi des
  factures — planifiées, envoyées, rappels (montants à encaisser), payées, toutes (`fcRows`). Les chiffres suivent la sélection : tout est refait après chaque dessin du
  moteur (observateur de `#main`, sans effet hors de ces écrans ; `SGMV.habiller`). Écran bas (moins de 860 px) ou zone étroite : bandeau réduit à une bande et chiffres
  sur une seule ligne compacte, comme le devis. Rien n'est écrit dans la base. Vérifié hors de l'aperçu (base de test, 99TST) : chiffres égaux aux totaux des tableaux,
  tous les onglets des huit écrans, mémoire du dernier onglet, recherche, six visuels, zone étroite, balayage des 120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`.
  Copie d'avant : `subgestion3/_backup_20261115_1729_avant_onglets_categories/`.
  **Lot 3, huitième étape — Bibliothèque ▸ modèles d'impression (même jour, fin de `sg3_ecrans.js`, classe `sgbm`)** : Projets types, Profils d'équipe, Horaires types,
  Notes de frais types, Gestion types, Formats d'adresse, Étiquettes — les sept écrans à quatre colonnes de l'ancien logiciel (Groupe | Type de modèle | Modèle |
  aperçu) prennent la présentation de « Documents Substances » (mêmes classes `sgds-*`) : à gauche la liste des modèles du groupe choisi (groupes en choix de texte
  avec leur nombre de modèles, cadenas = lecture seule, « par défaut » ; recherche ; ↑ ↓ ; clic droit), à droite le bandeau du modèle (groupe, libellé, nom, type), ses
  actions — Éditer la page, Nouveau (copie), Modifier (libellé), Supprimer, Groupes ▾ (nouveau, par défaut, renommer, supprimer, et « Modifier la police dans tous les
  modèles du groupe », l'ancien bouton Fonctions) : les fenêtres du moteur (`tplOpenEditor`, `tplNewModel`, `tplEditModel`, `tplDelModel`, `tplNewGroup`,
  `tplSetDefaultGroup`, `tplRenameGroup`, `tplDelGroup`, `ch10bTplTools`) —, les chiffres (pages, format, éléments de la page, groupes, modèles du groupe), le choix
  de la page (Page de garde · 1ère page · Page suivante ; liste déroulante au-delà de 8 pages : 43 formats d'étiquettes) et l'aperçu en grand (`tplPageHTML`, à la
  largeur de la zone ; double-clic = éditer la page ; non inversé dans Studio nocturne). Même état que le moteur (`TP.g.sel`, `TP.m.sel`, `TP.p.sel`) : ses fenêtres
  agissent sur le modèle affiché ; groupe ouvert d'office = le groupe par défaut. Modifier = profil « bibliothèque : écriture » (administrateur compris), sinon
  « Voir la page » seulement ; groupe verrouillé : le moteur refuse et le dit, comme avant. Redessin sur place quand la base change (`refresh` sans `go`). Ces sept
  écrans sont retirés de `SGMV.LISTE` (ils ont leur bandeau) ; « Documents types » (`tpl-documents`) garde le bandeau et la présentation épurée. DeltaSub.html seul
  garde les quatre colonnes. Vérifié hors de l'aperçu : les sept écrans, recherche, groupes, pages, nouveau groupe par copie, libellé modifié, suppression (base du
  banc remise en état), profil en lecture seule, cinq visuels, balayage des 120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant :
  `subgestion3/_backup_20261115_1828_avant_bibliotheque_modeles/`.
  **Documents des modèles au graphisme des autres documents (29.11.2026, Paulo, Documents types · Projets types · Profils d'équipe · Horaires types · Notes de
  frais types entourés : « modifier les documents avec même graphisme que les autres »)** — Bibliothèque ▸ modèles d'impression (`sgbm`, `sg3_ecrans.js`) : un choix
  **« Document »** (d'office, en tête de la ligne des pages) montre le formulaire tel que l'app l'imprime — `SGIMP.tplApercu(md)` (`sg3_impressions.js`) : formulaire
  lu comme à l'impression (étape 3 du bloc 31 : textes fixes et champs dans l'ordre de lecture, une ligne de plusieurs cases en grille, tableaux à leur place,
  page de garde du formulaire en tête, traits / images / fonds jamais) mais sans données — chaque champ en repère « ‹ libellé › » gris (TextField au libellé
  donné, `x.lib` lu par `sgDsPdf`), chaque tableau en bande bleu nuit à son nom (`SGIMP_TAB_LIB`) et 3 lignes vides — puis PDF par `sgDsPdf` (papier, grille du
  pied, tableaux bleu nuit) dessiné par `SGDS.pages` (rendu des pages commun avec Documents Substances, cache par modèle et version) ; « Page de garde · 1ère page ·
  Page suivante » gardent la page brute pour l'éditeur (choix gardé pendant la séance, `VD`) ; double-clic = éditer la 1re page. **Étiquettes** : page brute seule
  (planches : la géométrie du formulaire compte). Une ligne de plusieurs cases (aperçu ET impression, `sgImpTplCols`) : la dernière case prend le reste sauf si les
  autres occupent déjà plus de 120 mm — toutes gardent alors leur largeur, réduites ensemble (une dernière case écrasée écrivait son texte lettre par lettre).
  **Documents types** (`tpl-documents`, liste du moteur inchangée) : à droite, sous les informations, Ouvrir / Télécharger / Imprimer et le document choisi en
  PDF — le même que Documents Substances (`sgdsProduire`) — au lieu de la page brute du modèle de l'ancien logiciel (cadres, noms de champs, logo d'un autre
  bureau). Vérifié dans un Chrome sans fenêtre : Projets types (arrêté de compte, bulletin de livraison), Formats d'adresse, Horaires types, Étiquettes (inchangé),
  Documents types, Documents Substances (163 documents, texte identique), impression réelle de la liste des intervenants de 99TST ; balayage des écrans,
  `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant : `subgestion3/_backup_20261129_2126_avant_bibliotheque_graphisme/`.
  **Lot 4 — écrans de Facturation : bandeau et chiffres seulement (15.11.2026, Paulo, à la question posée : « Oui, bandeau seul » ; `sg3_ecrans.js`, `TETES`, `COMPACT`,
  `chFx*`)** : ses écrans restent tels quels dans leur cadre ; le bandeau et les chiffres de l'app sont posés au-dessus (`#sg-mv`, classe `fx` : aligné à 16 px sur le
  contenu du cadre ; pas de présentation épurée `data-vep` pour le cadre). Écrans : Contrats d'honoraires, Calcul d'honoraires, Factures, Saisie de facture, Cockpit,
  Cockpit analytique, Sauvegarde Facturation — pas PV de chantier (mode chantier sur tablette), ni les registres d'Archives, ni le cadre posé dans la page du projet
  (`nx-pdom`). **Chiffres** calculés avec les définitions des cockpits de Facturation, lues dans le cadre (`fxK` : `ckFactOk`, `ckTTC`, `ckPayee`, `ckContratTTC`,
  `ckEnCours`, `ckBase`, `ckReste`) : Contrats — contrats en cours (sur le total), signés, envoyés non signés, honoraires en cours TTC, reste à facturer TTC (le chiffre
  du Cockpit) ; Factures — factures, facturé et encaissé de l'année en cours (honoraires TTC), ouvertes (nombre de factures non payées : le chiffre du Cockpit), échues
  (échéance passée, en rouge). **Formulaires** (bandeau réduit `compact`) : Saisie de facture — numéro de l'affaire en grand, numéro de la facture en titre, projet ·
  client · « facture pas encore enregistrée », chiffres du contrat choisi (`#f_contrat`) : contrat TTC, facturé à ce jour, encaissé, reste à facturer, factures ; Calcul
  d'honoraires — numéro de l'affaire, projet, client · nature · rémunération, état, version, factures, facturé, encaissé du contrat ouvert (`#ch_target`) : toujours
  les valeurs ENREGISTRÉES, jamais celles en cours de saisie (le formulaire les montre) ; nouvelle facture sans contrat, nouveau contrat : bandeau du menu, sans
  chiffres. Cockpits et sauvegarde : bandeau seul ; le titre « Substances Architectes — Cockpit » du cadre est masqué (`fx_theme.css` : `.ck-header-title`,
  `.ck2-head h2`), la ligne « calculé depuis … » et le choix de l'exercice restent. Le cadre change ses données sans passer par la base du moteur : le bandeau est
  relu toutes les 1,2 s tant qu'un de ses écrans est affiché (rien n'est redessiné sans changement). Finances verrouillées par le code d'accès : pas de chiffres.
  Rien n'est écrit. Vérifié hors de l'aperçu : chiffres égaux à ceux du Cockpit (reste à facturer, factures ouvertes, facturé de l'année), facture et contrat de 99TST,
  nouvelle facture puis choix d'un contrat, nouveau contrat, zone étroite, cinq visuels, 144 contrats et 379 factures inchangés.
  **Finances et Ressources humaines au même graphisme (15.11.2026, Paulo : « adopter le même graphisme pour la section finances et ressources humaines »)** — compris
  ainsi : les écrans et les documents de ces deux sections au graphisme du reste de l'app ; leurs pages propres à l'app (Rentabilité, Apports, Occupation, Contrats de
  travail, Heures dues, Bouclement, Coût de revient) l'avaient déjà, restaient les écrans repris de l'ancien logiciel (Controlling, Contrats des projets, Facturation
  des projets, Suivi des factures, Clients, Indicateurs, Types de projets ; Planification RH, Suivi RH ; aussi Temps de l'équipe). **Tableaux** (`sg3.css`,
  `html[data-vep]` ; lignes repérées par `marquer` de `sg3_ecrans.js`, attribut `data-sgm`) : plus de bandes grises — titre d'un bloc (ligne en gras dont seule la
  première cellule est remplie) en bleu nuit souligné, sous-totaux et totaux (`mgl1`, « Total … ») en gras sur trame bleu nuit pâle comme les pages Heures, groupes
  (`mgl2`) en gras sans fond, colonnes des trimestres à peine teintées, lignes d'espacement sans filet. **Graphiques** : `MG_COL` (12 couleurs de l'ancien logiciel)
  remplacé par le nuancier de la charte, celui du Cockpit de Facturation (`palette`, posée à chaque `go`) ; les écrans d'Archives gardent les couleurs d'origine.
  **Chiffres du bandeau** : Controlling — heures saisies, facturable, coût de revient, collaborateurs, projets de l'année affichée (mêmes filtres que `mgtEP`) ;
  Contrats des projets — contrats, validés, en traitement, montant validé (contrats du maître de l'ouvrage), sous-traitants (`projectcontract`) ; Facturation des
  projets — factures, facturé, encaissé, solde à encaisser de l'année affichée (ligne « Total » de `ch11bYear`). **Rapports** : « Rapports ▸ Afficher le rapport … »
  de Contrats des projets et de Facturation des projets (`ch11aReport` enveloppé dans `sg3_docs_heures.js`) au graphisme des documents — page de garde (période,
  année, jour de référence, contrat ; projet du contrat choisi), tableau bleu nuit, titre d'un projet en bleu nuit, sous-totaux en gras, dernier total sur bande ;
  plus de fenêtre de choix du modèle ; les entrées « … [Ancien document] » ne changent pas. Rapports `mgPrint` : titre d'un bloc reconnu comme à l'écran, lignes
  vides du moteur non imprimées. Vérifié hors de l'aperçu : chiffres égaux aux totaux des tableaux (Controlling, Facturation des
  projets), dix-sept rapports ouverts sans erreur (Planification RH comprise), couleurs d'origine dans Archives, cinq visuels, balayage des
  120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Pas fait : chiffres du bandeau d'Indicateurs et de Planification RH (définitions de l'ancien logiciel à ne pas
  réinventer). Copie d'avant : `subgestion3/_backup_20261115_1922_avant_bandeau_facturation_finances_rh/`.
  **Bouton « Imprimer » de Rentabilité des projets, Apports de projets et Occupation et effectif (15.11.2026, Paulo, à la question posée : « Oui, ajouter »)** — à côté
  de « Exporter (CSV) », dans le bandeau (`data-fn="imp"`, `sg3_plus.js`) ; même document que les autres : page de garde, tableau bleu nuit, fenêtre « Document PDF »
  (Format, Page de garde ; paysage d'office). **Rentabilité** (`SGDH.ouvrir`) : le tableau de la page — titre complet du projet (l'écran le coupe à 46 signes),
  honoraires HT, coût de revient, consommé, facturé HT, facturé, encaissé TTC, marge, alertes (une par ligne) —, consommé au-delà de 100 % et marge négative en rouge,
  ligne « Total » ; page de garde : projets (en cours, ou en cours et terminés), projets suivis, en alerte, totaux. **Apports** : par collaborateur (avec total), puis
  les projets apportés et les versements du collaborateur choisi ou de tous (`Dc.suite`, un tableau par page) ; page de garde : collaborateur, commission acquise,
  versé, solde, exigible. **Occupation** (`sgDocTableau` avec `titreTable` et `suite`) : les trois tableaux de la page tels qu'affichés — taux d'occupation de
  l'année, charge de travail du mois choisi, échéances RH — ; « Effectif » en gras, « Équivalents plein temps » sur bande. Les dialogues, les courbes et la colonne
  de boutons ne sont pas imprimés. `sgDocTableau` : `lireTable(tb, titre)` (plusieurs lignes de total : la dernière seule sur bande ; `<br>` → « · »), options
  `titreTable`, `suite [{table, titre}]`, `type`. **Largeurs des documents** (`octets` de `sg3_docs_heures.js`, même jour) : une colonne prend la largeur de son
  contenu le plus long tant que le tableau tient dans la page (les noms ne passent plus à la ligne quand il y a la place) ; la règle « neuf lignes sur dix », les
  titres abrégés et les colonnes resserrées ne s'appliquent que si la page est trop étroite ; la place en trop allait à la colonne de texte au contenu le plus long
  (plus à celle au titre le plus long) — remplacé le 26.11.2026 par une répartition sur toutes les colonnes (voir « Largeurs des colonnes des documents des heures »). Vérifié hors de l'aperçu : trois documents de 4 pages sur la base de test, totaux égaux à ceux de la page, un collaborateur
  choisi dans Apports, zone étroite, onze documents déjà faits rejoués (mêmes nombres de pages), balayage des 120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`.
  Copie d'avant : `subgestion3/_backup_20261115_1943_avant_imprimer_finances_rh/`.
  **« Imprimer » aussi sur Heures dues et vacances, Bouclement annuel et Coût de revient (15.11.2026, Paulo, à la question posée : « Oui, ajouter »)** — même bouton
  (`data-fn="imp"`, `sg3_plus.js`) et même document (`SGDH.ouvrir`), mêmes valeurs que la page. **Heures dues et vacances** (paysage) : par collaborateur (occupation,
  naissance, âge au 31.12, engagement, heures dues, vacances en jours et en heures, « Enregistré » en orange quand la valeur enregistrée diffère du calcul), puis
  « Heures dues par mois — <année> » (ligne « Total » du bureau) et « Jours fériés <année> (canton de Vaud) » ; page de garde : année, base (CCT), jours fériés,
  collaborateurs. **Bouclement annuel** (paysage) : les douze colonnes de la page, soldes négatifs en rouge, validation (« validé le … », « · modifié depuis »,
  « à valider ») et transfert ; page de garde : année (« en cours » signalé), validés, transférés, sort des heures sup. positives. **Coût de revient** (portrait) :
  paramètres du bureau en Poste · Valeur · Unité (charges sociales, frais généraux, temps de travail et marge, avec leurs totaux), puis « Collaborateurs actuels —
  données » et « Collaborateurs actuels — coût de revient ». Titres abrégés quand la page est trop étroite (`ABR` de `sg3_docs_heures.js` étendu aux titres RH :
  « H. dues », « Vac. (h) », « Occup. », « Taux interne », « Revient / h fact. »…). Vérifié hors de l'aperçu (base de test) : 4, 2 et 4 pages, balayage des
  120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`. Copie d'avant : `subgestion3/_backup_20261115_2002_avant_imprimer_rh/`.
  **Navigation et paramètres des pages = ceux du devis ouvert (15.11.2026, Paulo, deux captures — le devis général ouvert, et Administration ▸ Rentabilité des
  projets avec ses boutons encadrés dans le bandeau : « voici à quoi devrait ressembler la navigation et les paramètres pour toutes les fenêtres […] reprendre le
  principe de l'image 1 à appliquer sur toutes les pages de administration, heures, etc. »)** — ordre de toute page : bandeau jaune SANS bouton encadré (seul un
  bouton de retour « ‹ … » y reste, comme « ‹ Devis du projet ») ; UNE rangée de chiffres collée au bandeau, sans filet noir (au-delà de cinq chiffres, autant de
  colonnes, valeurs qui suivent la largeur : `--sgk`, `.sg-kn`) ; la ligne des onglets (onglets à gauche, choix d'affichage en texte à droite : année, période,
  collaborateur, recherche) ; la barre en texte (actions à gauche avec icône, « Fonctions ▾ » à droite : export CSV, copie du tableau…). Outils (`sg3.js`, après
  `sgTete`) : `sgPageNav({cle, onglets:[{t,arg,on,n,fn}], choix:[{lb,items}|{html}], gauche, droite})`, `sgKpi`, `sgKpis`, `sgOngBloc(k,cur,html)` (onglet sans `fn` :
  blocs montrés ou cachés sur place par l'action commune `sgong` de `nxPage`, choix gardé par poste sous `cle` ; attributs `data-sgv` / `data-sgs`), `sgMenuSous` ;
  `sgFnTable`, `sgChoixAn` (`sg3_plus.js`) ; styles `.sg-nav`, `.sg-nch`, `.sg-tbar`, `.sg-tb`, `.sg-tsep`, `.sg-tfin` (fin de `sg3.css`, mesures du devis).
  Pages réécrites : Rentabilité des projets (Projets en cours | En cours et terminés ; six chiffres en une rangée), Apports de projets (Par collaborateur | Projets
  apportés | Évolution | Versements, collaborateur à droite), Occupation et effectif (les trois tableaux en onglets, année à droite), Contrats de travail
  (Collaborateurs actuels | Avec les anciens), Heures dues et vacances (Heures dues et vacances | Jours fériés | Rappel de la CCT, année à droite), Bouclement annuel
  (sort des heures sup. positives et année à droite, à la place des boutons radio), Coût de revient (Collaborateurs | Paramètres), Situation des heures
  (regroupements en onglets, période à droite, projet dans la barre), Gestion des utilisateurs, Paramètres système, Préférences (action dans la barre), Réunir les
  registres, Données & sauvegarde (chiffres sans icônes dans l'en-tête ; Sauvegarder maintenant, Exporter, Importer ; Fonctions ▾ : dossier de sauvegarde, fichiers
  joints, Sauvegarde Facturation, Réunir les registres, outils), Contrôle des heures (« Par collaborateur | Par projet » sorti du bandeau en onglets, chiffres sans
  icônes), Mes projets et Liste des adresses (bandeau, chiffres, onglets, recherche à droite ; adresses : Imprimer ▾, Courriel …, Fonctions ▾).
  **Toutes les autres pages** : `sgBandeauVersBarre` (`sg3.js`, MutationObserver sur `#main`) DÉPLACE tels quels (attributs, gestionnaires, clics délégués gardés) les
  boutons encadrés restés dans un bandeau — et ceux de la ligne des filtres (`.sgsv-fil .dr`) et de la barre du planning (`.sgpl-bar`) — dans une barre en texte posée
  après les chiffres et la ligne des filtres (`SG_TB_SAUTE`) ; « ⋯ » devient « Fonctions ▾ » ; un bouton « ‹ … » reste ; chiffres remis juste sous le bandeau
  (permis) ; fenêtres et documents ouverts non touchés (devis, contrôle des coûts, soumission, contrat d'entreprise ouverts : vérifié). Concerne les listes
  (Descriptifs & devis, Contrôle des coûts, Estimations, Appels d'offres, Membres, Tâches), les modules de la page du projet (Séances, Notes, Tâches, Frais,
  Avancement, Factures, Devis général, Soumission, Contrats d'entreprise, Planning, PV MO, Permis), Bibliothèque (Documents Substances, modèles d'impression) et
  Contacts (Listes de diffusion, Catégories). La ligne des filtres des listes (`html .sgsv-fil`), la barre du planning et la ligne des demandes du permis ont le trait
  de la ligne des onglets (filet fin dessous, plus de filet noir dessus). Pas changés : Cockpit, vues d'ensemble et page du projet (`sgIntro`), Annuaire (proposition
  D), écrans de Facturation dans leur cadre (bandeau seul, choix du 15.11.2026), Archives ; boutons des lignes de tableau (Appliquer, Valider, Contrôler…) et des
  cartes à formulaire. ⚠ Nouvelle page : ne pas remettre de bouton encadré dans un bandeau (`sgPageNav` pour la navigation et la barre). Vérifié hors de l'aperçu :
  pages réécrites et 16 modules de 99TST (boutons déplacés : menus et fenêtres s'ouvrent), six visuels, balayage des 120 écrans, `nas/nettoyer.py`,
  `sonde_chrome.sh`. Copie d'avant : `subgestion3/_backup_20261115_2026_avant_navigation_pages/`, `SUBGestion3_backup_20261115_2026_avant_navigation_pages.html`.
  **Registre des décisions des PV MO (même soir, lot 5)** : « Imprimer le registre » (page du projet ▸ PV MO ▸ Décisions ; `pmRegistre` de `sg3_suivi.js`) ouvre le même
  document — page de garde (ouvrage, maître de l'ouvrage, période, nombre de décisions), tableau Date · PV · Phase · Décision, le texte de la décision sous son
  titre ; repli sur l'impression d'avant si le bloc 56 manque. Restent à l'ancienne impression (`sgImprimer`, papier des contrats) : le planning (tableau et diagramme)
  et le permis de construire (fiche à plusieurs rubriques) — le bloc 56 ne dessine ni image ni fiche.
  **Reste du lot 3** : panneau « Document » du Suivi des factures, « Documents types » (`tpl-documents`), page « Paramètres » de l'estimation en onglet. **Reste du
  lot 5** : impressions du planning et du permis de construire (encore `sgImprimer`), procès-verbal de séance (document du moteur) ; icônes ; navigation. ⚠ Simuler un profil dans un essai : remplacer `SG_ACC` entier
  (`{...SG_ACC, profil, droits: sgDroitsRole(profil)}`), changer `profil` seul laisse les droits de l'administrateur.
  **Lot 1, analyse des heures — cinq propositions (15.11.2026 : « faire 5 propositions d'adaptation de l'analyse des heures, ainsi que les 4
  modules dans la fenêtre … je souhaite pouvoir dès sélection d'une version l'intégrer dans Heures », « sous forme de modules »)** : maquette = script injecté dans une copie
  de l'app (`subgestion3/_backup_20261115_maquette_analyse_heures/` : `proposition_analyse_heures.js` et ses sources ; page `proposition_analyse_heures.html` de l'aperçu),
  données réelles lues dans la base, rien n'est écrit (écriture locale, sauvegarde automatique et « Français seulement » coupées dans cette page). 1 Modules au menu
  (les quatre fenêtres deviennent quatre modules du menu Heures + page d'entrée) ; 2 Dossier de l'affaire (une entrée, l'affaire s'ouvre comme un devis, modules en
  onglets) ; 3 Tout le bureau (l'affaire devient un critère ; ferait doublon avec Administration ▸ Contrôle des heures et Situation des heures) ; 4 File de contrôle et
  rapports (cartes « à contrôler », rapports tout faits) ; 5 Matrice (affaires × mois, contrôle du mois en calendrier, analyse en graphiques). Intégration de la proposition
  choisie : nouveau bloc `sg3_analyse_heures.js` (vraies écritures `TIMELOGSTATECODE` / `PROJECTCOSTSTATECODE` selon les règles de `sgcFenetre` et `ctlCostCheck`, statut
  Facturable / Facturé, double-clic pour modifier, rapports au papier des contrats), entrées du menu Heures et droits de `nx-controle`, retrait ou renvoi des quatre écrans
  `adm-ctl-*` / `adm-ana-*` d'Administration ; Archives ▸ Suivi & écarts inchangé.
  **Proposition 1 « Modules au menu » choisie par Paulo le 15.11.2026 (« Proposition 1 », « version 1 pour analyse des heures ») et intégrée le même jour** : paragraphe
  suivant.
- **Heures ▸ Analyse des heures et ses quatre modules (15.11.2026, bloc 55, `subgestion3/sg3_analyse_heures.js`, concaténé en dernier)** — Paulo : « faire 5 propositions
  d'adaptation de l'analyse des heures, ainsi que les 4 modules dans la fenêtre […] je souhaite pouvoir dès sélection d'une version l'intégrer dans Heures », « sous forme
  de modules » ; proposition 1 « Modules au menu » choisie sur maquette (`subgestion3/_backup_20261115_maquette_analyse_heures/`). Menu Heures (`SG_DOM`, clé `temps`), après
  le Journal des heures : **Analyse des heures** (`nx-ah` : bandeau `sgTete`, cinq chiffres de la période, les quatre modules en tuiles, affaires actives — un clic = contrôle
  de l'affaire —, période Mois · Année · 12 mois · Tout, état des affaires, recherche, CSV), **Contrôle des heures d'affaires** (`nx-ah-ctlh`), **Critères d'analyse des
  heures** (`nx-ah-anah`), **Contrôle des frais** (`nx-ah-ctlf`), **Critères d'analyse des frais** (`nx-ah-anaf`). Les quatre modules : colonne des affaires à gauche (état,
  recherche ; contrôle = « n à contrôler » sur toute l'affaire, analyse = heures ou montant de la période), page de l'affaire à droite (bandeau au numéro de l'affaire,
  chiffres, barre en texte, tableaux) ; paramètre de l'écran = l'affaire (`go('nx-ah-ctlh', id)`, rouverte au démarrage ; `majArg`) ; réglages par poste `sg3_ah` {mode, etat}.
  Contrôle des heures : semaine de l'affaire en grille collaborateurs × jours (clic sur une case = ses inscriptions), ‹ ›, « Dernière saisie », « À contrôler » (semaine
  précédente qui a des inscriptions à contrôler), inscriptions avec ✓ / ! par ligne (second clic = réinitialiser), cases (Maj + clic = plage) puis Approuver / Refuser /
  Réinitialiser, « Approuver » d'un collaborateur et « Approuver la semaine » après confirmation, Imprimer, CSV. Contrôle des frais : mois par mois, filtre par
  collaborateur, mêmes gestes ; **choix « Mois · Année »** devant ‹ › (16.11.2026, Paulo : « ajoute le tri par année ») — Année = toutes les notes de frais de l'année,
  ‹ › par année, « Dernière note » / « À contrôler » par année, « Approuver l'année », CSV `…_<année>` ; choix gardé par poste (`sg3_ah.fmo`). Entrée du menu, en-tête et bandeau « Analyse des heures » renommés **« Analyse des heures d’affaires »** (26.11.2026, Paulo : « analyse des heures affaires » ; `SG_DOM` de sg3.js, `KND.h.t` ; l'Analyse des frais garde son nom). Barre de la page d'entrée (sous les tuiles, sans module ou Contrôle ouvert) sans le choix Mois · Année · 12 mois · Tout ‹ › (même jour, Paulo : « supprimer » ; aussi l'Analyse des frais) : la période se choisit dans la liste Période des Critères. Tableau des inscriptions des critères (heures d'affaires et collaborateurs, catalogues `ahh` / `ahc`) : Standard = colonnes « Phase » (`phaseg`) et « Phase partielle » (`sphase`) au lieu d'une seule « Phase » (phase partielle, sinon phase ; gardée au catalogue sous « Phase ou phase partielle ») (26.11.2026, Paulo : « ajouter phase partiel »). **Liste = toutes les affaires « en cours » du périmètre, avec ou sans heures sur la période** (26.11.2026, Paulo : « charge toute les affaires » ; avant : seulement celles qui avaient des heures dans la période, cachée, du poste — 1 affaire en novembre 2026) : dernière saisie et ordre d'après toutes les heures, plus de période dans le bandeau (« n affaires « en cours » ») ; un double-clic sur une affaire sans heure dans la période choisie ouvre ses critères sur « Toutes les années » (`ouvrirAna`). Plus de choix de l'état des affaires sur cette page : uniquement les affaires « en cours » (même jour : menu « Affaires · En cours ▾ » remplacé d'abord par une liste « Statut des affaires », puis Paulo : « supprimer, afficher dans la liste uniquement les affaires en cours » ; `pageEntree` force `ST.etat` = 2 le temps du dessin, le choix d'état des pages pleines des modules n'est pas touché) ; la barre ne garde que la recherche et CSV — pour les heures, CSV à gauche et recherche à droite (même jour, Paulo : « inverser » ; frais : ordre d'origine). **Analyse des heures d'affaires sans la tuile « Contrôle des heures d'affaires »** (même jour, Paulo : « et supprimer » sur la tuile, puis « Retirer toute la tuile », « Seulement cette page ») : `KND.h.mods` = ['anah'], « ID|ctlh » n'ouvre plus de module sur cette page (la page pleine `nx-ah-ctlh` reste, renvois d'Administration et « ‹ Analyse de l'affaire » qui revient sans module) ; la tuile Critères n'a plus de chiffre en bas (« supprimer » sur « 6'423.5 h · 2026 ») ; texte du bandeau « Analyser les heures des affaires, critère par critère. » ; clic droit sur une affaire de la liste = « Ouvrir » seul (« supprimer » sur Copier la ligne / Copier le tableau : attribut `data-sans-copie` du tableau, lu par `sgCtxMenuDe` de sg3_plus.js). **Puis plus aucune tuile sur cette page** (même jour, Paulo : « supprimer les modules dans la pages. uniquement la liste et lorsque je double clique sur l'affaire, j'entre directement dans les critères d'analyse ») : bandeau, barre (CSV, recherche), liste des affaires « en cours » — **tuiles remises le 05.12.2026** (Paulo, page Analyse des frais à l'appui : « ajouter Critère et contrôle des heures dans analyse des heures d'affaires ») : « Modules » = Critères d'analyse des heures (heures de la période) et Contrôle des heures d'affaires (inscriptions à contrôler), `KND.h.mods` = ['anah','ctlh'], comme les notes de frais ; un clic choisit l'affaire (indication du titre mise à jour sur place), la tuile affiche le module dessous, le double-clic ouvre toujours les critères ; **Contrôle des heures d'affaires réservé à l'administrateur** (même jour, Paulo : « contrôle des heures uniquement visible pour admin ») : tuile, module ouvert sous les tuiles (paramètre « ID|ctlh » ignoré) et page pleine `nx-ah-ctlh` (`SG_VUE_DROIT['nx-ah-ctlh']=sgAdmin`, `modsDe(k)` de `sg3_analyse_heures.js`) ; le chef de projet garde les Critères d'analyse des heures ; un clic choisit la ligne (sans redessiner, `affsel`), un **double-clic** (ou « Ouvrir » du clic droit : attribut `data-dbl` de la ligne, `sg3_plus.js` envoie un dblclick) = `go('nx-ah', '<ID>|anah')` (`ouvrirAna`, entrée d'historique : la flèche ‹ de l'en-tête revient à la liste) ; critères ouverts : bandeau de l'affaire avec « ‹ Liste des affaires » à droite (`lista`, `retL`), chiffres de l'affaire, listes de critères, barre, inscriptions. **Liste « Facturé » des critères = une seule ligne « Non »** (même jour, Paulo : « supprimer tous et permettre d'activer uniquement non, lorsque non n'est pas activé tu affiches toutes les heures ») : activée = positions non facturées seulement, désactivée = toutes ; « Tous » et « Oui » retirés ; ligne toujours affichée, en gris s'il n'y a aucune position non facturée ; `ST.fd` ne vaut plus que null ou 0 (`listeOui`, `filtrer`, `filtreMoteur`). Vaut pour les trois pages (heures d'affaires, collaborateurs, frais : même liste). **Clic droit sur une position des critères** (inscriptions, notes de frais : même jour, Paulo : « ajouter à la fonction bouton de droite » sur les deux premières entrées de Fonctions) : « Modifier le statut « Facturable » … » et « Modifier le statut « Facturé » … » en tête (mêmes fenêtres `ctlFlag` que Fonctions), seules entrées du menu (copie retirée, même jour : « supprimer ») ; une position non cochée devient la seule choisie, une position cochée garde la sélection ; écouteur `contextmenu` de `dessiner`. Analyse des frais et Analyse des heures des collaborateurs inchangées. Sans module ouvert, plus de chiffres sous le bandeau (Heures saisies, À contrôler, Refusées, À facturer, Affaires ; même jour, Paulo : « supprimer ») ; avec un module ouvert, les chiffres de l'affaire restent. **Contrôle des heures collaborateurs** (dans Administration depuis le 03.12.2026, Paulo : « déplacer contrôle dans administration » — entrée après le Contrôle des heures, `dom:'temps'` : même visuel ; administrateur seulement depuis le 05.12.2026, comme tout le chapitre : le chef de projet n'agit sur les positions de ses collègues que par les Critères d'analyse (facturable, facturé, double-clic) ; bandeau « Administration » ; ex-« Heures ▸ … », ex-« Analyse des heures des collaborateurs », renommée le 27.11.2026 à la demande de Paulo : menu, en-tête, bandeau ; `nx-ahc` ; **double-clic sur un collaborateur de la liste = son module « Contrôle des heures »** ouvert sous les tuiles, sur sa dernière semaine saisie (27.11.2026, Paulo : « lorsque je double clique sur le nom du collaborateur ça ouvre contrôle des heures du collaborateur » ; `ouvrirCtlC` → `go('nx-ahc','<id>|ctlh')`, entrée d'historique : la flèche ‹ revient à la liste ; un clic choisit sans redessiner ; « Ouvrir » du clic droit = double-clic, `data-dbl`) ; **tuiles « Critères d'analyse des heures » et « Contrôle des heures » retirées de la page** le même jour (Paulo : « supprimer ») — page = bandeau, recherche, CSV, liste des collaborateurs ; les critères d'un collaborateur ne s'ouvrent plus que par le paramètre « <id>|anah ») ; **tri du contrôle des heures d'un collaborateur** (27.11.2026, Paulo, sur « ‹ Semaine 40 › » : « ajoute le tri comme pour analyse des heures, année, mois, affaire ») : listes « Période » (Toutes les années, Personnalisée…, puis années, **semaines** ou mois selon le choix du titre « années · semaines · mois » — « semaines » ajouté le même jour, Paulo : « ajouter semaine » ; une semaine choisie = contrôle jour par jour de cette semaine, ‹ › ; d'office la semaine, surlignée ; l'entrée « Semaine n » d'abord placée en tête de la liste a été retirée, « supprimer » — `listePer` option `sem`, choix du titre `ST.perLC`, état `ST.csem`, clé `w<lundi>`) au-dessus de la barre (une liste « Affaire », critère `pr`, `listeAffC`, ajoutée à côté puis retirée le même jour, Paulo : « supprimer » ; une affaire se choisit par sa ligne ou une case de la semaine) ; liste **« Contrôle »** à côté de « Période » (même jour, Paulo, sur « Dernière saisie · À contrôler · Approuver la semaine » de la barre : « ajouter au tri » ; `listeCtlC`) : Dernière saisie, À contrôler (ramènent au contrôle par semaine), Approuver la semaine / la période (ligne grisée quand rien n'est à contrôler) ; la barre ne garde que Présentation · Imprimer · CSV (« ‹ Semaine n › » retiré le même jour, « supprimer » : la semaine se choisit dans la liste « Période ») ; **affaire du bureau à part** (même jour, Paulo : « supprimer Substances de la liste des projets ; créer une liste de Substances avec les chapitres en lien avec Substances ») : le tableau des affaires (semaine ou période) ne contient plus l'affaire SUBSTANCES / SUB (« Affaire bureau / modèle », `burP`) ; dessous, tableau **« Substances »** par chapitre (groupe d'activités : Divers activité bureau, Admin, Absences justifiées…) puis activité, mêmes colonnes, total, Approuver par activité, un clic n'affiche que ses inscriptions (`tabC`, `tablesC`, clé de ligne `cleC` = ID de l'affaire ou « a<ID de l'activité> », `libC`) ; une période choisie : une ligne par affaire (inscriptions, dernière saisie, total, état, Approuver ; un clic sur l'affaire n'affiche que ses inscriptions, `colp` ; `periodeC`), « Approuver la période », inscriptions de la période  ; la période est celle de la page (`ST.per`, partagée avec l'Analyse des heures d'affaires)), même jour, Paulo : « ajoute ici analyse des heures collaborateurs » ; choix « même principe, par collaborateur », accès comme l'Analyse des heures d'affaires : `SG_VUE_DROIT['nx-ahc']`) : même page que l'Analyse des heures d'affaires avec la liste des collaborateurs qui ont des heures sur la période (affaires du périmètre ; Collaborateur, Statut, Dernière saisie ; recherche, CSV `csvc`) ; un clic choisit le collaborateur ; tuiles « Critères d'analyse des heures » (listes Affaire, Ouvrage, Phase, Phase partielle | Période, Facturé — `CRITC`, dimension `pr` triée par libellé) et « Contrôle des heures » (`corpsCtlhC` : sa semaine en grille affaires × jours, `semaineC`, approuver une affaire `apP`, mêmes gestes et règles que le contrôle d'affaire) ; bandeau = le collaborateur (initiales, au bureau depuis, dernière saisie, saisie bloquée) et ses chiffres. Code : sujet des modules `SK()` (affaire `ST.pid`, ou `c:<id>` = collaborateur `ST.sid`, lu par `base`), `SP()` (objet « projet » « Collaborateur : <nom> » pour les documents et rapports du moteur), catalogue `ahc` (inscriptions avec la colonne Affaire), page `centree` (`pageEntreeC`, `statsSt`, `MOD_C`, `tuileC`, `choisirC`, paramètre de l'écran « <id du collaborateur>|<module> ») ; critères et semaine remis à zéro en passant des affaires aux collaborateurs. Entrée du menu sur deux lignes (`.nx-it[data-go="nx-ahc"]` de sg3.css). Critères d'analyse : listes de critères (26.11.2026, Paulo : Groupe d'activités et Activité « supprimer les paramètres de tri » ; la période, Facturable / Facturé et « Afficher » « ajouter comme tri et supprimer en bas », « ajouter au critère de tri ») — heures : Ouvrage, Phase, Phase partielle, **Période**, Collaborateur, **Facturable**, **Facturé** (la liste **Afficher** — Détail, Phase… — a été retirée le même jour, Paulo : « supprimer tri » : le tableau est toujours le détail des positions, les regroupements restent dans Rapports ▸ Grouper) ; frais : Ouvrage, Groupe de frais, Genre de frais, Phase, Phase partielle, Période, Collaborateur, Facturable, Facturé, Afficher. Deux rangées (même jour, Paulo : « toujours en dessous de ouvrage » ; `CRIT[dom]` = [rangée 1, `CRIT2`]) : 1) l'affaire — heures : Ouvrage, Phase, Phase partielle (3 colonnes, `.sgah-crit.n3`), frais : Ouvrage, Groupe et Genre de frais, Phase, Phase partielle (`n5`) ; 2) toujours dessous, à partir d'Ouvrage : Période, Collaborateur, Facturé (Facturable et Facturé ont été un moment l'un sous l'autre, « déplacer », puis la liste **Facturable a été retirée** le même jour, Paulo : « supprimer facturable » — plus aucun filtre Facturable, `fa` toujours vide ; la colonne Fact. du tableau et le statut Facturable des Fonctions restent). Toutes les listes ont la même largeur, un tiers de la zone (même jour, Paulo : « la largeur des colonnes sera toujours identique à celle de Phase ») : grille de trois colonnes (`n3`), une liste par colonne, une rangée trop longue passe à la ligne (frais avec ouvrages : 3 + 2) ; deux colonnes sous 700 px. Les règles de largeur précédentes (`s2`, deux colonnes au plus, grille de cinq) ne servent plus. Liste Ouvrage seulement pour une affaire qui a des ouvrages (`subproject` de l'affaire, ou saisies avec un ouvrage), sinon masquée (même jour, Paulo : « afficher uniquement pour les projets qui comportent des ouvrages, sinon masqué »). Largeurs (même jour, Paulo : « largeur des éléments du dessus, au maximum deux éléments du dessous ») : les deux rangées sur la même grille de cinq colonnes (`n5`) ; une liste du dessus prend une colonne, les colonnes libres vont à Phase partielle puis à Phase, deux colonnes au plus (`.sgah-cl.s2`) — heures : Ouvrage 1, Phase 2, Phase partielle 2 (sans ouvrage : Phase 2, Phase partielle 2) ; frais : une colonne chacune (sans ouvrage : Phase partielle 2) ; sous 900 px, trois colonnes et plus de `s2`. Période (`listePer`) : « Toutes les années » en tête, puis « Personnalisée… » (« déplacer », même jour) (même jour, Paulo : « ajouter une option personnalisée de la période ») — un clic ouvre « Du / Au » (champs date, Appliquer ou Entrée, Annuler ou Échap ; une seule date = période ouverte ; dates inversées remises dans l'ordre), période `perso` (`ST.per.a|b`, libellé « du 01.03.2025 au 30.06.2025 », non gardée au rechargement : la page revient alors sur l'année), ligne cochée = la période choisie ; puis (« 12 derniers mois » retiré le même jour, « supprimer » — montré seulement si cette période est choisie dans la barre de la page d'entrée), puis les années ou les mois (« années · mois » du titre, `ST.perL`) qui ont des positions, un seul choix (même période que la page : bandeau, tuiles, liste des affaires) ; Facturable / Facturé (`listeOui`) : Tous · Oui · Non ; Afficher (`listeAff`) : Détail, Phase…, nombre de lignes du tableau. Plus de barre de période, Facturable / Facturé ni Afficher sous les listes : une seule barre, « Effacer les critères » à gauche, Présentation · Fonctions · Documents · Rapports à droite (aussi dans les pages pleines). Plus aucune valeur (heures, montant, nombre de lignes) à droite des lignes des listes (même jour, Paulo : « supprimer info ») ; choix vides masqués (même jour, Paulo : « afficher uniquement les données en lien avec l'affaire », précisé « masquer les choix vides ») — une ligne qui ne donnerait aucune position avec les autres critères n'est plus affichée (Oui / Non de Facturable et Facturé, années, phases, collaborateurs…), sauf si elle est cochée (alors en gris, pour la décocher) ; « Tous » et « Toutes les années » restent, période, Facturable / Facturé, **Liste « Prestations » avant Phase** (même jour, Paulo : « ajouter avant phase, les prestations : projet, maquette, images 3D, etc. ») : `DIM.pre` = trois prestations seulement, dans l'ordre Projet, Images 3D, Maquette (même jour, Paulo : « les prestations sont : projet, images 3D, maquette ») — d'après l'activité de l'inscription : « Maquette » → Maquette, « Image de synthèse » (image, 3D, rendu, visualisation) → Images 3D, toute autre activité → Projet (`PRESTA`) —, heures d'affaires (`CRIT.h` = Ouvrage, Prestations, Phase, Phase partielle) et collaborateurs (`CRITC` : Affaire, Ouvrage, Prestations, Phase, Phase partielle) ; pas pour les frais. Contrôlé sur une affaire : Projet, Images 3D (35 inscriptions « Image de synthèse »), Maquette (46).
  affichage Détail ou regroupé (phase — avec heures prévues `TIMEBUDGET` et écart —, phase partielle, activité, collaborateur, mois ; frais : genre, groupe…),
  Fonctions ▾ (statut Facturable, statut Facturé, commentaire : fenêtres du moteur `ctlFlag` sans transfert vers les factures de l'ancien logiciel, `ctlComment` ; copier ;
  CSV de TOUTES les positions, le tableau en montre 1'000 — depuis le 26.11.2026 au soir, Paulo : « supprimer », Fonctions = copier et CSV seulement, heures et frais ;
  statuts Facturable / Facturé au clic droit sur une position, commentaire dans la fenêtre de l'inscription) ; **« Fonctions ▾ » réservé à l'administrateur** (05.12.2026, Paulo, essai « Chef de projet » : « supprimer pour chef de projet » : `fonOk` de `sg3_analyse_heures.js`, critères des heures d'affaires, des collaborateurs et des frais) ; « Documents ▾ » renommé **« Imprimer ▾ »** (même jour, « renommer imprimer » ; icône d'impression, mêmes documents) ; **« Rapports ▾ » (Grouper, Composer le rapport) aussi réservé à l'administrateur** (même jour, essai « Chef de projet » : « supprimer ») — chef de projet : Présentation · Imprimer ; **« Imprimer » sans menu** (même jour, Paulo : « pas de menu déroulant, lorsque je clique imprimer, affiche établir document d'analyse ») : un clic = le document d'analyse de toutes les positions affichées (grisé sans position) ; « Document des positions choisies » et les deux documents des collaborateurs ne sont plus proposés, pour aucun profil, Documents ▾ (`ctlPrint`, `ctlStaffReport`), Rapports ▾ (`ctlReport`, `ctlSummary`) ; double-clic = modifier
  (`hsEdit`, `editCost`). Documents : colonnes de la fenêtre d'analyse du moteur (+ Remboursable pour les frais), Oui / Non à la place des signes ✔ ✕ (absents de la police
  des documents), colonnes vides retirées ; depuis le même soir, ces documents sont redessinés au graphisme du devis général et s'ouvrent dans la fenêtre « Document PDF » (bloc 56, plus bas).
  **Écritures** (`etat(dom, rows, v)`, un seul `DS.commit`, enregistrements relus juste avant, redessin sur place) : `TIMELOGSTATECODE` / `PROJECTCOSTSTATECODE` 0 saisi,
  1 refusé, 3 approuvé ; jamais hors du périmètre ; **règle ajoutée** (depuis le 10.12.2026 aussi dans `sgcFenetre`, le Contrôle des heures, la feuille d'heures et le serveur) : une inscription en période bloquée
  (« saisie bloquée jusqu'au … » du collaborateur, règle de `hsFrozen`) n'est ni approuvée, ni refusée, ni réinitialisée ici (étiquette « bloquée », boutons grisés, comptée
  à part des inscriptions à contrôler). **Droits** = ceux du Controlling (`SG_VUE_DROIT`, `sg3_plus.js`) : jamais le profil collaborateur ; heures (ou notes de frais) « de
  ses projets » au moins ; périmètre = `sgProjetsVisibles()` sauf « toutes les heures » / « tous les frais » et l'administrateur ; contrôle et modification seulement avec le
  droit d'origine (`ctlCan` : `projectTime`, `projectCosts`), sinon lecture seule. Règle par position depuis le 10.12.2026 = celle du serveur
  (`sgControleVoir`, `sgControlePerim`, `sgControlePeut`, `sgControleLigne` de `sg3_plus.js`) : contrôle permis, puis « toutes les heures » / « tous les frais »
  ou affaire du périmètre, positions des collègues comprises ; position sans affaire (vacances) réservée à « toutes » ; contenu (double-clic) d'un collègue : projet
  modifiable en plus (`ecritContenu`) ; l'administrateur n'est jamais en lecture seule. Coût de revient et document d'analyse des collaborateurs seulement si `sgTauxVisibles()`.
  Chapitre Heures : pas protégé par le code d'accès. Pas de colonne Honoraires ni de « tout approuver jusqu'au … » (questions sans réponse le 15.11.2026).
  **Administration** : les quatre entrées `adm-ctl-heures`, `adm-ana-heures`, `adm-ctl-frais`, `adm-ana-frais` (et leurs écrans de `sg3_controle.js`) sont retirées ; `go`
  renvoie ces identifiants vers les modules (reprise de session, historique) ; Administration garde le Contrôle des heures (`nx-controle`) et la Situation des heures ;
  Archives ▸ Suivi & écarts et Controlling inchangés. Styles `.sg-admctl*` retirés de `sg3.css` ; la clé `sg3_adm_ctl` reste sans emploi. Styles `<style id="sgah-css">`, classes
  `sgah-*`, débogage `window.SGAH`. Vérifié le 15.11.2026 hors de l'aperçu (base de test) : écritures relues dans la base, période bloquée, profils simulés (administrateur,
  chef de projet, collaborateur), lecture seule, fenêtres et documents du moteur (PDF), CSV, tri commun, clic droit, six visuels, fenêtre étroite, version servie
  (`nas/nettoyer.py`). Fait par un chantier parallèle dans une copie privée des sources, puis intégré fichier par fichier et revérifié dans le banc de la session
  (menu, renvoi des anciens identifiants, cinq pages sur 99TST, approuver puis réinitialiser une inscription relue dans la base, profils simulés, balayage des
  120 écrans, `nas/nettoyer.py`, `sonde_chrome.sh`). Pas vérifié : mode bureau (NAS, session par mot de passe, conflits), vrais comptes chef de projet et collaborateur,
  copie dans le presse-papier. **Code d'accès : ces modules ne sont PAS protégés (décision de Paulo, 15.11.2026, à la question posée : « Non, laisser »)** — ils
  restent comme le reste du chapitre Heures. Questions posées le même jour, sans réponse : garder la règle de la période bloquée (étendue partout
  le 10.12.2026, à confirmer) ; chef de projet : ses projets seulement ; fenêtre des
  documents à la barre « Document PDF » ; mise en page du document d'analyse (colonnes de même largeur : 68 pages pour 1'025 inscriptions) ; colonne Honoraires et
  « tout approuver jusqu'au … » ; transfert en facturation depuis le statut « Facturé » (retiré). Copie d'avant : `subgestion3/_backup_20261115_1700_avant_analyse_heures/`,
  `SUBGestion3_backup_20261115_1700_avant_analyse_heures.html`.
- **Documents des heures et des frais au graphisme du devis général et du contrôle des coûts (15.11.2026, bloc 56, `subgestion3/sg3_docs_heures.js`, concaténé en dernier)** —
  Paulo : « pour tous les documents des heures, etc. recréer le design des documents de contrôle du coût et devis général, même graphisme pour tous les documents de
  l'app du chapitre heures ». Tous les documents du chapitre Heures passent par deux fonctions du moteur, enveloppées ici : `ctlPrint` (« Rapport d'heures », « Rapport de
  frais » : Contrôle des heures d'affaires ▸ Imprimer, Contrôle des frais ▸ Imprimer, Critères d'analyse ▸ Documents) et `ctlDocHTML` (« Journal des heures » et ses cinq
  tris, « Rapport des frais », « Récapitulatif des heures / des frais » de Grouper, « Rapport heures - facturation - coût de revient »). Mêmes données et mêmes totaux ;
  le document est dessiné comme les listes du contrôle des coûts (`sgDsPdf`, `livretDG`, style « nuit ») : **page de garde** éditoriale (numéro du projet, titre du
  document, ouvrage, maître de l'ouvrage, période et filtre, regroupement, totaux — un par ligne ; `rubriques`), **tableau « Bleu nuit »** de la marge à la barre du
  numéro de page (titres des colonnes en blanc sur bande bleu nuit, titre d'un groupe en bleu nuit souligné, sous-total en gras, total sur bande bleu nuit, filets gris,
  texte jamais coupé : il passe à la ligne ; montants en noir), papier des contrats ; et il s'ouvre dans la **fenêtre des documents** (`SGDE.vue`, barre « Document PDF » :
  pages, Imprimer, Télécharger, Fermer ; volet Réglages : Format Paysage | Portrait, Page de garde ; « Choix gardés sur ce poste », par document : `localStorage`
  `sg3_docs_heures` ; d'office paysage au-delà de 6 colonnes, portrait sinon). `octets(Dc)` : `Dc` = {cle, titre, p, meta [[libellé, valeur]], cols [{t, r}], rows
  [{c, g}], hier, droite, sous, format} ; `g` = '' ligne, 'g' titre de groupe, '1' sous-ligne, 's' sous-total, 't' total, 'x' commentaire sous sa ligne (gris italique).
  **Mise en page** : largeur de chaque colonne d'après son titre et son contenu (colonne de texte d'un long tableau : la largeur qui suffit à neuf lignes sur dix) ;
  page trop étroite : les nombres gardent leur largeur, les colonnes de texte les plus longues sont ramenées à une même largeur, les titres plus larges que leur colonne
  sont abrégés (`ABR` : « Hon. prévus », « Frais collab. »…) ; colonnes vides retirées ; une colonne de nombres suivie d'un texte en est séparée par une gouttière ;
  documents de `ctlDocHTML` : nombres rangés à droite avec leur unité (`droite`), le libellé d'un sous-total s'étend sur les colonnes de texte ; pages : jamais de titre
  de groupe seul en bas, ni de sous-total, de total ou de commentaire séparé de sa ligne (`paginer`).
  **Liste des positions** (`composer`) : l'écran a jusqu'à 14 colonnes (17 pour les frais) — telle quelle, 193 pages pour les inscriptions de 99TST ; le document est
  composé comme une position du devis : une ligne par inscription (date, horaire début–fin, personne, activité « groupe › activité », ouvrage, phase « phase › phase
  partielle », statut, facturable, facturé, durée) et son commentaire dessous en gris italique sur toute la largeur (frais : date, collaborateur, genre de frais « groupe ›
  genre », n° de pièce, ouvrage, phase, statut, facturable, facturé, remboursable, quantité, unité, montant, monnaie, désignation dessous) : 117 pages, 12 inscriptions
  par page ; ligne « Total » ajoutée (durée ou montant).
  **Hors du chapitre Heures** (`sgDocTableau(o)`, appelé par `sg3_plus.js`, repli sur `sgImprimer`) : tableau de bord du projet ▸ Heures ▸ Imprimer, Administration ▸
  Situation des heures ▸ Imprimer, rapport des heures d'un collaborateur sur un projet — le tableau affiché (`table.nx-tbl`) est repris tel quel : titres, lignes, totaux
  (`tr.tot` ou « Total… »), sous-lignes (`tr.sub` : la ligne parente en gras), colonnes de boutons écartées.
  **Rapports des écrans d'Administration** (même soir, `mgPrint` enveloppé, `mgTable`, `CHAMPS`) : « Rapports ▸ Afficher le rapport … » de Temps de l'équipe, Suivi RH,
  Controlling, Clients, Types de projets, Indicateurs et Planification RH — le tableau de l'écran (modèle du moteur `M` : mêmes nombres `num(rJ)`, `M.full` s'il existe)
  au même graphisme : titre d'un bloc en bleu nuit, lignes en gras du moteur en gras ('b'), sous-lignes, « Total <nom> » en sous-total, dernier total (ou « Total » /
  « Total CHF ») sur bande bleu nuit, soldes en vert / rouge comme à l'écran (`cc`, `mgColor`), champs du rapport (année, période, filtre, maître de l'ouvrage,
  collaborateur…) sur la page de garde ; Temps de l'équipe : les trois tableaux du rapport d'origine (activités, phases, collaborateurs) l'un après l'autre (`Dc.suite` :
  un tableau par page, chacun avec ses colonnes) ; titre vide (Indicateurs) : celui de l'onglet ; tableau trop large (18 colonnes du Suivi RH) : colonnes de nombres
  resserrées. Modèle d'une autre forme : rapport d'avant (bloc 31). Contrats des projets et Facturation des projets : rapports repris le même soir par
  l'enveloppe de `ch11aReport` (voir « Finances et Ressources humaines au même graphisme »).
  **Pas changés (décision de Paulo, 15.11.2026, à la question posée : « Non, laisser »)** : les écrans d'Archives (Suivi & écarts, Controlling, Rapports de temps, Notes de frais…) gardent leurs documents — l'enveloppe ne s'applique pas quand
  l'écran ouvert est rangé dans Archives (`archives()`) ; DeltaSub.html seul : documents d'origine. `sg3_coco_docs.js` exporte ses outils de mise en page
  (`SGCD.outils` : mesure, etaler, paginer). Rien n'est écrit dans la base. Débogage : `window.SGDH`.
  Vérifié le 15.11.2026 hors de l'aperçu (99TST) : les sept documents depuis leurs boutons (2 à 117 pages, 3,3 s pour le plus long), paysage et portrait, page de garde
  décochée et choix retrouvé à la réouverture, trois impressions des autres écrans, neuf rapports d'Administration, écran d'Archives inchangé, balayage des 120 écrans, `nas/nettoyer.py`,
  `sonde_chrome.sh`. Pas vérifié : mode bureau (NAS), impression sur papier, visuels à l'essai (fenêtre commune, déjà vérifiée pour les autres documents). Copie d'avant :
  `subgestion3/_backup_20261115_1749_avant_documents_heures/`, `SUBGestion3_backup_20261115_1749_avant_documents_heures.html`.
  **Retouches du 26.11.2026 (Paulo, rapport d'heures de 99TST annoté)** : 1) « aligner date à info » — dans tous les documents de ce bloc, le tableau commence à la
  colonne « +41 … / info@ » du pied (x 125.72, `X0T` = `DG_X0T + DG_CFC`) et finit toujours sur la barre du numéro de page (largeurs `DG_WL` / `DG_WP` − `DG_CFC`),
  comme les listes sans CFC du contrôle des coûts ; l'en-tête reste à la marge ; le rapport d'heures de 99TST passe de 117 à 132 pages (colonnes plus étroites, textes
  à la ligne) ; 2) colonne « Personne » du rapport d'heures renommée « Collaborateur » (comme le rapport de frais) ; colonne « Phase » séparée en « Phase » et « Phase partielle » (même jour, « ajoute la colonne phase partiel » ; avant : « phase › phase partielle » dans une seule colonne ; aussi le rapport de frais) ; commentaire d'une inscription (désignation d'une note de frais) précédé de « > » (même jour, « ajoute > devant le commentaire ») ; rubriques « Positions » et « Regroupement » retirées de la page de garde des rapports d'heures et de frais (même jour, « supprimer ») ; colonnes « Statut » et « Horaire » retirées du rapport d'heures (même jour, « supprimer cette colonne dans le rapport », « supprimer la colonne horaire » ; le rapport de frais garde son statut) ; 3) Réglages ▸ Affichage ▸ **« Grouper par
  collaborateur »** (rapport d'heures et rapport de frais, `parCollaborateur`, réglage `parCol` du poste) — un groupe par collaborateur (titre bleu nuit souligné),
  ses positions dans leur ordre, « Total <nom> » en gras, total général sur bande ; colonne Collaborateur retirée ; collaborateurs du plus d'heures (ou de frais) au
  moins, « (sans collaborateur) » à la fin ; « Regroupement : Par collaborateur (n) » sur la page de garde (retiré le même jour) ; non coché par défaut. Les réglages du volet lisent le
  choix enregistré au clic (`regDe`), plus une valeur gardée à l'ouverture. Vérifié : 99TST heures (8 collaborateurs, somme = 3'942 h), frais (10'506.94 CHF).
  Copie d'avant : `subgestion3/_backup_20261126_avant_date_info/`.
  **Puis (même jour, Paulo : « mieux identifier le nom du collaborateur et créer un espace entre le total et collaborateur suivant. le collaborateur suivant avec un saut
  de page »)** : plus de rangée de titre dans le tableau ; chaque collaborateur commence sur une NOUVELLE PAGE, son nom en titre au-dessus de la bande sur chacune de ses
  pages (`pg.entete` {lib, nom, sous} de `contenuLivret`, sg3_docsub.js : « COLLABORATEUR » Regular 7 gris, nom Bold 12 bleu nuit, puis son total — « 932.00 h » — ou
  « suite » en Light 9 gris ; tableau descendu d'une rangée, `pg.dy`, une rangée de moins par page) ; « Total <nom> » en gras à la fin de ses positions ; à la fin, page
  « Récapitulatif · Par collaborateur » (un collaborateur par ligne avec son total, total général sur bande). Saut de page = `r.saut` de la première rangée d'un groupe
  (pagesDe : un segment paginé par groupe). 99TST : 125 pages. Copie d'avant : `subgestion3/_backup_20261126_avant_saut_collaborateur/`.
  **Présentation refusée le même jour, cinq variantes essayées dans le volet du document (1 Bandeau jaune, 2 Bande bleu nuit, 3 Comme le devis général, 4 Chapitres,
  5 Fiche ; code dans `subgestion3/_backup_20261126_avant_variante4/`) — choix de Paulo : « garde la variante 4 et crée le récapitulatif des heures collaborateur comme
  variante 5 »** (`parCollaborateur`) : d'abord le RÉCAPITULATIF PAR COLLABORATEUR (`Dc.avant`, tableau propre : Collaborateur · Période · Part du total · Heures / Montant — colonne Inscriptions / Notes de frais et chiffre « Inscriptions » retirés le même jour, « supprimer » —, total général sur bande ; au-dessus « Récapitulatif par collaborateur » en gras 18 bleu nuit et deux chiffres — période puis heures, aux
  deux premiers tiers de la largeur (`nc:3` ; « Collaborateurs » retiré le même jour), chacun sous son propre trait (filet coupé entre les chiffres, même jour) —, `pg.entete.forme` 'fiche'), puis un CHAPITRE PAR COLLABORATEUR, chacun sur une nouvelle page : au-dessus du tableau « n | NOM »
  en capitales grasses entre deux filets noirs, puis « heures · période » (nombre d'inscriptions retiré le même jour) (`forme` 'chap', « (SUITE) » sur ses pages suivantes), ses positions, « Total
  <nom> » en gras à la fin ; plus de total général en fin de document (il est dans le récapitulatif). Case « Grouper par collaborateur » seule dans le volet (plus de
  choix de présentation ni de case « Nouvelle page »). 99TST : 132 pages (récapitulatif page 2). Copie d'avant : `subgestion3/_backup_20261126_avant_variante4/`.
  **Retouches du 26.11.2026 au soir (annotations de Paulo sur le rapport de 99TST)** : colonne « Activité » du rapport d'heures renommée **« Prestation »**
  (« remplacer activité par prestation », puis « elle est censée montrer projet, maquette, image 3D ») : la colonne montre la PRESTATION, Projet, Images 3D ou
  Maquette, selon la règle de la liste « Prestations » des critères (`SGAH.presta` = `prestaL` de sg3_analyse_heures.js, d'après l'activité ; toute autre activité,
  DT et Secrétariat compris, = Projet ; avant : « groupe › activité ») ; aussi dans `COLS.h` (documents, copie et CSV). Tableau des inscriptions de l'Analyse des
  heures : d'abord la même colonne (« remplacer par prestation », catalogue `ahh` clé `act`), puis, le même soir, Paulo y a choisi « Activité » (clé `activ`) et a
  demandé « supprimer les éléments non sélectionnés » dans la fenêtre « Présentation personnalisée » : catalogues `ahh` et `ahc` réduits à ses douze colonnes (Date,
  Horaire, Collaborateur, Durée, Commentaire, Activité, Phase, Phase partielle, Ouvrage, Facturable, Facturé, État) — Initiales, Vacances, Groupe d'activité,
  Prestation, Phase partielle sinon phase et Facturé le retirés ; Standard avec « Activité » ; la feuille d'heures et le Journal des heures gardent « Activité » ; ligne sous le nom d'un chapitre de collaborateur = **période puis heures** (« inverser » : « Du 05.01.2026 au 03.11.2026 · 344.50 h »,
  « Du » en capitale en début de ligne), aussi pour le rapport de frais. Copie d'avant : `subgestion3/_backup_20261126_2031_avant_prestation/`.
  **« Activité » de nouveau (27.11.2026, Paulo, sur la colonne « Prestation » du rapport d'heures d'une affaire : « remplacer par activité »)** : colonne **« Activité »**
  = l'activité seule (Projet, Image de synthèse, Maquette, DT, Secrétariat…), son groupe seulement s'il n'y a pas d'activité — `COLS.h` clé `a` (documents, copie,
  CSV) et `composer` de sg3_docs_heures.js ; « Tri par prestation avec sous-total » redevient **« Tri par activité avec sous-total »** (même clé `pre`, choix gardés ;
  groupes dans l'ordre des activités de l'affaire, `SORTORDER`, `actOrd`). La liste « Prestations » des critères ne change pas. Copie d'avant :
  `subgestion3/_backup_20261127_avant_colonne_activite/`.
  **Options de « Composer le rapport » dans le volet Réglages du rapport d'heures (même soir, Paulo : « ajouter ses options dans l'image 2 »)** : groupe « Tri »
  (`TRI_L`, `PER_L`, choix gardés sur ce poste : `sg3_docs_heures` {tri, per}) — Tri selon affichage, Tri par prestation (ex-« par activité »), par collaborateur ou par
  phase partielle avec sous-total (`sousTotaux` : titre du groupe en bleu nuit, lignes, « Total … » ; la colonne du tri est retirée ; prestation dans l'ordre Projet,
  Images 3D, Maquette, phase partielle dans l'ordre SIA), Récapitulatif par collaborateur avec, en retrait, Totaux par mois / trimestre / semestre / année (grisés hors
  récapitulatif ; `recapitulatif` = calcul de `ctlJournal` du moteur : Durée, Montant `tlFee`, Frais des collaborateurs `tlCost` seulement si `sgTauxVisibles()`).
  Avec « Grouper par collaborateur », le tri s'applique dans chaque chapitre (« Tri par collaborateur » alors grisé) ; avec le récapitulatif, « Grouper » est grisé.
  Chaque position garde son inscription (`_r`) et la fenêtre la liste des inscriptions (`Dc.view`). Le rapport de frais n'a pas ces options.
  **Puis (même soir, Paulo : « déplacer sous Grouper … et renommer grouper collaborateur par récapitulatif par collaborateur »)** : « Grouper par collaborateur »
  s'appelle **« Récapitulatif par collaborateur »** (groupe Affichage) et les « Totaux par mois / trimestre / semestre / année » sont dessous, en retrait (grisés
  sans le récapitulatif ; aucun coché d'office) ; un seul récapitulatif : l'option « Récapitulatif par collaborateur » de « Tri » et le document récapitulatif seul
  (Durée, Montant, Frais des collaborateurs) sont retirés. Les totaux cochés s'appliquent au tableau récapitulatif en tête du document (`PERIODES`, `per` de
  `parCollaborateur`) : pour chaque collaborateur, son nom en titre, une ligne par période (Période, Part du total, Heures), son total ; sans total coché, une ligne
  par collaborateur comme avant ; les chapitres suivent. Aussi pour le rapport de frais (le récapitulatif y existe). Ancien choix « recap » gardé sur un poste = tri
  selon affichage. Copie d'avant : `subgestion3/_backup_20261126_2108_avant_recap_fusion/`.
  Un total par période coché (mois, trimestre, semestre ou année) : plus de colonne « Période » dans ce tableau, chaque ligne nomme sa période (même soir, Paulo :
  « supprimer la colonne période lorsque totaux par mois est activé », puis pour trimestre, semestre et année) ; récapitulatif simple : la colonne reste.
  **Largeurs des colonnes des documents des heures (même soir, Paulo, rapport d'une affaire : « mieux répartir les colonnes »)** : quand le tableau tient dans la page, la
  place en trop est RÉPARTIE sur les colonnes au prorata de leur largeur (avant : toute à la colonne de texte au contenu le plus long, d'où un grand vide) ; une colonne
  de texte au contenu très long (« Appel et comparaisons des offres, propositions d'adjudication ») est limitée à deux parts égales de la place des textes (à partir de
  trois colonnes de texte), ses textes plus longs passent à la ligne ; avec des commentaires, la 1re colonne (Date) garde sa largeur. Tableau trop large pour la page :
  règle inchangée. Cette affaire, toute la période, regroupé par collaborateur : 109 → 136 pages (libellés de la phase 41 sur deux lignes).

- **Tableaux : présentation des colonnes, plus de tri par les titres, même visuel (15.11.2026, bloc 57, `subgestion3/sg3_tableaux.js`, concaténé en dernier)** — Paulo,
  sur la Liste des affaires : « produire le même graphisme que le reste et ajouter la possibilité d'imprimer la liste avec le même graphisme », puis « lorsqu'il s'agit
  d'un tableau supprimer la possibilité de réorganiser par ordre alphabétique ou tout autre tri directement sur le tableau. ajoute l'option présentation et intègre
  les colonnes liées au tableau, comme pour les autres tableaux devis, etc. […] regarde dans l'app delta project et créer les colonnes pour chaque tableau de l'app,
  applique à toute l'app comme dans devis et contrôle des coûts », « ainsi que le visuel des tableaux identique pour toute l'app, graphiquement ».
  **Fait le 15.11.2026 (premier lot)** : 1) **plus de tri par les titres** dans toute l'app hors Archives — listes du moteur (`grid` enveloppé : `noSort` forcé,
  l'ordre par défaut de l'écran `o.sort` appliqué aux lignes avant le dessin ; `o._sgtabNS`), tableaux de l'app (tri commun de la fin de `sg3_plus.js` retiré),
  listes des contrats et des factures de Facturation dans leur cadre (`fx_theme.css` : titres inertes, flèches masquées, ordre par défaut) ; 2) **même visuel**
  (celui du devis et du contrôle des coûts) : titres gris en gras 11 px sur filet noir de 2 px, lignes à filet fin, survol jaune très pâle, ligne choisie jaune pâle
  sans trait bleu nuit — règles de spécificité nulle `:where(html:not([data-sgarch])) table.g …` et `… .nx-tbl …` dans `sg3.css` (un tableau qui a son
  propre style le garde ; les visuels à l'essai gardent leurs règles), listes de Facturation dans `fx_theme.css` ; 3) **menu « Présentation ▾ »** d'un tableau, le
  même que les listes du contrôle des coûts : Standard · présentations enregistrées · « Personnalisée (non enregistrée) » · Personnalisé … (fenêtre des colonnes
  du moteur, `ccAffichage` option `liste`, avec `liste.note` depuis ce jour dans `DeltaSub.html` — v1 et v2 reconstruites) · Enregistrer la présentation … · Gérer
  les présentations …. Catalogue de colonnes par tableau (`sgtabDef(cle,{titre,std,cat:{k:{t,l,cat,f,v,r,c,nw,w,nd}}})`) : colonnes de l'écran, champs des
  données reprises de l'ancien logiciel (même modèle de données, libellés de ses fiches repris par le moteur) et colonnes calculées par l'app. Présentations
  enregistrées : collection propre **`sgpresentation`** (ID = clé du tableau : {CLE, TITRE, PRES:[{nom, cols}], MODIFIE, PAR}), communes au bureau ; présentation
  choisie et colonnes « Personnalisée » par poste (`localStorage` `sg3_tab`). Serveur du NAS : `sgpresentation` dans `SG_T_LIBRES` (tout profil peut enregistrer
  une présentation) — **actif après redémarrage du conteneur** ; avant, sur le NAS, seul l'administrateur peut enregistrer (le choix et « Personnalisé » marchent
  pour tous). Impression et CSV de la liste affichée avec les colonnes de la présentation (`sgtabImprimer` → `SGDH.ouvrir`, `sgtabCsv`). 4) Écrans d'**Archives**
  inchangés : attribut `data-sgarch` sur `<html>` de la coquille et du cadre Facturation (`sgtabMarque`, enveloppes de `go` et `fxEnsure`).
  **Premier tableau : Affaires ▸ Liste des affaires** (`VIEWS['affd-gestion']`, `sg3_plus.js`) au graphisme des listes : bandeau, chiffres (Affaires hors
  archivées, En cours, En attente, Affaires actives, Heures ces 30 jours), onglets des statuts avec leur nombre (Toutes · En cours · En attente · Configuration ·
  Terminées · Archivées ; « Archivée » du filtre d'origine ne montrait rien), choix Type Toutes · Externes · Internes à droite, barre en texte (Nouveau projet,
  Éditer le projet, Supprimer — droit `projectDefinition` de l'ancien logiciel, grisés sans —, Présentation ▾, Imprimer ; recherche et Fonctions ▾ à droite) ;
  tableau des colonnes de la présentation (catalogue `affaires` : 39 colonnes — Affaire, Suivi, Délais, Adresses, Caractéristiques ; Standard = Numéro, Projet,
  Maître d'ouvrage, Statut, Catégorie, Phase actuelle, Dernière saisie, Heures 30 j, Activité ; Début et Fin passés dans le catalogue), ordre du numéro décroissant
  comme avant ; fiche de l'affaire à droite inchangée (clic = fiche, double-clic = éditer, ⌥↑ ⌥↓, clic droit : fiche, éditer, page du projet, tableau de bord,
  supprimer, copie). Bandeau fixe, la liste et la fiche défilent chacune (`.sg-aglp`, `.sg-agl`). Choix par poste : `sg3_agl_etat`, `sg3_agl_type`, `sg3_agl_q`.
  Imprimer = la liste affichée au graphisme des documents (page de garde : statut, type, recherche, nombre, présentation ; paysage au-delà de 6 colonnes).
  ⚠ Classe `nx-row` = ligne de liste en `display:flex` : ne pas la mettre sur un `<tr>` (sinon `style="display:table-row"`).
  **Lot 2 (même soir, Paulo : « Oui, continuer »)** : Projets ▸ Mes projets (catalogue `mesprojets` = colonnes des affaires + « Mes heures (30 j) » ; barre
  Présentation ▾, Imprimer, Fonctions ▾), Projets ▸ Liste des projets (`nx-listeprojets` refaite au graphisme des listes : bandeau, chiffres, onglets des
  catégories avec leur nombre, états à droite ; catalogue `projets`), Contacts ▸ Liste des adresses (catalogue `adresses` = colonnes de la liste d'adresses de
  l'ancien logiciel reproduites par le moteur, `ACOL`, + Nom, Type, Adresse, Catégories ; ses présentations d'origine proposées d'office : « Coordonnées »
  (= son « Standard »), « Adresse », « Communication », « Adresse + Communication », « Tous » — `D.pres`, noms réservés ; Imprimer ▾ ▸ « Liste affichée (PDF) »
  en tête, les impressions du moteur gardées ; CSV = colonnes de la présentation), Équipe ▸ Membres (catalogue `membres` : collaborateur et sa personne, sans
  adresse privée, n° AVS ni date de naissance ; vacances et remarque seulement pour l'administrateur ou le droit « équipe : taux » — `c.ok`), Projets ▸ Tâches
  (catalogues `taches` et `tachesreg` = colonnes de la liste des tâches de l'ancien logiciel, `PTC`, + Projet, Tâche). Outils ajoutés au bloc 57 :
  `sgtabMoteur(colonne du moteur, catégorie)`, `sgtabCtxProjets()`, présentations d'origine (`pres`), colonnes permises (`ok`), titre d'en-tête propre (`th`).
  **Lot 3 (même soir)** : listes des modules du projet et leurs listes « tous les projets » — Descriptifs & devis (`devis`/`devisg`), Contrôle des coûts
  (`coco`/`cocog` : + coût probable, état du coût en couleur `c.cl`), Estimations (`estim`/`estimg` : + coûts d'investissement, de réalisation, de l'ouvrage),
  Soumissions (`soum`/`soumg` : CFC, lot, forme, stade, statut, entreprises, proposée, offre nette), Contrats d'entreprise (`contratsent` : + dates, HT, TVA,
  nombre d'avenants, retenue, remarque), Frais du projet (`frais` : tous les champs d'une écriture de frais, ligne « Total » sous le montant — `c.sum`,
  `sgtabTableau(…, tot)`, `sgtabImprimer(…, {total})`). Champs des en-têtes de documents de l'ancien logiciel (version, n°, statut, note, TVA séparée,
  subdivisions, supprimé, modification) : `sgtabColsDoc(o)`. Pages montées par `SGSV.outils.monter` : `sgtabBoutons(btn)` (Présentation ▾ et Imprimer dans le
  bandeau, déplacés dans la barre en texte), `sgtabActionListe(cle,I,a,t,imp)`, `sgtabTableau(cle,lignes,ctx,tr,cls,tot)`, `sgtabCopie(box)`. Icônes des
  cellules à 14 px (le cadenas d'une soumission ouverte s'affichait en très grand). Catalogues définis à la première ouverture (`catDevis`, `catCoco`…) :
  `SGTAB` n'existe pas encore quand ces fichiers sont lus.
  **Lot 4 (même soir)** : Finances ▸ Rentabilité des projets (`renta` : colonnes de `sgRenta` — heures, heures facturables, honoraires HT / TTC, coût de
  revient, consommé, honoraires − coût, facturé HT / TTC / %, encaissé, marge et marge %, alertes, projet ; ligne « Total » ; Imprimer avec les colonnes choisies),
  page du projet ▸ Factures (`facturesaff` / `facturesaffc` = avec la colonne Contrat quand l'affaire a plusieurs contrats ou des factures hors contrat, comme
  avant ; + payée le, statut, note de frais, n° d'affaire ; Ouvrir / Modifier restent en dernière colonne ; boutons Présentation et Imprimer dans le titre
  « Factures »), Heures ▸ Analyse des heures (tableaux des inscriptions et des notes de frais des modules Contrôle et Critères d'analyse : `ahh`, `ahf` = champs
  d'une inscription d'heures / d'une note de frais de l'ancien logiciel — horaire, groupe d'activité, phase partielle, ouvrage, vacances, facturé le, n° de pièce,
  prix unitaire, TVA, remboursé… ; la case à cocher et les boutons Approuver / Refuser restent autour des colonnes ; total sur toutes les inscriptions, pas
  seulement les 1'000 affichées — `o.totLignes` ; bouton « Présentation ▾ » dans les trois barres). Outil : `sgtabTableauX(cle,lignes,ctx,{tr,cls,attr,avant,
  apres,tot,totLignes})` (colonnes fixes avant / après les colonnes choisies).
  Puis : Ressources humaines ▸ Heures dues et vacances (`cct` : taux d'occupation et date de naissance restent des champs de saisie, 12 colonnes de mois au
  choix ; « Appliquer » reste en dernière colonne ; bouton Présentation sur l'onglet des collaborateurs), Bouclement annuel (`bcl` : Validation et Transfert
  restent à droite), Contrats de travail (`ctr` : + nom, entrée, fin, catégorie CCT, salaire mensuel / annuel, nombre de salaires, nombre de documents ;
  Documents et boutons Contrat / Avenant / Fin / Décompte restent à droite ; Imprimer ajouté), Réglages ▸ Gestion des utilisateurs (`comptes` : champs d'un
  compte de l'ancien logiciel sans le mot de passe — initiales, courriel, téléphone, titre, fonction, langue, dernière connexion, poste ; `sgVueFenetre`
  accepte `o.barre` et `o.fns`). Les impressions déjà faites de ces pages RH (heures dues avec les mois et les jours fériés, bouclement) sont gardées.
  **Lot 5 (même soir)** : écrans repris de l'ancien logiciel — présentation AUTOMATIQUE sur toute grille du moteur (`grid` enveloppé, section 5 du bloc 57)
  dessinée dans un écran de `SGMV.LISTE` (Temps de l'équipe, Suivi RH, Controlling, Contrats et Facturation des projets, Suivi des factures, Clients,
  Indicateurs, Types de projets, Planification RH, Documents types et modèles de Bibliothèque, Configuration ▸ Administration), dans un domaine de la page du
  projet (`.sgmv-corps` : Intervenants, Soumissionnaires, Liste d'adresses…) ou dans les Listes de diffusion et Catégories : colonnes = celles que le moteur
  reproduit de l'ancien logiciel (Standard = toutes, dans leur ordre), « Présentation ▾ » ajouté à la barre du panneau (`.ph2`), sinon à la barre de l'écran
  (`#tools`, Documents types) ; copie et CSV du moteur suivent les colonnes affichées (`o.cols` remplacé, colonnes d'origine gardées dans `o._sgtab0`, tableau
  marqué `_sgtab`). Clé `g:<écran>:<empreinte des titres>`. Pas pour : Archives, fenêtres, tableaux de moins de 3 colonnes, tableaux aux cellules colorées une à une
  (planification : `r.bg`). Le Controlling garde aussi ses présentations d'origine (Fonctions ▸ « Présentation : temps… »).
  **Lot 6 (même soir)** : listes de Facturation dans leur cadre — Contrats d'honoraires (`fx:contrats`) et Liste des factures (`fx:factures`), SANS modifier
  Facturation.html (l'app seule reste inchangée) : enveloppes de `renderContratsTable` / `renderFacturesList` du cadre (`sgtabFxBrancher`, appelé par
  `sgtabMarque` après `go` et `fxEnsure`) ; colonnes = celles de la liste (titres de l'en-tête ; la colonne des boutons reste la dernière). « Standard » = la liste
  telle que Facturation la dessine, y compris ses colonnes masquées d'office selon la largeur (règles `nth-child` de Facturation.html) ; présentation choisie =
  exactement ses colonnes, dans son ordre (classe `sgtab-pres` : les règles de largeur ne s'appliquent plus, `fx_theme.css`). Boutons « Présentation ▾ » et
  « Imprimer » (liste affichée à l'écran, au graphisme des documents) ajoutés à côté de « + Nouveau contrat » / « + Nouvelle facture » ; menu placé sous le bouton
  malgré le cadre (position décalée de celle du cadre). Les offres et contrats de la page du projet (même liste posée, `EMB`) suivent la même présentation.
  **Lot 7 (16.11.2026)** : Ressources humaines ▸ Coût de revient (catalogue `coutrevient` : les sept champs de saisie restent des champs, colonnes calculées,
  « Appliquer » en dernière colonne ; Imprimer : les paramètres, puis les colonnes choisies en deux tableaux comme avant — données saisies (catégorie « Saisie »),
  coût de revient (« Calcul ») ; Standard = l'impression d'avant) et Finances ▸ Apports de projets (`appS` par collaborateur avec la ligne Total, `appA` projets
  apportés, `appV` versements avec la ligne Total, `appY` évolution par année ; colonne Collaborateur proposée seulement pour « Tous » (`ok`), comme avant ;
  « Présentation ▾ » agit sur le tableau de l'onglet affiché ; Versement / Modifier restent à droite et passent l'un sous l'autre si la place manque ; Imprimer =
  colonnes de la présentation de chaque tableau ; CSV inchangé, c'est un export complet). Lignes à champs de saisie centrées en hauteur
  (`.nx-tbl.sgtab-t tr:has(input.inp) td`, aussi Heures dues et vacances).
  **Lot 8 (16.11.2026, « Oui, continuer avec les tableaux croisés »)** : Ressources humaines ▸ Occupation et effectif — trois catalogues (`occT` taux d'occupation :
  12 colonnes de mois au choix, Moyenne, + initiales, fonction, contrat, durée du contrat, mois engagés, ETP de l'année, taux aujourd'hui ; `occC` charge de travail du
  mois : + initiales, heures facturables, part facturable, vacances, projets, non attribuées ; `occE` échéances RH : + délai, urgente, écran où la traiter ; « Ouvrir »
  reste à droite) ; « Présentation ▾ » agit sur le tableau de l'onglet affiché ; deux lignes de total gardées (« Effectif », « Équivalents plein temps » : option
  `totaux:[{lib,k}]` de `sgtabTableauX`, valeurs `c.tots[k](lignes,ctx)`, libellé dans la première colonne sans valeur) ; changement de taux (`sgocc-chg`, jaune pâle)
  et mois hors engagement (`sgocc-nul`) en classes. Administration ▸ Situation des heures — un catalogue par regroupement (`sitP`, `sitC`, `sitF`, `sitM`, `sitA` :
  + non facturables, part facturable, vacances, projets, jours, durée moyenne, première et dernière saisie, coût de revient et coût / heure si `sgTauxVisibles()` ;
  projet : numéro, désignation, maître d'ouvrage, statut, catégorie, phase actuelle, heures prévues, heures depuis le début, consommé ; collaborateur : initiales,
  fonction, actif, engagement, départ ; phase : projet, phase seule, phase partielle, terminée, heures prévues — TIMEBUDGET de la phase partielle, sinon de la phase
  sans phases partielles —, heures depuis le début, solde ; activité : projet, groupe, heures prévues, depuis le début, solde) et `sitX` pour Collaborateur × phase,
  dont les colonnes « Phases partielles » et « Phases » se déploient en une colonne par phase présente dans les heures (`sgSitCroise`) — colonnes de phases dans
  l'ordre SIA 102 (avant : du plus d'heures au moins d'heures). Code : `sgSitTableau`, `sgSitDef`, `sgSitGroupes`, `sgSitCtx` (sg3_plus.js, avant
  `VIEWS['nx-situation']`) ; `sgSituationHtml` reste pour le tableau de bord du projet et le rapport d'un collaborateur. Standard = tableaux d'avant (comparés cellule
  par cellule au banc d'essai : identiques, sauf l'ordre des colonnes de phases). Impression, copie et CSV lisent les tableaux affichés (`sgDocTableau`) ; page de garde
  de la Situation des heures : présentation. Copie d'avant : `subgestion3/_backup_20261116_0601_avant_tableaux_croises/`.
  **Tous les tableaux de l'app hors Archives ont désormais « Présentation ▾ »** ; sources des colonnes : données reprises (`extraction_deltaproject/schema.txt`),
  manuel, fichiers de titres, colonnes déjà reproduites par le moteur — pas de désassemblage (voir la mémoire « conformité à la licence »). Le manuel ne liste
  pas les colonnes de chaque tableau (texte extractible : ~80 pages, le reste en images). Copies d'avant : `subgestion3/_backup_20261115_2225_avant_tableaux/`,
  `SUBGestion3_backup_20261115_2225_avant_tableaux.html`, `DeltaSub_backup_20261115_2229_avant_tableaux.html`.
- **Chapitre « Proposition » et carte des projets (21.11.2026, bloc 58, `subgestion3/sg3_proposition.js`, concaténé en dernier)** — Paulo, après les cinq maquettes de
  carte du 20.11.2026 (`subgestion3/_backup_20261120_maquette_carte/proposition_carte.js` ; sa page de l'aperçu a été retirée le 21.11.2026) : « je valide la proposition 1, mais
  en attendant ne pas l'intégrer dans le cockpit, enregistre cette proposition dans un nouvel onglet Proposition, pour que je puisse travailler dedans avant de
  l'appliquer à l'app ». Chapitre `proposition` de `SG_DOM` (juste avant Archives ; icône `carte` ajoutée à `NXI` dans sg3.js ; visuel Mac : vert `--v-vert`) =
  propositions validées, gardées là tant qu'elles ne sont pas reportées dans l'app ; **administrateur seulement** (`sgVueOk` : `nxDomVue(v)==='proposition'` refusé aux
  autres profils, chapitre absent de leur menu). Écran `nx-carte` « Carte des projets » = proposition 1 « Carte et panneau » : bandeau `sgTete` et cinq chiffres
  (projets sur la carte, sans position, actifs ces 30 jours, heures ces 30 jours, prochaine échéance du planning), puis la zone telle qu'elle irait dans le Cockpit —
  fond « Encre » dessiné à partir des couches de swisstopo (paragraphe suivant), projets visibles hors internes, « En cours » (états 1 à 3)
  ou « Tous » (`sg3_carte_filtre`), épingles colorées par avancement (`sgPhaseActuelle` : faisabilité, étude, enquête, appel d'offres, réalisation, expertise, en
  attente, terminé ; couleurs secondaires de la charte), regroupées quand elles sont proches (chiffre, un clic agrandit) ; glisser, molette, + / −, flèches du clavier ;
  un clic sur un projet = résumé à droite (heures saisies / prévues, ces 30 jours, dernière saisie, prochaine échéance, permis `SGPC.etat`, facturé si
  `sgMontantsVisibles` ; planning `sgplanning` projet et chantier, heures par phase, équipe ; Page du projet, Tableau de bord, « Ouvrir la fenêtre » à onglets Vue
  d'ensemble · Planning · Heures · Équipe · Facturation, Échap). Position : parcelle de Faisabilité (`sgfaisa`), adresse du projet du contrat (padr, ploc), adresse
  d'affaire (CONTACT1_ID), adresse écrite dans la désignation, localité — géocodées par `sgFzChercherAdresse` (geo.admin.ch, comme Faisabilité), cache du poste
  `sg3_carte_geo` (adresse trouvée gardée ; introuvable redemandée après 7 jours ; erreur de réseau rien gardé) ; 99TST (commune fictive) : position fictive à
  Lausanne ; la liste des projets sans position sous la carte est retirée le 21.11.2026 (capture annotée : « supprimer ») : leur nombre reste dans les chiffres.
  **Bureau** (même jour, Paulo : « indiquer la position du bureau sur la carte ») : adresse de l'annuaire (`sgBureauAdresse`, celle des documents : Rue de la
  Gare 12, 1096 Cully) cherchée comme celle d'un projet (`placerBureau`, même cache) ; carré noir à cœur jaune nommé « Bureau » (`posBureau`), au-dessus des
  épingles et des groupes mais transparent aux clics, décalé juste à côté quand un projet ou un groupe occupe la même place (un projet a l'adresse du bureau :
  sinon le chiffre du groupe était caché) ; compris dans la vue d'ensemble ; nom et adresse au survol ; « Bureau » dans la légende. Rien n'est écrit dans la base ; redessin sur place (`refresh`) quand heures,
  plannings, permis ou adresses changent. **Le Cockpit (`nx-home`) n'est PAS touché** : pour l'y poser le jour où Paulo le demande, `SGCARTE.zone(el)`
  (`sgCarteZone`). Styles `#sgcarte-css`, classes `sgcarte-*`, débogage `window.SGCARTE`. Copie d'avant : `subgestion3/_backup_20261121_0856_avant_chapitre_proposition/`,
  `SUBGestion3_backup_20261121_0856_avant_chapitre_proposition.html`.
  **Fond « Encre » retenu (même jour ; Paulo, affiche de Barcelone à l'appui : « propose-moi 5 variantes de carte, plus graphiques […] le but c'est de ne pas
  reproduire une carte standard, mais graphique », puis, parmi les cinq fonds essayés en onglets : « la version encre 2 que je trouve la plus intéressante. change la
  trame du lac en bleu et enregistre le projet dans proposition, on travaillera plus tard sur le projet de carte »)** : plan à l'encre sur papier #FAF8F2
  (`dessinerEncre`) — routes swissTLM3D en noir ; vue de ville (12 m par pixel au plus) : bâtiments VECTOR25 en gris ; vue large : routes principales VECTOR200 hors de
  Suisse (`horsSuisse` : masque = relief de la carte de base légère, coupé net à la frontière — swissTLM3D s'arrête à la frontière, VECTOR25 et swissALTI3D débordent
  par carrés de 1 km, les couches de limites `swissboundaries3d-*-flaeche.fill` ne sont que des contours) ; eau = lacs VECTOR25 + eaux VECTOR200 en vue large (`eaux` ;
  seules celles-ci couvrent la partie française du Léman), hachurée en bleu encre #1F5FA8 (`BLEU_LAC` ; le bleu de la charte #3F4193 tirait sur le violet sur le lac,
  essais du 21.11.2026) ; épingles cerclées de noir, groupes en blanc cassé ; plus de cartouche (« SUBSTANCES ARCHITECTES », nombre de projets et coordonnées du
  centre, à la manière de l'affiche : retiré le même jour, capture annotée de Paulo : « supprimer »). Couches WMS (CORS ouvert) chargées en `crossOrigin` et recolorées sur un canevas
  (`teinte` : la transparence d'une couche sert de masque) ; densité plafonnée à 1,5 ; environ 1 s par vue ; attribution « © swisstopo, OFEV ». Les quatre autres fonds
  (1 Ardoise, 3 Trame, 4 Taches urbaines, 5 Relief) et la carte grise / photo aérienne du premier jet sont retirés (leur code : commit ebc2462 et
  `subgestion3/_backup_20261121_1114_avant_choix_encre/`) : plus d'onglets de fond ni de bouton « Photo aérienne » ; les clés du poste `sg3_carte_style` et
  `sg3_carte_fond` sont effacées au chargement. **La carte reste à retravailler avec Paulo, plus tard** ; toujours pas dans le Cockpit. Copies d'avant :
  `subgestion3/_backup_20261121_0951_avant_fonds_graphiques/`, `subgestion3/_backup_20261121_1114_avant_choix_encre/`,
  `SUBGestion3_backup_20261121_1114_avant_choix_encre.html`, `subgestion3/_backup_20261121_1153_avant_sans_cartouche/`,
  `subgestion3/_backup_20261121_1211_avant_sans_liste/`.
- **Compte « Concepteur » et chapitre Proposition (04.12.2026, Paulo : « créer un compte concepteur où apparaîtra Proposition ; ce sera le compte affiché
  dans Claude pour la programmation de l'app » ; remplace la règle du 03.12.2026 « Proposition visible seulement dans les aperçus de Claude »)** : profil
  `concepteur` dans `SG_PROFILS` (`sg3_plus.js`) = droits de l'administrateur (`sgAdmin()` vrai) + chapitre Proposition, que lui seul voit (`sgConcepteur()`,
  en tête de `sgVueOk` : refusé même à l'administrateur). Dans les aperçus de travail de Claude (`SG_APERCU_CLAUDE` : page en http sur localhost / 127.0.0.1,
  ports 7796–7799, 7801–7803 de `.claude/launch.json` — nouveau port d'aperçu : l'ajouter), l'app s'ouvre d'office en Concepteur : pied du menu « CO ·
  Concepteur » (enveloppe de `nxFoot` ; les données restent celles de l'utilisateur : « mes projets », feuille d'heures). Ailleurs : double-clic =
  administrateur, sans Proposition ; NAS et Tailscale = profil du compte connecté (mot de passe obligatoire depuis le 09.12.2026). Réglages ▸ Profils et accès : « Concepteur » proposé dans le profil de chaque compte, et dans « Tester
  l'app comme… ». Serveur du NAS (`serveur_deltasub.py`) : profil `concepteur` accepté, traité comme l'administrateur (aucun filtrage), renvoyé par
  `/api/session` — actif après redémarrage du conteneur. Cockpit : « Ouvrir en grand » de la carte des projets seulement si Proposition est permise.
- **Proposition ▸ Carte · variantes 1 à 10 (23.11.2026, bloc 60, `subgestion3/sg3_carte_variantes.js`, concaténé après `sg3_proposition.js`)** — Paulo, 18 images
  d'inspiration à l'appui (affiches de villes, plans noir et blanc, relevé bleu, diagrammes de flux, billets, affiche suisse, parcours à cercles rouges) : « 5
  propositions de carte et d'organisation de la fenêtre ; pouvoir sélectionner les projets et identifier les données, avec visuellement les chantiers en cours, les
  projets, région, densité des projets, type de projets ; propose-moi des données à traiter avec la carte », puis « trop bien, conserve toutes les propositions dans
  Proposition, les 5 variantes ». Écrans `nx-carte-v1` à `v5` (menu Proposition ▸ sous-menu « Carte · variantes », `SG_DOM` de sg3.js ; onglets 1 à 5 dans la page ;
  « En cours · Tous » par variante, `sessionStorage` `sgcv_f<n>`) ; administrateur seulement (chapitre Proposition) ; rien n'est écrit dans la base. **1 Atlas des
  régions** (plan au trait noir, eau ardoise, communes hachurées sous le lac — dessinées sur le canevas avant l'eau, `o.sous` — selon projets / heures / honoraires,
  commune choisie en noir, index numéroté par commune ou district, titre de la région et coordonnées en bas de la carte), **2 Relevé · densité** (bleu sur papier
  crème, carroyage de 0,25 à 50 km selon le zoom, graduations LV95, relevés qui filtrent la carte : année de la première heure, type, distance du bureau, communes ;
  depuis le soir du 23.11.2026, carte sur toute la largeur et relevés en quatre colonnes dessous — Paulo : « agrandir la carte jusqu'au bord et mettre les données en
  dessous » —, fiche d'un projet ou liste d'une case dans une carte flottante sur le plan, × ou Échap pour la fermer ; genres d'affaire
  en barres sous le Type — « ajouter graphique » —, un clic filtre la carte comme les autres relevés, un projet peut compter dans plusieurs genres ;
  communes cliquables comme la distance (24.11.2026, « afficher en cliquant comme pour distance du bureau » : `st.com`, comptées sur les projets qui passent les
  autres filtres, « Effacer les filtres ») ; communes selon l'affichage de la carte (même jour, « ajoute toutes les communes », puis « adapter selon affichage de la
  map ») : toutes les communes des projets visibles — filtres en cours, commune comprise, et cadrage actuel (`C.S`) —, sans limite, recalculées à chaque
  déplacement ou zoom (`surVue`) ; la commune choisie reste listée pour pouvoir la retirer ; **tous les relevés comptent les projets affichés sur la carte**
  (même jour, « adapter toutes les données aux projets affichés sur la carte ») : filtres en cours et cadrage actuel (`vus`), plus de relevés croisés (`sauf`
  retiré) ; années, types, genres (8 premiers, genre choisi compris) et tranches de distance restent listés à 0 ; ligne « Relevés des n projets affichés sur
  la carte (m hors du cadre) » au-dessus (`.sgcv-p2-rt`) ; un choix dans n'importe quel relevé (commune, distance, année, type, genre) cadre la carte sur les projets
  retenus (`C.vers`, marge de 90 px), le retrait d'un choix ou « Effacer les filtres » sur tous les projets affichés (`C.tout`) (même jour, « lorsque je
  clique sur [une commune] par exemple, zoomer sur la zone », puis pour la distance « zoome sur la carte lorsque je sélectionne ») ;
  ordre des relevés : Type (et genre), **Phase du projet**, Communes, Début du projet, Distance du bureau (même jour, communes puis début du projet « déplacer »
  avant la distance ; phase « ajouter au début », puis type « déplacer » devant la phase) ; grille de 5 colonnes, 3 sous 1300 px, 2 sous 1040 px ; relevé « Phase du projet » (`PHS`, `phaseDe`, `st.ph`) :
  phase actuelle (`sgPhaseActuelle`) reconnue d'abord par le nom de la phase partielle (les numéros de la base ne suivent pas toujours la SIA 102 : « 414 Mise en
  service »), puis son numéro, puis la phase — Faisabilité, Avant-projet, Projet, Enquête, Étude du projet (sans phase partielle), Appel d'offres, Projet
  d'exécution, Exécution, Mise en service, Réalisation (sans phase partielle), Expertise, Terminé, Sans phase ; lignes présentes dans les projets seulement,
  cliquable et zoom comme les autres relevés ; **carte déplacée dans la vue d’ensemble Affaires le 14.12.2026** (Paulo : « déplacer dans le module affaires » ; tout en haut de la page, repliée au départ ; administrateur et chef de projet seulement) ; auparavant **carte au Cockpit** (même jour, « ajoute la carte au cockpit » ; **repliée au départ depuis le 03.12.2026**, Paulo : « réduire l'affichage, afficher la carte dès validation » — une ligne « Carte des projets » avec « Afficher la carte » / « Ouvrir en grand » ; un clic monte la carte et ses relevés, « Masquer » la replie ; ouverte, elle le reste pendant la séance, `ckOuv` en mémoire ; repliée, rien n'est chargé) : la variante 2 entière (carte, relevés, filtres,
  zoom) tout en haut de l'accueil, avant « À traiter » (« déplacer la carte tout en haut du cockpit ») (`nx-home`, carte « Carte des projets » pleine largeur de la colonne, enveloppe de `render` et `leave` à la fin de
  `sg3_carte_variantes.js`, `MK.cur.cockpit`) — palette choisie dans Proposition (sans la rangée de choix), carte de 520 px, « En cours / Tous » dans le
  titre (même choix que la variante 2, `sgcv_f2`, recadre), « Ouvrir en grand » = Proposition ▸ Carte · variantes ▸ 2 ; vue gardée quand le Cockpit se
  redessine (`vue()` / `poser()` de P2) ; projets selon `sgProjetsVisibles` (tous les profils voient le Cockpit) ;
  plus de choix « Nombre / Heures » (même jour, « supprimer heures, afficher uniquement les données nombre dans la carte ») : cases et relevés toujours en nombre de
  projets (`st.mes` = 'n') ; barres des relevés : `padding:0` (la règle `.nx-card .b` du Cockpit leur donnait une marge intérieure et les écrasait à 0 px) ;
  en-tête de la carte = « [n / m PROJETS] [années] GRILLE x KM » (même jour : « Relevé des projets » retiré, « carroyage » remplacé par « grille ») ;
  carte flottante d'une case sans titre « Case 503 · 230 · 5 × 5 km » (même jour, « supprimer ») : « Zoomer sur la case » puis ses projets ; **« En cours / Tous » recadre la carte sur tous les projets de l'option**, projets isolés compris
  (moteur `Carte` : `MK.toutVoir` posé par le choix avant `refaire()`, lu à la création — `toutV` — puis remis à faux ; vaut pour les dix variantes) ;
  **couleurs de la charte à l'essai (24.11.2026, Paulo : « proposition de couleur basé sur la charte de substances »)** : rangée « Couleurs · proposition »
  au-dessus de la carte, cinq palettes `PAL2` (ordre `PAL2_ORD`) — 1 Bleu nuit (encre et densité #003346 sur blanc, accent jaune), 2 Noir sur jaune (toute la
  variante sur jaune pâle #FEF6B0, encre et densité noires, lac jaune #FFF266), 3 Négatif (fond bleu nuit, traits blancs, densité jaune), 4 Encre et jaune (noir
  sur blanc, filets de 2 px, case choisie en jaune), 5 Ardoise (bleu-gris #636E7E sur gris clair, densité bleu nuit, lac plein) ; une palette = variables CSS de
  `.sgcv-p2` (`--bl`, `--doux`, `--pap`, `--cl`, `--pt`, `--barre`, `--on`, `--hb`, `--flb`, `--flx`, `--bw`, `--page`) + fond de carte redessiné (`FD`) ;
  choix gardé pour la séance (`sessionStorage` `sgcv2_pal`, défaut Bleu nuit) ; l'ancien bleu #2338A0 sur crème n'est plus proposé (`FONDS.releve` reste le fond
  de départ, remplacé aussitôt) — choix de Paulo attendu, puis retirer la rangée et garder sa palette ; copie d'avant :
  `subgestion3/_backup_20261124_1219_avant_couleurs_releve/` ; **double-clic sur une case = zoom** (24.11.2026, Paulo : « lorsque je double clique sur une case
  zoom sur celle-ci ») : la carte se centre sur LES PROJETS de la case (milieu de leur emprise) et zoome jusqu'à ce qu'ils remplissent l'affichage (marge
  de 80 px), entre l'échelle de la case et quatre fois plus près ; un seul projet dans la case (ou tous à la même adresse) : zoom au maximum (0,6 m par
  pixel) centré sur lui (« lorsqu'il n'y a qu'un seul projet, zoom au maximum sur le projet ») ; le carroyage s'affine aussitôt (même jour : « centrer le carré sur l'affichage », puis
  « ne pas afficher le carré traitillé », puis « ne centre pas le carré, mais centre les projets correspondant au carré, pour afficher les projets » ; essais
  intermédiaires retirés : zoom autour du point cliqué, case centrée avec son contour en tirets) ; second clic sur la même case en moins de 450 ms (`dbl`,
  `zoomCase(c)`) ; bulle au survol d'une case = liste de ses projets (numéro, nom, phase ; 8 au plus puis « et n autres » ; même jour : « supprimer
  la bulle » — taille de la case, heures —, puis « lorsque je survole le carré, je souhaite voir les projets liés sous forme de bulle ») ; **double-clic dans le vide de la carte = zoom avant × 2,5 autour du point cliqué** — dans le moteur `Carte` (toutes les variantes 1 à
  10 : deux clics à moins de 450 ms et 10 px, `vd`), `o.clic` et `o.choisir` reçoivent la position du clic ; aussi sur un point de projet (zoom sur sa case) et par « Zoomer sur la case » de la carte flottante ; les chiffres des cases ne captent plus le
  clic (`text.sgcv-t2.nb`) ; **repérage en vue rapprochée** (24.11.2026, Paulo : « une meilleure identification du projet lorsque c'est zoomé ») — à moins de
  12 m par pixel (`PROCHE`, carroyage 0,5 km et moins) les cases s'effacent (aplat × 0,32 ; au niveau parcelle, plus de cases du tout — Paulo, même jour, « supprimer le rectangle lorsque je suis
  zoomé sur un projet » ; le quadrillage fin et les graduations restent) et le projet choisi a une étiquette (seulement lui, plus de
  toutes les étiquettes d'office : Paulo, même jour, « afficher uniquement lorsque je clique sur le projet »)
  (`etiquettes` : cartouche blanc relié au point — numéro, désignation, phase et heures —, largeur mesurée au texte, quatre places autour du point sans
  chevauchement ni passage sous la carte flottante, sinon le numéro seul, sinon rien ; projet choisi en jaune) ; projets à la même adresse (moins de 7 px)
  regroupés : une pastille au nombre (toujours), l'étiquette « n projets au même endroit » une fois le lot cliqué, un clic = leur liste dans la carte flottante (`st.lot`, retour « ‹ Projets
  au même endroit ») ; à moins de 6 m par pixel (`PARCELLE`), la parcelle du projet est dessinée (contour épais, aplat léger, jaune si choisi) — celle de la
  faisabilité (`sgfaisa.PARCELLE.GEOM`) si le point est à moins de 100 m, sinon le plan cadastral de geo.admin.ch au point (`sgFzParcelleGeom`, 4 demandes
  à la fois, une par endroit, gardée pour la séance ; plus de 2 ha écartée : route, forêt, domaine public) ; double-clic sur un point, une étiquette ou un
  lot = zoom centré sur le projet jusqu'à sa parcelle (`zoomProjet`, ≈ 1 m par pixel, projet dans la partie libre à gauche de la fiche) ; la carte
  flottante se pose du côté opposé à ce qui est choisi (`.sgcv-p2-fl.g`) ; **repères des projets** (même jour, Paulo : « mieux identifier les projets, agrandir
  les points d'identification et changer la couleur ») : rond jaune #FFF266 cerclé de foncé (`mk` / `mkb` de chaque palette ; Noir sur jaune : noir cerclé de
  blanc), rayon 4,4 px en vue d'ensemble, 7,5 px avec un cœur foncé en vue rapprochée, projet choisi plus grand avec un anneau ; pastille d'un lot aux mêmes
  couleurs (inversées quand le lot est choisi) ; **bureau = « épicentre »** (même jour : « modifier le logo du bureau sur la carte », puis dix propositions — fanion du sigle, logo, carré jaune,
  repère géodésique, étiquette, épicentre, monogramme, losange, jalon, cartouche — comparées dans une rangée de choix, et « garder 6 ») : petit carré noir à
  cœur jaune et trois cercles qui s'estompent, en rouge de la charte #BD1E42 (« couleur différente à prendre dans la charte » : ni le bleu nuit des
  cases ni le jaune des projets) (le bureau, origine des distances), sans libellé (« supprimer texte bureau » : nom et adresse au
  survol) ; `burSvg`, donc dans les dix variantes ; place
  réservée aux étiquettes `BUR_BOX` ; double-clic dessus = zoom comme sur la carte vide ; rangée de choix et autres marques retirées (code gardé dans
  `subgestion3/_backup_20261124_1430_avant_bureau_epicentre/sg3_carte_variantes.js`, `burMarque`) ; la Carte des projets (bloc 58) garde son carré noir à
  cœur jaune ; copie d'avant : `subgestion3/_backup_20261124_1241_avant_reperage_proche/`),
  **3 Nuit · chantiers en cours** (terre bleu nuit, eau blanche, chantiers = phase Réalisation en cours en jaune, taille = heures des 30 jours, rayons depuis le bureau,
  cercles 2 à 40 km, planning des chantiers sous la carte, fiche flottante), **4 Flux · portefeuille** (diagramme district → type → avancement en nombre, heures ou
  honoraires ; survol / clic d'un flux = ses projets sur la carte et dans le tableau), **5 Billets · fiches** (plan au trait rouge cadré et gradué, un billet par
  projet : phase, heures des 30 jours, % des heures prévues, échéance, distance et direction du bureau, 12 mois d'heures, équipe ; parcours des phases en cercles).
  Données : positions de la carte des projets (`window.SGCARTE.placer` / `info`, bloc 58), commune et district par identify de geo.admin.ch (`timeInstant=2025`,
  `sessionStorage` `sgcv_lieux`, géométrie des communes en mémoire), type `sgCatProjet` + genres d'affaire, `sgavancement`, `sgRenta` (montants seulement si
  `sgMontantsVisibles()`). Moteur de carte propre au bloc (`Carte` : fond WMS recoloré sur canevas par palette `FONDS`, dessus SVG redessiné à chaque vue, plan incliné
  `incliner()` + dessus à l'écran `o.ecran` / `api.proj` pour l'axonométrie ; cadrage d'ouverture sans les projets isolés à plus de 35 km du bureau s'ils sont moins
  d'un sur cinq). `window.SGCV` : `PROPS`, `ajouter(variante)`, `outils`. Classes et style `sgcv-*`, `#sgcv-css`. Maquettes : `subgestion3/_backup_20261123_maquette_carte2/`
  (variantes 1 à 5) et **propositions 6 à 10 en maquette** (`subgestion3/_backup_20261123_maquette_carte3/proposition_carte_3.js`, page `proposition_carte_3.html` de
  l'aperçu, `construire_page.py` : prélude qui coupe toute écriture ; ajoutées par `SGCV.ajouter`, menu de la page seulement) : 6 Planche · sites (aquarelle verte,
  une vignette du site au 1:5000 par projet), 7 Chronologie (mois par mois, lecture animée, frise des heures), 8 Relief · colonnes (plan incliné, colonnes = heures
  ou honoraires), 9 Réseau · équipe et clients (arcs du bureau vers les projets d'un collaborateur, projets d'un même maître de l'ouvrage reliés), 10 Cartogramme ·
  communes (une case par commune, chiffres et finances par district). Limite : projets sans adresse absents (27 sur 50 en cours dans la base de test). Copie d'avant :
  `subgestion3/_backup_20261123_1400_avant_carte_variantes/`, `SUBGestion3_backup_20261123_1400_avant_carte_variantes.html`.
  **Variantes 6 à 10 copiées dans l'app le même jour (bloc 61, `subgestion3/sg3_carte_variantes2.js`, concaténé juste après le bloc 60 ; Paulo : « copier les
  variantes 6 à 10 dans proposition »)** : code de la maquette sans son menu provisoire ni son ouverture d'office, enregistré par `SGCV.ajouter` (onglets 1 à 10 dans
  chaque page) ; menu Proposition ▸ Carte · variantes = 1 à 10 (`SG_DOM` de sg3.js, écrans `nx-carte-v6` à `v10`) ; style `#sgcv3-css` ; choix par poste en
  `sessionStorage` (`sgcv6_tri`, `sgcv8_mes|vue`, `sgcv9_mode|per`, `sgcv10_mes`). La page de maquette `proposition_carte_3.html` n'est plus utile. Copie d'avant :
  `subgestion3/_backup_20261123_1441_avant_carte_variantes_6_10/`, `SUBGestion3_backup_20261123_1441_avant_carte_variantes_6_10.html`.
- **Conditions générales d'un appel d'offres : maquettes de mise en page (22.11.2026, bloc 59 `subgestion3/sg3_mq_conditions.js`, GÉNÉRÉ)** — Paulo, document
  « Conditions générales 112 Démolitions 99TST » ouvert : « fais-moi 5 propositions pour la mise en page de ce document, dont une identique au document de devis
  général », puis « propose-moi des nouvelles mises en page et propositions de graphisme ; conserve les 5 solutions dans archives ; fais-moi 5 nouvelles propositions
  de document ». Maquettes en HTML (pages A4 au papier des documents de l'app, contenu réel que l'app passe au PDF pour 99TST CFC 112, pagination par éléments : un
  titre ne reste jamais seul en bas de page) : script `subgestion3/_backup_20261122_maquette_conditions/maquette.py` (`python3 -I maquette.py` ; moteur
  `moteur_debut.js` + `moteur_fin.js` = `SGMQC(racine, données, options)`, propositions `variantes_a.js|css` 1 à 5 et `variantes_b.js|css` 6 à 10, données
  `donnees_99tst_112.json`) → pages `proposition_conditions.html` (1 à 5) et `proposition_conditions_2.html` (6 à 10) de l'aperçu (port 7797 ; document actuel en
  images `conditions/actuel_*.png`) et module de l'app `sg3_mq_conditions.js` (ne pas le modifier à la main ; un moteur par jeu, `MOTEUR_A` / `MOTEUR_B`) :
  **Archives ▸ Maquettes ▸ « Conditions générales · propositions 1 à 5 »** (`mq-conditions-1`) **et « … propositions 6 à 10 »** (`mq-conditions-2`, même jour,
  Paulo : « conserve les propositions dans archives ») — `dom:'reglages'`, racine fantôme, rien n'est lu ni écrit. Propositions 1 Comme le devis général, 2 Grand chiffre,
  3 Formulaire, 4 Sommaire et chapitres, 5 Compact deux colonnes ; 6 Plan d'architecte (cadre de dessin, cartouche, zones à remplir hachurées
  en bleu encre comme le lac de la carte), 7 Bleu nuit (couverture pleine, CFC et date de retour en jaune, bandes de section jusqu'au bord gauche), 8 Onglets en marge
  (onglet jaune de chaque section au bord droit, à sa hauteur ; sommaire en face des onglets sur la couverture), 9 Grille à trois colonnes (repères, texte, colonne
  « réponses » à droite), 10 À lire puis à retourner (pages à remplir et à signer regroupées à la fin, bande jaune et pointillé à détacher ; ordre des sections
  changé) — **choix de Paulo attendu**, à appliquer ensuite dans `contenuCahier` (sg3_docsub.js) et `creerCahier` (sg3_descriptif.js). Copie d'avant :
  `subgestion3/_backup_20261122_2337_avant_archives_conditions/`, `subgestion3/_backup_20261122_2348_avant_archives_conditions_6_10/`.

## SUBGestion 4 — refonte visuelle À L'ESSAI (22.12.2026)

**`SUBGestion4.html` est GÉNÉRÉ** : `python3 -I subgestion4/construire.py` (il relit les sources de SUBGestion 3 : reconstruire les deux après toute modification de `subgestion3/`,
`DeltaSub.html` ou `Facturation.html`). Demandes de Paulo : « refonte de l'app … comme test, version locale modifiée visuellement, les outils ne changent pas ni leur
fonctionnement », puis une référence de tableau de bord sombre (« version identique à cette référence »), puis « corriger en prenant en compte la charte graphique de Substances ».
SUBGestion 3 reste la version de référence ; elle n'est pas modifiée par cet essai. Mêmes données (IndexedDB, `sa_*`) : ce qui est saisi dans l'une est dans l'autre ; réglages propres
`sg4_view`, `sg4_visuel`, `sg4_encre`. Six versions aux seules couleurs des nuanciers de la charte (`data-encre` : `sombre` d'office, `nuit`, `noir`, `jaune`, `bleu`, `rouge`), Akkurat
Light / Regular / Bold seulement ; choix : bouton du pied de menu ou Configuration ▸ Visuel de l'app. Règles, jetons et rôles des couleurs : `subgestion4/LISEZMOI.md`. Croquis des projets du
Cockpit = dessins d'illustration, pas les bâtiments réels. PDF et impressions : inchangés. Pas déployée sur le NAS. **Choix de Paulo attendu** (garder SUBGestion 3 ou 4, et quelle version).

## Skills du projet (`.claude/skills/`, versionnés — exception dans `.gitignore`)

- `substances-app-bureau` — règles, carte des fichiers, architecture (`references/architecture.md`), recettes
  (`references/recettes.md`) pour modifier Facturation / DeltaSub / SUBGestion.
- `substances-charte` — charte officielle (Akkurat, nuanciers, logo) ; `assets/charte_substances.css`, `assets/logo_substances.svg`.
- `substances-verification-app` — vérification : `scripts/construire_et_previsualiser.sh` (aperçu isolé
  `/tmp/subgestion_apercu`, config `subgestion-apercu` port 7797), `scripts/verifier_ecrans.js` (balayage de tous les
  écrans), `scripts/sonde_chrome.sh` (test `file://` dans Chrome sans fenêtre).
- `substances-donnees` — stockage, export / import, reprise Deltaproject (`reprise_subgestion.py`), données clients.
Les tenir à jour quand l'architecture ou les décisions changent.

## Fonctionnalités principales

Onglets : contrats d'honoraires, factures (acomptes, factures finales),
affaires/projets, heures des collaborateurs, récapitulatifs par phases SIA,
export PDF fidèle aux documents papier du bureau (police Akkurat).

**Texte caché des gabarits retiré des PDF (25.10.2026)** — contrats (`offrePDFBytes`) et factures (`generateInvoicePDF`) sont dessinés
sur des PDF réels : `OFFRE_TMPL` = un contrat, `FA_TMPL` et `PG1_TMPL` = deux factures ; les zones variables sont blanchies puis réécrites et le logo des contrats est une page de `FA_TMPL` découpée
(`embedPage`). Jusqu'ici le texte d'origine (client, adresse, projet, montants de ces affaires) restait extractible (copier-coller,
pdf.js : 1'810 fragments dans un contrat, une facture entière dans le logo de chaque page, les annexes retirées par `removePage`
restaient aussi dans le fichier). **Depuis le 09.12.2026 (audit), les gabarits eux-mêmes sont refaits sans texte de client (papier du bureau
seul) et approuvés par empreinte dans `nas/nettoyer.py` (`PDF_APPROUVES`)** ; le retrait ci-dessous reste en place. Désormais les deux
fonctions enregistrent par `pdfPropre(doc[, 'fr-FR'])` (Facturation.html, avant `generateInvoicePDF`) : `pdfSansTexteCache` lit les flux
(opérateurs, état graphique, formes imbriquées), retire du flux chaque glyphe dont l'encre (boîte du glyphe dans la police intégrée,
fontkit, contrôlée par la chasse du PDF) est sous un aplat opaque dessiné ensuite (tolérance `BORD` 0.5 pt) ou hors de la zone de
découpe du logo (marge `MARGE` 0.75 pt) ; les glyphes visibles d'un même TJ gardent leur position (chasse → nombre) ; ActualText vidés ;
puis les pages sont copiées dans un document neuf (plus d'objets inaccessibles, /PieceInfo d'InDesign retiré). ⚠ pdf-lib ne met pas à
jour `getPages()` après `removePage` : `pdfPages(doc)` invalide son cache. PV de chantier (logo en image) et devis : non concernés.
**Décision de Paulo (25.10.2026) : tout retirer.** Des glyphes du gabarit touchaient ou dépassaient les aplats (liserés visibles) ; leur
retrait change quelques pixels de bord d'aplat, rien d'autre (typographie, espacements identiques), mesuré à l'échelle 1.6 sur
62 documents (35 contrats, 27 factures) : 3 px par page de contrat (≤ 15 niveaux sur 255) ; page « Prestations ordinaires » ≈ 285 px
(liseré rose du haut des pourcentages rouges du contrat gabarit, ≤ 98) ; annexe 2 ≈ 294 px (≤ 14) ; annexe 3 ≈ 9 px ; factures 7 px (≤ 17) ;
non ordinaire 14 px (le « 1 » de l'ancienne facture collé au numéro de page, ≤ 135). Plus aucune donnée du gabarit extractible
(reste une « ) » isolée de l'annexe 2, qui dépasse de plus de 0.5 pt). Copie d'avant : `Facturation_backup_20261025_2012_avant_texte_cache.html`.
**Comparer des PDF au pixel avec pdf.js dans Chrome** : (1) panneau masqué → `requestAnimationFrame` suspendu, pdf.js n'achève pas le
rendu (le remplacer par `setTimeout`) ; (2) avec les polices du navigateur, le 1er rendu diffère des suivants ; (3) le canevas de
Chrome regroupe ses opérations : une opération peinte de plus ou de moins (même recouverte) change le lissage de filets ailleurs →
rendu fiable = `disableFontFace:true` + `getImageData(0,0,1,1)` après chaque opération peinte ; (4) générer deux fois le même contrat
dans le même onglet ne donne pas toujours le même PDF (quatre contrats : état de l'app, préexistant, non corrigé) →
comparer des séquences identiques dans des onglets neufs.

## Règles pour travailler sur ce projet

1. **Un seul fichier à modifier** : `Facturation.html` (et `DeltaSub.html` pour DeltaSub). Avant toute
   modification importante, l'utilisateur (ou un script) crée des copies
   `Facturation_backup_AAAAMMJJ_HHMM.html` — elles sont ignorées par git.
2. **Ne jamais committer de données clients** : les `facturation_data_*.json`,
   les PDF de factures réelles et les fichiers d'affaires (`FA<année>.*`, `<code d'affaire>_*`,
   etc.) sont exclus par `.gitignore` et doivent le rester.
3. **Synchronisation entre machines** : git ne transporte que le code.
   Les données se transfèrent via *Exporter* dans l'app (fichier
   `facturation_data_*.json`) puis *Importer* sur l'autre machine.
4. La mise en page des PDF reproduit exactement les documents du bureau —
   ne pas « améliorer » la typographie ou l'espacement sans demande explicite.
5. Répondre et documenter en français.
6. **Code servi propre** (09.12.2026) : aucune donnée du bureau ni de client dans les sources (Facturation démarre vide) ni dans les documents
   versionnés (décision de Paulo, 10.12.2026 : exemples sur 99TST, « une affaire », « un collaborateur »), aucune mention
   de l'ancien logiciel dans le code ajouté (`nas/nettoyer.py` doit passer), données insérées en HTML toujours échappées. Un défaut de
   comportement des serveurs, des droits ou d'un écran se corrige test d'abord (`tests/`, skill tdd) ; voir « Sécurité et données ».

## Dépôt GitHub

`git@github.com:Paulosub/Sub_facturation.git` — dépôt privé, branche `main`. Décision du 09.12.2026 : un dépôt NEUF, avec seulement l'état
propre (une seule version), remplacera celui-ci quand Paulo l'aura créé ; l'ancien historique reste en copie locale.
