/* ═══ CONTRÔLE DES COÛTS : LISTE AU GRAPHISME DES DEVIS (09.11.2026, bloc 50 ; Paulo : « corriger le design de la liste, reprend le principe de devis ») ═══
   Page du projet ▸ Contrôle des coûts (ccDomain) et liste de tous les projets (VIEWS.coco sans document ouvert) : même page que la liste des devis (sg3_devis.js,
   SGSV.outils.monter) — bandeau jaune (numéro, « Contrôles des coûts », désignation, maître de l'ouvrage, nombre ; Nouveau contrôle des coûts, ⋯), chiffres (contrôles,
   en cours, coût probable et état du coût du contrôle de référence — le dernier « En cours », sinon le plus récent —, dernière modification), filtres (Tous · Mes
   contrôles pour tous les projets, statuts, recherche), tableau (Variante, N°, Statut, Remarque, Coût probable TTC, État du coût TTC, Modifié, Par). Un clic ouvre le
   contrôle des coûts ; clic droit : ouvrir, modifier l'en-tête, dupliquer (état intermédiaire), supprimer ; ⋯ : copier le tableau, CSV. Mêmes fonctions du moteur
   (ccEditDoc, ccDuplicate, ccOpen, suppression ISMARKEDASDELETED) ; écriture = droit « chantier : écriture » (comme les devis). Montants = ccCalc du moteur (colonnes
   « Coût probable TTC » et « Etat du coût TTC » de l'éditeur). Fermer le contrôle des coûts (« ‹ Liste ») ramène à l'écran d'où il a été ouvert (page du projet…),
   comme les devis. DeltaSub.html seul garde ses écrans. Styles <style id="sgcc-css">, classes sgcc-*. Débogage : window.SGCC. */
(function(){
if(typeof ccDomain!=='function'||typeof ccCalc!=='function'||typeof ccOpen!=='function'||!window.SGSV||!window.SGSV.outils||typeof VIEWS==='undefined'||!VIEWS.coco) return;
const {monter,tete,kpi,btn,menuSous,E,pl,trouve,moT,css}=SGSV.outils;
const CSS=`
.sgcc-lt td.note{max-width:300px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgcc-lt td.pos{color:var(--s-rouge)}
.sgcc-lt td.neg{color:#4E6B0F}
.sgcc-kp .v.pos{color:var(--s-rouge)}
`;
const cssC=()=>{ css(); if(!document.getElementById('sgcc-css')){ const s=document.createElement('style'); s.id='sgcc-css'; s.textContent=CSS; document.head.appendChild(s); } };
const ecrit=p=>{ try{ return !!sgChantierModifiable(p); }catch(_){ return true; } };   /* « chantier : écriture » et projet modifiable */
const prj=d=>DS.get('project',d.PROJECT_ID)||{};
const BESOIN=['costcontrol','costcontroldocument','project'];
const ETATS=typeof CC_STATE!=='undefined'?CC_STATE:{0:'Provisoire',1:'En cours',2:'Etat intermédiaire',3:'Terminé'};
/* totaux d'un contrôle des coûts (ccCalc du moteur), gardés tant que son contenu ne change pas. Document ouvert, ou saisie qui attend son envoi : l'éditeur modifie le
   même objet sur place, donc recalculés à chaque fois (avant, le bandeau gardait les chiffres de la première modification, 11.12.2026) */
const CACHE=new WeakMap();
const totaux=d=>{ const vif=CCV.open&&CCV.cur&&String(CCV.cur.id)===String(d.ID)?CCV.cur.C:null, C=vif||DS.get('costcontrol',d.ID); if(!C) return null;
  const fixe=!vif&&!DS_ATTENTE.has('costcontrol|'+d.ID); if(fixe&&CACHE.has(C)) return CACHE.get(C); let G=null; try{ G=ccCalc(C).G||null; }catch(e){ console.error(e); } if(fixe) CACHE.set(C,G); return G; };
const z=v=>Math.abs(+v)<0.005?0:+v;   /* reste flottant de ccCalc (-5e-12) : jamais « -0.00 » (relecture du 10.11.2026) */
const mt=v=>v==null||!isFinite(+v)?'—':num(z(v));
const signe=v=>v==null||!isFinite(+v)?'—':(+v>0.005?'+':'')+num(z(v));
const cls=v=>v==null||!isFinite(+v)?'':+v>0.005?'pos':+v<-0.005?'neg':'';
/* retour à l'écran d'où le contrôle des coûts a été ouvert (page du projet, liste…), comme les devis */
const SGCC=window.SGCC={retour:null};
{ const o0=ccOpen; ccOpen=function(id){ if(typeof VIEW!=='undefined'&&VIEW&&!(VIEW.id==='coco'&&CCV.open)) SGCC.retour={view:VIEW.id,arg:VIEW.arg}; return o0.apply(this,arguments); }; }
{ const g0=go; go=function(id,arg){ if(id==='coco'&&arg==null&&!CCV.open&&SGCC.retour&&typeof VIEW!=='undefined'&&VIEW&&VIEW.id==='coco'){ const r=SGCC.retour; SGCC.retour=null; if(r.view&&r.view!=='coco') return g0.call(this,r.view,r.arg); } return g0.apply(this,arguments); }; }
const ouvrir=d=>{ CCV.g.sel=String(d.PROJECT_ID); ccOpen(d.ID); };
const supprimer=async d=>{ if(d&&await confirmDlg('Supprimer le contrôle des coûts « '+(d.VERSION||'(sans titre)')+' » ?','Supprimer')) DS.save('costcontroldocument',{...d,ISMARKEDASDELETED:1}); };
/* colonnes de la copie et de l'export : celles du tableau */
const colsListe=G=>[...(G?[{k:'pn',t:'N° d’affaire',f:d=>E(prj(d).NUMBER||'')}]:[]),{k:'VERSION',t:'Variante'},{k:'VERSIONNUMBER',t:'N°'},{k:'st',t:'Statut',f:d=>E(ETATS[d.STATECODE]||'')},{k:'NOTE',t:'Remarque'},
  {k:'cp',t:'Coût probable TTC',f:d=>{ const g=totaux(d); return g?E(num(z(g.coutProbable))):''; }},{k:'ec',t:'État du coût TTC',f:d=>{ const g=totaux(d); return g?E(num(z(g.etatCout))):''; }},{k:'dt',t:'Modifié',f:d=>E(dfrT(d.CHANGEDDATE))},{k:'USERID',t:'Par',f:d=>E(d.CHANGEDBY||d.USERID||'')}];
/* colonnes de la liste (bloc 57, catalogues « coco » / « cocog », 15.11.2026) : en-tête du contrôle des coûts (champs de l'ancien logiciel) et totaux calculés */
const catCoco=()=>{ if(SGTAB.def.coco) return; const C=sgtabColsDoc({version:'Variante',note:'Remarque',statut:d=>ETATS[d.STATECODE]||''});
  Object.assign(C,{cp:{t:'Coût probable TTC',cat:'Montants',r:1,nw:1,v:d=>{ const g=totaux(d); return g?mt(g.coutProbable):'—'; }},
    ec:{t:'État du coût TTC',l:'État du coût TTC (coût probable moins devis général révisé)',cat:'Montants',r:1,nw:1,cl:d=>{ const g=totaux(d); return g?cls(g.etatCout):''; },v:d=>{ const g=totaux(d); return g?signe(g.etatCout):'—'; }}});
  sgtabDef('coco',{titre:'Contrôles des coûts',std:['version','num','statut','note','cp','ec','modifie','par'],cat:C});
  sgtabDef('cocog',{titre:'Contrôles des coûts · tous les projets',std:['projet','version','num','statut','note','cp','ec','modifie','par'],cat:C}); };
const COCO={
  rendre(I){ cssC(); catCoco(); const p=I.p, u=I.u, G=!!p.GLOBAL, ec=ecrit(p);
    const tous=(G?sgDocsPermis(DS.all('costcontroldocument')):DS.by('costcontroldocument','PROJECT_ID',p.ID)).filter(d=>!+d.ISMARKEDASDELETED&&(!G||!u.mine||d.USERID===ME.id));
    const vivant=G?sgDocsPermis(DS.all('costcontroldocument')).filter(d=>!+d.ISMARKEDASDELETED):tous, parSt=[...new Set(tous.map(d=>+d.STATECODE||0))].sort();
    if(u.statut!=null&&!parSt.includes(u.statut)) u.statut=null;   /* statut disparu : son filtre ne reste pas actif */
    const st=u.statut??null, recent=(a,b)=>cmp(b.CHANGEDDATE,a.CHANGEDDATE)||(+b.VERSIONNUMBER||0)-(+a.VERSIONNUMBER||0)||(+b.ID-+a.ID);
    const R=tous.filter(d=>(st==null||+d.STATECODE===st)&&trouve(u.q,d.VERSION,d.NOTE,d.USERID,d.VERSIONNUMBER,ETATS[d.STATECODE],G?prj(d).NUMBER:'',G?prj(d).TITLE:'')).sort(recent); I.R=R;
    const nE=vivant.filter(d=>+d.STATECODE===1).length, dern=vivant.slice().sort(recent)[0]||null, ref=vivant.filter(d=>+d.STATECODE===1).sort(recent)[0]||dern, gR=!G&&ref?totaux(ref):null, mo=moT(p);
    const acts=(ec?btn('new','Nouveau contrôle des coûts','plus',1):'')+sgtabBoutons(btn)+'<button class="nx-btn" data-a="menu" title="Autres actions" aria-label="Autres actions">⋯</button>';
    const teteP=G?tete('CC','Contrôles des coûts','Chantier',pl(vivant.length,'contrôle des coûts','contrôles des coûts')+' · tous les projets',acts)
      :tete(p.NUMBER||'','Contrôles des coûts',p.TITLE||'',[mo?'Maître de l’ouvrage : '+mo:'',pl(vivant.length,'contrôle des coûts','contrôles des coûts')].filter(Boolean).join(' · '),acts);
    if(!vivant.length) return '<div class="sgsv">'+teteP+'<div class="sgsv-vide"><b>'+(G?'Aucun contrôle des coûts.':'Aucun contrôle des coûts pour ce projet.')+'</b><br>Le contrôle des coûts suit l’ouvrage pendant le chantier : devis général révisé, contrats, mutations, paiements et coût probable par CFC.'+(ec?'<div class="acts">'+btn('new','Nouveau contrôle des coûts','plus',1)+'</div>':'')+'</div></div>';
    return '<div class="sgsv">'+teteP
      +'<div class="nx-kpis sgsv-kp sgcc-kp">'+kpi('Contrôles des coûts',String(vivant.length),G?'tous les projets':'variantes du projet')+kpi('En cours',String(nE),'')
      +(G?kpi('Projets',String(new Set(vivant.map(d=>d.PROJECT_ID)).size),'avec un contrôle des coûts')
        :kpi('Coût probable',gR?mt(gR.coutProbable)+'<small>CHF TTC</small>':'—',ref?E(ref.VERSION||'(sans titre)'):'','',ref&&+ref.STATECODE===1?'Contrôle des coûts en cours le plus récent':'Contrôle des coûts le plus récent')
         +kpi('État du coût',gR?signe(gR.etatCout)+'<small>CHF TTC</small>':'—',gR?(+gR.etatCout>0.005?'au-dessus du devis général révisé':+gR.etatCout<-0.005?'sous le devis général révisé':'égal au devis général révisé'):'',gR?cls(gR.etatCout):'','Coût probable moins devis général révisé'))
      +kpi('Dernière modification',dern&&dern.CHANGEDDATE?dfr(dern.CHANGEDDATE):'—',dern&&dern.USERID?'par '+E(dern.USERID):'')+'</div>'
      +'<div class="sgsv-fil">'+(G?[['0','Tous'],['1','Mes contrôles']].map(([v,t])=>'<button data-a="mine" data-v="'+v+'" class="'+((+v===1)===!!u.mine?'on':'')+'">'+t+'</button>').join('')+'<span style="width:10px"></span>':'')
      +(parSt.length>1?[['','Tous les statuts'],...parSt.map(c=>[c,ETATS[c]||String(c)])].map(([c,t])=>{ const v=c===''?null:+c; return '<button data-a="statut" data-c="'+c+'" class="'+(v===st?'on':'')+'" aria-pressed="'+(v===st)+'">'+E(t)+'</button>'; }).join(''):'')
      +'<span class="dr"><input class="inp" data-q type="search" style="width:240px" placeholder="Rechercher un contrôle des coûts" aria-label="Rechercher un contrôle des coûts" value="'+E(u.q||'')+'"></span></div>'
      +(R.length?sgtabTableau(G?'cocog':'coco',R,null,d=>' data-a="open" data-d="'+E(d.ID)+'"','sgcc-lt')
        :'<p class="sgsv-rien">Aucun contrôle des coûts trouvé.</p>')+'</div>'; },
  action(I,a,t,e){ const p=I.p, u=I.u, d=t.dataset.d?DS.get('costcontroldocument',t.dataset.d):null;
    if(sgtabActionListe(p.GLOBAL?'cocog':'coco',I,a,t,()=>({titre:'Contrôles des coûts',p:p.GLOBAL?null:p,lb:'Contrôle des coûts · Documents',type:'Contrôle des coûts',sous:p.GLOBAL?'Tous les projets':'',meta:[['Projets',p.GLOBAL?'Tous':(p.NUMBER||'')],['Recherche',u.q?'« '+u.q+' »':'']]}))) return;
    if(a==='new'){ if(!ecrit(p)) return; if(p.GLOBAL) pickProject('Choix de l’affaire',q=>ccEditDoc(q),ecrit); else ccEditDoc(p); }
    else if(a==='open'){ if(d&&!(e&&e.detail>1)) ouvrir(d); }   /* le 2e clic d'un double-clic d'habitude est ignoré */
    else if(a==='mine'){ u.mine=t.dataset.v==='1'; u.statut=null; I.dessiner(); }
    else if(a==='statut'){ u.statut=t.dataset.c===''?null:+t.dataset.c; I.dessiner(); }
    else if(a==='menu'){ const g=()=>({cols:colsListe(!!p.GLOBAL),view:I.R||[]});
      menuSous(t,[{t:'Copier le tableau',fn:()=>sgtabCopie(I.box)},{t:'Exporter le tableau dans un fichier CSV …',fn:()=>sgtabCsv(p.GLOBAL?'cocog':'coco',I.R||[],null,'controles_des_couts')}]); } },
  ctx(I,t,e){ if(t.dataset.a!=='open') return false; const d=DS.get('costcontroldocument',t.dataset.d); if(!d) return false; const ec=ecrit(prj(d));
    sgMenuAt(e.clientX,e.clientY,[{t:'Ouvrir le contrôle des coûts',fn:()=>ouvrir(d)},...(ec?[{t:'Modifier l’en-tête…',fn:()=>ccEditDoc(prj(d),d)},{t:'Dupliquer (état intermédiaire)',fn:()=>ccDuplicate(d)},'-',{t:'Supprimer…',danger:true,fn:()=>supprimer(d)}]:[])]); return true; } };
ccDomain=function(C,top,pane,p){ monter(C,p,'coco',BESOIN,COCO); };
/* Ordre de paiement : « Débité » retiré de la liste des statuts (Paulo, 15.11.2026 : « supprimer de la liste débité ») — fenêtre « Ordre de paiement » du moteur
   (ccOrders ▸ edO, liste ORD_ST) : l'option est retirée à l'ouverture, sauf pour un ordre déjà « Débité » (son statut reste affiché tant qu'il n'est pas changé ; les
   ordres déjà débités gardent leur statut dans la liste et les documents). DeltaSub.html seul garde les quatre statuts. */
{ const d0=dialog; dialog=function(o){ const D=d0.apply(this,arguments);
    try{ if(o&&o.title==='Ordre de paiement'&&D&&D.bd){ const sel=[...D.bd.querySelectorAll('select')].find(x=>x.querySelector('option[value="enTraitement"]')&&x.querySelector('option[value="debite"]'));
        if(sel&&sel.value!=='debite') sel.querySelector('option[value="debite"]').remove(); } }catch(e){ console.error(e); }
    return D; }; }
{ const V=VIEWS.coco, r0=V.render, f0=V.refresh;
  V.render=function(m,arg){ if(CCV.open||!DS.loaded.has('costcontrol')) return r0.call(this,m,arg);   /* costcontroldocument : chargée par monter (DS.need), même vide (relecture du 10.11.2026) */
    const pa=arg&&arg.project?DS.get('project',arg.project):null; if(pa) CCV.g.sel=String(pa.ID);
    monter(m,pa||{ID:'tous',GLOBAL:1,NUMBER:'',TITLE:''},pa?'coco':'cocog',BESOIN,COCO); };
  V.refresh=function(ts){ if(CCV.open) return f0.call(this,ts); };   /* liste : redessinée par monter (DS.on) */ }
/* ═══ CONTRÔLE DES COÛTS OUVERT AU GRAPHISME DU DEVIS (10.11.2026 ; Paulo : « modifier la présentation comme pour le devis, ajouter les documents dans la barre
   du haut, etc. ») ═══
   ccEditor du moteur enveloppé : ses éléments sont déplacés tels quels (gestionnaires, calculs, fenêtres et enregistrement inchangés). Bandeau jaune (numéro,
   statut, variante, désignation, maître de l'ouvrage, version, dernière modification ; « ‹ Contrôles du projet » = page du projet ▸ Contrôle des coûts, comme les
   devis), chiffres (devis général, mutations, DG révisé, contrats + avenants, paiements, coût probable, état du coût), onglets = les sections du moteur (le menu de
   gauche est masqué, ses éléments servent toujours) puis Documents : fichiers déposés et documents imprimés de chaque section, choisis sous les onglets. Barre en
   texte réduite : Nouvelle écriture, Présentation, CFC Tout · 3 · 2 · 1 (remplace « N'afficher que les positions de 1 à 3 chiffres » ; copie, CSV et impression
   ne prennent que les lignes affichées), Imprimer (tableau, documents de la section), Paramètres, Fonctions (éditer, supprimer, copier, exporter, enregistrer),
   plein écran. Tableau au graphisme du devis (CFC à 1 chiffre sur trame bleu nuit pâle, CFC et désignation fixes au défilement horizontal, total encadré) ;
   clic droit sur une ligne : éditer / supprimer l'écriture, nouvelle écriture ; ↑ ↓ Entrée. DeltaSub.html seul garde l'écran d'origine. Classes sgce-*. */
const ED_CSS=`
.sgce{flex:1 1 auto;display:flex;flex-direction:column;min-height:0;height:100%;overflow:hidden;background:#fff}
.sgce.sgce-plein{position:fixed;inset:0;z-index:800;height:auto;padding-top:8px}
.sgce.sgce-plein>.sgce-tete{display:none}
.sgce.sgce-plein .sgce-kp .nx-kpi{padding:4px 12px 6px 0}
.sgce.sgce-plein .sgce-kp .nx-kpi .v{font-size:clamp(11px,calc(2.1cqi - 2px),17px);margin-top:2px}
.sgce.sgce-plein .sgce-kp .nx-kpi .s{display:none}
.sgce-tete{flex:none;padding:8px 24px 0}
.sgce-tete .sgfh-tete{margin:0;padding:10px 18px}
.sgce-tete .sgfh-ini{font-size:28px;white-space:nowrap}
.sgce-tete .sgfh-nm{min-width:0}
.sgce-tete .sgfh-nm h2{font-size:20px}
.sgce-kp{flex:none;margin:0 24px;grid-template-columns:none;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);border-top:0;container-type:inline-size}
.sgce-kp .nx-kpi{padding:10px 12px 10px 0;margin-right:12px;min-width:0}
.sgce-kp .nx-kpi .v{font-size:clamp(11px,calc(2.1cqi - 2px),22px);margin-top:5px;white-space:nowrap;font-variant-numeric:tabular-nums}
.sgce-kp .nx-kpi .l,.sgce-kp .nx-kpi .s{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgce-kp .nx-kpi .s{margin-top:3px}
.sgce-kp .nx-kpi .v.pos{color:var(--s-rouge)}
.sgce-kp .nx-kpi .v.neg{color:#4E6B0F}
.sgce-ong{flex:none;margin:0 24px;border-bottom:1px solid var(--s-filet)}
.sgce-ong .sg-onglets{margin:0;border:0;gap:0 20px;flex-wrap:wrap;overflow:visible}
.sgce-ong .sg-onglets button{font-size:13.5px}
.sgce-osep{flex:none;align-self:center;width:1px;height:16px;background:var(--s-filet)}
.sgce-bar{flex:none;margin:0 24px;padding:4px 0;min-height:40px;height:auto;gap:2px;flex-wrap:wrap;border:0;background:transparent;align-items:center}
.sgce-bar .ib{border:0!important;background:transparent!important;box-shadow:none!important;border-radius:0!important;height:32px;padding:0 9px;font-size:12.5px;font-weight:700;color:var(--s-noir)}
.sgce-bar .ib:first-child{padding-left:0}
.sgce-bar .ib:hover{background:var(--s-jaune3)!important}
.sgce-bar .ib.on{box-shadow:inset 0 -2px 0 var(--s-nuit)!important}
.sgce-bar .ib:disabled{color:#b9b9b6}
.sgce-bar .ib .lb{display:inline!important}
.sgce-sep{flex:none;width:1px;height:18px;background:var(--s-filet);margin:0 6px}
.sgce-fin{flex:1 1 auto}
.sgce-niv{flex:none;display:flex;align-items:center;gap:12px;font-size:12px;color:var(--s-gris);margin:0 6px}
.sgce-niv button{border:0;background:none;padding:2px 0 3px;font:inherit;font-size:12.5px;color:var(--s-gris);cursor:pointer;white-space:nowrap;font-variant-numeric:tabular-nums}
.sgce-niv button:hover{color:var(--s-noir)}
.sgce-niv button.on{color:var(--s-noir);font-weight:700;box-shadow:inset 0 -2px 0 var(--s-nuit)}
.sgce-dsub{flex:none;margin:0 24px;padding:9px 0 8px;flex-wrap:wrap;gap:6px 16px}
.sgce-dsub .sgce-dt{color:var(--s-gris)}
.sgce.dg .sgce-bar .sgce-new,.sgce.dg .sgce-bar .sgce-sep.nw,.sgce.dg .sgce-bar .sgce-fon,.sgce.dg .sgce-bar .sgce-par{display:none!important}
.sgce.ecr .sgce-bar .sgce-par,.sgce.ord .sgce-bar .sgce-par,.sgce.ecr .sgce-bar .sgce-new,.sgce.ecr .sgce-bar .sgce-sep.nw{display:none!important}
.sgce.ord .sgce-bar .sgce-new,.sgce.ord .sgce-bar .sgce-sep.nw,.sgce.ord .sgce-bar .sgce-pres,.sgce.ord .sgce-bar .sgce-sep.pr{display:none!important}   /* Ordres de paiement : ni « Nouvelle écriture » ni « Présentation » dans la barre (Paulo, 15.11.2026, deux fois « supprimer ») — un ordre se crée par le « + » de la liste, ses paiements par « Nouveau » ; colonnes du tableau des paiements fixes (Standard de l'ancien logiciel) */   /* Liste des écritures et Ordres de paiement : sans « Paramètres » ; listes des écritures aussi sans « Nouvelle écriture » (Paulo, 11.11.2026 : « supprimer » ; les écritures se créent dans l'onglet Contrôle du coût) ; devis général attribué et configuration dans l'onglet Contrôle du coût */   /* Devis général : base du contrôle, affichée seulement — ni « Nouvelle écriture », ni « Paramètres », ni « Fonctions » (Paulo, 11.11.2026) */
.sgce-bar .sgce-x{display:none}
.sgce:not(.cc) .sgce-bar .sgce-niv,.sgce:not(.cc) .sgce-ong>.sgce-niv,.sgce:not(.cc) .sgce-sep.n{display:none}
.sgce-ong{display:flex;align-items:center;gap:12px}
.sgce-ong>.sg-onglets{flex:1 1 auto;min-width:0}
.sgce-ong>.sgce-niv{flex:none;margin:0 0 0 auto}   /* CFC Tout · 3 · 2 · 1 à droite des onglets, comme le devis (11.11.2026) */
.sgce-dgv.sgde{display:block;height:auto;overflow:visible;flex:none;background:transparent}
.sgce-dgv>.pane{overflow:visible;height:auto}
.sgce table.g tfoot td{padding:6px 8px;border-bottom:1px solid var(--s-filet,#e3e3e0);background:var(--s-blanc,#fff);font-variant-numeric:tabular-nums;white-space:nowrap}
.sgce table.g tfoot tr:first-child td{border-top:2px solid var(--s-noir,#1d1d1b)}
.sgce table.g tfoot tr.s td{font-weight:700;padding-top:12px}
.sgce table.g tfoot tr.t td{font-weight:700;background:var(--s-nuit3,#e9eef1)}
.sgce table.g tfoot td.lb{text-align:left}
.sgce.docs>.sgce-bar,.sgce:not(.docs)>.sgce-dsub,.sgce:not(.ecr)>.sgce-esub{display:none}
.sgce-esub{flex:none;margin:0 24px;padding:9px 0 0;flex-wrap:wrap;gap:6px 16px}
.sgce-esub .sgce-dt{color:var(--s-gris)}   /* Liste des écritures : Mutations · Adjudications · Paiements (11.11.2026) */
.sgce-dsub .sgce-pl{margin-left:auto}
.sgce>.cols{flex:1 1 auto;min-height:0;padding:0 24px 12px;gap:0}
.sgce>.cols>.col:first-child{display:none!important}
.sgce>.cols>.col{border:0;background:#fff;box-shadow:none;min-width:0}
.sgce .pane{border:0;background:#fff;box-shadow:none;outline:none}
.sgce .pane>.ph2{border:0;background:transparent;padding-left:0;padding-right:0}
.sgce table.g thead th{background:#fff!important;border:0!important;border-bottom:2px solid var(--s-noir)!important;font-size:11px;font-weight:700;color:var(--s-gris)!important;padding:8px!important;height:auto!important;white-space:normal;line-height:1.25;vertical-align:bottom}
.sgce table.g tbody td{border:0!important;border-bottom:1px solid var(--s-filet)!important;height:30px;padding:0 8px!important;font-size:12.5px}
.sgce table.g tbody tr:hover td{background:var(--s-jaune3)!important}
.sgce table.g tbody tr.on td{background:var(--s-jaune2)!important;color:var(--s-noir)!important}
.sgce-t th:first-child,.sgce-t td:first-child{position:sticky;left:0;z-index:1;font-variant-numeric:tabular-nums}
.sgce-t th:nth-child(2),.sgce-t td:nth-child(2){position:sticky;left:var(--sgce-w1,62px);z-index:1}
.sgce table.g.sgce-t tbody tr td:nth-child(-n+2){background:#fff}
.sgce-t thead th:nth-child(-n+2){z-index:3}
.sgce table.g.sgce-t tbody tr.sgce-n1:nth-child(n) td:nth-child(n){background:var(--s-nuit3)}
.sgce-t tr.sgce-n1 td{height:32px}
.sgce-t tr.sgce-ent td{font-size:12px}
.sgce-t tr.sgce-det td{height:24px;font-size:11.5px}
.sgce table.g.sgce-t tbody tr.sgce-tot td{border-top:2px solid var(--s-noir)!important;border-bottom:0!important;height:34px;font-weight:700}
.sgce-t tr.sgce-cache{display:none}
.sgce .pane div[style*="border-radius: 6px"]{border:0!important;border-top:2px solid var(--s-noir)!important;border-radius:0!important;background:#fff!important;padding:0 0 10px!important}
.sgce.docs .pane>div[style*="max-width: 780px"]{max-width:980px!important;padding:14px 0!important}
.sgce-dc{display:grid;grid-template-columns:minmax(180px,1fr) auto;gap:6px 18px;align-items:center;padding:10px 0;border-bottom:1px solid var(--s-filet);margin-bottom:10px}
.sgce-dc .t b{display:block;font-size:13.5px}
.sgce-dc .t span{display:block;font-size:12px;color:var(--s-gris);margin-top:1px}
.sgce-dc .a{display:flex;flex-wrap:wrap;gap:2px;align-items:center;justify-content:flex-end}
.sgce-dc .a .ib{border:0;background:transparent;height:30px;padding:0 9px;font-size:12.5px;font-weight:700;color:var(--s-noir);cursor:pointer}
.sgce-dc .a .ib:hover{background:var(--s-jaune3)}
.sgce-dc .a .ib:disabled{color:#b9b9b6;cursor:default;background:transparent}
.sgce-dpdf{flex-wrap:wrap}
/* onglet Documents à la mise en forme du devis général (Paulo, 11.11.2026 : « faire correspondre contrôle du coût à devis général pour tous les onglets documents ») :
   pleine largeur, sans cadres ; chaque document = ligne (filet noir de 2 px au-dessus), « Fichiers PDF » en titre gras sous un filet noir, liste sans cadre ;
   titre du tableau de la section au même style, tableau sans cadre */
.sgce.docs .pane>div[style*="max-width"]{max-width:none!important;padding:0 0 16px!important;gap:0!important}
.sgce.docs div[style*="border-radius: 6px"]{border:0!important;border-radius:0!important;background:transparent!important;padding:0!important;margin:0 0 22px!important}
.sgce.docs .sgce-dc{border-top:2px solid var(--s-noir);border-bottom:1px solid var(--s-filet);margin:0!important;padding:12px 0}
.sgce.docs .sgce-dpdf{display:block!important;margin-top:14px!important}
.sgce.docs .sgce-dpdf>span:first-child{display:block!important;border-top:2px solid var(--s-noir);padding:8px 0 8px!important;font-size:14px!important;font-weight:700!important;color:var(--s-noir)!important}
.sgce.docs .sgce-dpdf>.sgpdf:not(.sgpdf-stock){border:0!important;height:auto!important;min-height:96px;max-height:none!important}
.sgce.docs .sgce-dhd{display:flex!important;align-items:center;gap:8px;border-top:2px solid var(--s-noir);padding:8px 0 8px!important;margin:8px 0 0!important;font-size:14px!important;font-weight:700!important;color:var(--s-noir)!important}
.sgce.docs .sgce-dhd>*{color:var(--s-noir)!important}
.sgce.docs .sgce-dgb{border:0!important;height:auto!important;max-height:420px;margin-bottom:22px}
.sgce .sgce-ok{color:var(--s-nuit,#003346);font-weight:700}
/* onglet Documents (15.11.2026) : titres par type des fichiers déposés ; tableau de la rubrique sous la ligne de son document ; barre des bons de paiement */
.sgce table.g tbody tr.sgce-ftg td{background:var(--s-blanc,#fff)!important;color:var(--s-nuit,#003346)!important;font-weight:700;font-size:12.5px;height:auto;padding:16px 12px 6px!important;border-top:1px solid var(--s-noir,#1d1d1b)!important;border-bottom:1px solid var(--s-filet,#e3e3e0)!important}
.sgce table.g tbody tr.sgce-ftg:first-child td{border-top:0!important;padding-top:10px!important}
.sgce table.g tbody tr.sgce-ftg td small{font-weight:400;color:var(--s-gris,#706F6F);margin-left:10px;font-size:11.5px}
.sgce tr.sgce-ftg{pointer-events:none}
.sgce .sgce-val{color:#4E6B0F;font-weight:700}
.sgce .sgce-non{color:var(--s-gris,#706F6F)}
.sgce.docs .sgce-fr>*{order:5}
.sgce.docs .sgce-fr>.sgce-p1{display:contents!important}
.sgce.docs .sgce-fr>.sgce-p1>*{order:1}
.sgce.docs .sgce-fr>.sgce-o2{order:2}
.sgce.docs .sgce-fr>.sgce-o3{order:3}
.sgce.docs .sgce-fr>.sgce-p1>.sgce-dpdf{order:4;margin-bottom:22px!important}
.sgce.docs .sgce-dhd .sgce-bact{margin-left:auto;display:flex;flex-wrap:wrap;gap:2px;align-items:center;justify-content:flex-end}
.sgce.docs .sgce-dhd .sgce-bact .ib{border:0;background:transparent;height:30px;padding:0 9px;font-size:12.5px;font-weight:700;color:var(--s-noir);cursor:pointer}
.sgce.docs .sgce-dhd .sgce-bact .ib:hover{background:var(--s-jaune3)}
.sgce.docs .sgce-dhd .sgce-bact .aide{font-size:11.5px;font-weight:400;color:var(--s-gris,#706F6F)!important;margin-right:10px}
.sgce.docs .sgce-bpdf{margin-bottom:22px}
.sgce-dpdf.reg>button.ib{display:none!important}   /* « Fichiers PDF ▾ » : même menu au clic droit sur la liste, comme le devis (11.11.2026) */
.sgce-dpdf.reg>.sgpdf,.sgce-dpdf>.sgpdf-stock{flex:1 1 100%!important;min-width:0}
.sgce-dpdf>span:first-child{flex:1 1 100%!important;font-size:12px;color:var(--s-gris)!important}
.sgce-x2{display:none!important}
@media (max-height:860px){.sgce-tete .sgfh-meta{display:none}.sgce-tete .sgfh-tete{padding:6px 14px}.sgce-tete .sgfh-ini{font-size:22px}.sgce-tete .sgfh-nm h2{font-size:17px}.sgce-tete .sgfh-nm .lb{margin:0}.sgce-kp .nx-kpi{padding:6px 12px 6px 0}.sgce-kp .nx-kpi .v{font-size:clamp(11px,calc(2.1cqi - 2px),18px);margin-top:3px}.sgce-kp .nx-kpi .s{display:none}}
`;
const cssE=()=>{ if(!document.getElementById('sgce-css')){ const s=document.createElement('style'); s.id='sgce-css'; s.textContent=ED_CSS; document.head.appendChild(s); } };
const ECR=['MUTATIONS','PAIEMENTS','ADJUDICATIONS','COMPTES D’ENTREPRISE'];   /* Paiements avant Adjudications (Paulo, 11.11.2026, signe d'interversion) */   /* regroupés sous l'onglet « Liste des écritures » (Paulo, 11.11.2026 ; Comptes d'entreprise : « à glisser dans listes », même jour) */
const SECS=CC_SECS.filter(s=>s!=='DOCUMENTS').sort((a,b)=>(b==='DEVIS GENERAL')-(a==='DEVIS GENERAL')), SLIB=s=>(typeof CC_SEC_LIB!=='undefined'&&CC_SEC_LIB[s])||s;
const estCC=()=>!CCV.docs&&(CCV.sec==='CONTRÔLE DU COÛT'||CCV.sec==='DEVIS GENERAL');
/* ═══ Onglet Devis général ▸ Imprimer ▸ « Devis général (PDF) » (11.11.2026, Paulo : « identique à devis général avec les mêmes options, vertical, etc. et calcul ») :
   le contrôle des coûts ne garde que les montants du devis attribué ; le document est donc celui du devis général d'origine — même fenêtre, mêmes réglages (format,
   descriptif, lignes de calcul, montants, sauts de page…) et même enregistrement des réglages que Descriptifs & devis ▸ Documents ▸ Devis général (sg3_devis.js : ch02cOpen
   ligne 0 → dgOuvrir). Devis d'origine = celui noté à l'attribution (C.devisSourceId, ccAssignDG depuis le 11.11.2026), sinon le devis général du projet dont le total TTC
   est celui du contrôle (validé et le plus récent d'abord). Contexte de devis réduit (ch02aCtx : E, en-tête, projet, enregistrement ch02aSave) — rien n'est écrit sans
   changement de réglage. */
const devisSource=(C,pid)=>{ const ok=id=>id!=null&&DS.get('costestimate',id)&&!(DS.get('costestimatedocument',id)||{}).ISMARKEDASDELETED; if(ok(C.devisSourceId)) return C.devisSourceId;
  const tot=ccCalc(C).G.dg||0, L=DS.by('costestimatedocument','PROJECT_ID',pid).filter(d=>ok(d.ID)).map(d=>({d,t:dvCompute(DS.get('costestimate',d.ID)).T.ttc}));
  const M=L.filter(x=>Math.abs(x.t-tot)<1).sort((a,b)=>((b.d.STATECODE===2)-(a.d.STATECODE===2))||String(b.d.CHANGEDDATE||'').localeCompare(String(a.d.CHANGEDDATE||'')));
  return M.length?M[0].d.ID:null; };
{ const M=new WeakMap(); SGCC.devisSource=C=>{ if(!C) return null; if(C.devisSourceId!=null&&DS.get('costestimate',C.devisSourceId)) return C.devisSourceId; if(M.has(C)) return M.get(C);
    const K=CCV.cur, pid=K&&K.C===C&&K.p?K.p.ID:null; if(pid==null) return null; let v=null; try{ v=devisSource(C,pid); }catch(_){} M.set(C,v); return v; }; }   /* colonne « Descriptif » du contrôle du coût (moteur, ccPosDesc) */
/* ═══ Liste des écritures ▸ Imprimer (11.11.2026, Paulo : « reproduire les mises en page de devis général ou contrôle du coût pour les listes des paiements, mutations,
   adjudications ») : à la place de « Imprimer le tableau (A4 paysage) », le document de la liste au graphisme du devis général et du contrôle des coûts — Liste des
   mutations, Liste des adjudications (contrats et avenants), Rapport des paiements — dans la même fenêtre (bloc 52, sg3_coco_docs.js : réglages, lecteur, PDF). Mêmes
   documents que Documents ▸ <liste> (ch01aOpen ; pas encore créé : ch01aNew avec le nom par défaut, puis choix du modèle s'il y en a plusieurs). Contexte = celui de
   l'éditeur du moteur (CCV.cur : C, projet, en-tête, id, enregistrement). */
const LISTE_DOC={MUTATIONS:{dossier:'mutation',type:'costControlMutationsList',nomDefaut:'Liste des mutations',label:'Liste des mutations',job:(E,rep)=>ch01bMutListJob(E,rep)},
  ADJUDICATIONS:{dossier:'award',type:'costControlAwardList',nomDefaut:'Liste des adjudications',label:'Contrats et avenants',job:(E,rep)=>ch01bAwardListJob(E,rep)},
  PAIEMENTS:{dossier:'payments',type:'costControlPaymentList',nomDefaut:'Liste des paiements',label:'Liste des paiements',job:(E,rep)=>ch01dPayListJob(E,rep)}};
/* « Liste des paiements » (Paulo, 15.11.2026 : « remplacer par liste des paiements ») : ex-« Rapport des paiements » — menu Imprimer, ligne de l'onglet Documents, nom des
   nouveaux documents, titre du PDF ; un document déjà créé sous l'ancien nom par défaut est affiché et imprimé sous le nouveau (rien n'est réécrit dans la base) */
const NOM_ALIAS={'Rapport des paiements':'Liste des paiements'}, aliasDoc=n=>NOM_ALIAS[n]||n;
if(typeof ch01aPanel==='function'){ const p0=ch01aPanel; ch01aPanel=function(o){ try{ if(o&&o.type==='costControlPaymentList'){ o.label='Liste des paiements'; if(!o.nomDefaut||NOM_ALIAS[o.nomDefaut]) o.nomDefaut='Liste des paiements'; } }catch(_){} return p0.apply(this,arguments); }; }
try{ if(typeof CH03D_SUJET!=='undefined') CH03D_SUJET.costControlPaymentList='Liste des paiements'; }catch(_){}
/* le PDF reprend la présentation affichée à l'écran (Paulo, 14.11.2026 : « Oui, suivre l'écran ») : avant l'ouverture depuis Imprimer, le réglage « Colonnes » du document
   (cocodoc.options.sgPdf.pres : null = Standard, sinon {i, nom}) est mis sur la présentation de l'écran s'il diffère, et enregistré dans le document (lecture seule :
   pour la séance seulement, rien n'est écrit). Ouvert depuis l'onglet Documents, le document garde son dernier réglage. */
async function suivreEcran(o){ const K=CCV.cur||{}, D=window.SGCD; if(!D||!D.optsDe||!D.presDe||!K.pres||!K.C) return; const cur=K.pres(), L=cpL(K.C);
  const veut=cur.base?null:cur, i=veut?L.indexOf(veut):-1; if(veut&&i<0) return;
  if((D.presDe(K.C,D.optsDe(o))||null)===veut) return;
  const v=veut?{i,nom:String(veut.nom||'')}:null;
  if(cpLecture()||!D.optsSet){ const id=ch01aId(o.E,o.dossier); D.PP.set(id,Object.assign({},D.PP.get(id)||{},{pres:v})); return; }
  await new Promise(res=>D.optsSet(o,{pres:v},()=>res())); }
/* Arrêtés de compte et Ordres de paiement ▸ Imprimer (Paulo, 14.11.2026 : « produis la même fenêtre dans arrêtés de compte et ordres de paiement ») : la liste de l'onglet
   au graphisme des listes, dans la fenêtre des documents (SGCD.tableVue : volet Réglages), à la place de « Imprimer le tableau (A4 paysage) » */
const TABLE_SEC={'ARRÊTÉS DE COMPTE':['arretes','Liste des arrêtés de compte (PDF)'],'ORDRES DE PAIEMENT':['ordres','Ordres de paiement (PDF)']};
async function imprimerTable(k){ const K=CCV.cur||{}; if(!K.C||!window.SGCD||!SGCD.tableVue) return; try{ try{ await DS.need(typeof CH01A_T!=='undefined'?CH01A_T:['cocodoc']); }catch(_){}
    SGCD.tableVue({C:K.C,p:K.p,doc:K.doc,id:K.id,sec:CCV.sec,touch:K.touch||(()=>{})},k); }
  catch(e){ console.error(e); toast('Document impossible à préparer : '+((e&&e.message)||e),true); } }
/* Arrêtés de compte ▸ Imprimer (Paulo, 15.11.2026 : « ajouter l'impression de la liste et les arrêtés de compte individuels lorsqu'un arrêté est sélectionné ») :
   « Liste des arrêtés de compte (PDF) » (la liste de l'onglet, jusque-là « Arrêtés de compte (PDF) ») et, quand un arrêté est choisi dans le tableau, « Arrêté de compte
   n° … · <entreprise> (PDF) » = son document (celui de Documents ▸ Arrêtés de compte, même enregistrement cocodoc finalpayment/<réf>), dans la fenêtre à la barre « Document
   PDF » ; pas encore créé : créé d'office sous son nom, comme l'ordre de paiement ; le paiement final se règle dans le volet Réglages (« Inclure le paiement final », coché
   d'office), sans la question que le moteur pose avant l'ouverture */
const arrChoisi=()=>{ const K=CCV.cur||{}, d=CCV.detSel; try{ return K.C&&d&&d.k==='arr'&&d.ref&&typeof ch01cRe==='function'?ch01cRe(K.C,d.ref):null; }catch(_){ return null; } };
const arrEnt=a=>{ try{ const C=(CCV.cur||{}).C||{}, x=(C.contrats||[]).find(c=>c.id===a.contratId), id=x&&x.contactId!=null?x.contactId:a.contactId; if(id==null) return '';
    const c=DS.get('contact',id); return String((c&&typeof contactName==='function'?contactName(c):ccEntName(C,id))||'').split('\n')[0].trim(); }catch(_){ return ''; } };
const arrLib=a=>{ const n=String(a.numero==null?'':a.numero).trim(), e=arrEnt(a); return 'Arrêté de compte'+(n?' n° '+n:'')+(e?' · '+e:''); };
async function ouvrirArrete(a){ const K=CCV.cur||{}; if(!a||!K.C||typeof ch01aNew!=='function'||typeof ch01cGuaranteeJob!=='function'||typeof ch01cDir!=='function') return;
  try{ await DS.need(typeof CH01A_T!=='undefined'?CH01A_T:['cocodoc']); }catch(_){}
  const E={C:K.C,p:K.p,doc:K.doc,id:K.id,sec:'ARRÊTÉS DE COMPTE',touch:K.touch||(()=>{})};
  const o={E,dossier:ch01cDir(a),type:'costControlGuaranteeSummary',nomDefaut:'Arrêté de compte',label:'Arrêté de compte',titre:'Arrêté de compte',fixe:'Arrêté de compte',final:true,
    job:rep=>ch01cGuaranteeJob(E,(typeof ch01cRe==='function'&&ch01cRe(E.C,a))||a,rep,o.final),sgBarre:'pdf'};
  try{ const r=ch01aRec(E,o.dossier);
    if(!(r&&r.doc)&&ch03dLecture(E)){ toast('Lecture seule : le document de cet arrêté de compte n’est pas encore créé.',true); return; }
    return await ch01aNew(o); }
  catch(e){ console.error(e); toast('Document impossible à préparer : '+((e&&e.message)||e),true); } }
const arrImp=()=>{ const a=arrChoisi(); return a?[{t:arrLib(a)+' (PDF)',dis:typeof ch01cGuaranteeJob!=='function',fn:()=>ouvrirArrete(a)}]:[]; };
async function imprimerComptes(){ const K=CCV.cur||{}; if(!K.C) return; try{ try{ await DS.need(typeof CH01A_T!=='undefined'?CH01A_T:['cocodoc']); }catch(_){}
    SGCD.comptesVue({C:K.C,p:K.p,doc:K.doc,id:K.id,sec:'COMPTES D’ENTREPRISE',touch:K.touch||(()=>{})}); }   /* fenêtre des documents, volet Réglages à droite (11.11.2026) */
  catch(e){ console.error(e); toast('Document impossible à préparer : '+((e&&e.message)||e),true); } }
/* onglet Contrôle du coût ▸ Imprimer (Paulo, 14.11.2026 : « lorsque je clique imprimer le tableau, je souhaite avoir la même mise en page que dans documents, et ouvrir
   la fenêtre du même type avec les options ») : le document « Contrôle des coûts » de Documents ▸ Contrôle du coût (même enregistrement cocodoc <id>/overview, mêmes
   réglages : format, colonnes, parties, positions, écritures, sauts de page), à la place de « Imprimer le tableau (A4 paysage) » ; pas encore créé : créé d'office */
const CC_DOC={dossier:'overview',type:'costControlOverview',nomDefaut:'Contrôle des coûts',label:'Contrôle des coûts',job:(E,rep)=>ch01aOverviewJob(E,rep)};
async function ouvrirListe(sec){ const L=LISTE_DOC[sec]||(sec==='CONTRÔLE DU COÛT'?CC_DOC:null), K=CCV.cur||{}; if(!L||!K.C||typeof ch01aOpen!=='function') return;
  try{ await DS.need(typeof CH01A_T!=='undefined'?CH01A_T:['cocodoc']); }catch(_){}
  const E={C:K.C,p:K.p,doc:K.doc,id:K.id,sec,touch:K.touch||(()=>{})};
  const o={E,dossier:L.dossier,type:L.type,nomDefaut:L.nomDefaut,label:L.label,fixe:L.nomDefaut,job:rep=>L.job(E,rep),sgBarre:'pdf'};   /* fenêtre ouverte par « Imprimer » : barre « Document PDF » */
  if(sec==='CONTRÔLE DU COÛT') try{ await suivreEcran(o); }catch(e){ console.error(e); }
  try{ const r=ch01aRec(E,o.dossier); if(r&&r.doc) return await ch01aOpen(o); return ch03dLecture(E)?await ouvrirEnLecture(o):await ch01aNew(o); }catch(e){ console.error(e); toast('Document impossible à préparer : '+e.message,true); } }
/* lecture seule et document pas encore créé : ouvert avec le modèle d'office, tenu dans la mémoire de la page le temps de la fenêtre — rien n'est enregistré (10.12.2026) */
async function ouvrirEnLecture(o){ const E=o.E, id=ch01aId(E,o.dossier), r0=DS.get('cocodoc',id)||null, t=await ch01aTplPick(ch01aType(o),E.p||{}); if(t==null) return; if(t==='aucun'){ ch01aOld(ch01aType(o),o.job,E); return; }
  const v={ID:id,PROJECT_ID:E.p?E.p.ID:(E.doc||{}).PROJECT_ID,COSTCONTROLDOCUMENT_ID:E.id,dossier:o.dossier,options:{},...(r0||{}),doc:{nom:o.fixe||o.nomDefaut||'',type:ch01aType(o),templateDesc:t.desc,jeu:t.jeu,fichier:t.fichier,report:JSON.parse(JSON.stringify(t.rep)),creeLe:today(),creePar:ME.id}};
  const T=DS.T.cocodoc||(DS.T.cocodoc={}), avant=new Set(document.querySelectorAll('.ov')), rendre=()=>{ if(T[id]===v){ if(r0) T[id]=r0; else delete T[id]; DS._idx={}; } };
  T[id]=v; DS._idx={}; try{ await ch01aOpen(o); }catch(e){ rendre(); throw e; }
  const ov=[...document.querySelectorAll('.ov')].find(x=>!avant.has(x)); if(!ov){ rendre(); return; }
  const ob=new MutationObserver(()=>{ if(!ov.isConnected){ ob.disconnect(); rendre(); } }); ob.observe(document.body,{childList:true}); }
/* ═══ Colonnes des listes des écritures (11.11.2026, Paulo : « adapter la liste des éléments selon les éléments visibles dans le tableau paiement, ou adjudication, etc. ;
   dans affichage adapter également les colonnes possibles selon l'ancien logiciel, pour chaque type de tableau ») : Mutations, Adjudications, Paiements ont chacune leur
   catalogue (colonnes d'origine pour ce type de liste) ; « Présentation » de ces listes = Standard (colonnes d'origine) · Personnalisée ·
   Affichage … (colonnes) (même fenêtre que le contrôle du coût, `ccAffichage` option `liste`, sans couleurs) ; choix enregistré dans le contrôle des coûts
   (C.listeColonnes = {mutations, adjudications, paiements} : clés des colonnes, dans l'ordre). Les colonnes d'origine du moteur gardent leur définition (tri, valeurs) ;
   `grid` enveloppé : seul le tableau de la liste (signature des colonnes d'origine) est modifié. */
const LCLE={MUTATIONS:'mutations',ADJUDICATIONS:'adjudications',PAIEMENTS:'paiements','ORDRES DE PAIEMENT':'ordres','ARRÊTÉS DE COMPTE':'arretes','COMPTES D’ENTREPRISE':'comptes'};
const LSIG={MUTATIONS:'numero,date,g,o,d,ttc,statut,remarque',ADJUDICATIONS:'lot,lt,e,type,net,num,date,statut',PAIEMENTS:'lot,lt,e,numero,dp,g,ht,tva,ttc,st,o',
  'ORDRES DE PAIEMENT':'lot,b,numero,m,s','ARRÊTÉS DE COMPTE':'numero,e,date,st,g,m,d,f,net','COMPTES D’ENTREPRISE':'e,c,a,ca,p,d'};
/* ═══ Colonnes par onglet (15.11.2026, Paulo : « dans la fenêtre affichage, adapter aux colonnes par éléments, dans ordres, arrêtés de compte, contrôle du coût, etc. : les
   colonnes qui peuvent s'afficher ne sont pas les mêmes ; adapte par élément selon les colonnes possibles dans l'ancien logiciel ») — dans les onglets Ordres de paiement,
   Arrêtés de compte et Comptes d'entreprise, « Présentation » ouvrait la fenêtre du contrôle du coût (ses 177 colonnes et les couleurs des écritures), sans effet sur leur
   tableau. Chaque onglet a maintenant son catalogue, comme les listes des écritures : les colonnes que l'ancien logiciel propose pour ce tableau, plus celles que l'écran de
   l'app avait déjà —
   · Ordres de paiement (tableau des paiements de l'ordre choisi ; la liste des ordres, à gauche, est fixe) : N° du lot, Bénéficiaire, N° Paiement, Paiements à ce jour,
     Contrats + avenants TTC, Paiements TTC ; ses options d'affichage (désignation du lot, date du paiement, compte du bénéficiaire) sont ici des colonnes ; Statut (écran de l'app) ;
   · Arrêtés de compte : N° du lot, Entreprise, Lot d'adjudication, Genre, Montant, Début et Échéance de la garantie, Numéro de la garantie (= n° de l'arrêté), Statut ; Date et
     Facture finale nette (écran de l'app) ;
   · Comptes d'entreprise (une ligne par entreprise dans l'app ; l'ancien logiciel détaille le compte de l'entreprise choisie, écriture par écriture) : lots, CFC, n° des contrats,
     compte d'entreprise et les montants du compte — contrats, avenants, contrats + avenants, paiements, sur contrat, hors contrat, renchérissement, contrat − paiements sur
     contrat, chacun TTC, HT et TVA ; les colonnes propres à une écriture (dates, statuts, n° de paiement, n° de facture…) n'ont pas de sens sur une ligne d'entreprise.
   Même menu que les listes (Standard · présentations enregistrées · Personnalisé … · Enregistrer · Gérer · Récupérer d'un autre projet), même enregistrement
   (C.listeColonnes.ordres | arretes | comptes, C.listePresentations, C.listePresActive) ; Standard = celui de l'ancien logiciel pour les ordres et les arrêtés (LSTD), colonnes
   d'origine de l'écran pour les comptes d'entreprise. Les documents PDF gardent leurs colonnes.
   LVAL : valeurs partagées par les catalogues et les totaux. */
const LLIB={'ORDRES DE PAIEMENT':'Paiements de l’ordre'};
/* Standard d'un onglet quand ce n'est pas celui de l'écran du moteur (Paulo, 15.11.2026, à la question « mettre par défaut les colonnes Standard de l'ancien logiciel
   (ordres, arrêtés) ? » : « Oui, par défaut ») — paiements de l'ordre : N° du lot, Bénéficiaire, N° Paiement, Paiements à ce jour, Contrats + avenants TTC, Paiements TTC
   (sans Statut) ; arrêtés de compte : N° du lot, Entreprise, Genre, Montant, Début et Échéance de la garantie (sans n° de l'arrêté, Date, Statut ni Facture finale nette :
   ces colonnes restent dans « Personnalisé … »). Un contrôle des coûts sans colonnes enregistrées prend ce Standard ; les colonnes d'origine de l'écran, choisies à la main,
   sont enregistrées comme une présentation personnalisée. */
const LSTD={'ORDRES DE PAIEMENT':['lot','b','numero','prev','ca','m'],'ARRÊTÉS DE COMPTE':['lotN','e','g','m','d','f']};
const lstd=sec=>LSTD[sec]||LSIG[sec].split(',');
/* tableau aux colonnes fixes : toujours son Standard, sans menu « Présentation » (Ordres de paiement, Paulo, 15.11.2026 : « supprimer ») — des colonnes enregistrées avant sont
   ignorées (le catalogue reste dans LDEF : il fournit « Paiements à ce jour » et « Contrats + avenants TTC ») */
const LFIXE={'ORDRES DE PAIEMENT':1};
function LVAL(C){ const cfg=!!(C.parametres||{}).arrondir, R5=v=>(typeof ch01aR==='function'?ch01aR(v,cfg):+v)||0, T=x=>typeof ch01aTot==='function'?ch01aTot(x):{net:docNet(x),tva:docTva(x)};
  const K=C.contrats||[], P=C.paiements||[], cE=new Map(), uni=L=>[...new Set(L.filter(x=>x!=null&&x!==''))], tri=L=>typeof cfcCmp==='function'?L.sort((x,y)=>cfcCmp(String(x),String(y))):L.sort();
  const tr=L=>L.reduce((a,x)=>{ const n=docNet(x), t=docTva(x); a.ht+=n-t; a.tva+=t; a.ttc+=n; return a; },{ht:0,tva:0,ttc:0});
  const V={
    /* paiement d'un ordre : paiements antérieurs (même règle et même arrondi que l'ordre imprimé), contrat payé et ses avenants liés */
    prev:x=>typeof ch01dPrevPays==='function'?ch01dPrevPays(C,x).reduce((s,y)=>s+R5(T(y).net),0):null,
    ca:x=>x.contratId&&typeof ch01dCtrSum==='function'?ch01dCtrSum(C,x):null,
    /* arrêté de compte : ligne {a, x, lot, cid} de la liste du moteur, ou l'arrêté lui-même */
    arr:r=>r&&r.a?r.a:r,
    lotArr:r=>{ if(r&&r.a&&r.lot&&(r.lot.numero||r.lot.texte)) return r.lot; const k=typeof ch01cCtr==='function'?ch01cCtr(C,V.arr(r)):{}; return (k.ctr||k.x||{}).lot||{}; },
    /* entreprise (n° d'adresse) : contrats, avenants et paiements — mêmes sommes que les colonnes d'origine de l'écran */
    ent:e=>{ let m=cE.get(e); if(m) return m; const KC=K.filter(c=>c.contactId===e), PP=P.filter(x=>x.contactId===e), c=tr(KC.filter(x=>x.type==='contrat')), a=tr(KC.filter(x=>x.type==='avenant')), sc=tr(PP.filter(x=>x.contratId)), tous=[...KC,...PP];
      m={c,a,ca:{ht:c.ht+a.ht,tva:c.tva+a.tva,ttc:c.ttc+a.ttc},p:tr(PP),sc,hc:tr(PP.filter(x=>!x.contratId)),re:tr(PP.filter(x=>x.genre==='rencherissement')),
        d:{ht:c.ht+a.ht-sc.ht,tva:c.tva+a.tva-sc.tva,ttc:c.ttc+a.ttc-sc.ttc},
        lots:tri(uni(tous.map(x=>(x.lot||{}).numero))).join(', '),lt:uni(tous.map(x=>(x.lot||{}).texte)).join(', '),cfc:tri(uni(tous.flatMap(x=>(x.lignes||[]).map(l=>l.cfc)))).join(', '),
        ctrN:uni(KC.filter(x=>x.type==='contrat').map(x=>x.numero)).join(', '),iban:uni(PP.map(x=>{ const b=x.banque||{}; return b.iban||b.compte||''; })).join(', ')}; cE.set(e,m); return m; }};
  return V; }
/* sommes d'une entreprise : [clé de colonne, clé de V.ent, titre, catégorie] — TTC = colonne d'origine de l'écran pour c, a, ca, p, d */
const LENT=[['c','c','Contrats','Adjudication'],['a','a','Avenants','Adjudication'],['ca','ca','Contrats + avenants','Adjudication'],['p','p','Paiements','Paiements'],['sc','sc','Paiements sur contrat','Paiements'],
  ['hc','hc','Paiements hors contrat','Paiements'],['re','re','Renchérissement','Paiements'],['d','d','Contrat − pmts sur contrat','Différences']];
function LDEF(sec,C){ const E2=x=>esc(String(x??'')), N=v=>v||v===0?num(v):'', ent=id=>id==null?'':E2(ccEntName(C,id)), R=ccCalc(C), cfcLib=c=>c?E2(c+' '+(R.lbl.get(String(c))||'')):'';
  const ctr=id=>(C.contrats||[]).find(c=>c.id===id)||null, payDe=c=>(C.paiements||[]).filter(x=>x.contratId===c.id), avDe=c=>(C.contrats||[]).filter(a=>a.contratParentId===c.id&&a.lieAuContrat!==false);
  const col=(cat,k,t,l,w,f,o)=>[k,Object.assign({t,l:l||t,cat,col:Object.assign({k,t,w,f},o||{})})];
  const r=(o)=>Object.assign({cls:'r'},o||{});
  if(sec==='MUTATIONS') return Object.fromEntries([
    col('Mutation','numero','N°','Numéro de mutation',50,null,r()),col('Mutation','date','Date','Date de la mutation',86),col('Mutation','g','Genre','Genre de mutation',140),
    col('Mutation','centre','Centre','Mutations 1 ou Mutations 2 (DG révisé 2)',100,m=>m.centre===2?'Mutations 2':'Mutations 1'),col('Mutation','statut','Statut','Statut de la mutation',110),
    col('Mutation','remarque','Remarque','Remarque (affichée dans le contrôle du coût)',220),col('Mutation','com','Commentaire','Commentaire',220,m=>E2(m.commentaire)),
    col('Positions','o','Origine','Origine de la mutation (CFC et désignation)',200),col('Positions','entO','Entreprise d’origine','Entreprise de l’origine',180,m=>m.origine?ent(m.origine.contactId):''),
    col('Positions','d','Destination / position','Destination de la mutation ou position (CFC et désignation)',200),col('Positions','entD','Entreprise','Entreprise de la destination / position',180,m=>ent((m.destination||{}).contactId)),
    col('Positions','cp','Contreparties','Contreparties : CFC de l’autre côté du transfert',96,m=>m.origine&&m.origine.cfc?'['+E2(m.origine.cfc)+']':''),
    col('Montants','ht','Montant HT','Montant HT',110,m=>N(m.ht),r()),col('Montants','tvaM','TVA','Montant de la TVA',90,m=>N(m.tva!=null?+m.tva:(+m.ttc||0)-(+m.ht||0)),r()),
    col('Montants','taux','Taux TVA','Taux de TVA',70,m=>m.tauxTVA!=null?num(+m.tauxTVA,1)+' %':'',r()),col('Montants','ttc','Montant TTC','Montant TTC',110),
    col('Montants','transf','Transferts TTC','Transferts TTC',110,m=>/^transfert/.test(m.genre||'')?N(m.ttc):'',r()),col('Montants','modif','Modifications TTC','Modifications TTC (variations de coût)',110,m=>m.genre==='variation'?N(m.ttc):'',r()),
    col('Montants','renc','Renchérissement TTC','Renchérissement TTC',110,m=>m.genre==='rencherissement'?N(m.ttc):'',r())]);
  if(sec==='ADJUDICATIONS'){ const T=c=>ch01aTot(c), CA=c=>c.type==='avenant'?null:[c,...avDe(c)].reduce((a,x)=>{ const t=T(x); return {ht:a.ht+t.ht,ttc:a.ttc+t.net}; },{ht:0,ttc:0}), PY=c=>c.type==='avenant'?null:payDe(c).reduce((a,x)=>a+docNet(x),0);
    const lig=(c,k)=>[...new Set((c.lignes||[]).map(l=>l[k]).filter(Boolean))].join(', ');
    return Object.fromEntries([
    col('Adjudication','lot','N°','N° du lot d’adjudication',70),col('Adjudication','lt','Lot d’adjudication','Lot d’adjudication',200),col('Adjudication','e','Entreprise','Entreprise (adjudicataire)',240),
    col('Adjudication','type','Genre','Contrat ou avenant',80),col('Adjudication','num','Numéro du contrat','Numéro du contrat (avenant : contrat-avenant)',110),col('Adjudication','date','Date','Date du contrat',86),
    col('Adjudication','statut','Statut','Statut du contrat',110),col('Adjudication','des','Désignation','Désignation du contrat',160,c=>E2(c.designation)),col('Adjudication','desc','Description','Description du contrat',240,c=>E2(c.description)),
    col('Adjudication','niv','Niveau des prestations','Niveau des prestations',96,c=>+c.niveauPrestations?num(+c.niveauPrestations,0)+' %':'',r()),col('Adjudication','gar','Délai de garantie','Délai de garantie',140,c=>E2(c.delaiGarantie)),
    col('Adjudication','prio','Prioritaire','Contrat prioritaire sur le devis pour le coût probable',80,c=>c.type==='avenant'?'':c.prioritaireSurDevis!==false?'Oui':'Non'),
    col('Adjudication','lie','Lié au contrat','Avenant lié au contrat',90,c=>c.type!=='avenant'?'':c.lieAuContrat!==false?'Oui':'Non'),
    col('Adjudication','ouv','Ouvrage','Ouvrage des positions',100,c=>E2(lig(c,'ouvrage'))),col('Adjudication','loc','Localisation','Localisation des positions',100,c=>E2(lig(c,'localisation'))),
    col('Montants','ht','Montant HT','Montant HT du contrat ou de l’avenant',110,c=>N(T(c).ht),r()),col('Montants','tva','TVA','TVA du contrat ou de l’avenant',90,c=>N(T(c).tva),r()),col('Montants','net','Montant TTC','Montant TTC du contrat ou de l’avenant',120),
    col('Montants','ctr','Contrats TTC','Contrats TTC',110,c=>c.type==='avenant'?'':N(T(c).net),r()),col('Montants','av','Avenants TTC','Avenants TTC',110,c=>c.type==='avenant'?N(T(c).net):'',r()),
    col('Montants','caht','Contrats + avenants HT','Contrat et ses avenants liés, HT',120,c=>{ const a=CA(c); return a?N(a.ht):''; },r()),col('Montants','ca','Contrats + avenants TTC','Contrat et ses avenants liés, TTC',130,c=>{ const a=CA(c); return a?N(a.ttc):''; },r()),
    col('Paiements','pay','Paiements TTC','Paiements sur ce contrat, TTC',120,c=>{ const v=PY(c); return v==null?'':N(v); },r()),
    col('Paiements','reste','Contrat − paiements TTC','(Contrat + avenants) − paiements sur contrat, TTC',140,c=>{ const a=CA(c), v=PY(c); return a?N(a.ttc-v):''; },r()),
    col('Paiements','nbp','Nombre de paiements','Nombre de paiements sur ce contrat',90,c=>c.type==='avenant'?'':String(payDe(c).length||''),r()),
    col('Paiements','fin','Paiement final','Paiement final comptabilisé',90,c=>c.type==='avenant'?'':payDe(c).some(x=>x.dernier)?'Oui':'')]); }
  if(sec==='PAIEMENTS'){ const cond=(x,k)=>(x.conditions||[]).find(c=>c.kind===k), b=x=>x.banque||{};
    return Object.fromEntries([
    col('Paiement','lot','N°','N° du lot d’adjudication',70),col('Paiement','lt','Lot d’adjudication','Lot d’adjudication',170),col('Paiement','e','Entreprise','Entreprise',220),
    col('Paiement','numero','N° pmt','Numéro de paiement',60),col('Paiement','dp','Date pmt','Date du paiement',86),col('Paiement','g','Genre','Genre de paiement',140),col('Paiement','st','Statut','Statut du paiement',90),
    col('Paiement','o','Ordre','Numéro de l’ordre de paiement',60),col('Paiement','ctr','N° du contrat','Numéro du contrat payé',90,x=>{ const c=x.contratId&&ctr(x.contratId); return c?E2(c.numero):''; }),
    col('Paiement','nf','N° de facture','Numéro de facture',110,x=>E2(x.numeroFacture)),col('Paiement','df','Date de facture','Date de la facture',86,x=>dfr(x.dateFacture),{v:x=>x.dateFacture}),
    col('Paiement','com','Commentaire','Commentaire',160,x=>E2(x.commentaire)),col('Paiement','desc','Description','Description du paiement',220,x=>E2(x.description)),
    col('Paiement','der','Dernier paiement','Dernier paiement (paiement final)',90,x=>x.dernier?'Oui':''),col('Paiement','niv','Niveau des prestations','Niveau des prestations',96,x=>+x.niveauPrestations?num(+x.niveauPrestations,0)+' %':'',r()),
    col('Montants','brut','Montant brut','Montant brut (cumul des acomptes pour une situation)',110,x=>N(docBrut(x)),r()),col('Montants','ht','Paiements HT','Paiement HT',110),col('Montants','tva','TVA','TVA du paiement',90),col('Montants','ttc','Paiements TTC','Paiement TTC',120),
    col('Montants','sc','Paiements sur contrat TTC','Paiement sur contrat, TTC',130,x=>x.contratId?N(docNet(x)):'',r()),col('Montants','hc','Paiements hors contrat TTC','Paiement hors contrat, TTC',130,x=>x.contratId?'':N(docNet(x)),r()),
    col('Montants','renc','Renchérissement TTC','Paiement de renchérissement, TTC',120,x=>x.genre==='rencherissement'?N(docNet(x)):'',r()),
    col('Montants','ret','Retenue de garantie','Retenue de garantie du paiement',110,x=>{ const c=cond(x,4); return c&&c.appliquee!==false&&+c.montant?N(+c.montant):''; },r()),
    col('Montants','prev','Paiements à ce jour','Paiements à ce jour (déduits du paiement)',120,x=>{ const c=cond(x,20); return c&&+c.valeur?N(+c.valeur):''; },r()),
    col('Banque','iban','Compte d’entreprise','Compte de l’entreprise (IBAN)',170,x=>E2(b(x).iban||b(x).compte||b(x).texteCompte)),col('Banque','benef','Bénéficiaire','Bénéficiaire',170,x=>E2(b(x).nom)),
    col('Banque','mo','Compte du MO','Compte du maître d’ouvrage',150,x=>E2(b(x).compteMO))]); }
  /* onglets Ordres de paiement (paiements de l'ordre), Arrêtés de compte, Comptes d'entreprise (15.11.2026) : colonnes de l'ancien logiciel pour le tableau, plus celles de l'écran de l'app */
  const V=LVAL(C), colN=(cat,k,t,l,w,val,sansZero)=>col(cat,k,t,l,w,x=>{ const v=val(x); return v==null||!isFinite(v)||(sansZero&&!v)?'':num(v); },{cls:'r',v:x=>{ const v=val(x); return v==null||!isFinite(v)?null:+v; }});
  const colT=(cat,k,t,l,w,val,o)=>col(cat,k,t,l,w,x=>E2(val(x)),Object.assign({v:x=>{ const v=val(x); return v==null?'':v; }},o||{})), colD=(cat,k,t,l,w,val)=>col(cat,k,t,l,w,x=>dfr(val(x)),{v:val});
  if(sec==='ORDRES DE PAIEMENT'){ const b=x=>x.banque||{};
    return Object.fromEntries([
    col('Paiement','lot','N°','N° du lot d’adjudication (CFC)',60),colT('Paiement','lt','Lot d’adjudication','Désignation du lot d’adjudication',170,x=>(x.lot||{}).texte),
    col('Paiement','b','Bénéficiaire','Bénéficiaire (entreprise)',280),colT('Paiement','iban','Compte d’entreprise','Compte du bénéficiaire (IBAN)',190,x=>b(x).iban||b(x).compte||b(x).texteCompte),
    col('Paiement','numero','N° Paiement','Numéro de paiement',80),colD('Paiement','dp','Date pmt','Date du paiement',86,x=>x.datePaiement),col('Paiement','s','Statut','Statut du paiement',90),
    colN('Montants','prev','Paiements à ce jour','Paiements à ce jour : paiements antérieurs sur le même contrat (hors contrat : même entreprise et même lot), TTC',130,x=>V.prev(x),true),
    colN('Montants','ca','Contrats + avenants TTC','Contrat payé et ses avenants liés, TTC',140,x=>V.ca(x)),col('Montants','m','Paiements TTC','Paiement TTC',130)]); }
  if(sec==='ARRÊTÉS DE COMPTE') return Object.fromEntries([
    col('Arrêté de compte','numero','N°','Numéro de la garantie (numéro de l’arrêté de compte)',50),colT('Arrêté de compte','lotN','N° du lot','N° du lot d’adjudication (CFC)',70,r=>V.lotArr(r).numero),
    colT('Arrêté de compte','lotT','Lot d’adjudication','Désignation du lot d’adjudication',180,r=>V.lotArr(r).texte),col('Arrêté de compte','e','Entreprise','Entreprise',240),
    col('Arrêté de compte','date','Date','Date de l’arrêté de compte',86),col('Arrêté de compte','st','Statut','Statut de l’arrêté de compte',100),
    col('Garantie','g','Genre de garantie','Genre de garantie',130),col('Garantie','m','Montant de garantie','Montant de garantie',130),col('Garantie','d','Début de la garantie','Début de la garantie',120),col('Garantie','f','Echéance de la garantie','Échéance de la garantie',130),
    col('Montants','net','Facture finale nette','Facture finale nette, TTC',130)]);
  if(sec==='COMPTES D’ENTREPRISE'){ const X=e=>V.ent(e), min=t=>t.charAt(0).toLowerCase()+t.slice(1);
    const mont=cat=>LENT.filter(x=>x[3]===cat).flatMap(([k,s,t])=>{ const w=k==='d'?200:k==='ca'?150:130;
      return [['c','a','ca','p','d'].includes(k)?col(cat,k,k==='d'?'Contrat − paiements sur contrat TTC':t+' TTC',k==='d'?'(Contrats + avenants) − paiements sur contrat, TTC':t+' TTC',w):colN(cat,k,t+' TTC',t+' TTC',w,e=>X(e)[s].ttc),
        colN(cat,k+'HT',t+' HT',t+' HT',w,e=>X(e)[s].ht),colN(cat,k+'TVA','TVA '+min(t),'TVA '+min(t),w,e=>X(e)[s].tva)]; });
    return Object.fromEntries([
    col('Entreprise','e','Entreprise','Entreprise',280),
    colT('Subdivision','lots','N° du lot','Numéros des lots d’adjudication de ses contrats et de ses paiements',110,e=>X(e).lots),colT('Subdivision','lt','Lot d’adjudication','Désignation des lots d’adjudication',200,e=>X(e).lt),
    colT('Subdivision','cfc','CFC','Numéros CFC de ses contrats et de ses paiements',140,e=>X(e).cfc),
    ...mont('Adjudication'),colT('Adjudication','ctrN','Numéro du contrat','Numéros de ses contrats',110,e=>X(e).ctrN),
    ...mont('Paiements'),colT('Paiements','iban','Compte d’entreprise','Compte de l’entreprise (IBAN de ses paiements)',190,e=>X(e).iban),
    ...mont('Différences')]); }
  return {}; }
const listeCols=(sec,o)=>{ const C=CCV.cur&&CCV.cur.C; if(!C) return; let keys=LFIXE[sec]?null:(C.listeColonnes||{})[LCLE[sec]]; if(!keys||!keys.length) keys=LSTD[sec]; if(!keys||!keys.length) return;
  const D=LDEF(sec,C), base=new Map(o.cols.map(c=>[c.k,c])); let L=keys.map(k=>base.get(k)||(D[k]&&D[k].col)).filter(Boolean); if(LFIXE[sec]) L=L.map(c=>c.k==='b'?Object.assign({},c,{w:null}):c.w>120?Object.assign({},c,{w:120}):c);   /* colonnes fixes : le bénéficiaire prend la place restante, tout tient dans le panneau */
  if(L.length) o.cols=L; };
/* Paiements : toujours dans l'ordre des numéros de paiement (Paulo, 11.11.2026 : « supprimer le tri et laisser trier par numéro de paiement ») — bouton « Tri » du
   moteur retiré, pas de tri par les titres de colonnes ; le filtre et le récapitulatif de TVA restent. Le PDF « Rapport des paiements » aussi (ch01dOpt enveloppé : tri enregistré ignoré). */
if(typeof ch01dOpt==='function'){ const o0=ch01dOpt; ch01dOpt=function(C){ return Object.assign({},o0.apply(this,arguments),{tri:'numero'}); }; }   /* écran et PDF « Rapport des paiements » */
const payNum=(el,o)=>{ if(Array.isArray(o.rows)) o.rows=o.rows.slice().sort((a,b)=>cmp(String(a.numero??''),String(b.numero??''))||cmp(a.datePaiement,b.datePaiement));
  o.sort=null; o.noSort=true; const bar=el&&el.previousElementSibling;
  if(bar&&bar.classList&&bar.classList.contains('ph2')) [...bar.querySelectorAll('button')].forEach(b=>{ const d=b._sgB||{}; if(d.label==='Tri'||d.t==='Tri') b.remove(); }); };
/* pied des listes des écritures (Paulo, 11.11.2026 : « aligner les montants avec les colonnes en lien », « pour les 3 listes ») : lignes dans le tableau même (tfoot),
   chaque montant sous sa colonne — Paiements : récapitulatif de la TVA (case du moteur, remplace sa carte séparée) puis total ; Mutations : par genre (transferts : montants
   déplacés, sans effet sur le DG révisé) puis total des mutations (modifications + renchérissement = chiffre « Variation TTC » du bandeau) ; Adjudications : contrats, avenants, total.
   Colonnes additionnées : celles qui portent un montant (SOMME) ; les autres restent vides. */
function SOMME(sec,C){ const T=x=>typeof ch01aTot==='function'?ch01aTot(x):{ht:docNet(x)-docTva(x),tva:docTva(x),net:docNet(x)}, G=m=>/^transfert/.test(m.genre||'')?'tr':m.genre==='rencherissement'?'re':m.genre==='variation'?'mo':'';
  if(sec==='PAIEMENTS'){ const ret=x=>{ const c=(x.conditions||[]).find(c=>c.kind===4&&c.appliquee!==false); return c&&+c.montant?+c.montant:null; };
    return {ht:x=>docNet(x)-docTva(x),tva:x=>docTva(x),ttc:x=>docNet(x),brut:x=>docBrut(x),sc:x=>x.contratId?docNet(x):null,hc:x=>x.contratId?null:docNet(x),renc:x=>x.genre==='rencherissement'?docNet(x):null,ret}; }
  if(sec==='MUTATIONS') return {ht:m=>+m.ht||0,tvaM:m=>m.tva!=null?+m.tva:(+m.ttc||0)-(+m.ht||0),ttc:m=>+m.ttc||0,transf:m=>G(m)==='tr'?+m.ttc||0:null,modif:m=>G(m)==='mo'?+m.ttc||0:null,renc:m=>G(m)==='re'?+m.ttc||0:null};
  if(sec==='ADJUDICATIONS'){ const avs=c=>(C.contrats||[]).filter(a=>a.contratParentId===c.id&&a.lieAuContrat!==false), PY=c=>(C.paiements||[]).filter(x=>x.contratId===c.id).reduce((a,x)=>a+docNet(x),0);
    const CA=c=>c.type==='avenant'?null:[c,...avs(c)].reduce((a,x)=>({ht:a.ht+T(x).ht,ttc:a.ttc+T(x).net}),{ht:0,ttc:0});
    return {net:c=>docNet(c),ht:c=>T(c).ht,tva:c=>T(c).tva,ctr:c=>c.type==='avenant'?null:T(c).net,av:c=>c.type==='avenant'?T(c).net:null,caht:c=>{ const a=CA(c); return a?a.ht:null; },ca:c=>{ const a=CA(c); return a?a.ttc:null; },
      pay:c=>c.type==='avenant'?null:PY(c),reste:c=>{ const a=CA(c); return a?a.ttc-PY(c):null; }}; }
  if(sec==='ORDRES DE PAIEMENT') return {m:x=>docNet(x)};   /* paiements à ce jour, contrats + avenants : pas additionnés (plusieurs paiements d'un même contrat) */
  if(sec==='ARRÊTÉS DE COMPTE'){ const V=LVAL(C); return {m:r=>+((V.arr(r).garantie||{}).montant)||0,net:r=>docNet(V.arr(r))}; }
  if(sec==='COMPTES D’ENTREPRISE'){ const V=LVAL(C), o={}; LENT.forEach(([k,s])=>{ o[k]=e=>V.ent(e)[s].ttc; o[k+'HT']=e=>V.ent(e)[s].ht; o[k+'TVA']=e=>V.ent(e)[s].tva; }); return o; }
  return {}; }
function piedListe(sec,el,o){ const C=CCV.cur&&CCV.cur.C, t=el&&el.querySelector(':scope>table.g'); if(!C||!t||!Array.isArray(o.rows)) return; const S=SOMME(sec,C), R=o.rows, L=[];
  const somme=(lib,sub,cls,tip)=>{ const v={}; o.cols.forEach(c=>{ const f=S[c.k]; if(!f) return; let n=null; sub.forEach(x=>{ const y=f(x); if(y!=null&&isFinite(y)) n=(n||0)+(+y); }); v[c.k]=n; }); L.push({lib,v,cls,tip}); };
  if(sec==='PAIEMENTS'){ const on=typeof ch01dOpt==='function'&&ch01dOpt(C).recapTVA;
    if(on&&typeof ch01dVat==='function'){ const cfg=!!(C.parametres||{}).arrondir, J=x=>typeof ch01aJd==='function'?ch01aJd(x):String(x);
      L.push({lib:'Récapitulatif de la TVA',v:{},cls:'s'}); ch01dVat(R,cfg).slice().sort((a,b)=>a.taux-b.taux).forEach(m=>L.push({lib:'TVA '+J(m.taux)+' %',v:{ht:m.ht,tva:m.tva,ttc:m.ttc}})); }
    somme('Total',R,'t'); }
  if(sec==='MUTATIONS'){ const G=m=>/^transfert/.test(m.genre||'')?'tr':m.genre==='rencherissement'?'re':m.genre==='variation'?'mo':'';
    const mo=R.filter(m=>G(m)==='mo'), re=R.filter(m=>G(m)==='re'), tr=R.filter(m=>G(m)==='tr'), au=R.filter(m=>!G(m));
    if(mo.length) somme('Modifications',mo); if(re.length) somme('Renchérissement',re); if(au.length) somme('Autres',au);
    if(tr.length) somme('Transferts',tr,'','Montants déplacés d’une position à l’autre : sans effet sur le devis général révisé (origine −, destination +)');
    somme('Total des mutations',R.filter(m=>G(m)!=='tr'),'t','Modifications et renchérissement : effet sur le devis général révisé (Variation TTC)'); }
  if(sec==='ADJUDICATIONS'){ somme('Montant des contrats',R.filter(c=>c.type!=='avenant')); somme('Montant des avenants',R.filter(c=>c.type==='avenant')); somme('Total des adjudications',R,'t'); }
  if((sec==='ORDRES DE PAIEMENT'||sec==='ARRÊTÉS DE COMPTE'||sec==='COMPTES D’ENTREPRISE')&&R.length&&o.cols.some(c=>S[c.k])) somme('Total',R,'t');   /* onglets (15.11.2026) : un total sous chaque colonne de montant */
  if(!L.length) return; const A=o.cols.map((c,j)=>S[c.k]?j:-1).filter(j=>j>=0), a0=A.length?Math.min(...A):o.cols.length, E2=x=>esc(String(x??''));
  const tf=document.createElement('tfoot'); tf.className='sgce-pied';
  tf.innerHTML=L.map(r=>'<tr class="'+(r.cls||'')+'"'+(r.tip?' title="'+E2(r.tip)+'"':'')+'>'+(a0>0?'<td class="lb" colspan="'+a0+'">'+E2(r.lib)+'</td>':'')+o.cols.slice(a0).map((c,j)=>{ const v=r.v[c.k];
    return '<td class="'+(c.cls||'')+(S[c.k]?' r':'')+'"'+(a0===0&&j===0?' title="'+E2(r.lib)+'"':'')+'>'+(v!=null&&S[c.k]?num(v):'')+'</td>'; }).join('')+'</tr>').join('');
  t.append(tf); return true; }
/* ═══ Onglet Documents (15.11.2026, annotations de Paulo) ═══
   · Fichiers déposés (« ne comprend que les fichiers importés hors de l'app ; ne pas afficher les documents se trouvant dans les sections ; le cas échéant créer des titres par
     type de document ») : la liste du moteur (ccDocsDraw) montrait tout le dossier du contrôle des coûts, documents et PDF de chaque rubrique compris. Gardés : le dossier
     « documents » (dépôts faits ici) et « entrepreneurInvoices/<n° de paiement> » (factures d'entreprise jointes aux paiements, reprises de l'ancien logiciel) ; les documents
     et PDF des rubriques restent dans leur rubrique. Un titre par type de document : celui choisi à la main (clic droit ▸ Type de document, champ TYPE_DOC du fichier), sinon
     le sous-dossier de « documents », sinon reconnu au nom du fichier (FT_MOTS), sinon « Autres documents ». Ordre fixe : type, puis nom.
   · Comptes d'entreprise (« indiquer dans les colonnes si le document a été créé, commentaires, etc. ») : colonnes Document, PDF créé le, Validé le, Commentaire.
   · Paiements (« je souhaite créer des fichiers pdf des bons de paiement individuels ou groupe de bons de paiement ») : tableau « Bons de paiement » à choix multiple
     (Cmd-clic, Maj-clic), boutons Ouvrir, Créer le PDF, Ouvrir le PDF ; PDF rangés dans …/coco/payments/bons avec GENRE_DOC « bon:<id> » ou « bons:<id>,<id>… »
     (registre daté et archive définitive, comme les autres PDF) ; colonnes Bon de paiement PDF (date du dernier), Validé le, Commentaire. */
const ctxE=sec=>{ const K=CCV.cur||{}; return {C:K.C,p:K.p,doc:K.doc,id:K.id,sec:sec||CCV.sec,touch:K.touch||(()=>{})}; };
const peutDepot=()=>{ const E=ctxE(); return !!E.C&&!(typeof ch03dLecture==='function'&&ch03dLecture(E))&&(typeof sgDroit!=='function'||sgDroit('documents','depot')); };
const jourF=v=>v?dfrT(String(v).slice(0,10)):'';
const propreNom=t=>String(t||'').replace(/["*\/:;<>?|\\]+/g,'-').replace(/\s+/g,' ').trim().slice(0,90);
const pdfsDu=dos=>{ if(!dos||typeof ch03aDos!=='function') return []; try{ return DS.by(CH03A_T,'DOSSIER',ch03aDos(dos)).filter(r=>/\.pdf$/i.test(r.NOM||'')&&!['supprime','archive'].includes(r.ETAT_PDF||'')); }catch(_){ return []; } };
const pdfRecent=L=>{ const V=L.filter(r=>r.ETAT_PDF==='valide').sort((a,b)=>String(b.VALIDE_LE||'').localeCompare(String(a.VALIDE_LE||''))); return V[0]||L.slice().sort((a,b)=>String(b.MODIFIED||'').localeCompare(String(a.MODIFIED||'')))[0]||null; };
/* colonnes « PDF » d'un tableau de l'onglet Documents : pdfs(ligne) → fichiers PDF en cours de la ligne */
const colsPdf=(pdfs,t,w)=>{ const P=r=>pdfRecent(pdfs(r));
  return [{k:'pdfLe',t:t||'PDF créé le',w:w||128,f:r=>{ const p=P(r); return p?'<span class="sgce-ok" title="'+esc(p.NOM)+'">✓</span> '+esc(jourF(p.MODIFIED)):''; },v:r=>{ const p=P(r); return p?String(p.MODIFIED||''):''; }},
    {k:'pdfVal',t:'Validé le',w:96,f:r=>{ const p=P(r); return p&&p.ETAT_PDF==='valide'?'<span class="sgce-val">'+esc(jourF(p.VALIDE_LE))+'</span>':''; },v:r=>{ const p=P(r); return p&&p.ETAT_PDF==='valide'?String(p.VALIDE_LE||''):''; }},
    {k:'pdfCom',t:'Commentaire',f:r=>{ const p=P(r); return p?esc(p.COMMENTAIRE||''):''; },v:r=>{ const p=P(r); return p?String(p.COMMENTAIRE||''):''; }}]; };
/* ── Fichiers déposés ── */
const FT_SIG='d,NOM,EXT,TAILLE,PAGES,MODIFIED,USERID';
const FT_TYPES=['Garanties','Factures d’entreprise','Contrats et avenants','Offres','Bons et ordres de paiement','Arrêtés de compte','Correspondance','Procès-verbaux','Plans','Photos','Autres documents'];
const FT_MOTS=[['Garanties',/garantie|caution/i],['Bons et ordres de paiement',/bons?[ _-]*de[ _-]*paiement|ordres?[ _-]*de[ _-]*paiement|(^|[ _.-])BOP([ _.-]|$)/i],['Arrêtés de compte',/arr[êe]t[ée]s?[ _-]*de[ _-]*compte|d[ée]compte[ _-]*final/i],
  ['Plans',/(^|[ _.-])plans?([ _.-]|$)|coupe|fa[çc]ade/i],['Factures d’entreprise',/facture|situation|acompte|d[ée]compte/i],['Contrats et avenants',/contrat|avenant|commande|adjudication/i],['Offres',/offre|soumission|devis/i],
  ['Correspondance',/lettre|courrier|courriel|e-?mail/i],['Procès-verbaux',/(^|[ _.-])pv([ _.-]|$)|proc[èe]s[ _-]*verbal|s[ée]ance/i]];
const ftSous=r=>{ const m=/\/coco(?:\/(.*))?$/.exec(String(r.DOSSIER||'')); return m?(m[1]||''):null; };
const ftGarde=r=>{ const s=ftSous(r); if(s==null) return false; const a=s.split('/')[0]; return (a==='documents'||a==='entrepreneurInvoices')&&String(r.EXT||'').toLowerCase()!=='dpdoc'; };
const ftType=r=>{ const t=String(r.TYPE_DOC||'').trim(); if(t) return t; const P=(ftSous(r)||'').split('/'); if(P[0]==='entrepreneurInvoices') return 'Factures d’entreprise'; if(P[0]==='documents'&&P[1]) return P.slice(1).join(' › ');
  const n=String(r.NOM||''); if(/^(jpe?g|png|heic|heif|gif|webp|tiff?)$/i.test(String(r.EXT||''))&&!/plan/i.test(n)) return 'Photos'; const m=FT_MOTS.find(x=>x[1].test(n)); return m?m[0]:'Autres documents'; };
/* fichier qui porte en principe un compte bancaire (bons et ordres de paiement, factures d'entreprise) : jamais servi au collaborateur. Une image est aussi jugée à son nom.
   ⚠ JUMELLE de _sg_fichier_bancaire (serveur_deltasub.py), avec FT_MOTS : les modifier ensemble ; lue par l'essai d'un profil (sg3_essai.js) */
SGCC.fichierBancaire=r=>{ const s=ftSous(r); if(s==null) return false; const P=s.split('/'); if(['payments','paymentorder','entrepreneurInvoices'].includes(P[0])) return true; if(P[0]!=='documents') return false;
  const m=FT_MOTS.find(x=>x[1].test(String(r.NOM||''))); return ['Factures d’entreprise','Bons et ordres de paiement'].includes(String(r.TYPE_DOC||'').trim()||P[1]||(m?m[0]:'')); };
const ftRang=t=>{ const i=FT_TYPES.indexOf(t); return i<0?FT_TYPES.length-1.5:i; };   /* types libres (sous-dossiers) : juste avant « Autres documents » */
const FT_AIDE='Fichiers reçus de l’extérieur (garanties, factures d’entreprise, contrats signés, courriers…) : déposez-les ici ou cliquez sur « Ajouter … ». Les documents et les PDF créés dans l’app sont dans leur rubrique.';
function ftAppliquer(o){ const C=(CCV.cur||{}).C||{};
  const R=(o.rows||[]).filter(ftGarde).map(r=>({r,t:ftType(r)})).sort((a,b)=>ftRang(a.t)-ftRang(b.t)||cmp(a.t,b.t)||(typeof ch03aOrdre==='function'?ch03aOrdre(a.r,b.r):cmp(a.r.NOM,b.r.NOM)));
  o.rows=R.map(x=>x.r); o.noSort=true; o.sort=null; if(o.state) o.state.sort=null; o._sgFtT=new Map(R.map(x=>[String(x.r.ID),x.t]));
  if(!o._sgFtC){ const B=new Map(o.cols.map(c=>[c.k,c])), pay=r=>{ const m=/\/coco\/entrepreneurInvoices\/([^/]+)/.exec(String(r.DOSSIER||'')); if(!m) return ''; const x=(C.paiements||[]).find(y=>String(y.numero)===m[1]); return 'Paiement n° '+m[1]+(x?' · '+ccEntName(C,x.contactId):''); };
    o._sgFtC=[B.get('NOM'),{k:'ratt',t:'Rattaché à',w:250,f:r=>esc(pay(r)),v:pay},B.get('EXT'),B.get('TAILLE'),B.get('PAGES'),B.get('MODIFIED'),B.get('USERID')].filter(Boolean);
    o.empty='Aucun fichier déposé pour ce contrôle des coûts.'; }
  const avec=o.rows.some(r=>/\/coco\/entrepreneurInvoices\//.test(String(r.DOSSIER||''))); o.cols=o._sgFtC.filter(c=>c.k!=='ratt'||avec); }
function ftGroupes(el,o){ const tb=el.querySelector(':scope>table.g>tbody'); if(!tb) return; const n=(o.cols||[]).length, T=o._sgFtT||new Map(), N={}; let cur=null; T.forEach(t=>{ N[t]=(N[t]||0)+1; });
  [...tb.rows].forEach(tr=>{ const t=T.get(tr.dataset.k); if(t==null||t===cur) return; cur=t; const g=document.createElement('tr'); g.className='sgce-ftg'; g.innerHTML='<td colspan="'+n+'">'+esc(t)+'<small>'+N[t]+' fichier'+(N[t]>1?'s':'')+'</small></td>'; tb.insertBefore(g,tr); });
  const w=el.parentNode, hint=w&&[...w.children].find(x=>x!==el&&/^Dossier « Documents » du contrôle des coûts/.test(x.textContent||'')); if(hint) hint.textContent=FT_AIDE; }
function ftSetType(L,t){ const ops=L.map(r=>{ const cur=DS.get(CH03A_T,r.ID)||r, val=Object.assign({},cur); if(t) val.TYPE_DOC=t; else delete val.TYPE_DOC; return {t:CH03A_T,id:cur.ID,val,bseq:ctBseq(CH03A_T,cur.ID)}; });
  if(ops.length) DS.commit(ops).catch(e=>{ if(!(e&&e.conflict)) toast((e&&e.message)||String(e),true); }); }
function ftMenu(e,pane){ const tr=e.target.closest&&e.target.closest('table.g tbody tr[data-k]'); if(!tr||!pane.contains(tr)) return; const T=DS.all(CH03A_T), r=T.find(x=>String(x.ID)===tr.dataset.k); if(!r||!ftGarde(r)) return;
  e.preventDefault(); if(!tr.classList.contains('on')) tr.click();
  const S=[...tr.parentNode.querySelectorAll('tr.on[data-k]')].map(x=>T.find(y=>String(y.ID)===x.dataset.k)).filter(x=>x&&ftGarde(x)), L=S.length?S:[r], cur=ftType(r), ok=peutDepot();
  const barre=typeof sgCtxBarre==='function'?sgCtxBarre(tr):null, B=barre&&typeof sgCtxBoutons==='function'?sgCtxBoutons(barre).filter(x=>!/^Ajouter/.test(x.t)):[];
  const types=()=>[...new Set([...FT_TYPES,cur])].sort((a,b)=>ftRang(a)-ftRang(b)).map(t=>({t,chk:L.length===1&&t===cur,fn:()=>ftSetType(L,t)})).concat(['-',{t:'Reconnaître d’après le nom',dis:!L.some(x=>x.TYPE_DOC),fn:()=>ftSetType(L,null)}]);
  sgMenuAt(e.clientX,e.clientY,[...B,...(B.length?['-']:[]),{t:'Type de document'+(L.length>1?' ('+L.length+' fichiers)':''),dis:!ok,sub:types}],tr); }
/* ── Comptes d'entreprise ▸ Documents : colonnes du document de chaque entreprise ── */
function entDocCols(o){ const E=ctxE('COMPTES D’ENTREPRISE'), rec=r=>DS.get('cocodoc',E.id+'/entrepreneur/'+r.id), pdfs=r=>pdfsDu(typeof ch03dCocoDossier==='function'?ch03dCocoDossier(E,'entrepreneur/'+r.id):null);
  o._sgEnt=1; o.cols=[Object.assign({},o.cols[0],{w:320}),{k:'doc',t:'Document',w:170,f:r=>{ const d=rec(r); return d&&d.doc?'<span class="sgce-ok">✓</span> '+esc(d.doc.nom||'créé'):'<span class="sgce-non">pas encore créé</span>'; },v:r=>{ const d=rec(r); return d&&d.doc?'1':''; }},...colsPdf(pdfs)]; }
/* ── Paiements ▸ Documents : bons de paiement en PDF, un par un ou en groupe ── */
const BONS={g:null,occ:false,sig:'numero,cfc,d,e,m,bp,ap'};
const bonsDos=E=>typeof ch03dCocoDossier==='function'?ch03dCocoDossier(E,'payments/bons'):null;
const bonLie=(r,x)=>{ const g=String(r.GENRE_DOC||''); return /^bons?:/.test(g)&&g.slice(g.indexOf(':')+1).split(',').includes(String(x.id)); };
function bonsCols(o){ const E=ctxE('PAIEMENTS'), L=pdfsDu(bonsDos(E)), B=new Map(o.cols.map(c=>[c.k,c]));
  o.multi=true; o._sgBon=1; BONS.g=o; o.cols=[B.get('numero'),B.get('cfc'),B.get('d'),B.get('e'),B.get('m'),...colsPdf(x=>L.filter(r=>bonLie(r,x)),'Bon de paiement PDF',170)].filter(Boolean); }
const bonsSel=()=>{ const C=(CCV.cur||{}).C, g=BONS.g; if(!C||!g) return []; const S=g.selSet&&g.selSet.size?g.selSet:new Set(g.sel!=null?[String(g.sel)]:[]);
  return (C.paiements||[]).filter(x=>S.has(String(x.id))).sort((a,b)=>(+a.numero||0)-(+b.numero||0)||cmp(String(a.numero??''),String(b.numero??''))); };
const bonsNom=L=>{ const n=L.map(x=>String(x.numero??'')); return L.length===1?'Bon de paiement n° '+n[0]:'Bons de paiement n° '+(L.length<=6?n.join(', '):n[0]+' à '+n[n.length-1]+' ('+L.length+' bons)'); };
const bonsChoix=()=>{ const L=bonsSel(); if(!L.length) toast('Choisissez un ou plusieurs paiements dans le tableau (Cmd-clic ou Maj-clic pour en choisir plusieurs).',true); return L; };
async function bonsApercu(){ const L=bonsChoix(); if(!L.length||!window.SGCD||!SGCD.bonsPdf) return; const E=ctxE('PAIEMENTS'), p=E.p||{};
  try{ if(L.length>3) toast('Préparation des bons de paiement…'); const oct=await SGCD.bonsPdf(E,L), t=(bonsNom(L)+' '+[p.NUMBER,p.TITLE].filter(Boolean).join(' ')).trim();
    sgVisionneuse(new Blob([oct],{type:'application/pdf'}),propreNom(t)+'.pdf',{titre:t}); }
  catch(e){ console.error(e); toast('Bons de paiement impossibles à préparer : '+((e&&e.message)||e),true); } }
async function bonsCreer(mode){ if(BONS.occ){ toast('Un PDF est déjà en cours de création…'); return; } const L=bonsChoix(); if(!L.length||!window.SGCD||!SGCD.bonsPdf) return;
  if(!peutDepot()){ toast('Création de PDF en lecture seule (droit « documents : dépôt », contrôle des coûts modifiable).',true); return; }
  const E=ctxE('PAIEMENTS'), dos=bonsDos(E), C=E.C||{}; if(!dos){ toast('Dossier du contrôle des coûts indisponible.',true); return; } BONS.occ=true;
  try{ if(typeof ch03aPret==='function') await ch03aPret(); const p=E.p||{}, G=window.SGDE&&SGDE.pdf&&SGDE.pdf.SGPDF, ent=x=>String(ccEntName(C,x.contactId)||'').split(',')[0].trim();
    const poser=async(nom,oct,genre,bseq)=>{ const rec=await ch03aDeposer(dos,nom,new Blob([oct],{type:'application/pdf'}),{projet:p.ID,origine:'pdf',bseq,remplacer:true}), cur=DS.get(CH03A_T,rec.ID)||rec;
      if(cur.GENRE_DOC!==genre) await DS.commit([{t:CH03A_T,id:cur.ID,val:Object.assign({},cur,{GENRE_DOC:genre}),bseq:ctBseq(CH03A_T,cur.ID)}]).catch(()=>{}); return DS.get(CH03A_T,rec.ID)||rec; };
    if(mode==='un'&&L.length>1){ if(!await confirmDlg('Créer '+L.length+' fichiers PDF, un par bon de paiement ?','Créer')) return; toast('Création des PDF…'); let n=0;
      for(const x of L){ await poser(propreNom(bonsNom([x])+' - '+ent(x))+'.pdf',await SGCD.bonsPdf(E,[x]),'bon:'+x.id); n++; } toast(n+' PDF enregistrés.'); }
    else { const genre=(L.length>1?'bons:':'bon:')+L.map(x=>x.id).join(','), o={}; if(G) G.genre=genre; let pr; try{ pr=ch03bNouveauPdfDlg(propreNom(bonsNom(L)+(L.length===1?' - '+ent(L[0]):''))+'.pdf',dos,o); } finally{ if(G) G.genre=null; }
      const nom=await pr; if(nom==null) return; toast('Création du PDF…'); const rec=await poser(nom,await SGCD.bonsPdf(E,L),genre,o.bseq); toast('PDF enregistré : '+rec.NOM); } }
  catch(e){ if(!(e&&(e.conflict||e.sgFige))){ console.error(e); toast('PDF non enregistré : '+((e&&e.message)||e),true); } }
  finally{ BONS.occ=false; const K=CCV.cur; if(K&&K.draw&&CCV.docs&&CCV.sec==='PAIEMENTS') K.draw(); } }
function bonsOuvrirPdf(){ const L=bonsChoix(); if(!L.length) return; if(L.length>1){ toast('Choisissez un seul paiement pour ouvrir son PDF.',true); return; }
  const p=pdfRecent(pdfsDu(bonsDos(ctxE('PAIEMENTS'))).filter(r=>bonLie(r,L[0]))); if(p&&typeof ch03aOuvrir==='function') ch03aOuvrir(p); else toast('Aucun PDF enregistré pour ce bon de paiement : « Créer le PDF ».',true); }
/* barre du tableau et registre des PDF des bons (appelé par decoDocs, Documents ▸ Paiements) */
function bonsBarre(H){ if(!H||H.querySelector('.sgce-bact')) return; const a=document.createElement('span'); a.className='sgce-bact';
  const b=(t,ti,fn)=>{ const x=document.createElement('button'); x.className='ib'; x.type='button'; x.textContent=t; x.title=ti; x.onclick=fn; return x; }, aide=document.createElement('span'); aide.className='aide'; aide.textContent='Cmd-clic ou Maj-clic : plusieurs bons';
  a.append(aide,b('Ouvrir','Ouvrir les bons de paiement des paiements choisis (un seul document)',()=>bonsApercu()),
    b('Créer le PDF','Enregistrer le bon de paiement choisi sous forme de fichier PDF ; plusieurs paiements choisis : un PDF par bon ou un seul PDF',ev=>{ const L=bonsSel();
      if(L.length>1) popMenu(ev.currentTarget,[{t:'Un seul PDF pour les '+L.length+' bons …',fn:()=>bonsCreer('groupe')},{t:'Un PDF par bon ('+L.length+' fichiers)',fn:()=>bonsCreer('un')}]); else bonsCreer('groupe'); }),
    b('Ouvrir le PDF','Ouvrir le dernier PDF enregistré du bon de paiement choisi',()=>bonsOuvrirPdf())); H.append(a); }
function bonsZone(B){ if(!B||(B.nextElementSibling&&B.nextElementSibling.classList.contains('sgce-bpdf'))||typeof ch03cPdfZone!=='function') return; const E=ctxE('PAIEMENTS'), dos=bonsDos(E); if(!dos) return;
  let z=null; try{ z=ch03cPdfZone({dossier:dos,projet:E.p?E.p.ID:null,fusionNom:'',hauteur:120,lectureSeule:()=>!peutDepot()}); }catch(e){ console.error(e); } if(!z||!z.el) return;
  const w=document.createElement('div'); w.className='sgce-dpdf sgce-bpdf'; const s=document.createElement('span'); s.textContent='Fichiers PDF · Bons de paiement'; w.append(s,z.el); B.after(w); if(z.redraw) try{ z.redraw(); }catch(e){ console.error(e); } }
/* Fonctions de l'onglet Ordres de paiement (Paulo, 15.11.2026 : « Oui, retirer ») : plus d'« Éditer / Supprimer l'écriture » (elles ne s'appliquaient ni à un ordre ni à ses
   paiements) ; copie et export portent sur les deux tableaux de l'onglet — celles du moteur visaient la grille de l'éditeur, vide ici, et ne faisaient rien */
const ordFonctions=()=>{ const K=CCV.cur||{}, p=K.p||{}, C=K.C||{}, g=OSEL.g, gp=OSEL.gp, ok=x=>!!(x&&Array.isArray(x.cols)&&Array.isArray(x.view)), o=ok(g)&&g.sel!=null?(C.ordresPaiement||[]).find(x=>String(x.id)===String(g.sel))||null:null, n=o?' n° '+(o.numero||''):'';
  return [{t:'Copier la liste des ordres',dis:!ok(g),fn:()=>copyTable(g)},{t:'Copier les paiements de l’ordre'+n,dis:!o||!ok(gp),fn:()=>copyTable(gp)},'-',
    {t:'Exporter la liste des ordres en CSV …',dis:!ok(g),fn:()=>csvTable(g,'Ordres_de_paiement_'+(p.NUMBER||''))},{t:'Exporter les paiements de l’ordre'+n+' en CSV …',dis:!o||!ok(gp),fn:()=>csvTable(gp,'Paiements_ordre_'+(o?o.numero||'':'')+'_'+(p.NUMBER||''))}]; };
/* Ordres de paiement : l'ordre choisi dans la liste de gauche le reste quand l'onglet est redessiné (colonnes changées, ordre ou paiement modifié, relevé d'un autre poste) —
   le moteur repartait sans ordre choisi, et le tableau des paiements se vidait après chaque réglage des colonnes (15.11.2026) */
const OSEL={sig:'numero,date,mo,n,statut',id:null,k:null,g:null,gp:null};   /* g : liste des ordres, gp : paiements de l'ordre choisi (grilles du dernier dessin) */
const ordreGarde=o=>{ if(!CCV.open||CCV.docs||CCV.sec!=='ORDRES DE PAIEMENT'||!o||!Array.isArray(o.cols)||!Array.isArray(o.rows)||o.cols.map(c=>c.k).join(',')!==OSEL.sig) return;
  const key=o.key||(r=>r.ID); OSEL.g=o; if(o.sel==null&&OSEL.id===CCV.open&&OSEL.k!=null&&o.rows.some(r=>String(key(r))===OSEL.k)) o.sel=OSEL.k;
  if(!o._sgSel){ o._sgSel=1; const f=o.onSel; o.onSel=function(r){ OSEL.id=CCV.open; OSEL.k=String(key(r)); return f&&f.apply(this,arguments); }; } };
{ const g0=grid; grid=function(el,o){ let sec=null, pied=false, ft=false; try{ ordreGarde(o); }catch(e){ console.error(e); }
    try{ if(CCV.open&&o&&Array.isArray(o.cols)&&Array.isArray(o.rows)){ const sg=o.cols.map(c=>c.k).join(',');   /* onglet Documents (15.11.2026) : fichiers déposés, comptes d'entreprise, bons de paiement */
        if(!CCV.docs&&CCV.sec==='DOCUMENTS'&&(sg===FT_SIG||o._sgFtC)){ ftAppliquer(o); ft=true; }
        else if(CCV.docs&&CCV.sec==='COMPTES D’ENTREPRISE'&&sg==='nom'&&!o._sgEnt) entDocCols(o);
        else if(CCV.docs&&CCV.sec==='PAIEMENTS'&&sg===BONS.sig) bonsCols(o); } }catch(e){ console.error(e); }
    try{ sec=CCV.open&&!CCV.docs?CCV.sec:null; const sig=sec&&LSIG[sec]&&o&&Array.isArray(o.cols)?o.cols.map(c=>c.k).join(','):null;
      if(sig!=null&&(sig===LSIG[sec]||o._sgL===sec)){ if(sig===LSIG[sec]) listeCols(sec,o); o._sgL=sec; if(sec==='PAIEMENTS') payNum(el,o); if(sec==='ORDRES DE PAIEMENT') OSEL.gp=o; } else sec=null; }catch(e){ console.error(e); sec=null; }   /* o._sgL : tableau déjà réglé, redessiné par un tri sur un titre de colonne (ses colonnes ne sont plus celles d'origine) — le pied est reposé */
  const r=g0.apply(this,arguments);
  if(ft){ try{ ftGroupes(el,o); }catch(e){ console.error(e); } }
  if(sec){ try{ pied=!!piedListe(sec,el,o); }catch(e){ console.error(e); }
    if(sec==='ORDRES DE PAIEMENT'&&pied) queueMicrotask(()=>{ [...el.children].forEach(x=>{ if(x.classList&&x.classList.contains('card')&&/^Total\s/.test(x.textContent||'')) x.remove(); }); });   /* « Total … CHF » du moteur : remplacé par le pied du tableau */
    if(sec==='PAIEMENTS') queueMicrotask(()=>{ [el,el.parentNode].filter(Boolean).forEach(z=>[...z.children].forEach(x=>{ if(x.classList&&x.classList.contains('card')&&/Récapitulatif de TVA/.test((x.querySelector('h3')||{}).textContent||'')) x.remove(); })); }); }   /* carte du moteur : remplacée par le pied du tableau */
  return r; }; }
/* Présentations des listes des écritures (11.11.2026, Paulo : « personnalisé ; ajouter une option permettant d'enregistrer une présentation selon les colonnes et
   éléments affichés ; dès que j'enregistre, la vue s'enregistre sous Standard ; ajoute la possibilité de récupérer les présentations depuis une autre affaire ») —
   menu Présentation : Standard, puis les présentations enregistrées (cochée = colonnes affichées identiques), « Personnalisée (non enregistrée) », Personnalisé …
   (fenêtre des colonnes), Enregistrer la présentation …, Gérer les présentations …, Récupérer d’un autre projet … (libellé : l'app affiche « projet » pour « affaire »). Enregistrées dans le contrôle des coûts :
   C.listePresentations = {mutations|paiements|adjudications: [{nom, cols, recap (paiements : récapitulatif de TVA)}]}, C.listePresActive = {cle: nom}. */
const lpL=(C,cle)=>((C&&C.listePresentations)||{})[cle]||[];
const lpCols=(C,sec)=>((C&&C.listeColonnes)||{})[LCLE[sec]]||lstd(sec);
const lpRecap=C=>typeof ch01dOpt==='function'?!!ch01dOpt(C).recapTVA:false;
const lpEgal=(C,sec,p)=>p.cols.join(',')===lpCols(C,sec).join(',')&&(sec!=='PAIEMENTS'||p.recap==null||!!p.recap===lpRecap(C));
const lpActive=(C,sec)=>{ const L=lpL(C,LCLE[sec]), a=((C&&C.listePresActive)||{})[LCLE[sec]], A=L.find(p=>p.nom===a&&lpEgal(C,sec,p)); return A||L.find(p=>lpEgal(C,sec,p))||null; };
const lpSetCols=(C,sec,ids)=>{ const cle=LCLE[sec], std=lstd(sec), L=C.listeColonnes||(C.listeColonnes={});
  if(!ids||!ids.length||ids.join(',')===std.join(',')) delete L[cle]; else L[cle]=ids.slice(); if(!Object.keys(L).length) delete C.listeColonnes; };
const lpSetActive=(C,sec,nom)=>{ const A=C.listePresActive||(C.listePresActive={}); if(nom) A[LCLE[sec]]=nom; else delete A[LCLE[sec]]; if(!Object.keys(A).length) delete C.listePresActive; };
const lpPut=(C,sec,L)=>{ const P=C.listePresentations||(C.listePresentations={}); if(L.length) P[LCLE[sec]]=L; else delete P[LCLE[sec]]; if(!Object.keys(P).length) delete C.listePresentations; };
const lpTouch=()=>{ const K=CCV.cur||{}; if(K.touch) K.touch(); };
function lpAppliquer(sec,p){ const C=(CCV.cur||{}).C; if(!C) return; lpSetCols(C,sec,p?p.cols:null); lpSetActive(C,sec,p?p.nom:null);
  if(p&&sec==='PAIEMENTS'&&p.recap!=null&&typeof ch01dSetOpt==='function'&&!!p.recap!==lpRecap(C)) ch01dSetOpt(C,'recapTVA',!!p.recap); lpTouch(); }
function listeAffichage(sec){ const K=CCV.cur||{}, C=K.C; if(!C||typeof ccAffichage!=='function') return; const D=LDEF(sec,C), std=lstd(sec), cat=[];
  Object.entries(D).forEach(([k,d])=>{ let g=cat.find(x=>x[0]===d.cat); if(!g){ g=[d.cat,[]]; cat.push(g); } g[1].push([k,d.t,d.l,{}]); });
  ccAffichage(C,{touch:K.touch||(()=>{}),liste:{titre:LLIB[sec]||SLIB(sec),titreDlg:'Présentation personnalisée · '+SLIB(sec)+(LLIB[sec]?' · '+LLIB[sec].charAt(0).toLowerCase()+LLIB[sec].slice(1):''),cat,std,def:k=>D[k]?{t:D[k].t,l:D[k].l,cat:D[k].cat}:null,cols:lpCols(C,sec),
    set:ids=>lpSetCols(C,sec,ids)}}); }
function lpEnregistrer(sec){ const C=(CCV.cur||{}).C; if(!C) return; const L=lpL(C,LCLE[sec]).slice(), A=lpActive(C,sec), cols=lpCols(C,sec), D=LDEF(sec,C);
  let n=L.length+1; while(L.some(p=>p.nom==='Présentation '+n)) n++;
  const inp=h('input',{class:'inp',value:A?A.nom:'Présentation '+n,style:{width:'100%',boxSizing:'border-box'}}), msg=h('div',{class:'sglp-msg',style:{fontSize:'12px',color:'#888',marginTop:'6px',minHeight:'16px'}});
  const maj=()=>{ const v=inp.value.trim(); msg.textContent=!v?'Donnez un nom à la présentation.':L.some(p=>p.nom===v)?'« '+v+' » existe déjà : elle sera remplacée.':''; }; inp.oninput=maj; maj();
  const rc=sec==='PAIEMENTS'?lpRecap(C):null;
  const body=h('div',{style:{width:'460px',maxWidth:'80vw'}},h('div',{style:{fontWeight:600,marginBottom:'6px'}},'Nom de la présentation'),inp,msg,
    h('div',{style:{marginTop:'12px',fontSize:'12.5px',color:'#555'}},'Colonnes affichées ('+cols.length+') : '+cols.map(k=>(D[k]&&D[k].t)||k).join(', ')+(rc!=null?' · récapitulatif de TVA : '+(rc?'oui':'non'):'')));
  dialog({title:'Enregistrer la présentation · '+SLIB(sec),body,buttons:[{t:'Annuler'},{t:'Enregistrer',pri:true,fn:()=>{ const v=inp.value.trim(); if(!v){ maj(); inp.focus(); return false; }
    const p={nom:v,cols:cols.slice()}; if(rc!=null) p.recap=rc; const i=L.findIndex(x=>x.nom===v); if(i>=0) L[i]=p; else L.push(p);
    lpPut(C,sec,L); lpSetActive(C,sec,v); lpTouch(); toast('Présentation « '+v+' » enregistrée.'); }}]});
  setTimeout(()=>{ inp.focus(); inp.select(); },0); }
function lpGerer(sec){ const C=(CCV.cur||{}).C; if(!C) return; const L=lpL(C,LCLE[sec]).map(p=>Object.assign({},p,{_n:p.nom})), box=h('div',{style:{width:'460px',maxWidth:'80vw'}});
  const draw=()=>{ box.innerHTML=''; if(!L.length){ box.append(h('div',{style:{color:'#888'}},'Aucune présentation enregistrée.')); return; }
    L.forEach((p,i)=>{ const inp=h('input',{class:'inp',value:p.nom,style:{flex:'1'}}); inp.oninput=()=>{ p.nom=inp.value; };
      box.append(h('div',{style:{display:'flex',gap:'8px',alignItems:'center',padding:'4px 0',borderBottom:'1px solid #e3e3e0'}},inp,h('span',{style:{fontSize:'12px',color:'#888',whiteSpace:'nowrap'}},p.cols.length+' colonnes'),
        h('button',{type:'button',class:'btn',title:'Supprimer la présentation',onclick:()=>{ L.splice(i,1); draw(); }},'✕'))); }); };
  draw();
  dialog({title:'Présentations enregistrées · '+SLIB(sec),body:box,buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:()=>{ const noms=L.map(p=>p.nom.trim());
    if(noms.some(x=>!x)){ toast('Chaque présentation doit avoir un nom.',true); return false; } if(new Set(noms).size!==noms.length){ toast('Deux présentations portent le même nom.',true); return false; }
    const a=((C.listePresActive||{})[LCLE[sec]]), r=L.find(p=>p._n===a); lpPut(C,sec,L.map(p=>{ const q=Object.assign({},p,{nom:p.nom.trim()}); delete q._n; return q; })); lpSetActive(C,sec,r?r.nom.trim():null); lpTouch(); }}]}); }
async function lpRecuperer(sec){ const K=CCV.cur||{}, C=K.C; if(!C) return; try{ await DS.need(['costcontrol','costcontroldocument']); }catch(_){}
  const cle=LCLE[sec], lib={mutations:'Mutations',paiements:'Paiements',adjudications:'Adjudications',arretes:'Arrêtés de compte',comptes:'Comptes d’entreprise'};
  const src=DS.all('costcontroldocument').filter(d=>d.ID!==K.id&&(typeof sgProjetPermis!=='function'||sgProjetPermis(d.PROJECT_ID))).map(d=>{ const X=DS.get('costcontrol',d.ID)||{}, it=[];
      Object.keys(lib).forEach(k=>{ (((X.listePresentations||{})[k])||[]).forEach(p=>it.push({k,p})); const c=(X.listeColonnes||{})[k]; if(c&&c.length&&!(((X.listePresentations||{})[k])||[]).some(p=>p.cols.join(',')===c.join(','))) it.push({k,p:{nom:'Présentation en cours (non enregistrée)',cols:c.slice()}}); });
      const pr=DS.get('project',d.PROJECT_ID)||{}; return {d,it,lib:[pr.NUMBER,pr.TITLE].filter(Boolean).join(' · ')+(d.VERSION?' — version '+d.VERSION:'')}; }).filter(x=>x.it.length)
    .sort((a,b)=>String(b.d.CHANGEDDATE||'').localeCompare(String(a.d.CHANGEDDATE||'')));
  if(!src.length){ dialog({title:'Récupérer des présentations',body:h('div',{style:{maxWidth:'460px'}},'Aucun autre projet n’a de présentation enregistrée pour ces tableaux.')}); return; }
  const sel=h('select',{class:'inp',style:{width:'100%'}}), liste=h('div',{style:{marginTop:'10px',maxHeight:'50vh',overflow:'auto'}}); let cases=[];
  src.forEach((x,i)=>sel.append(h('option',{value:i},x.lib)));
  const draw=()=>{ const x=src[+sel.value]; liste.innerHTML=''; cases=[];
    Object.keys(lib).forEach(k=>{ const I=x.it.filter(y=>y.k===k); if(!I.length) return; liste.append(h('div',{style:{fontWeight:600,margin:'10px 0 4px'}},lib[k]));
      I.forEach(y=>{ const cb=h('input',{type:'checkbox',checked:k===cle||null}); cases.push({cb,y}); liste.append(h('label',{style:{display:'flex',gap:'8px',alignItems:'center',padding:'3px 0'}},cb,h('span',{},y.p.nom),h('span',{style:{color:'#888',fontSize:'12px'}},y.p.cols.length+' colonnes'))); }); }); };
  sel.onchange=draw; draw();
  dialog({title:'Récupérer des présentations d’un autre projet',width:'560px',body:h('div',{},h('div',{style:{fontWeight:600,marginBottom:'6px'}},'Contrôle des coûts'),sel,liste),buttons:[{t:'Annuler'},{t:'Récupérer',pri:true,fn:()=>{
    const x=src[+sel.value], pr=DS.get('project',x.d.PROJECT_ID)||{}; let n=0;
    cases.filter(c=>c.cb.checked).forEach(({y})=>{ const S=Object.keys(LCLE).find(s=>LCLE[s]===y.k), L=lpL(C,y.k).slice(); let nom=y.p.nom==='Présentation en cours (non enregistrée)'?'Présentation '+(pr.NUMBER||'reprise'):y.p.nom;
      const same=L.find(p=>p.nom===nom); if(same&&same.cols.join(',')===y.p.cols.join(',')) return; if(same){ let j=2; const b=nom+' ('+(pr.NUMBER||'reprise')+')'; nom=b; while(L.some(p=>p.nom===nom)) nom=b+' '+(j++); }
      const q={nom,cols:y.p.cols.slice()}; if(y.p.recap!=null) q.recap=!!y.p.recap; L.push(q); lpPut(C,S,L); n++; });
    if(!n){ toast('Aucune nouvelle présentation : elles existent déjà ou aucune n’est cochée.'); return; } lpTouch(); toast(n+(n>1?' présentations reprises.':' présentation reprise.')); }}]}); }
const listePresMenu=sec=>{ const C=(CCV.cur||{}).C, L=lpL(C,LCLE[sec]), A=lpActive(C,sec), perso=!!(C&&(C.listeColonnes||{})[LCLE[sec]]), stdOn=!perso&&!A;
  return [{t:'Standard',chk:stdOn,fn:()=>{ if(!stdOn) lpAppliquer(sec,null); }},...L.map(p=>({t:p.nom,chk:A===p,fn:()=>{ if(A!==p) lpAppliquer(sec,p); }})),
    ...(perso&&!A?[{t:'Personnalisée (non enregistrée)',chk:true,fn:()=>{}}]:[]),'-',
    {t:'Personnalisé …',fn:()=>listeAffichage(sec)},{t:'Enregistrer la présentation …',fn:()=>lpEnregistrer(sec)},...(L.length?[{t:'Gérer les présentations …',fn:()=>lpGerer(sec)}]:[]),
    {t:'Récupérer d’un autre projet …',fn:()=>lpRecuperer(sec)}]; };
/* ═══ Contrôle du coût : menu Présentation comme les listes des écritures (Paulo, 14.11.2026 : « ajoute dans contrôle des coûts le menu comme dans liste des écritures
   et la possibilité d'enregistrer dans présentation ; créer également la fenêtre pour la sélection des colonnes du tableau, uniquement pour le contrôle du coût ») —
   Standard, présentations enregistrées, « Personnalisée (non enregistrée) », Personnalisé … (fenêtre des colonnes seules, catalogue complet de l'ancien logiciel),
   Enregistrer la présentation …, Gérer les présentations …, Récupérer d'un autre projet …, puis Couleurs des écritures … et Afficher les détails.
   Présentations enregistrées = présentations du document (C.presentations.controle : {nom, app:true, colonnes, options}) — celles de l'ancien logiciel comprises,
   proposées aussi par le PDF « Contrôle des coûts » (Réglages ▸ Colonnes). Présentation de travail : entrée {travail:true} (« Personnalisée »), créée ou mise à jour
   par « Personnalisé … » ; une présentation enregistrée n'est jamais modifiée sans « Enregistrer » (même nom = remplacée). Présentation affichée : CCV.pres (rang),
   retenue par poste et par contrôle des coûts (localStorage sg3_coco_pres : nom, '*' = présentation de travail). */
const cpL=C=>((C&&C.presentations&&C.presentations.controle)||[]);
const cpCache=x=>!!x&&x.nom==='Standard';   /* présentation « Standard » du document (ancien logiciel) : jamais proposée — menu, Gérer, Récupérer — (Paulo, 20.11.2026 : « supprimer » sur « Standard (du document) » ; avant : seulement si identique à la base) ; gardée dans les données */
const cpTravail=x=>!!x&&(x.travail===true||(x.app===true&&x.nom==='Personnalisée'&&x.travail!==false));
const cpNom=x=>(x.nom||'(sans nom)')+(x.nom==='Standard'?' (du document)':'');
const cpClone=v=>JSON.parse(JSON.stringify(v==null?null:v));
const cpColT=id=>((CC_COL[id]||{}).t||id);
const cpLecture=()=>{ try{ return typeof ch03dLecture==='function'&&ch03dLecture(CCV.cur); }catch(_){ return false; } };
const CP={doc:null,M:(()=>{ try{ return JSON.parse(localStorage.getItem('sg3_coco_pres'))||{}; }catch(_){ return {}; } })()};
const cpMemo=(id,x)=>{ if(id==null) return; if(!x) delete CP.M[id]; else CP.M[id]=cpTravail(x)?'*':(x.nom||''); try{ localStorage.setItem('sg3_coco_pres',JSON.stringify(CP.M)); }catch(_){} };
const cpRestaurer=id=>{ if(CP.doc===id) return; CP.doc=id; const n=CP.M[id]; if(n==null) return; const L=cpL(DS.get('costcontrol',id)), i=n==='*'?L.findIndex(cpTravail):L.findIndex(x=>!cpTravail(x)&&!cpCache(x)&&(x.nom||'')===n); CCV.pres=i>=0?i:null; };
{ const o1=ccOpen; ccOpen=function(id){ CP.doc=null; return o1.apply(this,arguments); }; }   /* à chaque ouverture : la présentation retenue pour ce contrôle des coûts */
const cpChoisir=i=>{ const K=CCV.cur||{}, L=cpL(K.C); CCV.pres=i!=null&&L[i]?i:null; cpMemo(K.id,CCV.pres!=null?L[CCV.pres]:null); if(K.draw) K.draw(); else if(K.touch) K.touch(); };
/* colonnes choisies dans « Personnalisé … » : présentation de travail créée ou mise à jour (les présentations enregistrées ne changent pas) */
const cpSetCols=cols=>{ const K=CCV.cur||{}, C=K.C; if(!C) return; const P=C.presentations||(C.presentations={}), L=P.controle||(P.controle=[]), cur=K.pres?K.pres():null; let i=L.findIndex(cpTravail);
  const x={nom:'Personnalisée',app:true,travail:true,colonnes:cols,options:i>=0?L[i].options||{}:cur&&!cur.base&&cur.options?cpClone(cur.options):{}};
  if(i<0){ L.push(x); i=L.length-1; } else L[i]=Object.assign({},L[i],x);
  CCV.pres=i; cpMemo(K.id,L[i]); };
function cpAffichage(){ if(typeof CCV.affichage!=='function') return;
  CCV.affichage('colonnes',null,{seul:'colonnes',titreDlg:'Présentation personnalisée · Contrôle du coût',setCols:cpSetCols,
    note:'Le numéro CFC reste la première colonne. Pour garder ces colonnes sous un nom : Présentation ▸ Enregistrer la présentation …'}); }
function cpEnregistrer(){ const K=CCV.cur||{}; if(!K.C||!K.pres) return; const cur=K.pres(), noms=cpL(K.C).filter(x=>!cpTravail(x)&&!cpCache(x)).map(x=>x.nom||'');
  let n=noms.filter(x=>x!=='Standard').length+1; while(noms.includes('Présentation '+n)) n++;
  const ids=['kag',...(cur.colonnes||[]).map(c=>c.id).filter(i=>i!=='kag'&&CC_COL[i])];
  const inp=h('input',{class:'inp',value:!cur.base&&!cpTravail(cur)&&cur.nom&&cur.nom!=='Standard'?cur.nom:'Présentation '+n,style:{width:'100%',boxSizing:'border-box'}}), msg=h('div',{style:{fontSize:'12px',color:'#888',marginTop:'6px',minHeight:'16px'}});
  const maj=()=>{ const v=inp.value.trim(); msg.textContent=!v?'Donnez un nom à la présentation.':v==='Standard'?'« Standard » est la présentation de base : choisissez un autre nom.':noms.includes(v)?'« '+v+' » existe déjà : elle sera remplacée.':''; return !!v&&v!=='Standard'; };
  inp.oninput=maj; maj();
  const body=h('div',{style:{width:'520px',maxWidth:'80vw'}},h('div',{style:{fontWeight:600,marginBottom:'6px'}},'Nom de la présentation'),inp,msg,
    h('div',{style:{marginTop:'12px',fontSize:'12.5px',color:'#555'}},'Colonnes affichées ('+ids.length+') : '+ids.map(cpColT).join(', ')));
  dialog({title:'Enregistrer la présentation · Contrôle du coût',body,buttons:[{t:'Annuler'},{t:'Enregistrer',pri:true,fn:()=>{ if(!maj()){ inp.focus(); return false; }
    const v=inp.value.trim(), K2=CCV.cur||{}, C=K2.C; if(!C||!K2.pres) return; const P=C.presentations||(C.presentations={}), L=P.controle||(P.controle=[]), c2=K2.pres(), tr=cpTravail(c2)?L.indexOf(c2):-1;
    const x={nom:v,app:true,travail:false,colonnes:cpClone(c2.colonnes||[]).map(c=>Object.assign({idDelta:CH01A_IDD[c.id]},c)),options:cpClone(c2.options||{})};
    let j=L.findIndex(y=>!cpTravail(y)&&!cpCache(y)&&(y.nom||'')===v);
    if(j>=0) L[j]=Object.assign({},L[j],x); else { L.push(x); j=L.length-1; }
    if(tr>=0&&tr!==j){ L.splice(tr,1); if(tr<j) j--; }   /* la présentation de travail devient la présentation enregistrée */
    CCV.pres=j; cpMemo(K2.id,L[j]); if(K2.touch) K2.touch(); toast('Présentation « '+v+' » enregistrée.'); }}]});
  setTimeout(()=>{ inp.focus(); inp.select(); },0); }
function cpGerer(){ const K=CCV.cur||{}, C=K.C; if(!C) return; const M=cpL(C).filter(x=>!cpTravail(x)&&!cpCache(x)).map(x=>({x,nom:x.nom||'',sup:false})), box=h('div',{style:{width:'520px',maxWidth:'80vw'}});
  const draw=()=>{ box.innerHTML=''; const V=M.filter(m=>!m.sup); if(!V.length){ box.append(h('div',{style:{color:'#888'}},'Aucune présentation enregistrée.')); return; }
    V.forEach(m=>{ const fixe=m.x.nom==='Standard', inp=h('input',{class:'inp',value:m.nom,style:{flex:'1'},disabled:fixe||null,title:fixe?'Présentation « Standard » du document : nom fixe':''}); inp.oninput=()=>{ m.nom=inp.value; };
      box.append(h('div',{style:{display:'flex',gap:'8px',alignItems:'center',padding:'4px 0',borderBottom:'1px solid #e3e3e0'}},inp,h('span',{style:{fontSize:'12px',color:'#888',whiteSpace:'nowrap'}},(fixe?'du document · ':'')+(m.x.colonnes||[]).length+' colonnes'),
        h('button',{type:'button',class:'btn',title:'Supprimer la présentation',onclick:()=>{ m.sup=true; draw(); }},'✕'))); }); };
  draw();
  dialog({title:'Présentations enregistrées · Contrôle du coût',body:box,buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:()=>{ const V=M.filter(m=>!m.sup), noms=V.map(m=>m.nom.trim());
    if(noms.some(x=>!x)){ toast('Chaque présentation doit avoir un nom.',true); return false; } if(new Set(noms).size!==noms.length){ toast('Deux présentations portent le même nom.',true); return false; }
    if(V.some(m=>m.nom.trim()==='Standard'&&m.x.nom!=='Standard')){ toast('« Standard » est la présentation de base : choisissez un autre nom.',true); return false; }
    const K2=CCV.cur||{}; if(K2.C!==C){ toast('Le contrôle des coûts a changé entre-temps : recommencez.',true); return; }
    const L=cpL(C), act=CCV.pres!=null?L[CCV.pres]:null, out=[];
    L.forEach(x=>{ const m=M.find(y=>y.x===x); if(m&&m.sup) return; if(m) x.nom=m.nom.trim(); out.push(x); });
    if(L.some(x=>x.favori)&&!out.some(x=>x.favori)){ const f=out.find(x=>!cpTravail(x)); if(f) f.favori=true; }   /* la présentation favorite (documents de l'ancien logiciel) supprimée : la première restante */
    (C.presentations||(C.presentations={})).controle=out; CCV.pres=act&&out.includes(act)?out.indexOf(act):null; cpMemo(K2.id,CCV.pres!=null?out[CCV.pres]:null); if(K2.touch) K2.touch(); }}]}); }
async function cpRecuperer(){ const K=CCV.cur||{}; if(!K.C) return; try{ await DS.need(['costcontrol','costcontroldocument']); }catch(_){}
  const src=DS.all('costcontroldocument').filter(d=>d.ID!==K.id&&!d.ISMARKEDASDELETED&&(typeof sgProjetPermis!=='function'||sgProjetPermis(d.PROJECT_ID))).map(d=>{ const it=cpL(DS.get('costcontrol',d.ID)).filter(x=>!cpCache(x)&&(x.colonnes||[]).length);
      const pr=DS.get('project',d.PROJECT_ID)||{}, propres=it.filter(x=>cpTravail(x)||x.nom!=='Standard').length; return {d,it,pr,propres,lib:[pr.NUMBER,pr.TITLE].filter(Boolean).join(' · ')+(d.VERSION?' — version '+d.VERSION:'')+' ('+it.map(x=>cpTravail(x)?'en cours':x.nom||'sans nom').join(', ')+')'}; }).filter(x=>x.it.length)
    .sort((a,b)=>((b.propres>0)-(a.propres>0))||String(b.d.CHANGEDDATE||'').localeCompare(String(a.d.CHANGEDDATE||'')));
  if(!src.length){ dialog({title:'Récupérer des présentations',body:h('div',{style:{maxWidth:'460px'}},'Aucun autre projet n’a de présentation du contrôle du coût.')}); return; }
  const sel=h('select',{class:'inp',style:{width:'100%'}}), liste=h('div',{style:{marginTop:'10px',maxHeight:'50vh',overflow:'auto'}}); let cases=[];
  src.forEach((x,i)=>sel.append(h('option',{value:i},x.lib)));
  const draw=()=>{ const x=src[+sel.value]; liste.innerHTML=''; cases=[];
    x.it.forEach(y=>{ const cb=h('input',{type:'checkbox',checked:(cpTravail(y)||y.nom!=='Standard'||x.it.length===1)||null}), ids=(y.colonnes||[]).map(c=>c.id).filter(i=>CC_COL[i]); cases.push({cb,y});
      liste.append(h('label',{style:{display:'grid',gridTemplateColumns:'18px minmax(0,1fr)',gap:'8px',alignItems:'start',padding:'5px 0',borderBottom:'1px solid #e3e3e0'}},cb,
        h('span',{},h('b',{},cpTravail(y)?'Présentation en cours (non enregistrée)':cpNom(y)),h('span',{style:{color:'#888',fontSize:'12px',marginLeft:'8px'}},ids.length+' colonnes'),
          h('span',{style:{display:'block',color:'#888',fontSize:'12px'}},ids.map(cpColT).join(', '))))); }); };
  sel.onchange=draw; draw();
  dialog({title:'Récupérer des présentations d’un autre projet',width:'620px',body:h('div',{},h('div',{style:{fontWeight:600,marginBottom:'6px'}},'Contrôle des coûts'),sel,liste),buttons:[{t:'Annuler'},{t:'Récupérer',pri:true,fn:()=>{
    const x=src[+sel.value], num=x.pr.NUMBER||'reprise', K2=CCV.cur||{}, C=K2.C; if(!C) return; const L=(C.presentations||(C.presentations={})).controle||(C.presentations.controle=[]); let n=0;
    const col=y=>(y.colonnes||[]).map(c=>c.id+(c.details?'+':'')).join(',');
    cases.filter(c=>c.cb.checked).forEach(({y})=>{ let nom=cpTravail(y)?'Présentation '+num:y.nom==='Standard'||!y.nom?'Standard ('+num+')':y.nom;
      const pris=v=>L.find(p=>!cpTravail(p)&&(p.nom||'')===v), same=pris(nom); if(same&&col(same)===col(y)) return;
      if(same){ const b=nom+' ('+num+')'; let j=2; nom=b; while(pris(nom)) nom=b+' '+(j++); }
      L.push({nom,app:true,travail:false,colonnes:cpClone(y.colonnes||[]).filter(c=>CC_COL[c.id]),options:cpClone(y.options||{})}); n++; });
    if(!n){ toast('Aucune nouvelle présentation : elles existent déjà ou aucune n’est cochée.'); return; } if(K2.touch) K2.touch(); toast(n+(n>1?' présentations reprises.':' présentation reprise.')); }}]}); }
/* menu (mot = menu du moteur : son entrée « Afficher les détails » est reprise) */
const cpPresMenu=mot=>{ const K=CCV.cur||{}, cur=K.pres?K.pres():{base:true}, V=cpL(K.C).map((x,i)=>[x,i]).filter(([x])=>!cpCache(x)), enr=V.filter(([x])=>!cpTravail(x)), tr=V.find(([x])=>cpTravail(x)), ro=cpLecture();
  const det=(mot||[]).find(x=>x&&x.t==='Afficher les détails');
  return [{t:'Standard',chk:!!cur.base,fn:()=>cpChoisir(null)},...enr.map(([x,i])=>({t:cpNom(x),chk:!cur.base&&CCV.pres===i,fn:()=>cpChoisir(i)})),
    ...(tr?[{t:'Personnalisée (non enregistrée)',chk:!cur.base&&CCV.pres===tr[1],fn:()=>cpChoisir(tr[1])}]:[]),'-',
    {t:'Personnalisé …',dis:ro,fn:()=>cpAffichage()},{t:'Enregistrer la présentation …',dis:ro,fn:()=>cpEnregistrer()},...(enr.length?[{t:'Gérer les présentations …',dis:ro,fn:()=>cpGerer()}]:[]),
    {t:'Récupérer d’un autre projet …',dis:ro,fn:()=>cpRecuperer()},'-',
    {t:'Couleurs des écritures …',dis:ro,fn:()=>CCV.affichage('couleurs',null,{seul:'couleurs',titreDlg:'Couleurs des écritures · Contrôle du coût'})},...(det?[det]:[])]; };
const DGV=(()=>{ try{ return JSON.parse(localStorage.getItem('sg3_coco_dgv'))||{}; }catch(_){ return {}; } })(), dgvSave=()=>{ try{ localStorage.setItem('sg3_coco_dgv',JSON.stringify(DGV)); }catch(_){} };
let DGX=null;   /* tableau de l'onglet Devis général (contexte réduit du devis d'origine) */
async function dgDuDevis(d){ try{ await DS.need(['costestimate','costestimatedocument','costestimatedpdoc','subproject']); }catch(_){}
  const C=CCV.cur&&CCV.cur.C, p=DS.get('project',d&&d.PROJECT_ID); if(!C||!p) return;
  const sid=devisSource(C,p.ID); if(sid==null){ toast('Aucun devis général ne correspond au devis de ce contrôle des coûts : attribuez le devis général validé (onglet Contrôle du coût ▸ Paramètres ▸ Attribuer le devis général validé).',true); return; }
  if(typeof ch02aCtx!=='function'||typeof ch02cOpen!=='function'||typeof ch02aSave!=='function'){ toast('Document du devis indisponible.',true); return; }
  const X=ch02aCtx({id:sid,doc:DS.get('costestimatedocument',sid),p,E:ch02aClone(DS.get('costestimate',sid)),st:{},dirty:false,draw:()=>{},totals:()=>{},drawCat:()=>{}});
  X.touch=()=>{ X.dirty=true; ch02aSave(X).catch(()=>{}); }; X.sgde={ong:'docs',cfc:false,niv:0,vu:null,cc:true,lb:'Contrôle des coûts · Devis général',barre:'pdf'};
  try{ await ch02cOpen(X,0); }catch(e){ console.error(e); toast('Document impossible à préparer : '+e.message,true); } }
const ED=SGCC.ed={niv:(()=>{ try{ const v=+localStorage.getItem('sg3_coco_niv'); return [1,2,3].includes(v)?v:0; }catch(_){ return 0; } })(),sub:'fichiers',plein:false,box:null};
/* ligne masquée par le choix du niveau de CFC (k = « cfc|entreprise[|détail] » des sections Contrôle du coût et Devis général ; total toujours affiché) */
const masquee=k=>{ if(!ED.niv||k==null||k==='TOTAL') return false; const c=String(k).split('|')[0]; return !!c&&cfcLevel(c)>ED.niv; };
/* copie, CSV et impression du tableau : seulement les lignes affichées */
const filtrer=fn=>()=>{ if(!estCC()||!ED.niv) return fn(); const t0=tableText; tableText=function(g,sep){ return t0.call(this,Object.assign({},g,{view:(g.view||[]).filter(r=>!masquee(r&&r.k))}),sep); }; try{ return fn(); } finally{ tableText=t0; } };
const lbl=(b,t)=>{ const s=b.querySelector('.lb'); if(s) s.textContent=t; else if(b.querySelector('.dd')) b.querySelector('.dd').insertAdjacentHTML('beforebegin','<span class="lb">'+E(t)+'</span>'); else b.insertAdjacentHTML('beforeend','<span class="lb">'+E(t)+'</span>'); return b; };
const pc=(a,b)=>b?(Math.round(a/b*1000)/10).toFixed(1)+' %':'';
addEventListener('keydown',e=>{ const B=ED.box; if(e.key!=='Escape'||!ED.plein||!B||!B.isConnected||e.defaultPrevented||document.querySelector('.ov,.sg-visu,.menu')) return; const a=document.activeElement;
  if(a&&(a.isContentEditable||/INPUT|TEXTAREA|SELECT/.test(a.tagName))) return; e.preventDefault(); B._plein(false); },true);   /* capture : une fenêtre ouverte se ferme d'abord, sans quitter le plein écran */
function habillerEd(m,id){ cssC(); cssE();
  const kids=[...m.children], bar=kids.find(x=>x.classList&&x.classList.contains('ph2')), body=kids.find(x=>x.classList&&x.classList.contains('cols'));
  if(!bar||!body||body.children.length<2) return;
  const side=body.children[0], pane=body.children[1].querySelector(':scope>.pane'); if(!pane) return;
  const B=[...bar.querySelectorAll(':scope>button.ib')], bt=t=>B.find(b=>b._sgB&&b._sgB.t===t);
  const bNew=bt('Nouvelle écriture'), bEd=bt('Editer l’écriture'), bDel=bt('Supprimer l’écriture'), bPres=bt('Présentation'), bPar=bt('Paramètres'), bFon=bt('Fonctions'), bSave=bt('Enregistrer');
  if(!bNew||!bEd||!bDel||!bPres||!bPar||!bFon||!bSave||!bNew._sgB.menu||!bPres._sgB.menu||!bFon._sgB.menu) return;   /* barre inattendue : l'écran du moteur reste tel quel */
  const its=[...side.children], secIt={}, docIt={};
  CC_SECS.forEach((s,i)=>{ if(its[i]&&its[i].textContent.trim()===s) secIt[s]=its[i]; });
  { const docsIts=its.slice(CC_SECS.length); SECS.forEach(s=>{ const it=docsIts.find(x=>x.textContent.trim()===SLIB(s)); if(it) docIt[s]=it; }); }   /* par libellé, plus par rang (15.11.2026) : depuis que « Devis général » passe avant « Contrôle du coût » dans SECS (11.11.2026), les documents de ces deux sections n'étaient plus proposés dans l'onglet Documents */
  if(CC_SECS.some(s=>!secIt[s])) return;
  /* lecture seule (profil, projet non modifiable, document verrouillé) : aucune commande d'écriture active ; un double-clic n'ouvre pas la saisie (10.12.2026) */
  const lect=(()=>{ try{ return !!ch03dLecture({id}); }catch(_){ return false; } })(), LECT='Lecture seule : ce contrôle des coûts n’est pas modifiable avec votre profil.';
  CCV.only3=false;   /* remplacé par le choix CFC Tout · 3 · 2 · 1 */
  const el=(t,c,x)=>{ const e=document.createElement(t); if(c) e.className=c; if(x!=null) e.innerHTML=x; return e; };
  const box=el('div','sgce'), hd=el('div','sgce-tete'), kp=el('div','nx-kpis sgce-kp'), ong=el('div','sgce-ong'), ongL=el('div','sg-onglets'), esub=el('div','sgce-niv sgce-esub'), bar2=el('div','ph2 sgce-bar'), dsub=el('div','sgce-niv sgce-dsub'), niv=el('div','sgce-niv');
  const sep=c=>el('span','sgce-sep'+(c?' '+c:'')), fin=el('span','sgce-fin');
  const doc=()=>DS.get('costcontroldocument',id)||{};
  const fermer=()=>{ const pid=doc().PROJECT_ID; CCV.open=null; if(ED.plein) box._plein(false);
    if(pid!=null&&typeof NX_VIEW!=='undefined'&&NX_VIEW['nx-pdom']&&(typeof sgProjetPermis!=='function'||sgProjetPermis(pid))){ SGCC.retour=null; go('nx-pdom',pid+'|Contrôle des coûts'); } else go('coco'); };
  /* barre : éléments du moteur gardés (Nouvelle écriture, Paramètres) ; Présentation sans « 1 à 3 chiffres » ; Imprimer et Fonctions regroupés */
  const mPres=bPres._sgB.menu, mFon=bFon._sgB.menu;
  const fon=t=>(mFon()||[]).filter(x=>x&&x.t&&t.test(x.t)).map(x=>Object.assign({},x,{fn:filtrer(x.fn)}));
  lbl(bNew,'Nouvelle écriture'); lbl(bPar,'Paramètres');
  const bPresN=lbl(ibtn({i:'list',t:'Présentation',menu:()=>!CCV.docs&&CCV.sec==='DEVIS GENERAL'&&DGX?dgPresMenu():!CCV.docs&&LCLE[CCV.sec]?listePresMenu(CCV.sec):!CCV.docs&&CCV.sec==='CONTRÔLE DU COÛT'&&CCV.cur&&CCV.cur.pres?cpPresMenu(mPres()):(mPres()||[]).filter(x=>!(x&&x.t&&/1 à 3 chiffres/.test(x.t)))}),'Présentation');
  const bImp=lbl(ibtn({i:'print',t:'Imprimer',menu:()=>{
    if(!CCV.docs&&CCV.sec==='DEVIS GENERAL') return [{t:'Devis général (PDF)',fn:()=>dgDuDevis(doc())}];   /* onglet Devis général : seulement le document du devis (11.11.2026) */
    const L=!CCV.docs&&LISTE_DOC[CCV.sec], imp=L?[{t:L.nomDefaut+' (PDF)',fn:()=>ouvrirListe(CCV.sec)}]
      :!CCV.docs&&CCV.sec==='COMPTES D’ENTREPRISE'&&window.SGCD&&SGCD.comptesOctets?[{t:'Comptes d’entreprise (PDF)',fn:()=>imprimerComptes()}]
      :!CCV.docs&&CCV.sec==='CONTRÔLE DU COÛT'&&typeof ch01aOverviewJob==='function'?[{t:'Contrôle des coûts (PDF)',fn:()=>ouvrirListe('CONTRÔLE DU COÛT')}]
      :!CCV.docs&&TABLE_SEC[CCV.sec]&&window.SGCD&&SGCD.tableVue?[{t:TABLE_SEC[CCV.sec][1],fn:()=>imprimerTable(TABLE_SEC[CCV.sec][0])},...(CCV.sec==='ARRÊTÉS DE COMPTE'?arrImp():[])]:fon(/^Imprimer/);   /* contrôle du coût : son document, fenêtre et réglages de Documents (14.11.2026) */   /* comptes d'entreprise : PDF au graphisme des listes (11.11.2026) */   /* listes des écritures : leur document au graphisme du devis général (11.11.2026) */
    return imp.length?imp:[{t:'Aucun document à imprimer',dis:true}]; }}),'Imprimer');   /* « Documents · <section> » et « Fichiers déposés » retirés du menu (Paulo, 20.11.2026 : « supprimer ») : ils sont dans l’onglet Documents */
  const bFonN=lbl(ibtn({i:'gear',t:'Fonctions',menu:()=>!CCV.docs&&CCV.sec==='ORDRES DE PAIEMENT'?ordFonctions():[...(!CCV.docs&&ECR.includes(CCV.sec)?[]:[{t:'Éditer l’écriture',dis:lect,fn:()=>bEd.click()},{t:'Supprimer l’écriture…',dis:lect,fn:()=>bDel.click()},'-']),...fon(/^(Copier|Exporter)/)]   /* listes des écritures : éditer / supprimer seulement au clic droit (Paulo, 11.11.2026) ; plus d'« Enregistrer » (même jour : chaque modification est déjà enregistrée, touch) */}),'Fonctions');
  const bPlein=ibtn({i:'plein',t:'Plein écran',fn:()=>box._plein(!ED.plein)}); bPlein.classList.add('sgce-pl');
  box._plein=v=>{ ED.plein=!!v; ED.box=box; box.classList.toggle('sgce-plein',ED.plein); bPlein.classList.toggle('on',ED.plein); const s=bPlein.querySelector('svg'); if(s&&typeof nxSvg==='function') s.outerHTML=nxSvg(ED.plein?'pleinq':'plein'); bPlein.title=ED.plein?'Quitter le plein écran (Échap)':'Plein écran'; bPlein.setAttribute('aria-label',bPlein.title); };
  /* légende des couleurs des écritures retirée de la barre (Paulo, 14.11.2026 : « supprimer ») : les couleurs restent réglables dans Présentation ▸ Affichage ▸ Couleurs des écritures */
  const autres=[...bar.children].filter(x=>!B.includes(x)&&x.tagName!=='B');   /* éléments ajoutés à la barre par d'autres blocs : gardés à la fin */
  /* listes des écritures : « Nouvelle écriture » réduit aux écritures de la liste (Paulo, 11.11.2026 : « adapter la liste des éléments selon les éléments visibles dans
     le tableau ») — Mutations : transfert, variation, renchérissement ; Adjudications : contrat, avenant ; Paiements : sur contrat, hors contrat. Avenant et paiement sur
     contrat : contrat de la ligne choisie dans la liste (avenant lié : son contrat), sinon la règle du moteur (CFC choisi dans le contrôle du coût). */
  const NOUV={MUTATIONS:/^Mutations\b/,ADJUDICATIONS:/^(Contrat|Avenant)\b/,PAIEMENTS:/^Paiement\b/,'ARRÊTÉS DE COMPTE':/^Nouvel arrêté/};   /* Arrêtés de compte : seulement « Nouvel arrêté de compte » (Paulo, 11.11.2026 : « supprimer ») */
  const nouv=items=>{ const re=!CCV.docs&&NOUV[CCV.sec]; if(!re||!Array.isArray(items)) return items; const K=CCV.cur||{}, C=K.C, d=CCV.detSel, r=d&&d.ref;
    let c=C&&r?(d.k==='ctr'?r:d.k==='pay'&&r.contratId?(C.contrats||[]).find(x=>x.id===r.contratId):null):null;
    if(c&&c.type==='avenant'&&c.lieAuContrat!==false) c=(C.contrats||[]).find(x=>x.id===c.contratParentId)||c;
    const sc=c?{cfc:String(((c.lignes||[])[0]||{}).cfc||(c.lot||{}).numero||''),ent:c.contactId??null}:null, n=c?' (contrat '+(c.numero||'')+')':'';
    const L=items.filter(x=>x==='-'||(x&&x.t&&re.test(x.t))).map(x=>{ if(!c||!x||!x.t||!K.touch) return x;
      if(x.t==='Avenant …'&&c.type==='contrat') return Object.assign({},x,{t:'Avenant'+n+' …',dis:false,fn:()=>ccContract(C,null,'avenant',sc,K.touch,c)});
      if(x.t==='Paiement sur contrat …') return Object.assign({},x,{t:'Paiement sur contrat'+n+' …',dis:false,fn:()=>ccPayment(C,null,c,sc,K.touch)});
      return x; });
    return L.filter((x,i)=>x!=='-'||(i>0&&i<L.length-1&&L[i-1]!=='-')); };
  { const clic=bNew.onclick; bNew.onclick=e=>{ const p0=popMenu; popMenu=function(a,items){ return p0.call(this,a,nouv(items)); }; try{ return clic.call(bNew,e); } finally{ popMenu=p0; } }; }
  bNew.classList.add('sgce-new'); bPresN.classList.add('sgce-pres'); bFonN.classList.add('sgce-fon'); bPar.classList.add('sgce-par'); bar2.append(bNew,sep('nw'),bPresN,sep('pr'),bImp,fin,...autres,bPar,bFonN,bPlein);
  /* onglets : les sections, puis Documents (fichiers déposés et documents de chaque section) */
  const docs=k=>{ ED.sub=k; if(k==='fichiers') secIt.DOCUMENTS.click(); else if(docIt[k]) docIt[k].click(); maj(); };
  ongL.onclick=e=>{ const b=e.target.closest('[data-s]'); if(!b) return; if(b.dataset.s==='DOCUMENTS') docs(ED.sub||'fichiers'); else if(b.dataset.s==='ECRITURES'){ secIt[ED.ecr||ECR[0]].click(); maj(); } else { secIt[b.dataset.s].click(); maj(); } };
  esub.onclick=e=>{ const b=e.target.closest('[data-e]'); if(!b||!secIt[b.dataset.e]) return; ED.ecr=b.dataset.e; secIt[ED.ecr].click(); maj(); };
  dsub.onclick=e=>{ const b=e.target.closest('[data-d]'); if(b) docs(b.dataset.d); };
  niv.onclick=e=>{ const b=e.target.closest('[data-v]'); if(!b) return; ED.niv=+b.dataset.v; try{ localStorage.setItem('sg3_coco_niv',String(ED.niv)); }catch(_){} maj(); deco(); };
  const maj=()=>{ const actif=CCV.docs||CCV.sec==='DOCUMENTS'?'DOCUMENTS':CCV.sec, sub=CCV.docs?CCV.sec:'fichiers'; if(actif==='DOCUMENTS') ED.sub=sub;
    if(ECR.includes(actif)) ED.ecr=actif;
    ongL.innerHTML=[...SECS.filter(s=>!ECR.includes(s)),ECR[0]].map(s=>ECR.includes(s)?'<button data-s="ECRITURES" class="'+(ECR.includes(actif)?'on':'')+'" title="Mutations, adjudications (contrats et avenants), paiements et comptes d’entreprise">Liste des écritures</button>':'<button data-s="'+E(s)+'" class="'+(actif===s?'on':'')+'">'+E(SLIB(s))+'</button>').join('')+'<span class="sgce-osep"></span><button data-s="DOCUMENTS" class="'+(actif==='DOCUMENTS'?'on':'')+'" title="Fichiers déposés et documents de chaque section">Documents</button>';
    esub.innerHTML=ECR.map(k=>'<button data-e="'+E(k)+'" class="'+(actif===k?'on':'')+'">'+E(SLIB(k))+'</button>').join('');
    dsub.innerHTML=[['fichiers','Fichiers déposés'],...SECS.filter(s=>docIt[s]).map(s=>[s,SLIB(s)])].map(([k,t])=>'<button data-d="'+E(k)+'" class="'+(sub===k&&actif==='DOCUMENTS'?'on':'')+'">'+E(t)+'</button>').join('');
    niv.innerHTML='<span title="Niveau de CFC affiché">CFC</span>'+[[0,'Tout','Tous les CFC'],[3,'3','CFC de 1 à 3 chiffres'],[2,'2','CFC de 1 et 2 chiffres'],[1,'1','CFC à 1 chiffre']].map(([v,t,ti])=>'<button data-v="'+v+'" title="'+E(ti)+'" aria-label="'+E(ti)+'" class="'+(ED.niv===v?'on':'')+'">'+t+'</button>').join('');
    (actif==='DOCUMENTS'?dsub:bar2).append(bPlein);   /* Documents : la barre d'outils laisse la place au choix des documents, le bouton du plein écran passe à sa droite */
    box.classList.toggle('docs',actif==='DOCUMENTS'); box.classList.toggle('cc',estCC()); box.classList.toggle('det',CCV.sec==='CONTRÔLE DU COÛT'&&!CCV.docs&&!!CCV.det); box.classList.toggle('dg',CCV.sec==='DEVIS GENERAL'&&!CCV.docs); box.classList.toggle('ecr',ECR.includes(actif)); box.classList.toggle('ord',actif==='ORDRES DE PAIEMENT'); };
  /* bandeau et chiffres, à chaque dessin du moteur */
  hd.onclick=e=>{ if(e.target.closest('[data-a="liste"]')) fermer(); };
  const entete=()=>{ const d=doc(), p=DS.get('project',d.PROJECT_ID)||{}, mo=moT(p), et=ETATS[d.STATECODE]||'', g=totaux(d)||{};
    hd.innerHTML=tete(p.NUMBER||'','Contrôle des coûts'+(et?' · '+et:''),d.VERSION||'(sans titre)',[p.TITLE,mo?'Maître de l’ouvrage : '+mo:'',d.VERSIONNUMBER!=null&&d.VERSIONNUMBER!==''?'version '+d.VERSIONNUMBER:'',d.CHANGEDDATE?'modifié le '+dfrT(d.CHANGEDDATE)+((d.CHANGEDBY||d.USERID)?' par '+(d.CHANGEDBY||d.USERID):''):''].filter(Boolean).join(' · '),
      '<button class="nx-btn" data-a="liste" title="Retour aux contrôles des coûts du projet">‹ Contrôles du projet</button>');
    const v=k=>+g[k]||0;
    kp.innerHTML=kpi('Devis général TTC',mt(v('dg')),'','','Devis général attribué au contrôle des coûts, TVA comprise (Paramètres ▸ Attribuer le devis général validé)')
      +kpi('Variation TTC',signe(v('mutations')),v('dg')&&v('mutations')?pc(v('mutations'),v('dg'))+' du devis général':'','','Variation du devis général : somme des mutations (transferts, modifications et renchérissement)')   /* « Variation TTC » : ex-« Mutations TTC » (Paulo, 15.11.2026 : « remplacer mutation TTC par variation TTC ») ; la colonne « Mutations TTC » du tableau garde son titre */
      +kpi('DG révisé TTC',mt(v('dgRevise')),'','','Devis général révisé : devis général + mutations')
      +kpi('Contrats + avenants TTC',mt(v('contratsAvenants')),v('avenants')?'dont avenants '+mt(v('avenants')):'','','Contrats d’entreprise et avenants, TVA comprise')
      +kpi('Paiements TTC',mt(v('paiements')),v('contratsAvenants')&&v('paiements')?pc(v('paiements'),v('contratsAvenants'))+' des contrats':'','','Paiements sur contrat et hors contrat, TVA comprise')
      +kpi('Coût probable TTC',mt(v('coutProbable')),v('provisions')?'dont provisions '+mt(v('provisions')):'','','Coût final probable de l’ouvrage')
      +kpi('État du coût TTC',signe(v('etatCout')),v('dgRevise')&&v('etatCout')?pc(v('etatCout'),v('dgRevise'))+' du DG révisé':'',cls(v('etatCout')),'Coût probable moins devis général révisé : positif = dépassement (rouge), négatif = économie (vert)');
    if(typeof VIEW==='object'&&VIEW) VIEW.nxTitle=[p.NUMBER,d.VERSION].filter(Boolean).join(' · '); };
  /* tableau : niveaux de CFC (Contrôle du coût, Devis général), lignes d'entreprise et de détail, total, choix du niveau */
  /* ═══ Onglet Devis général = tableau du devis général d'origine, en lecture seule (11.11.2026, Paulo : « ajoute les options d'affichage comme dans devis général :
     calcul, commentaires, etc. ») : le tableau de Descriptifs & devis (ch02aDraw + habillage SGDE.deco : présentations, descriptifs, lignes de calcul « > », niveaux CFC)
     dessiné à partir du devis d'origine (devisSource) dans un contexte réduit — aucune écriture (pas de double-clic de calcul, pas de « montant saisi »). Présentation
     (Standard, colonnes honoraires, toutes les colonnes, avec le calcul de prix, avec le descriptif…), subdivisions et positions sans montant : choix du poste
     (sg3_coco_dgv) ; sans choix, la présentation enregistrée dans le devis. CFC Tout · 3 · 2 · 1 = niveau du devis (ED.niv). Sans devis d'origine : tableau du moteur. */
  const dgVue=()=>{ if(CCV.docs||CCV.sec!=='DEVIS GENERAL'||!window.SGDE||typeof SGDE.deco!=='function'||typeof ch02aDraw!=='function'){ DGX=null; return false; }
    const C=CCV.cur&&CCV.cur.C, d=doc(), p=DS.get('project',d.PROJECT_ID); if(!C||!p){ DGX=null; return false; }
    const sid=devisSource(C,p.ID), E0=sid!=null?DS.get('costestimate',sid):null; if(!E0){ DGX=null; return false; }
    const w=pane.firstElementChild, cle=JSON.stringify(DGV);
    if(w&&w.classList.contains('sgce-dgv')&&DGX&&DGX.E0===E0&&DGX.cle===cle){ DGX.sgde.niv=ED.niv||0; try{ SGDE.deco(DGX); }catch(e){ console.error(e); } return true; }
    const E=ch02aClone(E0), A=(E.reglages||(E.reglages={})).affichage||(E.reglages.affichage={});
    if(DGV.mode!=null){ A.displayMode=DGV.mode; if(DGV.calc) A.sgCalc=true; else delete A.sgCalc; }
    if(+A.displayMode===2) A.displayMode=0;   /* « Avec colonnes honoraires » : pas dans le contrôle des coûts (11.11.2026) → Standard */
    const wrap=el('div','sgde sgce-dgv'), rp=el('div','pane'); wrap.append(rp);
    const X={id:sid,doc:DS.get('costestimatedocument',sid),p,E,E0,cle,st:{sel:null,ouv:!!DGV.ouv,only3:false,empty:DGV.vides!==false},R2:{},rp,filter:null,OUV:()=>dvOuvCodes(E),
      totals:()=>{},dvCalc:()=>{},draw:()=>{},touch:()=>{},sgde:{niv:ED.niv||0,vu:null,cfc:false,ro:true}};
    if(typeof SGDE.cssD==='function') SGDE.cssD();   /* styles du tableau des devis (aussi sans devis ouvert dans la séance) */
    DGX=X; pane.replaceChildren(wrap);
    /* colonnes d'honoraires (% soumis, Montant soumis HT, Définitif) retirées du tableau du contrôle des coûts seulement (Paulo, 11.11.2026) */
    const g0=grid; grid=function(el2,o){ if(el2===rp&&o&&Array.isArray(o.cols)) o.cols=o.cols.filter(c=>!['hp','hon','def'].includes(c.k)); return g0.apply(this,arguments); };
    try{ ch02aDraw(X); SGDE.deco(X); }catch(e){ console.error(e); DGX=null; return false; } finally{ grid=g0; } return true; };
  const dgPresMenu=()=>{ const E=DGX&&DGX.E, m=ch02aMode(E||{}), c4=m===4&&!!(((E||{}).reglages||{}).affichage||{}).sgCalc;
    const poser=(k,calc)=>{ DGV.mode=k; DGV.calc=!!calc; dgvSave(); DGX=null; deco(); };
    return [...CH02A_MODES.filter(([k])=>k!==2).flatMap(([k,t])=>k===4?[{t:'Avec le descriptif et le calcul de prix',chk:c4,fn:()=>poser(4,true)},{t,chk:m===4&&!c4,fn:()=>poser(4,false)}]:[{t,chk:m===k,fn:()=>poser(k,false)}]),'-',
      ...(E&&dvOuvCodes(E).length?[{t:'Afficher les subdivisions',chk:!!DGV.ouv,fn:()=>{ DGV.ouv=!DGV.ouv; dgvSave(); DGX=null; deco(); }}]:[]),
      {t:'Afficher les positions sans montant',chk:DGV.vides!==false,fn:()=>{ DGV.vides=DGV.vides===false; dgvSave(); DGX=null; deco(); }}]; };
  /* Ordres de paiement : « Imprimer » à côté de « Documents » (Paulo, 11.11.2026 : « ajouter imprimer ») — Ordre de paiement n° … (ordre choisi à gauche) et Bon de
     paiement n° … (paiement choisi à droite), dans la fenêtre des documents (créés d'office sous leur nom par défaut s'ils n'existent pas) */
  const ordImp=()=>{ if(CCV.docs||CCV.sec!=='ORDRES DE PAIEMENT') return; const bD=[...pane.querySelectorAll('button.ib')].find(b=>b._sgB&&b._sgB.t==='Documents'&&!b.closest('.sgce-bar'));
    if(!bD) return; const wrap=bD.closest('.cols'); if(!wrap) return;   /* « Documents » (anciens documents du moteur) retiré (Paulo, 15.11.2026 : « supprimer ») : « Imprimer » prend sa place */
    const selDe=i=>{ const tr=wrap.children[i]&&wrap.children[i].querySelector('table.g tbody tr.on'); return tr?tr.dataset.k:null; };
    const ordre=()=>{ const K=CCV.cur||{}, k=selDe(0); return K.C&&k!=null?(K.C.ordresPaiement||[]).find(o=>String(o.id)===k)||null:null; };
    const paie=()=>{ const K=CCV.cur||{}, k=selDe(1); return K.C&&k!=null?(K.C.paiements||[]).find(x=>String(x.id)===k)||null:null; };
    const E=()=>{ const K=CCV.cur||{}; return {C:K.C,p:K.p,doc:K.doc,id:K.id,sec:'ORDRES DE PAIEMENT',touch:K.touch||(()=>{})}; };
    const ouvrirOrdre=async o=>{ try{ await DS.need(typeof CH01A_T!=='undefined'?CH01A_T:['cocodoc']); }catch(_){} const e=E();
      const d={E:e,dossier:'paymentorder/'+(typeof ch01dRef==='function'?ch01dRef(o):o.id),type:'costControlPaymentOrder',nomDefaut:'Ordre de paiement',label:'Ordre de paiement',fixe:'Ordre de paiement',job:rep=>ch01dOrderJob(e,o,rep),sgBarre:'pdf',sgLot:true};   /* sgLot : l'ordre et ses bons de paiement dans un seul document (réglages « Ordre de paiement », « Bons de paiement ») */
      try{ const r=ch01aRec(e,d.dossier); return r&&r.doc?await ch01aOpen(d):await ch01aNew(d); }catch(x){ console.error(x); toast('Document impossible à préparer : '+x.message,true); } };
    /* un seul document à imprimer : l'ordre de paiement et les bons de paiement de tous ses paiements (Paulo, 15.11.2026 : « activer l'impression … de l'ensemble des bons de
       paiement de l'ordre », « regrouper les deux dans un seul document à imprimer ») — choix de ce qu'il contient dans le volet Réglages de la fenêtre (sg3_coco_docs.js :
       lotOctets) ; « Bon de paiement n° … » seul : seulement quand un paiement est choisi dans le tableau (plus d'entrée grisée « choisir un paiement ») */
    const b=ibtn({i:'print',label:'Imprimer',t:'Imprimer',menu:()=>{ const o=ordre(), x=paie();
      return [{t:o?'Ordre de paiement n° '+(o.numero||'')+' et bons de paiement (PDF)':'Ordre de paiement et bons de paiement (choisir un ordre)',dis:!o||typeof ch01dOrderJob!=='function',fn:()=>ouvrirOrdre(o)},
        ...(o&&x?[{t:'Bon de paiement n° '+(x.numero||'')+' (PDF)',dis:typeof ch01dBonOpen!=='function',fn:async()=>{ try{ await DS.need(typeof CH01A_T!=='undefined'?CH01A_T:['cocodoc']); }catch(_){} const e=E(); e.sgBarre='pdf'; ch01dBonOpen(e,o,x); }}]:[])]; }});
    b._sgceImp=1; bD.replaceWith(b); };
  const deco=()=>{ try{ ordImp(); }catch(e){ console.error(e); } if(dgVue()) return; const t=pane.querySelector(':scope>table.g'); if(!t) return; const cc=estCC(); t.classList.toggle('sgce-t',cc); if(!cc) return;
    t.querySelectorAll('tbody tr[data-k]').forEach(tr=>{ const k=tr.dataset.k, P=k.split('|'), c=P[0], n=c?cfcLevel(c):0, det=P.length>=3, ent=!det&&P[1]!=='-'&&k!=='TOTAL';
      tr.classList.toggle('sgce-tot',k==='TOTAL'); tr.classList.toggle('sgce-det',det); tr.classList.toggle('sgce-ent',ent);
      tr.classList.toggle('sgce-n1',!det&&!ent&&n===1); tr.classList.toggle('sgce-cache',masquee(k)); });
    /* titres des colonnes : « Contrats + avenants TTC » passe à la ligne avant « avenants » (Paulo, 11.11.2026) — espaces insécables avant « + » et avant l'unité
       (HT, TVA, TTC), affichage seulement (copie et CSV gardent les titres) */
    t.querySelectorAll('thead th').forEach(th=>{ if(th._sgceT) return; th._sgceT=1; const w=document.createTreeWalker(th,NodeFilter.SHOW_TEXT); let n;
      while((n=w.nextNode())){ const x=n.textContent.replace(/ \+ /g,'\u00a0+ ').replace(/ (HT|TVA|TTC)\s*$/,'\u00a0$1'); if(x!==n.textContent) n.textContent=x; } });
    const c1=t.querySelector('thead th'); if(c1) t.style.setProperty('--sgce-w1',c1.offsetWidth+'px'); };
  /* Documents d'une section : chaque document (panneau du moteur) en ligne comme l'onglet Documents du devis — titre, état, actions à droite
     (Ouvrir ou Créer le document, Créer le PDF, Renommer, Supprimer le document : celles du menu « Document » du moteur), puis ses fichiers PDF */
  const decoDocs=()=>{ if(!CCV.docs) return; const t0=pane.firstElementChild; if(t0&&/^Documents · /.test(t0.textContent||'')) t0.classList.add('sgce-x2');   /* titre déjà dit par le choix sous les onglets */
    pane.querySelectorAll('div[style*="border-radius: 6px"]').forEach(P=>{ const main=P.querySelector(':scope>div>button.btn'); if(!main||main._sgce) return;
      const menuB=[...P.querySelectorAll('button.ib')].find(b=>b._sgB&&b._sgB.t==='Document'&&b._sgB.menu); if(!menuB) return; main._sgce=1;
      const rows=[...P.children], nameRow=main.parentElement, pdfRow=rows[rows.length-1], lab=rows.find(r=>r!==nameRow&&r.textContent==='Document');
      const titreEl=rows[0]!==nameRow&&rows[0]!==lab&&rows[0]!==pdfRow?rows[0]:null, txt=main.textContent.trim(), cree=!/^«.*»$/.test(txt), nom=aliasDoc(txt.replace(/^«|»$/g,''));
      const titre=titreEl?titreEl.textContent.trim():nom, etat=cree?'Document créé'+(titreEl&&nom!==titre?' : '+nom:''):'Pas encore créé', I=menuB._sgB.menu()||[], f=t=>I.find(x=>x&&x.t&&x.t.startsWith(t)), dis=main.disabled;
      const act=(t,ti,x,d)=>{ const b=document.createElement('button'); b.className='ib'; b.textContent=t; if(ti) b.title=ti; b.disabled=!!d; b.onclick=()=>{ const it=x&&f(x); if(x==null) main.click(); else if(it&&!it.dis) it.fn(); }; return b; };
      const pdf=f('Enregistrer sous forme'), ren=f('Renommer'), sup=f('Supprimer le document');
      /* « Ouvrir le PDF » comme le devis (11.11.2026) : le PDF validé le plus récent du document, sinon le dernier créé (Archivés et Effacés exclus) */
      const zP=P.querySelector('.sgpdf'), dosP=zP&&zP._sgPdf&&zP._sgPdf.dos(), pdfDoc=()=>{ if(!dosP||typeof ch03aDos!=='function') return null; let F=[]; try{ F=DS.by('depotfichier','DOSSIER',ch03aDos(dosP)).filter(r=>/\.pdf$/i.test(r.NOM||'')); }catch(_){ return null; }
        const et=r=>r.ETAT_PDF||'cree', V=F.filter(r=>et(r)==='valide').sort((a,b)=>String(b.VALIDE_LE||'').localeCompare(String(a.VALIDE_LE||''))); if(V.length) return V[0];
        return F.filter(r=>et(r)==='cree').sort((a,b)=>String(b.MODIFIED||'').localeCompare(String(a.MODIFIED||'')))[0]||null; }, pOuv=pdfDoc();
      const bOuv=document.createElement('button'); bOuv.className='ib'; bOuv.textContent='Ouvrir le PDF'; bOuv.title=pOuv?'Ouvrir « '+pOuv.NOM+' »':'Aucun PDF de ce document'; bOuv.disabled=!pOuv||typeof ch03aOuvrir!=='function';
      bOuv.onclick=()=>{ const r=pdfDoc(); if(r) ch03aOuvrir(r); };
      const L=el('div','sgce-dc','<div class="t"><b></b><span></span></div><div class="a"></div>'); L.querySelector('b').textContent=titre; L.querySelector('span').textContent=etat;
      L.querySelector('span').textContent=etat+(typeof ch02cPdfOn!=='function'||ch02cPdfOn()?' · '+(pOuv?'PDF créé : '+pOuv.NOM:'sans PDF'):'');   /* état comme le devis : « … · sans PDF » */
      L.querySelector('.a').append(act(cree?'Ouvrir':'Créer le document',cree?'Ouvrir le document':'Créer le document à partir d’un modèle',null,dis),act('Créer le PDF','Enregistrer le document sous forme de fichier PDF','Enregistrer sous forme',dis||!pdf||pdf.dis),bOuv,
        ...(cree?[act('Renommer…','Renommer le document','Renommer',dis||!ren||ren.dis),act('Supprimer le document','Supprimer le document (les fichiers PDF déjà créés sont gardés)','Supprimer le document',dis||!sup||sup.dis)]:[]));
      [titreEl,lab,nameRow].forEach(r=>r&&r.classList.add('sgce-x2')); pdfRow.classList.add('sgce-dpdf'); P.insertBefore(L,P.firstChild); });
    /* toutes les rubriques (Paulo, 11.11.2026 : « pour l'ensemble des onglets ») : chaque liste de PDF d'un document au registre du devis, même pour un document de
       ligne encore sans dossier (aucune ligne choisie) */
    pane.querySelectorAll('.sgce-dpdf').forEach(r=>{ const z=r.querySelector(':scope>.sgpdf'), M=z&&z._sgPdf; if(M&&!M.coco){ M.coco=true; if(M.redraw) M.redraw(); }
      const on=!!(M&&M.reg&&M.reg()); if(r.classList.contains('reg')!==on) r.classList.toggle('reg',on); });
    /* titres et tableaux des sections, quelle que soit leur forme dans le moteur : tableau = bloc qui contient directement un table.g (hors listes de PDF) ;
       titre = l'élément juste avant, s'il n'est ni un tableau ni une ligne de document */
    pane.querySelectorAll('div').forEach(d=>{ if(d.classList.contains('sgpdf')||d.closest('.sgpdf')||!d.querySelector(':scope>table.g')) return; if(!d.classList.contains('sgce-dgb')) d.classList.add('sgce-dgb');
      const pv=d.previousElementSibling; if(pv&&!pv.classList.contains('sgce-dhd')&&!pv.classList.contains('sgce-dgb')&&!pv.querySelector('table')&&!pv.classList.contains('sgce-dc')&&pv.textContent.trim()) pv.classList.add('sgce-dhd');
      if(pv&&pv.classList.contains('sgce-dhd')&&pv.textContent.trim()==='Rapport de paiements'){ pv.textContent='Bons de paiement'; pv.classList.add('sgce-bh'); } });   /* Paiements : le tableau liste les bons de paiement (Paulo, 15.11.2026 : « modifier le nom de rapport de paiement par bon de paiement ») */
    /* tableau de la rubrique juste sous la ligne de son document (Paulo, 15.11.2026 : « déplacer sous liste d'adjudications », « déplacer sous liste des paiements ») : le panneau
       du moteur se redessine en vidant son contenu, rien n'y est donc déplacé — l'ordre d'affichage est donné par CSS (panneau « déplié », display:contents) : ligne du
       document, titre et tableau de la rubrique, fichiers PDF du document (titrés « Fichiers PDF · <document> »), puis la suite */
    { const fr=pane.querySelector(':scope>div[style*="max-width"]'), H=fr&&fr.querySelector('.sgce-dhd'); if(H){ let a=H; while(a.parentElement&&a.parentElement!==fr) a=a.parentElement;
        const p1=a.parentElement===fr?a.previousElementSibling:null, cl=(e,c)=>{ if(e&&!e.classList.contains(c)) e.classList.add(c); };
        if(p1&&p1===fr.firstElementChild&&p1.querySelector(':scope>.sgce-dc')&&p1.querySelector(':scope>.sgce-dpdf')){ cl(fr,'sgce-fr'); cl(p1,'sgce-p1'); cl(a,'sgce-o2'); if(a===H) cl(H.nextElementSibling,'sgce-o3');
          const sp=p1.querySelector(':scope>.sgce-dpdf>span:first-child'), b=p1.querySelector(':scope>.sgce-dc b'), t=b&&b.textContent.trim()?'Fichiers PDF · '+b.textContent.trim():''; if(sp&&t&&sp.textContent!==t) sp.textContent=t; } } }
    /* Paiements : boutons du tableau des bons de paiement et registre de leurs PDF */
    if(CCV.sec==='PAIEMENTS'){ const H=pane.querySelector('.sgce-dhd.sgce-bh'); if(H){ try{ bonsBarre(H); const B=H.nextElementSibling; if(B&&B.classList.contains('sgce-dgb')) bonsZone(B); }catch(e){ console.error(e); } } }
    /* tableaux des sections : « x » des colonnes Document / PDF / Bon de paiement PDF / Annexe PDF → coche */
    pane.querySelectorAll('table.g').forEach(t=>{ if(t.closest('.sgpdf')) return; const th=[...t.querySelectorAll('thead th')], J=th.map((x,i)=>/^(Document|PDF|Bon de paiement PDF|Annexe PDF à la facture)$/.test(x.textContent.trim())?i:-1).filter(i=>i>=0); if(!J.length) return;
      t.querySelectorAll('tbody tr').forEach(tr=>J.forEach(i=>{ const td=tr.cells[i]; if(td&&td.textContent.trim()==='x'&&!td._sgok){ td._sgok=1; td.innerHTML='<span class="sgce-ok" title="Disponible">✓</span>'; } })); }); };
  new MutationObserver(()=>{ deco(); entete(); maj(); }).observe(pane,{childList:true});
  new MutationObserver(()=>decoDocs()).observe(pane,{childList:true,subtree:true});   /* un panneau du moteur se redessine seul (création, renommage…) */
  /* clic droit sur une ligne : la choisir, puis éditer / supprimer l'écriture, nouvelle écriture */
  pane.addEventListener('contextmenu',e=>{ if(e.defaultPrevented||e.altKey||String(getSelection()).trim()||CCV.docs) return;
    if(CCV.sec==='DOCUMENTS'){ try{ ftMenu(e,pane); }catch(x){ console.error(x); } return; }   /* fichiers déposés : boutons de la liste et « Type de document » */
    if(CCV.sec==='ORDRES DE PAIEMENT') return;   /* Ordres de paiement : « Éditer / Supprimer l'écriture » et « Nouvelle écriture » ne s'appliquent ni à un ordre ni à ses paiements — menu commun des tableaux (boutons du panneau, copie) */
    const tr=e.target.closest&&e.target.closest('table.g tbody tr[data-k]'); if(!tr||!pane.contains(tr)) return; e.preventDefault(); tr.click();
    if(CCV.sec==='DEVIS GENERAL') return;   /* Devis général : affiché seulement, aucun menu d'écriture (Paulo, 11.11.2026) */
    const ecr=CCV.sec!=='COMPTES D’ENTREPRISE'&&(!estCC()||tr.dataset.k.split('|').length>=3);   /* comptes d'entreprise : une ligne = une entreprise, pas une écriture */   /* Contrôle du coût : seules les lignes de détail sont des écritures */
    const liste=ECR.includes(CCV.sec);   /* listes des écritures : sans « Nouvelle écriture » au clic droit (Paulo, 11.11.2026 : « supprimer » ; reste dans la barre) */
    const L=[...(ecr?[{t:'Éditer l’écriture',dis:lect,fn:()=>bEd.click()},{t:'Supprimer l’écriture…',danger:true,dis:lect,fn:()=>bDel.click()}]:[]),...(liste||lect?[]:[...(ecr?['-']:[]),{t:'Nouvelle écriture',sub:()=>nouv(bNew._sgB.menu())}])];
    if(L.length) sgMenuAt(e.clientX,e.clientY,L,tr); });
  pane.tabIndex=-1;
  pane.addEventListener('keydown',e=>{ if(e.target.closest('input,textarea,select,[contenteditable]')) return;
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){ const L=[...pane.querySelectorAll(':scope>table.g>tbody>tr:not(.sgce-cache)')], i=L.findIndex(t=>t.classList.contains('on')), n=L[i<0?0:i+(e.key==='ArrowDown'?1:-1)]; if(n){ e.preventDefault(); n.click(); n.scrollIntoView({block:'nearest'}); } }
    else if(e.key==='Enter'){ const t=pane.querySelector(':scope>table.g>tbody>tr.on'); if(t){ e.preventDefault(); t.dispatchEvent(new MouseEvent('dblclick',{bubbles:true})); } } });
  const ouvertA=performance.now(); box.addEventListener('dblclick',e=>{ if(performance.now()-ouvertA<450){ e.stopPropagation(); e.preventDefault(); } },true);   /* le 2e clic d'un double-clic d'habitude sur la liste n'ouvre pas une écriture */
  if(lect){ [bNew,bPar].forEach(b=>{ b.disabled=true; b.title=LECT; }); sgLectureSeule(box,LECT,{dbl:false});
    box.addEventListener('dblclick',e=>{ if(CCV.docs||CCV.sec==='DOCUMENTS'||CCV.sec==='DEVIS GENERAL'||!(e.target.closest&&e.target.closest('table.g'))) return; e.stopPropagation(); e.preventDefault(); toast(LECT,true); },true); }
  ong.append(ongL,niv); box.append(hd,kp,ong,esub,bar2,dsub,body); m.replaceChildren(box); box._plein(ED.plein);   /* plein écran gardé d'un contrôle des coûts à l'autre pendant la séance */
  maj(); entete(); deco(); decoDocs(); }
{ const e0=ccEditor; ccEditor=function(m,id){ try{ cpRestaurer(id); }catch(e){ console.error(e); } e0.apply(this,arguments); try{ habillerEd(m,id); }catch(e){ console.error(e); } }; }
Object.assign(SGCC,{COCO,totaux});
})();
