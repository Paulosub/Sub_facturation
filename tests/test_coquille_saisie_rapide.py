# -*- coding: utf-8 -*-
"""Couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du
bureau. Spec R9 (droits cohérents dans le menu, les écrans et le serveur) : à qui et à quels projets la page rattache l'utilisateur."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class SaisieRapide(unittest.TestCase):
    """⌘K ▸ « Saisie de temps rapide » : les membres proposés sont ceux de la feuille d'heures — soi seulement, sauf pour l'administrateur."""

    def membres(self, cle):
        p = outillage.PosteBureau(outillage.base_controleur()).demarrer()
        self.addCleanup(p.arreter)
        if cle != "admin":
            p.compte(cle, cle)
        p.connecter(cle)
        p.ouvrir_par_la_recherche("Saisie de temps rapide")
        return p.geste("const d=await G.trouve('.dlg','Commentaire'); return [...d.querySelector('select').options].map(o=>+o.value).sort();")

    def test_chef_de_projet_meme_avec_le_controle_saisit_pour_lui(self):
        self.assertEqual(self.membres("cdp"), [outillage.STAFF_FH])


class EnregistrerUneSeuleFois(unittest.TestCase):
    """Saisie de temps rapide : un geste = une inscription, quoi qu'il arrive au réseau."""

    def setUp(self):
        b = outillage.base_feuille("collab")
        outillage.ajouter(b, "projectactivitygroup", {"ID": 9201, "PROJECT_ID": outillage.PROJET_FH, "NAMEFR": "Affaire"})
        outillage.ajouter(b, "projectactivity", {"ID": 9202, "PROJECTACTIVITYGROUP_ID": 9201, "NAMEFR": "Projet"})
        self.p = outillage.PosteBureau(b).demarrer("collab")
        self.addCleanup(self.p.arreter)
        self.p.ouvrir_par_la_recherche("Saisie de temps rapide")

    def remplir(self):
        """Projet, activité et 18:00–18:30."""
        self.p.geste("const d=await G.trouve('.dlg','Commentaire'), S=[...d.querySelectorAll('select')]; for(const s of S.slice(1)){ const o=[...s.options].find(x=>x.value&&/88ESS|Affaire|Projet/.test(x.textContent));"
                     " if(o&&!s.value){ s.value=o.value; s.dispatchEvent(new Event('change',{bubbles:true})); } else if(o&&/88ESS/.test(o.textContent)){ s.value=o.value; s.dispatchEvent(new Event('change',{bubbles:true})); } }"
                     " const t=[...d.querySelectorAll('input[type=time]')]; if(t[0]){ t[0].value='18:00'; t[1].value='18:30'; t.forEach(x=>x.dispatchEvent(new Event('change',{bubbles:true}))); }")

    def inscriptions(self):
        return len([1 for v in self.p.adm.get("/api/snapshot?t=timelog").json["tables"]["timelog"].values() if v.get("v")])

    def verifier_une_seule(self):
        self.assertEqual(outillage.attendre_que(self.inscriptions, lambda n: n > 1, 10), 2)          # celle de la base et la nouvelle
        self.assertEqual(outillage.attendre_que(self.inscriptions, lambda n: n > 2, 2), 2)

    def test_double_clic_sur_une_liaison_lente(self):
        # décor : le serveur met 600 ms de plus à recevoir l'inscription
        self.p.evaluer("(()=>{ const f=fetch; window.fetch=(u,o)=>/api\\/commit/.test(String(u))?new Promise(r=>setTimeout(r,600)).then(()=>f(u,o)):f(u,o); return true; })()")
        self.remplir()
        self.p.geste("const d=await G.trouve('.dlg','Commentaire'), e=[...d.querySelectorAll('button')].find(x=>x.textContent.trim()==='Enregistrer');"
                     " e.click(); await new Promise(r=>setTimeout(r,120)); e.click();")
        self.verifier_une_seule()

    def test_reponse_du_serveur_perdue_puis_second_clic(self):
        """L'inscription est arrivée au serveur mais pas sa réponse : « Enregistrer » de nouveau, la même inscription, pas une seconde."""
        # décor : réponse perdue une fois, après l'arrivée de la demande au serveur (frontière du réseau)
        self.p.evaluer("(()=>{ const f=fetch; let une=true; window.fetch=(u,o)=>une&&/api\\/commit/.test(String(u))?(une=false,f(u,o).then(()=>{ throw new TypeError('Failed to fetch'); })):f(u,o); return true; })()")
        self.remplir()
        self.assertTrue(self.p.dialogue("Commentaire", "Enregistrer"))
        self.assertIn("injoignable", self.p.message("injoignable"))
        self.p.oublier_les_messages()
        self.assertTrue(self.p.dialogue("Commentaire", "Enregistrer"))
        self.assertIn("enregistrées sur 88ESS", self.p.message("enregistrées sur"))
        self.verifier_une_seule()
        self.assertEqual([m for m in self.p.messages_affiches() if "autre poste" in m or "chevauche" in m], [])


class CompteLieADeuxFiches(unittest.TestCase):
    """Compte lié à deux fiches de collaborateur (deux engagements) : « ses projets » sont ceux des deux, comme pour le serveur."""

    @classmethod
    def setUpClass(cls):
        b = outillage.base_feuille("cdp")
        outillage.ajouter(b, "staff", {"ID": 9507, "INITIALS": "EF2", "ISACTIVE": 1, "PERSON_ID": 9557, "SORTORDER": 2})
        outillage.ajouter(b, "appuser_staff", {"ID": 9909, "APPUSER_ID": outillage.COMPTES_FICTIFS["cdp"]["ID"], "STAFFS_ID": 9507})
        outillage.ajouter(b, "project", {"ID": 9706, "NUMBER": "88DEU", "TITLE": "Affaire de la seconde fiche", "PROJECTSTATECODE": 2})
        outillage.ajouter(b, "projectmember", {"ID": 9940, "PROJECT_ID": 9706, "TEAMROLECODE": 12, "RESPCONTACT_ID": 9557, "CONTACT_ID": 9557})
        cls.p = outillage.PosteBureau(b).demarrer("cdp")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_mes_projets_reunit_les_projets_des_deux_fiches(self):
        self.p.ouvrir_par_le_menu("nx-mesprojets")
        t = self.p.texte("88DEU")
        self.assertIn("88ESS", t)
        self.assertIn("88DEU", t)


if __name__ == "__main__":
    unittest.main()
