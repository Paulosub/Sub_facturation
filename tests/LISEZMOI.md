# Tests de SUBGestion

Tests écrits selon la méthode « test d'abord » (skill tdd de Matt Pocock) : un défaut de comportement = un test qui échoue
(rouge, constaté), puis la correction minimale (vert), puis le suivant. Jamais tous les tests d'abord. Les valeurs attendues
viennent du contrat, de la spec ou d'un littéral, jamais d'un calcul refait comme le code.

## Lancer

```sh
python3 -I tests/lancer.py            # tous les tests (tests/test_*.py)
python3 -I tests/lancer.py nas        # seulement ceux dont le nom (fichier, classe ou test) contient « nas »
```

Python 3.9, bibliothèque standard seulement. Résumé en français à la fin ; code de sortie 0 si tout passe.
Durée : environ 31 min (745 tests au 11.12.2026) ; un seul groupe : ajouter un motif.
Variables : `SG_BASE_TEST` (base de test, défaut `/tmp/subgestion_apercu/base_test.json.gz` ; un seul test s'en sert, `ComptesOrdinaires`, sauté sans elle), `SG_CHROME` (chemin de Chrome).

## Coutures retenues (décision de Paulo, 09.12.2026) — et seulement elles

1. **Serveur du NAS par HTTP**, sur une COPIE locale de `serveur_deltasub.py` (127.0.0.1, port libre, base temporaire,
   page SUBGestion3 construite hors du dépôt, mode bureau).
2. **Serveur du Mac par HTTP**, sur une COPIE locale de `fact_backup_server.py` (dossiers temporaires ; les fenêtres du Mac
   — `osascript` — et la commande `open` sont simulées : c'est la frontière du système).
3. **L'app dans un Chrome sans fenêtre** : ce que voit chaque profil (profil temporaire, téléchargements refusés). Tout appel d'une
   page au port 7788 (quel que soit l'hôte écrit, tous les onglets) est envoyé par Chrome à l'outillage (`--host-rules`) : retenu
   (pour la page, serveur injoignable), ou transmis à une COPIE du serveur du Mac (`nav.vers_mac(mac)`). Le vrai serveur du Mac
   n'est jamais joint : ni appairage, ni fenêtre sur le Mac de Paulo.

Aucun test sur les PDF ni sur `nas/nettoyer.py`, aucun test de fonction interne : on passe toujours par HTTP ou par la page.

## Fichiers (au 11.12.2026 ; le détail de chacun est dans son en-tête)

| Couture | Fichiers | Ce qui est vérifié |
|---|---|---|
| (1) NAS | `test_nas_session`, `test_serveur_mode`, `test_serveur_origine`, `test_serveur_activation`, `test_serveur_mdp`, `test_serveur_refus`, `test_serveur_kv`, `test_serveur_chantier`, `test_serveur_donnees_perso`, `test_serveur_salaires`, `test_serveur_faisa`, `test_serveur_controle_heures`, `test_serveur_heures_frais` | session obligatoire, mode bureau du conteneur, origine des écritures (http du réseau local : `Origin` seul ; adresse https sans `Sec-Fetch-Site` refusée, admise avec `same-origin` ; `Origin` en http sur une connexion https refusée ; derrière un relais, avec ou sans `X-Forwarded-Host`, autre port refusé), code d'activation (usage unique, 7 jours, code faux ou compte inconnu : même réponse, nouveau code, annulation, mot de passe refusé sans perdre le code, compte désactivé, ancien mot de passe valable jusqu'à l'emploi du code puis remplacé, sessions fermées, limites de 5 essais par compte et 10 par adresse), mots de passe (clé « identique » ; remise par l'administrateur refusée sur la base du bureau, même pour son propre compte ; base d'essai du Mac avec sessions : remise refusée pour un compte qui a déjà un mot de passe, permise sans mot de passe), refus et leurs messages (nom de compte bloqué ; réglage système refusé en nommant le droit manquant), données Facturation selon le profil (refus ponctuel sans « lecture seule » ; un contrat ou un numéro d'affaire écrit par le chef de projet ne lui ouvre jamais les factures, contrats et PV d'une autre affaire), droit « chantier », données personnelles des collègues (R4 : comptes réduits, n° AVS, naissance, soldes, adresse privée, comptes bancaires, heures dues — chef de projet ET collaborateur), adresse des sources de Parcelle & règlements (R5), contrôle des heures d'un chef de projet (inscription d'une collègue sur son affaire : approuvée ; absence non servie : refusée), heures et notes de frais sans le contrôle (celles des collègues ni créées, ni modifiées, ni supprimées, quel que soit le niveau « toutes » / « tous » ; période bloquée ; « facturable », « facturé », « remboursé » ; inscriptions facturées ; « Taguer les heures » : sa seule date ; sa note sur une affaire quittée), montants liés aux salaires réservés à l'administrateur même avec tous les droits au plus haut (`/api/couts`, taux internes, coût de revient, contrats de travail, coûts horaires de la planification), aucun compte bancaire au collaborateur (annuaire, QR-factures, contrôle des coûts et ses PDF, factures et bons déposés, Facturation), champs cachés gardés quand il modifie le document, fichier caché ni remplacé ni supprimé, présentations de la liste « Comptes d'entreprise » servies |
| (2) Mac | `test_mac_cle`, `test_mac_chemins`, `test_mac_annexes`, `test_mac_pdf` | clé et appairage ; chemins (forme unique d'un chemin écrit dans une autre casse, avec l'autre forme des accents — NFC / NFD — ou sous `/System/Volumes/Data` : ouvrir, copier, sauvegarder dans un dossier choisi ; fichier absent sous une autre écriture : 404 comme la forme normale, sans passer par l'attente des fenêtres) ; annexes (fenêtres, types, ordre des refus), PDF reçus et page imprimée |
| (1)+(2) | `test_relais` | les deux relais internet suivent les mêmes règles (une classe commune, une sous-classe par serveur) |
| (3) app | `test_app_ouverture`, `test_app_sans_vrai_mac`, `test_coquille_bureau`, `test_coquille_refus_kv`, `test_moteur_bureau`, `test_moteur_feuille`, `test_moteur_verrous`, `test_moteur_dates`, `test_moteur_injection`, `test_moteur_mdp`, `test_moteur_annexes_mac`, `test_facturation_serveur_mac`, `test_facturation_injection`, `test_coquille_taches`, `test_coquille_feuille_mois`, `test_coquille_dates`, `test_coquille_analyse_heures`, `test_coquille_saisie_rapide`, `test_coquille_salaires` | ouverture sans données, aucune page d'essai ne joint le vrai serveur du Mac, coquille et moteur en mode bureau selon le profil (déconnexion ; essai sans écriture, aussi pendant le chargement du cadre Facturation et pour toutes les clés partagées ; droits), accès aux écrans de Réglages par le menu, la recherche ⌘K et une demande directe, refus ponctuel de `/api/kv` (annulé, expliqué, pas renvoyé), modification d'un autre poste relevée même pendant l'ouverture d'un document, Approuver / Refuser de la feuille d'heures (pas en période bloquée), verrous d'ouverture pendant et après l'essai (pose, levée d'un vrai verrou, sortie ; verrou posé ailleurs pendant l'essai, puis sortie, avec et sans sondage), valeur enregistrée qui n'est pas une date affichée telle quelle (fiche contact, « Taguer les heures », factures dans la page du projet), texte piégé jamais exécuté (R5 : dates, monnaie, statuts, listes des contrats et des factures — page seule et cadre du poste du bureau —, carnet d'adresses), mot de passe long tapé, remise d'un mot de passe existant sur la base d'essai du Mac (raison du serveur affichée), Facturation face au serveur du Mac, message d'attente du Mac pour une annexe, tâche « en traitement » comptée partout (liste En cours, pastille, Cockpit, vue d'ensemble Projets, tuile de la page du projet, délai passé en rouge), clic droit sur une ligne du mois de la feuille d'heures selon le profil, analyse des heures d'affaires (statuts et modification des inscriptions des collègues : ce que le serveur accepte, et seulement cela ; projets proposés), Administration ▸ Contrôle des heures (période bloquée), saisie de temps rapide (soi seulement), compte lié à deux fiches (projets des deux), chef de projet en essai et connecté sans coût de revient, marge ni alerte de coût (tableau de bord, Cockpit et ses propositions, balayage de tous les écrans permis avec tous les droits au plus haut), collaborateur sans IBAN ni facture ou bon déposé, colonnes de la liste « Comptes d'entreprise », libellés de Profils et accès |

Ajoutés les 10 et 11.12.2026 :

| Couture | Fichier | Ce qui est vérifié |
|---|---|---|
| (1) NAS | `test_serveur_concurrence` | demandes qui se croisent : mot de passe, code d'activation |
| | `test_serveur_cookie`, `test_serveur_inactivite`, `test_serveur_journal` | cookie de session, fin de session sans activité, journal de sécurité |
| | `test_serveur_dernier_administrateur` | le dernier administrateur qui peut se connecter n'est jamais retiré ; commande locale de secours |
| | `test_serveur_identifiants` | aucun code de page dans un identifiant (enregistrement, import) |
| | `test_serveur_import` | import d'une base : administrateur gardé, données de Facturation gardées ou reprises, et dit, fiche absente du fichier jamais recréée par une page restée ouverte |
| | `test_serveur_pv` | PV d'un collaborateur : un PV, une section ou une ligne qu'il n'a pas ajoutés ne disparaissent pas (même s'il s'en dit l'auteur ; le texte d'une ligne, lui, reste modifiable, marqué à son nom), tout changement arrivé sans sa marque la reçoit du serveur, une marque à valider ne s'efface pas, un PV envoyé ne change plus |
| | `test_serveur_affaires` | affaire au contenu caché à ce profil : suppression refusée |
| | `test_serveur_envoi_groupe`, `test_serveur_verrous`, `test_serveur_sauvegardes` | envoi d'un élément avec son contenu, verrous d'ouverture, copies horaires et leur état |
| | `test_serveur_perimetre` | affaire attribuée ou retirée pendant la séance, contrat ou PV rattaché à une autre affaire : tout arrive ou repart sans rechargement ; conflit au lieu d'une suppression |
| | `test_serveur_valeurs` | nombres impossibles (NaN, infini), fiche enregistrée sous un autre identifiant que le sien : refusés |
| | `test_serveur_taches` | tâches : réglage et notes sur autorisation, propres tâches du collaborateur, auteur établi par le serveur, état posé par le chef de projet gardé |
| | `test_coquille_taches_collaborateur` | (app) « Nouvelle tâche » du collaborateur, projets proposés, lecture seule annoncée, notes des autres, tâche annulée, case d'autorisation |
| | `test_serveur_regles` | état des heures, contenu et dépôt des fichiers, affaire cachée (notes, suppressions), version jointe à un conflit, indice émis du planning, connexion en clair, compte désactivé / renommé / supprimé puis rétabli, réglages du bureau, signatures, comptes bancaires, relais public refusé |
| | `test_reprise_noms_internes`, `test_reprise_provenance` | fichiers préparés par les outils de reprise : rien d'interne servi ; saisies du bureau gardées à la reprise suivante |
| (1)+(3) | `test_coquille_saisie_heures` | fenêtre d'une saisie d'heures, en colonnes (22.12.2026) : ce qui est choisi est ce que le serveur reçoit, suite de la dernière saisie, champ obligatoire, chevauchement, phase terminée, vacances |
| (1)+(3) | `test_coquille_fiche_projet` | fiche projet ▸ Vue d'ensemble, calendrier des heures (22.12.2026) : contrat comparé à toutes les heures du mandat, mois du dépassement, projet sans heures prévues ; onglet Contrat : graphique honoraires / travail / factures, hors taxes, sans facture annulée ni note de frais ; contrats sans montant, sans répartition par phase ou aucun contrat : pas de marge inventée, étiquette juste |
| (1)+(3) | `test_coquille_admin` | Données & sauvegarde, import, heures dues, bouclement, liens contrat ↔ projet |
| | `test_coquille_validation` | À valider : décision sur ce qui est affiché, liste tenue à jour |
| | `test_coquille_poste_partage` | poste partagé : rien du compte précédent, page de connexion comprise |
| | `test_coquille_synchro`, `test_coquille_profils_fonctions`, `test_coquille_injection` | données Facturation entre postes (stockage du poste trop petit : rien n'est remplacé au bureau ; réponse perdue ; deux onglets), ce que chaque profil peut faire (documents du chantier : création et saisie selon « Chantier » et « Projets modifiables » ; tuiles grisées de la page du projet, `GRISEES`), textes piégés |
| | `test_coquille_envois`, `test_moteur_soumission` | saisie gardée et envoyée d'elle-même après une coupure (ou à la déconnexion), deux saisies rapprochées sans faux conflit ; soumission : date tapée au clavier |
| | `test_moteur_reseau_lent` | liaison lente et un seul poste, gestes faits avant la réponse du serveur (écritures du contrôle des coûts, fiche modifiée puis rouverte, options d'une estimation, PDF validé puis commenté) |
| | `test_coquille_montants` | honoraires et frais séparés partout (note de frais, facture de frais seuls), contrat à TVA 0 %, note de frais en monnaie étrangère |
| | `test_coquille_nouvelle_affaire` | une affaire créée reçoit des heures : phases et activités du dossier standard ; réponse du serveur perdue puis second clic : rien n'est créé deux fois |
| | `test_facturation_bureau` | Facturation à deux postes : conflit dit une fois, numéro et acomptes d'une facture neuve, chef de projet compris, facture renumérotée et modifiée avant la réponse du serveur |
| | `test_moteur_affaires`, `test_moteur_conflits`, `test_moteur_couts`, `test_moteur_fenetres`, `test_moteur_session` | suppression d'une affaire, deux postes sur la même fiche, auteur d'une modification, double-clic, saisie gardée sans réponse du serveur |
| (3) app | `test_moteur_base_locale`, `test_moteur_commande`, `test_moteur_modeles` | base locale à deux onglets et import, document « Commande », documents types |
| | `test_version1_accueil` | SUBGestion version 1 : l'accueil n'annonce aucune protection qui n'existe pas |
| | `test_facturation_contrats`, `test_facturation_donnees`, `test_facturation_factures`, `test_facturation_pv` | calcul d'honoraires, exports et sauvegardes, factures et deux onglets, PV de chantier |

Ajouter un test : choisir la couture, réutiliser `outillage.py` (bases fictives, poste du bureau, gestes, page Facturation, page
appairée, compte activé… y sont déjà), constater le rouge sur le code d'avant, puis corriger. Une préparation, un script de page ou un geste
qui revient dans deux fichiers va dans `outillage.py` (et dans ce mode d'emploi) ; **un fichier de test n'en importe jamais un autre**. Test
écrit après le code (comportement déjà juste) : le voir échouer une fois sur une copie du dépôt où la règle est retirée.

**Des gestes, et ce que l'app montre.** Un test ouvre un écran par le menu de gauche (`ouvrir_par_le_menu`), la recherche ⌘K
(`ouvrir_par_la_recherche`) ou la page du projet (`ouvrir_dans_le_projet`), clique, tape, et lit l'écran, les messages affichés ou la réponse
du serveur (`p.adm`, `p.kv`, `p.verrous`).

**Appels internes de la page** (`go()` — `ouvrir_ecran` —, `DS`, `SGESSAI`, stockage du cadre Facturation) : **pour le décor seulement, jamais
pour ce qui est vérifié**, et seulement quand aucun geste ne le permet sans fragiliser le test. Chaque emploi dit pourquoi dans un commentaire
« décor ». Cas admis aujourd'hui :
- `ouvrir_ecran(vue)` (`go()`, l'unique porte de la navigation) : demander un écran qu'aucun menu ne propose — refus d'un écran (`acces`),
  écran sorti du menu, balayage de tous les écrans, propositions du Cockpit pendant un essai ; ce qu'on vérifie reste l'écran affiché ;
- écrire une donnée dans le stockage du poste ou du cadre (`localStorage`, ce que fait Facturation à chaque enregistrement) : état qu'aucun
  geste ne crée (deux contrats du même identifiant) ou clés dont l'écran n'est pas ouvert au profil ;
- attendre, avant le geste testé, que la page ait relevé une donnée d'un autre poste (`DS.get`, `localStorage`) ;
- `SGESSAI.appliquer` : une seule fois, pour entrer dans l'essai avant l'envoi différé (700 ms) d'une modification.
Lire le stockage local du poste est en revanche une vérification permise quand la règle porte sur lui (« rien ne reste sur le poste »), et de même la mémoire de
la page quand la règle porte sur elle et que l'écran ne peut pas la montrer (`test_coquille_poste_partage` : ni profil, ni taux du compte précédent gardés par un onglet).

**Attendre une condition, jamais une durée.** `outillage.attendre_que(valeur, condition, delai)` relit `valeur()` jusqu'à ce que
`condition` soit vraie et rend la dernière valeur, que le test affirme ensuite (message utile en cas d'échec) ; côté page, une boucle
qui attend l'élément ou le texte attendu. Un geste n'attend rien après coup : le suivant attend sa cible (8 s au plus). Seule
exception : une ABSENCE (« aucun code n'est créé », « la fenêtre n'apparaît pas ») — `attendre_que` avec pour condition ce qui ne doit PAS arriver : le délai est alors la fenêtre d'observation, arrêtée dès que l'anomalie
se voit. Pas de `time.sleep` ni de `setTimeout` de durée fixe avant une vérification.

## Règles

- **Aucune donnée réelle dans `tests/`.** Les tests fabriquent leurs données fictives (`outillage.base_fictive()`,
  `COMPTES_FICTIFS`) ou lisent la base de test HORS du dépôt (`SG_BASE_TEST`) ; sans elle, le test est sauté.
- Tout ce qui est créé (copies des serveurs, bases, profils de Chrome, pages construites) l'est dans le dossier temporaire du
  système, jamais dans le dépôt, et retiré à la fin (`outillage.arreter_tout()`, appelée par le lanceur et à la sortie).
- Ports : toujours libres, choisis à la volée ; jamais 7797 (aperçu de Paulo) ni 7788 (vrai serveur du Mac).
- Jamais le vrai NAS, jamais le vrai serveur du Mac, jamais l'aperçu de Paulo.
- Aucun nom interne ni mention de l'ancien logiciel dans les tests.

## Outillage (`tests/outillage.py`)

### Commun
- `dossier_temp(prefixe)` ; `port_libre(exclus=())` ; `port_concepteur()` ; `arreter_tout()` ; `q(texte)` (paramètre d'adresse).
- `attendre(condition, delai)` : pour PRÉPARER (lève `TimeoutError`) ; `attendre_que(valeur, condition=bool, delai=20)` : pour
  VÉRIFIER (rend la dernière valeur lue, voir plus haut).
- `construire_page()` → chemin de SUBGestion3.html construit hors du dépôt (une fois par séance) ; `construire_page("1")` : SUBGestion.html (v1).
- Bases fictives (dict à passer à `ServeurNAS`, `PosteBureau` ou `App`) :
  - `base_fictive()` : comptes `COMPTES_FICTIFS` (`admin`, `cdp`, `collab` : ID, USERID, mdp) ; `base_avec(project=[{"ID": …}], …)` : tables en plus ;
    `ajouter(base, table, *enregistrements)` ; `enregistrement(base, table, id)` (modifiable) ;
  - `fiche_liee(base, "cdp", staff_id, person_id, **champs)` : fiche de collaborateur liée au compte (« ses » heures, « ses » projets) ;
  - `jeu_de_privileges(base, "4,8;", "cdp")` : jeu de privilèges fictif donné au compte par une fonction (sans compte : présent, donné à personne) ;
  - `base_feuille(compte, jour=None)` : membre lié au compte, affaire « 88ESS » en cours dont il est collaborateur, une inscription d'heures
    (`STAFF_FH`, `PERS_FH`, `PROJET_FH`, `HEURE_FH`) ; `inscription(base, id, **champs)` : une autre, copiée d'elle ;
    `base_controleur(jour=None)` : le chef de projet a le contrôle des heures, une collègue a une inscription (`HEURE_COLLEGUE_FH`) ;
  - `base_controle_des_couts(mutations=[…], contrats=[…], paiements=[…])` : une affaire et son document (`PROJET_CC`, `DOC_CC`, `VARIANTE_CC`) ;
  - `verrou_d_un_autre_poste(table, doc)` : verrou d'ouverture d'une autre session (`AUTRE_SESSION`) ; `DROITS_AU_PLUS_HAUT` (Profils et accès).
- `base_test_chemin()` (ou None) ; `base_test_ou_sauter()` (lève `unittest.SkipTest`).
- `ClientHTTP(port, hote, origine, origine_get, sec_fetch_site, ip, entetes_defaut)` : `.get(chemin)`, `.post(chemin, corps)`,
  `.requete(methode, chemin, corps, entetes)` → `Reponse` (`.statut`, `.entetes` en minuscules, `.corps`, `.texte`, `.json`).
  Cookies gardés (`.cookies`). Dans `entetes`, une valeur `None` retire l'en-tête.

### (1) Serveur du NAS — `ServeurNAS(base="fictive"|"test"|None|dict|chemin, env=None)`
```python
nas = outillage.ServeurNAS(base="fictive").demarrer()   # base importée par --importer-base, puis serveur
nas.client()                         # comme un fetch de la page (Sec-Fetch-Site same-origin, Origin sur les POST)
nas.client(hote="x", origine=None, sec_fetch_site=None, ip="10.0.0.5")   # autre Host / pas d'Origin / autre poste
adm = nas.admin_fictif()             # essai.admin administrateur (commande locale) puis connecté
nas.administrateur(userid, mdp) ; nas.mot_de_passe(userid, mdp)          # commandes locales
cl = nas.connecter(userid, mdp, ip=None)
i = nas.creer_compte(adm, "essai.x", "Essai X", "EX") ; nas.donner_profil(adm, i, "cdp")
code = nas.code_activation(adm, i) ; cl = nas.activer("essai.x", code, "Nouveau-Mdp-2026!", ip="10.0.0.9")
cl = nas.compte_actif(adm, "collab", ip="10.0.0.21")   # compte fictif : profil (défaut : la clé), code d'activation, 1re connexion
st = nas.lier_staff(adm, appuser_id)                   # fiche de collaborateur liée au compte (ses heures et frais) → ID du staff
nas.donner_droits(adm, "cdp", {"contrats": "lecture"})  # Profils et accès : droits d'un profil
nas.kv(cl, "sa_affaires")                              # donnée Facturation partagée telle que servie à ce client ({"v", "ver"} ou {})
nas.deposer_kv(adm, "sa_contrats", [ … ])              # la remplace (un autre poste a enregistré)
nas.table(adm, "project")                              # table servie à ce client → {"9701": {"s": version, "v": valeur}}, sans les supprimés
nas.redemarrer(avance_jours=8)                         # même base, horloge du serveur avancée
nas.commit(cl, ops) ; nas.ids(adm, "project", 2) ; nas.commande("--importer-base", f, "--remplacer")
nas.lire_journal() ; nas.arreter()
```
Les échecs de connexion sont comptés par adresse : utiliser `ip=` (X-Forwarded-For du relais local) pour simuler des postes.

### (2) Serveur du Mac — `ServeurMac(reponse="accepter", origines=(), env=None)`
```python
mac = outillage.ServeurMac().demarrer()
cl = mac.client(origine="null")      # Origin sur toutes les requêtes ; .client(cle=…) pour une clé connue
mac.appairer(cl)                     # POST /appairer ; clé posée sur le client si accepté
cl = mac.page_appairee()             # client d'une page déjà appairée (AssertionError si refusé) ; page_appairee(origine)
mac.repondre("refuser")              # accepter | refuser | abandon | impossible (fenêtres suivantes)
mac.retarder(4)                      # les fenêtres suivantes restent ouvertes 4 s avant de répondre (0 : aussitôt)
mac.choisir("/chemin")               # réponse du sélecteur du Finder (/pickfile, /pickdir)
mac.fenetres(au_moins=0) ; mac.ouvertures(au_moins=1)   # appels d'osascript / de « open » reçus
mac.chemin("annexes", "a.txt")       # dossiers : sauvegardes, gestion, cles, annexes, tmp
```

### (3) L'app — `App(concepteur=True, base=None|"test"|dict)`, `Navigateur(taille="1500,1050")`
```python
app = outillage.App(concepteur=True).demarrer()   # port d'aperçu → Concepteur ; concepteur=False → Administrateur
app.etat                             # « pret » (données) ou « vide » (écran d'import)
app.profil() ; app.evaluer("expression JS") ; app.erreurs_js() ; app.messages() ; app.recharger()
app.nav.capturer(fichier) ; app.nav.choisir_fichier("input[type=file]", f) ; app.nav.taper("expression du champ", texte)
app.nav.frapper("2", "8", "Tab")     # vraies touches, une à une au rythme de la main, dans le champ qui a le curseur
b = nav.onglet(url)                  # second onglet du même Chrome (cookies et stockage local partagés) ; b.arreter()
b = app.second_onglet() ; b.fermer_onglet()             # l'app ouverte deux fois sur la même base locale
nav.couper("*/api/kv*") ; nav.couper()                  # ces adresses ne répondent plus ; réseau rétabli
nav.hors_ligne(True) ; nav.hors_ligne(False)            # tout le réseau du navigateur
```

### Gestes de la coquille — `GestesDeLaCoquille` (communs à `App` et `PosteBureau`)
```python
p.ouvrir_par_le_menu("h-saisie") ; p.ouvrir_par_la_recherche("Contrôle des coûts")   # AssertionError si pas proposé
p.ouvrir_dans_le_projet("88ESS", "Suivi du projet", "Notes")      # Mes projets ▸ l'affaire ▸ groupe ▸ tuile
p.dans_le_menu(vue) ; p.resultats_de_recherche("99FAC")           # ce que l'app propose à ce profil
p.acces("nx-parametres", "Paramètres système")                    # {"menu": …, "recherche": …, "ecran": …}
p.cliquer(".dlg button", "OK") ; p.dialogue("Nouvelle note", "OK", delai=20)
p.texte("attendu") ; p.message("rien n’est enregistré") ; p.messages_affiches() ; p.oublier_les_messages()
p.essai("cdp", membre=None) ; p.quitter_essai()                   # Profils et accès ▸ « Voir l'app comme… » ; bandeau orange
p.ouvrir_controle_des_couts() ; p.liste_des_ecritures("Paiements", "acompte fictif")
p.choisir_une_base("base.json.gz", octets)                        # Données & sauvegarde ▸ Importer : fichier choisi, la question s'affiche
p.marquer_envoye("99DEP")                                         # dans le cadre Facturation : liste des contrats ▸ « envoyé »
p.sonde_piege("x-piege", "texte attendu")                         # {"execute", "image", "texte"} : R5
p.geste("await G.droit('#main td','Lot'); …")                     # suite de gestes ; G = window.__geste :
#   attendre, trouver, trouve, cliquer, double, droit, icone, saisir, touche, insister, menuDe, dialogue, affiche (voir _JS_GESTES)
```
`messages_affiches()` relève chaque message au moment où il s'affiche : le texte du bandeau reste dans la page une fois effacé.

`evaluer` attend les promesses et lève `outillage.ErreurJS` si l'expression lève une exception. `essai` et `quitter_essai`
attendent le bandeau d'essai (posé ou retiré) et le cadre Facturation rechargé.

Port 7788 (vrai serveur du Mac) : `nav.appels_bloques()` → appels retenus (« MÉTHODE chemin ») ; `nav.vers_mac(mac)` → appels
transmis à la copie (en-tête Host récrit pour elle), `nav.vers_mac(None)` → de nouveau retenus. Vaut pour tous les onglets du
navigateur. Pages servies : `ServeurPages({"nom.html": chemin}, port=None)` (`.url(nom)`, `.origine`, `.ecrire(nom, texte)`).

### (1)+(3) Poste du bureau — `PosteBureau(base="fictive", reseau=None)` (reseau : comme `ServeurNAS`, frontière simulée)
Copie du serveur du NAS (« essai.admin » administrateur) + Chrome connecté comme un poste du bureau. `p.adm` = second administrateur
fictif (`COMPTE_VERIF`, créé par l'API) pour regarder le serveur par HTTP (la connexion du navigateur ferme les autres sessions de son
compte).
```python
p = outillage.PosteBureau(outillage.base_feuille("cdp")).demarrer("cdp")     # compte au profil du même nom, connecté
p = outillage.PosteBureau(base).demarrer() ; p.compte("cdp", "cdp") ; p.connecter("cdp")     # en deux temps (réglages entre les deux)
p.kv("sa_affaires") ; p.verrous() ; p.poser_verrou_ailleurs("costcontroldocument", doc) ; p.cles_poste()
p.ralentir(900) ; p.ralentir(0)                       # chaque enregistrement met 0,9 s de plus pour arriver au serveur ; normal
p.perdre_une_reponse() ; p.relever()                   # l'enregistrement suivant arrive, sa réponse se perd ; relevé fait maintenant
p.valider_deux_fois("Nouvel apport", "Enregistrer", releve=False)   # réponse perdue, la fenêtre reste, second clic → messages « autre poste » (aucun attendu)
p.menu_de_l_inscription(HEURE_FH) ; p.menu_de("sélecteur") ; p.editeur_des_couts_ouvert()
b = p.second_onglet() ; b.fermer_onglet() ; p.arreter()           # plus les gestes ci-dessus
```

### (2)+(3) Page Facturation face au Mac — `PageFacturation()`
```python
page = outillage.PageFacturation().demarrer()
mac = outillage.ServeurMac(origines=(page.origine,)).demarrer()
page.ouvrir(mac)                     # appels de la page au 7788 → cette copie ; profil sans clé ; page prête
page.importer({ … })                 # Import / Export ▸ « Depuis un fichier », confirmé ; page rechargée sur ces données
page.ouvrir_carte("Affaires", "Adresses") ; page.faire("await G.cliquer('.rw','Société');") ; page.evaluer(js)
page.affiche("texte") ; page.message() ; page.visible() ; page.fichier("autre.html", texte) ; page.arreter()
```
`affiche`, `message` et `visible` ne rendent que ce qui est vraiment à l'écran (bandeau effacé : rien). `page.ouvrir(None)` : Mac injoignable.

### Réseau simulé pour les relais internet — `ReseauSimule(noms, site, pages)`
Frontière du système pour `/api/proxy` (NAS) et `/proxy` (Mac), sans internet : un faux site https tourne dans le processus des
tests (127.0.0.1, certificat d'essai fait par `openssl`) ; dans la COPIE du serveur seulement, un prélude (placé dans son lanceur)
détourne la résolution DNS des noms donnés, envoie `<adresse du site>:443` vers le faux site, refuse toute autre adresse détournée
(jamais internet) et ajoute le certificat d'essai à la confiance de `ssl`. Le LibreSSL du Mac ne lit pas `SSL_CERT_FILE` : d'où
le prélude.
```python
reseau = outillage.ReseauSimule(
    noms={"doc.essai-relais.ch": ["1.2.3.4"], "prive.essai-relais.ch": ["192.168.1.20"]},   # résolution simulée
    site=("1.2.3.4",),                                  # adresses qui mènent au faux site (les autres : injoignables)
    pages={"/a.pdf": (200, {"Content-Type": "application/x-pdf"}, b"%PDF-...")}).demarrer()
nas = outillage.ServeurNAS(reseau=reseau).demarrer() ; mac = outillage.ServeurMac(reseau=reseau).demarrer()
reseau.requetes() ; reseau.arreter()
```
Exemple : `tests/test_relais.py` (mêmes cas pour les deux relais : une classe commune, une sous-classe par serveur).
