/* ═══ SUIVI DU PROJET : SÉANCES, NOTES, TÂCHES, FRAIS (04.11.2026, bloc 35 ; demandes de Paulo : « proposer une autre mise en page des modules
   séances, plus proche du design du reste de l'app », « applique la version B », « adapte notes également à l'app », « idem pour tâches »,
   « idem pour note frais ») ═══
   Page du projet ▸ Suivi du projet : mêmes données et mêmes fenêtres que le moteur, autre présentation (DeltaSub.html seul garde les écrans
   d'origine ; maquette des variantes A, B, C : subgestion3/_backup_20261104_maquette_seances/).
   Séances (mtDomain remplacé, variante B) : colonne des séries et procès-verbaux (classes .sgd-* de Listes de diffusion), à droite le
   procès-verbal choisi — bandeau jaune, chiffres, vues Procès-verbal · Points ouverts de la série · Présences. Sélection dans MT.seq / MT.mtg,
   comme le moteur : ses fenêtres y posent ce qu'elles créent. État d'un procès-verbal : Diffusé (pas brouillon), Prévue (brouillon à venir),
   Brouillon. Point ouvert : non réglé, et Tâche, Point ouvert ou délai ; dans la série, l'occurrence la plus récente d'un point fait foi (les
   points sont copiés d'un procès-verbal au suivant, sans lien : reconnus par leur titre, sinon leur texte).
   Notes (branche « Notes » de domainView remplacée) : colonne par année + recherche, note à droite. Tâches (ptDomain remplacé) : colonne par
   état + recherche, chiffres du projet, fiche de la tâche et ses notes. Frais (sgFraisModule) : bandeau, chiffres, années, tableau.
   PV MO (Projet ▸ PV MO, 04.11.2026, Paulo : « reproduit séance dans pv MO, la structure de présentation mais pour des question de MO et décision » ;
   refait le 15.11.2026 : « adapter pv mo avec le style de pv de chantier, exemple de pv mo ») : mêmes tables du moteur (meetingsequence, meeting,
   meetingparticipant, meetingitem) ; séries du genre « PV MO » (RX_MO : aussi « Maître de l'ouvrage » ; créé à la première séance), une série par
   phase SIA (NUMBER = 31, 32…) ; ces séries ne sont plus dans Séances. Organisation de l'app des PV de chantier : liste des PV (n°, référence, séance,
   phase, statut, actions) avec les vues Questions ouvertes (toutes phases, la dernière occurrence fait foi) · Décisions (registre du projet) ·
   Fichiers (dossiers « PV MO » des phases) ; PV ouvert = séance, participants, rubriques numérotées et leurs points n.m à gauche, aperçu « PDF
   fidèle » à droite (lecteur de l'app). Rubrique = titre de niveau 1 sans catégorie ; point = niveau 2 : Information (catégorie 1), Décision (2),
   Question du maître de l'ouvrage (4 : TITLE = question, TEXT = réponse, réglé = répondu) ; points sans rubrique des PV d'avant rangés par sorte.
   Document (procès-verbal, convocation) : sgDsPdf, o.pvmo (contenuPvMo de sg3_docsub.js), mise en page relevée sur l'exemple du bureau.
   Droits : modifier = projet modifiable, comme le Planning (Frais : règles de editCost / delCost, comme avant) ; imprimer et lire : qui voit le projet.
   La page se redessine à chaque changement de la base (drawC) : état par projet dans ETAT, défilement et focus de la recherche rétablis.
   Débogage : window.SGSV. Styles <style id="sgsv-css">, classes sgsv-*. */
(function(){
if(typeof VIEWS!=='object'||typeof mtDomain!=='function'||typeof ptDomain!=='function'||typeof domainView!=='function') return;

const CSS=`
.sgsv-box{flex:1 1 auto;min-height:0;display:flex;flex-direction:column;overflow:hidden}
.sgsv-charge{padding:20px 24px;color:var(--s-gris);font-size:13px}
.sgsv-err{padding:20px 24px;color:var(--s-rouge)}
.sgsv{flex:1 1 auto;min-height:0;overflow:auto;padding:16px 24px 28px;box-sizing:border-box;container:sgsv/inline-size}
.sgsv .sgfh-tete,.sgsv-b .sgfh-tete{margin:0}
.sgsv-hact{display:flex;gap:8px;flex-wrap:wrap;margin-left:auto}
.sgsv-b .sgfh-nm h2{font-size:22px}
.sgsv-b .sgfh-ini{font-size:30px}
.sgsv-kp{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));margin:14px 0 20px}
.sgsv-kp .nx-kpi .s{white-space:normal}
.sgsv-kp .nx-kpi .v.ret{color:var(--s-rouge)}
.sgsv-fil{display:flex;align-items:center;gap:4px 18px;flex-wrap:wrap;padding:8px 0 10px;border-top:2px solid var(--s-noir)}
.sgsv-fil>button:not(.nx-btn){border:0;background:none;padding:2px 0 3px;font:inherit;font-size:12.5px;color:var(--s-gris);cursor:pointer;white-space:nowrap}
.sgsv-fil>button:not(.nx-btn):hover{color:var(--s-noir)}
.sgsv-fil>button.on:not(.nx-btn){color:var(--s-noir);font-weight:700;box-shadow:inset 0 -2px 0 var(--s-nuit)}
.sgsv-fil>button small{font-size:11px;font-weight:400;color:var(--s-gris);margin-left:3px}
.sgsv-fil .dr{margin-left:auto;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.sgsv-sec{margin:0 0 22px}
.sgsv-sec.fl{border-top:2px solid var(--s-noir)}
.sgsv-sec>h3{margin:0;padding:10px 0 8px;font-size:15px;font-weight:700;display:flex;align-items:baseline;gap:10px}
.sgsv-sec>h3 span{font-size:11.5px;font-weight:400;color:var(--s-gris)}
.sgsv-sec>h3 .dr{margin-left:auto;display:flex;gap:14px}
.sgsv-lien{border:0;background:none;font:inherit;font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;padding:0}
.sgsv-lien:hover{text-decoration:underline}
.sgsv-pts{width:100%;border-collapse:collapse;font-size:12.5px}
.sgsv-pts th{text-align:left;font-size:11px;font-weight:700;color:var(--s-gris);padding:6px 8px;border-bottom:2px solid var(--s-noir);white-space:nowrap}
.sgsv-pts td{padding:7px 8px;border-bottom:1px solid var(--s-filet);vertical-align:top}
.sgsv-pts tr.l0 td{background:var(--s-nuit3);font-weight:700;padding-top:6px;padding-bottom:6px}
.sgsv-pts tr.ed{cursor:pointer}.sgsv-pts tr.ed:hover td{background:var(--s-jaune3)}
.sgsv-pts .nn{white-space:nowrap;color:var(--s-nuit);font-weight:700;width:40px}
.sgsv-pts .tt b{display:block;font-weight:700}
.sgsv-pts .tt span{color:var(--s-gris);white-space:pre-wrap}
.sgsv-pts tr.ok .tt b{color:var(--s-gris)}
.sgsv-pts tr.n2 .tt{padding-left:22px}.sgsv-pts tr.n3 .tt{padding-left:22px}
.sgsv-pts .ct,.sgsv-pts .ck{width:26px;text-align:center}
.sgsv-pts .dl,.sgsv-tb .dl{white-space:nowrap;font-variant-numeric:tabular-nums}
.sgsv-cat{display:inline-grid;place-items:center;width:20px;height:20px;font-size:10.5px;font-weight:700;border:1.5px solid var(--s-nuit);color:var(--s-nuit);box-sizing:border-box}
.sgsv-cat.c1{border-color:#b9b9b6;color:var(--s-gris)}.sgsv-cat.c2{background:var(--s-nuit);color:#fff}.sgsv-cat.c4{background:var(--s-jaune);border-color:var(--s-noir);color:var(--s-noir)}
.sgsv-ret{color:var(--s-rouge);font-weight:700}
.sgsv-ck{display:inline-block;width:14px;height:14px;padding:0;border:1.5px solid var(--s-noir);background:#fff;box-sizing:border-box;vertical-align:-2px;position:relative;cursor:pointer}
span.sgsv-ck{cursor:default}
.sgsv-ck.on{background:var(--s-nuit);border-color:var(--s-nuit)}
.sgsv-ck.on:after{content:'✓';position:absolute;inset:-3px 0 0;text-align:center;color:#fff;font-size:11px;font-weight:700}
.sgsv-ps{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:0 24px}
.sgsv-p{display:flex;align-items:center;gap:10px;padding:7px 0;border:0;border-bottom:1px solid var(--s-filet);background:none;width:100%;font:inherit;font-size:12.5px;text-align:left;color:inherit;min-width:0}
button.sgsv-p{cursor:pointer}button.sgsv-p:hover{background:var(--s-jaune3)}
.sgsv-ini{flex:none;display:inline-grid;place-items:center;min-width:32px;height:22px;padding:0 4px;box-sizing:border-box;background:var(--s-nuit);color:#fff;font-size:10px;font-weight:700}
.sgsv-p.abs .sgsv-ini{background:#fff;color:var(--s-gris);box-shadow:inset 0 0 0 1.5px #b9b9b6}
.sgsv-p .m{min-width:0;flex:1}
.sgsv-p .m b,.sgsv-p .m span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgsv-p .m span{font-size:11px;color:var(--s-gris)}
.sgsv-p .e{flex:none;font-size:11px;color:var(--s-gris)}
.sgsv-tb{width:100%;border-collapse:collapse;font-size:12.5px;font-variant-numeric:tabular-nums}
.sgsv-tb th{text-align:left;font-size:11px;font-weight:700;color:var(--s-gris);padding:8px;border-bottom:2px solid var(--s-noir);white-space:nowrap}
.sgsv-tb td{padding:6px 8px;height:24px;border-bottom:1px solid var(--s-filet)}
.sgsv-tb td.nw{white-space:nowrap}
.sgsv-tg td{vertical-align:top}
.sgsv-tag{display:inline-block;margin-left:8px;font-size:11px;font-weight:400;color:var(--s-gris);white-space:nowrap}
.sgsv-tag.ret{color:var(--s-rouge)}
.sgsv-sous{display:block;font-size:12px;color:var(--s-gris);margin-top:1px}
.sgsv-tb tr[data-a]{cursor:pointer}.sgsv-tb tr[data-a]:hover td{background:var(--s-jaune3)}
.sgsv-tb td.r,.sgsv-tb th.r{text-align:right}.sgsv-tb td.c,.sgsv-tb th.c{text-align:center}
.sgsv-tb tr.tot td{font-weight:700;border-top:2px solid var(--s-noir);border-bottom:0}
.sgsv-tb .gr{color:var(--s-gris)}
.sgsv-et{font-size:11px;font-weight:700}
.sgsv-et.prevue{color:var(--s-nuit)}.sgsv-et.brouillon{color:var(--s-orange)}.sgsv-et.diffuse{color:var(--s-gris);font-weight:400}
.sgsv-leg{margin:8px 0 0;font-size:11.5px;color:var(--s-gris);display:flex;gap:4px 16px;flex-wrap:wrap;align-items:center}
.sgsv-leg .sgsv-cat{transform:scale(.85);margin-right:3px}
.sgsv-vide{padding:22px 0 8px;font-size:13px;line-height:1.55;max-width:640px}
.sgsv-vide .acts{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}
.sgsv-rien{font-size:12.5px;color:var(--s-gris);padding:8px 0 14px}
.sgsv-texte{font-size:14px;line-height:1.6;white-space:pre-wrap;max-width:78ch;overflow-wrap:anywhere;padding:4px 0 8px}
.sgsv-fiche{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px 24px;font-size:13px;padding:12px 0 18px;margin-top:0}
.sgsv-fiche div b{display:block;font-size:11px;font-weight:700;color:var(--s-gris);margin-bottom:2px}
.sgsv-note{padding:9px 0;border-bottom:1px solid var(--s-filet);font-size:12.5px}
.sgsv-note .q{font-size:11px;color:var(--s-gris);margin-bottom:2px}
.sgsv-note b{font-weight:700}.sgsv-note p{margin:2px 0 0;white-space:pre-wrap}
.sgsv-mini{border:0;background:none;font:inherit;font-size:15px;line-height:1;font-weight:700;color:var(--s-nuit);cursor:pointer;padding:0 3px}
.sgsv-mini:hover{color:var(--s-noir)}
.sgd.sgsv-b{padding-bottom:14px}
.sgsv-b .sgd-ct .dr{display:flex;align-items:center;gap:8px}
.sgsv-b .sgsv-q{padding:8px 12px;border-bottom:1px solid var(--s-filet)}
.sgsv-b .sgsv-q input{width:100%;box-sizing:border-box}
.sgsv-b .sgd-gt{display:flex;justify-content:space-between;gap:8px;align-items:baseline;width:100%;box-sizing:border-box;border-left:0;border-right:0;border-top:0;background:#fff;font-family:inherit;text-align:left;cursor:pointer}
.sgsv-b .sgd-gt:hover{color:var(--s-noir)}
.sgsv-b .sgd-gt.sel{color:var(--s-noir)}
.sgsv-b .sgd-gt .t{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sgsv-b .sgd-gt .n{flex:none}
.sgsv-b .sgd-gt.fixe{cursor:default}
.sgsv-b .sgd-it .m{flex:1;min-width:0}
.sgsv-b .sgd-it .m b{display:block;font-size:12.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgsv-b .sgd-it .m span{display:block;font-size:11px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgsv-b .sgd-it .m span.sgsv-ret{color:var(--s-rouge)}
.sgsv-b .sgd-m{overflow-y:auto;display:block}
.sgsv-dlg{display:grid;grid-template-columns:1fr 1fr;gap:12px 14px;min-width:min(520px,80vw)}
.sgsv-dlg label{display:flex;flex-direction:column;gap:4px;font-size:11px;font-weight:700;color:var(--s-gris)}
.sgsv-dlg label.w{grid-column:1/-1}
.sgsv-dlg input,.sgsv-dlg select,.sgsv-dlg textarea{height:34px;border:1.5px solid var(--s-noir);border-radius:0;background:#fff;padding:0 8px;font:inherit;font-size:13px;color:var(--s-noir);box-sizing:border-box;width:100%}
.sgsv-dlg textarea{height:240px;padding:8px;resize:vertical;line-height:1.5}
.sgsv-dlg .q{grid-column:1/-1;font-size:11.5px;color:var(--s-gris)}
.sgsv-dlg .w{grid-column:1/-1}
.sgsv-dlg .seg{display:flex;gap:0}
.sgsv-dlg .seg button{flex:1;height:32px;border:1.5px solid var(--s-noir);background:#fff;font:inherit;font-size:12.5px;cursor:pointer;margin-left:-1.5px}
.sgsv-dlg .seg button:first-child{margin-left:0}
.sgsv-dlg .seg button.on{background:var(--s-nuit);border-color:var(--s-nuit);color:#fff;font-weight:700;position:relative}
.sgsv-dlg label.ck{flex-direction:row;align-items:center;gap:8px;font-size:12.5px;font-weight:400;color:var(--s-noir);cursor:pointer}
.sgsv-dlg label.ck input{width:auto;height:auto}
.sgsv-dlg [hidden]{display:none}
@container sgsv (max-width:760px){.sgsv-kp{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:820px){.sgd.sgsv-b{flex-direction:column;overflow:auto;height:auto}.sgsv-b .sgd-col{flex:none;width:auto;max-height:40vh}.sgsv-b .sgd-m{overflow:visible}.sgsv-fiche{grid-template-columns:1fr 1fr}.sgsv-kp{grid-template-columns:repeat(2,minmax(0,1fr))}}
/* PV MO au style des PV de chantier (15.11.2026) : liste des PV, PV ouvert en deux colonnes (saisie, aperçu PDF) */
.sgpm-fil{margin-top:0}
.sgpm-liste tbody tr{cursor:pointer}
.sgpm-liste td{vertical-align:middle}
.sgpm-liste td.nw,.sgpm-liste th{white-space:nowrap}
.sgpm-liste .sgsv-lien{margin-left:16px}
.sgpm-bdg{display:inline-block;padding:2px 8px;font-size:11px;font-weight:700;border:1px solid transparent;white-space:nowrap}
.sgpm-bdg.brouillon,.sgpm-bdg.prevue{background:var(--s-jaune2);border-color:var(--s-jaune2);color:var(--s-noir)}
.sgpm-bdg.diffuse{color:#4E6B0F;border-color:#4E6B0F}
.sgpm-ed{display:flex;align-items:flex-start;gap:18px;margin-top:16px}
.sgpm-g{flex:1 1 50%;min-width:0}
.sgpm-d{flex:1 1 50%;min-width:380px;position:sticky;top:0;height:calc(100vh - 210px);min-height:420px;display:flex;flex-direction:column;border:1px solid var(--s-filet);box-sizing:border-box}
.sgpm-d .bar{flex:none;background:var(--s-nuit);color:#fff;font-size:12px;font-weight:700;padding:9px 14px}
.sgpm-prev-h{flex:1;min-height:0;display:flex;background:#fff}
.sgpm-top{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.sgpm-top .num{font-size:15px}
.sgpm-top .ph{color:var(--s-gris);font-size:12.5px}
.sgpm-top .fin{flex:1}
.sgpm-card,.sgpm-sec{border-top:2px solid var(--s-noir);margin-top:22px}
.sgpm-card h4,.sgpm-sec .hd{margin:0 0 10px;padding:10px 0 9px;font-size:14px;font-weight:700;border-bottom:1px solid var(--s-filet);display:flex;align-items:baseline;gap:10px}
.sgpm-sec .hd{margin-bottom:0}
.sgpm-card h4 .dr,.sgpm-sec .hd .dr{margin-left:auto;display:flex;gap:14px;font-weight:400;flex:none}
.sgpm-sec .hd .n{min-width:20px;font-variant-numeric:tabular-nums}
.sgpm-sec .hd .t{min-width:0;overflow-wrap:anywhere}
.sgpm-meta{display:flex;flex-wrap:wrap;gap:10px 28px;padding-bottom:4px}
.sgpm-meta div{display:flex;flex-direction:column;gap:3px;font-size:13px;min-width:0;overflow-wrap:anywhere}
.sgpm-meta div span{font-size:11px;font-weight:700;color:var(--s-gris)}
.sgpm-tb,.sgpm-pts{width:100%;border-collapse:collapse;font-size:13px}
.sgpm-tb th{text-align:left;font-size:11.5px;font-weight:700;padding:0 10px 6px 0;border-bottom:1.5px solid var(--s-noir);white-space:nowrap}
.sgpm-tb td,.sgpm-pts td{padding:6px 10px 6px 0;border-bottom:1px solid var(--s-filet);vertical-align:top;overflow-wrap:break-word}
.sgpm-tb td small{display:block;font-size:11.5px;color:var(--s-gris)}
.sgpm-tb .c{text-align:center;padding-right:0}
.sgpm-tb tr.ed,.sgpm-pts tr.ed{cursor:pointer}
.sgpm-tb tr.ed:hover td,.sgpm-pts tr.ed:hover td{background:var(--s-jaune3)}
.sgpm-tb tr.abs td{color:var(--s-gris)}
.sgpm-pts td.nn{width:40px;white-space:nowrap;color:var(--s-gris);font-variant-numeric:tabular-nums}
.sgpm-pts td.tt b{display:block;font-weight:400;white-space:pre-line}
.sgpm-pts td.tt span{display:block;color:var(--s-gris);white-space:pre-line;margin-top:2px}
.sgpm-pts td.tt span.it{font-style:italic}
.sgpm-pts td.ct{width:22px}
.sgpm-pts td.rs{width:44px}
.sgpm-pts td.dl{width:72px;white-space:nowrap}
.sgpm-pts td.ck{width:18px;padding-right:0}
.sgpm-pts tr.ok td.tt b{color:var(--s-gris)}
.sgpm-plus{margin-top:18px}
.sgpm-leg{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;margin-top:16px;font-size:11.5px;color:var(--s-gris)}
.sgpm-leg>span{display:inline-flex;align-items:center;gap:6px}
@container sgsv (max-width:900px){.sgpm-ed{flex-direction:column;align-items:stretch}.sgpm-d{position:static;height:72vh;min-width:0;flex:none}}
`;
const css=()=>{ if(!document.getElementById('sgsv-css')){ const s=document.createElement('style'); s.id='sgsv-css'; s.textContent=CSS; document.head.appendChild(s); } };

/* ── outils communs ── */
const E=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const IC=n=>{ try{ return nxSvg(n)||''; }catch(_){ return ''; } };
const dmy=d=>d?dfrT(d):'';
const inis=n=>String(n||'').trim().split(/\s+/).map(w=>w[0]||'').join('').slice(0,3).toUpperCase();
const peut=p=>{ try{ return !!sgProjetModifiable(p); }catch(_){ return false; } };
const moT=p=>typeof projMO==='function'?projMO(p):'';
const tete=(g,lb,t,meta,act)=>'<div class="sgfh-tete"><div class="sgfh-id"><div class="sgfh-ini">'+E(g)+'</div><div class="sgfh-nm"><div class="lb">'+E(lb)+'</div><h2>'+E(t)+'</h2>'+(meta?'<div class="sgfh-meta">'+E(meta)+'</div>':'')+'</div></div><div class="sgsv-hact">'+(act||'')+'</div></div>';
const kpi=(l,v,s,c,ti)=>'<div class="nx-kpi"'+(ti?' title="'+E(ti)+'"':'')+'><div class="l">'+E(l)+'</div><div class="v'+(/^\d\d\.\d\d\.\d{4}/.test(v)?' dt':'')+(c?' '+c:'')+'">'+v+'</div>'+(s?'<div class="s">'+s+'</div>':'')+'</div>';
const btn=(a,t,ic,pri,ti,x)=>'<button class="nx-btn'+(pri?' pri':'')+'" data-a="'+a+'"'+(ti?' title="'+E(ti)+'"':'')+(x||'')+'>'+(ic?IC(ic):'')+E(t)+'</button>';
const lien=(a,t,ti)=>'<button class="sgsv-lien" data-a="'+a+'"'+(ti?' title="'+E(ti)+'"':'')+'>'+E(t)+'</button>';
const menuSous=(el,items)=>{ const r=el.getBoundingClientRect(); sgMenuAt(r.left,r.bottom+2,items); };
const pl=(n,s,p)=>n+' '+(n>1?(p||s+'s'):s);

/* une instance par écran ouvert : dessin, défilement, focus de la recherche, clics délégués */
const ETAT={}; let ACTIF=null;
function monter(C,p,cle,besoin,M){ css(); const k=cle+':'+p.ID, u=ETAT[k]||(ETAT[k]={sL:0,sM:0});
  const box=document.createElement('div'); box.className='sgsv-box'; box.innerHTML='<div class="sgsv-charge">Chargement…</div>'; C.append(box);
  const I={box,u,p,besoin,dessiner(){ if(!box.isConnected) return;
    I.p=DS.get('project',p.ID)||p; u.peut=peut(I.p);
    try{ box.innerHTML=M.rendre(I); }catch(e){ console.error(e); box.innerHTML='<p class="sgsv-err">Erreur — '+E(e&&e.message||e)+'</p>'; return; }
    const l=box.querySelector('.sgd-l'), m=box.querySelector('.sgd-m,.sgsv'), q=box.querySelector('input[data-q]');
    if(l){ l.scrollTop=u.sL; l.addEventListener('scroll',()=>{ u.sL=l.scrollTop; },{passive:true}); }
    if(m){ m.scrollTop=u.sM; m.addEventListener('scroll',()=>{ u.sM=m.scrollTop; },{passive:true}); }
    if(q){ q.addEventListener('focus',()=>{ u.qF=true; }); q.addEventListener('blur',()=>setTimeout(()=>{ if(q.isConnected) u.qF=false; },0));
      q.addEventListener('input',()=>{ u.q=q.value; u.qC=q.selectionStart; u.qF=true; u.sL=0; I.dessiner(); });
      if(u.qF){ q.focus(); const c=u.qC??q.value.length; q.setSelectionRange(c,c); } }
    if(u.focL){ const f=box.querySelector(u.focL); u.focL=null; if(f) f.focus({preventScroll:true}); }
    if(M.apres) M.apres(I); }};
  box.onclick=e=>{ const t=e.target.closest('[data-a]'); if(t&&box.contains(t)) M.action(I,t.dataset.a,t,e); };
  box.oncontextmenu=e=>{ if(e.altKey||!M.ctx) return; const t=e.target.closest('[data-a]'); if(t&&box.contains(t)&&M.ctx(I,t,e)) e.preventDefault(); };
  box.onkeydown=e=>{ if(e.key!=='ArrowDown'&&e.key!=='ArrowUp') return; const a=document.activeElement, l=box.querySelector('.sgd-l'); if(!l||!a||!l.contains(a)||!a.matches('.sgd-it')) return;
    const L=[...l.querySelectorAll('.sgd-it')], n=L[L.indexOf(a)+(e.key==='ArrowDown'?1:-1)]; if(n){ e.preventDefault(); n.click(); } };
  ACTIF=I; Promise.resolve(DS.need?DS.need(besoin):0).catch(()=>0).then(()=>I.dessiner()); }
DS.on(ts=>{ const I=ACTIF; if(I&&I.box.isConnected&&hit(ts,...I.besoin)) setTimeout(()=>{ if(I.box.isConnected) I.dessiner(); },0); });

/* ── SÉANCES ── */
const ETATS_PV={prevue:'Prévue',brouillon:'Brouillon',diffuse:'Diffusé'};
const etatPV=m=>+m.ISDRAFT?(m.MEETINGDATE&&m.MEETINGDATE>today()?'prevue':'brouillon'):'diffuse';
const cat=x=>+x.ITEMCATEGORYCODE||0;
const aSuivre=x=>cat(x)===3||cat(x)===4||!!x.DEADLINE;
const ouvert=x=>!+x.ISDONE&&aSuivre(x), retard=x=>ouvert(x)&&!!x.DEADLINE&&x.DEADLINE<today();
const RX_MO=/ma[iî]tre\s+d|\bPV\s*MO\b|\bMO\b/i, estMO=s=>RX_MO.test(mtTypeName(s.PROJECTMEETINGTYPE_ID)||'');
const seriesDe=(p,mo)=>DS.by('meetingsequence','PROJECT_ID',p.ID).filter(s=>mo?estMO(s):!estMO(s)&&(!MT.type||s.PROJECTMEETINGTYPE_ID===MT.type)).sort((a,b)=>(+a.ISCLOSED||0)-(+b.ISCLOSED||0)||cmp(+a.NUMBER||0,+b.NUMBER||0)||cmp(a.SUBJECT,b.SUBJECT));
/* série et procès-verbal en cours : ceux que le moteur a choisis, sinon le dernier procès-verbal tenu d'une série ouverte */
function choixPV(p,L){ let s=DS.get('meetingsequence',MT.seq.sel); if(!s||!L.some(x=>x.ID===s.ID)) s=L.find(x=>!+x.ISCLOSED&&mtMeetings(x).length)||L.find(x=>mtMeetings(x).length)||L[0]||null;
  MT.seq.sel=s?String(s.ID):null; const ms=s?mtMeetings(s):[]; let m=DS.get('meeting',MT.mtg.sel);
  if(!m||!s||String(m.MEETINGSEQUENCE_ID)!==String(s.ID)){ const aj=today(), tenus=ms.filter(x=>!x.MEETINGDATE||x.MEETINGDATE<=aj); m=tenus[tenus.length-1]||ms[0]||null; }
  MT.mtg.sel=m?String(m.ID):null; return {s,m}; }
/* points ouverts de la série : la dernière occurrence d'un point fait foi ; depuis = le procès-verbal le plus ancien qui le contient */
function ouvertsSerie(s){ const V=new Map(), cle=x=>String(x.TITLE||x.TEXT||'').trim().toLowerCase();
  mtMeetings(s).slice().reverse().forEach(m=>mtItems(m).forEach(x=>{ const k=cle(x); if(!k) return; const o=V.get(k); if(o) o.de=m; else V.set(k,{x,m,de:m}); }));
  return [...V.values()].filter(o=>ouvert(o.x)).sort((a,b)=>cmp(a.x.DEADLINE||'9',b.x.DEADLINE||'9')); }
const respI=x=>x.USERNAME||'';
const colSeances=(I,L,sel,m,o)=>{ const u=I.u, ouv=u.ouv||(u.ouv={}), ty=!o&&MT.type?mtTypeName(MT.type):'';
  return '<div class="sgd-col"><div class="sgd-ct"><b>'+(o?o.t:'Séances')+'</b><span class="dr"><span>'+(o?E(o.n):(ty?E(ty)+' · ':'')+pl(L.length,'série'))+'</span>'
      +(u.peut?'<button class="sgsv-mini" data-a="'+(o?o.plus:'nserie')+'" title="'+(o?E(o.plusT):'Nouvelle série de séances')+'" aria-label="'+(o?E(o.plusT):'Nouvelle série de séances')+'">+</button>':'')+(o?'':'<button class="sgsv-mini" data-a="colmenu" title="Filtre par genre, configuration" aria-label="Filtre par genre, configuration">⋯</button>')+'</span></div><div class="sgd-l">'
    +L.map(s=>{ const ms=mtMeetings(s).slice().reverse(), on=sel&&s.ID===sel.ID, de=ouv[s.ID]??(on&&!+s.ISCLOSED);
      return '<button class="sgd-gt'+(on?' sel':'')+'" data-a="serie" data-s="'+nxE(s.ID)+'" title="'+E([s.NUMBER,s.SUBJECT,mtTypeName(s.PROJECTMEETINGTYPE_ID)].filter(Boolean).join(' · '))+'"><span class="t">'+(de?'▾ ':'▸ ')+E((o&&s.NUMBER?s.NUMBER+' ':'')+(s.SUBJECT||mtSeqLabel(s)||'(sans sujet)'))+'</span><span class="n">'+ms.length+(+s.ISCLOSED?' · terminée':'')+'</span></button>'
        +(de?ms.map(x=>{ const nO=mtItems(x).filter(o?y=>cat(y)===4&&!+y.ISDONE:ouvert).length; return '<button class="sgd-it'+(m&&x.ID===m.ID?' on':'')+'" data-a="pv" data-m="'+nxE(x.ID)+'"><span class="sgsv-ini">'+E(x.MEETINGNUMBER||'—')+'</span><span class="m"><b>'+E(dmy(x.MEETINGDATE)||'Sans date')+'</b><span>'+ETATS_PV[etatPV(x)]+(nO?' · '+pl(nO,o?'ouverte':'ouvert'):'')+'</span></span></button>'; }).join(''):''); }).join('')+'</div></div>'; };
const tabPoints=(I,m)=>{ const L=mtItems(m), ed=I.u.peut; if(!L.length) return '<p class="sgsv-rien">Aucun point à l’ordre du jour.</p>';
  return '<table class="sgsv-pts"><thead><tr><th>N°</th><th></th><th>Point</th><th>Resp.</th><th>Délai</th><th title="Réglé"></th></tr></thead><tbody>'+L.map(x=>{ const lv=+x.STRUCTURINGLEVEL||0, c=cat(x), n=x.NUMBER||'', a=ed?' data-a="pt" data-p="'+nxE(x.ID)+'"':'';
      if(lv===0&&!c&&!x.TEXT&&!x.DEADLINE&&!x.USERNAME) return '<tr class="l0'+(ed?' ed':'')+'"'+a+'><td class="nn">'+E(n)+'</td><td colspan="5">'+E(x.TITLE||'')+'</td></tr>';
      const ck=aSuivre(x)||+x.ISDONE?(ed?'<button class="sgsv-ck'+(+x.ISDONE?' on':'')+'" data-a="regle" data-p="'+nxE(x.ID)+'" title="Réglé" aria-label="Réglé" aria-pressed="'+!!+x.ISDONE+'"></button>':'<span class="sgsv-ck'+(+x.ISDONE?' on':'')+'" title="Réglé"></span>'):'';
      return '<tr class="n'+lv+(+x.ISDONE?' ok':'')+(ed?' ed':'')+'"'+a+'><td class="nn">'+E(n)+'</td><td class="ct">'+(c?'<span class="sgsv-cat c'+c+'" title="'+E(mtCatName(c))+'">'+E(mtCatSym(c))+'</span>':'')+'</td>'
        +'<td class="tt">'+(x.TITLE?'<b>'+E(x.TITLE)+'</b>':'')+(x.TEXT?'<span>'+E(x.TEXT)+'</span>':'')+'</td><td>'+(x.USERNAME?'<span class="sgsv-ini" title="'+E(x.USERNAME)+'">'+E(String(x.USERNAME).slice(0,4))+'</span>':'')+'</td>'
        +'<td class="dl'+(retard(x)?' sgsv-ret':'')+'">'+E(dmy(x.DEADLINE))+'</td><td class="ck">'+ck+'</td></tr>'; }).join('')+'</tbody></table>'
    +'<div class="sgsv-leg">'+MT_CAT.filter(c=>c[2]).map(c=>'<span><span class="sgsv-cat c'+c[0]+'">'+E(c[2])+'</span>'+E(c[1])+'</span>').join('')+(ed?'<span>Un clic sur un point pour le modifier ; carré = réglé.</span>':'')+'</div>'; };
const blocParts=(I,m)=>{ const P=mtParts(m); if(!P.length) return '<p class="sgsv-rien">Aucun participant.</p>';
  return '<div class="sgsv-ps">'+P.map(x=>{ const c=mtPartContact(x), n=mtPartName(x), ab=!+x.ISPRESENT, e=+x.ISLEADER?'animation':+x.ISRECORDINGSECRETARY?'auteur':ab?(x.ATTENDANCENOTE||''):'', t=I.u.peut?'button':'div';
      return '<'+t+' class="sgsv-p'+(ab?' abs':'')+'"'+(I.u.peut?' type="button" data-a="part" data-p="'+nxE(x.ID)+'"':'')+'><span class="sgsv-ini">'+E(x.INITIALS||inis(n))+'</span><span class="m"><b>'+E(n)+'</b><span>'+E([x.PROJECTROLE,mtCompany(c)].filter(Boolean).join(' · '))+'</span></span><span class="e">'+E(e.toLowerCase())+'</span></'+t+'>'; }).join('')+'</div>'; };
const vueOuverts=(I,s,T)=>{ if(!T.length) return '<p class="sgsv-rien">Aucun point ouvert dans cette série.</p>';
  return '<table class="sgsv-tb"><thead><tr><th>Délai</th><th>Resp.</th><th>Point</th><th>Catégorie</th><th>Dernier procès-verbal</th><th>Depuis</th><th class="c">Réglé</th></tr></thead><tbody>'+T.map(o=>{ const x=o.x, c=cat(x);
      return '<tr><td class="dl'+(retard(x)?' sgsv-ret':'')+'">'+E(dmy(x.DEADLINE)||'—')+'</td><td>'+(x.USERNAME?'<span class="sgsv-ini">'+E(String(x.USERNAME).slice(0,4))+'</span>':'')+'</td><td>'+E(x.TITLE||x.TEXT||'')+'</td><td class="nw">'+E(c?mtCatName(c):'—')+'</td>'
        +'<td class="nw"><button class="sgsv-lien" data-a="pv" data-m="'+nxE(o.m.ID)+'">n° '+E(o.m.MEETINGNUMBER||'—')+'</button></td><td class="nw">n° '+E(o.de.MEETINGNUMBER||'—')+'</td><td class="c">'+(I.u.peut?'<button class="sgsv-ck" data-a="regle" data-p="'+nxE(x.ID)+'" title="Réglé" aria-label="Réglé"></button>':'')+'</td></tr>'; }).join('')+'</tbody></table>'; };
const vuePresences=(s)=>{ const L=mtMeetings(s).filter(x=>etatPV(x)!=='prevue').slice(-8).reverse(), V=new Map(); L.forEach(m=>mtParts(m).forEach(x=>{ if(!V.has(x.CONTACT_ID)) V.set(x.CONTACT_ID,x); }));
  if(!V.size) return '<p class="sgsv-rien">Aucune présence à afficher.</p>';
  return '<table class="sgsv-tb"><thead><tr><th>Participant</th>'+L.map(m=>'<th class="c" title="'+E(dmy(m.MEETINGDATE))+'">n° '+E(m.MEETINGNUMBER||'—')+'</th>').join('')+'<th class="r">Présence</th></tr></thead><tbody>'
    +[...V.values()].sort((a,b)=>cmp(mtPartName(a),mtPartName(b))).map(x=>{ let conv=0, pres=0; const cs=L.map(m=>{ const y=mtParts(m).find(z=>z.CONTACT_ID===x.CONTACT_ID); if(!y) return '<td class="c gr">—</td>'; conv++; if(+y.ISPRESENT){ pres++; return '<td class="c">✓</td>'; } return '<td class="c gr" title="'+E(y.ATTENDANCENOTE||'Absent')+'">abs.</td>'; }).join('');
      return '<tr><td class="nw"><span class="sgsv-ini" style="margin-right:10px">'+E(x.INITIALS||inis(mtPartName(x)))+'</span>'+E(mtPartName(x))+'</td>'+cs+'<td class="r">'+(conv?Math.round(pres/conv*100)+' %':'—')+'</td></tr>'; }).join('')+'</tbody></table>'; };
const SEANCES={
  rendre(I){ const p=I.p, u=I.u, L=seriesDe(p);
    if(!L.length) return '<div class="sgsv">'+tete(p.NUMBER||'','Séances',p.TITLE||'',moT(p)?'Maître de l’ouvrage : '+moT(p):'','')+'<div class="sgsv-vide"><b>'+(MT.type?'Aucune série de ce genre.':'Aucune séance pour ce projet.')+'</b><br>Une série regroupe les séances d’un même genre (chantier, maître de l’ouvrage, mandataires…), chacune avec ses participants, ses points et son procès-verbal.'
      +'<div class="acts">'+(MT.type?btn('tous','Afficher tous les genres'):'')+(u.peut?btn('nserie','Créer une série de séances','plus',1)+btn('types','Configurer les séances'):'')+'</div></div></div>';
    const {s,m}=choixPV(p,L), T=s?ouvertsSerie(s):[], col=colSeances(I,L,s,m);
    if(!m) return '<div class="sgd sgsv-b">'+col+'<div class="sgd-m">'+tete(s.NUMBER||'—',mtTypeName(s.PROJECTMEETINGTYPE_ID)||'Série de séances',s.SUBJECT||'(sans sujet)','Aucun procès-verbal',(u.peut?btn('npv','Ajouter un procès-verbal','plus',1):''))+(s.NOTE?'<div class="sgsv-texte" style="padding-top:14px">'+E(s.NOTE)+'</div>':'')+'</div></div>';
    const e=etatPV(m), P=mtParts(m), It=mtItems(m), pres=P.filter(x=>+x.ISPRESENT).length, o=It.filter(ouvert), rt=o.filter(retard).length, nP=It.filter(x=>(+x.STRUCTURINGLEVEL||0)>0||cat(x)).length, an=mtLeader(m);
    const ong=u.onglet||'pv', heure=m.TIMEFROM?mtTime(m.TIMEFROM)+(m.TIMETO?' – '+mtTime(m.TIMETO):''):'';
    const meta=[[dmy(m.MEETINGDATE),heure].filter(Boolean).join(', '),m.LOCATION,an?'animation '+an:'',m.GOAL].filter(Boolean).join(' · ');
    const act=(e==='prevue'?btn('convoc','Convocation','print',1)+btn('imppv','Procès-verbal','print'):btn('imppv','Procès-verbal','print',1)+btn('convoc','Convocation','print'))+(u.peut?btn('modpv','Modifier','edit'):'')+'<button class="nx-btn" data-a="pvmenu" title="Autres actions" aria-label="Autres actions">⋯</button>';
    const corps=ong==='ouverts'?'<section class="sgsv-sec"><h3>Points ouverts de la série<span>'+pl(T.length,'point')+', '+T.filter(x=>retard(x.x)).length+' en retard</span></h3>'+vueOuverts(I,s,T)+'</section>'
      :ong==='pres'?'<section class="sgsv-sec"><h3>Présences<span>8 dernières séances</span></h3>'+vuePresences(s)+'</section>'
      :'<section class="sgsv-sec" style="margin-bottom:18px"><h3>Participants<span class="dr">'+(u.peut?lien('parts','Modifier','Ajouter, retirer ou modifier les participants'):'')+lien('partsmenu','Fonctions ▾','Présences, distribution, courriels, invitation')+'</span></h3>'+blocParts(I,m)+'</section>'
        +'<section class="sgsv-sec fl"><h3>Points de l’ordre du jour'+(u.peut?'<span class="dr">'+lien('pts','Modifier tous les points')+'</span>':'')+'</h3>'+tabPoints(I,m)+'</section>'+(m.NOTE?'<section class="sgsv-sec fl"><h3>Notes</h3><div class="sgsv-texte">'+E(m.NOTE)+'</div></section>':'');
    return '<div class="sgd sgsv-b">'+col+'<div class="sgd-m">'+tete(m.MEETINGNUMBER||'—',(s.SUBJECT||mtTypeName(s.PROJECTMEETINGTYPE_ID)||'Séance')+' · '+ETATS_PV[e],m.SUBJECT||s.SUBJECT||'Séance',meta,act)
      +'<div class="nx-kpis sgsv-kp">'+kpi('Participants',pres+'<small>/'+P.length+'</small>','présents')+kpi('Points',String(nP),'à l’ordre du jour')+kpi('Décisions',String(It.filter(x=>cat(x)===2).length),'')+kpi('Ouverts',String(o.length),'tâches et points à suivre','','Tâches, points ouverts et points avec un délai, non réglés')+kpi('En retard',String(rt),rt?'délai dépassé':'aucun',rt?'ret':'')+'</div>'
      +'<div class="sgsv-fil">'+[['pv','Procès-verbal'],['ouverts','Points ouverts de la série'],['pres','Présences']].map(([k,t])=>'<button data-a="ong" data-o="'+nxE(k)+'" class="'+(k===ong?'on':'')+'">'+t+(k==='ouverts'&&T.length?'<small>'+T.length+'</small>':'')+'</button>').join('')
      +'<span class="dr">'+btn('chercher','Rechercher dans les points','','', 'Rechercher dans tous les points de la série')+(u.peut?btn('npv','Nouveau procès-verbal','plus'):'')+'</span></div>'+corps+'</div></div>'; },
  action(I,a,t){ const p=I.p, u=I.u, s=DS.get('meetingsequence',MT.seq.sel), m=DS.get('meeting',MT.mtg.sel), r=()=>I.dessiner(), it=()=>DS.get('meetingitem',t.dataset.p);
    if(a==='serie'){ const id=t.dataset.s, ouv=u.ouv||(u.ouv={}), on=String(MT.seq.sel)===id, sr=DS.get('meetingsequence',id), de=ouv[id]??(on&&!+sr.ISCLOSED);
      if(on) ouv[id]=!de; else { ouv[id]=true; MT.seq.sel=id; MT.mtg.sel=null; u.sM=0; } r(); }
    else if(a==='pv'){ const x=DS.get('meeting',t.dataset.m); if(!x) return; MT.seq.sel=String(x.MEETINGSEQUENCE_ID); MT.mtg.sel=String(x.ID); u.sM=0; if(t.classList.contains('sgsv-lien')) u.onglet='pv'; u.focL='.sgd-it.on'; r(); }
    else if(a==='ong'){ u.onglet=t.dataset.o; u.sM=0; r(); }
    else if(a==='nserie') mtSeqDialog(p); else if(a==='types') mtTypesDialog(p); else if(a==='tous'){ MT.type=null; r(); }
    else if(a==='npv'){ if(s) mtMeetingDialog(s); }
    else if(a==='modpv'){ if(s&&m) mtMeetingDialog(s,m); } else if(a==='imppv'){ if(m) mtPrint(p,s,m,'minutes'); } else if(a==='convoc'){ if(m) mtPrint(p,s,m,'agenda'); }
    else if(a==='parts'){ if(m) mtPartsDialog(m); } else if(a==='pts'){ if(m) mtItemsDialog(m); } else if(a==='chercher'){ if(s) mtSearch(s); }
    else if(a==='part'){ const x=DS.get('meetingparticipant',t.dataset.p); if(x) mtPartDialog(x,r); }
    else if(a==='pt'){ const x=it(); if(x&&m) mtItemDialog(DS.get('meeting',x.MEETING_ID)||m,x,r); }
    else if(a==='regle'){ const x=it(); if(x) DS.save('meetingitem',{...x,ISDONE:+x.ISDONE?0:1}).then(r); }
    else if(a==='partsmenu'){ if(m) menuSous(t,mtPartsMenu(m)); }
    else if(a==='pvmenu'){ if(m) menuSous(t,menuPV(u,p,s,m)); }
    else if(a==='colmenu') menuSous(t,[...(u.peut?[{t:'Nouvelle série…',fn:()=>mtSeqDialog(p)},{t:'Configurer les séances…',fn:()=>mtTypesDialog(p)},'-']:[]),{t:'Tous les genres',chk:!MT.type,fn:()=>{ MT.type=null; r(); }},
      ...DS.by('projectmeetingtype','PROJECT_ID',p.ID).sort((x,y)=>cmp(+x.SORTORDER||0,+y.SORTORDER||0)).map(x=>({t:nm(x),chk:MT.type===x.ID,fn:()=>{ MT.type=x.ID; MT.seq.sel=null; r(); }}))]); },
  ctx(I,t,e){ const a=t.dataset.a, p=I.p, u=I.u;
    if(a==='serie'){ const s=DS.get('meetingsequence',t.dataset.s); if(!s) return false; sgMenuAt(e.clientX,e.clientY,menuSerie(u,p,s)); return true; }
    if(a==='pv'){ const m=DS.get('meeting',t.dataset.m), s=m&&DS.get('meetingsequence',m.MEETINGSEQUENCE_ID); if(!m) return false; sgMenuAt(e.clientX,e.clientY,[...(u.peut?[{t:'Modifier le procès-verbal…',fn:()=>mtMeetingDialog(s,m)}]:[]),...menuPV(u,p,s,m)]); return true; }
    return false; } };
const menuPV=(u,p,s,m)=>[...(u.peut?[{t:'Participants…',fn:()=>mtPartsDialog(m)},{t:'Tous les points…',fn:()=>mtItemsDialog(m)},{t:'Dupliquer le procès-verbal…',fn:()=>mtDuplicate(m)},'-']:[]),
  {t:'Procès-verbal',fn:()=>mtPrint(p,s,m,'minutes')},{t:'Convocation',fn:()=>mtPrint(p,s,m,'agenda')},{t:'Envoi courriel',dis:!mtParts(m).length,fn:()=>mtInvite(m)},...(u.peut?['-',{t:'Supprimer le procès-verbal…',danger:true,fn:()=>mtMeetingDelete(m)}]:[])];
const menuSerie=(u,p,s)=>[...(u.peut?[{t:'Nouveau procès-verbal…',fn:()=>mtMeetingDialog(s)},{t:'Modifier la série…',fn:()=>mtSeqDialog(p,s)}]:[]),{t:'Rechercher dans les points…',fn:()=>mtSearch(s)},...(u.peut?['-',{t:'Supprimer la série…',danger:true,fn:()=>mtSeqDelete(s)}]:[])];
mtDomain=function(C,top,pane,p){ monter(C,p,'seances',['meetingsequence','meeting','meetingitem','meetingparticipant','projectmeetingtype'],SEANCES); };

/* ── PV MO : procès-verbaux des séances avec le maître de l'ouvrage, au style des PV de chantier (15.11.2026) ──
   Paulo : « adapter pv mo avec le style de pv de chantier, exemple de pv mo ». Même organisation que l'app des PV de chantier : la liste des PV
   (n°, référence, séance, phase, statut, actions), puis le PV ouvert — séance, participants, rubriques et points à gauche, aperçu « PDF fidèle »
   à droite. Mêmes tables du moteur (meetingsequence par phase, meeting, meetingparticipant, meetingitem) et mêmes fenêtres.
   Rubriques : un titre de niveau 1 sans catégorie (comme dans Séances) ouvre une rubrique ; ses points, de niveau 2, sont numérotés n.m. Les points
   sans rubrique des procès-verbaux d'avant sont rangés par sorte (Questions du maître de l'ouvrage, Décisions, Informations). Un nouveau PV reprend
   les rubriques du précédent, sinon les rubriques types (PM_RUB) ; les questions ouvertes reprises vont dans « Questions en suspens ».
   Document (pmOctets) : sgDsPdf, o.pvmo (contenuPvMo de sg3_docsub.js), d'après l'exemple du bureau — ordre du jour tiré des rubriques,
   participants, rubriques numérotées, points n.m, responsable et délai à droite ; même PDF pour l'aperçu, « PDF » et la convocation. */
const estQ=x=>cat(x)===4, estD=x=>cat(x)===2, cleP=x=>String(x.TITLE||x.TEXT||'').trim().toLowerCase();
const pvsMO=L=>L.flatMap(s=>mtMeetings(s).map(m=>({s,m}))).sort((a,b)=>cmp(a.m.MEETINGDATE,b.m.MEETINGDATE)||cmp(+a.m.MEETINGNUMBER||0,+b.m.MEETINGNUMBER||0));
/* questions ouvertes : la dernière occurrence d'une question fait foi ; depuis = le procès-verbal le plus ancien qui la pose */
function questionsMO(L){ const V=new Map(); pvsMO(L).reverse().forEach(({s,m})=>mtItems(m).filter(estQ).forEach(x=>{ const k=cleP(x); if(!k) return; const o=V.get(k); if(o) o.de=m; else V.set(k,{x,m,s,de:m}); }));
  return [...V.values()].filter(o=>!+o.x.ISDONE).sort((a,b)=>cmp(a.x.DEADLINE||'9',b.x.DEADLINE||'9')); }
const decisionsMO=L=>pvsMO(L).reverse().flatMap(({s,m})=>mtItems(m).filter(estD).map(x=>({x,m,s})));
const retQ=x=>!+x.ISDONE&&!!x.DEADLINE&&x.DEADLINE<today();
const iniR=x=>x.USERNAME?'<span class="sgsv-ini" title="'+E(x.USERNAME)+'">'+E(String(x.USERNAME).slice(0,4))+'</span>':'';
/* rubriques d'un procès-verbal */
const estRub=x=>(+x.STRUCTURINGLEVEL||0)===0&&!cat(x)&&!x.TEXT&&!x.DEADLINE&&!x.USERNAME&&!!String(x.TITLE||'').trim();
const PM_RUB=['Remarques sur le procès-verbal précédent','Convocation à la prochaine séance','Travaux effectués','Documents distribués','Général et administration','Divers','Points bloquants'];
const RX_FIXE=/^(remarques?\b|convocation\b|travaux effectu|documents? (distribu|transmis|remis)|points? bloquants?|questions? en suspens)/i, RX_FIN=/^(divers|points? bloquants?)\b/i, RX_SUSP=/^questions? en suspens/i;
function pmStruct(m){ const S=[], or={4:[],2:[],1:[]}; let cur=null;
  mtItems(m).forEach(x=>{ if(estRub(x)){ cur={x,t:String(x.TITLE).trim(),pts:[]}; S.push(cur); } else if(cur) cur.pts.push({x}); else or[estQ(x)?4:estD(x)?2:1].push({x}); });
  [[4,'Questions du maître de l’ouvrage'],[2,'Décisions'],[1,'Informations']].forEach(([c,t])=>{ if(or[c].length) S.push({x:null,c,t,pts:or[c]}); });
  S.forEach((z,i)=>{ z.n=String(i+1); z.pts.forEach((q,k)=>{ q.n=z.n+'.'+(k+1); }); });
  return S; }
const pm2=m=>String(m.MEETINGNUMBER||'').padStart(2,'0'), pmRef=(p,m)=>(p.NUMBER||'')+'.PVMO.'+pm2(m), pmNum=m=>'PVMO '+pm2(m);
const itemVide=(m,o)=>Object.assign({ID:null,MEETING_ID:m.ID,STRUCTURINGLEVEL:0,TITLE:null,TEXT:null,ITEMCATEGORYCODE:0,ITEMID:null,USERNAME:null,DEADLINE:null,ISDONE:0,ISPAGEBREAKBEFORE:0,PAGEBREAKBEFORECODES:null,NUMBER:null,SORTORDER:0,PROJECTTASK_ID:null},o||{});
/* ops d'une liste de points remise en ordre : tous ceux qui changent, et les nouveaux */
const opsListe=(list,neufs)=>{ const ops=mtRenumber(list); (neufs||[]).forEach(v=>{ if(!ops.some(o=>o.id===v.ID)) ops.push({t:'meetingitem',id:v.ID,val:list.find(y=>y.ID===v.ID)}); }); return ops; };
const SORTES_PT=[[1,'Information','Texte du point','Précisions'],[2,'Décision','Décision','Précisions'],[4,'Question','Question du maître de l’ouvrage','Réponse']];
/* fenêtre d'un point (information, décision ou question) ; rub = rubrique où ranger un nouveau point */
function pmPoint(I,m,x,c0,rub){ const its=mtItems(m), v=x?{...x}:itemVide(m,{STRUCTURINGLEVEL:rub?1:0,ITEMCATEGORYCODE:c0||1,SORTORDER:its.length});
  let c=[4,2].includes(cat(v))?cat(v):1; const k='sgsv-r-'+Math.random().toString(36).slice(2,9), b=document.createElement('div'); b.className='sgsv-dlg';
  const us=[...new Set(mtParts(m).map(y=>y.INITIALS||inis(mtPartName(y))).filter(Boolean))];
  b.innerHTML='<div class="seg w" role="group" aria-label="Sorte">'+SORTES_PT.map(([n,t])=>'<button type="button" data-c="'+n+'">'+t+'</button>').join('')+'</div>'
    +'<label class="w"><span data-l1></span><textarea data-k="t" style="height:96px" maxlength="500">'+E(v.TITLE||'')+'</textarea></label><label class="w"><span data-l2></span><textarea data-k="x" style="height:120px" maxlength="4096">'+E(v.TEXT||'')+'</textarea></label>'
    +'<label>Responsable<input data-k="r" list="'+k+'" maxlength="64" value="'+E(v.USERNAME||'')+'"><datalist id="'+k+'">'+us.map(y=>'<option value="'+E(y)+'">').join('')+'</datalist></label><label>Délai<input type="date" data-k="d" value="'+E(v.DEADLINE||'')+'"></label>'
    +'<label class="ck w" data-q2><input type="checkbox" data-k="f"'+(+v.ISDONE?' checked':'')+'>Répondu, réglé</label><div class="q">Une ligne qui commence par un tiret (« - ») est imprimée en puce.</div>';
  const q=n=>b.querySelector('[data-k="'+n+'"]'), maj=()=>{ const S=SORTES_PT.find(y=>y[0]===c); b.querySelectorAll('[data-c]').forEach(y=>y.classList.toggle('on',+y.dataset.c===c)); b.querySelector('[data-l1]').textContent=S[2]; b.querySelector('[data-l2]').textContent=S[3]; b.querySelector('[data-q2]').hidden=c!==4; };
  b.querySelectorAll('[data-c]').forEach(y=>y.onclick=()=>{ c=+y.dataset.c; maj(); }); maj();
  const bt=[{t:'Annuler'},{t:'OK',pri:true,fn:async()=>{ const t=q('t').value.trim(), tx=q('x').value.trim(); if(!t&&!tx){ toast('Écrivez le texte.',true); q('t').focus(); return false; }
    Object.assign(v,{TITLE:t||null,TEXT:tx||null,ITEMCATEGORYCODE:c,USERNAME:q('r').value.trim()||null,DEADLINE:q('d').value||null,ISDONE:c===4&&q('f').checked?1:0}); const neuf=!x; if(v.ID==null) v.ID=DS.newIds('meetingitem')[0];
    const list=its.filter(y=>y.ID!==v.ID); let at=neuf?list.length:its.findIndex(y=>y.ID===v.ID);
    if(neuf&&rub){ let j=list.findIndex(y=>y.ID===rub.ID)+1; while(j>0&&j<list.length&&!estRub(list[j])) j++; if(j>0) at=j; }   /* à la fin de sa rubrique */
    list.splice(at<0?list.length:at,0,v); await DS.commit(opsListe(list,[v])); }}];
  if(x) bt.unshift({t:'Supprimer',fn:async()=>{ if(!await confirmDlg('Supprimer ce point ?','Supprimer')) return false; await DS.commit([{t:'meetingitem',id:x.ID,val:null},...mtRenumber(its.filter(y=>y.ID!==x.ID))]); }});
  dialog({title:x?'Modifier le point':'Nouveau point',width:'620px',body:b,buttons:bt}); setTimeout(()=>q('t').focus(),0); }
/* fenêtre d'une rubrique : nouvelle (avant « Divers » et « Points bloquants » s'ils ferment le procès-verbal), renommée, supprimée avec ses points */
function pmRubrique(I,m,x){ const its=mtItems(m), b=document.createElement('div'); b.className='sgsv-dlg';
  b.innerHTML='<label class="w">Titre de la rubrique<input data-k="t" maxlength="200" value="'+E(x?x.TITLE||'':'')+'"></label>'; const q=b.querySelector('input'), ids=sgIdsGardes();
  const bt=[{t:'Annuler'},{t:'OK',pri:true,fn:async()=>{ const t=q.value.trim(); if(!t){ toast('Écrivez le titre de la rubrique.',true); q.focus(); return false; }
    if(x){ if(t!==x.TITLE) await DS.save('meetingitem',{...x,TITLE:t}); return; }
    const v=itemVide(m,{ID:ids('meetingitem')[0],TITLE:t}), list=its.slice(), R=list.filter(estRub); let at=list.length;
    for(let i=R.length-1;i>=0&&RX_FIN.test(String(R[i].TITLE||'').trim());i--) at=list.indexOf(R[i]);
    list.splice(at,0,v); await DS.commit(opsListe(list,[v])); }}];
  if(x) bt.unshift({t:'Supprimer',fn:async()=>{ const z=pmStruct(m).find(y=>y.x&&y.x.ID===x.ID), n=z?z.pts.length:0;
    if(!await confirmDlg('Supprimer la rubrique « '+(x.TITLE||'')+' »'+(n?' et ses '+pl(n,'point'):'')+' ?','Supprimer')) return false;
    const ids=new Set([x.ID,...(z?z.pts.map(y=>y.x.ID):[])]); await DS.commit([...[...ids].map(id=>({t:'meetingitem',id,val:null})),...mtRenumber(its.filter(y=>!ids.has(y.ID)))]); }});
  dialog({title:x?'Modifier la rubrique':'Nouvelle rubrique',width:'520px',body:b,buttons:bt}); setTimeout(()=>{ q.focus(); q.select(); },0); }
/* nouvelle séance : genre « PV MO » et série de la phase créés au besoin ; participants, rubriques et questions ouvertes repris du dernier procès-verbal */
function pmNouveau(I){ const p=I.p, L=seriesDe(p,true), T=pvsMO(L), der=T[T.length-1]||null, Qo=questionsMO(L), cur=DS.get('meetingsequence',MT.seq.sel), ph0=cur&&L.some(x=>x.ID===cur.ID)&&+cur.NUMBER||31;
  const rubDer=der?pmStruct(der.m).filter(z=>z.x).map(z=>z.t):[], b=document.createElement('div'); b.className='sgsv-dlg';
  b.innerHTML='<label class="w">Phase<select data-k="ph">'+SG_PH_FICH.map(([n,l])=>'<option value="'+n+'"'+(n===+ph0?' selected':'')+'>'+n+' '+E(l)+'</option>').join('')+'</select></label>'
    +'<label class="w">Titre<input data-k="s" maxlength="128" value="Séance avec le maître de l’ouvrage"></label><label>Date<input type="date" data-k="d" value="'+E(today())+'"></label><label>Lieu<input data-k="l" maxlength="128" value="'+E(der&&der.m.LOCATION||'')+'"></label>'
    +'<label>De<input type="time" data-k="f"></label><label>À<input type="time" data-k="t"></label>'
    +(der?'<label class="ck w"><input type="checkbox" data-k="cp" checked>Reprendre les participants du procès-verbal n° '+E(der.m.MEETINGNUMBER||'')+'</label>':'')
    +(rubDer.length?'<label class="ck w"><input type="checkbox" data-k="cr" checked>Reprendre ses rubriques ('+rubDer.length+')</label>':'<div class="q">Rubriques types : '+E(PM_RUB.join(', '))+'.</div>')
    +(Qo.length?'<label class="ck w"><input type="checkbox" data-k="cq" checked>Reprendre les questions ouvertes ('+Qo.length+')</label>':'');
  const q=n=>b.querySelector('[data-k="'+n+'"]'), ids=sgIdsGardes();   /* second clic après une réponse perdue : les mêmes enregistrements */
  dialog({title:'Nouveau PV MO',width:'560px',body:b,buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:async()=>{ const ph=+q('ph').value, lib=(SG_PH_FICH.find(x=>x[0]===ph)||[])[1]||'', ops=[];
    let s=L.find(x=>+x.NUMBER===ph), ty=DS.by('projectmeetingtype','PROJECT_ID',p.ID).find(x=>RX_MO.test(nm(x)||''));
    if(!ty){ const [id]=ids('projectmeetingtype'); ty={ID:id,PROJECT_ID:p.ID,SORTORDER:DS.by('projectmeetingtype','PROJECT_ID',p.ID).length,NAMEFR:'PV MO'}; ops.push({t:'projectmeetingtype',id,val:ty}); }
    if(!s){ const [id]=ids('meetingsequence'); s={ID:id,PROJECT_ID:p.ID,NUMBER:String(ph),SUBJECT:lib,ISCLOSED:0,NOTE:null,PROJECTMEETINGTYPE_ID:ty.ID,SUBPROJECT_ID:null,TEMPLATEPROPERTIES:null,DOCUMENTLOCK_ID:null}; ops.push({t:'meetingsequence',id,val:s}); }
    const [id]=ids('meeting'), num=T.reduce((n,x)=>Math.max(n,parseInt(x.m.MEETINGNUMBER,10)||0),0)+1, tm=n=>q(n).value?q(n).value+':00':null, mm={ID:id};
    ops.push({t:'meeting',id,val:{ID:id,MEETINGSEQUENCE_ID:s.ID,MEETINGNUMBER:String(num),SUBJECT:q('s').value.trim()||null,GOAL:null,MEETINGDATE:q('d').value||null,TIMEFROM:tm('f'),TIMETO:tm('t'),LOCATION:q('l').value.trim()||null,MINUTESDATE:null,ISDRAFT:1,NOTE:null,ATTACHEMENTFOLDER:null}});
    if(der&&q('cp')&&q('cp').checked){ const P=mtParts(der.m), idP=ids('meetingparticipant',P.length); P.forEach((x,i)=>ops.push({t:'meetingparticipant',id:idP[i],val:{...x,ID:idP[i],MEETING_ID:id}})); }
    /* rubriques, puis les questions ouvertes dans « Questions en suspens » (après les remarques sur le procès-verbal précédent) */
    const rub=(rubDer.length&&q('cr')&&q('cr').checked?rubDer:PM_RUB).slice(), list=rub.map(t=>itemVide(mm,{TITLE:t}));
    if(Qo.length&&q('cq')&&q('cq').checked){ let at=list.findIndex(y=>RX_SUSP.test(y.TITLE));
      if(at<0){ at=list.findIndex(y=>/^remarques?\b/i.test(y.TITLE))+1; list.splice(at,0,itemVide(mm,{TITLE:'Questions en suspens'})); }
      list.splice(at+1,0,...Qo.map(o=>({...o.x,ID:null,MEETING_ID:id,PROJECTTASK_ID:null,STRUCTURINGLEVEL:1,NUMBER:null}))); }
    const idL=ids('meetingitem',list.length); list.forEach((y,i)=>{ y.ID=idL[i]; });
    ops.push(...opsListe(list,list)); await DS.commit(ops); MT.seq.sel=String(s.ID); MT.mtg.sel=String(id); I.u.vue='pv'; I.u.sM=0; }}]}); }
/* données du document, d'après l'exemple du bureau */
const PM_MOIS=['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'];
const pmDate=(iso,court)=>{ const a=/^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso||'')); return !a?'':court?a[3]+'.'+a[2]+'.'+a[1].slice(2):(+a[3]===1?'1er':String(+a[3]))+' '+PM_MOIS[+a[2]-1]+' '+a[1]; };
const pmHeure=t=>{ const a=/^(\d{1,2}):(\d{2})/.exec(String(t||'')); return a?(+a[1])+'h'+a[2]:''; };
function pmDonnees(I,s,m,conv){ const p=I.p, S=pmStruct(m), tx=x=>[x.TITLE,x.TEXT].map(v=>String(v||'').trim()).filter(Boolean).join('\n'), dr=x=>[x.USERNAME,pmDate(x.DEADLINE,true)].filter(Boolean).join(' · ');
  const rows=mtParts(m).map(x=>{ const c=mtPartContact(x), o=c&&DS.get('contactowner',c.CONTACTOWNER_ID), pers=!!(o&&o.TYPECODE===1), abs=!conv&&!+x.ISPRESENT, f=String(x.PROJECTROLE||'').trim();
    return [mtCompany(c)||'',pers?(o.NAME1||''):contactName(c),pers?(o.NAME2||''):'',x.INITIALS||inis(mtPartName(x)),[f,abs?'('+(String(x.ATTENDANCENOTE||'').trim().toLowerCase()||'absent')+')':''].filter(Boolean).join(' '),(c&&c.EMAIL1)||'']; });
  const secs=[], th=S.filter(z=>!RX_FIXE.test(z.t));
  if(conv){ if(S.length) secs.push({n:'0',t:'ORDRE DU JOUR',pts:S.map(z=>({n:'0.'+z.n,x:z.t}))});
    const Q=S.flatMap(z=>z.pts).filter(y=>estQ(y.x)&&!+y.x.ISDONE); if(Q.length) secs.push({n:'1',t:'Questions en suspens',pts:Q.map((y,i)=>({n:'1.'+(i+1),x:tx(y.x),r:dr(y.x)}))}); }
  else { if(th.length) secs.push({n:'0',t:'ORDRE DU JOUR',pts:th.map(z=>({n:'0.'+z.n,x:z.t}))});
    S.forEach(z=>secs.push({n:z.n,t:z.t,pts:z.pts.map(y=>({n:y.n,x:tx(y.x),r:dr(y.x)}))})); }
  const heure=[pmHeure(m.TIMEFROM),pmHeure(m.TIMETO)].filter(Boolean).join(' - ');
  return {entete:conv?'Convocation':'Procès-verbal',projet:p.TITLE||'',ref:pmRef(p,m),date:'Cully – '+pmDate(m.MINUTESDATE||today()),
    titre:[(conv?'Convocation à la séance':'Procès-verbal de la séance')+' maître de l’ouvrage',m.MEETINGDATE?'du '+pmDate(m.MEETINGDATE):''].filter(Boolean),num:'PVMO - '+pm2(m),
    infoG:[m.MEETINGDATE?'Date : '+pmDate(m.MEETINGDATE,true):''].filter(Boolean),infoD:[m.LOCATION?'Lieu : '+m.LOCATION:'',heure?'Heure : '+heure:''].filter(Boolean),
    participants:{tit:['Entité','Nom','Prénom','Initiales','Fonction','E-mail'],rows},sections:secs}; }
async function pmOctets(I,s,m,conv,d){ if(!window.SGDS||!SGDS.ressources) throw new Error('moteur de PDF indisponible');
  const {w,R,fn}=await SGDS.ressources(), auj=new Date(), opt=w.JSON.parse(JSON.stringify({titre:(conv?'Convocation':'Procès-verbal')+' MO n° '+(m.MEETINGNUMBER||''),type:'PV MO',description:pmRef(I.p,m)+' '+(I.p.TITLE||''),pvmo:d||pmDonnees(I,s,m,conv)}));
  opt.date=new w.Date(auj.getFullYear(),auj.getMonth(),auj.getDate()); opt.journal=new w.Array(); return fn(R,null,opt); }
async function pmPdf(I,s,m,conv){ try{ const oct=await pmOctets(I,s,m,conv); sgVisionneuse(new Blob([oct],{type:'application/pdf'}),pmRef(I.p,m)+(conv?'_convocation':'')+'.pdf'); }
  catch(e){ console.error(e); toast('Le PDF n’a pas pu être créé : '+(e&&e.message||e),true); } }
/* aperçu « PDF fidèle » du PV ouvert : un seul lecteur par page, gardé d'un dessin à l'autre ; le PDF n'est refait que si ses données changent */
function pmApercu(I){ const u=I.u, h=I.box.querySelector('.sgpm-prev-h'); if(!h||typeof sgLecteurPdf!=='function') return;
  if(!u.lect){ u.lect=sgLecteurPdf({}); u.sig=null; }
  if(u.lect.el.parentNode!==h){ h.textContent=''; h.append(u.lect.el); if(u.lectTop) try{ u.lect.vue.scrollTop=u.lectTop; }catch(_){} }
  const s=DS.get('meetingsequence',MT.seq.sel), m=DS.get('meeting',MT.mtg.sel); if(!s||!m) return;
  let d=null, sig=''; try{ d=pmDonnees(I,s,m,false); sig=JSON.stringify(d); }catch(e){ console.error(e); return; }
  if(sig===u.sig) return; u.sig=sig; clearTimeout(u.tp); u.lect.attendre(); const L=u.lect;
  u.tp=setTimeout(async()=>{ try{ const oct=await pmOctets(I,s,m,false,d); if(u.sig!==sig||u.lect!==L) return; await L.charger(new Blob([oct],{type:'application/pdf'})); }catch(e){ console.error(e); if(u.lect===L){ u.sig=null; L.echec(e); } } },200); }
const pmFinApercu=u=>{ clearTimeout(u.tp); if(u.lect){ try{ u.lect.fini(); }catch(_){} u.lect=null; } u.sig=null; u.lectTop=0; };
function pmRegistre(I,T){ const p=I.p, t=E;
  /* registre au graphisme des documents de l'app (15.11.2026, SGDH.ouvrir de sg3_docs_heures.js : page de garde, tableau bleu nuit, fenêtre « Document PDF ») —
     une décision par ligne, son texte sous son titre ; à défaut l'impression d'avant */
  if(window.SGDH&&SGDH.ouvrir){ const cle=d=>{ if(d==null||d==='') return ''; if(typeof d==='number') return new Date(d).toISOString().slice(0,10); return String(d).slice(0,10); }, D=T.map(o=>o.m.MEETINGDATE).filter(Boolean).sort((x,y)=>cle(x)<cle(y)?-1:cle(x)>cle(y)?1:0);
    const per=D.length?(cle(D[0])===cle(D[D.length-1])?dmy(D[0]):'du '+dmy(D[0])+' au '+dmy(D[D.length-1])):'';
    try{ if(SGDH.ouvrir({cle:'Registre des décisions',titre:'Registre des décisions',p,lb:'PV MO · Documents',type:'PV MO',format:'portrait',sous:per,meta:[['Période',per],['Décisions',String(T.length)]],
        cols:[{t:'Date'},{t:'PV'},{t:'Phase'},{t:'Décision'}],
        rows:T.map(o=>({c:[dmy(o.m.MEETINGDATE),'n° '+(o.m.MEETINGNUMBER||''),String(o.s.NUMBER||''),[o.x.TITLE,o.x.TEXT].map(x=>String(x==null?'':x).trim()).filter(Boolean).join('\n')],g:''}))})) return; }catch(e){ console.error(e); } }
  sgImprimer('Registre des décisions — '+(p.NUMBER||'')+' '+(p.TITLE||''),'<table><tr><th>Date</th><th>PV</th><th>Phase</th><th>Décision</th></tr>'+T.map(o=>'<tr><td>'+t(dmy(o.m.MEETINGDATE))+'</td><td>n° '+t(o.m.MEETINGNUMBER||'')+'</td><td>'+t(o.s.NUMBER||'')+'</td><td>'+t(o.x.TITLE||'')+(o.x.TITLE&&o.x.TEXT?'<br>':'')+t(o.x.TEXT||'')+'</td></tr>').join('')+'</table>'); }
const docsMO=p=>{ const pr=sgDosNfc(p,'Projet'); return {fil:d=>!!pr&&d.startsWith(pr+'/')&&/^\/[^/]+\/PV MO(\/|$)/.test(d.slice(pr.length)),dos:()=>ch03aDossier('document',p.ID,'Projet'),vide:'Aucun fichier de PV MO.',ajout:'Ajouter des PV MO',
  phaseDlg:{titre:'Ajouter des PV MO',phases:SG_PH_FICH.map(x=>x[0]),phase:31,rubriques:[['PV MO','PV']],rubrique:'PV MO',sansPhase:'',enquete:false}}; };
const PM_CAT={4:['Q','Question du maître de l’ouvrage'],2:['D','Décision']};
const PVMO={
  rendre(I){ const p=I.p, u=I.u, L=seriesDe(p,true), T=pvsMO(L), Q=questionsMO(L), Dc=decisionsMO(L), ong=u.onglet||'pv';
    if(u.lect&&u.lect.vue) try{ u.lectTop=u.lect.vue.scrollTop; }catch(_){}
    const bandeau=act=>tete(p.NUMBER||'','PV MO',p.TITLE||'',moT(p)?'Maître de l’ouvrage : '+moT(p):'',act||'');
    const mSel=DS.get('meeting',MT.mtg.sel); if(u.vue==='pv'&&!(mSel&&T.some(o=>o.m.ID===mSel.ID))) u.vue='liste';
    if(u.vue!=='pv'){ pmFinApercu(u);
      const fil='<div class="sgsv-fil sgpm-fil">'+[['pv','Procès-verbaux',T.length],['q','Questions ouvertes',Q.length],['d','Décisions',Dc.length],['f','Fichiers']].map(([k,t,n])=>'<button data-a="ong" data-o="'+nxE(k)+'" class="'+(k===ong?'on':'')+'">'+t+(n?'<small>'+n+'</small>':'')+'</button>').join('')+'<span class="dr">'+(ong==='d'&&Dc.length?btn('impreg','Imprimer le registre','print'):'')+'</span></div>';
      const vL=()=>T.length?'<table class="nx-tbl sgpm-liste"><thead><tr><th>N°</th><th>Référence</th><th>Séance</th><th>Phase</th><th>Statut</th><th>Questions</th><th class="sg-notri"></th></tr></thead><tbody>'
          +T.slice().reverse().map(({s,m})=>{ const e=etatPV(m), nq=mtItems(m).filter(x=>estQ(x)&&!+x.ISDONE).length;
            return '<tr data-a="ouvrir" data-m="'+nxE(m.ID)+'"><td class="nw"><b>'+E(pmNum(m))+'</b></td><td class="nw">'+E(pmRef(p,m))+'</td><td class="nw">'+E(dmy(m.MEETINGDATE)||'Sans date')+'</td><td>'+E([s.NUMBER,s.SUBJECT].filter(Boolean).join(' '))+'</td><td><span class="sgpm-bdg '+e+'">'+ETATS_PV[e]+'</span></td><td class="nw">'+(nq?pl(nq,'ouverte'):'—')+'</td>'
              +'<td class="r nw"><button class="sgsv-lien" data-a="ouvrir" data-m="'+nxE(m.ID)+'">Ouvrir</button><button class="sgsv-lien" data-a="pdfmo" data-m="'+nxE(m.ID)+'">Aperçu PDF</button><button class="sgsv-lien" data-a="convmo" data-m="'+nxE(m.ID)+'">Convocation</button></td></tr>'; }).join('')+'</tbody></table>'
        :'<div class="sgsv-vide"><b>Aucun procès-verbal avec le maître de l’ouvrage.</b><br>Chaque procès-verbal réunit la séance, ses participants et des rubriques numérotées (remarques sur le procès-verbal précédent, convocation à la prochaine séance, travaux effectués, thèmes du jour…) avec leurs points : informations, décisions, questions du maître de l’ouvrage. Les questions restées ouvertes se reprennent d’une séance à l’autre ; les décisions forment le registre du projet.</div>';
      const vQ=()=>'<section class="sgsv-sec"><h3>Questions ouvertes du maître de l’ouvrage<span>'+pl(Q.length,'question')+', '+Q.filter(o=>retQ(o.x)).length+' en retard</span></h3>'+(Q.length?'<table class="sgsv-tb"><thead><tr><th>Délai</th><th>Resp.</th><th>Question</th><th>Phase</th><th>Dernier PV</th><th>Depuis</th><th class="c">Réglé</th></tr></thead><tbody>'
          +Q.map(o=>'<tr><td class="dl'+(retQ(o.x)?' sgsv-ret':'')+'">'+E(dmy(o.x.DEADLINE)||'—')+'</td><td>'+iniR(o.x)+'</td><td>'+E(o.x.TITLE||o.x.TEXT||'')+'</td><td class="nw">'+E(o.s.NUMBER||'')+'</td><td class="nw"><button class="sgsv-lien" data-a="ouvrir" data-m="'+nxE(o.m.ID)+'">n° '+E(o.m.MEETINGNUMBER||'—')+'</button></td><td class="nw">n° '+E(o.de.MEETINGNUMBER||'—')+'</td><td class="c">'+(u.peut?'<button class="sgsv-ck" data-a="regle" data-p="'+nxE(o.x.ID)+'" title="Répondu, réglé" aria-label="Répondu, réglé"></button>':'')+'</td></tr>').join('')+'</tbody></table>':'<p class="sgsv-rien">Aucune question ouverte.</p>')+'</section>';
      const vD=()=>'<section class="sgsv-sec"><h3>Registre des décisions<span>'+pl(Dc.length,'décision')+', de la plus récente à la plus ancienne</span></h3>'+(Dc.length?'<table class="sgsv-tb"><thead><tr><th>Date</th><th>PV</th><th>Phase</th><th>Décision</th></tr></thead><tbody>'
          +Dc.map(o=>'<tr><td class="dl">'+E(dmy(o.m.MEETINGDATE))+'</td><td class="nw"><button class="sgsv-lien" data-a="ouvrir" data-m="'+nxE(o.m.ID)+'">n° '+E(o.m.MEETINGNUMBER||'—')+'</button></td><td class="nw">'+E(o.s.NUMBER||'')+'</td><td>'+(o.x.TITLE?'<b>'+E(o.x.TITLE)+'</b>':'')+(o.x.TITLE&&o.x.TEXT?'<br>':'')+(o.x.TEXT?'<span class="gr">'+E(o.x.TEXT)+'</span>':'')+'</td></tr>').join('')+'</tbody></table>':'<p class="sgsv-rien">Aucune décision.</p>')+'</section>';
      return '<div class="sgsv sgpm">'+bandeau(u.peut?btn('npm','Créer un PV MO','plus',1):'')+'<div style="height:14px"></div>'+fil+(ong==='q'?vQ():ong==='d'?vD():ong==='f'?'<section class="sgsv-sec"><div class="sgsv-docs"></div></section>':vL())+'</div>'; }
    /* le procès-verbal ouvert */
    const m=mSel, s=DS.get('meetingsequence',m.MEETINGSEQUENCE_ID); MT.seq.sel=String(s.ID);
    const e=etatPV(m), S=pmStruct(m), P=mtParts(m), heure=m.TIMEFROM?mtTime(m.TIMEFROM)+(m.TIMETO?' – '+mtTime(m.TIMETO):''):'', kv=(l,v)=>'<div><span>'+E(l)+'</span>'+E(v)+'</div>';
    const haut='<div class="sgpm-top"><button class="nx-btn" data-a="liste" title="Revenir à la liste des PV MO">'+IC('back')+'Liste</button><b class="num">'+E(pmNum(m))+'</b><span class="ph">'+E([s.NUMBER,s.SUBJECT].filter(Boolean).join(' '))+'</span><span class="sgpm-bdg '+e+'">'+ETATS_PV[e]+'</span><span class="fin"></span>'
      +btn('convmo','Convocation','print')+btn('pdfmo','PDF','pdf',1)+'<button class="nx-btn" data-a="pvmenu" title="Autres actions" aria-label="Autres actions">⋯</button></div>';
    const seance='<section class="sgpm-card"><h4>Séance'+(u.peut?'<span class="dr">'+lien('modpv','Modifier','Date, heure, lieu, titre, état du procès-verbal')+'</span>':'')+'</h4><div class="sgpm-meta">'+kv('N°',pm2(m))+kv('Séance du',dmy(m.MEETINGDATE)||'—')+kv('Heure',heure||'—')+kv('Lieu',m.LOCATION||'—')+kv('Rédigé le',dmy(m.MINUTESDATE)||'—')+kv('Titre',m.SUBJECT||'—')+'</div>'+(m.NOTE?'<div class="sgsv-texte">'+E(m.NOTE)+'</div>':'')+'</section>';
    const parts='<section class="sgpm-card"><h4>Participants<span class="dr">'+(u.peut?lien('parts','Modifier','Ajouter, retirer ou modifier les participants'):'')+lien('partsmenu','Fonctions ▾','Présences, distribution, courriels, invitation')+'</span></h4>'
      +(P.length?'<table class="sgpm-tb"><thead><tr><th>Nom</th><th>Initiales</th><th>Fonction</th><th class="c">Présent</th></tr></thead><tbody>'+P.map(x=>{ const c=mtPartContact(x), n=mtPartName(x), ab=!+x.ISPRESENT;
          return '<tr class="'+(ab?'abs ':'')+(u.peut?'ed':'')+'"'+(u.peut?' data-a="part" data-p="'+nxE(x.ID)+'"':'')+'><td'+(c&&c.EMAIL1?' title="'+E(c.EMAIL1)+'"':'')+'>'+E(n)+(mtCompany(c)?'<small>'+E(mtCompany(c))+'</small>':'')+'</td><td>'+E(x.INITIALS||inis(n))+'</td><td>'+E(x.PROJECTROLE||'')+'</td><td class="c">'+(ab?E(String(x.ATTENDANCENOTE||'').trim().toLowerCase()||'absent'):'✓')+'</td></tr>'; }).join('')+'</tbody></table>':'<p class="sgsv-rien">Aucun participant.</p>')+'</section>';
    const ligne=q=>{ const x=q.x, c=PM_CAT[cat(x)], ck=estQ(x)?(u.peut?'<button class="sgsv-ck'+(+x.ISDONE?' on':'')+'" data-a="regle" data-p="'+nxE(x.ID)+'" title="Répondu, réglé" aria-label="Répondu, réglé" aria-pressed="'+!!+x.ISDONE+'"></button>':'<span class="sgsv-ck'+(+x.ISDONE?' on':'')+'"></span>'):'';
      return '<tr class="'+(+x.ISDONE?'ok ':'')+(u.peut?'ed':'')+'"'+(u.peut?' data-a="ptmo" data-p="'+nxE(x.ID)+'"':'')+'><td class="nn">'+E(q.n)+'</td><td class="tt">'+(x.TITLE?'<b>'+E(x.TITLE)+'</b>':'')+(x.TEXT?'<span>'+E(x.TEXT)+'</span>':estQ(x)&&!+x.ISDONE?'<span class="it">Sans réponse pour le moment.</span>':'')+'</td>'
        +'<td class="ct">'+(c?'<span class="sgsv-cat c'+cat(x)+'" title="'+E(c[1])+'">'+c[0]+'</span>':'')+'</td><td class="rs">'+iniR(x)+'</td><td class="dl'+(estQ(x)&&retQ(x)?' sgsv-ret':'')+'">'+E(dmy(x.DEADLINE))+'</td><td class="ck">'+ck+'</td></tr>'; };
    const rubs=S.map(z=>{ const k=z.x?String(z.x.ID):'c'+z.c;
      return '<section class="sgpm-sec"><div class="hd"><b class="n">'+E(z.n)+'</b><b class="t">'+E(z.t)+'</b>'+(u.peut?'<span class="dr">'+'<button class="sgsv-lien" data-a="addl" data-r="'+nxE(k)+'" title="Ajouter un point à cette rubrique">+ ligne</button>'+(z.x?'<button class="sgsv-lien" data-a="modrub" data-r="'+nxE(k)+'" title="Renommer ou supprimer la rubrique">Modifier</button>':'')+'</span>':'')+'</div>'
        +(z.pts.length?'<table class="sgpm-pts"><tbody>'+z.pts.map(ligne).join('')+'</tbody></table>':'<p class="sgsv-rien">Aucun point.</p>')+'</section>'; }).join('');
    return '<div class="sgsv sgpm">'+bandeau('')+'<div class="sgpm-ed"><div class="sgpm-g">'+haut+seance+parts+(S.length?rubs:'<p class="sgsv-rien" style="margin-top:18px">Aucune rubrique.</p>')
      +(u.peut?'<div class="sgpm-plus">'+btn('addrub','Rubrique','plus')+'</div>':'')+'<div class="sgpm-leg"><span><span class="sgsv-cat c2">D</span>Décision</span><span><span class="sgsv-cat c4">Q</span>Question du maître de l’ouvrage</span>'+(u.peut?'<span>Un clic sur un point pour le modifier ; carré = question réglée.</span>':'')+'</div></div>'
      +'<div class="sgpm-d"><div class="bar">Aperçu PV MO — PDF fidèle</div><div class="sgpm-prev-h"></div></div></div></div>'; },
  apres(I){ const dz=I.box.querySelector('.sgsv-docs'); if(dz&&typeof sgDocsModule==='function'){ try{ sgDocsModule(dz,I.p,docsMO(I.p)); }catch(e){ console.error(e); } } pmApercu(I); },
  action(I,a,t){ const p=I.p, u=I.u, s=DS.get('meetingsequence',MT.seq.sel), m=DS.get('meeting',MT.mtg.sel), r=()=>I.dessiner();
    if(a==='npm') pmNouveau(I);
    else if(a==='liste'){ u.vue='liste'; u.sM=0; r(); }
    else if(a==='ouvrir'||a==='pv'){ const x=DS.get('meeting',t.dataset.m); if(!x) return; MT.seq.sel=String(x.MEETINGSEQUENCE_ID); MT.mtg.sel=String(x.ID); u.vue='pv'; u.sM=0; r(); }
    else if(a==='pdfmo'||a==='convmo'){ const x=t.dataset.m?DS.get('meeting',t.dataset.m):(u.vue==='pv'?m:null); if(x) pmPdf(I,DS.get('meetingsequence',x.MEETINGSEQUENCE_ID),x,a==='convmo'); }
    else if(a==='impreg') pmRegistre(I,decisionsMO(seriesDe(p,true)));
    else if(a==='addl'){ if(!m) return; const z=pmStruct(m).find(y=>(y.x?String(y.x.ID):'c'+y.c)===t.dataset.r); if(z) pmPoint(I,m,null,z.x?1:z.c,z.x||null); }
    else if(a==='addrub'){ if(m) pmRubrique(I,m,null); }
    else if(a==='modrub'){ const x=DS.get('meetingitem',t.dataset.r); if(x&&m) pmRubrique(I,m,x); }
    else if(a==='ptmo'){ const x=DS.get('meetingitem',t.dataset.p); if(x) pmPoint(I,DS.get('meeting',x.MEETING_ID)||m,x); }
    else if(a==='pvmenu'){ if(m) menuSous(t,menuMO(u,p,s,m)); } else SEANCES.action(I,a,t); },
  ctx(I,t,e){ const a=t.dataset.a, p=I.p, u=I.u;
    if(a==='ouvrir'){ const m=DS.get('meeting',t.dataset.m), s=m&&DS.get('meetingsequence',m.MEETINGSEQUENCE_ID); if(!m) return false;
      sgMenuAt(e.clientX,e.clientY,[{t:'Ouvrir',fn:()=>PVMO.action(I,'ouvrir',t)},{t:'Aperçu PDF',fn:()=>pmPdf(I,s,m,false)},{t:'Convocation (PDF)',fn:()=>pmPdf(I,s,m,true)},...(u.peut?['-',{t:'Modifier la séance…',fn:()=>mtMeetingDialog(s,m)}]:[]),'-',...menuMO(u,p,s,m)]); return true; }
    return false; } };
const menuMO=(u,p,s,m)=>[...(u.peut?[{t:'Participants…',fn:()=>mtPartsDialog(m)},{t:'Tous les points… (ordre, niveaux)',fn:()=>mtItemsDialog(m)},'-']:[]),{t:'Envoi courriel',dis:!mtParts(m).length,fn:()=>mtInvite(m)},...(u.peut?['-',{t:'Supprimer le procès-verbal…',danger:true,fn:()=>mtMeetingDelete(m)}]:[])];
window.sgPvMoModule=(C,p)=>monter(C,p,'pvmo',['meetingsequence','meeting','meetingitem','meetingparticipant','projectmeetingtype','depotfichier','contact','contactowner'],PVMO);
window.sgPvMoCompte=p=>{ try{ const L=seriesDe(p,true), n=pvsMO(L).length, q=questionsMO(L).length; return n?pl(n,'PV','PV')+(q?' · '+pl(q,'question ouverte','questions ouvertes'):''):'à commencer'; }catch(_){ return ''; } };
window.sgEstSerieMO=estMO;
window.SGPM={pmStruct,pmDonnees,pmOctets,PM_RUB};

/* ── NOTES ── */
const auteur=o=>{ if(o==null||o==='') return ''; try{ const a=DS.all('appuser').find(x=>String(x.USERID)===String(o)||String(x.ID)===String(o)); return (a&&a.NAME)||String(o); }catch(_){ return String(o); } };
const sousProjet=id=>{ const s=id&&DS.get('subproject',id); return s?[s.CODE,s.DESCRIPTION].filter(Boolean).join(' '):''; };
const rechercheH=(u,ph)=>'<div class="sgsv-q"><input class="inp" data-q type="search" placeholder="'+E(ph)+'" aria-label="'+E(ph)+'" value="'+E(u.q||'')+'"></div>';
const trouve=(q,...v)=>{ const c=String(q||'').trim().toLowerCase(); return !c||v.some(x=>String(x==null?'':x).toLowerCase().includes(c)); };
const notesDe=(p,q)=>DS.by('projectnote','PROJECT_ID',p.ID).filter(n=>trouve(q,n.SUBJECT,n.CONTENT,auteur(n.OWNER))).sort((a,b)=>cmp(b.CHANGEDDATE,a.CHANGEDDATE)||cmp(b.ID,a.ID));
function noteEd(I,x){ const p=I.p, v=x?{...x}:{ID:null,PROJECT_ID:p.ID,OWNER:ME.id,CHANGEDDATE:today()}, sp=DS.by('subproject','PROJECT_ID',p.ID), b=document.createElement('div'); b.className='sgsv-dlg';
  b.innerHTML='<label class="w">Concerne<input data-k="SUBJECT" maxlength="255" value="'+E(v.SUBJECT||'')+'"></label><label>Date<input type="date" data-k="CHANGEDDATE" value="'+E(v.CHANGEDDATE||'')+'"></label>'
    +(sp.length?'<label>Ouvrage<select data-k="SUBPROJECT_ID"><option value=""></option>'+sp.map(s=>'<option value="'+nxE(s.ID)+'"'+(s.ID===v.SUBPROJECT_ID?' selected':'')+'>'+E([s.CODE,s.DESCRIPTION].filter(Boolean).join(' '))+'</option>').join('')+'</select></label>':'<span></span>')
    +'<label class="w">Texte<textarea data-k="CONTENT">'+E(v.CONTENT||'')+'</textarea></label><div class="q">Utilisateur : '+E(auteur(v.OWNER))+'</div>';
  const q=k=>b.querySelector('[data-k="'+k+'"]');
  dialog({title:x?'Modifier la note':'Nouvelle note',width:'640px',body:b,buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:async()=>{ const su=q('SUBJECT').value.trim(), co=q('CONTENT').value.trim();
    if(!su&&!co){ toast('Écrivez un sujet ou un texte.',true); q('SUBJECT').focus(); return false; }
    Object.assign(v,{SUBJECT:su||null,CONTENT:co||null,CHANGEDDATE:q('CHANGEDDATE').value||today()}); if(sp.length) v.SUBPROJECT_ID=q('SUBPROJECT_ID').value?+q('SUBPROJECT_ID').value:null;
    await DS.save('projectnote',v); I.u.sel=String(v.ID); I.u.sM=0; }}]});
  setTimeout(()=>q(x?'CONTENT':'SUBJECT').focus(),0); }
const NOTES={
  rendre(I){ const p=I.p, u=I.u, tout=DS.by('projectnote','PROJECT_ID',p.ID);
    if(!tout.length) return '<div class="sgsv">'+tete(p.NUMBER||'','Notes',p.TITLE||'',moT(p)?'Maître de l’ouvrage : '+moT(p):'','')+'<div class="sgsv-vide"><b>Aucune note pour ce projet.</b>'+(u.peut?'<div class="acts">'+btn('nnote','Nouvelle note','plus',1)+'</div>':'')+'</div></div>';
    const L=notesDe(p,u.q); let n=L.find(x=>String(x.ID)===String(u.sel))||L[0]||null; u.sel=n?String(n.ID):null; let an='';
    const col='<div class="sgd-col"><div class="sgd-ct"><b>Notes</b><span class="dr"><span>'+pl(tout.length,'note')+'</span>'+(u.peut?'<button class="sgsv-mini" data-a="nnote" title="Nouvelle note" aria-label="Nouvelle note">+</button>':'')+'</span></div>'+rechercheH(u,'Rechercher dans les notes')+'<div class="sgd-l">'
      +(L.length?L.map(x=>{ const y=String(x.CHANGEDDATE||'').slice(0,4)||'Sans date', g=y!==an?'<div class="sgd-gt fixe"><span class="t">'+E(y)+'</span></div>':''; an=y;
        return g+'<button class="sgd-it'+(n&&x.ID===n.ID?' on':'')+'" data-a="note" data-n="'+nxE(x.ID)+'"><span class="sgsv-ini">'+E(dmy(x.CHANGEDDATE).slice(0,5)||'—')+'</span><span class="m"><b>'+E(x.SUBJECT||String(x.CONTENT||'').split('\n')[0]||'(sans sujet)')+'</b><span>'+E(auteur(x.OWNER))+'</span></span></button>'; }).join(''):'<p class="sgsv-rien" style="padding:12px">Aucune note trouvée.</p>')+'</div></div>';
    const droite=n?tete(dmy(n.CHANGEDDATE).slice(0,5)||'—','Note · '+(dmy(n.CHANGEDDATE)||'sans date'),n.SUBJECT||'(sans sujet)',[auteur(n.OWNER)?'par '+auteur(n.OWNER):'',sousProjet(n.SUBPROJECT_ID)].filter(Boolean).join(' · '),u.peut?btn('modn','Modifier','edit',1)+'<button class="nx-btn" data-a="supn">Supprimer</button>':'')
      +'<div class="sgsv-texte" style="padding-top:18px">'+(n.CONTENT?E(n.CONTENT):'<span style="color:var(--s-gris)">Note sans texte.</span>')+'</div>':'';
    return '<div class="sgd sgsv-b">'+col+'<div class="sgd-m">'+droite+'</div></div>'; },
  async action(I,a,t){ const u=I.u, n=DS.get('projectnote',u.sel);
    if(a==='nnote') noteEd(I,null); else if(a==='note'){ u.sel=t.dataset.n; u.sM=0; u.focL='.sgd-it.on'; I.dessiner(); } else if(a==='modn'){ if(n) noteEd(I,n); }
    else if(a==='supn'){ if(n&&await confirmDlg('Supprimer cette note ?','Supprimer')){ await DS.del('projectnote',n.ID); u.sel=null; } } },
  ctx(I,t,e){ if(t.dataset.a!=='note'||!I.u.peut) return false; const n=DS.get('projectnote',t.dataset.n); if(!n) return false;
    sgMenuAt(e.clientX,e.clientY,[{t:'Modifier…',fn:()=>noteEd(I,n)},'-',{t:'Supprimer…',danger:true,fn:async()=>{ if(await confirmDlg('Supprimer cette note ?','Supprimer')){ await DS.del('projectnote',n.ID); if(String(I.u.sel)===String(n.ID)) I.u.sel=null; } }}]); return true; } };
const dv0=domainView;
domainView=function(C,p,d){ if(d==='Notes'){ monter(C,p,'notes',['projectnote','subproject'],NOTES); return; } return dv0(C,p,d); };

/* ── TÂCHES ── */
const GR_T=[[1,'En traitement'],[0,'Brouillons'],[3,'Réglées'],[2,'Annulées']];
const finieT=t=>+t.PROJECTTASKSTATECODE===3||+t.PROJECTTASKSTATECODE===2;
const retT=t=>!finieT(t)&&!!t.DEADLINE&&t.DEADLINE<today();
const respT=t=>staffName(DS.get('staff',t.STAFF_ID))||'';
const tachesDe=(p,q)=>DS.by('projecttask','PROJECT_ID',p.ID).filter(t=>trouve(q,...ptText(t))).sort((a,b)=>(b.ISURGENT?1:0)-(a.ISURGENT?1:0)||cmp(a.DEADLINE||'9',b.DEADLINE||'9')||cmp(b.STARTDATE,a.STARTDATE));
const TACHES={
  rendre(I){ const p=I.p, u=I.u, tout=DS.by('projecttask','PROJECT_ID',p.ID), cr=sgTacheCreer(p);   /* droits : sgTacheDroit, sgTacheCreer (sg3_plus.js), jumelles du serveur */
    if(!tout.length) return '<div class="sgsv">'+tete(p.NUMBER||'','Tâches',p.TITLE||'',moT(p)?'Maître de l’ouvrage : '+moT(p):'','')+'<div class="sgsv-vide"><b>Aucune tâche pour ce projet.</b>'+(cr?'<div class="acts">'+btn('nt','Nouvelle tâche','plus',1)+'</div>':'')+'</div></div>';
    const L=tachesDe(p,u.q), ouv=u.ouvT||(u.ouvT={1:true,0:true}); let t=L.find(x=>String(x.ID)===String(u.sel))||L.find(x=>!finieT(x))||L[0]||null; u.sel=t?String(t.ID):null;
    const nb=k=>tout.filter(x=>+x.PROJECTTASKSTATECODE===k).length;
    const grp=GR_T.map(([k,lib])=>{ const G=L.filter(x=>+x.PROJECTTASKSTATECODE===k); if(!G.length) return ''; const de=(u.q?true:ouv[k])||(t&&+t.PROJECTTASKSTATECODE===k&&String(u.sel)===String(t.ID)&&u.forceG===k);
      return '<button class="sgd-gt" data-a="grp" data-k="'+nxE(k)+'"><span class="t">'+(de?'▾ ':'▸ ')+E(lib)+'</span><span class="n">'+G.length+'</span></button>'
        +(de?G.map(x=>{ const r=respT(x), ro=x.ISURGENT?'urgente':'', dl=x.DEADLINE?'délai '+dmy(x.DEADLINE):''; return '<button class="sgd-it'+(t&&x.ID===t.ID?' on':'')+'" data-a="t" data-t="'+nxE(x.ID)+'"><span class="sgsv-ini" title="'+E(r)+'">'+E(inis(r)||'—')+'</span><span class="m"><b>'+E(x.SUBJECT||'(sans objet)')+'</b><span'+(retT(x)||x.ISURGENT?' class="sgsv-ret"':'')+'>'+E([ro,dl].filter(Boolean).join(' · ')||(+x.PROJECTTASKSTATECODE===3&&x.DONEDATE?'réglée le '+dmy(x.DONEDATE):'sans délai'))+'</span></span></button>'; }).join(''):''); }).join('');
    const col='<div class="sgd-col"><div class="sgd-ct"><b>Tâches</b><span class="dr"><span>'+pl(tout.length,'tâche')+'</span>'+(cr?'<button class="sgsv-mini" data-a="nt" title="Nouvelle tâche" aria-label="Nouvelle tâche">+</button>':'')+'<button class="sgsv-mini" data-a="tmenu" title="Imprimer, copier, exporter" aria-label="Imprimer, copier, exporter">⋯</button></span></div>'+rechercheH(u,'Rechercher dans les tâches')+'<div class="sgd-l">'+(L.length?grp:'<p class="sgsv-rien" style="padding:12px">Aucune tâche trouvée.</p>')+'</div></div>';
    const nR=tout.filter(retT).length, nU=tout.filter(x=>x.ISURGENT&&!finieT(x)).length, chiffres='<div class="nx-kpis sgsv-kp">'+kpi('En traitement',String(nb(1)),'')+kpi('Urgentes',String(nU),'',nU?'ret':'')+kpi('En retard',String(nR),nR?'délai dépassé':'aucune',nR?'ret':'')+kpi('Brouillons',String(nb(0)),'')+kpi('Réglées',String(nb(3)),'')+'</div>';
    if(!t) return '<div class="sgd sgsv-b">'+col+'<div class="sgd-m">'+chiffres+'</div></div>';
    const r=respT(t), N=DS.by('projecttasknote','PROJECTTASK_ID',t.ID).slice().sort((a,b)=>cmp(b.CHANGEDDATE,a.CHANGEDDATE)), ent=ptContact(DS.get('contact',t.CONTACT_ID)), ou=ptSub(DS.get('subproject',t.SUBPROJECT_ID));
    const d=sgTacheDroit(t), sienne=sgMesFiches().some(s=>String(s.ID)===String(t.STAFF_ID));
    const champ=(l,v,c)=>v?'<div><b>'+E(l)+'</b><span'+(c?' class="'+c+'"':'')+'>'+E(v)+'</span></div>':'';
    return '<div class="sgd sgsv-b">'+col+'<div class="sgd-m">'+tete(inis(r)||'—','Tâche · '+(PT_STATE[t.PROJECTTASKSTATECODE]||'Nouvelle')+(t.ISURGENT?' · urgente':''),t.SUBJECT||'(sans objet)',[r?'responsable '+r:'',t.USERNAME?'créée par '+t.USERNAME+(t.STARTDATE?' le '+dmy(t.STARTDATE):''):''].filter(Boolean).join(' · '),
        (d==='lecture'?'':btn('modt',d==='autorisee'?'Régler ou commenter':'Modifier','edit',1))+btn('impt','Imprimer','print')+(d==='libre'||d==='propre'?'<button class="nx-btn" data-a="supt">Supprimer</button>':''))+chiffres
      +'<section class="sgsv-sec fl"><h3>Fiche</h3><div class="sgsv-fiche" style="padding-top:0">'+champ('Responsable',r)+champ('Entité',ent)+champ('Ouvrage',ou)+champ('Phase',nmFr(DS.get('projectsubphase',t.SUBPHASE_ID)||DS.get('projectphase',t.PHASE_ID)))+champ('Priorité',+t.PROJECTTASKPRIORITYCODE?PT_PRIO[t.PROJECTTASKPRIORITYCODE]:'')+champ('Début',dmy(t.STARTDATE))+champ('Délai',dmy(t.DEADLINE),retT(t)?'sgsv-ret':'')+champ('Réglée le',dmy(t.DONEDATE))
        +champ('Réglage par le collaborateur',!t.STAFF_ID?'':t.PROPRE?'sa propre tâche':t.COLLABAUTORISE?'autorisé':'non autorisé')+'</div>'+(d==='lecture'&&sienne?'<p class="sgsv-rien">'+E(PT_LECTURE)+'</p>':'')+'</section>'
      +'<section class="sgsv-sec fl"><h3>Description</h3><div class="sgsv-texte">'+(t.DESCRIPTION?E(t.DESCRIPTION):'<span style="color:var(--s-gris)">Aucune description.</span>')+'</div></section>'
      +(N.length?'<section class="sgsv-sec fl"><h3>Notes de la tâche<span>'+N.length+'</span></h3>'+N.map(x=>'<div class="sgsv-note"><div class="q">'+E([dmy(x.CHANGEDDATE),auteur(x.OWNER)].filter(Boolean).join(' · '))+'</div>'+(x.SUBJECT?'<b>'+E(x.SUBJECT)+'</b>':'')+(x.CONTENT?'<p>'+E(x.CONTENT)+'</p>':'')+'</div>').join('')+'</section>':'')+'</div></div>'; },
  action(I,a,tg){ const p=I.p, u=I.u, t=DS.get('projecttask',u.sel);
    if(a==='nt') ptPickCatalog(p); else if(a==='t'){ u.sel=tg.dataset.t; u.sM=0; u.focL='.sgd-it.on'; I.dessiner(); }
    else if(a==='grp'){ const k=tg.dataset.k, o=u.ouvT||(u.ouvT={1:true,0:true}); o[k]=!o[k]; I.dessiner(); }
    else if(a==='modt'){ if(t) ptEditFull(t,p); } else if(a==='impt'){ if(t) ptPrintTask(t); } else if(a==='supt'){ if(t) ptDelete(t); }
    else if(a==='tmenu'){ const L=tachesDe(p,u.q), g={view:L,cols:PT_DCOLS}; menuSous(tg,[{t:'Liste des tâches…',dis:!L.length,fn:()=>ptPrintList(L,p,null)},'-',...ptExport(g,'Taches_'+(p.NUMBER||p.ID))]); } },
  ctx(I,tg,e){ if(tg.dataset.a!=='t') return false; const p=I.p, u=I.u, t=DS.get('projecttask',tg.dataset.t); if(!t) return false;
    const d=sgTacheDroit(t); sgMenuAt(e.clientX,e.clientY,[...(d==='lecture'?[]:[{t:d==='autorisee'?'Régler ou commenter…':'Modifier…',fn:()=>ptEditFull(t,p)}]),{t:'Imprimer',fn:()=>ptPrintTask(t)},...(d==='libre'||d==='propre'?['-',{t:'Supprimer…',danger:true,fn:()=>ptDelete(t)}]:[])]); return true; } };
ptDomain=function(C,top,pane,p){ monter(C,p,'taches',['projecttask','projecttasknote','subproject','staff','contact'],TACHES); };

/* ── TÂCHES DU BUREAU (15.11.2026, refonte d'ensemble, lot 3) : les trois listes du menu Projets ▸ Tâches — Urgent, En cours, Réglé (taches-urgent, taches-encours,
   taches-regle) — sur la page des listes de l'app, à la place de l'écran du moteur (colonne des collaborateurs + grille). Mêmes tâches (ptModuleRows : celles dont le
   collaborateur choisi est responsable, projets « En cours » seulement), même fenêtre (ptEditReduced : priorité, délai, urgente, réglée, notes), même impression
   (ptPrintTask), même copie et même CSV (ptExport, colonnes PT_MCOLS). Bandeau (initiales du collaborateur, liste), chiffres (urgentes, en cours, en retard, réglées,
   projets), choix Urgent · En cours · Réglé (= les trois entrées du menu), collaborateur (ceux qui sont liés à l'utilisateur, comme le moteur ; d'office le sien, comme
   les pastilles du menu ; choix gardé pour la séance), recherche, tableau trié par le tri commun ; clic = ouvrir la tâche ; clic droit : ouvrir, voir dans le projet,
   imprimer.
   « Nouvelle tâche » (11.12.2026, réponse de Paulo) : pour le collaborateur affiché, sur un projet en cours à choisir parmi ceux où la personne peut en créer une (sgTacheProjets) ;
   fenêtre courte ptEditCourt, la même pour sa tâche, une tâche autorisée ou en lecture seule (sgTacheDroit).
   DeltaSub.html seul garde l'écran d'origine. ── */
const KIND_T={'taches-urgent':'urgent','taches-encours':'pending','taches-regle':'done'}, KLIB_T={urgent:'Tâches urgentes',pending:'Tâches en cours',done:'Tâches réglées'}, KVUE_T={urgent:'taches-urgent',pending:'taches-encours',done:'taches-regle'};
const BES_TG=['projecttask','projecttasknote','project','staff','appuser_staff','contact','contactowner','subproject'];
const TACHESG={
  rendre(I){ const u=I.u, kind=I.p.KIND||'pending', sl=ptStaffs();
    /* collaborateur : celui de l'utilisateur d'office (comme les pastilles du menu), puis le choix fait sur cette page — gardé pour la séance, sans toucher à celui de la Feuille d'heures */
    let sid=u.staff; if(!sl.some(s=>s.ID===sid)) sid=sl.some(s=>s.ID===(ME.staff||{}).ID)?ME.staff.ID:(sl.some(s=>s.ID===PTM.staff)?PTM.staff:((sl[0]||{}).ID||null)); u.staff=sid;
    const st=sid?DS.get('staff',sid):null, nom=st?staffName(st):'', de=k=>ptModuleRows(k,sid), U=de('urgent'), P=de('pending'), D=de('done'), base=kind==='urgent'?U:kind==='done'?D:P;
    const tri=kind==='done'?(a,b)=>cmp(b.DONEDATE||'',a.DONEDATE||'')||cmp(b.STARTDATE,a.STARTDATE):(a,b)=>(b.ISURGENT?1:0)-(a.ISURGENT?1:0)||cmp(a.DEADLINE||'9',b.DEADLINE||'9')||cmp(b.STARTDATE,a.STARTDATE);
    const L=base.filter(t=>trouve(u.q,...ptText(t,true))).sort(tri); I.R=L;
    const nR=P.filter(retT).length, nP=new Set(P.map(t=>t.PROJECT_ID)).size, prj=t=>DS.get('project',t.PROJECT_ID)||{};
    const cle=kind==='done'?'tachesreg':'taches', cols=sgtabCols(cle);   /* colonnes de la présentation (bloc 57, catalogues « taches » / « tachesreg », 15.11.2026) */
    const acts=(sl.length&&sgTacheProjets().length?btn('nt','Nouvelle tâche','plus',1,'Nouvelle tâche pour '+nom):'')+btn('pres','Présentation ▾','list',0,'Colonnes du tableau : Standard, présentations enregistrées, Personnalisé …')+btn('imp','Imprimer','print',0,'Liste affichée (PDF)')
      +(typeof sgAdmin==='function'&&sgAdmin()?'<button class="nx-btn" data-a="menu" title="Copier, exporter" aria-label="Copier, exporter">⋯</button>':'');   /* Fonctions (copie, CSV) : administrateur seulement (05.12.2026, Paulo, essai « Chef de projet » : « supprimer pour chef de projet et collaborateur ») */
    const teteP=tete(inis(nom)||'TÂ','Tâches'+(nom?' · '+nom:''),KLIB_T[kind],[pl(base.length,'tâche'),'projets en cours'].join(' · '),acts);
    if(!sl.length) return '<div class="sgsv">'+teteP+'<div class="sgsv-vide"><b>'+(ME.u?'Aucun collaborateur n’est lié à votre utilisateur.':'Choisissez votre nom d’utilisateur (en bas à gauche).')+'</b><br>Les tâches affichées ici sont celles dont un collaborateur est responsable.</div></div>';
    const chf='<div class="nx-kpis sgsv-kp">'+kpi('Urgentes',String(U.length),'',U.length?'ret':'')+kpi('En cours',String(P.length),'')+kpi('En retard',String(nR),nR?'délai dépassé':'aucune',nR?'ret':'')+kpi('Réglées',String(D.length),'')+kpi('Projets',String(nP),'avec une tâche en cours')+'</div>';
    const fil='<div class="sgsv-fil">'+['urgent','pending','done'].map(k=>'<button data-a="kind" data-k="'+nxE(k)+'" class="'+(k===kind?'on':'')+'" aria-pressed="'+(k===kind)+'">'+E({urgent:'Urgent',pending:'En cours',done:'Réglé'}[k])+'</button>').join('')
      +(sl.length>1?'<span style="width:10px"></span><button data-a="staff" title="Choisir le collaborateur">'+E(nom||'Collaborateur')+' ▾</button>':'')
      +'<span class="dr"><input class="inp" data-q type="search" style="width:240px" placeholder="Rechercher une tâche" aria-label="Rechercher une tâche" value="'+E(u.q||'')+'"></span></div>';
    const fait=kind==='done';
    return '<div class="sgsv">'+teteP+chf+fil
      +(L.length?'<table class="nx-tbl sgsv-tb sgsv-tg sgtab-t"><thead>'+sgtabEntete(cols)+'</thead><tbody>'
        +L.map(t=>'<tr data-a="open" data-t="'+E(t.ID)+'">'+sgtabCellules(cols,t)+'</tr>').join('')+'</tbody></table>'
        :'<p class="sgsv-rien">'+(u.q?'Aucune tâche trouvée.':{urgent:'Aucune tâche urgente.',pending:'Aucune tâche en cours.',done:'Aucune tâche réglée.'}[kind])+'</p>')+'</div>'; },
  action(I,a,tg,e){ const u=I.u, t=tg.dataset.t?DS.get('projecttask',tg.dataset.t):null;
    if(a==='open'){ if(t&&!(e&&e.detail>1)) ptEditReduced(t); }
    else if(a==='nt') ptEditCourt(ptNewSienne(null,u.staff),sgTacheProjets());   /* pour le collaborateur affiché (une de ses fiches), sur un projet à choisir parmi les siens */
    else if(a==='kind'){ const v=KVUE_T[tg.dataset.k]; if(v&&(typeof VIEW==='undefined'||!VIEW||VIEW.id!==v)) go(v); }
    else if(a==='staff'){ menuSous(tg,ptStaffs().map(s=>({t:staffName(s),chk:s.ID===u.staff,fn:()=>{ u.staff=s.ID; I.dessiner(); }}))); }
    else if(a==='pres'){ sgtabMenu(I.p.KIND==='done'?'tachesreg':'taches',tg,()=>I.dessiner()); }
    else if(a==='imp'){ const kind=I.p.KIND||'pending', st=u.staff?DS.get('staff',u.staff):null, q=u.q||'';
      sgtabImprimer(kind==='done'?'tachesreg':'taches',I.R||[],null,{titre:'Tâches · '+KLIB_T[kind],lb:'Projets · Documents',type:'Tâches',sous:(st?staffName(st):'')+(q?' · « '+q+' »':''),
        meta:[['Tâches',KLIB_T[kind]],['Responsable',st?staffName(st):''],['Recherche',q?'« '+q+' »':'']]}); }
    else if(a==='menu'){ if(!(typeof sgAdmin==='function'&&sgAdmin())) return; const L=I.R||[], t=I.box.querySelector('table.sgtab-t'), cle=I.p.KIND==='done'?'tachesreg':'taches';
      menuSous(tg,[{t:'Copier le tableau',dis:!t,fn:()=>ctCopy(sgCtxTexteTableau(t),'Tableau copié (à coller dans un tableur).')},{t:'Exporter le tableau dans un fichier CSV …',dis:!L.length,fn:()=>sgtabCsv(cle,L,null,'taches')}]); } },
  ctx(I,tg,e){ if(tg.dataset.a!=='open') return false; const t=DS.get('projecttask',tg.dataset.t); if(!t) return false; let permis=true; try{ permis=typeof sgProjetPermis!=='function'||sgProjetPermis(t.PROJECT_ID); }catch(_){ }
    sgMenuAt(e.clientX,e.clientY,[{t:'Ouvrir la tâche…',fn:()=>ptEditReduced(t)},...(permis?[{t:'Voir dans le projet',fn:()=>go('nx-pdom',t.PROJECT_ID+'|Tâches')}]:[]),{t:'Imprimer la tâche…',fn:()=>ptPrintTask(t)}]); return true; } };
if(typeof VIEWS!=='undefined'&&typeof ptModuleRows==='function'&&typeof ptStaffs==='function'&&typeof PTM!=='undefined'){
  Object.keys(KIND_T).forEach(v=>{ if(!VIEWS[v]) return; VIEWS[v]={render(m){ monter(m,{ID:'taches',GLOBAL:1,KIND:KIND_T[v],NUMBER:'',TITLE:''},'tachesg',BES_TG,TACHESG); },refresh(){ }}; });
  VIEWS['taches']=VIEWS['taches-encours']; }

/* ── FRAIS ── */
const moisAn=r=>String(r.DATEYEAR||'');
const nomC=(t,id)=>{ try{ return nm(DS.get(t,id))||''; }catch(_){ return ''; } };
const etatF=r=>r.ISCHARGED?'Facturé':(typeof TSTATE!=='undefined'&&TSTATE[r.PROJECTCOSTSTATECODE])||'';
const fmt=n=>num(n);
/* colonnes de la liste des frais (bloc 57, catalogue « frais », 15.11.2026) : champs d'une écriture de frais (ancien logiciel) ; total sous le montant */
const catFrais=()=>{ if(SGTAB.def.frais) return; const st=r=>staffName(DS.get('staff',r.STAFF_ID)), oui=v=>v?'Oui':'';
  sgtabDef('frais',{titre:'Frais du projet',std:['date','coll','grp','genre','desc','piece','qte','montant','phase','etat','fact'],cat:{
    date:{t:'Date',cat:'Frais',nw:1,v:r=>dfrT(diso(pcDate(r)))},coll:{t:'Collaborateur',cat:'Frais',nw:1,v:st},
    grp:{t:'Groupe de frais',cat:'Frais',v:r=>nomC('projectcostcategorygroup',r.COSTCATEGORYGROUP_ID)},genre:{t:'Genre de frais',cat:'Frais',v:r=>nomC('projectcostcategory',r.COSTCATEGORY_ID)},
    desc:{t:'Désignation',cat:'Frais',w:160,v:r=>r.DESCRIPTION||''},piece:{t:'N° pièce',cat:'Frais',nw:1,v:r=>r.DOCUMENTNUMBER||''},
    phase:{t:'Phase',cat:'Projet',v:r=>nomC('projectphase',r.PHASE_ID)},sphase:{t:'Phase partielle',cat:'Projet',v:r=>nomC('projectsubphase',r.SUBPHASE_ID)},
    ouv:{t:'Ouvrage',cat:'Projet',v:r=>nomC('subproject',r.SUBPROJECT_ID)},
    qte:{t:'Quantité',cat:'Montants',r:1,nw:1,v:r=>num(r.QUANTITY)+(r.UNIT?' '+r.UNIT:'')},unite:{t:'Unité',cat:'Montants',nw:1,v:r=>r.UNIT||''},
    pu:{t:'Prix unitaire',cat:'Montants',r:1,nw:1,v:r=>r.UNITPRICE==null||r.UNITPRICE===''?'':fmt(+r.UNITPRICE)},
    montant:{t:'Montant CHF',cat:'Montants',r:1,nw:1,v:r=>fmt(pcAmount(r)),sum:L=>fmt(L.reduce((s,r)=>s+pcAmount(r),0))},
    tva:{t:'TVA %',cat:'Montants',r:1,nw:1,v:r=>r.VATRATE==null||r.VATRATE===''?'':String(r.VATRATE)},
    devise:{t:'Monnaie étrangère',cat:'Montants',nw:1,v:r=>r.FOREIGNCURRENCYCODE?r.FOREIGNCURRENCYCODE+(r.FOREIGNCURRENCYRATE?' · cours '+r.FOREIGNCURRENCYRATE:''):''},
    etat:{t:'État',cat:'Facturation',nw:1,v:r=>etatF(r)},fact:{t:'Facturable',cat:'Facturation',c:1,v:r=>r.ISCHARGEABLE?'✓':''},
    facture:{t:'Facturé',cat:'Facturation',nw:1,v:r=>oui(r.ISCHARGED)},factle:{t:'Facturé le',cat:'Facturation',nw:1,v:r=>dfrT(r.CHARGEDDATE)},
    remb:{t:'Remboursable',cat:'Remboursement',nw:1,v:r=>oui(r.ISREFUNDABLE)},rembo:{t:'Remboursé',cat:'Remboursement',nw:1,v:r=>oui(r.ISREFUNDED)}}}); };
const FRAIS={
  rendre(I){ catFrais(); const p=I.p, u=I.u, tous=DS.by('projectcost','PROJECT_ID',p.ID), A=[...new Set(tous.map(moisAn).filter(y=>/^\d{4}$/.test(y)))].sort().reverse(), s0=String(nxLS.get('sg3_frais_an','')||''), y=A.length>1&&A.includes(s0)?s0:'';
    const R=I.R=tous.filter(r=>(!y||moisAn(r)===y)&&trouve(u.q,r.DESCRIPTION,r.DOCUMENTNUMBER,nomC('projectcostcategorygroup',r.COSTCATEGORYGROUP_ID),nomC('projectcostcategory',r.COSTCATEGORY_ID),staffName(DS.get('staff',r.STAFF_ID)))).sort((a,b)=>pcDate(b)-pcDate(a)||cmp(b.ID,a.ID));
    const somme=f=>R.filter(f).reduce((s,r)=>s+pcAmount(r),0), tot=somme(()=>true), fa=somme(r=>r.ISCHARGEABLE), fd=somme(r=>r.ISCHARGED), af=somme(r=>r.ISCHARGEABLE&&!r.ISCHARGED), ar=somme(r=>r.ISREFUNDABLE&&!r.ISREFUNDED), mo=moT(p);
    return '<div class="sgsv">'+tete(p.NUMBER||'','Frais du projet',p.TITLE||'',[mo?'Maître de l’ouvrage : '+mo:'',pl(tous.length,'frais','frais')].filter(Boolean).join(' · '),btn('nf','Nouveau frais','plus',1)+sgtabBoutons(btn)+'<button class="nx-btn" data-a="menu" title="Copier, exporter" aria-label="Copier, exporter">⋯</button>')
      +'<div class="nx-kpis sgsv-kp">'+kpi(y?'Total '+y:'Total',fmt(tot)+'<small>CHF</small>',pl(R.length,'frais','frais'))+kpi('Facturables',fmt(fa)+'<small>CHF</small>','')+kpi('À facturer',fmt(af)+'<small>CHF</small>','facturables, pas encore facturés')+kpi('Facturés',fmt(fd)+'<small>CHF</small>','')+kpi('À rembourser',fmt(ar)+'<small>CHF</small>','aux collaborateurs')+'</div>'
      +'<div class="sgsv-fil">'+(A.length>1?[['','Toutes'],...A.map(a=>[a,a])].map(([v,t])=>'<button data-a="an" data-y="'+v+'" class="'+(v===y?'on':'')+'" aria-pressed="'+(v===y)+'">'+t+'</button>').join(''):'')+'<span class="dr"><input class="inp" data-q type="search" style="width:240px" placeholder="Rechercher dans les frais" aria-label="Rechercher dans les frais" value="'+E(u.q||'')+'"></span></div>'
      +(R.length?sgtabTableau('frais',R,null,r=>' data-a="f" data-f="'+nxE(r.ID)+'"','',{lib:'Total'+(y?' '+y:'')})
        :'<p class="sgsv-rien">'+(u.q?'Aucun frais trouvé.':y?'Aucun frais en '+y+'.':'Aucun frais pour ce projet.')+'</p>')+'</div>'; },
  action(I,a,t){ const y0=String(nxLS.get('sg3_frais_an','')||'');
    if(sgtabActionListe('frais',I,a,t,()=>({titre:'Frais du projet',p:I.p,lb:'Frais · Documents',type:'Frais',sous:I.u.q?'« '+I.u.q+' »':'',total:{lib:'Total'},meta:[['Année',y0||'Toutes'],['Recherche',I.u.q?'« '+I.u.q+' »':'']]}))) return;
    if(a==='menu'){ menuSous(t,[{t:'Copier le tableau',fn:()=>sgtabCopie(I.box)},{t:'Exporter le tableau dans un fichier CSV …',fn:()=>sgtabCsv('frais',I.R||[],null,'frais')}]); return; }
    if(a==='nf') editCost(null,{project:I.p.ID,date:new Date()}); else if(a==='f'){ const r=DS.get('projectcost',t.dataset.f); if(r) editCost(r); } else if(a==='an'){ nxLS.set('sg3_frais_an',t.dataset.y); I.u.sM=0; I.dessiner(); } },
  ctx(I,t,e){ if(t.dataset.a!=='f') return false; const r=DS.get('projectcost',t.dataset.f); if(!r) return false; sgMenuAt(e.clientX,e.clientY,[{t:'Modifier…',fn:()=>editCost(r)},'-',{t:'Supprimer…',danger:true,fn:()=>delCost(r)}]); return true; } };
sgFraisModule=function(C,p){ monter(C,p,'frais',['projectcost','projectcostcategory','projectcostcategorygroup','projectphase','staff'],FRAIS); };

if(typeof SG_PDOM_T!=='undefined') SG_PDOM_T.push('meetingitem','meetingparticipant','projecttasknote');
window.SGSV={version:'04.11.2026',ETAT,ouvertsSerie,etatPV,tachesDe,notesDe,outils:{monter,tete,kpi,btn,lien,menuSous,E,IC,pl,trouve,moT,peut,css}};
})();
