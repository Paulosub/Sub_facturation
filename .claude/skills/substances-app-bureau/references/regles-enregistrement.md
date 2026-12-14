# Règles d'enregistrement, de droits et de montants (11.12.2026)

Complète `architecture.md`. Issues des trois tours d'attaque et d'essai de la vague 2 bis (113 défauts confirmés, corrigés test d'abord).
Chaque règle a son test (nommé) : lire la règle avant de modifier le code cité, relancer le test après.

## Serveur du NAS

- **Affaire attribuée ou retirée pendant la séance (11.12.2026, `test_serveur_perimetre`)** : le serveur note les projets visibles de chaque compte quand ils changent (table `perimetre`, `_sg_perimetre`, lue par `sg_contexte`). `/api/changes` rend alors toute l'affaire entrée, ou la retire du poste (`sg_contexte_avant`, `sg_entrees`), avec les vraies versions. `/api/kv` : la version d'une donnée servie en partie (`SG_KV_PARTIELLES`) est propre au compte (`sg_kv_ver` : la sienne, celle du changement de périmètre, ou celle d'un changement de rattachement `_kv_rattache` — lien contrat-projet, numéro d'affaire, affaire d'un contrat). Un enregistrement fait d'après une version plus ancienne, ou sans version, est un conflit 409 que la page réunit, jamais une suppression. Toute nouvelle donnée Facturation filtrée par projet va dans `SG_KV_PARTIELLES`. `/api/snapshot` annonce aussi, vides, les collections rattachées à un projet : la page ignore une collection absente de son premier chargement.
- **Valeurs refusées par le serveur (400, `test_serveur_valeurs`)** : NaN, Infinity ou nombre trop grand (`lire_json`, jamais `json.loads`, pour ce qui vient d'un poste ou d'un fichier) ; champ `ID` différent de l'identifiant de l'opération ; inscription d'heures sans vraie date, pour les profils autres qu'administrateur (`_sg_jour`).
- **Affaire d'une fiche** : l'identifiant (`SG_ID_PROJET`, `SG_ID_DOCUMENT`) et le dossier d'un fichier comptent autant que `PROJECT_ID` (`_sg_projets_designes`). Une nouvelle collection dont l'identifiant est celui du projet ou du document s'ajoute à ces listes.
- **Autres règles** : le caractère interne d'une affaire (case, numéro, titre) n'est changé que par l'administrateur. Fichiers `Construction/…` et `cocodoc` selon le droit « chantier » ; dossiers `Contracts` et `FeeCalculations` selon « contrats », `Invoices` selon « factures ». Collègue sans adresse privée à part : son contact est réduit au nom, à la société et à la fonction. `sa_affaires` et `sa_affaires_statut` réduits aux projets visibles.
- Actif sur le NAS après dépôt et redémarrage du conteneur.

- **Fiche sans numéro d'affaire (11.12.2026, `test_serveur_chantier`)** : une collection dont les fiches ne portent pas `PROJECT_ID` doit être déclarée dans `serveur_deltasub.py`, sinon elle passe pour une donnée générale, servie à tous et modifiable avec le seul droit du chapitre. Deux tables : `SG_PARENTS` (la fiche nomme son parent : `soumissiondoc.DOCUMENT_ID` → `devisdocument`, lignes d'honoraires → `projectfeecalculation`) et `SG_DESIGNE` (c'est une autre fiche qui la désigne : montants d'un calcul, calcul d'un contrat, QR-facture et encaissement d'une facture).
- **Page ouverte = page rechargée (11.12.2026, `test_serveur_perimetre`)** : `/api/changes` retire ou apporte aussi les fiches dont la lecture change sans que l'équipe change. Table `perimetre` : affaires visibles, fiches de collaborateur reliées, affaires internes et personnel (`SG_AUTOUR`), par compte et par version. Table `rattachement` : affaire et champs `SG_CHAMPS_LECTURE` d'une fiche avant l'écriture qui les change. Toute nouvelle condition de `sg_garder` ou `sg_reduire` qui dépend d'un autre champ ou d'une autre donnée s'ajoute à l'une de ces deux listes.
- **Valeur rendue par `/api/kv`** : le serveur ne déplace aucun champ d'un objet (la page compare les textes) ; il remplace une valeur à sa place.

Rattachement des factures (_kv_poser, 11.12.2026) : un contrat supprimé, ajouté ou passé à une autre affaire avance la version de rattachement si une facture s'y rattache (contrat_id). Les pages ouvertes reçoivent ou perdent alors ces factures au relevé suivant, et un envoi fait avant ce relevé est un conflit (409), pas un refus.
Droit « Chantier : Lecture et modification » : sans effet sur un projet que la personne ne peut pas modifier (droit « Projets modifiables »). Le refus du serveur nomme le droit qui manque.

## Règles à cheval sur plusieurs fichiers

- **Tâches (11.12.2026, `test_serveur_taches`, `test_coquille_taches_collaborateur`)** : administrateur, Concepteur et chef de projet qui peut modifier le projet : tout. Les autres, et toujours le collaborateur, sur une tâche dont ils sont le responsable : `COLLABAUTORISE` (case de la fenêtre complète) = régler, rouvrir, notes à leur nom ; `PROPRE` (leur compte) = en disposer ; sinon lecture seule. Leur réglage va de « En cours » à « Réglée » et retour : une tâche annulée ou en brouillon garde son état (texte et notes permis sur la leur), seul l'administrateur ou le chef de projet la rouvre. `PROPRE` et « Créé par » sont posés par le serveur (`sg_tache_auteur`) ; `PROPRE` tombe dès que le responsable ou le projet change et ne revient pas. `USERNAME` ne donne aucun droit (tâches reprises). La page écrit `PROPRE` à l'identique, sinon une réponse perdue passerait pour un conflit.

- **Numéros de facture (11.12.2026, `test_serveur_kv`, `test_facturation_bureau`)** : `GET /api/kv` donne `numeros` {année: dernier n° d'ordre} de tout le bureau à qui peut créer des factures (« factures : validation » au moins), rien d'autre ; lu par `sgNumeroFacture` (`sg3_plus.js`) puis `faNumeroBureau` / `nextSeqForYear` / `faNumeroPris` (Facturation.html). À l'enregistrement, `sg_numeros_libres` (serveur) donne le numéro suivant à une facture NEUVE dont le n° « FA<année>.<n°> » est déjà pris ; réponse `numeros` [[id, envoyé, donné]], annoncée par `sgKvNumeros`. Jamais renumérotés : facture enregistrée, `num_manuel` (case « Manuel »), sauvegarde importée (`import:true`). Page et serveur se déposent ensemble.
- **`POST /api/kv` sans version** (`base` null) sur une donnée existante : 409 (conflit), pour tous les profils, administrateur compris.
- **Honoraires, frais, TVA** : une note de frais est un frais partout, cockpits de Facturation compris (`ckNoteDeFrais` ↔ `sgNoteDeFrais`) ; TVA d'un contrat dans la coquille : `sgTauxTva` (0 est un taux).
- **Suivi des offres** : date tapée au clavier enregistrée à la sortie du champ ou par Entrée ; aucun redessin tant que le curseur est dans une date (`X.redraw` enveloppé, `sg3_soumission.js`).
- **Essai des profils** : fichiers déposés retirés selon leur dossier (`fichierOk` ↔ `_sg_fichier_droit`).

- **PV de chantier** : le serveur marque lui-même au nom de la personne ce qu'un non-validateur change ou ajoute sans marque (`_a`, `_ent`, `_sup`), et remet une marque à valider qui manque à l'arrivée (`_sg_refus_pv` ↔ `pvMarque`, `pvMarqueEnt`). Tout nouveau geste du module des PV doit poser sa marque.
- **Offre marquée « envoyée » ou « signée »** par un chef de projet : la validation reste (`_sg_offre_marquee` ↔ `chSetContratFlag`). État retiré, offre annulée ou tout autre champ changé : à valider.
- **Déconnexion** : `sgEnvoyerTout` essaie aussi d'envoyer les saisies de `DS_ATTENTE` avant de poser la question.
- **Import d'une base** : les enregistrements absents du fichier restent notés comme supprimés (val NULL, nouvelle séquence) ; une page restée ouverte reçoit un conflit.
- **Fenêtre ou bouton qui crée des enregistrements** : identifiants pris par `sgIdsGardes()` (désormais dans DeltaSub.html), jamais par `DS.newIds` à chaque clic, et attribués avant les contrôles de doublon.
- **`bseq` explicite** : les écritures de la page elle-même ne comptent plus comme un conflit (`DS._bseq`) ; `bseq:0` = création seulement.

- **Documents du chantier (11.12.2026)** : créer ou modifier un devis, un contrôle des coûts, une estimation ou une soumission demande « chantier : écriture » ET un projet modifiable. Côté page, une seule fonction en décide : `sgChantierModifiable(p)` (`sg3_plus.js` ; `p.GLOBAL` = liste de tous les projets : au moins un projet modifiable), jumelle de `sg_refus_ecriture` (`SG_T_CHANTIER`). Ne plus tester `sgDroit('chantier','ecriture')` seul. `pickProject(titre, fn, ok)` : `ok` limite les projets proposés. `ch02aCalc` s'ouvre en lecture seule sans ce droit.
- **Données partagées (`SGKV`, 11.12.2026)** : `SGKV.fb[k]` = ce que le poste a VRAIMENT. Si le stockage est plein, ce n'est jamais la version du serveur, sinon l'envoi suivant remplace toute la liste du bureau. `SGKV.sansRep` = envois restés sans réponse (pas de faux conflit ensuite). Les marques d'un onglet ouvert sont redatées à chaque relevé ; un autre onglet ne les reprend qu'après 130 s (`SG_KV_DISPARU`). Facture renumérotée par le serveur : `sgKvNumeros(neuf, L, mien)` ne reprend que les champs changés par le serveur.
- **Frais en monnaie étrangère** : `pcAmount` est toujours en francs. Colonne « Montant CHF », monnaie par `pcMonnaie(r)` (« EUR · cours 0.9 »).

## Coquille SUBGestion 3

- **Écran qui enregistre de lui-même : `sgEnvoi(table, id, libellé, valeur, {delai, suite})`** (sg3_plus.js), jamais `DS.save` suivi d'un redessin. Un envoi à la fois par enregistrement ; la valeur est aussitôt celle de `DS.get` ; sans réponse du serveur : « Pas encore enregistré », puis renvoi (`dsAttendre`) ; conflit : version du serveur ; refus : valeur d'avant rétablie. Résultat et `suite(r)` : {ok | attente | conflit | refus}. `sgEnvoiVider(table, id)` avant de supprimer ou d'imprimer. La valeur part d'une copie qui porte la version lue ({...r}, ou JSON + `dsLu`). Employé par : contrats d'entreprise, conditions générales, Parcelle & règlements, coût de revient, profils et accès, surfaces et volumes.
- **« Autre poste » n'est dit que pour un 409** : `DS.commit` marque aussi `conflict` sur un 401 et un 403 (`e.statut`).
- **Planning** : modifications affichées aussitôt (`u.opt`) et enregistrées l'une après l'autre ; rien n'est redessiné tant qu'une barre est tenue (`sgPlanningTenu`, appelée par la page du projet).
- **Honoraires et frais d'une facture** : seule règle `sgNoteDeFrais` / `sgFactHon` / `sgFactFrais` (sg3_plus.js) ; une note de frais est un frais, net 0 = 0. Même règle à tenir dans `ckTTC` (Facturation.html).
- **Nouvelle affaire** : dossier standard du bureau posé à la création (`sgEpOrga(null,{std:1}).ops(id)`), aussi à l'enregistrement d'une affaire ni terminée ni archivée qui n'a ni phase ni activité.
- **Données Facturation partagées** : liste inconnue de la page = version 0 envoyée (409, puis réunion) ; `sgKvEcrire` rend faux si le stockage est plein (`SGKV.plein`, bandeau, nouvel essai à chaque relevé) ; le relevé n'écrase pas la marque `sg3_kv_att:` d'un autre onglet (`sgKvAilleurs`).

Écrans de la coquille qui enregistrent une saisie (11.12.2026, aides dans `sg3_plus.js`) :
- Champ enregistré à la sortie : `sgEnvoi(table, id, libellé, valeur)`, puis `sgRedessinerSaisie(vue)`. Jamais `await DS.save` suivi de `go(vue)` : la frappe suivante est perdue et l'écran quitté revient seul.
- Champ date : `sgDateSaisie(champ, noter)`, jamais `onchange` seul. Chrome donne une date dès le premier chiffre de l'année.
- Redessin après une saisie : `sgApresGeste(f)` attend la fin du clic en cours.
- Fenêtre qui crée des enregistrements : `const ids=sgIdsGardes()` à l'ouverture, puis `ids(table, nombre | [clés])` au lieu de `DS.newIds`. Un second clic après une réponse perdue ne crée rien en double.
- Bandeau Facturation : `sgKvBandeau(msg, genre, cle)`. Genre `true` (erreur) ou `'garde'` : reste jusqu'à la fermeture par la personne.
- Parts des phases d'un contrat : `sgContratParts(c).K`, jamais `c.phases` directement (contrats en plusieurs parties ; règle de `faParties`, Facturation.html).
- Outils PDF du cadre Facturation : toujours `await SGDS.ressources()`, jamais gardés par un bloc. Le cadre est refait après « Actualiser », la modification d'un autre poste ou un essai de profil.
- Contrat d'entreprise : champ `OFFRE_TTC` {ht, tva, ttc} = total de l'offre reprise, valable tant que le HT et le taux ne changent pas.

- **Hors taxe d'une facture** (11.12.2026) : `sgTauxFacture(f, contrat)` de `sg3_plus.js`, jamais le taux actuel du contrat. Ordre : taux porté par la facture (10 au plus ; au-delà, c'est un montant en francs des factures reprises), 0 pour un contrat sans TVA, taux légal à la date. Jumelle de `faFiger` / `faTvaLegale` (Facturation.html).
- **Coût des travaux d'un contrat** : `sgTravauxTTC`. Case « non inclus » cochée (CFC 2, 5, 9) : le champ ne contient que la part incluse, le montant entier est dans `dsets ▸ gross`. Jumelle de `cfcRow` / `cfcPartialRow` (Facturation.html).
- **Avenant non signé** : `signedV` ne garde que les montants et les phases ; les parties d'ouvrage de la version signée se relisent dans `versions[].data` (`honSrc`, `sg3_devis.js`).
- **Contrats d'entreprise** : un total TTC est la somme des montants arrondis montrés ligne par ligne (`avTTC`, `totalTTC`).
- **Offres et contrats de l'affaire** : la liste de Facturation n'est posée dans la page du projet qu'avec le droit `fx-calchono` ; avec « Contrats : lecture », c'est la liste en lecture de la coquille (`listeDansProjet`, `sg3_offres.js`).
- **Frais en monnaie étrangère** : `pcAmount` rend toujours des francs ; intituler « Montant CHF » et écrire la devise avec son cours.

## Moteur (enregistrements, contrôle des coûts)

Enregistrements du moteur (11.12.2026, `test_moteur_soumission`, `test_moteur_session`, `test_moteur_feuille`, `test_moteur_verrous`) :
- `DS.commit` envoie les écritures d'un même enregistrement une à la fois (`_aSonTour`) ; la version est lue au tour de chacune, sauf si l'appelant donne `bseq` (il tient alors sa propre file : devis, estimation, soumission).
- Un 409 dont la valeur est celle que ce poste envoie, ou a envoyée sans recevoir de réponse (`_sansRep`), n'est pas un conflit : l'envoi repart sur cette version.
- Toute fenêtre de document passe par `dsAttendre` quand le serveur ne répond pas (`dsSansReponse` : réseau, 401, réponse illisible), la soumission aussi. Tant qu'une saisie attend, le relevé ne remplace pas le document (`a.recu`) ; « Modifications enregistrées » seulement si rien n'a été refusé (`DS_PERDU`).
- Soumission : une seule porte d'écriture, `X.commit(joints, {siChange})`. Joints = opérations, ou 'affaire' / 'lever' calculés au moment de l'envoi. Ne jamais appeler `DS.commit` pour son contenu.
- Verrou d'ouverture : aucun pour qui ne peut que lire (`ch10cGate`, `CH10C_LECT`). Un document lu pendant l'essai d'un profil est verrouillé à la sortie s'il est encore ouvert et modifiable.

Enregistrement à un seul poste (DeltaSub.html, 11.12.2026 ; `test_moteur_reseau_lent`, `test_moteur_couts`, `test_moteur_session`) :
- Une modification envoyée est donnée tout de suite par `DS.get` / `DS.all` (`DS._annoncer`), puis remplacée à la réponse par la valeur enregistrée, ou par celle du serveur en cas de refus ou sans réponse (`DS._arriver`). Créations et suppressions : montrées à la réponse. Une fenêtre ouverte pendant un envoi part donc de la fiche déjà modifiée.
- Éditeur qui garde sa copie de travail (contrôle des coûts, estimation) : jamais relu tant qu'un envoi est en route (`enVol`) ; il envoie une COPIE marquée de la version lue (`dsLu`, `dsLuA`), pas un `bseq` lu avant la réponse précédente. « Modifié sur un autre poste ? » se demande à `ctAilleurs(t,id,bseq)`, jamais par `ctBseq(...)!==bseq` : les enregistrements de la page elle-même n'en sont pas.
- Fiche d'en-tête d'un devis : `ch02dFiche(p,options,faire)` ; serveur sans réponse = la fiche revient avec la saisie.
- Attribuer un devis général : les montants du devis d'avant sont effacés, chaque position reçoit son montant PROPRE (sans ses sous-positions, que `ccCalc` ajoute) ; une position absente du nouveau devis reste, sans montant.
- Écriture rouverte puis OK sans changement : ouvrage, localisation (tant que le CFC ne change pas) et genre gardés.
- Base remplacée par un import : à la reconnexion, `ch08dBaseRemplacee` le voit (comptes et collaborateurs tous plus récents que la page), l'app le dit et se recharge.

**Contrôle des coûts, montants par ligne (11.12.2026, `test_moteur_couts`)** : dans `ccCond`, une ligne qui porte sa part d'un montant fixe (`partsForfaits`, documents repris) la garde ; « Paiements à ce jour » déduit de chaque ligne ce qui a déjà été payé sur elle (`anterieurs`, HT, posé par `ccPayment` pour une nouvelle situation) ; seul le reste va au prorata, et seulement aux lignes sans part. Changer un brut : toujours par `ccLigneBrut` (garde les parts, décale `brutCalcul`), jamais `partsForfaits=null`. Un avenant lié ne compte que sur un CFC et un ouvrage du contrat (`ccCleContrat`) : sinon la fenêtre propose d'ajouter la position au contrat à 0.00, ou n'enregistre rien.
**Réponse perdue** : `DSB._enregistrer` compare avec les valeurs telles qu'elles sont parties (l'écran peut modifier le même objet avant la réponse). Toute fenêtre qui crée un enregistrement garde ses identifiants d'un essai à l'autre (`sgIdsGardes` ; `ch02dFiche` les passe à `faire(v, ids)`), jamais `DS.newIds` à chaque clic.

## Facturation

Facturation, règles du 11.12.2026 (premier tour) :
- Registres (PV, collaborateurs, heures, adresses, devis…) : toujours écrits par `faEcrire`. Si une autre fenêtre a écrit entre-temps, `faReunir` fusionne (objets par clé, listes par `id` ou `code`) ; même valeur changée des deux côtés = la nôtre, avec message. Base du bureau (`faBureau()`) : ni fusion des registres ni message de conflit dans le cadre, la coquille s'en charge (`sgKvFusion`, `sgKvEnvoyer`).
- 0 est une valeur : taux de TVA par `faTaux(v)`, total saisi par `saisi(id, auto)`, net facturé par `f._ttc ?? f.ttc`. Jamais `||` sur un montant ou un taux.
- Numéro d'une facture neuve : recontrôlé à l'enregistrement (`faNumeroPris`, après `faRelireFactures`) ; pris ailleurs = numéro suivant, acomptes refaits, question. Case « Manuel » non contrôlée.
- Contrat en parties : `faParties`, `faPhases` et `faAvecParties`. `c.phases` = le % le plus haut de chaque phase parmi les parties ; `calcF` répartit partie par partie (montants par phase dans `r.subT`) ; `inv.base.contrat.parties` fige la facture.
- Contrat mixte : les phases portent `R.htOrd` = Total HT moins les prestations non ordinaires nettes du rabais, même règle que `calcF`.
- `updCalcHono` repart toujours de `_chArchPrev = 0` : mêmes valeurs saisies, même montant.
- PDF de contrat : la page « Prestations ordinaires » (`yMap`) et l'annexe 2 (`A2y`) ont l'ordre inverse pour 453c (garanties) et 453d (décompte final).
- Reprise de session : `_uiReprise` bloque toute écriture du brouillon tant que la reprise n'est pas finie ; une facture neuve revient par `newFacture()` avec son identifiant ; le brouillon d'un contrat garde ses parties.
- PDF d'une ancienne version : `_chAncienne` fait recharger la version courante au retour au formulaire.

Facturation (11.12.2026, constats de l'audit ; tests `test_facturation_*`) :
- Acomptes (`faAcomptes`) : le montant d'une note de frais (`ckNoteDeFrais`) compte dans les acomptes de FRAIS, jamais d'honoraires ; ses lignes et ses % ne sont pas repris. Une seconde note de frais ne déduit pas les honoraires portés par la première. Numéro ou description changés à la main : acomptes refaits (`faNature`).
- Lignes d'honoraires : `faApparier(lignes, autres)` (même libellé et même prix, sinon même libellé, chacune une seule fois) ; ne plus chercher une ligne par son seul libellé.
- Contrat sans prestations ordinaires : le forfait plus élevé que ses lignes est atteint quand CHAQUE ligne est réalisée en entier (`calcF`, `arrC`).
- TVA : taux du contrat différent du taux légal à la date d'une facture neuve = avertissement (`faTvaInfo`), jamais de remplacement d'office.
- Champ de date dont l'enregistrement redessine l'écran : `onchange="faDate(this, v=>…)"`. Date tapée : enregistrée à la sortie du champ ou par Entrée ; date incomplète refusée et dite.
- PV : tout geste d'un collaborateur passe par `pvMarque` (ligne, image, saut de page) ou `pvMarqueEnt` (en-tête, présences, heure de convocation).
- Deux postes : `faPartirDe` réunit la version relevée à la liste du cadre ET avance la base de fusion de la coquille (`SGKV.fb`) si c'est la version du serveur et sans conflit. Toute nouvelle réunion de contrats ou de factures dans le cadre passe par elle ; si `SGKV.fb` ou `SGKV.base` changent de nom dans `sg3_plus.js`, adapter `faPartirDe`.

- **Contrat : montants enregistrés et document (11.12.2026)** : à l'ouverture d'un contrat (PDF ou formulaire), si le calcul ne redonne pas les montants de la liste (`chListeMontants`), un bandeau « À contrôler avant l'envoi » le dit (`chNoterOuverture(id, version)`, `chMontrerEcart`) ; rien n'est changé d'office, le PDF reste calculé d'après le HT.
- **Facture : TTC au centime (11.12.2026)** : honoraires et frais TTC sont arrondis au centime dans `calcF` (`auCentime`), le total est la somme des montants écrits ; une facture enregistrée avant garde sa valeur exacte (`FA_FIGE.brut`). Page 2 du PDF : « Total HT » = phases seules (`tot_ord`).

## Compléments de la vague 2

- **Import d'une sauvegarde Facturation au bureau** : tout ce que Facturation récrit au chargement doit l'être aussi dans `applyBackupData`, avant l'écriture (ex. `heuresProvenance`). Sinon `sgKvImport` compare le serveur au fichier d'origine et annonce un import non enregistré.
- **Montant d'un contrat** : « Mettre à jour » demande confirmation, avec les deux montants, si le calcul diffère du montant enregistré alors que rien de ce qui le donne n'a changé depuis l'ouverture (`CH_OUVERT`, `chEmpreinte`, `chNoterOuverture` ; tolérance 5 centimes). Le forfait est au niveau du contrat, jamais d'une partie (`chSansForfait`). `loadContratIntoCalcHono` repart sans les parties ni le total arrêté du contrat précédent. « Ouvrir » un PDF fait de ce contrat la cible du formulaire.
- **Marques techniques de Facturation** (`SG_KV_MARQUES`) : envoyées seulement par un profil qui peut les écrire (`sgKvMarquesOk`, jumelle de `sg_kv_ecrire`) ; les autres les gardent sur leur poste.
- **Libellés** : « Cockpit » et « Cockpit analytique » partout, aussi dans Facturation seule et SUBGestion v1. Aucun texte affiché ne renvoie à un fichier du dépôt. La marche à suivre pour un code d'accès oublié est écrite dans Réglages ▸ Accès protégé.

## Tests des règles de droits

Toute règle de droits ajoutée à serveur_deltasub.py a au moins un test par HTTP. Si le comportement est déjà juste, voir ce test échouer une fois sur une copie hors du dépôt où la règle est retirée, une règle à la fois. Les règles restées sans test jusqu'au 11.12.2026 sont dans tests/test_serveur_regles.py. Pour simuler un poste du réseau, et non le relais local, dans un test : objet à méthode prelude() passé à ServeurNAS(reseau=…), voir _PosteDuReseau dans ce fichier.


