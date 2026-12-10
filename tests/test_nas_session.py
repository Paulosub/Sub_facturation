# -*- coding: utf-8 -*-
"""Couture (1) : serveur du NAS par HTTP, copie locale (base fictive)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import outillage


class SansSession(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nas = outillage.ServeurNAS(base="fictive").demarrer()

    @classmethod
    def tearDownClass(cls):
        cls.nas.arreter()

    def test_sans_session_snapshot_repond_401(self):
        r = self.nas.client().get("/api/snapshot")
        self.assertEqual(r.statut, 401)
        self.assertEqual((r.json or {}).get("error"), "session")


if __name__ == "__main__":
    unittest.main()
