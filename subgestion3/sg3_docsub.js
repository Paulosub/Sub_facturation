/* ═══ 30. Documents Substances — moteur PDF des documents types au graphisme des contrats et factures (sg3_docsub.js, 25.10.2026) ═══
   Demande de Paulo : « reproduire tous les documents types avec la mise en forme de contrat et facture que j'ai créée moi-même avec
   l'entête, le pied de page etc. […] titre en haut à gauche avec la date, le pied de page avec l'adresse du bureau etc., à droite le
   logo de Substances Architectes noir pour la première page et gris pour les pages suivantes ».

   MODE D'EMPLOI
   - Une seule fonction, autonome : `async function sgDsPdf(R, rep, o)` → Uint8Array (octets du PDF, pdf-lib).
     · R = ressources { PDFLib, fontkit, polices:{light, regular, bold, lightItalic}, gabarits:{offre, facture},
       styles:{textstyleset, rowstyleset} } ; polices et gabarits : Uint8Array, ArrayBuffer ou chaîne « data:…;base64,… »
       (dans l'app : w.eval('AKKU_LIGHT'), w.eval('OFFRE_TMPL'), w.eval('FA_TMPL') du cadre Facturation) ;
     · rep = `report` d'un document type (reportTitle, pageTemplates, sections) — peut être null (épreuve) ;
     · o = { titre, date (Date | 'AAAA-MM-JJ'), jeu, type, description, lieu ('CULLY'), sousTitre (2e ligne grise facultative :
       la date passe alors en 3e ligne, comme les pages courantes des contrats), epreuve (liste d'orientations
       ['portrait','paysage',…] : pages d'essai avec la zone utile tracée), zones (true : trace la zone utile sur chaque page),
       subset (false : polices non sous-ensemblées), journal (tableau : reçoit les alertes) }.
     · o.jobs (bloc 31, impressions au papier des contrats) : exemplaires avec DONNÉES, préparés par l'app (sg3_impressions.js,
       sgImpPreparer) — valeurs des champs, tableaux et signatures déjà mises en texte ; détail en B7. Sans o.jobs : repères (inchangé).
   - AUCUNE variable extérieure : tout (constantes comprises) est DANS la fonction, pour qu'elle puisse être recréée dans le domaine
     du cadre Facturation : `w.Function('return ('+sgDsPdf.toString()+')')()` (sinon pdf-lib refuse les tableaux d'un autre domaine).
     Pas de DOM, pas de `DS`, aucune écriture de données.
   - La fonction est en deux parties :
     A. le PAPIER Substances (constantes figées `PAP`, création d'une page portrait / paysage avec en-tête, pied du bureau, logo noir
        sur la 1re page et gris ensuite, numérotation « n | total » posée à la fin) — relevé dans Facturation.html (offrePDFBytes :
        runHdr, stampLogo, LOGO_BB, renumérotation ; generateInvoicePDF : hdrContrat, piedContrat) et dans les gabarits ;
     B. le CONTENU (agent 2) : toutes les bandes du document type (GridBand, TableBand, WrappingTextBand, TextBand, LineBand,
        PageBreakBand, images) remises au graphisme des contrats et factures, texte identique ; champs = repères « ‹ libellé › »
        (dictionnaire SG_DS_CHAMPS) ; pagination automatique. S'appuie sur l'objet `ctx` du papier (section « Objet ctx »).
        Système graphique détaillé : SYSTEME_GRAPHIQUE.md de l'atelier (docsub/sorties/2_graphiste).
   - Banc d'essai hors de l'app : dossier docsub/harness de l'atelier (rendre.sh, LISEZMOI.md).
   - Fichiers des gabarits : on travaille sur des COPIES chargées en mémoire (PDFDocument.load) ; les octets reçus ne sont jamais
     modifiés. Le logo et le pied sont repris en vectoriel par embedPage, après avoir retiré de ces copies tout ce qui n'est pas le
     logo ou le pied (textes et données des documents d'origine) : aucun texte caché d'un contrat ou d'une facture dans le PDF. */

async function sgDsPdf(R, rep, o){
  'use strict';
  o = o || {};
  const PDFLib = R.PDFLib;
  const { PDFDocument, rgb, PDFName, PDFArray, PDFRawStream, PDFDict } = PDFLib;

  /* ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════
     A. PAPIER SUBSTANCES
     ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════ */

  /* ── A1. Constantes figées (points pdf-lib, origine en bas à gauche) ──
     Portrait = sortie réelle des contrats (offrePDFBytes, pages courantes). Paysage = page 10 du gabarit de l'offre (annexe
     « tableau détaillé ») telle que le contrat l'imprime : en-tête et logo du gabarit, numérotation redessinée comme en portrait.
     En-tête : y donnés depuis le HAUT de la page (dh = hauteur − y). Pied et numérotation : depuis le BAS ; numérotation et logo
     paysage : depuis la DROITE (dx = largeur − x). */
  const MM = 595.276/210;
  const PAP = {
    mm: MM,
    format: { portrait:{ w:595.276, h:841.89 }, paysage:{ w:841.89, h:595.276 } },
    filet: 0.25,                       /* épaisseur unique de tous les traits (thinStrokes des contrats et factures) */
    taille: 7.5,                       /* corps de l'en-tête, du pied et de la numérotation */
    entete: {
      /* titre Bold cN ; trait 1 ; ligne 2 Light cG (date, ou sous-titre) ; trait 2 et ligne 3 (date) si sous-titre */
      portrait: { titre:{ x:28.4, dh:36.29 }, trait1:{ x0:28.35, x1:36.5, dh:39.79 }, l2:{ x:28.3, dh:50.29 },
                  trait2:{ x0:28.35, x1:36.5, dh:53.99 }, l3:{ x:28.4, dh:63.39 } },
      paysage:  { titre:{ x:28.3839, dh:34.5093 }, trait1:{ x0:28.3464, x1:36.8504, dh:39.2435 }, l2:{ x:28.3465, dh:48.5093 },
                  trait2:{ x0:28.3464, x1:36.8504, dh:52.5663 }, l3:{ x:28.3839, dh:62.5093 } }
    },
    pied: {
      /* adresse, téléphone / courriel, IDE / registre : repris en vectoriel du gabarit de l'offre (lignes de base 41.958 et
         27.958, x 28.38 / 125.72 / 222.98), bande posée à l'origine de la page (le pied se mesure depuis le bas à gauche).
         Portrait : page courante (3e page du gabarit), petits traits redessinés à y 37.8 comme le contrat (piedContrat,
         renumérotation d'offrePDFBytes). Paysage : page 10 du gabarit (annexe), traits du gabarit gardés (y 38.08) — le contrat
         ne les redessine pas en paysage, et le texte de cette page est un peu plus serré (fin de la 3e colonne 1 pt plus à gauche). */
      bande: { left:0, bottom:20, right:300, top:50 },
      portrait: { gabaritPage:2, traitsGabarit:false, traits:{ y:37.8, x:[[28.35,36.5],[125.85,134.3],[222.95,231.4]] } },
      paysage:  { gabaritPage:9, traitsGabarit:true,  traits:null }
    },
    numero: {
      /* « n | total » Light 7,5 cN : n fer à droite à largeur − 87.6, total à largeur − 82.2, base 28.0, trait vertical */
      dxN:87.6, dxT:82.2, y:28.0, trait:{ dx:84.6, y0:26.55, y1:35.05 }
    },
    logo: {
      /* bande du logo vertical des gabarits FACTURE : page 1 = noir, page 2 = gris (LOGO_BB d'offrePDFBytes) */
      bb: { left:541, bottom:83.5, right:568.5, top:236 },
      portrait: { x:541, y:83.5 },     /* = position de la facture et des pages portrait du contrat */
      paysage:  { dx:49.965, y:80.155 } /* x = largeur − 49.965 : logo de la page paysage du contrat (encre 793.9–817.9 / 85.9–229.6) */
    },
    /* Zone utile du contenu : marges de 30 mm (portrait), mesurées sur les gabarits (texte des contrats et factures x 85.04 → 510.24,
       bande des chapitres à 756.85, encre la plus basse ~85) ; paysage : tableau de l'annexe (x 28.35 → 756.85). basMin = limite
       absolue au-dessus du pied (haut du pied ~47.4) si le graphiste doit gagner de la place. */
    zone: {
      portrait: { x0:30*MM, x1:595.276-30*MM, haut:841.89-30*MM, bas:30*MM, basMin:56 },
      paysage:  { x0:10*MM, x1:841.89-30*MM, haut:595.276-30*MM, bas:30*MM, basMin:56 }
    },
    /* Repères relevés sur la page 3 du gabarit de l'offre (pour le graphiste ; portrait) : chapitre = numéro Bold 8 à x 85.04,
       trait vertical à x 121.89, TITRE Bold 8 capitales à x 130.39, ligne de base à haut − 9.78, filet à haut − 14.17 ;
       corps Light 8 pt, interligne 10 pt ; texte des chapitres à x 130.39 (L des contrats). */
    reperes: { chapitre:{ num_x:85.0394, trait_x:121.8898, texte_x:130.3937, base_dh:9.7818, filet_dh:14.1734, taille:8 },
               corps:{ taille:8, interligne:10 } },
    lieu: 'CULLY',
    mois: ['JANVIER','FÉVRIER','MARS','AVRIL','MAI','JUIN','JUILLET','AOÛT','SEPTEMBRE','OCTOBRE','NOVEMBRE','DÉCEMBRE']
  };
  const C = {
    N: rgb(0.08,0.07,0.07),            /* texte (cN des contrats) */
    G: rgb(0.4,0.4,0.4),               /* gris de l'en-tête (cG) */
    B: rgb(1,1,1),                     /* blanc */
    R: rgb(0.886,0,0.102),             /* rouge des contrats (cRed) — réservé aux montants avec rabais des annexes */
    repere: rgb(0.55,0.55,0.55)        /* gris des repères de champs (proposition, à figer par le graphiste) */
  };

  /* ── A2. Utilitaires d'octets et de texte ── */
  const octets = (x) => {
    /* copie dans le domaine de CETTE fonction (pdf-lib vérifie instanceof Uint8Array) */
    if(x == null) throw new Error('Ressource manquante');
    if(typeof x === 'string'){
      const b64 = x.indexOf(',') >= 0 && /^data:/.test(x) ? x.slice(x.indexOf(',')+1) : x;
      const bin = atob(b64); const a = new Uint8Array(bin.length);
      for(let i = 0; i < bin.length; i++) a[i] = bin.charCodeAt(i);
      return a;
    }
    return new Uint8Array(x);
  };
  const versOctets = (s) => { const a = new Uint8Array(s.length); for(let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i) & 0xff; return a; };
  /* sauts de ligne unifiés (\r\n, \r, U+2028/2029 → \n), espaces typographiques sans glyphe dans Akkurat (U+2002, U+2003,
     U+2009) → espace, tabulation → espace, autres caractères de contrôle retirés */
  const nettoyer = (s) => String(s == null ? '' : s).replace(/\r\n?|[\u2028\u2029]/g,'\n').replace(/[\t\u2002\u2003\u2009]/g,' ')
    .replace(/[\u0000-\u0008\u000B-\u001F\u007F]/g,'');
  const maj = (s) => nettoyer(s).toUpperCase();
  const laDate = (d) => {
    /* Date (de ce domaine ou d'un autre), 'AAAA-MM-JJ' ou nombre ; date invalide ou absente → aujourd'hui */
    let r = null;
    if(typeof d === 'string' && /^\d{4}-\d{2}-\d{2}/.test(d)){ const p = d.split('-'); r = new Date(+p[0], +p[1]-1, +p[2].slice(0,2)); }
    else if(typeof d === 'number') r = new Date(d);
    else if(d && typeof d.getTime === 'function') r = new Date(d.getTime());
    return (r && !isNaN(r.getTime())) ? r : new Date();
  };
  const dateFR = (d) => { d = laDate(d); return d.getDate()+' '+PAP.mois[d.getMonth()]+' '+d.getFullYear(); };
  const journal = Array.isArray(o.journal) ? o.journal : [];
  const alerte = (m) => { journal.push(String(m)); };

  /* ── A3. Gabarits : copies réduites au logo et au pied (aucun texte des documents d'origine) ── */
  const lireFlux = (ctxPdf, ref) => {
    const st = ctxPdf.lookup(ref);
    if(!(st instanceof PDFRawStream)) return null;
    const b = PDFLib.decodePDFRawStream(st).decode();
    let t = ''; for(let i = 0; i < b.length; i++) t += String.fromCharCode(b[i]);
    return t;
  };
  /* retire d'un flux de contenu : les blocs de texte (BT…ET), les traits simples (« q … cm 0 0 m x y l S Q »), les appels de formes */
  const filtrerFlux = (t, garder) => {
    const ch = [];
    let m = t.replace(/\((?:[^()\\]|\\[\s\S])*\)/g, s => { ch.push(s); return '\u0001'+(ch.length-1)+'\u0002'; })
             .replace(/<[0-9A-Fa-f\s]*>/g, s => { ch.push(s); return '\u0001'+(ch.length-1)+'\u0002'; });
    if(!garder.texte) m = m.replace(/\bBT\b[\s\S]*?\bET\b/g, '');
    if(!garder.traits) m = m.replace(/\bq\s+1 0 0 1 [-\d.]+ [-\d.]+ cm\s+0 0 m\s+[-\d.]+ [-\d.]+ l\s+S\s+Q\b/g, '');
    if(!garder.formes) m = m.replace(/\bq\b[^qQ]*?\/[A-Za-z0-9_.]+\s+Do\s*\bQ\b/g, '').replace(/\/[A-Za-z0-9_.]+\s+Do\b/g, '');
    return m.replace(/\u0001(\d+)\u0002/g, (s, i) => ch[+i]);
  };
  /* page d'un gabarit réduite à UNE forme (« /Nom Do ») ; la forme elle-même filtrée selon `garder` */
  const reduirePage = (gdoc, page, nomForme, garder) => {
    const cx = gdoc.context;
    const cont = page.node.get(PDFName.of('Contents'));
    const lu = cx.lookup(cont);
    const refs = (lu instanceof PDFArray) ? lu.asArray() : [cont];
    let src = ''; refs.forEach(r => { const t = lireFlux(cx, r); if(t) src += t + '\n'; });
    const re = new RegExp('\\bq\\b[^qQ]*?\\/' + nomForme + '\\s+Do\\s*\\bQ\\b');
    const g = src.match(re);
    if(!g) throw new Error('Gabarit : forme ' + nomForme + ' introuvable');
    page.node.set(PDFName.of('Contents'), cx.register(cx.stream(versOctets(g[0]))));
    const res = page.node.Resources();   /* ressources de la page (héritées du nœud Pages au besoin) */
    const xo = res instanceof PDFDict ? cx.lookup(res.get(PDFName.of('XObject'))) : null;
    const fref = xo instanceof PDFDict ? xo.get(PDFName.of(nomForme)) : null;
    if(!fref) throw new Error('Gabarit : ressource ' + nomForme + ' introuvable');
    /* ressources de la page réduites à l'état graphique et à la seule forme gardée (pas de polices du corps) */
    const nres = cx.obj({});
    const eg = res.get(PDFName.of('ExtGState')); if(eg) nres.set(PDFName.of('ExtGState'), eg);
    const nxo = cx.obj({}); nxo.set(PDFName.of(nomForme), fref); nres.set(PDFName.of('XObject'), nxo);
    page.node.set(PDFName.of('Resources'), nres);
    /* la forme : nouveau flux filtré, même dictionnaire (BBox, Matrix, Resources…) */
    const st = cx.lookup(fref);
    const t = filtrerFlux(lireFlux(cx, fref), garder);
    const ns = cx.flateStream(versOctets(t));
    ['Type','Subtype','BBox','Matrix','Resources','Group','FormType'].forEach(k => { const v = st.dict.get(PDFName.of(k)); if(v !== undefined) ns.dict.set(PDFName.of(k), v); });
    /* ressources de la forme : sans les formes retirées, et sans les polices quand le texte est retiré (agent 4 : sinon les
       polices de la facture d'origine restaient incorporées, inutilisées, dans chaque PDF — environ 23 Ko) */
    if(!garder.formes || !garder.texte){
      const fr = cx.lookup(ns.dict.get(PDFName.of('Resources')));
      const retirer = (k) => (k === PDFName.of('XObject') && !garder.formes) || (k === PDFName.of('Font') && !garder.texte);
      if(fr instanceof PDFDict){ const fr2 = cx.obj({}); fr.entries().forEach(([k, v]) => { if(!retirer(k)) fr2.set(k, v); }); ns.dict.set(PDFName.of('Resources'), fr2); }
    }
    cx.assign(fref, ns);
  };

  /* ── A4. Document, polices, logo et pied ── */
  const doc = await PDFDocument.create();
  doc.registerFontkit(R.fontkit);
  const SUB = { subset: o.subset !== false };
  const P = R.polices || {};
  const F = {
    light:       await doc.embedFont(octets(P.light),       SUB),   /* Akkurat LL TT Light — texte courant, en-tête gris, numéros */
    regular:     await doc.embedFont(octets(P.regular),     SUB),   /* Regular — emphase, totaux */
    bold:        await doc.embedFont(octets(P.bold),        SUB),   /* Bold — titres, titre de l'en-tête */
    lightItalic: await doc.embedFont(octets(P.lightItalic), SUB)    /* Light Italic */
  };
  const gabF = await PDFDocument.load(octets(R.gabarits.facture));
  const gabO = await PDFDocument.load(octets(R.gabarits.offre));
  const sansTexte = { texte:false, traits:false, formes:false };
  reduirePage(gabF, gabF.getPage(0), 'Fm0', sansTexte);                       /* logo NOIR (1re page de la facture) */
  reduirePage(gabF, gabF.getPage(1), 'Fm0', sansTexte);                       /* logo GRIS (2e page de la facture) */
  ['portrait','paysage'].forEach(ori => { const pp = PAP.pied[ori];   /* pied : textes (+ traits du gabarit en paysage) */
    reduirePage(gabO, gabO.getPage(pp.gabaritPage), 'Fm0', { texte:true, traits:pp.traitsGabarit, formes:false }); });
  const LBB = PAP.logo.bb;
  /* embedPages en un seul appel par gabarit : les ressources communes (police du pied) ne sont copiées qu'une fois */
  const [logoNoir, logoGris] = await doc.embedPages([gabF.getPage(0), gabF.getPage(1)], [LBB, LBB]);
  const [piedPortrait, piedPaysage] = await doc.embedPages(
    [gabO.getPage(PAP.pied.portrait.gabaritPage), gabO.getPage(PAP.pied.paysage.gabaritPage)], [PAP.pied.bande, PAP.pied.bande]);
  const piedBande = { portrait:piedPortrait, paysage:piedPaysage };

  /* ── A5. Dessin de base ──
     Repli de glyphes : les polices Light et Bold des contrats sont des sous-ensembles SANS « | @ _ " ² º · » ni espace insécable
     (relevé sur les 163 documents types, 25.10.2026 ; aucune police n'a U+2002 ni U+2028, ramenés par nettoyer()) ; Regular et
     Light Italic ont les autres. Chaque caractère absent de la police
     demandée est dessiné dans la première police de REPLI qui l'a (sinon il resterait invisible). largeur() et couper() en tiennent
     compte. */
  const jeux = new Map(), signales = new Set();
  const aGlyphe = (f, cp) => { let s = jeux.get(f); if(!s){ s = new Set(f.getCharacterSet()); jeux.set(f, s); } return s.has(cp); };
  const REPLI = [F.regular, F.light, F.lightItalic, F.bold];
  const morceaux = (t, f) => {
    const out = [];
    for(const c of t){
      const cp = c.codePointAt(0);
      const g = aGlyphe(f, cp) ? f : (REPLI.find(x => aGlyphe(x, cp)) || f);
      if(g !== f && !/\s/.test(c) && cp !== 0xA0 && !signales.has(c) && signales.add(c)) alerte('Glyphe « ' + c + ' » (U+' + cp.toString(16).toUpperCase().padStart(4,'0') + ') pris dans une police de repli');
      if(out.length && out[out.length-1].f === g) out[out.length-1].t += c; else out.push({ t:c, f:g });
    }
    return out;
  };
  const largeur = (t, f, sz) => { f = f || F.light; sz = sz || PAP.taille;
    return morceaux(nettoyer(t).replace(/\n/g,' '), f).reduce((s, m) => s + m.f.widthOfTextAtSize(m.t, sz), 0); };
  const texte = (pg, t, x, y, op) => {
    /* une ligne (les sauts de ligne deviennent des espaces : utiliser couper() pour un texte sur plusieurs lignes) */
    op = op || {}; t = nettoyer(t).replace(/\n/g,' '); if(t === '') return 0;
    const f = op.police || F.light, sz = op.taille || 8, ms = morceaux(t, f);
    const w = ms.reduce((s, m) => s + m.f.widthOfTextAtSize(m.t, sz), 0);
    let xx = op.align === 'd' ? x - w : (op.align === 'c' ? x - w/2 : x);
    ms.forEach(m => { pg.drawText(m.t, { x:xx, y, font:m.f, size:sz, color:op.couleur || C.N }); xx += m.f.widthOfTextAtSize(m.t, sz); });
    return w;
  };
  const ligne = (pg, x0, y0, x1, y1, op) => { op = op || {};
    pg.drawLine({ start:{ x:x0, y:y0 }, end:{ x:x1, y:y1 }, thickness:Math.min(op.ep || PAP.filet, PAP.filet), color:op.couleur || C.N,
      dashArray:op.tirets || undefined }); };
  const rect = (pg, x, y, w, h, op) => { op = op || {};
    pg.drawRectangle({ x, y, width:w, height:h, color:op.fond || undefined, borderColor:op.bord || undefined,
      borderWidth:op.bord ? Math.min(op.ep || PAP.filet, PAP.filet) : 0, borderDashArray:op.tirets || undefined }); };
  const couper = (t, f, sz, maxW) => {
    /* retour au mot (espaces ordinaires seulement : l'espace insécable ne coupe pas), sauts de ligne d'origine respectés
       (une ligne vide reste une ligne vide) ; un mot plus long que la ligne est coupé à la lettre */
    f = f || F.light; sz = sz || 8; const out = [];
    const casser = (m) => { const p = []; let mo = '';
      for(const c of m){ if(mo && largeur(mo + c, f, sz) > maxW){ p.push(mo); mo = c; } else mo += c; }
      p.push(mo); return p; };
    nettoyer(t).split('\n').forEach(par => {
      let cur = '';
      par.split(/ +/).forEach(m => {
        const essai = cur ? cur + ' ' + m : m;
        if(largeur(essai, f, sz) <= maxW){ cur = essai; return; }
        if(cur) out.push(cur);
        if(largeur(m, f, sz) > maxW){ const p = casser(m); p.slice(0, -1).forEach(x => out.push(x)); cur = p[p.length-1]; }
        else cur = m;
      });
      out.push(cur);
    });
    return out;
  };

  /* ── A6. Papier d'une page ── */
  /* titre, sous-titre et date de l'en-tête : ceux du document, ou ceux de l'exemplaire en cours (o.jobs, voir B7) */
  let titreBrut = nettoyer(o.titre != null && o.titre !== '' ? o.titre : (rep && rep.reportTitle) || 'Document');
  let titreDoc = maj(titreBrut);
  let sousTitre = o.sousTitre ? maj(o.sousTitre) : '';
  let ligneDate = maj(o.lieu || PAP.lieu) + ' - ' + dateFR(o.date);
  /* titre de l'en-tête, sur une ligne : plus large que la page (même marge des deux côtés), il est tronqué (« ... » : la police
     Bold n'a pas « … ») et signalé ; le titre complet reste dans les métadonnées du PDF. Aucun des 163 documents types n'est
     concerné (67 caractères au plus) — correction de robustesse de l'agent 3 */
  let titreTronque = false;
  let sansEntete = false;   /* page de garde du cahier de soumission (bloc 44) : sans en-tête */
  const titreEntete = (w, E) => {
    const max = w - 2 * E.titre.x;
    if(largeur(titreDoc, F.bold, PAP.taille) <= max) return titreDoc;
    const L = Array.from(titreDoc);
    while(L.length > 1 && largeur(L.join('').trimEnd() + '...', F.bold, PAP.taille) > max) L.pop();
    if(!titreTronque){ titreTronque = true; alerte('Titre de l’en-tête plus large que la page : tronqué'); }
    return L.join('').trimEnd() + '...';
  };
  const entete = (pg, ori) => {
    const E = PAP.entete[ori], h = pg.getHeight();
    if(sansEntete) return;
    if(o.enteteLibre){                  /* en-tête à quatre champs du descriptif de soumission (bloc 40) : mesures du PDF de Paulo */
      const L = o.enteteLibre, T = 7.9, xD = 518.9;
      texte(pg, L.g1 || '', 28.3, h - 36.9, { police:F.bold, taille:T, couleur:C.N });
      texte(pg, L.d1 || '', xD, h - 36.9, { police:F.light, taille:T, couleur:C.N, align:'d' });
      texte(pg, L.g2 || '', 28.3, h - 46.8, { police:F.light, taille:T, couleur:C.N });
      texte(pg, L.d2 || '', xD, h - 46.8, { police:F.light, taille:T, couleur:C.N, align:'d' });
      ligne(pg, 26.9, h - 50.4, xD, h - 50.4);
      return;
    }
    texte(pg, titreEntete(pg.getWidth(), E), E.titre.x, h - E.titre.dh, { police:F.bold, taille:PAP.taille, couleur:C.N });
    ligne(pg, E.trait1.x0, h - E.trait1.dh, E.trait1.x1, h - E.trait1.dh);
    if(sousTitre){
      texte(pg, sousTitre, E.l2.x, h - E.l2.dh, { police:F.light, taille:PAP.taille, couleur:C.G });
      ligne(pg, E.trait2.x0, h - E.trait2.dh, E.trait2.x1, h - E.trait2.dh);
      texte(pg, ligneDate, E.l3.x, h - E.l3.dh, { police:F.light, taille:PAP.taille, couleur:C.G });
    } else {
      texte(pg, ligneDate, E.l2.x, h - E.l2.dh, { police:F.light, taille:PAP.taille, couleur:C.G });
    }
  };
  const pied = (pg, ori) => {
    const B = PAP.pied.bande, T = PAP.pied[ori].traits;
    pg.drawPage(piedBande[ori], { x:B.left, y:B.bottom });
    if(T) T.x.forEach(s => ligne(pg, s[0], T.y, s[1], T.y));
  };
  const logo = (pg, ori, premiere) => {
    const L = PAP.logo, w = pg.getWidth();
    const pos = ori === 'paysage' ? { x:w - L.paysage.dx, y:L.paysage.y } : { x:L.portrait.x, y:L.portrait.y };
    pg.drawPage(premiere ? logoNoir : logoGris, pos);
  };
  const numeroter = (pg, n, tot) => {
    const N = PAP.numero, w = pg.getWidth();
    texte(pg, String(n), w - N.dxN, N.y, { police:F.light, taille:PAP.taille, couleur:C.N, align:'d' });
    texte(pg, String(tot), w - N.dxT, N.y, { police:F.light, taille:PAP.taille, couleur:C.N });
    ligne(pg, w - N.trait.dx, N.trait.y0, w - N.trait.dx, N.trait.y1);
  };
  const zoneDe = (ori) => { const z = PAP.zone[ori]; return { x0:z.x0, x1:z.x1, haut:z.haut, bas:z.bas, basMin:z.basMin, l:z.x1 - z.x0, h:z.haut - z.bas }; };
  const tracerZone = (pg, ori) => {
    const Z = zoneDe(ori), g = rgb(0.6,0.6,0.6);
    rect(pg, Z.x0, Z.bas, Z.l, Z.h, { bord:g, tirets:[2,2] });
    /* NB : la flèche « → » n'existe pas dans Akkurat LL TT (rendue vide) : tiret demi-cadratin */
    const s = 'Zone utile ' + ori + ' : x ' + Z.x0.toFixed(2) + ' – ' + Z.x1.toFixed(2) + ' · y ' + Z.bas.toFixed(2) + ' – ' + Z.haut.toFixed(2);
    texte(pg, s, Z.x0 + 4, Z.haut - 10, { police:F.light, taille:7.5, couleur:g });
  };

  /* ── A7. Objet ctx — API laissée au graphiste ──
     ctx.PDFLib, ctx.doc (PDFDocument), ctx.R, ctx.rep, ctx.o
     ctx.F = { light, regular, bold, lightItalic } (PDFFont) ; ctx.C = couleurs rgb() { N, G, B, R, repere } ; ctx.PAP = constantes
     ctx.pages = [{ page, orientation, Z }] ; ctx.page / ctx.orientation / ctx.Z = page courante et sa zone utile
       Z = { x0, x1, haut, bas, basMin, l (largeur), h (hauteur) }
     ctx.y = ligne courante (pt, origine en bas), remise à Z.haut par nouvellePage
     ctx.nouvellePage(orientation) → PDFPage : 'portrait' (défaut) | 'paysage' ; pose en-tête, pied, logo (noir si 1re page)
     ctx.assurer(h) → true si une page a été ajoutée : s'il reste moins de h pt entre ctx.y et Z.bas, nouvelle page de même orientation
     ctx.texte(t, x, y, { police, taille (8), couleur, align:'g'|'d'|'c' }) → largeur dessinée (page courante ; ctx.texteSur(pg,…))
     ctx.ligne(x0, y0, x1, y1, { ep ≤ 0.25, couleur, tirets }) ; ctx.rect(x, y, w, h, { fond, bord, ep, tirets })
     ctx.largeur(t, police, taille) ; ctx.couper(t, police, taille, largeurMax) → [lignes] ; ctx.maj(s) ; ctx.nettoyer(s)
       (texte, largeur et couper appliquent le repli de glyphes, voir A5 ; ctx.aGlyphe(police, codePoint) → booléen)
     ctx.orientationSection(section) → 'portrait' | 'paysage' (d'après rep.pageTemplates[].page.w/h)
     ctx.dateFR(d) → « 25 OCTOBRE 2026 » ; ctx.alerte(message) → o.journal
     La numérotation « n | total » est posée par sgDsPdf APRÈS contenu(ctx) : ne pas la dessiner. */
  const ctx = {
    PDFLib, doc, R, rep, o, F, C, PAP, titre:titreBrut,
    pages: [], page: null, orientation: null, Z: null, y: 0,
    largeur, couper, maj, nettoyer, dateFR, alerte, aGlyphe,
    texte: (t, x, y, op) => texte(ctx.page, t, x, y, op),
    texteSur: texte,
    ligne: (x0, y0, x1, y1, op) => ligne(ctx.page, x0, y0, x1, y1, op),
    rect: (x, y, w, h, op) => rect(ctx.page, x, y, w, h, op),
    nouvellePage: (ori) => {
      ori = ori === 'paysage' ? 'paysage' : 'portrait';
      const fm = PAP.format[ori];
      const pg = doc.addPage([fm.w, fm.h]);
      /* logo noir : première page du document, ou de chaque exemplaire (o.jobs : une lettre par entreprise…) */
      const premiere = !o.logoGris && ctx.pages.length === (ctx.debutJob || 0);   /* o.logoGris : suite d'un document (cahier de soumission par articles) */
      entete(pg, ori); pied(pg, ori); logo(pg, ori, premiere);
      const Z = zoneDe(ori);
      if(o.zones || o.epreuve) tracerZone(pg, ori);
      ctx.pages.push({ page:pg, orientation:ori, Z, job:ctx.job || 0 });
      ctx.page = pg; ctx.orientation = ori; ctx.Z = Z; ctx.y = Z.haut;
      return pg;
    },
    assurer: (h) => { if(!ctx.page || ctx.y - h < ctx.Z.bas){ ctx.nouvellePage(ctx.orientation || 'portrait'); return true; } return false; },
    orientationSection: (s) => {
      const pts = (rep && rep.pageTemplates) || [];
      const t = pts.find(p => s && p.id === s.pageTemplateId) || null;
      const pg = t && t.page;
      return pg && +pg.w > +pg.h ? 'paysage' : 'portrait';
    }
  };

  /* ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════
     B. CONTENU — système graphique « Documents Substances » (agent 2, 25.10.2026 ; détail : SYSTEME_GRAPHIQUE.md de l'atelier)
        Chaque bande du document type est lue (structure et texte d'origine), puis remise au graphisme des contrats et factures :
        Akkurat Light 8 / interligne 10 pour le texte, Regular pour l'emphase, Bold 8 capitales pour les titres de chapitre
        (« n° | TITRE » des contrats, trait vertical et filet 0,25), module de 5 mm (14,17 pt) pour les lignes de grilles et de
        tableaux (récapitulatif et annexes du contrat), tableaux paysage en 7 pt sur 4 mm (annexe 2 du contrat), bloc destinataire
        de la facture (x 368,6), filets 0,25 pt seulement. Les champs sans valeur sont des repères « ‹ libellé › » en Light Italic
        gris (dictionnaire SG_DS_CHAMPS) ; titre du document, dates du jour, titre de section et numéros de page sont remplis.
        Déroulement : bandes → blocs (hauteur, espace avant, « garder avec le suivant », dessin) → pagination (en-têtes de tableau
        répétés, aucun titre orphelin, rien sous la zone utile) → dessin page par page (le total des pages est alors connu).
        Texte identique (relecture de l'agent 3, 25.10.2026) : chaque document montre les textes fixes que l'impression du moteur
        (svDpBands / svDpTable de DeltaSub.html) montrerait, dans le même ordre — titre de colonne personnalisé vide → nom de la
        colonne ; cellules en surnombre d'une grille imprimées seulement là où le moteur leur laisse de la place ; colonne sans
        largeur non imprimée ; sections masquées omises. Vérifié sur les 163 documents par le banc de contrôle de l'atelier
        (docsub/sorties/3_relecture/outils : banc3.js, analyser.py).
     ════════════════════════════════════════════════════════════════════════════════════════════════════════════════════ */

  /* ── B1. Libellés français des champs (TextField) : 217 noms, 350 couples (nom, format) relevés dans les 163 documents ──
     Résolution (libelleChamp) : couples['nom|format'] → rôle d'adresse + format d'adresse → utilisateur + format d'utilisateur →
     format propre (affaire, offre, séance…) → noms[nom] → nom technique (signalé dans o.journal). */
  const SG_DS_CHAMPS = {
    couples: {
      'projectFeeCalculationTimeAmount|projectFeeCalculationAmountAmount1': 'Honoraires HT',
      'projectFeeCalculationTimeAmount|projectFeeCalculationAmountSubTotal3': 'Honoraires HT',
      'projectFeeCalculationTimeAmount|projectFeeCalculationAmountVatAmount': 'TVA sur les honoraires',
      'projectFeeCalculationTimeAmount|projectFeeCalculationAmountAmount2': 'Honoraires TTC',
      'projectFeeCalculationCostAmount|projectFeeCalculationAmountSubTotal3': 'Frais HT',
      'projectFeeCalculationCostAmount|projectFeeCalculationAmountVatAmount': 'TVA sur les frais',
      'projectFeeCalculationCostAmount|projectFeeCalculationAmountAmount2': 'Frais TTC',
      'homeContact|contactOwnerAndAddress': 'Adresse privée', 'homeContact|contactPhone': 'Téléphone privé',
      'homeContact|contactPhoneMobile': 'Mobile privé', 'homeContact|contactEmail': 'Courriel privé',
      'contactOwner|standard': 'Titulaire',
      'staff|staffInitials': 'Initiales du collaborateur', 'staff|staffJoiningDate': 'Date d’entrée',
      'staff|staffQuittingDate': 'Date de sortie', 'staff|staffSocialSecurityNumber': 'N° AVS', 'staff|staffBirthday': 'Date de naissance',
      '|standard': 'Champ'
    },
    /* rôles des champs d'adresse : [rôle, complément « de … »] (contact = destinataire du document : libellé seul) */
    roles: {
      contact: ['', ''],
      contactContact: ['entreprise', 'de l’entreprise'],
      builderContact: ['maître d’ouvrage', 'du maître d’ouvrage'],
      constructionLocation: ['lieu de dépôt des offres', 'du lieu de dépôt des offres'],
      constructionPlanner: ['mandataire', 'du mandataire'],
      leader: ['animateur de la séance', 'de l’animateur de la séance'],
      person: ['collaborateur', 'du collaborateur'],
      staff: ['collaborateur', 'du collaborateur'],
      projectAddress2: ['adresse de facturation', 'de facturation'],
      projectContact1: ['adresse de l’affaire', 'de l’affaire'],
      projectContact4: ['adresse retour des offres', 'retour des offres'],
      projectContractor: ['entreprise', 'de l’entreprise'],
      projectContractorContact: ['entreprise', 'de l’entreprise'],
      projectContractorResponsible: ['responsable de l’entreprise', 'du responsable de l’entreprise'],
      projectmanagementBuilderBySuproject: ['maître d’ouvrage de la subdivision', 'du maître d’ouvrage de la subdivision'],
      projectMemberArchitect: ['architecte', 'de l’architecte'],
      projectMemberArchitectContact: ['architecte', 'de l’architecte'],
      projectMemberArchitectResponsible: ['responsable de l’architecte', 'du responsable de l’architecte'],
      projectMemberBuilder: ['maître d’ouvrage', 'du maître d’ouvrage'],
      projectMemberBuilderContact: ['maître d’ouvrage', 'du maître d’ouvrage'],
      projectMemberBuilderResponsible: ['responsable du maître d’ouvrage', 'du responsable du maître d’ouvrage'],
      projectMemberBuilderConsultantStandbyContact: ['représentant du maître d’ouvrage', 'du représentant du maître d’ouvrage'],
      projectMemberBuilderConsultantStandbyResponsible: ['responsable du représentant du MO', 'du responsable du représentant du MO'],
      projectMemberConstructionManager: ['direction des travaux', 'de la direction des travaux'],
      projectMemberConstructionManagerContact: ['direction des travaux', 'de la direction des travaux'],
      projectMemberConstructionManagerResponsible: ['responsable de la direction des travaux', 'du responsable de la direction des travaux'],
      projectMemberCostPlannerContact: ['planificateur des coûts', 'du planificateur des coûts'],
      projectMemberCostPlannerResponsible: ['responsable de la planification des coûts', 'du responsable de la planification des coûts'],
      projectMemberProjectManager: ['direction de projet', 'de la direction de projet'],
      projectMemberProjectManagerContact: ['direction de projet', 'de la direction de projet'],
      projectMemberProjectManagerResponsible: ['responsable de la direction de projet', 'du responsable de la direction de projet'],
      recipient: ['destinataire', 'du destinataire'],
      recordingSecretary: ['rédacteur du procès-verbal', 'du rédacteur du procès-verbal'],
      responsibleContact: ['responsable', 'du responsable'],
      supplierContact: ['mandataire', 'du mandataire']
    },
    /* formats d'adresse (doc.reports.fields.FieldStyles) */
    adresse: {
      contactAddress: 'Adresse', contactOwnerAndAddress: 'Nom et adresse', contactAddressSingleLine: 'Adresse sur une ligne',
      contactAddressDoubleLine: 'Adresse sur deux lignes', contactShortForm: 'Nom abrégé', contactFirstnameAndName: 'Prénom et nom',
      contactFirstname: 'Prénom', contactName: 'Nom', contactSalutation: 'Formule d’appel', contactFormOfAddress: 'Civilité',
      contactPhone: 'Téléphone', contactPhoneMobile: 'Mobile', contactFax: 'Fax', contactEmail: 'Courriel',
      contactInternet: 'Site internet', contactLocation: 'Localité', contactPostalcodeAndLocation: 'NPA et localité',
      contactRemark: 'Remarque', contactOwnerName: 'Nom complet', contactOwnerName1: 'Nom', contactOwnerName2: 'Prénom',
      contactOwnerUid: 'N° IDE', contactOwnerRemark: 'Remarque'
    },
    /* formats d'utilisateur et compléments selon le champ */
    utilisateur: { userName: 'Nom', userEmail: 'Courriel', userPhoneNumber: 'Téléphone', userJobFunction: 'Fonction', userJobTitle: 'Titre' },
    utilisateurs: { appUser: 'de l’utilisateur', user: 'du rédacteur', staff: 'du collaborateur' },
    /* formats propres (affaire, contrat, offre d'honoraires, séance, subdivision) */
    formats: {
      projectNumberAndTitle: 'N° et désignation de l’affaire', projectNumber: 'N° d’affaire', projectTitle: 'Désignation de l’affaire',
      projectCurrency: 'Monnaie', projectStartOfConstruction: 'Début des travaux', projectEndOfConstruction: 'Fin des travaux',
      projectMoveInDeadline: 'Date d’emménagement', projectStartDate: 'Début du projet', projectEndDate: 'Fin du projet',
      projectStartOfPlanning: 'Début de la planification', projectEndOfPlanning: 'Fin de la planification',
      projectBaseIndex: 'Indice de base', projectDescription: 'Description de l’affaire',
      projectContractNumber: 'N° du contrat d’honoraires', projectContractName: 'Contrat d’honoraires',
      projectFeeName: 'Offre d’honoraires', projectFeeNumber: 'N° de l’offre d’honoraires', projectFeeChangedDate: 'Date de l’offre d’honoraires',
      projectFeeSupplierDesc: 'Type de prestations', projectFeeCalculationTitle: 'Titre du calcul d’honoraires',
      projectFeeCalculationChangedDate: 'Date du calcul d’honoraires', projectFeeCalculationNumber: 'N° du calcul d’honoraires',
      subProjectCode: 'Code de la subdivision', meetingSequenceNumber: 'N° de la série de séances',
      meetingSequenceSubject: 'Objet de la série de séances'
    },
    /* noms (format « standard » ou de date) */
    noms: {
      accountingPeriod: 'Période facturée', addendumDate: 'Date de l’avenant', amount: 'Montant', amountTotal: 'Montant total',
      appUserSignature: 'Signature de l’utilisateur', userSignature: 'Signature de l’utilisateur',
      balance: 'Solde', bkp: 'CFC', bkpNumber: 'N° CFC', bkpText: 'Libellé CFC',
      calculationFactorsAmountB: 'Coût de l’ouvrage déterminant (B)', calculationFactorsAmountTm: 'Temps moyen (Tm)',
      calculationFactorsAverageTimeRate: 'Taux horaire moyen', calculationFactorsFactorN: 'Degré de difficulté (n)',
      calculationFactorsFactorP: 'Facteur de base pour le temps (p)', calculationFactorsFactorQ: 'Part de prestations (q)',
      calculationFactorsFactorR: 'Facteur d’ajustement (r)', calculationFactorsFactorU: 'Facteur de transformation (U)',
      calculationFactorsValueZ1: 'Coefficient Z1', calculationFactorsValueZ2: 'Coefficient Z2',
      changedDate: 'Date de modification', chargeableFilter: 'Filtre : facturable', chargedFilter: 'Filtre : facturé',
      constructionAbgebotDate: 'Date de l’offre négociée', constructionAddendumNumber: 'N° de l’avenant',
      constructionAwardPaymentDifference: 'Solde à payer avant le paiement',
      constructionBankAccountBuildingOwner: 'Compte bancaire du maître d’ouvrage', constructionBankAccountEntrepreneur: 'Compte bancaire de l’entreprise',
      constructionBankAddrBuildingOwner: 'Adresse de la banque du maître d’ouvrage', constructionBankAddrEntrepreneur: 'Adresse de la banque de l’entreprise',
      constructionBankContactBuildingOwner: 'Contact bancaire du maître d’ouvrage', constructionBankNameEntrepreneur: 'Banque de l’entreprise',
      constructionBestOfferAmount: 'Montant de la meilleure offre', constructionBidOpeningDate: 'Date d’ouverture des offres',
      constructionContractNumber: 'N° du contrat', constructionCostcontrolDescriptor: 'Description',
      constructionCostEstimateAccuracy: 'Précision de l’estimation', constructionCostEstimateProjectState: 'Stade du projet',
      constructionDateOfRemittance: 'Date de l’ordre de paiement', constructionEstimateSummary: 'Montant du devis',
      constructionGuarantyBeginDate: 'Début de la garantie', constructionGuarantyEndDate: 'Fin de la garantie',
      constructionGuarantyKind: 'Genre de garantie', constructionGuarantyValue: 'Montant de la garantie',
      constructionIbanBuildingOwner: 'IBAN du maître d’ouvrage', constructionIbanEntrepreneur: 'IBAN de l’entreprise',
      constructionIndex: 'Indice', constructionInputDate: 'Date de dépôt des offres', constructionInputTime: 'Heure de dépôt des offres',
      constructionInternalVersionNr: 'N° de version', constructionNumberOfOrders: 'Nombre d’ordres',
      constructionNumberOfRemittance: 'N° de l’ordre de paiement', constructionOfferDate: 'Date de l’offre',
      constructionOfferKind: 'Genre d’offre', constructionOfferNumber: 'N° de l’offre', constructionOrderSummary: 'Total contrat et avenants',
      constructionPlanningStatus: 'État de la planification', constructionPriceIndex: 'Indice des prix',
      constructionRemittanceSummary: 'Total de l’ordre de paiement', constructionRevBidDate: 'Date de l’offre révisée',
      constructionStartWorkPreparation: 'Début de la préparation', constructionTotalAfterRemittance: 'Total des paiements après le paiement',
      constructionTotalBeforeRemittance: 'Total des paiements avant le paiement', constructionTotalOpenAfterRemittance: 'Solde à payer après le paiement',
      constructionValutaDate: 'Date de valeur', constructionWorkBegin: 'Début des travaux', constructionWorkEnd: 'Fin des travaux',
      constructionYourOfferRang: 'Rang de votre offre', content: 'Contenu', contractAmount: 'Montant du contrat TTC',
      contractAmountExcludedVat: 'Montant du contrat HT', contractAmountVat: 'TVA du contrat', contractAndAddendumSum: 'Total contrat et avenants',
      contractDate: 'Date du contrat', contractSum: 'Montant du contrat', contractType: 'Type de contrat',
      costPlanReferenzSysem: 'Système de référence', cumulativeBalanceTargetTimeIncluded: 'Solde cumulé (heures dues comprises)',
      currency: 'Monnaie', currentHeader: 'En-tête courant', date: 'Date', deadline: 'Échéance', deductionDate: 'Date de la retenue',
      deductionNumber: 'N° de la retenue', description: 'Description', devisBkpNumber: 'N° CFC', devisBkpText: 'Libellé CFC',
      docDate: 'Date du document', docTitle: 'Titre du document', doneDate: 'Date de réalisation', dueDate: 'Date d’échéance',
      entrepreneurInformation: 'Informations sur l’entreprise', estimateDate: 'Date de l’estimation', filterDesc: 'Filtre',
      goal: 'Objectif', invoiceDate: 'Date de facture', isDoneFilter: 'Filtre : statut réglé', itemCategoryFilter: 'Filtre : catégorie',
      itemIdFilter: 'Filtre : catégorie libre', location: 'Lieu', meetingDate: 'Date de la séance', meetingFilter: 'Filtre : genre',
      meetingNumber: 'N° de la séance', minutesDate: 'Date du procès-verbal', month: 'Mois', mutationsDate: 'Date de la mutation',
      mutationsDescription: 'Description de la mutation', mutationsKind: 'Genre de mutation', mutationsNumber: 'N° de la mutation',
      mutationsState: 'État de la mutation', mutationsTotal: 'Total de la mutation', name: 'Désignation', note: 'Remarque',
      number: 'Numéro', owner: 'Auteur', period: 'Période', previousAddendumSum: 'Total des avenants précédents',
      priceComparisonCriterias: 'Critères d’évaluation', projectContractAddendumSummary: 'Total des avenants',
      projectContractNumber: 'N° du contrat', projectContractSummary: 'Montant du contrat', projectInvoiceDate: 'Date de facture',
      projectInvoiceNumber: 'N° de facture', projectPaymentDate: 'Date du paiement', projectPaymentNumber: 'N° du paiement',
      projectPreviousPayementSummary: 'Total des paiements précédents', projectStateFilter: 'Filtre : état des affaires',
      recipientFilter: 'Filtre : destinataire', referenceMonth: 'Mois de référence', reportDate: 'Date', reportFilter: 'Filtre',
      reportingDate: 'Date de référence', reportTitle: 'Titre du document', reportYear: 'Année', sectionTitle: 'Titre de la section',
      staffHolidayBalance: 'Solde de vacances', staffHolidayBalanceDate: 'Date du solde de vacances', staffHolidayPerYear: 'Vacances par année',
      staffHolidaySpentInReportMonth: 'Vacances prises dans le mois', staffHolidaySpentInReportYear: 'Vacances prises dans l’année',
      staffNewHolidayBalance: 'Nouveau solde de vacances', staffTargetTimeReduction: 'Réduction des heures dues', startDate: 'Date de début',
      subject: 'Objet', subPhaseFilterDesc: 'Filtre : phases partielles', subproject: 'Subdivision', subProjectFilterDesc: 'Filtre : subdivisions',
      subprojectText: 'Libellé de la subdivision', supplierDesc: 'Type de prestations', targetTime: 'Heures dues', taskPriority: 'Priorité',
      taskState: 'État', termsOfPayment: 'Conditions de paiement', timeFilter: 'Filtre : période', timeFrom: 'Heure de début',
      timeHour: 'Nombre d’heures', timePeriod: 'Période', timeTo: 'Heure de fin', toBkp: 'CFC de destination', total: 'Total',
      totalAmount: 'Montant total', totalRefundable: 'Total remboursable', totalStaffAmount: 'Total des collaborateurs',
      totalTimePeriod: 'Total de la période', totalToPay: 'Total à payer', userName: 'Utilisateur', userNameFilter: 'Filtre : participant',
      weekOfYear: 'Semaine', year: 'Année', pageNumber: 'N° de page', nofPages: 'Nombre de pages',
      contactOwner: 'Titulaire'
    },
    /* libellés abrégés, employés seulement quand le libellé d'un repère d'un seul mot ne tient pas dans sa colonne ; toujours un
       LIBELLÉ, jamais une valeur (« CHF » ressemblerait à une donnée) */
    courts: { 'project|projectCurrency': 'Mon.', 'currency|standard': 'Mon.' },
    /* titres de colonnes variables (flexColumn) montrés comme repères */
    colonnes: { FlexColumn: 'Colonnes variables', 'Beträge': 'Montants' }
  };
  const champsNonTrouves = new Set();
  const majuscule1 = (s) => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
  const libelleChamp = (n, s) => {
    const D = SG_DS_CHAMPS; s = s || 'standard';
    const cp = D.couples[n + '|' + s]; if(cp) return cp;
    const ro = Object.prototype.hasOwnProperty.call(D.roles, n) ? D.roles[n] : null;
    if(ro && D.adresse[s]){
      if(s === 'contactShortForm' && ro[0]) return majuscule1(ro[0]);
      return ro[1] ? D.adresse[s] + ' ' + ro[1] : D.adresse[s];
    }
    if(D.utilisateur[s] && D.utilisateurs[n]) return D.utilisateur[s] + ' ' + D.utilisateurs[n];
    if(D.formats[s]) return D.formats[s];
    if(D.noms[n]) return D.noms[n];
    if(ro && ro[0]) return majuscule1(ro[0]);
    if(!champsNonTrouves.has(n + '|' + s)){ champsNonTrouves.add(n + '|' + s); alerte('Champ sans libellé français : ' + n + ' (' + s + ')'); }
    return n || 'Champ';
  };

  /* ── B2. Système graphique (points ; MM = 1 mm) ── */
  const SYS = {
    module: 14.17,                      /* 5 mm : pas des lignes de grilles et tableaux portrait (récapitulatif, annexes 1 et 3, tarifs du contrat) */
    base: 4.3,                          /* ligne de base au-dessus du bas d'une ligne de module (contrat : 4.27 – 4.32) */
    chap: { trait: 36.85, texte: 45.35, base: 4.42 },   /* chapitre « n° | TITRE » : trait vertical à x0 + 36.85, titre à x0 + 45.35 */
    retrait: 45.35,                     /* retrait des bandes décalées (ml 20 à 80 mm) = colonne du texte des contrats (130.39 − 85.04) */
    tab: {
      portrait: { taille: 8, tete: 7.5, pas: 14.17, base: 4.3 },      /* facture p. 2, contrat : récapitulatif, annexe 3 */
      paysage:  { taille: 7, tete: 7, pas: 11.34, base: 3.5 }         /* annexe 2 du contrat (page 10) : 7 pt, 4 mm */
    },
    pad: 4,                             /* retrait du texte aux bords d'un tableau (facture p. 2 : 128.9 / filet 124.89) */
    gout: 2.5,                          /* demi-gouttière entre deux colonnes */
    dest: { dx: 142.08, haut: 692.3, base1: 684.8, pas: 14, taille: 7.5, largeur: 196, trait: 8, traitDy: 4.4, lignesMin: 4 },
    lignesVides: 3,                     /* lignes vides (filets) d'un tableau sans données */
    ecartMax: 10,                       /* écart maximal entre deux paragraphes = une ligne blanche des contrats */
    signature: 28.35,                   /* place réservée à une image de signature (10 mm) */
    /* grille des documents de l'app (29.11.2026, Paulo : « corrige et adapte l'ensemble des documents comme les autres documents pour devis, et autres ») :
       numéros (N°, CFC, chapitres) dans la marge à x 85.04, textes, grilles et tableaux dès la 2e colonne du pied (x 125.72, « +41… / info@ »), valeurs des
       grilles libellé / valeur à la 3e (x 222.98), bord droit sur la barre du numéro de page (largeur − 84.6) — comme le devis général, le contrôle des coûts,
       les heures et les bons de paiement */
    grille: { xn: 85.04, xt: 125.72, xv: 222.98, dxd: 84.6 },
    /* tableaux « Bleu nuit » (29.11.2026, mêmes mesures que le livret du devis général et les listes : sg3_devis.js / sg3_coco_docs.js) : titres des colonnes
       Regular 8 blancs sur une bande bleu nuit de 16 pt (ligne de base à 5,3 pt du bas, lignes suivantes de 9,5 pt), rangées de 15 pt en 8 pt (ligne de base à
       4 pt du bas, interligne 10), filet gris 0,5 pt sous chaque rangée, total sur une bande bleu nuit en Bold blanc ; portrait et paysage */
    nuit: { taille: 8, tete: 8, lhT: 9.5, bande: 16, baseT: 5.3, pas: 15, base: 4, lh: 10 }
  };
  const NUIT = rgb(0, 0.2, 0.2745), FILN = rgb(0.847, 0.847, 0.831), REP_CLAIR = rgb(0.74, 0.8, 0.84);   /* bleu nuit #003346, filet #d8d8d4 de la charte ; repère sur la bande */
  const aplat = (pg, x, y, w, h, c) => pg.drawRectangle({ x, y, width: w, height: h, color: c });   /* filets épais et bandes (ligne() plafonne à 0,25 pt) */
  /* libellés d'une grille libellé / valeur (styles en Regular du modèle) */
  const ETIQ = new Set(['textBold', 'smallBold']);
  /* hiérarchie : textFont des documents types → police / corps / interligne Substances */
  const ST = {
    title:        { f: F.bold,    sz: 8,   lh: 10,   maj: true, niv: 'chapitre' },
    subTitle:     { f: F.regular, sz: 8,   lh: 10,   niv: 'sous' },
    text:         { f: F.light,   sz: 8,   lh: 10 },
    textBold:     { f: F.regular, sz: 8,   lh: 10 },
    small:        { f: F.light,   sz: 7.5, lh: 9.4 },
    smallBold:    { f: F.regular, sz: 7.5, lh: 9.4 },
    large:        { f: F.light,   sz: 8,   lh: 10 },
    largeBold:    { f: F.bold,    sz: 8,   lh: 10,   niv: 'grand' },
    pageSide:     { f: F.light,   sz: 7.5, lh: 9.4 },
    pageSideBold: { f: F.regular, sz: 7.5, lh: 9.4 }
  };
  const styleDe = (k) => ST[k] || ST.text;
  const so = (a, b) => (+a.sortOrder || 0) - (+b.sortOrder || 0);
  /* liste d'un modèle : un tableau, sinon vide (modèle incomplet ou mal formé : jamais d'erreur) */
  const tab = (x) => Array.isArray(x) ? x : [];
  const mmPt = (v) => Math.max(0, +v || 0) * MM;
  /* retrait d'une bande : < 20 mm tel quel, 20 à 80 mm → colonne du texte des contrats */
  /* retrait d'une bande, compté depuis la bande la moins décalée de sa section (G.mlMin) : < 20 mm tel quel, 20 à 80 mm → 3e colonne du pied (x 222.98) —
     avant le 29.11.2026 : depuis la marge, 20 à 80 mm → colonne du texte des contrats (130.39) */
  const retraitDe = (ml, G) => { ml = (+ml || 0) - ((G && G.mlMin) || 0); return ml <= 0.01 ? 0 : (ml < 20 ? ml * MM : SYS.grille.xv - SYS.grille.xt); };
  /* bordure d'origine visible seulement si des côtés ET une couleur sont donnés */
  const bordure = (rs) => { const b = rs && rs.b && rs.bc != null ? String(rs.b) : ''; return { t: b.indexOf('t') >= 0, b: b.indexOf('b') >= 0, l: b.indexOf('l') >= 0, r: b.indexOf('r') >= 0 }; };
  /* d = distance du haut d'une ligne de pas « pas » à sa première ligne de base (module 14.17, interligne 10 → 9.87) */
  const dBase = (pas, lh) => (pas - lh) / 2 + 0.7785 * lh;

  /* ── B3. Texte des bandes : chaînes et champs → morceaux { t, rep (repère), page ('n' | 't') } ── */
  const JOURS = ['dimanche','lundi','mardi','mercredi','jeudi','vendredi','samedi'];
  const MOIS_L = ['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'];
  const MOIS_C = ['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'];
  const dateTexte = (s) => {
    /* formats de date (fr_CH) : standard / dateMedium « 25 oct. 2026 », dateShort « 25.10.26 », dateLong, dateFull */
    const d = laDate(o.date), j = d.getDate(), m = d.getMonth(), a = d.getFullYear();
    if(s === 'dateFull') return JOURS[d.getDay()] + ', ' + j + ' ' + MOIS_L[m] + ' ' + a;
    if(s === 'dateLong') return j + ' ' + MOIS_L[m] + ' ' + a;
    if(s === 'dateShort') return String(j).padStart(2, '0') + '.' + String(m + 1).padStart(2, '0') + '.' + String(a).slice(2);
    return j + ' ' + MOIS_C[m] + ' ' + a;
  };
  /* espaces insécables (U+00A0, U+202F) → espace ordinaire (décision du 25.10.2026) ; caractères de mise en forme invisibles à
     l'impression (trait d'union conditionnel U+00AD, espace sans chasse U+200B, U+2060, U+FEFF) retirés — dessinés, ils
     deviendraient visibles ; puis nettoyer() du papier. Un caractère qu'aucune des quatre polices ne contient (il serait
     invisible) est signalé dans o.journal, une fois par caractère */
  const sansGlyphe = new Set(), POLICES = [F.light, F.regular, F.bold, F.lightItalic];
  const prep = (s) => {
    const t = nettoyer(String(s == null ? '' : s).normalize('NFC').replace(/[\u00A0\u202F]/g, ' ').replace(/[\u00AD\u200B\u2060\uFEFF]/g, ''));   /* accents décomposés (e + accent) recomposés : les polices n'ont que les lettres accentuées */
    for(const c of t){
      const cp = c.codePointAt(0);
      if(cp > 32 && !sansGlyphe.has(cp) && !POLICES.some(f => aGlyphe(f, cp))){
        sansGlyphe.add(cp); alerte('Glyphe « ' + c + ' » (U+' + cp.toString(16).toUpperCase().padStart(4, '0') + ') absent des quatre polices : invisible');
      }
    }
    return t;
  };
  const morceauxTexte = (t, env) => {
    const out = [];
    tab(t && t.ts).forEach(x => {
      if(!x) return;
      if(x.class === 'TextString'){ const s = prep(x.text); if(s) out.push({ t: s }); return; }
      if(x.class !== 'TextField') return;
      /* repère au libellé donné (aperçu d'un formulaire de la Bibliothèque, 29.11.2026 : sg3_impressions.js, SGIMP.tplApercu) */
      if(x.lib != null && !(env && env.job)){ out.push({ t: '‹ ' + prep(x.lib) + ' ›', rep: true }); return; }
      const f = String(x.f || ''), n = f.slice(f.lastIndexOf('|') + 1), s = x.s || 'standard';
      const J = env && env.job;
      if(n === 'reportTitle'){ out.push({ t: J && J.titreChamp != null ? prep(J.titreChamp) : titreBrut }); return; }
      if(n === 'date' || n === 'reportDate'){ const v = J && J.V ? J.V[f + '\u0001' + s] : null; out.push({ t: v != null && v !== '' ? prep(v) : dateTexte(s) }); return; }
      if(n === 'sectionTitle' && env && env.section && env.section.title){ out.push({ t: prep(env.section.title) }); return; }
      if(n === 'pageNumber'){ out.push({ t: '', page: 'n' }); return; }
      if(n === 'nofPages'){ out.push({ t: '', page: 't' }); return; }
      /* exemplaire avec données (B7) : valeur du champ mise en forme par le moteur (svFmtVal), rien si elle est vide */
      if(J){ const v = J.V ? J.V[f + '\u0001' + s] : null; if(v != null && v !== '') out.push({ t: prep(v), val: true }); return; }
      out.push({ t: '‹ ' + libelleChamp(n, s) + ' ›', rep: true, court: SG_DS_CHAMPS.courts[n + '|' + s] || null });
    });
    /* fin du texte : espaces et sauts de ligne de fin retirés (invisibles) */
    while(out.length && !out[out.length - 1].rep && !out[out.length - 1].page){
      const l = out[out.length - 1]; l.t = l.t.replace(/\s+$/, ''); if(l.t) break; out.pop();
    }
    return out;
  };
  const estVide = (ms) => !ms.some(m => m.rep || m.page || /\S/.test(m.t));
  /* montant (B7) : nombre à deux décimales tel que le moteur l'écrit (num : « 1'234.50 », « -12.00 », « (0.05) »), non nul */
  const montant = (p) => /^\(?[-−]?\d+(?:['’]\d{3})*(?:\.\d{2}|\.[-–])\)?$/.test(p) && /[1-9]/.test(p);   /* « 6'500.- » des contrats de travail aussi */
  /* découpe en paragraphes aux sauts de ligne (pour l'écart des WrappingTextBand) */
  const paragraphes = (ms) => {
    const P = [[]];
    ms.forEach(m => {
      if(m.rep || m.page){ P[P.length - 1].push(m); return; }
      m.t.split('\n').forEach((p, i) => { if(i) P.push([]); if(p) P[P.length - 1].push({ t: p }); });
    });
    return P;
  };

  /* ── B4. Composition : retour au mot sur plusieurs polices (texte, repères), sauts de ligne d'origine conservés ── */
  const jetons = (ms, st) => {
    const out = [];
    ms.forEach(m => {
      if(m.page){ out.push({ t: '00', f: st.f, sz: st.sz, c: C.N, page: m.page, w: largeur('00', st.f, st.sz) }); return; }
      if(m.rep){
        /* repère : un jeton par mot, chevrons collés au premier et au dernier mot (retour à la ligne entre les mots seulement) */
        const f = F.lightItalic, mots = m.t.replace(/^‹ /, '').replace(/ ›$/, '').split(' '), z = mots.length - 1;
        mots.forEach((x, i) => {
          if(i) out.push({ t: ' ', f, sz: st.sz, c: st.cRep || C.repere, w: largeur(' ', f, st.sz), esp: true, rep: true });
          const t = (i === 0 ? '‹ ' : '') + x + (i === z ? ' ›' : '');
          out.push({ t, f, sz: st.sz, c: st.cRep || C.repere, w: largeur(t, f, st.sz), rep: true, court: z === 0 ? m.court : null });
        });
        return;
      }
      const t = st.maj ? m.t.toUpperCase() : m.t;
      const P = t.split(/(\n| +)/);
      P.forEach((p, i) => {
        if(!p) return;
        if(p === '\n'){ out.push({ nl: true }); return; }
        /* montants (B7) : noirs, dans le style du texte, comme les autres documents de l'app (29.11.2026, Paulo : « Noir, comme les autres » ;
           en rouge des contrats, Regular, du 30.10.2026 au 29.11.2026) */
        out.push({ t: p, f: st.f, sz: st.sz, c: st.c || C.N, w: largeur(p, st.f, st.sz), esp: /^ +$/.test(p) });
      });
    });
    return out;
  };
  /* mot plus large que sa colonne : coupures permises après un trait d'union intérieur (« prévus-|Honoraires »), comme le
     navigateur du moteur ; aucune autre coupure, aucun caractère ajouté. Réservé aux mots qui ne tiennent pas seuls sur une
     ligne : les retours à la ligne des mots qui tiennent ne changent pas */
  const partiesTrait = (k) => {
    if(k.rep || k.esp || k.page || k.nl || !/\S-\S/.test(k.t)) return null;
    const P = k.t.replace(/(\S-)(?=\S)/g, '$1\u0000').split('\u0000');
    return P.length > 1 ? P.map(t => Object.assign({}, k, { t, w: largeur(t, k.f, k.sz) })) : null;
  };
  const composer = (ms, st, maxW, opt) => {
    maxW = Math.max(4, maxW); const coupe = !(opt && opt.coupe === false);
    const L = [[]]; let w = 0, debut = true;
    const ferme = () => { const l = L[L.length - 1]; while(l.length && l[l.length - 1].esp){ w -= l.pop().w; } };
    const nouvelle = () => { ferme(); L.push([]); w = 0; };
    const J = [];
    jetons(ms, st).forEach(k => { const p = k.w > maxW + 0.01 ? partiesTrait(k) : null; if(p) p.forEach(x => J.push(x)); else J.push(k); });
    J.forEach(k0 => {
      let k = k0;
      if(k.nl){ nouvelle(); debut = true; return; }
      const l = L[L.length - 1];
      if(k.esp){ if(!l.length && !debut) return; l.push(k); w += k.w; return; }
      if(w + k.w <= maxW + 0.01){ l.push(k); w += k.w; debut = false; return; }
      if(l.some(x => !x.esp)) nouvelle(); else { l.length = 0; w = 0; }
      if(k.rep && k.w > maxW){
        /* mot d'un repère plus long que la colonne : libellé abrégé du dictionnaire s'il y en a un (« ‹ Mon. › »), puis corps
           réduit (6,5 pt au moins, comme les autres textes), puis, en dernier recours, mot tronqué proprement (« ‹ Désign… › »,
           signalé) — jamais coupé sur deux lignes, jamais remplacé par un texte qui ressemblerait à une donnée */
        if(k.court){ const t = '‹ ' + k.court + ' ›'; k = Object.assign({}, k, { t, w: largeur(t, k.f, k.sz) }); }
        let r = k;
        if(r.w > maxW){ const sz = Math.max(6.5, Math.floor(k.sz * maxW / k.w * 20) / 20); r = Object.assign({}, k, { sz, w: largeur(k.t, k.f, sz) }); }
        if(r.w > maxW + 0.01){
          const g = r.t.startsWith('‹ ') ? '‹ ' : '', d = r.t.endsWith(' ›') ? ' ›' : '';
          const lettres = Array.from(r.t.slice(g.length, r.t.length - d.length));
          while(lettres.length > 1 && largeur(g + lettres.join('') + '…' + d, r.f, r.sz) > maxW) lettres.pop();
          const t = g + lettres.join('') + '…' + d;
          /* essai silencieux (titre de colonne) : l'alerte n'est donnée que si cette composition est gardée (bandeTableau) */
          if(!(opt && opt.silence)) alerte('Mise en page : repère « ' + k.t + ' » tronqué en « ' + t + ' »');
          r = Object.assign({}, r, { t, w: largeur(t, r.f, r.sz), tronque: k.t });
          if(r.w > maxW + 0.5 && !(opt && opt.silence)) alerte('Mise en page : repère « ' + t + ' » plus large que sa colonne');
        }
        L[L.length - 1].push(r); w = r.w;
      } else if(k.w > maxW && !coupe){
        /* en-tête de tableau : un mot n'est jamais coupé (il dépasse plutôt de sa colonne) */
        L[L.length - 1].push(k); w = k.w;
        if(!(opt && opt.silence)) alerte('Mise en page : mot « ' + k.t + ' » plus large que sa colonne');
      } else if(k.w > maxW){
        /* mot plus long que la colonne : coupé à la lettre (dernier recours) */
        alerte('Mot coupé à la lettre : « ' + k.t + ' »');
        let mo = '';
        for(const ch of k.t){
          if(mo && largeur(mo + ch, k.f, k.sz) > maxW){ L[L.length - 1].push(Object.assign({}, k, { t: mo, w: largeur(mo, k.f, k.sz) })); nouvelle(); mo = ch; }
          else mo += ch;
        }
        const r = Object.assign({}, k, { t: mo, w: largeur(mo, k.f, k.sz) }); L[L.length - 1].push(r); w = r.w;
      } else { L[L.length - 1].push(k); w = k.w; }
      debut = false;
    });
    ferme();
    return L.map(l => ({ j: l, w: l.reduce((a, x) => a + x.w, 0) }));
  };
  /* composition d'une cellule étroite : si un mot du texte ne tient pas dans la colonne, corps réduit jusqu'à « min » pt
     (en-têtes de tableau, cellules de grille) plutôt que de couper le mot */
  const composerAjuste = (ms, st, maxW, min, opt) => {
    const large = jetons(ms, st).filter(k => !k.nl && !k.esp && !k.rep).reduce((a, k) => {
      const p = k.w > maxW + 0.01 ? partiesTrait(k) : null;
      return Math.max(a, p ? p.reduce((m, x) => Math.max(m, x.w), 0) : k.w); }, 0);
    if(large > maxW + 0.01 && st.sz > min){
      const sz = Math.max(min, Math.floor(st.sz * maxW / large * 20) / 20);
      st = Object.assign({}, st, { sz, lh: st.lh * sz / st.sz });
    }
    return { lignes: composer(ms, st, maxW, opt), st };
  };
  /* dessine une ligne composée entre x0 et x1 (alignement left | right | center) ; numéros de page remplis au dessin */
  const poser = (pg, ln, x0, x1, y, ha, info) => {
    const J = ln.j.map(k => k.page ? Object.assign({}, k, { t: String(k.page === 'n' ? info.n : info.tot), w: largeur(String(k.page === 'n' ? info.n : info.tot), k.f, k.sz) }) : k);
    const w = J.reduce((a, x) => a + x.w, 0);
    let x = ha === 'right' ? x1 - w : (ha === 'center' ? (x0 + x1 - w) / 2 : x0);
    let i = 0;
    while(i < J.length){
      const k = J[i]; let t = k.t, ww = k.w, j = i + 1;
      while(j < J.length && J[j].f === k.f && J[j].c === k.c && J[j].sz === k.sz){ t += J[j].t; ww += J[j].w; j++; }
      if(/\S/.test(t)) texte(pg, t, x, y, { police: k.f, taille: k.sz, couleur: k.c });
      x += ww; i = j;
    }
  };
  const filet = (pg, x0, y, x1) => ligne(pg, x0, y, x1, y);

  /* ── B5. Bandes → blocs { h, avant, garder (avec le suivant), dessiner(page, yHaut, info), tete, saut, yFixe } ── */
  const largeurs = (cols, W, k) => {
    /* svWidths du moteur : pw fixes (mm), colonnes isAE élargies au prorata ; trop large → réduction proportionnelle. k (≤ 1) : rapport de la zone utile à la
       largeur utile de la page du modèle — les colonnes fixes sont réduites dans la même proportion, les colonnes isAE gardent leur part (29.11.2026 : zone de
       x 125.72 à la barre du numéro de page, plus étroite que la page des modèles de l'ancien logiciel) */
    k = k > 0 && k < 1 ? k : 1;
    /* colonnes étroites (15 mm et moins : monnaie, unité, n°) gardées à leur largeur — leur contenu ne passerait plus */
    const pw = c => { const v = Math.max(0, +c.pw || 0); return v * MM * (v > 15 ? k : 1); };
    const fix = cols.filter(c => !c.isAE).reduce((a, c) => a + pw(c), 0);
    const ae = cols.filter(c => c.isAE), aeS = ae.reduce((a, c) => a + pw(c), 0), rest = W - fix;
    if(ae.length && rest > 0) return cols.map(c => c.isAE ? (aeS ? rest * pw(c) / aeS : rest / ae.length) : pw(c));
    const tot = fix + aeS;
    if(tot > W && tot > 0) return cols.map(c => pw(c) * W / tot);
    return cols.map(pw);
  };
  const cumul = (x0, ws) => { const xs = []; let a = x0; ws.forEach(w => { xs.push(a); a += w; }); return xs; };
  const NUMERO = /^(\d+(?:\.\d+)*\.?)[ \t]+(?=\S)/;

  /* GridBand : grille libellé / valeur, titres, signatures */
  const bandeGrille = (b, G) => {
    let cols = tab(b.cols).filter(Boolean); if(!cols.length) return;
    const rows = tab(b.rows).filter(Boolean).slice().sort(so);
    /* cellules en surnombre (données au-delà des colonnes : reliquats de colonnes supprimées, « Text », « - »…) : le moteur
       (svDpBands) les imprime dans des colonnes sans largeur propre, qui se partagent la place laissée par les colonnes déclarées
       (tableau à mise en page fixe). Elles ne sont donc visibles que si aucune colonne n'est extensible (isAE) et que les colonnes
       laissent de la place dans la largeur de la page du modèle : imprimées alors comme des colonnes de cette largeur (texte
       identique), sinon ignorées (largeur nulle dans le moteur) */
    const nSur = rows.reduce((m, r) => Math.max(m, tab(r.data).length), 0) - cols.length;
    if(nSur > 0 && !cols.some(c => c.isAE)){
      const reste = G.Wmod - (+b.ml || 0) - cols.reduce((a, c) => a + (+c.pw || 0), 0);
      if(reste > 0.01) cols = cols.concat(Array.from({ length: nSur }, () => ({ pw: reste / nSur })));
    }
    const ml = retraitDe(b.ml, G), x0 = G.Z.x0 + ml, W = G.Z.x1 - x0;
    let ws = largeurs(cols, W, G.k);
    const sts = cols.map(c => styleDe(c.textFont));
    const niv = sts[0].niv || '';
    const titre = niv === 'chapitre' || niv === 'sous';
    const bd = bordure(b.rs);
    const pd = b.p || {}, pT = mmPt(pd.t), pB = mmPt(pd.b), pL = mmPt(pd.l), pR = mmPt(pd.r);
    const rsp = mmPt(b.rowSpace);
    const liste = cols.length >= 2 && (+cols[0].pw || 0) <= 5 && !cols[0].isAE;
    const n = cols.length, HZ = G.Z.haut - G.Z.bas;
    /* grille libellé / valeur (29.11.2026) : libellés à x 125.72, valeurs à la 3e colonne du pied (x 222.98), comme les rubriques des pages de garde et des bons ;
       numéro de chapitre dans la marge (x 85.04, trait vertical à 121.89), titre à x 125.72 */
    const enMarge = ml === 0 && G.Z.x0 === SYS.grille.xt;
    if(enMarge && !titre && n >= 2 && ETIQ.has(String(cols[0].textFont || '')) && !cols[0].isAE){
      const wl = SYS.grille.xv - x0, reste = ws.slice(1).reduce((a, x) => a + x, 0), dispo = W - wl;
      ws = [wl].concat(ws.slice(1).map(x => reste > dispo && reste > 0 ? x * dispo / reste : x));
    }
    const xs = cumul(x0, ws), Wt = ws.reduce((a, x) => a + x, 0), xN = enMarge ? SYS.grille.xn : x0;
    rows.forEach((r, ri) => {
      let numero = null;
      const cells = cols.map((c, j) => {
        const st = sts[j], d = tab(r.data)[j];
        let ms = morceauxTexte(d, G.env);
        /* colonne sans largeur (pw nul, non extensible) : cellule rognée, donc invisible, dans le moteur — pas imprimée */
        if(ws[j] < 0.5 && !estVide(ms)){ alerte('Grille « ' + (b.name || '') + ' » : texte d’une colonne sans largeur non imprimé'); ms = []; }
        if(j === 0 && titre && ms.length && !ms[0].rep && !ms[0].page && ws[0] > 120){
          const m = NUMERO.exec(ms[0].t);
          if(m){ numero = m[1]; ms = ms.slice(); ms[0] = { t: ms[0].t.slice(m[0].length) }; }
        }
        const gL = j > 0 ? SYS.gout : 0, gR = j < n - 1 ? SYS.gout : 0;
        let cx0 = xs[j] + gL + pL, cx1 = xs[j] + ws[j] - gR - pR;
        if(j === 0 && numero != null && !enMarge) cx0 = xs[0] + SYS.chap.texte;
        const vide = estVide(ms);
        const cp = vide ? { lignes: [], st } : composerAjuste(ms, st, cx1 - cx0, 6.5);
        /* liste à puces (1re colonne ≤ 5 mm) : la puce s'aligne sur la première ligne */
        const va = liste && j === 0 ? 'top' : (c.va || 'top');
        return { st: cp.st, c, cx0, cx1, lignes: cp.lignes, vide, bd: bordure(d && d.rS), ha: c.ha || 'left', va };
      });
      const lh = Math.max.apply(null, cells.map(c => c.st.lh));
      const pas = titre ? SYS.module : (liste ? lh + rsp : Math.max(SYS.module, lh + rsp));
      const ext = Math.max.apply(null, cells.map(c => c.vide ? 0 : (c.lignes.length - 1) * c.st.lh));
      const vide = cells.every(c => c.vide) && !cells.some(c => c.bd.t || c.bd.b);
      const h = vide ? pas / 2 : pas + ext + pT + pB;
      const premier = ri === 0, dernier = ri === rows.length - 1;
      /* filets du haut (première tranche) et du bas (dernière tranche) de la ligne */
      const filetsHaut = (pg, y) => {
        cells.forEach((c, j) => { if(c.bd.t) filet(pg, xs[j], y, xs[j] + ws[j]); });
        if(bd.t && premier) filet(pg, x0, y, x0 + Wt);
      };
      const filetsBas = (pg, bas) => {
        cells.forEach((c, j) => { if(c.bd.b) filet(pg, xs[j], bas, xs[j] + ws[j]); });
        if((bd.b && dernier) || numero != null) filet(pg, numero != null ? xN : x0, bas, x0 + Wt);
      };
      if(h <= HZ){
        /* espaceur : ligne vide qui ne dessine rien (ni texte ni filet) */
        const espace = vide && numero == null && !(bd.b && dernier) && !(bd.t && premier);
        G.out.push({ h, avant: premier ? mmPt(b.mt) : 0, garder: titre, titre, espace,
          dessiner: (pg, y, info) => {
            const bas = y - h;
            /* numéro de chapitre d'abord (ordre de lecture du texte extrait : « 1.1 Description du projet ») */
            if(numero != null){
              const c0 = cells[0], d0 = SYS.module - SYS.chap.base;
              let b0 = y - pT - d0;
              if(c0.va === 'bottom') b0 = bas + pB + SYS.chap.base + (c0.lignes.length - 1) * c0.st.lh;
              poser(pg, composer([{ t: numero }], c0.st, SYS.chap.trait)[0], xN, xN + SYS.chap.trait, b0, 'left', info);
              ligne(pg, xN + SYS.chap.trait, bas + 0.25, xN + SYS.chap.trait, y);
            }
            cells.forEach(c => {
              if(!c.vide){
                /* première ligne de base commune à toutes les cellules de la rangée (interligne le plus grand : une cellule en
                   7,5 pt à côté d'une cellule en 8 pt reste sur la même ligne de base) */
                const d0 = titre ? SYS.module - SYS.chap.base : dBase(pas, lh);
                const nl = c.lignes.length, hc = (nl - 1) * c.st.lh;
                let b0 = y - pT - d0;                                         /* haut */
                if(c.va === 'bottom') b0 = bas + pB + (pas - d0) + hc;
                else if(c.va === 'middle') b0 = (y - pT - d0 + bas + pB + (pas - d0) + hc) / 2;
                c.lignes.forEach((ln, i) => poser(pg, ln, c.cx0, c.cx1, b0 - i * c.st.lh, c.ha, info));
              }
            });
            filetsBas(pg, bas); filetsHaut(pg, y);
          } });
        return;
      }
      /* ligne plus haute qu'une page (texte très long dans une cellule) : découpée en tranches d'une ligne, cellules alignées en
         haut, pour continuer sur la page suivante — rien n'est jamais dessiné sous la zone utile */
      const nl = Math.max.apply(null, cells.map(c => c.lignes.length)), marge = (pas - lh) / 2;
      for(let i = 0; i < nl; i++){
        const hi = lh + (i === 0 ? pT + marge : 0) + (i === nl - 1 ? marge + pB : 0);
        G.out.push({ h: hi, avant: i === 0 && premier ? mmPt(b.mt) : 0, garder: i === 0 || i === nl - 2, titre: titre && i === 0,
          dessiner: (pg, y, info) => {
            const b0 = y - (i === 0 ? pT + marge : 0) - 0.7785 * lh, bas = y - hi;
            if(numero != null){
              if(i === 0) poser(pg, composer([{ t: numero }], cells[0].st, SYS.chap.trait)[0], xN, xN + SYS.chap.trait, b0, 'left', info);
              ligne(pg, xN + SYS.chap.trait, bas + (i === nl - 1 ? 0.25 : 0), xN + SYS.chap.trait, y);
            }
            cells.forEach(c => { const ln = c.lignes[i]; if(ln) poser(pg, ln, c.cx0, c.cx1, b0, c.ha, info); });
            if(i === nl - 1) filetsBas(pg, bas);
            if(i === 0) filetsHaut(pg, y);
          } });
      }
    });
  };

  /* TableBand — tableau « Bleu nuit » (29.11.2026, comme les autres documents de l'app : devis général, listes du contrôle des coûts, heures) : titres des
     colonnes en blanc sur une bande bleu nuit (customH si isHC et non vide, sinon le nom de la colonne, comme svDpTable du moteur : « Monnaie », « Type », « % » ;
     passés à la ligne au besoin, corps réduit jusqu'à 6 pt pour un mot trop long), rangées de 15 pt en Light 8, filet gris 0,5 pt sous chaque rangée, total sur une
     bande bleu nuit (Bold blanc). Textes à l'aplomb de la 2e colonne du pied (x 125.72) ; bandes et filets 2 pt plus à gauche ; nombres à 2 pt du bord droit (barre
     du numéro de page) ; 1re colonne « N° », « CFC »… dans la marge (x 85.04), comme le devis général. Document type sans données : 3 lignes vides et les rangées
     « Total… » des propriétés du tableau (tableProperties) */
  const NUM_COL = /^(?:n°|no\.?|nr\.?|num(?:éro)?|cfc|n° cfc|pos\.?|position)$/i;
  const bandeTableau = (b, G) => {
    /* exemplaire avec données (B7) : colonnes et lignes préparées par l'app (svDpCols du moteur : colonnes variables comprises) */
    const J = G.env.job, D = J && J.T ? J.T[b._sgk] : null;
    const set = tab(b.tableSettings)[0]; if(!set) return;
    const cols = D ? tab(D.cols) : tab(set.columns).filter(c => c && !c.isH).slice().sort(so); if(!cols.length) return;
    const T = SYS.nuit, GR = SYS.grille, n = cols.length;
    const titreDe = c => D ? String(c.titre == null ? '' : c.titre) : String(c.isHC && c.customH != null && c.customH !== '' ? c.customH : (c.name || ''));
    const ml = retraitDe(b.ml, G);
    const marge = ml === 0 && n >= 3 && G.Z.x0 === GR.xt && NUM_COL.test(prep(titreDe(cols[0])).trim());
    const x0 = marge ? GR.xn : G.Z.x0 + ml, xR = G.Z.x1;
    const fixe = j => marge && j === 0;
    let ws = marge ? [GR.xt - GR.xn].concat(largeurs(cols.slice(1), xR - GR.xt, G.k)) : largeurs(cols, xR - x0, G.k);
    /* exemplaire avec données (B7) : chaque colonne reçoit au moins la largeur de son plus long mot (titre compris), prise sur les colonnes qui ont de la place —
       aucune donnée ne déborde sur sa voisine ; sans manque, les largeurs du modèle restent telles quelles */
    if(D){
      const mot = (t, f, sz) => String(t == null ? '' : t).split(/\s+/).reduce((m, x) => x ? Math.max(m, largeur(prep(x), f, sz)) : m, 0);
      const min = cols.map((c, j) => Math.max(mot(titreDe(c), F.regular, T.tete),
        tab(D.rows).reduce((m, r) => r && !r.fuse ? Math.max(m, mot(tab(r.c)[j], r.st === 'tt' || r.gras ? F.bold : F.light, T.taille)) : m, 0)) + (j > 0 ? 4 : 2));
      const manque = ws.reduce((a, w, j) => a + (fixe(j) ? 0 : Math.max(0, min[j] - w)), 0);
      const reste = ws.reduce((a, w, j) => a + (fixe(j) ? 0 : Math.max(0, w - min[j])), 0);
      if(manque > 0.01 && reste > 0.01){ const k = Math.min(1, manque / reste), q = Math.min(1, reste / manque);
        ws = ws.map((w, j) => fixe(j) ? w : (w < min[j] ? w + (min[j] - w) * q : w - (w - min[j]) * k)); }
    }
    const xs = cumul(x0, ws), Wt = ws.reduce((a, x) => a + x, 0), XB = x0 - 2, WB = Wt + 2;
    /* texte d'une cellule : à gauche à l'aplomb de la colonne (2 pt plus loin après la 1re), à droite 2 pt avant le bord de la colonne */
    const bornes = (j) => [xs[j] + (j > 0 ? 2 : 0), xs[j] + ws[j] - 2];
    let tete = null;
    if(D ? D.tete : set.isHV !== false){
      const stT = { f: F.regular, sz: T.tete, lh: T.lhT, c: C.B, cRep: REP_CLAIR };
      const cells = cols.map((c, j) => {
        let ms;
        if(!D && c.type === 'flexColumn'){ const nm = String(c.name || ''); ms = [{ t: '‹ ' + (SG_DS_CHAMPS.colonnes[nm] || nm || 'Colonnes variables') + ' ›', rep: true }]; }
        else ms = morceauxTexte({ ts: [{ class: 'TextString', text: titreDe(c) }] });
        const [a, z] = bornes(j), ha = c.ha || 'left';
        if(estVide(ms)) return { lignes: [], a, z, ha };
        /* passé à la ligne, puis corps réduit jusqu'à 6 pt ; un mot plus large que sa colonne même à 6 pt : titre sur une ligne, au corps normal, placé
           « en escalier » (ci-dessous) — jamais coupé ; plus large que tout le tableau : coupé à la lettre (dernier recours, signalé) */
        let cp = composerAjuste(ms, stT, z - a, 6, { coupe: false, silence: true });
        let deb = cp.lignes.some(l => l.w > z - a + 0.5);
        if(deb) cp = { lignes: composer(ms, stT, 1e6), st: stT };
        if(deb && cp.lignes[0].w > Wt - 4){ cp = composerAjuste(ms, stT, z - a, 6); deb = false; }
        else if(!deb) cp.lignes.forEach(l => l.j.forEach(k => { if(k.tronque) alerte('Mise en page : repère « ' + k.tronque + ' » tronqué en « ' + k.t + ' »'); }));
        return { lignes: cp.lignes, a, z, ha, deb };
      });
      /* niveaux des lignes de la bande (0 = ligne du bas) : titres alignés en bas ; titre plus large que sa colonne posé sur le premier niveau où il ne touche
         aucun autre titre (3 pt d'écart), dans la largeur de la bande — rien ne se superpose, aucun mot n'est coupé */
      const occ = [], etendue = (c, ln) => c.ha === 'right' ? [c.z - ln.w, c.z] : (c.ha === 'center' ? [(c.a + c.z - ln.w) / 2, (c.a + c.z + ln.w) / 2] : [c.a, c.a + ln.w]);
      const libre = (k, e) => !(occ[k] || []).some(q => e[0] < q[1] + 3 && e[1] > q[0] - 3);
      const prendre = (k, e) => { (occ[k] = occ[k] || []).push(e); };
      cells.forEach(c => { if(c.deb) return; const k = c.lignes.length; c.niv = c.lignes.map((ln, i) => { prendre(k - 1 - i, etendue(c, ln)); return k - 1 - i; }); });
      const tg = x0, tdr = x0 + Wt - 2;
      cells.forEach(c => { if(!c.deb) return;
        const e0 = etendue(c, c.lignes[0]), dx = e0[0] < tg ? tg - e0[0] : (e0[1] > tdr ? tdr - e0[1] : 0); c.a += dx; c.z += dx;
        const e = etendue(c, c.lignes[0]); let k = 0; while(!libre(k, e)) k++; prendre(k, e); c.niv = [k]; });
      const nmax = cells.reduce((m, c) => Math.max(m, (c.niv || []).reduce((a, x) => Math.max(a, x), 0)), 0), h = T.bande + nmax * T.lhT;
      tete = { h, avant: mmPt(b.mt), garder: true, entete: true,
        dessiner: (pg, y, info) => {
          const bas = y - h; aplat(pg, XB, bas, WB, h, NUIT);
          cells.forEach(c => c.lignes.forEach((ln, i) => poser(pg, ln, c.a, c.z, bas + T.baseT + c.niv[i] * T.lhT, c.ha, info)));
        } };
      G.out.push(tete);
    }
    /* exemplaire avec données (B7) : une rangée par ligne du moteur ; emphase (Bold) selon le style de rangée du modèle (rowstyleset) ; total (« tt ») sur la bande
       bleu nuit ; « space » = demi-rangée vide ; « fuse » = une cellule sur toute la largeur ; un texte trop long déborde sur les cellules vides qui le suivent, sinon
       passe à la ligne. Ni lignes vides ni rangées « Total… » des propriétés : le moteur donne ses propres totaux */
    if(J){
      const L = D ? tab(D.rows).filter(Boolean) : [];
      const stL = { f: F.light, sz: T.taille, lh: T.lh }, stB = Object.assign({}, stL, { f: F.bold }), stT = Object.assign({}, stB, { c: C.B });
      L.forEach((r, ri) => {
        const avant = (!tete && ri === 0) ? mmPt(b.mt) : 0;
        if(r.st === 'space'){ G.out.push({ h: T.pas / 2, avant, tete, espace: true, dessiner: () => {} }); return; }
        const total = r.st === 'tt', st = total ? stT : (r.gras ? stB : stL), V = tab(r.c);
        /* un mot n'est jamais coupé à la lettre (« 38 », « FF10'584.24 » dans une colonne étroite) : corps réduit jusqu'à 6,5 pt dans sa colonne, puis les
           marges de la colonne, et en dernier recours il dépasse de sa colonne du côté de son alignement */
        const cellule = (t, a, z, A, Z) => {
          const ms = [{ t }], tient = (Lg, w) => Lg.every(l => l.w <= w + 0.01), op = { coupe: false, silence: true };
          let lg = composer(ms, st, z - a, op);
          if(tient(lg, z - a)) return { lignes: lg, st, a, z };
          let cp = composerAjuste(ms, st, z - a, 6.5, op);
          if(tient(cp.lignes, z - a)) return { lignes: cp.lignes, st: cp.st, a, z };
          lg = composer(ms, st, Z - A, op);
          if(tient(lg, Z - A)) return { lignes: lg, st, a: A, z: Z };
          cp = composerAjuste(ms, st, Z - A, 6.5, op);
          return { lignes: cp.lignes, st: cp.st, a: A, z: Z };
        };
        const cs = r.fuse ? [{ t: prep(V[0] == null ? '' : V[0]), j: 0, ha: 'left', fuse: true }] : cols.map((c, j) => ({ t: prep(V[j] == null ? '' : V[j]), j, ha: c.ha || 'left' }));
        cs.forEach(c => { c.vide = !/\S/.test(c.t); });
        cs.forEach((c, i) => {
          if(c.vide){ c.lignes = []; return; }
          if(c.fuse){ Object.assign(c, cellule(c.t, xs[0], x0 + Wt - 2, xs[0], x0 + Wt - 2)); return; }
          const j = c.j, [a, z0] = bornes(j);
          let z = z0, k = j + 1;
          if(c.ha === 'left' && largeur(c.t, st.f, st.sz) > z0 - a + 0.01){ while(k < n && cs[k] && cs[k].vide) k++; if(k > j + 1) z = xs[k - 1] + ws[k - 1] - 2; }
          Object.assign(c, cellule(c.t, a, z, xs[j] + (j > 0 ? 0.75 : 0), z > z0 ? z : xs[j] + ws[j] - 0.75));
        });
        const nl = cs.reduce((m, c) => Math.max(m, c.lignes.length), 1), lhR = cs.reduce((m, c) => Math.max(m, c.st ? c.st.lh : 0), st.lh), h = T.pas + (nl - 1) * lhR;
        const suiv = L[ri + 1], garder = /^(th|ch|l[1-4])$/.test(r.st || '') || !!(suiv && suiv.st === 'tt');
        const filetSous = !total && !!suiv && suiv.st !== 'tt' && suiv.st !== 'space';
        G.out.push({ h, avant, tete, garder,
          dessiner: (pg, y, info) => {
            const bas = y - h, b0 = y - (T.pas - T.base);
            if(total) aplat(pg, XB, bas, WB, h, NUIT);
            cs.forEach(c => c.lignes.forEach((ln, i) => poser(pg, ln, c.a, c.z, b0 - i * (c.st ? c.st.lh : st.lh), c.ha, info)));
            if(filetSous) aplat(pg, XB, bas - 0.25, WB, 0.5, FILN);
          } });
      });
      return;
    }
    for(let i = 0; i < SYS.lignesVides; i++){
      G.out.push({ h: T.pas, avant: (!tete && i === 0) ? mmPt(b.mt) : 0, tete,
        dessiner: (pg, y) => aplat(pg, XB, y - T.pas - 0.25, WB, 0.5, FILN) });
    }
    /* rangées de total : libellés « Total… » des propriétés du tableau (tableProperties), sur la bande bleu nuit */
    const tot = tab(b.tableProperties).filter(Boolean).slice().sort((p, q) => (+p.k || 0) - (+q.k || 0))
      .map(p => prep(p.v)).filter(v => /^tota(l|ux)\b/i.test(v));
    const stTot = { f: F.bold, sz: T.taille, lh: T.lh, c: C.B };
    tot.forEach((lib, i) => {
      const ln = composer([{ t: lib }], stTot, Wt - 4)[0];
      G.out.push({ h: T.pas, avant: i === 0 ? T.pas / 2 : 2, tete,
        dessiner: (pg, y, info) => {
          aplat(pg, XB, y - T.pas, WB, T.pas, NUIT);
          poser(pg, ln, xs[0], x0 + Wt - 2, y - T.pas + T.base, 'left', info);
        } });
    });
  };

  /* WrappingTextBand / TextBand : paragraphes (sauts de ligne conservés), filet de la bordure d'origine, titres de section */
  const bandeTexte = (b, G, t, ecart) => {
    const col = b.col || {}, st = styleDe(col.textFont), ha = col.ha || 'left';
    const ml = retraitDe(b.ml, G), x0 = G.Z.x0 + ml, x1 = G.Z.x1, W = x1 - x0;
    const bd = bordure(b.rs);
    /* marges intérieures du modèle réduites dans la proportion de la page (G.k) ; la marge de droite ne laisse jamais moins que la largeur voulue par le modèle
       (29.11.2026 : arrêté de compte, texte de 65 mm décalé de 25 mm) */
    const pd = b.p || {}, kp = G.k || 1, pL = mmPt(pd.l) * kp, pT = mmPt(pd.t), pB = mmPt(pd.b);
    const wVoulue = Math.max(0, ((G.Wmod || 0) - (+b.ml || 0) - (+pd.l || 0) - (+pd.r || 0)) * MM * kp), pR = wVoulue > 0 ? Math.max(0, Math.min(mmPt(pd.r) * kp, W - pL - wVoulue)) : mmPt(pd.r) * kp;
    const ms = morceauxTexte(t, G.env);
    const avant0 = mmPt(b.mt);
    if(estVide(ms)){
      if(bd.b || bd.t) G.out.push({ h: 1, avant: avant0, filet: true, dessiner: (pg, y) => filet(pg, x0, y - 1, x1) });
      else if(avant0 > 0) G.out.push({ h: 0, avant: avant0, espace: true, dessiner: () => {} });
      return;
    }
    const P = paragraphes(ms).map(p => estVide(p) ? [] : composer(p, st, W - pL - pR));
    const titre = (bd.b || bd.t) && (st.niv === 'sous' || st.niv === 'chapitre' || st.niv === 'grand') && P.length === 1 && P[0].length <= 2;
    if(titre){
      /* titre de section (sous-titre, grand) : ligne de module, filet au bas (et en haut si demandé), gardé avec la suite ;
         « grand » (largeBold) = titre de chapitre : Bold 8 capitales */
      const L = st.niv === 'grand' ? composer(paragraphes(ms)[0], Object.assign({}, st, { maj: true }), W - pL - pR) : P[0], h = SYS.module + (L.length - 1) * st.lh + pT + pB;
      G.out.push({ h, avant: avant0, garder: true, titre: true,
        dessiner: (pg, y, info) => {
          const b0 = y - pT - (SYS.module - SYS.base);
          L.forEach((ln, i) => poser(pg, ln, x0 + pL, x1 - pR, b0 - i * st.lh, ha, info));
          if(bd.b) filet(pg, x0, y - h, x1);
          if(bd.t) filet(pg, x0, y, x1);
        } });
      return;
    }
    const d0 = 0.7785 * st.lh;
    const blocs = [];
    P.forEach((L, i) => {
      const lignes = L.length ? L : [null];
      lignes.forEach((ln, k) => {
        blocs.push({ h: st.lh, avant: (i === 0 && k === 0) ? avant0 + pT : (k === 0 ? ecart : 0),
          garder: lignes.length > 1 && (k === 0 || k === lignes.length - 2),
          dessiner: (pg, y, info) => { if(ln) poser(pg, ln, x0 + pL, x1 - pR, y - d0, ha, info); } });
      });
    });
    if(bd.t){ const b0 = blocs[0], d = b0.dessiner; b0.dessiner = (pg, y, info) => { filet(pg, x0, y + 2.6, x1); d(pg, y, info); }; }
    if(bd.b || pB){
      const bl = blocs[blocs.length - 1], d = bl.dessiner, hx = d0 + SYS.base + pB;
      bl.h = Math.max(bl.h, hx);
      bl.dessiner = (pg, y, info) => { d(pg, y, info); if(bd.b) filet(pg, x0, y - hx, x1); };
    }
    blocs.forEach(x => G.out.push(x));
  };

  /* bloc destinataire (adresse décalée, ou adresse de 30 mm de haut) : comme la facture, x 368.6, 7.5 pt, pas 14, petits traits */
  const bandeDestinataire = (b, G, t) => {
    const D = SYS.dest, x = G.Z.x1 - D.dx;
    const ms = morceauxTexte(t, G.env);
    if(estVide(ms)) return;
    const P = paragraphes(ms);
    const lignes = [];
    /* largeur : celle de la facture, mais jamais jusque dans la colonne du logo (agent 4 : un bloc long ou placé bas sur la page
       recouvrait le logo) ; sans effet sur les documents types, dont les lignes d'adresse font moins de 120 pt */
    const logoX = G.ori === 'paysage' ? PAP.format.paysage.w - PAP.logo.paysage.dx : PAP.logo.portrait.x;
    const larg = Math.min(D.largeur, logoX - 2 - x);
    P.forEach((p, i) => {
      const st = { f: i === 0 && !p.some(m => m.rep) ? F.bold : F.light, sz: D.taille, lh: D.pas, maj: true };
      (estVide(p) ? [null] : composer(p, st, larg)).forEach(ln => lignes.push(ln));
    });
    const nl = Math.max(lignes.length, D.lignesMin);
    const h = (D.haut - D.base1) + (nl - 1) * D.pas + D.traitDy;
    /* adresse plus haute que la zone utile (texte anormalement long) : composée comme un texte courant, qui passe d'une page à l'autre */
    if(h > G.Z.haut - G.Z.bas){ bandeTexte(b, G, t, 0); return; }
    G.out.push({ h, avant: mmPt(b.mt), yFixe: G.ori === 'portrait' ? D.haut : null,
      dessiner: (pg, y, info) => {
        const b0 = y - (D.haut - D.base1);
        lignes.forEach((ln, i) => {
          if(ln) poser(pg, ln, x, x + D.largeur, b0 - i * D.pas, 'left', info);
          if(i < lignes.length - 1 && ln && lignes[i + 1]) ligne(pg, x, b0 - i * D.pas - D.traitDy, x + D.trait, b0 - i * D.pas - D.traitDy);
        });
      } });
  };

  /* image (signature de l'utilisateur) : place réservée et repère, jamais l'image d'un autre bureau */
  const bandeImage = (b, G) => {
    const c = b.c || {}, f = String(c.f || ''), n = f.slice(f.lastIndexOf('|') + 1) || 'appUserSignature';
    const col = b.col || {}, st = styleDe(col.textFont);
    const ml = retraitDe(b.ml, G), x0 = G.Z.x0 + ml, x1 = G.Z.x1;
    /* exemplaire avec données (B7) : signature enregistrée dessinée dans sa place de 10 mm, sinon place laissée libre (signature à
       la main) ; images fixes des anciens modèles (logos, fonds : c.n) jamais imprimées */
    if(G.env.job){
      const im = !c.n && G.env.job.img ? G.env.job.img[n] : null;
      /* image d'un document de l'app (bloc 31 : cartes, plans) : hauteur donnée par la bande (b.h, mm) ; signature : 10 mm */
      const hB = +b.h > 0 ? Math.min(mmPt(b.h), G.Z.haut - G.Z.bas) : SYS.signature;
      G.out.push({ h: hB, avant: mmPt(b.mt),
        dessiner: (pg, y) => { if(!im) return;
          const k = Math.min(hB / im.height, (x1 - x0) / im.width), w = im.width * k, hh = im.height * k;
          const x = col.ha === 'right' ? x1 - w : (col.ha === 'center' ? (x0 + x1 - w) / 2 : x0);
          pg.drawImage(im, { x, y: y - hh, width: w, height: hh }); } });
      return;
    }
    const ln = composer([{ t: '‹ ' + libelleChamp(n, 'standard') + ' ›', rep: true }], st, x1 - x0)[0];
    G.out.push({ h: SYS.signature, avant: mmPt(b.mt),
      dessiner: (pg, y, info) => poser(pg, ln, x0, x1, y - SYS.signature / 2 - st.sz * 0.35, col.ha || 'left', info) });
  };

  const estAdresse = (b) => {
    if(b.class !== 'TextBand' || !b.c || b.c.class === 'Image') return false;
    if((+b.ml || 0) >= 80) return true;
    const ts = tab(b.c.ts).filter(x => x && !(x.class === 'TextString' && !/\S/.test(x.text || '')));
    return (+b.h || 0) >= 30 && ts.length === 1 && ts[0].class === 'TextField' && /^contact(Owner)?AndAddress$|^contactAddress$|^contactOwnerAndAddress$/.test(ts[0].s || '');
  };

  /* largeur utile (mm) de la page du modèle pour une section, comme le moteur (svDpPage) : gabarit de la section, sinon
     « A4 Portrait » du document, sinon A4 portrait à marges de 25 et 15 mm (170 mm) — sert à la règle des cellules en surnombre */
  const largeurModele = (s) => {
    const pts = tab(rep && rep.pageTemplates).filter(Boolean);
    const t = (s && s.pageTemplateId != null ? pts.find(p => p.id === s.pageTemplateId) : null) || pts.find(p => p.id === 'A4 Portrait');
    const pg = (t && t.page) || { w: 210, l: 25, r: 15 };
    return (+pg.w || 210) - (+pg.l || 0) - (+pg.r || 0);
  };
  const blocsSection = (s, ori, J, sauf) => {
    /* zone des bandes : de la 2e colonne du pied (x 125.72) à la barre du numéro de page (largeur − 84.6), portrait et paysage (29.11.2026) */
    const Z = Object.assign({}, zoneDe(ori), { x0: SYS.grille.xt, x1: PAP.format[ori].w - SYS.grille.dxd }); Z.l = Z.x1 - Z.x0;
    const BS = tab(s.bands).filter(b => b && !b.isH && !(sauf && sauf.has(b))).slice().sort(so);
    const mls = BS.filter(b => !(b.class === 'TextBand' && estAdresse(b)) && b.class !== 'PageBreakBand').map(b => +b.ml || 0).filter(v => v < 80);
    const Wmod = largeurModele(s), G = { Z, ori, env: J ? { section: s, job: J } : { section: s }, out: [], Wmod, mlMin: mls.length ? Math.min.apply(null, mls) : 0,
      k: Math.min(1, Z.l / Math.max(1, Wmod * MM)) };
    BS.forEach(b => {
      try{
        if(b.class === 'GridBand') bandeGrille(b, G);
        else if(b.class === 'TableBand') bandeTableau(b, G);
        else if(b.class === 'WrappingTextBand') bandeTexte(b, G, b.text || b.c, Math.min(mmPt(b.rowSpace), SYS.ecartMax));
        else if(b.class === 'TextBand'){
          if(b.c && b.c.class === 'Image') bandeImage(b, G);
          else if(estAdresse(b)) bandeDestinataire(b, G, b.c);
          else bandeTexte(b, G, b.c, 0);
        }
        else if(b.class === 'LineBand'){
          const x0 = G.Z.x0 + retraitDe(b.ml, G), x1 = G.Z.x1;
          G.out.push({ h: 1, avant: mmPt(b.mt), filet: true, dessiner: (pg, y) => filet(pg, x0, y - 0.5, x1) });
        }
        else if(b.class === 'PageBreakBand') G.out.push({ saut: true });
        else alerte('Bande inconnue : ' + b.class + ' (' + (b.name || '') + ')');
      }catch(e){ alerte('Bande « ' + (b.name || b.class) + ' » : ' + (e && e.message || e)); }
    });
    return G.out;
  };

  /* ── B6. Pagination : sections (chacune sur une nouvelle page, dans son format), sauts de page, en-têtes répétés ── */
  /* orientation d'une section : son gabarit de page (largeur > hauteur → paysage) ; gabarit introuvable : d'après son nom
     (« A4 Landscape 2 », « A4 Paysage … »), sinon portrait */
  const orienter = (s) => {
    const pts = tab(rep && rep.pageTemplates).filter(Boolean);
    const t = pts.find(p => s && p.id === s.pageTemplateId);
    if(t && t.page) return +t.page.w > +t.page.h ? 'paysage' : 'portrait';
    const nom = String((s && s.pageTemplateId) || '') + ' ' + String((s && s.pageTemplateName) || '');
    if(/landscape|paysage|quer/i.test(nom)) return 'paysage';
    /* gabarit absent : page par défaut A4 portrait (comme svDpPage) */
    return 'portrait';
  };
  const paginer = (sections) => {
    const pages = []; let P = null, Z = null, y = 0;
    let sec = 0, saut = false;
    const ouvrir = (ori) => { Z = zoneDe(ori); P = { ori, items: [], tetes: new Set(), sec }; pages.push(P); y = Z.haut; saut = false; };
    /* une page « pleine » a au moins un bloc qui dessine (les espaceurs — marge d'une bande vide — ne comptent pas) */
    const plein = () => P.items.some(it => !it.b.espace);
    sections.forEach((S, si) => {
      sec = si; ouvrir(S.ori);
      const B = S.blocs, HZ = Z.haut - Z.bas;
      for(let i = 0; i < B.length; i++){
        const b = B[i];
        /* saut de page (PageBreakBand) : la page suivante n'est ouverte qu'avec le bloc suivant — jamais de page vide après un
           saut placé en fin de section, ni pour deux sauts consécutifs */
        if(b.saut){ if(plein()) saut = true; continue; }
        if(saut) ouvrir(S.ori);
        const vide = !plein();
        /* espaceur en haut de page : supprimé, comme l'espace avant d'une bande */
        if(b.espace && vide) continue;
        let avant = vide ? 0 : b.avant;
        /* chaîne « garder avec le suivant » (titres, en-têtes de tableau, premières et avant-dernières lignes) ; un espaceur
           (ligne vide) entre un titre et la suite ne rompt pas la chaîne */
        let besoin = avant + b.h;
        for(let j = i; B[j] && (B[j].garder || (j > i && B[j].espace)) && B[j + 1] && !B[j + 1].saut && besoin <= HZ; j++) besoin += B[j + 1].avant + B[j + 1].h;
        /* en-tête de tableau à répéter en haut de page (le nom « rep » désigne le modèle dans toute la fonction) */
        const tete = b.tete && !P.tetes.has(b.tete) ? b.tete : null;
        if(tete) besoin += tete.h;
        if(b.filet && !vide && y - besoin < Z.bas - 0.01){
          /* filet seul (LineBand, bordure d'un texte vide) : jamais seul en haut d'une page — l'espace avant est réduit, et il
             peut descendre jusqu'à la limite basse absolue (basMin, au-dessus du pied) */
          const bm = PAP.zone[S.ori].basMin;
          if(y - b.h >= bm){ avant = Math.max(0, Math.min(avant, y - b.h - Z.bas)); besoin = 0; }
        }
        if(!vide && besoin > 0 && y - Math.min(besoin, HZ) < Z.bas - 0.01){ ouvrir(S.ori); avant = 0; }
        if(b.yFixe && !plein()) y = Math.min(y, b.yFixe);
        if(b.tete && !P.tetes.has(b.tete)){ P.items.push({ b: b.tete, y }); P.tetes.add(b.tete); y -= b.tete.h; avant = 0; }
        if(b.entete) P.tetes.add(b);
        y -= avant;
        if(y - b.h < (b.filet ? PAP.zone[S.ori].basMin : Z.bas) - 0.5) alerte('Bloc plus haut que la zone utile (' + Math.round(b.h) + ' pt), page ' + pages.length);
        P.items.push({ b, y }); y -= b.h;
      }
    });
    /* pages sans contenu (section vide, sans bande visible, ou seulement des marges) : retirées — pas de page blanche inutile —,
       sauf si le document n'a rien d'autre (il garde alors une page, comme le moteur) */
    const pleines = pages.filter(p => p.items.some(it => !it.b.espace)), res = pleines.length ? pleines : pages.slice(0, 1);
    /* contrôle : aucun titre ni en-tête de tableau en bas d'une page si la section continue sur la suivante */
    res.forEach((p, i) => { const q = res[i + 1], it = p.items.filter(x => !x.b.espace).pop();
      if(q && q.sec === p.sec && q.items.length && it && (it.b.titre || it.b.entete)) alerte('Titre en bas de la page ' + (i + 1)); });
    return res;
  };

  /* descriptif de soumission (bloc 40) : o.descriptif = { lettre, titre, blocs:[{ t, x, b }] } ; mesures relevées sur [affaire D]_descriptif_250 sanitaire.pdf
     (corps 9,12 Light, tirets à x 67,2, texte à x 85 ; petites listes 7,54 ; bande noire 18 pt ; emphase en Regular ; titres gardés avec la ligne suivante) */
  const contenuDescriptif = (cx) => {
    const D = o.descriptif, BL = Array.from(D.blocs || []).filter(b => String(b.x || '').trim() !== ''), XP = 67.2, XT = 85, XD = 524, HT = { sec:7.56, pjt:7.54, pj:7.54 }, CORPS = 9.12, TITRES = ['sec','sou','gr','pjt'];
    const avant = (t, p) => { if(!p) return 0; if(t === 'kv' && p === 'kv') return 12.4; if(t === 'pj') return 11.5; if(t === 'pjt') return 25; if(t === 'sec') return 34.6; if(t === 'sou') return p === 'sec' ? 24.2 : 25; if(t === 'gr') return 25; return TITRES.includes(p) ? 14 : 12.4; };
    cx.nouvellePage('portrait');
    const h = cx.page.getHeight(), blanc = PDFLib.rgb(1, 1, 1), HAUT = h - 76.2;
    if(D.titre || D.lettre){
      cx.rect(29, h - 135, 499, 18, { fond:C.N });
      if(D.lettre) cx.texte(D.lettre, 32.4, h - 129.6, { police:F.bold, taille:11.52, couleur:blanc });
      const xB = Math.max(49.1, 32.4 + (D.lettre ? cx.largeur(D.lettre, F.bold, 11.52) + 8 : 0) - (D.lettre ? 0 : 16.7));
      let tB = 11.52; while(tB > 6 && cx.largeur(D.titre || '', F.bold, tB) > 524 - xB) tB -= 0.25;   /* titre long : corps réduit, il reste dans la bande */
      cx.texte(D.titre || '', xB, h - 129.6, { police:F.bold, taille:tB, couleur:blanc });
    }
    let y = h - 185.6, prev = null;
    const lead = 11.2, hUtile = HAUT - cx.Z.bas;
    /* titres gardés avec ce qui suit : les titres suivants et deux lignes du premier texte */
    const suiteTitre = (i) => { let hS = 0, j = i + 1, p = BL[i].t;
      while(j < BL.length && TITRES.includes(BL[j].t)){ hS += avant(BL[j].t, p); p = BL[j].t; j++; }
      if(j < BL.length){ const n = BL[j], szN = HT[n.t] || CORPS; hS += avant(n.t, p) + (Math.min(2, cx.couper(n.t === 'kv' ? (n.v || '') : n.x, F.light, szN, XD - XT).length) - 1) * lead; }
      return hS; };
    BL.forEach((b, i) => {
      const t = b.t, sz = HT[t] || CORPS, f = t === 'sec' ? F.bold : (b.b ? F.regular : F.light), xT = t === 'pj' ? 89.7 : (t === 'kv' ? XT + 190 : XT), L = cx.couper(t === 'kv' ? (b.v || '') : b.x, f, sz, XD - xT), G = t === 'kv' ? cx.couper(b.x, F.light, sz, 182) : [], n = Math.max(L.length, G.length);
      let dy = avant(t, prev), besoin = dy + (n - 1) * lead;
      if(TITRES.includes(t)) besoin += suiteTitre(i);
      if(besoin > hUtile) besoin = dy + lead;   /* plus haut qu'une page : il commence ici et continue page après page */
      if(y - besoin < cx.Z.bas){ cx.nouvellePage('portrait'); y = HAUT; dy = 0; }
      y -= dy;
      if(t === 'pu') cx.texte('-', XP, y, { police:F.light, taille:sz });
      if(t === 'pj') cx.texte('-', XT, y, { police:F.light, taille:sz });
      for(let j = 0; j < n; j++){
        if(j){ y -= lead; if(y < cx.Z.bas){ cx.nouvellePage('portrait'); y = HAUT; } }
        if(G[j]) cx.texte(G[j], XT, y, { police:F.light, taille:sz });
        if(L[j]){ cx.texte(L[j], xT, y, { police:f, taille:sz });
          if(t === 'sec' || t === 'sou' || t === 'pjt') cx.ligne(xT, y - 1.2, xT + cx.largeur(L[j], f, sz), y - 1.2); }
      }
      prev = t;
    });
    /* signatures côte à côte (contrat d'entreprise) : o.descriptif.signatures = [{ t, n }] */
    const SIG = Array.from(D.signatures || []);
    if(SIG.length){
      if(y - 112 < cx.Z.bas){ cx.nouvellePage('portrait'); y = HAUT; } else y -= 38;
      SIG.forEach((s, i) => { const x = XT + i * 226;
        cx.texte(s.t || '', x, y, { police:F.regular, taille:CORPS });
        cx.couper(s.n || '', F.light, CORPS, 200).slice(0, 2).forEach((l, j) => cx.texte(l, x, y - 12.4 * (j + 1), { police:F.light, taille:CORPS }));
        cx.texte('Lieu et date :', x, y - 52, { police:F.light, taille:7.54 });
        cx.ligne(x, y - 82, x + 200, y - 82);
        cx.texte('Signature', x, y - 91, { police:F.light, taille:7.54 }); });
      y -= 91;
    }
    cx.y = y;
  };
  /* tableau comparatif de la soumission (bloc 42) : paysage, 7 pt sur 4 mm comme l'annexe 2 du contrat ; 5 entreprises par bande, en-tête répété, prix le plus bas sur fond jaune pâle,
     montants en rouge, lignes grisées en gris ; textes passés par prep() (glyphes absents signalés dans o.journal) */
  const contenuComparatif = (cx) => {
    const D = o.comparatif, ENTS = Array.from(D.ents || []), LG = Array.from(D.lignes || []), PAS = 11.34, T = 7, PAR = 5, JAUNE = PDFLib.rgb(0.996, 0.965, 0.69);
    cx.nouvellePage('paysage');
    const Z = cx.Z, X0 = Z.x0, X1 = Z.x1, HAUT = Z.haut - 6; let y = HAUT;
    const page = () => { cx.nouvellePage('paysage'); y = HAUT; };
    const P = (t) => prep(t == null ? '' : t);
    /* au plus n lignes ; ce qui ne tient pas finit par « ... » (la police Bold n'a pas « … ») */
    const lignesDe = (t, f, w, n) => { const L = cx.couper(P(t), f, T, w); if(L.length <= n) return L; const R = L.slice(0, n); let d = R[n - 1]; while(d && cx.largeur(d + '...', f, T) > w) d = d.slice(0, -1); R[n - 1] = d.trimEnd() + '...'; return R; };
    const titre = (t, s) => { if(y - 40 < Z.bas) page(); cx.texte(P(t), X0, y, { police:F.bold, taille:9.12 }); if(s) cx.texte(P(s), X1, y, { police:F.light, taille:T, couleur:C.G, align:'d' }); y -= 7; cx.ligne(X0, y, X1, y); y -= 3; };
    const cols = (L) => { let x = X0; return L.map(c => { const r = { ...c, x }; x += c.w; return r; }); };
    /* cellule v = { t (texte ou lignes), f, coul, fond } ; une ligne de tableau = filet dessous ; en-tête répété après un saut de page */
    const hauteur = (cells) => Math.max(1, ...cells.map(v => (v && Array.isArray(v.t) ? v.t.length : 1))) * PAS;
    const ligneT = (C2, cells, tete) => { const h = hauteur(cells); if(y - h < Z.bas){ page(); if(tete) tete(); }
      C2.forEach((c, i) => { const v = cells[i]; if(!v) return; if(v.fond) cx.rect(c.x, y - h, c.w, h, { fond:v.fond }); if(v.t === '' || v.t == null) return;
        const f = v.f || F.light, x = c.a === 'd' ? c.x + c.w - 2 : c.x + 2; (Array.isArray(v.t) ? v.t : [v.t]).forEach((l, k) => cx.texte(P(l), x, y - 8.2 - k * PAS, { police:f, taille:T, couleur:v.coul || C.N, align:c.a === 'd' ? 'd' : 'g' })); });
      y -= h; cx.ligne(X0, y, X1, y); };
    const rouge = (t, f) => ({ t, f:f || F.regular, coul:C.N });   /* montants : noirs depuis le 29.11.2026 (« Noir, comme les autres ») */
    const nomE = (e, w) => lignesDe((e.rang ? e.rang + '. ' : '') + (e.prop ? '(+) ' : '') + e.nom, F.regular, w - 4, 2);
    if(D.nature) cx.texte(P(D.nature), X0, y, { police:F.regular, taille:T, couleur:C.G }); y -= 12;
    if(D.sous) cx.texte(P(D.sous), X0, y, { police:F.light, taille:T, couleur:C.G }); y -= 18;
    /* synthèse */
    titre('Synthèse');
    const cS = cols([{ w:28 }, { w:X1 - X0 - 28 - 76 * 3 - 52 - 66 - 52 }, { w:76, a:'d' }, { w:76, a:'d' }, { w:76, a:'d' }, { w:52, a:'d' }, { w:66, a:'d' }, { w:52, a:'d' }]);
    const teteS = () => ligneT(cS, ['Rang', 'Entreprise', 'Brut', 'Net de l’offre', 'Net négocié', 'Écart', 'Prix les plus bas', 'Sans prix'].map(t => ({ t, f:F.regular })));
    teteS();
    ENTS.forEach(e => ligneT(cS, [{ t:String(e.rang || '') }, { t:lignesDe((e.prop ? '(+) ' : '') + e.nom, F.light, cS[1].w - 4, 2) }, rouge(e.brut), rouge(e.net), rouge(e.neg), { t:e.ecart }, { t:String(e.bas || 0) }, { t:String(e.vide || 0) }], teteS));
    y -= 16;
    const bandes = []; for(let i = 0; i < ENTS.length; i += PAR) bandes.push(i);
    bandes.forEach((i0, ib) => {
      const E2 = ENTS.slice(i0, i0 + PAR), nb = E2.length, suite = bandes.length > 1 ? ' · entreprises ' + (i0 + 1) + ' à ' + (i0 + nb) : '';
      /* récapitulatif par chapitre */
      const wM = Math.min(120, Math.floor((X1 - X0 - 36 - 220) / nb)), cR = cols([{ w:36 }, { w:X1 - X0 - 36 - nb * wM }, ...E2.map(() => ({ w:wM, a:'d' }))]);
      const teteR = () => ligneT(cR, [{ t:'Chapitre', f:F.regular }, { t:'', f:F.regular }, ...E2.map(e => ({ t:nomE(e, wM), f:F.regular }))]);
      titre('Récapitulatif par chapitre' + suite); teteR();
      Array.from(D.chap || []).forEach(c => ligneT(cR, [{ t:c.n, coul:c.g ? C.G : C.N }, { t:lignesDe(c.x, F.light, cR[1].w - 4, 2), coul:c.g ? C.G : C.N }, ...E2.map((e, j) => c.g ? { t:c.c[i0 + j], coul:C.G } : rouge(c.c[i0 + j]))], teteR));
      /* détail : à la suite, sauf s'il ne reste presque plus de place */
      y -= 18; if(y - 8 * PAS < Z.bas) page();
      const wN = 36, wQ = 40, wU = 20, wP = 46, wA = 58, wD = X1 - X0 - wN - wQ - wU - nb * (wP + wA), cD = cols([{ w:wN }, { w:wD }, { w:wQ, a:'d' }, { w:wU }, ...E2.flatMap(() => [{ w:wP, a:'d' }, { w:wA, a:'d' }])]), cL = cols([{ w:wN }, { w:X1 - X0 - wN }]);
      const teteD = () => { let x = X0 + wN + wD + wQ + wU; E2.forEach(e => { nomE(e, wP + wA).forEach((l, k) => cx.texte(P(l), x + 2, y - 8.2 - k * PAS, { police:F.regular, taille:T })); x += wP + wA; }); y -= 2 * PAS;
        ligneT(cD, [{ t:'N°', f:F.regular }, { t:'Article', f:F.regular }, { t:'Quantité', f:F.regular }, { t:'Un.', f:F.regular }, ...E2.flatMap(() => [{ t:'Prix unit.', f:F.regular }, { t:'Montant', f:F.regular }])]); };
      const celTitre = (l) => [{ t:l.n, f:l.k === 'ch' ? F.bold : F.regular, coul:l.g ? C.G : C.N }, { t:lignesDe(l.x || '', l.k === 'ch' ? F.bold : F.regular, cL[1].w - 4, 2), f:l.k === 'ch' ? F.bold : F.regular, coul:l.g ? C.G : C.N }];
      const celArt = (l) => { const gr = !!l.g, ton = gr ? C.G : C.N; return [{ t:l.n, coul:ton }, { t:lignesDe(l.x || '', F.light, wD - 4, 2), coul:ton }, { t:l.q, coul:ton }, { t:l.u, coul:ton },
        ...E2.flatMap((e, j) => { const v = l.c[i0 + j] || {}, fd = v.b ? JAUNE : null; return [{ t:v.p, coul:ton, fond:fd }, { t:v.m, f:gr || v.i ? F.light : F.regular, coul:gr ? C.G : C.N, fond:fd }]; })]; };
      titre('Détail des articles' + suite); teteD();
      LG.forEach((l, n) => {
        if(l.k === 'ch' || l.k === 'ti'){
          /* titres gardés avec la première ligne d'article qui suit */
          let h = 0, k = n; while(k < LG.length && (LG[k].k === 'ch' || LG[k].k === 'ti')){ h += hauteur(celTitre(LG[k])); k++; } if(k < LG.length && LG[k].k === 'ar') h += hauteur(celArt(LG[k]));
          if(l === LG[n] && (n === 0 || (LG[n - 1].k !== 'ch' && LG[n - 1].k !== 'ti')) && y - h < Z.bas && h < Z.haut - Z.bas - 4 * PAS){ page(); teteD(); }
          ligneT(cL, celTitre(l), teteD); return; }
        if(l.k === 'to'){ ligneT(cD, [{}, { t:l.x, f:F.bold, coul:l.g ? C.G : C.N }, {}, {}, ...E2.flatMap((e, j) => [{}, l.g ? { t:l.c[i0 + j].m, f:F.bold, coul:C.G } : rouge(l.c[i0 + j].m, F.bold)])], teteD); y -= 5; return; }
        ligneT(cD, celArt(l), teteD);
      });
      const PD = Array.from(D.pied || []);
      y -= 8; if(y - (PD.length + 1) * PAS < Z.bas){ page(); teteD(); }
      PD.forEach(p => ligneT(cD, [{}, { t:lignesDe(p.x, p.f ? F.bold : F.regular, wD - 4, 2), f:p.f ? F.bold : F.regular }, {}, {}, ...E2.flatMap((e, j) => { const v = p.c[i0 + j] || {}; return [{ t:v.p || '' }, rouge(v.m || '', p.f ? F.bold : F.regular)]; })], teteD));
      if(ib < bandes.length - 1) page();
    });
    y -= 12; const LEG = cx.couper(P(D.legende || ''), F.light, T, X1 - X0); if(y - LEG.length * PAS < Z.bas) page();
    LEG.forEach((l, k) => cx.texte(l, X0, y - k * PAS, { police:F.light, taille:T, couleur:C.G }));
    cx.y = y - LEG.length * PAS;
  };
  /* cahier de soumission (bloc 44, 07.11.2026, Paulo : « voici à quoi ressemble le cahier complet avec les conditions au départ et en dernier le cahier des charges ») :
     conditions de l'appel d'offres au papier des contrats — page de garde (sans en-tête), résumé de l'offre, généralités, organisation, site, régie, conditions techniques,
     annexes — mesures relevées sur le cahier [affaire D] 250 Sanitaire du 06.11.2026 : corps 8.4, interligne 10.1, colonne 127.7, retrait 142, droite 517.4, bandes de
     section 29 → 518 sous l'en-tête, page de garde aux positions du modèle. o.cahier = { blocs:[{ t, x, b, r }], auto:{ garde, resume, orga }, annexes:{ sha:{ type } } }
     (textes déjà résolus par l'app) ; ctx.annexes = plans joints déjà intégrés (sgDsPdf, avant contenu). Puis le descriptif (o.descriptif) s'il y en a un. */
  const contenuCahier = (cx) => {
    const K = o.cahier, A = K.auto || {}, AN = cx.annexes || {}, T = 8.4, LD = 10.1, XL = 28.3, X = 127.7, XR = 142, XD = 517.4, BLANC = PDFLib.rgb(1, 1, 1);
    /* petits tirets et petits titres (import d'un PDF) : imprimés comme un tiret et comme une rubrique soulignée en Light */
    const BL = Array.from(K.blocs || []).map(b => b.t === 'pj' ? Object.assign({}, b, { t:'pu' }) : b.t === 'pjt' ? Object.assign({}, b, { t:'sou', pt:1 }) : b);
    const h = PAP.format.portrait.h, HAUT = h - 75.8, BAS = () => cx.Z.bas + 2, TITRES = ['sec','sou','gr'], TXT = new Set(['sec','sou','gr','txt','pu','kv','fl','cad']);
    let y = HAUT, prev = null, ouverte = false, aOuvrir = false;
    const P = (t) => prep(t == null ? '' : t);
    const page = (garde) => { sansEntete = !!garde; cx.nouvellePage('portrait'); sansEntete = false; y = HAUT; prev = null; ouverte = true; aOuvrir = false; };
    /* saut de page demandé : la page s'ouvre au prochain élément imprimé ; une section, une page de garde ou la fin du cahier n'ouvrent donc jamais de page blanche */
    const libre = () => !ouverte || aOuvrir;
    const L0 = (x0, yy, x1) => cx.ligne(x0, yy, x1, yy);
    const ecr = (t, x, yy, f, op) => cx.texte(P(t), x, yy, Object.assign({ police:f || F.light, taille:T }, op || {}));
    const couper = (t, f, w) => cx.couper(P(t), f || F.light, T, w);
    const num = (t) => /^(\d+[.)])\s+(.*)$/.exec(String(t || ''));
    /* espace avant un bloc (de la ligne de base précédente à la première ligne de base du bloc) */
    const avant = (b, p) => { const t = b.t;
      if(!p) return 0;
      if(p === 'ban') return t === 'sec' ? 25 : 40;
      if(p === 'garde') return 24.7;
      if(t === 'sec') return 30; if(t === 'sou') return p === 'sec' ? 40.6 : 26;
      if(t === 'gr') return p === 'sec' ? 32 : 23;
      if(t === 'kv') return p === 'kv' ? 18.8 : (p === 'gr' || p === 'txt') ? 16 : 24;
      if(t === 'fl') return p === 'fl' ? 20.7 : 20.4;
      if(t === 'pu') return p === 'pu' ? 12.4 : 14;
      if(t === 'cad') return 20; if(t === 'sig') return 62;
      if(t === 'txt'){ if(p === 'sou') return 30.7; if(p === 'gr') return 12.4; if(p === 'num' && b.r) return LD; if(p === 'num' && num(b.x)) return 20.4; return 23.1; }
      return 20; };
    const reste = (hh) => { if(libre()){ page(false); return; } if(y - hh < BAS()) page(false); };
    /* mise en ligne d'un bloc de texte : position, police, lignes coupées ; ligne numérotée : numéro à base − 5,7, texte à base + 14,3 (avec ou sans retrait) */
    const geo = (b) => { const t = b.t, base = b.r ? XR : X, nm = t === 'txt' ? num(b.x) : null, g = { base, x0:base, w:XD - base, fs:b.b ? F.regular : F.light, souligne:false, xNum:null, nm, texte:String(b.x || '') };
      if(t === 'sec'){ g.x0 = XL; g.fs = F.bold; g.souligne = true; g.w = XD - XL; }
      else if(t === 'sou'){ g.souligne = true; if(!b.pt){ g.x0 = base - 7.7; g.fs = F.bold; } }
      else if(t === 'pu'){ g.x0 = base + 10; g.w = XD - g.x0; }
      else if(t === 'fl'){ g.w = 447 - base - 8; }
      else if(t === 'cad'){ g.x0 = XR + 5; g.w = XD - XR - 10; }
      else if(nm){ g.xNum = base - 5.7; g.x0 = base + 14.3; g.w = XD - g.x0; g.texte = nm[2]; }
      if(t === 'kv'){ const i = g.texte.indexOf(' : '), lib = i < 0 ? g.texte : g.texte.slice(0, i), val = i < 0 ? '' : g.texte.slice(i + 3); g.LL = couper(lib, g.fs, 305 - base - 8); g.VV = couper(val, g.fs, XD - 305); }
      else { g.LL = couper(g.texte, g.fs, g.w); g.VV = []; }
      g.n = Math.max(g.LL.length, g.VV.length, 1); g.hh = (g.n - 1) * LD + (t === 'cad' ? 23 : 0); return g; };
    const G = BL.map(b => TXT.has(b.t) ? geo(b) : null);
    const apres = (i, p) => { const b = BL[i], g = G[i]; return g && g.nm ? 'num' : (b.t === 'txt' && b.r && p === 'num') ? 'num' : b.t; };
    /* place réservée par le résumé de l'offre : espace avant compris (après une rubrique 76,8, après un autre bloc 40) */
    const resumeH = (R, p) => { let hh = (p === 'sec' ? 76.8 : p ? 40 : 0) + 50.4 + 23.5; Array.from(R.lignes || []).forEach((c, i) => { hh += c.tva ? 18.9 : (i ? 20.4 : 18.5); if(!c.tva) hh += 23.5; }); return hh + 27.6 + 3; };
    /* plans joints : à la largeur de la colonne (482 pt), sans dépasser la page ni 160 % ; moins de 70 % de cette taille faute de place : page suivante */
    const hAnn = () => HAUT - 13 - BAS() - 4, hPlein = (a) => a.h * Math.min(482 / a.w, hAnn() / a.h, 1.6);
    /* place demandée par le début du bloc i (après p), pour garder un titre avec ce qui le suit */
    const debut = (i, p) => { const b = BL[i], t = b.t;
      if(t === 'auto') return b.x === 'entreprise' ? (p ? 24.2 : 0) + 7 * 25.9 + 4 : b.x === 'resume' ? resumeH(A.resume || {}, p) : b.x === 'orga' ? (p === 'ban' ? 40 : p ? 22 : 0) + 2 * 12.4 + 4 : 0;
      if(t === 'sig') return 62 + 12; if(t === 'annexe') return AN[b.sha] ? 13 + 0.7 * hPlein(AN[b.sha]) : 0;
      const g = G[i]; if(!g) return 0; return avant(b, p) + (t === 'cad' ? g.hh : (Math.min(2, g.n) - 1) * LD); };
    const suite = (i, p0) => { let hS = 0, j = i + 1, p = apres(i, p0); while(j < BL.length && TITRES.includes(BL[j].t)){ hS += avant(BL[j], p); p = apres(j, p); j++; } if(j < BL.length) hS += debut(j, p); return hS; };
    /* ── pièces remplies d'office ── */
    const garde = (g) => {
      page(true);
      let yy = h - 77.7;
      Array.from(g.rub || []).forEach(r => { ecr(r[0], X, yy, F.regular); L0(X, yy - 4.1, XD); couper(r[1], F.light, XD - X).slice(0, 2).forEach((l, k) => ecr(l, X, yy - 14.4 - k * LD)); yy -= 42.6; });
      const yb = yy + 10.3; L0(XL, yb, XD);
      let tz = 13.92; while(tz > 8 && cx.largeur(P(g.titre || ''), F.bold, tz) > XD - X) tz -= 0.25;
      cx.texte(P(g.cfc || ''), 74.5, yb - 19.7, { police:F.bold, taille:13.92 }); cx.texte(P(g.titre || ''), X, yb - 19.7, { police:F.bold, taille:tz });
      L0(XL, yb - 28.8, XD);
      let yv = yb - 52.3;
      ecr('Montant total brut', X, yv, F.regular); ecr('Fr.', 352.8, yv, F.regular); L0(X, yv - 3.4, XD);
      yv -= 26; ecr('Montant total net', X, yv, F.regular); ecr('TVA incl.', 287, yv); ecr('Fr.', 352.8, yv, F.regular); L0(X, yv - 3.4, XD);
      Array.from(g.infos || []).forEach(r => { yv -= 26; const wl = ecr(r[0], X, yv); if(r[1]){ const dispo = XD - X - wl - 14; let tv = T; while(tv > 6 && cx.largeur(P(r[1]), F.regular, tv) > dispo) tv -= 0.2; cx.texte(P(r[1]), XD, yv, { police:F.regular, taille:tv, align:'d' }); } L0(X, yv - 3.4, XD); });
      y = yv; prev = 'garde'; };
    const entreprise = () => {
      const L = ['Nom de l’entreprise', 'Rue', 'NPA, lieu', 'Téléphone', 'Fax', 'Responsable', 'Lieu, date', 'Timbre & Signature'];
      reste(24.2 + (L.length - 1) * 25.9 + 4); let yy = y - (prev ? 24.2 : 0);
      L.forEach((l, k) => { if(k) yy -= 25.9; ecr(l, X, yy, F.regular); L0(X, yy - 3.4, XD); }); y = yy; prev = 'champs'; };
    const resume = (R) => {
      const lignesR = Array.from(R.lignes || []);
      reste(resumeH(R, prev)); let yy = y - (prev === 'sec' ? 76.8 : prev ? 40 : 0);
      ecr('CFC/ Travaux', XL, yy, F.bold); let tz = 13.92; const tt = (R.cfc ? R.cfc + '  ' : '') + (R.titre || ''); while(tz > 8 && cx.largeur(P(tt), F.bold, tz) > XD - 104.8) tz -= 0.25; cx.texte(P(tt), 104.8, yy, { police:F.bold, taille:tz });
      yy -= 50.4; ecr('déposée', 316.4, yy); ecr('contrôlée', 449.1, yy);
      const PTS = '...............................', fr = (v) => { ecr('Fr.', 267.6, v); ecr(PTS, 300.6, v); ecr('Fr.', 396.6, v); ecr(PTS, 429.8, v); };
      yy -= 23.5; ecr('Offre brute', 31.9, yy); fr(yy);
      lignesR.forEach((c, i) => {
        yy -= c.tva ? 18.9 : (i ? 20.4 : 18.5); ecr(c.lib, 31.9, yy);
        if(c.taux) cx.texte(P(c.taux), 214, yy, { police:F.light, taille:T, align:'d' }); else ecr('........... %', 177.1, yy);
        const plus = c.tva || c.signe === '+'; ecr(plus ? '+' : './.', plus ? 250 : 247.2, yy); fr(yy);
        if(!c.tva){ L0(286.6, yy - 6.9, 385.9); L0(417.4, yy - 6.9, 516.7); yy -= 23.5; fr(yy); } });
      yy -= 27.6; ecr(lignesR.some(c => c.tva) ? 'Offre nette (TVA incluse)' : 'Offre nette', 31.9, yy); fr(yy);
      y = yy; prev = 'resume'; };
    /* organisation du projet : libellé (≤ 81 pt), adresse (≤ 171 pt) et téléphone / courriel (jusqu'à la marge) coupés dans leur colonne */
    const orga = (O) => {
      const LIGNES = Array.from(O.lignes || []);
      LIGNES.forEach((r, k) => {
        const LB = r.lib ? couper(r.lib, F.light, 216 - 131 - 4) : [], V = Array.from(r.val || []).flatMap(l => couper(l, F.light, 393 - 216 - 6)), V2 = Array.from(r.val2 || []).flatMap(l => couper(l, F.light, XD - 393));
        const n = Math.max(1, LB.length, V.length, V2.length), hh = (n - 1) * 12.4, dy = prev ? (prev === 'ban' ? 40 : r.titre ? 26 : 22) : 0;
        reste(dy + hh + 4 + (!V.length && !V2.length && LIGNES[k + 1] ? 22 + 2 * 12.4 : 0)); if(prev) y -= (prev === 'ban' ? 40 : r.titre ? 26 : 22);   /* titre sans valeur (« Les mandataires : ») gardé avec la ligne suivante */
        LB.forEach((l, j) => { const w = ecr(l, 131, y - j * 12.4); if(r.sou) L0(131, y - j * 12.4 - 1.2, 131 + w); });
        V.forEach((l, j) => ecr(l, 216, y - j * 12.4)); V2.forEach((l, j) => ecr(l, 393, y - j * 12.4));
        y -= hh; prev = 'orga'; }); };
    const annexe = (b) => {
      const a = AN[b.sha]; if(!a) return;
      if(libre() || y - 13 - BAS() - 4 < 0.7 * hPlein(a)) page(false);
      const top = y - 13, hmax = top - BAS() - 4, s = Math.min(482 / a.w, hmax / a.h, 1.6); if(!(s > 0)) return;
      const w = a.w * s, hh = a.h * s, x0 = 33, r = a.page ? (a.rot || 0) : 0;
      if(a.page && r){   /* page tournée (/Rotate) : dessinée tournée, à sa place */
        const q = r === 90 || r === 270, pos = r === 90 ? [x0, top] : r === 180 ? [x0 + w, top] : [x0 + w, top - hh];
        cx.page.drawPage(a.obj, { x:pos[0], y:pos[1], width:q ? hh : w, height:q ? w : hh, rotate:PDFLib.degrees(-r) }); }
      else if(a.page) cx.page.drawPage(a.obj, { x:x0, y:top - hh, width:w, height:hh });
      else cx.page.drawImage(a.obj, { x:x0, y:top - hh, width:w, height:hh });
      y = top - hh; prev = 'annexe'; };
    /* ── blocs ── */
    BL.forEach((b, i) => {
      const t = b.t, pAv = prev;
      if(t === 'auto'){ if(b.x === 'garde') garde(A.garde || {}); else if(b.x === 'entreprise') entreprise(); else if(b.x === 'resume') resume(A.resume || {}); else if(b.x === 'orga') orga(A.orga || {}); return; }
      if(t === 'saut'){ if(ouverte) aOuvrir = true; return; }
      if(t === 'ban'){
        page(false); const m = /^([A-Z])\s*(\d*)\s+(.*)$/.exec(String(b.x || '').trim()), le = m ? m[1] : '', ch = m ? m[2] : '', ti = m ? m[3] : String(b.x || '');
        const LT = cx.couper(P(ti), F.bold, 11.52, 518 - 53 - 6), top = h - 67.7, hb = 17.7 + (LT.length - 1) * 13.7;
        cx.rect(29, top - hb, 489, hb, { fond:C.N });
        if(le) cx.texte(le, 32.4, top - 13.2, { police:F.bold, taille:11.52, couleur:BLANC }); if(ch) cx.texte(ch, 40.5, top - 13.2, { police:F.bold, taille:11.52, couleur:BLANC });
        LT.forEach((l, k) => cx.texte(l, 53.4, top - 13.2 - k * 13.7, { police:F.bold, taille:11.52, couleur:BLANC }));
        y = top - hb; prev = 'ban'; return; }
      if(t === 'annexe'){ annexe(b); return; }
      if(t === 'sig'){
        reste(62 + 12); y -= prev ? 62 : 0; ecr('.......................................................', XR, y); ecr('..............................................................................', 347, y);
        ecr('Date', XR, y - 10.3); ecr(b.x || 'Le soumissionnaire (timbre et signature)', 347, y - 10.3); y -= 10.3; prev = 'sig'; return; }
      const g = G[i]; if(!g) return;
      const cad = t === 'cad', hU = HAUT - BAS();
      let d = avant(b, prev), besoin = d + g.hh;
      if(TITRES.includes(t)) besoin += suite(i, prev);   /* titre gardé avec les titres suivants et le début du bloc qui suit */
      if(cad && BL[i + 1] && BL[i + 1].t === 'sig') besoin += 62 + 12;   /* encadré (déclaration) gardé avec sa signature */
      if(besoin > hU) besoin = d + (cad ? 23 : 0) + LD;   /* plus haut qu'une page : il commence ici et continue page après page */
      if(libre() || y - besoin < BAS()){ page(false); d = 0; }
      if(cad){   /* encadré : fermé en bas de page et rouvert sur la suivante s'il est plus long qu'une page */
        let top = y - d + 4, yl = top - 15;
        for(let j = 0; j < g.n; j++){
          if(j){ if(yl - LD - 7.7 < BAS()){ cx.rect(XR, yl - 7.7, XD - XR, top - (yl - 7.7), { bord:C.N }); page(false); top = y + 4; yl = top - 15; } else yl -= LD; }
          ecr(g.LL[j] || '', g.x0, yl, g.fs); }
        const bot = yl - 7.7; cx.rect(XR, bot, XD - XR, top - bot, { bord:C.N }); y = bot; prev = 'cad'; return; }
      y -= d;
      if(g.xNum != null) ecr(g.nm[1], g.xNum, y, g.fs);
      if(t === 'pu') ecr('–', g.base, y, g.fs);
      const xL = t === 'kv' ? g.base : g.x0;
      for(let j = 0; j < g.n; j++){ if(j){ y -= LD; if(y < BAS()) page(false); }
        if(g.LL[j]){ const wd = ecr(g.LL[j], xL, y, g.fs); if(g.souligne) L0(xL, y - 1.2, xL + wd); } if(g.VV[j]) ecr(g.VV[j], 305, y, g.fs); }
      if(t === 'fl') L0(447, y - 3, XD);
      prev = apres(i, pAv); });
    if(!ouverte) page(false);
    cx.y = y;
  };
  /* ── page de garde « Grand titre éditorial » (variante 3, choisie par Paulo le 08.11.2026 pour le devis descriptif ; puis « première page uniquement pour le devis et
     le descriptif » : aussi le devis général) — dessinée sur la page courante. G = { statut, num, titre, sous, info, filtre, rub:[{ lib, nom, adr }], sig:[libellés] }.
     Filet noir de 1 pt en tête ; à droite, l'état en rouge précédé d'un carré (« PROVISOIRE » / « ANNULÉ », rien une fois le devis validé) ; numéro de l'affaire en Light 30
     noir puis titre en Bold 30 noir (24 pt au-delà de 4 lignes) ; désignation en capitales (Regular 10, lignes équilibrées), ligne d'information (phase, précision :
     Regular 10 noir) et filtre éventuel (Light 8 gris) ; filet noir 0,75 (bleu nuit jusqu'au 10.11.2026) ; rubriques séparées par des filets gris, sans filet avant la première ni après la dernière (libellé en capitales à la marge, nom en Regular 9 et
     adresse en Light 9 à x 222.98 = 3e colonne du pied, rubrique vide omise, rien n'est coupé) ; signatures. Portrait : marges de l'ancienne page de garde du devis général
     (x 124.4 → 485.5, Paulo : « alignement », « marges »), signatures en bas (y 610, plus bas si les rubriques l'exigent). Paysage (devis général, 10.11.2026) : même largeur
     qu'en portrait (x 124.4 → 485.5), signatures sous les rubriques, « Lieu, date » et « Signature » côte à côte (place en hauteur), jamais sous le logo. ── */
  const gardeEdito = (cx, G, ori) => {
    G = G || {}; const PAYS = ori === 'paysage', FMT = PAP.format[PAYS ? 'paysage' : 'portrait'], H = FMT.h, T = (v) => H - v, P = (t) => prep(t == null ? '' : t);
    const NUITc = PDFLib.rgb(0, 0.2, 0.2745), GRISc = PDFLib.rgb(0.4392, 0.4353, 0.4353), FILc = PDFLib.rgb(0.847, 0.847, 0.831), ROUGEc = PDFLib.rgb(0.741, 0.118, 0.259);
    /* même largeur en paysage qu'en portrait, x 124.4 → 485.5 (Paulo, 10.11.2026 : « largeur identique à la mise en page portrait » ; avant : paysage jusqu'à x 732.1,
       rubriques jusqu'à 464.4) */
    const X0 = 124.4, X1 = 485.5, XV = 222.98, XR1 = X1, WV = XR1 - XV, BAS = PAYS ? 540 : 772;
    const bar = (y, ep, col, a, b) => cx.rect(a == null ? X0 : a, T(y + ep), (b == null ? X1 : b) - (a == null ? X0 : a), ep, { fond:col });   /* filet : haut à y ; ligne() plafonne à 0,25 pt */
    /* lignes équilibrées : autant de lignes que le retour au mot, à la plus petite largeur, puis « en pyramide » (dernière ligne jamais la plus large) — sans remonter un mot
       après une virgule, sans laisser un mot seul en dernière ligne (relecture du 08.11.2026 : « …DE 18 LOGEMENTS » / « AVEC PARKING SOUTERRAIN ») */
    const equi = (t, f, z, wm) => { let L = cx.couper(t, f, z, wm); if(L.length < 2) return L; const n = L.length;
      const mx = Math.max(0, ...String(t).split(/\s+/).map(m => Math.min(wm, cx.largeur(m, f, z))));   /* plancher : le mot le plus long — un mot qui tient dans wm n'est jamais coupé */
      let lo = Math.max(wm / n, mx), hi = wm;
      for(let k = 0; k < 16; k++){ const mi = (lo + hi) / 2; if(cx.couper(t, f, z, mi).length > n) lo = mi; else hi = mi; }
      L = cx.couper(t, f, z, hi);
      for(let g = 0; g < 50; g++){ const a = L[L.length - 2], b = L[L.length - 1];
        if(cx.largeur(b, f, z) <= cx.largeur(a, f, z) || /[,;:]$/.test(a)) break;
        const w2 = cx.largeur(a + ' ' + b.split(' ')[0], f, z); if(w2 > wm) break;
        const L2 = cx.couper(t, f, z, w2); if(L2.length !== n || L2[L2.length - 1].split(' ').length < 2) break;
        L = L2; }
      return L; };
    bar(100, 1, C.N);   /* pas de date : elle est dans l'en-tête du papier (Paulo, 08.11.2026 : « supprimer ») */
    if(G.statut){ const st = P(G.statut), ws = cx.texte(st, X1, T(114), { police:F.bold, taille:8, couleur:ROUGEc, align:'d' }) || cx.largeur(st, F.bold, 8);
      cx.rect(X1 - ws - 4 - 5, T(114), 5, 5, { fond:ROUGEc }); }
    const num = String(G.num || '').trim(), tit = String(G.titre || '').trim();
    /* précision du devis (G.marge, « ±10% ») : sur la dernière ligne du titre, alignée à droite sur le bord des filets, même police et même corps que le titre, Bold (Paulo, 10.11.2026 : « même typo que devis général ») ;
       le titre se coupe alors avant elle (12 pt d'écart au moins) ; sans titre : reste dans la ligne d'information */
    const MG = tit && String(G.marge || '').trim() ? P(String(G.marge).trim()) : '';
    if(!tit && String(G.marge || '').trim()) G = Object.assign({}, G, { info:[G.info, cx.maj(P('Précision ' + String(G.marge).trim()))].filter(Boolean).join(' – ') });
    const wTit = (zz) => MG ? Math.min(340, X1 - X0 - cx.largeur(MG, F.bold, zz) - 12) : 340;
    let z = 30, lh = 33, TL = tit ? cx.couper(P(tit), F.bold, 30, wTit(30)) : [];
    if((num ? 1 : 0) + TL.length > 4){ z = 24; lh = 26; TL = cx.couper(P(tit), F.bold, 24, wTit(24)); }
    const LT = (num ? [{ t:P(num), f:F.light }] : []).concat(TL.map(t => ({ t, f:F.bold })));
    const zL = (l) => Math.min(z, z * (X1 - X0) / Math.max(1, cx.largeur(l.t, l.f, z)));   /* numéro plus large que la page : corps réduit */
    /* même espace entre le filet de tête et le haut du numéro qu'entre le pied du titre et le haut de la désignation (Paulo, 10.11.2026 : « même espace pour les deux,
       copie l'espace en bas en haut ») : capitales et chiffres d'Akkurat hauts de 0,723 corps (mesuré), désignation à la ligne de base du titre + 28 en corps 10 */
    const HC = 0.723, ECART = 28 - HC * 10;
    let y = LT.length ? 101 + ECART + HC * zL(LT[0]) : 160; LT.forEach((l, i) => { if(i) y += lh;
      cx.texte(l.t, X0, T(y), { police:l.f, taille:zL(l), couleur:C.N }); });
    if(MG && TL.length) cx.texte(MG, X1, T(y), { police:F.bold, taille:z, couleur:C.N, align:'d' });
    let yb = LT.length ? y : 114, k = 0; const y1 = LT.length ? y + 28 : 140;
    (G.sous ? equi(P(G.sous), F.regular, 10, 300) : []).forEach(l => { yb = k++ ? yb + 13 : y1; cx.texte(l, X0, T(yb), { police:F.regular, taille:10 }); });
    if(G.info) cx.couper(P(G.info), F.regular, 10, 340).forEach(l => { yb = k++ ? yb + 13 : y1; cx.texte(l, X0, T(yb), { police:F.regular, taille:10, couleur:C.N }); });
    if(G.filtre) cx.couper(P(G.filtre), F.light, 8, X1 - X0).forEach(l => { yb = k++ ? yb + 12 : y1; cx.texte(l, X0, T(yb), { police:F.light, taille:8, couleur:GRISc }); });
    const yN = k ? yb + 15 : yb + ECART; bar(yN, 0.75, C.N);   /* rien sous le titre (désignation retirée) : filet à ECART sous sa ligne de base */   /* numéro, titre, ligne d'information et ce filet en noir (Paulo, 10.11.2026 : « texte en noir, ligne aussi » ; avant : bleu nuit) */
    /* rubriques : dans une rubrique, 1re ligne de base au filet + 16, interligne 12, filet suivant à la dernière ligne + 10 */
    const RUB = Array.from(G.rub || []).filter(r => r && (String(r.nom || '').trim() || String(r.adr || '').trim() || (r.ms && !estVide(r.ms))));
    /* rubriques remontées sous le filet du titre, au même espace (Paulo, 10.11.2026 : « déplacer le bloc en laissant un espace x comme avant » ; avant : y 350 au plus tôt,
       paysage 300) : du bas du filet (0,75 pt) au premier filet des rubriques = ECART, l'espace entre le filet de tête et le numéro */
    /* sans filet au-dessus de la première rubrique (« supprimer ») : du bas du filet du titre au HAUT du texte de la première rubrique = ECART (Paulo, 10.11.2026 :
       « espace x ») ; sa 1re ligne (nom ou adresse, corps 9) a sa ligne de base à yR0 + 16 */
    const yR0 = yN + 0.75 + ECART + HC * 9 - 16; let yr = yR0;
    /* filets gris ENTRE les rubriques seulement : plus de filet au-dessus de la première ni sous la dernière (Paulo, 10.11.2026 : « supprimer ») ; places inchangées */
    /* r.ms (listes et rapports des Documents Substances, 29.11.2026) : morceaux du champ — repères en italique gris, 1er paragraphe en Regular, suite en Light.
       Rubriques trop nombreuses pour la page (sans signatures) : version serrée, puis très serrée (corps et écarts réduits), plutôt que de descendre sur le pied */
    const DENS = [{ a: 16, l: 12, g: 10, zl: 7.5, zv: 9 }, { a: 13, l: 10, g: 7, zl: 7, zv: 8 }, { a: 11, l: 8.5, g: 5, zl: 6.5, zv: 7 }];
    const mise = (d) => RUB.map(r => { const LL = cx.couper(cx.maj(P(r.lib || '')), F.regular, d.zl, XV - X0 - 8);
      const LV = r.ms ? paragraphes(r.ms).reduce((a, p, k) => estVide(p) ? a : a.concat(composer(p, { f: k ? F.light : F.regular, sz: d.zv, lh: d.l }, WV).map(ln => ({ ln }))), [])
        : [].concat(String(r.nom || '').trim() ? equi(P(r.nom), F.regular, d.zv, WV).map(l => ({ l, f:F.regular })) : [],
          String(r.adr || '').trim() ? cx.couper(P(r.adr), F.light, d.zv, WV).map(l => ({ l, f:F.light })) : []);
      return { LL, LV, n: Math.max(1, LL.length, LV.length) }; });
    const hRub = (M, d) => M.reduce((a, x) => a + d.a + (x.n - 1) * d.l + d.g, 0);
    let dR = DENS[0], MR = mise(dR);
    if(!Array.from(G.sig || []).length) for(let i = 1; i < DENS.length && yR0 + hRub(MR, dR) > BAS; i++){ dR = DENS[i]; MR = mise(dR); }
    RUB.forEach((r, ir) => { const x = MR[ir], b = yr + dR.a;
      x.LL.forEach((l, i) => cx.texte(l, X0, T(b + i * dR.l), { police:F.regular, taille:dR.zl }));
      x.LV.forEach((v, i) => v.ln ? poser(cx.page, v.ln, XV, XV + WV, T(b + i * dR.l), 'left', { n: 1, tot: 1 }) : cx.texte(v.l, XV, T(b + i * dR.l), { police:v.f, taille:dR.zv }));
      yr = b + (x.n - 1) * dR.l + dR.g; if(ir < RUB.length - 1) bar(yr, 0.5, FILc, X0, XR1); });
    if(yr > BAS) alerte('Page de garde : rubriques trop longues, elles descendent sur le pied de page');
    /* signatures : filet noir 0,75 pt, libellé, « Lieu, date » et « Signature » sous des filets de 0,5 pt. Portrait : A de x 124.4 à 296, B de x 312 à 485.5 (colonnes de
       l'ancienne page de garde du devis général), à y 610 (plus bas si les rubriques l'exigent).
       Paysage (Paulo, 10.11.2026 : « glisser le bloc en dessous », « ne pas passer sous le logo », croquis, puis « déplacer dessous, ligne inférieure alignée sur la ligne y
       alignée au logo ») : deux rangées sur la largeur du bloc (x 124.4 → 485.5), le maître de l'ouvrage puis l'architecte DESSOUS ; dans chaque rangée « Lieu, date »
       (40 %) et « Signature » côte à côte sur un même filet ; les filets « Lieu, date » / « Signature » de l'architecte alignés sur le bas du logo (bas du filet = `LIM`,
       encre du logo paysage à 85.9 pt du bas ; Paulo : « aligner les lignes de date et signature au logo » — légendes dessous) ; ECART entre les deux rangées ; filet d'écriture à +56 sous le libellé, moins (30 au plus bas) si la
       place manque sous les rubriques (rangée du haut jamais à moins de ECART sous la dernière ligne des rubriques). */
    const SG = Array.from(G.sig || []).slice(0, 2), CO = PAYS ? [[X0, X1], [X0, X1]] : [[X0, 296], [312, X1]];
    const LIM = H - (PAYS ? 85.9 : 89.245);   /* bas de l'encre du logo vertical (mesuré au rendu le 10.11.2026 : paysage 509.38, portrait 752.64) */
    const yHaut = yr - 10 + ECART, nR = Math.max(1, SG.length);
    const sP = PAYS ? Math.max(30, Math.min(56, (LIM - 0.5 - yHaut - (nR - 1) * (9 + ECART)) / nR)) : 0;
    const YS = PAYS ? SG.map((_, i) => LIM - 0.5 - sP - (nR - 1 - i) * (sP + 9 + ECART)) : SG.map(() => Math.max(610, yr + 30));
    if(SG.length && !PAYS && YS[0] > 610) alerte('Page de garde : rubriques longues, signatures placées plus bas');
    if(SG.length && PAYS && YS[0] < yHaut - 0.01) alerte('Page de garde : signatures trop près des rubriques (place insuffisante au-dessus du bas du logo)');
    if(SG.length && !PAYS && YS[0] + 135 > LIM) alerte('Page de garde : signatures plus bas que le logo');
    SG.forEach((sg, i) => { const [a, b] = CO[i], ys = YS[i];
      bar(ys, 0.75, C.N, a, b); cx.couper(P(sg), F.regular, 8, b - a).slice(0, 2).forEach((l, n) => cx.texte(l, a, T(ys + 14 + n * 10), { police:F.regular, taille:8 }));
      if(PAYS){ const xs = a + Math.round((b - a) * 0.4) + 16;
        bar(ys + sP, 0.5, C.N, a, xs - 16); cx.texte('Lieu, date', a, T(ys + sP + 9), { police:F.light, taille:7.5, couleur:GRISc });
        bar(ys + sP, 0.5, C.N, xs, b); cx.texte('Signature', xs, T(ys + sP + 9), { police:F.light, taille:7.5, couleur:GRISc }); return; }
      bar(ys + 56, 0.5, C.N, a, b); cx.texte('Lieu, date', a, T(ys + 65), { police:F.light, taille:7.5, couleur:GRISc });
      bar(ys + 126, 0.5, C.N, a, b); cx.texte('Signature', a, T(ys + 135), { police:F.light, taille:7.5, couleur:GRISc }); });
  };
  /* devis général (bloc 46, 07.11.2026, Paulo : « voici à quoi devrait ressembler le DG pdf », [affaire D]-DG_TRAVAIL_20260417.pdf de l'ancien logiciel) : A4 paysage au papier des
     contrats ; pages du livret calculées par le moteur (ch02bBook : page de garde, information, récapitulatif à 2 chiffres, document principal, total), dessinées ici aux mesures
     relevées sur la référence : en-tête du tableau 8 pt entre deux filets, rangées de 15 pt, 1 et 2 chiffres en gras 10 pt, positions 9 pt, détails 8 pt, une rangée sur deux
     sur fond gris (232), filet noir au-dessus des CFC à 1 chiffre et du total ; textes trop longs coupés par « … ». o.livretDG = { couverture:{ titre, marge, rub:[[libellé, valeur]],
     sig:[titre] }, pages:[{ type 0 garde | 3, 4 information | 1, 2 tableau, titre, cols:[{ t, w, r }], rows:[{ c:[…], s }] }], st:{ s:{ z, b } }, zebra } */
  const contenuLivret = (cx) => {
    const D = o.livretDG, ORI = D.orientation === 'portrait' ? 'portrait' : 'paysage', H = PAP.format[ORI].h, T = (v) => H - v,   /* paysage (défaut) ou portrait (08.11.2026) : même papier, même logo, même pied */ GRIS = PDFLib.rgb(0.91, 0.91, 0.91), FIL = PDFLib.rgb(0.8, 0.8, 0.8);
    const NUIT = PDFLib.rgb(0, 0.2, 0.2745), FILN = PDFLib.rgb(0.847, 0.847, 0.831), GRT = PDFLib.rgb(0.439, 0.435, 0.435), BLANC = PDFLib.rgb(1, 1, 1);   /* bleu nuit #003346, filet #d8d8d4, gris #706F6F de la charte */
    const CC_ROUGE = PDFLib.rgb(0.741, 0.118, 0.259), CC_VERT = PDFLib.rgb(0.306, 0.42, 0.059);
    const ccCoul = v => v === 'rouge' ? CC_ROUGE : v === 'vert' ? CC_VERT : /^#[0-9a-f]{6}$/i.test(String(v)) ? PDFLib.rgb(parseInt(v.slice(1, 3), 16) / 255, parseInt(v.slice(3, 5), 16) / 255, parseInt(v.slice(5, 7), 16) / 255) : null;   /* r.cc : « rouge », « vert » ou « #rrggbb » (écritures du contrôle des coûts par type, 10.11.2026) */   /* rouge #BD1E42 de la charte, vert foncé #4E6B0F (lisible sur fond blanc) */
    const P = (t) => prep(t == null ? '' : t);
    const police = (s) => { const x = (D.st || {})[s] || {}; return { f: x.b ? F.bold : F.light, z: +x.z || 9 }; };
    const ell = (f) => aGlyphe(f, 0x2026) ? '…' : '...';
    /* texte coupé à la largeur de la cellule, fin « … » (comme l'original) */
    const ajuste = (t, f, z, w) => { let s = P(t); if(cx.largeur(s, f, z) <= w) return s; const e = ell(f); while(s && cx.largeur(s.trimEnd() + e, f, z) > w) s = s.slice(0, -1); return s ? s.trimEnd() + e : ''; };
    const page = (titre, sansNum) => {
      titreBrut = nettoyer(titre || titreDocument); titreDoc = maj(titreBrut);
      cx.nouvellePage(ORI); if(sansNum) cx.pages[cx.pages.length - 1].nonum = true;
    };
    /* page de garde : titre et marge d'approximation, rubriques soulignées, signatures (positions de la référence, mesurées depuis le haut) */
    const garde = (G) => {
      const XG = 124.4, XD2 = 485.5;
      const mg = G.marge ? ajuste(G.marge, F.bold, 12, 150) : '', lm = mg ? cx.largeur(mg, F.bold, 12) + 16 : 0;   /* marge limitée à 150 pt ; titre réduit jusqu'à 8 pt puis coupé : jamais l'un sur l'autre */
      let tz = 12; while(tz > 8 && cx.largeur(P(G.titre || ''), F.bold, tz) + lm > XD2 - XG) tz -= 0.25;
      cx.texte(ajuste(G.titre || '', F.bold, tz, XD2 - XG - lm), XG, T(152), { police:F.bold, taille:tz });
      if(mg) cx.texte(mg, XD2, T(152), { police:F.bold, taille:12, align:'d' });
      if(G.filtre) cx.texte(ajuste(G.filtre, F.regular, 8, XD2 - XG), XG, T(170), { police:F.regular, taille:8 });   /* montants partiels (filtre des ouvrages) */
      cx.ligne(XG, T(156.5), XD2, T(156.5));
      Array.from(G.rub || []).forEach((r, i) => { const y = 230 + i * 42;
        cx.texte(P(r[0]), XG, T(y), { police:F.regular, taille:8 }); cx.ligne(XG, T(y + 3.5), XD2, T(y + 3.5));
        cx.couper(P(r[1] || ''), F.light, 8, XD2 - XG).slice(0, 2).forEach((l, k) => cx.texte(l, XG, T(y + 15 + k * 10), { police:F.light, taille:8 })); });
      Array.from(G.sig || []).forEach((s, i) => { const y = 426 + i * 58;
        cx.texte(P(s), XG, T(y), { police:F.regular, taille:8 });
        cx.texte('Lieu, date', XG, T(y + 22), { police:F.light, taille:8 }); cx.ligne(XG + 50, T(y + 23), 296, T(y + 23));
        cx.texte('Tampon,', 312, T(y + 12), { police:F.light, taille:8 }); cx.texte('signature', 312, T(y + 22), { police:F.light, taille:8 }); cx.ligne(352, T(y + 23), XD2, T(y + 23)); });
    };
    /* tableau d'une page : x des colonnes depuis la marge gauche ; rangées de rh pt dès 125 pt du haut */
    const tableau = (pg) => {
      const X0 = !(pg.type === 3 || pg.type === 4) && D.x0Tab != null ? +D.x0Tab : D.x0 != null ? +D.x0 : cx.Z.x0, cols = Array.from(pg.cols || []),   /* tableaux : D.x0Tab (devis général : x 125.72) ; Information : D.x0 */   /* portrait : tableau à la marge de l'en-tête et du pied (x 28.35), comme le paysage */ rh = +D.rh || 15, info = pg.type === 3 || pg.type === 4, W = cols.reduce((s, c) => s + (+c.w || 0), 0);
      const dyR = !info ? Math.max(0, +pg.dy || 0) : 0;   /* récapitulatif : tableau descendu pour que son bas soit au bas du logo (pg.dy, calculé par le devis général, 10.11.2026) */
      const rT = !info && pg.recapTitre ? P(String(pg.recapTitre)) : '';   /* récapitulatif : titre « Récapitulatif » en gras blanc dans la bande, à la place de « Texte » (variante 2 choisie par Paulo parmi 5, 10.11.2026), en minuscules comme les autres titres de colonnes (« en minuscule », même jour) */
      const nuit = D.style === 'nuit' && !info, jPct = cols.findIndex(c => c.pct || /%/.test(String(c.t || '')));
      /* D.aligne : textes des colonnes à gauche sans retrait, à l'aplomb des colonnes du pied (CFC x 28.35 ; en portrait, Texte x 125.72) ; bandes et filets 2 pt plus à gauche */
      const al = D.aligne === true && !info, ins = al ? 0 : 2, XB = al ? X0 - 2 : X0, WB = al ? W + 2 : W;   /* variante « Bleu nuit » (choisie par Paulo le 08.11.2026) ; colonne [%] */
      const dI = info ? (+D.infoDx || 0) : 0;   /* page Information : contenu décalé (libellés et texte sur les 2e et 3e colonnes du pied) ; titre et filet à la marge */
      let x = X0 + dI; const pos = cols.map(c => { const r = { x, w:+c.w || 0, r:!!c.r }; x += r.w; return r; });
      if(info){ if(D.infoGarde){ cx.texte(P(String(D.infoTitre || 'Information').toUpperCase()), X0 + dI, T(101), { police:F.regular, taille:8 }); cx.ligne(X0 + dI, T(104.5), X0 + W + dI, T(104.5)); }   /* aligné sur les libellés (x 125.72) */   /* titre au dessin des rubriques de la page de garde : Regular 8 capitales, filet noir (Paulo, 08.11.2026) */
        else { cx.texte(P(D.infoTitre || 'Information'), X0, T(101), { police:F.regular, taille:+D.corpsTitres || 9 }); cx.ligne(X0, T(108.5), X0 + W + dI, T(108.5), { couleur:FIL }); } }   /* titre souligné d'un filet gris (modèle [affaire F]) */
      else if(nuit){   /* variante « Bleu nuit » : titres des colonnes en blanc sur une bande bleu nuit */
        cx.rect(XB, T(116.5 + dyR), WB, 16, { fond:NUIT });
        cols.forEach((c, j) => { const p = pos[j]; if(!p.w) return; const zc = +D.corpsTitres || 7.5, tit = rT && j === 1, fc = tit ? F.bold : F.regular, t = ajuste(tit ? rT : c.t, fc, zc, p.w - 4); cx.texte(t, p.r ? p.x + p.w - 2 : p.x + ins, T(111.2 + dyR), { police:fc, taille:zc, couleur:BLANC, align:p.r ? 'd' : 'g' }); });   /* titres des colonnes : D.corpsTitres (devis général : 8 pt) */
      }
      else {
        cx.ligne(X0, T(100.5 + dyR), X0 + W, T(100.5 + dyR));
        cols.forEach((c, j) => { const p = pos[j]; if(!p.w) return; const tit = rT && j === 1, fc = tit ? F.bold : F.light, t = ajuste(tit ? rT : c.t, fc, 8, p.w - 4); cx.texte(t, p.r ? p.x + p.w - 2 : p.x + 2, T(110 + dyR), { police:fc, taille:8, align:p.r ? 'd' : 'g' }); });
        cx.ligne(X0, T(116.5 + dyR), X0 + W, T(116.5 + dyR));
      }
      /* chiffres clés d'un récapitulatif (devis général, 10.11.2026 ; dessin = variante 5 « Dans la grille du tableau », choisie par Paulo parmi 5) : juste au-dessus de
         la bande, rangées de rh pt dans les colonnes du tableau — repère (VB, 2, 1–9) en bleu nuit dans la colonne CFC, libellé Light 8 à la colonne Texte, valeur Regular 8
         sur la colonne « à 1 chiffre » comme les montants, unité Light 7,5 grise dans la colonne [%], alignée à gauche (« CHF/m³ » qui n'y tient pas, en portrait : « CHF », le libellé
         dit « au m³ ») ; filet bleu nuit 0,75 au-dessus, filet gris 0,5 sous chaque rangée, sur toute la largeur du tableau ; dernière ligne de base à 20,77 pt du haut
         de la bande (ECART de la page de garde). pg.chiffres = [[repère, libellé, valeur, unité]] */
      if(!info && Array.isArray(pg.chiffres) && pg.chiffres.length){ const L = pg.chiffres, n = L.length, haut = 100.5 + dyR, jv = jPct > 0 ? jPct - 1 : pos.length - 1, zc = 8, zu = 7.5;
        const xR = pos[jv] ? pos[jv].x + pos[jv].w - 2 : X0 + W, pas = +rh || 15, y1 = haut - 20.77 - (n - 1) * pas;
        const pc = jPct >= 0 && jPct !== jv ? pos[jPct] : null, xU = pc ? pc.x + pc.w - 2 : 0, wUmax = pc ? pc.w - 2 - 4 : 0;   /* unité : dans la colonne [%], au moins 6 pt de la valeur */
        cx.rect(XB, T(y1 - 11) - 0.375, WB, 0.75, { fond:NUIT });
        /* unités alignées à gauche les unes sous les autres (Paulo, 10.11.2026 : « ajuster m³ à gauche de CHF »), la plus longue finissant au bord droit de la colonne [%] */
        const UN = L.map(d => { let u = P(d[3] || ''); if(pc && u && cx.largeur(u, F.light, zu) > wUmax && /^CHF\//.test(u)) u = 'CHF'; return u; });
        const xU0 = pc ? xU - Math.max(0, ...UN.map(u => u ? cx.largeur(u, F.light, zu) : 0)) : 0;
        L.forEach((d, i) => { const yy = y1 + i * pas, wv = cx.largeur(P(d[2]), F.regular, zc);
          if(pos[0] && d[0]) cx.texte(ajuste(d[0], F.regular, zc, pos[0].w - 4), pos[0].x + ins, T(yy), { police:F.regular, taille:zc, couleur:NUIT });
          if(pos[1]) cx.texte(ajuste(d[1], F.light, zc, Math.max(0, xR - wv - 12 - pos[1].x - ins)), pos[1].x + ins, T(yy), { police:F.light, taille:zc });
          const u = UN[i], wu = u ? cx.largeur(u, F.light, zu) : 0;
          if(pc){ cx.texte(P(d[2]), xR, T(yy), { police:F.regular, taille:zc, align:'d' }); if(u) cx.texte(u, xU0, T(yy), { police:F.light, taille:zu, couleur:GRT }); }
          else { if(u) cx.texte(u, xR, T(yy), { police:F.light, taille:zu, couleur:GRT, align:'d' }); cx.texte(P(d[2]), xR - (u ? wu + 4 : 0), T(yy), { police:F.regular, taille:zc, align:'d' }); }   /* sans colonne [%] : unité après la valeur */
          cx.rect(XB, T(yy + 4) - 0.25, WB, 0.5, { fond:FILN }); }); }
      /* pg.entete = { forme, nom, … } : titre d'un groupe au-dessus de la bande, le tableau étant descendu de pg.dy (rapport d'heures / de frais groupé par collaborateur,
         26.11.2026, Paulo : « mieux identifier le nom du collaborateur » ; présentation choisie parmi 5 essais) — forme « chap » : un collaborateur ; « fiche » : le
         récapitulatif */
      if(!info && pg.entete && nuit && pg.entete.forme === 'chap'){ const E = pg.entete, haut = 100.5 + dyR;   /* chapitre (variante 4) : « n | NOM » en capitales grasses entre deux filets noirs, puis une ligne d'information */
        cx.rect(XB, T(haut - 50) - 0.375, WB, 0.75, { fond:C.N }); cx.rect(XB, T(haut - 31) - 0.375, WB, 0.75, { fond:C.N });
        const tt = (E.num ? E.num + ' | ' : '') + String(E.nom || '').toLocaleUpperCase('fr'), t1 = ajuste(tt, F.bold, 10, W * 0.8); cx.texte(t1, X0, T(haut - 37), { police:F.bold, taille:10 });
        if(E.suite) cx.texte('(SUITE)', X0 + cx.largeur(t1, F.bold, 10) + 6, T(haut - 37), { police:F.light, taille:10, couleur:GRT });
        if(E.sous) cx.texte(ajuste(E.sous, F.light, 8, W), X0, T(haut - 17), { police:F.light, taille:8, couleur:GRT }); }
      else if(!info && pg.entete && nuit && pg.entete.forme === 'fiche'){ const E = pg.entete, haut = 100.5 + dyR, nom = ajuste(E.nom || '', F.bold, 18, W * 0.8);   /* fiche (variante 5) : nom en grand, puis les chiffres, chacun sous son trait */
        cx.texte(nom, X0, T(haut - 50), { police:F.bold, taille:18, couleur:NUIT });
        if(E.suite) cx.texte('suite', X0 + cx.largeur(nom, F.bold, 18) + 8, T(haut - 50), { police:F.light, taille:10, couleur:GRT });
        const CH = Array.from(E.chif || []), nc = Math.max(CH.length, +E.nc || 0), wc = nc ? W / nc : W;   /* nc : nombre de places (chiffres alignés sur une grille fixe, places vides à droite) */
        if(!CH.length) cx.rect(XB, T(haut - 41) - 0.25, WB, 0.5, { fond:FILN });
        else CH.forEach((d, k) => { const x1 = k ? X0 + k * wc : XB, x2 = k === nc - 1 ? XB + WB : X0 + (k + 1) * wc - 8; cx.rect(x1, T(haut - 41) - 0.25, x2 - x1, 0.5, { fond:FILN }); });   /* filet coupé : un trait par chiffre (26.11.2026) */
        CH.forEach((d, k) => { const xx = X0 + k * wc; cx.texte(P(String(d[0] || '').toLocaleUpperCase('fr')), xx, T(haut - 30), { police:F.regular, taille:6.5, couleur:GRT }); cx.texte(ajuste(d[1] || '', F.bold, 10, wc - 8), xx, T(haut - 16), { police:F.bold, taille:10 }); }); }
      let y = (info ? 121 : 122) + dyR;
      const RG = Array.from(pg.rows || []), plein = r => !!r && Array.from(r.c || []).some(v => String(v == null ? '' : v).trim()), det = r => { const x = String((r || {}).s || 'S'); return x === 'D' || x === 'X'; };
      /* Bleu nuit — bloc = une rangée de tête et ce qui la continue : ses lignes de calcul et son descriptif (D, X), la suite d'un texte passé à la ligne (k), ses ouvrages
         (rangée S à CFC vide) ; les rangées D / X vides (paragraphe vide d'un descriptif) n'interrompent pas le bloc, une rangée vide (E) le ferme. Un seul filet, sous la
         dernière rangée du bloc, bleu nuit si sa tête est un CFC à 1 chiffre (O, F), gris sinon (relecture du 08.11.2026). */
      const suiteDe = r => plein(r) && (det(r) || !!r.k || (String(r.s || 'S') === 'S' && !String((r.c || [])[0] == null ? '' : r.c[0]).trim()));
      const prochaine = i => { let j = i + 1; while(j < RG.length && !plein(RG[j]) && det(RG[j])) j++; return RG[j]; };
      let tete = 'S', enBloc = false, calDeb = null, calFin = null, dernierPlein = -1; RG.forEach((r, i) => { if(plein(r)) dernierPlein = i; });   /* dernière rangée écrite de la page : pas de filet gris dessous (Paulo, 08.11.2026 : « supprimer la ligne lorsqu'il n'y a plus de texte en dessous ») */
      const calT = r => !!(r && r.cal) && String(((r.c || [])[1]) == null ? '' : r.c[1]).trim() !== '';   /* rangée de calcul écrite dans la colonne Texte (relecture du 08.11.2026) */
      const CR = +D.calRetrait || 0;   /* hiérarchie « Filet de calcul » (devis général, variante E du 08.11.2026) : lignes de calcul (r.cal) en retrait derrière un filet vertical bleu nuit ; descriptif (X) et quantités (r.q) en italique, montants du calcul en italique */
      RG.forEach((r, i) => {
        const s = String(r.s || 'S'), pol = police(s), c = Array.from(r.c || []), pl = plein(r);
        if(pl && !(enBloc && suiteDe(r))) tete = s; enBloc = pl || (enBloc && det(r));
        if(D.zebra && !info && !nuit && i % 2 === 0) cx.rect(X0, T(y + rh), W, rh, { fond:GRIS });   /* une rangée sur deux (modèle [affaire F]) ; plus sur la page Information (demande de Paulo, 08.11.2026) */
        if(!info && !nuit && !r.k && (s === 'O' || s === 'F' || s === 'T') && pl) cx.rect(X0, T(y) - 0.375, W, 0.75, { fond:C.N });
        if(nuit && s === 'T' && pl) cx.rect(XB, T(y + rh), WB, rh, { fond:NUIT });   /* total : bande bleu nuit, texte blanc */
        /* Bleu nuit : un filet fin sous chaque position, après ses lignes de calcul et son descriptif (rien entre une position et ses détails) ; filet bleu nuit sous les CFC à 1 chiffre */
        if(nuit && pl && r.filet && suiteDe(prochaine(i)) && !(RG[i + 1] && RG[i + 1].k)) cx.rect(XB + (+D.filetDx || 0), T(y + rh) - 0.15, WB - (+D.filetDx || 0), 0.3, { fond:FILN });   /* r.filet : ligne claire sous une écriture, avant l'écriture suivante (contrôle des coûts, Paulo, 10.11.2026 : « ajoute les lignes claires horizontales ») */
        if(nuit && pl && s !== 'T' && tete !== 'T' && !suiteDe(prochaine(i))){ if(tete === 'O' || tete === 'F') cx.rect(XB, T(y + rh) - 0.375, WB, 0.75, { fond:NUIT }); else if(i < dernierPlein) cx.rect(XB, T(y + rh) - 0.25, WB, 0.5, { fond:FILN }); }   /* filets épaissis (Paulo, 08.11.2026 : « épaissir légèrement les lignes ») : gris 0,5 pt, bleu nuit 0,75 pt — en aplat, ligne() plafonne à 0,25 pt */
        const coul = !nuit ? undefined : s === 'T' ? BLANC : det(r) ? GRT : (s === 'O' || s === 'F') ? NUIT : undefined;   /* CFC à 2 chiffres (W) en noir (Paulo, 08.11.2026) */
        const base = y + rh - 4;
        cols.forEach((col, j) => { const p = pos[j], v = c[j]; if(!p.w || v == null || String(v) === '') return;
          let ext = 0; if(D.deborde === true && !p.r) for(let k = j + 1; k < pos.length && pos[k].w && (!pos[k].r || r.debR) && !String(c[k] == null ? '' : c[k]).trim(); k++) ext += pos[k].w;   /* r.debR : un texte peut aussi déborder sur les colonnes de montants vides (écritures et entreprises du contrôle des coûts, 10.11.2026) */   /* débordement sur les colonnes de texte vides à droite (D.deborde) ; le devis général passe ensuite à la ligne (dgOctets, etaler) : rien n'est coupé */
          const pf = info && r.lib ? F.light : info && j === 0 && cols.length > 1 ? F.bold : (r.cf && r.cf[j]) ? ({ r:F.regular, b:F.bold, l:F.light })[r.cf[j]] || pol.f : (r.ital && !info) ? F.lightItalic : (CR && !info && (s === 'X' || (r.cal && j === 1) || (r.cal && p.r))) ? F.lightItalic : pol.f;   /* r.ital : italique sans filet vertical ni retrait (écritures du contrôle des coûts, 10.11.2026) */   /* libellé du calcul aussi en italique (Paulo, 10.11.2026 : « italic ») */
          const rt = CR && r.cal && j === 1 && !info ? CR : 0;   /* Information : libellés en gras ; r.cf : graisse propre à une cellule (portrait : niveau d'un montant) */
          const cl = r.cc && r.cc[j] && s !== 'T' && ccCoul(r.cc[j]) ? ccCoul(r.cc[j]) : nuit && j === jPct && s !== 'T' && s !== 'W' && !det(r) ? NUIT : coul;   /* Bleu nuit : pourcentages en bleu nuit ; r.cc = couleur propre d'une cellule (contrôle des coûts, état du coût : rouge = dépassement, vert = économie, 10.11.2026) */
          const dispo = p.w - 2 - ins - rt + (cx.largeur(P(v), pf, pol.z) > p.w - 2 - ins - rt ? ext : 0), lw = cx.largeur(P(v), pf, pol.z);
          const zz = D.deborde === true && lw > dispo && (lw <= dispo * 1.08 || (p.r && /^[\s(−\-+A-Za-z]*[\d'’.,\s]+\)?$/.test(P(v)))) ? Math.max(p.r ? 5.5 : 0, pol.z * dispo / lw * 0.99) : pol.z;   /* × 0.99 : la mesure au corps réduit tombait parfois un rien au-dessus de dispo (arrondi) et ajuste ajoutait « ... » (« 2'803'691.... », relecture du 10.11.2026) */   /* écart de mesure de quelques points : corps à peine réduit plutôt que texte coupé ; un montant (colonne à droite) n'est jamais coupé par « … » : corps réduit jusqu'à 5,5 pt (10.11.2026) */
          const t = ajuste(v, pf, zz, dispo); if(t) cx.texte(t, p.r ? p.x + p.w - 2 : p.x + (info ? 0 : ins) + rt, T(base), Object.assign({ police:pf, taille:zz, align:p.r ? 'd' : 'g' }, cl ? { couleur:cl } : {})); });   /* Information : sans retrait, colonnes du pied */
        if(CR && !info && pos[1]){ if(calT(r)){ if(calDeb == null) calDeb = y; calFin = y; }
          if(!(r.cal && RG[i + 1] && RG[i + 1].cal)){ if(calDeb != null){ const h0 = (calFin + rh - 3) - (calDeb + 3); if(h0 > 0) cx.rect(pos[1].x + ins, T(calFin + rh - 3), 0.75, h0, { fond:NUIT }); } calDeb = calFin = null; } }   /* filet vertical bleu nuit 0,75 pt devant le calcul, à l'aplomb du texte, 3 pt en retrait en haut et en bas ; coupé en fin de page */
        if(info && !D.zebra && !D.style) cx.ligne(X0, T(y + rh + 0.5), X0 + W, T(y + rh + 0.5), { couleur:FIL });
        if(info && r.lib && pos[0]) cx.ligne(pos[0].x, T(y + rh - 0.5), pos[0].x + pos[0].w, T(y + rh - 0.5));   /* libellé souligné d'un filet, comme les rubriques de la page de garde (08.11.2026) */   /* page Information du Bleu nuit : ni grisé ni filets (demande du 08.11.2026) */
        y += rh; });
    };
    Array.from(D.pages || []).forEach(pg => {
      page(pg.titre, pg.type === 0);
      if(pg.type === 0){ if(D.couverture && D.couverture.edito) gardeEdito(cx, D.couverture, ORI); else garde(D.couverture || {}); } else tableau(pg);   /* devis général : page de garde du descriptif (08.11.2026) ; honoraires : l'ancienne */
    });
    if(!cx.pages.length) page(titreDocument, false);
    cx.y = cx.Z.bas;
  };
  /* ── Devis descriptif au dessin du descriptif du bureau (modèle [affaire C]_DESCRIPTIF_230619 ; Paulo, 08.11.2026 : « voici à quoi doit ressembler le descriptif,
     reproduis celui-ci ici ») — o.descDG = { couverture:{ statut, num, titre, sous, filtre, rub:[{ lib, nom, adr }], sig:[libellés] },
     items:[{ t:'h1'|'h2', n, txt, mt } | { t:'f', n, txt, mt, lignes:[{ k:'txt'|'sub'|'ouv'|'vide', txt, mt }] }], montants } (pt depuis le haut, portrait) ── */
  const contenuDescDG = (cx) => {
    const D = o.descDG || {}, H = PAP.format.portrait.h, T = (v) => H - v, P = (t) => prep(t == null ? '' : t), MT = !!D.montants;
    /* page de garde : variante 3 « Grand titre éditorial » (gardeEdito, commune avec le devis général) */
    cx.nouvellePage('portrait'); gardeEdito(cx, D.couverture || {}, 'portrait');
    /* corps — variante 5 « Sommaire et fiches » (choisie par Paulo le 08.11.2026 ; maquettes subgestion3/_backup_20261108_maquette_descriptif/) : bande bleu nuit
       « CFC · Désignation » (« Montant » avec la case) répétée sur chaque page ; CFC à 1 chiffre Bold bleu nuit + filet bleu nuit 0,75 ; CFC à 2 chiffres Bold noir ;
       chaque position à 3 chiffres et plus = fiche entre deux filets gris (un seul entre deux fiches) : numéro Regular bleu nuit à x 85, titre Regular noir à x 125.7,
       descriptif Light 7,5 interligne 9,5 jusqu'à x 460 ; montants à droite (x 510) seulement avec la case */
    const NUIT = PDFLib.rgb(0, 0.2, 0.2745), FILN = PDFLib.rgb(0.847, 0.847, 0.831), BLANC = PDFLib.rgb(1, 1, 1);
    const XA = 83, XB = 512.68, XNo = 85.04, XTx = 125.72, XD = 460, XR = 510.68, TOP = 100.5, BH = 14, Y0 = TOP + BH + 6, BAS2 = 760;
    const WTI = (MT ? 455 : XR) - XTx, WD = XD - XTx, fil = (yy, col, ep) => cx.rect(XA, T(yy) - ep / 2, XB - XA, ep, { fond:col });
    let y = 0, prev = 'band';
    const page = () => { cx.nouvellePage('portrait'); cx.rect(XA, T(TOP + BH), XB - XA, BH, { fond:NUIT });
      cx.texte('CFC', XNo, T(TOP + 9.6), { police:F.regular, taille:8, couleur:BLANC }); cx.texte('Désignation', XTx, T(TOP + 9.6), { police:F.regular, taille:8, couleur:BLANC });
      if(MT) cx.texte('Montant', XR - 2, T(TOP + 9.6), { police:F.regular, taille:8, couleur:BLANC, align:'d' }); y = Y0; prev = 'band'; };
    /* fiches préparées : lignes du titre, lignes du descriptif (texte, sous-titre, ouvrage, vide) */
    const prepF = (it) => { const tl = it.txt ? cx.couper(P(it.txt), F.regular, 8, WTI) : (it.n || it.mt ? [''] : []), L2 = [];   /* position sans désignation : une ligne de titre vide (numéro et montant posés, filet dessous) */
      (it.lignes || []).forEach(l => { if(l.k === 'vide'){ if(L2.length && !L2[L2.length - 1].vide) L2.push({ vide:true }); return; }
        const f = l.k === 'txt' ? F.light : F.regular; cx.couper(P(l.txt || ''), f, 7.5, l.k === 'ouv' && MT ? WTI : WD).forEach((m, i) => L2.push({ l:m, f, k:l.k, mt:i === 0 ? l.mt : '' })); });
      while(L2.length && L2[L2.length - 1].vide) L2.pop(); return { tl, L2 }; };
    const hTitre = (tl) => tl.length ? 3.5 + 10 * tl.length : 3.5, hLigne = (x) => x.vide ? 5 : 9.5;
    const hFiche = (F2) => hTitre(F2.tl) + (F2.L2.length ? 1 + F2.L2.reduce((t, x) => t + hLigne(x), 0) : 0) + 4;
    const nTx = (A) => A.reduce((t, x) => t + (x.vide ? 0 : 1), 0);   /* lignes de texte (les lignes vides ne comptent pas : relecture du 08.11.2026) */
    /* coupures permises d'une fiche (relecture du 08.11.2026) : devant une ligne de texte, 2 lignes au moins de chaque côté, plus de 4 lignes de texte en tout, et jamais juste
       après une tête (sous-titre en capitales ou ligne d'ouvrage suivis de leur texte) : une tête ne reste jamais seule en bas de page */
    const tete = (L, i, d = 0) => { const x = L[i]; if(!x || (x.k !== 'sub' && x.k !== 'ouv')) return false; const j = L.findIndex((q, n) => n > i && !q.vide); return j > 0 && (L[j].k === 'txt' || (d < 2 && L[j].k === 'sub' && tete(L, j, d + 1))); };   /* une tête suivie d'un sous-titre qui est lui-même une tête (« REZ-DE-CHAUSSÉE » puis « CUISINE ») reste avec lui ; au plus 3 têtes en chaîne */
    const points = (L) => { const nT = nTx(L), R = []; if(nT <= 4) return R; let f = 0, pv = -1;
      L.forEach((x, i) => { if(x.vide) return; if(f >= 2 && nT - f >= 2 && !(pv >= 0 && tete(L, pv))) R.push(i); f++; pv = i; }); return R; };
    const hDe = (L, a, b) => { while(b > a && L[b - 1].vide) b--; let h = 0; for(let i = a; i < b; i++) h += hLigne(L[i]); return h; };   /* lignes a à b − 1, sans le blanc final */
    const hDebut = (F2) => { const R = points(F2.L2); return hTitre(F2.tl) + 1 + hDe(F2.L2, 0, R.length ? R[0] : F2.L2.length) + 4; };   /* jusqu'à la première coupure permise */
    const hGarde = (F2) => points(F2.L2).length ? hDebut(F2) : hFiche(F2);   /* ce qu'une fiche exige sous son titre : son début si elle peut être coupée, sinon toute la fiche */
    const IT = Array.from(D.items || []).map(it => it.t === 'f' ? Object.assign({}, it, { F2:prepF(it) }) : it);
    const montant = (v, yb, f, c) => { if(MT && v) cx.texte(P(v), XR - 2, T(yb), Object.assign({ police:f, taille:8, align:'d' }, c ? { couleur:c } : {})); };
    const titreH = (it, yb, f, c) => { cx.texte(P(it.n || ''), XNo, T(yb), { police:f, taille:8, couleur:c }); cx.couper(P(it.txt || ''), f, 8, WTI).forEach((m, i) => cx.texte(m, XTx, T(yb + i * 10), { police:f, taille:8, couleur:c })); };
    const hH = (it, niv, avant) => avant + (niv === 1 ? 7.4 + 8 : 10 + 3) + (cx.couper(P(it.txt || ''), F.bold, 8, WTI).length - 1) * 10;
    /* titre de CFC gardé avec les titres qui le suivent et le début (ou toute) la fiche qui suit (relecture du 08.11.2026 : titre seul en bas de page) */
    const besoinTitre = (k, pr) => { const it = IT[k], niv = it.t === 'h1' ? 1 : 2, av = pr === 'band' ? 0 : niv === 1 ? 14 : (pr === 'h1' ? 4 : 10);
      let b = hH(it, niv, av); const s2 = IT[k + 1];
      if(s2 && s2.t === 'h2') b += besoinTitre(k + 1, it.t); else if(s2 && s2.t === 'f') b += hGarde(s2.F2);
      return b; };
    if(!IT.length) return;   /* devis sans position ni remarque : page de garde seule (pas de page vide numérotée) */
    /* sauts de page du document (10.11.2026) : D.sauts = clés des positions qui commencent une nouvelle page (n° CFC, sinon « · » + texte) ; D.carte (tableau fourni par
       l'appelant) reçoit la place de chaque position par page { p, cle, n, t, y, h, suite } pour le clic droit de l'aperçu */
    const SAUTS = new Set(Array.from(D.sauts || []).map(String)), CARTE = D.carte || null;
    const cle = (it) => String(it.n == null ? '' : it.n).trim() || ('·' + String(it.txt == null ? '' : it.txt).trim());
    const noter = (it, y0, y1, suite) => { if(CARTE) CARTE.push({ p:cx.pages.length - 1, cle:cle(it), n:String(it.n == null ? '' : it.n), t:String(it.txt == null ? '' : it.txt), y:y0, h:Math.max(8, y1 - y0), suite:!!suite }); };
    let libre = false;   /* suite de titres plus haute qu'une page : elle s'écoule, chaque titre gardé seulement avec ce qui le suit (relecture du 08.11.2026) */
    page();
    IT.forEach((it, idx) => {
      if(SAUTS.has(cle(it)) && prev !== 'band') page();   /* saut de page voulu avant cette position */
      if(it.t === 'h1' || it.t === 'h2'){ const niv = it.t === 'h1' ? 1 : 2;
        const av0 = prev === 'band' ? 0 : niv === 1 ? 14 : (prev === 'h1' ? 4 : 10), s2 = IT[idx + 1], bT = besoinTitre(idx, prev);
        if(prev !== 'h1' && prev !== 'h2') libre = bT > BAS2 - Y0;   /* tête de suite : la suite entière tient-elle sur une page ? */
        const besoin = libre ? hH(it, niv, av0) + (s2 && s2.t === 'h2' ? hH(s2, 2, it.t === 'h1' ? 4 : 10) : s2 && s2.t === 'f' ? hGarde(s2.F2) : 0) : bT;
        if(prev !== 'band' && y + besoin > BAS2) page();
        const av = prev === 'band' ? 0 : niv === 1 ? 14 : (prev === 'h1' ? 4 : 10), yb = y + av + 7.4, c = niv === 1 ? NUIT : C.N, yH = y + av - 1;
        titreH(it, yb, F.bold, c); montant(it.mt, yb, F.bold, c); const nl = cx.couper(P(it.txt || ''), F.bold, 8, WTI).length;
        if(niv === 1){ fil(yb + (nl - 1) * 10 + 4, NUIT, 0.75); y = yb + (nl - 1) * 10 + 8; } else y = y + av + 10 * nl + 3;
        noter(it, yH, y); prev = it.t; return; }
      /* fiche */
      const F2 = it.F2, H2 = hFiche(F2);
      if(prev !== 'band' && y + H2 > BAS2){ const coupable = points(F2.L2).length > 0 && y + hDebut(F2) <= BAS2; if(!coupable) page(); }
      if(prev !== 'f') fil(y, FILN, 0.5);
      let yy = y + 3.5, yP = y, suiteP = false;   /* partie de la fiche sur la page en cours (carte des clics) */
      F2.tl.forEach((m, i) => { const yb = yy + 7.4 + i * 10; if(i === 0){ cx.texte(P(it.n || ''), XNo, T(yb), { police:F.regular, taille:8, couleur:NUIT }); montant(it.mt, yb, F.regular); } cx.texte(m, XTx, T(yb), { police:F.regular, taille:8 }); });
      if(F2.tl.length) yy += 10 * F2.tl.length;
      if(F2.L2.length) yy += 1;
      /* fiche coupée à une coupure permise seulement (points), quand ce qui va jusqu'à la coupure suivante (ou la fin de la fiche) ne tient plus */
      const RP = points(F2.L2);
      F2.L2.forEach((x, i) => {
        if(x.vide){ yy += hLigne(x); return; }
        const r = RP.indexOf(i), coupe = r >= 0 && yy + hDe(F2.L2, i, r + 1 < RP.length ? RP[r + 1] : F2.L2.length) + 4 > BAS2;
        if(coupe){ const pv = F2.L2[i - 1], yf = pv && pv.vide ? yy - hLigne(pv) : yy; fil(yf + 4, FILN, 0.5); noter(it, yP, yf + 4, suiteP); page(); fil(y, FILN, 0.5); yy = y + 3.5; yP = y; suiteP = true; }   /* filet fermé en bas de page (sans le blanc qui précède), rouvert sous la bande */
        cx.texte(x.l, XTx, T(yy + 7.0), { police:x.f, taille:7.5 }); if(MT && x.mt) cx.texte(P(x.mt), XR - 2, T(yy + 7.0), { police:F.light, taille:7.5, align:'d' });
        yy += hLigne(x); });
      y = yy + 4; fil(y, FILN, 0.5); noter(it, yP, y, suiteP); prev = 'f'; });
  };
  /* ── décompte « Grand chiffre » (variante 2 choisie par Paulo le 14.11.2026 pour le bon de paiement et l'arrêté de compte du contrôle des coûts : « appliquer la
     version 2 pour le moment » ; maquettes : subgestion3/_backup_20261114_maquette_bon_arrete/) — o.decompte = { etat, num, titre, no,
       chiffre:{ lib, sous (texte ou parties), monnaie, montant },
       blocs:[ { t:'rub', lib, wp, lignes:[{ x, f:'l'|'r'|'b', z, g (gris), d (texte à droite), p (préfixe gris), p2, x2 (seconde moitié de la ligne) }] }
             | { t:'tab', lib, large (dès la colonne des libellés : le libellé tient lieu de titre à la 1re colonne ; lib1 : libellé sur sa propre ligne, la 1re colonne garde son titre), cols:[{ t (titre, « \n » = deux lignes), r (à droite), flex (colonne de texte), g (gris), w }], rows:[{ c:[… texte, ou lignes [{ t, f, g }] dans la colonne de texte], s }] }
             | { t:'par', lib, x }   — chaque bloc : fin (gardé avec les signatures) ],
       sig:[{ lib, nom, adr }] (deux ou trois) }.
     Rangées d'un tableau, s : '' ligne, 'p' palier (gras), 'q' Regular, 't' total (gras, filet noir dessus), 'i' gris (information, arrondi), 'h' intertitre, 'v' espace.
     Page (portrait, papier des contrats) : colonne de x 125.72 (2e colonne du pied) à 510.68 (trait du numéro de page) ; filet noir de 1 pt à 100 pt du haut, état en
     rouge à droite, numéro en Light 26, titre en Bold 26 (« N° … » à droite sur sa ligne), filet, puis le chiffre : libellé en capitales, ligne grise, montant en
     Bold 26 précédé de la monnaie ; rubriques séparées par des filets gris : libellé en capitales à x 125.72, contenu dès x 222.98 (3e colonne du pied), interligne
     12,5 ; tableaux dans la colonne du contenu (largeurs d'après les valeurs, colonne de texte passée à la ligne, titres en gris 7 pt) ; signatures en deux colonnes,
     en bas de la première page, alignées sur le bas du logo (sur une page de suite : à 40 pt sous le texte). Deux pages si nécessaire (Paulo, 14.11.2026) : un tableau coupé reprend son libellé « (suite) » et ses titres ; un total ne
     part jamais seul ; les blocs « fin » restent avec les signatures. ── */
  const contenuDecompte = (cx) => {
    const D = o.decompte || {}, H = PAP.format.portrait.h, T = (v) => H - v, P = (t) => prep(t == null ? '' : t);
    const GRISc = PDFLib.rgb(0.4392, 0.4353, 0.4353), FILc = PDFLib.rgb(0.847, 0.847, 0.831), ROUGEc = PDFLib.rgb(0.741, 0.118, 0.259);
    const X0 = 125.72, X1 = 510.68, XV = 222.98, W = X1 - X0, WV = X1 - XV, LW = XV - X0 - 8, HAUT = 100, BAS = H - 89.245, PAS = 12.5;
    const bar = (y, ep, col, a, b) => cx.rect(a == null ? X0 : a, T(y + ep), (b == null ? X1 : b) - (a == null ? X0 : a), ep, { fond:col });   /* filet : haut à y */
    const dB = (h, z) => (h - z) / 2 + 0.7785 * z;   /* du haut d'une ligne de hauteur h à sa ligne de base, corps z */
    const pol = (f) => f === 'b' ? F.bold : f === 'r' ? F.regular : f === 'i' ? F.lightItalic : F.light;
    const reduit = (t, f, z, w) => Math.min(z, z * w / Math.max(1, cx.largeur(t, f, z)));   /* corps réduit si le texte dépasse la largeur */

    /* tête de la première page ; renvoie le y (depuis le haut) où commencent les rubriques */
    const tete = () => {
      bar(HAUT, 1, C.N);
      if(D.etat){ const st = cx.maj(P(D.etat)), ws = cx.largeur(st, F.regular, 7.5), yb = HAUT + 7 + dB(8, 7.5);
        cx.texte(st, X1, T(yb), { police:F.regular, taille:7.5, couleur:ROUGEc, align:'d' }); cx.rect(X1 - ws - 4 - 5, T(yb) + 0.2, 5, 5, { fond:ROUGEc }); }
      let y = HAUT + 17; const num = P(D.num || ''), tit = cx.maj(P(D.titre || '')), no = P(D.no || '');
      if(num){ cx.texte(num, X0, T(y + dB(29, 26)), { police:F.light, taille:reduit(num, F.light, 26, W) }); y += 29; }
      if(tit || no){ const wNo = no ? cx.largeur(no, F.regular, 9) + 14 : 0;
        if(tit) cx.texte(tit, X0, T(y + dB(29, 26)), { police:F.bold, taille:reduit(tit, F.bold, 26, W - wNo) });
        if(no) cx.texte(no, X1, T(y + dB(29, 26)), { police:F.regular, taille:9, align:'d' }); y += 29; }
      y += 11; bar(y, 0.75, C.N); y += 0.75;
      const G = D.chiffre || {}, mt = P(G.montant || ''), mo = P(G.monnaie || ''), zM = mt ? reduit(mt, F.bold, 26, W * 0.62) : 26;
      const wM = mt ? cx.largeur(mt, F.bold, zM) : 0, wMo = mt && mo ? cx.largeur(mo, F.light, 8) + 6 : 0;
      const wS = Math.max(110, W - wM - wMo - 16), sous = [];   /* parties réunies par « · » tant qu'elles tiennent sur la ligne ; sinon à la ligne suivante */
      (Array.isArray(G.sous) ? Array.from(G.sous) : G.sous ? [G.sous] : []).map(P).filter(Boolean).forEach(t => { const d = sous.length ? sous[sous.length - 1] + ' · ' + t : null;
        if(d && cx.largeur(d, F.light, 8) <= wS) sous[sous.length - 1] = d; else cx.couper(t, F.light, 8, wS).forEach(l => sous.push(l)); });
      sous.length = Math.min(sous.length, 4);
      const hL = 11 * ((G.lib ? 1 : 0) + sous.length), bas = y + 12 + Math.max(hL, 25);
      let yl = bas - hL;
      if(G.lib){ cx.texte(cx.maj(P(G.lib)), X0, T(yl + dB(11, 7.5)), { police:F.regular, taille:7.5 }); yl += 11; }
      sous.forEach(l => { cx.texte(l, X0, T(yl + dB(11, 8)), { police:F.light, taille:8, couleur:GRISc }); yl += 11; });
      if(mt){ const yb = bas - 25 + dB(25, 26); cx.texte(mt, X1, T(yb), { police:F.bold, taille:zM, align:'d' });
        if(mo) cx.texte(mo, X1 - wM - 6, T(yb), { police:F.light, taille:8, couleur:GRISc, align:'d' }); }
      y = bas + 10; bar(y, 0.75, C.N); return y + 0.75;
    };

    /* rangées d'une rubrique simple : une par ligne de texte (h, draw(y du haut de la rangée)) */
    const rangeesRub = (b) => { const R = [], wp = +b.wp || 40, pw = (t) => t != null ? Math.max(wp, cx.largeur(P(t), F.light, 8) + 6) : 0;   /* préfixe gris : wp, ou sa largeur + 6 s'il est plus long */
      const une = (l) => { const z = +l.z || 8, f = pol(l.f), col = l.g ? GRISc : C.N, d = l.d != null && String(l.d) !== '' ? P(l.d) : '';
        const px = l.p != null ? P(l.p) : null, x0 = XV + pw(l.p);
        if(l.p2 != null || l.x2 != null){   /* deux moitiés sur une ligne si elles tiennent (la seconde au milieu, ou plus à droite), sinon l'une sous l'autre */
          const t1 = P(l.x == null ? '' : l.x), t2 = P(l.x2 == null ? '' : l.x2), w1 = pw(l.p) + cx.largeur(t1, f, z), w2 = pw(l.p2) + cx.largeur(t2, f, z);
          let xM = XV + Math.max(Math.round(WV / 2), w1 + 12); if(xM + w2 > X1) xM = X1 - w2;
          if(xM < XV + w1 + 8){ une({ p:l.p, x:l.x, f:l.f, z:l.z, g:l.g }); une({ p:l.p2, x:l.x2, f:l.f, z:l.z, g:l.g }); return; }
          R.push({ h:PAS, draw:(y) => { const yb = T(y + dB(PAS, z));
            if(px) cx.texte(px, XV, yb, { police:F.light, taille:8, couleur:GRISc }); if(t1) cx.texte(t1, x0, yb, { police:f, taille:z, couleur:col });
            if(l.p2 != null) cx.texte(P(l.p2), xM, yb, { police:F.light, taille:8, couleur:GRISc }); if(t2) cx.texte(t2, xM + pw(l.p2), yb, { police:f, taille:z, couleur:col }); } });
          return; }
        const wd = d ? cx.largeur(d, f, z) + 10 : 0, L = l.x != null && String(l.x) !== '' ? cx.couper(P(l.x), f, z, X1 - x0 - wd) : [''];
        L.forEach((t, k) => R.push({ h:PAS, draw:(y) => { const yb = T(y + dB(PAS, z));
          if(!k && px) cx.texte(px, XV, yb, { police:F.light, taille:8, couleur:GRISc });
          if(t) cx.texte(t, x0, yb, { police:f, taille:z, couleur:col });
          if(!k && d) cx.texte(d, X1, yb, { police:f, taille:z, couleur:col, align:'d' }); } })); };
      Array.from(b.lignes || []).forEach(une);
      return R; };
    /* paragraphe : lignes de 10,5 pt ; jamais une ligne seule en haut ou en bas d'une page */
    const rangeesPar = (b) => cx.couper(P(b.x || ''), F.light, 8, WV).map((t, k, A) => ({ h:10.5, lie:k === 1 || (k > 0 && k === A.length - 1),
      draw:(y) => { if(t) cx.texte(t, XV, T(y + dB(10.5, 8)), { police:F.light, taille:8 }); } }));
    /* tableau : largeur des colonnes d'après leurs valeurs, la colonne de texte (flex) prend le reste et passe à la ligne ; corps réduit si elle devient trop étroite */
    const rangeesTab = (b) => { const cols = Array.from(b.cols || []), rows = Array.from(b.rows || []), n = cols.length, R = [], XT = b.large ? X0 : XV, WT = X1 - XT;   /* large : dès la colonne des libellés */
      if(n && !cols.some(c => c.flex)) cols[0] = Object.assign({}, cols[0], { flex:true });
      const tit = cols.map((c, j) => c.t && !(b.large && b.lib && !b.lib1 && !j) ? String(c.t).split('\n').map(P) : []), nT = Math.max(0, ...tit.map(t => t.length));   /* tableau large : le libellé de la rubrique tient lieu de titre à la première colonne */
      const fS = (s) => s === 'p' || s === 't' ? F.bold : (s === 'q' || s === 'h') ? F.regular : F.light;
      let z = 8, GT = 9, ws = [];
      for(;;){ GT = z >= 8 ? 9 : 7;
        ws = cols.map((c, j) => c.flex ? 0 : Math.max(+c.w || 0, ...tit[j].map(l => cx.largeur(l, F.light, 7)), ...rows.map(r => (r.s === 'h' || r.s === 'v' || Array.isArray((r.c || [])[j])) ? 0 : cx.largeur(P((r.c || [])[j]), fS(r.s), z))) + GT);
        const wf = WT - ws.reduce((a, v) => a + v, 0);
        if(wf >= 74 || z <= 6.5){ if(wf < 40) cx.alerte('Décompte : tableau « ' + (b.lib || '') + ' » plus large que la colonne'); cols.forEach((c, j) => { if(c.flex) ws[j] = Math.max(40, wf); }); break; }
        z -= 0.5; }
      const xs = []; { let a = XT; ws.forEach(w => { xs.push(a); a += w; }); }
      /* gouttière d'une colonne fixe : à sa gauche si elle suit la colonne de texte, à sa droite si elle la précède (n° de CFC devant le bénéficiaire) */
      const jF = cols.findIndex(c => c.flex), avant = (j) => jF >= 0 && j < jF;
      const xDe = (j) => cols[j].r ? xs[j] + ws[j] - (avant(j) ? GT : 0) : xs[j] + (cols[j].flex || avant(j) ? 0 : GT);
      if(b.large && b.lib && b.lib1) R.push({ h:PAS, tete:true, avec:true, draw:() => {} });   /* lib1 : le libellé sur sa propre ligne, au-dessus des titres */
      if(nT) R.push({ h:(nT - 1) * 8.5 + PAS, tete:true, avec:true, draw:(y) => tit.forEach((L, j) => L.forEach((l, k) =>
        cx.texte(l, xDe(j), T(y + (nT - L.length + k) * 8.5 + dB(PAS, 7)), { police:F.light, taille:7, couleur:GRISc, align:cols[j].r ? 'd' : 'g' }))) });
      else if(b.large && b.lib && !b.lib1) R.push({ h:PAS, tete:true, avec:true, draw:() => {} });   /* tableau large sans titres : la première ligne est celle du libellé */
      let nd = 0;
      rows.forEach((r, ri) => { const s = r.s || '', c = r.c || [];
        if(s === 'v'){ R.push({ h:5, draw:() => {} }); return; }
        const f = fS(s), dh = s === 't' ? 3 : (s === 'h' && nd) ? 4 : 0, pv = ri > 0 ? (rows[ri - 1].s || '') : '';
        const plein = (v) => Array.isArray(v) ? v.length > 0 : !!P(v);
        const cells = cols.map((cl, j) => { const v = c[j]; let wd = ws[j];
          if(cl.flex) for(let k = j + 1; k < n && !plein(c[k]); k++) wd += ws[k];   /* une cellule de texte déborde sur les cellules vides qui la suivent */
          if(Array.isArray(v)) return Array.from(v).flatMap(l => { const fl = l && l.f ? pol(l.f) : f;   /* cellule à plusieurs lignes { t, f, g } : police et gris par ligne */
            return cx.couper(P(l && l.t), fl, z, wd - 2).filter(t => t !== '').map(t => ({ t, f:fl, g:!!(l && l.g) })); });
          const t = P(v); if(!t) return []; if(!cl.flex) return [{ t, f, g:false }];
          return cx.couper(t, f, z, wd - 2).map(x => ({ t:x, f, g:false })); });
        const nL = Math.max(1, ...cells.map(L => L.length));
        R.push({ h:nL * PAS + dh, lie:s === 't' || (s === 'i' && pv === 't') || nd === 1, avec:s === 'h', draw:(y) => {
          if(s === 't') bar(y + 1.5, 0.5, C.N, XT, X1);
          cells.forEach((L, j) => L.forEach((x, k) => cx.texte(x.t, xDe(j), T(y + dh + k * PAS + dB(PAS, z)),
            { police:x.f, taille:z, couleur:(x.g || s === 'i' || (cols[j].g && s !== 'p' && s !== 't')) ? GRISc : C.N, align:cols[j].r ? 'd' : 'g' }))); } });
        nd++; });
      return R; };

    const libDe = (b, suite) => b.lib ? cx.couper(cx.maj(P(b.lib + (suite ? ' (suite)' : ''))), F.regular, 7.5, LW) : [];
    const BL = Array.from(D.blocs || []).map(b => ({ b, lab:libDe(b), R:b.t === 'tab' ? rangeesTab(b) : b.t === 'par' ? rangeesPar(b) : rangeesRub(b) })).filter(X => X.R.length || X.lab.length);
    const hBloc = (X) => 0.5 + 6 + Math.max(X.lab.length * PAS, X.R.reduce((a, r) => a + r.h, 0)) + 5.5;
    /* signatures : libellé, nom et adresse, place pour écrire, filet, « Lieu, date » et « Signature, tampon » */
    const SG = Array.from(D.sig || []).slice(0, 3), CW = (W - 16 * (Math.max(2, SG.length) - 1)) / Math.max(2, SG.length);   /* deux ou trois colonnes (ordre de paiement : architecte, direction des travaux, maître de l'ouvrage) */
    const SL = SG.map(s => [].concat(String(s.nom || '').trim() ? cx.couper(P(s.nom), F.regular, 8, CW).map(t => ({ t, f:F.regular })) : [],
      String(s.adr || '').trim() ? cx.couper(P(s.adr), F.light, 8, CW).map(t => ({ t, f:F.light })) : []));
    const nSL = Math.max(0, ...SL.map(L => L.length)), hSig = (esp) => 14 + nSL * 11.5 + esp + 0.5 + 11;

    let y = 0, premier = true;
    const page = () => { cx.nouvellePage('portrait'); bar(HAUT, 1, C.N); y = HAUT + 1; premier = true; };
    cx.nouvellePage('portrait'); y = tete();
    let iFin = BL.length; while(iFin > 0 && BL[iFin - 1].b.fin) iFin--;
    BL.forEach((X, bi) => {
      /* blocs de fin : gardés avec les signatures (jamais une page avec les seules signatures) */
      if(bi === iFin && SG.length && !premier){ const need = BL.slice(bi).reduce((a, q) => a + hBloc(q), 0) + 10 + hSig(30);
        if(y + need > BAS && HAUT + 1 + need <= BAS) page(); }
      const R = X.R, TT = R.filter(r => r.tete), hT = TT.reduce((a, r) => a + r.h, 0); let i = 0, suite = false;
      for(;;){
        const y0 = y + (premier ? 0 : 0.5) + 6, dispo = BAS - 5.5 - y0 - (suite ? hT : 0);
        let j = i, h = 0; while(j < R.length && h + R[j].h <= dispo + 0.01){ h += R[j].h; j++; }
        if(j < R.length){ let k = j; while(k > i && (R[k].lie || R[k - 1].avec)) k--;   /* coupure permise : pas avant une rangée liée, pas après un titre */
          if(k === i){ if(!premier){ page(); continue; } k = Math.max(j, i + 1); }   /* page neuve : on avance quand même */
          j = k; }
        else if(!i && !premier && y0 + X.lab.length * PAS > BAS - 5.5){ page(); continue; }
        if(!premier) bar(y, 0.5, FILc);
        libDe(X.b, suite).forEach((l, k) => cx.texte(l, X0, T(y0 + k * PAS + dB(PAS, 7.5)), { police:F.regular, taille:7.5 }));
        let yy = y0; if(suite) TT.forEach(r => { r.draw(yy); yy += r.h; });
        for(let k = i; k < j; k++){ R[k].draw(yy); yy += R[k].h; }
        y = Math.max(yy, y0 + libDe(X.b, suite).length * PAS) + 5.5; premier = false;
        i = j; if(i >= R.length) break; page(); suite = true; }
    });
    if(SG.length){ let esp = 42;
      if(y + 14 + hSig(esp) > BAS){ if(y + 10 + hSig(30) <= BAS) esp = Math.max(30, BAS - y - 10 - hSig(0)); else page(); }
      /* première page : signatures en bas, alignées sur le bas du logo (maquette) ; page de suite : à 40 pt sous le texte qu'elles valident (jamais plus bas que le logo) */
      const top = cx.pages.length > 1 ? Math.min(BAS - hSig(esp), y + 40) : BAS - hSig(esp);
      SG.forEach((s, i) => { const a = X0 + i * (CW + 16), bx = a + CW; let yy = top;
        cx.texte(cx.maj(P(s.lib || '')), a, T(yy + dB(11.5, 7.5)), { police:F.regular, taille:7.5 }); yy += 14;
        SL[i].forEach(l => { cx.texte(l.t, a, T(yy + dB(11.5, 8)), { police:l.f, taille:8 }); yy += 11.5; });
        yy = top + 14 + nSL * 11.5 + esp; bar(yy, 0.5, C.N, a, bx);
        cx.texte('Lieu, date', a, T(yy + 0.5 + dB(11, 7)), { police:F.light, taille:7, couleur:GRISc });
        cx.texte('Signature, tampon', a + Math.round(CW * 0.4), T(yy + 0.5 + dB(11, 7)), { police:F.light, taille:7, couleur:GRISc }); }); }
  };
  /* ══ DÉBUT — PV MO (piste PV, 15.11.2026) ══════════════════════════════════════════════════════════════════════════════
     Procès-verbal de la séance avec le maître de l'ouvrage (demande de Paulo : « adapter pv mo avec le style de pv de chantier, exemple de pv mo »).
     Mise en page relevée sur l'exemple du bureau, de la famille des PV de chantier : en-tête à quatre lignes en première page (PROCÈS-VERBAL, projet,
     référence, lieu et date), à deux lignes ensuite ; titre Bold 10 et numéro à droite ; date à gauche, lieu et heure à droite ; tableau des
     participants (filets de 0,5 pt autour des titres, de 0,25 pt entre les rangées) ; rubriques numérotées entre deux filets de 0,5 pt ; points
     numérotés n.m en Light 8 (interligne 9,6), puces en retrait ; responsable et délai en gris dans la colonne de droite quand il y en a.
     o.pvmo = { entete, projet, ref, date, titre:[lignes], num, infoG:[…], infoD:[…], participants:{ tit:[6], rows:[[6]] },
       sections:[{ n, t, pts:[{ n, x, r }] }] } — textes déjà prêts. L'en-tête ordinaire du papier n'est pas dessiné (sansEntete) ; pied, logo et
     numérotation « n | total » restent ceux du papier. */
  const contenuPvMo = (cx) => {
    const D = o.pvmo || {}, H = PAP.format.portrait.h, T = (v) => H - v, P = (t) => prep(t == null ? '' : t);
    const X0 = 85.04, X1 = 510.19, XN = 89.04, XT = 115.97, XP = 121.64, XPT = 130.14, XR = 446.46, FIN = 505.7;
    const BAS = 752, PAS = 9.6, ESP = 15.64, TOPT = 96.68, TOPS = 102.05, COL = [47.48, 66.61, 63.07, 42.52, 94.96, 110.5];
    const bar = (y, ep, a, b) => cx.rect(a, T(y) - ep / 2, b - a, ep, { fond:C.N });   /* filet plein, centré sur y (depuis le haut) */
    const une = (t, f, z, w) => { let r = t; if(cx.largeur(r, f, z) <= w) return r; while(r.length > 1 && cx.largeur(r.trimEnd() + '...', f, z) > w) r = r.slice(0, -1); return r.trimEnd() + '...'; };
    let prem = true;
    const page = () => { sansEntete = true; cx.nouvellePage('portrait'); sansEntete = false;
      const yb = prem ? 34.51 : 35.51, g = { police:F.light, taille:7.5, couleur:C.G };
      cx.texte(cx.maj(P(D.entete || 'Procès-verbal')), 28.38, T(yb), { police:F.bold, taille:7.5 }); cx.ligne(28.35, T(yb + 4.6), 36.85, T(yb + 4.6));
      if(prem){ let yy = yb;
        [D.projet ? une(cx.maj(P(D.projet)), F.light, 7.5, 480) : '', P(D.ref || ''), D.date ? cx.maj(P(D.date)) : ''].filter(Boolean).forEach((t, i, A) => {
          yy += 14; cx.texte(t, 28.38, T(yy), g); if(i < A.length - 1) cx.ligne(28.35, T(yy + 4.4), 36.85, T(yy + 4.4)); }); }
      else if(D.ref) cx.texte(P(D.ref), 28.38, T(yb + 14), g);
      prem = false; };
    page();
    /* titre et numéro, puis date à gauche, lieu et heure à droite */
    const num = P(D.num || ''), wNum = num ? cx.largeur(num, F.bold, 10) + 16 : 0, TT = [];
    Array.from(D.titre || []).map(t => cx.maj(P(t))).filter(Boolean).forEach(t => cx.couper(t, F.bold, 10, X1 - 85.09 - wNum).forEach(l => TT.push(l)));
    TT.forEach((t, i) => cx.texte(t, 85.09, T(196.64 + 14 * i), { police:F.bold, taille:10 }));
    if(num) cx.texte(num, 510.24, T(196.64), { police:F.bold, taille:10, align:'d' });
    let y = 196.64 + 14 * Math.max(0, TT.length - 1) + 41.28;
    const IG = Array.from(D.infoG || []).map(P).filter(Boolean), ID = Array.from(D.infoD || []).map(P).filter(Boolean);
    IG.forEach((t, i) => cx.texte(t, 85.04, T(y + 10 * i), { police:F.regular, taille:8 }));
    ID.forEach((t, i) => cx.texte(t, 510.38, T(y + 10 * i), { police:F.regular, taille:8, align:'d' }));
    y += 10 * Math.max(0, Math.max(IG.length, ID.length) - 1);
    /* participants */
    const PT = D.participants || {}, tit = Array.from(PT.tit || []), rows = Array.from(PT.rows || []), xc = []; COL.reduce((x, w, i) => { xc[i] = x; return x + w; }, X0);
    if(rows.length){ const yt = y + 34.85; bar(yt, 0.5, X0, X1);
      tit.forEach((t, i) => { if(i < COL.length) cx.texte(P(t), xc[i] + 4, T(yt + 11.64), { police:F.regular, taille:8 }); });
      bar(yt + 15.64, 0.5, X0, X1); let yr = yt + 15.64 + 16.53; cx.ligne(X0, T(yr), X1, T(yr));
      rows.forEach(r => { const R0 = Array.from(r || []), Z = [];
        /* un mot plus large que sa colonne (adresse de courriel) : corps réduit sur une ligne plutôt que coupé à la lettre */
        const L = COL.map((w, i) => { const t = P(R0[i] || ''), lt = cx.largeur(t, F.regular, 7); Z[i] = 7;
          if(t && !/\s/.test(t) && lt > w - 6 && 7 * (w - 6) / lt >= 5){ Z[i] = 7 * (w - 6) / lt; return [t]; }
          return cx.couper(t, F.regular, 7, w - 6); }), n = Math.max(1, ...L.map(a => a.length));
        if(yr + 10.68 + 8.4 * (n - 1) + 4 > BAS){ page(); yr = TOPS; cx.ligne(X0, T(yr), X1, T(yr)); }
        L.forEach((a, i) => a.forEach((t, k) => cx.texte(t, xc[i] + 4, T(yr + 10.68 + 8.4 * k), { police:F.regular, taille:Z[i] })));
        yr += 10.68 + 8.4 * (n - 1) + 4; cx.ligne(X0, T(yr), X1, T(yr)); });
      y = yr; }
    /* rubriques et points */
    const SEC = Array.from(D.sections || []), droite = SEC.some(S => Array.from(S.pts || []).some(p => P(p.r || '')));
    const WT = (droite ? XR - 6 : FIN) - XT, WP = (droite ? XR - 6 : FIN) - XPT;
    const lignesDe = (x) => { const out = [];
      P(x).split('\n').forEach(raw => { const m = /^\s*[•\-–—*]\s+(.*)$/.exec(raw);
        if(m) cx.couper(m[1], F.light, 8, WP).forEach((t, k) => out.push({ t, x:XPT, p:k === 0 }));
        else if(raw.trim() === ''){ if(out.length) out.push({ t:'', x:XT }); }
        else cx.couper(raw, F.light, 8, WT).forEach(t => out.push({ t, x:XT })); });
      while(out.length && out[out.length - 1].t === '') out.pop();
      return out; };
    let ys = y + 32.98;
    SEC.forEach(S => { const pts = Array.from(S.pts || []).map(p => ({ n:P(p.n || ''), r:P(p.r || ''), L:lignesDe(p.x) })).filter(p => p.L.length);
      if(ys + 15.64 + (pts.length ? ESP + PAS * Math.min(1, pts[0].L.length - 1) : 0) > BAS){ page(); ys = TOPS; }
      bar(ys, 0.5, X0, X1); cx.texte(P(S.n), XN, T(ys + 11.64), { police:F.bold, taille:8 });
      const tt = P(S.t || ''); cx.texte(tt, XT, T(ys + 11.64), { police:F.bold, taille:Math.min(8, 8 * (X1 - XT - 4) / Math.max(1, cx.largeur(tt, F.bold, 8))) });
      bar(ys + 15.64, 0.5, X0, X1);
      let yb = ys + 11.64;
      pts.forEach(pt => { let yk = yb + ESP;
        if(yk + PAS * Math.min(1, pt.L.length - 1) > BAS){ page(); yk = TOPT; }
        if(pt.n) cx.texte(pt.n, XN, T(yk), { police:F.light, taille:8 });
        if(pt.r) cx.texte(pt.r, X1 - 2, T(yk), { police:F.light, taille:7, couleur:C.G, align:'d' });
        pt.L.forEach((l, k) => { if(k){ yk += PAS; if(yk > BAS){ page(); yk = TOPT; } }
          if(l.p) cx.texte('•', XP, T(yk), { police:F.light, taille:8 });
          if(l.t) cx.texte(l.t, l.x, T(yk), { police:F.light, taille:8 }); });
        yb = yk; });
      ys = (pts.length ? yb : ys + 11.64) + 19.64; });
  };
  /* ══ FIN — PV MO ══ */
  /* ── contrat d'entreprise à la mise en page du bureau (15.11.2026, Paulo : « ajoute également la mise en page des contrats d'entreprises », modèle joint :
     contrat d'un lot, deux pages — document client, jamais dans le dépôt) — o.contratEnt = {
       rubriques:[{ lib, val }]                 Ouvrage, Maître de l'ouvrage, Architecte, Direction des travaux (libellé en capitales, filet, valeur dessous)
       cfc, lot                                  grand titre entre deux filets : n° CFC dans la marge (x 70), désignation du lot
       montants:[{ lib, mid, val, gras }]       libellé, précision à droite (« HT (après rabais) », « TVA incl. »), « Fr. », montant
       infos:[{ lib, val, gras }]               libellé à gauche, valeur à droite (Adjudicataire, Selon offre du, Confirmation du mandat le, Début des travaux…)
       signatures:[libellés], signaturesTitre   « SIGNATURE ET TAMPONS », un libellé et une ligne pointillée par signataire
       positions:{ tit:[4 titres], rows:[{ c:[texte, ouvrage ou taux, montant, montant], d1 (2e cellule à droite : taux), l2 (texte sur les deux premières colonnes), s:'' | 'v' (vide) | 'p' (filet noir
                   dessous) | 't' (gras, filet noir dessous) | 'h' (intertitre gras) }] }      2e page : tableau aux rangées alternées
       remarque                                  texte au bas de la 2e page ; clauses:[{ t:'sou'|'pu'|'txt', x, b }], clausesTitre : pages suivantes s'il y en a }
     Mesures relevées sur le modèle (pt depuis le haut, A4 portrait) et posées sur le papier des contrats : colonne de x 125.72 (2e colonne du pied) à 510.68 (trait
     du numéro de page) ; rubriques tous les 50 pt dès 120 (Regular 8 en capitales, filet 0,25 à +5,75, valeur Light 8 à +18) ; titre du lot en Bold 14 entre deux
     filets partant de x 70 ; lignes de montant au pas de 16 pt (filet à +5), ligne en gras 34 pt plus bas ; signatures au pas de 71 pt, pointillé (1 pt tous les
     5 pt, 0,75 d'épaisseur) 39 pt sous le libellé ; tableau dès 85 pt : colonnes 142,96 / 100 / 71 / 71, rangées de 15 pt en Light 9, titres en gras sur fond gris
     (234), filet noir de 1 pt sous les titres, sous « Total HT » et sous « Total TTC » ; remarque en Regular 8 à 620 pt (plus bas si le tableau y arrive).
     Rien n'est coupé : un texte trop long passe à la ligne et sa rangée grandit ; un tableau trop long continue sur la page suivante, titres répétés. ── */
  const contenuContratEnt = (cx) => {
    const D = o.contratEnt || {}, H = PAP.format.portrait.h, T = (v) => H - v, P = (t) => prep(t == null ? '' : t);
    const X0 = 125.72, X1 = 510.68, XC = 70, W = X1 - X0, BAS = H - 89.245, FONDc = PDFLib.rgb(0.918, 0.918, 0.918);
    const bar = (y, ep, a, b, col) => cx.rect(a == null ? X0 : a, T(y + ep), (b == null ? X1 : b) - (a == null ? X0 : a), ep, { fond:col || C.N });   /* filet : haut à y */
    const fil = (y, a) => bar(y, 0.25, a);
    const reduit = (t, f, z, w, min) => Math.max(min || 6, Math.min(z, z * w / Math.max(1, cx.largeur(t, f, z))));
    const lignesDe = (t, f, z, w) => { const R = []; String(t == null ? '' : t).replace(/\r/g, '').split('\n').forEach(par => { const L = cx.couper(P(par), f, z, w); if(L && L.length) L.forEach(l => R.push(l)); else R.push(''); });
      while(R.length && !String(R[R.length - 1]).trim()) R.pop(); return R; };

    /* parties à imprimer (15.11.2026, fenêtre du contrat : « page de garde », « contrat ») : D.parties = { garde, contrat }, toutes deux par défaut */
    const PT = D.parties || {}, pGarde = PT.garde !== false, pContrat = PT.contrat !== false;
    /* ── page 1 : rubriques, lot, montants, adjudicataire, offre et délais, signatures ── */
    if(pGarde){
    cx.nouvellePage('portrait');
    let y = 120, yv = 96;
    (Array.isArray(D.rubriques) ? Array.from(D.rubriques) : []).forEach(r => {
      cx.texte(cx.maj(P(r.lib)), X0, T(y), { police:F.regular, taille:8 }); fil(y + 5.75);
      const L = lignesDe(r.val, F.light, 8, W); yv = y + 18;
      (L.length ? L : ['']).forEach((l, i) => { if(i) yv += 10; cx.texte(l, X0, T(yv), { police:F.light, taille:8 }); });
      y = yv + 32; });
    let yt = yv + 24; fil(yt, XC);
    const cfc = P(D.cfc || ''), lot = P(D.lot || ''), zl = reduit(lot, F.bold, 14, W, 9), Ll = lot && cx.largeur(lot, F.bold, zl) > W + 0.5 ? cx.couper(lot, F.bold, 9, W) : [lot];
    if(cfc) cx.texte(cfc, XC, T(yt + 19), { police:F.bold, taille:reduit(cfc, F.bold, 14, X0 - XC - 6, 8) });
    Ll.forEach((l, i) => { if(l) cx.texte(l, X0, T(yt + 19 + i * 12), { police:F.bold, taille:Ll.length > 1 ? 9 : zl }); });
    yt += 26 + (Ll.length - 1) * 12; fil(yt, XC);
    const XM = 397, XF = 417.5, XD = X1 - 1;
    /* une ligne : libellé à gauche ; avec « mid » : précision, « Fr. » et montant ; sans : valeur à droite (à la ligne si elle ne tient pas) ; renvoie la dernière ligne de base */
    const rang = (r, yb) => { const f = r.gras ? F.bold : F.light, lib = P(r.lib), v = P(r.val == null ? '' : r.val);
      cx.texte(lib, X0, T(yb), { police:f, taille:8 });
      if(r.mid != null){ if(r.mid) cx.texte(P(r.mid), XM, T(yb), { police:f, taille:8, align:'d' });
        if(v){ cx.texte('Fr.', XF, T(yb), { police:f, taille:8 }); cx.texte(v, XD, T(yb), { police:f, taille:8, align:'d' }); } }
      else if(v){ const Lv = lignesDe(r.val, f, 8, Math.max(120, W - cx.largeur(lib, f, 8) - 14));
        Lv.forEach((l, i) => { if(i) yb += 10; cx.texte(l, XD, T(yb), { police:f, taille:8, align:'d' }); }); }
      fil(yb + 5); return yb; };
    let yb = null; const pas = (g) => { yb = yb == null ? yt + 39 : yb + g; };
    const M = Array.isArray(D.montants) ? Array.from(D.montants) : [], I = Array.isArray(D.infos) ? Array.from(D.infos) : [];
    M.forEach((r, i) => { pas(r.gras || (i && M[i - 1].gras) ? 34 : 16); yb = rang(r, yb); });
    I.forEach((r, i) => { pas(i === 0 || r.gras || I[i - 1].gras ? 34 : 16); yb = rang(r, yb); });
    const S = (Array.isArray(D.signatures) ? Array.from(D.signatures) : []).map(P).filter(Boolean);
    if(S.length){ let ys = (yb == null ? yt : yb) + 32;
      if(ys + 16 + 39 + (S.length - 1) * 38 > BAS + 6){ cx.nouvellePage('portrait'); ys = 120; }   /* trop de lignes au-dessus : signatures sur la page suivante */
      cx.texte(cx.maj(P(D.signaturesTitre || 'Signature et tampons')), X0 + 2, T(ys), { police:F.light, taille:8 }); fil(ys + 3);
      const y1 = ys + 16, pasS = S.length > 1 ? Math.max(38, Math.min(71, (BAS + 4 - y1 - 39) / (S.length - 1))) : 71, dp = Math.min(39, pasS - 10);
      S.forEach((t, i) => { const yl = y1 + i * pasS; cx.texte(cx.maj(t), X0, T(yl), { police:F.light, taille:8 });
        for(let x = X0 + 2; x < X1 - 0.5; x += 5) cx.rect(x, T(yl + dp + 0.75), 1, 0.75, { fond:C.N }); }); }
    }
    if(!pContrat) return;

    /* ── page 2 : positions, conditions et totaux ── */
    const TB = D.positions || {}, rows = Array.isArray(TB.rows) ? Array.from(TB.rows) : []; let yFin = null;
    if(rows.length){ const w0 = 142.96, w1 = 100, w2 = 71, c1 = X0 + w0, c2 = c1 + w1, c3 = c2 + w2, tit = Array.isArray(TB.tit) ? Array.from(TB.tit) : []; let yy = 0, k = 0;
      const tetes = () => { cx.nouvellePage('portrait'); yy = 85; cx.rect(X0, T(yy + 15), W, 15, { fond:FONDc });
        cx.texte(P(tit[0] || ''), X0 + 1.3, T(yy + 10), { police:F.bold, taille:9 }); cx.texte(P(tit[1] || ''), c1 + 1.3, T(yy + 10), { police:F.bold, taille:9 });
        cx.texte(P(tit[2] || ''), c3 - 1.5, T(yy + 10), { police:F.bold, taille:9, align:'d' }); cx.texte(P(tit[3] || ''), X1 - 1.5, T(yy + 10), { police:F.bold, taille:9, align:'d' });
        bar(yy + 14, 1); yy += 15; k = 0; };
      tetes();
      rows.forEach(r => { const c = Array.isArray(r.c) ? Array.from(r.c) : [], f = r.s === 't' || r.s === 'h' ? F.bold : F.light, vide = r.s === 'v';
        const L0 = vide ? [] : lignesDe(c[0], f, 9, (r.s === 'h' || r.l2 ? w0 + w1 : w0) - 4), L1 = vide || r.d1 || r.l2 || r.s === 'h' ? [] : lignesDe(c[1], f, 9, w1 - 4), n = Math.max(1, L0.length, L1.length), h = 15 + (n - 1) * 10;
        if(yy + h > BAS) tetes();
        if(k % 2) cx.rect(X0, T(yy + h), W, h, { fond:FONDc }); k++;
        L0.forEach((l, i) => cx.texte(l, X0 + 1.3, T(yy + 10 + i * 10), { police:f, taille:9 }));
        L1.forEach((l, i) => cx.texte(l, c1 + 1.3, T(yy + 10 + i * 10), { police:f, taille:9 }));
        if(!vide && r.d1 && c[1]) cx.texte(P(c[1]), c2 - 1.7, T(yy + 10), { police:f, taille:9, align:'d' });
        if(!vide && c[2]) cx.texte(P(c[2]), c3 - 1.5, T(yy + 10), { police:f, taille:9, align:'d' });
        if(!vide && c[3]) cx.texte(P(c[3]), X1 - 1.5, T(yy + 10), { police:f, taille:9, align:'d' });
        if(r.s === 'p' || r.s === 't') bar(yy + h - 1, 1);
        yy += h; });
      yFin = yy; }

    /* ── remarque (bas de la 2e page), puis clauses particulières s'il y en a ── */
    const rem = lignesDe(D.remarque || '', F.regular, 8, W);
    if(rem.length){ let yr;
      if(yFin == null){ cx.nouvellePage('portrait'); yr = 120; }
      else { yr = Math.max(yFin + 30, 620); if(yr + (rem.length - 1) * 10 > BAS) yr = yFin + 30; if(yr > BAS - 20){ cx.nouvellePage('portrait'); yr = 100; } }
      rem.forEach(l => { if(yr > BAS){ cx.nouvellePage('portrait'); yr = 100; } if(l) cx.texte(l, X0, T(yr), { police:F.regular, taille:8 }); yr += 10; }); }
    const CL = (Array.isArray(D.clauses) ? Array.from(D.clauses) : []).filter(b => b && String(b.x || '').trim());
    if(CL.length){ cx.nouvellePage('portrait'); let yc = 120;
      cx.texte(cx.maj(P(D.clausesTitre || 'Conditions particulières')), X0, T(yc), { police:F.regular, taille:8 }); fil(yc + 5.75); yc += 22;
      CL.forEach(b => { const t = String(b.t || 'txt'), f = t === 'sou' || b.b ? F.regular : F.light, ind = t === 'pu' ? 10 : 0, L = lignesDe(b.x, f, 8, W - ind);
        if(t === 'sou') yc += 8;
        if(t === 'sou' && yc + 11 * 3 > BAS){ cx.nouvellePage('portrait'); yc = 100; }   /* une rubrique ne reste pas seule en bas de page */
        L.forEach((l, i) => { if(yc > BAS){ cx.nouvellePage('portrait'); yc = 100; }
          if(t === 'pu' && i === 0) cx.texte('–', X0, T(yc), { police:F.light, taille:8 });
          if(l) cx.texte(t === 'sou' ? cx.maj(l) : l, X0 + ind, T(yc), { police:f, taille:8 }); yc += 11; });
        yc += t === 'sou' ? 2 : 3; }); }
  };


  /* ── procès-verbal de préadjudication (15.11.2026, Paulo : « ajoute une fenêtre d'option pour imprimer la page de garde, contrat, soumission, conditions générales,
     PV de préadjudication » ; modèle : le formulaire « Séance pré-adjudication » du bureau, six pages — document client, jamais dans le dépôt) — o.preadj = {
       cfc, lot                       grand titre entre deux filets, comme la première page du contrat
       sections:[{ t, rows:[ { lib, val }                        libellé à gauche, valeur à la colonne des valeurs ; valeur vide : pointillé pour écrire
                             | { lib, on:true|false|null, val }   question à cocher : cases Oui / Non à droite (case pleine = choisie), précision dessous
                             | { lib, duo:[[l1,v1],[l2,v2]] }     deux valeurs côte à côte (Début / Fin, du / au, Par cas / Par personne)
                             | { note }                           phrase d'information (Light 7,5 gris)
                             | { long, val }                      libellé puis texte libre dessous ; vide : deux lignes pointillées ] }],
       questions:{ t, lignes:[{ k:'h' intertitre | 'q' question (tiret) | 'r' réponse, x }] }, documents:{ t, lignes:[textes] },
       recap:{ t, tit:[4 titres], rows:[{ c:[libellé, offre reçue, dernières conditions, montant final], s:'' | 't' (gras, filet noir dessus) }], libre },
       declaration, lieu, date, signatures:[libellés] }
     Formulaire à remplir en séance : tout ce qui n'est pas saisi garde sa place (pointillés, cases vides). Papier des contrats, colonne de x 125.72 à 510.68 ; rubriques
     comme celles de la première page du contrat (Regular 8 en capitales sur filet), rangées au pas de 17 pt sur filet gris. Rien n'est coupé : un texte trop long passe
     à la ligne, une rangée ne se coupe pas entre deux pages, un titre de rubrique ne reste pas seul en bas de page. ── */
  const contenuPreadj = (cx) => {
    const D = o.preadj || {}, H = PAP.format.portrait.h, T = (v) => H - v, P = (t) => prep(t == null ? '' : t), A = (x) => Array.isArray(x) ? Array.from(x) : [];
    const X0 = 125.72, X1 = 510.68, XC = 70, W = X1 - X0, XV = X0 + 168, XV2 = X0 + 280, XO = X1 - 92, XN = X1 - 42, BAS = H - 89.245, HAUT = 100;
    const GF = PDFLib.rgb(0.8, 0.8, 0.8);
    let y = 0;
    const page = () => { cx.nouvellePage('portrait'); y = HAUT; };
    const place = (h) => { if(y + h > BAS) page(); };
    const fil = (yy, a) => cx.ligne(a == null ? X0 : a, T(yy), X1, T(yy));
    const filGris = (yy) => cx.ligne(X0, T(yy), X1, T(yy), { couleur:GF });
    const points = (yy, a, b) => { if(b - a > 6) cx.ligne(a, T(yy), b, T(yy), { tirets:[0.5, 2.5], couleur:C.G }); };
    const lignesDe = (t, f, z, w) => { const R = []; String(t == null ? '' : t).replace(/\r/g, '').split('\n').forEach(par => { const L = cx.couper(P(par), f, z, w); if(L && L.length) L.forEach(l => R.push(l)); else R.push(''); });
      while(R.length && !String(R[R.length - 1]).trim()) R.pop(); return R; };
    const caze = (x, yb, on, lib) => { cx.rect(x, T(yb + 1), 7, 7, { bord:C.N }); if(on) cx.rect(x + 1.7, T(yb - 0.7), 3.6, 3.6, { fond:C.N }); cx.texte(lib, x + 11, T(yb), { police:on ? F.regular : F.light, taille:8 }); };
    const titre = (t, h) => { place(22 + (h || 34)); if(y > HAUT) y += 12; cx.texte(cx.maj(P(t)), X0, T(y), { police:F.regular, taille:8 }); fil(y + 5.75); y += 21; };
    /* valeur après un petit libellé (« Début : … ») : libellé en Light, valeur en Regular, pointillé si vide */
    const paire = (x, xf, lib, val, yb) => { const l = P(lib) + ' :', wl = cx.largeur(l, F.light, 8) + 4, v = P(val || '');
      cx.texte(l, x, T(yb), { police:F.light, taille:8 });
      if(v){ const L = cx.couper(v, F.regular, 8, xf - x - wl); L.forEach((t, i) => cx.texte(t, x + wl, T(yb + i * 10), { police:F.regular, taille:8 })); return L.length; }
      points(yb + 1.5, x + wl, xf); return 1; };

    page(); y = 120;
    /* titre du lot, entre deux filets partant de la marge (comme le contrat) */
    { const cfc = P(D.cfc || ''), lot = P(D.lot || '');
      if(cfc || lot){ fil(y, XC); if(cfc) cx.texte(cfc, XC, T(y + 19), { police:F.bold, taille:Math.max(8, Math.min(14, 14 * (X0 - XC - 6) / Math.max(1, cx.largeur(cfc, F.bold, 14)))) });
        const L = cx.largeur(lot, F.bold, 14) > W ? cx.couper(lot, F.bold, 9, W) : [lot]; L.forEach((l, i) => { if(l) cx.texte(l, X0, T(y + 19 + i * 12), { police:F.bold, taille:L.length > 1 ? 9 : 14 }); });
        y += 26 + (L.length - 1) * 12; fil(y, XC); y += 30; } }

    A(D.sections).forEach(S => { const rows = A(S.rows); if(!rows.length) return; titre(S.t);
      rows.forEach(r => {
        if(r.note != null){ const L = lignesDe(r.note, F.light, 7.5, W); place(L.length * 9.5 + 6); L.forEach((l, i) => cx.texte(l, X0, T(y + i * 9.5), { police:F.light, taille:7.5, couleur:C.G })); y += L.length * 9.5 + 6; return; }
        if(r.long != null){ const L = lignesDe(r.val, F.regular, 8, W), n = L.length;
          /* champ vide en bas de page : une seule ligne pointillée plutôt qu'un libellé renvoyé seul à la page suivante */
          const court = !n && y + 46 > BAS && y + 28 <= BAS;
          place(n ? 14 + Math.min(n, 3) * 10 : court ? 28 : 46); cx.texte(P(r.long) + ' :', X0, T(y), { police:F.light, taille:8 }); y += 13;
          if(n){ L.forEach(l => { if(y > BAS){ page(); } if(l) cx.texte(l, X0, T(y), { police:F.regular, taille:8 }); y += 10; }); y += 3; filGris(y - 4); y += 9; }
          else if(court){ points(y + 2, X0, X1); y += 15; }
          else { points(y + 2, X0, X1); points(y + 18, X0, X1); y += 31; }
          return; }
        if(r.on !== undefined){ const L = lignesDe(r.lib, F.light, 8, XO - X0 - 14), V = r.val ? lignesDe(r.val, F.regular, 8, XO - X0 - 14) : [], n = L.length + V.length;
          place(n * 10 + 8); L.forEach((l, i) => cx.texte(l, X0, T(y + i * 10), { police:F.light, taille:8 }));
          V.forEach((l, i) => cx.texte(l, X0, T(y + (L.length + i) * 10), { police:F.regular, taille:8 }));
          caze(XO, y, r.on === true, 'Oui'); caze(XN, y, r.on === false, 'Non');
          y += (n - 1) * 10; filGris(y + 6); y += 17; return; }
        if(Array.isArray(r.duo)){ const L = lignesDe(r.lib, F.light, 8, XV - X0 - 10), d = Array.from(r.duo);
          place(Math.max(L.length, 2) * 10 + 8); L.forEach((l, i) => cx.texte(l, X0, T(y + i * 10), { police:F.light, taille:8 }));
          const n1 = d[0] ? paire(XV, XV2 - 10, d[0][0], d[0][1], y) : 1, n2 = d[1] ? paire(XV2, X1, d[1][0], d[1][1], y) : 1, n = Math.max(L.length, n1, n2);
          y += (n - 1) * 10; filGris(y + 6); y += 17; return; }
        { const L = lignesDe(r.lib, F.light, 8, XV - X0 - 10), V = lignesDe(r.val, F.regular, 8, X1 - XV), n = Math.max(L.length, V.length, 1);
          place(n * 10 + 8); L.forEach((l, i) => cx.texte(l, X0, T(y + i * 10), { police:F.light, taille:8 }));
          if(V.length) V.forEach((l, i) => cx.texte(l, XV, T(y + i * 10), { police:F.regular, taille:8 })); else points(y + 1.5, XV, X1);
          y += (n - 1) * 10; filGris(y + 6); y += 17; } }); });

    /* questions et précisions sur l'offre */
    const Q = D.questions || {}, QL = A(Q.lignes).filter(l => l && String(l.x || '').trim());
    if(Q.t){ titre(Q.t, 40);
      if(!QL.length){ for(let i = 0; i < 8; i++){ place(18); points(y + 2, X0, X1); y += 18; } y += 4; }
      QL.forEach(l => { const k = l.k || 'r', f = k === 'q' ? F.light : F.regular, ind = k === 'h' ? 0 : 12, L = lignesDe(k === 'h' ? cx.maj(P(l.x)) : l.x, f, 8, W - ind);
        if(k === 'h'){ y += 6; place(30); } else place(Math.min(L.length, 2) * 10 + 4);
        L.forEach((t, i) => { if(y > BAS) page(); if(k === 'q' && i === 0) cx.texte('–', X0, T(y), { police:F.light, taille:8 }); if(t) cx.texte(t, X0 + ind, T(y), { police:f, taille:8 }); y += 10; });
        y += k === 'q' ? 2 : 6; }); }
    const DC = D.documents || {}, DL = A(DC.lignes).map(P).filter(Boolean);
    if(DC.t && DL.length){ titre(DC.t, 20); DL.forEach(t => { const L = cx.couper(t, F.light, 8, W - 12); place(L.length * 10 + 2); cx.texte('–', X0, T(y), { police:F.light, taille:8 });
        L.forEach((x, i) => cx.texte(x, X0 + 12, T(y + i * 10), { police:F.light, taille:8 })); y += L.length * 10 + 2; }); y += 6; }

    /* récapitulatif de l'offre */
    const RC = D.recap || {}, RR = A(RC.rows);
    if(RC.t && RR.length){ const wc = 84, c3 = X1, c2 = X1 - wc, c1 = X1 - 2 * wc, wl = W - 3 * wc - 8, tit = A(RC.tit);
      titre(RC.t, 30 + Math.min(RR.length, 6) * 15);
      [[c1, tit[1]], [c2, tit[2]], [c3, tit[3]]].forEach(([x, t]) => { if(t) cx.texte(P(t), x - 1.5, T(y), { police:F.regular, taille:7.5, couleur:C.G, align:'d' }); });
      if(tit[0]) cx.texte(P(tit[0]), X0, T(y), { police:F.regular, taille:7.5, couleur:C.G }); fil(y + 5); y += 17;
      RR.forEach(r => { const c = A(r.c), g = r.s === 't', f = g ? F.bold : F.light, L = lignesDe(c[0], f, 8, wl), n = Math.max(1, L.length);
        place(n * 10 + 8); if(g) fil(y - 10.5);
        L.forEach((l, i) => cx.texte(l, X0, T(y + i * 10), { police:f, taille:8 }));
        [[c1, c[1]], [c2, c[2]], [c3, c[3]]].forEach(([x, t]) => { if(t) cx.texte(P(t), x - 1.5, T(y), { police:g ? F.bold : F.regular, taille:8, align:'d' }); });
        y += (n - 1) * 10; if(!g) filGris(y + 6); y += 17; });
      const LB = lignesDe(RC.libre || '', F.regular, 8, W); if(LB.length){ place(LB.length * 10 + 6); LB.forEach((l, i) => cx.texte(l, X0, T(y + i * 10), { police:F.regular, taille:8 })); y += LB.length * 10 + 6; } }

    /* déclaration, lieu et date, signatures */
    const DE = lignesDe(D.declaration || '', F.light, 8, W), SG = A(D.signatures).map(P).filter(Boolean);
    place(DE.length * 10 + 36 + (SG.length ? 78 : 0)); y += 14;
    DE.forEach((l, i) => cx.texte(l, X0, T(y + i * 10), { police:F.light, taille:8 })); y += DE.length * 10 + 18;
    paire(X0, X0 + W / 2 - 14, 'Lieu', D.lieu, y); paire(X0 + W / 2, X1, 'Date', D.date, y); y += 34;
    if(SG.length){ const g = 14, w = (W - g * (SG.length - 1)) / SG.length;
      SG.forEach((t, i) => { const x = X0 + i * (w + g); cx.texte(t + ' :', x, T(y), { police:F.light, taille:8 }); points(y + 40, x, x + w); }); y += 46; }
  };

  /* ── Page de garde des listes et rapports (29.11.2026, Paulo : « Oui, comme les autres » — comme le devis général, les listes du contrôle des coûts et le rapport
     d'heures) : page de garde éditoriale (gardeEdito) avec le titre du document en grand et, en rubriques, les champs des grilles libellé / valeur qui précèdent le
     premier tableau de la première section (Affaire, Date, Filtre, Maître d'ouvrage…) ; ces grilles et la grille de titre (titre du document et date, déjà dans
     l'en-tête) ne sont plus répétées au-dessus du tableau. Types de documents « listes et rapports » (LISTE_GARDE) ; jamais pour une lettre (adresse), une pièce
     signée (image de signature), un contrat, un bon, un procès-verbal. Exemplaire avec données (B7) : numéro et désignation de l'affaire (sous-titre de l'en-tête). ── */
  const LISTE_GARDE = /^(?:bankList|contactList|contactOwnerSheet|expensesReport|management[A-Za-z]+|projectList|staffList|time[A-Za-z]+|costControl(?:AwardList|Desc|EntrepreneurSummary|Estimate|GuaranteeList|Honorar|MutationsList|Overview|PaymentList)|costEstimate(?:Desc|Estimate|Honorar)|costPlanningDocument|devisPriceComparisonDesc|devisTendererList|project(?:MeetingItems|MemberList|PlanList|PlanRecipientList|PlanVersionList|PlanningAnalyzeProfitReport|ProjectCost|ProjectCostSummary|TaskList|TendererList|TimeLog|TimeLogStaff|TimeLogSummary))$/;
  const gardeListe = (secs, J) => {
    if(!LISTE_GARDE.test(String(o.type || '')) || !secs.length) return null;
    const bandes = s => tab(s && s.bands).filter(b => b && !b.isH).slice().sort(so);
    const toutes = secs.reduce((a, s) => a.concat(bandes(s)), []);
    if(!toutes.some(b => b.class === 'TableBand')) return null;
    if(toutes.some(b => b.class === 'TextBand' && b.c && (b.c.class === 'Image' || estAdresse(b)))) return null;
    const s0 = secs[0], env = J ? { section: s0, job: J } : { section: s0 }, sauf = new Set(), rub = [];
    let titreMs = null; const extra = [];
    /* cellule qui ne contient que la date du document (déjà dans l'en-tête du papier) */
    const seuleDate = x => { const ts = tab(x && x.ts).filter(Boolean), f = ts.filter(t => t.class === 'TextField'), n = f.length === 1 ? String(f[0].f || '') : '';
      return f.length === 1 && /^(date|reportDate)$/.test(n.slice(n.lastIndexOf('|') + 1)) && ts.every(t => t.class === 'TextField' || !/\S/.test(t.text || '')); };
    for(const b of bandes(s0)){
      /* valeur posée sous son libellé dans un bloc de texte à part (liste des notes de frais : « Total remboursable ») : reprise dans la rubrique */
      if(b.class === 'TextBand' && rub.length && !rub[rub.length - 1].ms.length && b.c && b.c.class !== 'Image' && !estAdresse(b)){
        const ms = morceauxTexte(b.c, env); if(!estVide(ms)){ ms.forEach(m => rub[rub.length - 1].ms.push(m)); sauf.add(b); continue; } }
      if(b.class !== 'GridBand') break;
      const cols = tab(b.cols).filter(Boolean), rows = tab(b.rows).filter(Boolean).slice().sort(so); if(!cols.length) break;
      const niv = styleDe(cols[0].textFont).niv || '';
      if(niv === 'chapitre' || niv === 'grand'){ if(titreMs || rows.length !== 1) break; const dd = tab(rows[0].data); titreMs = morceauxTexte(dd[0], env);
        /* autres cellules de la grille de titre (période, année, mois de référence, n°…) : sous le titre ; la date seule ne l'est pas */
        dd.slice(1).forEach(x => { if(seuleDate(x)) return; const ms = morceauxTexte(x, env); if(!estVide(ms)) extra.push(ms.map(m => m.t).join('').replace(/\s+/g, ' ').trim()); });
        sauf.add(b); continue; }
      if(!ETIQ.has(String(cols[0].textFont || ''))) break;
      /* libellé vide : la valeur continue la rubrique de la même colonne de libellés (« Responsable » puis son courriel sur la ligne suivante) */
      const suite = {};
      rows.forEach(r => { const d = tab(r.data); let cur = null;
        cols.forEach((c, j) => { const ms = morceauxTexte(d[j], env);
          if(ETIQ.has(String(c.textFont || ''))){ const lib = ms.map(m => m.t).join('').trim(); if(lib){ cur = { lib, ms: [] }; rub.push(cur); suite[j] = cur; } else cur = suite[j] || null; return; }
          if(cur && !estVide(ms)){ if(cur.ms.length) cur.ms.push({ t: '\n' }); ms.forEach(m => cur.ms.push(m)); } }); });
      sauf.add(b);
    }
    /* page de garde du modèle lui-même (section « Page de garde » sans tableau) qui ne se laisse pas réduire à des rubriques (blocs de texte, signatures :
       devis général) : elle reste la première page, à la nouvelle mise en page — pas de seconde page de garde */
    if(!bandes(s0).some(b => b.class === 'TableBand') && bandes(s0).some(b => !sauf.has(b))) return null;
    /* titre : celui du document ; ce qui le suit dans la grille de titre (« Liste des banques ‹ Entité › ») passe sous le titre */
    const tt = titreBrut, plein = titreMs ? titreMs.map(m => m.t).join('').replace(/\s+/g, ' ').trim() : '';
    const reste = plein && plein.toLowerCase().indexOf(tt.toLowerCase()) === 0 ? plein.slice(tt.length).trim() : (plein && plein !== tt ? plein : '');
    const sous = [reste].concat(extra).filter(Boolean).join(' · ');
    /* exemplaire d'une affaire : son numéro en grand (comme le devis et les listes du contrôle des coûts ; la désignation reste dans la rubrique « Affaire ») */
    let num = '';
    if(J && J.sousTitre){ const st0 = String(J.sousTitre), i = st0.indexOf(' - '); num = i > 0 ? st0.slice(0, i) : st0; }
    return { sauf, ori: orienter(s0), G: { edito: true, statut: '', num, titre: maj(tt), sous, info: '', filtre: '', marge: '', rub: rub.filter(r => r.ms.length), sig: [] } };
  };
  const contenu = (cx) => {
    if(o.pvmo){ contenuPvMo(cx); return; }   /* PV MO (piste PV, 15.11.2026) */
    if(o.preadj){ contenuPreadj(cx); return; }   /* procès-verbal de préadjudication (15.11.2026) */
    if(o.contratEnt){ contenuContratEnt(cx); return; }
    if(o.decompte){ contenuDecompte(cx); return; }
    if(o.descDG){ contenuDescDG(cx); return; }
    if(o.livretDG){ contenuLivret(cx); return; }
    if(o.cahier){ contenuCahier(cx); if(o.descriptif) contenuDescriptif(cx); return; }
    if(o.comparatif){ contenuComparatif(cx); return; }
    if(o.descriptif){ contenuDescriptif(cx); return; }
    if(Array.isArray(o.epreuve)){
      /* épreuve du papier : pages vides aux orientations demandées (zone utile tracée) */
      o.epreuve.forEach((ori, i) => {
        cx.nouvellePage(ori);
        cx.texte(titreDoc, cx.Z.x0, cx.Z.haut - 30, { police:F.bold, taille:8 });
        cx.texte('Page d’épreuve ' + (i + 1) + ' — ' + ori, cx.Z.x0, cx.Z.haut - 44, { police:F.light, taille:8 });
        /* repli de glyphes : caractères absents de Light et Bold */
        cx.texte('Repli Light : | @ _ " ² º · (U+00A0 :\u00A0:)', cx.Z.x0, cx.Z.haut - 58, { police:F.light, taille:8 });
        cx.texte('Repli Bold : | @ _ " ² º ·', cx.Z.x0, cx.Z.haut - 72, { police:F.bold, taille:8 });
      });
      return;
    }
    /* sections visibles, triées (svDpHTML) ; aucune visible : document vide d'une page */
    const secs = tab(rep && rep.sections).filter(s => s && s.isVisible !== false).slice().sort(so);
    /* B7. exemplaires avec données (o.jobs, préparés par l'app : sg3_impressions.js) : chacun sur ses pages, avec son titre, son
       sous-titre (affaire) et sa date dans l'en-tête, logo noir sur sa première page, numérotation propre « n | total » */
    tab(jobs).forEach((J, ji) => {
      if(J){
        titreBrut = nettoyer(J.titre != null && J.titre !== '' ? J.titre : titreDocument);
        titreDoc = maj(titreBrut); sousTitre = J.sousTitre ? maj(J.sousTitre) : (o.sousTitre ? maj(o.sousTitre) : '');
        ligneDate = maj(o.lieu || PAP.lieu) + ' - ' + dateFR(J.date || o.date);
        cx.job = ji; cx.debutJob = cx.pages.length;
      }
      const GL = gardeListe(secs, J);
      const sections = secs.map((s, si) => { const ori = orienter(s); return { ori, blocs: blocsSection(s, ori, J, si === 0 && GL ? GL.sauf : null) }; });
      if(!sections.length) sections.push({ ori: 'portrait', blocs: [] });
      const pages = paginer(sections);
      /* page de garde (listes et rapports) : comptée, sans numéro, logo noir ; le tableau suit sur les pages suivantes */
      if(GL){ cx.nouvellePage(GL.ori); cx.pages[cx.pages.length - 1].nonum = true; gardeEdito(cx, GL.G, GL.ori); }
      pages.forEach((p, i) => {
        cx.nouvellePage(p.ori);
        const info = { n: i + 1 + (GL ? 1 : 0), tot: pages.length + (GL ? 1 : 0) };
        p.items.forEach(it => { try{ it.b.dessiner(cx.page, it.y, info); }catch(e){ alerte('Dessin : ' + (e && e.message || e)); } });
      });
    });
  };

  /* exemplaires : o.jobs = [{ titre, titreChamp, sousTitre, date, V:{ « f\u0001s » : texte }, T:{ clé _sgk du tableau : { tete, cols, rows } },
     I:{ nom : image « data:image/png|jpeg;base64,… » } }] ; sans o.jobs : un seul passage, champs en repères (Documents Substances) */
  const titreDocument = titreBrut;
  const jobs = Array.isArray(o.jobs) && o.jobs.length ? o.jobs : [null];
  for(const J of jobs){
    if(!J || !J.I) continue;
    J.img = {};
    for(const k of Object.keys(J.I)){
      const s = String(J.I[k] || '');
      try{ J.img[k] = /^data:image\/png/i.test(s) ? await doc.embedPng(octets(s)) : (/^data:image\/jpe?g/i.test(s) ? await doc.embedJpg(octets(s)) : null); }
      catch(e){ alerte('Image « ' + k + ' » illisible : ' + (e && e.message || e)); }
    }
  }
  /* plans joints du cahier de soumission (bloc 44) : intégrés avant le dessin — première page d'un PDF, ou image PNG / JPEG */
  if(o.cahier && o.cahierFichiers){ ctx.annexes = {};
    for(const k of Object.keys(o.cahierFichiers)){ const by = o.cahierFichiers[k], ty = String(((o.cahier.annexes || {})[k] || {}).type || '');
      try{ if(/pdf/i.test(ty)){   /* première page, à sa zone visible (CropBox) et dans son sens d'affichage (/Rotate) */
          const src = await PDFLib.PDFDocument.load(by), p0 = src.getPage(0), cb = p0.getCropBox(), rot = (((p0.getRotation().angle || 0) % 360) + 360) % 360, q = rot === 90 || rot === 270;
          const pg = await doc.embedPage(p0, { left:cb.x, bottom:cb.y, right:cb.x + cb.width, top:cb.y + cb.height });
          ctx.annexes[k] = { obj:pg, w:q ? pg.height : pg.width, h:q ? pg.width : pg.height, page:true, rot:[90, 180, 270].includes(rot) ? rot : 0 }; }
        else { const im = /png/i.test(ty) ? await doc.embedPng(by) : await doc.embedJpg(by); ctx.annexes[k] = { obj:im, w:im.width, h:im.height, page:false }; } }
      catch(e){ alerte('Plan joint illisible : ' + (e && e.message || e)); } } }
  contenu(ctx);
  if(!ctx.pages.length) ctx.nouvellePage('portrait');

  /* ── Fin : numérotation « n | total » (le total n'est connu qu'ici), métadonnées, octets ── */
  /* par exemplaire (B7) : chaque lettre a sa propre numérotation ; sans o.jobs, un seul exemplaire (job 0) */
  const tot = {}, rang = {};
  ctx.pages.forEach(p => { tot[p.job] = (tot[p.job] || 0) + 1; });   /* page sans numéro (garde du devis général, bloc 46) : comptée, mais son numéro n'est pas écrit — la page 2 porte « 2 | n » (Paulo, 08.11.2026 : « commencer la numérotation par le 2 à la page 2 ») */
  /* o.numDebut / o.numTotal / o.numTotalPlus : pages d'un document assemblé (cahier de soumission : conditions puis cahier des charges, numérotation continue) */
  ctx.pages.forEach(p => { rang[p.job] = (rang[p.job] || 0) + 1; if(p.nonum) return; numeroter(p.page, rang[p.job] + (+o.numDebut || 0), +o.numTotal || (tot[p.job] + (+o.numTotalPlus || 0))); });
  doc.setTitle(titreDocument);
  doc.setAuthor('Substances Architectes');
  doc.setCreator(o.jobs ? 'SUBGestion' : 'SUBGestion — Documents Substances');
  doc.setProducer('SUBGestion');
  doc.setSubject(nettoyer(o.description || ''));
  return await doc.save();
}

/* ═══ 30 (suite). Documents Substances — l'écran de l'app : Bibliothèque ▸ Documents Substances (agent 5, 25.10.2026) ═══
   Décisions de Paulo : un seul endroit, dans le chapitre Bibliothèque, nommé « Documents Substances » ; papier et mise en page des documents
   validés (le rendu est celui de sgDsPdf ci-dessus, inchangé) ; texte identique ; les rangées « Total… » restent.
   - Exécuté SEULEMENT dans SUBGestion 3 (SG_DOM et VIEWS présents) : hors de l'app (banc d'essai), le fichier se charge sans effet et
     n'ajoute que sgDsPdf. Tout ce qui suit est dans un bloc (const) : rien d'autre ne devient global, sauf window.SGDS (état de l'écran).
   - Écran `nx-docsub`, première entrée (tuile principale) du chapitre Bibliothèque, dans la palette ⌘K ; droits = ceux de Bibliothèque ▸
     Documents types (`nxCan('tpl-documents')` : profil d'accès sgVueOk et droit « design » de l'ancien logiciel).
   - À gauche : les documents types (DS.T.modeledocument, langue « fr » ou vide — même filtre que tpl-documents), rangés par famille (règles
     par début du type, SGDS_REGLES : même classement que l'inventaire de l'atelier), recherche, filtre par jeu (0 Général, 1 Affaires,
     2 SUBSTANCES), nombre de documents ; clavier ↑ ↓ (document précédent / suivant), Entrée (Ouvrir), « / » (recherche).
   - À droite : bandeau jaune (nom, famille, titre, jeu, d'où le document est imprimé), chiffres (pages, format, champs à remplir, tableaux,
     taille), Ouvrir (visionneuse sgVisionneuse), Télécharger (.pdf, nom lisible), Imprimer ; aperçu des pages par pdf.js du cadre
     Facturation sur des canevas (pdf.destroy() après le rendu ; en Studio nocturne, les canevas sont soustraits à l'inversion par la règle
     commune des visuels).
   - PDF produit à la demande, gardé en mémoire (SGDS.cache, par document et par jour) : ressources du cadre Facturation (fxEnsure : pdf-lib,
     fontkit, polices Akkurat AKKU_*, gabarits OFFRE_TMPL et FA_TMPL), fonction recréée DANS le domaine du cadre (sinon pdf-lib refuse les
     tableaux d'un autre domaine) ; mêmes options que le banc d'essai (titre = reportTitle, date du jour, jeu, type, description).
   - Aucune écriture de données : seuls les réglages d'affichage sg3_docsub_sel (document choisi) et sg3_docsub_jeu (filtre) sont gardés
     dans localStorage (nxLS, try/catch). Styles : <style id="sg-docsub-css">, classes sgds-* (et bandeau / chiffres communs sgfh-*, nx-kpi). */
if(typeof SG_DOM!=='undefined'&&typeof VIEWS==='object'&&VIEWS){
  /* jeux de documents types (champ jeu) : libellé, abréviation de la pastille */
  const SGDS_JEUX={'0':['Général','GÉN'],'1':['Affaires','AFF'],'2':['SUBSTANCES','SUB']};
  const sgdsJeu=j=>{ const k=String(j==null?'':j); return SGDS_JEUX[k]||[k||'—',(k||'—').slice(0,3).toUpperCase()]; };
  /* familles, dans l'ordre de la liste ; règles par début du type (la première qui convient l'emporte) : [expression, famille, imprimé depuis] */
  const SGDS_FAMILLES=['Adresses','Affaires et maîtres d’ouvrage','Honoraires et factures','Contrats, encaissements et factures','Heures et notes de frais',
    'Heures et frais du projet','Équipe et temps de travail','Planification et marge','Séances et procès-verbaux','Projet : tâches et intervenants','Plans',
    'Lettres et courriers','Appels d’offres','Estimations et devis','Contrôle des coûts','Autres documents'];
  const SGDS_REGLES=[
    [/^(bankList|contact)/,'Adresses','Contacts'],
    [/^(managementBuilder|managementProject|projectList)/,'Affaires et maîtres d’ouvrage','Affaires ▸ listes, Administration'],
    [/^(projectContract|projectFeeCalculation|projectInvoice)/,'Honoraires et factures','Honoraires et factures (modèles repris)'],
    [/^management(Contracts|Invoice)/,'Contrats, encaissements et factures','Administration ▸ Facturation, Finances'],
    [/^(time|expensesReport)/,'Heures et notes de frais','Heures, Notes de frais'],
    [/^project(ProjectCost|TimeLog)/,'Heures et frais du projet','Administration ▸ Contrôle des heures / des frais'],
    [/^(managementStaff|managementTime|staff)/,'Équipe et temps de travail','Administration ▸ Équipe, RH'],
    [/^(managementPlanning|projectPlanningAnalyze)/,'Planification et marge','Administration ▸ Planification'],
    [/^projectMeeting/,'Séances et procès-verbaux','Projet ▸ séances'],
    [/^(projectMemberList|projectTask|projectTendererList)/,'Projet : tâches et intervenants','Projet ▸ tâches, intervenants'],
    [/^projectPlan(?!ning)/,'Plans','Projet ▸ plans'],
    [/^devis\w*Letter/,'Lettres et courriers','Appels d’offres ▸ soumissions'],
    [/^(projectDocument|projectNote)/,'Lettres et courriers','Projet ▸ notes et documents d’affaire'],
    [/^devis/,'Appels d’offres','Chantier ▸ Descriptifs & devis, Appels d’offres'],
    [/^(costEstimate|costPlanning)/,'Estimations et devis','Chantier ▸ Estimations, Calcul des coûts'],
    [/^costControl/,'Contrôle des coûts','Chantier ▸ Contrôle des coûts']];
  const sgdsFamille=d=>{ const r=SGDS_REGLES.find(x=>x[0].test(String(d.type||''))); return r?{t:r[1],imp:r[2]}:{t:'Autres documents',imp:''}; };
  const sgdsNorm=s=>String(s==null?'':s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  const sgdsNom=d=>String(d.description||(d.report&&d.report.reportTitle)||d.type||d.id||'Document');
  const sgdsFichier=d=>(sgdsNom(d)+' ('+sgdsJeu(d.jeu)[0]+')').normalize('NFC').replace(/[\\\/:*?"<>|\x00-\x1f]+/g,'-').replace(/\s+/g,' ').trim().slice(0,120)+'.pdf';
  const sgdsN=n=>String(n).replace(/\B(?=(\d{3})+(?!\d))/g,'’');
  const sgdsLs=(k,v)=>{ try{ if(v===undefined) return nxLS.get('sg3_docsub_'+k,null); nxLS.set('sg3_docsub_'+k,v); }catch(_){} return null; };
  const sgdsPermis=()=>{ try{ return typeof nxCan!=='function'||nxCan('tpl-documents'); }catch(_){ return false; } };
  const SGDS={ sel:sgdsLs('sel'), jeu:String(sgdsLs('jeu')||''), q:'', tok:0, att:null, docs:[], par:new Map(), cache:new Map(), res:null, w:null };
  window.SGDS=SGDS;

  /* ── documents types : même filtre que Bibliothèque ▸ Documents types ; tri par famille, nom, jeu ── */
  const sgdsCharger=()=>{ const L=Object.entries((DS.T&&DS.T.modeledocument)||{}).map(([id,v])=>Object.assign({},v,{id})).filter(v=>v.langue==='fr'||!v.langue);
    L.forEach(d=>{ d.fam=sgdsFamille(d); d.fi=SGDS_FAMILLES.indexOf(d.fam.t); });
    L.sort((a,b)=>a.fi-b.fi||sgdsNom(a).localeCompare(sgdsNom(b),'fr')||String(a.jeu).localeCompare(String(b.jeu))||String(a.id).localeCompare(String(b.id)));
    SGDS.docs=L; SGDS.par=new Map(L.map(d=>[String(d.id),d])); };
  const sgdsCherche=d=>{ if(!SGDS.q.trim()) return true; const t=sgdsNorm([sgdsNom(d),d.report&&d.report.reportTitle,d.fam.t,d.type].join(' '));
    return sgdsNorm(SGDS.q).split(/\s+/).filter(Boolean).every(x=>t.includes(x)); };
  const sgdsTableaux=d=>{ let n=0; const S=d.report&&Array.isArray(d.report.sections)?d.report.sections:[];
    S.forEach(s=>{ if(s&&s.isVisible!==false&&Array.isArray(s.bands)) s.bands.forEach(b=>{ if(b&&b.class==='TableBand') n++; }); }); return n; };

  /* ── PDF : ressources du cadre Facturation, fonction recréée dans son domaine, cache en mémoire ── */
  /* ressources d'un cadre Facturation refait depuis (« Actualiser », modification d'un autre poste, essai d'un profil) : reprises dans le nouveau — le code de l'ancien,
     retiré de la page, ne rend plus la main et aucun document ne se terminait plus (11.12.2026) */
  const sgdsRessources=()=>{ if(SGDS.w&&(SGDS.w.closed||SGDS.w!==FX.w)){ SGDS.res=null; SGDS.w=null; } return SGDS.res||(SGDS.res=(async()=>{ const w=await fxEnsure();
    if(!w||!w.PDFLib||!w.fontkit) throw new Error('pdf-lib ou fontkit absent du cadre Facturation.');
    const lire=n=>{ const v=w.eval('typeof '+n+'!=="undefined"?'+n+':null'); if(!v) throw new Error('ressource '+n+' absente du cadre Facturation.'); return v; };
    const copie=o=>w.JSON.parse(JSON.stringify(o||{}));
    const R={ PDFLib:w.PDFLib, fontkit:w.fontkit,
      polices:{ light:lire('AKKU_LIGHT'), regular:lire('AKKU_REGULAR'), bold:lire('AKKU_BOLD'), lightItalic:lire('AKKU_LIGHTITALIC') },
      gabarits:{ offre:lire('OFFRE_TMPL'), facture:lire('FA_TMPL') },
      styles:{ textstyleset:copie(DS.T&&DS.T.textstyleset), rowstyleset:copie(DS.T&&DS.T.rowstyleset) } };
    const fn=w.Function('return ('+sgDsPdf.toString()+')')();
    SGDS.w=w; return { w, R, fn }; })().catch(e=>{ SGDS.res=null; throw e; })); };
  SGDS.ressources=sgdsRessources;   /* aussi pour les impressions avec données (bloc 31, sg3_impressions.js) */
  const sgdsCle=d=>String(d.id)+'|'+diso(new Date());
  const sgdsProduire=async d=>{ const k=sgdsCle(d); if(SGDS.cache.has(k)) return SGDS.cache.get(k);
    const { w, R, fn }=await sgdsRessources(), auj=new Date(), journal=new w.Array(), t0=performance.now();
    const o={ titre:d.report&&d.report.reportTitle, date:new w.Date(auj.getFullYear(),auj.getMonth(),auj.getDate()), jeu:d.jeu, type:d.type, description:d.description, journal };
    const b=new Uint8Array(await fn(R,d.report||null,o));
    const x={ b, ms:Math.round(performance.now()-t0), alertes:Array.from(journal), info:null };
    if(SGDS.cache.size>=80) SGDS.cache.delete(SGDS.cache.keys().next().value);
    SGDS.cache.set(k,x); return x; };

  /* ── écran ── */
  const sgdsMsg=(t,txt,err)=>'<div class="sgds-msg'+(err?' err':'')+'"><b>'+nxE(t)+'</b>'+(txt?'<span>'+nxE(txt)+'</span>':'')+'</div>';
  const sgdsListe=w=>{ const L=SGDS.docs, Q=L.filter(sgdsCherche), F=Q.filter(d=>!SGDS.jeu||String(d.jeu)===SGDS.jeu);
    const ct=w.querySelector('.sgds-ct span'); ct.textContent=F.length===L.length?sgdsN(L.length)+' documents':sgdsN(F.length)+' sur '+sgdsN(L.length);
    const nb=j=>Q.filter(d=>!j||String(d.jeu)===j).length;
    w.querySelector('.sgds-jeux').innerHTML=[['','Tous'],...Object.keys(SGDS_JEUX).map(j=>[j,SGDS_JEUX[j][0]])]
      .map(([j,t])=>'<button type="button" data-jeu="'+j+'" class="'+(SGDS.jeu===j?'on':'')+'" title="'+nxE(j?'Jeu '+j+' — '+t:'Tous les jeux')+'">'+nxE(t)+'<small>'+nb(j)+'</small></button>').join('');
    let html='', fam=null;
    F.forEach(d=>{ if(d.fam.t!==fam){ fam=d.fam.t; html+='<div class="sgds-gt"><span>'+nxE(fam)+'</span><small>'+F.filter(x=>x.fam.t===fam).length+'</small></div>'; }
      const ti=d.report&&d.report.reportTitle, [jl,ja]=sgdsJeu(d.jeu);
      html+='<button type="button" class="sgds-it'+(String(d.id)===String(SGDS.sel)?' on':'')+'" data-id="'+nxE(d.id)+'" role="option" title="'+nxE(sgdsNom(d)+' — jeu '+jl+(ti&&ti!==sgdsNom(d)?' — titre : '+ti:''))+'">'
        +'<span class="sgt-ini">'+nxE(ja)+'</span><span class="sgt-nm"><b>'+nxE(sgdsNom(d))+'</b><small>'+nxE(ti&&ti!==sgdsNom(d)?ti:'Jeu '+jl)+'</small></span></button>'; });
    w.querySelector('.sgds-l').innerHTML=html||'<div class="sgds-vide">Aucun document ne correspond'+(SGDS.q.trim()?' à « '+nxE(SGDS.q.trim())+' »':'')+'.</div>'; };
  const sgdsTete=w=>{ const haut=w.querySelector('.sgds-haut'), d=SGDS.par.get(String(SGDS.sel));
    if(!d){ haut.innerHTML=''; return; }
    const x=SGDS.cache.get(sgdsCle(d)), inf=x&&x.info, ti=d.report&&d.report.reportTitle, [jl]=sgdsJeu(d.jeu);
    const meta=[ti&&ti!==sgdsNom(d)?'Titre : '+ti:'','Jeu '+jl,d.fam.imp?'Imprimé depuis : '+d.fam.imp:''].filter(Boolean).join(' · ');
    const btn=(fn,ico,t,cls,tt)=>'<button type="button" class="nx-btn sm'+(cls?' '+cls:'')+'" data-fn="'+fn+'" title="'+nxE(tt)+'">'+nxSvg(ico)+'<span>'+nxE(t)+'</span></button>';
    const no=inf?inf.ori:[], np=no.filter(o=>o==='portrait').length, nl=no.length-np;
    const fmt=!inf?'—':!nl?'Portrait':!np?'Paysage':'Mixte', fmtT=!inf?'':np+' page'+(np>1?'s':'')+' en portrait, '+nl+' en paysage';
    const kpi=(l,v,t,cls,u)=>'<div class="nx-kpi" title="'+nxE(t)+'"><div class="l">'+nxE(l)+'</div><div class="v'+(cls?' '+cls:'')+'">'+nxE(v)+(u?'<small>'+nxE(u)+'</small>':'')+'</div></div>';
    haut.innerHTML='<div class="sgfh-tete"><div class="sgfh-id"><span class="sgfh-ini">'+nxE(typeof nxIni==='function'?nxIni(sgdsNom(d)):sgdsNom(d).slice(0,2).toUpperCase())+'</span>'
      +'<div class="sgfh-nm"><div class="lb">'+nxE('Documents Substances · '+d.fam.t)+'</div><h2>'+nxE(sgdsNom(d))+'</h2><div class="sgfh-meta">'+nxE(meta)+'</div></div></div>'
      +'<div class="sgfh-per sgds-btns">'+btn('ouvrir','pdf','Ouvrir','pri','Ouvrir le PDF dans la visionneuse (Entrée)')+btn('telecharger','import','Télécharger','','Enregistrer le PDF : '+sgdsFichier(d))
      +btn('imprimer','print','Imprimer','','Imprimer le PDF')+'</div></div>'
      +'<div class="nx-kpis sgfh-kp">'+kpi('Pages',inf?inf.pages:'—','Nombre de pages du PDF')+kpi('Format A4',fmt,fmtT||'Format des pages','txt')
      +kpi('Champs à remplir',inf?inf.champs:'—','Repères ‹ … › : les valeurs (projet, adresse, montants…) que le document reçoit à l’impression')
      +kpi('Tableaux',sgdsTableaux(d),'Tableaux du document type')+kpi('Taille du PDF',x?Math.max(1,Math.round(x.b.length/1024)):'—','Poids du fichier PDF','',x?'Ko':'')+'</div>'; };
  /* aperçu : pages rendues par pdf.js du cadre Facturation sur des canevas, l'une sous l'autre */
  /* pages d'un PDF dessinées dans « ap » (canevas pdf.js, polices de CETTE page) ; actuel() faux = abandon (autre document choisi entre-temps) ;
     → { pages, ori, champs } — partagé par Documents Substances, Documents types et les modèles de la Bibliothèque (SGDS.pages, 29.11.2026) */
  const sgdsPages=async(ap,octets,actuel)=>{ let pdf=null; const W=(await sgdsRessources()).w;
    try{
      if(typeof W.offreLoadPdfJs!=='function') throw new Error('pdf.js indisponible dans le cadre Facturation.');
      await W.offreLoadPdfJs(); if(!actuel()) return null;
      pdf=await W.pdfjsLib.getDocument({ data:new W.Uint8Array(octets), ownerDocument:document }).promise;
      const pages=[]; for(let n=1;n<=pdf.numPages;n++) pages.push(await pdf.getPage(n));
      if(!actuel()) return null;
      const larg=Math.max(...pages.map(p=>p.getViewport({ scale:1 }).width)), dispo=Math.max(240,ap.clientWidth-48);
      const s=Math.max(.35,Math.min(1.3,dispo/larg)), dpr=Math.min(2,window.devicePixelRatio||1), ori=[]; let champs=0;
      ap.innerHTML='';
      for(let i=0;i<pages.length;i++){ const p=pages[i], v1=p.getViewport({ scale:1 }), pays=v1.width>v1.height, vp=p.getViewport({ scale:s*dpr });
        ori.push(pays?'paysage':'portrait');
        const cv=h('canvas',{ 'aria-label':'Page '+(i+1)+' sur '+pages.length }); cv.width=Math.round(vp.width); cv.height=Math.round(vp.height);
        cv.style.width=Math.round(v1.width*s)+'px';
        ap.append(h('figure',{ class:'sgds-pg' },cv,h('figcaption',{},'Page '+(i+1)+' sur '+pages.length+' · '+(pays?'paysage':'portrait'))));
        await p.render({ canvasContext:cv.getContext('2d'), viewport:vp, intent:'print' }).promise;
        try{ const tc=await p.getTextContent(); tc.items.forEach(t=>{ champs+=(String(t.str||'').match(/‹/g)||[]).length; }); }catch(_){}
        if(!actuel()) return null; }
      return { pages:pages.length, ori, champs };
    } finally { if(pdf){ try{ await pdf.destroy(); }catch(_){} } } };
  const sgdsApercu=async(w,d,tok)=>{ const ap=w.querySelector('.sgds-ap');
    try{
      if(!SGDS.cache.has(sgdsCle(d))) ap.innerHTML=sgdsMsg(SGDS.w?'Mise en page du document…':'Préparation du papier Substances…',SGDS.w?'':'Polices Akkurat, gabarits des contrats et factures, logo.');
      const x=await sgdsProduire(d); if(tok!==SGDS.tok) return;
      const inf=await sgdsPages(ap,x.b,()=>tok===SGDS.tok); if(!inf) return;
      x.info=inf;
      if(String(SGDS.sel)===String(d.id)) sgdsTete(w);
    }catch(e){ console.error(e); if(tok===SGDS.tok) ap.innerHTML=sgdsMsg('Le document n’a pas pu être affiché.',String(e&&e.message||e),true); } };
  const sgdsChoisir=(w,id,o)=>{ o=o||{}; const d=SGDS.par.get(String(id)); if(!d) return;
    SGDS.sel=String(d.id); sgdsLs('sel',SGDS.sel);
    w.querySelectorAll('.sgds-it').forEach(x=>x.classList.toggle('on',x.dataset.id===SGDS.sel));
    if(o.voir){ const it=[...w.querySelectorAll('.sgds-it')].find(x=>x.dataset.id===SGDS.sel); if(it) it.scrollIntoView({ block:'nearest' }); }
    sgdsTete(w); clearTimeout(SGDS.att); const tok=++SGDS.tok;
    if(!SGDS.cache.has(sgdsCle(d))) w.querySelector('.sgds-ap').innerHTML=sgdsMsg(SGDS.w?'Mise en page du document…':'Préparation du papier Substances…');
    SGDS.att=setTimeout(()=>sgdsApercu(w,d,tok),o.vite?0:130); };
  const sgdsVoisin=(w,pas)=>{ const L=[...w.querySelectorAll('.sgds-it')]; if(!L.length) return;
    const i=L.findIndex(x=>x.dataset.id===String(SGDS.sel)), j=i<0?(pas>0?0:L.length-1):Math.max(0,Math.min(L.length-1,i+pas));
    if(j!==i) sgdsChoisir(w,L[j].dataset.id,{ voir:true }); };
  /* actions : Ouvrir (visionneuse), Télécharger, Imprimer (visionneuse puis impression) */
  const sgdsAction=async(quoi,d)=>{ d=d||SGDS.par.get(String(SGDS.sel)); if(!d) return;
    try{ const x=await sgdsProduire(d), b=new Blob([x.b],{ type:'application/pdf' }), nom=sgdsFichier(d);
      if(quoi==='telecharger'){ const u=URL.createObjectURL(b), a=h('a',{ href:u, download:nom }); document.body.append(a); a.click();
        setTimeout(()=>{ URL.revokeObjectURL(u); a.remove(); },3000); toast('« '+nom+' » téléchargé.'); return; }
      const fen=sgVisionneuse(b,nom);
      if(quoi==='imprimer'&&fen&&fen.imprimer) fen.imprimer();   /* fenêtre des fichiers à lecteur de l'app (bloc 48, 08.11.2026) */
    }catch(e){ console.error(e); toast('Le document n’a pas pu être produit : '+(e&&e.message||e),true); } };
  SGDS.imprimer=fr=>{ try{ fr.contentWindow.focus(); fr.contentWindow.print(); }catch(_){ toast('Impression : utilisez « Télécharger », puis imprimez le PDF.',true); } };
  SGDS.produire=sgdsProduire; SGDS.action=sgdsAction; SGDS.fichier=sgdsFichier; SGDS.famille=sgdsFamille; SGDS.pages=sgdsPages; SGDS.msg=sgdsMsg;
  const sgdsRendre=(m,arg)=>{ const w=h('div',{ class:'sgds' }); m.append(w);
    if(!sgdsPermis()){ w.innerHTML=sgdsMsg('Cet écran n’est pas accessible avec votre profil.','Documents Substances suit les droits de Bibliothèque ▸ Documents types.'); return; }
    if(!(DS.loaded&&DS.loaded.has('modeledocument'))){ w.innerHTML=sgdsMsg('Chargement des documents types…');
      DS.need(['modeledocument']).then(()=>{ if(VIEW&&VIEW.id==='nx-docsub'&&w.isConnected){ m.innerHTML=''; sgdsRendre(m,arg); } })
        .catch(e=>{ if(w.isConnected) w.innerHTML=sgdsMsg('Les documents types n’ont pas pu être chargés.',String(e&&e.message||e),true); }); return; }
    sgdsCharger();
    if(arg!=null&&SGDS.par.has(String(arg))) SGDS.sel=String(arg);
    if(!SGDS.par.has(String(SGDS.sel))) SGDS.sel=SGDS.docs.length?String(SGDS.docs[0].id):null;
    w.innerHTML='<aside class="sgds-col"><div class="sgds-ct"><b>Documents types</b><span></span></div>'
      +'<div class="sgds-flt"><input class="inp sgds-q" type="search" placeholder="Rechercher un document  ( / )" spellcheck="false" aria-label="Rechercher un document"><div class="sgds-jeux"></div></div>'
      +'<div class="sgds-l" role="listbox" aria-label="Documents types"></div></aside>'
      +'<section class="sgds-m"><div class="sgds-haut"></div><div class="sgds-ap" aria-live="polite"></div></section>';
    const q=w.querySelector('.sgds-q'); q.value=SGDS.q;
    sgdsListe(w);
    if(!SGDS.docs.length){ w.querySelector('.sgds-ap').innerHTML=sgdsMsg('Aucun document type dans cette base.','Bibliothèque ▸ Documents types est vide.'); return; }
    sgdsChoisir(w,SGDS.sel,{ voir:true, vite:true });
    q.addEventListener('input',()=>{ SGDS.q=q.value; sgdsListe(w); });
    w.addEventListener('click',e=>{ const j=e.target.closest('.sgds-jeux button'); if(j){ SGDS.jeu=j.dataset.jeu||''; sgdsLs('jeu',SGDS.jeu); sgdsListe(w); return; }
      const it=e.target.closest('.sgds-it'); if(it){ sgdsChoisir(w,it.dataset.id); return; }
      const b=e.target.closest('.sgds-haut [data-fn]'); if(b) sgdsAction(b.dataset.fn); });
    w.addEventListener('dblclick',e=>{ const it=e.target.closest('.sgds-it'); if(it) sgdsAction('ouvrir',SGDS.par.get(it.dataset.id)); });
    w.querySelector('.sgds-l').addEventListener('contextmenu',e=>{ const it=e.target.closest('.sgds-it'); if(!it||e.altKey||typeof sgMenuAt!=='function') return;
      e.preventDefault(); sgdsChoisir(w,it.dataset.id); const d=SGDS.par.get(it.dataset.id);
      sgMenuAt(e.clientX,e.clientY,[{ t:'Ouvrir', fn:()=>sgdsAction('ouvrir',d) },{ t:'Télécharger', fn:()=>sgdsAction('telecharger',d) },{ t:'Imprimer', fn:()=>sgdsAction('imprimer',d) }]); }); };
  const sgdsRedessiner=()=>{ if(!(VIEW&&VIEW.id==='nx-docsub')) return; const m=document.getElementById('main'); if(!m) return;
    const l=m.querySelector('.sgds-l'), y=l?l.scrollTop:0; m.innerHTML=''; sgdsRendre(m); const l2=m.querySelector('.sgds-l'); if(l2) l2.scrollTop=y; };
  VIEWS['nx-docsub']={
    render(m,arg){ SGDS.tok++; sgdsRendre(m,arg); },
    refresh(ts){ if(hit(ts,'modeledocument')){ SGDS.cache.clear(); sgdsRedessiner(); } },
    leave(){ SGDS.tok++; clearTimeout(SGDS.att); } };

  /* menu : première entrée (tuile principale) de Bibliothèque — la tuile principale de Documents types redevient une tuile simple (une seule par
     chapitre, charte) ; droits : ceux de Documents types ; mots-clés de la palette ⌘K */
  { const B=SG_D.biblio; if(B&&!B.items.some(x=>x.v==='nx-docsub')){
      const it={ v:'nx-docsub', t:'Documents Substances', ico:'pdf', hero:1, d:'Tous les documents types au graphisme des contrats et factures du bureau : en-tête, pied de page et logo Substances, en PDF.' };
      B.items.forEach(x=>{ if(x.hero) x.hero=0; }); B.items.unshift(it); NX_VIEW['nx-docsub']={ d:B, t:it.t, it }; }
    if(typeof SG_VUE_DROIT==='object'&&SG_VUE_DROIT) SG_VUE_DROIT['nx-docsub']=sgdsPermis;
    if(typeof NX_KW==='object'&&NX_KW) NX_KW['nx-docsub']='documents types modèles pdf imprimer télécharger papier en-tête pied de page logo substances'; }

  /* Bibliothèque ▸ Documents types (29.11.2026, Paulo : « modifier les documents avec même graphisme que les autres ») : à droite, le document choisi tel
     que l'app l'imprime — même PDF que Documents Substances (papier, grille du pied, tableaux bleu nuit, page de garde des listes) — au lieu de la page
     brute du modèle de l'ancien logiciel (cadres, noms de champs, logo d'un autre bureau) ; Ouvrir, Télécharger, Imprimer. La liste du moteur
     (colonnes, Présentation, tri) ne change pas. */
  if(VIEWS['tpl-documents']&&typeof TP!=='undefined'){ const R0=VIEWS['tpl-documents'].render; let tokDt=0;
    const montrerDt=(pv,x)=>{ const t=++tokDt, r=x.report||{}, pt=(r.pageTemplates||[])[0]||{}, P=pt.page||{}, E=nxE;
      pv.innerHTML='<div class="sgdt"><div class="kv sgdt-kv"><b>Titre</b><span>'+E(r.reportTitle||'')+'</span><b>Format</b><span>'+E((pt.nameFr||pt.id||'')+(P.w?' — '+P.w+' × '+P.h+' mm':''))+'</span>'
        +'<b>Sections</b><span>'+E((r.sections||[]).length+' section(s)')+'</span><b>État</b><span>'+E((x.verrouille?'verrouillé':'modifiable')+(x.masque?' — masqué':''))+'</span></div>'
        +'<div class="sgdt-acts"><button type="button" class="nx-btn sm pri" data-dt="ouvrir">'+(typeof nxSvg==='function'?nxSvg('pdf'):'')+'<span>Ouvrir</span></button>'
        +'<button type="button" class="nx-btn sm" data-dt="telecharger">'+(typeof nxSvg==='function'?nxSvg('import'):'')+'<span>Télécharger</span></button>'
        +'<button type="button" class="nx-btn sm" data-dt="imprimer">'+(typeof nxSvg==='function'?nxSvg('print'):'')+'<span>Imprimer</span></button></div>'
        +'<div class="sgds-ap sgdt-ap" aria-live="polite">'+sgdsMsg(SGDS.w?'Mise en page du document…':'Préparation du papier Substances…')+'</div></div>';
      pv.querySelectorAll('[data-dt]').forEach(b=>b.addEventListener('click',()=>sgdsAction(b.dataset.dt,x)));
      const ap=pv.querySelector('.sgdt-ap');
      sgdsProduire(x).then(z=>t===tokDt&&pv.isConnected?sgdsPages(ap,z.b,()=>t===tokDt&&pv.isConnected):null)
        .catch(e=>{ console.error(e); if(t===tokDt&&pv.isConnected) ap.innerHTML=sgdsMsg('Le document n’a pas pu être affiché.',String(e&&e.message||e),true); }); };
    VIEWS['tpl-documents'].render=function(m){ R0.call(this,m); const pv=m.querySelector('.col.fill > .pane'); if(!pv||!TP.dd) return;
      TP.dd.onSel=x=>montrerDt(pv,x); const v=((DS.T&&DS.T.modeledocument)||{})[TP.dd.sel]; if(v) montrerDt(pv,Object.assign({},v,{id:TP.dd.sel})); };
    const L0=VIEWS['tpl-documents'].leave; VIEWS['tpl-documents'].leave=function(){ tokDt++; if(typeof L0==='function') return L0.apply(this,arguments); }; }

  /* clavier (sur window, avant les raccourcis de la coquille) : / recherche, ↑ ↓ document précédent / suivant, Entrée ouvre, Échap vide la recherche */
  window.addEventListener('keydown',e=>{ if(typeof VIEW==='undefined'||!VIEW||VIEW.id!=='nx-docsub'||document.querySelector('.ov,.sg-visu,.menu')||(typeof PAL!=='undefined'&&PAL.on)) return;
    const w=document.querySelector('#main .sgds'); if(!w) return; const q=w.querySelector('.sgds-q'); if(!q) return;
    const t=e.target||{}, dansQ=t===q, champ=!dansQ&&(/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName||'')||t.isContentEditable);
    const bouton=!dansQ&&t.tagName==='BUTTON'&&!(t.classList&&t.classList.contains('sgds-it'));   /* Entrée sur un bouton du bandeau : son action */
    if(champ||e.metaKey||e.ctrlKey||e.altKey) return;
    const stop=()=>{ e.preventDefault(); e.stopImmediatePropagation(); };
    if(e.key==='/'&&!dansQ){ stop(); q.focus(); q.select(); return; }
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){ stop(); sgdsVoisin(w,e.key==='ArrowDown'?1:-1); return; }
    if(e.key==='Enter'&&SGDS.sel&&!bouton){ stop(); sgdsAction('ouvrir'); return; }
    if(e.key==='Escape'&&dansQ&&q.value){ stop(); q.value=''; SGDS.q=''; sgdsListe(w); } },true);

  /* styles de l'écran (charte : filets noirs, angles droits, jaune pâle pour la sélection) ; les visuels de l'app reprennent les variables --s-* */
  if(!document.getElementById('sg-docsub-css')){ const st=document.createElement('style'); st.id='sg-docsub-css'; st.textContent=[
    'html:has(#main .sgds) #nx-sub{display:none!important}',
    '.sgds{display:flex;gap:24px;height:100%;min-height:0;padding:16px 24px 14px;box-sizing:border-box;overflow:hidden;container-type:inline-size}',
    '.sgds-col{flex:0 0 300px;width:300px;display:flex;flex-direction:column;min-height:0;border-top:2px solid var(--s-noir)}',
    '.sgds-ct{display:flex;align-items:baseline;justify-content:space-between;gap:8px;padding:11px 12px 9px;border-bottom:2px solid var(--s-noir)}',
    '.sgds-ct b{font-size:13px;font-weight:700}.sgds-ct span{font-size:11px;color:var(--s-gris)}',
    '.sgds-flt{display:flex;flex-direction:column;gap:9px;padding:10px 12px 9px;border-bottom:1px solid var(--s-filet)}',
    '.sgds-q{height:32px}',
    '.sgds-jeux{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 5px}',
    '.sgds-jeux button{border:0;background:none;padding:3px 0 4px;font:inherit;font-size:11px;white-space:nowrap;color:var(--s-gris);cursor:pointer;border-bottom:2px solid transparent;border-radius:0}',
    '.sgds-jeux button:hover{color:var(--s-noir)}',
    '.sgds-jeux button.on{color:var(--s-noir);font-weight:700;border-bottom-color:var(--s-nuit)}',
    '.sgds-jeux small{font-size:10.5px;font-weight:400;color:var(--s-gris);margin-left:3px}',
    '.sgds-l{flex:1;min-height:0;overflow-y:auto}',
    '.sgds-gt{display:flex;align-items:baseline;justify-content:space-between;gap:8px;font-size:11px;font-weight:700;color:var(--s-gris);padding:16px 12px 6px;border-bottom:1px solid var(--s-filet)}',
    '.sgds-gt small{font-size:11px;font-weight:400}',
    '.sgds-it{display:flex;align-items:center;gap:12px;width:100%;min-width:0;height:48px;padding:0 12px;border:0;border-bottom:1px solid var(--s-filet);background:transparent;font:inherit;text-align:left;cursor:pointer;color:inherit;border-radius:0}',
    '.sgds-it:hover{background:var(--s-jaune3)}',
    '.sgds-it.on{background:var(--s-jaune2);box-shadow:inset 3px 0 0 var(--s-nuit)}',
    '.sgds-it:focus-visible{outline:2px solid var(--s-nuit);outline-offset:-2px}',
    '.sgds-it .sgt-ini{min-width:36px}',
    '.sgds-vide{padding:18px 12px;color:var(--s-gris);font-size:12.5px;font-weight:300}',
    '.sgds-m{flex:1;min-width:0;display:flex;flex-direction:column;min-height:0}',
    '.sgds-haut{flex:none}',
    '.sgds-haut .sgfh-meta{max-width:760px;line-height:1.45}',
    '.sgds-btns{gap:6px}',
    '.sgds-ap{flex:1;min-height:0;overflow:auto;background:var(--s-fond);border-top:2px solid var(--s-noir);padding:22px 24px 28px;display:flex;flex-direction:column;align-items:safe center;gap:20px}',
    '.sgds-pg{margin:0;display:flex;flex-direction:column;align-items:center;gap:7px;flex:none}',
    '.sgds-pg canvas{display:block;background:#fff;border:1px solid var(--s-gris3);max-width:100%;height:auto}',
    '.sgds-pg figcaption{font-size:11px;color:var(--s-gris)}',
    '.sgds-msg{margin:auto;max-width:520px;padding:28px 12px;text-align:center;color:var(--s-gris);font-size:13px;font-weight:300;line-height:1.45}',
    '.sgds-msg b{display:block;color:var(--s-noir);font-size:14px;font-weight:700;margin-bottom:6px}',
    '.sgds-msg.err b{color:var(--s-rouge)}',
    '@container (max-width:1050px){.sgds-col{flex-basis:240px;width:240px}}',
    /* Documents types : informations, actions, puis le document (29.11.2026) */
    '.sgdt{display:flex;flex-direction:column;gap:12px;min-height:100%}',
    '.sgdt-acts{display:flex;gap:8px;flex-wrap:wrap;padding-bottom:12px;border-bottom:2px solid var(--s-noir)}',
    '.sgdt-ap{flex:1 1 auto}',
    /* modèles de la Bibliothèque : choix « Document » avant les pages brutes */
    '.sgbm-pgs .sgbm-doc{font-weight:700}',
    '.sgbm-pv.sgbm-pdf{background:none;border:0;display:flex;flex-direction:column;align-items:center;gap:20px;width:100%}'].join('\n'); document.head.append(st); }
}
