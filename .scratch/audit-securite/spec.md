# Audit et mise en sécurité de SUBGestion 3 (09.12.2026)

Status: in-progress

## Demande de Paulo (texte d'origine, 09.12.2026)

> je souhaite un audit de l'app actuel pour administrateur, chef de projet et collaborateur. vérifier que le code ne comporte
> pas de code du logiciel delta project. suppriemr toute trace de delta projetc sur l'app déployer. ajoute l'authentification
> des collaborateur par mot de passe. celui-ci devra mettre son mots de passe lors de la première connextion. supprime toute
> les donnée présente dans l'app. les élément seront importer dans le nas, je ne souhait pas introdure de donnée dans Claude.
> les données actuelds présente dans claude resterons uniquement pour le module concepteur. les autres ne swront plu svisible
> uniquemet que lorsque je souhaite voir la configuration pour chef de projet, administrateur, ou collaborateur, mais polus
> plusieur secssion. Mets en place tout les agents nécessaire pour vérifier la sécurité de l'app et vérifier que les données
> seront bien sécurisé et pas accessible par des tier qui n'aurons pas acceès sans autorisation. supprime toute ligne de code
> qui présenterait des acces ou qui permettrait d'accéder à l'app. […] ajoutes tous les agent nécessaire et les vérification
> nlécessaire à la mise enplace d'une app sans défaut

## Décisions de Paulo (réponses aux questions, 09.12.2026)

1. **Ancien logiciel : nos fichiers seulement.** Jamais examiner ni décompiler l'app installée (licence). Les traces se
   cherchent et se retirent dans nos sources et dans la version servie.
2. **Données : sources et app déployée.** Retirer les données de départ de `Facturation.html` (contrats, factures, heures…)
   après un export de sauvegarde hors git. Aucune donnée dans le code ni sur GitHub. La base de test ne reste que dans
   l'aperçu de Claude, pour le compte Concepteur.
3. **Première connexion : code d'activation.** L'administrateur crée le compte, un code à usage unique valable 7 jours ;
   le collaborateur saisit identifiant + code puis choisit son mot de passe.
4. **Essais d'intrusion : copie locale seulement**, jamais le vrai NAS.

## Exigences (critères d'acceptation)

- R1. Serveur du NAS : ouverture de session toujours exigée pour la base du bureau ; plus de mode sans mot de passe ;
  plus de première connexion libre ; comptes internes de l'ancien logiciel (admin, mayday) sans droits d'office.
- R2. Activation : contrat `contrats/activation.md` (codes 60 bits, empreinte seule, 7 jours, usage unique, limitation des
  essais, mêmes réponses pour compte inconnu / code faux).
- R3. Serveur de sauvegarde du Mac (7788) : contrat `contrats/serveur_mac.md` (clé par origine `X-SG-Cle`, appairage
  confirmé sur le Mac, plus de CORS `*`, plus de lecture de fichier arbitraire).
- R4. Données personnelles (AVS, naissance, IBAN, RH, absences) jamais servies à un profil qui n'a pas le droit.
- R5. Aucune injection de script (listes Facturation, monnaie des notes de frais, statuts du contrôle des coûts, liens).
- R6. Aucune donnée du bureau dans les sources versionnées (seed de Facturation, gabarits PDF), PDF produits identiques.
- R7. Aucune trace de l'ancien logiciel dans la version servie (`nas/nettoyer.py` passe) ; documents de désassemblage et
  outils qui exécutent son code hors du dépôt (`_hors_git/`).
- R8. L'essai d'un profil (« Tester l'app comme… ») n'écrit rien, ni dans la base ni dans Facturation.
- R9. Droits des profils administrateur / chef de projet / collaborateur cohérents dans le menu, les écrans et le serveur.
- R10. Pas de dépôt sur le NAS ni d'envoi sur GitHub sans demande de Paulo.

Hors de cette vague : réécriture des moteurs de calcul portés de l'ancien logiciel (vague 3, avec tests de non-régression).

## Comments

- 09.12.2026, décisions de Paulo (questions posées pendant la vague 1 bis) :
  - Coordonnées du bureau (IBAN, adresse, téléphone, courriel, nom du gérant) : GARDÉES comme papier à en-tête, documentées comme exception à R6 ; PDF identiques.
  - Historique GitHub : DÉPÔT NEUF avec seulement l'état propre (une seule version) ; Paulo crée le dépôt sur GitHub et supprime l'ancien quand il le décide ; l'ancien historique reste en copie locale.
  - Ligne « par Substances architectes sàrl » des contrats datés : correction GARDÉE (lettres entières).
  - Ouverture par double-clic (clé de l'origine « null » partagée par les pages file://) : question sans réponse ; état actuel gardé (double-clic permis), limite documentée.
- 09.12.2026, méthode des corrections (skill tdd de Matt Pocock) — coutures confirmées par Paulo : (1) serveur du NAS par HTTP sur copie locale,
  (2) serveur du Mac par HTTP sur copie locale (fenêtres du Mac simulées), (3) l'app dans Chrome sans fenêtre (ce que voit chaque profil).
  PAS de test écrit sur les PDF ni sur nas/nettoyer.py (couture non retenue) : ils restent vérifiés comme avant, hors des tests.
  Tests gardés dans tests/ (sans aucune donnée réelle ; la base de test est lue hors du dépôt).
- 10.12.2026, questions ouvertes à Paulo (règles écrites par les agents pendant la vague 2, en vigueur dans le code et les tests en attendant sa réponse) :
  - Origine des écritures du NAS (`origine_ok`, test `tests/test_serveur_origine.py`) : à une adresse https ou locale, `Sec-Fetch-Site` est exigé, connexion comprise.
    Effet : un iPad sous Safari / iPadOS avant 16.4 (iPad des PV compris) n'a plus AUCUN accès en https (connexion refusée, 403 « origine ») ; dès que le HTTPS est
    configuré, l'adresse http du réseau local le renvoie vers https (308), où il est refusé de même. En http du réseau local sans HTTPS configuré : `Origin` seul.
    À confirmer : garder cette exigence (iPad à mettre à jour) ?
  - Essai d'un profil (R8 « rien n'est écrit ») : la levée d'un VRAI verrou d'ouverture, posé avant l'essai sur un document fermé pendant l'essai, part au serveur
    à la sortie de l'essai (sinon le document resterait « ouvert » pour les autres postes) ; de même à la fermeture de l'onglet PENDANT l'essai, pour les
    vrais verrous de l'onglet encore tenus ou en attente de levée (ceux posés pendant l'essai n'ont jamais été sur le serveur). Exception à R8 à confirmer
    pour les deux cas.
  - Changements visibles faits sans demande (groupe Facturation) : texte d'attente du Mac « En attente du Mac… Répondez à sa fenêtre s'il en ouvre une. » (au lieu de
    « Répondez à la fenêtre du Mac… ») ; devis de Facturation : plus de coche « PDF disponible » ni de pièce jointe listée quand le Mac refuse ou est injoignable (PDF
    seulement téléchargé). À présenter. Aussi : même texte d'attente dans le moteur (`ch03dAnnexeMac`) ; remise d'un mot de passe refusée (403 « reset ») :
    texte du serveur affiché ; comptage des tâches ouvertes unifié (Cockpit, À traiter, tuile Tâches de la page du projet, colonne Délai).
  - Période bloquée (« saisie bloquée jusqu'au … » d'une fiche de collaborateur) : règle de l'Analyse des heures étendue à la feuille d'heures, à Administration ▸
    Contrôle des heures et au serveur (l'administrateur n'est pas filtré par le serveur, mais ses écrans suivent la règle) : ni saisie, ni modification, ni
    approbation, refus ou réinitialisation ; « facturable » et « facturé » restent au contrôle. Pour approuver des heures bloquées : reculer d'abord la date
    de blocage. À confirmer (question posée le 15.11.2026, sans réponse).
  - Numéro d'affaire : un chef de projet ne peut plus renommer son projet avec un numéro qu'emploient des contrats, factures ou PV hors de son périmètre
    (seul l'administrateur) ; revenir à l'ancien numéro après un renommage demande donc aussi l'administrateur si des contrats y sont restés.
- 10.12.2026, décisions de Paulo : (a) CLAUDE.md et documents versionnés ANONYMISÉS (noms de collaborateurs → rôle, codes d'affaire réels → affaire fictive 99TST ou « une affaire ») ; (b) coût de revient, marge et taux internes MASQUÉS au chef de projet (il garde les heures ; seul l'administrateur voit les montants liés aux salaires), sur le serveur du NAS comme dans l'app ; (c) aucun IBAN au collaborateur, pas même celui des entreprises : gardé masqué ; (d) police Akkurat dans les PDF : Paulo vérifie sa licence, rien ne change dans l'app.
- 10.12.2026, suite des décisions (a) à (c) : (a) faite dans les fichiers versionnés ; la version d'avant de CLAUDE.md reste hors git
  (`_hors_git/CLAUDE_avant_anonymisation_20261210.md`). (b) et (c) : règles dans CLAUDE.md, « Sécurité et données », tests `test_serveur_salaires` et
  `test_coquille_salaires`. R2 couvert par `test_serveur_activation` ; R5 « listes Facturation » par `test_facturation_injection` : plus de critère
  R1 à R5 sans test. Limite connue : le verrou des soumissions (`devisdocument.LOCKUSERID`) est à part de ceux de l'essai d'un profil.
- 11.12.2026, vague 2 terminée (120 défauts confirmés ; règles : CLAUDE.md, « Vague 2 ») — questions ouvertes à Paulo, l'état actuel du code entre parenthèses :
  - Facturation : (1) facture à 100 % = contrat TTC exactement ? (le rabais est retiré deux fois par `calcF`) ; (2) contrat à plusieurs parties : le récapitulatif
    additionne-t-il les parties déjà nettes, sans second rabais, comme le PDF ? (second rabais) ; (3) ligne « Frais » sur une facture sans contrat ? (retirée le
    21.09) ; (4) deux paires de factures au même numéro : vraies factures ou saisies en double ? ; (5) deux contrats repris changent de montant à « Mettre à jour » :
    à contrôler par Paulo ; (6) deux personnes sur la même facture : garder la première version enregistrée ou la dernière ? (la première, au bureau).
  - Droits : (7) le responsable d'une tâche peut-il la régler et la commenter ? (non) ; (8) montrer téléphone et courriel professionnels des collègues ? (cachés
    quand la personne n'a qu'une fiche) ; (9) validation d'un PDF du registre réservée au chef de projet et à l'administrateur ? (tous ceux qui déposent) ;
    (10) le validateur d'un PV doit-il voir l'ancien texte d'une ligne modifiée ? (non gardé) ; (11) montant d'un contrat dans « À valider » ? (absent).
  - Autres : (12) blocage de 1 à 30 minutes d'un compte visé, sur un appareil jamais utilisé ? (oui) ; (13) en-tête d'un devis : date et auteur du contenu ?
    (de la fiche) ; (14) Rapport des heures sans heures dues enregistrées : calcul CCT ? (heures générales) ; (15) termes d'échange de l'ancien logiciel dans quatre
    documents types : par quoi les remplacer ? ; (16) nettoyage de la base du NAS et nom du fichier `deltasub.sqlite` au prochain « Construire » ?
- 11.12.2026, réponses de Paulo (mot à mot : « 1 non, 2oui, 3non, 4oui si autirisé par admin ou chef de projet. il doit pouvoir aussi créer ses propore tâches, selon les
  éléments reçu directement par lui, 5 oui, mais conserver provisoiremebt dans concepteur, mais pas réécrire pour le moemnt car pas utilisé ») — À FAIRE après la vague 2 bis :
  - (1) Facture à 100 % égale au contrat TTC : NON. `calcF` reste tel quel (second rabais gardé). Conséquence chiffrée signalée à Paulo ; ne rien changer sans nouvelle demande.
  - (2) Contrat à plusieurs parties : OUI, le récapitulatif additionne les parties déjà nettes, sans second rabais, comme le PDF. Aucun contrat enregistré recalculé d'office.
  - (4) Factures au même numéro : il y a des doublons. Lesquels : question posée (les quatre sont « Payée », montants différents). Ne rien supprimer sans sa réponse.
  - (7) Tâches : le collaborateur responsable règle et commente la tâche SI l'administrateur ou le chef de projet l'y autorise ; il crée aussi ses propres tâches
    (sur ses projets, pour lui-même) et en dispose librement. Choix de mise en œuvre : autorisation donnée tâche par tâche, non cochée d'office ; règle sur le serveur et
    dans la page (jumelles) ; le collaborateur ne peut ni se donner l'autorisation, ni attribuer une tâche à un collègue, ni modifier les autres champs.
  - Planification RH et calcul d'honoraires de l'ancien moteur (similitudes A7, A8) : plus utilisés ; retirés de tous les profils, GARDÉS provisoirement pour le seul
    Concepteur, PAS réécrits. Paulo décidera plus tard. Le calcul d'honoraires de Facturation n'est pas concerné. Données gardées.
- 11.12.2026, fin de la vague 2 bis (trois tours : 51, 35 puis 27 défauts confirmés, tous traités ; le 3e tour en trouvait encore 6 graves ou critiques → nouveau tour
  prévu après l'application des réponses). Questions nouvelles à Paulo :
  - Facturation : (17) PDF d'une facture : imprimer « Acomptes frais versés à ce jour » quand des frais déjà facturés sont déduits ? (18) frais en montant fixe : répartis au
    prorata ou saisis à la main avec un avertissement ? (19) note de frais comprise dans le % de frais du contrat, ou en plus ? (20) contrat commencé à 7.7 %, terminé à 8.1 % ?
    (21) PDF du contrat : coûts non inclus déduits sur leur ligne, ou absents des totaux ? (22) 24 anciens contrats (4 non archivés) : HT et TTC enregistrés ne
    correspondent pas, lequel est juste ? (23) deux contrats repris au montant douteux (virgule perdue ; forfait d'une partie différent) : montant de la liste juste ?
  - Moteur : (24) où l'administrateur règle les phases, activités et tarifs d'une affaire ? (25) position absente du nouveau devis, sans écriture : la retirer du contrôle ?
    (26) situations enregistrées au prorata : recalcul proposé ligne par ligne ? (27) avenants repris sur un CFC absent du contrat : signalés ou comptés ?
  - Données : (28) bouclements revalidés après transfert ? (29) contrôle en lecture seule de la base du NAS au prochain dépôt ?
