# -*- coding: utf-8 -*-
"""PV de chantier (module de Facturation posé dans la page du projet) — couture (3) et serveur du NAS (1) : un collaborateur (droit « saisie »)
dans le PV commencé par un autre. Ses suppressions sont DEMANDÉES (barrées, à son nom) ; le validateur décide. Base fictive, affaire 88ESS."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


def pv(ident, numero, **champs):
    return dict({"id": ident, "num": numero, "date": "2026-12-01", "redac": "2026-12-01", "heure": "08:30", "meteo": "", "statut": "annotation",
                 "prochaine": "", "approb": "", "approbMode": "sans", "approbRem": "", "presH": {}, "pres": {},
                 "secs": [{"t": "01. AVANCEMENT DES TRAVAUX", "lines": [{"k": "t", "v": "Maçonnerie fictive."}]},
                          {"t": "02. DOCUMENTS TRANSMIS", "lines": [{"k": "t", "v": "Plan fictif."}]}]}, **champs)


class PvDUnCollegue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("collab")).demarrer()
        cfg = {"lieu": "", "heure": "08:30", "numDeb": 0, "cfc": ["211"], "ent": {"211": {"soc": "Entreprise Essai", "adj": True, "email": ""}},
               "interv": [], "gen": []}
        cls.p.nas.deposer_kv(cls.p.adm, "sa_pv_data", {"88ESS": {"cfg": cfg, "pvs": [pv("pv1", 1)]}})
        cls.p.compte("collab", "collab")
        cls.p.connecter("collab")
        outillage.attendre(lambda: cls.p.evaluer("!!localStorage.getItem('sa_pv_data')"), 30)      # décor : PV du bureau relevés par le poste

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def module(self, js, attente=60):
        """Gestes dans le module des PV (cadre Facturation : « D »)."""
        return self.p.geste("const D=await G.attendre(()=>{ const f=document.getElementById('fx-frame'), d=f&&f.contentDocument, o=d&&d.getElementById('pv_out');"
                            " return o&&G.visible(o)&&o.innerHTML&&d; },20000); if(!D) throw new Error('module des PV introuvable'); " + js, attente)

    def pvs(self):
        v = self.p.kv("sa_pv_data")
        return json.loads(v["v"])["88ESS"]["pvs"] if "v" in v else []

    def setUp(self):
        self.p.ouvrir_dans_le_projet("88ESS", "Chantier", "PV de chantier")

    def test_section_supprimee_par_un_collaborateur(self):
        """« − » d'une section : elle reste, barrée, marquée à son nom, comme une ligne."""
        self.module("await G.cliquer('button', 'Ouvrir', D); const s=await G.attendre(()=>D.querySelectorAll('.pv-sec').length>1&&D.querySelectorAll('.pv-sec')[1]);"
                    " [...s.querySelectorAll('.hd button')].find(b=>b.textContent.trim()==='−').click();")
        self.p.geste("const b=await G.attendre(()=>[...document.querySelectorAll('.dlg button')].reverse().find(x=>G.visible(x)&&x.textContent.trim()==='Supprimer')); b.click();")
        documents = lambda: [s for s in self.pvs()[0]["secs"] if s["t"] == "02. DOCUMENTS TRANSMIS"]
        s = outillage.attendre_que(documents, lambda s: not s or "_sup" in s[0], 15)
        self.assertEqual([(x["lines"][0]["v"], "_sup" in x) for x in s], [("Plan fictif.", True)])

    def test_ligne_d_un_collegue_modifiee_puis_supprimee(self):
        """Sa modification ne fait pas de la ligne son ajout : « − » la barre, elle ne disparaît pas."""
        self.module("await G.cliquer('button', 'Ouvrir', D); const t=await G.attendre(()=>[...D.querySelectorAll('.pv-sec textarea')].find(x=>x.value==='Maçonnerie fictive.'));"
                    " t.value='Maçonnerie terminée.'; t.dispatchEvent(new Event('input',{bubbles:true})); t.dispatchEvent(new Event('change',{bubbles:true}));"
                    " const b=await G.attendre(()=>{ const x=[...D.querySelectorAll('.pv-sec textarea')].find(x=>x.value==='Maçonnerie terminée.'), l=x&&x.closest('tr,.pv-ln,.ln');"
                    " return l&&[...l.querySelectorAll('button')].find(y=>y.textContent.trim()==='−'); }); b.click();")
        ligne = lambda: [l for s in self.pvs()[0]["secs"] for l in s["lines"] if l["v"].startswith("Maçonnerie")]
        l = outillage.attendre_que(ligne, lambda l: not l or "_sup" in l[0], 15)
        self.assertEqual([(x["v"], "_sup" in x) for x in l], [("Maçonnerie terminée.", True)])

    def test_pv_d_un_collegue_pas_supprimable(self):
        """Liste des PV : pas de « − » sur le PV d'un collègue ; celui qu'il vient de créer peut être retiré."""
        moins = ("return [...D.querySelectorAll('.pv-tb tbody tr')].map(t=>[t.cells[0].innerText.trim(),"
                 " [...t.querySelectorAll('button')].some(b=>b.textContent.trim()==='−')]);")
        liste = "const r=await G.attendre(()=>{ const t=D.querySelector('.pv-tb'); return G.visible(t)&&t; }); "
        self.assertEqual(self.module(liste + moins), [["PVCH 0001", False]])
        self.module("await G.cliquer('button', 'Créer un PV', D);")
        outillage.attendre_que(lambda: len(self.pvs()), lambda n: n == 2, 15)
        self.p.ouvrir_dans_le_projet("88ESS", "Chantier", "PV de chantier")
        self.module("const b=[...D.querySelectorAll('button')].find(x=>G.visible(x)&&/Liste|Tous les PV|‹/.test(x.textContent)); if(!D.querySelector('.pv-tb')&&b) b.click();")
        self.assertEqual(self.module(liste + moins), [["PVCH 0002", True], ["PVCH 0001", False]])


if __name__ == "__main__":
    unittest.main()
