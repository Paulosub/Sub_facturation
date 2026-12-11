#!/usr/bin/env python3
"""Version SERVIE par le NAS : nettoie des copies de la page, du serveur et de docker-compose.yml (les sources ne sont jamais
modifiées). Bibliothèque standard de Python uniquement.

    python3 nas/nettoyer.py <SUBGestion3.html source> <page nettoyée>
    python3 nas/nettoyer.py --serveur <serveur source .py> <serveur nettoyé .py>
    python3 nas/nettoyer.py --compose <docker-compose.yml source> <compose nettoyé> <nom du serveur nettoyé>
    python3 nas/nettoyer.py --relais <lanceur de transition .py> <serveur nettoyé .py>
    python3 nas/nettoyer.py --extraire-donnees <export Facturation .json | export de la base .json.gz | Facturation.html>…
    python3 nas/nettoyer.py --empreintes-pdf <SUBGestion3.html>

Page :
1. Facturation embarquée : retire le bloc des données de départ s'il existe encore ; arrêt si une donnée « cuite » reste
   (localStorage.setItem('sa_…', '[…]'), sa_seed_ver).
2. Retire les commentaires (JavaScript, CSS, HTML), y compris ceux écrits dans les chaînes et gabarits (feuilles de style).
3. Renomme ou retire les libellés et noms qui citent le logiciel d'origine, son plan de reproduction ou les catalogues sous
   licence (CAN, CRB) ; le métier SIA et les numéros CFC sont gardés (décision du 07.10.2026).
4. Contrôles, arrêt avec la liste des restes : traces de l'ancien logiciel, sites externes, commentaires restants,
   données du bureau et de ses clients (liste locale nas/controle_donnees.txt, hors de git, cherchée aussi dans les données
   base64 décodées), gabarits PDF non approuvés (empreinte SHA-256, PDF_APPROUVES).
Serveur et compose : code de la reprise des anciennes données retiré (REPRISE_*), commentaires et docstrings retirés, mentions
renommées (variables d'environnement SUBGESTION_* des deux côtés), contrôle des traces ; seuls les noms des fichiers et clés de
données déjà présents sur le NAS sont gardés (SERVEUR_ADMIS)."""
import ast, base64, gzip, hashlib, io, json, os, re, sys, tokenize, zlib

ICI = os.path.dirname(os.path.abspath(__file__))
KEYWORDS_RE = {"return", "typeof", "case", "do", "else", "in", "of", "new", "delete", "void", "throw", "yield", "await",
               "instanceof"}

# ── commentaires écrits DANS une chaîne ou un gabarit (feuilles de style injectées, HTML) ──
# retirés seulement s'ils sont entiers dans le littéral et précédés du début, d'un blanc, de { } ; > ou d'un \n \t \r
# échappé (« image/* », « */* », motifs d'expressions régulières écrits en chaîne : intacts) ; repère /*sgimp:…*/ gardé.
COMM_LIT = re.compile(r"(?:^|(?<=[\s{};>])|(?<=\\[ntr]))/\*(?!sgimp:)[^*]*\*+(?:[^/*][^*]*\*+)*/")
HTML_LIT = re.compile(r"<!--(?!\[)(?:(?!-->)[^\\])*?[A-Za-zÀ-ÿ](?:(?!-->)[^\\])*?-->")


def nettoie_litteral(x):
    return HTML_LIT.sub("", COMM_LIT.sub("", x))


def strip_js(src):
    """Retire les commentaires d'un code JavaScript en respectant chaînes, gabarits (`${…}` imbriqués) et expressions régulières."""
    out, i, n = [], 0, len(src)
    prev = ""            # dernier jeton significatif : décide si « / » ouvre une expression régulière
    stack = []           # gabarits ouverts : profondeur d'accolades de chaque ${ … }
    def regex_ok():
        if prev == "" or prev in KEYWORDS_RE:
            return True
        return prev[-1] in "(,=:[!&|?{};+-*%<>~^}" and prev not in (")", "]")
    while i < n:
        c = src[i]
        if stack and c == "}" and stack[-1] == 0:   # fin d'une substitution ${ … } : retour dans le gabarit
            stack.pop(); out.append(c); i += 1
            i = template(src, i, out, stack); prev = "`"; continue
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            j = src.find("*/", i + 2)
            if j < 0:
                raise ValueError("commentaire non fermé")
            seg = src[i:j + 2]
            out.append("\n" if "\n" in seg else " ")   # garde la séparation des lignes (insertion automatique des « ; »)
            i = j + 2
            continue
        if c in "'\"":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                elif src[j] == "\n":
                    raise ValueError("chaîne non fermée ligne %d" % src.count("\n", 0, i))
                j += 1
            out.append(c + nettoie_litteral(src[i + 1:j]) + c); i = j + 1; prev = c; continue
        if c == "`":
            out.append(c); i += 1
            i = template(src, i, out, stack); prev = "`"; continue
        if c == "/" and regex_ok():
            j, cls = i + 1, False
            while j < n:
                d = src[j]
                if d == "\\":
                    j += 2; continue
                if d == "[":
                    cls = True
                elif d == "]":
                    cls = False
                elif d == "/" and not cls:
                    break
                elif d == "\n":
                    raise ValueError("expression régulière non fermée ligne %d" % src.count("\n", 0, i))
                j += 1
            j += 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            out.append(src[i:j]); i = j; prev = "re"; continue
        if c.isspace():
            out.append(c); i += 1; continue
        if c.isalnum() or c in "_$":
            j = i
            while j < n and (src[j].isalnum() or src[j] in "_$"):
                j += 1
            prev = src[i:j]; out.append(prev); i = j; continue
        if stack and c == "{":
            stack[-1] += 1
        elif stack and c == "}":
            stack[-1] -= 1
        out.append(c); prev = c; i += 1
    return "".join(out)


def template(src, i, out, stack):
    """Copie le texte d'un gabarit jusqu'à la fin (`) ou jusqu'à une substitution ${ (empile, rend la main au code) ;
    les commentaires entiers d'un segment de texte sont retirés (nettoie_litteral)."""
    n, seg = len(src), []
    while i < n:
        d = src[i]
        if d == "\\":
            seg.append(src[i:i + 2]); i += 2; continue
        if d == "`":
            out.append(nettoie_litteral("".join(seg))); out.append(d); return i + 1
        if d == "$" and i + 1 < n and src[i + 1] == "{":
            out.append(nettoie_litteral("".join(seg))); out.append("${"); stack.append(0); return i + 2
        seg.append(d); i += 1
    raise ValueError("gabarit non fermé")


def strip_css(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def clean_html(html, label):
    """Commentaires retirés dans chaque <script> (code), <style> et dans le HTML ; contenu des autres scripts gardé."""
    parts, pos = [], 0
    for m in re.finditer(r"(<script\b([^>]*)>)(.*?)(</script>)|(<style\b[^>]*>)(.*?)(</style>)|<!--.*?-->", html, re.S | re.I):
        parts.append(html[pos:m.start()])
        if m.group(1):
            attrs = m.group(2) or ""
            code = m.group(3)
            if re.search(r"type\s*=\s*\"(?!text/javascript|module)", attrs):   # données (base64, JSON) : intactes
                parts.append(m.group(0))
            else:
                try:
                    parts.append(m.group(1) + strip_js(code) + m.group(4))
                except ValueError as e:
                    raise SystemExit("✗ %s : %s" % (label, e))
        elif m.group(5):
            parts.append(m.group(5) + strip_css(m.group(6)) + m.group(7))
        else:
            parts.append("")   # commentaire HTML
        pos = m.end()
    parts.append(html[pos:])
    return "".join(parts)


# libellés visibles : (expression, remplacement), dans cet ordre — appliqués après le retrait des commentaires, hors base64
LIBELLES = [
    # messages entiers
    (r"Reproduction fonctionnelle de DELTAproject [\d.]+, pour l’usage interne du bureau\.", "Application de gestion du bureau, usage interne."),
    (r"Le manuel de DELTAproject \(manual_fr\.pdf\) n’est pas accessible depuis le serveur DeltaSub\. Il s’ouvre depuis DELTAproject : Aide ▸ Aide\.",
     "Le manuel n’est pas disponible dans cette version."),
    (r"L’import des modèles depuis une archive \.zip de Deltaproject demande l’ancien serveur DeltaSub \(conversion des modèles\) : il n’est pas disponible dans la version sans serveur\. Les modèles déjà repris de Deltaproject restent utilisables\.",
     "L’import des modèles depuis une archive .zip n’est pas disponible dans cette version. Les modèles déjà repris restent utilisables."),
    (r"Import impossible : le serveur DeltaSub ne connaît pas encore l’import des modèles \(serveur_deltasub\.py à mettre à jour\)\.",
     "Import impossible : le serveur ne connaît pas encore l’import des modèles."),
    (r"reprise forcée : DELTASUB_REPRENDRE=costplanning:'\+String\(id\)\+'\)", "reprise forcée)"),
    (r"Code des coûts de construction Bâtiment eCCC-Bât \(SN 506 511\) : Copyright © CRB Zürich\.(\\n)*", ""),
    (r"Choix à valider : Deltaproject marque ce catalogue « licence requise » \(CRB\)\.", "Choix à valider : ce catalogue est sous licence."),
    (r"Domaine non utilisé au bureau dans Deltaproject \(aucune donnée\)\. Il sera reproduit sur demande\.", "Domaine non utilisé au bureau (aucune donnée)."),
    (r"h\('code',\{\},'python3 outils_deltaproject/exporter_base_deltasub\.py'\)", "h('code',{},'l’outil de reprise')"),
    (r"Dernière reprise Deltaproject : ", "Dernière reprise des données : "),
    (r"Substances Architectes — Deltaproject", "Substances Architectes — Gestion"),
    (r"pas dans Deltaproject", "pas dans ce module"),
    (r"Import de DELTAdevis", "Import depuis un devis"),
    (r"Module DELTAplanning:", "Module Planification :"), (r"Données DELTAplanning", "Données de planification"),
    # phrases écrites pour le logiciel d'origine : formulations propres à chaque contexte (09.12.2026)
    (r"Document converti partiellement : réimporter depuis Deltaproject", "Document converti partiellement : à reprendre"),
    (r"Des données de Deltaproject manquent dans ce document", "Des données d’origine manquent dans ce document"),
    (r"réimportez le document depuis Deltaproject pour le compléter", "reprenez le document pour le compléter"),
    (r"par un ré-import depuis Deltaproject", "par une nouvelle reprise"),
    (r"données de Deltaproject, lecture seule", "données reprises, lecture seule"),
    (r"Import des exports CSV de Deltaproject\.", "Import des exports CSV des heures."),
    (r"importez les fichiers Deltaproject \(Admin · Import\)", "importez les exports CSV des heures (Admin · Import)"),
    (r"colonne « Facturable » \(✔/✕\) de Deltaproject", "colonne « Facturable » (✔/✕) de l’export"),
    (r"l’ancien dépôt DeltaSub", "l’ancien dépôt de fichiers"),
    # eCCC (structure CRB) → « éléments »
    (r"eCCC-gate du CRB", "externe"), (r"composants eCCC-gate", "composants"), (r"Importer le eCCC", "Importer le catalogue"),
    (r"selon eCCC-Bât", "par éléments"), (r"structure eCCC-Bât", "structure des éléments"),
    (r"eCCC-GC", "Éléments GC"), (r"eCCC-Bât", "Éléments Bât"),
    (r"Groupes principaux eCCC", "Groupes principaux"), (r"Groupe principal eCCC", "Groupe principal"),
    (r"Paramètre de coût selon eCCC", "Paramètre de coût par éléments"), (r"Coûts selon eCCC", "Coûts par éléments"),
    (r"Code eCCC", "Code élément"), (r"Désignation eCCC", "Désignation de l’élément"), (r"(É|E)lément eCCC", r"\1lément"), (r"élément eCCC", "élément"),
    (r"Mes estimations eCCC", "Mes estimations des coûts"), (r"(E|e)stimations eCCC", r"\1stimations des coûts"), (r"(E|e)stimation eCCC", r"\1stimation des coûts"),
    (r"_eCCC\b", "_couts"), (r"\beCCC\b", "éléments"), (r"eCCC", "elements"),
    # CRB
    (r"Sélection des standards CRB", "Sélection des standards"), (r"Standard CRB", "Standard"),
    (r"Référence articles valides CRB", "Références d’articles valides"), (r"(R|r)éférence article CRB", r"\1éférence d’article"),
    (r"Les données du CRB ne sont pas reprises", "Les données externes ne sont pas reprises"), (r"\(catalogue CRB\)", "(catalogue externe)"),
    (r"contenu CRB", "contenu externe"), (r"du CRB\b", "externes"), (r"\bCRB\b", "externe"),
    # CAN (le code pays du Canada reste : protégé par hors_libelles)
    (r"Catalogue CAN", "Catalogue des articles"), (r"Calcul selon CAN", "Calcul selon les articles"),
    (r"Titres de chapitres CAN plutôt que CFC", "Titres de chapitres du catalogue plutôt que CFC"), (r"value:'CAN'", "value:'Catalogue des articles'"),
    (r"aucun texte CAN", "aucun texte de catalogue"), (r"Nº CAN", "Nº article"), (r"chapitre CAN", "chapitre"), (r"Article CAN", "Article"),
    (r"(?<![\"'])\bCAN\b(?![\"'])", "catalogue"),
    # Deltaproject / DeltaSub : noms restants (pas de repli générique pour « Deltaproject » : le contrôle final l'arrête)
    (r"export CSV Deltaproject", "export CSV"), (r"Import Deltaproject", "Import des heures"), (r"Réel \(Deltaproject\)", "Réel"),
    (r"Affaires \(Deltaproject\)", "Affaires (base reprise)"), (r", façon Deltaproject", ""), (r"comme Deltaproject", "méthode d’origine"),
    (r"deltasub-base", "subgestion-base"), (r"deltasub_base_", "sgbase_"), (r"indexedDB\.open\('DeltaSub'", "indexedDB.open('sgmoteur'"),
    (r"serveur_deltasub\.py", "serveur"), (r"Delta<span>Sub</span>", "SUB<span>Gestion</span>"), (r"DeltaSub", "SUBGestion"),
    (r"DELTASUB", "SUBGESTION"), (r"(?i)deltasub", "subgestion"),
    (r"DELTA[a-z]\w*", "module"),
    # ancien logiciel, ses documents « [Ancien document] », renvois au code d'origine (09.12.2026)
    (r"\\\[Ancien document\\\]", r"\\(mise en page simple\\)"),   # même libellé cherché par une expression régulière du code
    (r"\s*\[Ancien document\]", " (mise en page simple)"),
    (r"Ancien logiciel · provisoire", "Version d’origine · provisoire"), (r"<th>Ancien logiciel</th>", "<th>Version d’origine</th>"),
    (r"Constat \(relevé dans le code le [\d.]+\)", "Constat"), (r", tels qu’il les présentait,", ","),
    (r"Présentation « Standard » du document \(ancien logiciel\)", "Présentation « Standard » du document (d’origine)"),
    (r"\(ancien logiciel\)", "(données reprises)"), (r"(?:de |du )l[’']ancien logiciel(?: du bureau)?", "d’origine"),
    (r", contrôle msg11 de l’original\)", ")"),
]
# restes tolérés : code pays ISO du Canada
TOLERES = re.compile(r'"Canada","CAN"')
INTERDITS = r"(?i:delta ?project|deltasub)|DELTA[a-z]\w*|eCCC|\bCRB\b|\bCAN\b|javap|bytecode"


B64 = re.compile(r'<script type="text/plain" data-vendor="[^"]*"[^>]*>.*?</script>'
                 r"|data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+|[A-Za-z0-9+/=]{160,}", re.S)   # bibliothèques tierces intégrées et données binaires : jamais touchées

# ── Traces de l'ancien logiciel et des catalogues sous licence, échanges externes (10.10.2026, complété le 09.12.2026) ──
# 1. fonctions et libellés retirés de la version servie (texte exact → remplacement). Facultatifs depuis le 09.12.2026 : une
#    source déjà corrigée ne les contient plus ; ce qui resterait est arrêté par le contrôle final (NETTOYER_LISTE=1 : non trouvés).
RETRAITS = [
    (",'-',ext('ec4ImportSia451','Import SIA451…')", ""),             # import au format d'échange des catalogues sous licence
    ("'-',ext('ec4ExportSia451','Export SIA451…'),", ""),             # export au même format
    ("(format *.deltakv)", "(fichier d’échange)"),
    ("Import externe (*.deltakv)", "Import externe"),
    ("Export *.deltakv", "Export"),
    ("(« Estimation des coûts », modèle .dpdoc)", "(« Estimation des coûts »)"),
    ("/aide/manual_fr.pdf", "/aide/manuel.pdf"),
    ("const FR_CAT_SANS_FR='traduire';", "const FR_CAT_SANS_FR='supprimer';"),   # catalogue étranger sans équivalent français : supprimé
    # entrées de menu désactivées, colonne et textes d'information citant le format d'échange des catalogues sous licence
    ("'-',{t:'Export SIA451',dis:true},", ""),
    ("'-',{t:'Supprimer le fichier SIA451',dis:true}", ""),
    ("{t:'Exporter le fichier SIA451',dis:true},", ""),
    ("{k:'s',t:'Document SIA451',w:110,cls:'c',f:()=>''},", ""),
    ("(impression par le navigateur). SIA451 et PDF enregistrés : lot 4.", "(impression par le navigateur). PDF enregistrés : non disponible."),
    # plan de reproduction (CH-xx, lots) dans les messages
    ("'Documents de cette section : CH-01, lot '+(S?S[0]:'?')+' (non intégré).'", "'Documents de cette section : non disponible.'"),
    ("Partage : prévu au lot 3 de CH-03", "Partage : non disponible"),
    # filtre des phrases dépassées du moteur (documents de la soumission) : suit le nouveau libellé « non disponible »
    ("filter(s=>!/lot 4|navigateur|Double-clic/i.test(s))", "filter(s=>!/non disponible|navigateur|Double-clic/i.test(s))"),
]
RETRAITS_RE = [(r"const FR_CAT_NOM=\{[^}]*\};", "const FR_CAT_NOM={};"),            # aucune liste de libellés de catalogue sous licence
               (r"const FR_CAT_DE=\{.*?\};", "const FR_CAT_DE={};"),
               # profil « Concepteur » d'après l'adresse de la page (aperçus de travail) : jamais dans la version servie
               (r"const SG_APERCU_CLAUDE=\(\(\)=>\{.*?\}\)\(\);", "const SG_APERCU_CLAUDE=false;"),
               # entrée « Copyright… » (texte de l'éditeur du catalogue sous licence)
               (r",\s*\{t:'Copyright…',fn:\(\)=>dialog\(\{title:'Copyright',body:h\('div',\{style:\{[^{}]*\}\},'(?:[^'\\]|\\.)*'\)\}\)\}", ""),
               # plan de reproduction : métadonnées de menu, mentions « (lot N) », « prévu au lot N », « prévu avec CH-xx »
               (r",ch:'CH-\d+(?: lot \d+)?'", ""),
               (r"(?<=\+)\(\w+\?'':' \((?:propositions : )?lot \d+\)'\)", "''"),
               (r"\(f\?'':' \('\+\(n\.startsWith\('eca'\)\?'lot 3':n\.startsWith\('ecq'\)\?'lot 2':'lot 4'\)\+'\)'\)", "''"),
               (r"\+' \(lot \d+\)'", ""), (r"' \((?:propositions : )?lot \d+\)'", "''"),
               (r" \((?:[^()']*?: |[^()']*, )?lot \d+(?:, [^()']*)?\)", ""), (r"\(lot \d+\)", ""),
               (r" : prévue? au lot \d+(?: \([^)]*\))?", " : non disponible"), (r" : prévu avec CH-\d+", " : non disponible"),
               (r"sont (?:prévue?s|livrée?s) au lot \d+(?: \([^)]*\))?", "ne sont pas disponibles"),
               (r"est (?:prévue?|livrée?) au lot \d+(?: \([^)]*\))?", "n’est pas disponible"),
               (r"'Cette section est livrée au '\+\(E\?E\[3\]:'[^']*'\)\+' \(point d’extension '\+\(E\?E\[2\]\[S\.sub\]:'[^']*'\)\+'\)\.'",
                "'Cette section n’est pas disponible.'"),
               (r"(?:prévue?s?|livrée?s?) au lot \d+(?: \([^)]*\))?", "non disponible"),
               (r"\bau lot \d+(?: \([^)]*\))?", ""), (r" : lot \d+\.", " : non disponible."), (r"\s*\(lot \d+\)", ""),
               (r"'lot \d+'\]", "'']"),
               ]
# 2. noms internes du code (fonctions, variables, identifiants d'éléments) : renommés partout, de façon cohérente.
#    Jamais une clé de données : « idDelta » (présentations des contrôles des coûts), « totauxDelta », « source:'delta' » (heures
#    importées) restent tels quels (noms du schéma, TRACES_ADMISES).
RENOMMAGES = [("ecaIsCrb", "ecaRefExterne"), ("ECA_CRB", "ECA_REF_EXT"), ("svCondNpk", "svCondCat"), ("svDpDocHTML", "svDocHTML"),
              ("ecaEbkpElements", "ecaEltListe"), ("ecaEbkpBrowser", "ecaEltNavigateur"), ("ecaEbkpDialog", "ecaEltDialogue"),
              ("ecaEbkpCode", "ecaEltCode"), ("ecaEbkp", "ecaElt"), ("feBkpImport", "feCfcImport"), ("feBkpSuggest", "feCfcSuggestion"),
              ("feBkp", "feCfc"), ("ec4ImportSia451", "ec4ImportEchange"), ("ec4ExportSia451", "ec4ExportEchange"),
              ("deltaImport", "ihImport"), ("deltaParseCSV", "ihLireCSV"), ("deltaDecode", "ihDecoder"), ("deltaFileChosen", "ihFichierChoisi"),
              ("deltaAffaireFromName", "ihAffaireDuNom"), ("deltaMatchCollab", "ihCollabCorrespondant"), ("deltaNormalize", "ihNormaliser"),
              ("deltaRenderPreview", "ihApercu"), ("deltaDate", "ihDate"), ("_deltaFile", "_ihFichier"), ("_deltaParsed", "_ihLu"),
              ("_deltaBatch", "_ihLot"), ("mapDeltaPhase", "ihPhase"), ("ccListDeltakv", "ccListEchange"), ("dvImpDeltakv", "dvImpEchange"),
              ("dvListDeltakv", "dvListEchange"), ("deltakv", "echange")]
# identifiants d'éléments et genres internes (entre guillemets ou dans un identifiant composé) : (motif, remplacement)
RENOMMAGES_ID = [(r"(?<![\w-])delta-filename(?![\w-])", "ih-nom"), (r"(?<![\w-])delta-file(?![\w-])", "ih-fichier"),
                 (r"(?<![\w-])delta-preview(?![\w-])", "ih-apercu"), (r"(?<![\w-])delta-aff-", "ih-aff-"),
                 (r"(?<![\w])import-delta(?![\w-])", "import-heures"), (r"(['\"])eccc\1", r"\1ecouts\1")]
# 2 bis. reprise de session : un identifiant d'écran renommé ci-dessus (RENOMMAGES_ID) peut rester enregistré dans le navigateur
#    (dernier écran ouvert, version servie précédente) ; il mènerait à l'écran « pas encore disponible » titré de cet ancien nom.
#    Garde générique, sans l'ancien nom : écran inconnu au démarrage (après les renvois de la coquille) → écran de départ.
REPRISE_ECRAN = re.compile(r"(let last='([\w-]+)';\s*try\{\s*last=localStorage\.getItem\('sg3_view'\)\|\|last;\s*\}catch\(_\)\{\}\s*"
                           r"go\(last\);)")
REPRISE_ECRAN_GARDE = r"\1 if(VIEW&&VIEWS._todo&&VIEW.v===VIEWS._todo&&VIEW.id!=='\2') go('\2');"
# 3. contrôle final : plus aucune trace, sauf les noms liés aux données de la base (schéma d'origine, clés des modèles d'impression :
#    invisibles, aucun échange) et, en nombre limité, les valeurs servant à ÉCARTER ou RENOMMER ces traces dans la base
TRACES = re.compile(r"[A-Za-z0-9_$-]*(?:(?i:crb|npk|sia ?451|ebkp|dpdoc|deltakv|delta ?project|deltasub|manual_fr|javap|tablemodel)"   # BKP = CFC : gardé
                    r"|\bDELTA\b)[A-Za-z0-9_$-]*")
TRACES_ADMISES = {"BKP", "EBKPELEMENT_ID", "ebkpelement", "ebkptobkp", "ebkp", "costestimatedpdoc", "dpdoc", "devisNpkPositionTable",
                  "projectFeeBkpCalculation"}
TRACES_LIMITEES = {"crb": 1,     # filtre /crb/i : écarte des listes les valeurs de référence sous licence
                   "DELTA": 6}   # anciens libellés de la base à renommer (« … Originaux », « … Files », préfixe « DELTA … »)
# 3 bis. autres traces (09.12.2026) : nom coupé par une balise, mot « delta » isolé, ancien logiciel et ses documents, renvois à son
#    code (classes, octets, fichier des libellés), plan de reproduction (CH-xx, lot N), entrée Copyright, profil d'aperçu
TRACES2 = [
    ("nom coupé par une balise", r"(?i)delta\s*(?:<[^>]*>\s*)+(?:sub|project)"),
    ("mot « delta »", r"(?<![A-Za-z])delta(?![A-Za-z])"),
    ("eccc", r"(?i)(?<![a-z])eccc(?![a-z])"),
    ("ancien logiciel / ancienne base", r"(?i)ancien(?:ne)? (?:logiciel|base)"),
    ("[Ancien document]", r"Ancien document"),
    ("l’original", r"(?:de |du |dans )l[’']original\b"),
    ("relevé dans le code", r"(?i)relevé (?:dans le|au) (?:code|bytecode)"),
    ("plan de reproduction (CH-xx)", r"\bCH-[01]\d\b"),
    ("plan de reproduction (lot N)", r"\blots? \d\b"),
    ("fichier des libellés d'origine", r"Strings\.db|\brsrc/"),
    ("renvoi au code d'origine", r"\b[A-Z]\w+\.\w+@\d+|@\d+-\d+\b|\b[A-Z]\w*(?:Dialog|Frame)\.\w+\b"),
    ("Copyright", r"Copyright"),
    ("profil d'aperçu", r"SG_APERCU_CLAUDE=(?!false;)"),
    ("note de travail", r"\bsg3_\w+\.js\b|\(bloc \d+|(?i:aperçus? (?:de )?Claude)"),   # textes affichés : fichiers sources, numéros de bloc
]
# mots « delta » et genres admis : nom grec dans la table des signes, valeur enregistrée dans les heures importées
TRACES2_ADMISES = re.compile(r"'Δ':'delta'|source(?:===|:)'delta'")
# 4. adresses : aucune ressource ni échange avec un site externe (seuls l'espace de noms SVG, l'ordinateur lui-même et le lien
#    « carte des environs », ouvert seulement sur un clic, sont admis), sauf les géoservices publics du module « Parcelle & règlements »
#    (20.10.2026) : geo.admin.ch (recherche d'adresse, identify, vignettes WMS, carte fédérale) et le service web RDPPF vaudois —
#    appelés seulement à la demande (boutons de recherche), le reste passe par le relais du serveur (/api/proxy).
URL = re.compile(r"""https?://([^/\s'"`<>\\):]+)""")
HOTES_ADMIS = {"www.w3.org", "127.0.0.1", "localhost", "map.search.ch",
               "api3.geo.admin.ch", "wms.geo.admin.ch", "map.geo.admin.ch", "www.rdppf.vd.ch",
               "www.geo.vd.ch",   # Faisabilité ▸ « Voir sur geo.vd.ch » (21.10.2026)
               "dam-api.bfs.admin.ch"}   # indice des prix de la construction de l'OFS, devis (07.11.2026)
# 5. commentaire resté dans le texte (hors repère /*sgimp:…*/ et motifs écrits en chaîne)
COMM_RESTE = re.compile(r"/\*(?!sgimp:)\s*[A-Za-zÀ-ÿ─—•]")
# 6. gabarits PDF intégrés (papier des contrats et factures) : seuls ceux dont l'empreinte SHA-256 est approuvée ici sont servis —
#    un gabarit fait à partir d'un document réel garde le texte de ce document. Après remplacement des gabarits par des versions
#    vierges : python3 nas/nettoyer.py --empreintes-pdf SUBGestion3.html, contrôler, puis ajouter les empreintes ici.
PDF_APPROUVES = {
    # "empreinte sha256": "OFFRE_TMPL — papier vierge du contrat (date)",
    # gabarits nettoyés (audit F3) puis contrôlés le 09.12.2026 : rendu page par page, texte pdf.js et flux bruts, aucune métadonnée,
    # aucune donnée de la liste locale ; seul le papier du bureau (en-tête, pied, logo, intitulés et conditions fixes)
    "d2ee46cb1e806ca3a581fbf03d796c989e4a22bd769a8558f8c0c8a19b663e81": "OFFRE_TMPL — papier du contrat, 11 pages (09.12.2026)",
    "0f71e5a05f8bfa48baca721d27fded36fc01b8b25ecaa77e878ff7e66b1a16c7": "FA_TMPL — papier de la facture, 2 pages (09.12.2026)",
    "307dcaa1b218a5ab3d21f09d8176dd8ce3308819c9ee5cec079e75f5fa4925c9": "PG1_TMPL — 1re page de facture (09.12.2026)",
    "a708264ae5a7d62495cd4389220f6234562f995faeeb3c369657e5e1fb6dc03e": "PG2_TMPL — page A4 vierge (09.12.2026)",
}
# 7. données du bureau et de ses clients : liste locale, hors de git (nas/controle_donnees.txt ; NETTOYER_DONNEES=<fichier>)
#    une ligne par chaîne interdite ; « chaîne => remplacement » = remplacée dans la version servie ; « !chaîne » = admise (faux
#    positif : mot courant de l'interface) ; « ?chaîne » = donnée du bureau TOLÉRÉE en attendant la décision de Paulo (identité du
#    bureau imprimée sur son papier : adresse, téléphone, IBAN, courriels, nom du gérant) : jamais acceptée en silence, chaque
#    chaîne trouvée est listée à chaque passage, et refusée avec NETTOYER_STRICT=1 ; « # … » = commentaire. Créée par
#    --extraire-donnees à partir des exports du bureau.
DONNEES = os.environ.get("NETTOYER_DONNEES") or os.path.join(ICI, "controle_donnees.txt")
BUREAU = {"substances", "substances architectes", "substances architectes sàrl", "monsieur", "madame"}   # nom du bureau (marque de l'app)
STRICT = bool(os.environ.get("NETTOYER_STRICT"))


def retirer(textes):
    """Applique RETRAITS, RETRAITS_RE, RENOMMAGES et RENOMMAGES_ID (hors bibliothèques tierces et données binaires)."""
    vus = {a: 0 for a, _ in RETRAITS}
    # collision = ancien ET nouveau nom dans le MÊME document (la coquille et le cadre Facturation sont deux documents) : une
    # source déjà renommée emploie le nouveau nom, l'autre document garde l'ancien → renommage qui les remet d'accord.
    for a0, nv in RENOMMAGES:
        if any(re.search(r"\b" + re.escape(a0) + r"\b", t) and re.search(r"\b" + re.escape(nv) + r"\b", t) for t in textes):
            raise SystemExit("✗ nom de remplacement déjà utilisé : " + nv)
    for motif, nv in RENOMMAGES_ID:
        nv0 = nv.replace("\\1", "")
        if any(re.search(motif, t) and re.search(r"(?<![\w-])" + re.escape(nv0) + r"(?![\w-])", t) for t in textes):
            raise SystemExit("✗ identifiant de remplacement déjà utilisé : " + nv0)
    def f(x):
        for a, b in RETRAITS:
            vus[a] += x.count(a); x = x.replace(a, b)
        for a, b in RETRAITS_RE:
            x = re.sub(a, b, x, flags=re.S)
        for a, b in RENOMMAGES:
            x = re.sub(r"\b" + re.escape(a) + r"\b", b, x)
        for a, b in RENOMMAGES_ID:
            x = re.sub(a, b, x)
        return x
    sortie = [hors_b64(t, f) for t in textes]
    if os.environ.get("NETTOYER_LISTE"):
        absents = [a for a, n in vus.items() if not n]
        if absents:
            print("(info) retraits sans objet (source déjà corrigée ?) :", absents)
    return sortie


def controle_traces(t):
    """→ liste des traces non admises et des sites externes (hors bibliothèques tierces et données binaires)."""
    vus, hotes, autres = {}, set(), {}
    def f(x):
        for m in TRACES.finditer(x):
            vus[m.group(0)] = vus.get(m.group(0), 0) + 1
        y = TRACES2_ADMISES.sub(" ", x)
        for lib, p in TRACES2:
            for m in re.finditer(p, y):
                autres.setdefault(lib, []).append(y[max(0, m.start() - 40):m.end() + 30].replace("\n", " "))
        for m in COMM_RESTE.finditer(y):
            autres.setdefault("commentaire resté", []).append(y[m.start():m.start() + 60].replace("\n", " "))
        hotes.update(h.lower() for h in URL.findall(x))
        return x
    hors_b64(t, f)
    mauvais = [k for k in vus if k not in TRACES_ADMISES and k not in TRACES_LIMITEES]
    mauvais += ["%s ×%d (max %d)" % (k, vus[k], TRACES_LIMITEES[k]) for k in TRACES_LIMITEES if vus.get(k, 0) > TRACES_LIMITEES[k]]
    mauvais += ["%s ×%d : %s" % (lib, len(v), " | ".join(v[:3])) for lib, v in autres.items()]
    return sorted(mauvais), sorted(hotes - HOTES_ADMIS)


def hors_b64(t, fn):
    """Applique fn au texte hors des blocs base64 (polices, modèles PDF, images)."""
    out, pos = [], 0
    for m in B64.finditer(t):
        out.append(fn(t[pos:m.start()])); out.append(m.group(0)); pos = m.end()
    out.append(fn(t[pos:]))
    return "".join(out)


def libelles(t):
    def f(x):
        x = TOLERES.sub("\x01CANADA\x01", x)
        for a, b in LIBELLES:
            x = re.sub(a, b, x)
        return x.replace("\x01CANADA\x01", '"Canada","CAN"')
    return hors_b64(t, f)


def contextes(t, label):
    """NETTOYER_LISTE=1 : mentions restantes (hors base64), avec leur contexte."""
    def f(x):
        for m in re.finditer(INTERDITS, x):
            print(label, "…" + x[max(0, m.start() - 70):m.end() + 50].replace("\n", " ") + "…")
        return x
    hors_b64(t, f)


# ───────────────────────────── données du bureau et de ses clients ─────────────────────────────
def lire_donnees():
    """→ (interdites, remplacements, admises, tolérées) de la liste locale ; arrêt si elle manque (contrôle obligatoire)."""
    if not os.path.isfile(DONNEES):
        raise SystemExit("✗ liste des données interdites introuvable : %s\n  Créez-la (hors de git) à partir des exports du bureau :\n"
                         "  python3 nas/nettoyer.py --extraire-donnees <facturation_data_….json> <base ….json.gz>" % DONNEES)
    interdites, remplacements, admises, tolerees = set(), [], set(), set()
    for ligne in open(DONNEES, encoding="utf-8"):
        ligne = ligne.rstrip("\n")
        if not ligne.strip() or ligne.lstrip().startswith("#"):
            continue
        if ligne.startswith("!"):
            admises.add(ligne[1:].strip()); continue
        if ligne.startswith("?"):
            tolerees.add(ligne[1:].strip()); continue
        if " => " in ligne:
            a, b = ligne.split(" => ", 1)
            remplacements.append((a.strip(), b.strip())); interdites.add(a.strip()); continue
        interdites.add(ligne.strip())
    return {s for s in interdites if s and s not in admises | tolerees}, remplacements, admises, {s for s in tolerees if s}


MOT = re.compile(r"[0-9A-Za-zÀ-ÖØ-öø-ÿ]+")


class Chercheur:
    """Recherche rapide de milliers de chaînes : filtre par les mots présents, puis recherche exacte (aussi avec \\' et &#39;)."""
    def __init__(self, chaines):
        self.ch = []
        for s in chaines:
            mots = [m.lower() for m in MOT.findall(s)]
            if mots:
                self.ch.append((s, mots))

    def dans(self, texte, label, out):
        mots = set(m.lower() for m in MOT.findall(texte))
        for s, ms in self.ch:
            if all(m in mots for m in ms):
                for v in {s, s.replace("'", "\\'"), s.replace("'", "&#39;"), s.replace("'", "’")}:
                    i = texte.find(v)
                    if i >= 0 and not (re.fullmatch(r"\d{2}[A-Z]{3,4}\d?", s) and (
                            (i and texte[i - 1].isalnum()) or (i + len(v) < len(texte) and texte[i + len(v)].isalnum()))):
                        out.append((label, s)); break


def blocs_decodes(t):
    """Contenu décodé des données base64 (hors bibliothèques tierces, déjà contrôlées par leur empreinte) : (libellé, octets)."""
    for m in B64.finditer(t):
        s = m.group(0)
        if s.startswith("<script"):
            continue
        mime = s[5:s.index(";")] if s.startswith("data:") else "brut"
        b = s.split(",", 1)[1] if s.startswith("data:") else s
        try:
            raw = base64.b64decode(b + "=" * (-len(b) % 4))
        except Exception:
            continue
        nom = re.search(r"(\w+)\s*=\s*['\"`]?\s*$", t[max(0, m.start() - 80):m.start()])
        yield (nom.group(1) if nom else mime), mime, raw


def texte_pdf(raw):
    """Texte brut d'un PDF : octets + flux FlateDecode décompressés (latin-1)."""
    parts = [raw.decode("latin-1")]
    for m in re.finditer(rb"stream\r?\n", raw):
        fin = raw.find(b"endstream", m.end())
        if fin < 0:
            continue
        try:
            parts.append(zlib.decompress(raw[m.end():fin]).decode("latin-1"))
        except Exception:
            pass
    return "\n".join(parts)


def controle_donnees(page, fx, clients):
    """→ (données interdites retrouvées, gabarits PDF non approuvés, données tolérées retrouvées) : texte et données décodées."""
    interdites, _, admises, tolerees = lire_donnees()
    clients = {c for c in clients if " " in c.strip() and c.lower() not in BUREAU and c not in admises}
    tol_cl = {c for c in clients if any(x.lower() in c.lower() for x in tolerees)}   # ex. nom du gérant comme client
    interdites |= clients - tol_cl
    tolerees = tolerees | tol_cl
    ch = Chercheur((interdites | tolerees) - {x for x in interdites if x.lower() in BUREAU})
    fuites, pdf = [], []
    tout = page + "\n" + fx
    hors_b64(tout, lambda x: ch.dans(x, "texte", fuites) or x)
    for nom, mime, raw in blocs_decodes(tout):
        if raw[:5] == b"%PDF-":
            h = hashlib.sha256(raw).hexdigest()
            if h not in PDF_APPROUVES:
                pdf.append("%s (sha256 %s, %d octets)" % (nom, h, len(raw)))
            ch.dans(texte_pdf(raw), "PDF " + nom, fuites)
        else:
            if raw[:2] == b"\x1f\x8b":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            ch.dans(raw.decode("latin-1"), "données " + nom, fuites)
            try:
                ch.dans(raw.decode("utf-8"), "données " + nom, fuites)
            except UnicodeDecodeError:
                pass
    # données « cuites » de Facturation
    tol = sorted({"%s : « %s »" % x for x in fuites if x[1] in tolerees})
    fuites = ["%s : « %s »" % x for x in fuites if x[1] not in tolerees]
    if re.search(r"setItem\(\s*['\"]sa_\w+['\"]\s*,\s*['\"`]\s*[\[{]", fx) or "sa_seed_ver" in fx:
        fuites.append("Facturation : données de départ « cuites » (localStorage.setItem('sa_…', '[…]') ou sa_seed_ver)")
    return sorted(set(fuites)), pdf, tol


def extraire_donnees(fichiers, sortie):
    """Liste des chaînes interdites tirée des exports du bureau (noms, adresses, projets, codes d'affaire, IBAN, courriels…)."""
    S = set()
    def ajoute(v):
        if not isinstance(v, str):
            return
        v = " ".join(v.replace("\n", " ").split())
        if len(v) >= 6 and (" " in v or "@" in v or re.fullmatch(r"CH\d{2}[0-9A-Z ]{10,}", v)):
            S.add(v)
        for l in re.split(r"[\n,]", v):
            l = l.strip()
            if len(l) >= 8 and " " in l and not l.isdigit():
                S.add(l)
    def code(v):
        if isinstance(v, str) and re.fullmatch(r"\d{2}[A-Z]{3,4}\d?", v.strip()) and v.strip() != "99TST":
            S.add(v.strip())
    CLES = {"nom", "adr", "padr", "projet", "projetCourt", "client", "mo", "email", "iban", "tel", "cl_nom", "cl_adr"}   # pas les
    # localités seules ni les textes libres des heures : trop courants (faux positifs)
    def parcourir(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in CLES:
                    ajoute(v)
                if k in ("affaire", "code", "id"):
                    code(v)
                parcourir(v)
        elif isinstance(o, list):
            for v in o:
                parcourir(v)
    for f in fichiers:
        if f.endswith(".gz"):
            d = json.load(gzip.open(f, "rt", encoding="utf-8"))
            T = d.get("tables") or {}
            for t, champs in (("contactowner", ("NAME1", "NAME2")), ("contact", ("NAME1", "NAME2", "NAME3", "STREET", "EMAIL1")),
                              ("project", ("TITLE",)), ("appuser", ("NAME", "EMAIL")),
                              ("bankaccount", ("IBAN", "NAME", "STREET"))):
                for r in (T.get(t) or {}).values():
                    v = r.get("v") or {}
                    for c in champs:
                        ajoute(v.get(c))
                    if t in ("contactowner", "contact") and v.get("NAME1") and v.get("NAME2"):
                        ajoute("%s %s" % (v["NAME2"], v["NAME1"])); ajoute("%s %s" % (v["NAME1"], v["NAME2"]))
                    if t == "project":
                        code(v.get("NUMBER"))
        elif f.endswith(".json"):
            d = json.load(open(f, encoding="utf-8"))
            for k, v in (d.items() if isinstance(d, dict) else []):
                if isinstance(v, str) and v[:1] in "[{":
                    try:
                        v = json.loads(v)
                    except ValueError:
                        pass
                parcourir(v)
        else:   # page contenant encore le bloc des données de départ
            t = open(f, encoding="utf-8").read()
            for m in re.finditer(r"setItem\('(sa_\w+)','((?:[^'\\]|\\.)*)'\)", t):
                try:
                    parcourir(json.loads(m.group(2).replace("\\'", "'")))
                except ValueError:
                    pass
    S = {s for s in S if s.lower() not in BUREAU and not re.fullmatch(r"[\d .,'-]+", s)}
    anciennes = []
    if os.path.isfile(sortie):
        anciennes = [l.rstrip("\n") for l in open(sortie, encoding="utf-8") if l.startswith(("!", "?", "#")) or " => " in l]
    gardees = {l[1:].strip() for l in anciennes if l.startswith(("!", "?"))}
    S -= gardees
    with open(sortie, "w", encoding="utf-8") as fh:
        fh.write("# Données du bureau et de ses clients interdites dans la version servie (nas/nettoyer.py). HORS DE GIT.\n"
                 "# « chaîne => remplacement » : remplacée ; « !chaîne » : admise (faux positif) ; une chaîne par ligne.\n"
                 "# « ?chaîne » : donnée du bureau tolérée, listée à chaque passage, refusée avec NETTOYER_STRICT=1.\n")
        for l in anciennes:
            if not l.startswith("# Données") and not l.startswith("# « chaîne") and not l.startswith("# « ?chaîne"):
                fh.write(l + "\n")
        for s in sorted(S):
            fh.write(s + "\n")
    os.chmod(sortie, 0o600)
    print("✓ %d chaînes → %s (fichier local, ignoré par git)" % (len(S), sortie))


# ───────────────────────────── serveur et docker-compose.yml ─────────────────────────────
# noms de fichiers et clés de données DÉJÀ présents sur le NAS (base, copies horaires, méta de reprise, auteur des enregistrements
# repris) : les renommer déplacerait ou masquerait des données ; à faire seulement lors d'une reprise planifiée.
SERVEUR_ADMIS = re.compile(r"\"deltasub_%s\.sqlite\"|\"deltasub_\"|'import_deltaproject'|/donnees/deltasub\.sqlite")
SERVEUR_TRACES = [("ancien logiciel", r"(?i)delta ?project|deltasub|delta<|DELTA[A-Za-z]|outils_deltaproject|manual_fr|"
                                      r"\bjavap\b|\bbytecode\b|Strings\.db|\brsrc\b|\bspec_\d|\bancien(?:ne)?s? (?:logiciel|base)\b|"
                                      r"\bextraction\b|LICENCE|KEY_GENERATOR|convertir_modeles"),
                  ("plan de reproduction", r"\bCH-[01]\d\b|\blots? \d\b"),
                  ("renvoi au code d'origine", r"\b[A-Z]\w+\.\w+@\d+|@\d+-\d+\b|\b[A-Z]\w*(?:Dialog|Frame)\b")]
VARIABLES = (r"\bDELTASUB_(\w+)", r"SUBGESTION_\1")   # variables d'environnement du serveur et de docker-compose.yml
SERVEUR_REMPL = [
    (r"\"~/Library/Application Support/DeltaSub\"", '"~/Library/Application Support/SUBGestion"'),
    (r"\"deltasub\.sqlite\"", '"subgestion.sqlite"'), (r"\"Sauvegarde DeltaSub\"", '"Sauvegarde SUBGestion"'),
    VARIABLES,
    (r"\"/DeltaSub\.html\"", '"/moteur_local.html"'), (r"\"DeltaSub\.html\"", '"moteur_local.html"'),
    (r"\"/Applications/DELTAproject\.app/[^\"]*manual_fr\.pdf\"", '""'), (r"/aide/manual_fr\.pdf", "/aide/manuel.pdf"),
    (r"filename=\\?\"manual_fr\.pdf\\?\"", 'filename="manuel.pdf"'),
    (r"deltasub-base", "subgestion-base"),
    (r"\bCH-\d+(?: lot \d+)?(?: \([^)]*\))? : ", ""), (r"\bCH-\d+(?: lot \d+)? ", ""),
    (r"(?<=[ (])de Deltaproject\b", "de la base reprise"), (r"(?<=[ (])depuis Deltaproject\b", "depuis la base reprise"),
    (r"Reprise Deltaproject", "Reprise des données"), (r"Deltaproject :", "base reprise :"), (r"Deltaproject\b", "base reprise"),
    (r"DeltaSub", "SUBGestion"),
]
SERVEUR_NOMS = [("_ch08_manual", "_ch08_aide"), ("MANUEL_FR", "AIDE_PDF")]
# Code qui ne sert qu'à la reprise des données de l'ancien logiciel (sur le Mac, jamais sur le NAS) : RETIRÉ de la copie déployée
# (par l'arbre Python, avant les renommages). Le NAS ne garde que ce qu'il lit en service : la clé meta lue par /api/ping
# ('import_deltaproject'), le préfixe des copies horaires et le chemin de la base (SERVEUR_ADMIS).
REPRISE_FONCTIONS = {"_ch08_touched", "_ch08_warn", "_autre_ref", "_reprendre", "_batiment_edites", "_projet", "parse_schema",
                     "conv", "collections_extraction", "import_deltaproject"}
REPRISE_NOMS = {"SKIP_TABLES", "SKIP_COLUMNS", "IMPORT_WHO", "PROTECTED", "PROTECTED_IF_EDITED", "CH08_PIT", "CH08_CLE", "REF_CLE",
                "CH10_CATEGORIES", "CH10_ZIP_MAX"}
REPRISE_OPTIONS = {"--importer-deltaproject": "importer_deltaproject", "--force": "force"}
# import des anciens modèles (.zip) : déjà refusé sur la base du bureau ; la copie déployée ne garde que ce refus
MODELES_ZIP = ("ch10_modeles_zip", '    h._send(404, js({"ok": False, "error": "Import des modèles : non disponible sur ce serveur."}))\n'
                                   "    return _ch03_vider(h)\n")


def retirer_reprise(src):
    """Retire de la source (déjà sans commentaires) les fonctions, constantes, options et branches de la reprise ; arrêt si une
    référence à un élément retiré subsiste ou si un élément attendu manque (source du serveur changée : relire cette liste)."""
    arbre = ast.parse(src)
    lignes = src.split("\n")
    zones, vus, corps = [], set(), None

    def entier(n):   # l'instruction occupe seule ses lignes (pas de « ; » ni d'autre instruction sur la même ligne)
        l0, l1 = lignes[n.lineno - 1], lignes[n.end_lineno - 1]
        if l0[:n.col_offset].strip() or l1[n.end_col_offset:].strip():
            raise SystemExit("✗ serveur : instruction de reprise mêlée à une autre ligne %d" % n.lineno)
        return (n.lineno, n.end_lineno)

    def cibles(n):
        if isinstance(n, ast.Assign):
            return [x.id for x in n.targets if isinstance(x, ast.Name)]
        if isinstance(n, (ast.AugAssign, ast.AnnAssign)) and isinstance(n.target, ast.Name):
            return [n.target.id]
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) \
                and isinstance(n.value.func.value, ast.Name):
            return [n.value.func.value.id]   # CH08_CLE.update(…)
        return []

    for n in arbre.body:
        if isinstance(n, ast.FunctionDef) and n.name in REPRISE_FONCTIONS:
            zones.append(entier(n)); vus.add(n.name)
        elif isinstance(n, ast.FunctionDef) and n.name == MODELES_ZIP[0]:
            corps = (n.body[0].lineno, n.body[-1].end_lineno); vus.add(n.name)
        elif cibles(n) and all(x in REPRISE_NOMS for x in cibles(n)):
            zones.append(entier(n)); vus.update(cibles(n))
        elif isinstance(n, ast.FunctionDef) and n.name == "main":
            for s in ast.walk(n):
                for b in [x for x in getattr(s, "body", []) if isinstance(x, ast.stmt)]:
                    if isinstance(b, ast.Expr) and isinstance(b.value, ast.Call) and isinstance(b.value.func, ast.Attribute) \
                            and b.value.func.attr == "add_argument" and b.value.args and isinstance(b.value.args[0], ast.Constant) \
                            and b.value.args[0].value in REPRISE_OPTIONS:
                        zones.append(entier(b)); vus.add(b.value.args[0].value)
                    elif isinstance(b, ast.If) and isinstance(b.test, ast.Attribute) and b.test.attr in REPRISE_OPTIONS.values():
                        zones.append(entier(b)); vus.add("if " + b.test.attr)
    attendus = REPRISE_FONCTIONS | REPRISE_NOMS | set(REPRISE_OPTIONS) | {MODELES_ZIP[0], "if importer_deltaproject"}
    if attendus - vus:
        raise SystemExit("✗ serveur : éléments de reprise introuvables (source changée ?) : %s" % ", ".join(sorted(attendus - vus)))
    if corps:
        zones.append(corps + ("corps",))
    for z in sorted(zones, reverse=True):
        if len(z) == 3:
            lignes[z[0] - 1:z[1]] = MODELES_ZIP[1].rstrip("\n").split("\n")
        else:
            del lignes[z[0] - 1:z[1]]
    res = "\n".join(lignes)
    arbre = ast.parse(res)
    restes = sorted({x.id for x in ast.walk(arbre) if isinstance(x, ast.Name) and x.id in REPRISE_FONCTIONS | REPRISE_NOMS}
                    | {x.attr for x in ast.walk(arbre) if isinstance(x, ast.Attribute) and x.attr in REPRISE_OPTIONS.values()})
    if restes:
        raise SystemExit("✗ serveur : références à du code de reprise retiré : %s" % ", ".join(restes))
    return res


def py_sans_commentaires(src):
    """Docstrings remplacées par « pass » (ou retirées) et commentaires retirés (shebang et encodage gardés), par ast + tokenize."""
    arbre = ast.parse(src)
    lignes = src.split("\n")
    zones = []
    for n in ast.walk(arbre):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            d = n.body[0]
            if isinstance(d, ast.Expr) and isinstance(getattr(d, "value", None), ast.Constant) and isinstance(d.value.value, str):
                zones.append((d.lineno, d.col_offset, d.end_lineno, d.end_col_offset))
    for (l0, c0, l1, c1) in sorted(zones, reverse=True):
        a, b = lignes[l0 - 1][:c0], lignes[l1 - 1][c1:]
        lignes[l0 - 1:l1] = [a + "pass" + b]
    src = "\n".join(lignes)
    out = []
    toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    retire = {}
    for t in toks:
        if t.type == tokenize.COMMENT and not (t.start[0] <= 2 and (t.string.startswith("#!") or "coding" in t.string)):
            retire.setdefault(t.start[0], t.start[1])
    for i, l in enumerate(src.split("\n"), 1):
        if i in retire:
            l = l[:retire[i]].rstrip()
            if not l.strip():
                continue
        out.append(l)
    res = "\n".join(out) + "\n"
    ast.parse(res)
    return res


def traces_serveur(t):
    """Traces de l'ancien logiciel restées dans un texte de déploiement : [(motif, extrait)]."""
    return [(lib, t[max(0, x.start() - 40):x.end() + 30].replace("\n", " "))
            for lib, p in SERVEUR_TRACES for x in re.finditer(p, t)]


def texte_deploye(t, transformer, quoi):
    """Texte de déploiement (serveur, docker-compose.yml, lanceur) : noms admis (SERVEUR_ADMIS) mis à l'abri, transformer(t)
    appliqué, puis contrôle des traces (SERVEUR_TRACES) — arrêt s'il en reste. Rend (texte, noms admis gardés)."""
    gardes = {}

    def garde(m):
        k = "\x02%d\x02" % len(gardes); gardes[k] = m.group(0); return k
    t = transformer(SERVEUR_ADMIS.sub(garde, t))
    reste = traces_serveur(t)
    for k, v in gardes.items():
        t = t.replace(k, v)
        reste = [(lib, x.replace(k, v)) for lib, x in reste]   # extraits du message : noms admis remis à la place des marqueurs
    reste = [(lib, re.sub(r"^\d*\x02|\x02\d*$", "", x)) for lib, x in reste]   # marqueur coupé au bord d'un extrait
    if reste:
        raise SystemExit("✗ %s : traces restantes (%d) :\n  %s"
                         % (quoi, len(reste), "\n  ".join("%s : …%s…" % r for r in reste[:25])))
    return t, set(gardes.values())


def nettoyer_serveur(src_f, dest_f):
    src = open(src_f, encoding="utf-8").read()
    t = retirer_reprise(py_sans_commentaires(src))
    for a, b in SERVEUR_NOMS:
        if re.search(r"\b" + re.escape(b) + r"\b", t):
            raise SystemExit("✗ serveur : nom de remplacement déjà utilisé : " + b)
        t = re.sub(r"\b" + re.escape(a) + r"\b", b, t)

    def transformer(t):
        t = re.sub(r"serveur_deltasub\.py", os.path.basename(dest_f), t)   # messages qui nomment le fichier du serveur déployé
        for a, b in SERVEUR_REMPL:
            t = re.sub(a, b, t)
        # une copie déployée sans sa variable de base (docker-compose.yml non rechargé) s'arrêterait au lieu d'ouvrir une base vide
        m = re.search(r"^DB_PATH = .*$", t, re.M)
        if not m:
            raise SystemExit("✗ serveur : ligne DB_PATH introuvable")
        return t[:m.end()] + ("\nif not os.environ.get(\"SUBGESTION_DB\"):\n    sys.exit(\"SUBGESTION_DB absente : rechargez "
                              "docker-compose.yml (Container Manager ▸ Projet ▸ subgestion ▸ Action ▸ Construire).\")") + t[m.end():]
    t, gardes = texte_deploye(t, transformer, "serveur")
    ast.parse(t)
    compile(t, dest_f, "exec")
    open(dest_f, "w", encoding="utf-8").write(t)
    print("✓ Serveur nettoyé : %s (%.0f Ko ; reprise, commentaires et docstrings retirés, noms renommés ; données gardées : %s)"
          % (dest_f, len(t.encode("utf-8")) / 1e3, ", ".join(sorted(gardes))))


RELAIS = '''#!/usr/bin/env python3
"""Lanceur de transition (nas/preparer.sh) : tant que le conteneur garde son ancienne configuration (projet pas encore
reconstruit par Container Manager ▸ Projet ▸ subgestion ▸ Action ▸ Construire), il démarre le serveur SUBGestion avec les
réglages de cette configuration. À retirer après « Construire » : bash nas/preparer.sh --retirer-ancien."""
import os, runpy, sys
ICI = os.path.dirname(os.path.abspath(__file__))
SERVEUR = os.path.join(ICI, "%(serveur)s")
CLES = %(cles)r
if not os.environ.get("SUBGESTION_DB"):
    for k in sorted(os.environ):
        if k.endswith("_DB") and k != "SUBGESTION_DB" and os.environ.get(k[:-3] + "_PAGE"):
            for s in CLES:
                if os.environ.get(k[:-3] + "_" + s) and not os.environ.get("SUBGESTION_" + s):
                    os.environ["SUBGESTION_" + s] = os.environ[k[:-3] + "_" + s]
            break
print("Lanceur de transition : reconstruire le projet (Container Manager ▸ Projet ▸ subgestion ▸ Action ▸ Construire).",
      file=sys.stderr)
sys.argv[0] = SERVEUR
runpy.run_path(SERVEUR, run_name="__main__")
'''


def relais_serveur(dest_f, serveur_f):
    """Lanceur de transition écrit sous l'ANCIEN nom du fichier du serveur (celui que lance l'ancienne configuration du conteneur) :
    « Redémarrer » ou un redémarrage du NAS avant « Construire » démarre le serveur nettoyé au lieu d'échouer en boucle."""
    srv = open(serveur_f, encoding="utf-8").read()
    cles = tuple(sorted(set(re.findall(r"SUBGESTION_(\w+)", srv))))
    if "DB" not in cles or "PAGE" not in cles:
        raise SystemExit("✗ lanceur : variables SUBGESTION_DB / SUBGESTION_PAGE absentes du serveur nettoyé")
    t = RELAIS % {"serveur": os.path.basename(serveur_f), "cles": cles}
    reste = traces_serveur(t)
    if reste:
        raise SystemExit("✗ lanceur : traces restantes (%d) :\n  %s" % (len(reste), "\n  ".join("%s : …%s…" % r for r in reste)))
    ast.parse(t)
    open(dest_f, "w", encoding="utf-8").write(t)
    print("✓ Lanceur de transition : %s → %s" % (dest_f, os.path.basename(serveur_f)))


def nettoyer_compose(src_f, dest_f, serveur):
    out = []
    for l in open(src_f, encoding="utf-8").read().split("\n"):
        if l.lstrip().startswith("#") and len(l) - len(l.lstrip()) <= 2:   # commentaires de la structure (pas dans un bloc « | »)
            continue
        l = re.sub(r"\s+#\s.*$", "", l) if not re.search(r"['\"].*#.*['\"]", l) else l
        out.append(l)
    t = "\n".join(out).strip("\n") + "\n"
    t = re.sub(r"/app/serveur_deltasub\.py", "/app/" + serveur, t)
    t, _ = texte_deploye(t, lambda t: re.sub(VARIABLES[0], VARIABLES[1], t), "compose")
    if "SUBGESTION_DB" not in t:
        raise SystemExit("✗ compose : SUBGESTION_DB absente")
    open(dest_f, "w", encoding="utf-8").write(t)
    print("✓ docker-compose.yml nettoyé : %s (serveur %s, variables SUBGESTION_*)" % (dest_f, serveur))


# ───────────────────────────── page ─────────────────────────────
def lire_page(f):
    src = open(f, encoding="utf-8").read()
    m = re.search(r'(<script[^>]*id="fx-src"[^>]*>)(.*?)(</script>)', src, re.S)
    if not m:
        raise SystemExit("✗ Facturation embarquée introuvable (#fx-src)")
    fx = gzip.decompress(base64.b64decode(re.sub(r"\s+", "", m.group(2)))).decode("utf-8")
    return src, m, fx


def empreintes_pdf(f):
    src, m, fx = lire_page(f)
    for nom, mime, raw in blocs_decodes(src[:m.start()] + "\n" + fx + "\n" + src[m.end():]):
        if raw[:5] == b"%PDF-":
            print("%s  %s  (%d octets)%s" % (hashlib.sha256(raw).hexdigest(), nom, len(raw),
                                            "  approuvé" if hashlib.sha256(raw).hexdigest() in PDF_APPROUVES else ""))


def main():
    a = sys.argv[1:]
    if a[:1] == ["--serveur"] and len(a) == 3:
        return nettoyer_serveur(a[1], a[2])
    if a[:1] == ["--compose"] and len(a) == 4:
        return nettoyer_compose(a[1], a[2], a[3])
    if a[:1] == ["--relais"] and len(a) == 3:
        return relais_serveur(a[1], a[2])
    if a[:1] == ["--extraire-donnees"] and len(a) >= 2:
        return extraire_donnees(a[1:], DONNEES)
    if a[:1] == ["--empreintes-pdf"] and len(a) == 2:
        return empreintes_pdf(a[1])
    if len(a) != 2 or a[0].startswith("--"):
        raise SystemExit(__doc__)
    src, m, fx = lire_page(a[0])
    # 1. données de départ de Facturation (bloc retiré des sources le 09.12.2026 : facultatif)
    clients = []
    seed = re.search(r"\n[ \t]*// Seed données si insuffisantes\n\(function\(\)\{\n.*?\n\}\)\(\);\n", fx, re.S)
    if seed:
        fx = fx[:seed.start()] + "\n" + fx[seed.end():]
        clients = re.findall(r'"nom": "([^"]{4,60})"', seed.group(0))[:400]
    _, remplacements, _, _ = lire_donnees()
    for x, y in remplacements:
        fx = fx.replace(x, y)
    # 2. commentaires, 3. libellés
    fx = clean_html(fx, "Facturation")
    page = clean_html(src[:m.start()] + "\x00FX\x00" + src[m.end():], "SUBGestion")
    for x, y in remplacements:
        page = page.replace(x, y)
    if os.environ.get("NETTOYER_LISTE"):
        contextes(page, "[page]"); contextes(fx, "[fx]")
    fx, page = libelles(fx), libelles(page)
    fx, page = retirer([fx, page])
    page, n = REPRISE_ECRAN.subn(REPRISE_ECRAN_GARDE, page, count=1)
    if not n:
        print("⚠ reprise de session : ligne de démarrage introuvable, garde des écrans inconnus non posée (voir REPRISE_ECRAN)")
    # 4. contrôles
    traces, externes = controle_traces(page + "\n" + fx)
    restes = []
    hors_b64(page + "\n" + fx, lambda x: restes.extend(re.findall(INTERDITS, TOLERES.sub("", x))) or x)
    restes = sorted(set(restes))
    fuites, pdf, tol = controle_donnees(page, fx, clients)
    if tol and STRICT:
        fuites += ["(tolérée, refusée par NETTOYER_STRICT) " + x for x in tol]
    elif tol:
        print("⚠ DONNÉES DU BUREAU TOLÉRÉES dans la version servie (%d) — décision de Paulo attendue (« ?… » dans %s ; "
              "NETTOYER_STRICT=1 pour les refuser) :\n  %s" % (len(tol), DONNEES, "\n  ".join(tol)))
    if traces or externes or restes or fuites or pdf:
        raise SystemExit("✗ version servie refusée :\n  traces : %s\n  sites externes : %s\n  restes : %s\n  données du bureau : %s\n"
                         "  gabarits PDF non approuvés (texte d'origine possible, voir PDF_APPROUVES) : %s"
                         % ("\n    ".join(traces[:40]) or "aucune", externes or "aucun", restes[:30] or "aucun",
                            "; ".join(fuites[:20]) or "aucune", "; ".join(pdf) or "aucun"))
    b64 = base64.b64encode(gzip.compress(fx.encode("utf-8"), 9)).decode("ascii")
    b64 = "\n".join(b64[i:i + 120] for i in range(0, len(b64), 120))
    page = page.replace("\x00FX\x00", m.group(1) + b64 + m.group(3))
    open(a[1], "w", encoding="utf-8").write(page)
    print("✓ Version servie nettoyée : %s (%.1f Mo ; %s ; données du bureau contrôlées%s)"
          % (a[1], len(page.encode("utf-8")) / 1e6,
             "données de départ retirées" if seed else "aucune donnée de départ",
             " ; %d donnée(s) du bureau TOLÉRÉE(S), voir ci-dessus" % len(tol) if tol else ""))


if __name__ == "__main__":
    main()
