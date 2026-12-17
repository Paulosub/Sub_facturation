/* ═══ 27. Temps ▸ Feuille d'heures : nouvelle présentation (24.10.2026) ═══════════════════════════════════════════════════════════════════
   Demande de Paulo : « améliore la feuille d'heures, plus graphique ; la colonne collaborateur n'est pas nécessaire ; le nom du collaborateur en
   haut puis la feuille d'heures ; avant de modifier, fais une copie dans Réglages ». Cinq variantes maquettées (A Agenda, B Grille, C Frise,
   D Mois, E Journal), charte seulement ; choix de Paulo : A, « pouvoir glisser les heures, qu'elles ne se superposent surtout pas, les mêmes
   fonctions que la version actuelle (option-clic pour copier…), pas de nouvelle fonctionnalité », et garder le Journal « pour information au
   collaborateur ».
   - Mêmes fonctions : la semaine est dessinée par hsWeek du moteur, puis seulement habillée ici (glisser sur une plage libre = nouvelle saisie,
     ⌥ + glisser = copie de la saisie choisie, glisser une saisie = la déplacer d'un jour ou d'une heure à l'autre, bord inférieur = sa fin,
     Cmd / Maj = sélection multiple, double-clic = modifier, clic droit = menu, Suppr, Cmd-A, Échap, contrôle des chevauchements hsOverlap,
     réglages personnels) ; Mois = hsMonth ; barre d'outils inchangée (VIEWS['h-saisie'].tools du moteur), placée sous les chiffres (même jour,
     demande de Paulo : l'élément #tools est déplacé dans la page, la barre du haut est masquée — html.sgfh-on — et #tools revient à sa place
     avant tout changement d'écran, sgfhOutilsRendre dans l'enveloppe de go).
   - Présentation : en-tête au nom du collaborateur (initiales, nom, ▾ pour changer de collaborateur à la place de la colonne, depuis quand il est
     au bureau, heures taguées, saisie bloquée), période ; chiffres de la période (heures saisies et jauge, prévues, écart à ce jour, vacances
     restantes, projets) ; jours (nom, date, total / prévues, jauge, férié) ; une couleur par projet, gardée d'une semaine à l'autre (bureau en
     gris), état en pastille (✓ approuvée, ! refusée, ↺ corrigée), vacances hachurées ; saisies qui se chevauchent (anciennes données) côte à côte,
     jamais l'une sur l'autre ; répartition par projet à droite. Contenu d'une saisie dans un ordre fixe (même jour, demande de Paulo) : l'affaire
     en tête et en entier, puis les heures, la phase et les remarques (sgfhLignes) ; les réglages « Afficher les activités / phases /
     commentaires » et « Titre : … » ne s'appliquent plus et sont retirés du menu Fonctions.
   - Journal (semaine) : une carte par jour avec ses saisies, pour l'information du collaborateur ; un clic ouvre la fenêtre de saisie habituelle
     (hsEdit). Depuis le 24.10.2026 au soir (demande de Paulo « déplace le journal dans le menu de gauche ») : entrée Heures ▸ Journal, vue propre
     h-journal (la feuille d'heures n'a plus le choix Agenda | Journal) ; icônes des chiffres retirées (« supprime les logos de la feuille d'heures »).
   - L'ancienne feuille d'heures (Réglages ▸ Archives · Ancienne feuille d'heures, h-saisie-archive) a été supprimée définitivement le même soir
     (demande de Paulo) ; une session restée dessus rouvre la feuille d'heures. « Archives · Feuille d'heures » marqué F = l'ancien registre de
     Facturation, autre chose (gardé). ═══ */
const SGFH_PAL=['#003346','#4CBAB5','#3F4193','#98C21F','#D7860D','#636E7E','#8C6D4F','#B5446E'], SGFH_COL=new Map();
const SGFH={j:false};   /* j : clic dans la barre ou un menu du Journal — ses go('h-saisie') restent dans le Journal */
const sgfhEtat=r=>{ const v=+r.TIMELOGSTATECODE||0; return v===3?'ok':v===1?'ref':v===2?'cor':''; };
const sgfhBadge=r=>{ const e=sgfhEtat(r); return e==='ok'?'<span class="sgfh-st ok" title="Approuvée">'+nxSvg('check')+'</span>':e==='ref'?'<span class="sgfh-st ref" title="Refusée : à corriger">!</span>'
  :e==='cor'?'<span class="sgfh-st cor" title="Corrigée, à contrôler">↺</span>':''; };
const sgfhTxt=x=>String(x||'').replace(/\s+/g,' ').trim();
/* phase · phase partielle ; sgPhNom reçoit l'enregistrement (avec un simple nom, il rendait « Phase ») */
const sgfhPhase=r=>{ const f=o=>o?sgfhTxt(typeof sgPhNom==='function'?sgPhNom(o):nm(o)):'', a=f(DS.get('projectphase',r.PHASE_ID)), b=f(DS.get('projectsubphase',r.SUBPHASE_ID)); return [a,b&&b!==a?b:''].filter(Boolean).join(' · '); };
const sgfhAct=r=>sgfhTxt(nm(DS.get('projectactivity',r.ACTIVITY_ID)));
const sgfhPhAct=r=>{ const p=sgfhPhase(r), a=sgfhAct(r); return [p,a&&a!==p?a:''].filter(Boolean).join(' · '); };
const sgfhHeures=r=>hm(r.TIMEHOUR1||0,r.TIMEMINUTE1||0)+' – '+hm(Math.floor(tlT2(r)/60),tlT2(r)%60);
const sgfhNum=id=>{ const p=DS.get('project',id); return p?sgfhTxt(p.NUMBER):''; }, sgfhTit=id=>{ const p=DS.get('project',id); return p?sgfhTxt(p.TITLE):''; };
/* contenu d'une saisie, toujours dans cet ordre (demande de Paulo, 24.10.2026) : l'affaire en tête, les heures (de – à, durée), la phase, les
   remarques ; l'activité et l'état restent dans l'infobulle. Sert aussi à la fenêtre « Contrôler » (sg3_controle.js), par sgfhBloc. */
const sgfhLignes=r=>{ const hol=!!r.ISHOLIDAY, num=hol?'Vacances':sgfhNum(r.PROJECT_ID), tit=hol?'':sgfhTit(r.PROJECT_ID), tps=sgfhHeures(r), du=nxH(r.TIMEPERIOD)+' h',
    ph=hol?'':sgfhPhase(r), rq=sgfhTxt(r.DESCRIPTION);
  return {num,tit,tps,du,ph,rq,titre:[[num,tit].filter(Boolean).join(' '),tps+' · '+du,ph,hol?'':sgfhAct(r),rq,TSTATE[r.TIMELOGSTATECODE||0]].filter(Boolean).join('\n')}; };
/* réglages d'affichage qui ne s'appliquent plus (ordre fixe ci-dessus), retirés du menu Fonctions ; séparateurs en double retirés */
const SGFH_SANS=/^(Afficher les (activités|phases|commentaires)|Titre\s*:)/;
const sgfhMenuSans=L=>L.filter(x=>!(x&&typeof x==='object'&&SGFH_SANS.test(x.t||''))).filter((x,i,a)=>x!=='-'||(i>0&&i<a.length-1&&a[i-1]!=='-'));
const sgfhTeinte=(c,p)=>'color-mix(in srgb,'+c+' '+(p||20)+'%,#fff)';
const sgfhSomme=L=>L.reduce((t,r)=>t+(+r.TIMEPERIOD||0),0);
/* une couleur par projet, gardée d'une période à l'autre (une autre si elle est déjà prise dans la période) ; bureau (projet interne) en gris */
function sgfhCouleurs(L){ const hp=new Map(); L.forEach(r=>{ if(!r.ISHOLIDAY) hp.set(r.PROJECT_ID,(hp.get(r.PROJECT_ID)||0)+(+r.TIMEPERIOD||0)); });
  const ids=[...hp.keys()].sort((a,b)=>hp.get(b)-hp.get(a)), pris=new Set(), m=new Map();
  ids.forEach((id,i)=>{ const p=DS.get('project',id); if(p&&typeof sgInterne==='function'&&sgInterne(p)){ m.set(id,'#9d9d9c'); return; }
    let c=SGFH_COL.get(id); if(!c||pris.has(c)) c=SGFH_PAL.find(x=>!pris.has(x))||SGFH_PAL[i%SGFH_PAL.length]; SGFH_COL.set(id,c); pris.add(c); m.set(id,c); });
  return {c:id=>m.get(id)||'#9d9d9c',h:hp,ids}; }
/* saisies qui se chevauchent (hauteur minimale d'un quart d'heure comprise) : côte à côte en couloirs → Map ID → [couloir, nombre de couloirs] */
function sgfhCouloirs(L){ const res=new Map(); let grp=[], fin=-1, lanes=[];
  const clore=()=>{ const n=lanes.length||1; grp.forEach(([r,i])=>res.set(r.ID,[i,n])); grp=[]; lanes=[]; };
  L.forEach(r=>{ const a=tlT1(r), b=Math.max(tlT2(r),a+15); if(a>=fin){ clore(); fin=-1; }
    let i=lanes.findIndex(e=>e<=a); if(i<0){ i=lanes.length; lanes.push(b); } else lanes[i]=b; grp.push([r,i]); fin=Math.max(fin,b); });
  clore(); return res; }
function sgfhJauge(v,du){ if(!du) return '<div class="sgfh-g"></div>'; const p=Math.min(100,v/du*100), dp=v>du?Math.min(100,(v-du)/du*100):0;
  return '<div class="sgfh-g" title="'+nxE(nxH(v)+' h sur '+nxH(du)+' h prévues')+'"><i style="width:'+p+'%"></i>'+(dp?'<i class="dp" style="left:'+(100-dp)+'%;width:'+dp+'%"></i>':'')+'</div>'; }
function sgfhAnneau(v,du,t){ const r=17, c=2*Math.PI*r, p=du?Math.min(1,v/du):(v?1:0), o=du&&v>du?Math.min(1,(v-du)/du):0;
  return '<svg width="'+(t||44)+'" height="'+(t||44)+'" viewBox="0 0 44 44" style="flex:none"><title>'+nxE(nxH(v)+' h'+(du?' sur '+nxH(du)+' h prévues':''))+'</title><circle cx="22" cy="22" r="'+r+'" fill="none" stroke="var(--s-nuit3)" stroke-width="5"/>'
    +(p?'<circle cx="22" cy="22" r="'+r+'" fill="none" stroke="var(--s-nuit)" stroke-width="5" stroke-dasharray="'+(c*p)+' '+c+'" transform="rotate(-90 22 22)"/>':'')
    +(o?'<circle cx="22" cy="22" r="'+r+'" fill="none" stroke="var(--s-rouge)" stroke-width="5" stroke-dasharray="'+(c*o)+' '+c+'" transform="rotate(-90 22 22)"/>':'')+'</svg>'; }
/* saisies d'un collaborateur entre deux dates incluses (hsEntries du moteur, pour un autre collaborateur que celui de la feuille) */
const sgfhEntrees=(sid,a,b)=>{ const ka=dayKey(a), kb=dayKey(b); return DS.by('timelog','STAFF_ID',sid).filter(r=>{ const k=tlKey(r); return k>=ka&&k<=kb; }); };
/* période affichée (hsRange du moteur : semaine ou mois), jours, heures prévues (comme les Rapports de temps), écart jusqu'à hier, vacances ;
   o = fenêtre « Contrôler » (sg3_controle.js) : {staff, a, b, filtre (inscriptions retenues), O (réglages), prevues:false (ni heures prévues
   ni jours sans saisie signalés)} */
function sgfhDonnees(o){ o=o||{}; const s=DS.get('staff',o.a?o.staff:HS.staff), [a,b]=o.a?[o.a,o.b]:hsRange(), mois=!o.a&&HS.mode!=='sem';
  const L=!s?[]:o.a?sgfhEntrees(s.ID,a,b).filter(o.filtre||Boolean):hsEntries(a,b);
  const [,w]=isoWeek(a), lib=mois?MOISL[a.getMonth()]+' '+a.getFullYear():'Semaine '+w+' · '+a.getDate()+(a.getMonth()!==b.getMonth()?' '+MOIS[a.getMonth()]:'')+' – '+b.getDate()+' '+MOIS[b.getMonth()]+' '+b.getFullYear();
  const PH=new Map([...pubHolidays(a.getFullYear()),...pubHolidays(b.getFullYear())]), auj=dayKey(new Date()), M=s&&o.prevues!==false?hrMaps(s.ID,a,b):null, J=[];
  for(let x=new Date(a);x<=b;x.setDate(x.getDate()+1)){ const d=new Date(x), k=dayKey(d), Lj=L.filter(r=>tlKey(r)===k).sort((p,q)=>tlT1(p)-tlT1(q));
    J.push({d,k,iso:diso(d),L:Lj,h:sgfhSomme(Lj),du:M?M.sum(d,d).P:0,ouvre:isWorkDay(d,PH),fer:PH.get(diso(d))||'',passe:k<auj,auj:k===auj}); }
  const lim=new Date(); lim.setHours(0,0,0,0); const fin=b<lim?b:new Date(lim.getTime()-864e5);
  return {s,a,b,mois,lib,L,J,PH,tot:sgfhSomme(L),du:M&&fin>=a?M.sum(a,fin).P:0,duP:M?M.sum(a,b).P:0,hfin:J.filter(j=>j.d<=fin).reduce((t,j)=>t+j.h,0),
    vac:s&&typeof hrHoliday==='function'?hrHoliday(s,new Date(b.getFullYear(),0,1),b):null,co:sgfhCouleurs(L),O:o.O||HS.o,sansManque:o.prevues===false}; }
const sgfhManque=(D,j)=>!D.sansManque&&j.ouvre&&j.passe&&!j.L.length&&D.s&&(!D.s.JOININGDATE||String(D.s.JOININGDATE).slice(0,10)<=j.iso)&&!(D.s.QUITTINGDATE&&String(D.s.QUITTINGDATE).slice(0,10)<j.iso);
/* en-tête : le nom du collaborateur, puis la période ; chiffres de la période */
function sgfhTete(D,lb){ const s=D.s, sl=ch08bMyStaffs(), dt=x=>dfr(String(x).slice(0,10));
  const meta=[s&&s.JOININGDATE?'Au bureau depuis le '+dt(s.JOININGDATE):'',s&&s.TIMELOGCOMPLETEDDATE?'heures complètes jusqu’au '+dt(s.TIMELOGCOMPLETEDDATE):'heures pas encore taguées',
    s&&s.ISTIMELOGFROZEN&&s.TIMELOGFREEZINGDATE?'saisie bloquée jusqu’au '+dt(s.TIMELOGFREEZINGDATE):''].filter(Boolean).join(' · ');
  return '<div class="sgfh-tete"><div class="sgfh-id"><span class="sgfh-ini">'+nxE(s?sgtIni(s):'—')+'</span><div class="sgfh-nm"><div class="lb">'+nxE(lb||'Feuille d’heures')+'</div><h2>'+nxE(s?staffName(s):'Aucun collaborateur')
      +(sl.length>1?'<button class="sgfh-chg" data-fh="chg" title="Changer de collaborateur">'+nxSvg('fwd')+'</button>':'')+'</h2><div class="sgfh-meta">'+nxE(meta)+'</div></div></div>'
    +'<div class="sgfh-per"><span class="lbl">'+nxE(D.lib)+'</span></div></div>'; }
function sgfhKpis(D){ const ec=D.hfin-D.du, vac=D.vac?D.vac.saldo:null, per=D.mois?'du mois':'de la semaine';
  return '<div class="nx-kpis sgfh-kp">'
    +'<div class="nx-kpi" title="'+nxE('Heures saisies '+per+' : '+nxH(D.tot)+' h sur '+nxH(D.duP)+' h prévues')+'"><div class="l">Heures saisies</div><div class="v">'+nxH(D.tot)+'<small>h</small></div>'+sgfhJauge(D.tot,D.duP)+'</div>'
    +'<div class="nx-kpi" title="Heures prévues de la période : heures prévues du mois réparties sur ses jours ouvrés"><div class="l">Heures prévues</div><div class="v">'+nxH(D.duP)+'<small>h</small></div></div>'
    +'<div class="nx-kpi" title="Heures saisies jusqu’à hier − heures prévues jusqu’à hier"><div class="l">Écart à ce jour</div><div class="v '+(ec<-.25?'sgfh-neg':ec>.25?'sgfh-pos':'')+'">'+(D.du?(ec>0?'+':'')+nxH(ec)+'<small>h</small>':'—')+'</div></div>'
    +'<div class="nx-kpi" title="Solde de vacances de l’année (droit, report, vacances saisies)"><div class="l">Vacances restantes</div><div class="v">'+(vac!=null?nxH(vac)+'<small>h</small>':'—')+'</div></div>'
    +'<div class="nx-kpi" title="Projets sur lesquels des heures sont saisies dans la période"><div class="l">Projets</div><div class="v">'+D.co.ids.length+'</div></div></div>'; }
function sgfhRepartition(D,titre){ const ids=D.co.ids, mx=Math.max(1,...ids.map(id=>D.co.h.get(id))), vac=sgfhSomme(D.L.filter(r=>r.ISHOLIDAY));
  return '<div class="sgfh-h4">'+nxE(titre)+'</div><div class="sgfh-proj">'+(ids.length||vac?ids.map(id=>{ const c=D.co.c(id), hh=D.co.h.get(id);
      return '<div class="r" title="'+nxE(sgfhNum(id)+' '+sgfhTit(id))+'"><i class="sgfh-dot" style="background:'+c+'"></i><span class="t"><b>'+nxE(sgfhNum(id))+'</b> '+nxE(sgfhTit(id))+'</span><b>'+nxH(hh)+' h</b><div class="bar"><i style="width:'+(hh/mx*100)+'%;background:'+c+'"></i></div></div>'; }).join('')
    +(vac?'<div class="r"><i class="sgfh-dot sgfh-vac"></i><span class="t">Vacances</span><b>'+nxH(vac)+' h</b></div>':''):'<div class="nx-empty">Aucune saisie.</div>')+'</div>'; }
const sgfhLegende=extra=>'<div class="sgfh-leg"><span><span class="sgfh-st ok">'+nxSvg('check')+'</span>approuvée</span><span><span class="sgfh-st ref">!</span>refusée</span><span><span class="sgfh-st cor">↺</span>corrigée</span>'
  +'<span><i class="sgfh-dot sgfh-vac"></i>vacances</span>'+(extra||'')+'</div>';
const SGFH_GESTES='<span class="g">Glisser sur une plage libre : nouvelle saisie · ⌥ + glisser : copier la saisie choisie · glisser une saisie : la déplacer · bord inférieur : sa fin · double-clic : modifier · clic droit : menu et fonctions</span>';
/* habillage de la semaine dessinée par hsWeek : en-tête des jours, fonds, ligne de l'heure, saisies (couleurs, texte, couloirs) */
function sgfhHabiller(cal,D){ const head=cal.firstElementChild, sc=head&&head.nextElementSibling, grid=sc&&sc.firstElementChild; if(!grid) return;
  const cols=[...grid.children].filter(c=>c._d), byId=new Map(D.L.map(r=>[String(r.ID),r])), O=D.O||HS.o, PX=O.zoom?84:48, done=D.s&&D.s.TIMELOGCOMPLETEDDATE, auj=dayKey(new Date());
  const off=d=>(O.pub&&D.PH.has(diso(d)))||(O.sat&&d.getDay()===6)||(O.sun&&d.getDay()===0);
  const nh=h('div',{class:'sgfh-jours',style:{gridTemplateColumns:head.style.gridTemplateColumns}});
  nh.innerHTML='<div class="sgfh-sem"><b>S'+isoWeek(D.a)[1]+'</b><span>'+nxH(D.tot)+' h</span></div>'+cols.map(c=>{ const d=c._d, j=D.J.find(x=>x.k===dayKey(d))||{h:0,du:0,L:[]}, tag=done&&diso(d)<=String(done).slice(0,10), m=sgfhManque(D,j);
      return '<div class="'+(off(d)?'off ':'')+(j.auj?'auj':'')+'" title="'+nxE([dfrT(diso(d)),j.fer,nxH(j.h)+' h saisies'+(j.du?' sur '+nxH(j.du)+' h prévues':''),tag?'Heures taguées (complètes)':''].filter(Boolean).join('\n'))+'">'
        +'<div class="j">'+JOURS[d.getDay()]+(tag?'<span class="sgfh-tag">'+nxSvg('check')+'</span>':'')+'</div><div class="n">'+d.getDate()+'</div>'
        +'<div class="h"><b>'+(j.h?nxH(j.h)+' h':m?'<span class="sgfh-neg">aucune</span>':'')+'</b><span>'+(j.du?'/ '+nxH(j.du):'')+'</span></div>'+sgfhJauge(j.h,j.du)
        +(j.fer&&O.pub?'<div class="fer">'+nxE(j.fer)+'</div>':'')+'</div>'; }).join('');
  head.replaceWith(nh); requestAnimationFrame(()=>{ nh.style.paddingRight=Math.max(0,sc.offsetWidth-sc.clientWidth)+'px'; });
  cols.forEach(c=>{ const d=c._d, k=dayKey(d); c.style.backgroundColor=k===auj?'#fffdf0':off(d)?'#f7f7f5':'#fff';
    if(k===auj){ const n=new Date(); c.append(h('div',{class:'sgfh-now',style:{top:((n.getHours()*60+n.getMinutes())*PX/60)+'px'}})); }
    const bl=[...c.children].filter(x=>x.classList.contains('tlb')), recs=bl.map(b=>byId.get(String(b.dataset.id))).filter(Boolean).sort((x,y)=>tlT1(x)-tlT1(y)), K=sgfhCouloirs(recs);
    bl.forEach(b=>{ const r=byId.get(String(b.dataset.id)); if(r) sgfhBloc(b,r,D,K.get(r.ID)||[0,1]); }); }); }
function sgfhBloc(b,r,D,[i,n]){ const hol=!!r.ISHOLIDAY, c=hol?'#d7a13a':D.co.c(r.PROJECT_ID), ht=parseFloat(b.style.height)||0;
  b.classList.add('sgfh-b'); b.classList.toggle('sgfh-vac',hol); b.classList.toggle('verr',tlLocked(r)); b.classList.toggle('mini',ht<22);
  b.style.background=hol?'':sgfhTeinte(c); b.style.borderLeftColor=c;
  if(n>1){ b.style.left='calc('+(i/n*100)+'% + 1px)'; b.style.right='auto'; b.style.width='calc('+(100/n)+'% - 2px)'; }
  const rs=b.querySelector('.tlrs'); [...b.children].forEach(x=>{ if(x!==rs) x.remove(); });
  /* l'affaire en tête et en entier (à la ligne si besoin, pastille d'état à sa gauche), puis les heures, la phase, les remarques */
  const L=sgfhLignes(r), box=h('div',{class:'sgfh-bc'});
  box.innerHTML='<div class="nom">'+sgfhBadge(r)+'<span class="nt"><b>'+nxE(L.num)+'</b>'+(L.tit?' '+nxE(L.tit):'')+'</span></div>'
    +'<div class="t1"><span>'+nxE(L.tps)+'</span><span class="d">'+nxE(L.du)+'</span></div>'+[L.ph,L.rq].filter(Boolean).map(x=>'<div class="tx">'+nxE(x)+'</div>').join('');
  b.title=L.titre; b.insertBefore(box,rs||null); }
/* Journal : une carte par jour, pour l'information du collaborateur */
function sgfhEntree(D,r){ const c=r.ISHOLIDAY?'#d7a13a':D.co.c(r.PROJECT_ID);
  return '<div class="sgfh-ent" data-fh="ed" data-id="'+nxE(r.ID)+'" title="Modifier la saisie"><i class="k'+(r.ISHOLIDAY?' sgfh-vac':'')+'" style="background:'+c+'"></i><div class="a">'+sgfhBadge(r)+'<span class="nt">'+(r.ISHOLIDAY?'<b>Vacances</b>':'<b>'+nxE(sgfhNum(r.PROJECT_ID))+'</b> '+nxE(sgfhTit(r.PROJECT_ID)))+'</span></div>'
    +'<div class="du">'+nxH(r.TIMEPERIOD)+' h<small>'+sgfhHeures(r)+'</small></div><div class="b">'+nxE(sgfhPhAct(r))+'</div>'+(r.DESCRIPTION?'<div class="c">'+nxE(r.DESCRIPTION)+'</div>':'')+'</div>'; }
function sgfhJournal(D){ const nomJ=d=>JOURS_L[d.getDay()].replace(/^./,x=>x.toUpperCase())+' '+d.getDate()+' '+MOISL[d.getMonth()].toLowerCase();
  return '<div class="sgfh-jr">'+D.J.filter(j=>HS.wk||j.ouvre||j.L.length).map(j=>{ const vide=!j.ouvre&&!j.L.length, m=sgfhManque(D,j);
    return '<div class="sgfh-jc'+(vide?' off':'')+(j.auj?' auj':'')+'"><div class="sgfh-jh">'+(vide?'':sgfhAnneau(j.h,j.du,40))+'<div><h3>'+nxE(nomJ(j.d))+'</h3><div class="s">'+nxE(j.fer||(j.auj?'aujourd’hui':vide?'week-end':''))+'</div></div>'
      +'<div class="r">'+(j.h||j.du?'<b>'+nxH(j.h)+' h</b><span class="s">/ '+nxH(j.du)+' h</span>':'')+'<button class="nx-btn sm" data-fh="new" data-d="'+j.iso+'" title="Nouvelle saisie ce jour">'+nxSvg('plus')+'</button></div></div>'
      +(m?'<div class="sgfh-man">Aucune saisie ce jour ouvré.</div>':'')+j.L.map(r=>sgfhEntree(D,r)).join('')+'</div>'; }).join('')+'</div>'; }
function sgfhResume(D){ const mx=Math.max(8.5,...D.J.map(j=>Math.max(j.h,j.du)));
  return '<div class="sgfh-big">'+sgfhAnneau(D.tot,D.duP,64)+'<div><div class="v">'+nxH(D.tot)+'<small> / '+nxH(D.duP)+' h</small></div><div class="t">'+nxE(D.duP?Math.round(D.tot/D.duP*100)+' % des heures prévues de la semaine':'')+'</div></div></div>'
    +'<div class="sgfh-h4">La semaine</div><div class="sgfh-wk">'+D.J.map(j=>{ const v=sgfhSomme(j.L.filter(r=>r.ISHOLIDAY));
        return '<div title="'+nxE(dfrT(j.iso)+' : '+nxH(j.h)+' h')+'"><i style="height:'+((j.h-v)/mx*52)+'px"></i>'+(v?'<i class="v" style="height:'+(v/mx*52)+'px"></i>':'')+JOURS[j.d.getDay()]+'</div>'; }).join('')+'</div>'
    +sgfhRepartition(D,'Répartition de la semaine')+sgfhLegende(); }
/* la barre d'outils (#tools) revient à sa place, dans la barre du haut, avant tout changement d'écran */
function sgfhOutilsRendre(){ const tl=document.getElementById('tools'), bar=document.getElementById('bar'); document.documentElement.classList.remove('sgfh-on');
  if(tl&&bar&&tl.parentNode!==bar) bar.insertBefore(tl,bar.firstChild); }
/* la feuille d'heures : même vue du moteur (outils, rafraîchissement), nouveau rendu */
{ const V=VIEWS['h-saisie'], FH0={tools:V.tools};
  /* barre d'outils (24.10.2026, demandes de Paulo) : sans Nouvelle saisie, Modifier, Supprimer, Approuver, Refuser, Réinitialiser — restent les
     gestes (glisser, double-clic, clic droit, Suppr) — ni Fonctions, passé au clic droit (sgfhFonctions) */
  const obj=x=>x&&typeof x==='object'&&!(x instanceof Node);
  V.tools=function(){ const G=FH0.tools.call(this)||[];
    return G.filter(g=>!(Array.isArray(g)&&g.some(x=>obj(x)&&(x.i==='plus'||x.label==='Approuver'||x.i==='gear')))); };
  /* Imprimer (04.12.2026, Paulo : « dans la feuille d'heures, ajouter une option pour imprimer les feuilles d'heures ») : bouton à la fin de la barre ;
     la feuille du collaborateur affiché, ou celles de tous les collaborateurs (si la personne en voit plusieurs), pour la période affichée (semaine ou mois),
     au graphisme des documents des heures (bloc 56 : page de garde, tableau bleu nuit, fenêtre « Document PDF »). Un chapitre par collaborateur, une
     rubrique par jour (jours ouvrés sans saisie et fériés signalés), horaire, projet, activité, phase, phase partielle, heures, commentaire dessous. */
  /* réservé à l'administrateur (05.12.2026, Paulo, essai « Chef de projet » : « supprimer imprimer ») */
  { const T0=V.tools; V.tools=function(){ const G=T0.call(this)||[];
      return window.SGDH&&SGDH.ouvrir&&typeof sgAdmin==='function'&&sgAdmin()?[...G,[{i:'print',label:'Imprimer',t:'Imprimer les feuilles d’heures (PDF)',menu:()=>sgfhImpMenu()}]]:G; }; }

  /* clic droit (même soir, Paulo : « supprimer les Fonctions et les ajouter au clic droit ») : les réglages du menu Fonctions du moteur, sans ceux qui
     ne s'appliquent plus (sgfhMenuSans) — en sous-menu « Fonctions » sur une saisie, tels quels ailleurs dans la feuille */
  const sgfhFonctions=()=>{ const g=(FH0.tools.call(V)||[]).flat().find(x=>obj(x)&&x.i==='gear'&&typeof x.menu==='function'); return g?sgfhMenuSans(g.menu()):[]; };
  const sousMenu={t:'Fonctions',sub:sgfhFonctions};
  V.render=function(m){ const sl=ch08bMyStaffs(); if(!ch08bIn(sl,HS.staff)) HS.staff=null; if(!HS.staff||!DS.get('staff',HS.staff)) HS.staff=(ME.staff||sl[0]||{}).ID;
    const w=h('div',{class:'sgfh'}); m.append(w); this._w=w;
    w.addEventListener('click',e=>{ const t=e.target.closest('[data-fh]'); if(!t||!w.contains(t)) return; const f=t.dataset.fh;
      if(f==='chg') popMenu(t,ch08bMyStaffs().map(s=>({t:staffName(s),chk:s.ID===HS.staff,fn:()=>{ HS.staff=s.ID; HS.sel=null; HS.selSet.clear(); try{ localStorage.setItem('ds_h_staff',s.ID); }catch(_){} setTools(this.tools()); this.draw(); }})));
      else if(f==='ed'){ const r=DS.get('timelog',t.dataset.id); if(r) hsEdit(r); }
      else if(f==='new') hsEdit(null,{date:new Date(t.dataset.d+'T00:00')}); });
    /* clic droit hors d'une saisie de l'agenda (celles-ci : menu du moteur, voir draw) : ligne du mois = mêmes actions qu'une saisie (Approuver,
       Refuser, Réinitialiser seulement si le contrôle des heures le permet pour la ligne choisie : hsControleSel, comme hsBlock) ; carte du
       Journal = modifier ; ailleurs = les fonctions */
    w.addEventListener('contextmenu',e=>{ const t=e.target; if(e.defaultPrevented||e.altKey||!t||t.nodeType!==1||t.closest('input,textarea,select,.tlb')) return;
      const tr=t.closest('table.g tbody tr[data-k]'), en=t.closest('.sgfh-ent[data-id]'); let L, ligne=null;
      if(tr){ if(!tr.classList.contains('on')) tr.click(); const r=DS.get('timelog',tr.dataset.k); ligne=tr.isConnected?tr:null;
        L=r?[...(hsControleSel()?[{t:'Approuver',fn:()=>hsSetState(3)},{t:'Refuser',fn:()=>hsSetState(1)},{t:'Réinitialiser',fn:()=>hsSetState(0)},'-']:[]),
          {t:tlLocked(r)?'Afficher l’inscription':'Editer l’inscription',fn:()=>hsEdit(r)},{t:'Supprimer',fn:()=>hsDelete()},'-',sousMenu]:sgfhFonctions();
        if(ligne) L=[...L,'-',...sgCtxCopie(ligne)]; }
      else if(en){ const r=DS.get('timelog',en.dataset.id); ligne=en; L=r?[{t:tlLocked(r)?'Afficher l’inscription':'Editer l’inscription',fn:()=>hsEdit(r)},'-',sousMenu]:sgfhFonctions(); }
      else L=sgfhFonctions();
      e.preventDefault(); sgMenuAt(e.clientX,e.clientY,L,ligne); });
    this.draw(); };
  V.draw=function(){ const w=this._w; if(!w||!w.isConnected) return; if(this.journal) HS.mode='sem';   /* le Journal est hebdomadaire */
    const D=sgfhDonnees(), jr=!!this.journal, cal=h('div',{class:'sgfh-cal'+(jr?' jr':'')}), side=h('aside',{class:'sgfh-side'}), haut=h('div',{class:'sgfh-haut'});
    const tl=document.getElementById('tools'), ou=h('div',{class:'sgfh-outils'});
    haut.innerHTML=sgfhTete(D,jr?'Journal des heures':'Feuille d’heures')+sgfhKpis(D); haut.append(ou); w.replaceChildren(haut,h('div',{class:'sgfh-corps'},cal,side));
    /* barre d'outils du moteur sous les chiffres (demande de Paulo) : l'élément #tools lui-même, rendu à la barre du haut en quittant l'écran */
    if(tl){ ou.append(tl); document.documentElement.classList.add('sgfh-on'); }
    if(jr) cal.innerHTML=sgfhJournal(D); else if(HS.mode==='sem'){ hsWeek(cal); sgfhHabiller(cal,D);
      /* clic droit sur une saisie : le menu du moteur (sélection, Approuver, Refuser, Réinitialiser, Editer, Supprimer) + « Fonctions » */
      cal.querySelectorAll('.tlb').forEach(b=>{ const c0=b.oncontextmenu; if(typeof c0!=='function') return;
        b.oncontextmenu=e=>{ const p0=popMenu; popMenu=(a,items)=>sgMenuAt(a.x,a.y,[...items,'-',sousMenu]); try{ return c0.call(b,e); } finally{ popMenu=p0; } }; }); }
    else hsMonth(cal);
    side.innerHTML=jr?sgfhResume(D):sgfhRepartition(D,D.mois?'Répartition du mois':'Répartition de la semaine')+sgfhLegende(D.mois?'':SGFH_GESTES); };
  /* Heures ▸ Journal (24.10.2026 au soir, demande de Paulo « déplace le journal dans le menu de gauche ») : même vue que la feuille (rendu, gestes,
     rafraîchissement du moteur, clic droit), en cartes par jour ; barre sans Semaine | Mois (le Journal est hebdomadaire) */
  const J=VIEWS['h-journal']=Object.create(V); J.journal=true;
  J.tools=function(){ return V.tools.call(this).filter(g=>!(Array.isArray(g)&&g.length===1&&g[0]&&g[0].nodeType===1&&/Semaine/.test(g[0].textContent)&&/Mois/.test(g[0].textContent))); };
  J.render=function(m){ HS.mode='sem'; return V.render.call(this,m); };
  /* les boutons de la barre et les menus du moteur rouvrent « h-saisie » (go) : dans le Journal, ils y restent */
  document.addEventListener('click',e=>{ if(VIEW&&VIEW.id==='h-journal'&&e.target.closest('#tools,.menu')){ SGFH.j=true; setTimeout(()=>{ SGFH.j=false; },0); } },true);
  /* avant tout changement d'écran, la barre d'outils revient à sa place ; l'ancienne feuille d'heures (h-saisie-archive), supprimée le 24.10.2026,
     rouvre la feuille d'heures (session, récents) */
  const g0=go; go=function(v,...a){ sgfhOutilsRendre(); return g0.call(this,v==='h-saisie-archive'?'h-saisie':v==='h-saisie'&&SGFH.j&&VIEW&&VIEW.id==='h-journal'?'h-journal':v,...a); }; }

/* ═══ Notes de frais ▸ Notes de frais : choix du collaborateur au graphisme de la feuille d'heures (25.11.2026) ═══
   Demande de Paulo (chapitre Notes de frais, même jour) : « reprends le design du reste de l'app pour la sélection des collaborateurs ». L'écran du moteur
   (VIEWS.frais : barre, tableau, totaux, gestes, droits) est gardé tel quel ; sa colonne des collaborateurs est masquée et remplacée par l'en-tête de la feuille
   d'heures : bandeau jaune au nom du collaborateur (initiales en grand, trait, ▾ = changer de collaborateur parmi ch08bMyStaffs, comme la feuille d'heures),
   au bureau depuis, notes et montant de l'année, mois affiché à droite ; puis les chiffres du mois. Barre du haut (#nx-sub, « Fiche membre ») masquée comme
   dans la feuille d'heures (html.sgfh-on, retiré par l'enveloppe de go ci-dessus). Chiffres tenus à jour à chaque dessin du moteur (changement de mois,
   d'année, de collaborateur, saisie : observateur des totaux).
   Zone de travail redessinée le même jour (proposition 1 « Épurée », voir plus bas). */
{ const V=VIEWS['frais']; if(V&&typeof V.render==='function'&&typeof NF!=='undefined'){ const R0=V.render;
  const ch=v=>num(v)+'<small>CHF</small>', dt=x=>dfr(String(x).slice(0,10));
  const tete=()=>{ const s=DS.get('staff',NF.staff), sl=ch08bMyStaffs(), an=DS.by('projectcost','STAFF_ID',NF.staff).filter(r=>r.DATEYEAR===NF.y), ta=an.reduce((a,r)=>a+pcAmount(r),0);
    const meta=[s&&s.JOININGDATE?'Au bureau depuis le '+dt(s.JOININGDATE):'',s&&s.QUITTINGDATE?'a quitté le bureau le '+dt(s.QUITTINGDATE):'',
      an.length?an.length+' note'+(an.length>1?'s':'')+' · '+num(ta)+' CHF en '+NF.y:'aucune note en '+NF.y].filter(Boolean).join(' · ');
    return '<div class="sgfh-tete"><div class="sgfh-id"><span class="sgfh-ini">'+nxE(s?sgtIni(s):'—')+'</span><div class="sgfh-nm"><div class="lb">Notes de frais</div><h2>'+nxE(s?staffName(s):'Aucun collaborateur')
        +(sl.length>1?'<button class="sgfh-chg" data-nf="chg" title="Changer de collaborateur">'+nxSvg('fwd')+'</button>':'')+'</h2><div class="sgfh-meta">'+nxE(meta)+'</div></div></div>'
      +'<div class="sgfh-per"><span class="lbl">'+nxE(MOISL[NF.m]+' '+NF.y)+'</span></div></div>'; };
  const chiffres=()=>{ const L=DS.by('projectcost','STAFF_ID',NF.staff).filter(r=>r.DATEYEAR===NF.y&&r.DATEMONTH===NF.m), T=nfTotals(L), st=r=>+r.PROJECTCOSTSTATECODE||0;
    const ctl=L.filter(r=>st(r)===0||st(r)===2).length, ref=L.filter(r=>st(r)===1).length, k=(l,v,s,c,ti)=>'<div class="nx-kpi"'+(ti?' title="'+nxE(ti)+'"':'')+'><div class="l">'+l+'</div><div class="v'+(c?' '+c:'')+'">'+v+'</div>'+(s?'<div class="s">'+s+'</div>':'')+'</div>';
    return '<div class="nx-kpis sgfh-kp">'+k('Frais du mois',ch(T.tot),L.length+' note'+(L.length>1?'s':''))+k('Facturables',ch(T.fac),T.tot?Math.round(T.fac/T.tot*100)+' % du montant':'')
      +k('Remboursables',ch(T.rem),T.ris?'dont '+num(T.ris)+' CHF ristournés':'au collaborateur')+k('À contrôler',String(ctl),'','','Notes de frais saisies ou corrigées, pas encore approuvées')
      +k('Refusées',String(ref),ref?'à corriger':'',ref?'sgfh-neg':'')+'</div>'; };
  /* ── zone de travail « épurée » (25.11.2026, proposition 1 choisie par Paulo parmi 5 — maquette subgestion3/_backup_20261125_maquette_notes_de_frais/) :
     présentation du devis et du contrôle des coûts. Une seule barre en texte (mois ‹ ›, actions, Présentation ▾, Imprimer ; Fonctions ▾ à droite), tableau à titres
     gris sur filet noir (affaire et genre de frais en entier, statut en pastille), totaux sous la colonne Montant, le tableau s'arrête à la dernière note.
     L'écran du moteur reste dessiné dessous, masqué (son dessin tient l'en-tête et la zone à jour) ; mêmes actions que lui (editCost, mêmes règles de
     duplication, de suppression et de statut). Colonnes : catalogue « notesfrais » du bloc 57 (Présentation ▾ ; remplace « Colonnes supplémentaires »). ── */
  const U={sel:new Set(),der:null,cle:''}, st=r=>+r.PROJECTCOSTSTATECODE||0, prj=r=>DS.get('project',r.PROJECT_ID)||{};
  const nomT=(t,id)=>{ try{ return nm(DS.get(t,id))||''; }catch(_){ return ''; } };
  const genre=r=>nomT('projectcostcategory',r.COSTCATEGORY_ID), groupe=r=>nomT('projectcostcategorygroup',r.COSTCATEGORYGROUP_ID);
  const pl=(n,x)=>n+' '+x+(n>1?'s':''), E=nxE;
  const pas=r=>{ const s=st(r); return s===3?'<span class="sgfh-st ok">'+nxSvg('check')+'</span>':s===1?'<span class="sgfh-st ref">!</span>':s===2?'<span class="sgfh-st cor">↺</span>':'<span class="sgfh-st sgc-st0"></span>'; };
  const oui=v=>v?'<span class="sgnf-ok">'+nxSvg('check')+'</span>':'<span class="sgnf-non">—</span>';
  const lignes=()=>DS.by('projectcost','STAFF_ID',NF.staff).filter(r=>r.DATEYEAR===NF.y&&r.DATEMONTH===NF.m).sort((a,b)=>pcDate(a)-pcDate(b)||cmp(a.ID,b.ID));
  const choisies=()=>[...U.sel].map(id=>DS.get('projectcost',id)).filter(r=>r&&r.STAFF_ID===NF.staff&&r.DATEYEAR===NF.y&&r.DATEMONTH===NF.m);
  const STD=['date','aff','frais','qte','desc','piece','etat','fact','remb','montant'];
  const CAT={
    date:{t:'Date',cat:'Note de frais',nw:1,v:r=>dfrT(diso(pcDate(r)))},
    aff:{t:'Affaire',l:'Affaire (numéro et désignation)',cat:'Affaire',w:210,f:r=>'<b class="n">'+E(prj(r).NUMBER||'')+'</b><small>'+E(prj(r).TITLE||'')+'</small>',v:r=>[prj(r).NUMBER,prj(r).TITLE].filter(Boolean).join(' ')},
    affn:{t:'N° affaire',l:'Numéro de l’affaire',cat:'Affaire',nw:1,v:r=>prj(r).NUMBER||''},
    afft:{t:'Désignation de l’affaire',cat:'Affaire',v:r=>prj(r).TITLE||''},
    ouv:{t:'Ouvrage',cat:'Affaire',nw:1,v:r=>(DS.get('subproject',r.SUBPROJECT_ID)||{}).CODE||''},
    phase:{t:'Phase',cat:'Affaire',v:r=>nomT('projectphase',r.PHASE_ID)},
    sphase:{t:'Phase partielle',cat:'Affaire',v:r=>nomT('projectsubphase',r.SUBPHASE_ID)},
    frais:{t:'Frais',l:'Genre de frais (et son groupe)',cat:'Note de frais',w:175,f:r=>'<b>'+E(genre(r))+'</b><small>'+E(groupe(r))+'</small>',v:r=>[groupe(r),genre(r)].filter(Boolean).join(' › ')},
    genre:{t:'Genre de frais',cat:'Note de frais',v:genre},
    grp:{t:'Groupe de frais',cat:'Note de frais',v:groupe},
    desc:{t:'Désignation',cat:'Note de frais',w:170,v:r=>r.DESCRIPTION||''},
    piece:{t:'N° pièce',cat:'Note de frais',nw:1,v:r=>r.DOCUMENTNUMBER||''},
    qte:{t:'Quantité',cat:'Montants',r:1,nw:1,v:r=>+r.QUANTITY?num(+r.QUANTITY)+(r.UNIT?' '+r.UNIT:''):''},
    unite:{t:'Unité',cat:'Montants',nw:1,v:r=>r.UNIT||''},
    pu:{t:'Prix unitaire',cat:'Montants',r:1,nw:1,v:r=>r.UNITPRICE==null||r.UNITPRICE===''?'':num(+r.UNITPRICE)},
    tva:{t:'Taux TVA',cat:'Montants',r:1,nw:1,v:r=>r.VATRATE==null||r.VATRATE===''?'':num(+r.VATRATE,1)+' %'},
    devise:{t:'Monnaie',l:'Monnaie (étrangère : avec le cours)',cat:'Montants',nw:1,v:r=>r.FOREIGNCURRENCYCODE?r.FOREIGNCURRENCYCODE+(r.FOREIGNCURRENCYRATE?' · cours '+r.FOREIGNCURRENCYRATE:''):'CHF'},
    montant:{t:'Montant CHF',cat:'Montants',r:1,nw:1,f:r=>'<b>'+num(pcAmount(r))+'</b>',v:r=>num(pcAmount(r)),sum:L=>num(L.reduce((a,r)=>a+pcAmount(r),0))},
    etat:{t:'Statut',cat:'Contrôle',nw:1,f:r=>'<span class="sgnf-st s'+st(r)+'">'+pas(r)+'<span>'+E(TSTATE[st(r)]||'')+'</span></span>',v:r=>TSTATE[st(r)]||''},
    fact:{t:'Facturable',cat:'Facturation',c:1,f:r=>oui(r.ISCHARGEABLE),v:r=>r.ISCHARGEABLE?'Oui':'Non'},
    facture:{t:'Facturé',cat:'Facturation',c:1,f:r=>oui(r.ISCHARGED),v:r=>r.ISCHARGED?'Oui':'Non'},
    factle:{t:'Facturé le',cat:'Facturation',nw:1,v:r=>r.CHARGEDDATE?dfrT(String(r.CHARGEDDATE).slice(0,10)):''},
    remb:{t:'Remboursable',th:'Rembours.',l:'Remboursable au collaborateur',cat:'Remboursement',c:1,f:r=>oui(r.ISREFUNDABLE)+(r.ISREFUNDABLE&&r.ISREFUNDED?'<small>ristourné</small>':''),v:r=>r.ISREFUNDABLE?(r.ISREFUNDED?'Oui · ristourné':'Oui'):'Non'},
    risto:{t:'Ristourné',l:'Ristourné (remboursé au collaborateur)',cat:'Remboursement',c:1,f:r=>oui(r.ISREFUNDED),v:r=>r.ISREFUNDED?'Oui':'Non'}};
  const catalogue=()=>{ if(typeof SGTAB!=='undefined'&&!SGTAB.def.notesfrais&&typeof sgtabDef==='function') sgtabDef('notesfrais',{titre:'Notes de frais',std:STD,cat:CAT}); };
  const colonnes=()=>{ catalogue(); return typeof SGTAB!=='undefined'&&SGTAB.def.notesfrais?sgtabCols('notesfrais'):STD.map(k=>Object.assign({k},CAT[k])); };
  const cellules=(cols,r)=>typeof sgtabCellules==='function'?sgtabCellules(cols,r,null):cols.map(c=>'<td>'+(c.f?c.f(r):E(c.v(r)))+'</td>').join('');
  const entete=cols=>typeof sgtabEntete==='function'?sgtabEntete(cols):'<tr>'+cols.map(c=>'<th>'+E(c.th||c.t)+'</th>').join('')+'</tr>';
  const bt=(a,t,o)=>'<button class="sgnf-b'+(o&&o.c?' '+o.c:'')+'" data-nfa="'+a+'"'+(o&&o.dis?' disabled':'')+(o&&o.ti?' title="'+E(o.ti)+'"':'')+'>'+(o&&o.i?nxSvg(o.i):'')+(t?'<span>'+t+'</span>':'')+'</button>';
  const sep='<span class="sgnf-sep"></span>';
  /* Approuver / Refuser / Réinitialiser : administrateur seulement (05.12.2026, Paulo : « élément visible uniquement pour admin ») */
  const statOk=()=>typeof sgAdmin==='function'&&sgAdmin();
  const barre=L=>{ const n=choisies().length, pres=typeof SGTAB!=='undefined';
    return '<div class="sgnf-bar">'+bt('prev','',{i:'prev',c:'ic',ti:'Mois précédent'})+bt('mois',E(MOISL[NF.m]+' '+NF.y)+' ▾',{c:'sgnf-per',ti:'Choisir le mois'})+bt('next','',{i:'next',c:'ic',ti:'Mois suivant'})
      +bt('auj','Ce mois',{ti:'Revenir au mois en cours'})+sep+bt('new','Nouvelle note',{i:'plus',ti:'Créer une nouvelle note de frais'})+bt('dup','Dupliquer ▾',{i:'dup',dis:!n})
      +bt('edit','Modifier',{i:'edit',dis:n!==1,ti:'Modifier la note de frais (double-clic)'})+bt('del','Supprimer',{i:'minus',dis:!n,c:'rg'})
      +(statOk()?sep+bt('s3','Approuver',{dis:!n})+bt('s1','Refuser',{dis:!n})+bt('s0','Réinitialiser',{dis:!n}):'')
      +(pres?sep+bt('pres','Présentation ▾',{i:'list',ti:'Colonnes du tableau : Standard, présentations enregistrées, Personnalisé …'})+(statOk()?bt('imp','Imprimer',{i:'print',dis:!L.length,ti:'Notes de frais du mois (PDF)'}):''):'')   /* Imprimer : administrateur seulement (05.12.2026, Paulo, essai « Chef de projet » : « supprimer ») */
      +'<span class="sgnf-fin"></span><span class="sgnf-nb">'+(n?pl(n,'choisie')+' sur ':'')+pl(L.length,'note')+'</span>'+(statOk()?bt('fn','Fonctions ▾'):'')+'</div>'; };   /* Fonctions : administrateur seulement (05.12.2026, Paulo) */
  const tableau=(L,cols)=>{ const T=nfTotals(L), n=cols.length, iM=cols.findIndex(c=>c.k==='montant');
    const ligne=(cl,lib,v)=>iM<0?'<tr class="'+cl+'"><td colspan="'+n+'" class="lib g">'+lib+' : '+v+' CHF</td></tr>'
      :'<tr class="'+cl+'">'+(iM?'<td colspan="'+iM+'" class="lib">'+lib+'</td>':'')+'<td class="r">'+v+'</td>'+(n-iM-1?'<td colspan="'+(n-iM-1)+'"'+(iM?'':' class="lib g"')+'>'+(iM?'':lib)+'</td>':'')+'</tr>';
    return '<table class="nx-tbl sgtab-t sgnf-t"><thead>'+entete(cols)+'</thead><tbody>'
      +L.map(r=>'<tr data-nfid="'+E(r.ID)+'"'+(U.sel.has(r.ID)?' class="on"':'')+'>'+cellules(cols,r)+'</tr>').join('')+'</tbody><tfoot>'
      +ligne('t','Total du mois · '+pl(L.length,'note'),num(T.tot))+ligne('s','dont facturable',num(T.fac))
      +ligne('s','dont remboursable au collaborateur'+(T.ris?' · '+num(T.ris)+' déjà ristourné':''),num(T.rem))+'</tfoot></table>'; };
  const vide=()=>'<div class="sgnf-vide"><b>Aucune note de frais en '+E(MOISL[NF.m].toLowerCase()+' '+NF.y)+'.</b><span>Les frais du mois s’affichent ici dès la première saisie.</span>'
    +bt('new','Nouvelle note de frais',{i:'plus',c:'pri'})+'</div>';
  const dessinerZone=z=>{ const cle=NF.staff+'|'+NF.y+'|'+NF.m; if(cle!==U.cle){ U.cle=cle; U.sel.clear(); U.der=null; }
    const L=lignes(), ids=new Set(L.map(r=>r.ID)); [...U.sel].forEach(id=>{ if(!ids.has(id)) U.sel.delete(id); });
    const sc=z.scrollTop; z.innerHTML=barre(L)+(L.length?tableau(L,colonnes()):vide()); z.scrollTop=sc; };
  /* actions : celles de l'écran du moteur */
  const actions=(V0,z,maj)=>{
    const aller=(y,m)=>{ NF.y=y; NF.m=m; V0.draw(); maj(); };
    const pas1=k=>{ let m=NF.m+k, y=NF.y; if(m<0){ m=11; y--; } if(m>11){ m=0; y++; } aller(y,m); };
    const nouveau=()=>{ const t=new Date(); editCost(null,{staff:NF.staff,date:new Date(NF.y,NF.m,NF.y===t.getFullYear()&&NF.m===t.getMonth()?t.getDate():1)}); };
    const modifier=r=>{ r=r||(choisies().length===1?choisies()[0]:null); if(r) editCost(r,{staff:NF.staff}); };
    const etat=async v=>{ if(!statOk()) return; const rs=choisies(); if(!rs.length){ toast('Choisissez des notes de frais (Cmd-clic, Maj-clic).',true); return; }
      await DS.commit(rs.map(r=>({t:'projectcost',id:r.ID,val:{...r,PROJECTCOSTSTATECODE:v}}))); toast(pl(rs.length,'note')+' de frais : '+TSTATE[v]+'.'); };
    const dupliquer=async k=>{ const rs=choisies(); if(!rs.length) return; const ids=DS.newIds('projectcost',rs.length);
      await DS.commit(rs.map((r,i)=>{ const d=pcDate(r); d.setMonth(d.getMonth()+k); return {t:'projectcost',id:ids[i],val:{...r,ID:ids[i],DATEYEAR:d.getFullYear(),DATEMONTH:d.getMonth(),DATEDAY:d.getDate(),PROJECTCOSTSTATECODE:0,ISCHARGED:0,CHARGEDDATE:null,ISREFUNDED:0}}; }));
      toast(pl(rs.length,'note')+' de frais dupliquée'+(rs.length>1?'s':'')+(k?' dans le mois suivant':'')+'.'); if(k) pas1(1); };
    const supprimer=async()=>{ const rs=choisies(); if(!rs.length) return; if(rs.some(r=>st(r)===3||r.ISCHARGED)){ toast('Frais approuvé ou facturé : suppression impossible.',true); return; }
      if(await confirmDlg(rs.length>1?'Voulez-vous vraiment supprimer ces '+rs.length+' notes de frais ?':'Voulez-vous vraiment supprimer cette note de frais ?','Supprimer')){ await DS.commit(rs.map(r=>({t:'projectcost',id:r.ID,val:null}))); U.sel.clear(); } };
    const nomS=()=>{ const x=DS.get('staff',NF.staff); return x?staffName(x):''; };
    const imprimer=()=>{ const L=lignes(); if(typeof sgtabImprimer!=='function'||!L.length) return; colonnes();
      sgtabImprimer('notesfrais',L,null,{cle:'Liste · Notes de frais',titre:'Notes de frais',lb:'Notes de frais · Documents',type:'Notes de frais',sous:nomS()+' · '+MOISL[NF.m]+' '+NF.y,
        meta:[['Collaborateur',nomS()],['Mois',MOISL[NF.m]+' '+NF.y],['Notes',String(L.length)]],total:{lib:'Total'}}); };
    const fonctions=()=>{ const n=choisies().length; return [
      {t:'Marquer comme ristourné (remboursé)',dis:!n,fn:()=>DS.commit(choisies().filter(r=>r.ISREFUNDABLE).map(r=>({t:'projectcost',id:r.ID,val:{...r,ISREFUNDED:1}})))},
      {t:'Annuler « ristourné »',dis:!n,fn:()=>DS.commit(choisies().map(r=>({t:'projectcost',id:r.ID,val:{...r,ISREFUNDED:0}})))},'-',
      {t:'Copier le tableau dans le presse-papier',fn:()=>typeof sgtabCopie==='function'?sgtabCopie(z):toast('Copie indisponible.',true)},
      {t:'Exporter le tableau dans un fichier CSV …',fn:()=>{ colonnes(); if(typeof sgtabCsv==='function') sgtabCsv('notesfrais',lignes(),null,'Notes_de_frais_'+NF.y+'-'+String(NF.m+1).padStart(2,'0')); }},'-',
      {t:'Rapport mensuel …',fn:()=>{ if(typeof window.sgRapportFrais==='function'){ window.sgRapportFrais(NF.staff,NF.y,NF.m); return; }   /* Rapport des notes de frais (05.12.2026, sg3_rapport_frais.js) */
        NFR.staff=NF.staff; NFR.per='Mois'; NFR.y=NF.y; NFR.i=NF.m; go('frais-rapport'); }}]; };
    const ligne=r=>{ if(!U.sel.has(r.ID)){ U.sel.clear(); U.sel.add(r.ID); U.der=r.ID; dessinerZone(z); } const n=choisies().length; return [
      {t:'Modifier la note de frais …',dis:n!==1,fn:()=>modifier(r)},{t:'Dupliquer',fn:()=>dupliquer(0)},{t:'Dupliquer dans le mois suivant',fn:()=>dupliquer(1)},'-',
      ...(statOk()?[{t:'Approuver',fn:()=>etat(3)},{t:'Refuser',fn:()=>etat(1)},{t:'Réinitialiser',fn:()=>etat(0)},'-']:[]),
      ...(statOk()?[{t:'Marquer comme ristourné (remboursé)',fn:()=>DS.commit(choisies().filter(x=>x.ISREFUNDABLE).map(x=>({t:'projectcost',id:x.ID,val:{...x,ISREFUNDED:1}})))},'-']:[]),
      {t:'Supprimer …',danger:true,fn:supprimer}]; };
    const choisir=(id,ev)=>{ const L=lignes().map(r=>r.ID);
      if(ev&&ev.shiftKey&&U.der!=null&&L.includes(U.der)){ const a=L.indexOf(U.der), b=L.indexOf(id); L.slice(Math.min(a,b),Math.max(a,b)+1).forEach(x=>U.sel.add(x)); }
      else if(ev&&(ev.metaKey||ev.ctrlKey)){ U.sel.has(id)?U.sel.delete(id):U.sel.add(id); U.der=id; }
      else { U.sel.clear(); U.sel.add(id); U.der=id; }
      dessinerZone(z); };
    const idDe=el=>{ const v=el.dataset.nfid; return isNaN(+v)?v:+v; };
    z.addEventListener('click',ev=>{ const a=ev.target.closest('[data-nfa]'); if(a){ if(a.disabled) return; const k=a.dataset.nfa;
        if(k==='prev') pas1(-1); else if(k==='next') pas1(1); else if(k==='auj'){ const t=new Date(); aller(t.getFullYear(),t.getMonth()); }
        else if(k==='mois') popMenu(a,MOISL.map((x,i)=>({t:x+' '+NF.y,chk:i===NF.m,fn:()=>aller(NF.y,i)})));
        else if(k==='new') nouveau(); else if(k==='edit') modifier(); else if(k==='del') supprimer();
        else if(k==='dup') popMenu(a,[{t:'Dupliquer',fn:()=>dupliquer(0)},{t:'Dupliquer dans le mois suivant',fn:()=>dupliquer(1)}]);
        else if(k==='s3') etat(3); else if(k==='s1') etat(1); else if(k==='s0') etat(0);
        else if(k==='pres'&&typeof sgtabMenu==='function'){ colonnes(); sgtabMenu('notesfrais',a,()=>dessinerZone(z)); }
        else if(k==='imp'&&statOk()) imprimer(); else if(k==='fn') popMenu(a,fonctions());
        return; }
      const l=ev.target.closest('tr[data-nfid]'); if(!l) return; const id=idDe(l), r=DS.get('projectcost',id);
      /* second clic d'un double-clic : le premier a redessiné le tableau, le navigateur n'envoie alors jamais « dblclick » (10.12.2026) */
      if(ev.detail===2&&U.der===id&&!ev.shiftKey&&!ev.metaKey&&!ev.ctrlKey&&r){ modifier(r); return; }
      choisir(id,ev); z.focus({preventScroll:true}); });
    z.addEventListener('contextmenu',ev=>{ const l=ev.target.closest('tr[data-nfid]'); if(!l||ev.altKey) return; const r=DS.get('projectcost',idDe(l)); if(!r) return;
      ev.preventDefault(); ev.stopPropagation(); sgMenuAt(ev.clientX,ev.clientY,ligne(r)); });
    /* clavier (zone active) : ↑ ↓ choisir, Entrée modifier, Suppr supprimer, Cmd-A tout choisir, Échap ne rien choisir */
    z.addEventListener('keydown',ev=>{ if(ev.target.closest('input,textarea,select,[contenteditable]')||document.querySelector('.ov')) return; const L=lignes(); if(!L.length) return;
      if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ ev.preventDefault(); const ids=L.map(r=>r.ID), i=ids.indexOf(U.der), k=i<0?(ev.key==='ArrowDown'?0:ids.length-1):Math.max(0,Math.min(ids.length-1,i+(ev.key==='ArrowDown'?1:-1)));
        choisir(ids[k],null); const tr=z.querySelector('tr[data-nfid="'+ids[k]+'"]'); if(tr) tr.scrollIntoView({block:'nearest'}); }
      else if(ev.key==='Enter'){ ev.preventDefault(); modifier(); }
      else if(ev.key==='Delete'||ev.key==='Backspace'){ ev.preventDefault(); supprimer(); }
      else if((ev.metaKey||ev.ctrlKey)&&ev.key.toLowerCase()==='a'){ ev.preventDefault(); L.forEach(r=>U.sel.add(r.ID)); dessinerZone(z); }
      else if(ev.key==='Escape'&&U.sel.size){ U.sel.clear(); dessinerZone(z); } }); };
  V.render=function(m){ R0.call(this,m); const cols=m.querySelector(':scope>.cols'); if(!cols) return; const R=cols.children[1];
    cols.style.display='none';   /* écran du moteur gardé dessous (son dessin tient la page à jour), plus affiché */
    const haut=h('div',{class:'sgnf-haut'}), z=h('div',{class:'sgnf-zone',tabindex:'0'}); m.insertBefore(haut,cols); m.append(z); document.documentElement.classList.add('sgfh-on');
    const maj=()=>{ if(haut.isConnected){ haut.innerHTML=tete()+chiffres(); dessinerZone(z); } }; maj();
    actions(this,z,maj);
    haut.addEventListener('click',e=>{ const b=e.target.closest('[data-nf="chg"]'); if(!b) return;
      popMenu(b,ch08bMyStaffs().map(s=>({t:staffName(s),chk:s.ID===NF.staff,fn:()=>{ NF.staff=s.ID; NF.g.selSet=new Set(); NF.g.sel=null; this.draw(); maj(); }}))); });
    /* le moteur redessine le tableau et ses totaux (mois, année, saisie, autre poste) : en-tête, chiffres et zone suivent */
    const foot=R&&R.lastElementChild; if(foot) new MutationObserver(maj).observe(foot,{childList:true,subtree:true}); };
} }
/* ── Imprimer les feuilles d'heures (04.12.2026) ── */
function sgfhImpMenu(){ const D=sgfhDonnees(), sl=ch08bMyStaffs();
  return [{t:'Feuille d’heures'+(D.s?' · '+staffName(D.s):'')+' · '+D.lib+' (PDF)',dis:!D.s,fn:()=>sgfhImprimer(D,[D.s.ID])},
    ...(sl.length>1?[{t:'Feuilles d’heures de tous les collaborateurs · '+D.lib+' (PDF)',fn:()=>sgfhImprimer(D,sl.map(s=>s.ID))}]:[])]; }
function sgfhImprimer(D0,ids){ try{
    const Ds=ids.map(id=>id===D0.s.ID?D0:sgfhDonnees({staff:id,a:D0.a,b:D0.b})).filter(D=>D.s&&(ids.length===1||D.L.length));
    if(!Ds.length){ toast('Aucune heure saisie dans la période.',true); return; }
    const nm=o=>o?sgfhTxt(typeof sgPhNom==='function'?sgPhNom(o):nm0(o)):'', nm0=o=>sgfhTxt(o.NAMEFR||o.NAME||''), vide=()=>['','','','','',''];
    const jour=d=>{ const t=JOURS_L[d.getDay()]; return t.charAt(0).toUpperCase()+t.slice(1)+' '+dfr(diso(d)); };
    const rows=[];
    Ds.forEach((D,i)=>{ const R=[];
      D.J.forEach(j=>{ const manque=sgfhManque(D,j); if(!j.L.length&&!j.fer&&!manque) return;
        if(!j.L.length){ R.push({c:[jour(j.d)+' · '+(j.fer?j.fer+' (férié)':'aucune saisie')],g:'g'}); return; }   /* une seule ligne */
        R.push({c:[jour(j.d)+(j.fer?' · '+j.fer:'')],g:'g'});
        j.L.forEach(r=>{ const hol=!!r.ISHOLIDAY;
          R.push({c:[sgfhHeures(r),hol?'Vacances':[sgfhNum(r.PROJECT_ID),sgfhTit(r.PROJECT_ID)].filter(Boolean).join(' '),hol?'':sgfhAct(r),
            hol?'':nm(DS.get('projectphase',r.PHASE_ID)),hol?'':nm(DS.get('projectsubphase',r.SUBPHASE_ID)),nxH(r.TIMEPERIOD)],g:''});
          const rq=sgfhTxt(r.DESCRIPTION); if(rq) R.push({c:['> '+rq],g:'x'}); });
        const c=vide(); c[0]='Total du jour'; c[5]=nxH(j.h); R.push({c,g:'s'}); });
      if(!R.length) R.push({c:['','Aucune saisie','','','',''],g:''});
      const c=vide(); c[0]='Total '+(Ds.length>1?staffName(D.s):D0.lib); c[5]=nxH(D.tot); R.push({c,g:Ds.length>1?'s':'t'});
      R[0]=Object.assign({},R[0],{saut:{forme:'chap',dy:2,num:String(i+1),nom:staffName(D.s),sous:[D0.lib,nxH(D.tot)+' h'].join(' · ')}});
      rows.push(...R); });
    const tot=Ds.reduce((t,D)=>t+D.tot,0);
    if(Ds.length>1){ const c=vide(); c[0]='Total de tous les collaborateurs'; c[5]=nxH(tot); rows.push({c,g:'t'}); }
    const D=Ds[0], ec=D.hfin-D.du;
    const meta=[['Période',D0.lib],Ds.length>1?['Collaborateurs',Ds.map(x=>staffName(x.s)).join(', ')]:['Collaborateur',staffName(D.s)],['Total heures saisies',nxH(tot)+' h']];
    if(Ds.length===1){ meta.push(['Heures prévues',nxH(D.duP)+' h']); if(D.du) meta.push(['Écart à ce jour',(ec>0?'+':'')+nxH(ec)+' h']); if(D.vac) meta.push(['Vacances restantes',nxH(D.vac.saldo)+' h']); }
    const titre=Ds.length>1?'Feuilles d’heures':'Feuille d’heures';
    if(!SGDH.ouvrir({cle:'Feuille d’heures',titre,p:null,lb:'Heures · Documents',type:'Heures',sous:D0.lib,meta,
        cols:[{t:'Horaire'},{t:'Projet'},{t:'Activité'},{t:'Phase'},{t:'Phase partielle'},{t:'Heures',r:1}],rows})) toast('Impression impossible.',true);
  }catch(e){ console.error(e); toast('Impression impossible : '+e.message,true); } }

/* ── Rapport des heures au graphisme de l'app (04.12.2026, Paulo : « adapter le graphisme en lien avec l'app ») : l'écran du moteur (h-rapport : rapports,
   journal mensuel, vacances, gestes, droits) est gardé ; sa colonne des collaborateurs est masquée et remplacée par l'en-tête de la feuille d'heures —
   bandeau jaune au nom du collaborateur (▾ = changer, parmi ch08bMyStaffs), puis les chiffres de la période (heures prévues, effectives, différence,
   solde cumulé, vacances restantes), puis la barre du moteur (#tools, déplacée sous les chiffres comme dans la feuille d'heures, rendue en quittant
   l'écran par sgfhOutilsRendre). « Imprimer » = document au papier de l'app (SGDH.ouvrir, bloc 56) ; repli : impression d'origine. ── */
{ const V=VIEWS['h-rapport']; if(V&&typeof V.render==='function'&&typeof HR!=='undefined'&&typeof hrModel==='function'){ const R0=V.render;
  const dt=x=>dfr(String(x).slice(0,10)), nb=v=>{ const n=parseFloat(String(v==null?'':v).replace(/['’\s]/g,'')); return isFinite(n)?n:null; };
  const val=(M,cle,lib)=>{ let v=M.fields&&M.fields[cle]; if((v==null||v==='')&&lib){ const n=(M.notes||[]).find(x=>x[0]===lib); if(n) v=String(n[1]).replace(/\s*h$/,''); } return v==null||v===''?null:v; };
  const tete=M=>{ const s=DS.get('staff',HR.staff), sl=ch08bMyStaffs();
    const meta=[s&&s.JOININGDATE?'Au bureau depuis le '+dt(s.JOININGDATE):'',s&&s.QUITTINGDATE?'a quitté le bureau le '+dt(s.QUITTINGDATE):'',
      s&&s.TIMELOGCOMPLETEDDATE?'heures complètes jusqu’au '+dt(s.TIMELOGCOMPLETEDDATE):''].filter(Boolean).join(' · ');
    return '<div class="sgfh-tete"><div class="sgfh-id"><span class="sgfh-ini">'+nxE(s?sgtIni(s):'—')+'</span><div class="sgfh-nm"><div class="lb">Rapport des heures · '+nxE(M.title||'')+'</div><h2>'+nxE(s?staffName(s):'Aucun collaborateur')
        +(false&&sghrChgOk()?'<button class="sgfh-chg" data-hr="chg" title="Changer de collaborateur">'+nxSvg('fwd')+'</button>':'')+'</h2><div class="sgfh-meta">'+nxE(meta)+'</div></div></div>'
      +'<div class="sgfh-per"><span class="lbl">'+nxE(M.period||'')+'</span></div></div>'; };
  const chiffres=M=>{ const k=(l,v,c,ti)=>'<div class="nx-kpi"'+(ti?' title="'+nxE(ti)+'"':'')+'><div class="l">'+l+'</div><div class="v'+(c?' '+c:'')+'">'+(v==null?'—':(()=>{ const n=nb(v); return n==null?nxE(v):(c&&n>0?'+':'')+nxH(n); })()+'<small>h</small>')+'</div></div>';
    const sg=v=>{ const n=nb(v); return n==null?'':n<-.25?'sgfh-neg':n>.25?'sgfh-pos':''; };
    if(HR.kind==='holiday'){ const H=M.H, jours=(M.rows||[]).filter(r=>!r._bold).reduce((t,r)=>t+(nb(r[1])||0),0);   /* onglet Vacances (même jour, « adapter les données au chapitre sélectionné ») */
      const v=x=>x==null?null:String(Math.round(x*100)/100);
      return '<div class="nx-kpis sgfh-kp">'+k('Droit annuel',H?v(H.annual):null,'','Droit aux vacances de l’année (CCT et contrat)')+k('Report',H?v(H.start-H.annual):null,'','Report de l’année précédente')
        +k('Droit '+(H?H.y:''),H?v(H.start):null,'','Droit de l’année, report compris')+k('Vacances saisies',val(M,'timeHolidaySpent'),'',jours+' jour'+(jours>1?'s':'')+' de vacances saisis')
        +k('Solde de vacances',val(M,'timeHolidaySaldo'),'','Droit de l’année − vacances saisies')+'</div>'; }
    const P=val(M,'timeTotalTarget','Heures prévues'), E=val(M,'timeTotalAttendance','Heures effectives'), D=val(M,'timeTotalBalance','Différence'), C=val(M,'timeTotalCumulativeBalance','Solde cumulé'), Va=val(M,'timeHolidaySaldo','Nouveau solde à reporter');
    return '<div class="nx-kpis sgfh-kp">'+k('Heures prévues',P,'','Heures prévues de la période')+k('Heures effectives',E,'','Heures saisies dans la période')
      +k('Différence',D,sg(D),'Heures effectives − heures prévues de la période')+k('Solde cumulé',C,sg(C),'Depuis le 1er janvier jusqu’à la fin de la période')
      +k('Vacances restantes',Va,'','Solde de vacances à reporter (droit, report, vacances saisies)')+'</div>'; };
  /* Trimestriel et Semestriel retirés (même jour, Paulo : « à supprimer ») ; un choix enregistré sur l'un d'eux revient au rapport mensuel */
  /* Journal annuel (05.12.2026, Paulo : « créer un journal annuel », « avec les mêmes données que le journal mensuel mais par année ») ; Heures supplémentaires
     placé avant Vacances (même jour, « déplacer avant vacances ») */
  const SGHR_ONG=[['week','Hebdomadaire'],['month','Mensuel'],['year','Annuel'],['journal','Journal mensuel'],['jan','Journal annuel'],['hsup','Heures supplémentaires'],['holiday','Vacances']];
  /* Heures supplémentaires (même jour, Paulo : « ajouter également la situation des heures supplémentaires ») : onglet propre à l'app (le moteur n'a pas ce
     rapport) — l'écran du moteur est dessiné en rapport annuel (année, ‹ ›, collaborateur), son tableau remplacé par la situation des heures sup. de l'année
     (même calcul que le Bouclement annuel : heures effectives − heures prévues, + report de l'année précédente TARGETTIMEREDUCTION). Choix : sg3_hr_hs. */
  /* choix d'onglet lu UNE fois au chargement, puis tenu en mémoire (comme HR du moteur) : le localStorage est commun à tous les onglets du navigateur — relu
     à chaque calcul, un clic dans un autre onglet changeait le rapport affiché ici (relecture du 05.12.2026) ; il ne sert qu'à retrouver le choix au rechargement */
  const SGHR_M={hs:nxLS.get('sg3_hr_hs',false)===true,ja:nxLS.get('sg3_hr_ja',false)===true}; if(SGHR_M.hs&&SGHR_M.ja) SGHR_M.ja=false;
  const HS_ON=()=>SGHR_M.hs; window.sghrHsOn=HS_ON;
  /* Journal annuel : comme les heures supplémentaires, le moteur est dessiné en rapport annuel (année, ‹ ›) et le modèle est remplacé (jaModel, plus bas) —
     choix gardé dans sg3_hr_ja (jamais dans ds_hr du moteur, qui ne connaît pas ce rapport) */
  const JA_ON=()=>SGHR_M.ja;
  /* en arrivant sur le Rapport des heures (depuis un autre écran), le rapport annuel est affiché (17.12.2026, Paulo) ; changer d'onglet dans le rapport ne le remet pas */
  { const g0=go; go=function(v,a){ try{ const D=x=>x==='h-rapport'||x==='h-rapport-adm', dedans=typeof VIEW!=='undefined'&&VIEW&&D(VIEW.id);
      if(!dedans&&D(v)){ SGHR_M.hs=false; SGHR_M.ja=false; nxLS.set('sg3_hr_hs',false); nxLS.set('sg3_hr_ja',false); HR.kind='year'; try{ hrKeep(); }catch(_){ } } }catch(_){ } return g0.apply(this,arguments); }; }
  /* barre : les menus Récapitulatif / Rapport / Aperçu des vacances (remplacés par les onglets) deviennent « Affichage ▾ » avec leurs options */
  { const T0=V.tools; V.tools=function(){ if(HR.kind==='quarter'||HR.kind==='half'){ HR.kind='month'; try{ hrKeep(); }catch(_){} }   /* go() appelle tools() avant render() */
      if(HS_ON()||JA_ON()) HR.kind='year'; const G=(T0.call(this)||[]).slice(), rec=['week','month','quarter','half','year'].includes(HR.kind), jr=HR.kind==='journal';
      const opt=HS_ON()?[]:rec?[{t:'Toutes les colonnes',chk:HR.ext,fn:()=>{ HR.ext=!HR.ext; hrKeep(); go('h-rapport'); }}]:jr?[{t:'Détails du rapport',chk:HR.det,fn:()=>{ HR.det=!HR.det; hrKeep(); go('h-rapport'); }}]:[];
      const i=G.findIndex(g=>Array.isArray(g)&&g.some(x=>x&&x.label==='Récapitulatif'));
      /* Fonctions : « Copier le contenu du tableau dans le presse-papier » retiré (même jour, Paulo : « supprimer ») */
      G.forEach(g=>Array.isArray(g)&&g.forEach(x=>{ if(x&&x.i==='gear'&&typeof x.menu==='function'&&!x._sgSansCopie){ const m0=x.menu; x.menu=()=>(m0()||[]).filter(e=>!(e&&/^Copier le contenu du tableau/.test(e.t||'')))
            .map(e=>e&&JA_ON()&&/^Exporter le tableau/.test(e.t||'')?Object.assign({},e,{fn:()=>csvTable(HR.g,'Journal_annuel')}):e); x._sgSansCopie=1; } }));
      /* sélecteur de période : le libellé entre ‹ › devient des sélecteurs séparés — semaine, mois, année (sgPerSel, plus bas) */
      G.forEach(g=>{ if(!Array.isArray(g)||!g.some(x=>x&&x.i==='prev')) return; const sp=g.find(x=>x&&x.nodeType===1); if(!sp) return;
        const k=HS_ON()||JA_ON()?'year':HR.kind==='week'?'week':HR.kind==='month'||HR.kind==='journal'?'month':'year';
        window.sgPerSel(sp,{kind:k,cur:hrRange()[0],mAn:HR.d.getMonth(),vide:'Aucune heure saisie',
          dates:()=>(HR.staff?DS.by('timelog','STAFF_ID',HR.staff):[]).filter(r=>+r.TIMEYEAR).map(tlDate),aller:d=>{ HR.d=d; go((VIEW&&VIEW.id)||'h-rapport'); }}); });
      if(i>=0) G.splice(i,1);   /* menu « Affichage » retiré (04.12.2026, Paulo : « supprimer ») : Toutes les colonnes / Détails du rapport gardent leur dernier réglage */
      /* « Fonctions ▾ » (export CSV) réservé à l'administrateur (05.12.2026, Paulo : « supprimer fonction dans rapport des heures », puis « uniquement pour
         les collaborateurs et chef de projet […] fonction visible uniquement pour admin ») — Heures et Administration */
      if(!(typeof sgAdmin==='function'&&sgAdmin())) for(let j=G.length-1;j>=0;j--){ const g=G[j];
        if(Array.isArray(g)&&g.some(x=>x&&x.i==='gear')){ const r=g.filter(x=>!(x&&x.i==='gear')); if(r.length) G[j]=r; else G.splice(j,1); } }
      window.SGHR_G=G; return G; }; }
  /* sélecteur de période en segments (05.12.2026, Paulo : « lorsque je clique sur le sélecteur d'année, semaines, etc. ça ouvre la liste des années disponibles
     dans les données ; si aucune donnée n'existe pour l'année 2023, par exemple, ne pas afficher l'année », puis « ne pas créer un menu déroulant comme
     celui-ci, mais lorsque annuel est sélectionné afficher l'année et cliquer sur l'année pour sélectionner une année avec un menu déroulant ; pour
     mensuel, idem, mais afficher un sélecteur d'année et mois ; idem pour hebdomadaire, afficher un sélecteur semaines, mois et année ») — Rapport des
     heures et Rapport des notes de frais (sg3_rapport_frais.js). Le libellé entre ‹ › est remplacé par un, deux ou trois sélecteurs : Année (Annuel, Journal
     annuel, Heures supplémentaires, Vacances), Mois · Année (Mensuel, Journal mensuel), Semaine · Mois · Année (Hebdomadaire). Chaque liste ne montre que les
     périodes qui ont des données, plus la période affichée (cochée). Une semaine appartient au mois et à l'année de son jeudi (règle ISO). Autre année :
     même mois s'il a des données, sinon le mois le plus proche qui en a ; autre mois (hebdomadaire) : sa première semaine qui a des données.
     o = {kind:'week'|'month'|'year', cur: début de la période affichée, mAn: mois gardé quand on change d'année en annuel, dates: ()=>[Date],
     aller: d=>…, vide: texte sans données} */
  window.sgPerSel=(sp,o)=>{ const sem=o.kind==='week';
    const jeu=lu=>{ const t=new Date(lu); t.setDate(t.getDate()+3); return t; };
    const cl=sem?mondayOf(new Date(o.cur)):null, cr=sem?jeu(cl):new Date(o.cur), cy=cr.getFullYear(), cm=cr.getMonth();
    let I=null;
    const idx=()=>{ if(I) return I; const Y=new Set(), M=new Map(), W=new Map();
      (o.dates()||[]).forEach(d=>{ if(!(d instanceof Date)||isNaN(d)) return; let y=d.getFullYear(), m=d.getMonth();
        if(sem){ const lu=mondayOf(d), t=jeu(lu); y=t.getFullYear(); m=t.getMonth(); const k=y*100+m; if(!W.has(k)) W.set(k,new Map()); W.get(k).set(+lu,lu); }
        Y.add(y); if(!M.has(y)) M.set(y,new Set()); M.get(y).add(m); });
      return I={Y,M,W}; };
    const mois=y=>[...(idx().M.get(y)||[])].sort((a,b)=>a-b);
    const semaines=(y,m)=>[...(idx().W.get(y*100+m)||new Map()).values()].sort((a,b)=>a-b);
    const proche=(L,m)=>L.length?L.reduce((b,x)=>Math.abs(x-m)<Math.abs(b-m)?x:b,L[0]):null;
    const allerMois=(y,m)=>{ if(!sem){ o.aller(new Date(y,m,1)); return; } const S=semaines(y,m); if(S.length) o.aller(new Date(S[0])); };
    const vide=L=>idx().Y.size?L:[{t:o.vide||'Aucune donnée',dis:1}];
    const menuAn=el=>sgMenuSous(el,vide([...new Set([...idx().Y,cy])].sort((a,b)=>b-a).map(y=>({t:String(y),chk:y===cy,fn:()=>{ if(y===cy) return;
      if(o.kind==='year'){ o.aller(new Date(y,o.mAn==null?0:o.mAn,1)); return; } const m=proche(mois(y),cm); if(m!=null) allerMois(y,m); }}))));
    const menuMois=el=>sgMenuSous(el,vide([...new Set([...mois(cy),cm])].sort((a,b)=>a-b).map(m=>({t:MOISL[m],chk:m===cm,fn:()=>{ if(m!==cm) allerMois(cy,m); }}))));
    const menuSem=el=>{ const L=semaines(cy,cm); if(!L.some(x=>+x===+cl)) L.push(cl); L.sort((a,b)=>a-b);
      sgMenuSous(el,vide(L.map(lu=>{ const di=new Date(lu); di.setDate(di.getDate()+6);
        return {t:'Semaine '+isoWeek(lu)[1]+' · '+dfr(diso(lu)).slice(0,5)+' – '+dfr(diso(di)).slice(0,5),chk:+lu===+cl,fn:()=>{ if(+lu!==+cl) o.aller(new Date(lu)); }}; }))); };
    const seg=(t,ti,f)=>{ const b=document.createElement('span'); b.className='sghr-seg'; b.setAttribute('role','button'); b.tabIndex=0; b.title=ti;
      b.append(t); const c=document.createElement('span'); c.className='car'; c.textContent='▾'; b.append(c);
      /* index des périodes relu à chaque ouverture : la barre n'est pas refaite quand le collaborateur ou les données changent sans go (relecture du 05.12.2026) */
      b.addEventListener('click',e=>{ e.stopPropagation(); I=null; f(b); });
      b.addEventListener('keydown',e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); e.stopPropagation(); I=null; f(b); } }); return b; };
    sp.textContent=''; sp.classList.add('sghr-per'); sp.removeAttribute('role'); sp.removeAttribute('tabindex'); sp.removeAttribute('title');
    if(sem) sp.append(seg('Semaine '+isoWeek(cl)[1],'Choisir une semaine',menuSem));
    if(o.kind!=='year') sp.append(seg(MOISL[cm],'Choisir un mois',menuMois));
    sp.append(seg(String(cy),'Choisir une année',menuAn)); };
  /* tableau du rapport au graphisme des tableaux de l'app (04.12.2026, Paulo : « revoir le graphisme, plus proche du contrôle du coût ou des tableaux dans projet ») :
     le tableau du moteur reste dessiné, masqué (copie, CSV) ; à sa place un tableau nx-tbl fait du même modèle (hrModel) : titres gris sur filet noir, lignes fines,
     lignes en gras (totaux, droit, solde) sur trame bleu nuit pâle, montants à l'apostrophe, différences et soldes négatifs en rouge ; double-clic sur une inscription
     du journal = la modifier (hsEdit), comme le moteur */
  const sghrNb=v=>{ const t=String(v==null?'':v).trim(); return /^-?[\d'’]+(\.\d+)?$/.test(t)?parseFloat(t.replace(/['’]/g,'')):null; };
  const sghrFmt=n=>num(n,2);
  const sghrTableau=M=>{ if(!M||!(M.rows||[]).length) return '<div class="nx-empty">Aucune donnée pour cette période.</div>';
    const C=M.cols||[], sig=C.map(c=>/^(Différence|Solde)/.test(String(c.t||'')));
    const th=C.map(c=>'<th'+(c.r?' class="r"':'')+'>'+nxE(c.t||'')+'</th>').join('');
    const tb=M.rows.map((r,i)=>{ const cls=[r._bold?'tot':'',r._id?'sghr-ins':''].filter(Boolean).join(' ');
      const st=r._color&&!r._bold?' style="color:'+nxE(r._color)+'"':'';
      return '<tr'+(cls?' class="'+cls+'"':'')+(r._id?' data-hrid="'+nxE(r._id)+'" title="Double-clic : modifier l’inscription"':'')+st+'>'+C.map((c,j)=>{ const v=r[j]==null?'':r[j], n=c.r?sghrNb(v):null;
        const k=[c.r?'r':'',n!=null&&sig[j]?(n<-.005?'sgfh-neg':''):''].filter(Boolean).join(' ');
        let x=n!=null?sghrFmt(n):nxE(v); if(r._italic) x='<i>'+x+'</i>'; return '<td'+(k?' class="'+k+'"':'')+'>'+x+'</td>'; }).join('')+'</tr>'; }).join('');
    return '<table class="nx-tbl sghr-t"><thead><tr>'+th+'</tr></thead><tbody>'+tb+'</tbody></table>'; };
  /* collaborateur fixe (04.12.2026, Paulo : « modifier le collaborateur uniquement dans concepteur et admin, reste fixe pour les collaborateurs », puis « bloquer
     également ici pour le collaborateur ADMIN, la vision des heures des collaborateurs uniquement dans administration ») : dans Heures, chacun — administrateur
     et concepteur compris — voit son propre rapport (ME.staff), sans ▾ ; le choix du collaborateur n'existe que dans Administration ▸ Rapport des heures
     des collaborateurs (h-rapport-adm, fin de ce fichier), réservée à l'administrateur */
  const sghrChgOk=()=>typeof VIEW!=='undefined'&&!!VIEW&&VIEW.id==='h-rapport-adm'&&(typeof sgAdmin!=='function'||sgAdmin());
  const sghrFixe=()=>{ if(!sghrChgOk()&&ME.staff&&HR.staff!==ME.staff.ID){ HR.staff=ME.staff.ID; try{ hrKeep(); }catch(_){} } };
  /* listes de filtre « Période » et « Rapport » au même principe que le contrôle des heures (17.12.2026, Paulo : « modifier la liste des filtres par le même principe ») :
     remplacent la barre ‹ année › · Aujourd'hui · Imprimer · Fonctions, qui reste dessinée mais masquée (ses commandes sont appelées par la liste « Rapport ») */
  let CR=new Map();
  const sghrCrit=()=>{ try{ window.SGAH&&window.SGAH.css&&window.SGAH.css(); }catch(_){ }
    const k=HS_ON()||JA_ON()?'year':HR.kind==='week'?'week':(HR.kind==='month'||HR.kind==='journal')?'month':'year', jeu=lu=>{ const t=new Date(lu); t.setDate(t.getDate()+3); return t; };
    const D=(HR.staff?DS.by('timelog','STAFF_ID',HR.staff):[]).filter(r=>+r.TIMEYEAR).map(tlDate).filter(d=>d instanceof Date&&!isNaN(d)), M=new Map(), cur=hrRange()[0];
    const add=(key,lab,date)=>{ if(!M.has(key)) M.set(key,{key,lab,date}); };
    const dk=d=>k==='week'?['w'+(+mondayOf(d)),()=>{ const lu=mondayOf(d); return ['Semaine '+isoWeek(lu)[1]+' · '+jeu(lu).getFullYear(),lu]; }]
      :k==='month'?['m'+(d.getFullYear()*100+d.getMonth()),()=>[MOISL[d.getMonth()]+' '+d.getFullYear(),new Date(d.getFullYear(),d.getMonth(),1)]]
      :['y'+d.getFullYear(),()=>[String(d.getFullYear()),new Date(d.getFullYear(),HR.d.getMonth(),1)]];
    [...D,new Date(cur)].forEach(d=>{ const [key,f]=dk(d); if(!M.has(key)){ const [lab,date]=f(); add(key,lab,date); } });
    const kc=dk(new Date(cur))[0], L=[...M.values()].sort((a,b)=>b.key.slice(1)-a.key.slice(1)); CR=M;
    const it=x=>'<div class="i'+(x.key===kc?' on':'')+'" data-hrp="'+nxE(x.key)+'"><span>'+nxE(x.lab)+'</span></div>', ba=(a,t,ic,ti)=>'<button type="button" class="sgah-b" data-hra="'+a+'" title="'+nxE(ti)+'">'+nxSvg(ic)+nxE(t)+'</button>';
    const adm=typeof sgAdmin==='function'&&sgAdmin();
    return '<div class="sgah-crit n3"><div class="sgah-cl sgah-per"><h4><span>Période</span><span class="tg"><button type="button" class="on">'+(k==='week'?'semaines':k==='month'?'mois':'années')+'</button></span></h4><div class="l">'+L.map(it).join('')+'</div></div></div>'
      +'<div class="sgah-bar"><span class="sgah-dr">'+ba('today','Aujourd’hui','today','Revenir à la période en cours')+ba('print','Imprimer','print','Imprimer le rapport affiché')+(adm?ba('csv','CSV','export','Exporter le tableau dans un fichier CSV'):'')+'</span></div>'; };
  const sghrAct=a=>{ const G=window.SGHR_G||[], X=[]; G.forEach(g=>Array.isArray(g)&&g.forEach(x=>x&&X.push(x)));
    if(a==='today'){ const x=X.find(x=>x.i==='today'); if(x) x.fn(); } else if(a==='print'){ const x=X.find(x=>x.i==='print'); if(x) x.fn(); }
    else if(a==='csv'){ const g=X.find(x=>x.i==='gear'&&typeof x.menu==='function'), e=g&&(g.menu()||[]).find(e=>e&&/^Exporter/.test(e.t||'')); if(e) e.fn(); } };
  V.render=function(m){ sghrFixe(); if(HR.kind==='quarter'||HR.kind==='half'){ HR.kind='month'; try{ hrKeep(); }catch(_){} } if(HS_ON()||JA_ON()) HR.kind='year'; R0.call(this,m); const cols=m.querySelector('.cols'); if(!cols) return; cols.classList.add('sghr-cols');   /* texte toujours en entier (même jour) : voir sg3.css */ const L=cols.firstElementChild; if(L) L.style.display='none';
    const haut=h('div',{class:'sgnf-haut sghr-haut'}), info=h('div'), critBox=h('div',{class:'sghr-crit'}), ou=h('div',{class:'sgfh-outils'}), nav=h('div',{class:'sg-nav sghr-nav'}); ou.style.display='none'; haut.append(info,critBox,ou,nav); m.insertBefore(haut,cols);
    /* les rapports en onglets, sous la barre (même jour, Paulo : « ajouter ici les différents rapports ») */
    nav.innerHTML='<div class="sg-onglets">'+SGHR_ONG.map(([k,t])=>'<button data-hrk="'+k+'"'+((HS_ON()?k==='hsup':JA_ON()?k==='jan':HR.kind===k)?' class="on"':'')+' title="'+nxE((typeof HR_TITLE==='object'&&HR_TITLE[k])||t)+'">'+nxE(t)+'</button>').join('')+'</div>';
    nav.addEventListener('click',e=>{ const b=e.target.closest('[data-hrk]'); if(!b||b.classList.contains('on')) return; const k=b.dataset.hrk;
      SGHR_M.hs=k==='hsup'; SGHR_M.ja=k==='jan'; nxLS.set('sg3_hr_hs',SGHR_M.hs); nxLS.set('sg3_hr_ja',SGHR_M.ja);
      if(k!=='hsup'){ HR.kind=k==='jan'?'year':k; try{ hrKeep(); }catch(_){} } go('h-rapport'); });
    const tl=document.getElementById('tools'); if(tl){ ou.append(tl); document.documentElement.classList.add('sgfh-on'); }
    const Rc=L&&L.nextElementSibling, head=Rc&&Rc.firstElementChild, foot=Rc&&Rc.lastElementChild; if(head&&head.classList.contains('ph2')) head.style.display='none';   /* titre en double avec le bandeau */
    const hsBox=h('div',{class:'sghs'}); if(Rc) Rc.append(hsBox);
    const pane=head&&head.nextElementSibling, tabBox=h('div',{class:'sghr-tab'}); if(Rc&&pane){ Rc.insertBefore(tabBox,pane.nextSibling); pane.style.display='none'; }
    tabBox.addEventListener('dblclick',e=>{ const tr=e.target.closest('tr[data-hrid]'); const t=tr&&DS.get('timelog',tr.dataset.hrid); if(t&&typeof hsEdit==='function') hsEdit(t); });
    const maj=()=>{ let M=null; try{ M=hrModel(); }catch(e){ console.error(e); }
      if(HS_ON()&&M){ const S=sghsCalc(DS.get('staff',HR.staff),hrRange()[1].getFullYear()); M=Object.assign({},M,{title:'Heures supplémentaires'});
        info.innerHTML=tete(M)+sghsChiffres(S); hsBox.innerHTML=sghsTableau(S); hsBox.style.display='';
        [...Rc.children].forEach(x=>{ if(x!==hsBox) x.style.display='none'; }); return; }
      hsBox.style.display='none'; info.innerHTML=M?tete(M)+chiffres(M):''; critBox.innerHTML=M?sghrCrit():''; tabBox.innerHTML=sghrTableau(M);
      /* libellés sur une ligne (même jour, Paulo : « sur une ligne ») : un texte trop long prend les cellules vides à sa droite ; à la ligne seulement s'il ne tient toujours pas */
      /* grands tableaux (journal annuel : jusqu'à ~1'500 lignes) : passe sautée — chaque mesure refait la mise en page du tableau (7 s pour une année) ;
         leurs libellés (« Total du jour », « Total janvier 2026 ») tiennent dans la colonne Affaire */
      setTimeout(()=>{ try{ const trs=[...tabBox.querySelectorAll('table tbody tr')]; if(trs.length>300) return; trs.forEach(tr=>{ for(let i=0;i<tr.cells.length;i++){ const td=tr.cells[i]; if(!td.textContent.trim()) continue;
          td.classList.add('sghr-1l');
          /* largeur réelle du texte (Range) comparée à la place utile de la cellule (scrollWidth vaut au moins clientWidth : inutilisable ici) */
          const besoin=()=>{ const r=document.createRange(); r.selectNodeContents(td); return r.getBoundingClientRect().width; }, cs=getComputedStyle(td),
            place=()=>td.clientWidth-(parseFloat(cs.paddingLeft)||0)-(parseFloat(cs.paddingRight)||0)-2;
          if(besoin()<=place()){ td.classList.remove('sghr-1l'); continue; }
          while(besoin()>place()){ const n=td.nextElementSibling; if(!n||n.textContent.trim()) break; td.colSpan+=n.colSpan||1; n.remove(); }
          if(besoin()>place()) td.classList.remove('sghr-1l'); } }); }catch(e){ console.error(e); } },0);
      if(foot&&foot!==head&&HR.kind==='journal'&&!(M&&M.warn)) foot.style.display='none';   /* journal : ses tuiles du pied répètent les chiffres du haut */
      /* rapports hebdomadaire, mensuel et annuel sans les tuiles de vacances du pied (droit annuel, droit de l'année, vacances saisies, solde à reporter, date de
         mise à jour ; 05.12.2026, Paulo : « supprimer les données visibles sur la page rapport hebdo, mensuel, annuel ») — à l'écran seulement : le modèle les garde
         (chiffre « Vacances restantes », page de garde du document imprimé) ; l'avertissement « Aucune durée prévue … » reste */
      if(foot&&foot!==head&&['week','month','quarter','half','year'].includes(HR.kind)){ foot.querySelectorAll('.kv').forEach(x=>{ x.style.display='none'; }); if(!(M&&M.warn)) foot.style.display='none'; } };
    const d0=this.draw; this.draw=()=>{ d0(); maj(); }; maj();
    haut.addEventListener('click',e=>{ const p=e.target.closest('[data-hrp]'), a=e.target.closest('[data-hra]');
      if(p){ const x=CR.get(p.dataset.hrp); if(x&&!p.classList.contains('on')){ HR.d=x.date; try{ hrKeep(); }catch(_){ } go((VIEW&&VIEW.id)||'h-rapport'); } return; }
      if(a){ sghrAct(a.dataset.hra); return; } });
    haut.addEventListener('click',e=>{ const t=e.target.closest('[data-hr="chg"]'); if(!t||!sghrChgOk()) return;
      popMenu(t,ch08bMyStaffs().map(s=>({t:staffName(s),chk:s.ID===HR.staff,fn:()=>{ HR.staff=s.ID; try{ hrKeep(); }catch(_){} this.draw(); }}))); }); };
  /* Imprimer : le rapport affiché au papier des documents de l'app */
  /* Vacances regroupées par mois (04.12.2026, Paulo : « regrouper par mois, mais permettre d'afficher le détail dans le document à imprimer ») : à l'écran, une ligne
     par mois (jours, heures, solde en fin de mois, commentaires) ; le détail jour par jour reste dans le moteur (SGHR_DET) et dans le document (option du volet) */
  let SGHR_DET=false; const nbh=v=>{ const n=parseFloat(String(v==null?'':v).replace(/['’\s]/g,'')); return isFinite(n)?n:0; };
  const vacMois=M=>{ const det=(M.rows||[]).filter(r=>!r._bold&&/^\d{2}\.\d{2}\.\d{4}$/.test(String(r[0]||'')));
    const G=new Map(); det.forEach(r=>{ const [d,mo,y]=String(r[0]).split('.'), k=y+'-'+mo; if(!G.has(k)) G.set(k,{lib:MOISL[+mo-1]+' '+y,j:new Set(),h:0,sol:'',com:new Set()}); const g=G.get(k);
      g.j.add(r[0]); g.h+=nbh(r[3]); if(r[4]!=='') g.sol=r[4]; if(String(r[5]||'').trim()) g.com.add(String(r[5]).trim()); });
    const cols=[{t:'Mois',w:16,px:170},{t:'Jours',w:8,r:1,px:80},{t:'Durée [h]',w:10,r:1,px:100},{t:'Solde de vacances',w:14,r:1,px:140},{t:'Commentaire',w:40}];
    const gras=(M.rows||[]).filter(r=>r._bold), droit=gras.filter(r=>/^Droit/.test(String(r[1]||''))), reste=gras.filter(r=>!/^Droit/.test(String(r[1]||'')));
    const lg=r=>Object.assign(/^Vacances saisies/.test(String(r[1]||''))?[r[1],'',r[4],'','']:[r[1],'','',r[4],''],{_bold:1,_line:r._line});   /* total des vacances saisies sous la Durée */   /* ligne en gras du moteur : libellé en 2e colonne, solde en 5e */
    const out=[...droit.map(lg)];
    /* les douze mois de l'année (même jour, Paulo : « ajoute tous les mois ») : mois sans vacances en gris, 0 jour, solde reporté */
    const y=(()=>{ try{ return hrRange()[1].getFullYear(); }catch(_){ return new Date().getFullYear(); } })(); let sol=droit.length?String(droit[0][4]||''):'';
    for(let m=0;m<12;m++){ const k=y+'-'+String(m+1).padStart(2,'0'), g=G.get(k);
      if(g){ sol=g.sol||sol; out.push([g.lib,String(g.j.size),hrs(g.h),g.sol,[...g.com].join(' · ')]); }
      else out.push(Object.assign([MOISL[m]+' '+y,'0',hrs(0),sol,''],{_color:'#9a9a96'})); }
    reste.forEach(r=>out.push(lg(r)));
    return Object.assign({},M,{cols,rows:out}); };
  /* rapports hebdomadaire, mensuel et annuel sans les colonnes Vacances saisies, Heures d'appoint prévues, Heures d'appoint, Heures d'appoint prévues cumulées
     (04.12.2026, Paulo : « supprimer l'info ») — à l'écran et à l'impression ; les vacances restent dans l'onglet Vacances */
  const SGHR_SANS=/^(Vacances saisies|Heures d[’']appoint( prévues( cumulées)?)?)$/;
  /* rapport annuel sans les lignes des trimestres et des semestres (même jour, Paulo : « supprimer trimestre et semestre ») : les mois puis le total */
  const SGHR_SANS_L=/^(1er|2ème|3ème|4ème) (trimestre|semestre)$/;
  const sansCols=M=>{ if(!M||!['week','month','quarter','half','year'].includes(HR.kind)||!Array.isArray(M.cols)) return M;
    if(M.chart) M=Object.assign({},M,{chart:null});   /* « Rapport hebdomadaire : Heures d'affaires » (barres sous le tableau) retiré (04.12.2026, Paulo : « supprimer l'info ») */
    if(HR.kind==='year'&&Array.isArray(M.rows)) M=Object.assign({},M,{rows:M.rows.filter(r=>!(Array.isArray(r)&&SGHR_SANS_L.test(String(r[0]||'').trim())))});
    /* rapports mensuel et hebdomadaire sans la colonne « Solde cumulé » (même jour, Paulo : « supprimer la colonne dans mensuel », puis dans hebdomadaire) ; le chiffre du haut reste */
    const garde=M.cols.map(c=>!SGHR_SANS.test(String(c&&c.t||''))&&!((HR.kind==='month'||HR.kind==='week')&&/^Solde cumulé$/.test(String(c&&c.t||''))));
    if(garde.every(Boolean)) return M; const f=r=>Object.assign(r.filter((_,j)=>garde[j]),Object.fromEntries(Object.keys(r).filter(k=>!/^\d+$/.test(k)).map(k=>[k,r[k]])));
    return Object.assign({},M,{cols:M.cols.filter((_,j)=>garde[j]),rows:(M.rows||[]).map(r=>Array.isArray(r)?f(r):r)}); };
  /* Journal annuel : le journal mensuel du moteur, mois après mois (mêmes colonnes, mêmes lignes — inscriptions, « Total du jour »), un « Total <mois> »
     après chaque mois qui a des heures, puis le « Total <année> » ; en-tête, chiffres et avertissement = ceux du rapport annuel (heures prévues, effectives,
     différence, solde cumulé, vacances restantes de l'année) */
  /* « Total du jour » des journaux = total des arrêts de travail seulement (05.12.2026, Paulo : « total du jour uniquement visible le total pour les arrêts de
     travail, comme sur l'ancien logiciel ») : début, fin et durée effacés ; ligne gardée seulement les jours qui ont un arrêt. Sans « Détails du rapport »
     (HR.det faux), la ligne du jour est la seule ligne du jour : gardée entière. Totaux du mois et de l'année inchangés. */
  const jourArret=M=>{ if(!M||!HR.det||!Array.isArray(M.rows)) return M;
    const rows=[]; M.rows.forEach(r=>{ if(!(Array.isArray(r)&&r._bold&&!r._line&&String(r[2]||'')==='Total du jour')){ rows.push(r); return; }
      if(nbh(r[11])>0) rows.push(Object.assign(r.map((v,j)=>j===8||j===9||j===10?'':v),Object.fromEntries(Object.keys(r).filter(k=>!/^\d+$/.test(k)).map(k=>[k,r[k]])))); });
    return Object.assign({},M,{rows}); };
  const jaModel=HM0=>{ const base=HM0(), [a0,b0]=hrRange(), y=b0.getFullYear(), k0=HR.kind, d0=HR.d, rows=[]; let cols=null;
    try{ HR.kind='journal';
      for(let m=0;m<12;m++){ HR.d=new Date(y,m,1); const J=jourArret(HM0()); if(!J||!Array.isArray(J.cols)||!J.cols.length) continue; cols=cols||J.cols;
        const tot=(J.rows||[]).find(r=>r._bold&&r._line), corps=(J.rows||[]).filter(r=>r!==tot); if(!corps.length) continue;
        rows.push(...corps,Object.assign(['','','Total '+MOISL[m].toLowerCase()+' '+y,'','','','','','','',tot?tot[10]:'',tot?tot[11]:'',''],{_bold:1})); } }
    finally{ HR.kind=k0; HR.d=d0; }
    /* total de l'année sur les durées brutes (relecture du 05.12.2026 : la somme des totaux mensuels déjà arrondis pouvait s'écarter de « Heures effectives ») —
       même calcul que le « Total » du journal mensuel du moteur (DeltaSub.html, hrModel, K==='journal') : durées, et arrêts de travail = écarts entre la fin d'une
       inscription et le début de la suivante dans la journée */
    let T=0, TB=0, jour=null, prev=null; const ka=dayKey(a0), kb=dayKey(b0);
    (HR.staff?DS.by('timelog','STAFF_ID',HR.staff):[]).filter(r=>tlKey(r)>=ka&&tlKey(r)<=kb)
      .sort((x,z)=>tlKey(x)-tlKey(z)||(x.TIMEHOUR1*60+x.TIMEMINUTE1)-(z.TIMEHOUR1*60+z.TIMEMINUTE1))
      .forEach(r=>{ const k=tlKey(r); if(k!==jour){ jour=k; prev=null; } const t1=r.TIMEHOUR1*60+(r.TIMEMINUTE1||0);
        if(prev!=null&&t1>prev) TB+=(t1-prev)/60; prev=r.TIMEHOUR2!=null?r.TIMEHOUR2*60+(r.TIMEMINUTE2||0):t1; T+=+r.TIMEPERIOD||0; });
    const F=base.fields||{}, nt=(l,v)=>[l,(v==null||v===''?'—':v)+' h'];
    if(cols) rows.push(Object.assign(['','','Total '+y,'','','','','','','',hrs(T),TB?hrs(TB):'',''],{_bold:1,_line:1}));
    return Object.assign({},base,{title:'Journal annuel',cols:cols||[],rows,chart:null,
      notes:[nt('Heures prévues',F.timeTotalTarget),nt('Heures effectives',F.timeTotalAttendance),nt('Différence',F.timeTotalBalance),nt('Solde cumulé',F.timeTotalCumulativeBalance)]}); };
  if(typeof hrModel==='function'){ const HM0=hrModel; hrModel=function(){ if(JA_ON()&&HR.kind==='year') return jaModel(()=>HM0.apply(this,arguments));
      const M=HM0.apply(this,arguments); return M&&HR.kind==='holiday'&&!SGHR_DET?vacMois(M):HR.kind==='journal'?jourArret(M):sansCols(M); }; }
  /* Imprimer : le rapport affiché au papier des documents de l'app */
  if(typeof hrPrint==='function'){ const P0=hrPrint; hrPrint=function(){ try{ if(!(window.SGDH&&SGDH.ouvrir)) return P0.apply(this,arguments);
      const M=hrModel(), s=DS.get('staff',HR.staff); if(!M||!M.cols||!M.cols.length) return P0.apply(this,arguments);
      const meta=[['Période',M.period],['Collaborateur',s?staffName(s):''],...(M.notes||[]).map(([a,b])=>[a,String(b)])];
      const enRows=X=>(X.rows||[]).map(r=>({c:X.cols.map((_,j)=>r[j]==null?'':String(r[j])),g:r._bold?(r._line?'t':'s'):''})), enCols=X=>X.cols.map(c=>({t:c.t,r:c.r?1:0}));
      let opt={};
      if(HR.kind==='holiday'){ SGHR_DET=true; let Md=null; try{ Md=hrModel(); }finally{ SGHR_DET=false; }
        if(Md) opt={options:[{k:'detail',t:'Détail des jours',def:false}],selon:rg=>rg.detail?{cols:enCols(Md),rows:enRows(Md)}:null}; }
      if(SGDH.ouvrir(Object.assign({cle:'Rapport des heures · '+(M.title||''),titre:M.title||'Rapport des heures',p:null,lb:'Heures · Documents',type:'Heures',sous:M.period,meta,
          cols:enCols(M),rows:enRows(M)},opt))) return;
    }catch(e){ console.error(e); } return P0.apply(this,arguments); }; }
} }
/* ── Heures supplémentaires d'un collaborateur pour une année (04.12.2026) : mois par mois jusqu'à aujourd'hui (année en cours) ou au 31.12 ── */
function sghsCalc(s,y){ if(!s) return null; const auj=new Date(today()+'T00:00'), fin=new Date(y,11,31), a=new Date(y,0,1);
  /* borne = dernière saisie du collaborateur dans l'année (04.12.2026, Paulo : pas de différences négatives pour les mois pas encore saisis) */
  const der=DS.by('timelog','STAFF_ID',s.ID).filter(r=>r.TIMEYEAR===y).reduce((m,r)=>tlKey(r)>(m?tlKey(m):0)?r:m,null), dd=der?tlDate(der):null;
  let borne=auj<fin?auj:fin; if(!dd||dd<borne) borne=dd||new Date(y,0,0);
  const tg=targetFor(s.ID,y), rep=tg&&tg.STAFF_ID?(+tg.TARGETTIMEREDUCTION||0):0, M=hrMaps(s.ID,a,fin), mois=[]; let cum=0;
  for(let m=0;m<12;m++){ const d=new Date(y,m,1), e=new Date(y,m+1,0); if(d>(auj<fin?auj:fin)) break;
    if(d>borne){ mois.push({m,P:M.sum(d,e).P,attente:true}); continue; }
    const b=e<borne?e:borne, x=M.sum(d,b), diff=x.E-x.P; cum+=diff; mois.push({m,P:x.P,E:x.E,V:x.V,diff,cum,hs:cum+rep,enCours:b<e}); }
  const C=mois.filter(r=>!r.attente), T=C.reduce((t,r)=>({P:t.P+r.P,E:t.E+r.E,V:t.V+r.V}),{P:0,E:0,V:0}), H=typeof hrHoliday==='function'?hrHoliday(s,a,fin):null;
  const bcl=DS.get('sgbouclement',y+':'+s.ID), mode=nxLS.get('sg3_bcl_mode','vacances')==='report'?'report':'vacances';
  return {s,y,rep,mois,T,solde:T.E-T.P,hs:T.E-T.P+rep,borne,der:dd,enCours:auj<fin||borne<fin,vac:H?H.saldo:null,bcl,mode}; }
const sghsH=(v,sg)=>(sg&&v>0.005?'+':'')+nxH(Math.round(v*100)/100);
function sghsChiffres(S){ if(!S) return ''; const k=(l,v,c,ti,u)=>'<div class="nx-kpi"'+(ti?' title="'+nxE(ti)+'"':'')+'><div class="l">'+l+'</div><div class="v'+(c?' '+c:'')+'">'+v+'<small>'+(u||'h')+'</small></div></div>';
  const cl=v=>v<-.25?'sgfh-neg':v>.25?'sgfh-pos':'';
  return '<div class="nx-kpis sgfh-kp">'+k('Report '+(S.y-1),sghsH(S.rep,1),cl(S.rep),'Heures supplémentaires reportées de l’année précédente (bouclement)')
    +k('Solde '+S.y+(S.der?' au '+dfr(diso(S.borne)).slice(0,5):''),sghsH(S.solde,1),cl(S.solde),'Heures effectives − heures prévues du 1er janvier à la dernière saisie ('+(S.der?dfr(diso(S.borne)):'aucune')+')')
    +k('Heures sup.'+(S.der?' au '+dfr(diso(S.borne)).slice(0,5):''),sghsH(S.hs,1),cl(S.hs),'Solde de l’année + report, jusqu’à la dernière saisie')
    +k('Heures effectives',nxH(Math.round(S.T.E*100)/100),'','Heures saisies du 1er janvier au '+dfr(diso(S.borne)))+'</div>'; }   /* « Vacances restantes » retiré (04.12.2026, Paulo : « supprimer ») : onglet Vacances */
/* colonnes « dont vacances » et « Cumul » retirées (04.12.2026, Paulo ; le cumul se lit dans « Heures sup. », report compris) : les vacances restent comptées dans les heures effectives */
function sghsTableau(S){ if(!S) return '<div class="nx-empty">Aucun collaborateur.</div>';
  const cl=v=>v<-.25?' class="r sgfh-neg"':v>.25?' class="r sgfh-pos"':' class="r"';
  const L=S.mois.map(r=>r.attente?'<tr class="sghs-att" title="Aucune heure saisie : mois pas encore compté"><td>'+nxE(MOISL[r.m]+' '+S.y)+' <small>pas encore saisi</small></td><td class="r">'+nxH(Math.round(r.P*100)/100)+'</td><td class="r">—</td><td class="r">—</td><td class="r">—</td></tr>'
    :'<tr><td>'+nxE(MOISL[r.m]+' '+S.y)+(r.enCours?' <small>au '+nxE(dfrT(diso(S.borne)).slice(0,5))+'</small>':'')+'</td><td class="r">'+nxH(Math.round(r.P*100)/100)+'</td><td class="r">'+nxH(Math.round(r.E*100)/100)+'</td>'
    +'<td'+cl(r.diff)+'>'+sghsH(r.diff,1)+'</td><td'+cl(r.hs)+'><b>'+sghsH(r.hs,1)+'</b></td></tr>').join('');
  const att=S.mois.some(r=>r.attente)?'Mois sans heures saisies : pas encore comptés (calcul jusqu’à la dernière saisie, '+(S.der?dfr(diso(S.borne)):'aucune')+'). ':'';
  const b=S.bcl, etat=b&&b.TRANSFERE?'Bouclement '+S.y+' validé et transféré sur '+(S.y+1):b&&b.VALIDE?'Bouclement '+S.y+' validé'+(b.VALIDE_LE?' le '+dfr(String(b.VALIDE_LE).slice(0,10)):''):S.enCours?'Année en cours : bouclement au 31 décembre (Administration ▸ Ressources humaines ▸ Bouclement annuel)':'Bouclement '+S.y+' pas encore validé';
  return '<div class="sghs-t"><h4>Situation des heures supplémentaires · '+S.y+'</h4><table class="nx-tbl"><thead><tr><th>Mois</th><th class="r">Heures prévues</th><th class="r" title="Vacances comprises">Heures effectives</th>'
    +'<th class="r">Différence</th><th class="r" title="Report de l’année précédente compris">Heures sup.</th></tr></thead><tbody>'
    +'<tr class="sub"><td>Report '+(S.y-1)+'</td><td></td><td></td><td></td><td'+cl(S.rep)+'><b>'+sghsH(S.rep,1)+'</b></td></tr>'+L
    +'<tr class="tot"><td>Total '+S.y+(S.der&&S.enCours?' au '+nxE(dfrT(diso(S.borne))):'')+'</td><td class="r">'+nxH(Math.round(S.T.P*100)/100)+'</td><td class="r">'+nxH(Math.round(S.T.E*100)/100)+'</td>'
    +'<td'+cl(S.solde)+'>'+sghsH(S.solde,1)+'</td><td'+cl(S.hs)+'><b>'+sghsH(S.hs,1)+'</b></td></tr></tbody></table>'
    +'<p class="sghs-n">'+nxE(att+etat)+'. Heures sup. positives au 31.12 : '+(S.mode==='vacances'?'compensées en vacances (contrat du bureau)':'reportées en heures sur l’année suivante')+'.</p></div>'; }
/* impression de l'onglet Heures supplémentaires */
if(typeof hrPrint==='function'){ const P1=hrPrint; hrPrint=function(){ if(!((typeof window.sghrHsOn==='function'?window.sghrHsOn():nxLS.get('sg3_hr_hs',false)===true)&&window.SGDH&&SGDH.ouvrir)) return P1.apply(this,arguments);
  try{ const S=sghsCalc(DS.get('staff',HR.staff),hrRange()[1].getFullYear()); if(!S) return; const f=v=>sghsH(v,1), n=v=>nxH(Math.round(v*100)/100);
    SGDH.ouvrir({cle:'Heures supplémentaires',titre:'Heures supplémentaires',p:null,lb:'Heures · Documents',type:'Heures',sous:String(S.y),
      meta:[['Période',String(S.y)+(S.der?' (jusqu’à la dernière saisie, '+dfr(diso(S.borne))+')':'')],['Collaborateur',staffName(S.s)],['Report '+(S.y-1),f(S.rep)+' h'],['Heures sup.',f(S.hs)+' h']],
      cols:[{t:'Mois'},{t:'Heures prévues',r:1},{t:'Heures effectives',r:1},{t:'Différence',r:1},{t:'Heures sup.',r:1}],
      rows:[{c:['Report '+(S.y-1),'','','',f(S.rep)],g:''},...S.mois.map(r=>r.attente?{c:[MOISL[r.m]+' '+S.y+' (pas encore saisi)',n(r.P),'—','—','—'],g:''}:{c:[MOISL[r.m]+' '+S.y,n(r.P),n(r.E),f(r.diff),f(r.hs)],g:''}),
        {c:['Total '+S.y,n(S.T.P),n(S.T.E),f(S.solde),f(S.hs)],g:'t'}]});
  }catch(e){ console.error(e); return P1.apply(this,arguments); } }; }

/* ── Administration ▸ Rapport des heures des collaborateurs (04.12.2026, Paulo : « la vision des heures des collaborateurs uniquement dans administration ») :
   le même écran que Heures ▸ Rapport des heures (onglets, chiffres, impression), avec le ▾ pour choisir le collaborateur parmi ch08bMyStaffs. Écran du domaine
   Administration (SG_DOM, sg3.js) : refusé à qui n'est pas administrateur (sgVueOk). Les go('h-rapport') du moteur et des onglets, lancés depuis cet écran,
   y restent (drapeau SGHR_A posé par les clics dans la page, comme le Journal des heures). ── */
{ const V=VIEWS['h-rapport']; if(V){ VIEWS['h-rapport-adm']=Object.create(V);
  let SGHR_A=false;
  const ici=()=>typeof VIEW!=='undefined'&&VIEW&&VIEW.id==='h-rapport-adm';
  ['click','keydown'].forEach(t=>document.addEventListener(t,e=>{ if(ici()&&e.target&&e.target.closest&&e.target.closest('#main,#tools,.menu')){ SGHR_A=true; setTimeout(()=>{ SGHR_A=false; },0); } },true));
  const g0=go; go=function(v,...a){ return g0.call(this,v==='h-rapport'&&SGHR_A&&ici()?'h-rapport-adm':v,...a); }; } }
