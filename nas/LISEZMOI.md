# SUBGestion sur le NAS — base du bureau partagée

NAS : Synology DS923+ (DSM 7.4), adresse 192.168.1.100. Une fois installée, l'app s'ouvre sur chaque poste à
**https://gestion.substances.ch:7443** (avant le certificat : http://192.168.1.100:7790) : tout le bureau travaille sur les mêmes données (gestion + Facturation).
Ouverte en double-clic (`SUBGestion3.html`), l'app reste en « base locale » comme avant (secours, consultation).

## Ce qui est partagé
- Base de gestion (moteur DeltaSub : projets, adresses, heures, frais, devis, contrôles des coûts…) : base SQLite du
  serveur, modifications des autres postes relevées toutes les 4 s, conflit détecté si deux postes modifient la même fiche.
- Données Facturation (contrats, factures, carnet, PV, heures Facturation…) : clés `sa_*` synchronisées (`/api/kv`).
  Deux postes qui modifient en même temps des contrats ou factures **différents** : réunis automatiquement. Le **même**
  contrat / la même facture : la première modification gagne, l'autre poste est averti (bandeau rouge « Conflit »).
- Fichiers joints (PDF, annexes) : dépôt du serveur (`donnees/fichiers/objets`).
- Restent propres à chaque poste : réglages d'affichage, brouillons, polices Akkurat (licence par poste).

## Dossier partagé `subgestion` sur le NAS
```
subgestion/
  app/          ← nas/preparer.sh : SUBGestion3.html (nettoyée), serveur_subgestion.py (serveur nettoyé), docker-compose.yml
                  (nettoyé) ; jamais DeltaSub.html. Pendant le passage au nouveau nom (installation antérieure au 09.12.2026) :
                  aussi serveur_deltasub.py = lanceur de transition, à retirer après « Construire » (voir « Mise à jour de l'app »)
  donnees/      ← base deltasub.sqlite + fichiers joints (créés au premier démarrage)
  sauvegardes/  ← copie horaire de la base (48 dernières) + copie des fichiers joints
```

## Installation (une fois)
1. DSM ▸ Centre de paquets ▸ installer **Container Manager** (et **Hyper Backup**).
2. Panneau de configuration ▸ Dossier partagé ▸ Créer ▸ `subgestion` (Corbeille activée, masqué ; votre compte en
   Lecture/Écriture, les autres « Pas d'accès »).
3. Sur le Mac : Finder ▸ Aller ▸ Se connecter au serveur (⌘K) ▸ `smb://192.168.1.100/subgestion`, puis dans le Terminal,
   depuis le dossier de l'application : `bash nas/preparer.sh` (copie dans `/Volumes/subgestion/app`). Toujours avec `bash` devant : une
   copie du dossier (partage réseau, clone) ne garde pas forcément le droit d'exécution du script.
4. Avant le premier démarrage : propriétaire des dossiers de données (le serveur ne tourne pas en root, voir « Mise à jour
   de sécurité » plus bas, points 1 et 2).
5. Container Manager ▸ Projet ▸ Créer : nom `subgestion`, chemin `subgestion/app`, source « Utiliser le
   docker-compose.yml existant » ▸ Suivant ▸ (portail Web Station : rien) ▸ Terminé. Attendre « En cours d'exécution ».
6. Chrome : `http://192.168.1.100:7790` → **page de connexion** (l'app n'est jamais servie sans mot de passe). Une base neuve n'a
   encore aucun compte : faire la « Reprise des données » ci-dessous, puis créer le premier administrateur.

## Reprise des données (une fois, personne ne saisit pendant ce temps)
1. Sur votre poste actuel (SUBGestion 3 en double-clic) :
   - Configuration ▸ **Données & sauvegarde** ▸ **Exporter** → `deltasub_base_….json.gz` (base de gestion) ;
   - Configuration ▸ **Sauvegarde Facturation** ▸ **Exporter** → `facturation_data_….json`.
   Puis, dans le Terminal, depuis le dossier de l'application : `python3 -I outils_deltaproject/sans_noms_internes.py <base exportée>.json.gz`
   → `<base exportée>_propre.json.gz` (sans noms de programme, chemins ni libellés de l'ancien logiciel) ; c'est CE fichier qu'on importe.
   Inutile pour un fichier produit par `reprise_subgestion.py` depuis le 10.12.2026 : c'est déjà fait.
2. Copier le `.json.gz` dans le dossier `subgestion/donnees/` du NAS (Finder, partage monté), puis Container Manager ▸
   Conteneur ▸ subgestion ▸ **Terminal** ▸ Créer ▸ `sh` :
   `python3 /app/serveur_subgestion.py --importer-base /donnees/<fichier exporté>.json.gz`
   (base déjà remplie : ajouter `--remplacer` ; une copie `avant_import_<date>.sqlite` est faite d'abord dans `sauvegardes/`).
   Supprimer ensuite le fichier copié dans `donnees/`.
3. **Premier administrateur**, dans le même terminal : `python3 /app/serveur_subgestion.py --mot-de-passe <VOTRE_NOM_D_UTILISATEUR> --administrateur`
   (mot de passe demandé deux fois). C'est la SEULE façon de créer le premier mot de passe : elle exige un accès au NAS.
4. Se connecter sur `https://gestion.substances.ch:7443`, puis Configuration ▸ **Sauvegarde Facturation** ▸ **Importer** → le
   `facturation_data_….json` (confirmer).
5. Créer un **code d'activation** pour chaque collaborateur (voir « Accès protégé ») et le lui remettre.
6. Contrôler : nombre de projets, contrats, factures, heures ; 2 ou 3 PDF. Dès ce moment, ne plus saisir en double-clic.
Plus tard, un administrateur connecté peut aussi remplacer la base depuis l'app (Données & sauvegarde ▸ Importer) : copie de
sécurité faite d'abord, toutes les sessions fermées, mots de passe gardés pour les comptes identiques (même numéro et même nom
d'utilisateur), perdus pour un compte renuméroté ou renommé (lui donner un nouveau code d'activation).

### Base reprise avant le 10.12.2026 (une fois, facultatif)
Une base reprise avant cette date contient encore, dans des champs techniques invisibles à l'écran, des noms de programme et des chemins de
l'ancien logiciel (envoyés à chaque poste connecté). Pour les retirer, personne ne saisissant pendant ce temps : Configuration ▸ Données &
sauvegarde ▸ **Exporter** (administrateur) ; sur le Mac, `python3 -I outils_deltaproject/sans_noms_internes.py <export>.json.gz` ; puis
**Importer** `<export>_propre.json.gz`. Comme pour tout import : copie de sécurité faite d'abord, sessions fermées, mots de passe gardés.
Les textes saisis par le bureau (tâches, heures) ne sont pas modifiés, les données de Facturation et les fichiers joints non plus.

## Accès protégé (mots de passe) — obligatoire (09.12.2026)
La base du bureau n'a **plus de mode sans mot de passe** (ni « Qui utilise ce poste ? », ni réglage pour le désactiver) :
- tant qu'on n'est pas connecté, le NAS ne sert qu'une **page de connexion** (ni l'app, ni aucune donnée) ;
- toutes les routes de données, fichiers et sauvegardes exigent une session (cookie HttpOnly, SameSite=Strict, Secure en HTTPS),
  fermée après 12 h sans activité et **24 h au plus** (30 jours avec « Mémoriser ») ;
- **export et import de la base : administrateurs seulement** ; aucun compte n'a de droits d'office (ni « admin », ni « mayday »,
  comptes repris de l'ancien logiciel : les désactiver dans Gestion des utilisateurs, voir « Mise à jour de sécurité », point 6) ;
- mots de passe : 8 caractères au moins, ni le nom d'utilisateur, ni le nom, ni un mot de passe courant ; empreinte PBKDF2
  (600 000 itérations), jamais stockés en clair ; changer ou remettre un mot de passe ferme toutes les autres sessions du compte ;
- essais limités par adresse (10 échecs, puis attente de 1 min doublée par palier, 30 min au plus) et par compte depuis une adresse
  inconnue de ce compte (5 échecs) : un tiers ne bloque pas un collègue sur son poste habituel ;
- **HTTPS ou VPN obligatoires pour se connecter** quand le certificat est configuré (si le certificat manque encore, se
  connecter par Tailscale) ;
- journal de sécurité (connexions, refus, blocages, codes, imports, exports) dans le journal du conteneur et dans la base.

**Premier mot de passe d'un collaborateur : code d'activation.** L'administrateur ouvre Réglages ▸ Gestion des utilisateurs, carte
« Accès des comptes », choisit le compte ▸ « Créer un code d'activation » : un code `XXXX-XXXX-XXXX` s'affiche **une seule fois**, valable **7 jours**, à usage
unique (seule son empreinte est gardée). Il le remet en main propre. Le collaborateur ouvre l'app ▸ « Première connexion : j'ai un
code d'activation » ▸ nom d'utilisateur + code + son mot de passe (deux fois) ▸ il est connecté. Mot de passe oublié : même
chose, Réglages ▸ Gestion des utilisateurs ▸ nouveau code d'activation ; la personne choisit elle-même son mot de passe.
L'administrateur ne choisit plus aucun mot de passe : depuis le 10.12.2026, le NAS refuse toute remise par l'administrateur, même pour
son propre compte (chacun change le sien par « Modifier mon mot de passe … »). Un compte sans mot de passe ni code ne peut
pas se connecter (la page répond comme pour un mot de passe faux).

**Premier administrateur, ou mot de passe administrateur perdu (secours)** : Container Manager ▸ Conteneur ▸ subgestion ▸
Terminal ▸ Créer ▸ `sh` ▸ `python3 /app/serveur_subgestion.py --mot-de-passe <NOM_D_UTILISATEUR> --administrateur` (sans
`--administrateur` : le profil du compte ne change pas ; avec lui, un compte désactivé est aussi réactivé). Les sessions du compte sont fermées. Cette commande exige un accès à DSM :
c'est voulu. (Conteneur pas encore reconstruit depuis le passage au nouveau nom : le lanceur de transition
`/app/serveur_deltasub.py` accepte les mêmes options ; après « Construire » et `--retirer-ancien`, seul `serveur_subgestion.py` existe.)

## Version servie nettoyée
`nas/preparer.sh` copie une version **nettoyée** (`nas/nettoyer.py`) de la page, du serveur (`serveur_deltasub.py` → copié sous le
nom `serveur_subgestion.py`, variables `DELTASUB_*` → `SUBGESTION_*`) et de `docker-compose.yml` : données de départ de Facturation retirées (les données
viennent du serveur après connexion), exemples du cockpit anonymisés, commentaires du code retirés, mentions du logiciel
d'origine et des catalogues sous licence (CAN, CRB, eCCC) renommées ; le métier SIA et les numéros CFC sont gardés. Le script
s'arrête si une mention, un site externe ou une donnée du bureau subsiste, et rien n'est copié. `DeltaSub.html` n'est jamais copiée sur le NAS.
- **Données du bureau** : contrôlées d'après la liste locale `nas/controle_donnees.txt` (hors de git, propre au Mac qui déploie ; la créer
  une fois avec `python3 -I nas/nettoyer.py --extraire-donnees <facturation_data_….json> <base ….json.gz>`). Sans elle, le script s'arrête.
  Les coordonnées du bureau imprimées sur son papier (adresse, téléphone, IBAN, courriels, gérant) restent servies : décision de Paulo du
  09.12.2026 (papier à en-tête) ; le script les liste à chaque passage (« ?… » de la liste) et les refuserait avec `NETTOYER_STRICT=1`.
- **Gabarits PDF** (papier des contrats et factures intégré à Facturation) : servis seulement si leur empreinte est approuvée
  (`PDF_APPROUVES` dans `nas/nettoyer.py`). Après tout changement d'un gabarit : `python3 -I nas/nettoyer.py --empreintes-pdf
  SUBGestion3.html`, contrôler le PDF, puis mettre à jour la liste.
- `Facturation.html` ne contient plus aucune donnée de départ (09.12.2026) ; la copie d'avant, `facturation_data_depart_20261209.json`
  (dossier de l'app sur le Mac, hors de git), s'importe comme un export Facturation si besoin.

## Postes et iPad
- Mac : Chrome ▸ ⋮ ▸ Caster, enregistrer et partager ▸ **Installer la page en tant qu'application**.
- iPad (au bureau) : Safari ▸ Partager ▸ **Sur l'écran d'accueil**. **iPadOS / Safari 16.4 au moins** (10.12.2026) : en https
  (gestion.substances.ch:7443, adresse Tailscale), le serveur refuse toute écriture d'un navigateur qui n'envoie pas l'en-tête
  `Sec-Fetch-Site` (Safari avant 16.4), connexion comprise : un tel iPad ne peut pas se connecter. Dès que le HTTPS est actif,
  l'adresse http du réseau local le renvoie vers l'adresse https : il n'a donc aucun accès. Sans HTTPS configuré, en http du réseau
  local, seul `Origin` est contrôlé. Hors du bureau : VPN (Tailscale ou VPN Server du NAS),
  jamais d'ouverture du port 7790 vers Internet (le serveur refuse d'ailleurs toute adresse hors réseau local et tout nom
  d'hôte non admis).

## Mise à jour de l'app
`bash nas/preparer.sh` (partage monté) dépose la page et le serveur ensemble : ne jamais déposer l'un sans l'autre (ils suivent les
mêmes contrats). Exemples du 10.12.2026 : la « lecture seule » d'une donnée Facturation est réservée aux refus permanents (une page d'avant
renverrait la donnée refusée toutes les 30 s) ; le coût de revient (`/api/couts`) est refusé à tout profil autre qu'administrateur (une page
d'avant afficherait à un chef de projet un coût à 0). Les droits sur les montants liés aux salaires et les IBAN (`CLAUDE.md`, « Sécurité et
données ») ne valent sur le NAS qu'une fois la page ET le serveur déposés et le conteneur redémarré. La nouvelle page est servie tout de suite. Ensuite, sur le NAS :
- **`docker-compose.yml` a changé** (le script l'annonce dans un bandeau « CONSTRUIRE ») : Container Manager ▸ Projet ▸
  subgestion ▸ Action ▸ **Construire** (« Redémarrer » ne relit pas `docker-compose.yml`) ;
- **seul le serveur a changé** (`serveur_subgestion.py`) : Projet ▸ subgestion ▸ Action ▸ **Redémarrer** ;
- puis **recharger tous les postes** (page ouverte avant le dépôt = ancienne page face au nouveau serveur).
Passage au nouveau nom du serveur (une fois, installation antérieure au 09.12.2026) : `nas/preparer.sh` remplace l'ancien
`serveur_deltasub.py` du NAS par un **lanceur de transition** (l'ancienne configuration démarre ainsi le nouveau serveur) ; faire
**Construire**, ouvrir l'app et vérifier la connexion, puis sur le Mac : `bash nas/preparer.sh --retirer-ancien` (retire le lanceur).

## Sauvegardes et restauration
- Automatiques : `sauvegardes/subgestion_AAAAMMJJ_HHMM.sqlite` (copies d'avant le 10.12.2026 : `deltasub_…`), toutes les heures s'il y a eu
  des modifications, 48 gardées ; Configuration ▸ Données & sauvegarde montre la dernière, ou l'échec
  + Hyper Backup quotidien du dossier `subgestion` (à configurer : Hyper Backup ▸ + ▸ Tâche de sauvegarde des données).
- Export manuel à tout moment (administrateur) : Configuration ▸ Données & sauvegarde ▸ Exporter (base complète + données Facturation).
- Restaurer une sauvegarde horaire : Container Manager ▸ arrêter le projet ; remplacer `donnees/deltasub.sqlite` par la
  copie choisie (supprimer `deltasub.sqlite-wal` et `-shm`) ; redémarrer le projet.

## Mise à jour de sécurité (09.12.2026) — à faire une fois, au prochain déploiement
Le serveur ne tourne plus en root et le conteneur du certificat n'est plus sur le réseau de l'hôte :
1. **Utilisateur du serveur** : `docker-compose.yml` lance le serveur sous `1026:100` (premier compte créé dans DSM, groupe
   « users »). Vérifier le numéro : DSM ▸ Planificateur de tâches ▸ Créer ▸ Tâche déclenchée ▸ Script défini par l'utilisateur,
   utilisateur **root**, script `id <votre_compte_DSM> > /volume1/subgestion/id.txt` ▸ Exécuter, puis lire `id.txt`. Autre numéro :
   ajouter `SUBGESTION_UID=…` et `SUBGESTION_GID=…` dans un fichier `subgestion/app/.env` (ou les variables du projet).
2. **Propriétaire des données** (créées jusqu'ici par root) : même type de tâche, utilisateur root, une seule fois, projet arrêté :
   `chown -R 1026:100 /volume1/subgestion/donnees /volume1/subgestion/sauvegardes` (adapter le volume et les numéros).
3. **Certificat** : le conteneur `subgestion-certificat` recopie désormais le certificat et sa clé dans
   `certificats/installe/` (clé lisible par le seul utilisateur du serveur), au démarrage et à chaque renouvellement. Après
   le déploiement, son journal doit montrer l'installation, et celui de `subgestion` « HTTPS actif ».
4. **Images figées par empreinte** (10.12.2026) : `python:3.12.11-slim-bookworm@sha256:…` et `neilpang/acme.sh:3.1.0@sha256:…` dans
   `docker-compose.yml`. L'empreinte fait foi : même si l'étiquette est changée chez l'éditeur, c'est toujours la même image qui est
   téléchargée, sinon « Construire » échoue. Empreintes relevées le 10.12.2026 dans le registre Docker Hub (index de toutes les architectures,
   recalculées sur le contenu reçu), images pas encore essayées sur le NAS. Mise à jour d'une image : écrire la nouvelle version ET sa
   nouvelle empreinte (page de l'image sur Docker Hub ▸ Tags ▸ « Index digest », ou sur le NAS, dans une tâche root après `docker pull
   python:<version>` : `docker inspect --format '{{index .RepoDigests 0}}' python:<version>`), puis Projet ▸ Action ▸ Construire.
5. **Hôtes admis** : `SUBGESTION_HOTES` (`DELTASUB_HOTES` dans la source `nas/docker-compose.yml`) liste les noms sous lesquels
   l'app est ouverte (gestion.substances.ch, nom Tailscale du NAS).
   Les adresses IP du réseau local et du VPN sont admises d'office. Un autre nom (alias DSM, nouveau nom de NAS) : l'ajouter, sinon
   la page répond « Adresse du serveur non reconnue » (421).
6. **Comptes** : tous les collaborateurs doivent recevoir un code d'activation, sauf ceux qui ont déjà un mot de passe (il reste
   valable). Les comptes « admin » et « mayday » repris de l'ancien logiciel n'ont plus aucun droit particulier ; sans mot de passe
   ni code ils ne peuvent pas se connecter. **Les désactiver** dans Gestion des utilisateurs (un compte désactivé ne se connecte
   pas et ne reçoit pas de code). Le serveur ne contient aucun nom de compte : pour interdire à coup sûr la connexion d'un compte
   (même activé, même avec un code), écrire son nom dans `subgestion/app/.env` : `SUBGESTION_COMPTES_BLOQUES=mayday` (plusieurs
   noms séparés par des virgules), puis Projet ▸ Action ▸ Construire. Ce fichier n'est jamais écrit par `nas/preparer.sh`.

## Limites connues
- Création de PDF à partir d'une page HTML (documents du moteur) : demande encore le serveur de sauvegarde du Mac
  (`fact_backup_server.py`, Chrome et polices Akkurat) ; les PDF de Facturation se font dans le navigateur, sans changement. À la première
  utilisation depuis l'app du NAS, le Mac demande d'autoriser cette adresse (une fois par adresse : https, Tailscale) ; le serveur du Mac
  se lance par `python3 -I fact_backup_server.py` (ou `Lancer_serveur_sauvegarde.command`).
- Pas de travail hors connexion en mode bureau : si le NAS est injoignable, l'indicateur passe à « Hors ligne ».

## Hors du bureau : Tailscale (10.10.2026)
Réseau Tailscale « paulosub.github » (compte GitHub Paulosub), MagicDNS `tail7f12b9.ts.net`, certificats HTTPS activés
(console ▸ DNS). Le NAS est la machine **`nas-substances`** (paquet Tailscale de DSM, expiration de la clé désactivée).
- **App** (MacBook, iPad… avec Tailscale actif) : **https://nas-substances.tail7f12b9.ts.net** — relais `tailscale serve`
  (certificat Let's Encrypt délivré par Tailscale) vers le serveur SUBGestion `127.0.0.1:7790` ; le serveur ne renvoie pas un
  relais local vers `gestion.substances.ch` (`_vers_https`). Un relais ou proxy placé devant l'app doit garder l'en-tête `Host` tel que
  reçu, port compris, ou donner `X-Forwarded-Host` ; sinon, par une adresse http, la connexion est refusée (403 « origine » ; 10.12.2026 ; pas
  encore vérifié sur le NAS avec Tailscale serve ni le proxy de DSM). Chrome ▸ ⋮ ▸ Caster, enregistrer et partager ▸ Installer la page
  en tant qu'application.
- **Partage** (déploiement avec `bash nas/preparer.sh` depuis un Mac hors du bureau) : `open smb://nas-substances.tail7f12b9.ts.net/subgestion`.
- **DSM** : http://nas-substances.tail7f12b9.ts.net:5000 (le navigateur intégré de Claude ne l'affiche pas : utiliser Chrome / Safari).
- Relais installé par **DSM ▸ Planificateur de tâches ▸ « Tailscale serve SUBGestion »** (tâche déclenchée au démarrage,
  utilisateur root ; résultats dans `subgestion/Tailscale serve SUBGestion/`) ; à relancer (Exécuter) si le relais disparaît :
  ```
  D=$(ls -d /volume*/subgestion 2>/dev/null | head -1)
  T=$(command -v tailscale || echo /var/packages/Tailscale/target/bin/tailscale)
  { date; $T version; $T serve --bg 7790 || $T serve https / http://127.0.0.1:7790; $T serve status; } > "$D/tailscale_serve.txt" 2>&1
  ```
- Ne pas activer « subnet router » : les réseaux de la maison utilisent souvent aussi 192.168.1.x (conflit d'adresses).

## Icône SUBGestion dans DSM (10.10.2026)
Paquet DSM « SUBGestion » (`nas/paquet_dsm/`, construit par `nas/paquet_dsm/construire.sh` → `nas/a_copier/SUBGestion.spk`) :
une icône dans le menu principal de DSM (même dessin que l'onglet de l'app : « S » du logo sur bleu nuit) ; aucun service,
aucun droit (`run-as: package`). Un clic ouvre l'app dans un nouvel onglet, sur la même machine que DSM : DSM ouvert par
Tailscale (`…ts.net`) → https://nas-substances.tail7f12b9.ts.net ; au bureau → http://<adresse du NAS>:7790 (le serveur
renvoie vers https://gestion.substances.ch:7443 quand le certificat du bureau est actif) ; QuickConnect → message (non pris en charge).
Installation : DSM ▸ Centre de paquets ▸ **Installation manuelle** ▸ `SUBGestion.spk` ▸ Suivant ▸ confirmer l'éditeur tiers
(paquet non signé par Synology) ▸ Terminé. Mise à jour : augmenter `version` dans `nas/paquet_dsm/INFO`, reconstruire, réinstaller.

## HTTPS : https://gestion.substances.ch:7443
Certificat Let's Encrypt du sous-domaine `gestion.substances.ch`, obtenu par la zone DNS d'Infomaniak (aucun port ouvert vers
Internet) et renouvelé automatiquement par le conteneur `subgestion-certificat` ; le serveur le recharge toutes les 6 h.
Dès qu'il existe : `http://192.168.1.100:7790` renvoie vers l'adresse https, cookie de session « Secure », HSTS, TLS 1.2 au moins.
1. **Infomaniak — zone DNS** : Manager ▸ Domaines ▸ substances.ch ▸ Zone DNS ▸ Ajouter une entrée ▸ type **A**, nom `gestion`,
   valeur `192.168.1.100` (adresse interne : le nom ne mène nulle part hors du bureau / du VPN).
2. **Infomaniak — jeton API** : Manager ▸ (profil) ▸ Développeur / Tokens API ▸ Créer un token, droits sur les **domaines**
   (lecture et modification de la zone DNS). Copier le jeton (affiché une seule fois).
3. **NAS** : ouvrir `subgestion/certificats/infomaniak.env` (créé par `nas/preparer.sh`) avec l'Éditeur de texte de DSM ou
   TextEdit, compléter `INFOMANIAK_API_TOKEN=le_jeton`, enregistrer. Ce fichier ne quitte jamais le NAS.
4. **Container Manager** ▸ Projet ▸ subgestion ▸ Action ▸ **Construire** (ou Arrêter puis Démarrer) : le projet compte
   désormais deux conteneurs. Journal de `subgestion-certificat` : « Cert success » ; journal de `subgestion` : « HTTPS actif ».
5. Sur chaque poste : ouvrir `https://gestion.substances.ch:7443` (cadenas) et réinstaller l'app depuis cette adresse
   (Chrome : Installer la page en tant qu'application ; Safari : Fichier ▸ Ajouter au Dock ; iPad : Sur l'écran d'accueil).
Contrôle du nom : Terminal du Mac ▸ `dscacheutil -q host -a name gestion.substances.ch` doit donner 192.168.1.100. Si le
routeur bloque les noms publics qui mènent à une adresse interne (« protection contre le DNS rebinding »), y autoriser
`gestion.substances.ch`. Hors du bureau : VPN Tailscale (plage 100.64.x.x acceptée par le serveur).

