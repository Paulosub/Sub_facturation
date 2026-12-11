/* ═══ SOUMISSION : LISTE DU PROJET, FENÊTRE, EXEMPLE (04.11.2026, bloc 36 ; demande de Paulo : « adapte le module soumission au reste de l'app et
   créer une version de soumission comme exemple pour un cfc pour que je puisse comprendre le fonctionnement […] qu'on puisse travailler ensemble
   comment corriger et adapter à nos besoins ») ═══
   Le moteur reste celui de DeltaSub.html (9 étapes, descriptif, comparatif, impressions) ; DeltaSub.html seul garde ses écrans.
   Page du projet ▸ Chantier ▸ Soumission (svDomain remplacé) : bandeau, chiffres, stades, tableau des soumissions de l'affaire ; clic = ouvrir la
   fenêtre, clic droit = éditer, dupliquer, supprimer. Fenêtre (svEditor enveloppé) : jusqu'au 14.11.2026, bandeau jaune et parcours Appel d'offres →
   Soumissionnaires → Comparatif → Contrat → Métré au-dessus de l'arbre des étapes ; depuis, la présentation du devis général (voir plus bas).
   Visuel des appels d'offres (04.11.2026, même bloc ; Paulo : « adapte le visuel des appels d'offre pour correspondre au reste de l'app ») : mêmes menus,
   gestes et données. Descriptif de toutes les étapes (svdBuildRows, svdColumns enveloppés) : lignes de quantité simples fondues dans leur article, numéro de
   chapitre dans la colonne Art., colonnes sans donnée masquées (G et P aussi s'ils ne valent que A), montants nuls masqués hors comparatif, titres de colonnes
   en clair, texte à la largeur de la colonne (les retours à 30 signes restent dans « Editer l'article »), niveaux svd-n1 (X00) et svd-n2 (XY0). Barres en texte,
   tableaux à filet noir et totaux dans toutes les étapes (.sgsm-ed, .sgsm-tot) ; arbre en minuscules (SV_TREE). Appels d'offres (VIEWS.soum) : même page que la
   liste du projet, tous les projets (colonne Projet, Toutes · Mes soumissions).
   Fenêtre « Editer l'article » (04.11.2026, même bloc ; Paulo : « améliorer la fenêtre, pour adapter le design au reste de l'app ») : svdEditArticle enveloppé,
   mêmes champs, onglets, menus et contrôles, éléments du moteur déplacés tels quels (habArticle) : bandeau jaune (numéro, mot-clé tenu à jour, étape, chapitre),
   Mot-clé et Unité, options, onglets soulignés (.sgsa-tabs), barre en texte ; colonnes Code calc., Rem. prix et N° courant masquées si vides (menu Fonctions).
   Exemple (sgSoumExemple) : vrai document du moteur, CFC 271 Plâtrerie, marqué EXEMPLE : descriptif (6 paragraphes, 9 articles de quantité), conditions
   (rabais, escompte, TVA), 3 entreprises fictives (entités masquées de l'annuaire), prix, critères et notes, comparatif créé par le transfert du moteur
   (svcTransferDoc B → C1), entreprise proposée. Rien n'est livré d'office : créé à la demande depuis la liste. Aucun texte d'origine de catalogue.
   Soumission ouverte = présentation du devis général et du contrôle des coûts (14.11.2026 ; Paulo : « modifie le visuel de la page soumission lorsque l'on
   sélectionne un cfc, pour être identique à celui de devis général ou contrôle des coûts ») : bandeau jaune (numéro du projet, « Soumission · stade · statut »,
   CFC et lot, projet, maître de l'ouvrage, version, modification ; « ‹ Soumissions du projet » à droite), chiffres (devis général du lot, appel d'offres et dépôt des offres,
   entreprises, offre proposée, écart au devis, contrat, métré), onglets = étapes de l'arbre (SV_TREE ; le menu de gauche est masqué, il sert toujours), puis la
   ligne des éléments de l'étape (Éditer, Documents, Négociation…) avec à droite le plein écran du devis (toute la soumission, Échap ; celui du moteur, limité au
   tableau, est masqué). Le parcours à carrés et la barre
   « ‹ Liste · Fichier · Paramètres » sont retirés (⌘S enregistre toujours ; « Paramètres » revient si une de ses commandes est livrée). Étape sans contenu :
   onglet atténué. Mêmes fonctions, mêmes données.
   Écrans Documents des étapes : mis à la mise en forme des documents du devis par le bloc 53 (sg3_soum_docs.js, 15.11.2026).
   Styles <style id="sgsm-css">, classes sgsm-*. Débogage : window.SGSM. */
(function(){
if(typeof svDomain!=='function'||typeof svEditor!=='function'||!window.SGSV||!window.SGSV.outils) return;
const {monter,tete,kpi,btn,lien,menuSous,E,IC,pl,trouve,moT,peut,css}=SGSV.outils;
const CSS=`
.sgsm-tb tr[data-a]{cursor:pointer}
.sgsm-tb tr.supp td{opacity:.5}
.sgsm-note{font-size:12px;color:var(--s-gris);margin-top:10px}
.sgsm-ed{flex:1 1 auto;display:flex;flex-direction:column;min-height:0;height:100%;overflow:hidden;background:#fff}
.sgsm-ed.sgsm-plein{position:fixed;inset:0;z-index:800;height:auto;padding-top:8px}
.sgsm-ed.sgsm-plein>.sgsm-tete{display:none}
.sgsm-ed.sgsm-plein .sgsm-kp .nx-kpi{padding:4px 12px 6px 0}
.sgsm-ed.sgsm-plein .sgsm-kp .nx-kpi .v{font-size:clamp(11px,calc(2.1cqi - 2px),17px);margin-top:2px}
.sgsm-ed.sgsm-plein .sgsm-kp .nx-kpi .s{display:none}
.sgsm-tete{flex:none;padding:8px 24px 0}
.sgsm-tete .sgfh-tete{margin:0;padding:10px 18px}
.sgsm-tete .sgfh-ini{font-size:28px;white-space:nowrap}
.sgsm-tete .sgfh-nm{min-width:0}
.sgsm-tete .sgfh-nm h2{font-size:20px}
.sgsm-tete .sgsv-hact{align-items:center}
.sgsm-ro{font-size:12px;color:var(--s-gris)}
.sgsm-kp{flex:none;margin:0 24px;grid-template-columns:none;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);border-top:0;container-type:inline-size}
.sgsm-kp .nx-kpi{padding:10px 12px 10px 0;margin-right:12px;min-width:0}
.sgsm-kp .nx-kpi .v{font-size:clamp(11px,calc(2.1cqi - 2px),22px);margin-top:5px;white-space:nowrap;font-variant-numeric:tabular-nums}
.sgsm-kp .nx-kpi .l,.sgsm-kp .nx-kpi .s{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgsm-kp .nx-kpi .s{margin-top:3px}
.sgsm-kp .nx-kpi .v.pos{color:var(--s-rouge)}
.sgsm-kp .nx-kpi .v.neg{color:#4E6B0F}
.sgsm-ong{flex:none;margin:0 24px;border-bottom:1px solid var(--s-filet);display:flex;align-items:center;gap:12px}
.sgsm-ong>.sg-onglets{flex:1 1 auto;min-width:0;margin:0;border:0;gap:0 16px;flex-wrap:wrap;overflow:visible}   /* dix étapes : 16 px entre les onglets (20 dans le devis) pour tenir sur une ligne dès 1040 px */
.sgsm-ong .sg-onglets button{font-size:13.5px}
.sgsm-ong .sg-onglets button.vide:not(.on){opacity:.55}
.sgsm-ong .sg-onglets button.vide:not(.on):hover{opacity:1}
.sgsm-ong .sg-onglets button:disabled{opacity:.4;cursor:default}
html[data-visuel="papier"] .sgsm-ong>.sg-onglets{row-gap:0!important}html[data-visuel="brume"] .sgsm-ong>.sg-onglets{row-gap:6px!important}   /* visuels à l'essai : dix onglets plus larges, sur deux lignes serrées */
.sgsm-sub{flex:none;margin:0 24px;padding:4px 0 0;min-height:36px;display:flex;align-items:center;flex-wrap:wrap;gap:2px 16px}
.sgsm-niv{display:flex;align-items:center;flex-wrap:wrap;gap:6px 16px;font-size:12px;color:var(--s-gris)}
.sgsm-niv button{border:0;background:none;padding:2px 0 3px;font:inherit;font-size:12.5px;color:var(--s-gris);cursor:pointer;white-space:nowrap}
.sgsm-niv button:hover{color:var(--s-noir)}
.sgsm-niv button.on{color:var(--s-noir);font-weight:700;box-shadow:inset 0 -2px 0 var(--s-nuit)}
.sgsm-niv button:disabled{color:#b9b9b6;cursor:default}
.sgsm-dr{margin-left:auto;display:flex;align-items:center;gap:2px}
.sgsm-dr .ib{border:0!important;background:transparent!important;box-shadow:none!important;border-radius:0!important;height:32px;padding:0 9px;font-size:12.5px;font-weight:700;color:var(--s-noir)}
.sgsm-dr .ib:hover{background:var(--s-jaune3)!important}
.sgsm-dr .ib.on{box-shadow:inset 0 -2px 0 var(--s-nuit)!important}
.sgsm-dr .ib .lb{display:inline!important}
.sgsm-ed>.ph2{display:none!important}
.sgsm-ed>.cols{flex:1 1 auto;min-height:0;padding:0 24px 12px;gap:0}
.sgsm-ed>.cols>.col:first-child{display:none!important}
.sgsm-ed .col.fill .ph2 .ib[title="Plein écran"],.sgsm-ed .col.fill .ph2 .ib[title^="Quitter le plein"]{display:none!important}
.sgsm-ed .col.fill .ph2 .sgcp-aide{flex:1 1 300px}   /* aide au clavier au bout de la barre : à la ligne si la place manque, plutôt qu'écrasée (« Q… ») */
@media (max-height:860px){.sgsm-tete .sgfh-meta{display:none}.sgsm-tete .sgfh-tete{padding:6px 14px}.sgsm-tete .sgfh-ini{font-size:22px}.sgsm-tete .sgfh-nm h2{font-size:17px}.sgsm-tete .sgfh-nm .lb{margin:0}.sgsm-kp .nx-kpi{padding:6px 12px 6px 0}.sgsm-kp .nx-kpi .v{font-size:clamp(11px,calc(2.1cqi - 2px),18px);margin-top:3px}.sgsm-kp .nx-kpi .s{display:none}.sgsm-sub{min-height:32px;padding-top:2px}}
.sgsm-ed .col.fill{border:0!important;background:#fff!important;box-shadow:none!important;min-width:0}
.sgsm-ed .pane{border:0!important;background:#fff!important;box-shadow:none!important}
.sgsm-ed .col.fill .ph2,.sgsm-ful .ph2{flex-wrap:wrap;height:auto!important;min-height:40px;row-gap:2px;column-gap:2px;padding:0 0 6px;border:0!important;background:transparent!important}
.sgsm-ed .col.fill .ph2 .ib,.sgsm-ful .ph2 .ib{border:0!important;background:transparent!important;box-shadow:none!important;border-radius:0!important;height:34px;padding:0 9px;font-size:12.5px;font-weight:700;color:var(--s-noir)}
.sgsm-ed .col.fill .ph2 .ib:first-child{padding-left:0}
.sgsm-ed .col.fill .ph2 .ib:hover,.sgsm-ful .ph2 .ib:hover{background:var(--s-jaune3)!important}
.sgsm-ed .col.fill .ph2 .ib:disabled{color:#b9b9b6}
.sgsm-ed .col.fill .ph2 .cnt{font-size:12px;color:var(--s-gris)}
.sgsm-ed table.g thead th{background:#fff!important;border:0!important;border-bottom:2px solid var(--s-noir)!important;font-size:11px;font-weight:700;color:var(--s-gris)!important;padding:8px!important;height:auto!important}
.sgsm-ed table.g tbody td{border:0!important;border-bottom:1px solid var(--s-filet)!important;height:34px;padding:0 8px!important;font-size:12.5px}
.sgsm-ed table.g tbody tr:hover td{background:var(--s-jaune3)!important}
.sgsm-ed table.g tbody tr.on td{background:var(--s-jaune2)!important;color:var(--s-noir)!important}
.sgsm-ed .empty{color:var(--s-gris);text-align:left;padding:18px 0;font-size:12.5px}
.sgsm-tot{background:#fff!important;border:0!important;border-top:2px solid var(--s-noir)!important;padding:10px 0 2px!important;font-size:12.5px;gap:6px 22px!important}
.sgsm-tot b{font-size:15px;font-weight:700;margin-left:2px}
.sgsm-tot .ib{border:0!important;background:transparent!important;box-shadow:none!important;font-weight:700;font-size:12.5px;color:var(--s-nuit);height:28px}
.ov:has(>.dlg.sgsa-dlg){padding-top:4vh}
.dlg.sgsa-dlg{width:min(1040px,94vw)!important;max-height:92vh}
.dlg.sgsa-dlg>.tt{display:none}
.dlg.sgsa-dlg>.bd{padding:0}
.sgsa .sgfh-tete{margin:0;border-top:0;padding:14px 24px}
.sgsa .sgfh-ini{font-size:26px;white-space:nowrap}
.sgsa .sgfh-nm h2{font-size:20px}
.sgsa-ch{display:grid;grid-template-columns:minmax(0,1fr) 180px auto;gap:8px 18px;align-items:end;padding:14px 24px 8px}
.sgsa-ch label.f{display:flex;flex-direction:column;gap:4px;font-size:11px;font-weight:700;color:var(--s-gris);min-width:0}
.sgsa-ch input.inp,.sgsa-ch select.inp{width:100%!important;height:34px;box-sizing:border-box;border:1.5px solid var(--s-noir)!important;border-radius:0!important;background:#fff;font-size:13px;font-weight:400;color:var(--s-noir)}
.sgsa-ch input.inp:disabled{background:var(--s-nuit3);color:var(--s-gris)}
.sgsa-ch .ib{height:34px;border:1.5px solid var(--s-noir)!important;border-radius:0!important;background:#fff!important;box-shadow:none!important;font-size:12.5px;font-weight:700;color:var(--s-noir);padding:0 10px}
.sgsa-ch .ib:hover{background:var(--s-jaune3)!important}
.sgsa-op{grid-column:1/-1;display:flex;gap:4px 22px;flex-wrap:wrap;font-size:12.5px;color:var(--s-noir)}
.sgsa-op label{display:inline-flex;gap:6px;align-items:center;cursor:pointer}
.sgsa-main{display:block!important;padding:0 24px 16px}
.sgsa-main>.sgsa-tabs{display:flex!important;flex-direction:row!important;flex:none!important;width:auto!important;gap:24px!important;border-bottom:1px solid var(--s-filet);margin-bottom:12px}
.sgsa-tabs>div{display:none}
.sgsa-tabs .btn{border:0!important;background:none!important;box-shadow:none!important;border-radius:0!important;padding:10px 0 9px!important;margin:0 0 -1px;font-size:13px;font-weight:400;color:var(--s-gris)!important;border-bottom:3px solid transparent!important;min-height:0;height:auto}
.sgsa-tabs .btn:hover{color:var(--s-noir)!important}
.sgsa-tabs .btn.pri{color:var(--s-noir)!important;font-weight:700;border-bottom-color:var(--s-nuit)!important}
.sgsa-hote{min-height:300px!important}
.sgsa-hote .ib{border:0!important;background:transparent!important;box-shadow:none!important;border-radius:0!important;height:32px;padding:0 9px;font-size:12.5px;font-weight:700;color:var(--s-noir)}
.sgsa-hote .ib:first-child{padding-left:0}
.sgsa-hote .ib:hover{background:var(--s-jaune3)!important}
.sgsa-hote .ib:disabled{color:#b9b9b6}
.sgsa-hote>div>div:first-child>b{font-size:15px}
.sgsa-hote div[style*="max-height"]{border:0!important;border-top:0!important}
.sgsa-hote table.g thead th{background:#fff!important;border:0!important;border-bottom:2px solid var(--s-noir)!important;font-size:11px;font-weight:700;color:var(--s-gris)!important;padding:8px!important;height:auto!important;white-space:nowrap}
.sgsa-hote table.g tbody td{border:0!important;border-bottom:1px solid var(--s-filet)!important;padding:6px 8px!important;font-size:12.5px;height:auto;vertical-align:middle}
.sgsa-hote table.g tbody tr.svd-on td{background:var(--s-jaune3)!important;color:var(--s-noir)}
.sgsa-hote table.g tbody tr:hover td{background:var(--s-jaune3)!important}
.sgsa-hote table.svd-in td[style*="cursor: pointer"]{color:var(--s-nuit)!important;font-weight:700}
.sgsa-hote table.svd-in input.inp{height:30px!important;border:1.5px solid var(--s-noir)!important;border-radius:0!important;background:#fff!important;font-size:13px;font-variant-numeric:tabular-nums}
.sgsa-hote table.svd-in input.inp:disabled{background:var(--s-nuit3)!important;border-color:var(--s-nuit3)!important;color:var(--s-noir)}
.sgsa-hote textarea.inp{border:1.5px solid var(--s-noir)!important;border-radius:0!important}
.sgsa-hote select.inp{height:32px;border:1.5px solid var(--s-noir)!important;border-radius:0!important;background:#fff}
.sgsa-hote label{display:inline-flex;gap:6px;align-items:center;font-size:12.5px;cursor:pointer}
html .svd-tb{width:100%;border-collapse:collapse;font-size:12.5px}
html .svd-tb th{background:#fff;font-size:11px;font-weight:700;color:var(--s-gris);padding:8px;border-bottom:2px solid var(--s-noir);z-index:2}
html .svd-tb td{padding:6px 8px;border-bottom:1px solid var(--s-filet);line-height:1.35}
html .svd-tb tr:nth-child(even) td,html .svd-tb tr:nth-child(odd) td{background:#fff}
html .svd-tb tbody tr:hover td{background:var(--s-jaune3)}
html .svd-tx{white-space:normal;font-family:inherit;font-size:12.5px;line-height:1.4}
html .svd-tb tr.svd-ch td{background:var(--s-nuit3)!important;border-top:0;font-weight:700;font-size:13px}
html .svd-tb tr.svd-g td{background:var(--s-nuit3)!important}
html .svd-tb tr.svd-n1 td{padding-top:12px}
html .svd-tb tr.svd-n1 .svd-tx{font-weight:700;font-size:13px}
html .svd-tb tr.svd-n1 td:first-child{font-weight:700}
html .svd-tb tr.svd-n2 .svd-tx{font-weight:700}
html .svd-tb tr.svd-q td,html .svd-tb tr.svd-sub td{color:var(--s-noir)}
html .svd-tb tr.svd-q td .svd-q{background:none;padding:0}
html .svd-tb .svd-q.svd-qm{background:var(--s-nuit3);padding:0 3px}
html .svd-tb tr.svd-t td{background:#fff!important;color:var(--s-noir);font-weight:700;border-top:2px solid var(--s-noir);border-bottom:0}
html .svd-tb tr.svc-e td{font-size:12px;padding-top:3px;padding-bottom:3px;color:var(--s-gris)}
html .svd-tb tr.on td{background:var(--s-jaune2)!important;color:var(--s-noir)!important}
html .svd-tb tr.on td:first-child{box-shadow:inset 3px 0 0 var(--s-nuit)}
html .svd-tb tr.on td span{color:inherit!important}
.sgsm-ed table.g tbody tr.on td span{color:inherit!important;background:transparent!important}
html .svc-prop{color:#4f7d10!important}
`;
const cssM=()=>{ css(); if(!document.getElementById('sgsm-css')){ const s=document.createElement('style'); s.id='sgsm-css'; s.textContent=CSS; document.head.appendChild(s); } };
const num2=n=>{ try{ return num(n); }catch(_){ return String(n); } };
const contenu=d=>{ const S=DS.get('soumission',d.ID); try{ return S?svNorm(JSON.parse(JSON.stringify(S))):null; }catch(_){ return null; } };
/* fiche d'une soumission pour la liste : entreprises, proposée, offre nette */
function resume(d){ const S=DS.get('soumission',d.ID), L=((S&&S.entreprises)||[]).filter(e=>+e.contactId>0), pr=L.find(e=>e.proposee)||null, Dt=pr&&((S.travail&&S.travail.modifie&&(S.travail.detail||{})[pr.contactId])||pr.detail), net=Dt&&Dt.offre?+((Dt.negociee||{}).net)||+Dt.offre.net||0:0;
  let nomP=''; if(pr){ const c=DS.get('contact',pr.contactId); nomP=pr.abreviation||(c&&c.NAME1)||''; } return {n:L.length,nomP,net,et:(S&&S.etape)||'B',mode:S&&S.mode}; }
/* colonnes de la liste (bloc 57, catalogues « soum » / « soumg », 15.11.2026) : en-tête de la soumission (champs de l'ancien logiciel) et résumé calculé
   (entreprises, entreprise proposée, offre nette) ; contexte x.Rs = résumés déjà calculés pour la liste */
const catSoum=()=>{ if(SGTAB.def.soum) return; const rs=(d,x)=>(x&&x.Rs&&x.Rs.get(d.ID))||resume(d);
  const C=Object.assign(sgtabColsDoc({statut:d=>SV_STATE[d.STATECODE]??''}),{
    cfc:{t:'CFC',l:'Numéro CFC du lot',cat:'Document',nw:1,f:d=>'<b>'+E(d.BKP||'—')+'</b>',v:d=>d.BKP||''},
    lot:{t:'Lot',l:'Désignation du lot',cat:'Document',w:180,f:(d,x)=>{ const r=rs(d,x); return E(d.AWARDINGTEXT||'(sans titre)')+(r.mode==='descriptif'?' <span class="nx-tag">Descriptif</span>':'')+(d.LOCKUSERID?' <span title="'+E('Ouvert par '+d.LOCKUSERID)+'">'+IC('lock')+'</span>':''); },v:d=>d.AWARDINGTEXT||''},
    forme:{t:'Forme',l:'Soumission par articles ou sous forme de descriptif',cat:'Document',nw:1,v:(d,x)=>rs(d,x).mode==='descriptif'?'Descriptif':'Articles'},
    stade:{t:'Stade',cat:'Document',nw:1,v:d=>SV_STADE_L[d.DOCUMENTSTATECODE]??''},
    ent:{t:'Entreprises',l:'Entreprises consultées',cat:'Offres',r:1,v:(d,x)=>String(rs(d,x).n||'—')},
    prop:{t:'Proposée',l:'Entreprise proposée',cat:'Offres',nw:1,v:(d,x)=>rs(d,x).nomP||'—'},
    net:{t:'Offre nette CHF',l:'Offre nette de l’entreprise proposée (CHF)',cat:'Offres',r:1,nw:1,v:(d,x)=>{ const r=rs(d,x); return r.net?num2(r.net):'—'; }}});
  C.version.t='Version'; C.version.f=d=>E(d.VERSION||''); C.version.w=0; C.version.nw=1;
  sgtabDef('soum',{titre:'Soumissions',std:['cfc','lot','version','stade','statut','ent','prop','net','modifie','par'],cat:C});
  sgtabDef('soumg',{titre:'Soumissions · tous les projets',std:['projet','cfc','lot','version','stade','statut','ent','prop','net','modifie','par'],cat:C}); };
const SOUM={
  rendre(I){ catSoum(); const p=I.p, u=I.u, G=!!p.GLOBAL, pr=d=>DS.get('project',d.PROJECT_ID)||{}, tous=(G?sgDocsPermis(DS.all('devisdocument')):DS.by('devisdocument','PROJECT_ID',p.ID)).filter(d=>!G||!u.mine||svIsMine(d)), vivant=tous.filter(d=>!+d.ISMARKEDASDELETED), base=u.supp?tous:vivant, st=u.stade??null;
    const R=base.filter(d=>(st==null||+d.DOCUMENTSTATECODE===st)&&trouve(u.q,d.BKP,d.AWARDINGTEXT,d.VERSION,d.NOTE,d.USERID,G?pr(d).NUMBER:'',G?pr(d).TITLE:'')).sort((a,b)=>G?cmp(pr(b).NUMBER,pr(a).NUMBER)||cmp(a.BKP,b.BKP):cmp(a.BKP,b.BKP)||cmp(b.CHANGEDDATE,a.CHANGEDDATE));
    I.R=R; const Rs=new Map(base.map(d=>[d.ID,resume(d)])), stades=SV_STADE.filter(([c])=>base.some(d=>+d.DOCUMENTSTATECODE===c)), adj=[2,3,4,5,6], nAdj=vivant.filter(d=>adj.includes(+d.DOCUMENTSTATECODE)).length, ent=vivant.reduce((n,d)=>n+Rs.get(d.ID).n,0), tot=vivant.reduce((n,d)=>n+Rs.get(d.ID).net,0), mo=moT(p);
    const ec=sgChantierModifiable(p), acts=(ec?btn('new','Nouvelle soumission','plus',1):'')+sgtabBoutons(btn)+'<button class="nx-btn" data-a="menu" title="Autres actions" aria-label="Autres actions">⋯</button>'; I.Rs=Rs;
    const teteP=G?tete('AO','Soumissions','Appels d’offres',pl(vivant.length,'lot')+' · tous les projets',acts):tete(p.NUMBER||'','Soumissions',p.TITLE||'',[mo?'Maître de l’ouvrage : '+mo:'',pl(vivant.length,'lot')].filter(Boolean).join(' · '),acts);
    if(!vivant.length&&!u.supp) return '<div class="sgsv">'+teteP+'<div class="sgsv-vide"><b>Aucune soumission pour ce projet.</b><br>Une soumission suit un lot (CFC) de l’appel d’offres jusqu’au contrat : descriptif, entreprises, offres, comparatif, adjudication.'+(ec?'<div class="acts">'+btn('new','Nouvelle soumission','plus',1)+(G?'':btn('ex','Créer un exemple (CFC 271 Plâtrerie)'))+'</div>':'')+'</div></div>';
    return '<div class="sgsv">'+teteP
      +'<div class="nx-kpis sgsv-kp">'+kpi('Soumissions',String(vivant.length),'lots du projet')+kpi('En appel d’offres',String(vivant.filter(d=>[0,11].includes(+d.DOCUMENTSTATECODE)).length),'')+kpi('Proposés ou adjugés',String(nAdj),'')+kpi('Entreprises',String(ent),'consultées')+kpi('Offres proposées',num2(tot)+'<small>CHF</small>','net, entreprises proposées')+'</div>'
      +'<div class="sgsv-fil">'+(G?[['0','Toutes'],['1','Mes soumissions']].map(([v,t])=>'<button data-a="mine" data-v="'+v+'" class="'+((+v===1)===!!u.mine?'on':'')+'">'+t+'</button>').join('')+'<span style="width:10px"></span>':'')+(stades.length>1?[['','Tous'],...stades].map(([c,t])=>{ const v=c===''?null:c; return '<button data-a="stade" data-c="'+c+'" class="'+(v===st?'on':'')+'" aria-pressed="'+(v===st)+'">'+E(t)+'</button>'; }).join(''):'')
      +'<span class="dr"><input class="inp" data-q type="search" style="width:240px" placeholder="Rechercher une soumission" aria-label="Rechercher une soumission" value="'+E(u.q||'')+'"></span></div>'
      +(R.length?sgtabTableau(G?'soumg':'soum',R,{Rs},d=>' data-a="open" data-d="'+nxE(d.ID)+'"'+(+d.ISMARKEDASDELETED?' class="supp"':''),'sgsm-tb')
        :'<p class="sgsv-rien">Aucune soumission trouvée.</p>')+'</div>'; },
  action(I,a,t){ const p=I.p, u=I.u, d=t.dataset.d?DS.get('devisdocument',t.dataset.d):null;
    if(sgtabActionListe(p.GLOBAL?'soumg':'soum',I,a,t,()=>({titre:'Soumissions',p:p.GLOBAL?null:p,ctx:{Rs:I.Rs},lb:'Appels d’offres · Documents',type:'Soumissions',sous:p.GLOBAL?'Tous les projets':'',meta:[['Projets',p.GLOBAL?'Tous':(p.NUMBER||'')],['Recherche',u.q?'« '+u.q+' »':'']]}))) return;
    if(a==='new'){ if(p.GLOBAL) pickProject('Choix de l’affaire',q=>svNew(q),sgChantierModifiable); else svNew(p); } else if(a==='ex') sgSoumExemple(p);
    else if(a==='mine'){ u.mine=t.dataset.v==='1'; u.stade=null; I.dessiner(); }
    else if(a==='open'){ if(d) ouvrirDoc(d,p); }
    else if(a==='stade'){ u.stade=t.dataset.c===''?null:+t.dataset.c; I.dessiner(); }
    else if(a==='menu') menuSous(t,[{t:'Afficher les documents supprimés',chk:!!u.supp,fn:()=>{ u.supp=!u.supp; I.dessiner(); }},...(p.GLOBAL||!sgChantierModifiable(p)?[]:['-',{t:'Créer un exemple (CFC 271 Plâtrerie)',fn:()=>sgSoumExemple(p)}]),
      '-',{t:'Copier le tableau',fn:()=>sgtabCopie(I.box)},{t:'Exporter le tableau dans un fichier CSV …',fn:()=>sgtabCsv(p.GLOBAL?'soumg':'soum',I.R||[],{Rs:I.Rs},'soumissions')}]); },
  ctx(I,t,e){ if(t.dataset.a!=='open') return false; const d=DS.get('devisdocument',t.dataset.d), p=I.p; if(!d) return false;
    sgMenuAt(e.clientX,e.clientY,[{t:'Ouvrir la soumission',fn:()=>ouvrirDoc(d,p)},...(sgChantierModifiable(DS.get('project',d.PROJECT_ID))?[{t:'Modifier l’en-tête…',fn:()=>svEditDoc(null,d)},{t:'Dupliquer',fn:()=>svDuplicate(d)},'-',{t:'Supprimer…',danger:true,fn:()=>svDelete(d)}]:[])]); return true; } };
/* ouvrir depuis la page du projet : « ‹ Liste » y revient */
const ouvrirDoc=d=>svOpenDoc(d.ID);
const od0=svOpenDoc; svOpenDoc=async function(id){ const v=VIEW&&VIEW.id, a=VIEW&&VIEW.arg; await od0(id); if(v==='nx-pdom'&&SV_UI.open===+id) SV_UI.back={view:v,arg:a}; };
svDomain=function(C,top,pane,p){ monter(C,p,'soumission',[...SV_NEED,'project'],SOUM); };
/* Appels d'offres (vue soum, sans document ouvert) : même page, tous les projets */
if(VIEWS.soum){ const r0=VIEWS.soum.render; VIEWS.soum.render=function(m,arg){ if(SV_NEED.some(t=>!DS.loaded.has(t))||(SV_UI.open!=null&&DS.get('devisdocument',SV_UI.open))) return r0.call(this,m,arg);
  SV_UI.open=null; this.L=null; monter(m,{ID:'tous',GLOBAL:1,NUMBER:'',TITLE:''},'soumg',[...SV_NEED,'project'],SOUM); }; }

/* ── soumission ouverte : même présentation que le devis général et le contrôle des coûts (14.11.2026) ──
   Les éléments du moteur restent : sa barre (masquée) et son arbre (masqué, redessiné à
   chaque étape) ; un onglet ou un élément appelle X.go(clé), comme un clic dans l'arbre. */
const uni=(S,k)=>(S.unites&&S.unites[k]&&S.unites[k].chapitres)||[];
const ED={plein:false,box:null,id:null};
const parseM=x=>{ const t=String(x==null?'':x).replace(/[^0-9.,-]/g,'').replace(/,(\d{1,2})$/,'.$1').replace(/,/g,''), v=parseFloat(t); return isFinite(v)?v:0; };
const signe=v=>(v>0.005?'+':'')+num2(v), clsE=v=>v>0.005?'pos':v<-0.005?'neg':'', pc=(a,b)=>b?(Math.round(a/b*1000)/10).toFixed(1)+' %':'';
const entsDe=S=>(S.entreprises||[]).filter(e=>+e.contactId>0);
/* net d'une entreprise : comparatif choix des articles s'il a été modifié, sinon comparatif des offres (négocié s'il existe), sinon comparatif bref */
const netEnt=(S,e)=>{ const T=S.travail&&S.travail.modifie&&(S.travail.detail||{})[e.contactId], D=T||e.detail||{}, n=+((D.negociee||{}).net)||+((D.offre||{}).net)||0; if(n) return n;
  try{ return (+svbNeg(e).net||0)||(+svbOff(e).net||0); }catch(_){ return 0; } };
const netUnite=(S,et)=>{ try{ return uni(S,et).length?+svdTotals(S,et).net||0:0; }catch(_){ return 0; } };
function chiffres(X){ const S=X.S, des=S.mode==='descriptif', ao=S.appelOffres||{}, Le=entsDe(S), dg=parseM(ao.montantDG), pr=Le.find(e=>e.proposee)||null, net=pr?netEnt(S,pr):0, ec=dg&&net?net-dg:null;
  const nA=uni(S,'B').reduce((n,c)=>n+(c.articles||[]).filter(a=>(a.quantites||[]).length).length,0), nD=((S.descriptif||{}).blocs||[]).filter(b=>b.t==='pu'&&b.x).length, nO=Le.filter(e=>netEnt(S,e)).length, n1=des?nD:nA;
  let nomP=''; if(pr){ const c=DS.get('contact',pr.contactId); nomP=pr.abreviation||(c&&c.NAME1)||''; }
  let peutDG=false; try{ peutDG=!X.ro&&svCanEdit(X.doc)&&typeof svDlgMontantDG==='function'; }catch(_){}
  const K=[kpi('Devis général',dg?num2(dg):'—',dg?'montant du lot':(peutDG?lien('dg','définir','Saisir le montant du devis général pour ce lot'):''),'','Montant du devis général pour ce lot'),
    kpi('Appel d’offres',n1?E(pl(n1,des?'ligne':'article')):'—',E(ao.dateDepot?'dépôt le '+dfrT(ao.dateDepot):n1?(des?'descriptif':'date de dépôt à fixer'):'descriptif à écrire'),'',des?'Lignes du descriptif de l’appel d’offres ; date de dépôt des offres':'Articles de l’appel d’offres qui portent une quantité ; date de dépôt des offres'),
    kpi('Entreprises',Le.length?String(Le.length):'—',Le.length?(nO?pl(nO,'offre'):'offres à saisir'):'à choisir','','Entreprises consultées ; offres dont le montant est saisi'),
    kpi('Offre proposée',net?num2(net):'—',pr?E(nomP||'entreprise proposée'):'aucune entreprise proposée','','Montant net de l’offre de l’entreprise proposée (négocié s’il existe)'),
    kpi('Écart au devis',ec==null?'—':signe(ec),ec==null?'':pc(ec,dg)+' du devis général',ec==null?'':clsE(ec),'Offre proposée moins devis général du lot : positif = dépassement (rouge), négatif = économie (vert)')];
  if(!des){ const ct=uni(S,'D').length>0, me=uni(S,'I').length>0, nd=netUnite(S,'D'), ni=netUnite(S,'I');
    K.push(kpi('Contrat',ct?num2(nd):'—',ct?'net':'après l’adjudication','','Montant net du contrat (étape Contrat)'),kpi('Métré',me?num2(ni):'—',me?(nd?pc(ni,nd)+' du contrat':'net'):'pendant les travaux','','Montant net du métré (étape Métré), part du contrat')); }
  return K.join(''); }
/* étape encore sans contenu (onglet atténué) ; élément ouvert par l'onglet d'une étape : « Éditer » (Soumission, Descriptif) */
const etVide=(S,st)=>{ try{ if(st.k==='tender') return false; if(st.k==='tendering') return !entsDe(S).length;
  if(st.k==='offerOverview') return !entsDe(S).some(e=>(+svbOff(e).net||0)||(+svbNeg(e).net||0)); return st.etape?!uni(S,st.etape).length:false; }catch(_){ return false; } };
const noeudOk=k=>typeof svNodeFn(k)==='function';
const noeudPrincipal=st=>{ const x=st.subs.find(x=>/Edit$/.test(x[0])&&noeudOk(x[0]))||st.subs.find(x=>noeudOk(x[0])); return x?x[0]:null; };
addEventListener('keydown',e=>{ const B=ED.box; if(e.key!=='Escape'||!ED.plein||!B||!B.isConnected||e.defaultPrevented||document.querySelector('.ov,.sg-visu,.menu')) return; const a=document.activeElement;
  if(a&&(a.isContentEditable||/INPUT|TEXTAREA|SELECT/.test(a.tagName))) return; e.preventDefault(); B._plein(false); },true);   /* capture : une fenêtre ouverte se ferme d'abord, sans quitter le plein écran */
function habiller(m,id){ const X=SV_UI.ed&&SV_UI.ed.X, d=DS.get('devisdocument',id); if(!X||!d) return; cssM();
  const p=DS.get('project',d.PROJECT_ID)||{}, bar=m.querySelector(':scope>.ph2'), body=m.querySelector(':scope>.cols'); if(!bar||!body||body.children.length<2) return;   /* écran inattendu : celui du moteur reste */
  const el=(t,c)=>{ const e=document.createElement(t); if(c) e.className=c; return e; };
  /* enveloppe : #main sert à tous les écrans, il ne porte jamais la classe ; m.innerHTML='' de go() retire tout */
  const box=el('div','sgsm-ed'); box.append(...m.childNodes); m.append(box);
  const hd=el('div','sgsm-tete'), kp=el('div','nx-kpis sgsm-kp'), ong=el('div','sgsm-ong'), ongL=el('div','sg-onglets'), sub=el('div','sgsm-sub'), subL=el('div','sgsm-niv'), dr=el('div','sgsm-dr');
  ong.append(ongL); sub.append(subL,dr); box.prepend(hd,kp,ong,sub);
  /* à droite de la ligne des éléments : plein écran (et « Paramètres » du moteur, déplacé tel quel, quand il sert) */
  const B=[...bar.querySelectorAll(':scope>button.ib')], bDe=l=>B.find(b=>b._sgB&&b._sgB.label===l);
  const hab=(b,ic,t,ti)=>{ if(!b) return null; const sp=b.querySelector('span:not(.dd)'); if(sp){ sp.className='lb'; if(t) sp.textContent=t; } if(ic&&!b.querySelector('svg')) b.insertAdjacentHTML('afterbegin',IC(ic)); if(ti) b.title=ti; return b; };
  const bPlein=ibtn({i:'plein',t:'Plein écran',fn:()=>box._plein(!ED.plein)}); bPlein.classList.add('sgsm-pl');
  box._plein=v=>{ ED.plein=!!v; ED.box=box; box.classList.toggle('sgsm-plein',ED.plein); bPlein.classList.toggle('on',ED.plein); const g=bPlein.querySelector('svg'); if(g&&typeof nxSvg==='function') g.outerHTML=nxSvg(ED.plein?'pleinq':'plein');
    bPlein.title=ED.plein?'Quitter le plein écran (Échap)':'Plein écran'; bPlein.setAttribute('aria-label',bPlein.title); };
  /* « Paramètres » du moteur (Présentation…, À la dernière version…) : montré seulement si l'une de ses commandes existe (aucune n'est livrée : le menu n'avait qu'une entrée grisée).
     « Fichier » (Enregistrer, Fermer…) n'est pas repris, comme dans le devis et le contrôle des coûts : chaque modification est enregistrée (X.touch), « ‹ Soumissions du projet »
     ferme la soumission (svClose : contenu, entreprises de l'affaire, verrou) et ⌘S enregistre toujours. Plusieurs étapes ont leur propre bouton « Fonctions » dans leur barre. */
  dr.append(...[noeudOk('preferences')||noeudOk('toLastVersion')?hab(bDe('Paramètres'),'wrench',null,'Présentation de la soumission'):null,bPlein].filter(Boolean));
  if(typeof SVD_UI==='object'&&SVD_UI) SVD_UI.full=false;   /* plein écran du moteur (tableau seul) : remplacé par celui de la soumission */
  ED.box=box; if(ED.plein&&ED.id===id) box._plein(true); else ED.plein=false; ED.id=id;
  const fermer=()=>{ const pid=(DS.get('devisdocument',id)||d).PROJECT_ID; if(ED.plein) box._plein(false);
    if(pid!=null&&typeof NX_VIEW!=='undefined'&&NX_VIEW['nx-pdom']&&(typeof sgProjetPermis!=='function'||sgProjetPermis(pid))) SV_UI.back={view:'nx-pdom',arg:pid+'|Soumission'};   /* comme le devis : toujours la page du projet */
    svClose(); };
  hd.onclick=e=>{ if(e.target.closest('[data-a="liste"]')) fermer(); };
  kp.onclick=e=>{ if(e.target.closest('[data-a="dg"]')&&typeof svDlgMontantDG==='function') svDlgMontantDG(X); };
  ongL.onclick=e=>{ const b=e.target.closest('[data-s]'); if(!b||b.disabled) return; const st=SV_TREE.find(x=>x.k===b.dataset.s), k=st&&noeudPrincipal(st); if(k) X.go(k); };
  subL.onclick=e=>{ const b=e.target.closest('[data-n]'); if(b&&!b.disabled) X.go(b.dataset.n); };
  const maj=()=>{ const x=DS.get('devisdocument',id)||d, S=X.S, cur=svStepOf(X.node||SV_UI.node)||SV_TREE[0], mo=moT(p);
    hd.innerHTML=tete(p.NUMBER||'','Soumission'+[SV_STADE_L[x.DOCUMENTSTATECODE],SV_STATE[x.STATECODE]].filter(Boolean).map(t=>' · '+t).join(''),[x.BKP,x.AWARDINGTEXT].filter(Boolean).join(' ')||'(sans titre)',
      [p.TITLE,mo?'Maître de l’ouvrage : '+mo:'',x.VERSION?'version '+x.VERSION:'',x.CHANGEDDATE?'modifié le '+dfrT(x.CHANGEDDATE)+(x.USERID?' par '+x.USERID:''):''].filter(Boolean).join(' · '),   /* dépôt des offres : dans les chiffres */
      (X.ro?'<span class="sgsm-ro" title="'+E(SV_UI.roMsg||'Document ouvert en lecture seule')+'">Lecture seule</span>':'')+'<button class="nx-btn" data-a="liste" title="Retour aux soumissions du projet">‹ Soumissions du projet</button>');
    try{ kp.innerHTML=chiffres(X); }catch(e){ console.error(e); }
    ongL.innerHTML=SV_TREE.map(st=>{ const v=etVide(S,st); return '<button data-s="'+E(st.k)+'" class="'+(st===cur?'on':'')+(v?' vide':'')+'"'+(noeudPrincipal(st)?'':' disabled')+(v?' title="Pas encore créé"':'')+'>'+E(st.t)+'</button>'; }).join('');
    subL.innerHTML=cur.subs.map(([k,t,lot])=>'<button data-n="'+E(k)+'" class="'+(X.node===k?'on':'')+'"'+(noeudOk(k)?'':' disabled title="'+E('prévu au lot '+lot)+'"')+'>'+E(t)+'</button>').join(''); };
  /* chiffres tenus à jour pendant la saisie (prix et quantités saisis dans le tableau, sans redessin) */
  let tm=0; const plus=()=>{ clearTimeout(tm); tm=setTimeout(()=>{ if(box.isConnected&&SV_UI.ed&&SV_UI.ed.X===X) try{ kp.innerHTML=chiffres(X); }catch(_){} },500); };
  body.addEventListener('change',plus,true); body.addEventListener('input',plus,true);
  maj(); SV_UI.ed.majTete=maj; if(typeof VIEW==='object'&&VIEW) VIEW.nxTitle='Soumission · '+[d.BKP,d.AWARDINGTEXT].filter(Boolean).join(' '); }
const ed0=svEditor; svEditor=function(m,id){ ed0(m,id); habiller(m,id); };
const n0=svNodeFn; svNodeFn=function(k){ const f=n0(k); if(typeof f!=='function') return f; return function(X){ const r=f.apply(this,arguments); setTimeout(()=>{ if(SV_UI.ed&&SV_UI.ed.majTete) SV_UI.ed.majTete(); },0);
  if(X&&X.el) X.el.querySelectorAll('div[style*="background"]').forEach(d=>{ if(/245, 245, 245|f5f5f5/.test(d.getAttribute('style')||'')) d.classList.add('sgsm-tot'); }); return r; }; };   /* parcours tenu à jour à chaque étape */

/* ── descriptif : même données, présentation de l'app ── */
const TITRES_COL={p:'Art.',u:'Sous-art.',v:'Var.',s:'R',t:'Description',d:'Pièces',un:'Unité',gq:'Genre Q.',me:'Métré',qt:'Quantité',nc:'N° courant',gp:'Genre P.',pr:'Prix unitaire',mt:'Montant',tva:'TVA',rpa:'RPA',cal:'Cal'};
const LARG_COL={p:62,u:62,un:56,qt:86,pr:96,mt:108,gq:60,gp:60,nc:80,me:52,d:48,tva:48,en:210};
const SANS_ZERO=x=>String(x==null?'':x).replace(/<[^>]*>/g,'').trim().replace(/[()]/g,'')==='0.00';
const br0=svdBuildRows; svdBuildRows=function(ctx){ const R0=br0(ctx), C1=ctx.et==='C1', R=[];
  R0.forEach((r,i)=>{ const c=r.cells||{};
    if(/svd-ch/.test(r.cls||'')&&c.c!=null){ c.p=c.c; delete c.c; }
    if(/svd-a/.test(r.cls||'')){ const m=String(c.p||''), u=String(c.u||''); if(!u&&/^\d00$/.test(m)&&m!=='000') r.cls+=' svd-n1'; else if(!u&&/^\d\d0$/.test(m)&&m!=='000') r.cls+=' svd-n2';
      /* une seule ligne de quantité sans subdivision : sur la ligne de l'article */
      const q=R0[i+1], q2=R0[i+2], seul=q&&/(^| )svd-q( |$)/.test(q.cls||'')&&!/svd-sub/.test(q.cls||'')&&!(q2&&/(^| )svd-q( |$)/.test(q2.cls||'')&&String(q2.k).split('|').slice(0,4).join('|')===String(q.k).split('|').slice(0,4).join('|'));
      if(seul){ const {un,...qc}=q.cells; Object.assign(c,qc,{un:un||c.un}); q._fondue=true; if(SVD_UI.sel[ctx.et]===q.k) SVD_UI.sel[ctx.et]=r.k; } }
    if(!C1||/svd-a/.test(r.cls||'')){ if(SANS_ZERO(c.pr)) c.pr=''; if(SANS_ZERO(c.mt)) c.mt=''; }
    if(!r._fondue&&!(/svd-t/.test(r.cls||'')&&!C1&&!c.mt)) R.push(r); });
  return R; };
const co0=svdColumns; svdColumns=function(ctx){ const L=co0(ctx), R=svdBuildRows(ctx), plein=k=>R.some(r=>{ const v=(r.cells||{})[k]; return v!=null&&String(v)!==''; }), garde=new Set(['p','t']), seulA=k=>!R.some(r=>{ const v=(r.cells||{})[k]; return v&&v!=='A'; });
  return L.filter(c=>c.custom||garde.has(c.k)||(plein(c.k)&&!((c.k==='gq'||c.k==='gp')&&seulA(c.k)))).map(c=>c.k==='t'?{...c,t:TITRES_COL.t,w:''}:{...c,t:TITRES_COL[c.k]||c.t,w:LARG_COL[c.k]||c.w}); };
/* fenêtre « Editer l'article » : éléments du moteur déplacés tels quels, ses gestionnaires restent */
const TH_QP={Cal:['Code calc.','Code de calcul'],RPA:['Rem. prix','Remarque concernant le prix'],U:['Unité',''],GQ:['Genre Q.','Genre de quantité'],M:['Métré',''],'Numéro courant':['N° courant',''],GP:['Genre P.','Genre de prix'],Prix:['Prix unitaire','']};
const TH_MASQ=['Cal','RPA','Numéro courant'];
function tableQP(host){ const t=host.querySelector('table.svd-in'); if(!t||!t.tHead) return; const L=[...t.tBodies[0].rows];
  [...t.tHead.rows[0].cells].forEach((th,i)=>{ const k=th.dataset.k||th.textContent.trim(), m=TH_QP[k]; th.dataset.k=k; if(m&&th.textContent!==m[0]) th.textContent=m[0]; if(m&&m[1]) th.title=m[1];
    if(TH_MASQ.includes(k)){ const vide=L.every(r=>{ const c=r.cells[i], x=c&&c.querySelector('input'); return x?!x.value:!/[^·\s]/.test(c?c.textContent:''); }), v=vide?'none':''; if(th.style.display!==v) th.style.display=v; L.forEach(r=>{ if(r.cells[i]&&r.cells[i].style.display!==v) r.cells[i].style.display=v; }); }
    if(k==='GQ'||k==='GP') L.forEach(r=>{ const c=r.cells[i], x=c&&c.textContent.trim(), tt=(k==='GQ'?SVD_GQ_L:SVD_GP_L)[x]||''; if(c&&c.title!==tt) c.title=tt; }); }); }
function habArticle(dlg,ctx,ch,a){ const bd=dlg.querySelector('.bd'), body=bd&&bd.firstElementChild; if(!body||body.children.length<2) return; const [top,main]=body.children, K=[...top.children];
  const kw=top.querySelector('input.inp'), kwaL=K.find(x=>x.tagName==='LABEL'&&/première ligne/.test(x.textContent)), bibL=K.find(x=>x.tagName==='LABEL'&&/bibliothèque/i.test(x.textContent)), un=top.querySelector('select'), nav=K.find(x=>x.classList&&x.classList.contains('ib')), [tabs,zone]=[...main.children], host=zone&&zone.firstElementChild;
  if(!kw||!kwaL||!bibL||!un||!tabs||!host) return; cssM(); dlg.classList.add('sgsa-dlg'); dlg.style.width=''; const kwa=kwaL.querySelector('input');
  const et=(SV_DOCTYPE[ctx.et]||{}).t||'', tete0=document.createElement('div'), lieu=[ch.numero,ch.texte1].filter(Boolean).join(' ');
  tete0.className='sgfh-tete'; tete0.innerHTML='<div class="sgfh-id"><div class="sgfh-ini">'+E(svdNum(ch.numero,a.m,a.u))+'</div><div class="sgfh-nm"><div class="lb">'+E(['Article',et,lieu?'chapitre '+lieu:''].filter(Boolean).join(' · '))+'</div><h2></h2></div></div>';
  const h2=tete0.querySelector('h2'), titre=()=>{ h2.textContent=kw.value.trim()||'Mot-clé à écrire'; };
  const champ=(t,el)=>{ const l=document.createElement('label'); l.className='f'; l.append(t,el); return l; }, ch1=document.createElement('div'), op=document.createElement('div'); ch1.className='sgsa-ch'; op.className='sgsa-op';
  ch1.append(champ('Mot-clé',kw),champ('Unité',un)); if(nav){ const lb=nav.querySelector('.lb'); if(lb) lb.textContent='Navigateur des articles'; ch1.append(nav); } kwaL.lastChild.textContent=' Utiliser la première ligne du texte'; op.append(kwaL,bibL); ch1.append(op);
  const nb=document.createElement('div'); nb.className='sgsa'; main.classList.add('sgsa-main'); tabs.classList.add('sgsa-tabs'); host.classList.add('sgsa-hote'); nb.append(tete0,ch1,main); body.replaceChildren(nb);
  kw.addEventListener('input',titre); kwa.addEventListener('change',()=>setTimeout(titre,0)); tabs.addEventListener('click',()=>setTimeout(titre,0)); titre();
  new MutationObserver(()=>tableQP(host)).observe(host,{childList:true,subtree:true}); tableQP(host); }
const ea0=svdEditArticle; svdEditArticle=function(){ const n0=document.querySelectorAll('.dlg').length, r=ea0.apply(this,arguments), L=document.querySelectorAll('.dlg'); if(L.length>n0) try{ habArticle(L[L.length-1],arguments[0],arguments[1],arguments[2]); }catch(e){ console.error(e); } return r; };
const SV_LIB={tender:'Appel d’offres',tendering:'Soumissionnaires',offerOverview:'Comparatif bref',priceComparison:'Comparatif des offres',offer:'Offre',contract:'Contrat',measure:'Métré',masterTender:'Descriptif type',costEstimating:'Estimatif'};
SV_TREE.forEach(s=>{ s.t=SV_LIB[s.k]||s.t; s.subs.forEach(x=>{ if(x[1]==='Editer') x[1]='Éditer'; }); });

/* ── exemple complet : CFC 271 Plâtrerie ── */
const EX_ENT=[['Exemple Plâtrerie A SA','Pl. Ex. A','Chemin des Artisans 4','1096','Cully'],['Exemple Plâtrerie B Sàrl','Pl. Ex. B','Route du Lac 18','1095','Lutry'],['Exemple Plâtrerie C SA','Pl. Ex. C','Avenue de la Gare 7','1800','Vevey']];
const EX_ART=[  /* [m, unité, mot-clé, texte, quantité, prix de A, B, C] ; X00 = paragraphe, XY0 = sous-paragraphe */
  ['100','','Installations','Installations de chantier.'],['110','','Protections','Protections et moyens d’accès.'],
  ['111','m2','Protection des sols','Protection des sols finis par panneaux, y compris enlèvement en fin de travaux.',420,6.5,7.2,5.9],
  ['112','gl','Échafaudage roulant','Mise à disposition d’un échafaudage roulant pour toute la durée des travaux.',1,2400,1950,2800],
  ['200','','Cloisons','Cloisons en plaques de plâtre.'],['210','','Cloisons sur ossature','Cloisons sur ossature métallique, plaques de plâtre vissées, joints lissés.'],
  ['211','m2','Cloison simple 100 mm','Cloison simple, ép. 100 mm, une plaque par face, laine minérale 60 mm.',185,78,84,72],
  ['212','m2','Cloison acoustique 150 mm','Cloison double, ép. 150 mm, deux plaques par face, laine minérale 100 mm.',64,118,126,112],
  ['213','m2','Doublage de mur','Doublage de mur sur ossature, plaque hydrofuge dans les locaux humides.',96,62,59,68],
  ['300','','Plafonds','Plafonds.'],['310','','Faux-plafonds','Faux-plafonds suspendus en plaques de plâtre.'],
  ['311','m2','Faux-plafond','Faux-plafond suspendu, hauteur 200 mm, joints lissés.',240,86,92,81],
  ['312','pce','Trappe de visite','Trappe de visite 600 × 600 mm, cadre invisible.',8,185,170,210],
  ['400','','Enduits','Enduits intérieurs.'],['410','','Enduits et lissages','Enduits de fond et lissages, qualité Q3.'],
  ['411','m2','Enduit des murs','Enduit de fond et lissage des murs, y compris préparation du support.',520,34,31,37],
  ['412','m2','Lissage des plafonds','Lissage des plafonds béton, y compris pont d’adhérence.',310,28,30,26]];
const EX_CRIT=[['Prix de l\'offre',60,[5.5,4.5,5.4]],['Expérience',20,[5,4,4.5]],['Calendrier',10,[4.5,4.5,5]],['Qualité de l\'offre',10,[5,4.5,4]]];
async function sgSoumExemple(p){ const dj=DS.by('devisdocument','PROJECT_ID',p.ID).find(d=>!+d.ISMARKEDASDELETED&&/EXEMPLE/i.test(d.VERSION||''));
  if(dj){ toast('L’exemple existe déjà dans ce projet : ouvrez-le dans la liste.',true); return; }
  await DS.need(SV_NEED);
  /* entreprises fictives : entités masquées de l'annuaire (jamais de faux prix sur de vraies entreprises) */
  const ops=[], oids=DS.newIds('contactowner',3), cids=DS.newIds('contact',3), now=today();
  EX_ENT.forEach(([n,ab,rue,npa,loc],i)=>{ ops.push({t:'contactowner',id:oids[i],val:{ID:oids[i],TYPECODE:0,FORMOFADDRESS:'Société',NAME1:n,NAME2:null,ISHIDDEN:1,REMARK:'Entreprise fictive de l’exemple de soumission',CREATED:now,UPDATED:now}});
    ops.push({t:'contact',id:cids[i],val:{ID:cids[i],CONTACTOWNER_ID:oids[i],NAME1:n,SHORTLABEL:ab,STREET:rue,ZIP:npa,LOCATION:loc,LANGUAGECODE:2,CREATED:now,UPDATED:now}}); });
  const did=DS.newIds('devisdocument')[0], doc={...svNewHeader(p),ID:did,BKP:'271',AWARDINGTEXT:'Plâtrerie',VERSION:'EXEMPLE',STATECODE:1,DOCUMENTSTATECODE:2,NOTE:'Exemple créé par SUBGestion pour comprendre le module : prix et entreprises fictifs. Peut être supprimé.'};
  const S=svNewSoum(did,p.ID); Object.assign(S.appelOffres,{procedure:2,dateDepot:'2026-11-27',heureDepot:'12:00',dateOuverture:'2026-11-30',debutPreparation:'01.02.2027',debutTravaux:'15.02.2027',finTravaux:'30.04.2027',montantDG:'60000'});
  const U=S.unites.B, ch=svdNewChapter('271','Plâtrerie','', '2026'); U.date=now; const zero=ch.articles[0]; zero.motCle='Remarques préliminaires'; zero.texte=svdWrap('Les travaux comprennent la fourniture et la pose. Les prix s’entendent hors TVA. Échantillons à remettre avant exécution.');
  EX_ART.forEach(([m,un,mc,tx,qt])=>{ const a=svdNewArticle(m,'',un); a.motCle=mc; a.texte=svdWrap(tx); if(qt!=null){ const q=svdNewQP(); q.quantite=qt; a.quantites.push(q); } ch.articles.push(a); });
  svdSortChapter(ch); U.chapitres.push(ch);
  const cond=(niv,ref,genre,texte,valeur)=>Object.assign(svdCond0(niv),{ref,genre,texte,valeur}); U.conditions=[cond(1,0,1,'Rabais',-2),cond(2,1,3,'Escompte (%)',-2),cond(3,2,2,'TVA',svdVatDefault())];
  svdRecalc(S,'B');
  cids.forEach((c,i)=>{ const e=svNewEnt(c,null,EX_ENT[i][1]); e.situationOffre='Offre reçue'; e.indications.dateOffre='2026-11-26'; e.indications.numeroOffre='OF-'+(101+i); S.entreprises.push(e); });
  S.entreprises[0].proposee=true; S.entreprises.forEach((e,i)=>{ e.rang=i; });
  S.criteres=EX_CRIT.map(([nom,coefficient,N])=>({nom,coefficient,notes:N.map((note,i)=>({contactId:cids[i],note,remarque:''})),sousCriteres:[]}));
  const tr=svcTransferDoc(S,'B','C1'); if(tr.err){ toast(tr.err,true); return; }
  const C=S.unites.C1, pa=new Map(EX_ART.filter(x=>x[4]!=null).map(x=>[x[0],x.slice(5)]));
  C.chapitres.forEach(c=>c.articles.forEach(a=>{ const P=pa.get(a.m); if(!P) return; a.quantites.forEach(q=>(q.prixEntreprises||[]).forEach(x=>{ const i=cids.indexOf(x.contactId); if(i>=0){ x.prix=P[i]; x.gp='A'; } })); }));
  const eA=S.entreprises[0].detail.offre.conditions; if(eA[0]) eA[0].valeur=-3;
  svcRecalcAll(S); S.etape='C1'; S.dernierNoeud='C1';
  ops.push({t:'devisdocument',id:did,val:doc},{t:'soumission',id:did,val:S});
  await DS.commit(ops); toast('Exemple créé : CFC 271 Plâtrerie.'); ouvrirDoc(doc,p); }
window.sgSoumExemple=sgSoumExemple;
window.SGSM={resume,habiller,chiffres,ed:ED};
})();

/* ═══ SOUMISSIONNAIRES ▸ Éditer : SUIVI DES OFFRES (07.11.2026 ; Paulo : « dans le tableau des soumissionnaires, ajoute : si rendu, relancer le, renonce, etc. ») ═══
   Colonnes ajoutées au tableau du moteur (svTenderingEdit enveloppé, grid intercepté le temps de l'appel) : Invitée le, Rendue (case + date), Relancer le (rouge quand la date est passée et
   que l'offre n'est ni rendue ni refusée), Renonce (case). Données : e.suivi = {invite, rendu, renduLe, relance, renonce, auto} dans S.entreprises (svNorm garde les champs ajoutés).
   « Situation de l'offre » remplie d'office (« Offre reçue, <date> », « Renonce, <date> ») si elle est vide ou si elle a été remplie d'office (suivi.auto). Résumé au-dessus du tableau.
   Saisie dans le tableau, enregistrée à chaque changement (date choisie, case cochée ; date tapée au clavier : à la sortie du champ). DeltaSub.html seul garde le tableau d'origine. Styles #sgts-css. */
(function(){
if(typeof svTenderingEdit!=='function'||typeof grid!=='function') return;
const E=s=>esc(String(s==null?'':s)), auj=()=>today(), dmy=d=>d?dfrT(d):'';
const CSS=`
.sgts-res{display:flex;flex-wrap:wrap;gap:4px 18px;padding:8px 2px 10px;font-size:12.5px;color:var(--s-gris)}
.sgts-res b{color:var(--s-noir);font-weight:700}
.sgts-res .rel{color:var(--s-rouge)}
input.sgts-d{height:26px;width:100%;min-width:0;box-sizing:border-box;border:1px solid var(--s-filet);border-radius:0;padding:0 2px;font:inherit;font-size:11.5px;letter-spacing:0;background:#fff;color:var(--s-noir)}
input.sgts-d:focus{border-color:var(--s-noir);outline:0}
input.sgts-d.retard{color:var(--s-rouge);border-color:var(--s-rouge);font-weight:700}
input.sgts-d:disabled{background:transparent;border-color:transparent}
.sgts-r{display:flex;align-items:center;gap:6px}
.sgts-r input[type=checkbox],td input.sgts-c{width:15px;height:15px;margin:0;accent-color:var(--s-nuit);cursor:pointer}
tr.sgts-non td{color:var(--s-gris)}
`;
const css=()=>{ if(!document.getElementById('sgts-css')){ const s=document.createElement('style'); s.id='sgts-css'; s.textContent=CSS; document.head.appendChild(s); } };
/* état du suivi ; sans suivi enregistré, déduit de la situation de l'offre (« Offre reçue, 18.12.2024 », « Pas offert », « Refusé »…) et de la note d'expédition (date d'invitation) */
const iso=t=>{ const m=/(\d{1,2})\.(\d{1,2})\.(\d{4})/.exec(String(t||'')); return m?m[3]+'-'+m[2].padStart(2,'0')+'-'+m[1].padStart(2,'0'):''; };
const etatDe=e=>{ if(e.suivi) return e.suivi; const sit=String(e.situationOffre||''), o={}, inv=iso(((e.notes||{}).lettre||{}).exp); if(inv) o.invite=inv;
  if(/^offre re[çc]ue/i.test(sit)){ o.rendu=true; o.renduLe=iso(sit)||''; } else if(/^(pas offert|renonce|refus|annul)/i.test(sit)) o.renonce=true; o.auto=sit; return o; };
const su=e=>e.suivi||(e.suivi=JSON.parse(JSON.stringify(etatDe(e))));
const enRetard=e=>{ const s=etatDe(e); return !!s.relance&&!s.rendu&&!s.renonce&&s.relance<auj(); };
const cols=X=>{ const ro=!!X.ro||!svCanEdit(X.doc), ds=ro?' disabled':'', date=(e,k,cl,mut)=>{ const v=etatDe(e)[k]||''; return '<input type="date" class="sgts-d'+(cl||'')+'" data-sv="'+k+'" data-k="'+E(e.contactId)+'" value="'+E(v)+'"'+ds+' aria-label="'+E(k)+'">'+(mut?'':'<span hidden>'+E(dmy(v))+'</span>'); };
  return [{k:'sv_inv',t:'Invitée le',w:120,f:e=>date(e,'invite')},
    {k:'sv_ren',t:'Rendue',w:146,f:e=>{ const s=etatDe(e); return '<span class="sgts-r"><input type="checkbox" class="sgts-c" data-sv="rendu" data-k="'+E(e.contactId)+'"'+(s.rendu?' checked':'')+ds+' aria-label="Offre rendue">'+(s.rendu?date(e,'renduLe','',1):'')+'</span><span hidden>'+(s.rendu?'oui '+E(dmy(s.renduLe)):'')+'</span>'; }},
    {k:'sv_rel',t:'Relancer le',w:120,f:e=>date(e,'relance',enRetard(e)?' retard':'')},
    {k:'sv_non',t:'Renonce',w:66,cls:'c',f:e=>{ const s=etatDe(e); return '<input type="checkbox" class="sgts-c" data-sv="renonce" data-k="'+E(e.contactId)+'"'+(s.renonce?' checked':'')+ds+' aria-label="Renonce"><span hidden>'+(s.renonce?'oui':'')+'</span>'; }}]; };
const resume=X=>{ const L=(X.S.entreprises||[]).filter(e=>+e.contactId>0), r=L.filter(e=>etatDe(e).rendu).length, n=L.filter(e=>etatDe(e).renonce).length, att=L.filter(e=>!etatDe(e).rendu&&!etatDe(e).renonce), ret=L.filter(enRetard), proch=att.map(e=>etatDe(e).relance).filter(Boolean).sort()[0], ao=X.S.appelOffres||{};
  return '<span><b>'+r+'</b> offre'+(r>1?'s':'')+' rendue'+(r>1?'s':'')+' sur '+L.length+'</span>'+(n?'<span><b>'+n+'</b> renonce'+(n>1?'nt':'')+'</span>':'')+'<span><b>'+att.length+'</b> en attente</span>'+(ret.length?'<span class="rel"><b>'+ret.length+'</b> à relancer</span>':proch?'<span>prochaine relance le '+E(dmy(proch))+'</span>':'')+(ao.dateDepot?'<span>dépôt des offres le '+E(dmy(ao.dateDepot))+'</span>':''); };
const te0=svTenderingEdit; svTenderingEdit=function(X){ css(); const g0=grid;
  grid=function(pane,o){ if(o&&Array.isArray(o.cols)&&o.cols.some(c=>c.k==='s')&&!o.cols.some(c=>c.k==='sv_inv')){ const i=o.cols.findIndex(c=>c.k==='s'); o.cols.splice(i+1,0,...cols(X)); o.cols.forEach(c=>{ if(c.k==='e') c.w=200; if(c.k==='r') c.w=130; if(c.k==='s') c.w=160; if(c.k==='p'){ c.w=90; c.t='Pris en compte'; } }); }
    const r=g0.apply(this,arguments); try{ pane.querySelectorAll('tr[data-k]').forEach(tr=>{ const e=(X.S.entreprises||[]).find(x=>String(x.contactId)===tr.dataset.k); if(e&&etatDe(e).renonce) tr.classList.add('sgts-non'); }); }catch(_){ } return r; };
  let r; try{ r=te0.apply(this,arguments); }finally{ grid=g0; }
  const pane=X.el.querySelector('.pane'); if(!pane) return r;
  const res=document.createElement('div'); res.className='sgts-res'; res.innerHTML=resume(X); pane.parentElement.insertBefore(res,pane);
  pane.addEventListener('dblclick',ev=>{ if(ev.target.closest('[data-sv]')) ev.stopPropagation(); },true);
  /* date tapée au clavier : Chrome donne une date dès le premier chiffre de l'année (0002), l'enregistrer redessinait le tableau sous les doigts. Elle est
     enregistrée à la sortie du champ ou par Entrée ; une date choisie dans le calendrier l'est tout de suite */
  let attend=null; const estDate=t=>!!t&&t.type==='date'&&!!t.dataset.sv;
  if(!('sgClavier' in X)){ X.sgClavier=false; const r0=X.redraw; let diff=false;   /* redessin (autre poste, enregistrement) attendu tant que le curseur est dans une date : il retirerait le champ sous les doigts ; tout : sans attendre */
    X.redraw=function(tout){ const a=document.activeElement; if(tout===true||!(estDate(a)&&X.el&&X.el.contains(a))) return r0.call(X);
      if(!diff){ diff=true; a.addEventListener('focusout',()=>setTimeout(()=>{ diff=false; if(SV_UI.ed&&SV_UI.ed.X===X) X.redraw(); },0),{once:true}); } }; }
  pane.addEventListener('pointerdown',()=>{ X.sgClavier=false; },true);
  pane.addEventListener('keydown',ev=>{ X.sgClavier=true; if(ev.key==='Enter'&&estDate(ev.target)) ev.target.blur(); });
  pane.addEventListener('focusout',ev=>{ const t=ev.target; if(attend!==t) return; attend=null; noter(t,false); });
  pane.addEventListener('change',ev=>{ const t=ev.target; if(estDate(t)&&X.sgClavier){ attend=t; return; } attend=null; noter(t,true); });
  const noter=(t,tout)=>{ const k=t.dataset&&t.dataset.sv; if(!k) return; if(!X.can()){ X.redraw(); return; } const e=(X.S.entreprises||[]).find(x=>String(x.contactId)===t.dataset.k); if(!e) return;
    if(estDate(t)&&(t.validity.badInput||(t.value&&t.value<'1900'))){ if(t.value) toast('Année incomplète : la date n’est pas enregistrée.',true); t.value=etatDe(e)[k]||''; return; }
    const s=su(e);
    if(t.type==='checkbox'){ s[k]=t.checked;
      if(k==='rendu'&&t.checked){ if(!s.renduLe) s.renduLe=auj(); s.renonce=false; } if(k==='renonce'&&t.checked) s.rendu=false;
      const sit=s.rendu?'Offre reçue, '+dmy(s.renduLe):s.renonce?'Renonce, '+dmy(auj()):''; if(!e.situationOffre||e.situationOffre===s.auto){ e.situationOffre=sit; s.auto=sit; } }
    else { s[k]=t.value||''; if(k==='renduLe'&&s.rendu&&(!e.situationOffre||e.situationOffre===s.auto)){ e.situationOffre='Offre reçue, '+dmy(s.renduLe); s.auto=e.situationOffre; } }
    X.commit().catch(()=>{}).then(()=>X.redraw(tout)); };
  return r; };
window.SGTS={cols,resume,enRetard};
})();
