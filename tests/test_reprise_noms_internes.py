# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale. Demande de Paulo du 09.12.2026 : aucune trace de l'ancien logiciel dans ce que
le NAS sert. Une base préparée par les outils de reprise (reprise_subgestion.py, convertisseurs, sans_noms_internes.py : décor,
lancés comme dans le Terminal) est importée, puis lue par un administrateur et par un collaborateur : ni nom de classe de programme,
ni chemin de l'ancien volume, ni libellé d'origine. Toutes les données ci-dessous sont fictives."""
import gzip, json, os, subprocess, sys, unittest, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

OUTILS = os.path.join(outillage.RACINE, "outils_deltaproject")
CLASSE = "lib.essai.docs.Lettre$StringField|"          # « paquet.Classe$Genre|champ », comme dans un document type repris
CHEMIN = "/Volumes/AncienVolumeFictif/Fichiers"
TABLES = ("modeledocument", "costestimatedpdoc", "hfdoc", "modelegroupe", "formtemplategroup", "defaultpath", "costestimate", "sg_meta", "task")


def document(classe=CLASSE, texte="Madame, Monsieur"):
    """Document type fictif : un texte fixe, un champ et un tableau."""
    return {"reportTitle": "Lettre", "reportType": "lettreEssai", "sections": [{"bands": [
        {"class": "TextBand", "c": [{"class": "TextString", "text": texte}, {"class": "TextField", "f": classe + "titre", "s": "standard"}]},
        {"class": "TableBand", "f": classe.replace("StringField", "TableField") + "tableau"}]}]}


def base_reprise():
    """Base fictive telle qu'une reprise la donnait : noms de classes, chemins et libellés d'origine."""
    b = outillage.base_avec(
        project=[{"ID": 501, "NUMBER": "99TST", "TITLE": "Affaire fictive", "PROJECTSTATECODE": 2}],
        defaultpath=[{"ID": 1, "NAMEFR": "Dossier d’origine", "PATH": CHEMIN, "TYPECODE": 0, "SORTORDER": 1}],
        formtemplategroup=[{"ID": 11, "NAME": "Default", "NAMEFR": "Libellé d’origine", "CATEGORY": "projectTemplates"},
                           {"ID": 12, "NAME": "Standard", "NAMEFR": "Standard", "CATEGORY": "projectTemplates"}],
        hfdoc=[{"ID": "31", "PROJECT_ID": 501, "doc": {"report": document()}}],
        costestimatedpdoc=[{"ID": "71/estimate", "DOCUMENT_ID": 71, "PROJECT_ID": 501, "genre": "estimate", "doc": {"report": document()}}],
        task=[{"ID": 61, "PROJECT_ID": 501, "TITLE": "Ranger " + CHEMIN, "TASKSTATECODE": 1}])
    b["seq"] = 5
    b["tables"]["costestimate"] = {"71": {"v": {"DOCUMENT_ID": 71, "PROJECT_ID": 501, "source": {"fichier": CHEMIN + "/71", "desc": True}}}}
    b["tables"]["modeledocument"] = {"0/lettreEssai-fr": {"v": {"jeu": "0", "type": "lettreEssai", "langue": "fr", "description": "Lettre",
                                                               "report": document()}}}
    b["tables"]["modelegroupe"] = {
        "projectTemplates/Default": {"v": {"categorie": "projectTemplates", "groupe": "Default", "libelle": "Libellé d’origine", "verrouille": True}},
        "projectTemplates/Bureau": {"v": {"categorie": "projectTemplates", "groupe": "Bureau", "libelle": "Libellé du bureau", "verrouille": False}}}
    return b


def outil(nom, *args):
    r = subprocess.run([outillage.PYTHON, "-I", os.path.join(OUTILS, nom)] + list(args), capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise AssertionError("%s : %s" % (nom, (r.stdout + r.stderr)[-1500:]))
    return r


class NomsInternesJamaisServis(unittest.TestCase):
    """Ce que reçoivent les postes après l'import, sur le NAS, du fichier préparé par la reprise."""

    @classmethod
    def setUpClass(cls):
        d = outillage.dossier_temp("sgtests_reprise_")
        export, extraction, sortie = os.path.join(d, "export.json.gz"), os.path.join(d, "extraction_AncienVolume"), os.path.join(d, "reprise.json.gz")
        with gzip.open(export, "wt", encoding="utf-8") as f:
            json.dump(base_reprise(), f)
        os.makedirs(os.path.join(extraction, "tables")); os.makedirs(os.path.join(extraction, "documents"))
        with open(os.path.join(extraction, "schema.txt"), "w", encoding="utf-8") as f:     # une table reprise par CSV
            f.write("== APP.DEFAULTPATH (1 lignes)\n   ID INTEGER(10)\n   NAMEFR VARCHAR(200)\n   PATH VARCHAR(200)\n   TYPECODE INTEGER(10)\n")
        with open(os.path.join(extraction, "tables", "APP.DEFAULTPATH.csv"), "w", encoding="utf-8") as f:
            f.write("ID;NAMEFR;PATH;TYPECODE\n2;Modèles d’origine;%s;1\n" % CHEMIN)
        outil("reprise_subgestion.py", "--base", export, "--extraction", extraction, "--seq-import", "1-1", "--sortie", sortie)
        page = os.path.join(d, "page.html")                                                # la page n'est pas ouverte ici
        with open(page, "w", encoding="utf-8") as f:
            f.write("<!doctype html><title>Essai</title>")
        nas = cls.nas = outillage.ServeurNAS(base=sortie, page=page).demarrer()
        adm = nas.admin_fictif()
        cls.cl = {"admin": adm, "collab": nas.compte_actif(adm, "collab", ip="10.0.0.71")}

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def servi(self, compte, table):
        r = self.cl[compte].get("/api/snapshot?t=" + table)
        self.assertEqual(r.statut, 200, r.texte)
        return {i: e.get("v") for i, e in ((r.json.get("tables") or {}).get(table) or {}).items()}

    def test_documents_types_sans_nom_de_classe(self):
        for compte in ("admin", "collab"):
            rep = self.servi(compte, "modeledocument")["0/lettreEssai-fr"]["report"]
            bandes = rep["sections"][0]["bands"]
            self.assertEqual(bandes[0]["c"][0]["text"], "Madame, Monsieur")
            self.assertEqual([bandes[0]["c"][1]["f"], bandes[1]["f"]], ["x|titre", "x|tableau"], compte)


    def test_chemins_de_l_ancien_volume_jamais_servis(self):
        dossiers = self.servi("collab", "defaultpath")
        self.assertEqual(sorted(dossiers), ["1", "2"])                       # déjà dans la base, et repris de l'extraction
        self.assertEqual([d["PATH"] for d in dossiers.values()], ["", ""])
        devis = self.servi("admin", "costestimate")["71"]
        self.assertEqual(devis["source"], {"fichier": "", "desc": True})     # le reste de la provenance est gardé

    def test_libelles_d_origine_remplaces_avant_l_import(self):
        """Sans attendre qu'un administrateur ouvre l'app (la page ne convertit la base qu'à ce moment)."""
        for compte in ("admin", "collab"):
            groupes = self.servi(compte, "modelegroupe")
            self.assertEqual(groupes["projectTemplates/Default"]["libelle"], "Substances Originaux")     # choix de Paulo, 18.10.2026
            self.assertEqual(groupes["projectTemplates/Bureau"]["libelle"], "Libellé du bureau")         # groupe du bureau : inchangé
            formulaires = self.servi(compte, "formtemplategroup")
            self.assertEqual([formulaires["11"]["NAMEFR"], formulaires["12"]["NAMEFR"]], ["Substances Originaux", "Standard"])
            dossiers = self.servi(compte, "defaultpath")
            self.assertEqual([dossiers["1"]["NAMEFR"], dossiers["2"]["NAMEFR"]], ["Fichiers", "Modèles"])

    def test_rien_d_interne_et_textes_du_bureau_intacts(self):
        for t in TABLES[:-1]:
            texte = json.dumps(self.servi("admin", t), ensure_ascii=False)
            self.assertNotEqual(texte, "{}", t)
            for mot in ("lib.essai", "$StringField", "$TableField", "AncienVolume", "origine"):
                self.assertNotIn(mot, texte, t)
        self.assertEqual(self.servi("admin", "task")["61"]["TITLE"], "Ranger " + CHEMIN)      # texte saisi : jamais réécrit

class AutresVoies(unittest.TestCase):
    """Les deux autres chemins des mêmes données : la base déjà en service, et la reprise directe des documents convertis."""

    def setUp(self):
        self.d = outillage.dossier_temp("sgtests_voies_")
        self.page = os.path.join(self.d, "page.html")
        with open(self.page, "w", encoding="utf-8") as f:
            f.write("<!doctype html><title>Essai</title>")

    def serveur(self, base):
        nas = outillage.ServeurNAS(base=base, page=self.page).demarrer()
        self.addCleanup(nas.arreter)
        return nas

    def test_base_deja_en_service_reprise_par_son_export(self):
        export, sortie = os.path.join(self.d, "export.json.gz"), os.path.join(self.d, "propre.json.gz")
        with gzip.open(export, "wt", encoding="utf-8") as f:
            json.dump(base_reprise(), f)
        outil("sans_noms_internes.py", export, sortie)
        nas = self.serveur(sortie)
        adm = nas.admin_fictif()                                             # les comptes de la base sont gardés
        for t in TABLES:
            r = adm.get("/api/snapshot?t=" + t)
            self.assertEqual(r.statut, 200, r.texte)
            self.assertNotIn("$StringField", r.texte, t)
            if t != "task":                                                  # texte saisi par le bureau
                self.assertNotIn("AncienVolume", r.texte, t)
        self.assertIn("99TST", adm.get("/api/snapshot?t=project").texte)

    def test_copie_de_sauvegarde_exportee_puis_importee(self):
        """Copie SQLite d'une base ancienne → exporter_base_deltasub.py → import."""
        ancien, sortie = self.serveur(base_reprise()), os.path.join(self.d, "export.json.gz")
        ancien.arreter()
        outil("exporter_base_deltasub.py", os.path.join(ancien.dossier, "donnees", "base.sqlite"), sortie)
        texte = self.serveur(sortie).admin_fictif().get("/api/snapshot?t=" + ",".join(TABLES[:-1])).texte
        self.assertIn("x|titre", texte)
        self.assertNotIn("AncienVolume", texte)

    def test_documents_convertis_puis_repris_directement(self):
        """Fichiers fictifs → convertisseurs → commande de reprise du serveur (base d'essai du Mac)."""
        x, f = os.path.join(self.d, "extraction"), os.path.join(self.d, "Fichiers")
        types, docs = os.path.join(f, "ProjectDocuments", "Templates", "TemplateSet-0"), os.path.join(f, "Construction", "Costestimate", "501", "71", "documents")
        for p in (os.path.join(x, "documents"), types, docs, os.path.join(f, "Templates", "projectTemplates", "Default")):
            os.makedirs(p)
        for chemin in (os.path.join(types, "lettreEssai-fr.dpdoc"), os.path.join(docs, "estimate.dpdoc")):
            with zipfile.ZipFile(chemin, "w") as z:
                z.writestr("report.json", json.dumps(document()))
        with open(os.path.join(x, "schema.txt"), "w", encoding="utf-8") as g:
            g.write("")
        outil("convertir_modeles.py", f, os.path.join(x, "documents", "modeles.json"), "--tables", x)
        outil("convertir_docs_devis.py", os.path.join(f, "Construction"), os.path.join(x, "documents", "docs.json"))
        nas = self.serveur("fictive")
        r = nas.commande("--importer-deltaproject", x, "--force")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        adm = nas.admin_fictif()
        for t, attendu in (("modeledocument", "x|titre"), ("costestimatedpdoc", "x|titre"), ("modelegroupe", "Substances Originaux")):
            texte = adm.get("/api/snapshot?t=" + t).texte
            self.assertIn(attendu, texte, t)
            self.assertNotIn("lib.essai", texte, t)

if __name__ == "__main__":
    unittest.main()
