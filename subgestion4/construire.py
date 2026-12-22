#!/usr/bin/env python3
"""SUBGestion 4 — « Planche » : la même app que SUBGestion 3 (mêmes modules, mêmes données, mêmes gestes), redessinée.

  python3 -I subgestion4/construire.py            → SUBGestion4.html

Refonte visuelle à l'essai (22.12.2026, demande de Paulo). Rien n'est recopié : ce script appelle le constructeur de SUBGestion 3 et lui
fait lire, en plus, les feuilles et le script d'ici. Toute modification d'un module se fait donc toujours dans subgestion3/ (ou DeltaSub.html,
Facturation.html) ; ici, seulement l'apparence :
  jetons.css        papier, encres, polices (coquille ET cadre Facturation)
  planche.css       coquille et écrans communs        fx_planche.css   cadre Facturation
  modules/*.css     un fichier par famille d'écrans   planche.js, modules/*.js   dessins et graphiques ajoutés (lecture seule)
  illustrations/    dessins au trait (vectoriels, une seule encre : currentColor) ; vignettes/ croquis noir et blanc de la version sombre
  sombre.css, sombre.js, fx_sombre.css   version sombre (composition de la référence de Paulo du 22.12.2026, couleurs et typographie de la charte)
La base commune des visuels à l'essai (subgestion3/visuels.css, fx_visuels.css) sert de socle, sous l'attribut data-visuel="planche"."""
import argparse, base64, glob, importlib.util, json, os, re, sys

ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI)
spec = importlib.util.spec_from_file_location('construire3', os.path.join(RACINE, 'subgestion3', 'construire.py'))
C3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(C3)
lire0 = C3.lire
ENCRES = ('sombre', 'nuit', 'noir', 'jaune', 'bleu', 'rouge')     # la première : version d'office


def ici(*noms):
    return ''.join('\n/* ── subgestion4/' + os.path.relpath(f, ICI) + ' ── */\n' + lire0(f) + '\n' for n in noms for f in sorted(glob.glob(os.path.join(ICI, n))))


def b64(chemin):
    with open(os.path.join(ICI, chemin), 'rb') as f: return base64.b64encode(f.read()).decode()


def roles(css):
    """L'encre a trois rôles que la version sombre sépare : aplat (--p-enc), filet (--p-fil), texte (--p-enct) ; et le texte posé sur un aplat (--p-sur).
    Sans ces jetons (versions claires), la valeur de repli est celle d'origine.
    Chiffres et codes (--p-mono) : Akkurat aussi (charte : pas d'autre police), sans l'approche serrée prévue pour une chasse fixe."""
    def bloc(m):
        d = m[1]
        if 'var(--p-mono)' in d:
            d = re.sub(r'letter-spacing:-[^;}]*', 'letter-spacing:0', d)
        if 'var(--p-fin)' in d:
            d = re.sub(r'letter-spacing:-\.0[4-9]\d*em', 'letter-spacing:-.03em', d)
        d = re.sub(r'font-weight:[13]00\b', 'font-weight:var(--p-gr,300)', d)           # chiffres et titres : Light sur clair, Bold sur sombre
        d = re.sub(r'(--pl-f:[^;}]*?|(?<![\w-])border(?:-(?:top|bottom|left|right))?(?:-color)?:[^;}]*?)var\(--p-enc\)', r'\1var(--p-fil,var(--p-enc))', d)
        d = re.sub(r'(?<![\w-])color:var\(--p-enc\)', 'color:var(--p-enct,var(--p-enc))', d)
        if re.search(r'background(?:-color)?:[^;}]*var\(--p-rdt?\)', d):                # alerte : texte blanc dans toutes les versions
            d = re.sub(r'(?<![\w-])color:var\(--p-wh\)', 'color:var(--p-sr,var(--p-wh))', d)
        if not re.search(r'background(?:-color)?:[^;}]*var\(--p-bk\)', d):               # drapeau noir : son texte reste couleur du papier
            d = re.sub(r'(?<![\w-])color:var\(--p-wh\)', 'color:var(--p-sur,var(--p-wh))', d)
            d = re.sub(r'(--sel-txt|--p-bk|--s-noir|--s-nuit|--s-rouge|--p-g3):var\(--p-wh\)', r'\1:var(--p-sur,var(--p-wh))', d)
        return '{' + d + '}'
    css = css.replace('color-mix(in srgb,var(--p-enc)', 'color-mix(in srgb,var(--p-mx,var(--p-enc))')     # teintes : jaune et bleu nuit ne se mélangent pas
    css = re.sub(r'#fff(?:fff)?(?!["\w])', 'var(--p-bl)', css, flags=re.I)                                   # fonds de saisie
    return re.sub(r'\{([^{}]*)\}', bloc, css)


def socle(css, quoi):
    """La base commune s'applique aussi à « planche » ; ses aplats et ses filets passent du noir à l'encre."""
    a = '[data-visuel="mac"]){'
    if a not in css:
        sys.exit('✗ ' + quoi + ' : liste des visuels introuvable')
    css = css.replace(a, '[data-visuel="mac"],[data-visuel="planche"]){', 1)
    css = re.sub(r'(background(?:-color)?:)var\(--p-bk\)', r'\1var(--p-enc)', css)
    css = re.sub(r'(border(?:-top|-bottom|-left|-right)?:[^;}]*?)var\(--p-bk\)', r'\1var(--p-enc)', css)
    return re.sub(r'(border(?:-top|-bottom|-left|-right)?-color:)var\(--p-bk\)', r'\1var(--p-enc)', css)


def illustrations():
    d = {}
    for f in sorted(glob.glob(os.path.join(ICI, 'illustrations', '*.svg'))):
        k = os.path.splitext(os.path.basename(f))[0]; s = lire0(f).strip()
        if re.search(r'<(script|image|foreignObject|style|text|a)\b|\son\w+=|href=', s, re.I):
            sys.exit('✗ illustration ' + k + ' : élément non admis')
        s = re.sub(r'\s+', ' ', s).replace('> <', '><')
        s = re.sub(r'stroke="(?:#000000|#000|black)"', 'stroke="currentColor"', s); s = re.sub(r'fill="(?:#000000|#000|black)"', 'fill="currentColor"', s)
        s = re.sub(r'(<svg[^>]*?) width="\d+" height="\d+"', r'\1', s)
        s = re.sub(r'\bid="([^"]+)"', lambda m: 'id="pl-' + k + '-' + m[1] + '"', s); s = re.sub(r'url\(#([^)]+)\)', lambda m: 'url(#pl-' + k + '-' + m[1] + ')', s)
        d[k] = s
    return d


def lire(chemin):
    s = lire0(chemin); n = os.path.basename(chemin)
    if os.path.dirname(os.path.abspath(chemin)) != os.path.join(RACINE, 'subgestion3'):
        return s
    if n == 'visuels_jetons.css': return s + ici('jetons.css')
    if n == 'visuels.css': return roles(socle(s, n))
    if n == 'visuels_variantes.css': return roles(ici('planche.css', 'modules/*.css')) + ici('sombre.css')          # les traits des cinq autres visuels ne servent pas ici
    if n == 'fx_visuels.css': return roles(socle(s, n) + ici('fx_planche.css', 'fx_modules/*.css')) + ici('fx_sombre.css')
    # deux aides qui nomment une couleur, fausses avec une autre encre
    if n == 'sg3_cockpit_variantes.js':                                                    # propositions du Cockpit : cartes blanches écrites en dur
        return re.sub(r'background:#(?:fff|ffffff)\b', 'background:var(--p-papier,#fff)', s)
    if n == 'sg3_avancement.js': return s.replace('la barre bleue', 'la barre pleine')
    if n == 'sg3_plus.js': return s.replace('en pointillé rouge', 'en pointillé')
    if n == 'sg3_taches.js':                                                               # dernier bloc de la coquille
        return s + '\nconst PL_ILLU=' + json.dumps(illustrations(), ensure_ascii=False) + ';\nconst PL_VIGN=' + json.dumps(['data:image/jpeg;base64,' + b64('illustrations/vignettes/v%d.jpg' % i) for i in range(1, 7)]) + ';\n' + ici('planche.js', 'modules/*.js', 'sombre.js')
    return s


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('-o', '--sortie', default=os.path.join(RACINE, 'SUBGestion4.html')); a = ap.parse_args()
    C3.lire = lire
    # visuel et encre posés avant le premier affichage (coquille et cadre)
    C3.VISUEL_SCRIPT = ("<script>(function(d){d.setAttribute('data-visuel','planche');var e='" + ENCRES[0] + "';try{var v=JSON.parse(localStorage.getItem('sg4_encre'));"
                        "if(/^(" + '|'.join(ENCRES) + ")$/.test(v))e=v}catch(x){}d.setAttribute('data-encre',e)})(document.documentElement)</script>")
    tmp = a.sortie + '.tmp'; argv = sys.argv; sys.argv = ['construire.py', '-o', tmp]
    try: C3.main()
    finally: sys.argv = argv
    s = lire0(tmp); os.remove(tmp)
    # reprise d'écran et préférences d'affichage propres à cette version (les données restent communes)
    for a_, b_ in (("'sg3_view'", "'sg4_view'"), ("'sg3_vue_arg'", "'sg4_vue_arg'"), ("'sg3_visuel'", "'sg4_visuel'")):
        if a_ not in s: sys.exit('✗ clé ' + a_ + ' introuvable')
        s = s.replace(a_, b_)
    s = s.replace('<title>SUBGestion — Substances Architectes</title>', '<title>SUBGestion 4 — Planche (essai)</title>', 1)
    s = s.replace('<!-- SUBGestion 3 — générée', '<!-- SUBGestion 4 « Planche » (refonte visuelle à l’essai, subgestion4/construire.py) — SUBGestion 3 générée', 1)
    with open(a.sortie, 'w', encoding='utf-8') as f: f.write(s)
    print('✓ ' + os.path.relpath(a.sortie, RACINE) + f' : {len(s.encode("utf-8"))/1e6:.1f} Mo')


if __name__ == '__main__':
    main()
