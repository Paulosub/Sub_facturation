# -*- coding: utf-8 -*-
"""Moteur de l'app en mode bureau, verrous d'ouverture des documents : couture (1) serveur du NAS par HTTP (copie locale, base fictive)
+ couture (3) l'app dans un Chrome sans fenêtre, connectée comme un poste du bureau."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage

CLE = "costcontroldocument:%d" % outillage.DOC_CC          # verrou du contrôle des coûts de la base fictive


class PosteAvecControleDesCouts(unittest.TestCase):
    """Poste du bureau connecté en administrateur, une affaire fictive et son contrôle des coûts ; verrous lus par HTTP."""

    base = staticmethod(outillage.base_controle_des_couts)

    @classmethod
    def setUpClass(cls):
        cls.p = outillage.PosteBureau(cls.base()).demarrer("admin")

    @classmethod
    def tearDownClass(cls):
        cls.p.arreter()

    def ouvrir(self):
        """Ouvre le contrôle des coûts depuis la liste et attend son éditeur."""
        self.p.ouvrir_controle_des_couts()
        self.assertTrue(outillage.attendre_que(self.p.editeur_des_couts_ouvert, delai=10), "éditeur non ouvert")


class EssaiSansVerrouDansLaBase(PosteAvecControleDesCouts):
    """Spec R8 « L'essai d'un profil n'écrit rien, ni dans la base ni dans Facturation » : ouvrir un contrôle des coûts pendant
    « Tester l'app comme… » ne pose aucun verrou d'ouverture dans la base du bureau (le document s'ouvre quand même)."""

    def test_ouvrir_un_controle_des_couts_pendant_l_essai_ne_pose_aucun_verrou(self):
        self.p.essai("admin")
        self.ouvrir()
        # absence : fenêtre d'observation de 2 s, arrêtée dès qu'un verrou apparaît sur le serveur
        vu = outillage.attendre_que(self.p.verrous, lambda v: bool(v), 2)
        self.assertEqual(vu, {})


class VerrouPoseAvantLEssai(PosteAvecControleDesCouts):
    """Un document ouvert AVANT l'essai a un vrai verrou sur le serveur ; fermé pendant l'essai, ce verrou ne doit pas rester sur le
    serveur (sinon les autres postes voient le document « ouvert » sans fin), mais l'essai n'écrit rien (spec R8) : il est levé à la
    sortie de l'essai, pas avant. Comportement en vigueur, PAS encore une règle confirmée : cette levée est une exception à R8 soumise à
    Paulo (spec, « Comments » du 10.12.2026) ; test à revoir selon sa réponse."""

    def test_document_ferme_pendant_l_essai_ne_laisse_aucun_verrou_sur_le_serveur(self):
        self.ouvrir()
        avant = outillage.attendre_que(self.p.verrous, lambda v: CLE in v, 10)
        self.assertIn(CLE, avant)                                  # vrai verrou posé hors de l'essai
        self.p.essai("admin")                                     # le document reste ouvert dans son module
        self.p.ouvrir_par_la_recherche("Contrôle des coûts")
        self.p.cliquer("#main button", "Contrôles du projet")     # « ‹ Contrôles du projet » : document fermé
        self.assertFalse(outillage.attendre_que(self.p.editeur_des_couts_ouvert, lambda o: not o, 10), "document non fermé")
        # absence : fenêtre d'observation de 3 s, arrêtée dès que le verrou disparaît du serveur pendant l'essai
        pendant = outillage.attendre_que(self.p.verrous, lambda v: CLE not in v, 3)
        self.assertIn(CLE, pendant, "l'essai a écrit dans la base : verrou levé avant la sortie de l'essai")
        self.p.quitter_essai()
        vu = outillage.attendre_que(self.p.verrous, lambda v: not v, 10)
        self.assertEqual(vu, {})


def base_avec_verrou_d_un_autre_poste():
    """Contrôle des coûts déjà ouvert sur un autre poste."""
    return outillage.ajouter(outillage.base_controle_des_couts(), "documentlock",
                             outillage.verrou_d_un_autre_poste("costcontroldocument", outillage.DOC_CC))


class EssaiSansLeveeDuVerrouDUnAutrePoste(PosteAvecControleDesCouts):
    """Spec R8 « L'essai d'un profil n'écrit rien, ni dans la base » : pendant « Tester l'app comme… », le dialogue « Document
    verrouillé » ne permet pas de retirer de la base le verrou d'un autre poste (sinon ce poste perd son document)."""

    base = staticmethod(base_avec_verrou_d_un_autre_poste)

    def test_deverrouiller_pendant_l_essai_garde_le_verrou_de_l_autre_poste(self):
        self.p.essai("admin")
        self.p.ouvrir_controle_des_couts()
        self.p.cliquer(".ov label", "Déverrouiller ce document")   # dialogue « Document verrouillé » : case, OK, « Oui » s'il les permet
        self.p.geste("const ok=G.trouver('.ov .ft button','OK'); if(ok&&!ok.disabled) ok.click();"
                     " const oui=await G.attendre(()=>G.trouver('.ov .ft button','Oui'),1500); if(oui) oui.click();")
        # absence : fenêtre d'observation de 3 s, arrêtée dès que le verrou de l'autre poste disparaît du serveur
        vu = outillage.attendre_que(self.p.verrous,
                                    lambda v: (v.get(CLE) or {}).get("SESSION") != outillage.AUTRE_SESSION, 3)
        self.assertEqual((vu.get(CLE) or {}).get("SESSION"), outillage.AUTRE_SESSION)


class DocumentOuvertPendantLEssaiPuisSortie(PosteAvecControleDesCouts):
    """Document ouvert pendant l'essai (verrou tenu seulement en mémoire), puis sortie de l'essai : l'utilisateur réel peut de nouveau
    écrire ; tant que le document reste ouvert, un vrai verrou doit exister sur le serveur (sinon un autre poste l'ouvre et le modifie
    en même temps). Ici aucun autre poste ne tient le document : il reste ouvert et reçoit son vrai verrou (la fermeture, faute de verrou
    possible, ne concerne qu'un document tenu ailleurs)."""

    def test_apres_l_essai_un_document_encore_ouvert_a_un_vrai_verrou_sur_le_serveur(self):
        self.p.essai("admin")
        self.ouvrir()
        self.p.quitter_essai()
        affiche, verrous = outillage.attendre_que(lambda: (self.p.editeur_des_couts_ouvert(), self.p.verrous()),
                                                  lambda e: CLE in e[1] or not e[0], 10)
        self.assertTrue(affiche, "document fermé à la sortie de l'essai alors qu'aucun autre poste ne le tient")
        self.assertEqual((verrous.get(CLE) or {}).get("USERID"), "essai.admin")


# « Document verrouillé » affiché par la page (dialogue de l'ouverture d'un document tenu ailleurs) ?
_JS_DIALOGUE_VERROU = "!!window.__geste.trouver('.ov label','Déverrouiller ce document')"


class VerrouPoseAilleursPendantLEssai(PosteAvecControleDesCouts):
    """Document ouvert pendant l'essai (verrou tenu seulement en mémoire) ; pendant ce temps, un autre poste ouvre le même document et
    pose son vrai verrou. À la sortie de l'essai, la page ne doit pas prendre ce verrou sans rien dire (l'autre poste perdrait son
    document) : le verrou de l'autre poste reste sur le serveur, et la page montre « Document verrouillé » ou ferme le document."""

    def avant_la_sortie(self):
        """Entre la pose du verrou de l'autre poste et la sortie de l'essai : rien (la page ne l'a pas forcément relevé)."""

    def test_sortie_de_l_essai_garde_le_verrou_pose_ailleurs_pendant_l_essai(self):
        self.p.essai("admin")
        self.ouvrir()
        self.p.poser_verrou_ailleurs("costcontroldocument", outillage.DOC_CC)
        self.avant_la_sortie()
        self.p.quitter_essai()
        # fenêtre d'observation de 4 s, arrêtée dès que le verrou de l'autre poste disparaît du serveur
        vu = outillage.attendre_que(self.p.verrous,
                                    lambda v: (v.get(CLE) or {}).get("SESSION") != outillage.AUTRE_SESSION, 4)
        self.assertEqual((vu.get(CLE) or {}).get("SESSION"), outillage.AUTRE_SESSION, "verrou de l'autre poste pris sans dialogue : %r" % vu)
        dialogue, affiche = outillage.attendre_que(
            lambda: (self.p.evaluer(_JS_DIALOGUE_VERROU), self.p.editeur_des_couts_ouvert()),
            lambda e: e[0] or not e[1], 10)
        self.assertTrue(dialogue or not affiche, "document resté ouvert sans verrou ni dialogue après l'essai")


class VerrouPoseAilleursVuParLeSondagePendantLEssai(VerrouPoseAilleursPendantLEssai):
    """Même cas, mais le sondage de la page (toutes les 4 s) a déjà relevé le verrou de l'autre poste avant la sortie de l'essai."""

    def avant_la_sortie(self):
        # décor : la page a relevé le verrou (état lu dans sa copie de la base ; rien ne le montre à l'écran)
        outillage.attendre(lambda: self.p.evaluer("(DS.get('documentlock',%r)||{}).SESSION" % CLE) == outillage.AUTRE_SESSION, 20,
                           message="la page n'a pas relevé le verrou de l'autre poste")


if __name__ == "__main__":
    unittest.main()
