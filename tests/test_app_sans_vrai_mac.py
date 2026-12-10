# -*- coding: utf-8 -*-
"""Couture (3) : l'app dans un Chrome sans fenêtre. Une page d'essai ne joint JAMAIS le vrai serveur du Mac (port 7788) : ni
appairage, ni fenêtre sur le Mac de Paulo (tests/LISEZMOI.md « Jamais le vrai serveur du Mac »). L'app est servie sur un port
d'aperçu, que le vrai serveur admet comme origine : sans garde, sa sauvegarde automatique y demanderait une clé."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

# appels que la page ferait au serveur du Mac (adresse écrite dans l'app : 127.0.0.1:7788 ; « localhost » aussi admis par lui)
_JS_APPELS = ("(async()=>{ const r=[]; for(const [u,o] of %s){ try{ const x=await fetch(u,o); r.push(x.status); }"
              " catch(e){ r.push('injoignable'); } } return r; })()")
APPELS = [["http://127.0.0.1:7788/ping", {}], ["http://127.0.0.1:7788/appairer", {"method": "POST"}],
          ["http://localhost:7788/info", {}]]


class PageDEssaiSansLeVraiMac(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = outillage.App(concepteur=True).demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.app.arreter()

    def test_les_appels_de_la_page_au_port_7788_restent_dans_le_navigateur_d_essai(self):
        vu = self.app.evaluer(_JS_APPELS % json.dumps(APPELS))
        self.assertEqual(vu, ["injoignable"] * 3)                       # pour la page : serveur du Mac injoignable
        self.assertEqual(self.app.nav.appels_bloques(), ["GET /ping", "POST /appairer", "GET /info"])

    def test_un_second_onglet_ne_joint_pas_non_plus_le_port_7788(self):
        avant = len(self.app.nav.appels_bloques())
        b = self.app.nav.onglet(self.app.url)
        try:
            b.evaluer(_JS_APPELS % json.dumps(APPELS[1:2]))
        finally:
            b.arreter()
        self.assertEqual(self.app.nav.appels_bloques()[avant:], ["POST /appairer"])


if __name__ == "__main__":
    unittest.main()
