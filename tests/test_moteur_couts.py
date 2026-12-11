# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, contrôle des coûts partagé : couture (1) serveur du NAS par HTTP (copie locale, base fictive) +
couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class AuteurDeLaDerniereModification(unittest.TestCase):
    """Contrôle des coûts d'une collègue, modifié par quelqu'un d'autre : la date de modification est enregistrée avec le compte qui modifie
    (CHANGEDBY) ; le document reste à son auteur (USERID : « Mes contrôles », protection « auteur uniquement »)."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_controle_des_couts(mutations=[{
            "id": "m1", "numero": 1, "date": "2026-01-15", "type": "variation", "code": "M2", "genreTexte": "Plus-value", "statut": "valide",
            "ttc": 100, "remarque": "mutation fictive"}])
        outillage.enregistrement(b, "costcontroldocument", outillage.DOC_CC).update(USERID="essai.cdp", CHANGEDDATE="2026-05-01")
        cls.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9764, 9765)).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_le_compte_qui_modifie_est_enregistre_l_auteur_reste(self):
        self.p.ouvrir_controle_des_couts()
        self.p.liste_des_ecritures("Mutations", "mutation fictive")
        self.p.geste("await G.droit('#main td','mutation fictive'); await G.cliquer('.menu div','Supprimer l’écriture');")
        self.assertTrue(self.p.dialogue("Voulez-vous vraiment supprimer cette écriture", "Supprimer"))

        def entete():
            return self.p.adm.get("/api/snapshot?t=costcontroldocument").json["tables"]["costcontroldocument"][str(outillage.DOC_CC)]["v"]
        v = outillage.attendre_que(entete, lambda v: v["CHANGEDDATE"] != "2026-05-01", 10)
        self.assertEqual((v.get("CHANGEDBY"), v["USERID"]), ("essai.admin", "essai.cdp"))
        self.assertRegex(self.p.texte("par essai.admin"), r"modifié le \d\d\.\d\d\.\d{4} par essai\.admin")            # bandeau du document ouvert
        self.p.cliquer("#main button", "Contrôles du projet")                                                        # liste du projet : colonne « Par »
        ligne = self.p.geste("const t=await G.attendre(()=>[...document.querySelectorAll('#main tr')].find(x=>G.visible(x)&&x.textContent.includes(%r)));"
                             " return t?t.textContent:'';" % outillage.VARIANTE_CC)
        self.assertIn("essai.admin", ligne)


if __name__ == "__main__":
    unittest.main()
