# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, fenêtres des mots de passe : couture (1) serveur du NAS par HTTP (copie locale, base fictive) + couture (3)
l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau. Les mots de passe sont TAPÉS dans les champs (saisie du clavier
simulée par Chrome : elle respecte les limites des champs, contrairement à une valeur posée par script)."""
import json, os, shutil, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

C = outillage.COMPTES_FICTIFS

# 150 caractères (contrat d'activation : « 8 caractères au moins (200 au plus) »), variés pour ne pas être refusés comme « faibles »
LONG = ("Banc-Long-Essai-2026!" * 8)[:150]
assert len(LONG) == 150


_CHAMPS = ("(await window.__geste.attendre(()=>{ const d=window.__geste.trouver('.dlg','Modifier le mot de passe');"
           " const l=d?[...d.querySelectorAll('input[type=password]')]:[]; return l.length===3?l:null; }))")


class MotDePasseLongDansModifierMonMotDePasse(unittest.TestCase):
    """Contrat d'activation (Mots de passe : « 8 caractères au moins (200 au plus) ») : un mot de passe de 150 caractères choisi dans
    « Modifier mon mot de passe » est enregistré entier ; on se connecte ensuite avec ce mot de passe entier."""

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau().demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def test_le_mot_de_passe_entier_ouvre_la_session(self):
        self.p.cliquer("button.sg-deco", "")
        self.p.cliquer(".menu div", "Modifier mon mot de passe")
        self.p.evaluer("(async()=>{ window.__mdp=%s; return true; })()" % _CHAMPS)
        for i, texte in enumerate((C["admin"]["mdp"], LONG, LONG)):
            self.p.nav.taper("window.__mdp[%d]" % i, texte)
        self.p.cliquer(".dlg button", "OK")
        # la fenêtre se ferme quand le serveur a accepté le nouveau mot de passe
        fermee = outillage.attendre_que(lambda: self.p.evaluer("!window.__geste.trouver('.dlg','Modifier le mot de passe')"), delai=10)
        self.assertTrue(fermee, self.p.evaluer("[...document.querySelectorAll('.dlg')].map(d=>d.innerText).join(' | ')"))
        r = self.p.nas.client(ip="10.0.0.31").post("/api/login", {"userid": C["admin"]["USERID"], "password": LONG, "override": True})
        self.assertEqual(r.statut, 200, r.texte[:300])


class RemiseDUnMotDePasseExistant(unittest.TestCase):
    """Base d'essai du Mac (moteur seul, pas d'ouverture de session) ▸ Réglages ▸ Gestion des utilisateurs ▸ Mot de passe ▸
    « Réinitialiser … » : un mot de passe existant n'est jamais remplacé (contrat d'activation, 403 « reset ») et la fenêtre affiche la
    raison donnée par le serveur, qui dit quoi faire."""

    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(env={"DELTASUB_PAGE": "DeltaSub.html"}).demarrer()
        shutil.copy(os.path.join(outillage.RACINE, "DeltaSub.html"), os.path.join(cls.nas.dossier, "app", "DeltaSub.html"))
        cls.nas.mot_de_passe(C["collab"]["USERID"], C["collab"]["mdp"])
        cls.nav = outillage.Navigateur().demarrer()
        cls.nav.ouvrir(cls.nas.url + "/")
        cls.nav.poser_gestes()

    @classmethod
    def tearDownClass(cls):
        cls.nav.arreter()
        cls.nas.arreter()

    def test_la_raison_du_serveur_est_affichee(self):
        neuf = "Pluie-Verte-2026"
        r = self.nas.client().post("/api/password/reset", {"who": C["admin"]["USERID"], "appuser_id": str(C["collab"]["ID"]),
                                                           "new": neuf, "confirm": neuf})
        self.assertEqual((r.statut, r.json["error"]), (403, "reset"), r.texte)
        self.assertIn("code d'activation", r.json["msg"])
        vu = self.nav.evaluer("""(async()=>{ const g=window.__geste, $1=(s,t)=>g.attendre(()=>g.trouver(s,t));
          const ligne=async t=>{ const tr=await $1('.dlg tr',t); tr.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); tr.click(); return tr; };
          await ligne('essai.admin'); await g.cliquer('.dlg button','OK');                       // « Qui utilise ce poste ? »
          await g.cliquer('.ch10a-t','Réglages'); await g.cliquer('.menu div','Gestion des utilisateurs');
          (await ligne('essai.collab')).dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));
          await $1('.dlg','Modifier l’utilisateur'); await g.cliquer('.dlg button[title]','Mot de passe');
          await g.cliquer('.menu div','Réinitialiser le mot de passe');
          const d=await $1('.dlg','Réinitialiser le mot de passe');
          d.querySelectorAll('input[type=password]').forEach(x=>{ x.value=%s; });
          await g.cliquer('.dlg button','OK');
          const i=await g.attendre(()=>[...document.querySelectorAll('.dlg')].filter(g.visible).find(x=>x!==d&&/déjà un mot de passe/.test(x.innerText)));
          return (i||document.body).innerText; })()""" % json.dumps(neuf))
        self.assertIn(r.json["msg"], vu)


if __name__ == "__main__":
    unittest.main()
