# Contrat « serveur de sauvegarde du Mac » (fact_backup_server.py) — version 2, FINALE (09.12.2026, groupe F2-local ; mis à jour après la relecture : voir « Reprise » dans corrections/F2-local.md)

Le serveur est en place dans le dépôt (`fact_backup_server.py`) et vérifié sur une copie (bancs du groupe F2-local). Ce fichier
dit exactement ce que les pages doivent envoyer et ce qu'elles reçoivent. Il remplace le brouillon publié en début de travail.

## 1. Adresse
`http://127.0.0.1:7788` (`http://localhost:7788` est accepté aussi). Le serveur n'écoute que sur 127.0.0.1.
L'en-tête `Host` doit être `127.0.0.1:7788` ou `localhost:7788` (protection contre le rebinding DNS) : sinon 403 `hote`.

## 2. Règle d'or : la clé
- Toute requête, SAUF `GET /ping` et `POST /appairer`, porte l'en-tête **`X-SG-Cle: <clé>`**.
- La clé est liée à l'ORIGINE de la page (une clé par origine, comparée par `hmac.compare_digest`). Une clé obtenue par une
  origine ne vaut pas pour une autre. Requête sans en-tête `Origin` (sauf /ping) → 401 `cle`.
- Sans clé valide : **401** `{"ok":false,"erreur":"cle","error":"Clé du serveur de sauvegarde absente ou invalide : …"}`, AVEC
  les en-têtes CORS (la page peut lire la réponse et s'appairer).
- Conséquence : une balise `<img>`, `<iframe src>`, un lien, une navigation, un `fetch` en `no-cors` ne peuvent plus rien
  déclencher (ils ne peuvent pas porter la clé). Tout passe par `fetch` + en-tête.

## 3. Origines admises (CORS)
- `null` (page ouverte par double-clic, file:// ; `file://` est traité comme `null`) ;
- `http://localhost:<p>` et `http://127.0.0.1:<p>` pour p = 7654, 7655, 7656, 7790, 7791, 7792, 7796, 7797, 7798, 7799, 7801,
  7802, 7803 (aperçus) ;
- `https://gestion.substances.ch:7443`, `https://nas-substances.tail7f12b9.ts.net` (app servie par le NAS) ;
- en plus, pour les essais : variable d'environnement `SG_ORIGINES` (liste séparée par des virgules ; la clé reste exigée).

Origine non admise → **403** `{"erreur":"origine"}` SANS en-têtes CORS (pour la page : erreur réseau, comme serveur absent).
Jamais `Access-Control-Allow-Origin: *`.

En-têtes de réponse pour une origine admise : `Access-Control-Allow-Origin: <origine reçue>` (`null` pour file://),
`Vary: Origin`, `Access-Control-Expose-Headers: X-Backup-Name, X-Relais-URL, X-Relais-Type, X-Type-Origine, Content-Type,
Content-Length`. Préflight (`OPTIONS`) : `Access-Control-Allow-Methods: GET, POST, OPTIONS`, `Access-Control-Allow-Headers:
X-SG-Cle, Content-Type, Cache-Control, Pragma`, `Access-Control-Max-Age: 600`, et `Access-Control-Allow-Private-Network: true`
si la requête le demande (page du NAS en https qui appelle 127.0.0.1).
Toutes les réponses : `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`,
`Cross-Origin-Resource-Policy: same-origin`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; sandbox`.
Réponses binaires : `Content-Disposition: attachment` (sans effet sur `fetch`).

## 4. Appairage
`POST /appairer` — sans corps, sans clé, origine admise obligatoire. Le Mac affiche (System Events, au premier plan) :
« Autoriser « <origine> » à utiliser le serveur de sauvegarde ? » ; pour `null` : « Autoriser TOUTES les pages HTML ouvertes
depuis le disque dans ce navigateur (fichiers file://) … ? » (le texte dit que tout fichier HTML ouvert depuis le disque partage
l'autorisation). Boutons Refuser (par défaut) / Autoriser ; la fenêtre se ferme seule après 2 min.
- **200** `{"ok":true,"cle":"…"}` : accepté. La même clé est rendue à chaque nouvel appairage de la même origine (les autres
  onglets de cette origine continuent de marcher).
- **403** `{"erreur":"refuse"}` : « Refuser » cliqué sur le Mac.
- **403** `{"erreur":"sans_reponse"}` : fenêtre fermée seule après 2 min (ce n'est PAS un refus).
- **429** `{"erreur":"attendre","dans":<secondes>}` : demande récente refusée ou restée sans réponse pour cette origine (peut-être
  par une autre page) : après un clic sur « Refuser », 1 min, puis 5 min, puis 15 min si les refus se répètent dans l'heure ;
  après une fenêtre sans réponse, 1 min (sans escalade). `error` explique et dit quoi faire.
- **409** `{"erreur":"occupe"}` : une autre fenêtre du serveur est déjà ouverte (autre appairage, choix d'un dossier…).
- **503** `{"erreur":"fenetre"}` : macOS n'a pas laissé le serveur afficher sa fenêtre (Automatisation de « System Events »
  refusée pour l'app qui lance le serveur, délai dépassé). `error` donne la marche à suivre (Réglages Système ▸ Confidentialité
  et sécurité ▸ Automatisation). Aucune attente n'est armée. Même réponse pour toute route qui ouvre une fenêtre du Mac
  (/pickdir, /pickfile, /saveas, fenêtre « fichier » des annexes) et pour /mailpdf si l'automatisation de « Mail » est refusée.

Clés gardées dans `~/Library/Application Support/SUBGestion/cles_serveur_sauvegarde.json` (dossier 0700, fichier 0600).
Retirer toutes les autorisations (clés ET fichiers autorisés) : `python3 -I fact_backup_server.py --oublier` — le serveur en
marche relit ces fichiers à chaque requête : c'est effectif aussitôt, sans redémarrage.

## 5. Côté page : UNE fonction utilitaire par app
Clé dans `localStorage["sg_cle_7788"]` (partagée par toutes les pages de la même origine : dans SUBGestion 3, la coquille et le
cadre Facturation ont la même origine, donc la même clé). Algorithme (vérifié dans un vrai Chrome, banc F2-local) :

```js
const SG_MAC='http://127.0.0.1:7788';
let _sgMacAppairage=null;      // un seul appairage à la fois pour toute la page
async function sgMac(chemin, init){ init=init||{};
  const essai=()=>{ const h=new Headers(init.headers||{}); const c=localStorage.getItem('sg_cle_7788'); if(c) h.set('X-SG-Cle',c);
    return fetch(SG_MAC+chemin,Object.assign({},init,{headers:h,cache:'no-store'})); };
  let r=await essai();                       // erreur réseau (serveur absent, origine refusée) : laisser remonter
  if(r.status===401){ let j={}; try{ j=await r.clone().json(); }catch(_){}
    if(j.erreur==='cle'){
      if(!_sgMacAppairage) _sgMacAppairage=(async()=>{ try{
          const a=await fetch(SG_MAC+'/appairer',{method:'POST'}); const ja=await a.json().catch(()=>({}));
          if(a.ok&&ja.cle){ localStorage.setItem('sg_cle_7788',ja.cle); return true; }
          if(ja.erreur==='occupe'){ /* autre page de la même origine en train de s'appairer : attendre sa clé (2 min 30 au plus) */
            const avant=localStorage.getItem('sg_cle_7788');
            for(let i=0;i<150;i++){ await new Promise(r=>setTimeout(r,1000)); const c=localStorage.getItem('sg_cle_7788'); if(c&&c!==avant) return true; } }
          return {status:a.status, j:ja}; } finally{ setTimeout(()=>{ _sgMacAppairage=null; },0); } })();
      const rep=await _sgMacAppairage;
      if(rep===true) r=await essai();
      else if(rep&&rep.j&&rep.j.erreur)   // refus, sans réponse, attente, fenêtre impossible : rendre CETTE réponse (son `error` est à afficher)
        r=new Response(JSON.stringify(rep.j),{status:rep.status,headers:{'Content-Type':'application/json'}}); } }
  return r; }
```
(Changement du 09.12.2026 : quand l'appairage échoue, la fonction rend la réponse de `/appairer` — 403 `refuse` / `sans_reponse`,
429 `attendre`, 503 `fenetre` — au lieu du 401 d'origine, pour que la page affiche son `error`, qui dit quoi faire.)
Les routes d'annexes (`/rawpath`, `/copypath`, `/openpath`, `/revealpath`) peuvent attendre une réponse dans une fenêtre du Mac
(jusqu'à 2 min) : afficher « En attente du Mac… Répondez à sa fenêtre s'il en ouvre une. » si la réponse tarde.
(Changement du 10.12.2026 : le serveur ne dit pas à la page si une fenêtre est ouverte ; une annexe déjà autorisée, lue lentement
sur un partage, ou la lecture qui suit la réponse à la fenêtre font aussi tarder la réponse : le texte ne doit pas affirmer qu'une
fenêtre attend. Ancien texte : « Répondez à la fenêtre du Mac… ».)
Les messages d'erreur restent dans `error` (texte français) ; `erreur` donne le code (`cle`, `origine`, `hote`, `chemin`, `type`,
`taille`, `contenu`, `occupe`, `refuse`, `attendre`, `navigation`, `relais`, `mail`, `adresse`, `pdf`, `chrome`, `interne`,
`inconnu`, `non_autorise`, `sans_reponse`, `fenetre`).

## 6. Routes
Toutes avec la clé, sauf /ping, /appairer, /rendu. « Dossiers de projets » = `/Volumes`, `~/Documents`, `~/Desktop` (variable
`SG_ANNEXES_RACINES`), hors fichiers cachés, `…/Users/<nom>/Library` et dossiers système d'un autre disque. « Chemin autorisé »
= chemin rendu par /pickfile (fichier) ou /pickdir (dossier), OU accepté une fois dans la fenêtre du Mac « Autoriser … à lire le
contenu de / ouvrir / montrer dans le Finder le fichier « x » ? » — retenu par le serveur (`chemins_choisis_serveur_sauvegarde.json`,
0600, 10 000 par genre, les plus récemment UTILISÉS gardés), même après un redémarrage. **Un chemin autorisé l'est pour
l'ORIGINE de la page qui l'a choisi ou accepté, et pour elle seule** (mise à jour du 10.12.2026) : une autre origine repasse par
la fenêtre du Mac (contenu, ouvrir / montrer hors des dossiers de projets) ou par un nouveau choix (dossier de destination).
Exemple : une annexe ou un dossier choisi dans Facturation ouverte par double-clic (`null`) n'est pas autorisé pour SUBGestion 3
servi par le NAS, ni l'inverse. Entre pages `file://`, cette liaison ne protège rien (même origine `null`, limite du § 9).
**Règle des annexes (09.12.2026)** — CONTENU (`/rawpath`, source de `/copypath`) : chemin autorisé seulement ; tout autre fichier
existant → fenêtre du Mac (une fois par fichier). OUVRIR / MONTRER (`/openpath`, `/revealpath`) : chemin autorisé ou dossiers de
projets sans question ; ailleurs (Téléchargements, iCloud Drive `~/Library/Mobile Documents`, `~/Library/CloudStorage`…) →
fenêtre. Fichier caché, reste de `~/Library`, dossier système : **403 `non_autorise`** sans fenêtre (« choisissez-le de nouveau
avec « … » »). Fenêtre refusée → **403 `non_autorise`** ; restée sans réponse → **403 `sans_reponse`** ; 429 / 409 / 503 comme
pour l'appairage. Fichier absent → **404 `chemin`** (« Fichier introuvable. »), mais seulement APRÈS les refus que recevrait un
fichier présent, dans le même ordre (reprise du 09.12.2026 : aucune réponse silencieuse ne dit si un fichier existe) : dossier
protégé → 403 `non_autorise` ; hors des dossiers de projets (fenêtre nécessaire) → 429 `attendre` pendant l'attente, 409
`occupe` si une fenêtre du serveur est déjà ouverte (sélecteur du Finder compris) ; `/openpath` → 403 `type` d'après le NOM
(extension active, ou pas d'extension pour ce qui n'est pas un dossier existant : un chemin absent sans extension reçoit aussi
403 `type`), revu après l'accord dans la fenêtre ; `/copypath` : la source est examinée avant la destination (source absente →
404 « Fichier introuvable. » que la destination existe ou non). `/System/Volumes/Data/…` est traité comme `/…`, et un chemin écrit dans une autre casse ou avec l'autre forme des accents (« é » d'un bloc ou « e » + accent) comme son écriture réelle (le disque
du Mac l'ignore) : même dossier pour le registre des chemins autorisés, les dossiers de projets et les dossiers de destination
(forme unique lue sur le disque pour un fichier ou dossier existant ; pour un chemin absent, forme unique de son plus proche dossier existant, suivie des noms manquants : un fichier absent d'un dossier de projets, écrit dans une autre casse ou sous l'alias, reçoit 404 `chemin` comme sous sa forme normale ; mises à jour du 10.12.2026). Écritures : toujours atomiques (fichier temporaire
caché du dossier, puis nom définitif d'un coup).

| Route | Entrée | Réponse | Changement pour la page |
|---|---|---|---|
| `GET /ping` | — | `{"ok":true}` SEULEMENT | Ne plus y lire `base`, `gestion`, `pdf` : → `/info`. |
| `GET /info` | — | `{"ok":true,"version":2,"base":…,"gestion":…,"pdf":bool,"relais":true}` | NOUVELLE (remplace les champs de /ping). |
| `POST /appairer` | — | voir § 4 | NOUVELLE. |
| `GET /list` | — | `{"ok":true,"base":…,"files":[{name,size,mtime}]}` | clé |
| `GET /latest` | — | JSON de la dernière sauvegarde ; en-tête `X-Backup-Name` | clé ; 404 `chemin` si aucune |
| `POST /save[?dir=]` | JSON avec `sa_contrats` ET `sa_factures5` (listes), ≤ 100 Mo | `{"ok":true,"name","path"}` | `dir` = dossier rendu par `/pickdir` (ou sous le dossier de base), sinon 400 `chemin` ; plus de création de dossier ; jamais d'écrasement (nom suivant). Contenu non conforme → 400 `contenu`. |
| `GET /pickdir` | — | `{"ok":true,"dir"}` ou `{"ok":true,"cancelled":true}` ; 409 `occupe` ; 503 `fenetre` | clé ; le dossier est retenu |
| `GET /pickfile` | — | `{"ok":true,"path"}` ou `cancelled` ; 409 `occupe` ; 503 `fenetre` | clé ; le fichier est retenu |
| `GET /rawpath?path=` | chemin autorisé (sinon fenêtre du Mac, voir la règle des annexes) | octets ; HTML / SVG / XML / JS servis en `text/plain; charset=utf-8` (type réel dans `X-Type-Origine`) ; ≤ 200 Mo | **Une `<iframe src=…/rawpath>` ne marche plus** : `fetch` avec clé → `blob` → `URL.createObjectURL` → `<iframe>` (ajouter `sandbox` sauf pour `application/pdf`, que Chrome n'affiche pas dans un cadre sandbox). 404 `chemin` = introuvable ; 403 `non_autorise` / `sans_reponse` = afficher `error` et proposer de choisir de nouveau le fichier. |
| `GET /copypath?path=&dest=` | source : chemin autorisé (sinon fenêtre) ; `dest` = dossier choisi ou dans les dossiers de projets | `{"ok":true,"path","name"}` | jamais d'écrasement : « nom (2).ext » ; montre la copie dans le Finder |
| `GET /openpath?path=` | chemin autorisé ou dans les dossiers de projets (sinon fenêtre) | `{"ok":true}` | 403 `type` pour applications, scripts, raccourcis, pages (.app, .command, .sh, .py, .html, .svg, .webloc, .pkg, .dmg…) et fichiers sans extension : afficher `error` (proposer « Afficher » = /revealpath) |
| `GET /revealpath?path=` | comme /openpath | `{"ok":true}` | clé ; 403 `non_autorise` / `sans_reponse` : afficher `error` |
| `GET /calc` | — | `{"ok":true}` | clé |
| `GET /openpdf?name=` | PDF de « PDF Devis » | `{"ok":true}` | clé (le chemin n'est plus renvoyé) |
| `GET /getpdf?name=` | PDF de « PDF Devis » | octets `application/pdf` | clé |
| `GET /copypdf?name=&dest=&reveal=0|1` | PDF de « PDF Devis » ; `dest` comme /copypath | `{"ok":true,"path","name"}` | dossier saisi à la main hors dossiers de projets → 400 `chemin` (« choisissez-le avec … ») ; jamais d'écrasement |
| `GET /mailpdf?name=…&name=…&dossier=pv&to=&subject=&body=` | PDF existants du dossier (30 au plus) ; adresses séparées par `,` ou `;` — `a@b.ch`, `Jean Dupont <a@b.ch>`, `mailto:a@b.ch`, point final, domaine accentué (50 retenues au plus) ; objet ≤ 500 ; texte ≤ 50 000 | `{"ok":true}` ou `{"ok":true,"ignorees":[…],"message":"…"}` | **adresse non reconnue : ÉCARTÉE, le brouillon est créé avec les autres** ; afficher `message` si `ignorees` est présent (plus de 400 `adresse`). Mail en échec → 500 `mail` ; automatisation de Mail refusée → 503 `fenetre` |
| `GET /revealpdf` | — | 404 | SUPPRIMÉE (n'était pas appelée). |
| `POST /saveas?name=&prompt=` | corps ≤ 100 Mo ; extension `.json .csv .tsv .txt .rtf .pdf` | `{"ok":true,"path"}` ou `cancelled` | autre extension → 400 `type` ; extension retirée dans le Finder → remise sans écraser (« (2) ») |
| `POST /pdf?name=&mode=open|save|pv&open=0|1[&remplace=1]` | PDF (doit commencer par `%PDF-`), ≤ 200 Mo | `{"ok":true,"name":<nom RÉEL>,"path","saved","opened","renomme":bool[,"ancienne":<nom archivé>]}` | **Jamais d'écrasement** : un nom déjà pris donne « nom (2).pdf » → la page doit utiliser `j.name` (ensuite pour /mailpdf, /getpdf, la liste des fichiers). Remplacer un PDF existant : `&remplace=1` (save / pv) : le nouveau prend le nom demandé, l'ancien est gardé dans « PDF Devis/Anciennes versions » (« nom (remplacé le AAAAMMJJ_HHMMSS).pdf »). `mode=open` : dossier temporaire privé (plus `/tmp/fact_pdf`). |
| `POST /gestion/sauver` | gzip complet d'une base `{"format":"deltasub-base",…}`, ≤ 500 Mo (4 Go décompressé) | `{"ok":true,"nom","dossier","taille"}` | autre contenu, gzip tronqué → 400 `contenu`. Envois simultanés : mis en file, chacun reçoit un nom à la seconde suivante (plus de 409, plus de fichier « … .json (2).gz ») ; écriture atomique (jamais de sauvegarde tronquée sous son nom) |
| `GET /gestion/liste` | — | `{"ok":true,"dossier","fichiers":[{nom,taille,mtime}]}` | clé |
| `GET /gestion/lire?nom=` | nom `deltasub_base_AAAAMMJJ_HHMM[SS].json.gz` | octets gzip | clé |
| `POST /fichiers/ranger?sha=` | contenu ≤ 30 Mo, `sha` = SHA-256 | `{"ok":true,"sha","taille"}` | clé |
| `GET /fichiers/lire?sha=` | — | octets | clé |
| `POST /html2pdf` | `{"html":"…"}` ≤ 50 Mo | octets `application/pdf` ; 503 `occupe` (un PDF à la fois, attente ≤ 3 min) ; 501 `chrome` ; 400 `contenu` (corps qui n'est pas `{"html":…}`, page vide, balises `<meta>` anormales — trop nombreuses ou non refermées) ; 500 `pdf` (Chrome n'a produit aucun PDF) : afficher `error` | clé. La page est servie UNE fois en http par le serveur (`/rendu/<jeton>`) avec CSP `default-src 'none'; style-src 'unsafe-inline' data:; img-src data: blob:; font-src data:; script-src 'none'; …` et Chrome sans réseau (relais mort, seul 127.0.0.1:7788 joignable) : **aucun script**, **images et polices en `data:` seulement** (les polices installées par `local()` marchent), aucune adresse http(s) ni `file://`, pas de `<meta http-equiv=refresh>` (retiré). Rendu vérifié identique au pixel à l'ancien pour une page normale. |
| `GET /proxy?url=https://…` | https, port 443 seulement | octets ; `Content-Type` = type SERVI : le type d'origine s'il est sûr (PDF, JSON, GeoJSON, texte, CSV, PNG, JPEG, GIF, WebP, TIFF, ZIP, `application/octet-stream`), `application/pdf` pour les anciens noms du PDF (`application/x-pdf`, `text/pdf`…) et pour un `application/octet-stream` qui commence par `%PDF-`, `text/plain; charset=…` pour tout autre type (HTML, SVG, XML, scripts : jamais interprétés) ; `X-Relais-Type` = type d'ORIGINE nettoyé (charset normalisé ; même règle que `/api/proxy`), `X-Relais-URL` (adresse finale), `Content-Disposition: attachment`, CSP `sandbox` | clé + en-têtes `Sec-Fetch-*` d'un `fetch` (une navigation, un cadre ou un objet → 403 `navigation`). Hôte local / privé / port ≠ 443 → 400 `relais`. Une seule résolution DNS, connexion à l'adresse vérifiée (certificat contrôlé sur le nom). ⚠ Le relais jumeau `/api/proxy` de `serveur_deltasub.py` (groupe F1) doit recevoir les mêmes règles. |
| `GET /rendu/<jeton>` | — | page à imprimer, usage unique, 2 min | interne (Chrome sans fenêtre) ; jamais à appeler par une page. |

Corps : `Content-Length` obligatoire (411 sinon) ; au-delà de la limite de la route : 413 `taille` sans lecture du corps.
32 requêtes simultanées au plus.

## 7. À faire côté pages (autres groupes)
**Toutes les pages** — afficher `error` pour 403 `refuse` / `sans_reponse` / `non_autorise`, 429 `attendre`, 503 `fenetre`
(ces textes disent quoi faire) ; `/mailpdf` : afficher `message` quand `ignorees` est présent.
**Migration des annexes (09.12.2026)** : une annexe choisie AVANT la mise à jour n'est pas dans le registre du serveur. Au premier
« Montrer » / « Exporter » (contenu), le Mac demande une fois « Autoriser … à lire le contenu de « x » ? » ; pour « Ouvrir » /
« Afficher », seulement si elle est hors des dossiers de projets (Téléchargements, iCloud Drive…). Une annexe d'un dossier protégé
(reste de `~/Library`, fichier caché) doit être choisie de nouveau avec « … ». Proposer « Choisir de nouveau » sur 403
`non_autorise` (Facturation : `ccPayFacture`, `ccAnxPick`).
**Dossiers de DESTINATION déjà choisis (relecture du 09.12.2026)** : ils ne passent par aucune fenêtre. Un dossier choisi par
`/pickdir` AVANT la mise à jour (entrée sans origine, ignorée) et situé hors du dossier de base et des dossiers de projets est
refusé jusqu'à un nouveau choix : `/save?dir=` → 400 `chemin`, destination de `/copypath` → 404 `chemin`, `/copypdf` → 400
`chemin` (« choisissez-le avec « … » »). Exemple : la sauvegarde de Facturation dans un dossier choisi (`backupSave(dir, auto)`)
échoue après la mise à jour tant que le dossier n'a pas été choisi de nouveau. Les pages doivent afficher `error` et proposer
« Choisir le dossier » (`/pickdir`). Rattacher d'office ces anciens dossiers à l'origine `null` les ouvrirait à toute page
ouverte depuis le disque : NON fait (décision de Paulo si souhaité).
**Facturation.html (F3)** — remplacer tous les `fetch('http://127.0.0.1:7788/…')` et `fetch(BACKUP_SRV+…)` par la fonction
utilitaire ; `backupPing` : afficher le dossier de base lu par `/info` (un 401 = serveur présent mais page à autoriser : la
fonction utilitaire s'en charge) ; `ccFichierMontrer` : fetch + blob (voir /rawpath) ; `pvEnvoiMail` : passer à `/mailpdf` le
`j.name` rendu par `/pdf` (ou envoyer `&remplace=1`, sinon un PV renvoyé joindrait l'ANCIEN fichier) ; `dvNfWrite(nom,true)` :
ajouter `&remplace=1` ; `dvMergeDo`, `dvNfWrite(nom,false)` : enregistrer `j.name` ; `dvShareSave` : afficher `j.error` si le
dossier saisi à la main est refusé ; `ccAnxOpen` : afficher `j.error` (refus de type).
**Coquille SUBGestion 3 (F5)** — `sgSrv` : `/ping` ne dit plus `gestion` ni `pdf` → `/info` par la fonction utilitaire ;
`/gestion/*`, `/fichiers/*`, `/html2pdf`, `/proxy` (`sgFzRelais` / `sgFzFetch`) par la fonction utilitaire ; `sgFzFetch` lit
`Content-Type` pour le type SERVI (un règlement est reconnu à `application/pdf`) et `X-Relais-Type` (exposé) pour le type
d'origine, si besoin.
**DeltaSub.html (F4)** — `ch03dAnnexeMac` (`/openpath`, `/revealpath`) par une fonction utilitaire (même clé `sg_cle_7788`) ;
le refus de type (403 `type`) porte un message à afficher.

## 8. Mise en service sur le Mac Studio
Relancer le serveur (`python3 -I fact_backup_server.py` ; le lanceur `Lancer_serveur_sauvegarde.command` le fait). L'app
d'ouverture de session `~/Applications/Serveur Sauvegarde Facturation.app` (hors dépôt) doit lancer `python3 -I`. À la première
utilisation, une fenêtre d'autorisation par origine (pages ouvertes par double-clic, NAS, aperçus). Les anciennes copies du
serveur rangées dans le dossier de l'app (`fact_backup_server_backup_*.py`, `fact_backup_server_conflict_*.py`) ont les anciennes
failles : ne jamais les lancer (à déplacer hors du dossier).

## 9. Limite connue — GRAVE, à trancher (relecture du 09.12.2026)
1. **Dans Chrome, toutes les pages file:// partagent la même mémoire (`localStorage`) et donc la même clé `sg_cle_7788`.** Une
   fois Facturation ou SUBGestion autorisés par double-clic, TOUT autre fichier HTML ouvert depuis le disque dans le même Chrome
   (pièce jointe d'un e-mail, fichier déposé sur le partage du NAS, accessible en écriture à tous) relit la clé SANS fenêtre et
   obtient ce que la clé donne : sauvegardes Facturation (`/latest`, `/list`), base de gestion (`/gestion/liste`, `/gestion/lire`)
   et fichiers joints (`/fichiers/lire`), PDF du bureau, écritures (`/save`, `/pdf`, `/gestion/sauver`), brouillons Mail,
   `/html2pdf`, relais. Ce que le serveur a réduit (reprise du 09.12.2026) : plus de lecture silencieuse des fichiers des dossiers
   de projets (seulement les annexes déjà autorisées ; le reste demande une fenêtre qui nomme le fichier) ; la fenêtre d'appairage
   de `null` dit désormais que TOUTES les pages HTML ouvertes depuis le disque partagent l'autorisation. **Aucune défense côté
   serveur ne peut distinguer Facturation d'un autre fichier file://** (même origine `null`, ni Referer, ni chemin).
   → **Solution durable proposée (variante 7 de l'audit, décision de l'orchestrateur / de Paulo)** : servir les apps par le
   serveur lui-même (`http://127.0.0.1:7788/app/Facturation.html`, `/app/SUBGestion3.html`, liste blanche, pas de liste de
   dossier), admettre l'origine `http://127.0.0.1:7788` et REFUSER `null`. Préalable : déplacer les données du navigateur de
   l'origine file:// vers http://127.0.0.1:7788 (localStorage `sa_*`, IndexedDB « DeltaSub » / « SUBGestion ») par Exporter /
   Importer, et ouvrir les apps par un lien (ou une petite app) plutôt que par double-clic. Travail des groupes F3 / F4 / F5 +
   ce serveur ; non fait sans décision.
2. L'origine `null` est aussi celle des cadres « sandbox » de n'importe quel site : un site ouvert dans le navigateur peut faire
   apparaître la fenêtre d'autorisation. Il n'obtient rien tant que l'utilisateur ne clique pas « Autoriser » ; mais rien ne
   distingue sa fenêtre de celle de Facturation. Après un clic sur « Refuser » : attente 1, 5 puis 15 min pour `null` (la page
   légitime l'est aussi ; le message 429 le dit et invite à fermer la page qui demande) ; une fenêtre laissée sans réponse
   n'arme qu'une pause d'1 min.
