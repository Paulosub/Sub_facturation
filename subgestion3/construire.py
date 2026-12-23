#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Construit SUBGestion3.html : app unique aux couleurs de la charte Substances (moteur DeltaSub + app Facturation).

    python3 subgestion3/construire.py            # écrit SUBGestion3.html à la racine du projet

Principe :
  - DeltaSub.html fournit le moteur de gestion (base locale IndexedDB « DeltaSub », 45 écrans, fenêtres, impressions) ;
    sa feuille de style est REMPLACÉE par subgestion3/sg3.css (charte Substances : Akkurat, bleu nuit, jaune, filets) et son
    cadre par la coquille ci-dessous + subgestion3/sg3.js (menu à gauche par domaines et modules, en-tête, vues
    d'ensemble, fiches, palette ⌘K, barres d'outils avec libellés) ;
  - Facturation.html (contrats, factures, cockpit, PV, registres) est embarqué compressé (#fx-src) et affiché dans le
    cadre #fx-frame, sans son en-tête ; ses données restent dans le localStorage (sa_*) ;
  - logo officiel : subgestion3/logo_substances.svg (Substances_LOGO_NOIR, lettres « cryptées ») ;
  - Akkurat : polices installées sur le poste (local()), non embarquées (licence bureau Lineto).
Après toute modification de DeltaSub.html, Facturation.html ou de ce dossier : relancer ce script.
Ne pas modifier SUBGestion3.html à la main. SUBGestion.html (v1) et SUBGestion2.html (v2) restent indépendantes.
"""
import argparse, base64, datetime, gzip, hashlib, os, re, sys

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)

# copies de synchronisation (NAS, Drive, Dropbox…) et sauvegardes : JAMAIS lues par la construction (09.12.2026) — une copie « *_conflict_* »
# ou « *_DownloadConflict* » peut contenir une version ancienne ou étrangère du fichier
COPIE_SYNC = re.compile(r'(?i)conflict|_backup_|\(\d+\)\.[a-z]+$|copie de |\bcopy\b|\.sync-|~$')
SAUVEGARDE = re.compile(r'(?i)_backup_')   # sauvegardes voulues (refusées comme source, mais pas signalées)


def lire(p):
    if COPIE_SYNC.search(os.path.basename(p)):
        sys.exit('✗ copie de synchronisation ou sauvegarde refusée comme source : ' + p)
    return open(p, encoding='utf-8').read()


def signaler_copies_sync():
    # avertit (sans arrêter) quand des copies de synchronisation traînent à côté des sources : elles ne sont pas lues, mais l'une d'elles
    # peut être la version la plus récente d'un fichier — à vérifier, puis ranger hors du dossier
    vues = []
    for d in (ICI, RACINE):
        for n in sorted(os.listdir(d)):
            if COPIE_SYNC.search(n) and not SAUVEGARDE.search(n) and os.path.isfile(os.path.join(d, n)):   # même règle que lire()
                vues.append(os.path.relpath(os.path.join(d, n), RACINE))
    if vues:
        print('⚠ ' + str(len(vues)) + ' copie(s) de synchronisation présente(s), NON lues (à vérifier puis ranger) : ' + ', '.join(vues[:8]) + (' …' if len(vues) > 8 else ''))


def remplacer(s, old, new, n=1, quoi=''):
    c = s.count(old)
    if c != n:
        sys.exit(f'✗ {quoi or old[:60]!r} : {c} occurrence(s), {n} attendue(s) — source modifiée ? Adapter construire.py.')
    return s.replace(old, new)


COQUILLE = '''<div id="boot"><div id="boot-logo"></div><span id="boot-msg">Ouverture…</span></div>
<div id="app">
  <aside id="nx-side">
    <div class="sg-brand" id="sg-logo" title="Cockpit"></div>
    <button class="sg-qbtn" id="nx-qbtn" title="Rechercher partout (⌘K)"><span>Rechercher</span><span class="nx-kbd">⌘K</span></button>
    <nav id="nx-nav" aria-label="Menu"></nav>
    <div class="nx-foot"><div id="nx-who" style="display:contents"></div><button class="nx-ico-btn" id="nx-minibtn" title="Réduire le menu (⌘\\)"></button></div>
  </aside>
  <section id="nx-shell">
    <header id="nx-head">
      <div class="nx-hist"><button class="nx-hb" id="nx-back" title="Écran précédent (⌥←)"></button><button class="nx-hb" id="nx-fwd" title="Écran suivant (⌥→)"></button></div>
      <div class="nx-ttl"><div id="nx-crumbs"></div><h1 id="nx-title"></h1></div>
      <span style="flex:1"></span>
      <button class="nx-new" id="nx-new" title="Créer"></button>
      <button class="sg-ico" id="nx-more" title="Plus"></button>
    </header>
    <div id="nx-sub"><div id="bar"><div class="tools" id="tools"></div><div id="sg-ctx"></div><input id="search" placeholder="" autocomplete="off"></div></div>
    <div id="body"><nav id="side"></nav><main id="main"></main><div id="fx-layer"></div></div>
  </section>
</div>
<div id="top" aria-hidden="true"><img id="logo" alt=""><div id="brand"></div></div>
<div id="toast"></div>
<div id="net"></div>
<div id="nx-pal" role="dialog" aria-label="Rechercher"><div class="nx-pbox">
  <div class="nx-pin2"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="square"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
    <input id="nx-pq" placeholder="Projet, contact, contrat, facture, écran, commande…" autocomplete="off" spellcheck="false"></div>
  <div class="nx-pres" id="nx-pres"></div>
  <div class="nx-pfoot"><span><b>↑↓</b> naviguer</span><span><b>↵</b> ouvrir</span><span><b>Échap</b> fermer</span></div>
</div></div>
'''

# visuels de l'app à l'essai (21.10.2026) : choix du poste → attribut data-visuel sur <html> avant le premier affichage (coquille et cadre
# Facturation) ; « charte » (défaut) = pas d'attribut. Mêmes noms que SG_VISUELS (sg3_visuel.js).
VISUELS = ('papier', 'brume', 'signaletique', 'nocturne', 'mac')
VISUEL_SCRIPT = ("<script>try{var v=JSON.parse(localStorage.getItem('sg3_visuel'));if(/^(" + '|'.join(VISUELS) + ")$/.test(v))"
                 "document.documentElement.setAttribute('data-visuel',v)}catch(e){}</script>")

# déconnexion qui n'a pas atteint le serveur (marque « sg3_deco » posée par sgDeconnecter, sg3_plus.js) : refaite avant tout chargement de données ;
# serveur injoignable : rien n'est chargé
DECO_SCRIPT = ("<script>(function(){try{if(!localStorage.getItem('sg3_deco'))return;var ok=false;try{var x=new XMLHttpRequest();x.open('POST','/api/logout',false);"
               "x.setRequestHeader('Content-Type','application/json');x.send('{}');ok=x.status===200}catch(e){}"
               "if(ok){localStorage.removeItem('sg3_deco');location.reload()}else{document.write('<p style=\"font:16px sans-serif;margin:20vh auto;max-width:460px;text-align:center\">"
               "Session NON fermée sur le serveur : le serveur du bureau ne répond pas.<br><br><button onclick=\"location.reload()\">Réessayer</button></p>');window.stop()}"
               "}catch(e){}})()</script>")

# Facturation dans le cadre : sans en-tête, sans reprise de session propre, navigation signalée à la coquille
FX_HEAD = '''<script>window.SG_EMBED=1;</script>
<style id="sg-fx">#hdr{display:none!important}body{background:#fff}</style>
'''
FX_PONT = '''<script id="sg-fx-pont">
/* SUBGestion 3 : changements d'onglet signalés à la coquille ; accueil et hubs de Facturation → vues d'ensemble ; ⌘K */
(function(){ const P=(window.parent&&window.parent!==window)?window.parent:null; if(!P) return; const g0=window.goTab;
  window.goTab=function(name){ if((name==='home'||/^hub-/.test(String(name)))&&P.sgFxHome){ P.sgFxHome(name); return; }
    const r=g0.apply(this,arguments); try{ if(P.sgFxOnTab) P.sgFxOnTab(name); }catch(e){ console.error(e); } return r; };
  document.addEventListener('keydown',e=>{ if((e.metaKey||e.ctrlKey)&&!e.altKey&&(e.key==='k'||e.key==='K')&&P.nxPal){ e.preventDefault(); P.nxPal(); return; }
    /* « / » : filtrer la liste de l'écran (comme dans le reste de l'app) */
    if(e.key==='/'&&!e.metaKey&&!e.ctrlKey&&!(e.target.closest&&e.target.closest('input,textarea,select,[contenteditable]'))){
      const p=document.querySelector('.panel.on'), i=p&&[...p.querySelectorAll('input[type=search],input[placeholder*="echercher" i],input[placeholder*="filtr" i]')].find(x=>x.offsetParent);
      if(i){ e.preventDefault(); i.focus(); i.select(); } } },true);
  /* messages et confirmations : ceux de l'app (même aspect, même place, même clavier partout) */
  if(P.toast) window.toast=function(msg,isError){ P.toast(String(msg).replace(/^✓ */,''),!!isError); };
  if(P.sgConfirm) window.chConfirm=function(message,onYes,opts){ P.sgConfirm(message,onYes,opts||{}); };
  if(P.sgAlert) window.alert=function(m){ P.sgAlert(m); };
})();
</script>
'''


# Bibliothèques PDF intégrées à Facturation.html (blocs <script type="text/plain" data-vendor>, copies dans subgestion3/vendor/) :
# empreintes SHA-256 des fichiers des paquets npm vérifiés le 10.10.2026 (pdf-lib 1.17.1, @pdf-lib/fontkit 1.1.1, pdfjs-dist 3.11.174).
# Changer de version = télécharger, vérifier l'intégrité npm, puis mettre à jour ces empreintes (dans les deux constructeurs).
VENDOR_SHA256 = {
    ('pdf-lib.min.js', 'vend-pdflib'): '0f9a5cad07941f0826586c94e089d89b918c46e5c17cf2d5a3c6f666e3bc694f',
    ('fontkit.umd.min.js', 'vend-fontkit'): 'd8df561b9fba98e24f2e5130e40948809281bbbc55a20c412359f1a0a5eb35a6',
    ('pdf.min.js', 'vend-pdfjs'): '5b5799e6f8c680663207ac5b42ee14eed2a406fa7af48f50c154f0c0b1566946',
    ('pdf.worker.min.js', 'vend-pdfjs-worker'): 'feabdf309770ed24bba31a5467836cdc8cf639c705af27d52b585b041bb8527b',
}


def verifier_bibliotheques(fa):
    for (nom, ident), sha in VENDOR_SHA256.items():
        m = re.search(r'<script type="text/plain" data-vendor="' + re.escape(nom) + r'" id="' + ident + r'">(.*?)</script>', fa, re.S)
        if not m or hashlib.sha256(m.group(1).encode('utf-8')).hexdigest() != sha:
            sys.exit('✗ Facturation.html : bibliothèque ' + nom + ' absente ou modifiée (empreinte SHA-256 différente de la version contrôlée)')
    if 'unpkg.com' in fa or 'cdnjs.cloudflare.com' in fa:
        sys.exit('✗ Facturation charge encore une bibliothèque depuis un site externe')


def facturation_embarquee(fa):
    i = fa.find('</head>')
    if not (0 < i < fa.find('<body')):
        sys.exit('✗ Facturation.html : structure <head>/<body> inattendue')
    fa = fa[:i] + FX_HEAD + VISUEL_SCRIPT + fa[i:]
    fa = remplacer(fa, "'sa_ui_state', UI_DRAFT_KEY", "'sa_ui_state_sg3', UI_DRAFT_KEY", quoi='UI_STATE_KEY')
    fa = remplacer(fa, "if(!st || !st.tab || st.tab==='home') return;", "if(window.SG_EMBED || !st || !st.tab || st.tab==='home') return;", quoi='reprise de session Facturation')
    # graphiques du cockpit et du rapport : séries aux couleurs de la charte (nuit, turquoise, orange, vert, bleu, rouge, gris)
    fa = remplacer(fa, "const PAL=['#f2a33c','#e8542d','#4a90d9','#7cb342','#9b59b6','#e6c229','#45b8ac','#d9534f','#8d6e63','#5c6bc0'];",
                   "const PAL=['#003346','#4cbab5','#d7860d','#98c21f','#3f4193','#bd1e42','#636e7e','#9d9d9c','#1d1d1b','#c9c9c7'];", quoi='palette PAL')
    fa = remplacer(fa, "const YEAR_COLORS=['#0a6e84','#1a1a1a','#b7a06a','#2E9E5B','#c0392b','#8a6d1a','#6c7a89','#3b7dd8'];",
                   "const YEAR_COLORS=['#003346','#4cbab5','#d7860d','#98c21f','#3f4193','#bd1e42','#636e7e','#9d9d9c'];", quoi='palette YEAR_COLORS')
    fa = remplacer(fa, 'location.reload();', "(window.parent!==window&&window.parent.sgFxReload?window.parent.sgFxReload():location.reload());", quoi='rechargement Facturation')
    # bibliothèques PDF (10.10.2026) : intégrées dans Facturation.html même (blocs « data-vendor ») ; ici on vérifie qu'elles sont
    # exactement les versions contrôlées (empreintes VENDOR_SHA256) et qu'aucun site externe n'est plus appelé.
    verifier_bibliotheques(fa)
    if not fa.rstrip().endswith('</html>'):
        sys.exit('✗ Facturation.html ne se termine pas par </html>')
    k = fa.rfind('</body>')
    # graphisme commun, après toutes les feuilles de Facturation, puis les visuels à l'essai (jetons + base + traits propres)
    theme = ('<style id="sg-fx-theme">\n' + lire(os.path.join(ICI, 'fx_theme.css')) + '</style>\n'
             + '<style id="sg-fx-visuel">\n' + lire(os.path.join(ICI, 'visuels_jetons.css')) + lire(os.path.join(ICI, 'fx_visuels.css')) + '</style>\n')
    return fa[:k] + theme + FX_PONT + fa[k:]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('-o', '--sortie', default=os.path.join(RACINE, 'SUBGestion3.html'))
    ap.add_argument('--deltasub', default=os.path.join(RACINE, 'DeltaSub.html'))
    ap.add_argument('--facturation', default=os.path.join(RACINE, 'Facturation.html'))
    a = ap.parse_args()
    signaler_copies_sync()
    s, fa = lire(a.deltasub), lire(a.facturation)

    # logo officiel et sigle (le « S » du logo, pour l'icône d'onglet)
    logo = lire(os.path.join(ICI, 'logo_substances.svg')).strip()
    m = re.search(r'<path class="L" d="(M946\.19,1931\.6[^"]*)"', logo)
    if not m:
        sys.exit('✗ sigle « S » introuvable dans logo_substances.svg')
    sc = 48 / 454
    sigle = f'<path fill="#fff" transform="translate({10 - 646 * sc:.2f} {8 - 1708 * sc:.2f}) scale({sc:.5f})" d="{m.group(1)}"/>'
    js = lire(os.path.join(ICI, 'sg3.js')) + '\n' + lire(os.path.join(ICI, 'sg3_plus.js')) + '\n' + lire(os.path.join(ICI, 'sg3_visuel.js')) + '\n' + lire(os.path.join(ICI, 'sg3_annuaire.js')) + '\n' + lire(os.path.join(ICI, 'sg3_affaire.js')) + '\n' + lire(os.path.join(ICI, 'sg3_temps.js')) + '\n' + lire(os.path.join(ICI, 'sg3_controle.js')) + '\n' + lire(os.path.join(ICI, 'sg3_feuille.js')) + '\n' + lire(os.path.join(ICI, 'sg3_inscription.js')) + '\n' + lire(os.path.join(ICI, 'sg3_contacts.js')) + '\n' + lire(os.path.join(ICI, 'sg3_docsub.js')) + '\n' + lire(os.path.join(ICI, 'sg3_impressions.js')) + '\n' + lire(os.path.join(ICI, 'sg3_avancement.js')) + '\n' + lire(os.path.join(ICI, 'sg3_offres.js')) + '\n' + lire(os.path.join(ICI, 'sg3_planning.js')) + '\n' + lire(os.path.join(ICI, 'sg3_permis.js')) + '\n' + lire(os.path.join(ICI, 'sg3_suivi.js')) + '\n' + lire(os.path.join(ICI, 'sg3_soumission.js')) + '\n' + lire(os.path.join(ICI, 'sg3_devis.js')) + '\n' + lire(os.path.join(ICI, 'sg3_estimation.js')) + '\n' + lire(os.path.join(ICI, 'sg3_comparatif.js')) + '\n' + lire(os.path.join(ICI, 'sg3_travail.js')) + '\n' + lire(os.path.join(ICI, 'sg3_articles_cfc.js')) + '\n' + lire(os.path.join(ICI, 'sg3_descriptif.js')) + '\n' + lire(os.path.join(ICI, 'sg3_contrats_ent.js')) + '\n' + lire(os.path.join(ICI, 'sg3_icc.js')) + '\n' + lire(os.path.join(ICI, 'sg3_lecteur.js')) + '\n' + lire(os.path.join(ICI, 'sg3_surfaces.js')) + '\n' + lire(os.path.join(ICI, 'sg3_coco.js')) + '\n' + lire(os.path.join(ICI, 'sg3_ecritures.js')) + '\n' + lire(os.path.join(ICI, 'sg3_coco_docs.js')) + '\n' + lire(os.path.join(ICI, 'sg3_soum_docs.js')) + '\n' + lire(os.path.join(ICI, 'sg3_ecrans.js')) + '\n' + lire(os.path.join(ICI, 'sg3_analyse_heures.js')) + '\n' + lire(os.path.join(ICI, 'sg3_docs_heures.js')) + '\n' + lire(os.path.join(ICI, 'sg3_tableaux.js')) + '\n' + lire(os.path.join(ICI, 'sg3_liste_affaires.js')) + '\n' + lire(os.path.join(ICI, 'sg3_calendrier.js')) + '\n' + lire(os.path.join(ICI, 'sg3_trajectoire.js')) + '\n' + lire(os.path.join(ICI, 'sg3_annuaire_liste.js')) + '\n' + lire(os.path.join(ICI, 'sg3_proposition.js')) + '\n' + lire(os.path.join(ICI, 'sg3_carte_variantes.js')) + '\n' + lire(os.path.join(ICI, 'sg3_carte_variantes2.js')) + '\n' + lire(os.path.join(ICI, 'sg3_mq_conditions.js')) + '\n' + lire(os.path.join(ICI, 'sg3_essai.js')) + '\n' + lire(os.path.join(ICI, 'sg3_rapport_frais.js')) + '\n' + lire(os.path.join(ICI, 'sg3_cockpit_variantes.js')) + '\n' + lire(os.path.join(ICI, 'sg3_plan_cfc.js')) + '\n' + lire(os.path.join(ICI, 'sg3_taches.js'))   # + plan CFC standard copié dans l'affaire, comme l'ancien logiciel (bloc 65, 09.12.2026)   # + Proposition ▸ Cockpit · propositions 1 à 10 (bloc 64, 05.12.2026)   # + Proposition ▸ Carte · variantes 6 à 10 (bloc 61, 23.11.2026)   # + Proposition ▸ Carte · variantes 1 à 5 (bloc 60, 23.11.2026)   # + Archives ▸ Maquettes ▸ conditions générales, propositions 1 à 5 (bloc 59, généré par la maquette)   # + chapitre Proposition : carte des projets (bloc 58, 21.11.2026)   # + Heures ▸ Analyse des heures et ses quatre modules (bloc 55, en dernier)   # + documents du contrôle des coûts au graphisme du devis : fenêtre, livret « Bleu nuit », réglages (bloc 52)   # + fenêtres des écritures du contrôle des coûts, proposition B « tableur » (bloc 51)   # + contrôle des coûts au graphisme des devis : liste et éditeur (bloc 50)   # + surfaces et volumes du projet (bloc 49)   # + lecteur PDF de l'app et fenêtre des fichiers (bloc 48)   # + indice des prix de la construction (OFS) du devis   # coquille + améliorations (1 à 10) + visuel de l'app + annuaire + phases / activités / tarifs de l'affaire + visuel du chapitre Temps + contrôle des heures + feuille d'heures + fenêtre de saisie d'une inscription + Listes de diffusion et Catégories + Documents Substances (moteur PDF des documents types et écran de Bibliothèque) + impressions au papier des contrats (documents faits d'un modèle, avec les données) + avancement des prestations (variante D) + offres et contrats d'honoraires de l'affaire (calcul d'honoraires du bureau) + planning du projet et du chantier + permis de construire
    js = remplacer(js, '`__LOGO__`', '`' + logo + '`', quoi='logo')
    js = remplacer(js, '`__SIGLE__`', '`' + sigle + '`', quoi='sigle')

    # en-tête du document, nouvelle feuille de style (remplace celle de DeltaSub)
    s = remplacer(s, '<title>DeltaSub — Substances Architectes</title>', '<title>SUBGestion — Substances Architectes</title>', quoi='<title>')
    i = s.find('<!--'); j = s.find('-->', i)
    if not (0 < i < j < s.find('<style>')):
        sys.exit('✗ commentaire d’en-tête de DeltaSub.html introuvable')
    s = s[:i] + ('<!-- SUBGestion 3 — générée le ' + datetime.datetime.now().strftime('%d.%m.%Y %H:%M') +
                 ' par subgestion3/construire.py : moteur de gestion + app Facturation (cadre)\n'
                 '     + coquille et charte Substances. NE PAS MODIFIER À LA MAIN : modifier les sources puis reconstruire. -->') + s[j + 3:]
    i = s.find('<style>'); j = s.find('</style>', i)
    if not (0 < i < j < s.find('</head>')):
        sys.exit('✗ feuille de style principale de DeltaSub.html introuvable')
    s = (s[:i] + DECO_SCRIPT + VISUEL_SCRIPT + '<style id="sg3-css">\n' + lire(os.path.join(ICI, 'sg3.css')) + '</style>'
         + '<style id="sg3-visuel">\n' + lire(os.path.join(ICI, 'visuels_jetons.css')) + lire(os.path.join(ICI, 'visuels.css'))
         + lire(os.path.join(ICI, 'visuels_variantes.css')) + '</style>' + s[j + len('</style>'):])

    # cadre : la coquille remplace l'en-tête, la barre d'outils et l'arbre de DeltaSub (mêmes identifiants conservés)
    i = s.find('<div id="boot">'); j = s.find("<script>\n'use strict';", i)
    if not (0 < i < j):
        sys.exit('✗ cadre de DeltaSub.html (#boot … <script>) introuvable')
    s = s[:i] + COQUILLE + s[j:]

    # session propre à SUBGestion 3, écran de départ « Accueil », libellés visibles
    s = remplacer(s, "'ds_view'", "'sg3_view'", n=3, quoi="clé 'ds_view'")
    s = remplacer(s, "let last='aff-gestion';", "let last='nx-home';", quoi='vue de départ')
    s = remplacer(s, "b.append(h('b',{},'DeltaSub'),", "b.append(h('b',{},'SUBGestion'),", quoi='écran « base vide »')
    s = remplacer(s, "'La base locale est vide. Importez une base DeltaSub (.json.gz), créée à partir d’une sauvegarde par '",
                  "'La base de ce navigateur est vide. Importez une sauvegarde (.json.gz), créée depuis Configuration ▸ Données & sauvegarde ou par '", quoi='texte base vide')
    s = remplacer(s, "' ou par Fichier ▸ Exporter la base locale.'", "'.'", quoi='texte base vide (fin)')
    s = remplacer(s, 'fermez les autres onglets DeltaSub', 'fermez les autres onglets SUBGestion', quoi='message base bloquée')
    s = remplacer(s, "'Ce module de Deltaproject est en cours de reproduction dans DeltaSub.'", "'Cet écran n’est pas encore disponible.'", quoi='écran provisoire')
    for a_, b_ in (("background:k==='Vacances'?'#e8a54a':'#3875d7'", "background:k==='Vacances'?'#d7860d':'#003346'"),
                   ("height:'10px',background:'#3875d7'", "height:'10px',background:'#003346'"),
                   ("tr.svd-on td{background:#dce7fb!important", "tr.svd-on td{background:#fef6b0!important")):
        s = remplacer(s, a_, b_, quoi='couleur d’interface du moteur')
    s = s.replace('color:#1f5fbf', 'color:#003346')
    s = s.replace('<title>DeltaSub</title>', '<title>SUBGestion</title>').replace('reprises dans DeltaSub.', 'reprises dans SUBGestion.').replace('disponible dans DeltaSub.', 'disponible dans SUBGestion.')

    # Facturation embarquée + coquille
    fx = base64.b64encode(gzip.compress(facturation_embarquee(fa).encode('utf-8'), 9, mtime=0)).decode('ascii')
    if not s.rstrip().endswith('</html>'):
        sys.exit('✗ DeltaSub.html ne se termine pas par </html>')
    k = s.rfind('</body>')
    s = s[:k] + ('<!-- App Facturation (Facturation.html sans en-tête, gzip + base64) : chargée dans #fx-frame par sg3.js -->\n'
                 '<script type="application/x-gzip-base64" id="fx-src">' + fx + '</script>\n'
                 '<script id="sg3-js">\n' + js + '</script>\n') + s[k:]

    with open(a.sortie, 'w', encoding='utf-8') as f:
        f.write(s)
    print(f'✓ {os.path.relpath(a.sortie, RACINE)} : {len(s.encode("utf-8"))/1e6:.1f} Mo (dont Facturation {len(fx)/1e6:.1f} Mo compressés)')


if __name__ == '__main__':
    main()
