# Contrat — ouverture de session, codes d'activation, comptes (serveur du NAS, `serveur_deltasub.py`)

Écrit par le groupe F1-serveur le 09.12.2026. Vérifié sur une copie locale (127.0.0.1) avec la base de test.
Destinataire : l'agent de la coquille SUBGestion 3 (écran de l'administrateur « Gestion des utilisateurs » / « Profils et accès »).

## Règles communes à toutes les routes

- **Base du bureau** (page servie ≠ `DeltaSub.html`) : ouverture de session **toujours** exigée. Plus de mode sans mot de
  passe, plus de « Qui utilise ce poste ? », plus de champ `who` pris en compte (l'auteur est toujours le compte de la session).
- **Hôte** : l'en-tête `Host` doit être un nom admis (`DELTASUB_HOTES`, hôte de `DELTASUB_URL`, `localhost`) ou une adresse IP du
  réseau local, du VPN ou de la machine. Sinon : `421 {"ok":false,"error":"hote"}`.
- **Origine** (toutes les requêtes POST) : le navigateur envoie lui-même `Origin` et `Sec-Fetch-Site` ; il faut
  `Sec-Fetch-Site: same-origin` et `Origin` = l'adresse de l'app. Sinon : `403 {"ok":false,"error":"origine"}`.
  **Rien à ajouter côté page** : un `fetch` normal de la page (ou de son cadre Facturation, même origine) passe.
  Précision (10.12.2026) : un navigateur n'envoie `Sec-Fetch-Site` qu'à une adresse sûre (https, ou locale : `localhost`,
  `127.0.0.1`, `::1`, tout nom en `.localhost`). Adresse https = `Origin` en https ou connexion en https (serveur TLS, relais local qui
  annonce https) ; sur une connexion en https, une `Origin` en http est refusée (403 `origine`) : l'app n'y a pas d'adresse http. À une adresse **http du réseau local** (serveur sans HTTPS configuré, proxy de DSM en http) il ne l'envoie
  jamais : là, `Origin` seul est contrôlé (même adresse que la requête). Partout ailleurs l'absence de `Sec-Fetch-Site` = 403
  `origine` (navigateurs trop anciens compris : Safari avant 16.4, iPadOS à mettre à jour).
  **Relais** (10.12.2026 ; Tailscale serve, proxy de DSM) : l'adresse de la requête = `X-Forwarded-Host` donné par le relais, sinon
  `Host` ; nom ET port sont comparés à l'`Origin` (un autre service du NAS — même nom, autre port — n'est pas la page : 403 `origine`).
  Relais qui réécrit `Host` sans donner `X-Forwarded-Host` : admis seulement avec `Sec-Fetch-Site: same-origin` (le navigateur a comparé
  lui-même les adresses), donc en https ; par une adresse http il est refusé : le relais doit garder `Host` tel que reçu (port compris)
  ou donner `X-Forwarded-Host`. Test : `tests/test_serveur_origine.py`, classe `OrigineDerriereUnRelais`.
- **GET des données** depuis une page d'un autre site ou d'un autre port du même site (`Sec-Fetch-Site: cross-site | same-site`) :
  `403`. La page elle-même (`/`) reste ouvrable depuis un lien (icône DSM).
- Corps JSON (`Content-Type: application/json`), 64 Ko au plus pour les routes de session ; réponses JSON
  `{"ok":false,"error":<clé>,"msg":<texte français à afficher>}` en cas de refus.
- Connexion par HTTP en clair refusée quand le HTTPS est configuré (certificat pas encore là) : `403 {"error":"clair"}` sur
  `/api/login` et `/api/activation` (passer par l'adresse https ou le VPN).
- Le cookie de session `ds_session` est `HttpOnly` : la page ne le lit jamais ; il est posé et effacé par les réponses.

## Session

| Méthode et chemin | Corps | Droits | Réponses |
|---|---|---|---|
| `POST /api/login` | `{"userid","password","remember"?:bool,"override"?:bool}` | aucun (page de connexion) | `200 {"ok":true,"user":{"ID","USERID"}}` + cookie · `401 {"error":"login"}` (compte inconnu, désactivé, sans mot de passe, ou mot de passe faux : **même réponse**) · `409 {"ok":false,"locked":{"user","host","since"}}` (session ouverte ailleurs : renvoyer avec `override:true` pour la reprendre) · `429 {"error":"trop","attente":<s>,"msg"}` · `403 {"error":"clair"}` |
| `POST /api/logout` | `{}` | aucun | `200 {"ok":true}` + cookie effacé (la session du serveur est supprimée) + `Clear-Site-Data: "cache"` (09.12.2026 : cache HTTP du navigateur vidé ; ni « storage » — la page garde code d'accès et réglages d'affichage et purge elle-même `sgPurgerPoste` — ni « cookies », qui viserait tout le domaine) |
| `GET /api/session` | — | session | `200 {"ok":true,"auth":true,"user":{"ID","USERID"},"acces":{"profil","droits","staffs","projets"?}}` · `401 {"error":"session","reason":"aucune|expire|reprise|rejet|mdp|session"}` |
| `POST /api/password` | `{"old","new","confirm","userid"?}` (`userid`, s'il est donné, doit être celui de la session) | session du compte | `200 {"ok":true,"closed":<n>}` + **nouveau cookie** (toutes les sessions du compte sont fermées, une nouvelle est ouverte sur ce poste) · `403 {"error":"old"|"new"|"identique"|"faible"|"droits"}` · `429` · `401 session` |
| `POST /api/password/first` | — | — | `410 {"error":"activation","msg"}` : **supprimée** (la première connexion se fait par code d'activation) |

`reason` d'une session refusée : `expire` (inactivité 12 h — 30 jours si « Mémoriser » — ou durée maximale 24 h / 30 jours
atteinte), `mdp` (mot de passe changé ou remis ; aussi après une activation), `rejet` (fermée par l'administrateur), `reprise`
(session reprise sur un autre poste), `session` (compte supprimé, désactivé, renommé, ou bloqué par le réglage du conteneur).

## Première connexion d'un collaborateur : code d'activation

| Méthode et chemin | Corps | Droits | Réponses |
|---|---|---|---|
| `POST /api/activation/code` | `{"appuser_id":"<ID>"}` | **administrateur** (voir plus bas) | `200 {"ok":true,"appuser_id","userid","code":"ABCD-EFGH-JKLM","expire":"AAAA-MM-JJTHH:MM:SS","mot_de_passe":bool}` · `401 session` · `403 {"error":"droits"}` · `404 {"error":"compte"}` · `409 {"error":"inactif"}` (compte désactivé, ou bloqué par le réglage du conteneur `SUBGESTION_COMPTES_BLOQUES`, vide par défaut) |
| `POST /api/activation/annuler` | `{"appuser_id":"<ID>"}` | administrateur | `200 {"ok":true,"annule":bool}` |
| `POST /api/activation` | `{"userid","code","new","confirm","remember"?:bool}` | aucun (page de connexion) | `200 {"ok":true,"user":{"ID","USERID"}}` + cookie (mot de passe posé, code effacé, autres sessions du compte fermées) · `400 {"error":"new"|"faible"}` (le code reste valable : choisir un autre mot de passe) · `401 {"error":"code"}` (nom d'utilisateur ou code faux, code échu ou annulé : même réponse) · `429` · `403 {"error":"clair"}` |

- Code : 12 caractères `A–Z` sans `I`/`O` et `2–9` (60 bits), présenté `XXXX-XXXX-XXXX` ; la saisie ignore casse, espaces et tirets.
  **Affiché une seule fois** dans la réponse : le serveur n'en garde que l'empreinte. Valable **7 jours** (`code_jours` de
  `/api/comptes`), **à usage unique**. Un nouveau code remplace le précédent. Si le compte a déjà un mot de passe (mot de passe
  oublié), celui-ci reste valable jusqu'à l'emploi du code.
- Mot de passe accepté (création, changement, remise, activation) : 8 caractères au moins (200 au plus), saisi deux fois à
  l'identique (`new`), et pas trop facile (`faible`) : ni le nom d'utilisateur, ni le nom, ni les initiales (même suivis de
  chiffres), ni un mot de passe courant (12345678, motdepasse, azertyuiop, substances…), ni un ou deux caractères répétés.
- Changement de son propre mot de passe (`POST /api/password`, base du bureau et base d'essai du Mac) : le nouveau doit être
  différent de l'ancien, sinon `403 {"error":"identique","msg":"Le nouveau mot de passe doit être différent de l'ancien."}`
  (10.12.2026 ; la page affiche `msg`). Pas pour la remise par l'administrateur ni pour l'activation : un refus y dirait
  à l'administrateur ou au porteur du code quel est le mot de passe actuel du compte.
- La page de connexion du serveur (`LOGIN_PAGE`) a déjà le lien « Première connexion : j'ai un code d'activation » (champs
  code, nouveau mot de passe, confirmation). L'app n'a rien à faire de ce côté.

## Écran de l'administrateur : état des comptes

`GET /api/comptes` (administrateur) →

```json
{"ok":true,"code_jours":7,"comptes":[
  {"ID":3001,"USERID":"…","NAME":"…","actif":true,"support":false,"profil":"admin|concepteur|cdp|collab",
   "etat":"mot_de_passe|code|aucun","mot_de_passe":true,"mot_de_passe_le":"2026-12-09T19:55:00",
   "code":{"cree":"…","expire":"…","par":"<USERID de l'administrateur>"} ,"sessions":1}]}
```

- `etat` : `code` = code d'activation en attente (non échu) ; sinon `mot_de_passe` = le compte a un mot de passe ; sinon `aucun`
  = le compte ne peut pas se connecter. `code` vaut `null` sans code en attente. Aucun secret n'est renvoyé.
- Libellés proposés : « Mot de passe défini (le …) », « Code en attente — expire le … », « Aucun accès : créer un code ».
  Compte désactivé (`actif:false`) ou bloqué (`support:true` = nommé dans le réglage du conteneur `SUBGESTION_COMPTES_BLOQUES` ;
  `false` par défaut, reprise du 09.12.2026 : le serveur ne contient plus aucun nom de compte) : pas de bouton « Créer un code ».
- Boutons proposés par compte : « Créer un code d'activation » (puis fenêtre qui montre le code UNE fois, avec « Copier » et la
  date d'échéance, et le rappel « à remettre en main propre ; valable 7 jours, une seule fois »), « Annuler le code » (si `code`),
  « Fermer ses sessions » (route existante). **Pas de « Réinitialiser le mot de passe … »** (révisé le 10.12.2026, groupe coquille) : sur la
  base du bureau, l'administrateur ne choisit jamais le mot de passe d'un autre compte — mot de passe oublié = nouveau code d'activation
  (décision 3 de Paulo : la personne choisit elle-même son mot de passe ; le moteur ne propose pas non plus cette remise en mode code).
  `POST /api/password/reset` reste pour la base d'essai du Mac, seulement pour un compte SANS mot de passe, avec ou sans ouverture de
  session (10.12.2026 : un mot de passe existant n'est jamais remplacé, 403 « reset » ; s'il est oublié, code d'activation).

## Autres routes de l'administrateur (inchangées dans leur forme)

| Méthode et chemin | Corps | Réponses |
|---|---|---|
| `POST /api/password/reset` | `{"appuser_id","new","confirm"}` | **Base du bureau : toujours `403 {"error":"activation","msg"}`** (10.12.2026 : ni pour un autre compte ni pour le sien — mot de passe oublié = nouveau code d'activation, son propre mot de passe = `POST /api/password`, test `tests/test_serveur_mdp.py`). Base d'essai du Mac, avec ou sans ouverture de session : compte sans mot de passe → `200 {"ok":true}` (pas de session à fermer : plus de « closed » depuis le 10.12.2026 ; journal `premier_mot_de_passe`) ; compte qui a déjà un mot de passe → `403 {"error":"reset","msg"}` (jamais remplacé) ; sinon `403 {"error":"droits"|"new"|"faible"}` |
| `GET /api/sessions` | — | `200 {"ok":true,"sessions":[{"appuser_id","userid","name","user","host","since","current"}]}` |
| `POST /api/sessions/reject` | `{"appuser_id"}` | `200 {"ok":true,"closed":<n>}` |
| `GET /api/journal?n=200` | — | `200 {"ok":true,"evenements":[{"le","ip","evt","compte","detail"}]}` (connexions, refus, blocages, codes, activations, changements de mot de passe, exports, imports, copies) |
| `GET /api/auth` | — | `200 {"ok":true,"auth":true,"bureau":true,"firstFree":false,"sessions":<n>,"withPassword":[<ID>…]}` |
| `POST /api/auth` | — | base du bureau : `400 {"error":"bureau"}` (l'ouverture de session ne se règle plus : elle est obligatoire) |

## Qui est « administrateur »

Session d'un compte actif dont le profil SUBGestion est **administrateur ou concepteur** (enregistré dans `sgacces`
`user:<ID>`, ou, sans profil enregistré, déduit des jeux de privilèges réels « superadmin » / « gestion des utilisateurs ») **et**
qui a le droit « gestion des utilisateurs ». Aucun droit ne dépend du nom d'un compte (« admin », « mayday » : comptes ordinaires, à
désactiver ; un compte nommé dans `SUBGESTION_COMPTES_BLOQUES` ne se connecte jamais). Base sans jeux de privilèges : seuls les comptes au profil administrateur enregistré le
sont. Premier administrateur d'une base : commande locale sur le NAS
`python3 /app/serveur_subgestion.py --mot-de-passe <USERID> --administrateur` (voir `nas/LISEZMOI.md`).

## Limites d'essais (pour les messages de la page)

`429 {"error":"trop","attente":<secondes>,"msg":"Trop d'essais : réessayez dans …"}` : par adresse (10 échecs, puis attente de
60 s doublée tous les 10 échecs, 30 min au plus, sur 24 h) ; par compte pour une adresse que ce compte n'a jamais utilisée (5
échecs). Afficher `msg`. Un collègue n'est jamais bloqué sur son poste habituel par les essais d'un autre.

## Données servies selon le profil (rappel, aucune action de la page)

Pour les profils chef de projet et collaborateur, le serveur retire désormais : comptes des collègues réduits à
`ID, USERID, NAME, INITIALS, ISENABLED, LANGUAGECODE` ; signatures des autres ; soldes de vacances, remarque et adresse privée
(`staff`) des collègues sans « équipe : taux » ; n° AVS et date de naissance (`contactowner`) sans « équipe : taux » + « réglages » ;
adresse privée et comptes bancaires du personnel ; heures dues des collègues (collaborateur) ou leur report d'heures sup. et
remarque (chef de projet) ; disponibilités des collègues ; inscriptions et frais des collègues sur les affaires internes. Les
écrans qui les affichaient doivent tolérer leur absence (champ manquant = vide).

Ajouts du 10.12.2026 (décisions de Paulo ; tests `test_serveur_salaires`, `test_coquille_salaires`) :
- **Montants liés aux salaires** : `staffrate`, `sgcoutrevient`, `sgbouclement`, `sgcontrattravail`, `sgapport` jamais servies ni modifiables, champs de
  coût horaire de la planification retirés à la lecture et rétablis à l'écriture, `/api/couts` → `403`, pour tout profil autre qu'administrateur ou
  concepteur, quels que soient ses droits (`sg_salaires`).
- **Coordonnées bancaires** : jamais au profil collaborateur (`sg_bancaire`) — `bankaccount`, `qrbill`, `qrbillaccount`, `sa_banques`, `sa_banques_ent`,
  banque copiée dans `costcontrol` et `cocodoc` (remise à l'écriture), fichiers des dossiers `coco/payments`, `coco/paymentorder`,
  `coco/entrepreneurInvoices`.
- Une inscription ou une note de frais non servie au profil ne peut pas être modifiée par lui (`403`).
- **Heures et notes de frais sans le contrôle** (10.12.2026, `test_serveur_heures_frais`) : les siennes seulement, quel que soit le niveau des droits « heures » et
  « frais » (ce que la personne voit) ; « facturable » (heures), « facturé », « remboursé » et toute inscription facturée (supprimer ; modifier aussi pour les frais)
  réservés au contrôle ; sa note sur une affaire quittée reste modifiable. Période bloquée : aucune écriture, sauf ces marques par le contrôle.
  « Taguer les heures » : chacun, la seule date `TIMELOGCOMPLETEDDATE` de sa fiche.
- **Fichiers** : un fichier caché au profil n'est ni remplacé ni supprimé (`403`, sans sa version) ; cachés aussi au collaborateur, les fichiers déposés dans
  `coco/documents` de type « Factures d'entreprise » ou « Bons et ordres de paiement » (`TYPE_DOC`, sinon sous-dossier, sinon nom).
- **Rattachement d'une affaire** : `403` si un contrat (`/api/kv sa_contrats`) ou un numéro de projet (`/api/commit project`) écrit par un chef de projet rendait
  visible un contrat, une facture ou un PV qui lui était caché (`_sg_decouvre`, `test_serveur_kv`, classe `PerimetreDesFactures`).

### `POST /api/commit` : refus d'un réglage système (10.12.2026)
`403 {"error":"droits","t":"setting","msg"}` : compte sans le droit « Réglages : administration » → « Paramètres système : réservés à
l'administrateur. » ; compte qui l'a, sans le droit particulier du réglage → `msg` nomme ce droit (« Réglages : paramètres du
système » ou « Réglages : paramètres des adresses », libellés de la page). Test : `tests/test_serveur_refus.py`.

## Compléments du 09.12.2026 (points transmis par la coquille, F5)

### `POST /api/kv` : refus permanent ou ponctuel
Réponse 403 : `{"ok":false,"error":"droits","msg":<texte>,"permanent":true|false,"lecture_seule":true|false}` (`lecture_seule` = `permanent`
depuis le 10.12.2026).
- `permanent: true` = le profil n'a aucun droit d'écriture sur cette clé (lecture seule pour la séance). Messages : « … lecture seule
  pour votre profil. », « Données réservées à l'administrateur. » (reconnus aussi par la règle de la page `sgKvEnvoi`).
- `permanent: false` = refus de CETTE modification seulement (élément hors périmètre, suppression réservée, envoi du PV, identifiant
  en double…) : annuler la modification, garder la clé modifiable.
- `lecture_seule` : `true` seulement pour un refus permanent (jusqu'au 10.12.2026 : sur tous les refus, pour les pages qui n'avaient pas
  d'autre branche pour un 403). **Coquille : FAIT le 10.12.2026** (`sgKvEnvoi`, sg3_plus.js) — elle lit `d.permanent` (repli sur le message si absent)
  et traite tout 403 `error:"droits"` comme « annuler sans réessayer » (test `tests/test_coquille_refus_kv.py`). **Serveur : FAIT le 10.12.2026** (`lecture_seule` réservé aux
  refus permanents, sans réglage pour revenir en arrière ; test `tests/test_serveur_kv.py`, `RefusDeLEcriture`). Déployer la page et le serveur ensemble (`nas/preparer.sh`) et recharger les postes.

### `POST /api/kv` : identifiants en double (`sa_contrats`, `sa_factures5`)
- Chaque élément est reconnu par son identifiant (`id`, sinon `num`, `code`, `ID`) ET son rang parmi ses homonymes (« id », « id#2 »…),
  comme `sgKvFusion` : une modification ordinaire d'une liste qui contient d'anciens doublons garde les deux (l'ancien serveur en perdait
  un pour un profil filtré).
- Refusé (403, `permanent:false`, message « … identifiant en double (« X ») … ») : un élément ajouté sous un identifiant déjà pris (tous
  les profils) ; pour un profil filtré, le retrait d'un des doublons (ambigu). L'administrateur peut retirer un doublon (correction des
  données) : la marque de validation suit l'élément au même contenu.
- Un nouvel élément envoyé par un profil filtré reçoit toujours la marque du serveur (« à valider » au niveau validation) ; une marque
  `_validation` envoyée par le poste n'est jamais reprise.
- `POST /api/valider` : `id` d'un identifiant en double = celui des homonymes qui est « à valider » ; sinon `id#2`, `id#3`… ;
  ambigu → 400 « identifiant en double : précisez « id#2 » ».

### `POST /api/commit` : contrôles ajoutés
- `sgfaisa` (tous profils, administrateur compris) : `SOURCES` = liste d'objets, `SOURCES[].URL` vide ou adresse `http(s)://` sans
  espace ni caractère de contrôle (même règle que `SG_URL_WEB` de la page) ; sinon 403 `{"error":"droits","msg":"Parcelle & règlements :
  adresse de source non valable (« titre ») …"}` et rien n'est écrit.
- `timelog.TIMELOGSTATECODE`, `projectcost.PROJECTCOSTSTATECODE` (0 saisi, 1 refusé, 2 corrigé, 3 approuvé) : changés seulement par le
  contrôle — administrateur, ou profil autre que collaborateur avec « heures / frais : projets » au moins, le droit de l'ancien logiciel
  « analyse des heures » (4,8) / « frais » (4,13) et le projet dans son périmètre (sauf « toutes / tous »). Sans ce droit : création à
  l'état 0, état inchangé, 1 → 2 (correction par l'auteur) ; inscription approuvée ni modifiée ni supprimée. Le contrôleur peut modifier
  l'état et les marques de facturation (`ISCHARGEABLE`, `ISCHARGED`, `CHARGEDDATE`) des inscriptions de ses collègues dans son périmètre,
  et toute la saisie sur un projet qu'il peut modifier. 403 « Approbation des heures … réservée au contrôle des heures de l'affaire. » /
  « Heures approuvées : plus modifiables ni supprimables … ».

### Périmètre du collaborateur
- Profil `collab` : projets = équipe du projet seulement (intervenant dont la personne est la sienne, tout rôle) — comme
  `sgProjetsAssignes` ; `acces.projets` de `/api/session` = cette liste. Chef de projet : équipe + projets où il a saisi des heures
  (`sgMesProjets`), inchangé.
- Projet où le collaborateur a des heures sans être dans l'équipe : seuls le projet et sa configuration de saisie (`project`,
  `projectphase`, `projectsubphase`, `projectactivitygroup`, `projectactivity`, `projectactivity_staff`, `subproject`) et ses propres
  heures / frais sont servis ; il peut y saisir et corriger ses propres inscriptions (non approuvées), comme avant ; rien d'autre de ce projet.


## Compléments du 11.12.2026

- `POST /api/commit`, tous les profils : 403 « dernier administrateur » si l'écriture ne laissait plus aucun administrateur capable de se connecter
  (compte désactivé, renommé, supprimé, profil ou fonctions retirés) — rien n'est écrit. Porte de secours : la commande locale
  `--mot-de-passe <USERID> --administrateur` réactive aussi un compte désactivé. 400 « identifiant refusé » : chevron, guillemet double, accent
  grave ou caractère de commande dans un identifiant (noms de fichiers et de modèles : caractères de commande seulement ; suppression
  permise) ; même contrôle à l'import. 403 « Suppression impossible » : affaire qui garde des données, même cachées au profil.
- `POST /api/kv` : poste en retard (sa `base` n'est plus la version du serveur) → 409 `conflit`, même quand sa liste, telle quelle, aurait reçu un
  refus ponctuel (l'ajout d'un collègue n'est pas une suppression). PV de chantier (`sa_pv_data`), profil sans « validation » : ni PV retiré (sauf celui
  qu'il a commencé, pas encore envoyé), ni section retirée (sauf son propre ajout), ni PV envoyé modifié.
  Ce qu'il change ou ajoute sans sa marque la reçoit du serveur ; une marque à valider absente de l'envoi est remise.
- `POST /api/kv`, contrats : offre validée, ou faite par l'administrateur, que le chef de projet marque seulement « envoyée » ou « signée » → la
  validation reste. Tout autre changement, état retiré ou offre annulée compris : « à valider ».
- `POST /api/import?remplacer=1` : un enregistrement absent du fichier reste noté comme supprimé ; une page ouverte avant l'import reçoit un 409.
- `POST /api/valider` : `le` = `_validation.le` affiché ; 409 `change` si l'élément a été modifié ou décidé depuis. La page l'envoie toujours.
- `GET /api/sauvegardes` (administrateur) : `{"ok", "derniere": {"nom", "le"} | null, "erreur": {"le", "quoi"} | null}` (copies horaires).
- `POST /api/import` : la question de la page dit ce que deviennent les données de Facturation, et propose `&facturation=1`. La provenance (dernière
  reprise des données ou saisie du bureau) survit à l'import : marque `sg_meta/import` et versions tenues ensemble.
- Page de connexion : efface du poste les données du compte précédent, sauf une modification pas encore envoyée.
