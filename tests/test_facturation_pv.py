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


SECTION_CFC = {"cfc": "211", "lines": [{"k": "exec", "v": "Reprendre l'étanchéité fictive.", "d": ""}]}
# image d'un pixel, fabriquée pour le test
PIXEL = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
SECTION_IMAGES = {"t": "12. IMAGES DU CHANTIER", "img2": True, "lines": [{"k": "img", "v": PIXEL, "c": "Façade fictive"}]}


class PvDUnCollegue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(outillage.base_feuille("collab")).demarrer()
        cfg = {"lieu": "", "heure": "08:30", "numDeb": 0, "cfc": ["211"], "ent": {"211": {"soc": "Entreprise Essai", "adj": True, "email": ""}},
               "interv": [], "gen": []}
        un = pv("pv1", 1, pres={"c211": "C"})
        un["secs"] += [SECTION_CFC, SECTION_IMAGES]
        cls.p.nas.deposer_kv(cls.p.adm, "sa_pv_data", {"88ESS": {"cfg": cfg, "pvs": [un]}})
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

    def test_designation_de_l_affaire(self):
        """Le collaborateur ne reçoit pas les contrats, d'où Facturation tirait la désignation : il la lit quand même en tête du PV (et du PDF)."""
        titre = outillage.enregistrement(outillage.base_feuille("collab"), "project", outillage.PROJET_FH)["TITLE"]
        tete = "const e=await G.attendre(()=>[...D.querySelectorAll('#pv_out span')].find(x=>G.visible(x)&&x.textContent.startsWith('88ESS — '))); return e.textContent;"
        self.assertEqual(self.module("await G.cliquer('button', 'Ouvrir', D); " + tete), "88ESS — " + titre[:40])

    def test_section_supprimee_par_un_collaborateur(self):
        """« − » d'une section : elle reste, barrée, marquée à son nom, comme une ligne."""
        self.module("await G.cliquer('button', 'Ouvrir', D); const s=await G.attendre(()=>D.querySelectorAll('.pv-sec').length>1&&D.querySelectorAll('.pv-sec')[1]);"
                    " [...s.querySelectorAll('.hd button')].find(b=>b.textContent.trim()==='−').click();")
        self.p.geste("const b=await G.attendre(()=>[...document.querySelectorAll('.dlg button')].reverse().find(x=>G.visible(x)&&x.textContent.trim()==='Supprimer')); b.click();")
        documents = lambda: [s for s in self.pvs()[0]["secs"] if s.get("t") == "02. DOCUMENTS TRANSMIS"]
        s = outillage.attendre_que(documents, lambda s: not s or "_sup" in s[0], 15)
        self.assertEqual([(x["lines"][0]["v"], "_sup" in x) for x in s], [("Plan fictif.", True)])

    def test_ligne_d_un_collegue_modifiee_puis_supprimee(self):
        """Sa modification ne fait pas de la ligne son ajout : « − » la barre, elle ne disparaît pas."""
        self.module("await G.cliquer('button', 'Ouvrir', D); const t=await G.attendre(()=>[...D.querySelectorAll('.pv-sec textarea')].find(x=>x.value==='Maçonnerie fictive.'));"
                    " t.value='Maçonnerie terminée.'; t.dispatchEvent(new Event('input',{bubbles:true})); t.dispatchEvent(new Event('change',{bubbles:true}));"
                    " const b=await G.attendre(()=>{ const x=[...D.querySelectorAll('.pv-sec textarea')].find(x=>x.value==='Maçonnerie terminée.'), l=x&&x.closest('tr,.pv-ln,.ln');"
                    " return l&&[...l.querySelectorAll('button')].find(y=>y.textContent.trim()==='−'); }); b.click();")
        ligne = lambda: [l for s in self.pvs()[0]["secs"] for l in s["lines"] if l.get("v", "").startswith("Maçonnerie")]
        l = outillage.attendre_que(ligne, lambda l: not l or "_sup" in l[0], 15)
        self.assertEqual([(x["v"], "_sup" in x) for x in l], [("Maçonnerie terminée.", True)])

    def modifier(self, js, lire):
        """Geste dans le PV ouvert, puis la marque de l'élément visé (« lire » : PV → élément), telle qu'enregistrée au bureau."""
        self.module("const sec=await G.attendre(()=>[...D.querySelectorAll('.pv-sec')].find(s=>/211/.test(s.innerText)));" + js)
        return outillage.attendre_que(lambda: lire(self.pvs()[0]), lambda e: e and (e.get("_a") or e.get("u")), 10) or {}

    def test_chaque_changement_porte_sa_marque(self):
        """Ligne d'un collègue glissée sur « Travaux terminés », légende changée, image et saut de page ajoutés, heure de convocation : tout est marqué à son
        nom, et annoncé « À valider »."""
        self.module("await G.cliquer('button', 'Ouvrir', D);")
        section = lambda titre: lambda pv: next(s for s in pv["secs"] if titre in (s.get("cfc"), s.get("t")))
        cfc, images = section("211"), section("12. IMAGES DU CHANTIER")
        heure = lambda pv: pv.get("_ent") if pv["presH"].get("c211") == "9:15" else None
        self.assertEqual(self.modifier("const i=[...D.querySelectorAll('#pv_out input')].find(x=>x.placeholder==='8:30'); await G.saisir('#'+(i.id='essai-heure'), '9:15', D);",
                                       heure).get("u"), "essai.collab")
        glisser = ("const t=new D.defaultView.DataTransfer(), ev=n=>new D.defaultView.DragEvent(n,{bubbles:true,cancelable:true,dataTransfer:t}); sec.querySelector('[draggable]').dispatchEvent(ev('dragstart'));"
                   " const th=[...sec.querySelectorAll('th')].find(x=>x.innerText.includes('Travaux terminés')); th.dispatchEvent(ev('dragover')); th.dispatchEvent(ev('drop'));")
        l = self.modifier(glisser, lambda pv: next(l for l in cfc(pv)["lines"] if l["v"].startswith("Reprendre")))
        self.assertEqual((l.get("k"), (l.get("_a") or {}).get("u")), ("fini", "essai.collab"))
        l = self.modifier("const i=[...D.querySelectorAll('#pv_out input')].find(x=>x.value==='Façade fictive'); await G.saisir('#'+(i.id='essai-legende'), 'Façade terminée', D);",
                          lambda pv: images(pv)["lines"][0])
        self.assertEqual((l.get("c"), (l.get("_a") or {}).get("u")), ("Façade terminée", "essai.collab"))
        l = self.modifier("await G.cliquer('button', '+ saut de page', sec);", lambda pv: next((l for l in cfc(pv)["lines"] if l["k"] == "pb"), None))
        self.assertEqual((l.get("_a") or {}).get("u"), "essai.collab")
        l = self.modifier("const b=await (await fetch('%s')).blob(), t=new D.defaultView.DataTransfer(); t.items.add(new D.defaultView.File([b],'essai.png',{type:'image/png'}));"
                          " const i=sec.querySelector('input[type=file]'); i.files=t.files; i.dispatchEvent(new Event('change',{bubbles:true}));" % PIXEL,
                          lambda pv: next((l for l in cfc(pv)["lines"] if l["k"] == "img"), None))
        self.assertEqual((l.get("_a") or {}).get("u"), "essai.collab")
        self.assertIn("À valider", self.module("return D.getElementById('pv_out').innerText;"))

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
