# -*- coding: utf-8 -*-
"""Contrôle des coûts ouvert dans la coquille, en mode bureau : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app
dans un Chrome sans fenêtre, connectée comme un poste du bureau. Les chiffres du bandeau sont ceux du tableau affiché dessous."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class ChiffresDuBandeau(unittest.TestCase):
    """CFC 211 à 150'000 au devis général, une variation de 20'000, modifiée plusieurs fois de suite."""

    @classmethod
    def setUpClass(cls):
        dest = {"cfc": "211", "contactId": None, "ouvrage": "", "localisation": ""}
        b = outillage.base_controle_des_couts(
            positions=[{"cfc": "2", "texte": "Bâtiment fictif", "dgTTC": 0}, {"cfc": "21", "texte": "Gros oeuvre fictif", "dgTTC": 0},
                       {"cfc": "211", "texte": "Travaux fictifs", "dgTTC": 150000}],
            mutations=[{"id": "m1", "centre": 1, "numero": 1, "date": "2026-01-15", "genre": "variation", "code": "M2", "genreTexte": "Plus-value", "statut": "acceptee",
                        "ht": 18501.39, "tauxTVA": 8.1, "tva": 1498.61, "ttc": 20000, "remarque": "mur fictif", "destination": dest}])
        cls.p = outillage.PosteBureau(outillage.fiche_liee(b, "admin", 9764, 9765)).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def chiffre(self, libelle):
        return self.p.evaluer("(([...document.querySelectorAll('#main .nx-kpi')].find(k=>k.textContent.includes(%s))||document).querySelector('.v')||{textContent:''})"
                              ".textContent" % json.dumps(libelle)).replace("’", "'")

    def chiffres(self):
        return self.chiffre("Variation TTC"), self.chiffre("DG révisé TTC")

    def modifier_et_lire(self, avant, montant, attendu):
        """Liste des écritures ▸ Mutations : clic droit ▸ Éditer l'écriture, montant TTC, OK ; puis les chiffres du bandeau."""
        self.p.geste("await G.droit('#main td','mur fictif'); await G.cliquer('.menu div','Éditer l’écriture'); const d=await G.trouve('.dlg','OK');"
                     " const i=await G.attendre(()=>[...d.querySelectorAll('input')].find(x=>G.visible(x)&&!x.disabled&&!x.readOnly&&Math.abs(parseFloat(x.value.replace(/['’\\s]/g,''))-%d)<0.01));"
                     " if(!i) throw new Error('montant TTC : '+[...d.querySelectorAll('input')].map(x=>x.value).join('|')); i.focus(); i.value='%d';"
                     " i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new Event('change',{bubbles:true})); await G.cliquer('button','OK',d);" % (avant, montant))
        self.assertEqual(outillage.attendre_que(self.chiffres, lambda v: v == attendu, 6), attendu)

    def test_suit_chaque_modification_meme_sans_reseau(self):
        """Sans réseau, la saisie reste à l'écran en attendant son envoi : le bandeau la compte aussi, comme le pied du tableau."""
        self.p.ouvrir_controle_des_couts()
        self.p.liste_des_ecritures("Mutations", "mur fictif")
        self.assertEqual(outillage.attendre_que(self.chiffres, lambda v: "20'000" in v[0], 5), ("+20'000.00", "170'000.00"))
        self.modifier_et_lire(20000, 30000, ("+30'000.00", "180'000.00"))
        self.p.nav.hors_ligne(True)
        self.modifier_et_lire(30000, 45000, ("+45'000.00", "195'000.00"))
        self.modifier_et_lire(45000, 60000, ("+60'000.00", "210'000.00"))
        self.p.nav.hors_ligne(False)
        ttc = lambda: self.p.nas.table(self.p.adm, "costcontrol")[str(outillage.DOC_CC)]["v"]["mutations"][0]["ttc"]
        self.assertEqual(outillage.attendre_que(ttc, lambda v: v == 60000, 12), 60000)
        self.modifier_et_lire(60000, 10000, ("+10'000.00", "160'000.00"))


if __name__ == "__main__":
    unittest.main()
