/* ══ Bloc 63 · Notes de frais ▸ Rapport des notes de frais (05.12.2026) ══════════════════════════════════════════════════════════════════════════════
   Demande de Paulo : « rapport des notes de frais avec le même fonctionnement et classement que les heures ». Même page que Heures ▸ Rapport des heures
   (sg3_feuille.js) : bandeau jaune au nom du collaborateur, chiffres de la période, barre du moteur déplacée sous les chiffres (‹ période ▾ ›, Aujourd'hui,
   Imprimer, Fonctions), rapports en onglets, tableau nx-tbl — mêmes classes (sgfh-*, sghr-*), donc même graphisme dans les six visuels.
   Onglets (même classement que les heures) : Hebdomadaire et Mensuel (une ligne par jour), Annuel (une ligne par mois) — notes, montant, facturable,
   remboursable, ristourné — ; Journal mensuel et Journal annuel (une ligne par note de frais, total par mois et de l'année). Le libellé de la période
   ouvre la liste des seules périodes où le collaborateur a des notes de frais (comme le Rapport des heures). Double-clic sur une note = la modifier (editCost).
   Chapitre Notes de frais (frais-rapport-sg) : chacun voit son propre rapport (ME.staff) ; Administration ▸ Rapport des notes de frais des collaborateurs
   (frais-rapport-sg-adm, administrateur) : choix du collaborateur (▾). Droit : celui des notes de frais de l'ancien logiciel (« expenses »), appliqué par la porte
   du moteur et le menu parce que l'identifiant commence par « frais » (CH08B_VIEWS /^frais/, comme h-rapport-adm par /^h-/ ; relecture du 05.12.2026 : un
   identifiant en nx- y échappait).
   Données lues seulement (projectcost) : rien n'est écrit. Le rapport du moteur (frais-rapport) reste dans Archives ▸ Heures. Débogage : window.SGRF. */
{ if(typeof VIEWS!=='undefined'&&typeof DS!=='undefined'&&typeof pcDate==='function'){
  const RF_ONG=[['week','Hebdomadaire'],['month','Mensuel'],['year','Annuel'],['journal','Journal mensuel'],['jan','Journal annuel']];
  const RF_TITRE={week:'Rapport hebdomadaire',month:'Rapport mensuel',year:'Rapport annuel',journal:'Journal mensuel',jan:'Journal annuel'};
  /* rapport choisi : lu une fois au chargement puis tenu en mémoire (le localStorage est commun à tous les onglets du navigateur), gardé pour le rechargement */
  const RF={staff:null,kind:(()=>{ const k=nxLS.get('sg3_rf_kind','month'); return RF_TITRE[k]?k:'month'; })(),d:new Date()};
  const ADM='frais-rapport-sg-adm', vueId=()=>(typeof VIEW!=='undefined'&&VIEW&&VIEW.id)||'frais-rapport-sg';
  const chgOk=()=>vueId()===ADM&&(typeof sgAdmin!=='function'||sgAdmin());
  const fixe=()=>{ const sl=typeof ch08bMyStaffs==='function'?ch08bMyStaffs():[];
    if(!chgOk()){ if(ME.staff){ RF.staff=ME.staff.ID; return; } if(!RF.staff||!sl.some(s=>s.ID===RF.staff)) RF.staff=(sl[0]||{}).ID||null; return; }   /* sans collaborateur lié : le premier permis, comme le moteur pour les heures */
    if(!RF.staff||!sl.some(s=>s.ID===RF.staff)) RF.staff=((ME.staff&&sl.some(s=>s.ID===ME.staff.ID))?ME.staff:(sl[0]||{})).ID||null; };
  const rang=()=>{ const d=RF.d, y=d.getFullYear(), m=d.getMonth();
    if(RF.kind==='week'){ const a=mondayOf(d), b=new Date(a); b.setDate(b.getDate()+6); const w=isoWeek(a); return [a,b,'Semaine '+w[1]+' / '+w[0]+' ('+dfr(diso(a))+' – '+dfr(diso(b))+')']; }
    if(RF.kind==='month'||RF.kind==='journal') return [new Date(y,m,1),new Date(y,m+1,0),MOISL[m]+' '+y];
    return [new Date(y,0,1),new Date(y,11,31),String(y)]; };
  const aller=()=>go(vueId());
  const pas=n=>{ const d=new Date(RF.d); if(RF.kind==='week') d.setDate(d.getDate()+7*n); else if(RF.kind==='month'||RF.kind==='journal'){ d.setDate(1); d.setMonth(d.getMonth()+n); }
    else { d.setDate(1); d.setFullYear(d.getFullYear()+n); } RF.d=d; aller(); };
  /* notes de frais du collaborateur dans la période, dans l'ordre des dates */
  const notes=(a,b)=>{ const A=dayKey(a), B=dayKey(b);
    return (RF.staff?DS.by('projectcost','STAFF_ID',RF.staff):[]).filter(r=>{ const k=dayKey(pcDate(r)); return k>=A&&k<=B; }).sort((x,z)=>pcDate(x)-pcDate(z)||cmp(String(x.ID),String(z.ID))); };
  const totaux=L=>{ const S=f=>L.filter(f).reduce((t,r)=>t+pcAmount(r),0); return {n:L.length,tot:S(()=>1),fac:S(r=>r.ISCHARGEABLE),rem:S(r=>r.ISREFUNDABLE),ris:S(r=>r.ISREFUNDABLE&&r.ISREFUNDED)}; };
  const nm2=x=>typeof nm==='function'?nm(x):((x&&(x.NAMEFR||x.NAME))||'');
  /* modèle du rapport : {title, period, cols:[{t,r,m}], rows:[[…] + _bold/_line/_italic/_color/_id], T} — montants en nombres (m:1), mis en forme à l'affichage */
  const modele=()=>{ const [a,b,lbl]=rang(), K=RF.kind, L=notes(a,b), T=totaux(L), y=b.getFullYear(), rows=[]; let cols;
    const ligneT=(lib,x,f)=>Object.assign([lib,x.n||'',x.tot,x.fac,x.rem,x.ris],f||{});
    if(!L.length) cols=[];   /* aucune note de frais (ou aucun collaborateur) : message, rien à imprimer (relecture du 05.12.2026) */
    else if(K==='week'||K==='month'||K==='year'){
      cols=[{t:'Période'},{t:'Notes',r:1},{t:'Montant',r:1,m:1},{t:'Facturable',r:1,m:1},{t:'Remboursable',r:1,m:1},{t:'Ristourné',r:1,m:1}];
      if(K==='year') for(let m=0;m<12;m++){ const x=totaux(L.filter(r=>+r.DATEMONTH===m)); rows.push(ligneT(MOISL[m]+' '+y,x,x.n?null:{_color:'#9a9a96'})); }
      else for(let d=new Date(a);d<=b;d.setDate(d.getDate()+1)){ const k=dayKey(d), x=totaux(L.filter(r=>dayKey(pcDate(r))===k)); rows.push(ligneT(dLongFr(d),x,d.getDay()%6&&x.n?null:{_color:'#9a9a96'})); }
      rows.push(ligneT('Total',T,{_bold:1,_line:1})); }
    else {
      const autre=L.some(r=>r.FOREIGNCURRENCYCODE&&r.FOREIGNCURRENCYCODE!=='CHF'), ouv=L.some(r=>r.SUBPROJECT_ID);
      /* monnaie étrangère (relecture du 05.12.2026) : le prix est dans la devise, le montant en CHF (pcAmount, au cours) — colonne « Monnaie » (devise · cours) juste
         après le prix, titre « Montant CHF », comme l'écran Notes de frais ; quantité gardée en nombre (CSV) ; « Non » plutôt que vide (le document retire les colonnes vides) */
      cols=[{t:'Date'},{t:'N° d’affaire'},{t:'Affaire'},...(ouv?[{t:'Ouvrage'}]:[]),{t:'Groupe de frais'},{t:'Genre de frais'},{t:'Quantité',r:1,q:1},{t:'Unité'},{t:'Prix',r:1,m:1},
        ...(autre?[{t:'Monnaie'}]:[]),{t:'Montant CHF',r:1,m:1},{t:'Facturable'},{t:'Remboursable'},{t:'Remarque'}];
      const iM=cols.findIndex(c=>c.t==='Montant CHF'), vide=()=>cols.map(()=>'');
      const dev=r=>{ const c=r.FOREIGNCURRENCYCODE; return c&&c!=='CHF'?c+' · cours '+num(+r.FOREIGNCURRENCYRATE||1,4).replace(/0+$/,'').replace(/\.$/,''):'CHF'; };
      const ligne=r=>{ const p=DS.get('project',r.PROJECT_ID)||{};
        return Object.assign([dfr(diso(pcDate(r))),p.NUMBER||'',p.TITLE||'',...(ouv?[(DS.get('subproject',r.SUBPROJECT_ID)||{}).CODE||'']:[]),nm2(DS.get('projectcostcategorygroup',r.COSTCATEGORYGROUP_ID)),
          nm2(DS.get('projectcostcategory',r.COSTCATEGORY_ID)),r.QUANTITY==null||r.QUANTITY===''?'':+r.QUANTITY,r.UNIT||'',+r.UNITPRICE||0,...(autre?[dev(r)]:[]),pcAmount(r),
          r.ISCHARGEABLE?'Oui':'Non',r.ISREFUNDABLE?(r.ISREFUNDED?'Ristourné':'Oui'):'Non',r.DESCRIPTION||''],{_italic:1,_id:r.ID}); };
      const tot=(lib,x,f)=>{ const v=vide(); v[2]=lib; v[iM]=x.tot; return Object.assign(v,f); };
      if(K==='journal') L.forEach(r=>rows.push(ligne(r)));
      else for(let m=0;m<12;m++){ const Lm=L.filter(r=>+r.DATEMONTH===m); if(!Lm.length) continue; Lm.forEach(r=>rows.push(ligne(r))); rows.push(tot('Total '+MOISL[m].toLowerCase()+' '+y,totaux(Lm),{_bold:1})); }
      if(L.length) rows.push(tot(K==='jan'?'Total '+y:'Total',T,{_bold:1,_line:1})); }
    return {title:RF_TITRE[K],period:lbl,cols,rows,T}; };
  const fmt=(c,v)=>c&&c.m&&typeof v==='number'?num(v,2):c&&c.q&&typeof v==='number'?num(v):v==null?'':String(v);
  /* bandeau, chiffres, tableau — mêmes classes que le Rapport des heures */
  const tete=M=>{ const s=RF.staff&&DS.get('staff',RF.staff), sl=typeof ch08bMyStaffs==='function'?ch08bMyStaffs():[], dt=x=>dfr(String(x).slice(0,10));
    const meta=[s&&s.JOININGDATE?'Au bureau depuis le '+dt(s.JOININGDATE):'',s&&s.QUITTINGDATE?'a quitté le bureau le '+dt(s.QUITTINGDATE):''].filter(Boolean).join(' · ');
    return '<div class="sgfh-tete"><div class="sgfh-id"><span class="sgfh-ini">'+nxE(s?sgtIni(s):'—')+'</span><div class="sgfh-nm"><div class="lb">Rapport des notes de frais · '+nxE(M.title)
      +'</div><h2>'+nxE(s?staffName(s):'Aucun collaborateur')+(sl.length>1&&chgOk()?'<button class="sgfh-chg" data-rf="chg" title="Changer de collaborateur">'+nxSvg('fwd')+'</button>':'')
      +'</h2><div class="sgfh-meta">'+nxE(meta)+'</div></div></div><div class="sgfh-per"><span class="lbl">'+nxE(M.period)+'</span></div></div>'; };
  const chiffres=M=>{ const T=M.T, k=(l,v,u,ti)=>'<div class="nx-kpi"'+(ti?' title="'+nxE(ti)+'"':'')+'><div class="l">'+l+'</div><div class="v">'+v+'<small>'+u+'</small></div></div>', ch=v=>nxE(num(v,2));
    return '<div class="nx-kpis sgfh-kp">'+k('Notes de frais',String(T.n),'','Notes de frais de la période')+k('Montant',ch(T.tot),'CHF','Total des notes de frais de la période')
      +k('Facturable',ch(T.fac),'CHF','Notes de frais facturables au maître de l’ouvrage')+k('Remboursable',ch(T.rem),'CHF','Notes de frais remboursables au collaborateur, déjà ristournées comprises')
      +k('Ristourné',ch(T.ris),'CHF','Déjà remboursé au collaborateur')+'</div>'; };
  const tableau=M=>{ if(!M.rows.length) return '<div class="nx-empty">Aucune note de frais pour cette période.</div>';
    const th=M.cols.map(c=>'<th'+(c.r?' class="r"':'')+'>'+nxE(c.t)+'</th>').join('');
    const tb=M.rows.map(r=>{ const cls=[r._bold?'tot':'',r._id?'sghr-ins':''].filter(Boolean).join(' '), st=r._color&&!r._bold?' style="color:'+nxE(r._color)+'"':'';
      return '<tr'+(cls?' class="'+cls+'"':'')+(r._id?' data-rfid="'+nxE(r._id)+'" title="Double-clic : modifier la note de frais"':'')+st+'>'+M.cols.map((c,j)=>{ let x=nxE(fmt(c,r[j]));
        if(r._italic) x='<i>'+x+'</i>'; return '<td'+(c.r?' class="r"':'')+'>'+x+'</td>'; }).join('')+'</tr>'; }).join('');
    return '<table class="nx-tbl sghr-t"><thead><tr>'+th+'</tr></thead><tbody>'+tb+'</tbody></table>'; };
  /* sélecteur de période : seules les périodes où le collaborateur a des notes de frais */
  const perMenu=el=>{ const L=RF.staff?DS.by('projectcost','STAFF_ID',RF.staff):[], A=new Set(), Mo=new Set(), W=new Map();
    L.forEach(r=>{ const y=+r.DATEYEAR; if(!y) return; A.add(y); Mo.add(y*100+(+r.DATEMONTH||0)); const d=pcDate(r), w=isoWeek(d), kw=w[0]*100+w[1]; if(!W.has(kw)) W.set(kw,mondayOf(d)); });
    const cur=rang()[0], cy=cur.getFullYear(), va=d=>{ RF.d=d; aller(); };
    const parAn=P=>{ const G=new Map(); P.forEach(([y,x])=>{ if(!G.has(y)) G.set(y,[]); G.get(y).push(x); }); return G; };
    const etages=(G,cyr,f)=>{ const ans=[...G.keys()].sort((a,b)=>b-a); return ans.length>1?ans.map(y=>({t:String(y),chk:y===cyr,sub:()=>f(y)})):f(ans[0]); };
    let items;
    if(!A.size) items=[{t:'Aucune note de frais',dis:1}];
    else if(RF.kind==='week'){ const cw=isoWeek(cur), G=parAn([...W].sort((a,b)=>a[0]-b[0]).map(([kw,lu])=>[Math.floor(kw/100),[kw%100,lu]]));
      items=etages(G,cw[0],y=>G.get(y).map(([n,lu])=>{ const di=new Date(lu); di.setDate(di.getDate()+6);
        return {t:'Semaine '+n+' · '+dfr(diso(lu)).slice(0,5)+' – '+dfr(diso(di)).slice(0,5),chk:y===cw[0]&&n===cw[1],fn:()=>va(new Date(lu))}; })); }
    else if(RF.kind==='month'||RF.kind==='journal'){ const cm=cur.getMonth(), G=parAn([...Mo].sort((a,b)=>a-b).map(km=>[Math.floor(km/100),km%100]));
      items=etages(G,cy,y=>G.get(y).map(m=>({t:MOISL[m]+' '+y,chk:y===cy&&m===cm,fn:()=>va(new Date(y,m,1))}))); }
    else items=[...A].sort((a,b)=>b-a).map(y=>({t:String(y),chk:y===cy,fn:()=>va(new Date(y,RF.d.getMonth(),1))}));
    sgMenuSous(el,items); };
  /* Imprimer : document au papier de l'app (bloc 56) ; CSV : montants sans séparateur de milliers */
  const imprimer=()=>{ const M=modele(), s=RF.staff&&DS.get('staff',RF.staff);
    if(!(window.SGDH&&SGDH.ouvrir)){ toast('Impression indisponible.',true); return; } if(!M.rows.length){ toast('Rien à imprimer pour cette période.',true); return; }
    const c2=v=>num(v,2)+' CHF';
    SGDH.ouvrir({cle:'Rapport des notes de frais · '+M.title,titre:M.title,p:null,lb:'Notes de frais · Documents',type:'Notes de frais',sous:M.period,
      meta:[['Période',M.period],['Collaborateur',s?staffName(s):''],['Notes de frais',String(M.T.n)],['Montant',c2(M.T.tot)],['Facturable',c2(M.T.fac)],['Remboursable',c2(M.T.rem)],['Ristourné',c2(M.T.ris)]],
      cols:M.cols.map(c=>({t:c.t,r:c.r?1:0})),rows:M.rows.map(r=>({c:M.cols.map((c,j)=>fmt(c,r[j])),g:r._bold?(r._line?'t':'s'):''}))}); };
  const csv=()=>{ const M=modele(), q=v=>{ const t=String(v==null?'':v); return /[;"\n\r]/.test(t)?'"'+t.replace(/"/g,'""')+'"':t; };
    const txt=[M.cols.map(c=>q(c.t)).join(';'),...M.rows.map(r=>M.cols.map((c,j)=>q(c.m&&typeof r[j]==='number'?r[j].toFixed(2):typeof r[j]==='number'?String(r[j]):r[j])).join(';'))].join('\r\n');
    const a=h('a',{href:URL.createObjectURL(new Blob(['﻿'+txt],{type:'text/csv;charset=utf-8'})),download:'Rapport_notes_de_frais_'+M.title.replace(/\s+/g,'_')+'_'+today()+'.csv'});
    document.body.append(a); a.click(); a.remove(); };
  const V=VIEWS['frais-rapport-sg']={
    tools(){ const sp=h('span',{style:{alignSelf:'center',minWidth:'250px',textAlign:'center'}},rang()[2]);
      sp.classList.add('sghr-per'); sp.setAttribute('role','button'); sp.tabIndex=0; sp.title='Choisir une période où des notes de frais ont été saisies'; sp.append(h('span',{class:'car'},'▾'));
      sp.addEventListener('click',e=>{ e.stopPropagation(); perMenu(sp); });
      sp.addEventListener('keydown',e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); perMenu(sp); } });
      return [[{i:'prev',fn:()=>pas(-1)},sp,{i:'next',fn:()=>pas(1)}],[{i:'today',label:'Aujourd’hui',fn:()=>{ RF.d=new Date(); aller(); }}],
        [{i:'print',t:'Imprimer le rapport …',fn:()=>imprimer()},   /* Fonctions (export CSV) : administrateur seulement (05.12.2026, Paulo) */
        ...(typeof sgAdmin==='function'&&sgAdmin()?[{i:'gear',t:'Fonctions',menu:()=>[{t:'Exporter le tableau dans un fichier CSV …',fn:()=>csv()}]}]:[])]]; },
    render(m){ fixe();
      const haut=h('div',{class:'sgnf-haut sghr-haut'}), info=h('div'), ou=h('div',{class:'sgfh-outils'}), nav=h('div',{class:'sg-nav sghr-nav'}), corps=h('div',{class:'sgrf-corps'}), tab=h('div',{class:'sghr-tab'});
      haut.append(info,ou,nav); corps.append(tab); m.append(haut,corps);
      nav.innerHTML='<div class="sg-onglets">'+RF_ONG.map(([k,t])=>'<button data-rfk="'+k+'"'+(RF.kind===k?' class="on"':'')+' title="'+nxE(RF_TITRE[k])+'">'+nxE(t)+'</button>').join('')+'</div>';
      nav.addEventListener('click',e=>{ const b=e.target.closest('[data-rfk]'); if(!b||b.classList.contains('on')) return; RF.kind=b.dataset.rfk; nxLS.set('sg3_rf_kind',RF.kind); aller(); });
      const tl=document.getElementById('tools'); if(tl){ ou.append(tl); document.documentElement.classList.add('sgfh-on'); }
      tab.addEventListener('dblclick',e=>{ const tr=e.target.closest('tr[data-rfid]'), r=tr&&DS.get('projectcost',tr.dataset.rfid); if(r&&typeof editCost==='function') editCost(r,{staff:RF.staff}); });
      haut.addEventListener('click',e=>{ const t=e.target.closest('[data-rf="chg"]'); if(!t||!chgOk()) return;
        popMenu(t,ch08bMyStaffs().map(s=>({t:staffName(s),chk:s.ID===RF.staff,fn:()=>{ RF.staff=s.ID; this.draw(); }}))); });
      this.draw=()=>{ if(!haut.isConnected) return; const M=modele(); info.innerHTML=tete(M)+chiffres(M); tab.innerHTML=tableau(M); };
      this.draw(); },
    refresh(ts){ if(typeof hit==='function'&&hit(ts,'projectcost','staff','project')&&this.draw) this.draw(); } };
  VIEWS[ADM]=Object.create(V);
  if(typeof SG_VUE_DROIT==='object'&&SG_VUE_DROIT) SG_VUE_DROIT['frais-rapport-sg']=()=>typeof ch08bViewOk!=='function'||ch08bViewOk('frais');
  /* « Rapport mensuel … » de l'écran Notes de frais (sg3_feuille.js) : ce rapport, sur le mois et le collaborateur affichés */
  window.sgRapportFrais=(sid,y,m)=>{ RF.kind='month'; RF.d=new Date(y,m,1);
    const adm=sid&&sid!==(ME.staff&&ME.staff.ID)&&typeof sgAdmin==='function'&&sgAdmin(); if(adm) RF.staff=sid; go(adm?ADM:'frais-rapport-sg'); };   /* aussi quand ME.staff manque (relecture) */
  window.SGRF={RF,modele,rang};
} }
