#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ancien serveur d'aperçu (il publiait tout le dossier de l'app sur le réseau) : remplacé par serve_facturation.py.

Ce fichier ne fait plus que lancer serve_facturation.py : 127.0.0.1 seulement, la page Facturation.html seule.
Lancement : python3 -I serve.py
"""
import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "serve_facturation.py"), run_name="__main__")
