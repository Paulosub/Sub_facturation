/* ── Bloc 64 · Proposition ▸ Cockpit · propositions 1 à 10 (05.12.2026, Paulo : « peux-tu me faire des propositions d'organisation de la page et améliorer
   la lecture des éléments, fais-moi 5 propositions », « fais-moi 5 nouvelles propositions », puis « enregistrer les propositions dans Proposition et garder la
   version actuelle »). Le Cockpit (nx-home) ne change pas ; chaque proposition = un écran nx-ckp-<n> du chapitre Proposition (sous-menu « Cockpit ·
   propositions »), qui dessine le Cockpit puis le remplace par la proposition (mêmes données D, mêmes emplacements vivants : carte, actions, factures,
   favoris, semaines12, equipe). Rien n'est écrit. Les propositions viennent telles quelles de la maquette du 05.12.2026
   (subgestion3/_backup_20261205_maquette_cockpit/ : harnais.js, variante_1..10.js — écrites par des agents puis relues). Pour en appliquer une au
   Cockpit : reporter son rendre() dans VIEWS['nx-home'] (sg3.js) ou envelopper nx-home comme ici. Concepteur seulement ; pendant l'essai d'un profil
   (« Tester l'app comme… »), ces écrans restent ouverts si l'utilisateur réel est Concepteur (sgVueOk, sg3_plus.js) mais restent hors du menu. ── */
(function(){ if(typeof VIEWS==='undefined'||!VIEWS['nx-home']) return;

  const K='sgckp_v'; let V=+(sessionStorage.getItem(K)||0);
  const E=nxE, iso=d=>diso(d), JL=['Di','Lu','Ma','Me','Je','Ve','Sa'], JLL=['dimanche','lundi','mardi','mercredi','jeudi','vendredi','samedi'];
  const rel=d=>{ if(!d) return ''; const x=d instanceof Date?d:new Date(String(d).slice(0,10)+'T00:00'); if(isNaN(x)) return ''; try{ return typeof nxRel==='function'?nxRel(x):dfr(iso(x)); }catch(_){ return dfr(iso(x)); } };   /* date ou texte AAAA-MM-JJ */
  const O={E,svg:(n,c)=>nxSvg(n,c),H:x=>nxH(+x||0),dfr:s=>s?dfr(String(s).slice(0,10)):'',rel,
    jour:s=>{ const d=new Date(String(s).slice(0,10)+'T00:00'); return JLL[d.getDay()].replace(/^./,c=>c.toUpperCase())+' '+dfr(iso(d)).slice(0,5); },
    jourCourt:s=>{ const d=new Date(String(s).slice(0,10)+'T00:00'); return JL[d.getDay()]+' '+d.getDate()+'.'+(d.getMonth()+1); },
    pct:(a,b)=>b?Math.round(a/b*100):0, pl:(n,s,p)=>n+' '+(n>1?(p||s+'s'):s)};
  function donnees(){ const me=nxMe(), now=new Date(), y=now.getFullYear(), mo=now.getMonth(), mon=mondayOf(now), td=dayKey(now);
    const adm=typeof sgAdmin!=='function'||sgAdmin(), prof=(SG_ACC&&SG_ACC.profil)||'admin', D_=(k,n)=>typeof sgDroit!=='function'||sgDroit(k,n), equipe=D_('heures','projets');
    const mine=me?DS.by('timelog','STAFF_ID',me.ID):[], hJour={}; mine.forEach(r=>{ const k=tlKey(r); hJour[k]=(hJour[k]||0)+(+r.TIMEPERIOD||0); });
    const tMonth=me?nxTarget(me.ID,y,mo):0, wd=nxWorkdays(y,mo)||21, pj=tMonth?tMonth/wd:8.5, tWeek=nxObjectifSemaine(me,mon,y,mo,tMonth);
    const fer=new Set(); try{ DS.all('publicholiday').forEach(x=>{ try{ const d=holidayDate(x,y); if(d) fer.add(dayKey(d)); }catch(_){} }); }catch(_){}
    const jourObj=d=>{ const k=dayKey(d), w=d.getDay(), ouvre=w>0&&w<6&&!fer.has(k); return {iso:iso(d),lib:JL[w],num:d.getDate(),h:hJour[k]||0,prevu:ouvre?pj:0,ouvre,ferie:fer.has(k),passe:k<td,auj:k===td,futur:k>td}; };
    const semaine=[]; for(let i=0;i<7;i++){ const d=new Date(mon); d.setDate(d.getDate()+i); semaine.push(jourObj(d)); }
    const mois=[]; for(let d=new Date(y,mo,1);d.getMonth()===mo;d.setDate(d.getDate()+1)) mois.push(jourObj(new Date(d)));
    const sum=L=>L.reduce((s,j)=>s+j.h,0);
    const per={}, lim30=dayKey(new Date(y,mo,now.getDate()-30)); mine.forEach(r=>{ const k=tlKey(r), x=per[r.PROJECT_ID]||(per[r.PROJECT_ID]={h30:0,last:'',h:0}); x.h+=+r.TIMEPERIOD||0; if(k>=lim30) x.h30+=+r.TIMEPERIOD||0; if(k>x.last){ x.last=k; x.d=iso(tlDate(r)); } });
    const mesP=typeof sgMesProjets==='function'?sgMesProjets():new Set(Object.keys(per));
    const projets=[...mesP].map(id=>DS.get('project',id)).filter(p=>p&&+p.PROJECTSTATECODE===2&&!(typeof sgInterne==='function'&&sgInterne(p))).map(p=>{ const x=per[p.ID]||{h30:0,h:0}; let ph='';
        try{ const pa=sgPhaseActuelle(p); ph=pa&&pa.ph?(typeof sgPhNom==='function'?sgPhNom(pa.ph):nm(pa.ph)):''; }catch(_){}
        return {id:p.ID,num:p.NUMBER||'',titre:p.TITLE||'',mo:(typeof projMO==='function'?projMO(p):'')||'',h30:x.h30,h:x.h,derniere:x.d||null,phase:ph}; })
      .sort((a,b)=>b.h30-a.h30||String(b.derniere||'').localeCompare(String(a.derniere||''))||String(a.num).localeCompare(String(b.num)));
    const taches=DS.all('projecttask').filter(t=>!t.DONEDATE&&me&&String(t.STAFF_ID)===String(me.ID)).map(t=>{ const p=DS.get('project',t.PROJECT_ID)||{};
        return {id:t.ID,sujet:t.SUBJECT||'(sans objet)',projet:{id:p.ID,num:p.NUMBER||'',titre:p.TITLE||''},delai:t.DEADLINE?String(t.DEADLINE).slice(0,10):null,urgent:!!+t.ISURGENT,retard:!!(t.DEADLINE&&String(t.DEADLINE).slice(0,10)<iso(now))}; })
      .sort((a,b)=>(+b.urgent-+a.urgent)||String(a.delai||'9999').localeCompare(String(b.delai||'9999')));
    const G=((typeof SG_AT!=='undefined'&&SG_AT.groupes)||[]).map(g=>({k:g.k,t:g.t,ico:g.ico,go:g.go,n:(g.items||[]).length,items:(g.items||[]).map(x=>({t:x.t,s:x.s||'',go:x.go||null,arg:x.arg||null,ref:x.ref||null}))}));
    const joursSans=((G.find(g=>g.k==='hm')||{}).items||[]).map(x=>String(x.arg||'').replace(/^jour:/,'')).filter(Boolean);
    const lW=dayKey(mon), lS=dayKey(new Date(mon.getFullYear(),mon.getMonth(),mon.getDate()+6));
    const eq=(equipe?(adm?staffList():staffList()).map(s=>({id:s.ID,nom:staffName(s),ini:nxIni(staffName(s)),h:DS.by('timelog','STAFF_ID',s.ID).filter(r=>{ const k=tlKey(r); return k>=lW&&k<=lS&&(adm||mesP.has(String(r.PROJECT_ID))); }).reduce((s2,r)=>s2+(+r.TIMEPERIOD||0),0)})).filter(x=>x.h>0).sort((a,b)=>b.h-a.h):[]);
    const fav=(nxLS.get('nx_pins3',[])||[]).map(nxRef).filter(Boolean).map(r=>({ref:r.k+':'+r.id,t:r.t,s:r.tag||r.sub||'',ico:r.ico}));
    const nom=me?staffName(me):((ME.u&&ME.u.NAME)||''), h0=now.getHours();
    return {profil:prof,admin:adm,equipe,facturesOk:adm&&D_('factures','lecture'),
      moi:{nom,prenom:nxFirstName()||nom,ini:nxIni(nom)},
      date:iso(now),dateLib:nxCap(nxDay(now)),semaineNo:isoWeek(now)[1],moisLib:MOISL[mo]+' '+y,bonjour:h0<12?'Bonjour':h0<18?'Bon après-midi':'Bonsoir',
      temps:{semaine:{h:sum(semaine),prevu:tWeek,jours:semaine},mois:{h:sum(mois),prevu:tMonth,jours:mois,lib:MOISL[mo]+' '+y}},
      joursSans,projets,taches,aTraiter:G,equipeSemaine:eq,favoris:fav,
      slots:['carte','actions'].concat(adm&&D_('factures','lecture')?['factures']:[]).concat(prof==='collab'?[]:['favoris']).concat(adm?['semaines12']:[]).concat(equipe?['equipe']:[])}; }

  const TITRES={}; window.SGCKP={variantes:{},donnees,O,titres:TITRES};
  const css=`.sgckp-bar{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:baseline;margin:0 0 22px;padding:10px 14px;background:var(--s-jaune2,#FEF6B0);border-top:2px solid var(--s-noir,#1d1d1b);font-size:13px}
.sgckp-bar b{font-weight:700;margin-right:6px}.sgckp-bar button{background:none;border:0;padding:2px 0;font:inherit;cursor:pointer;color:var(--s-noir,#1d1d1b);border-bottom:2px solid transparent}
.sgckp-bar button.on{border-bottom-color:var(--s-nuit,#003346);font-weight:700}.sgckp-bar .t{flex-basis:100%;color:var(--s-gris,#706F6F)}`;
  function inject(id,txt){ let s=document.getElementById(id); if(!s){ s=document.createElement('style'); s.id=id; document.head.append(s); } s.textContent=txt||''; }
  let dernier='';
  function appliquer(m,V){ const pg=m.querySelector('.nx-page'), wrap=pg&&pg.querySelector('.nx-wrap'); if(!wrap) return; inject('sgckp-css',css);
    const nums=Object.keys(SGCKP.variantes).map(Number).sort((a,b)=>a-b), v=SGCKP.variantes[V]; if(!v) return;
    const bar=document.createElement('div'); bar.className='sgckp-bar';
    bar.innerHTML='<b>Cockpit · propositions</b>'+[0,...nums].map(n=>'<button data-ckp="'+n+'" class="'+(n===V?'on':'')+'">'+(n?n+' '+E(SGCKP.variantes[n].titre):'Cockpit actuel')+'</button>').join('')+'<span class="t">'+E(v.sous||'')+'</span>';
    bar.addEventListener('click',e=>{ const b=e.target.closest('[data-ckp]'); if(!b) return; e.stopPropagation(); const n=+b.dataset.ckp; go(n?'nx-ckp-'+n:'nx-home'); });
    const slots={carte:wrap.querySelector('.sgcv-ck'),actions:wrap.querySelector('.sg-intro .acts'),factures:wrap.querySelector('#sg-home-fx')?wrap.querySelector('#sg-home-fx').closest('.nx-card'):null};
    wrap.querySelectorAll('.nx-card').forEach(c=>{ const t=((c.querySelector('h4')||{}).textContent||''); if(/^Favoris/.test(t)) slots.favoris=c; else if(/12 semaines/.test(t)) slots.semaines12=c; else if(/cette semaine/.test(t)&&!c.closest('#sg-at')) slots.equipe=c; });
    let D; try{ D=donnees(); }catch(e){ console.error(e); wrap.prepend(bar); return; }
    inject('sgckp-css-'+V,v.css);
    let html=''; try{ html=v.rendre(D,O); }catch(e){ console.error(e); html='<div class="nx-empty">Erreur de la proposition : '+E(e.message)+'</div>'; }
    const box=document.createElement('div'); box.className='sgckp sgckp-v'+V; box.innerHTML=html;
    wrap.innerHTML=''; wrap.append(bar,box);
    box.querySelectorAll('[data-slot]').forEach(el=>{ const n=slots[el.dataset.slot]; if(n) el.replaceWith(n); else el.remove(); });
    try{ v.apres&&v.apres(box,D,O); }catch(e){ console.error(e); }
    /* « À traiter » est calculé à part (sgATraiter, asynchrone) : quand il change, la proposition est redessinée une fois */
    const sig=JSON.stringify(D.aTraiter.map(g=>[g.k,g.n])); if(sig===dernier) return; dernier=sig;
    if(typeof sgATraiter==='function') sgATraiter().then(()=>{ const s2=JSON.stringify(((typeof SG_AT!=='undefined'&&SG_AT.groupes)||[]).map(g=>[g.k,(g.items||[]).length])); if(s2!==dernier&&VIEW&&VIEW.id==='nx-ckp-'+V){ dernier=s2; go(VIEW.id); } }).catch(()=>{}); }
  const H=VIEWS['nx-home'];
  for(let n=1;n<=10;n++) VIEWS['nx-ckp-'+n]={
    render(m){ H.render.call(this,m); appliquer(m,n); const v=SGCKP.variantes[n]; if(typeof VIEW!=='undefined'&&VIEW) VIEW.nxTitle='Cockpit · proposition '+n+(v?' · '+v.titre:''); },
    leave(){ if(H.leave) return H.leave.apply(this,arguments); },
    refresh(ts){ if(hit(ts,'timelog','project','projecttask','staff')) go('nx-ckp-'+n); } };
})();


/* — proposition 1 — */
/* Cockpit · proposition 1 « Ma journée » (maquette, 05.12.2026 ; Paulo : « peux-tu me faire des propositions d’organisation de la page et améliorer la
   lecture des éléments, fais-moi 5 propositions »). Page de maquette seulement : rien n’est écrit dans la base.
   De haut en bas : bandeau jaune personnel (initiales, salutation, date · semaine, et à droite le bilan du jour) ; une rangée de chiffres (ma semaine jour
   par jour, mon mois avec le prévu à ce jour, mes tâches, mes projets, et l’équipe pour qui la voit) ; la barre d’actions en texte ; puis deux colonnes :
   « À faire » = UNE seule liste classée par priorité (En retard · À corriger ou à rattraper · À suivre) qui fusionne mes tâches, les refus, les jours sans
   heures (résumés en une ligne) et les autres points à traiter, sans doublon ; « Mes projets en cours » (les 8 plus actifs), l’équipe et les favoris
   selon le profil ; en bas, le suivi du bureau (administrateur) et la carte des projets. Rouge = en retard seulement ; orange = à corriger ou à rattraper.
   Classes préfixées « k1- » (des noms courts comme .sub, .r, .g existent déjà dans le moteur). */
SGCKP.variantes[1]={
  titre:'Ma journée',
  sous:'Bandeau personnel, une seule liste « À faire » classée par priorité, mes projets les plus actifs à côté, la carte en bas.',
  css:`
.sgckp-v1{color:var(--s-noir,#1d1d1b);--k1r:var(--s-rouge,#bd1e42);--k1o:var(--s-orange,#d7860d)}
.sgckp-v1 .k1-r{color:var(--k1r)!important}.sgckp-v1 .k1-o{color:var(--k1o)!important}.sgckp-v1 .k1-gr{color:var(--s-gris,#706f6f)!important;font-weight:400!important}

/* ── bandeau jaune personnel ── */
.sgckp-v1 .k1-tete{display:flex;align-items:stretch;gap:16px 34px;flex-wrap:wrap;background:var(--s-jaune2,#fef6b0);border-top:2px solid var(--s-noir,#1d1d1b);padding:18px 22px}
.sgckp-v1 .k1-id{display:flex;align-items:stretch;gap:20px;flex:1 1 380px;min-width:0}
.sgckp-v1 .k1-ini{display:flex;align-items:center;font-size:42px;font-weight:700;color:var(--s-nuit,#003346);padding-right:20px;border-right:2px solid var(--s-noir,#1d1d1b);line-height:1;letter-spacing:.01em}
.sgckp-v1 .k1-nm{min-width:0;display:flex;flex-direction:column;justify-content:center}
.sgckp-v1 .k1-lb{font-size:11px;font-weight:700;color:var(--s-gris,#706f6f)}
.sgckp-v1 .k1-nm h2{margin:3px 0 0;font-size:30px;line-height:1.08;font-weight:700}
.sgckp-v1 .k1-meta{font-size:13px;color:var(--s-gris,#706f6f);margin-top:7px}
.sgckp-v1 .k1-bilan{flex:0 1 330px;min-width:240px;display:flex;flex-direction:column;justify-content:center;gap:2px;padding-left:22px;border-left:1px solid var(--s-gris3,#c9c9c7)}
.sgckp-v1 .k1-bt{font-size:11px;font-weight:700;color:var(--s-gris,#706f6f);margin-bottom:3px}
.sgckp-v1 .k1-bilan button{display:flex;align-items:baseline;gap:9px;border:0;background:none;padding:1px 0;font:inherit;font-size:13px;color:var(--s-noir,#1d1d1b);cursor:pointer;text-align:left;min-width:0}
.sgckp-v1 .k1-bilan button>i,.sgckp-v1 .k1-bok>i{width:9px;height:9px;flex:0 0 9px;align-self:center;background:var(--s-nuit,#003346)}
.sgckp-v1 .k1-bilan .k1-b0>i{background:var(--k1r)}.sgckp-v1 .k1-bilan .k1-b1>i{background:var(--k1o)}
.sgckp-v1 .k1-bilan button>b{min-width:24px;text-align:right;font-variant-numeric:tabular-nums;font-size:15px}
.sgckp-v1 .k1-bilan button>span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;border-bottom:1.5px solid transparent}
.sgckp-v1 .k1-bilan button:hover>span{border-bottom-color:var(--s-noir,#1d1d1b)}
.sgckp-v1 .k1-bplus{font-size:12px;color:var(--s-gris,#706f6f);padding-left:51px}
.sgckp-v1 .k1-bok{display:flex;align-items:center;gap:9px;font-size:14px;font-weight:700}.sgckp-v1 .k1-bok>i{background:var(--s-vert,#98c21f)}

/* ── chiffres ── */
.sgckp-v1 .k1-kps{display:grid;grid-template-columns:minmax(0,1.55fr) minmax(0,2.45fr);border-bottom:1px solid var(--s-filet,#e3e3e0)}
.sgckp-v1 .k1-aut{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:0 26px;padding-left:28px}
.sgckp-v1 .k1-kp{padding:15px 0 16px;cursor:pointer;min-width:0}
.sgckp-v1 .k1-kp:hover .k1-v{color:var(--s-nuit,#003346)}
.sgckp-v1 .k1-l{font-size:11.5px;font-weight:700;color:var(--s-gris,#706f6f);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v1 .k1-v{font-size:28px;font-weight:700;margin-top:8px;line-height:1;font-variant-numeric:tabular-nums;white-space:nowrap}
.sgckp-v1 .k1-v small{font-size:12px;font-weight:400;color:var(--s-gris,#706f6f);margin-left:4px}
.sgckp-v1 .k1-s{font-size:12px;color:var(--s-gris,#706f6f);margin-top:8px;line-height:1.35}
.sgckp-v1 .k1-s b{font-weight:700;white-space:nowrap}
.sgckp-v1 .k1-ja{height:5px;background:var(--s-nuit3,#e5ebee);margin-top:11px;position:relative}
.sgckp-v1 .k1-ja>i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit,#003346)}
.sgckp-v1 .k1-ja>u{position:absolute;top:-3px;bottom:-3px;width:2px;margin-left:-1px;background:var(--s-noir,#1d1d1b)}
/* ma semaine : chiffre à gauche, les sept jours à droite */
.sgckp-v1 .k1-sem{display:grid;grid-template-columns:minmax(0,auto) minmax(232px,1fr);gap:0 22px;align-items:end;padding-right:28px;border-right:1px solid var(--s-filet,#e3e3e0)}
.sgckp-v1 .k1-sem>.k1-l{grid-column:1/-1}
.sgckp-v1 .k1-jours{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;margin-top:8px;max-width:520px;width:100%;justify-self:end}
.sgckp-v1 .k1-jd{display:flex;flex-direction:column;align-items:stretch;gap:3px;cursor:pointer;min-width:0}
.sgckp-v1 .k1-jd>b{font-size:10.5px;font-weight:700;color:var(--s-gris,#706f6f);text-align:center;white-space:nowrap;overflow:hidden}
.sgckp-v1 .k1-bx{display:block;height:30px;background:#fff;border:1px solid var(--s-gris3,#c9c9c7);position:relative}
.sgckp-v1 .k1-bx>i{position:absolute;left:0;right:0;bottom:0;background:var(--s-nuit,#003346)}
.sgckp-v1 .k1-jd>small{font-size:10px;color:var(--s-gris,#706f6f);text-align:center;font-variant-numeric:tabular-nums;min-height:12px;white-space:nowrap;overflow:hidden}
.sgckp-v1 .k1-jd.k1-jwe .k1-bx{background:var(--s-fond,#f5f5f3);border-color:var(--s-filet,#e3e3e0)}
.sgckp-v1 .k1-jd.k1-jvide .k1-bx{border-color:var(--k1o);border-bottom-width:3px}
.sgckp-v1 .k1-jd.k1-auj .k1-bx{border:2px solid var(--s-nuit,#003346)}
.sgckp-v1 .k1-jd.k1-auj>b{color:var(--s-nuit,#003346)}
.sgckp-v1 .k1-jd:hover .k1-bx{background:var(--s-jaune3,#fffbdc)}

/* ── barre d’actions en texte (les boutons d’origine, déjà branchés) ── */
.sgckp-v1 .k1-barre{border-bottom:1px solid var(--s-filet,#e3e3e0)}
.sgckp-v1 .k1-barre .acts{display:flex;flex-wrap:wrap;align-items:center;gap:2px 4px;padding:4px 0;min-height:42px;margin:0}
.sgckp-v1 .k1-barre .acts .nx-btn{height:32px;padding:0 9px;border:0;border-bottom:2px solid transparent;background:transparent;color:var(--s-noir,#1d1d1b);font-size:12.5px;font-weight:700;gap:7px;justify-content:flex-start}
.sgckp-v1 .k1-barre .acts .nx-btn:first-child{padding-left:0}
.sgckp-v1 .k1-barre .acts .nx-btn:hover{background:var(--s-jaune3,#fffbdc)}
.sgckp-v1 .k1-barre .acts .nx-btn.pri{color:var(--s-nuit,#003346);border-bottom-color:var(--s-nuit,#003346)}
.sgckp-v1 .k1-barre .acts .nx-btn svg{width:16px;height:16px;flex:0 0 16px}
.sgckp-v1 .k1-barre .acts [data-fn="pal"]{margin-left:auto}

/* ── deux colonnes ── */
.sgckp-v1 .k1-corps{display:grid;grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);gap:30px 36px;align-items:start;margin:28px 0 34px}
.sgckp-v1 .k1-droite{display:flex;flex-direction:column;gap:30px;min-width:0}
.sgckp-v1 .k1-bloc{min-width:0}
.sgckp-v1 .k1-bloc>h4{margin:0;padding:9px 0;font-size:15px;font-weight:700;display:flex;align-items:baseline;gap:8px;border-top:2px solid var(--s-noir,#1d1d1b);border-bottom:1px solid var(--s-filet,#e3e3e0)}
.sgckp-v1 .k1-bloc>h4 .k1-n{font-size:12px;font-weight:300;color:var(--s-gris,#706f6f)}
.sgckp-v1 .k1-bloc>h4 .k1-a{margin-left:auto;font-size:12px;font-weight:700;color:var(--s-nuit,#003346);cursor:pointer;border-bottom:1.5px solid var(--s-nuit,#003346)}
.sgckp-v1 .k1-bloc>h4 .k1-a:hover{background:var(--s-jaune,#fff266)}

/* À faire : sections par priorité */
.sgckp-v1 .k1-sec>h5{margin:0;padding:16px 0 7px;font-size:12px;font-weight:700;display:flex;align-items:center;gap:8px;border-bottom:1px solid var(--s-filet,#e3e3e0);scroll-margin-top:12px}
.sgckp-v1 .k1-sec>h5>i{width:10px;height:10px;flex:0 0 10px;background:var(--s-nuit,#003346)}
.sgckp-v1 .k1-s0>h5>i{background:var(--k1r)}.sgckp-v1 .k1-s1>h5>i{background:var(--k1o)}
.sgckp-v1 .k1-sec>h5>span{font-weight:300;color:var(--s-gris,#706f6f)}
.sgckp-v1 .k1-it{display:grid;grid-template-columns:18px minmax(0,1fr) auto;gap:0 12px;align-items:start;padding:10px 6px 10px 10px;border-bottom:1px solid var(--s-filet,#e3e3e0);border-left:3px solid transparent;cursor:pointer;min-width:0}
.sgckp-v1 .k1-it:hover{background:var(--s-jaune3,#fffbdc)}
.sgckp-v1 .k1-it.k1-n0{border-left-color:var(--k1r)}.sgckp-v1 .k1-it.k1-n1{border-left-color:var(--k1o)}
.sgckp-v1 .k1-ic{display:block;width:18px;height:18px}.sgckp-v1 .k1-ic>svg{width:17px;height:17px;color:var(--s-nuit,#003346);margin-top:1px;display:block}
.sgckp-v1 .k1-t{min-width:0}
.sgckp-v1 .k1-t>b{display:block;font-weight:700;font-size:13.5px;line-height:1.3}
.sgckp-v1 .k1-t>span{font-size:12px;color:var(--s-gris,#706f6f);margin-top:2px;line-height:1.35;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.sgckp-v1 .k1-d{text-align:right;white-space:nowrap;display:flex;flex-direction:column;align-items:flex-end;gap:2px}
.sgckp-v1 .k1-d>em{font-style:normal;font-weight:700;font-size:13px;font-variant-numeric:tabular-nums}
.sgckp-v1 .k1-d>small{font-size:11.5px;color:var(--s-gris,#706f6f)}
.sgckp-v1 .k1-d>.k1-lien{color:var(--s-nuit,#003346);border-bottom:1.5px solid var(--s-nuit,#003346);font-variant-numeric:normal}
.sgckp-v1 .k1-tg{font-style:normal;font-size:10.5px;font-weight:700;color:var(--k1o);border:1.5px solid var(--k1o);padding:0 5px;line-height:16px;margin-left:8px;vertical-align:1px;white-space:nowrap}
/* groupe (points à traiter venus des autres modules) */
.sgckp-v1 .k1-grp{border-bottom:1px solid var(--s-filet,#e3e3e0);border-left:3px solid transparent}
.sgckp-v1 .k1-grp.k1-n0{border-left-color:var(--k1r)}.sgckp-v1 .k1-grp.k1-n1{border-left-color:var(--k1o)}
.sgckp-v1 .k1-gt{display:flex;align-items:center;gap:10px;padding:10px 6px 5px 10px;cursor:pointer;min-width:0}
.sgckp-v1 .k1-gt:hover{background:var(--s-jaune3,#fffbdc)}
.sgckp-v1 .k1-gt>svg{width:17px;height:17px;flex:0 0 17px;color:var(--s-nuit,#003346)}
.sgckp-v1 .k1-gt>b{font-size:13.5px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sgckp-v1 .k1-gt>.k1-c{font-style:normal;font-size:11.5px;font-weight:700;color:var(--s-nuit,#003346);background:var(--s-nuit3,#e5ebee);padding:0 6px;line-height:18px;font-variant-numeric:tabular-nums}
.sgckp-v1 .k1-gt>.k1-ou{margin-left:auto;font-size:12px;font-weight:700;color:var(--s-nuit,#003346);white-space:nowrap}
.sgckp-v1 .k1-grp .k1-it{border-left:0;border-bottom:0}
.sgckp-v1 .k1-grp .k1-it.k1-sub{grid-template-columns:minmax(0,1fr);padding:5px 6px 5px 37px}
.sgckp-v1 .k1-grp .k1-it.k1-sub .k1-t>b{font-weight:400;font-size:13px}
.sgckp-v1 .k1-grp.k1-sans .k1-it{border-bottom:1px solid var(--s-filet,#e3e3e0)}
.sgckp-v1 .k1-grp.k1-sans{border-bottom:0}
.sgckp-v1 .k1-grp .k1-cache{display:none}
.sgckp-v1 .k1-grp.k1-ouv .k1-cache{display:grid}
.sgckp-v1 .k1-plus{display:flex;align-items:baseline;gap:18px;padding:4px 6px 11px 37px}
.sgckp-v1 .k1-tog,.sgckp-v1 .k1-lk{border:0;background:none;padding:0;font:inherit;font-size:12px;font-weight:700;color:var(--s-nuit,#003346);cursor:pointer;border-bottom:1.5px solid var(--s-nuit,#003346)}
.sgckp-v1 .k1-tog:hover,.sgckp-v1 .k1-lk:hover{background:var(--s-jaune,#fff266)}
/* jours sans heures : une ligne, les jours en petites cases */
.sgckp-v1 .k1-jr{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
.sgckp-v1 .k1-j{font-size:11.5px;font-weight:700;padding:1px 6px;border:1px solid var(--k1o);background:#fff;cursor:pointer;white-space:nowrap;font-variant-numeric:tabular-nums}
.sgckp-v1 .k1-j:hover{background:var(--s-jaune,#fff266)}
.sgckp-v1 .k1-vide{display:flex;align-items:center;gap:10px;padding:18px 4px;color:var(--s-gris,#706f6f);font-size:13px;font-weight:300;line-height:1.4}
.sgckp-v1 .k1-vide>i{width:10px;height:10px;flex:0 0 10px;background:var(--s-vert,#98c21f)}
.sgckp-v1 .k1-vide.k1-calme{padding:14px 4px}

/* Mes projets */
.sgckp-v1 .k1-pj{display:grid;grid-template-columns:auto minmax(0,1fr) 112px;gap:0 12px;align-items:center;padding:9px 4px;border-bottom:1px solid var(--s-filet,#e3e3e0);cursor:pointer}
.sgckp-v1 .k1-pj:hover{background:var(--s-jaune3,#fffbdc)}
.sgckp-v1 .k1-num{font-size:11.5px;font-weight:700;background:var(--s-jaune2,#fef6b0);color:var(--s-nuit,#003346);padding:0 6px;line-height:20px;min-width:54px;text-align:center;font-variant-numeric:tabular-nums;white-space:nowrap}
.sgckp-v1 .k1-pj .k1-t>b,.sgckp-v1 .k1-fav .k1-t>b{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v1 .k1-pj .k1-t>span,.sgckp-v1 .k1-fav .k1-t>span{display:block;-webkit-line-clamp:unset;font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}
.sgckp-v1 .k1-h{text-align:right;min-width:0}
.sgckp-v1 .k1-h>b{display:block;font-size:13px;font-variant-numeric:tabular-nums}
.sgckp-v1 .k1-h>b.k1-z{color:var(--s-gris3,#c9c9c7)}
.sgckp-v1 .k1-h>small{display:block;font-size:11px;color:var(--s-gris,#706f6f);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v1 .k1-mb{display:block;height:3px;background:var(--s-filet,#e3e3e0);margin:4px 0 3px}
.sgckp-v1 .k1-mb>i{display:block;height:100%;background:var(--s-nuit,#003346)}
.sgckp-v1 .k1-plusl{padding:9px 4px;font-size:12px;font-weight:700;color:var(--s-nuit,#003346);cursor:pointer}
.sgckp-v1 .k1-plusl:hover{background:var(--s-jaune3,#fffbdc)}
/* équipe et favoris */
.sgckp-v1 .k1-eq{display:grid;grid-template-columns:30px minmax(0,1fr) 90px 62px;gap:0 12px;align-items:center;padding:7px 4px;border-bottom:1px solid var(--s-filet,#e3e3e0);cursor:pointer}
.sgckp-v1 .k1-eq:hover,.sgckp-v1 .k1-fav:hover{background:var(--s-jaune3,#fffbdc)}
.sgckp-v1 .k1-av{width:30px;height:30px;display:flex;align-items:center;justify-content:center;background:var(--s-nuit,#003346);color:var(--s-jaune,#fff266);font-size:10.5px;font-weight:700;letter-spacing:.04em}
.sgckp-v1 .k1-eq>b{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v1 .k1-eq .k1-mb{margin:0}
.sgckp-v1 .k1-eq>em{font-style:normal;text-align:right;font-size:12.5px;font-variant-numeric:tabular-nums;white-space:nowrap}
.sgckp-v1 .k1-fav{display:grid;grid-template-columns:18px minmax(0,1fr);gap:0 12px;align-items:center;padding:9px 4px;border-bottom:1px solid var(--s-filet,#e3e3e0);cursor:pointer}


/* bas de page : suivi du bureau (administrateur), puis la carte */
.sgckp-v1 .k1-bas{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:30px 36px;margin:0 0 34px;align-items:start}
.sgckp-v1 .k1-bas>*{grid-column:auto!important;min-width:0}
.sgckp-v1 .k1-carte>*{min-width:0}

/* zone de travail étroite (moins de 1100 px) : une colonne de moins */
@container (max-width:1100px){
  .sgckp-v1 .k1-kps{grid-template-columns:minmax(0,1fr)}
  .sgckp-v1 .k1-sem{padding-right:0;border-right:0;border-bottom:1px solid var(--s-filet,#e3e3e0)}
  .sgckp-v1 .k1-aut{padding-left:0}
  .sgckp-v1 .k1-corps,.sgckp-v1 .k1-bas{grid-template-columns:minmax(0,1fr)}
}
@container (max-width:760px){
  .sgckp-v1 .k1-bilan{padding-left:0;border-left:0;min-width:0;flex-basis:100%}
  .sgckp-v1 .k1-nm h2{font-size:24px}.sgckp-v1 .k1-ini{font-size:32px}
  .sgckp-v1 .k1-sem{grid-template-columns:minmax(0,1fr)}
}
`,
  rendre(D,O){
    const E=O.E, S=(n,c)=>(O.svg&&O.svg(n,c))||'', I=n=>'<span class="k1-ic">'+S(n)+'</span>', H=O.H, SL=D.slots||[];
    /* jours entre aujourd’hui et une date (négatif = passé) ; relatif calculé ici (O.rel attend un objet Date) */
    const ecart=s=>Math.round((Date.parse(String(s||'').slice(0,10))-Date.parse(String(D.date||'').slice(0,10)))/864e5);
    const rel=s=>{ if(!s) return ''; const n=-ecart(s); if(isNaN(n)) return ''; return n<=0?'aujourd’hui':n===1?'hier':n<7?'il y a '+n+' j':n<60?'il y a '+Math.round(n/7)+' sem.':'le '+O.dfr(s); };
    const att=(x,g0)=>x&&x.go?' data-go="'+E(x.go)+'"'+(x.arg?' data-arg="'+E(x.arg)+'"':''):x&&x.ref?' data-ref="'+E(x.ref)+'"':g0?' data-go="'+E(g0)+'"':'';
    const sgn=v=>Math.abs(v)<0.005?'0.00':(v<0?'−':'+')+H(Math.abs(v));
    const pw=(n,s,p)=>n>1?(p||s+'s'):s;   /* libellé seul, sans le nombre (le bilan l’affiche à part) */
    const minus=s=>{ s=String(s||''); return s.charAt(0).toLocaleLowerCase('fr')+s.slice(1); };
    const togg=(n,vis,lien)=>(n>vis||lien)?'<div class="k1-plus">'+(n>vis?'<button type="button" class="k1-tog" data-t="'+E(n-vis>1?'Afficher les '+(n-vis)+' autres':'Afficher l’autre')+'">'+E(n-vis>1?'Afficher les '+(n-vis)+' autres':'Afficher l’autre')+'</button>':'')+(lien||'')+'</div>':'';

    /* ── mes tâches ── */
    const T=D.taches||[], tRet=T.filter(t=>t.retard), tUrg=T.filter(t=>!t.retard&&t.urgent), tAut=T.filter(t=>!t.retard&&!t.urgent);
    const delai=t=>{ if(!t.delai) return '<em class="k1-gr">sans délai</em>'; const n=ecart(t.delai);
      if(isNaN(n)) return '<em>'+E(O.dfr(t.delai))+'</em>';
      if(n<0) return '<em class="k1-r">'+E(O.dfr(t.delai))+'</em><small class="k1-r">en retard de '+O.pl(-n,'jour')+'</small>';
      return '<em>'+E(O.dfr(t.delai))+'</em><small>'+(n===0?'aujourd’hui':n===1?'demain':'dans '+O.pl(n,'jour'))+'</small>'; };
    const tache=(t,niv,cache)=>{ const p=t.projet||{}, ctx=[p.num,p.titre].filter(Boolean).join(' · '), aP=p.id!=null&&p.id!=='';
      return '<div class="k1-it k1-n'+niv+(cache?' k1-cache':'')+'"'+(aP?' data-ref="p:'+E(p.id)+'"':' data-go="taches-encours"')+'>'+I('task')
        +'<div class="k1-t"><b>'+E(t.sujet)+(t.urgent?'<i class="k1-tg">Urgent</i>':'')+'</b>'+(ctx?'<span>'+E(ctx)+'</span>':'')+'</div><div class="k1-d">'+delai(t)+'</div></div>'; };

    /* ── groupe de points à traiter (autres modules) : 3 lignes visibles, les autres dépliables sur place ── */
    const VIS=3, MAXL=40;
    const groupe=(g,items,niv,titre)=>{ const n=items.length, L=items.slice(0,MAXL);
      return '<div class="k1-grp k1-n'+niv+'"><div class="k1-gt"'+(g.go?' data-go="'+E(g.go)+'"':'')+'>'+S(g.ico||'list')+'<b>'+E(titre||g.t||'')+'</b><i class="k1-c">'+n+'</i>'+(g.go?'<span class="k1-ou">Tout voir ›</span>':'')+'</div>'
        +L.map((x,i)=>'<div class="k1-it k1-sub'+(i>=VIS?' k1-cache':'')+'"'+att(x,g.go)+'><div class="k1-t"><b title="'+E(x.t)+'">'+E(x.t)+'</b>'+(x.s?'<span title="'+E(x.s)+'">'+E(x.s)+'</span>':'')+'</div></div>').join('')
        +togg(L.length,VIS,n>MAXL&&g.go?'<span class="k1-lk" data-go="'+E(g.go)+'">… et '+(n-MAXL)+' autres</span>':'')+'</div>'; };

    /* ── jours sans heures : résumés en une ligne (du plus ancien au plus récent), chaque jour reste accessible ── */
    const J=(D.joursSans||[]).map(s=>String(s).slice(0,10)).filter(Boolean).sort();
    const hm=()=>{ const a=J[0], b=J[J.length-1], n=J.length;
      return '<div class="k1-it k1-n1" data-go="h-saisie" data-arg="jour:'+E(a)+'">'+I('timer')
        +'<div class="k1-t"><b>'+O.pl(n,'jour ouvré sans heures','jours ouvrés sans heures')+'</b><span>'+(n>1?'du '+E(minus(O.jour(a)))+' au '+E(minus(O.jour(b))):E(O.jour(a)))+' · cliquer un jour pour l’ouvrir</span>'
        +'<div class="k1-jr">'+J.map(j=>'<span class="k1-j" data-go="h-saisie" data-arg="jour:'+E(j)+'" title="Ouvrir ma feuille d’heures au '+E(O.dfr(j))+'">'+E(O.jourCourt(j))+'</span>').join('')+'</div></div>'
        +'<div class="k1-d"><em class="k1-lien">Saisir dès le '+E(O.dfr(a).slice(0,5))+'</em><small>ma feuille d’heures</small></div></div>'; };

    /* ── une seule liste, classée : 0 en retard · 1 à corriger ou à rattraper · 2 à suivre ── */
    const EN=[], add=(niv,ord,n,bil,html)=>{ if(n>0&&html) EN.push({niv,ord,n,bil,html}); };
    if(tRet.length) add(0,0,tRet.length,pw(tRet.length,'tâche en retard','tâches en retard'),tRet.map(t=>tache(t,0)).join(''));
    if(J.length) add(1,1,J.length,pw(J.length,'jour sans heures','jours sans heures'),hm());
    if(tUrg.length) add(1,3,tUrg.length,pw(tUrg.length,'tâche urgente','tâches urgentes'),tUrg.map(t=>tache(t,1)).join(''));
    if(tAut.length){ const V2=4; add(2,0,tAut.length,pw(tAut.length,'autre tâche','autres tâches'),
      '<div class="k1-grp k1-sans">'+tAut.slice(0,MAXL).map((t,i)=>tache(t,2,i>=V2)).join('')+togg(Math.min(tAut.length,MAXL),V2,'<span class="k1-lk" data-go="taches-encours">Toutes mes tâches</span>')+'</div>'); }
    /* tâches en retard des autres modules : celles déjà dans « mes tâches » ne sont pas répétées (il reste, pour l’administrateur, celles de l’équipe) */
    const cles={}; tRet.forEach(t=>{ const p=t.projet||{}, k=t.sujet+'|'+(p.id!=null&&p.id!==''?'p:'+p.id:''); cles[k]=(cles[k]||0)+1; });
    const BIL={fe:['facture échue','factures échues'],va:['contrat ou facture à valider','contrats et factures à valider'],vr:['refus à corriger','refus à corriger'],
      cs:['contrat non signé','contrats non signés'],re:sgSelonCout(['projet en alerte de rentabilité','projets en alerte de rentabilité'],['projet au-delà des heures du contrat','projets au-delà des heures du contrat']),rg:['registre à réunir','registres à réunir'],ap:['commission à verser','commissions à verser']};
    const ORD={fe:2,sv:3,vr:0,va:1,cs:2,re:3,ap:4,rg:5};
    (D.aTraiter||[]).forEach((g,gi)=>{ let items=(g.items||[]).slice();
      if(g.k==='hm'&&J.length) return;
      if(g.k==='tr'){ items=items.filter(x=>{ const k=x.t+'|'+(x.ref||''); if(cles[k]){ cles[k]--; return false; } return true; });
        if(items.length) add(0,1,items.length,pw(items.length,'tâche en retard de l’équipe','tâches en retard de l’équipe'),groupe(g,items,0,'Tâches en retard de l’équipe'));
        return; }
      if(!items.length) return;
      const ech=g.k==='sv'&&/échec/i.test(g.t||''), niv=g.k==='fe'||ech?0:(g.k==='vr'||g.k==='sv'||g.k==='hm')?1:2, b=g.k==='sv'?(ech?['sauvegarde en échec','sauvegardes en échec']:['sauvegarde à faire','sauvegardes à faire']):BIL[g.k];
      add(niv,ORD[g.k]!=null?ORD[g.k]:10+gi,items.length,b?pw(items.length,b[0],b[1]):minus(g.t),groupe(g,items,niv)); });
    EN.sort((a,b)=>a.niv-b.niv||a.ord-b.ord);
    const nTot=EN.reduce((s,e)=>s+e.n,0), SEC=['En retard','À corriger ou à rattraper','À suivre'];
    const liste=EN.length?[0,1,2].map(i=>{ const L=EN.filter(e=>e.niv===i); if(!L.length) return ''; const n=L.reduce((s,e)=>s+e.n,0);
        return '<div class="k1-sec k1-s'+i+'" data-k1sec="'+i+'"><h5><i></i>'+SEC[i]+'<span>'+n+'</span></h5>'+L.map(e=>e.html).join('')+'</div>'; }).join('')
      :'<div class="k1-vide"><i></i>Rien à faire en priorité : vos heures sont saisies, aucune tâche n’est en retard et rien n’attend de réponse.</div>';

    /* ── bandeau ── */
    const bilan=EN.length?EN.slice(0,5).map(e=>'<button type="button" class="k1-b'+e.niv+'" data-k1vers="'+e.niv+'" title="Aller à « '+SEC[e.niv]+' »"><i></i><b>'+e.n+'</b><span>'+E(e.bil)+'</span></button>').join('')
        +(EN.length>5?'<div class="k1-bplus">et '+O.pl(EN.length-5,'autre point','autres points')+' dans la liste</div>':'')
      :'<div class="k1-bok"><i></i>Tout est à jour</div>';
    const moi=D.moi||{};
    const tete='<div class="k1-tete"><div class="k1-id"><div class="k1-ini">'+E(moi.ini||'')+'</div><div class="k1-nm"><div class="k1-lb">Cockpit · ma journée</div>'
      +'<h2>'+E(D.bonjour||'Bonjour')+(moi.prenom?' '+E(moi.prenom):'')+'</h2><div class="k1-meta">'+E(D.dateLib||'')+(D.semaineNo?' · semaine '+E(D.semaineNo):'')+'</div></div></div>'
      +'<div class="k1-bilan"><div class="k1-bt">À faire aujourd’hui</div>'+bilan+'</div></div>';

    /* ── chiffres ── */
    const tp=D.temps||{}, sem=tp.semaine||{h:0,prevu:0,jours:[]}, mo=tp.mois||{h:0,prevu:0,jours:[],lib:''};
    const jd=j=>{ const st=!j.ouvre?'jwe':j.h>0?'jok':j.passe?'jvide':'jfut', r=Math.round(Math.min(1,j.prevu?(+j.h||0)/j.prevu:(j.h>0?1:0))*100);
      const tip=O.jour(j.iso)+' · '+(j.h>0?H(j.h)+' h':j.ferie?'férié':!j.ouvre?'week-end':j.passe?'aucune heure saisie':j.auj?'aujourd’hui, rien de saisi':'à venir');
      return '<span class="k1-jd k1-'+st+(j.auj?' k1-auj':'')+'" data-go="h-saisie" data-arg="jour:'+E(j.iso)+'" title="'+E(tip)+'"><b>'+E(j.lib)+' '+E(j.num)+'</b><span class="k1-bx"><i style="height:'+r+'%"></i></span><small>'+(j.h>0?H(j.h):j.ferie?'férié':'')+'</small></span>'; };
    const vides=(sem.jours||[]).filter(j=>j.ouvre&&j.passe&&!(j.h>0)).length, pS=sem.prevu?Math.round(sem.h/sem.prevu*100):0;
    const kSem='<div class="k1-kp k1-sem" data-go="h-saisie"><div class="k1-l">Mon temps · semaine '+E(D.semaineNo||'')+'</div>'
      +'<div><div class="k1-v">'+H(sem.h)+'<small>/ '+H(sem.prevu)+' h</small></div><div class="k1-s">'+(vides?'<b class="k1-o">'+O.pl(vides,'jour sans heures','jours sans heures')+'</b> · ':'')+pS+' % de l’objectif</div></div>'
      +'<div class="k1-jours">'+(sem.jours||[]).map(jd).join('')+'</div></div>';
    const pAD=(mo.jours||[]).reduce((s,j)=>s+(j.passe||j.auj?(+j.prevu||0):0),0), ec=(+mo.h||0)-pAD;
    const ja=(h,p,mk)=>'<div class="k1-ja"><i style="width:'+Math.min(100,p?h/p*100:0)+'%"></i>'+(mk!=null&&p?'<u style="left:'+Math.min(100,mk/p*100)+'%" title="prévu à ce jour"></u>':'')+'</div>';
    const kp=(go,l,v,s,x)=>'<div class="k1-kp"'+(go?' data-go="'+go+'"':'')+'><div class="k1-l" title="'+E(l)+'">'+E(l)+'</div><div class="k1-v">'+v+'</div>'+(x||'')+(s?'<div class="k1-s">'+s+'</div>':'')+'</div>';
    const P=D.projets||[], actifs=P.filter(p=>(+p.h30||0)>0).length;
    const EQ=D.equipeSemaine||[], tE=EQ.reduce((s,x)=>s+(+x.h||0),0);
    const kps='<div class="k1-kps">'+kSem+'<div class="k1-aut">'
      +kp('h-rapport','Mon temps · '+(mo.lib||D.moisLib||'ce mois'),H(mo.h)+'<small>/ '+H(mo.prevu)+' h</small>',
          'prévu à ce jour '+H(pAD)+' h · <b'+(ec<-0.5?' class="k1-o"':'')+'>écart '+sgn(ec)+' h</b>',ja(+mo.h||0,+mo.prevu||0,pAD))
      +kp('taches-encours','Mes tâches',String(T.length),T.length?(tRet.length?'<b class="k1-r">'+tRet.length+' en retard</b>':'aucune en retard')+(tUrg.length?' · '+O.pl(tUrg.length,'urgente'):''):'aucune tâche ouverte')
      +kp('nx-mesprojets','Mes projets en cours',String(P.length),P.length?O.pl(actifs,'projet','projets')+' avec mes heures ces 30 jours':'aucun projet attribué')
      +(D.equipe?kp('mg-heures',D.admin?'Équipe cette semaine':'Sur mes projets cette semaine',H(tE)+'<small>h</small>',EQ.length?O.pl(EQ.length,'personne','personnes')+' avec des heures':'aucune saisie'):'')
      +'</div></div>';

    /* ── barre d’actions : les boutons d’origine (droits et minuteur déjà branchés), en texte ── */
    const barre='<div class="k1-barre">'+(SL.includes('actions')?'<div data-slot="actions"></div>':'')+'</div>';

    /* ── colonne de droite ── */
    const top=P.slice(0,8), mx=Math.max(1,...top.map(p=>+p.h30||0));
    const pj=p=>'<div class="k1-pj" data-ref="p:'+E(p.id)+'"><span class="k1-num">'+E(p.num||'—')+'</span><div class="k1-t"><b title="'+E(p.titre)+'">'+E(p.titre||'(sans titre)')+'</b><span>'+E([p.phase,p.mo].filter(Boolean).join(' · ')||'—')+'</span></div>'
      +'<div class="k1-h">'+((+p.h30||0)>0?'<b>'+H(p.h30)+' h</b>':'<b class="k1-z">—</b>')+'<i class="k1-mb"><i style="width:'+Math.round((+p.h30||0)/mx*100)+'%"></i></i><small>'+(p.derniere?E(rel(p.derniere)):'pas encore de saisie')+'</small></div></div>';
    const projets='<div class="k1-bloc"><h4>Mes projets en cours<span class="k1-n">mes heures, 30 jours</span><span class="k1-a" data-go="nx-mesprojets">Tous</span></h4>'
      +(top.length?top.map(pj).join('')+(P.length>8?'<div class="k1-plusl" data-go="nx-mesprojets">… et '+O.pl(P.length-8,'autre projet','autres projets')+'</div>':'')
        :'<div class="k1-vide k1-calme">Aucun projet en cours ne vous est attribué.</div>')+'</div>';
    const mxE=Math.max(1,...EQ.map(x=>+x.h||0));
    const equipe=D.equipe?'<div class="k1-bloc"><h4>'+(D.admin?'Équipe cette semaine':'Sur mes projets cette semaine')+'<span class="k1-n">par personne</span></h4>'
      +(EQ.length?EQ.slice(0,8).map(x=>'<div class="k1-eq" data-ref="s:'+E(x.id)+'"><span class="k1-av">'+E(x.ini||'')+'</span><b>'+E(x.nom||'')+'</b><i class="k1-mb"><i style="width:'+Math.round((+x.h||0)/mxE*100)+'%"></i></i><em>'+H(x.h)+' h</em></div>').join('')
          +(EQ.length>8?'<div class="k1-plusl" data-go="mg-heures">… et '+O.pl(EQ.length-8,'autre personne','autres personnes')+'</div>':'')
        :'<div class="k1-vide k1-calme">Aucune saisie cette semaine.</div>')+'</div>':'';
    const FV=D.favoris||[];
    const favoris=SL.includes('favoris')?'<div class="k1-bloc"><h4>Favoris'+(FV.length?'<span class="k1-n">'+FV.length+'</span>':'')+'</h4>'
      +(FV.length?FV.map(f=>'<div class="k1-fav" data-ref="'+E(f.ref)+'">'+I(f.ico||'star')+'<div class="k1-t"><b>'+E(f.t||'')+'</b>'+(f.s?'<span>'+E(f.s)+'</span>':'')+'</div></div>').join('')
        :'<div class="k1-vide k1-calme">Épinglez un projet, un contact ou un membre depuis sa fiche pour le retrouver ici.</div>')+'</div>':'';

    const corps='<div class="k1-corps"><div class="k1-bloc"><h4>À faire'+(nTot?'<span class="k1-n">'+nTot+'</span>':'')+'</h4>'+liste+'</div>'
      +'<div class="k1-droite">'+projets+equipe+favoris+'</div></div>';

    /* ── bas : suivi du bureau (administrateur), puis la carte des projets ── */
    const bas=['factures','semaines12'].filter(k=>SL.includes(k));
    return tete+kps+barre+corps
      +(bas.length?'<div class="k1-bas">'+bas.map(k=>'<div data-slot="'+k+'"></div>').join('')+'</div>':'')
      +(SL.includes('carte')?'<div class="k1-carte"><div data-slot="carte"></div></div>':'');
  },
  apres(box,D,O){
    /* « Afficher les n autres » d’un groupe (sur place) ; lignes du bilan → défilement jusqu’à leur section */
    box.addEventListener('click',e=>{ const b=e.target.closest('.k1-tog');
      if(b&&box.contains(b)){ e.stopPropagation(); const g=b.closest('.k1-grp'); if(!g) return; const o=g.classList.toggle('k1-ouv'); b.textContent=o?'Réduire':(b.dataset.t||'Afficher'); return; }
      const v=e.target.closest('[data-k1vers]'); if(v&&box.contains(v)){ const s=box.querySelector('[data-k1sec="'+v.dataset.k1vers+'"]'); if(s) s.scrollIntoView({behavior:'smooth',block:'start'}); } });
    /* emplacements restés vides (bloc de l’app absent, p. ex. factures masquées par le code d’accès) : retirés */
    box.querySelectorAll('.k1-bas,.k1-carte').forEach(w=>{ if(!w.children.length) w.remove(); });
    /* repli : sans la rangée d’actions d’origine, une barre en texte minimale */
    if(!box.querySelector('.k1-barre .acts')){ const bar=box.querySelector('.k1-barre'), S=n=>(O.svg&&O.svg(n))||'';
      if(bar) bar.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'; }
  }
};

/* — proposition 2 — */
/* Cockpit · proposition 2 « Semaine en frise » (maquette du 05.12.2026 ; Paulo : « peux-tu me faire des propositions d'organisation de la page et
   améliorer la lecture des éléments, fais-moi 5 propositions »). Page centrée sur le temps : salutation sobre et barre d'actions en texte ; frise de la
   semaine (une case par jour : heures saisies / prévues, jauge, jour ouvré passé sans heure marqué « à saisir » d'un filet rouge, jour courant en jaune
   pâle, un clic ouvre la feuille d'heures de ce jour) ; à côté, le mois en mini-calendrier (mêmes états) et son total ; les jours sans heures ne sont
   plus une liste. Ensuite deux colonnes Tâches / Projets, les autres éléments à traiter en bande compacte (sans les jours sans heures ni les tâches en
   retard déjà montrées), la carte des projets et les cartes propres au profil. Maquette seulement : rien n'est écrit. */
SGCKP.variantes[2]=(function(){
  const MC=['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'],
        JLL=['dimanche','lundi','mardi','mercredi','jeudi','vendredi','samedi'], DW=['Lu','Ma','Me','Je','Ve','Sa','Di'];
  const dt=s=>{ const p=String(s||'').slice(0,10).split('-'); return new Date(+p[0]||1970,(+p[1]||1)-1,+p[2]||1); };
  const nJ=(a,b)=>Math.round((dt(a)-dt(b))/864e5);                 /* a − b, en jours */
  const somme=(L,f)=>L.reduce((s,x)=>s+(+f(x)||0),0);
  const cap=s=>String(s||'').replace(/^./,c=>c.toUpperCase());
  const PROJ_MAX=8, TACHE_MAX=6;

  /* état d'un jour : e-vide (ouvré, passé, sans heure = « à saisir »), e-part (incomplet), e-ok (complet), e-cours (aujourd'hui pas encore
     complet), e-fut (à venir), e-we (week-end), e-fer (férié) */
  function etat(j,O){ let k,lib;
    if(j.ferie){ k='e-fer'; lib='férié'; }
    else if(!j.ouvre){ k='e-we'; lib='week-end'; }
    else if(j.futur){ k='e-fut'; lib='à venir'; }
    else if(j.h+0.005>=j.prevu&&j.h>0){ k='e-ok'; lib='complet'; }
    else if(j.auj){ k='e-cours'; lib='en cours'; }
    else if(j.h<=0){ k='e-vide'; lib='à saisir'; }
    else { k='e-part'; lib='manque '+O.H(j.prevu-j.h)+' h'; }
    if(j.auj) lib='aujourd’hui';   /* l’état du jour reste lisible à la couleur du repère et dans l’infobulle */
    const d=dt(j.iso), nom=cap(JLL[d.getDay()])+' '+O.dfr(j.iso);
    const ti=nom+' — '+(k==='e-vide'?'aucune heure saisie':k==='e-fut'?'à venir':(j.h>0?O.H(j.h)+' h saisies':'aucune heure')
      +(j.prevu?' sur '+O.H(j.prevu)+' h prévues':k==='e-fer'?' (jour férié)':k==='e-we'?' (week-end)':''))+' · ouvrir la feuille d’heures de ce jour';
    return {k,lib,ti}; }
  const pctJ=j=>j.prevu>0?Math.max(0,Math.min(100,j.h/j.prevu*100)):(j.h>0?100:0);
  const signe=(v,O)=>Math.abs(v)<0.005?'0.00':(v<0?'−':'+')+O.H(Math.abs(v));
  const duree=n=>n<14?n+' '+(n>1?'jours':'jour'):n<60?Math.round(n/7)+' sem.':Math.round(n/30)+' mois';
  const lien=(x,g,E)=>x.go?' data-go="'+E(x.go)+'"'+(x.arg!=null?' data-arg="'+E(x.arg)+'"':''):x.ref?' data-ref="'+E(x.ref)+'"':g&&g.go?' data-go="'+E(g.go)+'"':'';

  /* ── frise de la semaine ── */
  function caseJour(j,D,O){ const E=O.E, e=etat(j,O), d=dt(j.iso), m=d.getMonth(), autre=m!==dt(D.date).getMonth();
    return '<div class="ck2-j '+e.k+(j.auj?' e-auj':'')+'" data-go="h-saisie" data-arg="jour:'+E(j.iso)+'" title="'+E(e.ti)+'" tabindex="0" role="link">'
      +'<div class="jt"><span class="jl">'+E(j.lib)+'</span><b class="jn">'+E(j.num)+'</b>'+(autre?'<span class="jm">'+E(MC[m])+'</span>':'')+'</div>'
      +'<div class="jh"><b>'+(j.futur&&!(j.h>0)?'—':E(O.H(j.h)))+'</b><small>'+(j.prevu?'/ '+E(O.H(j.prevu))+' h':j.futur&&!(j.h>0)?'':'h')+'</small></div>'
      +'<div class="jg"><i style="width:'+pctJ(j).toFixed(1)+'%"></i></div>'
      +'<div class="je"><i class="mk"></i><span>'+E(e.lib)+'</span></div></div>'; }

  /* ── mini-calendrier du mois ── */
  function calendrier(M,O){ const E=O.E, js=M.jours||[]; if(!js.length) return '<div class="ck2-vide">Aucun jour à afficher.</div>';
    const vides=(dt(js[0].iso).getDay()+6)%7;
    return '<div class="ck2-cal">'+DW.map(x=>'<div class="dw">'+x+'</div>').join('')+'<div class="ck2-c e-x"></div>'.repeat(vides)
      +js.map(j=>{ const e=etat(j,O); return '<div class="ck2-c '+e.k+(j.auj?' e-auj':'')+'" data-go="h-saisie" data-arg="jour:'+E(j.iso)+'" title="'+E(e.ti)+'" tabindex="0" role="link">'
        +'<b>'+E(j.num)+'</b><span>'+(j.h>0?E(O.H(j.h)):'')+'</span></div>'; }).join('')+'</div>'; }

  /* ── tâches ── */
  function tache(t,D,O,plus){ const E=O.E, p=t.projet||{}, n=t.delai?nJ(D.date,t.delai):null;
    const d=t.delai?O.dfr(t.delai):'sans délai', s=n==null?'':n>0?'en retard de '+duree(n):n===0?'échéance aujourd’hui':'dans '+duree(-n);
    const c=t.retard||(n!=null&&n>0)?'r':n===0?'o':'';
    return '<div class="ck2-row ck2-ta'+(plus?' ck2-plus':'')+'"'+(p.id!=null?' data-ref="p:'+E(p.id)+'"':' data-go="taches-encours"')+' title="'+E(t.sujet)+'">'
      +'<i class="mk'+(t.retard?' r':t.urgent?' o':'')+'"></i>'
      +'<div class="t"><b>'+E(t.sujet)+(t.urgent?'<span class="ck2-urg">Urgent</span>':'')+'</b><span>'+E([p.num,p.titre].filter(Boolean).join(' · ')||'sans projet')+'</span></div>'
      +'<div class="d'+(c?' '+c:'')+'">'+E(d)+(s?'<span>'+E(s)+'</span>':'')+'</div></div>'; }

  /* ── projets ── */
  function projet(p,maxH,O,plus){ const E=O.E, w=maxH?Math.min(100,p.h30/maxH*100):0;
    return '<div class="ck2-row ck2-pr'+(plus?' ck2-plus':'')+'" data-ref="p:'+E(p.id)+'" title="'+E([p.num,p.titre].filter(Boolean).join(' · '))+'">'
      +'<span class="num">'+E(p.num||'—')+'</span>'
      +'<div class="t"><b>'+E(p.titre||'(sans titre)')+'</b><span>'+E([p.mo,p.phase].filter(Boolean).join(' · ')||'—')+'</span></div>'
      +'<div class="h"><span class="bar"><i style="width:'+w.toFixed(1)+'%"></i></span><b'+(p.h30>0?'':' class="z"')+'>'+(p.h30>0?E(O.H(p.h30))+' h':'—')+'</b></div>'
      +'<div class="d">'+E(p.derniere?O.rel(dt(p.derniere)):'pas de saisie')+'</div></div>'; }   /* O.rel attend une date (objet Date) */

  /* ── autres éléments à traiter (sans les jours sans heures, ni les tâches en retard déjà dans « Mes tâches ») ── */
  const ORD={vr:0,sv:1,fe:2,va:3,re:4,cs:5,tr:6,ap:7,vp:8,rg:9}, COUL={vr:'r',fe:'r',tr:'r',re:'o',cs:'o',va:'o'};   /* sauvegarde : rouge si en échec, orange si seulement ancienne (couleur()) */
  function autres(D){ const miennes=new Set((D.taches||[]).map(t=>t.sujet+'|'+(t.projet&&t.projet.id!=null?'p:'+t.projet.id:'')));
    return (D.aTraiter||[]).filter(g=>g&&g.k!=='hm').map(g=>{ if(g.k!=='tr') return g;
        const items=(g.items||[]).filter(x=>!miennes.has(x.t+'|'+(x.ref||'')));
        return items.length?Object.assign({},g,{t:'Tâches en retard de l’équipe',items,n:items.length}):null; })
      .filter(g=>g&&(g.items||[]).length).sort((a,b)=>(ORD[a.k]!=null?ORD[a.k]:50)-(ORD[b.k]!=null?ORD[b.k]:50)); }
  function groupe(g,O){ const E=O.E, L=g.items||[], n=g.n||L.length, c=g.k==='sv'?(/échec/i.test(g.t||'')?'r':'o'):COUL[g.k]||'';
    return '<div class="ck2-g">'
      +'<div class="gh"'+(g.go?' data-go="'+E(g.go)+'"':'')+' title="'+E(g.t)+'">'+O.svg(g.ico||'info')+'<b>'+E(g.t)+'</b><span class="n'+(c?' '+c:'')+'">'+E(n)+'</span></div>'
      +L.slice(0,2).map(x=>'<div class="gi"'+lien(x,g,E)+' title="'+E([x.t,x.s].filter(Boolean).join(' — '))+'"><b>'+E(x.t)+'</b>'+(x.s?'<span>'+E(x.s)+'</span>':'')+'</div>').join('')
      +(n>2?'<div class="gm"'+(g.go?' data-go="'+E(g.go)+'"':'')+'>… et '+(n-2)+' '+(n-2>1?'autres':'autre')+'</div>':'')+'</div>'; }

  function rendre(D,O){ const E=O.E, TP=D.temps||{}, S=TP.semaine||{h:0,prevu:0,jours:[]}, M=TP.mois||{h:0,prevu:0,jours:[],lib:''}, js=S.jours||[], jm=M.jours||[], moi=D.moi||{};
    /* semaine */
    const ES=js.map(j=>etat(j,O)), nVS=ES.filter(e=>e.k==='e-vide').length, pasS=js.filter(j=>j.passe&&j.ouvre&&!j.ferie);
    const prvS=somme(pasS,j=>j.prevu), hS=somme(js.filter(j=>j.passe),j=>j.h), ecS=hS-prvS;
    const debut=js.length?O.dfr(js[0].iso).slice(0,5):'', fin=js.length?O.dfr(js[js.length-1].iso):'';
    /* mois */
    const EM=jm.map(j=>etat(j,O)), nVM=EM.filter(e=>e.k==='e-vide').length, pasM=jm.filter(j=>j.passe&&j.ouvre&&!j.ferie);
    const ecM=somme(jm.filter(j=>j.passe),j=>j.h)-somme(pasM,j=>j.prevu);
    /* jours sans heures plus anciens que la semaine et le mois affichés */
    const vus=new Set(js.concat(jm).map(j=>j.iso)), avant=(D.joursSans||[]).filter(x=>!vus.has(x));
    const ok=!nVS&&!nVM&&!avant.length;

    const tete='<header class="ck2-tete"><div class="ck2-id"><div class="ck2-ini">'+E(moi.ini||'')+'</div><div class="ck2-nm">'
      +'<div class="lb">Cockpit'+(D.semaineNo?' · semaine '+E(D.semaineNo):'')+'</div><h2>'+E(D.bonjour||'Bonjour')+(moi.prenom?' '+E(moi.prenom):'')+'</h2>'
      +'<div class="meta">'+E(D.dateLib||'')+'</div></div></div></header>'
      +'<div class="ck2-acts">'+((D.slots||[]).indexOf('actions')>=0?'<div data-slot="actions"></div>':'')+'</div>';

    const semaine='<div class="ck2-sem"><div class="ck2-h"><h3>Ma semaine</h3><span class="n">'+(D.semaineNo?'semaine '+E(D.semaineNo):'')+(debut?' · '+E(debut)+' – '+E(fin):'')+'</span>'
        +(nVS?'<span class="st r">'+E(O.pl(nVS,'jour'))+' à saisir</span>':ok?'<span class="st v"><i></i>heures à jour</span>':'')
        +'<span class="a" data-go="h-saisie">Ma feuille d’heures</span></div>'
      +'<div class="ck2-kp">'
        +'<div class="ck2-k"><div class="l">Heures saisies cette semaine</div><div class="v">'+E(O.H(S.h))+'<small>/ '+E(O.H(S.prevu))+' h</small></div>'
          +'<div class="ck2-gg"><i style="width:'+Math.min(100,S.prevu?S.h/S.prevu*100:0).toFixed(1)+'%"></i></div><div class="s">'+E(O.pct(S.h,S.prevu))+' % des heures prévues</div></div>'
        +'<div class="ck2-k"><div class="l">Écart jusqu’à hier</div><div class="v'+(pasS.length&&ecS< -0.005?' r':'')+'">'+(pasS.length?E(signe(ecS,O))+'<small>h</small>':'—')+'</div>'
          +'<div class="s">'+(pasS.length?'prévues jusqu’à hier : '+E(O.H(prvS))+' h':'la semaine commence')+'</div></div>'
        +'<div class="ck2-k"><div class="l">Jours à saisir</div><div class="v'+(nVS?' r':'')+'">'+nVS+'</div><div class="s">'+(nVS?'un clic sur le jour l’ouvre':'aucun cette semaine')+'</div></div>'
      +'</div>'
      +'<div class="ck2-frise">'+js.map(j=>caseJour(j,D,O)).join('')+'</div>'
      +(avant.length?'<div class="ck2-avant"><span class="l">Plus tôt, sans heure :</span>'+avant.map(x=>'<span class="ck2-tok" data-go="h-saisie" data-arg="jour:'+E(x)+'" title="'+E(O.jour(x))+' — aucune heure saisie" tabindex="0" role="link">'+E(O.jourCourt(x))+'</span>').join('')+'</div>':'')
      +'</div>';

    const mois='<div class="ck2-mois"><div class="ck2-h"><h3>'+E(M.lib||D.moisLib)+'</h3><span class="a" data-go="h-rapport">Rapport des heures</span></div>'
      +'<div class="ck2-mt"><div class="v">'+E(O.H(M.h))+'<small>/ '+E(O.H(M.prevu))+' h</small></div>'
        +'<div class="ck2-gg"><i style="width:'+Math.min(100,M.prevu?M.h/M.prevu*100:0).toFixed(1)+'%"></i></div>'
        +'<div class="s">'+(pasM.length?'écart jusqu’à hier <b'+(ecM< -0.005?' class="r"':'')+'>'+E(signe(ecM,O))+' h</b>':'le mois commence')
        +(nVM?' · <b class="r">'+E(O.pl(nVM,'jour'))+' à saisir</b>':'')+'</div></div>'
      +calendrier(M,O)
      +(!jm.length?'':'<div class="ck2-leg"><span><i class="l-vide"></i>à saisir</span><span><i class="l-part"></i>incomplet</span><span><i class="l-ok"></i>complet</span>'
        +'<span><i class="l-auj"></i>aujourd’hui</span><span><i class="l-we"></i>week-end, férié</span></div>')+'</div>';

    /* heures de l'équipe cette semaine (chef de projet : sur ses projets ; administrateur : tout le bureau) */
    let equipe='';
    if(D.equipe){ const L=D.equipeSemaine||[], tot=somme(L,x=>x.h), mx=Math.max(S.prevu||0,...L.map(x=>x.h),1);
      equipe='<div class="ck2-eq"><div class="ck2-h"><h3>'+(D.admin?'Équipe cette semaine':'Sur mes projets cette semaine')+'</h3>'
        +'<span class="n">'+(L.length?E(O.H(tot))+' h · '+E(O.pl(L.length,'personne')):'')+'</span></div>'
        +(L.length?'<div class="ck2-eqg">'+L.map(x=>'<div class="ck2-p" data-ref="s:'+E(x.id)+'" title="'+E(x.nom)+' — '+E(O.H(x.h))+' h cette semaine">'
            +'<span class="ini">'+E(x.ini)+'</span><span class="nm">'+E(x.nom)+'</span><b class="h">'+E(O.H(x.h))+' h</b>'
            +'<span class="bar"><i style="width:'+Math.min(100,x.h/mx*100).toFixed(1)+'%"></i></span></div>').join('')+'</div>'
          :'<div class="ck2-vide">'+(D.admin?'Aucune saisie de l’équipe cette semaine.':'Aucune saisie sur vos projets cette semaine.')+'</div>')+'</div>'; }

    /* tâches et projets */
    const T=D.taches||[], nR=T.filter(t=>t.retard).length, P=D.projets||[], maxH=Math.max(1,...P.map(p=>+p.h30||0));
    const taches='<div class="ck2-liste"><div class="ck2-h"><h3>Mes tâches à exécuter</h3><span class="n">'+T.length+'</span>'
        +(nR?'<span class="st r">'+nR+' en retard</span>':'')+'<span class="a" data-go="taches-encours">Mes tâches</span></div>'
      +(T.length?T.map((t,i)=>tache(t,D,O,i>=TACHE_MAX)).join('')
          +(T.length>TACHE_MAX?'<button class="ck2-more" type="button" data-ck2-plus data-lib="… et '+(T.length-TACHE_MAX)+' '+(T.length-TACHE_MAX>1?'autres':'autre')+'">… et '+(T.length-TACHE_MAX)+' '+(T.length-TACHE_MAX>1?'autres':'autre')+'</button>':'')
        :'<div class="ck2-vide">Aucune tâche ne vous est attribuée.</div>')+'</div>';
    const projets='<div class="ck2-liste"><div class="ck2-h"><h3>Mes projets en cours</h3><span class="n">'+P.length+'</span><span class="a" data-go="nx-mesprojets">Mes projets</span></div>'
      +(P.length?'<div class="ck2-cols ck2-pr"><span>N°</span><span>Projet</span><span class="r">mes heures, 30 jours</span><span class="r">dernière saisie</span></div>'
          +P.map((p,i)=>projet(p,maxH,O,i>=PROJ_MAX)).join('')
          +(P.length>PROJ_MAX?'<button class="ck2-more" type="button" data-ck2-plus data-lib="… et '+(P.length-PROJ_MAX)+' '+(P.length-PROJ_MAX>1?'autres':'autre')+'">… et '+(P.length-PROJ_MAX)+' '+(P.length-PROJ_MAX>1?'autres':'autre')+'</button>':'')
        :'<div class="ck2-vide">Aucun projet en cours dans votre équipe.</div>')+'</div>';

    /* bande « Aussi à traiter » */
    const G=autres(D), nG=somme(G,g=>g.n||(g.items||[]).length);
    const bande='<section class="ck2-at"><div class="ck2-h"><h3>Aussi à traiter</h3><span class="n">'+(G.length?E(O.pl(nG,'élément')):'')+'</span></div>'
      +(G.length?'<div class="ck2-atg">'+G.map(g=>groupe(g,O)).join('')+'</div>':'<div class="ck2-vide">Rien d’autre à traiter aujourd’hui.</div>')+'</section>';

    /* cartes propres au profil (blocs vivants de l'app) */
    const bas=['semaines12','factures','favoris'].filter(s=>(D.slots||[]).indexOf(s)>=0);

    return tete
      +'<section class="ck2-temps">'+semaine+mois+equipe+'</section>'
      +'<section class="ck2-tp">'+taches+projets+'</section>'
      +bande
      +((D.slots||[]).indexOf('carte')>=0?'<div class="ck2-carte"><div data-slot="carte"></div></div>':'')
      +(bas.length?'<section class="ck2-bas">'+bas.map(s=>'<div data-slot="'+s+'"></div>').join('')+'</section>':''); }

  /* listes raccourcies dépliées sur place ; Entrée / Espace ouvrent une case du calendrier ou de la frise */
  function apres(box,D,O){
    /* repli : sans la rangée d’actions de l’app, une barre minimale ; emplacements restés vides retirés */
    const ac=box.querySelector('.ck2-acts'); if(ac&&!ac.querySelector('.acts')){ const S=n=>(O&&O.svg&&O.svg(n))||'';
      ac.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'; }
    box.querySelectorAll('.ck2-carte,.ck2-bas').forEach(w=>{ if(!w.children.length) w.remove(); });
    box.querySelectorAll('[data-ck2-plus]').forEach(b=>b.addEventListener('click',()=>{ const L=b.closest('.ck2-liste'); if(!L) return;
      const on=L.classList.toggle('ck2-ouvert'); b.textContent=on?'Réduire la liste':b.dataset.lib; }));
    box.addEventListener('keydown',e=>{ const t=e.target; if((e.key==='Enter'||e.key===' ')&&t&&t.getAttribute&&t.getAttribute('role')==='link'){ e.preventDefault(); t.click(); } }); }

  const css=`
.sgckp-v2{color:var(--s-noir)}
.sgckp-v2 .ck2-tete{background:var(--s-jaune2);border-top:2px solid var(--s-noir);padding:14px 22px;display:flex;align-items:center;gap:12px 26px;flex-wrap:wrap}
.sgckp-v2 .ck2-id{display:flex;align-items:stretch;gap:16px;min-width:0}
.sgckp-v2 .ck2-ini{display:flex;align-items:center;font-size:34px;font-weight:700;color:var(--s-nuit);padding:0 18px 0 0;border-right:2px solid var(--s-noir);line-height:1;white-space:nowrap}
.sgckp-v2 .ck2-nm{min-width:0}
.sgckp-v2 .ck2-nm .lb{font-size:11px;font-weight:700;color:var(--s-gris);margin-bottom:2px}
.sgckp-v2 .ck2-nm h2{margin:0;font-size:26px;line-height:1.1;font-weight:700}
.sgckp-v2 .ck2-nm .meta{font-size:12px;color:var(--s-gris);margin-top:5px}
.sgckp-v2 .ck2-acts{border-bottom:1px solid var(--s-filet);padding:8px 0;margin:0 0 30px}
.sgckp-v2 .ck2-acts .acts{display:flex;flex-direction:row;flex-wrap:wrap;align-items:center;gap:4px 4px;margin:0}
.sgckp-v2 .ck2-acts .nx-btn{height:32px;border:0;background:none;padding:0 9px;font-size:12.5px;font-weight:700;color:var(--s-noir);justify-content:center}
.sgckp-v2 .ck2-acts .nx-btn svg{width:16px;height:16px;color:var(--s-nuit)}
.sgckp-v2 .ck2-acts .nx-btn:hover{background:var(--s-jaune3)}
.sgckp-v2 .ck2-acts .nx-btn.pri{background:var(--s-nuit);color:#fff}
.sgckp-v2 .ck2-acts .nx-btn.pri svg{color:#fff}
.sgckp-v2 .ck2-acts .nx-btn.pri:hover{background:var(--s-nuit2)}
.sgckp-v2 .ck2-acts .nx-btn[data-fn="pal"]{margin-left:auto}
.sgckp-v2 .ck2-acts .nx-kbd{margin-left:8px!important}

.sgckp-v2 .ck2-h{display:flex;align-items:baseline;gap:6px 14px;flex-wrap:wrap;border-top:2px solid var(--s-noir);padding:9px 0;border-bottom:1px solid var(--s-filet)}
.sgckp-v2 .ck2-h h3{margin:0;font-size:15px;font-weight:700}
.sgckp-v2 .ck2-h .n{font-size:12px;font-weight:300;color:var(--s-gris)}
.sgckp-v2 .ck2-h .st{font-size:12px;font-weight:700;display:inline-flex;align-items:center;gap:6px}
.sgckp-v2 .ck2-h .st.r{color:var(--s-rouge)}
.sgckp-v2 .ck2-h .st.v i{width:9px;height:9px;background:var(--s-vert)}
.sgckp-v2 .ck2-h .a{margin-left:auto;font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;border-bottom:1.5px solid var(--s-nuit)}
.sgckp-v2 .ck2-h .a:hover{background:var(--s-jaune)}
.sgckp-v2 .ck2-vide{padding:18px 4px;color:var(--s-gris);font-size:12.5px;font-weight:300}

.sgckp-v2 .ck2-temps{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:30px 30px;margin:0 0 36px;align-items:start}
.sgckp-v2 .ck2-kp{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr) minmax(0,1fr);gap:0 22px;padding:12px 0 16px}
.sgckp-v2 .ck2-k{min-width:0}
.sgckp-v2 .ck2-k .l{font-size:11.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-k .v,.sgckp-v2 .ck2-mt .v{font-size:28px;font-weight:700;margin-top:7px;line-height:1;font-variant-numeric:tabular-nums;white-space:nowrap}
.sgckp-v2 .ck2-k .v small,.sgckp-v2 .ck2-mt .v small{font-size:12px;font-weight:400;color:var(--s-gris);margin-left:5px}
.sgckp-v2 .ck2-k .v.r{color:var(--s-rouge)}
.sgckp-v2 .ck2-k .s,.sgckp-v2 .ck2-mt .s{font-size:11.5px;color:var(--s-gris);font-weight:300;margin-top:6px}
.sgckp-v2 .ck2-mt .s b{font-weight:700;color:var(--s-noir)}.sgckp-v2 .ck2-mt .s b.r{color:var(--s-rouge)}
.sgckp-v2 .ck2-gg{height:6px;background:var(--s-nuit3);margin-top:9px;position:relative}
.sgckp-v2 .ck2-gg i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}

.sgckp-v2 .ck2-frise{display:grid;grid-template-columns:repeat(5,minmax(0,1fr)) repeat(2,minmax(0,.8fr));border-top:1px solid var(--s-noir);border-bottom:1px solid var(--s-noir)}
.sgckp-v2 .ck2-j{position:relative;padding:10px 10px 11px;border-left:1px solid var(--s-filet);cursor:pointer;min-width:0;display:flex;flex-direction:column;gap:7px;outline-offset:-2px}
.sgckp-v2 .ck2-j:first-child{border-left:0}
.sgckp-v2 .ck2-j:hover{background:var(--s-jaune3)}
.sgckp-v2 .ck2-j:focus-visible{outline:2px solid var(--s-nuit)}
.sgckp-v2 .ck2-j .jt{display:flex;align-items:baseline;gap:6px;min-width:0}
.sgckp-v2 .ck2-j .jl{font-size:11px;font-weight:700;color:var(--s-gris)}
.sgckp-v2 .ck2-j .jn{font-size:22px;font-weight:700;line-height:1}
.sgckp-v2 .ck2-j .jm{font-size:11px;color:var(--s-gris)}
.sgckp-v2 .ck2-j .jh{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.1}
.sgckp-v2 .ck2-j .jh b{font-size:19px;font-weight:700;font-variant-numeric:tabular-nums}
.sgckp-v2 .ck2-j .jh small{font-size:11px;color:var(--s-gris);margin-left:4px}
.sgckp-v2 .ck2-j .jg{height:5px;background:var(--s-nuit3)}
.sgckp-v2 .ck2-j .jg i{display:block;height:100%;background:var(--s-nuit)}
.sgckp-v2 .ck2-j .je{font-size:11.5px;color:var(--s-gris);display:flex;align-items:center;gap:6px;min-width:0}
.sgckp-v2 .ck2-j .je span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-j .mk{width:8px;height:8px;flex:0 0 8px;background:var(--s-gris3)}
.sgckp-v2 .ck2-j.e-vide{outline:2px solid var(--s-rouge)}
.sgckp-v2 .ck2-j.e-vide .je{color:var(--s-rouge);font-weight:700}
.sgckp-v2 .ck2-j.e-vide .jh b{color:var(--s-rouge)}
.sgckp-v2 .ck2-j.e-vide .mk{background:var(--s-rouge)}
.sgckp-v2 .ck2-j.e-vide .jg{background:#f7e1e6}
.sgckp-v2 .ck2-j.e-part .mk{background:var(--s-orange)}.sgckp-v2 .ck2-j.e-part .je{color:#9a5d05}
.sgckp-v2 .ck2-j.e-ok .mk{background:var(--s-vert)}.sgckp-v2 .ck2-j.e-ok .je{color:#4e6b0b}
.sgckp-v2 .ck2-j.e-cours .mk{background:var(--s-nuit)}
.sgckp-v2 .ck2-j.e-we,.sgckp-v2 .ck2-j.e-fer{background:var(--s-fond)}
.sgckp-v2 .ck2-j.e-we .jn,.sgckp-v2 .ck2-j.e-fer .jn,.sgckp-v2 .ck2-j.e-fut .jn{color:var(--s-gris)}
.sgckp-v2 .ck2-j.e-fut .jh b{color:var(--s-gris2);font-weight:400}
.sgckp-v2 .ck2-j.e-auj{background:var(--s-jaune2)}
.sgckp-v2 .ck2-j.e-auj .jn{color:var(--s-nuit)}
.sgckp-v2 .ck2-j.e-auj .je{color:var(--s-noir);font-weight:700}
.sgckp-v2 .ck2-avant{display:flex;flex-wrap:wrap;align-items:center;gap:6px 6px;padding:12px 0 0;font-size:12px}
.sgckp-v2 .ck2-avant .l{font-weight:700;color:var(--s-rouge);margin-right:4px}
.sgckp-v2 .ck2-tok{display:inline-flex;align-items:center;height:22px;padding:0 7px;border:1.5px solid var(--s-rouge);color:var(--s-rouge);font-weight:700;font-size:11.5px;cursor:pointer;white-space:nowrap;font-variant-numeric:tabular-nums}
.sgckp-v2 .ck2-tok:hover{background:#f7e1e6}

.sgckp-v2 .ck2-mt{padding:12px 0 2px}
.sgckp-v2 .ck2-cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:3px;padding-top:12px}
.sgckp-v2 .ck2-cal .dw{font-size:10.5px;font-weight:700;color:var(--s-gris);padding:0 0 2px 3px}
.sgckp-v2 .ck2-c{height:42px;padding:3px 4px 5px;box-sizing:border-box;border:1px solid var(--s-filet);cursor:pointer;display:flex;flex-direction:column;justify-content:space-between;min-width:0;position:relative;outline-offset:-2px}
.sgckp-v2 .ck2-c b{font-size:12px;font-weight:700;line-height:1}
.sgckp-v2 .ck2-c span{font-size:10.5px;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;overflow:hidden;line-height:1}
.sgckp-v2 .ck2-c::after{content:'';position:absolute;left:0;right:0;bottom:0;height:3px}
.sgckp-v2 .ck2-c:hover{background:var(--s-jaune3)}
.sgckp-v2 .ck2-c:focus-visible{outline:2px solid var(--s-nuit)}
.sgckp-v2 .ck2-c.e-x{border:0;cursor:default;background:none}
.sgckp-v2 .ck2-c.e-vide{outline:2px solid var(--s-rouge);border-color:transparent}
.sgckp-v2 .ck2-c.e-vide b{color:var(--s-rouge)}
.sgckp-v2 .ck2-c.e-ok::after{background:var(--s-vert)}
.sgckp-v2 .ck2-c.e-part::after{background:var(--s-orange)}
.sgckp-v2 .ck2-c.e-cours::after{background:var(--s-nuit)}
.sgckp-v2 .ck2-c.e-we,.sgckp-v2 .ck2-c.e-fer{background:var(--s-fond);border-color:var(--s-fond)}
.sgckp-v2 .ck2-c.e-we b,.sgckp-v2 .ck2-c.e-fer b,.sgckp-v2 .ck2-c.e-fut b{color:var(--s-gris2)}
.sgckp-v2 .ck2-c.e-auj{background:var(--s-jaune2);border-color:var(--s-jaune2)}
.sgckp-v2 .ck2-c.e-auj b{color:var(--s-nuit)}
.sgckp-v2 .ck2-leg{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:11px;color:var(--s-gris);padding-top:12px}
.sgckp-v2 .ck2-leg span{white-space:nowrap}
.sgckp-v2 .ck2-leg i{display:inline-block;width:10px;height:10px;margin-right:5px;vertical-align:-1px;box-sizing:border-box}
.sgckp-v2 .ck2-leg .l-vide{border:2px solid var(--s-rouge)}.sgckp-v2 .ck2-leg .l-part{background:var(--s-orange)}.sgckp-v2 .ck2-leg .l-ok{background:var(--s-vert)}
.sgckp-v2 .ck2-leg .l-auj{background:var(--s-jaune2);border:1px solid var(--s-gris3)}.sgckp-v2 .ck2-leg .l-we{background:var(--s-fond);border:1px solid var(--s-gris3)}

.sgckp-v2 .ck2-eq{grid-column:1/-1}
.sgckp-v2 .ck2-eqg{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:0 22px}
.sgckp-v2 .ck2-p{display:grid;grid-template-columns:auto minmax(0,1fr) auto;align-items:center;gap:5px 10px;padding:9px 4px 8px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v2 .ck2-p:hover{background:var(--s-jaune3)}
.sgckp-v2 .ck2-p .ini{font-weight:700;color:var(--s-nuit);font-size:13px;min-width:28px}
.sgckp-v2 .ck2-p .nm{font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-p .h{font-size:12.5px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.sgckp-v2 .ck2-p .bar{grid-column:1/-1;height:3px;background:var(--s-nuit3)}
.sgckp-v2 .ck2-p .bar i{display:block;height:100%;background:var(--s-nuit)}

.sgckp-v2 .ck2-tp{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:30px 26px;margin:0 0 36px;align-items:start}
.sgckp-v2 .ck2-row{display:grid;align-items:center;gap:4px 12px;padding:9px 4px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v2 .ck2-row:hover{background:var(--s-jaune3)}
.sgckp-v2 .ck2-row .t{min-width:0}
.sgckp-v2 .ck2-row .t b{display:block;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-row .t span{display:block;font-size:11.5px;color:var(--s-gris);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:2px}
.sgckp-v2 .ck2-ta{grid-template-columns:10px minmax(0,1fr) auto}
.sgckp-v2 .ck2-ta .mk{width:10px;height:10px;background:var(--s-nuit3)}
.sgckp-v2 .ck2-ta .mk.r{background:var(--s-rouge)}.sgckp-v2 .ck2-ta .mk.o{background:var(--s-orange)}
.sgckp-v2 .ck2-ta .d{text-align:right;font-size:12.5px;white-space:nowrap;font-variant-numeric:tabular-nums}
.sgckp-v2 .ck2-ta .d span{display:block;font-size:11px;color:var(--s-gris);margin-top:2px}
.sgckp-v2 .ck2-ta .d.r,.sgckp-v2 .ck2-ta .d.r span{color:var(--s-rouge)}
.sgckp-v2 .ck2-ta .d.r{font-weight:700}.sgckp-v2 .ck2-ta .d.r span{font-weight:400}
.sgckp-v2 .ck2-ta .d.o span{color:#9a5d05}
.sgckp-v2 .ck2-urg{display:inline-block;font-size:10.5px;font-weight:700;color:var(--s-rouge);border:1.5px solid var(--s-rouge);padding:0 4px;margin-left:8px;vertical-align:1px;line-height:15px}
.sgckp-v2 .ck2-pr{grid-template-columns:62px minmax(0,1fr) 150px 96px}
.sgckp-v2 .ck2-pr .num{font-weight:700;color:var(--s-nuit);font-variant-numeric:tabular-nums;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-pr .h{display:flex;align-items:center;justify-content:flex-end;gap:10px;font-variant-numeric:tabular-nums;font-size:12.5px;white-space:nowrap}
.sgckp-v2 .ck2-pr .h .bar{flex:1 1 auto;max-width:70px;height:4px;background:var(--s-filet)}
.sgckp-v2 .ck2-pr .h .bar i{display:block;height:100%;background:var(--s-nuit)}
.sgckp-v2 .ck2-pr .h b{min-width:58px;text-align:right}
.sgckp-v2 .ck2-pr .h b.z{color:var(--s-gris2);font-weight:400}
.sgckp-v2 .ck2-pr .d{text-align:right;font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-cols{font-size:10.5px;font-weight:700;color:var(--s-gris);padding:7px 4px 6px;border-bottom:1px solid var(--s-filet);cursor:default;display:grid;gap:4px 12px}
.sgckp-v2 .ck2-cols:hover{background:none}
.sgckp-v2 .ck2-cols .r{color:var(--s-gris);text-align:right}
.sgckp-v2 .ck2-plus{display:none}
.sgckp-v2 .ck2-ouvert .ck2-plus{display:grid}
.sgckp-v2 .ck2-more{display:block;width:100%;border:0;background:none;padding:9px 4px;font:inherit;font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;text-align:left}
.sgckp-v2 .ck2-more:hover{background:var(--s-jaune3)}

.sgckp-v2 .ck2-at{margin:0 0 36px}
.sgckp-v2 .ck2-atg{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:0 26px}
.sgckp-v2 .ck2-g{border-bottom:1px solid var(--s-filet);padding:10px 0 8px;min-width:0}
.sgckp-v2 .ck2-g .gh{display:flex;align-items:center;gap:8px;cursor:pointer;font-size:13px;padding:2px 0 4px}
.sgckp-v2 .ck2-g .gh:hover b{color:var(--s-nuit)}
.sgckp-v2 .ck2-g .gh svg{width:16px;height:16px;color:var(--s-nuit);flex:0 0 16px}
.sgckp-v2 .ck2-g .gh b{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-g .gh .n{min-width:22px;height:20px;padding:0 6px;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;background:var(--s-fond);box-sizing:border-box}
.sgckp-v2 .ck2-g .gh .n.r{background:#f7e1e6;color:var(--s-rouge)}
.sgckp-v2 .ck2-g .gh .n.o{background:#fbeedb;color:#9a5d05}
.sgckp-v2 .ck2-g .gi{padding:4px 4px 4px 24px;cursor:pointer;font-size:12px;min-width:0}
.sgckp-v2 .ck2-g .gi:hover{background:var(--s-jaune3)}
.sgckp-v2 .ck2-g .gi b,.sgckp-v2 .ck2-g .gi span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v2 .ck2-g .gi b{font-weight:400}
.sgckp-v2 .ck2-g .gi span{font-size:11px;color:var(--s-gris);font-weight:300;margin-top:1px}
.sgckp-v2 .ck2-g .gm{padding:3px 0 2px 24px;font-size:11.5px;font-weight:700;color:var(--s-nuit);cursor:pointer}
.sgckp-v2 .ck2-g .gm:hover{text-decoration:underline}

.sgckp-v2 .ck2-carte{margin:0}
.sgckp-v2 .ck2-bas{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:30px 26px;margin-top:36px;align-items:start}
.sgckp-v2 .ck2-bas>*{grid-column:auto}

@container (max-width:1100px){
.sgckp-v2 .ck2-temps,.sgckp-v2 .ck2-tp,.sgckp-v2 .ck2-bas{grid-template-columns:minmax(0,1fr)}
.sgckp-v2 .ck2-mois{max-width:560px}
.sgckp-v2 .ck2-kp{grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) minmax(0,1fr)}
.sgckp-v2 .ck2-j{padding:9px 7px 10px}
.sgckp-v2 .ck2-j .jh b{font-size:17px}
}
@container (max-width:760px){
.sgckp-v2 .ck2-frise{grid-template-columns:repeat(4,minmax(0,1fr))}
.sgckp-v2 .ck2-j:nth-child(5){border-left:1px solid var(--s-filet)}
.sgckp-v2 .ck2-kp{grid-template-columns:minmax(0,1fr)}
.sgckp-v2 .ck2-pr{grid-template-columns:56px minmax(0,1fr) 80px}
.sgckp-v2 .ck2-pr .d,.sgckp-v2 .ck2-cols span:last-child,.sgckp-v2 .ck2-pr .h .bar{display:none}
}`;

  return {titre:'Semaine en frise',sous:'Le temps d’abord : la semaine et le mois en cases, les jours sans heures se voient d’un coup d’œil, sans longue liste.',css,rendre,apres};
})();

/* — proposition 3 — */
/* Cockpit · proposition 3 « Trois colonnes » (maquette du 05.12.2026, rien n'est écrit dans la base).
   Barre fine en tête (salutation, date, actions) ; puis trois colonnes de même poids — HEURES, PROJETS, TÂCHES — chacune avec son grand chiffre puis sa liste ;
   les points du bureau (sauvegarde, validations, factures, contrats, registres, commissions, tâches en retard de l'équipe) dans une bande « Bureau »,
   administrateur seulement ; favoris ; carte des projets en bas. Chaque point de « À traiter » est rangé une seule fois. */
SGCKP.variantes[3]={
  titre:'Trois colonnes',
  sous:'Heures, projets et tâches côte à côte : un grand chiffre puis la liste ; le bureau à part pour l’administrateur.',
  css:`
.sgckp-v3{--k3-gap:28px}
.sgckp-v3 .k3-b{background:none;border:0;border-radius:0;padding:0;margin:0;font:inherit;color:inherit;text-align:left;cursor:pointer}
.sgckp-v3 .k3-b:focus-visible{outline:2px solid var(--s-nuit);outline-offset:1px}
/* barre fine en tête */
.sgckp-v3 .k3-bar{display:flex;align-items:center;gap:8px 22px;flex-wrap:wrap;background:var(--s-jaune2);border-top:2px solid var(--s-noir);padding:8px 12px 8px 16px;margin:0 0 28px}
.sgckp-v3 .k3-id{display:flex;align-items:center;gap:14px;min-width:0}
.sgckp-v3 .k3-ini{font-size:22px;font-weight:700;color:var(--s-nuit);line-height:1.1;padding-right:14px;border-right:2px solid var(--s-noir)}
.sgckp-v3 .k3-hi{font-size:17px;font-weight:700;white-space:nowrap}
.sgckp-v3 .k3-date{font-size:12px;color:var(--s-gris);white-space:nowrap}
.sgckp-v3 .k3-bar .acts{display:flex;flex-wrap:wrap;align-items:center;gap:2px 2px;margin:0 0 0 auto}
.sgckp-v3 .k3-bar .acts .nx-btn{height:30px;padding:0 10px;border:0;background:transparent;font-size:12.5px;color:var(--s-noir)}
.sgckp-v3 .k3-bar .acts .nx-btn:hover{background:var(--s-jaune)}
.sgckp-v3 .k3-bar .acts .nx-btn.pri{background:var(--s-nuit);color:#fff}
.sgckp-v3 .k3-bar .acts .nx-btn.pri:hover{background:var(--s-nuit2)}
.sgckp-v3 .k3-bar .acts .nx-btn svg{width:15px;height:15px}
.sgckp-v3 .k3-bar .acts .nx-kbd{margin-left:6px!important}
/* colonnes */
.sgckp-v3 .k3-cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:34px var(--k3-gap);align-items:start}
.sgckp-v3 .k3-col{border-top:2px solid var(--s-noir);min-width:0}
.sgckp-v3 .k3-hd{display:flex;align-items:center;gap:8px;padding:9px 0 0;min-height:30px}
.sgckp-v3 .k3-lb{display:flex;align-items:center;gap:7px;font-size:15px;font-weight:700}
.sgckp-v3 .k3-lb svg{width:17px;height:17px;color:var(--s-nuit)}
.sgckp-v3 .k3-a{margin-left:auto;font-size:12px;font-weight:700;color:var(--s-nuit);border-bottom:1.5px solid var(--s-nuit);white-space:nowrap}
.sgckp-v3 .k3-a:hover{background:var(--s-jaune)}
.sgckp-v3 .k3-big{display:flex;align-items:baseline;gap:7px;margin:14px 0 0;max-width:100%}
.sgckp-v3 .k3-big b{font-size:44px;line-height:1;font-weight:700;letter-spacing:-.01em;white-space:nowrap}
.sgckp-v3 .k3-big small{font-size:14px;color:var(--s-gris);white-space:nowrap}
.sgckp-v3 .k3-big:hover b{color:var(--s-nuit)}
.sgckp-v3 .k3-sub{font-size:12px;color:var(--s-gris);margin-top:7px;font-weight:300;min-height:17px}
.sgckp-v3 .k3-sub b{font-weight:700;color:var(--s-noir)}
.sgckp-v3 .k3-sub .rg{color:var(--s-rouge);font-weight:700}
/* jauges et écarts */
.sgckp-v3 .k3-g{display:block;height:6px;background:var(--s-nuit3);position:relative;margin-top:10px}
.sgckp-v3 .k3-g i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v3 .k3-g u{position:absolute;top:-3px;bottom:-3px;width:2px;margin-left:-1px;background:var(--s-noir)}
.sgckp-v3 .k3-ecart{display:block;font-size:11.5px;color:var(--s-gris);margin-top:6px}
.sgckp-v3 .k3-ecart .neg{color:var(--s-rouge);font-weight:700}
.sgckp-v3 .k3-ecart .pos{color:#5d7a10;font-weight:700}
.sgckp-v3 .k3-ecart .ok{color:#5d7a10;font-weight:700}
/* semaine en sept cases */
.sgckp-v3 .k3-wk{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));margin-top:16px;border-top:1px solid var(--s-noir);border-bottom:1px solid var(--s-filet)}
.sgckp-v3 .k3-d{display:flex;flex-direction:column;gap:2px;padding:6px 5px 7px;border-left:1px solid var(--s-filet);min-width:0}
.sgckp-v3 .k3-d:first-child{border-left:0}
.sgckp-v3 .k3-d .j{font-size:10.5px;font-weight:700;color:var(--s-gris);white-space:nowrap}
.sgckp-v3 .k3-d .h{font-size:12.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v3 .k3-d .bar{display:block;height:3px;background:var(--s-nuit3);margin-top:3px;position:relative}
.sgckp-v3 .k3-d .bar i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v3 .k3-d.off{background:var(--s-fond)}
.sgckp-v3 .k3-d.off .h{font-weight:400;color:var(--s-gris)}
.sgckp-v3 .k3-d.auj{background:var(--s-jaune3)}
.sgckp-v3 .k3-d.auj .j{color:var(--s-nuit)}
.sgckp-v3 .k3-d.manque .h{color:var(--s-rouge)}
.sgckp-v3 .k3-d.manque .bar{background:#f7e1e6}
.sgckp-v3 .k3-d.fut .h{color:var(--s-gris2);font-weight:400}
.sgckp-v3 .k3-d:hover{background:var(--s-jaune3)}
/* mois */
.sgckp-v3 .k3-mo{display:block;width:100%;padding:14px 0 4px}
.sgckp-v3 .k3-mo .r{display:flex;align-items:baseline;gap:8px}
.sgckp-v3 .k3-mo .r b{font-size:13px;font-weight:700}
.sgckp-v3 .k3-mo .r .v{margin-left:auto;font-weight:700;white-space:nowrap}
.sgckp-v3 .k3-mo .r .v small{color:var(--s-gris);font-weight:400;font-size:12px}
.sgckp-v3 .k3-mo:hover .r b{color:var(--s-nuit)}
/* sections d'une colonne */
.sgckp-v3 .k3-sec{margin-top:24px}
.sgckp-v3 .k3-sec>h5{margin:0;padding:0 0 6px;font-size:12px;font-weight:700;display:flex;align-items:center;gap:8px;border-bottom:1px solid var(--s-noir);min-width:0}
.sgckp-v3 .k3-sec>h5 svg{width:14px;height:14px;color:var(--s-nuit);flex:0 0 14px}
.sgckp-v3 .k3-sec>h5 .n{font-weight:700;color:var(--s-gris)}
.sgckp-v3 .k3-sec>h5 .n.rg{color:var(--s-rouge)}
.sgckp-v3 .k3-sec>h5 .n.o{color:#9a5d05}
.sgckp-v3 .k3-sec>h5 .x{margin-left:auto;font-weight:300;color:var(--s-gris);font-size:11.5px;white-space:nowrap}
.sgckp-v3 .k3-row{display:flex;align-items:center;gap:12px;width:100%;padding:8px 4px;border-bottom:1px solid var(--s-filet);min-width:0}
.sgckp-v3 .k3-row:hover{background:var(--s-jaune3)}
.sgckp-v3 .k3-row .num{flex:0 0 58px;font-weight:700;color:var(--s-nuit);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v3 .k3-row .t{display:block;flex:1;min-width:0}
.sgckp-v3 .k3-row .t b{display:block;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v3 .k3-row .t span{display:block;font-size:11.5px;color:var(--s-gris);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}
.sgckp-v3 .k3-row .t span.l2{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.sgckp-v3 .k3-row .t em{font-style:normal;font-weight:700;color:#9a5d05}
.sgckp-v3 .k3-row .m{display:block;flex:0 0 auto;text-align:right;font-size:12.5px;white-space:nowrap}
.sgckp-v3 .k3-row .m small{display:block;font-size:10.5px;color:var(--s-gris);font-weight:300;margin-top:1px}
.sgckp-v3 .k3-row .m.rg{color:var(--s-rouge);font-weight:700}
.sgckp-v3 .k3-row .m.z{color:var(--s-gris2)}
.sgckp-v3 .k3-row.st-r{border-left:3px solid var(--s-rouge);padding-left:8px}
.sgckp-v3 .k3-row.st-o{border-left:3px solid var(--s-orange);padding-left:8px}
.sgckp-v3 .k3-tag{display:inline-block;font-size:10.5px;font-weight:700;padding:1px 5px;margin-right:6px;vertical-align:1px}
.sgckp-v3 .k3-tag.urg{background:#f7e1e6;color:var(--s-rouge)}
.sgckp-v3 .k3-more{display:block;width:100%;padding:8px 4px;font-size:12px;font-weight:700;color:var(--s-nuit)}
.sgckp-v3 .k3-more:hover{background:var(--s-jaune3)}
.sgckp-v3 .k3-vide{padding:14px 4px 6px;color:var(--s-gris);font-size:12.5px;font-weight:300}
.sgckp-v3 .k3-pied{margin-top:16px;display:flex;gap:18px}
.sgckp-v3 .k3-pied .k3-a{margin-left:0}
/* étiquettes (jours à compléter, autres projets) */
.sgckp-v3 .k3-chips{display:flex;flex-wrap:wrap;align-items:center;gap:6px;padding:9px 0 3px}
.sgckp-v3 .k3-chips .w{flex:0 0 auto;min-width:62px;font-size:10.5px;font-weight:700;color:var(--s-gris);white-space:nowrap}
.sgckp-v3 .k3-chip{display:inline-flex;align-items:center;height:26px;padding:0 8px;border:1px solid var(--s-gris3);font-size:12px;font-weight:700;white-space:nowrap}
.sgckp-v3 .k3-chip:hover{background:var(--s-jaune);border-color:var(--s-noir)}
.sgckp-v3 .k3-chip.rg{border-color:var(--s-rouge);color:var(--s-rouge)}
.sgckp-v3 .k3-chip.rg:hover{background:var(--s-jaune);color:var(--s-noir)}
.sgckp-v3 .k3-chip.al{border-bottom:3px solid var(--s-orange)}
.sgckp-v3 .k3-x{display:none}
.sgckp-v3 .k3-open .k3-chip.k3-x{display:inline-flex}
.sgckp-v3 .k3-plus{font-size:12px;font-weight:700;color:var(--s-nuit);border-bottom:1.5px solid var(--s-nuit);margin-left:4px}
.sgckp-v3 .k3-plus:hover{background:var(--s-jaune)}
/* équipe */
.sgckp-v3 .k3-eq .ini{flex:0 0 32px;height:24px;display:grid;place-items:center;background:var(--s-nuit3);color:var(--s-nuit);font-size:11px;font-weight:700}
.sgckp-v3 .k3-mini{display:block;flex:0 0 64px;height:4px;background:var(--s-nuit3);position:relative}
.sgckp-v3 .k3-mini i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
/* bande Bureau (administrateur) */
.sgckp-v3 .k3-bur{margin-top:42px;border-top:2px solid var(--s-noir)}
.sgckp-v3 .k3-bur>header{display:flex;align-items:baseline;gap:12px;padding:9px 0 0}
.sgckp-v3 .k3-bur>header b{font-size:15px;font-weight:700}
.sgckp-v3 .k3-bur>header span{font-size:12px;color:var(--s-gris);font-weight:300}
.sgckp-v3 .k3-bgr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px var(--k3-gap);margin-top:16px;align-items:start}
.sgckp-v3 .k3-grp{border-top:1px solid var(--s-noir);min-width:0}
.sgckp-v3 .k3-gh{display:flex;align-items:center;gap:8px;width:100%;padding:8px 4px 7px 0;border-bottom:1px solid var(--s-filet)}
.sgckp-v3 .k3-gh:hover{background:var(--s-jaune3)}
.sgckp-v3 .k3-gh svg{width:16px;height:16px;color:var(--s-nuit);flex:0 0 16px}
.sgckp-v3 .k3-gh b{flex:1;min-width:0;font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v3 .k3-cnt{display:inline-grid;place-items:center;min-width:22px;height:20px;padding:0 6px;font-size:11px;font-weight:700;background:var(--s-fond);color:var(--s-noir)}
.sgckp-v3 .k3-cnt.r{background:#f7e1e6;color:var(--s-rouge)}
.sgckp-v3 .k3-cnt.o{background:#fbeedb;color:#9a5d05}
.sgckp-v3 .k3-suite{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:30px var(--k3-gap);margin-top:42px;align-items:start}
.sgckp-v3 .k3-carte{margin-top:42px}
.sgckp-v3 .k3-carte>.nx-card{margin:0}
.sgckp-v3 .k3-suite>*{grid-column:auto;min-width:0;margin:0}
/* une colonne de moins sous 1100 px, une seule sous 720 px */
@container (max-width:1100px){
  .sgckp-v3 .k3-cols{grid-template-columns:repeat(2,minmax(0,1fr))}
  .sgckp-v3 .k3-cols>.k3-t{grid-column:1/-1}
  .sgckp-v3 .k3-bgr,.sgckp-v3 .k3-suite{grid-template-columns:repeat(2,minmax(0,1fr))}
  .sgckp-v3 .k3-big b{font-size:38px}
}
@container (max-width:720px){
  .sgckp-v3 .k3-cols,.sgckp-v3 .k3-bgr,.sgckp-v3 .k3-suite{grid-template-columns:minmax(0,1fr)}
  .sgckp-v3 .k3-bar .acts{margin-left:0}
}
`,
  rendre(D,O){
    const E=O.E, T=s=>E(s==null?'':String(s)), I=n=>{ try{ return O.svg(n)||''; }catch(_){ return ''; } }, H=x=>O.H(+x||0);
    const at=Array.isArray(D.aTraiter)?D.aTraiter.filter(g=>g&&g.k):[], grp=k=>at.find(g=>g.k===k);
    const adm=!!D.admin, has=s=>Array.isArray(D.slots)&&D.slots.indexOf(s)>=0;
    const N=5;
    /* « il y a 5 sem. » : O.rel reçoit une date ; si la date est ancienne, il rend la date elle-même */
    const rel=s=>{ if(!s) return ''; try{ const r=O.rel(new Date(String(s).slice(0,10)+'T00:00')); return r||O.dfr(s); }catch(_){ return O.dfr(s); } };
    const estDate=r=>/^\d/.test(r);
    const sig=x=>(x<0?'−':'+')+H(Math.abs(x));
    const semIso=s=>{ const d=new Date(String(s).slice(0,10)+'T00:00'), t=new Date(Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())), dn=t.getUTCDay()||7;
      t.setUTCDate(t.getUTCDate()+4-dn); const y0=new Date(Date.UTC(t.getUTCFullYear(),0,1)); return Math.ceil(((t-y0)/864e5+1)/7); };
    /* lien d'un élément de « À traiter » : projet, sinon écran de l'élément, sinon écran du groupe */
    const att=(x,g)=>{ x=x||{}; if(x.ref) return ' data-ref="'+E(x.ref)+'"'; const go=x.go||(g&&g.go); return go?' data-go="'+E(go)+'"'+(x.arg?' data-arg="'+E(x.arg)+'"':''):''; };
    const plus=(n,go,arg)=>n>0?'<button type="button" class="k3-b k3-more"'+(go?' data-go="'+E(go)+'"'+(arg?' data-arg="'+E(arg)+'"':''):'')+'>… et '+n+' '+(n>1?'autres':'autre')+'</button>':'';
    const bulle=(a,b)=>E(String(a||'')+(b?'\n'+b:''));

    /* ── HEURES ── */
    const S=(D.temps&&D.temps.semaine)||{h:0,prevu:0,jours:[]}, M=(D.temps&&D.temps.mois)||{h:0,prevu:0,jours:[],lib:D.moisLib};
    const ecart=L=>{ const P=(L||[]).filter(j=>j.passe), pv=P.reduce((s,j)=>s+(+j.prevu||0),0), hv=P.reduce((s,j)=>s+(+j.h||0),0), e=hv-pv;
      if(!pv) return {pv:0,html:'Rien de prévu jusqu’à hier'};
      return {pv,html:Math.abs(e)<0.25?'<span class="ok">À jour</span> jusqu’à hier':'Écart jusqu’à hier <span class="'+(e<0?'neg':'pos')+'">'+sig(e)+' h</span>'}; };
    const jauge=(h,pv,pAce,t)=>{ const w=pv?Math.min(100,(+h||0)/pv*100):0, m=pv?pAce/pv*100:0;
      return '<span class="k3-g" title="'+E(t)+'"><i style="width:'+w.toFixed(1)+'%"></i>'+(pAce>0&&m<99.5?'<u style="left:'+m.toFixed(1)+'%"></u>':'')+'</span>'; };
    const eS=ecart(S.jours), eM=ecart(M.jours);
    const jours=Array.isArray(S.jours)?S.jours:[], maxJ=Math.max(1,...jours.map(j=>Math.max(+j.h||0,+j.prevu||0)));
    const jour=j=>{ const h=+j.h||0, c=['k3-b','k3-d']; let v='';
      if(h>0) v=H(h); else if(j.ferie) v='férié'; else if(j.ouvre&&j.passe){ c.push('manque'); v='—'; }
      if(!j.ouvre) c.push('off'); if(j.auj) c.push('auj'); if(j.futur) c.push('fut');
      const tt=O.jour(j.iso)+' · '+(h?H(h)+' h saisies':(j.ferie?'jour férié':'aucune heure'))+(+j.prevu?' · '+H(j.prevu)+' h prévues':'');
      return '<button type="button" class="'+c.join(' ')+'" data-go="h-saisie" data-arg="jour:'+E(j.iso)+'" title="'+E(tt)+'"><span class="j">'+T(j.lib)+' '+T(j.num)+'</span>'
        +'<span class="h">'+(v||'&nbsp;')+'</span><span class="bar"><i style="width:'+Math.min(100,h/(+j.prevu||maxJ)*100).toFixed(0)+'%"></i></span></button>'; };
    const hm=grp('hm');
    const js=(Array.isArray(D.joursSans)&&D.joursSans.length)?D.joursSans.slice():((hm&&hm.items)||[]).map(x=>String(x.arg||'').replace(/^jour:/,'')).filter(Boolean);
    const parSem=[]; js.forEach(s=>{ const w=semIso(s); let g=parSem.find(x=>x.w===w); if(!g) parSem.push(g={w,L:[]}); g.L.push(s); });
    const secJours='<div class="k3-sec"><h5>Jours à compléter<span class="n'+(js.length?' rg':'')+'">'+js.length+'</span><span class="x">sur les 10 derniers jours ouvrés</span></h5>'
      +(js.length?parSem.map(g=>'<div class="k3-chips"><span class="w">Semaine '+g.w+'</span>'+g.L.map(s=>'<button type="button" class="k3-b k3-chip rg" data-go="h-saisie" data-arg="jour:'+E(s)+'" title="'+E(O.jour(s)+' · ouvrir ce jour dans ma feuille d’heures')+'">'+T(O.jourCourt(s))+'</button>').join('')+'</div>').join('')
        :'<div class="k3-vide">Aucune journée récente sans heures.</div>')+'</div>';
    let secEq='';
    if(D.equipe){ const L=Array.isArray(D.equipeSemaine)?D.equipeSemaine:[], tot=L.reduce((s,x)=>s+(+x.h||0),0), mx=Math.max(1,...L.map(x=>+x.h||0)), NE=6;
      secEq='<div class="k3-sec"><h5>'+(adm?'Équipe cette semaine':'Sur mes projets cette semaine')+(L.length?'<span class="x">'+H(tot)+' h</span>':'')+'</h5>'
        +(L.length?L.slice(0,NE).map(x=>'<button type="button" class="k3-b k3-row k3-eq" data-ref="s:'+E(x.id)+'" title="'+E(x.nom)+'"><span class="ini">'+T(x.ini)+'</span><span class="t"><b>'+T(x.nom)+'</b></span>'
            +'<span class="k3-mini"><i style="width:'+((+x.h||0)/mx*100).toFixed(0)+'%"></i></span><span class="m">'+H(x.h)+' h</span></button>').join('')+plus(L.length-NE,'mg-heures')
          :'<div class="k3-vide">Aucune heure saisie cette semaine'+(adm?'':' sur vos projets')+'.</div>')+'</div>'; }
    const colH='<section class="k3-col k3-h">'
      +'<header class="k3-hd"><span class="k3-lb">'+I('timer')+'Heures</span><button type="button" class="k3-b k3-a" data-go="h-saisie">Ma feuille d’heures</button></header>'
      +'<button type="button" class="k3-b k3-big" data-go="h-saisie" title="Ouvrir ma feuille d’heures"><b>'+H(S.h)+'</b><small>/ '+H(S.prevu)+' h</small></button>'
      +'<div class="k3-sub">Cette semaine · semaine '+T(D.semaineNo)+' · <b>'+O.pct(+S.h||0,+S.prevu||0)+' %</b> du prévu</div>'
      +jauge(S.h,+S.prevu||0,eS.pv,'Trait noir : heures prévues jusqu’à hier')
      +'<span class="k3-ecart">'+eS.html+'</span>'
      +(jours.length?'<div class="k3-wk">'+jours.map(jour).join('')+'</div>':'')
      +'<button type="button" class="k3-b k3-mo" data-go="h-rapport" title="Ouvrir le rapport des heures"><span class="r"><b>'+T(M.lib||D.moisLib)+'</b><span class="v">'+H(M.h)+' <small>/ '+H(M.prevu)+' h</small></span></span>'
        +jauge(M.h,+M.prevu||0,eM.pv,'Trait noir : heures prévues jusqu’à hier')+'<span class="k3-ecart">'+eM.html+'</span></button>'
      +secJours+secEq
      +'<div class="k3-pied"><button type="button" class="k3-b k3-a" data-go="h-rapport">Rapport des heures</button></div>'
      +'</section>';

    /* ── PROJETS ── */
    const P=Array.isArray(D.projets)?D.projets:[], re=grp('re'), reItems=(re&&re.items)||[], reTxt={};
    reItems.forEach(x=>{ if(x.ref) reTxt[String(x.ref)]=x.s||''; });
    const mesIds=new Set(P.map(p=>'p:'+p.id)), actifs=P.filter(p=>(+p.h30||0)>0), h30=P.reduce((s,p)=>s+(+p.h30||0),0);
    let secAl='';
    if(reItems.length){ const tri=reItems.slice().sort((a,b)=>(+mesIds.has(String(b.ref))) - (+mesIds.has(String(a.ref)))), nMes=reItems.filter(x=>mesIds.has(String(x.ref))).length, NA=3;
      secAl='<div class="k3-sec"><h5>'+I('coins')+sgSelonCout('Alertes de rentabilité','Heures du contrat dépassées')+'<span class="n o">'+reItems.length+'</span>'+(nMes?'<span class="x">dont '+nMes+' de mes projets</span>':'')+'</h5>'
        +tri.slice(0,NA).map(x=>'<button type="button" class="k3-b k3-row st-o"'+att(x,re)+' title="'+bulle(x.t,x.s)+'"><span class="t"><b>'+T(x.t)+'</b><span class="l2">'+T(x.s)+'</span></span></button>').join('')
        +plus(reItems.length-NA,re.go||'nx-renta')+'</div>'; }
    const derniere=p=>{ if(!p.derniere) return 'pas encore de saisie'; const r=rel(p.derniere); return 'dernière saisie '+(estDate(r)?'le ':'')+r; };
    const rowP=p=>{ const k='p:'+p.id, al=Object.prototype.hasOwnProperty.call(reTxt,k), h=+p.h30||0;
      const l2=[al?'<em>Alerte</em>':'',p.phase?T(p.phase):'',T(derniere(p))].filter(Boolean).join(' · ');
      const tt=[p.num+' · '+(p.titre||''),p.mo?'Maître de l’ouvrage : '+p.mo:'',+p.h?'Mes heures au total : '+H(p.h)+' h':'',al&&reTxt[k]?'Alerte : '+reTxt[k]:''].filter(Boolean).join('\n');
      return '<button type="button" class="k3-b k3-row'+(al?' st-o':'')+'" data-ref="'+E(k)+'" title="'+E(tt)+'"><span class="num">'+T(p.num)+'</span>'
        +'<span class="t"><b>'+T(p.titre||'(sans titre)')+'</b><span>'+l2+'</span></span><span class="m'+(h?'':' z')+'">'+(h?H(h)+' h':'—')+'<small>30 jours</small></span></button>'; };
    const NR=6, NC=18, rowsP=P.slice(0,NR), restP=P.slice(NR);
    const chipP=(p,i)=>'<button type="button" class="k3-b k3-chip'+(i>=NC?' k3-x':'')+(Object.prototype.hasOwnProperty.call(reTxt,'p:'+p.id)?' al':'')+'" data-ref="p:'+E(p.id)+'" title="'+E(p.num+' · '+(p.titre||'')+(p.mo?' — '+p.mo:''))+'">'+T(p.num)+'</button>';
    const colP='<section class="k3-col k3-p">'
      +'<header class="k3-hd"><span class="k3-lb">'+I('folder')+'Projets</span><button type="button" class="k3-b k3-a" data-go="nx-mesprojets">Mes projets</button></header>'
      +'<button type="button" class="k3-b k3-big" data-go="nx-mesprojets" title="Ouvrir mes projets"><b>'+P.length+'</b><small>en cours</small></button>'
      +'<div class="k3-sub">'+(actifs.length?'<b>'+O.pl(actifs.length,'actif')+'</b> ces 30 jours · '+H(h30)+' h saisies':'aucun projet travaillé ces 30 jours')+'</div>'
      +secAl
      +(P.length?'<div class="k3-sec"><h5>Les plus actifs<span class="x">mes heures, 30 jours</span></h5>'+rowsP.map(rowP).join('')+'</div>'
        +(restP.length?'<div class="k3-sec k3-plusz"><h5>Autres projets en cours<span class="n">'+restP.length+'</span></h5><div class="k3-chips">'+restP.map(chipP).join('')
          +(restP.length>NC?'<button type="button" class="k3-b k3-plus" data-k3plus="+ '+(restP.length-NC)+' autres" data-k3moins="Réduire">+ '+(restP.length-NC)+' autres</button>':'')+'</div></div>':'')
        :'<div class="k3-vide">Aucun projet en cours dans votre équipe.</div>')
      +'</section>';

    /* ── TÂCHES ── (les tâches en retard de « À traiter » ne sont pas répétées : seules celles des autres restent, pour l'administrateur) */
    const TT=Array.isArray(D.taches)?D.taches:[], ret=TT.filter(t=>t.retard), aut=TT.filter(t=>!t.retard), urg=TT.filter(t=>t.urgent).length;
    const cle=(s,r)=>String(s||'(sans objet)')+'|'+(r||''), pool={};
    ret.forEach(t=>{ const k=cle(t.sujet,t.projet&&t.projet.id!=null&&t.projet.id!==''?'p:'+t.projet.id:''); pool[k]=(pool[k]||0)+1; });
    const tr=grp('tr'), trReste=((tr&&tr.items)||[]).filter(x=>{ const k=cle(x.t,x.ref); if(pool[k]>0){ pool[k]--; return false; } return true; });
    const rowT=t=>{ const p=t.projet||{}, lien=p.id!=null&&p.id!==''?' data-ref="p:'+E(p.id)+'"':' data-go="taches-encours"', tag=t.urgent?'<span class="k3-tag urg">Urgent</span>':'';
      let m; if(t.delai){ const r=rel(t.delai), dj=Math.round((Date.parse(String(t.delai).slice(0,10))-Date.parse(String(D.date||'').slice(0,10)))/864e5);
        m='<span class="m'+(t.retard?' rg':'')+'">'+tag+T(O.dfr(t.delai))+'<small>'+(t.retard?(estDate(r)?'échue':'échue '+T(r)):isNaN(dj)?'échéance':dj<=0?'aujourd’hui':dj===1?'demain':'dans '+dj+' j')+'</small></span>'; }
      else m='<span class="m">'+tag+'<small>sans délai</small></span>';
      return '<button type="button" class="k3-b k3-row'+(t.retard?' st-r':'')+'"'+lien+' title="'+bulle(t.sujet,p.num?p.num+' · '+(p.titre||''):'')+'"><span class="t"><b>'+T(t.sujet)+'</b><span>'+(p.num?T(p.num+' · '+(p.titre||'')):'sans projet')+'</span></span>'+m+'</button>'; };
    const secT=(titre,L,cls)=>L.length?'<div class="k3-sec"><h5>'+titre+'<span class="n'+(cls?' '+cls:'')+'">'+L.length+'</span></h5>'+L.slice(0,N).map(rowT).join('')+plus(L.length-N,'taches-encours')+'</div>':'';
    const grpSec=(g,st)=>{ const L=g.items||[]; if(!L.length) return ''; return '<div class="k3-sec"><h5>'+T(g.t)+'<span class="n'+(st==='r'?' rg':st==='o'?' o':'')+'">'+L.length+'</span></h5>'
      +L.slice(0,N).map(x=>'<button type="button" class="k3-b k3-row'+(st?' st-'+st:'')+'"'+att(x,g)+' title="'+bulle(x.t,x.s)+'"><span class="t"><b>'+T(x.t)+'</b>'+(x.s?'<span class="l2">'+T(x.s)+'</span>':'')+'</span></button>').join('')
      +plus(L.length-N,g.go)+'</div>'; };
    /* points rangés hors des colonnes : bande « Bureau » pour l'administrateur, sinon à la fin de la colonne des tâches */
    const COL={hm:1,tr:1,vr:1,vp:1,re:1}, ORD=['sv','va','fe','cs','ap','tr+','rg'];
    const autres=at.filter(g=>!COL[g.k]&&(g.items||[]).length);
    if(trReste.length) autres.push({k:'tr+',t:adm?'Tâches en retard de l’équipe':'Autres tâches en retard',ico:'task',go:(tr&&tr.go)||'taches-encours',items:trReste});
    const ordre=k=>{ const i=ORD.indexOf(k); return i<0?50:i; }; autres.sort((a,b)=>ordre(a.k)-ordre(b.k));
    const niv=g=>(g.k==='sv'&&/échec/i.test(g.t||''))||g.k==='fe'?'r':(/^(va|cs|ap)$/.test(g.k)?'o':'');
    const vr=grp('vr'), vp=grp('vp'), nVr=vr&&vr.items?vr.items.length:0;
    const subT=[ret.length?'<span class="rg">'+ret.length+' en retard</span>':'', urg?O.pl(urg,'urgente'):'', nVr?'<span class="rg">'+(nVr>1?nVr+' refus':'1 refus')+' de l’administrateur</span>':''].filter(Boolean).join(' · ');
    const colT='<section class="k3-col k3-t">'
      +'<header class="k3-hd"><span class="k3-lb">'+I('task')+'Tâches</span><button type="button" class="k3-b k3-a" data-go="taches-encours">Toutes mes tâches</button></header>'
      +'<button type="button" class="k3-b k3-big" data-go="taches-encours" title="Ouvrir mes tâches"><b>'+TT.length+'</b><small>à exécuter</small></button>'
      +'<div class="k3-sub">'+(subT||(TT.length?'aucune en retard':'rien en attente'))+'</div>'
      +secT('En retard',ret,'rg')+secT(ret.length?'Autres tâches':'À exécuter',aut,'')
      +(TT.length?'':'<div class="k3-vide">Aucune tâche ne vous est attribuée.</div>')
      +(vr?grpSec(vr,'r'):'')+(vp?grpSec(vp,''):'')
      +(adm?'':autres.map(g=>grpSec(g,niv(g))).join(''))
      +'</section>';

    /* ── BUREAU (administrateur) ── */
    let bur='';
    if(adm){ const grpBur=g=>{ const L=g.items||[], nv=niv(g), N3=3;
        return '<div class="k3-grp"><button type="button" class="k3-b k3-gh"'+(g.go?' data-go="'+E(g.go)+'"':'')+' title="'+E(g.t)+'">'+I(g.ico||'info')+'<b>'+T(g.t)+'</b><span class="k3-cnt'+(nv?' '+nv:'')+'">'+L.length+'</span></button>'
          +L.slice(0,N3).map(x=>'<button type="button" class="k3-b k3-row"'+att(x,g)+' title="'+bulle(x.t,x.s)+'"><span class="t"><b>'+T(x.t)+'</b>'+(x.s?'<span>'+T(x.s)+'</span>':'')+'</span></button>').join('')
          +plus(L.length-N3,g.go)+'</div>'; };
      bur='<section class="k3-bur"><header><b>Bureau</b><span>'+(autres.length?O.pl(autres.length,'point')+' à traiter pour l’ensemble du bureau':'rien à signaler pour l’ensemble du bureau')+'</span></header>'
        +(autres.length?'<div class="k3-bgr">'+autres.map(grpBur).join('')+'</div>':'<div class="k3-vide">Sauvegarde, validations, factures, contrats et registres sont à jour.</div>')
        +'</section>'; }

    /* ── barre fine en tête ── */
    const ini=D.moi&&D.moi.ini?'<span class="k3-ini">'+T(D.moi.ini)+'</span>':'';
    const actions=has('actions')?'<div data-slot="actions"></div>'
      :'<div class="acts"><button class="nx-btn pri" data-fn="temps">'+I('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+I('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+I('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+I('search')+'Rechercher</button></div>';
    const bar='<div class="k3-bar"><div class="k3-id">'+ini+'<span class="k3-hi">'+T(D.bonjour||'Bonjour')+(D.moi&&D.moi.prenom?' '+T(D.moi.prenom):'')+'</span>'
      +'<span class="k3-date">'+T(D.dateLib)+(D.semaineNo?' · semaine '+T(D.semaineNo):'')+'</span></div>'+actions+'</div>';

    /* blocs vivants de l'app sous les colonnes : factures à suivre et 12 semaines (administrateur), favoris */
    const suite=(adm?['factures','semaines12']:[]).concat(['favoris']).filter(has);
    return bar
      +'<div class="k3-cols">'+colH+colP+colT+'</div>'
      +bur
      +(suite.length?'<div class="k3-suite">'+suite.map(s=>'<div data-slot="'+s+'"></div>').join('')+'</div>':'')
      +(has('carte')?'<div class="k3-carte"><div data-slot="carte"></div></div>':'');
  },
  /* « + n autres » des projets : déplie la liste sur place (rien n'est écrit) */
  apres(box,D,O){
    /* repli : sans la rangée d’actions de l’app, une barre minimale ; emplacements restés vides retirés */
    const br=box.querySelector('.k3-bar'); if(br&&!br.querySelector('.acts')){ const S=n=>(O&&O.svg&&O.svg(n))||'';
      br.insertAdjacentHTML('beforeend','<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'); }
    box.querySelectorAll('.k3-suite,.k3-carte').forEach(w=>{ if(!w.children.length) w.remove(); });
    box.querySelectorAll('[data-k3plus]').forEach(b=>b.addEventListener('click',e=>{ e.stopPropagation(); const z=b.closest('.k3-plusz'); if(!z) return;
      const o=z.classList.toggle('k3-open'); b.textContent=o?b.dataset.k3moins:b.dataset.k3plus; }));
  }
};

/* — proposition 4 — */
/* Cockpit · proposition 4 « Fil des priorités » (maquette du 05.12.2026, Paulo : « peux-tu me faire des propositions d'organisation de la page et
   améliorer la lecture des éléments, fais-moi 5 propositions »). Une colonne de lecture centrale, comme un journal : bandeau compact (salutation, date,
   quatre petits chiffres), actions en barre de texte, puis des sections rangées par urgence — En retard, Cette semaine, À suivre —, Mes projets en liste
   courte, l'équipe et le bureau selon le profil, la carte des projets tout en bas. Chaque élément n'apparaît qu'une fois (les tâches en retard de
   « À traiter » ne sont pas répétées). Au-delà de 1180 px de zone, un sommaire collé à gauche mène à chaque section. Rien n'est écrit dans la base. */
SGCKP.variantes[4]={
  titre:'Fil des priorités',
  sous:'Une seule colonne à lire de haut en bas, rangée par urgence : en retard, cette semaine, à suivre, puis mes projets.',
  css:`
.sgckp-v4{color:var(--s-noir)}
.sgckp-v4 .fil{display:grid;grid-template-columns:minmax(0,880px);justify-content:center;gap:0 44px;align-items:start}
.sgckp-v4 .som{display:none}
@container (min-width:1180px){.sgckp-v4 .fil{grid-template-columns:168px minmax(0,880px)}.sgckp-v4 .som{display:block;position:sticky;top:0}}
.sgckp-v4 .som .st{font-size:11px;font-weight:700;color:var(--s-gris);padding:0 0 8px;border-bottom:2px solid var(--s-noir)}
.sgckp-v4 .som a{display:flex;align-items:center;gap:9px;padding:8px 2px;border-bottom:1px solid var(--s-filet);font-size:12.5px;font-weight:700;color:var(--s-noir);cursor:pointer;text-decoration:none}
.sgckp-v4 .som a:hover{background:var(--s-jaune3)}
.sgckp-v4 .som a em{margin-left:auto;font-style:normal;font-weight:400;color:var(--s-gris)}
.sgckp-v4 i.p{display:inline-block;width:10px;height:10px;flex:0 0 10px;background:var(--s-nuit);box-sizing:border-box}
.sgckp-v4 i.p.r{background:var(--s-rouge)}
.sgckp-v4 i.p.o{background:var(--s-orange)}
.sgckp-v4 i.p.v{background:var(--s-vert)}
.sgckp-v4 i.p.g{background:#fff;border:1.5px solid var(--s-gris2)}
.sgckp-v4 i.p.x{background:transparent}
.sgckp-v4 .tete{display:flex;flex-wrap:wrap;align-items:center;gap:12px 22px;background:var(--s-jaune2);border-top:2px solid var(--s-noir);padding:14px 20px}
.sgckp-v4 .tete .id{display:flex;align-items:stretch;gap:14px;flex:1 1 290px;min-width:0}
.sgckp-v4 .tete .ini{display:flex;align-items:center;font-size:28px;font-weight:700;color:var(--s-nuit);padding-right:14px;border-right:2px solid var(--s-noir);line-height:1;letter-spacing:.01em}
.sgckp-v4 .tete .nm{min-width:0}
.sgckp-v4 .tete .lb{font-size:11px;font-weight:700;color:var(--s-gris)}
.sgckp-v4 .tete h2{margin:1px 0 0;font-size:24px;line-height:1.1;font-weight:700}
.sgckp-v4 .tete .mt{font-size:12px;color:var(--s-gris);margin-top:4px}
.sgckp-v4 .tete .et{display:flex;flex-wrap:wrap;gap:2px 14px;margin-top:6px;font-size:12px}
.sgckp-v4 .tete .et a{display:inline-flex;align-items:center;gap:6px;font-weight:700;color:var(--s-noir);cursor:pointer;text-decoration:none;border-bottom:1.5px solid transparent}
.sgckp-v4 .tete .et a:hover{border-bottom-color:var(--s-noir)}
.sgckp-v4 .tete .et i.p{width:8px;height:8px;flex-basis:8px}
.sgckp-v4 .tete .et span{color:var(--s-gris);font-weight:300}
.sgckp-v4 .figs{display:flex;flex:0 1 auto;min-width:0}
.sgckp-v4 .f{min-width:100px;padding:2px 14px;border-left:1px solid var(--s-gris3);cursor:pointer}
.sgckp-v4 .f:hover .v{color:var(--s-nuit)}
.sgckp-v4 .f .fl{display:block;font-size:11px;font-weight:700;color:var(--s-gris);white-space:nowrap}
.sgckp-v4 .f .v{display:block;font-size:18px;font-weight:700;margin-top:4px;white-space:nowrap;line-height:1.1}
.sgckp-v4 .f .v small{font-size:11px;font-weight:400;color:var(--s-gris);margin-left:3px}
.sgckp-v4 .f .ja{display:block;height:3px;background:#fff;margin-top:6px;position:relative}
.sgckp-v4 .f .ja i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v4 .f .sb{display:block;font-size:11px;color:var(--s-gris);margin-top:5px;white-space:nowrap}
.sgckp-v4 .f .sb.r{color:var(--s-rouge);font-weight:700}
.sgckp-v4 .act{border-bottom:1px solid var(--s-filet);padding:6px 0;margin:0 0 28px}
.sgckp-v4 .act .acts{display:flex;flex-wrap:wrap;align-items:center;gap:2px;margin:0}
.sgckp-v4 .act .nx-btn{height:32px;padding:0 10px;border:0;background:transparent;font-size:12.5px;font-weight:700;color:var(--s-noir);gap:7px}
.sgckp-v4 .act .nx-btn:hover{background:var(--s-jaune3)}
.sgckp-v4 .act .nx-btn.pri{background:var(--s-nuit);color:#fff;margin-right:6px}
.sgckp-v4 .act .nx-btn.pri:hover{background:var(--s-nuit2)}
.sgckp-v4 .act .nx-btn[data-fn="pal"]{margin-left:auto}
.sgckp-v4 .act .nx-btn .nx-kbd{margin-left:6px!important}
.sgckp-v4 .sec{border-top:2px solid var(--s-noir);margin:0 0 30px}
.sgckp-v4 .sec>h3{margin:0;padding:9px 0;font-size:15px;font-weight:700;display:flex;align-items:baseline;gap:10px;border-bottom:1px solid var(--s-filet)}
.sgckp-v4 .sec>h3 em{font-style:normal;font-size:12px;font-weight:300;color:var(--s-gris)}
.sgckp-v4 .sec>h3 .lk{margin-left:auto}
.sgckp-v4 .lk{font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;border-bottom:1.5px solid var(--s-nuit);white-space:nowrap}
.sgckp-v4 .lk:hover{background:var(--s-jaune)}
.sgckp-v4 .bt{display:flex;align-items:baseline;gap:8px;padding:14px 0 6px;font-size:11.5px;font-weight:700;color:var(--s-gris)}
.sgckp-v4 .bt em{font-style:normal;font-weight:400}
.sgckp-v4 .bt .lk{margin-left:auto}
.sgckp-v4 .bt .cap{margin-left:auto;width:96px;text-align:right;margin-right:100px;font-weight:400}
.sgckp-v4 .bt .lk+.cap{margin-left:24px}
.sgckp-v4 .l{display:grid;grid-template-columns:10px minmax(0,1fr) 96px 86px;gap:0 14px;align-items:start;padding:10px 4px 10px 2px;border-bottom:1px solid var(--s-filet);cursor:pointer}
.sgckp-v4 .l:hover{background:var(--s-jaune3)}
.sgckp-v4 .l>i.p{margin-top:4px}
.sgckp-v4 .l .h{display:flex;align-items:baseline;gap:9px;min-width:0}
.sgckp-v4 .l .h b{font-size:13.5px;font-weight:700;line-height:1.3;min-width:0;overflow-wrap:anywhere}
.sgckp-v4 .l .num{flex:0 0 auto;min-width:58px;font-size:13.5px;font-weight:700;color:var(--s-nuit)}
.sgckp-v4 .l .tg{flex:0 0 auto;align-self:center;font-size:10.5px;font-weight:700;color:var(--s-rouge);border:1px solid var(--s-rouge);padding:0 5px;line-height:15px}
.sgckp-v4 .l .s{font-size:12px;color:var(--s-gris);font-weight:300;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v4 .l .s.long{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}
.sgckp-v4 .l .h:has(.num)+.s{padding-left:67px}
.sgckp-v4 .l .q{font-size:12.5px;text-align:right;white-space:nowrap;padding-top:1px}
.sgckp-v4 .l .q.r{color:var(--s-rouge);font-weight:700}
.sgckp-v4 .l .q.m{color:var(--s-gris)}
.sgckp-v4 .l .q.b{font-weight:700}
.sgckp-v4 .l .a{display:flex;align-items:center;justify-content:flex-end;gap:3px;font-size:12px;font-weight:700;color:var(--s-nuit);white-space:nowrap;padding-top:1px}
.sgckp-v4 .l .a svg{width:12px;height:12px;flex:0 0 12px}
.sgckp-v4 .l:hover .a{text-decoration:underline}
.sgckp-v4 .bl .l.cache{display:none}
.sgckp-v4 .bl.ouvert .l.cache{display:grid}
.sgckp-v4 .plus{display:flex;align-items:baseline;gap:18px;padding:9px 0 2px 26px;font-size:12px}
.sgckp-v4 .plus button{border:0;background:none;padding:0;font:inherit;font-weight:700;color:var(--s-noir);cursor:pointer;border-bottom:1.5px solid var(--s-noir)}
.sgckp-v4 .plus button:hover{background:var(--s-jaune)}
.sgckp-v4 .js{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
.sgckp-v4 .js span{font-size:11.5px;font-weight:700;padding:3px 7px;border:1px solid var(--s-gris3);background:#fff;cursor:pointer;white-space:nowrap}
.sgckp-v4 .js span:hover{background:var(--s-jaune);border-color:var(--s-noir)}
.sgckp-v4 .vide{display:flex;align-items:center;gap:12px;padding:14px 2px;font-size:12.5px;color:var(--s-gris);font-weight:300}
.sgckp-v4 .vide .lk{margin-left:auto}
.sgckp-v4 .eq{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px}
.sgckp-v4 .pe{display:grid;grid-template-columns:30px minmax(0,1fr) 70px 64px;gap:0 10px;align-items:center;padding:8px 2px;border-bottom:1px solid var(--s-filet);cursor:pointer}
.sgckp-v4 .pe:hover{background:var(--s-jaune3)}
.sgckp-v4 .pe .in{width:30px;height:30px;display:grid;place-items:center;background:var(--s-nuit3);color:var(--s-nuit);font-size:11px;font-weight:700}
.sgckp-v4 .pe b{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v4 .pe .br{height:5px;background:var(--s-nuit3);position:relative}
.sgckp-v4 .pe .br i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v4 .pe .hh{text-align:right;font-size:12.5px}
.sgckp-v4 .fv{display:flex;flex-wrap:wrap;gap:6px;padding:12px 0 4px}
.sgckp-v4 .fv a{display:inline-flex;align-items:center;gap:7px;padding:5px 10px;border:1px solid var(--s-gris3);cursor:pointer;font-size:12.5px;font-weight:700;color:var(--s-noir);text-decoration:none;max-width:100%}
.sgckp-v4 .fv a:hover{background:var(--s-jaune3);border-color:var(--s-noir)}
.sgckp-v4 .fv a svg{width:14px;height:14px;flex:0 0 14px;color:var(--s-nuit)}
.sgckp-v4 .fv a em{font-style:normal;color:var(--s-gris);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v4 .bur{display:grid;grid-template-columns:minmax(0,1fr);gap:30px;margin:0 0 30px}
.sgckp-v4 .bur>*{margin:0;grid-column:auto;min-width:0}
.sgckp-v4 .bas{margin-top:8px}
@container (max-width:760px){.sgckp-v4 .eq{grid-template-columns:minmax(0,1fr)}.sgckp-v4 .l{grid-template-columns:10px minmax(0,1fr) 86px}.sgckp-v4 .l .a{display:none}.sgckp-v4 .bt .cap{margin-right:0}}
`,
  rendre(D,O){
    const E=s=>O.E(s==null?'':String(s)), sv=n=>{ try{ return O.svg(n)||''; }catch(_){ return ''; } };
    const lc=s=>s?s.charAt(0).toLowerCase()+s.slice(1):'';
    const G=D.aTraiter||[], gk=k=>G.find(g=>g.k===k), slots=D.slots||[], aSlot=n=>slots.indexOf(n)>=0;
    const td=String(D.date||'').slice(0,10), JMS=86400000;
    const ecart=s=>Math.round((new Date(String(s).slice(0,10)+'T00:00')-new Date(td+'T00:00'))/JMS);
    const dans=n=>n<=0?'aujourd’hui':n===1?'demain':'dans '+n+' jours';
    const depuis=n=>n<14?O.pl(n,'jour'):O.pl(Math.round(n/7),'semaine');

    /* ── une ligne : pastille d'état, titre fort, précision en gris, repère à droite, action en texte ── */
    const cible=L=>L.ref?' data-ref="'+E(L.ref)+'"':L.fn?' data-fn="'+E(L.fn)+'"':L.go?' data-go="'+E(L.go)+'"'+(L.arg?' data-arg="'+E(L.arg)+'"':''):'';
    const ligne=L=>'<div class="l'+(L.cache?' cache':'')+'"'+cible(L)+'><i class="p '+(L.etat||'n')+'"></i>'
      +'<div class="c"><div class="h">'+(L.num?'<span class="num">'+E(L.num)+'</span>':'')+'<b>'+E(L.t)+'</b>'+(L.tag?'<span class="tg">'+E(L.tag)+'</span>':'')+'</div>'
      +(L.s?'<div class="s'+(L.long?' long':'')+'" title="'+E(L.s)+'">'+E(L.s)+'</div>':'')+(L.html||'')+'</div>'
      +'<span class="q'+(L.qc?' '+L.qc:'')+'">'+E(L.q||'')+'</span>'
      +'<span class="a">'+E(L.a||'Ouvrir')+sv('next')+'</span></div>';
    /* ── un bloc = un groupe de lignes sous un petit titre ; au-delà de « max », « … et n autres » se déplie sur place ── */
    const bloc=B=>{ const L=B.lignes, max=B.max||4, cach=L.length>max+1?L.length-max:0;
      return '<div class="bl">'+(B.t?'<div class="bt"><span>'+E(B.t)+'</span><em>'+(B.n!=null?B.n:L.length)+'</em>'+(B.go&&B.lienEnTete!==false&&!cach?'<span class="lk" data-go="'+E(B.go)+'"'+(B.arg?' data-arg="'+E(B.arg)+'"':'')+'>'+E(B.lien||'Ouvrir la liste')+'</span>':'')+(B.col?'<span class="cap">'+E(B.col)+'</span>':'')+'</div>':'')
        +L.map((x,i)=>ligne(Object.assign({},x,{cache:cach&&i>=max}))).join('')
        +(cach?'<div class="plus"><button type="button" data-ckp4-plus data-lib="… et '+cach+' autres">… et '+cach+' autres</button>'+(B.go?'<span class="lk" data-go="'+E(B.go)+'"'+(B.arg?' data-arg="'+E(B.arg)+'"':'')+'>'+E(B.lienPlus||B.lien||'Ouvrir la liste')+'</span>':'')+'</div>':'')+'</div>'; };
    const compte=Bs=>Bs.reduce((s,b)=>s+(b.n!=null?b.n:b.lignes.length),0);   /* « Heures à compléter » compte ses jours, pas sa ligne */
    const section=o=>{ const n=compte(o.blocs);
      return '<section class="sec" data-sec="'+o.k+'"><h3>'+E(o.titre)+'<em>'+(n?E(o.em||O.pl(n,'élément')):'')+'</em>'+(o.lien?'<span class="lk" data-go="'+E(o.lien[0])+'">'+E(o.lien[1])+'</span>':'')+'</h3>'
        +(n?o.blocs.filter(b=>b.lignes.length).map(bloc).join(''):'<div class="vide"><i class="p '+(o.videEtat||'v')+'"></i><span>'+E(o.vide)+'</span></div>')+'</section>'; };

    /* ── lignes des tâches (chacune n'apparaît qu'une fois : en retard, cette semaine ou à suivre) ── */
    const tLigne=(t,mode)=>{ const p=t.projet||{}, pr=[p.num,p.titre].filter(Boolean).join(' · '), L={t:t.sujet,tag:t.urgent?'Urgent':'',a:'Ouvrir'};
      if(p.id) L.ref='p:'+p.id; else L.go='taches-encours';
      if(mode==='retard'){ const n=-ecart(t.delai); Object.assign(L,{etat:'r',s:[pr,'échue depuis '+depuis(Math.max(1,n))].filter(Boolean).join(' · '),q:O.dfr(t.delai),qc:'r'}); }
      else if(mode==='semaine'){ const n=t.delai?ecart(t.delai):null; Object.assign(L,{etat:t.urgent?'o':'n',s:[pr,t.delai?'échéance '+lc(O.jour(t.delai)):'sans échéance'].filter(Boolean).join(' · '),q:t.delai?dans(n):'—',qc:t.delai?'b':'m'}); }
      else Object.assign(L,{etat:'n',s:pr||'sans projet',q:t.delai?O.dfr(t.delai):'sans échéance',qc:t.delai?'':'m'});
      return L; };
    const taches=(D.taches||[]).slice(), parDelai=(a,b)=>String(a.delai||'9999').localeCompare(String(b.delai||'9999'));
    const tRet=taches.filter(t=>t.retard).sort((a,b)=>(+b.urgent-+a.urgent)||parDelai(a,b));
    const t7=taches.filter(t=>!t.retard&&t.delai&&ecart(t.delai)<=7).sort(parDelai);
    const tUrg=taches.filter(t=>!t.retard&&t.urgent&&!(t.delai&&ecart(t.delai)<=7)).sort(parDelai);
    const tAutres=taches.filter(t=>!t.retard&&!t.urgent&&!(t.delai&&ecart(t.delai)<=7)).sort(parDelai);

    /* ── groupes « À traiter » : chacun rangé dans la section de son urgence ; « hm » (jours) et « tr » (tâches) traités à part ── */
    const CFG={vr:['retard','r','Corriger'],fe:['retard','r','Ouvrir'],va:['semaine','o','Valider'],vp:['semaine','n','Suivre'],
      re:['suivre','o','Ouvrir'],cs:['suivre','o','Ouvrir'],rg:['suivre','n','Ouvrir'],ap:['suivre','n','Ouvrir']};
    const cfg=g=>g.k==='sv'?(/échec/i.test(g.t||'')?['retard','r','Ouvrir']:['suivre','o','Ouvrir']):CFG[g.k]||['suivre','n','Ouvrir'];
    const gLigne=(g,x,etat,a)=>{ let num='',t=x.t||''; if(g.k==='re'){ const m=/^(\S+) · (.+)$/.exec(t); if(m){ num=m[1]; t=m[2]; } }
      const L={etat,num,t,s:x.s||'',long:g.k==='vr'||g.k==='re',a};
      if(x.go){ L.go=x.go; L.arg=x.arg||''; } else if(x.ref) L.ref=x.ref; else L.go=g.go;
      return L; };
    const gBloc=(g,max)=>{ const c=cfg(g), it=g.items||[]; return {k:g.k,t:g.t,go:g.go,lienEnTete:it.length>1,lien:'Tout voir',lignes:it.map(x=>gLigne(g,x,c[1],c[2])),max}; };
    const R=[], S=[], A=[], Rg=[], Sg=[], Ag=[];
    G.forEach(g=>{ if(g.k==='hm'||g.k==='tr'||g.k==='vr'||!(g.items||[]).length) return; const c=cfg(g), b=gBloc(g,c[0]==='retard'?5:4);
      (c[0]==='retard'?Rg:c[0]==='semaine'?Sg:Ag).push(b); });
    /* En retard : refus, mes tâches, sauvegarde en échec, factures échues, puis les tâches en retard d'autres personnes (« tr » sans mes tâches) */
    const vr=gk('vr'); if(vr&&(vr.items||[]).length) R.push(gBloc(vr,5));
    if(tRet.length) R.push({t:'Mes tâches en retard',go:'taches-encours',lien:'Mes tâches',lignes:tRet.map(t=>tLigne(t,'retard')),max:5});
    R.push(...Rg);
    const tr=gk('tr'); if(tr){ const cle=(s,n)=>String(s||'').trim()+'|'+String(n||'').trim(), mes=new Set(taches.map(t=>cle(t.sujet,t.projet&&t.projet.num)));
      const autres=(tr.items||[]).filter(x=>{ const m=/^(.*?) · échéance/.exec(x.s||''); return !mes.has(cle(x.t,m?m[1]:'')); });
      if(autres.length) R.push({t:'Tâches en retard de l’équipe',go:tr.go,lien:'Tâches',lienEnTete:autres.length>1,lignes:autres.map(x=>gLigne(tr,x,'r','Ouvrir')),max:4}); }
    /* Cette semaine : jours à compléter en une ligne, validations, échéances des 7 prochains jours, tâches urgentes */
    const js=(D.joursSans||[]).slice().sort();
    if(js.length){ const n=js.length, de=js[0], a=js[n-1];
      S.push({t:'Heures à compléter',n,go:'h-saisie',lien:'Ma feuille d’heures',lignes:[{etat:'o',t:O.pl(n,'jour')+' sans heures saisies',
        s:(n>1?'Du '+lc(O.jour(de))+' au '+lc(O.jour(a)):'Le '+lc(O.jour(de)))+' · cliquer un jour pour l’ouvrir dans ma feuille d’heures',
        html:'<div class="js">'+js.map(d=>'<span data-go="h-saisie" data-arg="jour:'+E(d)+'" title="Ouvrir ma feuille d’heures au '+E(O.dfr(d))+'">'+E(O.jourCourt(d))+'</span>').join('')+'</div>',
        q:'',go:'h-saisie',arg:'jour:'+de,a:'Compléter'}]}); }
    S.push(...Sg.filter(b=>b.k==='va'));
    if(t7.length) S.push({t:'Échéances des 7 prochains jours',go:'taches-encours',lien:'Mes tâches',lignes:t7.map(t=>tLigne(t,'semaine'))});
    if(tUrg.length) S.push({t:'Tâches urgentes',go:'taches-urgent',lien:'Tâches urgentes',lignes:tUrg.map(t=>tLigne(t,'semaine'))});
    S.push(...Sg.filter(b=>b.k!=='va'));
    /* À suivre : alertes et autres groupes, puis les tâches sans urgence */
    A.push(...Ag);
    if(tAutres.length) A.push({t:'Autres tâches à exécuter',go:'taches-encours',lien:'Mes tâches',lignes:tAutres.map(t=>tLigne(t,'suivre'))});
    const nR=compte(R), nS=compte(S), nA=compte(A);

    /* ── bandeau compact : salutation, date, état du jour, quatre petits chiffres ── */
    const sem=(D.temps&&D.temps.semaine)||{h:0,prevu:0}, mo=(D.temps&&D.temps.mois)||{h:0,prevu:0};
    const fig=(lb,v,go,o)=>{ o=o||{}; return '<div class="f" data-go="'+E(go)+'" title="'+E(o.ti||lb)+'"><span class="fl">'+E(lb)+'</span><span class="v">'+v+'</span>'
      +(o.pct!=null?'<span class="ja"><i style="width:'+Math.max(0,Math.min(100,o.pct))+'%"></i></span>':'')+(o.sb?'<span class="sb'+(o.sbc?' '+o.sbc:'')+'">'+E(o.sb)+'</span>':'')+'</div>'; };
    const hv=t=>E(O.H(t.h))+(t.prevu?'<small>/ '+E(O.H(t.prevu))+' h</small>':'<small>h</small>');
    const nRet=taches.filter(t=>t.retard).length;
    const figs='<div class="figs">'
      +fig('Semaine '+(D.semaineNo||''),hv(sem),'h-saisie',{pct:sem.prevu?O.pct(sem.h,sem.prevu):null,ti:'Mon temps cette semaine — ouvrir ma feuille d’heures'})
      +fig(mo.lib||D.moisLib||'Ce mois',hv(mo),'h-rapport',{pct:mo.prevu?O.pct(mo.h,mo.prevu):null,ti:'Mon temps ce mois — rapport des heures'})
      +fig('Mes projets',E(String((D.projets||[]).length)),'nx-mesprojets',{ti:'Mes projets en cours'})
      +fig('Mes tâches',E(String(taches.length)),'taches-encours',{sb:nRet?'dont '+nRet+' en retard':'',sbc:'r',ti:'Mes tâches à exécuter'})+'</div>';
    const etat=(nR||nS||nA)?[nR?'<a data-ckp4="retard"><i class="p r"></i>'+E(nR+' en retard')+'</a>':'',nS?'<a data-ckp4="semaine"><i class="p o"></i>'+E(nS+' cette semaine')+'</a>':'',
        nA?'<a data-ckp4="suivre"><i class="p n"></i>'+E(nA+' à suivre')+'</a>':''].filter(Boolean).join('')
      :'<span><i class="p v" style="width:8px;height:8px;margin-right:6px"></i>Tout est à jour.</span>';
    const moi=D.moi||{};
    const tete='<header class="tete"><div class="id"><span class="ini">'+E(moi.ini||'')+'</span><div class="nm"><div class="lb">Cockpit · semaine '+E(D.semaineNo||'')+'</div>'
      +'<h2>'+E((D.bonjour||'Bonjour')+(moi.prenom?' '+moi.prenom:''))+'</h2><div class="mt">'+E(D.dateLib||'')+'</div><div class="et">'+etat+'</div></div></div>'+figs+'</header>';
    const actions='<div class="act">'+(aSlot('actions')?'<div data-slot="actions"></div>'
      :'<div class="acts"><button class="nx-btn pri" data-fn="temps">'+sv('timer')+'Saisir mon temps</button><button class="nx-btn" data-fn="chrono">'+sv('clock')+'Démarrer le minuteur</button>'
        +'<button class="nx-btn" data-go="h-saisie">'+sv('cal')+'Ma feuille d’heures</button><button class="nx-btn" data-go="frais">'+sv('coins')+'Note de frais</button>'
        +'<button class="nx-btn" data-fn="pal">'+sv('search')+'Rechercher <span class="nx-kbd">⌘K</span></button></div>')+'</div>';

    /* ── sections rangées par urgence ── */
    let html=section({k:'retard',titre:'En retard',blocs:R,vide:'Rien en retard.'})
      +section({k:'semaine',titre:'Cette semaine',blocs:S,vide:'Rien à compléter ni à rendre ces sept prochains jours.'})
      +section({k:'suivre',titre:'À suivre',blocs:A,vide:'Rien d’autre à suivre pour le moment.'});
    /* Mes projets : liste courte, les plus actifs d'abord */
    const P=D.projets||[];
    html+=section({k:'projets',titre:'Mes projets en cours',em:P.length+' en cours',lien:['nx-mesprojets','Mes projets'],videEtat:'g',vide:'Aucun projet en cours ne vous est attribué.',
      blocs:[{t:'Les plus actifs d’abord',col:'Mes heures, 30 j',go:'nx-mesprojets',lienEnTete:false,lienPlus:'Tous mes projets',max:6,lignes:P.map(p=>({etat:p.h30>0?'n':'g',num:p.num,t:p.titre||'(sans titre)',
        s:[p.mo,p.phase,p.derniere?'ma dernière saisie '+O.rel(new Date(String(p.derniere).slice(0,10)+'T00:00')):'pas encore de saisie'].filter(Boolean).join(' · '),q:p.h30>0?O.H(p.h30)+' h':'—',qc:p.h30>0?'b':'m',ref:'p:'+p.id,a:'Ouvrir'}))}]});
    /* Équipe (chef de projet : heures sur ses projets ; administrateur : tout le bureau) */
    const EQ=D.equipeSemaine||[], hasEq=!!D.equipe;
    if(hasEq){ const tot=EQ.reduce((s,x)=>s+(+x.h||0),0), ref=Math.max(sem.prevu||0,...EQ.map(x=>+x.h||0),1);
      html+='<section class="sec" data-sec="equipe"><h3>'+E(D.admin?'Équipe cette semaine':'Sur mes projets cette semaine')+'<em>'+(tot?E(O.H(tot)+' h · '+O.pl(EQ.length,'personne')):'')+'</em><span class="lk" data-go="h-rapport">Rapports</span></h3>'
        +(EQ.length?'<div class="eq">'+EQ.map(x=>'<div class="pe" data-ref="s:'+E(x.id)+'"><span class="in">'+E(x.ini||'')+'</span><b>'+E(x.nom)+'</b><span class="br"><i style="width:'+Math.min(100,Math.round((+x.h||0)/ref*100))+'%"></i></span><span class="hh">'+E(O.H(x.h))+' h</span></div>').join('')+'</div>'
          :'<div class="vide"><i class="p g"></i><span>'+E(D.admin?'Aucune heure saisie par l’équipe cette semaine.':'Aucune heure saisie sur vos projets cette semaine.')+'</span></div>')+'</section>'; }
    /* Bureau (administrateur) : blocs vivants de l'app */
    const bur=['factures','semaines12'].filter(aSlot);
    if(bur.length) html+='<div class="bur" data-sec="bureau">'+bur.map(n=>'<div data-slot="'+n+'"></div>').join('')+'</div>';
    /* Favoris (pas pour le collaborateur) */
    const FV=D.favoris||[], hasFv=aSlot('favoris');
    if(hasFv) html+='<section class="sec" data-sec="favoris"><h3>Favoris<em>'+(FV.length?E(String(FV.length)):'')+'</em></h3>'
      +(FV.length?'<div class="fv">'+FV.map(f=>'<a data-ref="'+E(f.ref)+'" title="'+E([f.t,f.s].filter(Boolean).join(' · '))+'">'+sv(f.ico||'pin')+E(f.t)+(f.s?'<em>'+E(f.s)+'</em>':'')+'</a>').join('')+'</div>'
        :'<div class="vide"><i class="p g"></i><span>Épinglez un projet, un contact ou un membre depuis sa fiche pour le retrouver ici.</span></div>')+'</section>';

    /* ── sommaire collé à gauche (zone large) ── */
    const som='<nav class="som"><div class="st">Sommaire</div>'
      +'<a data-ckp4="retard"><i class="p '+(nR?'r':'v')+'"></i>En retard<em>'+nR+'</em></a>'
      +'<a data-ckp4="semaine"><i class="p '+(nS?'o':'v')+'"></i>Cette semaine<em>'+nS+'</em></a>'
      +'<a data-ckp4="suivre"><i class="p '+(nA?'n':'v')+'"></i>À suivre<em>'+nA+'</em></a>'
      +'<a data-ckp4="projets"><i class="p x"></i>Mes projets<em>'+P.length+'</em></a>'
      +(hasEq?'<a data-ckp4="equipe"><i class="p x"></i>'+E(D.admin?'Équipe':'Sur mes projets')+'</a>':'')
      +(bur.length?'<a data-ckp4="bureau"><i class="p x"></i>Bureau</a>':'')
      +(hasFv?'<a data-ckp4="favoris"><i class="p x"></i>Favoris<em>'+FV.length+'</em></a>':'')
      +(aSlot('carte')?'<a data-ckp4="carte"><i class="p x"></i>Carte des projets</a>':'')+'</nav>';

    return '<div class="fil">'+som+'<div class="cf">'+tete+actions+html+'</div></div>'
      +(aSlot('carte')?'<div class="bas" data-sec="carte"><div data-slot="carte"></div></div>':'');
  },
  apres(box,D,O){
    /* repli : sans la rangée d’actions de l’app, une barre minimale ; emplacements restés vides retirés */
    const ac=box.querySelector('.act'); if(ac&&!ac.querySelector('.acts')){ const S=n=>(O&&O.svg&&O.svg(n))||'';
      ac.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'; }
    box.querySelectorAll('.bur,.bas').forEach(w=>{ if(!w.children.length){ const k=w.dataset.sec; w.remove(); const a=k&&box.querySelector('.som [data-ckp4="'+k+'"]'); if(a) a.remove(); } });
    box.addEventListener('click',e=>{
      const b=e.target.closest('[data-ckp4-plus]');
      if(b){ e.preventDefault(); const bl=b.closest('.bl'); if(!bl) return; const on=bl.classList.toggle('ouvert'); b.textContent=on?'Réduire la liste':b.dataset.lib; return; }
      const s=e.target.closest('[data-ckp4]');
      if(s){ e.preventDefault(); const t=box.querySelector('[data-sec="'+s.dataset.ckp4+'"]'); if(t&&t.scrollIntoView) t.scrollIntoView({behavior:'smooth',block:'start'}); }
    });
  }
};

/* — proposition 5 — */
/* Cockpit · proposition 5 « Tuiles » (maquette du 05.12.2026, Paulo : « peux-tu me faire des propositions d'organisation de la page et améliorer la lecture
   des éléments, fais-moi 5 propositions »). Idée : une grille de grandes tuiles carrées à lire d'un regard, comme les vues d'ensemble de l'app — filet noir
   de 2 px en tête, icône, titre, GRAND chiffre, une ou deux lignes de détail, flèche ; toute la tuile mène à son écran, les lignes de détail à leur élément.
   Ordre : Mon temps, Jours à compléter, Mes tâches, Mes projets en cours (toujours, mêmes places pour tous les profils), puis ce qui est à traiter selon le
   profil (validation, sauvegarde, factures échues, rentabilité, contrats, commissions, registres…), puis l'équipe. Dix tuiles au plus : au-delà, les sujets
   les moins urgents sont réunis dans « Autres points ». Les tâches en retard ne sont plus listées deux fois (elles sont dans « Mes tâches ») ; les jours sans
   heures deviennent des pastilles cliquables au lieu d'une longue liste. Sous la grille : la carte des projets, puis les cartes de suivi du profil.
   Rien n'est écrit dans la base. */
SGCKP.variantes[5]={
  titre:'Tuiles',
  sous:'Une grille de grandes tuiles à lire d’un regard : un chiffre par sujet, le détail utile dessous ; toute la tuile ouvre son écran.',
  css:`
.sgckp-v5{display:block;min-width:0}
.sgckp-v5 .k5-hd{background:var(--s-jaune2);border-top:2px solid var(--s-noir);padding:14px 22px;display:flex;align-items:center;gap:12px 26px;flex-wrap:wrap}
.sgckp-v5 .k5-id{display:flex;align-items:stretch;gap:16px;flex:1 1 360px;min-width:0}
.sgckp-v5 .k5-ini{display:flex;align-items:center;font-size:34px;font-weight:700;color:var(--s-nuit);padding:0 18px 0 0;border-right:2px solid var(--s-noir);line-height:1;letter-spacing:.01em}
.sgckp-v5 .k5-nm{min-width:0}
.sgckp-v5 .k5-nm .lb{font-size:11px;font-weight:700;color:var(--s-gris);margin-bottom:2px}
.sgckp-v5 .k5-nm h2{margin:0;font-size:26px;line-height:1.1;font-weight:700}
.sgckp-v5 .k5-nm .mt{font-size:12px;color:var(--s-gris);margin-top:5px}
.sgckp-v5 .k5-nm .mt b{color:var(--s-noir);font-weight:700}
.sgckp-v5 .k5-nm .mt .r{color:var(--s-rouge);font-weight:700}
.sgckp-v5 .k5-br{display:flex;align-items:center;min-height:40px;padding:4px 0;margin:0 0 24px;border-bottom:1px solid var(--s-filet);min-width:0}
.sgckp-v5 .k5-br .acts{display:flex;flex-direction:row;flex-wrap:wrap;align-items:center;gap:2px;margin:0;padding:0;background:none;border:0;max-width:none}
.sgckp-v5 .k5-br .acts .nx-btn{height:32px;padding:0 9px;border:0;border-bottom:2px solid transparent;background:transparent;color:var(--s-noir);font-size:12.5px;font-weight:700;justify-content:flex-start}
.sgckp-v5 .k5-br .acts .nx-btn:first-child{padding-left:0}
.sgckp-v5 .k5-br .acts .nx-btn:hover{background:var(--s-jaune3);color:var(--s-noir)}
.sgckp-v5 .k5-br .acts .nx-btn.pri{color:var(--s-nuit);border-bottom-color:var(--s-nuit)}
.sgckp-v5 .k5-br .acts .nx-btn svg{width:15px;height:15px;color:var(--s-nuit)}
.sgckp-v5 .k5-br .acts .nx-kbd{margin-left:6px!important}
.sgckp-v5 .k5-gr{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:26px 22px;margin:0 0 34px}
.sgckp-v5 .k5-tu{border-top:2px solid var(--s-noir);padding:12px 14px 14px;display:flex;flex-direction:column;aspect-ratio:1/1;align-self:stretch;justify-self:stretch;min-width:0;cursor:pointer;position:relative;background:#fff}
.sgckp-v5 .k5-tu:hover{background:var(--s-jaune3)}
.sgckp-v5 .k5-tu:focus-visible,.sgckp-v5 .k5-rw:focus-visible,.sgckp-v5 .k5-c:focus-visible,.sgckp-v5 .k5-j:focus-visible{outline:2px solid var(--s-nuit);outline-offset:1px}
.sgckp-v5 .k5-ti{display:flex;align-items:center;gap:9px;min-width:0}
.sgckp-v5 .k5-ti>svg{width:20px;height:20px;color:var(--s-nuit);flex:0 0 20px}
.sgckp-v5 .k5-ti h3{margin:0;font-size:15px;font-weight:700;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sgckp-v5 .k5-ti .tg{font-size:11.5px;color:var(--s-gris);white-space:nowrap;flex:0 0 auto}
.sgckp-v5 .k5-ti .go{margin-left:auto;display:flex;flex:0 0 auto;color:var(--s-noir)}
.sgckp-v5 .k5-ti .go svg{width:16px;height:16px;transition:transform .12s}
.sgckp-v5 .k5-tu:hover .k5-ti .go svg{transform:translateX(3px)}
.sgckp-v5 .k5-nb{margin-top:16px;display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;min-width:0}
.sgckp-v5 .k5-nb .v{font-size:44px;font-weight:700;line-height:1;letter-spacing:-.01em;color:var(--s-noir)}
.sgckp-v5 .k5-nb .v.tx{font-size:34px}
.sgckp-v5 .k5-nb small{font-size:13px;color:var(--s-gris);font-weight:400}
.sgckp-v5 .k5-nb.r .v{color:var(--s-rouge)}
.sgckp-v5 .k5-nb.o .v{color:var(--s-orange)}
.sgckp-v5 .k5-sb{margin-top:8px;font-size:12.5px;color:var(--s-gris);line-height:1.4;min-width:0}
.sgckp-v5 .k5-sb .r{color:var(--s-rouge);font-weight:700}
.sgckp-v5 .k5-sb .o{color:#9a5d05;font-weight:700}
.sgckp-v5 .k5-sb .ok{color:#5d7a10}
.sgckp-v5 .k5-sb b{color:var(--s-noir);font-weight:700}
.sgckp-v5 .k5-q{display:inline-block;width:8px;height:8px;margin-right:6px;vertical-align:1px}
.sgckp-v5 .k5-q.r{background:var(--s-rouge)}
.sgckp-v5 .k5-q.o{background:var(--s-orange)}
.sgckp-v5 .k5-q.v{background:var(--s-vert)}
.sgckp-v5 .k5-jg{height:6px;background:var(--s-nuit3);margin-top:12px;position:relative}
.sgckp-v5 .k5-jg i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v5 .k5-dt{margin-top:auto;padding-top:14px;min-width:0}
.sgckp-v5 .k5-rw{display:flex;align-items:baseline;gap:8px;padding:6px 4px 6px 0;border-top:1px solid var(--s-filet);font-size:12.5px;line-height:1.3;min-width:0;cursor:pointer}
.sgckp-v5 .k5-rw:hover{background:var(--s-jaune2)}
.sgckp-v5 .k5-rw .tx{flex:1 1 auto;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v5 .k5-rw .nu{font-weight:700;color:var(--s-nuit);flex:0 0 auto}
.sgckp-v5 .k5-rw .m{margin-left:auto;flex:0 0 auto;color:var(--s-gris);white-space:nowrap}
.sgckp-v5 .k5-rw .m b{color:var(--s-noir)}
.sgckp-v5 .k5-rw .av{flex:0 0 auto;font-size:10.5px;font-weight:700;color:var(--s-nuit);background:var(--s-nuit3);padding:1px 4px;min-width:26px;text-align:center}
.sgckp-v5 .k5-rw.d2{display:block}
.sgckp-v5 .k5-rw.d2 .t,.sgckp-v5 .k5-rw.d2 .s{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v5 .k5-rw.d2 .t{font-weight:700}
.sgckp-v5 .k5-rw.d2 .s{color:var(--s-gris);font-size:12px;margin-top:1px}
.sgckp-v5 .k5-rw .r{color:var(--s-rouge);font-weight:700}
.sgckp-v5 .k5-pl{display:block;padding:6px 0 0;border-top:1px solid var(--s-filet);font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer}
.sgckp-v5 .k5-pl:hover{text-decoration:underline}
.sgckp-v5 .k5-vide{margin:0;padding:6px 0 0;border-top:1px solid var(--s-filet);font-size:12.5px;color:var(--s-gris);font-weight:300;line-height:1.4}
.sgckp-v5 .k5-jw{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:3px;margin:0 0 8px}
.sgckp-v5 .k5-j{display:flex;flex-direction:column;align-items:center;gap:3px;padding:3px 0 2px;font-size:10.5px;cursor:pointer;min-width:0}
.sgckp-v5 .k5-j:hover .l{text-decoration:underline}
.sgckp-v5 .k5-j .l{font-weight:700}
.sgckp-v5 .k5-j .b{display:block;width:100%;height:26px;background:var(--s-nuit3);position:relative}
.sgckp-v5 .k5-j .b i{position:absolute;left:0;right:0;bottom:0;background:var(--s-nuit)}
.sgckp-v5 .k5-j .h{color:var(--s-gris);white-space:nowrap;overflow:hidden;max-width:100%}
.sgckp-v5 .k5-j.off .b,.sgckp-v5 .k5-j.fut .b{background:var(--s-fond)}
.sgckp-v5 .k5-j.manq .b{border-bottom:3px solid var(--s-rouge);box-sizing:border-box}
.sgckp-v5 .k5-j.manq .h{color:var(--s-rouge);font-weight:700}
.sgckp-v5 .k5-j.auj{background:var(--s-jaune2)}
.sgckp-v5 .k5-ch{display:grid;grid-template-columns:repeat(auto-fill,minmax(50px,1fr));gap:4px}
.sgckp-v5 .k5-c{display:block;text-align:center;padding:5px 0;font-size:11.5px;font-weight:700;border:1px solid var(--s-gris3);background:#fff;white-space:nowrap;cursor:pointer}
.sgckp-v5 .k5-c:hover{background:var(--s-jaune);border-color:var(--s-noir)}
.sgckp-v5 .k5-c.der{border-color:var(--s-noir)}
.sgckp-v5 .k5-sc{margin:0 0 30px;min-width:0}
.sgckp-v5 .k5-sc>.nx-card,.sgckp-v5 .k5-sv>.nx-card{grid-column:auto}
.sgckp-v5 .k5-sv{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:30px 26px;margin:0 0 30px}
`,
  rendre(D,O){
    const E=O.E, S=n=>O.svg(n)||'', H=O.H, AT=D.aTraiter||[], grp=k=>AT.find(g=>g.k===k);
    const min1=s=>String(s||'').replace(/^./,c=>c.toLowerCase());
    /* lien d'un élément : fiche (ref) sinon écran (go, arg) */
    const lien=(go,arg,ref)=>ref?' data-ref="'+E(ref)+'"':go?' data-go="'+E(go)+'"'+(arg?' data-arg="'+E(arg)+'"':''):'';
    const act=(go,arg,ref,tip)=>lien(go,arg,ref)+' tabindex="0" role="link"'+(tip?' title="'+E(tip)+'"':'');
    const plus=(n,go,arg)=>n>0?'<span class="k5-pl"'+act(go,arg)+'>… et '+n+' '+(n>1?'autres':'autre')+'</span>':'';
    const vide=t=>'<p class="k5-vide">'+E(t)+'</p>';
    /* tuile : t titre, tag, ico, go/arg/ref, v (html), u (unité), ton r|o, sub (html), dt (html), tip */
    const tuile=o=>'<div class="k5-tu"'+act(o.go,o.arg,o.ref,o.tip)+'>'
      +'<div class="k5-ti">'+S(o.ico)+'<h3>'+E(o.t)+'</h3>'+(o.tag?'<span class="tg">'+E(o.tag)+'</span>':'')+'<span class="go">'+S('arrow')+'</span></div>'
      +'<div class="k5-nb'+(o.ton?' '+o.ton:'')+'"><span class="v'+(o.tx?' tx':'')+'">'+o.v+'</span>'+(o.u?'<small>'+o.u+'</small>':'')+'</div>'
      +(o.sub?'<div class="k5-sb">'+o.sub+'</div>':'')
      +'<div class="k5-dt">'+(o.dt||'')+'</div></div>';
    /* ligne de détail sur deux lignes (titre, précision) */
    const ligne2=(t,s,go,arg,ref)=>'<div class="k5-rw d2"'+act(go,arg,ref,[t,s].filter(Boolean).join(' · '))+'><span class="t">'+E(t)+'</span>'+(s?'<span class="s">'+E(s)+'</span>':'')+'</div>';

    /* ── 1. Mon temps (semaine) ── */
    const sem=(D.temps&&D.temps.semaine)||{h:0,prevu:0,jours:[]}, mo=(D.temps&&D.temps.mois)||{h:0,prevu:0,lib:D.moisLib||''};
    const pS=O.pct(sem.h,sem.prevu);
    const jour=j=>{ const manq=j.ouvre&&j.passe&&!(j.h>0), cls=['k5-j',j.auj?'auj':'',!j.ouvre?'off':'',manq?'manq':'',j.futur?'fut':''].filter(Boolean).join(' ');
      const ht=j.prevu?Math.min(100,Math.round(j.h/j.prevu*100)):(j.h>0?100:0);
      const etat=j.h>0?H(j.h)+' h':j.ferie?'jour férié':!j.ouvre?'week-end':j.futur?'à venir':j.auj?'aucune heure pour l’instant':'aucune heure saisie';
      return '<div class="'+cls+'"'+act('h-saisie','jour:'+j.iso,null,O.jour(j.iso)+' · '+etat)+'><span class="l">'+E(j.lib)+'</span><span class="b"><i style="height:'+ht+'%"></i></span>'
        +'<span class="h">'+(j.h>0?H(j.h):j.ferie?'fér.':manq?'0':'·')+'</span></div>'; };
    const tTemps=tuile({t:'Mon temps',tag:D.semaineNo?'semaine '+D.semaineNo:'cette semaine',ico:'timer',go:'h-saisie',tip:'Ouvrir ma feuille d’heures',
      v:H(sem.h),u:sem.prevu?'/ '+H(sem.prevu)+' h':'h',
      sub:(sem.prevu?'<b>'+pS+' %</b> des heures prévues':'Aucune durée prévue cette semaine')+'<div class="k5-jg"><i style="width:'+Math.min(100,pS)+'%"></i></div>',
      dt:'<div class="k5-jw">'+(sem.jours||[]).map(jour).join('')+'</div>'
        +'<div class="k5-rw"'+act('h-rapport',null,null,'Ouvrir le rapport des heures')+'><span class="tx">'+E(mo.lib||D.moisLib||'Ce mois')+'</span><span class="m"><b>'+H(mo.h)+'</b>'+(mo.prevu?' / '+H(mo.prevu):'')+' h</span></div>'});

    /* ── 2. Jours à compléter (jours ouvrés passés sans heure) ── */
    const JS=(D.joursSans||[]).slice(), nJ=JS.length, chrono=JS.slice().sort();
    const tJours=nJ?tuile({t:'Jours à compléter',ico:'cal',go:'h-saisie',arg:'jour:'+JS[0],tip:'Ouvrir ma feuille d’heures au '+O.jour(JS[0]),
        v:String(nJ),u:nJ>1?'jours sans heure':'jour sans heure',ton:'o',
        sub:nJ>1?'du '+E(min1(O.jour(chrono[0])))+' au '+E(min1(O.jour(chrono[nJ-1]))):E(O.jour(JS[0])),
        dt:'<div class="k5-ch">'+chrono.map(iso=>'<span class="k5-c'+(iso===JS[0]?' der':'')+'"'+act('h-saisie','jour:'+iso,null,'Compléter le '+min1(O.jour(iso)))+'>'+E(O.jourCourt(iso))+'</span>').join('')+'</div>'})
      :tuile({t:'Jours à compléter',ico:'cal',go:'h-saisie',tip:'Ouvrir ma feuille d’heures',v:'0',u:'jour',
        sub:'<span class="ok"><i class="k5-q v"></i>Aucun jour ouvré récent sans heure.</span>',dt:vide('Les jours ouvrés passés sans heure saisie s’afficheront ici.')});

    /* ── 3. Mes tâches (les tâches en retard y sont : le groupe « Tâches en retard » n'est pas répété) ── */
    const T=D.taches||[], nR=T.filter(t=>t.retard).length, nU=T.filter(t=>t.urgent).length, gTr=grp('tr'), autresR=gTr?Math.max(0,(gTr.n||0)-nR):0;
    const tache=t=>{ const p=t.projet||{}, tip=[t.sujet,p.num?p.num+' '+(p.titre||''):'',t.delai?'délai '+O.dfr(t.delai):'sans délai',t.retard?'en retard':'',t.urgent?'urgente':''].filter(Boolean).join(' · ');
      return '<div class="k5-rw d2"'+act(p.id?null:'taches-encours',null,p.id?'p:'+p.id:null,tip)+'><span class="t">'+E(t.sujet)+'</span><span class="s">'+(p.num?E(p.num)+' · ':'')
        +(t.delai?'<span'+(t.retard?' class="r"':'')+'>délai '+E(O.dfr(t.delai))+'</span>':'sans délai')+(t.urgent?' · <span class="r">urgente</span>':'')+'</span></div>'; };
    const subT=[nR?'<span class="r"><i class="k5-q r"></i>dont '+nR+' en retard</span>':'',nU?'<span class="o">'+O.pl(nU,'urgente')+'</span>':''].filter(Boolean).join(' · ');
    const tTaches=tuile({t:'Mes tâches',ico:'task',go:'taches-encours',tip:'Ouvrir mes tâches en cours',v:String(T.length),u:'à exécuter',
      sub:T.length?(subT||'aucune en retard'):'',
      dt:(T.length?T.slice(0,2).map(tache).join('')+plus(T.length-2,'taches-encours'):vide('Aucune tâche ne vous est attribuée.'))
        +(autresR?'<div class="k5-rw"'+act('taches-encours',null,null,'Tâches en retard des autres membres')+'><span class="tx"><span class="r">'+autresR+'</span> autre'+(autresR>1?'s':'')+' tâche'+(autresR>1?'s':'')+' en retard au bureau</span></div>':'')});

    /* ── 4. Mes projets en cours (les plus actifs d'abord) ── */
    const P=D.projets||[], h30=P.reduce((s,p)=>s+(+p.h30||0),0);
    const projet=p=>{ const tip=[p.num+' '+p.titre,p.mo,p.phase,p.h30>0?H(p.h30)+' h ces 30 jours':'',p.derniere?'dernière saisie le '+O.dfr(p.derniere):'pas encore de saisie'].filter(Boolean).join(' · ');
      const s=[p.h30>0?'<b>'+H(p.h30)+' h</b> ces 30 jours':p.derniere?'dernière saisie '+E(O.rel(new Date(String(p.derniere).slice(0,10)+'T00:00'))):'pas encore de saisie',p.phase?E(p.phase):''].filter(Boolean).join(' · ');
      return '<div class="k5-rw d2"'+act(null,null,'p:'+p.id,tip)+'><span class="t"><span class="nu">'+E(p.num)+'</span> '+E(p.titre)+'</span><span class="s">'+s+'</span></div>'; };
    const tProjets=tuile({t:'Mes projets en cours',ico:'folder',go:'nx-mesprojets',tip:'Ouvrir mes projets',v:String(P.length),u:P.length>1?'projets':'projet',
      sub:P.length?(h30>0?'<b>'+H(h30)+' h</b> ces 30 jours':'aucune heure ces 30 jours'):'',
      dt:P.length?P.slice(0,3).map(projet).join('')+plus(P.length-3,'nx-mesprojets'):vide('Aucun projet en cours ne vous est attribué.')});

    /* ── 5. Points à traiter selon le profil ── */
    const choses=[];   /* {tile, t, n, go, ico} : tuiles des groupes, dans l'ordre d'urgence */
    const vr=grp('vr'), va=grp('va'), vp=grp('vp');
    if(vr||va||vp){ const m=vr||va||vp, it=(m.items||[])[0];
      const parts=[vr&&vr!==m?'<span class="r">'+vr.n+' refusé'+(vr.n>1?'s':'')+'</span>':'',va&&va!==m?'<b>'+va.n+'</b> à valider':'',vp&&vp!==m?'<b>'+vp.n+'</b> en attente':''].filter(Boolean).join(' · ');
      const n=(vr?vr.n:0)+(va?va.n:0)+(vp?vp.n:0);
      choses.push({t:'Validation',n,go:'nx-valider',ico:'check',tile:tuile({t:'Validation',ico:vr?'urgent':'check',go:'nx-valider',tip:'Ouvrir les contrats et factures à valider',
        v:String(m.n),u:m===vr?(m.n>1?'refusés':'refusé'):m===va?'à valider':'en attente de validation',ton:m===vr?'r':'',
        sub:(m===vr?'<span class="r"><i class="k5-q r"></i>à corriger puis renvoyer</span>':'')+(parts?(m===vr?' · ':'')+parts:''),
        dt:(it?ligne2(it.t,it.s,it.go||'nx-valider',it.arg,it.ref):'')+plus((m.items||[]).length-1,'nx-valider')})}); }
    const CFG={
      sv:{t:'Sauvegarde',ton:g=>/échec/i.test(g.t)?'r':'o',txt:g=>/échec/i.test(g.t)?'Échec':'À faire'},
      fe:{t:'Factures échues',ton:()=>'r',u:['facture échue','factures échues'],sub:'à relancer'},
      re:{t:sgSelonCout('Rentabilité','Heures du contrat'),ton:()=>'o',u:['projet en alerte','projets en alerte'],sub:sgSelonCout('coût, facturation ou budget à surveiller','phases au-delà des heures prévues')},
      cs:{t:'Contrats non signés',ton:()=>'o',u:['contrat','contrats'],sub:'envoyés depuis plus de 30 jours'},
      ap:{t:'Commissions d’apport',u:['à verser','à verser']},
      rg:{t:'Registres en double',txt:()=>'À réunir'}
    };
    const ORDRE=['sv','fe','re','cs','ap','rg'], deja=new Set(['hm','tr','vr','va','vp']);
    const generique=g=>{ const c=CFG[g.k]||{}, n=g.n||(g.items||[]).length, ton=c.ton?c.ton(g):'', tx=c.txt?c.txt(g):null;
      return tuile({t:c.t||g.t,ico:g.ico||'list',go:g.go,tip:g.t,v:E(tx!=null?tx:String(n)),tx:tx!=null,u:tx!=null?'':(c.u?(n>1?c.u[1]:c.u[0]):(n>1?'éléments':'élément')),ton,
        sub:c.sub?E(c.sub):'',
        dt:(g.items||[]).length?(g.items||[]).slice(0,2).map(x=>ligne2(x.t,x.s,x.ref?null:(x.go||g.go),x.ref?null:x.arg,x.ref)).join('')+plus((g.items||[]).length-2,g.go):vide('Rien à signaler.')}); };
    ORDRE.forEach(k=>{ const g=grp(k); if(g) choses.push({t:(CFG[k]&&CFG[k].t)||g.t,n:g.n,go:g.go,ico:g.ico,tile:generique(g)}); });
    AT.filter(g=>!deja.has(g.k)&&ORDRE.indexOf(g.k)<0).forEach(g=>choses.push({t:g.t,n:g.n,go:g.go,ico:g.ico,tile:generique(g)}));

    /* ── 6. Équipe cette semaine (chef de projet, administrateur) ── */
    const infos=[];
    if(D.equipe){ const EQ=D.equipeSemaine||[], tot=EQ.reduce((s,x)=>s+(+x.h||0),0);
      infos.push(tuile({t:D.admin?'Équipe':'Sur mes projets',ico:'users',go:'mg-heures',tip:D.admin?'Ouvrir le temps de l’équipe':'Ouvrir le temps sur mes projets',
        v:H(tot),u:'h cette semaine',sub:EQ.length?O.pl(EQ.length,'personne')+' avec des heures':'',
        dt:EQ.length?EQ.slice(0,3).map(x=>'<div class="k5-rw"'+act(null,null,'s:'+x.id,x.nom+' · '+H(x.h)+' h cette semaine')+'><span class="av">'+E(x.ini)+'</span><span class="tx">'+E(x.nom)+'</span><span class="m"><b>'+H(x.h)+'</b> h</span></div>').join('')+plus(EQ.length-3,'mg-heures')
          :vide('Aucune heure saisie cette semaine.')})); }

    /* dix tuiles au plus : les sujets en trop sont réunis dans « Autres points » */
    const place=Math.max(1,10-4-infos.length);
    let rangs=choses;
    if(choses.length>place){ const garde=choses.slice(0,place-1), reste=choses.slice(place-1);
      rangs=garde.concat([{tile:tuile({t:'Autres points',ico:'list',go:reste[0].go,tip:'Autres points à traiter',v:String(reste.length),u:'sujets',sub:'à traiter aussi aujourd’hui',
        dt:reste.slice(0,4).map(r=>'<div class="k5-rw"'+act(r.go,null,null,r.t)+'><span class="tx">'+E(r.t)+'</span><span class="m"><b>'+E(String(r.n||''))+'</b></span></div>').join('')+plus(reste.length-4,reste[0].go)})}]); }

    /* ── En-tête : salutation, date, nombre de points à traiter ; actions en barre de texte ── */
    const nAT=AT.length, ini=D.moi&&D.moi.ini||String((D.moi&&D.moi.prenom)||'').slice(0,2).toUpperCase();
    const tete='<div class="k5-hd"><div class="k5-id"><div class="k5-ini">'+E(ini)+'</div><div class="k5-nm"><div class="lb">Cockpit</div>'
      +'<h2>'+E(D.bonjour||'Bonjour')+(D.moi&&D.moi.prenom?' '+E(D.moi.prenom):'')+'</h2>'
      +'<div class="mt">'+[D.dateLib?E(D.dateLib):'',D.semaineNo?'semaine '+E(D.semaineNo):''].filter(Boolean).concat('').join(' · ')+(nAT?'<b>'+O.pl(nAT,'point')+'</b> à traiter aujourd’hui':'rien d’urgent aujourd’hui')+'</div></div></div></div>'
      +((D.slots||[]).indexOf('actions')>=0?'<div class="k5-br"><div data-slot="actions"></div></div>':'<div class="k5-br"></div>');

    const suivi=['factures','semaines12','favoris'].filter(s=>(D.slots||[]).indexOf(s)>=0);
    return tete
      +'<div class="k5-gr">'+[tTemps,tJours,tTaches,tProjets].concat(rangs.map(r=>r.tile),infos).join('')+'</div>'
      +((D.slots||[]).indexOf('carte')>=0?'<div class="k5-sc"><div data-slot="carte"></div></div>':'')
      +(suivi.length?'<div class="k5-sv">'+suivi.map(s=>'<div data-slot="'+s+'"></div>').join('')+'</div>':''); },
  /* clavier : Entrée ou Espace sur une tuile, une ligne ou une pastille = clic (les boutons s'en chargent eux-mêmes) */
  apres(box,D,O){
    /* repli : sans la rangée d’actions de l’app, une barre minimale ; emplacements restés vides retirés */
    const br=box.querySelector('.k5-br'); if(br&&!br.querySelector('.acts')){ const S=n=>(O&&O.svg&&O.svg(n))||'';
      br.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'; }
    box.querySelectorAll('.k5-sc,.k5-sv').forEach(w=>{ if(!w.children.length) w.remove(); });
    box.addEventListener('keydown',e=>{ if(e.key!=='Enter'&&e.key!==' ') return; const t=e.target;
    if(!t||!t.matches||t.tagName==='BUTTON'||!t.matches('.k5-tu,.k5-rw,.k5-c,.k5-j,.k5-pl')) return; e.preventDefault(); t.click(); }); }
};

/* — proposition 6 — */
/* Cockpit · proposition 6 « Échéancier » (maquette du 05.12.2026 ; Paulo : « fais-moi 5 nouvelles propositions », après les propositions 1 à 5).
   Idée : la page s'organise sur le TEMPS CALENDAIRE, comme un planning de chantier. Sous une salutation sobre, une phrase-bilan et la barre d'actions,
   une grande frise de six semaines (deux passées, la semaine en cours, trois à venir) : une colonne par jour ouvré, les semaines séparées par un filet.
   Dans chaque jour, de haut en bas : la date, une case-jauge des heures (bleu nuit = heures saisies sur les heures prévues ; case rouge vide = jour ouvré
   passé sans heure ; pointillé = jour à venir), puis les REPÈRES numérotés des échéances de ce jour (carré bleu nuit = tâche à venir, rouge = dépassée,
   orange = urgente ou du jour, contour rouge = tâche de l'équipe en retard, losange rouge = facture échue, contour noir = en attente d'une réponse).
   Une ligne jaune marque aujourd'hui (un samedi ou un dimanche : une bande jaune entre vendredi et lundi). Ce qui tombe avant ou après les six semaines
   est rangé dans les colonnes « Plus tôt » et « Plus tard », aux deux bouts de la frise. La légende sous la frise compte chaque sorte de repère.
   Sous la frise : à gauche la liste des échéances, aux mêmes numéros que les repères (dépassées, tâches de l'équipe en retard, en attente, à venir, sans délai), puis ce qui est à
   suivre sans date ; à droite les projets en cours en liste compacte, chacun avec une petite bande des mêmes six semaines (dernière saisie, délais de
   ses tâches, aujourd'hui). En bas, les cartes propres au profil et la carte des projets. Un clic sur un jour ouvre la feuille d'heures de ce jour ; un
   clic sur un repère, la tâche ou le projet ; survoler un repère allume sa ligne dans la liste (et l'inverse). Chaque élément n'est montré qu'une fois :
   les jours sans heures sont sur la frise, pas en liste ; les tâches en retard de « À traiter » ne sont pas répétées.
   Limite de la maquette : les heures exactes ne sont connues que pour le mois en cours (données du harnais) ; pour la fin du mois précédent, la frise
   dit seulement si un jour a des heures (liste des jours sans heures), au-delà elle ne dit rien. Rien n'est écrit dans la base.
   Classes préfixées « k6- » (le moteur a des règles globales sur .sub, .r, .g, .ov…). */
SGCKP.variantes[6]=(function(){
  const MC=['janv.','févr.','mars','avr.','mai','juin','juil.','août','sept.','oct.','nov.','déc.'],
        ML=['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'],
        JL=['Di','Lu','Ma','Me','Je','Ve','Sa'], JLL=['dimanche','lundi','mardi','mercredi','jeudi','vendredi','samedi'];
  const SEM_AV=2, SEM_AP=3, PAR_JOUR=3, PAR_BORD=12, LISTE_MAX=6, PROJ_MAX=8, GRP_MAX=3;
  const pad=n=>(n<10?'0':'')+n;
  const dt=s=>{ const p=String(s||'').slice(0,10).split('-'); return new Date(+p[0]||1970,(+p[1]||1)-1,+p[2]||1); };
  const isoD=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
  const plus=(iso,n)=>{ const d=dt(iso); d.setDate(d.getDate()+n); return isoD(d); };
  const lundi=iso=>{ const d=dt(iso); d.setDate(d.getDate()-((d.getDay()+6)%7)); return isoD(d); };
  const ecart=(a,b)=>Math.round((dt(a)-dt(b))/864e5);                                   /* a − b, en jours */
  const semNo=iso=>{ const d=dt(iso); d.setDate(d.getDate()+3-((d.getDay()+6)%7)); const j=new Date(d.getFullYear(),0,4);
    return 1+Math.round(((d-j)/864e5-3+((j.getDay()+6)%7))/7); };
  const cap=s=>String(s==null?'':s).replace(/^./,c=>c.toUpperCase());
  const somme=(L,f)=>(L||[]).reduce((s,x)=>s+(+f(x)||0),0);
  const duree=n=>n<14?n+' '+(n>1?'jours':'jour'):n<60?Math.round(n/7)+' sem.':Math.round(n/30)+' mois';
  const dLong=iso=>{ const d=dt(iso); return d.getDate()+(d.getDate()===1?'er':'')+' '+ML[d.getMonth()]+' '+d.getFullYear(); };
  const dCourt=iso=>{ const d=dt(iso); return d.getDate()+(d.getDate()===1?'er':'')+' '+MC[d.getMonth()]; };
  const jourNom=(iso,O)=>cap(JLL[dt(iso).getDay()])+' '+O.dfr(iso);
  const dateDe=s=>{ const m=String(s||'').match(/(\d{2})\.(\d{2})\.(\d{4})/); return m?m[3]+'-'+m[2]+'-'+m[1]:null; };
  const pli=iso=>{ const w=dt(iso).getDay(); return w===6?plus(iso,-1):w===0?plus(iso,-2):iso; };   /* échéance un samedi ou un dimanche → vendredi */
  const et=L=>L.length<2?L.join(''):L.slice(0,-1).join(', ')+' et '+L[L.length-1];
  const lien=(x,g,E)=>x&&x.go?' data-go="'+E(x.go)+'"'+(x.arg!=null&&x.arg!==''?' data-arg="'+E(x.arg)+'"':''):x&&x.ref?' data-ref="'+E(x.ref)+'"':g&&g.go?' data-go="'+E(g.go)+'"':'';
  const COUL={vr:'r',fe:'r',tr:'r',re:'o',cs:'o',va:'o'}, ATT_LIB={va:'à valider',vp:'en attente de validation',cs:'contrat envoyé, non signé'};

  /* ── analyse : jours connus, échéances numérotées, placement sur la frise ── */
  function analyser(D,O){ const E=O.E, auj=String(D.date||isoD(new Date())).slice(0,10), l0=lundi(auj), deb=plus(l0,-7*SEM_AV), fin=plus(l0,7*SEM_AP+4);
    const TP=D.temps||{}, S=TP.semaine||{}, M=TP.mois||{}, conn={};
    (M.jours||[]).concat(S.jours||[]).forEach(j=>{ if(j&&j.iso) conn[String(j.iso).slice(0,10)]=j; });
    /* fenêtre des « jours sans heures » de l'app : les 10 derniers jours du lundi au vendredi avant aujourd'hui */
    const fen=new Set(); for(let i=1,n=0;n<10&&i<30;i++){ const x=plus(auj,-i), w=dt(x).getDay(); if(w===0||w===6) continue; n++; fen.add(x); }
    const sans=new Set((D.joursSans||[]).map(x=>String(x).slice(0,10)));
    const pj=(+S.prevu||0)/5;
    const place=iso=>{ if(!iso) return null; const f=pli(iso); return f<deb?'avant':f>fin?'apres':f; };

    /* mes tâches en retard (pour ne pas répéter le groupe « Tâches en retard » de l'app) */
    const mesRetard={}; const cle=(t,r)=>String(t)+'|'+(r||'');
    const items=[];
    (D.taches||[]).forEach(t=>{ const p=t.projet||{}, d=t.delai?String(t.delai).slice(0,10):null, ret=!!(d&&d<auj)||(!!t.retard&&!!d);
      const ref=p.id!=null?'p:'+p.id:'';
      if(ret){ const k=cle(t.sujet,ref); mesRetard[k]=(mesRetard[k]||0)+1; }
      items.push({sorte:'tache',date:d,t:t.sujet||'(sans objet)',s:[p.num,p.titre].filter(Boolean).join(' · ')||'sans projet',urgent:!!t.urgent,retard:ret,
        l:p.id!=null?' data-ref="p:'+E(p.id)+'"':' data-go="taches-encours"',pid:p.id!=null?String(p.id):null}); });
    const sansDate=[];
    (D.aTraiter||[]).forEach(g=>{ if(!g||g.k==='hm') return; const L=g.items||[], reste=[];
      if(g.k==='tr'){ L.forEach(x=>{ const k=cle(x.t,x.ref); if(mesRetard[k]>0){ mesRetard[k]--; return; } const d=dateDe(x.s);
          if(d) items.push({sorte:'equipe',date:d,t:x.t||'(sans objet)',s:String(x.s||'').replace(/\s*·?\s*échéance\s+\d{2}\.\d{2}\.\d{4}.*$/,''),retard:true,l:lien(x,g,E)});
          else reste.push(x); }); }
      else if(g.k==='fe'){ L.forEach(x=>{ const d=dateDe(x.s);
          if(d) items.push({sorte:'facture',date:d,t:x.t||'Facture',s:String(x.s||'').replace(/\s*·?\s*échue le\s+\d{2}\.\d{2}\.\d{4}.*$/,''),retard:true,l:lien(x,g,E)});
          else reste.push(x); }); }
      else if(g.k==='va'||g.k==='vp'||g.k==='cs'){ L.forEach(x=>{ const d=dateDe(x.s);
          if(d&&d<=auj) items.push({sorte:'attente',groupe:ATT_LIB[g.k]||g.t||'',date:d,t:x.t||'',s:String(x.s||'').replace(/\s*(envoyé\s+)?le\s+\d{2}\.\d{2}\.\d{4}/,'').trim(),l:lien(x,g,E)}); else reste.push(x); }); }
      else { sansDate.push(g); return; }
      if(reste.length) sansDate.push(Object.assign({},g,{items:reste,n:reste.length})); });

    /* rangement et numéros */
    const parDate=(a,b)=>String(a.date).localeCompare(String(b.date));
    const dep=items.filter(x=>(x.sorte==='tache'&&x.retard)||x.sorte==='facture').sort(parDate), eqp=items.filter(x=>x.sorte==='equipe').sort(parDate);
    const att=items.filter(x=>x.sorte==='attente').sort((a,b)=>String(a.date).localeCompare(String(b.date)));
    const ven=items.filter(x=>x.sorte==='tache'&&!x.retard&&x.date).sort((a,b)=>String(a.date).localeCompare(String(b.date))||(+b.urgent-+a.urgent));
    const sd=items.filter(x=>x.sorte==='tache'&&!x.date).sort((a,b)=>(+b.urgent-+a.urgent));
    let n=0;
    dep.concat(eqp).forEach(x=>{ x.n=++n; x.cl=x.sorte==='equipe'?'re':'r'; x.los=x.sorte==='facture'; const k=ecart(auj,x.date);
      x.rel=(x.sorte==='facture'?'échue depuis ':'en retard de ')+duree(Math.max(1,k)); x.relc='r'; });
    att.forEach(x=>{ x.n=++n; x.cl='a'; const k=ecart(auj,x.date); x.rel=k<=0?'depuis aujourd’hui':'depuis '+duree(k); x.relc=''; });
    ven.forEach(x=>{ x.n=++n; const k=ecart(x.date,auj); x.cl=k===0||x.urgent?'o':'n'; x.rel=k===0?'aujourd’hui':k===1?'demain':'dans '+duree(k); x.relc=k===0?'o':''; });
    sd.forEach(x=>{ x.n=null; x.cl='z'; x.rel='sans délai'; x.relc=''; });
    const SORTE={tache:'tâche',equipe:'tâche de l’équipe',facture:'facture échue',attente:'en attente'};
    dep.concat(eqp,att,ven).forEach(x=>{ x.pl=place(x.date); x.dTxt=O.dfr(x.date);
      x.ti=x.n+' · '+x.t+(x.s?' — '+x.s:'')+' · '+(x.sorte==='attente'?(x.groupe?x.groupe+', ':'')+'le ':SORTE[x.sorte]+', ')+x.dTxt+' ('+x.rel+')'; });
    sd.forEach(x=>{ x.pl=null; x.ti=x.t+(x.s?' — '+x.s:'')+' · sans délai'; });
    const parJour={}; dep.concat(eqp,att,ven).forEach(x=>{ if(!x.pl) return; (parJour[x.pl]=parJour[x.pl]||[]).push(x); });

    return {auj,l0,deb,fin,conn,fen,sans,pj,S,M,dep,eqp,att,ven,sd,sansDate,parJour,
      tachesProjet:items.filter(x=>x.sorte==='tache'&&x.pid&&x.date).reduce((m,x)=>{ (m[x.pid]=m[x.pid]||[]).push(x); return m; },{})}; }

  /* état d'un jour ouvré : ok (heures complètes), part (incomplet), vide (passé sans heure), cours (aujourd'hui, en cours), fut (à venir),
     fer (férié), saisi (des heures existent, montant non lu ici), inc (non lu) */
  function etatJour(iso,X,O){ const j=X.conn[iso], auj=X.auj; let k, h=null, prevu=j&&+j.prevu>0?+j.prevu:X.pj;
    if(j&&j.ferie) k='fer';
    else if(iso>auj) k='fut';
    else if(j){ h=+j.h||0; k=h>0?(h+0.005>=prevu?'ok':iso===auj?'cours':'part'):(iso===auj?'cours':'vide'); }
    else if(X.sans.has(iso)) k='vide';
    else if(X.sans.size&&X.fen.has(iso)) k='saisi';
    else if(iso===auj) k='cours';
    else k='inc';
    const LIB={ok:'heures complètes',part:'heures incomplètes',vide:'aucune heure saisie',cours:'aujourd’hui',fut:'à venir',fer:'jour férié',
      saisi:'des heures sont saisies',inc:'heures non affichées ici'};
    let ti=LIB[k]; if(h!=null&&(k==='ok'||k==='part'||k==='cours')) ti=O.H(h)+' h saisies'+(prevu?' sur '+O.H(prevu)+' h prévues':'');
    return {k,h,prevu,ti}; }

  /* ── repère numéroté ── */
  function repere(x,E){ const inner=x.n==null?'–':E(x.n);
    return '<span class="k6-m '+x.cl+(x.los?' los':'')+'"'+(x.n!=null?' data-k6n="'+E(x.n)+'"':'')+x.l+' title="'+E(x.ti)+'" role="link" tabindex="0">'
      +(x.los?'<span>'+inner+'</span>':inner)+'</span>'; }

  /* ── un jour de la frise ── */
  function jourHtml(iso,X,O){ const E=O.E, d=dt(iso), e=etatJour(iso,X,O), marks=X.parJour[iso]||[];
    const pct=e.h!=null?(e.prevu>0?Math.min(100,e.h/e.prevu*100):(e.h>0?100:0)):0;
    let jauge='';
    if(e.k==='fer') jauge='<em class="fe">férié</em>';
    else if(e.k==='inc') jauge='';
    else jauge='<span class="p '+e.k+'">'+(e.h!=null&&e.h>0?'<i class="b'+(e.h>e.prevu+0.005&&e.prevu>0?' sup':'')+'" style="height:'+pct.toFixed(1)+'%"></i>':'')
      +(e.k==='saisi'?O.svg('check'):'')+'</span>'
      +(e.h!=null&&e.h>0?'<em class="jv">'+E(O.H(e.h).replace(/\.00$/,''))+'</em>':'');
    const titre=jourNom(iso,O)+' — '+e.ti+(marks.length?' · '+O.pl(marks.length,'échéance'):'')+' · ouvrir la feuille d’heures de ce jour';
    return '<div class="k6-j e-'+e.k+(iso===X.auj?' auj':'')+'" data-go="h-saisie" data-arg="jour:'+E(iso)+'" title="'+E(titre)+'">'
      +'<div class="jt" data-go="h-saisie" data-arg="jour:'+E(iso)+'" role="link" tabindex="0"><span>'+E(JL[d.getDay()])+'</span><b>'+E(d.getDate())+'</b></div>'
      +'<div class="jh">'+jauge+'</div>'
      +'<div class="jm">'+marks.slice(0,PAR_JOUR).map(x=>repere(x,E)).join('')
        +(marks.length>PAR_JOUR?'<span class="k6-pl" data-k6voir="'+E(iso)+'" title="'+E(O.pl(marks.length-PAR_JOUR,'autre échéance','autres échéances')+' ce jour-là : voir la liste')+'" role="link" tabindex="0">+'+(marks.length-PAR_JOUR)+'</span>':'')
      +'</div></div>'; }

  /* ── une semaine ── */
  function semaineHtml(w,X,D,O){ const E=O.E, l=plus(X.l0,7*w), jours=[0,1,2,3,4].map(i=>plus(l,i)), v=plus(l,4), d1=dt(l), d5=dt(v);
    const rang=d1.getMonth()===d5.getMonth()?d1.getDate()+'–'+d5.getDate()+' '+MC[d5.getMonth()]:d1.getDate()+' '+MC[d1.getMonth()]+' – '+d5.getDate()+' '+MC[d5.getMonth()];
    const nM=jours.reduce((s,iso)=>s+(X.parJour[iso]||[]).length,0);
    let tot='', tc='';
    if(w===0){ tot=O.H(X.S.h||0)+' / '+O.H(X.S.prevu||0)+' h'; const ap=jours.filter(iso=>iso<X.auj&&etatJour(iso,X,O).k==='vide').length; if(ap) tc=' r'; }
    else if(w>0) tot=nM?O.pl(nM,'échéance'):'rien de prévu';
    else { const ES=jours.map(iso=>etatJour(iso,X,O)), tous=jours.every(iso=>X.conn[iso]), nV=ES.filter(e=>e.k==='vide').length, nS=ES.filter(e=>e.k==='saisi'||e.k==='ok'||e.k==='part').length;
      if(nV) tot=nV+' j. sans heure'; else if(tous) tot=O.H(somme(jours,iso=>X.conn[iso].h))+' h'; else if(nS) tot=O.pl(nS,'jour saisi','jours saisis'); else tot='—';
      if(nV) tc=' r'; }
    const we=w===0&&dt(X.auj).getDay()%6===0;          /* aujourd'hui = samedi ou dimanche : bande jaune après vendredi */
    return '<div class="k6-sem'+(w===0?' cur':w<0?' pas':' fut')+(we?' k6-swe':'')+'">'
      +'<div class="sh" data-go="h-saisie" data-arg="jour:'+E(l)+'" role="link" tabindex="0" title="'+E('Semaine '+semNo(l)+', du '+O.dfr(l)+' au '+O.dfr(v)+' · ouvrir la feuille d’heures')+'">'
        +'<b>S'+E(semNo(l))+(w===0?'<i> · cette semaine</i>':'')+'</b><span>'+E(rang)+'</span><em class="t'+tc+'">'+E(tot)+'</em></div>'
      +'<div class="sj'+(we?' avec-we':'')+'">'+jours.map(iso=>jourHtml(iso,X,O)).join('')
        +(we?'<div class="k6-we" title="'+E('Aujourd’hui, '+jourNom(X.auj,O))+'"><span>auj.</span></div>':'')+'</div></div>'; }

  /* ── colonnes « Plus tôt » / « Plus tard » ── */
  function bordHtml(cote,X,O){ const E=O.E, L=X.parJour[cote]||[], av=cote==='avant';
    const nR=L.filter(x=>x.cl==='r'||x.cl==='re').length, nA=L.filter(x=>x.cl==='a').length, nV=L.length-nR-nA;
    const det=[nR?nR+' en retard':'',nA?nA+' en attente':'',nV?nV+' à venir':''].filter(Boolean);
    const resume=av?(!L.length?'rien en retard':det.length>1?O.pl(L.length,'élément'):det[0]):(L.length?O.pl(L.length,'échéance'):'rien de prévu');
    return '<div class="k6-bord '+(av?'av':'ap')+'">'
      +'<div class="sh"><b>'+(av?'Plus tôt':'Plus tard')+'</b><span>'+E(av?'avant le '+dCourt(X.deb):'après le '+dCourt(X.fin))+'</span>'
        +'<em class="t'+(av&&nR?' r':'')+'"'+(det.length>1?' title="'+E(det.join(', '))+'"':'')+'>'+E(resume)+'</em></div>'
      +'<div class="bm">'+L.slice(0,PAR_BORD).map(x=>repere(x,E)).join('')
        +(L.length>PAR_BORD?'<span class="k6-pl" data-k6voir="'+cote+'" role="link" tabindex="0" title="Voir la liste">+'+(L.length-PAR_BORD)+'</span>':'')
        +(L.length?'':'<span class="vd">—</span>')+'</div></div>'; }

  /* ── ligne de la liste des échéances ── */
  function ligne(x,E,cache){ return '<div class="k6-e'+(cache?' k6-cache':'')+'"'+(x.n!=null?' data-k6n="'+E(x.n)+'"':'')+(x.pl?' data-k6d="'+E(x.pl)+'"':'')+x.l+' title="'+E(x.ti)+'">'
      +repere(Object.assign({},x,{l:''}),E)
      +'<div class="t"><b>'+E(x.t)+(x.urgent?'<span class="k6-urg">Urgent</span>':'')+'</b><span>'+E([x.sorte==='facture'?'facture échue':x.sorte==='attente'?x.groupe:'',x.s].filter(Boolean).join(' · '))+'</span></div>'
      +'<div class="d'+(x.relc?' '+x.relc:'')+'"><b>'+E(x.date?x.dTxt:'—')+'</b><span>'+E(x.rel)+'</span></div></div>'; }
  function bloc(titre,L,E,cls,vide){ if(!L.length) return vide?'<div class="k6-bl"><div class="bt">'+titre+'<i>0</i></div><div class="k6-vide">'+vide+'</div></div>':'';
    const plusN=L.length-LISTE_MAX, lib='… et '+plusN+' '+(plusN>1?'autres':'autre');
    return '<div class="k6-bl"><div class="bt'+(cls?' '+cls:'')+'">'+titre+'<i>'+L.length+'</i></div>'
      +L.map((x,i)=>ligne(x,E,i>=LISTE_MAX)).join('')
      +(plusN>0?'<button class="k6-more" type="button" data-k6plus data-lib="'+E(lib)+'">'+E(lib)+'</button>':'')+'</div>'; }

  /* ── groupe « à suivre, sans date » ── */
  function groupe(g,O){ const E=O.E, L=g.items||[], n=g.n||L.length, c=g.k==='sv'?(/échec/i.test(g.t||'')?'r':'o'):COUL[g.k]||'';
    return '<div class="k6-g">'
      +'<div class="gh"'+(g.go?' data-go="'+E(g.go)+'" role="link" tabindex="0"':'')+' title="'+E(g.t||'')+'">'+O.svg(g.ico||'info')+'<b>'+E(g.t||'À traiter')+'</b><span class="n'+(c?' '+c:'')+'">'+E(n)+'</span></div>'
      +L.slice(0,GRP_MAX).map(x=>'<div class="gi"'+lien(x,g,E)+' title="'+E([x.t,x.s].filter(Boolean).join(' — '))+'"><b>'+E(x.t||'')+'</b>'+(x.s?'<span>'+E(x.s)+'</span>':'')+'</div>').join('')
      +(n>GRP_MAX?'<div class="gm"'+(g.go?' data-go="'+E(g.go)+'"':'')+'>… et '+(n-GRP_MAX)+' '+(n-GRP_MAX>1?'autres':'autre')+'</div>':'')+'</div>'; }

  /* ── projets : liste compacte avec une bande des mêmes six semaines ── */
  function bande(p,X,O){ const E=O.E, tot=7*(SEM_AV+SEM_AP+1), pos=iso=>Math.max(0,Math.min(100,(ecart(iso,X.deb)+0.5)/tot*100)).toFixed(2);
    let s='', ti=p.derniere?'Ma dernière saisie : '+O.dfr(p.derniere):'Pas encore de saisie';
    for(let w=1;w<SEM_AV+SEM_AP+1;w++) s+='<i class="sp" style="left:'+(w*7/tot*100).toFixed(2)+'%"></i>';
    s+='<i class="aj" style="left:'+pos(X.auj)+'%"></i>';
    if(p.derniere){ const k=ecart(p.derniere,X.deb); if(k<0) s+='<i class="av"></i>'; else if(k<tot) s+='<i class="ds" style="left:'+pos(p.derniere)+'%"></i>'; }
    (X.tachesProjet[String(p.id)]||[]).forEach(t=>{ const k=ecart(t.date,X.deb); if(k>=0&&k<tot){ s+='<i class="tk '+(t.retard?'r':'n')+'" style="left:'+pos(t.date)+'%"></i>'; ti+=' · tâche le '+O.dfr(t.date); } });
    return '<span class="k6-bd" title="'+E(ti)+'">'+s+'</span>'; }
  function projet(p,X,O,cache){ const E=O.E;
    return '<div class="k6-p'+(cache?' k6-cache':'')+'" data-ref="p:'+E(p.id)+'" title="'+E([p.num,p.titre,p.mo,p.phase].filter(Boolean).join(' · '))+'">'
      +'<span class="num">'+E(p.num||'—')+'</span>'
      +'<div class="t"><b>'+E(p.titre||'(sans titre)')+'</b><span>'+E([p.mo,p.phase].filter(Boolean).join(' · ')||'—')+'</span></div>'
      +'<span class="h'+(+p.h30>0?'':' z')+'">'+(+p.h30>0?E(O.H(p.h30))+' h':'—')+'</span>'
      +bande(p,X,O)
      +'<span class="dd">'+E(p.derniere?O.rel(dt(p.derniere)):'aucune saisie')+'</span></div>'; }

  function rendre(D,O){ const E=O.E, X=analyser(D,O), moi=D.moi||{}, slots=D.slots||[], aSlot=s=>slots.indexOf(s)>=0;
    /* jours de la frise et compteurs */
    const joursFrise=[]; for(let w=-SEM_AV;w<=SEM_AP;w++) for(let i=0;i<5;i++) joursFrise.push(plus(X.l0,7*w+i));
    const vides=joursFrise.filter(iso=>iso<X.auj&&etatJour(iso,X,O).k==='vide'), nVide=vides.length;
    const nDep=X.dep.length+X.eqp.length, nAtt=X.att.length, venFrise=X.ven.filter(x=>x.pl&&x.pl!=='apres').length, nVen=X.ven.length;
    const nFact=X.dep.filter(x=>x.sorte==='facture').length, nEq=X.eqp.length, nTDep=X.dep.length-nFact;
    const S=X.S||{}, M=X.M||{};

    /* phrase-bilan */
    const parts=[];
    if(nVide) parts.push('<b class="r">'+E(O.pl(nVide,'jour sans heure','jours sans heures'))+'</b>');
    const nDm=X.dep.length; if(nDm) parts.push('<b class="r">'+E(nDm+' '+(nDm>1?'échéances dépassées':'échéance dépassée'))+'</b>');
    if(X.eqp.length) parts.push('<b class="r">'+E(O.pl(X.eqp.length,'tâche de l’équipe en retard','tâches de l’équipe en retard'))+'</b>');
    if(nAtt) parts.push('<b>'+E(nAtt+' '+(nAtt>1?'éléments':'élément')+' en attente')+'</b>');
    parts.push(venFrise?'<b>'+E(O.pl(venFrise,'échéance'))+'</b> d’ici le '+E(dLong(X.fin)):'aucune échéance prévue d’ici le '+E(dLong(X.fin)));
    const connu=joursFrise.some(iso=>iso<X.auj&&/^(ok|part|saisi)$/.test(etatJour(iso,X,O).k));
    /* « En bref » et non « sur ces six semaines » : les échéances dépassées et les attentes comptent aussi ce qui est plus ancien (colonne « Plus tôt ») */
    const phrase=(nVide||nDep||nAtt)?'En bref : '+et(parts)+'.':'En bref : '+(connu?'heures à jour, ':'')+'rien en retard, '+parts[parts.length-1]+'.';

    const tete='<header class="k6-tete"><div class="k6-sal"><div class="lb">Cockpit · échéancier</div><h2>'+E(D.bonjour||'Bonjour')+(moi.prenom?' '+E(moi.prenom):'')+'</h2></div>'
      +'<div class="k6-aj"><b>'+E(D.dateLib||jourNom(X.auj,O))+'</b><span>'+E(['semaine '+(D.semaineNo||semNo(X.auj)),String(D.moisLib||'').toLowerCase()].filter(Boolean).join(' · '))+'</span></div></header>'
      +'<p class="k6-phrase">'+phrase+'</p>'
      +'<div class="k6-acts">'+(aSlot('actions')?'<div data-slot="actions"></div>':'')+'</div>';

    /* frise */
    const frise='<section class="k6-fr"><div class="k6-h"><h3>Échéancier</h3><span class="n">'+E(dLong(X.deb)+' – '+dLong(X.fin))+'</span>'
        +'<span class="a" data-go="h-saisie">Ma feuille d’heures</span><span class="a" data-go="taches-encours">Mes tâches</span></div>'
      +'<div class="k6-frise-w"><div class="k6-frise">'+bordHtml('avant',X,O)
        +[...Array(SEM_AV+SEM_AP+1).keys()].map(i=>semaineHtml(i-SEM_AV,X,D,O)).join('')
        +bordHtml('apres',X,O)+'</div></div>'
      /* légende qui compte */
      +'<div class="k6-leg">'
        +'<span class="li"'+(nVide?' data-go="h-saisie" data-arg="jour:'+E(vides[0])+'" role="link" tabindex="0" title="Ouvrir le plus ancien jour sans heure"':'')+'><i class="lg vide"></i>Jour sans heure <b'+(nVide?' class="r"':'')+'>'+nVide+'</b></span>'
        +'<span class="li" data-go="h-rapport" role="link" tabindex="0" title="Rapport des heures"><i class="lg bar"></i>Heures <b>'+E(O.H(S.h||0))+' / '+E(O.H(S.prevu||0))+' h</b> cette semaine · <b>'
          +E(O.H(M.h||0))+' / '+E(O.H(M.prevu||0))+' h</b> '+E(M.lib?'en '+String(M.lib).replace(/\s+\d{4}$/,'').toLowerCase():'ce mois')+'</span>'
        +'<span class="li"><i class="k6-m r sm"></i>Échéance dépassée <b'+(nTDep?' class="r"':'')+'>'+nTDep+'</b></span>'
        +(nEq?'<span class="li"><i class="k6-m re sm"></i>Tâche de l’équipe en retard <b class="r">'+nEq+'</b></span>':'')
        +(nFact?'<span class="li"><i class="k6-m r los sm"></i>Facture échue <b class="r">'+nFact+'</b></span>':'')
        +(nAtt?'<span class="li"><i class="k6-m a sm"></i>En attente <b>'+nAtt+'</b></span>':'')
        +'<span class="li"><i class="k6-m n sm"></i>À venir <b>'+nVen+'</b></span>'
        +'<span class="li"><i class="lg aj"></i>Aujourd’hui</span>'
      +'</div></section>';

    /* liste des échéances */
    const nTot=nDep+nAtt+nVen+X.sd.length, depMoi=X.dep.length||!nEq;
    const liste='<div class="k6-col"><div class="k6-h"><h3>Échéances</h3><span class="n">'+(nTot?E(O.pl(nTot,'élément')):'')+'</span>'
        +'<span class="a" data-go="taches-encours">Toutes mes tâches</span></div>'
      +(nTot?(depMoi?bloc(nEq?'Mes échéances dépassées':'Dépassées',X.dep,E,'r','Rien en retard.'):'')
          +bloc('Tâches de l’équipe en retard',X.eqp,E,'r')
          +bloc('En attente d’une réponse',X.att,E,'')
          +bloc('À venir',X.ven,E,'','Aucune échéance à venir.')
          +bloc('Sans délai',X.sd,E,'')
        :'<div class="k6-vide">Aucune échéance : ni tâche, ni facture, ni validation en attente.</div>')
      +(X.sansDate.length?'<div class="k6-sd"><div class="k6-h k6-h2"><h3>À suivre, sans date</h3><span class="n">'+E(O.pl(somme(X.sansDate,g=>g.n||(g.items||[]).length),'élément'))+'</span></div>'
          +'<div class="k6-sdg">'+X.sansDate.map(g=>groupe(g,O)).join('')+'</div></div>':'')
      +'</div>';

    /* projets */
    const P=D.projets||[], plusP=P.length-PROJ_MAX, libP='… et '+plusP+' '+(plusP>1?'autres':'autre');
    const projets='<div class="k6-col k6-bl"><div class="k6-h"><h3>Mes projets en cours</h3><span class="n">'+P.length+'</span><span class="a" data-go="nx-mesprojets">Mes projets</span></div>'
      +(P.length?'<div class="k6-p k6-ph"><span>N°</span><span>Projet</span><span class="h">30 jours</span><span class="k6-bdh">sur la frise</span><span class="dd">dernière saisie</span></div>'
          +P.map((p,i)=>projet(p,X,O,i>=PROJ_MAX)).join('')
          +(plusP>0?'<button class="k6-more" type="button" data-k6plus data-lib="'+E(libP)+'">'+E(libP)+'</button>':'')
        :'<div class="k6-vide">Aucun projet en cours ne vous est attribué.</div>')+'</div>';

    /* cartes propres au profil (blocs vivants de l'app) et carte des projets */
    const bas=['equipe','semaines12','factures','favoris'].filter(aSlot);
    return '<div class="k6">'+tete+frise
      +'<section class="k6-bas">'+liste+projets+'</section>'
      +(bas.length?'<section class="k6-cartes">'+bas.map(s=>'<div data-slot="'+s+'"></div>').join('')+'</section>':'')
      +(aSlot('carte')?'<div class="k6-carte"><div data-slot="carte"></div></div>':'')+'</div>'; }

  function apres(box,D,O){
    /* sans la rangée d'actions de l'app : barre minimale ; emplacements restés vides retirés */
    const ac=box.querySelector('.k6-acts'); if(ac&&!ac.querySelector('.acts')){ const S=n=>(O&&O.svg&&O.svg(n))||'';
      ac.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'; }
    box.querySelectorAll('.k6-cartes,.k6-carte').forEach(w=>{ if(!w.children.length) w.remove(); });
    /* repère ↔ ligne de la liste */
    const allumer=(n,on)=>{ if(n==null||n==='') return; box.querySelectorAll('[data-k6n="'+n+'"]').forEach(x=>x.classList.toggle('k6-hl',on)); };
    const cible=e=>{ const t=e.target&&e.target.closest?e.target.closest('[data-k6n]'):null; return t&&box.contains(t)?t:null; };
    box.addEventListener('mouseover',e=>{ const t=cible(e); if(t) allumer(t.dataset.k6n,true); });
    box.addEventListener('mouseout',e=>{ const t=cible(e); if(t) allumer(t.dataset.k6n,false); });
    box.addEventListener('focusin',e=>{ const t=cible(e); if(t) allumer(t.dataset.k6n,true); });
    box.addEventListener('focusout',e=>{ const t=cible(e); if(t) allumer(t.dataset.k6n,false); });
    /* listes raccourcies dépliées sur place */
    const ouvrir=(bl,on)=>{ if(!bl) return; bl.classList.toggle('k6-ouvert',on); const b=bl.querySelector(':scope>[data-k6plus]'); if(b) b.textContent=on?'Réduire la liste':b.dataset.lib; };
    box.querySelectorAll('[data-k6plus]').forEach(b=>b.addEventListener('click',e=>{ e.stopPropagation(); const bl=b.closest('.k6-bl'); ouvrir(bl,!bl.classList.contains('k6-ouvert')); }));
    /* « +n » d'un jour ou d'un bout de la frise : montre ces lignes dans la liste */
    box.querySelectorAll('[data-k6voir]').forEach(b=>b.addEventListener('click',e=>{ e.stopPropagation(); e.preventDefault();
      const L=[...box.querySelectorAll('.k6-e[data-k6d="'+b.dataset.k6voir+'"]')]; if(!L.length) return;
      L.forEach(x=>{ if(x.classList.contains('k6-cache')) ouvrir(x.closest('.k6-bl'),true); x.classList.add('k6-hl'); });
      try{ L[0].scrollIntoView({block:'center',behavior:'smooth'}); }catch(_){ L[0].scrollIntoView(); }
      setTimeout(()=>L.forEach(x=>x.classList.remove('k6-hl')),2400); }));
    /* clavier : Entrée / Espace ouvrent un élément « lien » */
    box.addEventListener('keydown',e=>{ const t=e.target; if((e.key==='Enter'||e.key===' ')&&t&&t.getAttribute&&t.getAttribute('role')==='link'){ e.preventDefault(); t.click(); } });
    /* frise plus large que la zone : aujourd'hui au milieu */
    const fw=box.querySelector('.k6-frise-w'), aj=box.querySelector('.k6-j.auj,.k6-we');
    if(fw&&aj&&fw.scrollWidth>fw.clientWidth+2){ const r=aj.getBoundingClientRect(), r0=fw.getBoundingClientRect(); fw.scrollLeft+=Math.round(r.left-r0.left-fw.clientWidth/2); } }

  const css=`
.sgckp-v6{color:var(--s-noir)}
.sgckp-v6 .k6-tete{display:flex;align-items:flex-end;justify-content:space-between;gap:8px 30px;flex-wrap:wrap;border-top:2px solid var(--s-noir);padding:14px 0 0}
.sgckp-v6 .k6-sal .lb{font-size:11px;font-weight:700;color:var(--s-gris)}
.sgckp-v6 .k6-sal h2{margin:3px 0 0;font-size:28px;line-height:1.1;font-weight:700}
.sgckp-v6 .k6-aj{text-align:right;display:flex;flex-direction:column;gap:3px}
.sgckp-v6 .k6-aj b{font-size:15px;font-weight:700}
.sgckp-v6 .k6-aj span{font-size:12px;color:var(--s-gris);font-weight:300}
.sgckp-v6 .k6-phrase{margin:10px 0 0;font-size:14px;font-weight:300;line-height:1.45;max-width:920px}
.sgckp-v6 .k6-phrase b{font-weight:700}
.sgckp-v6 .k6-phrase b.r{color:var(--s-rouge)}
.sgckp-v6 .k6-acts{margin:14px 0 30px;padding:6px 0;border-top:1px solid var(--s-filet);border-bottom:1px solid var(--s-filet)}
.sgckp-v6 .k6-acts .acts{display:flex;flex-direction:row;flex-wrap:wrap;align-items:center;gap:2px 0;margin:0}
.sgckp-v6 .k6-acts .nx-btn{height:32px;border:0;background:none;padding:0 12px;font-size:12.5px;font-weight:700;color:var(--s-noir);border-left:1px solid var(--s-filet);justify-content:center}
.sgckp-v6 .k6-acts .nx-btn:first-child{border-left:0}
.sgckp-v6 .k6-acts .nx-btn svg{width:16px;height:16px;color:var(--s-nuit)}
.sgckp-v6 .k6-acts .nx-btn:hover{background:var(--s-jaune3)}
.sgckp-v6 .k6-acts .nx-btn.pri{background:var(--s-nuit);color:#fff;border-left:0}
.sgckp-v6 .k6-acts .nx-btn.pri svg{color:#fff}
.sgckp-v6 .k6-acts .nx-btn.pri:hover{background:var(--s-nuit2)}
.sgckp-v6 .k6-acts .nx-btn[data-fn="pal"]{margin-left:auto;border-left:0}
.sgckp-v6 .k6-acts .nx-kbd{margin-left:8px!important}

.sgckp-v6 .k6-h{display:flex;align-items:baseline;gap:6px 14px;flex-wrap:wrap;border-top:2px solid var(--s-noir);padding:9px 0;border-bottom:1px solid var(--s-filet)}
.sgckp-v6 .k6-h h3{margin:0;font-size:15px;font-weight:700}
.sgckp-v6 .k6-h .n{font-size:12px;font-weight:300;color:var(--s-gris)}
.sgckp-v6 .k6-h .a{font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;border-bottom:1.5px solid var(--s-nuit)}
.sgckp-v6 .k6-h .n{margin-right:auto}
.sgckp-v6 .k6-h .a:hover{background:var(--s-jaune)}
.sgckp-v6 .k6-vide{padding:14px 4px;color:var(--s-gris);font-size:12.5px;font-weight:300}

/* frise */
.sgckp-v6 .k6-frise-w{position:relative;overflow-x:auto;border-bottom:1px solid var(--s-noir)}
.sgckp-v6 .k6-frise{display:flex;align-items:stretch;min-width:900px}
.sgckp-v6 .sh{height:64px;box-sizing:border-box;padding:7px 8px 6px;border-bottom:1px solid var(--s-filet);overflow:hidden;cursor:pointer;outline-offset:-2px}
.sgckp-v6 .sh b{display:block;font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v6 .sh b i{font-style:normal;font-weight:400;color:var(--s-nuit)}
.sgckp-v6 .sh span{display:block;font-size:11px;color:var(--s-gris);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}
.sgckp-v6 .sh em{display:block;font-style:normal;font-size:11px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:3px}
.sgckp-v6 .sh em.r{color:var(--s-rouge)}
.sgckp-v6 .sh:hover{background:var(--s-jaune3)}
.sgckp-v6 .sh:focus-visible{outline:2px solid var(--s-nuit)}
.sgckp-v6 .k6-sem{flex:1 1 0;min-width:112px;display:flex;flex-direction:column;border-left:1px solid var(--s-gris2)}
.sgckp-v6 .k6-sem.k6-swe{min-width:126px}   /* sans largeur minimale, la bande du week-end débordait sur la semaine suivante */
.sgckp-v6 .k6-sem.cur>.sh{background:var(--s-nuit3)}
.sgckp-v6 .k6-sem.cur>.sh:hover{background:var(--s-jaune3)}
.sgckp-v6 .k6-sem.pas .k6-j .jt b{color:var(--s-gris)}
.sgckp-v6 .sj{flex:1 1 auto;display:grid;grid-template-columns:repeat(5,minmax(22px,1fr))}
.sgckp-v6 .sj.avec-we{grid-template-columns:repeat(5,minmax(22px,1fr)) 14px}
.sgckp-v6 .k6-j{position:relative;min-width:0;display:flex;flex-direction:column;border-left:1px solid var(--s-filet);padding:0 0 8px;cursor:pointer}
.sgckp-v6 .k6-j:first-child{border-left:0}
.sgckp-v6 .k6-j>*{position:relative;z-index:1}
.sgckp-v6 .k6-j:hover{background:var(--s-jaune3)}
.sgckp-v6 .k6-j.auj::before{content:'';position:absolute;top:0;bottom:0;left:50%;width:4px;margin-left:-2px;background:var(--s-jaune);z-index:0}
.sgckp-v6 .k6-j .jt{height:34px;display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1.05;outline-offset:-2px}
.sgckp-v6 .k6-j .jt span{font-size:10px;font-weight:700;color:var(--s-gris)}
.sgckp-v6 .k6-j .jt b{font-size:13px;font-weight:700}
.sgckp-v6 .k6-j .jt:focus-visible{outline:2px solid var(--s-nuit)}
.sgckp-v6 .k6-j.auj .jt{background:var(--s-jaune)}
.sgckp-v6 .k6-j.auj .jt span,.sgckp-v6 .k6-sem.pas .k6-j.auj .jt b{color:var(--s-noir)}
.sgckp-v6 .k6-j .jh{height:50px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:2px;border-bottom:1px solid var(--s-filet);padding:0 0 4px}
.sgckp-v6 .k6-j .jh .p{position:relative;width:12px;height:38px;box-sizing:border-box;border:1px solid var(--s-gris3);background:#fff;display:flex;align-items:center;justify-content:center}
.sgckp-v6 .k6-j .jh .p .b{position:absolute;left:-1px;right:-1px;bottom:-1px;background:var(--s-nuit)}
.sgckp-v6 .k6-j .jh .p .b.sup{border-top:3px solid var(--s-noir)}
.sgckp-v6 .k6-j .jh .p.vide{border:2px solid var(--s-rouge)}
.sgckp-v6 .k6-j .jh .p.fut{border-style:dashed;background:none}
.sgckp-v6 .k6-j .jh .p.part .b{background:var(--s-nuit2)}
.sgckp-v6 .k6-j .jh .p.cours{border-color:var(--s-nuit)}
.sgckp-v6 .k6-j .jh .p.saisi{border-color:var(--s-nuit2)}
.sgckp-v6 .k6-j .jh .p.saisi svg{width:10px;height:10px;color:var(--s-nuit2);stroke-width:3}
.sgckp-v6 .k6-j .jh .jv{display:none;font-style:normal;font-size:10px;font-weight:700;line-height:1;white-space:nowrap}
.sgckp-v6 .k6-j .jh .fe{font-style:normal;font-size:9.5px;color:var(--s-gris);writing-mode:vertical-rl;transform:rotate(180deg);margin-bottom:4px}
.sgckp-v6 .k6-j.e-fer{background:var(--s-fond)}
.sgckp-v6 .k6-j.e-inc .jh{border-bottom-style:dotted}
.sgckp-v6 .k6-j .jm{display:flex;flex-direction:column;align-items:center;gap:3px;padding-top:7px;min-height:66px}
.sgckp-v6 .k6-we{position:relative;background:var(--s-jaune);border-left:1px solid var(--s-filet)}
.sgckp-v6 .k6-we span{position:absolute;top:6px;left:50%;writing-mode:vertical-rl;transform:translateX(-50%) rotate(180deg);font-size:9.5px;font-weight:700;white-space:nowrap}
.sgckp-v6 .k6-bord{flex:0 0 120px;display:flex;flex-direction:column;background:var(--s-fond);min-width:0}
.sgckp-v6 .k6-bord.ap{border-left:1px solid var(--s-gris2)}
.sgckp-v6 .k6-bord .sh{cursor:default}
.sgckp-v6 .k6-bord .sh:hover{background:none}
.sgckp-v6 .k6-bord .bm{display:flex;flex-wrap:wrap;gap:4px;align-content:flex-start;padding:12px 8px}
.sgckp-v6 .k6-bord .vd{color:var(--s-gris2);font-size:12px}
.sgckp-v6 .k6-pl{font-size:10.5px;font-weight:700;color:var(--s-nuit);cursor:pointer;line-height:18px;padding:0 2px;outline-offset:1px}
.sgckp-v6 .k6-pl:hover{background:var(--s-jaune)}

/* repères */
.sgckp-v6 .k6-m{display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;min-width:18px;height:18px;padding:0 3px;box-sizing:border-box;font-size:10.5px;font-weight:700;font-style:normal;line-height:1;cursor:pointer;background:var(--s-nuit);color:#fff;border:1.5px solid var(--s-nuit);outline-offset:1px}
.sgckp-v6 .k6-m.r{background:var(--s-rouge);border-color:var(--s-rouge)}
.sgckp-v6 .k6-m.o{background:var(--s-orange);border-color:var(--s-orange);color:var(--s-noir)}
.sgckp-v6 .k6-m.re{background:#fff;color:var(--s-rouge);border-color:var(--s-rouge)}
.sgckp-v6 .k6-m.a{background:#fff;color:var(--s-noir);border-color:var(--s-noir)}
.sgckp-v6 .k6-m.z{background:#fff;color:var(--s-gris);border-color:var(--s-gris3);cursor:default}
.sgckp-v6 .k6-m.los{width:14px;min-width:14px;height:14px;padding:0;margin:2px;transform:rotate(45deg)}
.sgckp-v6 .k6-m.los>span{transform:rotate(-45deg);font-size:9.5px}
.sgckp-v6 .k6-m.sm{width:12px;min-width:12px;height:12px;padding:0;cursor:default}
.sgckp-v6 .k6-m.los.sm{width:10px;min-width:10px;height:10px}
.sgckp-v6 .k6-m:focus-visible{outline:2px solid var(--s-noir)}
.sgckp-v6 .k6-m.k6-hl{outline:2px solid var(--s-noir)}

/* légende qui compte */
.sgckp-v6 .k6-leg{display:flex;flex-wrap:wrap;align-items:center;gap:6px 22px;padding:11px 0 0;font-size:12px}
.sgckp-v6 .k6-leg .li{display:inline-flex;align-items:center;gap:7px;white-space:nowrap}
.sgckp-v6 .k6-leg .li[role=link]{cursor:pointer}
.sgckp-v6 .k6-leg .li[role=link]:hover{background:var(--s-jaune3)}
.sgckp-v6 .k6-leg b{font-weight:700}
.sgckp-v6 .k6-leg b.r{color:var(--s-rouge)}
.sgckp-v6 .k6-leg .lg{display:inline-block;box-sizing:border-box;flex:0 0 auto}
.sgckp-v6 .k6-leg .lg.vide{width:10px;height:14px;border:2px solid var(--s-rouge)}
.sgckp-v6 .k6-leg .lg.bar{width:10px;height:14px;border:1px solid var(--s-gris3);position:relative}
.sgckp-v6 .k6-leg .lg.bar::after{content:'';position:absolute;left:-1px;right:-1px;bottom:-1px;height:60%;background:var(--s-nuit)}
.sgckp-v6 .k6-leg .lg.aj{width:4px;height:16px;background:var(--s-jaune);border:1px solid var(--s-gris3)}

/* liste des échéances et projets */
.sgckp-v6 .k6-bas{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:30px 30px;margin:40px 0 0;align-items:start}
.sgckp-v6 .k6-col{min-width:0}
.sgckp-v6 .k6-bl .bt{display:flex;align-items:center;gap:8px;font-size:11.5px;font-weight:700;color:var(--s-gris);padding:14px 4px 6px;border-bottom:1px solid var(--s-filet)}
.sgckp-v6 .k6-bl .bt i{font-style:normal;font-weight:700;color:var(--s-noir)}
.sgckp-v6 .k6-bl .bt.r,.sgckp-v6 .k6-bl .bt.r i{color:var(--s-rouge)}
.sgckp-v6 .k6-e{display:grid;grid-template-columns:24px minmax(0,1fr) auto;align-items:center;gap:4px 12px;padding:8px 4px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v6 .k6-e:hover,.sgckp-v6 .k6-e.k6-hl{background:var(--s-jaune3)}
.sgckp-v6 .k6-e.k6-hl{outline:2px solid var(--s-noir);outline-offset:-2px}
.sgckp-v6 .k6-e .t{min-width:0}
.sgckp-v6 .k6-e .t>b{display:block;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v6 .k6-e .t>span{display:block;font-size:11.5px;color:var(--s-gris);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:2px}
.sgckp-v6 .k6-e .d{text-align:right;font-size:12.5px;white-space:nowrap}
.sgckp-v6 .k6-e .d b{font-weight:700}
.sgckp-v6 .k6-e .d span{display:block;font-size:11px;color:var(--s-gris);margin-top:2px}
.sgckp-v6 .k6-e .d.r b,.sgckp-v6 .k6-e .d.r span{color:var(--s-rouge)}
.sgckp-v6 .k6-e .d.o span{color:var(--s-orange);font-weight:700}
.sgckp-v6 .k6-urg{display:inline-block;font-size:10.5px;font-weight:700;color:var(--s-rouge);border:1.5px solid var(--s-rouge);padding:0 4px;margin-left:8px;vertical-align:1px;line-height:15px}
.sgckp-v6 .k6-more{display:block;width:100%;border:0;background:none;padding:9px 4px;font:inherit;font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;text-align:left}
.sgckp-v6 .k6-more:hover{background:var(--s-jaune3)}
.sgckp-v6 .k6-sd{margin-top:30px}
.sgckp-v6 .k6-sdg{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:0 24px}
.sgckp-v6 .k6-g{border-bottom:1px solid var(--s-filet);padding:10px 0 8px;min-width:0}
.sgckp-v6 .k6-g .gh{display:flex;align-items:center;gap:8px;cursor:pointer;font-size:13px;padding:2px 0 4px}
.sgckp-v6 .k6-g .gh:hover b{color:var(--s-nuit)}
.sgckp-v6 .k6-g .gh svg{width:16px;height:16px;flex:0 0 16px;color:var(--s-nuit)}
.sgckp-v6 .k6-g .gh b{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v6 .k6-g .gh .n{min-width:22px;height:20px;padding:0 6px;display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:700;background:var(--s-fond);box-sizing:border-box}
.sgckp-v6 .k6-g .gh .n.r{color:var(--s-rouge);outline:1.5px solid var(--s-rouge);outline-offset:-1.5px;background:#fff}
.sgckp-v6 .k6-g .gh .n.o{color:var(--s-orange);outline:1.5px solid var(--s-orange);outline-offset:-1.5px;background:#fff}
.sgckp-v6 .k6-g .gi{padding:4px 4px 4px 24px;cursor:pointer;font-size:12px;min-width:0}
.sgckp-v6 .k6-g .gi:hover{background:var(--s-jaune3)}
.sgckp-v6 .k6-g .gi b,.sgckp-v6 .k6-g .gi span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v6 .k6-g .gi b{font-weight:400}
.sgckp-v6 .k6-g .gi span{font-size:11px;color:var(--s-gris);font-weight:300;margin-top:1px}
.sgckp-v6 .k6-g .gm{padding:3px 0 2px 24px;font-size:11.5px;font-weight:700;color:var(--s-nuit);cursor:pointer}
.sgckp-v6 .k6-g .gm:hover{text-decoration:underline}

.sgckp-v6 .k6-p{display:grid;grid-template-columns:58px minmax(0,1fr) 62px 126px 80px;align-items:center;gap:4px 12px;padding:8px 4px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v6 .k6-p:hover{background:var(--s-jaune3)}
.sgckp-v6 .k6-p.k6-ph{font-size:10.5px;font-weight:700;color:var(--s-gris);cursor:default;padding:7px 4px 6px}
.sgckp-v6 .k6-p.k6-ph:hover{background:none}
.sgckp-v6 .k6-p .num{font-weight:700;color:var(--s-nuit);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v6 .k6-p .t{min-width:0}
.sgckp-v6 .k6-p .t>b{display:block;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v6 .k6-p .t>span{display:block;font-size:11.5px;color:var(--s-gris);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:2px}
.sgckp-v6 .k6-p .h{text-align:right;font-size:12.5px;font-weight:700;white-space:nowrap}
.sgckp-v6 .k6-p .h.z{color:var(--s-gris2);font-weight:400}
.sgckp-v6 .k6-p .dd{text-align:right;font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v6 .k6-p.k6-ph .h,.sgckp-v6 .k6-p.k6-ph .dd{color:var(--s-gris);font-weight:700;font-size:10.5px}
.sgckp-v6 .k6-bd{position:relative;display:block;height:16px;border-bottom:1px solid var(--s-gris3)}
.sgckp-v6 .k6-bd i{position:absolute;display:block}
.sgckp-v6 .k6-bd .sp{top:4px;bottom:0;width:1px;background:var(--s-filet)}
.sgckp-v6 .k6-bd .aj{top:0;bottom:-1px;width:3px;margin-left:-1.5px;background:var(--s-jaune)}
.sgckp-v6 .k6-bd .ds{top:3px;bottom:0;width:3px;margin-left:-1.5px;background:var(--s-nuit)}
.sgckp-v6 .k6-bd .av{left:0;top:4px;width:0;height:0;border:4px solid transparent;border-right:6px solid var(--s-gris2);border-left:0}
.sgckp-v6 .k6-bd .tk{top:1px;width:7px;height:7px;margin-left:-3.5px}
.sgckp-v6 .k6-bd .tk.n{background:var(--s-nuit)}.sgckp-v6 .k6-bd .tk.r{background:var(--s-rouge)}

/* listes raccourcies (après .k6-e et .k6-p : même poids, la dernière règle l'emporte) */
.sgckp-v6 .k6-bl>.k6-cache{display:none}
.sgckp-v6 .k6-bl.k6-ouvert>.k6-cache{display:grid}

/* cartes du profil et carte des projets */
.sgckp-v6 .k6-cartes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:30px 26px;margin:40px 0 0;align-items:start}
.sgckp-v6 .k6-cartes>*{grid-column:auto;min-width:0}
.sgckp-v6 .k6-carte{margin:40px 0 0}

@container (min-width:1240px){
.sgckp-v6 .k6-j .jh .jv{display:block}
.sgckp-v6 .k6-j .jh .p{height:32px}
}
@container (max-width:1180px){
.sgckp-v6 .k6-bas{grid-template-columns:minmax(0,1fr)}
}
@container (max-width:1000px){
.sgckp-v6 .k6-bord{flex-basis:96px}
.sgckp-v6 .sh{padding:7px 5px 6px}
.sgckp-v6 .sh b i{display:none}
.sgckp-v6 .k6-cartes{grid-template-columns:minmax(0,1fr)}
}
@container (max-width:760px){
.sgckp-v6 .k6-p{grid-template-columns:52px minmax(0,1fr) 62px}
.sgckp-v6 .k6-p .k6-bd,.sgckp-v6 .k6-p .k6-bdh,.sgckp-v6 .k6-p .dd{display:none}
.sgckp-v6 .k6-aj{text-align:left}
}`;

  return {titre:'Échéancier',sous:'Six semaines sur une frise : un jour par colonne, les heures et les échéances posées à leur date ; la liste numérotée dessous.',css,rendre,apres};
})();

/* — proposition 7 — */
/* Cockpit · proposition 7 « Onglets » (maquette du 05.12.2026 ; Paulo, après les propositions 1 à 5 : « fais-moi 5 nouvelles propositions »). Page de
   maquette seulement : rien n'est écrit dans la base.
   Idée : moins de défilement. À gauche, une colonne fixe étroite (280 px, collée en haut quand l'écran est assez haut) : moi (initiales, salutation, date),
   « Mon temps » (la semaine jour par jour, le mois avec le prévu à ce jour, les jours à compléter) et les actions en liste verticale. À droite, une zone à
   ONGLETS — « À faire », « Mes projets », « Mes heures », puis « Équipe » et « Bureau » (administrateur) selon le profil — : un seul sujet visible à la fois.
   « À faire » d'office, « Mes projets » quand il n'y a rien à faire ; le choix est gardé pendant la séance (sessionStorage « sgckp_v7_ong »).
   Sous les onglets, la carte des projets (repliée comme dans l'app). Chaque point n'apparaît qu'une fois : les tâches en retard de « À traiter » sont celles
   de « À faire » ; il ne reste, pour l'administrateur, que celles de l'équipe (onglet Bureau). Classes préfixées « k7- ». */
SGCKP.variantes[7]=(function(){
  const KS='sgckp_v7_ong', VIS=4, MAXL=40, PROJ_VIS=10, TACHE_VIS=6, EQ_VIS=12, FAV_VIS=10;
  const DW=['Lu','Ma','Me','Je','Ve','Sa','Di'];
  const dt=s=>{ const p=String(s||'').slice(0,10).split('-'); return new Date(+p[0]||1970,(+p[1]||1)-1,+p[2]||1); };
  const nJ=(a,b)=>Math.round((dt(a)-dt(b))/864e5);                  /* a − b, en jours */
  const num=v=>{ const n=+v; return isFinite(n)?n:0; };
  const low=s=>{ s=String(s||''); return s.charAt(0).toLocaleLowerCase('fr')+s.slice(1); };

  const css=`
.sgckp-v7{color:var(--s-noir);--k7r:var(--s-rouge);--k7o:var(--s-orange);--k7v:var(--s-vert)}
.sgckp-v7 [hidden]{display:none!important}
.sgckp-v7 .k7-page{display:grid;grid-template-columns:280px minmax(0,1fr);gap:0 34px;align-items:start}

/* ── colonne fixe de gauche ── */
.sgckp-v7 .k7-g{display:flex;flex-direction:column;gap:22px;min-width:0}
@media (min-height:860px){.sgckp-v7 .k7-g{position:sticky;top:0}}
.sgckp-v7 .k7-id{background:var(--s-jaune2);border-top:2px solid var(--s-noir);padding:16px 18px 15px;min-width:0}
.sgckp-v7 .k7-idr{display:flex;align-items:stretch;gap:14px;min-width:0}
.sgckp-v7 .k7-ini{display:flex;align-items:center;font-size:40px;font-weight:700;color:var(--s-nuit);line-height:1;padding-right:14px;border-right:2px solid var(--s-noir);letter-spacing:.01em}
.sgckp-v7 .k7-nm{min-width:0;display:flex;flex-direction:column;justify-content:center}
.sgckp-v7 .k7-lb{font-size:11px;font-weight:700;color:var(--s-gris)}
.sgckp-v7 .k7-nm h2{margin:2px 0 0;font-size:21px;line-height:1.14;font-weight:700;overflow-wrap:anywhere}
.sgckp-v7 .k7-dt{font-size:12px;color:var(--s-gris);margin-top:12px;line-height:1.45}
.sgckp-v7 .k7-bl{border-top:2px solid var(--s-noir);min-width:0}
.sgckp-v7 .k7-bl>h4{margin:0;padding:9px 0 8px;font-size:13px;font-weight:700;border-bottom:1px solid var(--s-filet)}
.sgckp-v7 .k7-tp{padding:12px 0 11px;cursor:pointer;border-bottom:1px solid var(--s-filet);min-width:0}
.sgckp-v7 .k7-tp:hover .k7-val{color:var(--s-nuit)}
.sgckp-v7 .k7-tl{display:flex;align-items:baseline;gap:8px;font-size:11.5px;font-weight:700;color:var(--s-gris)}
.sgckp-v7 .k7-tl>em{margin-left:auto;font-style:normal;font-weight:400}
.sgckp-v7 .k7-val{font-size:24px;font-weight:700;line-height:1;margin-top:7px;white-space:nowrap}
.sgckp-v7 .k7-val small{font-size:12px;font-weight:400;color:var(--s-gris);margin-left:4px}
.sgckp-v7 .k7-ja{height:6px;background:var(--s-nuit3);margin-top:10px;position:relative}
.sgckp-v7 .k7-ja>i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v7 .k7-ja>u{position:absolute;top:-3px;bottom:-3px;width:2px;margin-left:-1px;background:var(--s-noir)}
.sgckp-v7 .k7-ts{font-size:11.5px;color:var(--s-gris);margin-top:7px;line-height:1.35}
.sgckp-v7 .k7-ts b{font-weight:700;color:var(--s-noir);white-space:nowrap}
.sgckp-v7 .k7-or{color:var(--k7o)!important}
/* la semaine, jour par jour */
.sgckp-v7 .k7-sd{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;padding:2px 0 11px;border-bottom:1px solid var(--s-filet)}
.sgckp-v7 .k7-dj{display:flex;flex-direction:column;gap:3px;cursor:pointer;min-width:0}
.sgckp-v7 .k7-dj>b{font-size:10.5px;font-weight:700;color:var(--s-gris);text-align:center}
.sgckp-v7 .k7-bx{display:block;height:26px;border:1px solid var(--s-filet);background:#fff;position:relative;box-sizing:border-box}
.sgckp-v7 .k7-bx>i{position:absolute;left:0;right:0;bottom:0;background:var(--s-nuit)}
.sgckp-v7 .k7-dj>small{font-size:10px;color:var(--s-gris);text-align:center;min-height:12px;white-space:nowrap;overflow:hidden}
.sgckp-v7 .k7-dj.k7-c-we .k7-bx,.sgckp-v7 .k7-dj.k7-c-fe .k7-bx{background:var(--s-filet)}
.sgckp-v7 .k7-dj.k7-c-vi .k7-bx{border:2px solid var(--k7o)}
.sgckp-v7 .k7-dj.k7-aj .k7-bx{border:2px solid var(--s-nuit)}
.sgckp-v7 .k7-dj.k7-aj>b{color:var(--s-noir);background:var(--s-jaune)}
.sgckp-v7 .k7-dj:hover .k7-bx{border-color:var(--s-noir)}
/* jours à compléter */
.sgckp-v7 .k7-jc{display:flex;align-items:center;gap:12px;width:100%;border:0;border-bottom:1px solid var(--s-filet);background:none;padding:12px 4px 12px 0;font:inherit;color:var(--s-noir);text-align:left;cursor:pointer}
.sgckp-v7 .k7-jc>b{font-size:26px;font-weight:700;color:var(--k7o);line-height:1;min-width:30px}
.sgckp-v7 .k7-jc>span{font-size:13px;font-weight:700;display:flex;flex-direction:column;gap:2px;min-width:0}
.sgckp-v7 .k7-jc>span small{font-size:11.5px;font-weight:400;color:var(--s-gris)}
.sgckp-v7 .k7-jc>i{margin-left:auto;font-style:normal;font-size:18px;font-weight:700;color:var(--s-nuit)}
.sgckp-v7 .k7-jc:hover{background:var(--s-jaune2)}
.sgckp-v7 .k7-jc:focus-visible{outline:2px solid var(--s-nuit);outline-offset:-2px}
.sgckp-v7 .k7-ok{display:flex;align-items:center;gap:9px;padding:12px 0;font-size:13px;font-weight:700;border-bottom:1px solid var(--s-filet)}
.sgckp-v7 .k7-ok>i{width:10px;height:10px;flex:0 0 10px;background:var(--k7v)}
/* actions en liste verticale (les boutons d'origine, déjà branchés) */
.sgckp-v7 .k7-act .acts{display:flex;flex-direction:column;align-items:stretch;gap:0;margin:0;padding:0}
.sgckp-v7 .k7-act .acts .nx-btn{display:flex;width:100%;height:38px;justify-content:flex-start;align-items:center;gap:10px;padding:0 6px 0 0;border:0;border-bottom:1px solid var(--s-filet);background:transparent;color:var(--s-noir);font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-align:left}
.sgckp-v7 .k7-act .acts .nx-btn:hover{background:var(--s-jaune2)}
.sgckp-v7 .k7-act .acts .nx-btn.pri{background:var(--s-nuit);color:#fff;padding-left:10px;border-bottom-color:var(--s-nuit)}
.sgckp-v7 .k7-act .acts .nx-btn.pri:hover{background:var(--s-noir)}
.sgckp-v7 .k7-act .acts .nx-btn svg{width:16px;height:16px;flex:0 0 16px}
.sgckp-v7 .k7-act .acts .nx-btn .nx-kbd{margin-left:auto}

/* ── zone à onglets ── */
.sgckp-v7 .k7-m{min-width:0;container:k7m / inline-size}
.sgckp-v7 .k7-ong{display:flex;flex-wrap:wrap;gap:0 28px;border-top:2px solid var(--s-noir);border-bottom:1px solid var(--s-filet)}
.sgckp-v7 .k7-ong button{display:inline-flex;align-items:baseline;gap:6px;border:0;background:none;padding:13px 0 9px;margin-bottom:-1px;font:inherit;font-size:14px;font-weight:400;color:var(--s-gris);cursor:pointer;border-bottom:3px solid transparent;white-space:nowrap}
.sgckp-v7 .k7-ong button:hover{color:var(--s-noir)}
.sgckp-v7 .k7-ong button.on{color:var(--s-noir);font-weight:700;border-bottom-color:var(--s-nuit)}
.sgckp-v7 .k7-ong button:focus-visible{outline:2px solid var(--s-nuit);outline-offset:2px}
.sgckp-v7 .k7-ong button small{font-size:11.5px;font-weight:400;color:var(--s-gris)}
.sgckp-v7 .k7-ong button small.k7-rg{color:var(--k7r);font-weight:700}
.sgckp-v7 .k7-ong .k7-pt{width:8px;height:8px;flex:0 0 8px;background:var(--k7o);align-self:center}
.sgckp-v7 .k7-pan{padding:20px 0 4px;min-height:380px;min-width:0}
.sgckp-v7 .k7-ph{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 14px;margin:0 0 16px}
.sgckp-v7 .k7-ph h3{margin:0;font-size:20px;font-weight:700;line-height:1.15}
.sgckp-v7 .k7-pd{font-size:12.5px;color:var(--s-gris)}
.sgckp-v7 .k7-pl{margin-left:auto;display:flex;gap:18px;flex-wrap:wrap}
.sgckp-v7 .k7-a{font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;border-bottom:1.5px solid var(--s-nuit);white-space:nowrap}
.sgckp-v7 .k7-a:hover{background:var(--s-jaune)}

/* À faire : sections par priorité */
.sgckp-v7 .k7-sec{min-width:0}
.sgckp-v7 .k7-sec+.k7-sec{margin-top:22px}
.sgckp-v7 .k7-sec>h5{margin:0;padding:8px 0 7px;font-size:12px;font-weight:700;display:flex;align-items:center;gap:8px;border-top:2px solid var(--s-noir);border-bottom:1px solid var(--s-filet)}
.sgckp-v7 .k7-sec>h5>i{width:10px;height:10px;flex:0 0 10px;background:var(--s-nuit);box-sizing:border-box}
.sgckp-v7 .k7-s0>h5>i{background:var(--k7r)}.sgckp-v7 .k7-s1>h5>i{background:var(--k7o)}
.sgckp-v7 .k7-s3>h5>i{background:#fff;border:1.5px solid var(--s-nuit)}
.sgckp-v7 .k7-sec>h5>span{font-weight:300;color:var(--s-gris)}
.sgckp-v7 .k7-r{display:grid;grid-template-columns:18px minmax(0,1fr) auto;gap:0 12px;align-items:start;padding:10px 6px 10px 10px;border-bottom:1px solid var(--s-filet);border-left:3px solid transparent;cursor:pointer;min-width:0}
.sgckp-v7 .k7-r.k7-n0,.sgckp-v7 .k7-grp.k7-n0{border-left-color:var(--k7r)}
.sgckp-v7 .k7-r.k7-n1,.sgckp-v7 .k7-grp.k7-n1{border-left-color:var(--k7o)}
.sgckp-v7 .k7-r:hover,.sgckp-v7 .k7-gh:hover,.sgckp-v7 .k7-gi:hover,.sgckp-v7 .k7-pr:hover,.sgckp-v7 .k7-eq:hover,.sgckp-v7 .k7-fv:hover,.sgckp-v7 .k7-jl:hover{background:var(--s-jaune2)}
.sgckp-v7 .k7-ic{display:block;width:18px;height:18px}
.sgckp-v7 .k7-ic>svg{width:17px;height:17px;display:block;color:var(--s-nuit);margin-top:1px}
.sgckp-v7 .k7-t{min-width:0}
.sgckp-v7 .k7-t>b{display:block;font-size:13.5px;font-weight:700;line-height:1.3}
.sgckp-v7 .k7-t>span{display:block;font-size:12px;color:var(--s-gris);margin-top:2px;line-height:1.35}
.sgckp-v7 .k7-t>.k7-lks{margin-top:7px}
.sgckp-v7 .k7-d{display:flex;flex-direction:column;align-items:flex-end;gap:2px;text-align:right;white-space:nowrap}
.sgckp-v7 .k7-d>em{font-style:normal;font-weight:700;font-size:13px}
.sgckp-v7 .k7-d>small{font-size:11.5px;color:var(--s-gris)}
.sgckp-v7 .k7-rg{color:var(--k7r)!important}
.sgckp-v7 .k7-gr{color:var(--s-gris)!important;font-weight:400!important}
.sgckp-v7 .k7-d>em.k7-lien{color:var(--s-nuit);border-bottom:1.5px solid var(--s-nuit)}
.sgckp-v7 .k7-tag{display:inline-block;font-style:normal;font-size:10.5px;font-weight:700;padding:0 5px;line-height:16px;margin-left:8px;border:1.5px solid var(--k7o);color:var(--k7o);vertical-align:1px;white-space:nowrap}
.sgckp-v7 .k7-tag.k7-tr{border-color:var(--k7r);color:var(--k7r)}
.sgckp-v7 .k7-tag.k7-tn{border-color:var(--s-nuit);color:var(--s-nuit)}
.sgckp-v7 .k7-lk{border:0;background:none;padding:0;font:inherit;font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;border-bottom:1.5px solid var(--s-nuit);white-space:nowrap}
.sgckp-v7 .k7-lk:hover{background:var(--s-jaune)}
/* groupes de points venus des autres modules */
.sgckp-v7 .k7-grp{border-bottom:1px solid var(--s-filet);border-left:3px solid transparent;min-width:0}
.sgckp-v7 .k7-gh{display:flex;align-items:center;gap:10px;padding:10px 6px 6px 10px;cursor:pointer;min-width:0}
.sgckp-v7 .k7-gh>.k7-ic{flex:0 0 18px}
.sgckp-v7 .k7-gh>b{font-size:13.5px;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v7 .k7-c{font-style:normal;font-size:11.5px;font-weight:700;color:var(--s-nuit);background:var(--s-nuit3);padding:0 6px;line-height:18px}
.sgckp-v7 .k7-tvoir{margin-left:auto;font-size:12px;font-weight:700;color:var(--s-nuit);white-space:nowrap}
.sgckp-v7 .k7-gi{display:grid;gap:1px;padding:5px 6px 5px 38px;cursor:pointer;min-width:0}
.sgckp-v7 .k7-gi>b{font-weight:400;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v7 .k7-gi>span{font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v7 .k7-grp>.k7-gi:last-child{padding-bottom:11px}
.sgckp-v7 .k7-lim .k7-cache{display:none}
.sgckp-v7 .k7-lim.k7-ouv .k7-cache{display:grid}
.sgckp-v7 .k7-plus{display:flex;align-items:baseline;flex-wrap:wrap;gap:6px 18px;padding:6px 6px 11px 38px}
.sgckp-v7 .k7-plus.k7-p0{padding-left:4px;padding-top:10px}
/* Bureau : un bloc par sujet */
.sgckp-v7 .k7-bg{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:24px 30px;align-items:start}
.sgckp-v7 .k7-grp.k7-bloc{border-left:0;border-bottom:0;border-top:2px solid var(--s-noir)}
.sgckp-v7 .k7-bloc>.k7-gh{padding:9px 4px 7px 0;border-bottom:1px solid var(--s-filet);align-items:flex-start}
.sgckp-v7 .k7-bloc>.k7-gh>b{white-space:normal;line-height:1.3}
.sgckp-v7 .k7-bloc>.k7-gh>.k7-sq{margin-top:4px}
.sgckp-v7 .k7-bloc>.k7-gh>.k7-tvoir{margin-top:1px}
.sgckp-v7 .k7-bloc .k7-sq{width:10px;height:10px;flex:0 0 10px;background:var(--s-nuit)}
.sgckp-v7 .k7-bloc.k7-n0 .k7-sq{background:var(--k7r)}.sgckp-v7 .k7-bloc.k7-n1 .k7-sq{background:var(--k7o)}
.sgckp-v7 .k7-bloc>.k7-gi{padding:7px 4px 7px 20px;border-bottom:1px solid var(--s-filet)}
.sgckp-v7 .k7-bloc>.k7-plus{padding-left:20px}

/* Mes projets */
.sgckp-v7 .k7-pj{display:grid;grid-template-columns:minmax(0,1fr);gap:26px 30px;align-items:start}
.sgckp-v7 .k7-pj.k7-af{grid-template-columns:minmax(0,1fr) 250px}
.sgckp-v7 .k7-prh,.sgckp-v7 .k7-pr{display:grid;grid-template-columns:78px minmax(0,1fr) 128px 116px;gap:0 14px;align-items:center}
.sgckp-v7 .k7-prh{font-size:11px;font-weight:700;color:var(--s-gris);padding:0 4px 6px;border-bottom:2px solid var(--s-noir)}
.sgckp-v7 .k7-prh>span:nth-child(n+3){text-align:right}
.sgckp-v7 .k7-pr{padding:9px 4px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v7 .k7-num{font-size:11.5px;font-weight:700;background:var(--s-jaune2);color:var(--s-nuit);padding:0 6px;line-height:20px;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;align-self:start;margin-top:1px}
.sgckp-v7 .k7-pr .k7-t>b{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v7 .k7-pr .k7-t>span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:11.5px}
.sgckp-v7 .k7-tgs .k7-tag{margin:3px 6px 0 0}
.sgckp-v7 .k7-h30{text-align:right;min-width:0}
.sgckp-v7 .k7-h30>b{display:block;font-size:13px}
.sgckp-v7 .k7-h30>b.k7-z{color:var(--s-gris);font-weight:400}
.sgckp-v7 .k7-mb{display:block;height:3px;background:var(--s-filet);margin-top:5px}
.sgckp-v7 .k7-mb>i{display:block;height:100%;background:var(--s-nuit)}
.sgckp-v7 .k7-der{text-align:right;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sgckp-v7 .k7-fvh{font-size:11px;font-weight:700;color:var(--s-gris);padding:0 0 6px;border-bottom:2px solid var(--s-noir)}
.sgckp-v7 .k7-fv{display:grid;grid-template-columns:18px minmax(0,1fr);gap:0 10px;align-items:center;padding:8px 2px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v7 .k7-fv .k7-t>b{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v7 .k7-fv .k7-t>span{font-size:11.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}

/* Mes heures */
.sgckp-v7 .k7-hg{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(230px,1fr);gap:26px 32px;align-items:start}
.sgckp-v7 .k7-calh,.sgckp-v7 .k7-cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px}
.sgckp-v7 .k7-calh{font-size:11px;font-weight:700;color:var(--s-gris);padding:0 0 6px;border-bottom:2px solid var(--s-noir)}
.sgckp-v7 .k7-calh>span{padding-left:6px}
.sgckp-v7 .k7-cal{margin-top:6px}
.sgckp-v7 .k7-cc{position:relative;display:flex;flex-direction:column;justify-content:space-between;height:58px;padding:5px 6px 7px;border:1px solid var(--s-filet);background:#fff;cursor:pointer;min-width:0;box-sizing:border-box;overflow:hidden}
.sgckp-v7 .k7-cc>b{font-size:12px;font-weight:700;align-self:flex-start;padding:0 3px;margin-left:-3px;line-height:17px}
.sgckp-v7 .k7-cc>em{font-style:normal;font-size:12px;text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v7 .k7-cc>i{position:absolute;left:0;right:0;bottom:0;height:4px;background:var(--s-nuit3)}
.sgckp-v7 .k7-cc>i>u{display:block;height:100%;background:var(--s-nuit)}
.sgckp-v7 .k7-cc.k7-c-ok{background:var(--s-nuit);border-color:var(--s-nuit);color:#fff}
.sgckp-v7 .k7-cc.k7-c-ok>em{font-weight:700}
.sgckp-v7 .k7-cc.k7-c-vi{border:2px solid var(--k7o);padding:4px 5px 6px}
.sgckp-v7 .k7-cc.k7-c-vi>em{color:var(--k7o);font-weight:700;font-size:11px}
.sgckp-v7 .k7-cc.k7-c-we,.sgckp-v7 .k7-cc.k7-c-fe{background:var(--s-filet);border-color:var(--s-filet);color:var(--s-gris)}
.sgckp-v7 .k7-cc.k7-c-fe>em{font-size:11px}
.sgckp-v7 .k7-cc.k7-c-fu,.sgckp-v7 .k7-cc.k7-c-au{color:var(--s-gris)}
.sgckp-v7 .k7-cc.k7-aj>b{background:var(--s-jaune);color:var(--s-noir)}
.sgckp-v7 .k7-cc.k7-aj{border:2px solid var(--s-nuit);padding:4px 5px 6px}
.sgckp-v7 .k7-cc:hover{border-color:var(--s-noir)}
.sgckp-v7 .k7-cv{display:block}
.sgckp-v7 .k7-leg{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:12px;font-size:11.5px;color:var(--s-gris)}
.sgckp-v7 .k7-leg>span{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.sgckp-v7 .k7-leg i{width:12px;height:12px;flex:0 0 12px;border:1px solid var(--s-filet);background:#fff;box-sizing:border-box}
.sgckp-v7 .k7-leg .k7-l-ok i{background:var(--s-nuit);border-color:var(--s-nuit)}
.sgckp-v7 .k7-leg .k7-l-pa i{border-bottom:4px solid var(--s-nuit)}
.sgckp-v7 .k7-leg .k7-l-vi i{border:2px solid var(--k7o)}
.sgckp-v7 .k7-leg .k7-l-we i{background:var(--s-filet)}
.sgckp-v7 .k7-leg .k7-l-aj i{background:var(--s-jaune);border:2px solid var(--s-nuit)}
.sgckp-v7 .k7-hk{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 18px;border-top:2px solid var(--s-noir)}
.sgckp-v7 .k7-hk>div{padding:10px 0 11px;border-bottom:1px solid var(--s-filet);min-width:0}
.sgckp-v7 .k7-hl{font-size:11px;font-weight:700;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v7 .k7-hv{font-size:20px;font-weight:700;margin-top:5px;white-space:nowrap}
.sgckp-v7 .k7-hv small{font-size:11.5px;font-weight:400;color:var(--s-gris);margin-left:3px}
.sgckp-v7 .k7-jh{display:flex;gap:8px;font-size:11px;font-weight:700;color:var(--s-gris);padding:22px 0 6px;border-bottom:2px solid var(--s-noir)}
.sgckp-v7 .k7-jh>span{font-weight:400}
.sgckp-v7 .k7-jl{display:flex;align-items:baseline;gap:10px;padding:8px 2px;border-bottom:1px solid var(--s-filet);cursor:pointer;font-size:13px;min-width:0}
.sgckp-v7 .k7-jl>i{width:8px;height:8px;flex:0 0 8px;background:var(--k7o);align-self:center}
.sgckp-v7 .k7-jl>em{margin-left:auto;font-style:normal;font-size:12px;font-weight:700;color:var(--s-nuit);white-space:nowrap}
.sgckp-v7 .k7-hlk{display:flex;flex-wrap:wrap;gap:8px 20px;padding:14px 0 0}

/* Équipe */
.sgckp-v7 .k7-eqh,.sgckp-v7 .k7-eq{display:grid;grid-template-columns:30px minmax(0,1fr) minmax(80px,220px) 70px;gap:0 14px;align-items:center}
.sgckp-v7 .k7-eqh{font-size:11px;font-weight:700;color:var(--s-gris);padding:0 4px 6px;border-bottom:2px solid var(--s-noir)}
.sgckp-v7 .k7-eqh>span:last-child{text-align:right}
.sgckp-v7 .k7-eq{padding:7px 4px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v7 .k7-av{width:30px;height:30px;display:flex;align-items:center;justify-content:center;background:var(--s-nuit);color:var(--s-jaune);font-size:10.5px;font-weight:700;letter-spacing:.04em}
.sgckp-v7 .k7-eq>b{font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sgckp-v7 .k7-eq .k7-mb{margin:0;height:5px}
.sgckp-v7 .k7-eq>em{font-style:normal;text-align:right;font-size:12.5px;font-weight:700;white-space:nowrap}

/* emplacements de l'app (factures, 12 semaines, carte) */
.sgckp-v7 .k7-slot{margin-top:30px;min-width:0}
.sgckp-v7 .k7-carte{margin-top:30px;min-width:0}
.sgckp-v7 .k7-vide{display:flex;align-items:center;gap:10px;padding:18px 4px;color:var(--s-gris);font-size:13px;line-height:1.4}
.sgckp-v7 .k7-vide>i{width:10px;height:10px;flex:0 0 10px;background:var(--k7v)}
.sgckp-v7 .k7-vide.k7-neutre>i{background:var(--s-nuit3)}

/* zone principale étroite */
@container k7m (max-width:700px){
  .sgckp-v7 .k7-pj.k7-af,.sgckp-v7 .k7-hg{grid-template-columns:minmax(0,1fr)}
  .sgckp-v7 .k7-prh,.sgckp-v7 .k7-pr{grid-template-columns:70px minmax(0,1fr) 96px}
  .sgckp-v7 .k7-prh>span:nth-child(4),.sgckp-v7 .k7-pr>.k7-der{display:none}
  .sgckp-v7 .k7-eqh,.sgckp-v7 .k7-eq{grid-template-columns:30px minmax(0,1fr) 70px 62px}
  .sgckp-v7 .k7-ong{gap:0 20px}
}
/* page étroite : la colonne de gauche passe au-dessus, en bande */
@container (max-width:780px){
  .sgckp-v7 .k7-page{grid-template-columns:minmax(0,1fr);gap:26px 0}
  .sgckp-v7 .k7-g{position:static;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 24px;align-items:start}
  .sgckp-v7 .k7-g>.k7-bl:not(.k7-act){grid-column:2;grid-row:span 2}
}
@container (max-width:540px){
  .sgckp-v7 .k7-g{grid-template-columns:minmax(0,1fr)}
  .sgckp-v7 .k7-g>.k7-bl:not(.k7-act){grid-column:auto;grid-row:auto}
}
`;

  /* état d'un jour : ok complet · pa partiel · vi ouvré passé sans heure · au aujourd'hui, rien encore · fu à venir · we week-end · fe férié */
  const etat=j=>{ const h=num(j.h), p=num(j.prevu);
    if(j.ferie) return h>0?'ok':'fe';
    if(!j.ouvre) return h>0?'ok':'we';
    if(h>0&&h+0.005>=p) return 'ok';
    if(h>0) return 'pa';
    if(j.futur) return 'fu';
    if(j.auj) return 'au';
    return 'vi'; };

  function rendre(D,O){
    D=D||{};
    const E=O.E, S=n=>(O.svg&&O.svg(n))||'', H=v=>O.H(num(v)), pl=(n,s,p)=>O.pl(n,s,p), SL=D.slots||[], adm=!!D.admin;
    const today=String(D.date||'').slice(0,10);
    const sgn=v=>Math.abs(v)<0.005?'0.00':(v<0?'−':'+')+H(Math.abs(v));
    const att=(x,g0)=>x&&x.go?' data-go="'+E(x.go)+'"'+(x.arg!=null&&x.arg!==''?' data-arg="'+E(x.arg)+'"':''):x&&x.ref?' data-ref="'+E(x.ref)+'"':g0?' data-go="'+E(g0)+'"':'';
    const tog=n=>{ const t=n>1?'Afficher les '+n+' autres':'Afficher l’autre'; return '<button type="button" class="k7-tog k7-lk" data-t="'+E(t)+'">'+E(t)+'</button>'; };
    const tip=j=>{ const h=num(j.h); return O.jour(j.iso)+' · '+(h>0?H(h)+' h saisies'+(num(j.prevu)?' sur '+H(j.prevu)+' h prévues':''):j.ferie?'jour férié':!j.ouvre?'week-end':j.futur?'à venir':j.auj?'aujourd’hui, rien de saisi':'aucune heure saisie')+' · ouvrir ma feuille d’heures ce jour'; };

    /* ── données de temps ── */
    const tp=D.temps||{}, sem=tp.semaine||{h:0,prevu:0,jours:[]}, mo=tp.mois||{h:0,prevu:0,jours:[],lib:''};
    const moLib=mo.lib||D.moisLib||'ce mois';
    const pAD=(mo.jours||[]).reduce((s,j)=>s+(j.passe||j.auj?num(j.prevu):0),0), ec=num(mo.h)-pAD;
    const J=(D.joursSans||[]).map(s=>String(s).slice(0,10)).filter(Boolean).sort();
    const ja=(h,p,mk)=>'<div class="k7-ja"><i style="width:'+Math.min(100,p>0?Math.round(num(h)/p*1000)/10:0)+'%"></i>'+(mk!=null&&p>0?'<u style="left:'+Math.min(100,Math.round(mk/p*1000)/10)+'%" title="prévu à ce jour"></u>':'')+'</div>';

    /* ── tâches et points à traiter ── */
    const T=(D.taches||[]).slice(), tRet=T.filter(t=>t.retard), tAut=T.filter(t=>!t.retard);
    const duree=n=>n<14?pl(n,'jour'):n<60?Math.round(n/7)+' sem.':Math.round(n/30)+' mois';   /* « 65 jours » → « 2 mois » */
    const delai=t=>{ if(!t.delai) return '<em class="k7-gr">sans délai</em>'; const n=today?nJ(t.delai,today):NaN;
      if(isNaN(n)) return '<em>'+E(O.dfr(t.delai))+'</em>';
      if(n<0) return '<em class="k7-rg">'+E(O.dfr(t.delai))+'</em><small class="k7-rg">en retard de '+E(duree(-n))+'</small>';
      return '<em>'+E(O.dfr(t.delai))+'</em><small>'+(n===0?'aujourd’hui':n===1?'demain':'dans '+E(duree(n)))+'</small>'; };
    const tache=(t,niv,cache)=>{ const p=t.projet||{}, ctx=[p.num,p.titre].filter(Boolean).join(' · '), aP=p.id!=null&&p.id!=='';
      return '<div class="k7-r k7-n'+niv+(cache?' k7-cache':'')+'"'+(aP?' data-ref="p:'+E(p.id)+'"':' data-go="taches-encours"')+'><span class="k7-ic">'+S('task')+'</span>'
        +'<div class="k7-t"><b>'+E(t.sujet||'(sans objet)')+(t.urgent?'<i class="k7-tag">Urgent</i>':'')+'</b>'+(ctx?'<span>'+E(ctx)+'</span>':'')+'</div><div class="k7-d">'+delai(t)+'</div></div>'; };
    /* les tâches en retard de « À traiter » déjà dans mes tâches ne sont pas répétées */
    const own={}; tRet.forEach(t=>{ const p=t.projet||{}, k=(t.sujet||'(sans objet)')+'|'+(p.id!=null&&p.id!==''?'p:'+p.id:''); own[k]=(own[k]||0)+1; });
    const PERSO=[], BUR=[], ORD={sv:0,fe:1,tr:2,va:3,vr:3,cs:4,re:5,ap:6,rg:7};
    (D.aTraiter||[]).forEach((g,gi)=>{ if(!g) return; let items=(g.items||[]).slice();
      if(g.k==='hm'&&J.length) return;                                   /* résumé dans « À reprendre » */
      if(g.k==='tr'){ items=items.filter(x=>{ const k=(x.t||'')+'|'+(x.ref||''); if(own[k]){ own[k]--; return false; } return true; }); if(!items.length) return;
        (adm?BUR:PERSO).push({g,items,niv:0,titre:adm?'Tâches en retard de l’équipe':(g.t||'Tâches en retard'),ord:ORD.tr}); return; }
      if(!items.length) return;
      const ech=g.k==='sv'&&/échec/i.test(g.t||''), niv=(g.k==='fe'||ech)?0:(g.k==='vr'||g.k==='va'||g.k==='sv'||g.k==='cs'||g.k==='hm')?1:2;
      const e={g,items,niv,titre:g.t||'',ord:ORD[g.k]!=null?ORD[g.k]:10+gi};
      if(g.k==='vr'||g.k==='hm'||!adm) PERSO.push(e); else BUR.push(e); });
    const byOrd=(a,b)=>a.niv-b.niv||a.ord-b.ord, nItems=L=>L.reduce((s,e)=>s+e.items.length,0);
    const grp=(e,bloc)=>{ const g=e.g, n=e.items.length, L=e.items.slice(0,MAXL), lim=L.length>VIS;
      return '<div class="k7-grp k7-n'+e.niv+(bloc?' k7-bloc':'')+(lim?' k7-lim':'')+'">'
        +'<div class="k7-gh"'+(g.go?' data-go="'+E(g.go)+'"':'')+'>'+(bloc?'<i class="k7-sq"></i>':'')+'<span class="k7-ic">'+S(g.ico||'list')+'</span><b title="'+E(e.titre)+'">'+E(e.titre)+'</b><i class="k7-c">'+n+'</i>'+(g.go?'<span class="k7-tvoir">Tout voir ›</span>':'')+'</div>'
        +L.map((x,i)=>'<div class="k7-gi'+(i>=VIS?' k7-cache':'')+'"'+att(x,g.go)+'><b title="'+E(x.t||'')+'">'+E(x.t||'')+'</b>'+(x.s?'<span title="'+E(x.s)+'">'+E(x.s)+'</span>':'')+'</div>').join('')
        +(lim||(n>MAXL&&g.go)?'<div class="k7-plus">'+(lim?tog(L.length-VIS):'')+(n>MAXL&&g.go?'<span class="k7-lk" data-go="'+E(g.go)+'">… et '+E(pl(n-MAXL,'autre point','autres points'))+'</span>':'')+'</div>':'')
        +'</div>'; };
    const P0=PERSO.filter(e=>e.niv===0).sort(byOrd), P1=PERSO.filter(e=>e.niv===1).sort(byOrd), P2=PERSO.filter(e=>e.niv===2).sort(byOrd);
    BUR.sort(byOrd);

    /* jours sans heures : une seule ligne, le détail est dans « Mes heures » */
    const hmRow=()=>{ const a=J[0], b=J[J.length-1], n=J.length;
      return '<div class="k7-r k7-n1" data-go="h-saisie" data-arg="jour:'+E(a)+'"><span class="k7-ic">'+S('timer')+'</span>'
        +'<div class="k7-t"><b>'+E(pl(n,'jour ouvré sans heures','jours ouvrés sans heures'))+'</b><span>'+(n>1?'du '+E(low(O.jour(a)))+' au '+E(low(O.jour(b))):E(O.jour(a)))+'</span>'
        +'<span class="k7-lks"><button type="button" class="k7-lk" data-k7t="heures">Voir les jours dans « Mes heures »</button></span></div>'
        +'<div class="k7-d"><em class="k7-lien">Compléter dès le '+E(O.dfr(a).slice(0,5))+'</em><small>ma feuille d’heures</small></div></div>'; };
    const sec=(i,titre,n,html)=>n&&html?'<div class="k7-sec k7-s'+i+'"><h5><i></i>'+E(titre)+'<span>'+n+'</span></h5>'+html+'</div>':'';
    const n0=tRet.length+nItems(P0), n1=(J.length?1:0)+nItems(P1), n2=tAut.length, n3=nItems(P2), nAF=n0+n1+n2+n3;
    const tAutHtml=tAut.length?'<div'+(tAut.length>TACHE_VIS?' class="k7-lim"':'')+'>'+tAut.map((t,i)=>tache(t,t.urgent?1:2,i>=TACHE_VIS)).join('')
      +(tAut.length>TACHE_VIS?'<div class="k7-plus">'+tog(tAut.length-TACHE_VIS)+'<span class="k7-lk" data-go="taches-encours">Toutes mes tâches</span></div>':'')+'</div>':'';
    const resAF=[tRet.length?pl(tRet.length,'tâche en retard','tâches en retard'):'',J.length?pl(J.length,'jour à compléter','jours à compléter'):'',
      nItems(P0)+nItems(P1)?pl(nItems(P0)+nItems(P1),'point à reprendre','points à reprendre'):'',tAut.length?pl(tAut.length,'tâche ouverte','tâches ouvertes'):'',
      n3?pl(n3,'point à surveiller','points à surveiller'):''].filter(Boolean).join(' · ');
    const panAF=nAF
      ?'<div class="k7-ph"><h3>À faire</h3><span class="k7-pd">'+E(resAF)+'</span><span class="k7-pl"><span class="k7-a" data-go="taches-encours">Mes tâches</span></span></div>'
        +sec(0,'En retard',n0,tRet.map(t=>tache(t,0)).join('')+P0.map(e=>grp(e)).join(''))
        +sec(1,'À reprendre',n1,(J.length?hmRow():'')+P1.map(e=>grp(e)).join(''))
        +sec(2,'Mes tâches',n2,tAutHtml)
        +sec(3,'À surveiller',n3,P2.map(e=>grp(e)).join(''))
      :'<div class="k7-ph"><h3>À faire</h3></div><div class="k7-vide"><i></i>Rien à faire pour l’instant : aucune tâche ne vous attend et vos dix derniers jours ouvrés ont des heures.</div>'
        +(adm&&BUR.length?'<div class="k7-plus k7-p0"><button type="button" class="k7-lk" data-k7t="bureau">'+E('Voir '+(nItems(BUR)>1?'les '+nItems(BUR)+' points':'le point')+' du bureau')+'</button></div>':'');

    /* ── Mes projets ── */
    const P=D.projets||[], byP={}; T.forEach(t=>{ const id=t.projet&&t.projet.id; if(id==null||id==='') return; const x=byP[id]||(byP[id]={n:0,r:0}); x.n++; if(t.retard) x.r++; });
    const mx=Math.max(1,...P.map(p=>num(p.h30))), actifs=P.filter(p=>num(p.h30)>0).length;
    const prow=(p,i)=>{ const x=byP[p.id], h=num(p.h30);
      const tg=x?(x.r?'<i class="k7-tag k7-tr">'+E(pl(x.r,'tâche en retard','tâches en retard'))+'</i>':'')+(x.n-x.r>0?'<i class="k7-tag k7-tn">'+E(pl(x.n-x.r,'tâche ouverte','tâches ouvertes'))+'</i>':''):'';
      return '<div class="k7-pr'+(i>=PROJ_VIS?' k7-cache':'')+'" data-ref="p:'+E(p.id)+'"><span class="k7-num" title="'+E(p.num||'')+'">'+E(p.num||'—')+'</span>'
        +'<div class="k7-t"><b title="'+E(p.titre||'')+'">'+E(p.titre||'(sans titre)')+'</b><span>'+E([p.mo,p.phase].filter(Boolean).join(' · ')||'—')+'</span>'+(tg?'<span class="k7-tgs">'+tg+'</span>':'')+'</div>'
        +'<div class="k7-h30">'+(h>0?'<b>'+H(h)+' h</b>':'<b class="k7-z">—</b>')+'<i class="k7-mb"><i style="width:'+Math.round(h/mx*100)+'%"></i></i></div>'
        +'<div class="k7-der'+(p.derniere?'':' k7-gr')+'">'+(p.derniere?E(O.rel(dt(p.derniere))):'pas de saisie')+'</div></div>'; };
    const listeP=P.length
      ?'<div'+(P.length>PROJ_VIS?' class="k7-lim"':'')+'><div class="k7-prh"><span>N°</span><span>Projet · maître de l’ouvrage · phase</span><span>Mes heures · 30 j</span><span>Ma dernière saisie</span></div>'
        +P.map(prow).join('')
        +(P.length>PROJ_VIS?'<div class="k7-plus k7-p0">'+tog(P.length-PROJ_VIS)+'</div>':'')+'</div>'
      :'<div class="k7-vide k7-neutre"><i></i>Aucun projet en cours ne vous est attribué.</div>';
    const FV=D.favoris||[], avecFav=SL.includes('favoris');
    const favoris=avecFav?'<div class="k7-fvb'+(FV.length>FAV_VIS?' k7-lim':'')+'"><div class="k7-fvh">Favoris'+(FV.length?' · '+FV.length:'')+'</div>'
      +(FV.length?FV.map((f,i)=>'<div class="k7-fv'+(i>=FAV_VIS?' k7-cache':'')+'" data-ref="'+E(f.ref)+'"><span class="k7-ic">'+S(f.ico||'star')+'</span><div class="k7-t"><b title="'+E(f.t||'')+'">'+E(f.t||'')+'</b>'+(f.s?'<span>'+E(f.s)+'</span>':'')+'</div></div>').join('')
          +(FV.length>FAV_VIS?'<div class="k7-plus k7-p0">'+tog(FV.length-FAV_VIS)+'</div>':'')
        :'<div class="k7-vide k7-neutre"><i></i>Épinglez un projet, un contact ou un membre depuis sa fiche pour le retrouver ici.</div>')+'</div>':'';
    const panP='<div class="k7-ph"><h3>Mes projets en cours</h3><span class="k7-pd">'+(P.length?E(pl(actifs,'projet','projets')+' avec mes heures ces 30 jours'):'')+'</span><span class="k7-pl"><span class="k7-a" data-go="nx-mesprojets">Tous mes projets</span></span></div>'
      +'<div class="k7-pj'+(avecFav?' k7-af':'')+'"><div>'+listeP+'</div>'+favoris+'</div>';

    /* ── Mes heures : le mois en calendrier, les jours à compléter ── */
    const MJ=mo.jours||[], off=MJ.length?Math.max(0,DW.indexOf(MJ[0].lib)):0;
    const cell=j=>{ const e=etat(j), h=num(j.h), p=num(j.prevu), r=p>0?Math.min(100,Math.round(h/p*100)):0;
      const txt=h>0?H(h):e==='vi'?'à saisir':e==='fe'?'férié':'';
      return '<span class="k7-cc k7-c-'+e+(j.auj?' k7-aj':'')+'" data-go="h-saisie" data-arg="jour:'+E(j.iso)+'" title="'+E(tip(j))+'"><b>'+E(j.num)+'</b><em>'+E(txt)+'</em>'+(e==='pa'?'<i><u style="width:'+r+'%"></u></i>':'')+'</span>'; };
    const cal=MJ.length
      ?'<div class="k7-calh">'+DW.map(d=>'<span>'+d+'</span>').join('')+'</div><div class="k7-cal">'+'<span class="k7-cv"></span>'.repeat(off)+MJ.map(cell).join('')+'</div>'
        +'<div class="k7-leg"><span class="k7-l-ok"><i></i>complet</span><span class="k7-l-pa"><i></i>partiel</span><span class="k7-l-vi"><i></i>sans heures</span><span class="k7-l-we"><i></i>week-end, férié</span><span class="k7-l-aj"><i></i>aujourd’hui</span></div>'
      :'<div class="k7-vide k7-neutre"><i></i>Le calendrier du mois n’est pas disponible.</div>';
    const hk=(l,v,cl)=>'<div><div class="k7-hl" title="'+E(l)+'">'+E(l)+'</div><div class="k7-hv'+(cl?' '+cl:'')+'">'+v+'<small>h</small></div></div>';
    const cote='<div class="k7-hk">'+hk('Saisi · '+moLib,H(mo.h))+hk('Prévu à ce jour',H(pAD))+hk('Écart à ce jour',sgn(ec),ec<-0.5?'k7-or':'')+hk('Prévu sur le mois',H(mo.prevu))+'</div>'
      +'<div class="k7-jh">Jours à compléter<span>'+J.length+'</span></div>'
      +(J.length?J.map(j=>'<div class="k7-jl" data-go="h-saisie" data-arg="jour:'+E(j)+'"><i></i><span>'+E(O.jour(j))+'</span><em>Saisir ›</em></div>').join('')
        :'<div class="k7-vide"><i></i>Aucun jour ouvré sans heures parmi les dix derniers.</div>')
      +'<div class="k7-hlk"><span class="k7-a" data-go="h-saisie">Ma feuille d’heures</span><span class="k7-a" data-go="h-rapport">Rapport des heures</span></div>';
    const panH='<div class="k7-ph"><h3>Mes heures</h3><span class="k7-pd">'+E(moLib)+' · '+H(mo.h)+' / '+H(mo.prevu)+' h</span></div>'
      +'<div class="k7-hg"><div>'+cal+'</div><div>'+cote+'</div></div>';

    /* ── Équipe ── */
    const EQ=D.equipeSemaine||[], tE=EQ.reduce((s,x)=>s+num(x.h),0), mxE=Math.max(1,...EQ.map(x=>num(x.h)));
    const panEq=D.equipe?'<div class="k7-ph"><h3>'+(adm?'Équipe cette semaine':'Sur mes projets cette semaine')+'</h3><span class="k7-pd">'+(EQ.length?E(pl(EQ.length,'personne','personnes')+' · '+H(tE)+' h saisies'):'')+'</span>'
        +'<span class="k7-pl"><span class="k7-a" data-go="mg-heures">Temps de l’équipe</span></span></div>'
      +(EQ.length?'<div'+(EQ.length>EQ_VIS?' class="k7-lim"':'')+'><div class="k7-eqh"><span></span><span>Personne</span><span></span><span>Heures</span></div>'
          +EQ.map((x,i)=>'<div class="k7-eq'+(i>=EQ_VIS?' k7-cache':'')+'" data-ref="s:'+E(x.id)+'"><span class="k7-av">'+E(x.ini||'')+'</span><b title="'+E(x.nom||'')+'">'+E(x.nom||'')+'</b><i class="k7-mb"><i style="width:'+Math.round(num(x.h)/mxE*100)+'%"></i></i><em>'+H(x.h)+' h</em></div>').join('')
          +(EQ.length>EQ_VIS?'<div class="k7-plus k7-p0">'+tog(EQ.length-EQ_VIS)+'</div>':'')+'</div>'
        :'<div class="k7-vide k7-neutre"><i></i>'+(adm?'Aucune heure saisie par l’équipe cette semaine.':'Aucune heure saisie sur vos projets cette semaine.')+'</div>')
      +(SL.includes('semaines12')?'<div class="k7-slot"><div data-slot="semaines12"></div></div>':''):'';

    /* ── Bureau (administrateur) ── */
    const nB=nItems(BUR), nB0=nItems(BUR.filter(e=>e.niv===0));
    const panB=adm?'<div class="k7-ph"><h3>Bureau</h3><span class="k7-pd">'+(nB?E(pl(nB,'point attend','points attendent')+' une décision ou un suivi'):'')+'</span></div>'
      +(BUR.length?'<div class="k7-bg">'+BUR.map(e=>grp(e,true)).join('')+'</div>'
        :'<div class="k7-vide"><i></i>Rien à signaler pour le bureau : sauvegarde, validations, factures et contrats sont à jour.</div>')
      +(SL.includes('factures')?'<div class="k7-slot"><div data-slot="factures"></div></div>':''):'';

    /* ── onglets ── */
    const badge=(n,cl)=>n?'<small'+(cl?' class="'+cl+'"':'')+'>'+n+'</small>':'';
    const ONG=[{k:'afaire',t:'À faire',b:badge(nAF,n0?'k7-rg':''),ti:nAF?(n0?pl(n0,'point en retard','points en retard'):pl(nAF,'point','points')):'rien à faire',html:panAF},
      {k:'projets',t:'Mes projets',b:badge(P.length),ti:pl(P.length,'projet en cours','projets en cours'),html:panP},
      {k:'heures',t:'Mes heures',b:J.length?'<i class="k7-pt"></i>':'',ti:J.length?pl(J.length,'jour à compléter','jours à compléter'):'heures à jour',html:panH}]
      .concat(D.equipe?[{k:'equipe',t:'Équipe',b:'',ti:adm?'l’équipe cette semaine':'les heures sur mes projets cette semaine',html:panEq}]:[])
      .concat(adm?[{k:'bureau',t:'Bureau',b:badge(nB,nB0?'k7-rg':''),ti:nB?pl(nB,'point du bureau','points du bureau'):'rien à signaler',html:panB}]:[]);
    const def=nAF>0?'afaire':'projets';
    const onglets='<div class="k7-ong" role="tablist" aria-label="Cockpit">'+ONG.map(o=>'<button type="button" role="tab" id="k7o-'+o.k+'" aria-controls="k7p-'+o.k+'" aria-selected="'+(o.k===def)+'" tabindex="'+(o.k===def?0:-1)+'" data-k7t="'+o.k+'" class="'+(o.k===def?'on':'')+'" title="'+E(o.t+' — '+o.ti)+'">'+E(o.t)+o.b+'</button>').join('')+'</div>';
    const panneaux=ONG.map(o=>'<div class="k7-pan" role="tabpanel" id="k7p-'+o.k+'" aria-labelledby="k7o-'+o.k+'" data-k7p="'+o.k+'"'+(o.k===def?'':' hidden')+'>'+o.html+'</div>').join('');

    /* ── colonne de gauche ── */
    const moi=D.moi||{};
    const dj=j=>{ const e=etat(j), h=num(j.h), p=num(j.prevu), r=p>0?Math.min(100,Math.round(h/p*100)):(h>0?100:0);
      return '<span class="k7-dj k7-c-'+e+(j.auj?' k7-aj':'')+'" data-go="h-saisie" data-arg="jour:'+E(j.iso)+'" title="'+E(tip(j))+'"><b>'+E(j.lib)+'</b><span class="k7-bx"><i style="height:'+r+'%"></i></span><small>'+(h>0?H(h):j.ferie?'fér.':'')+'</small></span>'; };
    const pS=O.pct(num(sem.h),num(sem.prevu)), pM=O.pct(num(mo.h),num(mo.prevu));
    const gauche='<aside class="k7-g">'
      +'<div class="k7-id"><div class="k7-idr">'+(moi.ini?'<div class="k7-ini">'+E(moi.ini)+'</div>':'')+'<div class="k7-nm"><div class="k7-lb">Cockpit</div><h2>'+E(D.bonjour||'Bonjour')+(moi.prenom?'<br>'+E(moi.prenom):'')+'</h2></div></div>'
        +'<div class="k7-dt">'+E(D.dateLib||'')+(D.semaineNo?(D.dateLib?'<br>':'')+'semaine '+E(D.semaineNo):'')+'</div></div>'
      +'<div class="k7-bl"><h4>Mon temps</h4>'
        +'<div class="k7-tp" data-go="h-saisie" title="Ouvrir ma feuille d’heures"><div class="k7-tl"><span>Semaine'+(D.semaineNo?' '+E(D.semaineNo):'')+'</span><em>'+pS+' %</em></div><div class="k7-val">'+H(sem.h)+'<small>/ '+H(sem.prevu)+' h</small></div>'+ja(sem.h,num(sem.prevu))+'</div>'
        +((sem.jours||[]).length?'<div class="k7-sd">'+sem.jours.map(dj).join('')+'</div>':'')
        +'<div class="k7-tp" data-go="h-rapport" title="Ouvrir le rapport des heures"><div class="k7-tl"><span>'+E(moLib.charAt(0).toLocaleUpperCase('fr')+moLib.slice(1))+'</span><em>'+pM+' %</em></div><div class="k7-val">'+H(mo.h)+'<small>/ '+H(mo.prevu)+' h</small></div>'+ja(mo.h,num(mo.prevu),pAD)
          +'<div class="k7-ts">prévu à ce jour '+H(pAD)+' h · <b'+(ec<-0.5?' class="k7-or"':'')+'>écart '+sgn(ec)+' h</b></div></div>'
        +(J.length?'<button type="button" class="k7-jc" data-k7t="heures" title="Voir les jours dans « Mes heures »"><b>'+J.length+'</b><span>'+(J.length>1?'jours à compléter':'jour à compléter')+'<small>depuis le '+E(low(O.jour(J[0])))+'</small></span><i>›</i></button>'
          :'<div class="k7-ok"><i></i>Aucun jour à compléter</div>')
      +'</div>'
      +'<div class="k7-bl k7-act"><h4>Actions</h4>'+(SL.includes('actions')?'<div data-slot="actions"></div>':'')+'</div>'
      +'</aside>';

    return '<div class="k7-page" data-k7def="'+def+'">'+gauche
      +'<section class="k7-m">'+onglets+panneaux+(SL.includes('carte')?'<div class="k7-carte"><div data-slot="carte"></div></div>':'')+'</section></div>';
  }

  function apres(box,D,O){
    const tabs=[...box.querySelectorAll('.k7-ong [data-k7t]')], pans=[...box.querySelectorAll('[data-k7p]')], ong=box.querySelector('.k7-ong');
    const existe=k=>tabs.some(b=>b.dataset.k7t===k);
    const montrer=(k,focus,garder)=>{ if(!existe(k)) return;
      tabs.forEach(b=>{ const on=b.dataset.k7t===k; b.classList.toggle('on',on); b.setAttribute('aria-selected',on?'true':'false'); b.tabIndex=on?0:-1; if(on&&focus) b.focus(); });
      pans.forEach(p=>{ p.hidden=p.dataset.k7p!==k; });
      if(garder!==false){ try{ sessionStorage.setItem(KS,k); }catch(_){} } };
    let k0=null; try{ k0=sessionStorage.getItem(KS); }catch(_){}
    if(k0&&existe(k0)) montrer(k0,false,false);
    box.addEventListener('click',e=>{
      /* onglet, ou lien vers un onglet depuis la colonne de gauche ou une ligne (sans ouvrir l'écran de la ligne) */
      const t=e.target.closest('[data-k7t]');
      if(t&&box.contains(t)){ e.stopPropagation(); e.preventDefault(); montrer(t.dataset.k7t);
        if(ong&&!t.closest('.k7-ong')){ const r=ong.getBoundingClientRect(); if(r.top<0||r.top>window.innerHeight-120) ong.scrollIntoView({block:'start',behavior:'smooth'}); }
        return; }
      /* « Afficher les n autres » : sur place */
      const b=e.target.closest('.k7-tog');
      if(b&&box.contains(b)){ e.stopPropagation(); const w=b.closest('.k7-lim'); if(!w) return; const o=w.classList.toggle('k7-ouv'); b.textContent=o?'Réduire':(b.dataset.t||'Afficher'); } });
    if(ong) ong.addEventListener('keydown',e=>{ if(!/^(ArrowLeft|ArrowRight|Home|End)$/.test(e.key)) return; const i=Math.max(0,tabs.findIndex(b=>b.classList.contains('on')));
      const j=e.key==='ArrowRight'?(i+1)%tabs.length:e.key==='ArrowLeft'?(i-1+tabs.length)%tabs.length:e.key==='Home'?0:tabs.length-1;
      e.preventDefault(); montrer(tabs[j].dataset.k7t,true); });
    /* emplacements de l'app restés vides (bloc absent, p. ex. factures masquées par le code d'accès) : retirés */
    box.querySelectorAll('.k7-carte,.k7-slot').forEach(w=>{ if(!w.children.length) w.remove(); });
    /* repli : sans la rangée d'actions d'origine, une liste minimale */
    const act=box.querySelector('.k7-act');
    if(act&&!act.querySelector('.acts')){ const S=n=>(O.svg&&O.svg(n))||'';
      act.insertAdjacentHTML('beforeend','<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'); }
  }

  return {
    titre:'Onglets',
    sous:'Une colonne fixe à gauche pour moi, mon temps et mes actions ; à droite des onglets — à faire, projets, heures — : un seul sujet à la fois, presque sans défilement.',
    css, rendre, apres };
})();

/* — proposition 8 — */
/* Cockpit · proposition 8 « Tout sur un écran » (maquette du 05.12.2026 ; Paulo, après les propositions 1 à 5 : « fais-moi 5 nouvelles propositions »).
   Idée : une grille dense de blocs de tailles différentes (« bento » : angles droits, filet noir de 2 px en tête, filet fin autour), pensée pour tenir sur
   un écran de 1440 × 900 sans défiler. La taille d'un bloc dit son importance :
   — en tête, une barre fine : salutation, date · semaine, et les actions de l'app en texte (boutons secondaires réduits à leur icône si la place manque) ;
   — « À faire maintenant » (grand bloc, bandeau jaune) : MES actions dans une seule liste rangée par urgence — en retard (tâches, refus à corriger,
     sauvegarde en échec), aujourd'hui (tâches urgentes, contrats et factures à valider), ensuite (tâches à délai, sans délai) ; 5 lignes au plus ;
   — « Mon temps » : la semaine en 7 barres (jour ouvré passé sans heure souligné de rouge), puis le mois en bande de cases et l'écart à ce jour ;
   — « Jours à compléter » : le nombre en grand et une étiquette par date (un clic ouvre la feuille d'heures de ce jour) ;
   — « Mes projets en cours » : 5 lignes au plus (n°, désignation, phase, heures des 30 jours) ;
   — des petits blocs-chiffres pour le reste, selon le profil (factures échues, retards au bureau, alertes de rentabilité, contrats non signés,
     validations en attente, commissions, registres, équipe…) ; leur nombre règle la grille (1 à 6 blocs, au-delà « Autres points ») ; s'il y en a moins
     de trois, des chiffres personnels les complètent (dernière saisie, mes heures des 30 jours, prochaine échéance) ;
   — en bas : les favoris en une ligne, la carte des projets repliée, puis (administrateur) les cartes de suivi de l'app.
   Chaque élément n'apparaît qu'une fois (le groupe « Tâches en retard » ne reprend pas mes tâches ; les jours sans heures ne sont que dans leur bloc).
   Sous 980 px de zone, la grille passe sur 4 colonnes puis sur une seule, à hauteur libre. Classes préfixées « k8- ». Rien n'est écrit dans la base. */
SGCKP.variantes[8]=(function(){
  const css=`
.sgckp-v8{container:k8 / inline-size;color:var(--s-noir);min-width:0}
.sgckp-v8 .k8-hd{display:flex;align-items:center;flex-wrap:wrap;gap:6px 22px;min-height:46px;padding:5px 0;border-top:2px solid var(--s-noir);border-bottom:1px solid var(--s-filet);margin:0 0 12px;min-width:0}
.sgckp-v8 .k8-id{display:flex;flex-direction:column;justify-content:center;min-width:0;flex:0 1 auto}
.sgckp-v8 .k8-id h2{margin:0;font-size:18px;line-height:1.15;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:0;text-transform:none}
.sgckp-v8 .k8-mt{font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:2px}
.sgckp-v8 .k8-mt b{color:var(--s-noir);font-weight:700}
.sgckp-v8 .k8-ac{margin-left:auto;min-width:0;display:flex;justify-content:flex-end}
.sgckp-v8 .k8-ac .acts{display:flex;flex-direction:row;flex-wrap:wrap;align-items:center;justify-content:flex-end;gap:2px;margin:0;padding:0;background:none;border:0;max-width:none}
.sgckp-v8 .k8-ac .acts .nx-btn{height:30px;padding:0 8px;border:0;background:transparent;color:var(--s-noir);font-size:12px;font-weight:700;gap:6px;justify-content:center}
.sgckp-v8 .k8-ac .acts .nx-btn:hover{background:var(--s-jaune3)}
.sgckp-v8 .k8-ac .acts .nx-btn svg{width:15px;height:15px;flex:0 0 15px;color:var(--s-nuit)}
.sgckp-v8 .k8-ac .acts .nx-btn.pri{background:var(--s-nuit);color:#fff;padding:0 11px;margin-right:4px}
.sgckp-v8 .k8-ac .acts .nx-btn.pri svg{color:#fff}
.sgckp-v8 .k8-ac .acts .nx-btn.pri:hover{background:var(--s-nuit2)}
.sgckp-v8 .k8-ac .acts .nx-kbd{margin-left:4px!important;font-size:10px;padding:0 4px}
.sgckp-v8 .k8-ac .acts .nx-btn:focus-visible{outline:2px solid var(--s-nuit);outline-offset:1px}
@container k8 (max-width:1249px){
  .sgckp-v8 .k8-ac .acts .nx-btn:nth-child(n+4){font-size:0;padding:0 7px;gap:0}
  .sgckp-v8 .k8-ac .acts .nx-btn:nth-child(n+4) .nx-kbd{display:none}
}
/* grille : une colonne, puis 4, puis 6 colonnes à hauteur fixe (tout tient sur un écran) */
.sgckp-v8 .k8-g{display:grid;gap:10px;grid-template-columns:minmax(0,1fr);grid-template-areas:"a" "c" "b" "d" "e";margin:0 0 12px;min-width:0}
.sgckp-v8 .k8-A{grid-area:a}.sgckp-v8 .k8-B{grid-area:b}.sgckp-v8 .k8-C{grid-area:c}.sgckp-v8 .k8-D{grid-area:d}.sgckp-v8 .k8-E{grid-area:e}
@container k8 (min-width:720px){
  .sgckp-v8 .k8-g{grid-template-columns:repeat(4,minmax(0,1fr));grid-template-areas:"a a a a" "b b c c" "d d e e"}
}
@container k8 (min-width:980px){
  .sgckp-v8 .k8-g{grid-template-columns:repeat(6,minmax(0,1fr));grid-template-rows:repeat(5,86px);grid-template-areas:"a a a b b c" "a a a b b c" "a a a b b c" "d d d e e e" "d d d e e e"}
  .sgckp-v8 .k8-b,.sgckp-v8 .k8-p{overflow:hidden}
}
/* bloc */
.sgckp-v8 .k8-b{display:flex;flex-direction:column;min-width:0;min-height:0;background:#fff;border:1px solid var(--s-filet);border-top:2px solid var(--s-noir);padding:0 12px 7px}
.sgckp-v8 .k8-bt{display:flex;align-items:baseline;gap:8px;min-width:0;padding:7px 0 5px;flex:0 0 auto}
.sgckp-v8 .k8-bt h3{margin:0;font-size:12.5px;font-weight:700;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;letter-spacing:0;text-transform:none;color:var(--s-noir)}
.sgckp-v8 .k8-bt .n{font-size:12px;color:var(--s-gris);white-space:nowrap}
.sgckp-v8 .k8-bt .x{margin-left:auto;font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sgckp-v8 .k8-bt .x b{color:var(--s-noir);font-weight:700}
.sgckp-v8 .k8-bc{flex:1 1 auto;min-height:0;min-width:0;display:flex;flex-direction:column}
.sgckp-v8 .k8-bf{flex:0 0 auto;display:flex;align-items:baseline;gap:10px;padding-top:5px;min-height:20px;font-size:11.5px;min-width:0}
.sgckp-v8 .k8-tv{margin-left:auto;font-weight:700;color:var(--s-nuit);white-space:nowrap;border-bottom:1.5px solid var(--s-nuit);line-height:1.25;flex:0 0 auto}
.sgckp-v8 .k8-tv[data-go],.sgckp-v8 .k8-tv[data-ref]{cursor:pointer}
.sgckp-v8 .k8-tv:hover{background:var(--s-jaune)}
.sgckp-v8 .k8-pl{color:var(--s-nuit);font-weight:700;white-space:nowrap;cursor:pointer}
.sgckp-v8 .k8-pl:hover{text-decoration:underline}
.sgckp-v8 .k8-mu{color:var(--s-gris);white-space:nowrap}
.sgckp-v8 [role="link"]:focus-visible{outline:2px solid var(--s-nuit);outline-offset:1px}
.sgckp-v8 .k8-q{display:inline-block;width:8px;height:8px;flex:0 0 8px;background:var(--s-gris3)}
.sgckp-v8 .k8-q.r{background:var(--s-rouge)}.sgckp-v8 .k8-q.o{background:var(--s-orange)}.sgckp-v8 .k8-q.n{background:var(--s-nuit)}
.sgckp-v8 .k8-q.v{background:var(--s-vert)}.sgckp-v8 .k8-q.g{background:var(--s-gris2)}
.sgckp-v8 .k8-vi{display:flex;gap:8px;align-items:baseline;font-size:12.5px;color:var(--s-gris);padding:6px 0;line-height:1.4;font-weight:300}
.sgckp-v8 .k8-vi .k8-q{transform:translateY(-1px)}
/* À faire maintenant */
.sgckp-v8 .k8-A .k8-bt{background:var(--s-jaune2);margin:0 -12px 2px;padding:8px 12px 7px;align-items:center}
.sgckp-v8 .k8-A .k8-bt h3{font-size:15px}
.sgckp-v8 .k8-A .k8-bt .n{font-size:13px;font-weight:700;color:var(--s-noir)}
.sgckp-v8 .k8-sm{margin-left:auto;display:flex;gap:12px;font-size:11.5px;white-space:nowrap;min-width:0;overflow:hidden}
.sgckp-v8 .k8-sm span{display:inline-flex;align-items:center;gap:5px}
.sgckp-v8 .k8-sm b{font-weight:700}
.sgckp-v8 .k8-li{display:grid;grid-template-columns:84px minmax(0,1fr) auto;gap:0 10px;align-items:center;padding:4px 2px 4px 0;border-top:1px solid var(--s-filet);min-height:36px;cursor:pointer;min-width:0}
.sgckp-v8 .k8-li:first-child{border-top:0}
.sgckp-v8 .k8-li:hover{background:var(--s-jaune3)}
.sgckp-v8 .k8-tg{display:flex;align-items:center;gap:6px;font-size:11px;font-weight:700;white-space:nowrap;overflow:hidden}
.sgckp-v8 .k8-tg.r{color:var(--s-rouge)}.sgckp-v8 .k8-tg.n{color:var(--s-nuit)}.sgckp-v8 .k8-tg.g{color:var(--s-gris)}
.sgckp-v8 .k8-tx{min-width:0}
.sgckp-v8 .k8-tx b{display:block;font-size:12.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.3}
.sgckp-v8 .k8-tx span{display:block;font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.3}
.sgckp-v8 .k8-dr{text-align:right;font-size:11.5px;white-space:nowrap;line-height:1.3}
.sgckp-v8 .k8-dr b{display:block;font-weight:700}
.sgckp-v8 .k8-dr span{display:block;color:var(--s-gris)}
.sgckp-v8 .k8-dr.r b{color:var(--s-rouge)}
.sgckp-v8 .k8-fin{display:flex;align-items:baseline;gap:8px;padding:7px 0 0;border-top:1px solid var(--s-filet);font-size:12px;color:var(--s-gris);font-weight:300}
/* Mon temps */
.sgckp-v8 .k8-tvr{display:flex;align-items:baseline;gap:6px;min-width:0}
.sgckp-v8 .k8-tvr .v{font-size:30px;font-weight:700;line-height:1;white-space:nowrap}
.sgckp-v8 .k8-tvr small{font-size:12.5px;color:var(--s-gris);white-space:nowrap}
.sgckp-v8 .k8-tvr .p{margin-left:auto;font-size:13px;font-weight:700;white-space:nowrap}
.sgckp-v8 .k8-jg{height:4px;background:var(--s-nuit3);margin:7px 0 8px;position:relative;flex:0 0 auto}
.sgckp-v8 .k8-jg i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v8 .k8-wk{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;flex:0 0 auto}
.sgckp-v8 .k8-d{display:flex;flex-direction:column;align-items:stretch;gap:2px;cursor:pointer;min-width:0;padding:2px 2px 1px}
.sgckp-v8 .k8-d .l{font-size:10.5px;font-weight:700;text-align:center;white-space:nowrap;overflow:hidden}
.sgckp-v8 .k8-d .b{display:block;height:38px;background:var(--s-nuit3);position:relative}
.sgckp-v8 .k8-d .b i{position:absolute;left:0;right:0;bottom:0;background:var(--s-nuit)}
.sgckp-v8 .k8-d .h{font-size:10.5px;color:var(--s-gris);text-align:center;white-space:nowrap;overflow:hidden}
.sgckp-v8 .k8-d.off .b{background:var(--s-fond)}
.sgckp-v8 .k8-d.fut .b{background:#fff;border:1px solid var(--s-filet)}
.sgckp-v8 .k8-d.manq .b{border-bottom:3px solid var(--s-rouge)}
.sgckp-v8 .k8-d.manq .h{color:var(--s-rouge);font-weight:700}
.sgckp-v8 .k8-d.auj{background:var(--s-jaune2)}
.sgckp-v8 .k8-d:hover .l{text-decoration:underline}
.sgckp-v8 .k8-mo{margin-top:auto;padding-top:7px;border-top:1px solid var(--s-filet);min-width:0}
.sgckp-v8 .k8-mh{display:flex;align-items:baseline;gap:8px;font-size:12px;min-width:0}
.sgckp-v8 .k8-mh b{font-weight:700}
.sgckp-v8 .k8-mh .e{margin-left:auto;white-space:nowrap;color:var(--s-gris)}
.sgckp-v8 .k8-mh .e b{color:var(--s-noir)}
.sgckp-v8 .k8-cal{display:flex;gap:1px;margin-top:5px}
.sgckp-v8 .k8-c2{flex:1 1 0;min-width:0;height:12px;background:var(--s-nuit3);cursor:pointer}
.sgckp-v8 .k8-c2:hover{outline:1px solid var(--s-noir)}
.sgckp-v8 .k8-c2.pl,.sgckp-v8 .k8-lg i.pl{background:var(--s-nuit)}
.sgckp-v8 .k8-c2.pa,.sgckp-v8 .k8-lg i.pa{background:var(--s-nuit2)}
.sgckp-v8 .k8-c2.off,.sgckp-v8 .k8-lg i.off{background:var(--s-fond)}
.sgckp-v8 .k8-c2.fu{background:#fff;border:1px solid var(--s-filet)}
.sgckp-v8 .k8-c2.ma,.sgckp-v8 .k8-lg i.ma{background:#fff;border:2px solid var(--s-rouge)}
.sgckp-v8 .k8-c2.aj{outline:2px solid var(--s-noir);outline-offset:1px;position:relative;z-index:1}
.sgckp-v8 .k8-ms{font-size:11.5px;color:var(--s-gris);margin-top:5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v8 .k8-ms b{color:var(--s-noir);font-weight:700}
.sgckp-v8 .k8-ms b.r{color:var(--s-rouge)}
.sgckp-v8 .k8-lg{display:flex;flex-wrap:wrap;gap:2px 12px;font-size:10.5px;color:var(--s-gris);margin-top:4px}
.sgckp-v8 .k8-lg span{display:inline-flex;align-items:center;gap:4px;white-space:nowrap}
.sgckp-v8 .k8-lg i{display:inline-block;width:9px;height:9px}
/* Jours à compléter */
.sgckp-v8 .k8-big{font-size:38px;font-weight:700;line-height:1;margin-top:2px}
.sgckp-v8 .k8-big.o{color:var(--s-orange)}
.sgckp-v8 .k8-u{font-size:12px;color:var(--s-gris);margin-top:5px;line-height:1.35}
.sgckp-v8 .k8-u b{color:var(--s-noir);font-weight:700}
.sgckp-v8 .k8-ch{display:grid;grid-template-columns:repeat(auto-fill,minmax(58px,1fr));gap:4px;margin-top:9px;min-height:0;overflow:hidden}
.sgckp-v8 .k8-c{display:block;text-align:center;padding:2px 0;font-size:11px;font-weight:700;border:1px solid var(--s-gris3);background:#fff;white-space:nowrap;overflow:hidden;cursor:pointer;line-height:1.35}
.sgckp-v8 .k8-c:hover{background:var(--s-jaune);border-color:var(--s-noir)}
.sgckp-v8 .k8-c.der{border-color:var(--s-noir)}
/* Mes projets */
.sgckp-v8 .k8-pr{display:grid;grid-template-columns:58px minmax(0,1fr) auto auto;gap:0 10px;align-items:baseline;padding:3px 2px 3px 0;border-top:1px solid var(--s-filet);font-size:12.5px;line-height:1.3;cursor:pointer;min-width:0}
.sgckp-v8 .k8-pr:first-child{border-top:0}
.sgckp-v8 .k8-pr:hover{background:var(--s-jaune3)}
.sgckp-v8 .k8-pr .nu{font-weight:700;color:var(--s-nuit);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v8 .k8-pr .ti{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v8 .k8-pr .k8-ph{font-size:11.5px;color:var(--s-gris);white-space:nowrap;max-width:130px;overflow:hidden;text-overflow:ellipsis}
.sgckp-v8 .k8-pr .hh{font-size:11.5px;white-space:nowrap;text-align:right;min-width:64px;color:var(--s-gris)}
.sgckp-v8 .k8-pr .hh b{font-weight:700;color:var(--s-noir)}
/* petits blocs-chiffres : leur nombre règle la grille */
.sgckp-v8 .k8-E{display:grid;gap:10px;grid-template-columns:repeat(2,minmax(0,1fr));min-width:0;min-height:0}
@container k8 (min-width:720px){
  .sgckp-v8 .k8-E.n1{grid-template-columns:minmax(0,1fr)}
  .sgckp-v8 .k8-E.n2,.sgckp-v8 .k8-E.n4{grid-template-columns:repeat(2,minmax(0,1fr))}
  .sgckp-v8 .k8-E.n3,.sgckp-v8 .k8-E.n6{grid-template-columns:repeat(3,minmax(0,1fr))}
  .sgckp-v8 .k8-E.n5{grid-template-columns:repeat(6,minmax(0,1fr))}
  .sgckp-v8 .k8-E.n5>.k8-p{grid-column:span 2}
  .sgckp-v8 .k8-E.n5>.k8-p:nth-child(n+4){grid-column:span 3}
}
@container k8 (min-width:980px){
  .sgckp-v8 .k8-E.n1,.sgckp-v8 .k8-E.n2,.sgckp-v8 .k8-E.n3{grid-template-rows:minmax(0,1fr)}
  .sgckp-v8 .k8-E.n4,.sgckp-v8 .k8-E.n5,.sgckp-v8 .k8-E.n6{grid-template-rows:repeat(2,minmax(0,1fr))}
}
.sgckp-v8 .k8-p{display:flex;flex-direction:column;min-width:0;min-height:0;background:#fff;border:1px solid var(--s-filet);border-top:2px solid var(--s-noir);padding:5px 10px 6px;cursor:pointer}
.sgckp-v8 .k8-p:hover{background:var(--s-jaune3)}
.sgckp-v8 .k8-pt{display:flex;align-items:center;gap:6px;font-size:11.5px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;line-height:1.3}
.sgckp-v8 .k8-pt>span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sgckp-v8 .k8-pv{display:flex;align-items:baseline;gap:5px;margin-top:3px;min-width:0}
.sgckp-v8 .k8-pv b{font-size:26px;font-weight:700;line-height:1;white-space:nowrap}
.sgckp-v8 .k8-pv b.tx{font-size:18px;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sgckp-v8 .k8-pv small{font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sgckp-v8 .k8-p.t-r .k8-pv b{color:var(--s-rouge)}
.sgckp-v8 .k8-p.t-o .k8-pv b{color:var(--s-orange)}
.sgckp-v8 .k8-pls{display:none;margin-top:6px;min-height:0;overflow:hidden}
.sgckp-v8 .k8-E.n1 .k8-pls,.sgckp-v8 .k8-E.n2 .k8-pls,.sgckp-v8 .k8-E.n3 .k8-pls{display:block}
.sgckp-v8 .k8-pli{display:block;font-size:11.5px;padding:3px 0;border-top:1px solid var(--s-filet);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.3}
.sgckp-v8 .k8-pli[data-go],.sgckp-v8 .k8-pli[data-ref]{cursor:pointer}
.sgckp-v8 .k8-pli[data-go]:hover,.sgckp-v8 .k8-pli[data-ref]:hover{background:var(--s-jaune2)}
.sgckp-v8 .k8-pli span{color:var(--s-gris)}
.sgckp-v8 .k8-pli.m{color:var(--s-gris)}
.sgckp-v8 .k8-pf{margin-top:auto;display:flex;align-items:baseline;gap:8px;padding-top:3px;font-size:11px;min-width:0}
.sgckp-v8 .k8-pf .s{color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:1 1 auto}
/* pied = 1re ligne du sujet : masqué quand la liste est affichée (sinon la 1re ligne est lue deux fois) */
.sgckp-v8 .k8-E.n1 .k8-sit,.sgckp-v8 .k8-E.n2 .k8-sit,.sgckp-v8 .k8-E.n3 .k8-sit{visibility:hidden}
.sgckp-v8 .k8-p:not([data-go]):not([data-ref]){cursor:default}
.sgckp-v8 .k8-p:not([data-go]):not([data-ref]):hover{background:#fff}
/* bas de page : favoris, carte, suivi */
.sgckp-v8 .k8-fv{display:flex;align-items:baseline;gap:4px 16px;flex-wrap:wrap;font-size:12px;padding:6px 0;border-top:1px solid var(--s-filet);margin:0 0 10px;min-width:0}
.sgckp-v8 .k8-fv>b{font-weight:700}
.sgckp-v8 .k8-fv .f{display:inline-flex;gap:5px;align-items:center;cursor:pointer;max-width:260px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v8 .k8-fv .f svg{width:13px;height:13px;flex:0 0 13px;color:var(--s-nuit)}
.sgckp-v8 .k8-fv .f:hover{text-decoration:underline}
.sgckp-v8 .k8-ca{margin:0}
.sgckp-v8 .k8-ca .nx-card{margin:0}
.sgckp-v8 .k8-ca .nx-card>h4{padding:7px 0;font-size:13px}
.sgckp-v8 .k8-sv{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:26px;margin:28px 0 0}
.sgckp-v8 .k8-sv>.nx-card{grid-column:auto}
`;

  function rendre(D,O){
    D=D||{};
    const E=O.E, S=n=>(O.svg&&O.svg(n))||'', H=O.H;
    const AT=(Array.isArray(D.aTraiter)?D.aTraiter:[]).filter(Boolean), grp=k=>AT.find(g=>g.k===k);
    const slots=Array.isArray(D.slots)?D.slots:[], has=s=>slots.indexOf(s)>=0;
    const nb=x=>+x||0;
    /* liens : fiche (ref) sinon écran (go, arg) */
    const lien=(go,arg,ref)=>ref?' data-ref="'+E(ref)+'"':go?' data-go="'+E(go)+'"'+(arg?' data-arg="'+E(arg)+'"':''):'';
    const act=(go,arg,ref,tip,sansTab)=>lien(go,arg,ref)+((go||ref)&&!sansTab?' tabindex="0" role="link"':'')+(tip?' title="'+E(tip)+'"':'');
    const min1=s=>String(s||'').replace(/^./,c=>c.toLowerCase());
    const pad=n=>(n<10?'0':'')+n, isoL=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
    const jd=s=>{ const p=String(s||'').slice(0,10).split('-'); return new Date(+p[0]||1970,(+p[1]||1)-1,+p[2]||1); };
    const auj=/^\d{4}-\d\d-\d\d/.test(String(D.date||''))?String(D.date).slice(0,10):isoL(new Date());
    const ecart=s=>Math.round((jd(s)-jd(auj))/864e5);   /* > 0 : à venir */
    const relJ=s=>{ const n=ecart(s); if(n===0) return 'aujourd’hui'; if(n===1) return 'demain'; if(n===-1) return 'hier';
      const a=Math.abs(n), q=a<7?a+' j':a<60?Math.round(a/7)+' sem.':a<730?Math.round(a/30.4)+' mois':''; return q?(n>0?'dans ':'il y a ')+q:O.dfr(s); };
    const dc=s=>{ const t=O.dfr(s); return String(s).slice(0,4)===auj.slice(0,4)?t.slice(0,5):t; };   /* « 23.10 », l'année si elle diffère */
    const signe=x=>(x<0?'−':'+')+H(Math.abs(x));
    const vide=t=>'<div class="k8-vi"><i class="k8-q v"></i><span>'+E(t)+'</span></div>';
    const tout=(go,arg,ref,tip)=>'<span class="k8-tv"'+act(go,arg,ref,tip||'Tout voir')+'>Tout voir</span>';
    const plus=(n,go,arg)=>n>0?'<span class="k8-pl"'+act(go,arg,null,'Afficher la liste complète')+'>… et '+n+' '+(n>1?'autres':'autre')+'</span>':'';
    const bloc=(cls,titre,extra,corps,pied)=>'<section class="k8-b '+cls+'"><header class="k8-bt"><h3>'+E(titre)+'</h3>'+(extra||'')+'</header>'
      +'<div class="k8-bc">'+corps+'</div><footer class="k8-bf">'+(pied||'')+'</footer></section>';

    /* ── À faire maintenant : mes actions, une seule liste rangée par urgence ── */
    const T=(Array.isArray(D.taches)?D.taches:[]).filter(Boolean);
    const pLib=p=>p?[p.num,p.titre].filter(Boolean).join(' · '):'';
    const L=[];
    T.forEach(t=>{ const p=t.projet||{}, duJour=!t.retard&&!!t.delai&&ecart(t.delai)===0, niv=t.retard?1:(t.urgent||duJour)?2:t.delai?3:4;   /* tâche du jour = « aujourd’hui », comme les urgentes */
      const tg=niv===1?['r','en retard']:niv===2?(t.urgent?['o','urgent']:['o','aujourd’hui']):niv===3?['n','à venir']:['g','sans délai'];
      L.push({niv,ord:t.delai||'9999',tg,t:t.sujet||'(sans objet)',s:pLib(p)+(t.urgent&&t.retard?' · urgente':''),
        d:t.delai?'<b>'+E(dc(t.delai))+'</b><span>'+E(relJ(t.delai))+'</span>':'<span>—</span>',dr:niv===1?'r':'',
        go:p.id!=null?null:'taches-encours',ref:p.id!=null?'p:'+p.id:null,
        tip:[t.sujet,pLib(p),t.delai?'délai '+O.dfr(t.delai):'sans délai',t.retard?'en retard':'',t.urgent?'urgente':''].filter(Boolean).join(' · ')}); });
    const vr=grp('vr');
    if(vr) (vr.items||[]).forEach(x=>{ if(!x) return; L.push({niv:1,ord:'0',tg:['r','refusé'],t:x.t||vr.t||'Refusé',s:x.s||'',d:'',go:x.ref?null:(x.go||vr.go||'nx-valider'),arg:x.ref?null:x.arg,ref:x.ref,
      tip:['Refusé par l’administrateur',x.t,x.s].filter(Boolean).join(' · ')}); });
    const sv=grp('sv');
    if(sv){ const ech=/échec/i.test(sv.t||''), x=(sv.items||[])[0]||{};
      L.push({niv:ech?1:2,ord:'0',tg:ech?['r','échec']:['o','à faire'],t:sv.t||'Sauvegarde',s:[x.t,x.s].filter(Boolean).join(' · '),d:'',go:sv.go||'nx-data',tip:[sv.t,x.t,x.s].filter(Boolean).join(' · ')}); }
    const va=grp('va');
    if(va){ const n=nb(va.n)||(va.items||[]).length, x=(va.items||[])[0]||{};
      if(n) L.push({niv:2,ord:'1',tg:['n','à valider'],t:O.pl(n,'contrat ou facture','contrats ou factures')+' à valider',s:x.t?x.t+(n>1?' …':''):'',d:'<b>'+n+'</b>',go:va.go||'nx-valider',tip:va.t||'À valider'}); }
    L.sort((a,b)=>a.niv-b.niv||String(a.ord).localeCompare(String(b.ord)));
    const n1=L.filter(x=>x.niv===1).length, n2=L.filter(x=>x.niv===2).length, n3=L.length-n1-n2;
    const resume=[n1?'<span><i class="k8-q r"></i><b>'+n1+'</b> en retard</span>':'',n2?'<span><i class="k8-q o"></i><b>'+n2+'</b> aujourd’hui</span>':'',n3?'<span><i class="k8-q n"></i><b>'+n3+'</b> ensuite</span>':''].join('');
    const ligneA=x=>'<div class="k8-li"'+act(x.go,x.arg,x.ref,x.tip)+'><span class="k8-tg '+x.tg[0]+'"><i class="k8-q '+x.tg[0]+'"></i>'+E(x.tg[1])+'</span>'
      +'<span class="k8-tx"><b>'+E(x.t)+'</b>'+(x.s?'<span>'+E(x.s)+'</span>':'')+'</span><span class="k8-dr'+(x.dr?' '+x.dr:'')+'">'+(x.d||'')+'</span></div>';
    const blocA=bloc('k8-A','À faire maintenant','<span class="n">'+L.length+'</span>'+(resume?'<span class="k8-sm">'+resume+'</span>':''),
      L.length?L.slice(0,5).map(ligneA).join('')+(L.length<5?'<div class="k8-fin"><i class="k8-q v"></i>Rien d’autre à faire pour l’instant.</div>':''):vide('Rien d’urgent : aucune tâche ni correction en attente.'),
      plus(L.length-5,'taches-encours')+tout('taches-encours',null,null,'Ouvrir mes tâches en cours'));

    /* ── Mon temps : la semaine en 7 barres, le mois en bande de cases ── */
    const tp=D.temps||{}, sem=tp.semaine||{}, mo=tp.mois||{};
    const sJ=(Array.isArray(sem.jours)?sem.jours:[]).filter(j=>j&&j.iso), mJ=(Array.isArray(mo.jours)?mo.jours:[]).filter(j=>j&&j.iso);
    const sh=nb(sem.h), sp=nb(sem.prevu), mh=nb(mo.h), mp=nb(mo.prevu);
    const manq=j=>j.ouvre&&j.passe&&!(nb(j.h)>0);
    const etat=j=>nb(j.h)>0?H(j.h)+' h saisies':j.ferie?'jour férié':!j.ouvre?'week-end':j.futur?'à venir':j.auj?'aucune heure pour l’instant':'aucune heure saisie';
    const jourB=j=>{ const h=nb(j.h), pv=nb(j.prevu), pc=pv?Math.min(100,Math.round(h/pv*100)):(h>0?100:0);
      const cls='k8-d'+(j.auj?' auj':'')+(!j.ouvre?' off':'')+(j.futur?' fut':'')+(manq(j)?' manq':'');
      return '<div class="'+cls+'"'+act('h-saisie','jour:'+j.iso,null,O.jour(j.iso)+' · '+etat(j))+'><span class="l">'+E(j.lib||'')+' '+E(j.num!=null?j.num:'')+'</span>'
        +'<span class="b"><i style="height:'+pc+'%"></i></span><span class="h">'+(h>0?H(h):j.ferie?'fér.':manq(j)?'0':'·')+'</span></div>'; };
    const carre=j=>{ const h=nb(j.h), pv=nb(j.prevu);
      const c=!j.ouvre?'off':j.futur?'fu':manq(j)?'ma':h>0&&(!pv||h>=pv*0.95)?'pl':h>0?'pa':'';
      return '<span class="k8-c2'+(c?' '+c:'')+(j.auj?' aj':'')+'"'+act('h-saisie','jour:'+j.iso,null,O.jour(j.iso)+' · '+etat(j),true)+'></span>'; };
    const hAJ=mJ.filter(j=>!j.futur).reduce((s,j)=>s+nb(j.h),0), pAJ=mJ.filter(j=>!j.futur).reduce((s,j)=>s+nb(j.prevu),0), eAJ=hAJ-pAJ;
    const ecartTxt=Math.abs(eAJ)<0.005?'<b>à jour</b>':'<b'+(eAJ<0?' class="r"':'')+'>'+signe(eAJ)+' h</b>';
    const pS=O.pct(sh,sp);
    const corpsB=(sJ.length||mJ.length)?
        '<div class="k8-tvr"><span class="v">'+H(sh)+'</span><small>'+(sp?'/ '+H(sp)+' h':'h')+'</small>'+(sp?'<span class="p">'+pS+' %</span>':'')+'</div>'
        +'<div class="k8-jg"><i style="width:'+Math.min(100,pS)+'%"></i></div>'
        +(sJ.length?'<div class="k8-wk">'+sJ.map(jourB).join('')+'</div>':'')
        +(mJ.length?'<div class="k8-mo"><div class="k8-mh"><b>'+E(mo.lib||D.moisLib||'Ce mois')+'</b><span class="e"><b>'+H(mh)+'</b>'+(mp?' / '+H(mp):'')+' h</span></div>'
          +'<div class="k8-cal">'+mJ.map(carre).join('')+'</div>'
          +'<div class="k8-ms">Écart à ce jour '+ecartTxt+(pAJ?' · prévu à ce jour '+H(pAJ)+' h':'')+'</div>'
          +'<div class="k8-lg"><span><i class="pl"></i>saisi</span><span><i class="pa"></i>partiel</span><span><i class="ma"></i>à saisir</span><span><i class="off"></i>week-end, férié</span></div></div>':'')
      :vide('Aucune donnée de temps pour cette période.');
    const blocB=bloc('k8-B','Mon temps',D.semaineNo?'<span class="x">semaine '+E(D.semaineNo)+'</span>':'',corpsB,
      '<span class="k8-pl"'+act('h-rapport',null,null,'Ouvrir le rapport des heures')+'>Rapport des heures</span>'+tout('h-saisie',null,null,'Ouvrir ma feuille d’heures'));

    /* ── Jours à compléter ── */
    const JS=(Array.isArray(D.joursSans)?D.joursSans:[]).map(s=>String(s||'').slice(0,10)).filter(s=>/^\d{4}-\d\d-\d\d$/.test(s));
    const nJ=JS.length, chr=JS.slice().sort(), ancien=chr[0], recent=chr[nJ-1];
    const corpsC=nJ?'<div class="k8-big o"'+(nJ>=10?' title="Les 10 jours les plus récents sont listés"':'')+'>'+nJ+'</div>'
        +'<div class="k8-u">'+(nJ>1?'jours ouvrés sans heure<br>du <b>'+E(min1(O.jourCourt(ancien)))+'</b> au <b>'+E(min1(O.jourCourt(recent)))+'</b>':'jour ouvré sans heure<br><b>'+E(O.jour(recent))+'</b>')
        +'</div>'
        +'<div class="k8-ch">'+chr.map(iso=>'<span class="k8-c'+(iso===recent?' der':'')+'"'+act('h-saisie','jour:'+iso,null,'Compléter le '+min1(O.jour(iso)))+'>'+E(O.jourCourt(iso))+'</span>').join('')+'</div>'
      :'<div class="k8-big">0</div><div class="k8-u">jour à compléter</div>'+vide('Toutes vos journées ouvrées récentes ont des heures.');
    const blocC=bloc('k8-C','Jours à compléter','',corpsC,
      tout('h-saisie',nJ?'jour:'+ancien:null,null,nJ?'Ouvrir ma feuille d’heures au '+min1(O.jour(ancien)):'Ouvrir ma feuille d’heures'));

    /* ── Mes projets en cours (les plus actifs d'abord, 5 au plus) ── */
    const P=(Array.isArray(D.projets)?D.projets:[]).filter(Boolean), h30=P.reduce((s,p)=>s+nb(p.h30),0), actifs=P.filter(p=>nb(p.h30)>0).length;
    const ligneP=p=>{ const der=p.derniere?String(p.derniere).slice(0,10):'';
      const hh=nb(p.h30)>0?'<b>'+H(p.h30)+' h</b> · 30 j':der?E(relJ(der)):'pas de saisie';
      const tip=[[p.num,p.titre].filter(Boolean).join(' '),p.mo,p.phase,nb(p.h30)>0?H(p.h30)+' h ces 30 jours':'',der?'dernière saisie le '+O.dfr(der):'pas encore de saisie'].filter(Boolean).join(' · ');
      return '<div class="k8-pr"'+act(p.id!=null?null:'nx-mesprojets',null,p.id!=null?'p:'+p.id:null,tip)+'><span class="nu">'+E(p.num||'—')+'</span><span class="ti">'+E(p.titre||'(sans désignation)')+'</span>'
        +'<span class="k8-ph">'+E(p.phase||'')+'</span><span class="hh">'+hh+'</span></div>'; };   /* pas « ph » : règle globale de l’app (.ph centré, marge auto) */
    const blocD=bloc('k8-D','Mes projets en cours','<span class="n">'+P.length+'</span>'+(h30>0?'<span class="x"><b>'+H(h30)+' h</b> ces 30 jours · '+O.pl(actifs,'projet actif','projets actifs')+'</span>':''),
      P.length?P.slice(0,5).map(ligneP).join(''):vide('Aucun projet en cours ne vous est attribué.'),
      plus(P.length-5,'nx-mesprojets')+tout('nx-mesprojets',null,null,'Ouvrir mes projets'));

    /* ── Petits blocs-chiffres : le reste de « À traiter », l'équipe, puis des chiffres personnels s'il en manque ── */
    const PT=[];
    const lignes=g=>(g.items||[]).filter(Boolean).map(x=>({t:x.t||'',s:x.s||'',go:x.ref?null:(x.go||g.go),arg:x.ref?null:x.arg,ref:x.ref||null}));
    const CFG={
      fe:{t:'Factures échues',ton:'r',u:['facture à relancer','factures à relancer']},
      re:{t:sgSelonCout('Alertes de rentabilité','Heures du contrat dépassées'),ton:'o',u:['projet','projets'],s:sgSelonCout('coût, facturation ou budget à surveiller','phases au-delà des heures prévues')},
      cs:{t:'Contrats non signés',ton:'o',u:['contrat','contrats'],s:'envoyés depuis plus de 30 jours'},
      vp:{t:'En attente de validation',ton:'',u:['document','documents'],s:'envoyés à l’administrateur'},
      ap:{t:'Commissions d’apport',ton:'',u:['à verser','à verser']},
      rg:{t:'Registres en double',ton:'',txt:'À réunir'}
    };
    const deGroupe=g=>{ const c=CFG[g.k]||{}, it=lignes(g), n=nb(g.n)||it.length, it0=it[0]||{};
      return {t:c.t||g.t||'À traiter',ton:c.ton||'',v:c.txt?E(c.txt):String(n),tx:!!c.txt,u:c.txt?'':(c.u?(n>1?c.u[1]:c.u[0]):(n>1?'éléments':'élément')),
        sub:c.s||it0.t||'',subIt:!c.s&&!!it0.t,go:g.go,tip:g.t||c.t,li:it,n}; };
    const ORD=['fe','re','cs','vp','ap','rg'], dans=new Set(['hm','tr','vr','va','sv']);
    ORD.forEach(k=>{ const g=grp(k); if(g) PT.push(deGroupe(g)); });
    /* tâches en retard des autres membres (les miennes sont déjà dans « À faire maintenant ») */
    const tr=grp('tr');
    if(tr){ const cle=(t,r)=>String(t||'(sans objet)')+'|'+String(r||''), miennes={};   /* compteur, pas un ensemble : une tâche de l’équipe au même sujet sur le même projet reste affichée */
      T.filter(t=>t.retard).forEach(t=>{ const k=cle(t.sujet,t.projet&&t.projet.id!=null&&t.projet.id!==''?'p:'+t.projet.id:''); miennes[k]=(miennes[k]||0)+1; });
      const autres=lignes(tr).filter(x=>{ const k=cle(x.t,x.ref); if(miennes[k]>0){ miennes[k]--; return false; } return true; });
      if(autres.length) PT.splice(grp('fe')?1:0,0,{t:'Retards au bureau',ton:'r',v:String(autres.length),u:autres.length>1?'tâches en retard':'tâche en retard',sub:'tâches des autres membres',
        go:tr.go||'taches-encours',tip:'Tâches en retard des autres membres',li:autres,n:autres.length}); }
    AT.filter(g=>!dans.has(g.k)&&ORD.indexOf(g.k)<0).forEach(g=>PT.push(deGroupe(g)));
    if(D.equipe){ const EQ=(Array.isArray(D.equipeSemaine)?D.equipeSemaine:[]).filter(Boolean), tot=EQ.reduce((s,x)=>s+nb(x.h),0);
      PT.push({t:D.admin?'Équipe cette semaine':'Sur mes projets · semaine',ton:'',v:H(tot),u:'h',sub:EQ.length?O.pl(EQ.length,'personne')+' avec des heures':'aucune heure saisie',
        go:'mg-heures',tip:D.admin?'Ouvrir le temps de l’équipe':'Heures saisies sur mes projets cette semaine',
        li:EQ.map(x=>({t:[x.ini,x.nom].filter(Boolean).join(' · '),s:H(x.h)+' h',ref:x.id!=null?'s:'+x.id:null})),n:null}); }   /* n : nombre d’éléments à traiter, sans objet ici (« Autres points » n’affiche pas « · 2 personnes ») */
    /* chiffres personnels, seulement s'il y a moins de trois blocs */
    const F=[];
    let der='';
    mJ.concat(sJ).forEach(j=>{ if(nb(j.h)>0&&!j.futur&&j.iso>der) der=String(j.iso).slice(0,10); });
    P.forEach(p=>{ const d=String(p.derniere||'').slice(0,10); if(/^\d{4}-\d\d-\d\d$/.test(d)&&d>der) der=d; });
    F.push({t:'Dernière saisie',ton:der&&ecart(der)<-7?'o':'',v:der?E(O.dfr(der)):'—',tx:true,u:'',sub:der?relJ(der):'aucune heure saisie',
      go:'h-saisie',arg:der?'jour:'+der:null,tip:der?'Dernière heure saisie : '+O.jour(der):'Aucune heure saisie',
      li:P.filter(p=>p.derniere).sort((a,b)=>String(b.derniere).localeCompare(String(a.derniere))).slice(0,3).map(p=>({t:[p.num,p.titre].filter(Boolean).join(' '),s:O.dfr(p.derniere),ref:p.id!=null?'p:'+p.id:null}))});
    F.push({t:'Mes heures · 30 jours',ton:'',v:H(h30),u:'h',sub:actifs?O.pl(actifs,'projet actif','projets actifs'):'aucun projet actif',go:'h-rapport',tip:'Heures saisies sur mes projets ces 30 jours',
      li:P.filter(p=>nb(p.h30)>0).sort((a,b)=>nb(b.h30)-nb(a.h30)).slice(0,3).map(p=>({t:[p.num,p.titre].filter(Boolean).join(' '),s:H(p.h30)+' h',ref:p.id!=null?'p:'+p.id:null}))});
    const fut=T.filter(t=>t.delai&&!t.retard).sort((a,b)=>String(a.delai).localeCompare(String(b.delai)));
    F.push({t:'Prochaine échéance',ton:'',v:fut.length?E(dc(fut[0].delai)):'—',tx:!fut.length,u:fut.length?relJ(fut[0].delai):'',sub:fut.length?fut[0].sujet||'':'aucun délai à venir',
      go:'taches-encours',tip:fut.length?'Prochain délai : '+(fut[0].sujet||'')+' · '+O.dfr(fut[0].delai):'Aucune tâche à délai à venir',
      li:fut.slice(0,3).map(t=>({t:t.sujet||'(sans objet)',s:O.dfr(t.delai),ref:t.projet&&t.projet.id!=null?'p:'+t.projet.id:null,go:t.projet&&t.projet.id!=null?null:'taches-encours'}))});
    for(let i=0;PT.length<3&&i<F.length;i++) PT.push(F[i]);
    /* six blocs au plus : au-delà, « Autres points » */
    let PR=PT;
    if(PT.length>6){ const reste=PT.slice(5);
      PR=PT.slice(0,5).concat([{t:'Autres points',ton:'',v:String(reste.length),u:'sujets',sub:reste.map(r=>r.t).join(' · '),go:null,arg:null,   /* pas de lien d’ensemble : chaque ligne mène à son écran */
        tip:'Autres points à traiter : '+reste.map(r=>r.t+(r.n!=null?' ('+r.n+')':'')).join(', '),li:reste.map(r=>({t:r.t,s:r.n!=null?String(r.n):'',go:r.go,arg:r.arg}))}]); }
    const petit=x=>{ const li=(x.li||[]).slice(0,3), reste=(x.li||[]).length-li.length;
      return '<div class="k8-p'+(x.ton?' t-'+x.ton:'')+'"'+act(x.go,x.arg,x.ref,x.tip||x.t)+'>'
        +'<div class="k8-pt">'+(x.ton==='r'||x.ton==='o'?'<i class="k8-q '+x.ton+'"></i>':'')+'<span>'+E(x.t)+'</span></div>'   /* texte dans un span : « … » quand le titre est trop long (un conteneur flex coupait sans points de suspension) */
        +'<div class="k8-pv"><b'+(x.tx?' class="tx"':'')+'>'+x.v+'</b>'+(x.u?'<small>'+E(x.u)+'</small>':'')+'</div>'
        +(li.length?'<div class="k8-pls">'+li.map(l=>'<span class="k8-pli"'+act(l.go,l.arg,l.ref,[l.t,l.s].filter(Boolean).join(' · '))+'>'+E(l.t)+(l.s?' <span>· '+E(l.s)+'</span>':'')+'</span>').join('')
          +(reste>0?'<span class="k8-pli m">… et '+reste+' '+(reste>1?'autres':'autre')+'</span>':'')+'</div>':'')
        +'<div class="k8-pf"><span class="s'+(x.subIt?' k8-sit':'')+'">'+E(x.sub||'')+'</span>'+(x.go||x.ref?'<span class="k8-tv">Tout voir</span>':'')+'</div></div>'; };
    const blocE='<div class="k8-E n'+Math.max(1,PR.length)+'">'+(PR.length?PR.map(petit).join(''):'<div class="k8-p"><div class="k8-pt">Rien d’autre</div>'+vide('Aucun autre point à traiter.')+'</div>')+'</div>';

    /* ── En-tête : salutation, date, actions en barre fine ── */
    const meta=[D.dateLib?E(D.dateLib):'',D.semaineNo?'semaine '+E(D.semaineNo):''].filter(Boolean).join(' · ');
    const etatJ=[L.length?'<b>'+O.pl(L.length,'point')+'</b> à faire':'',nJ?'<b>'+O.pl(nJ,'jour')+'</b> à compléter':''].filter(Boolean).join(' · ');
    const tete='<div class="k8-hd"><div class="k8-id"><h2>'+E(D.bonjour||'Bonjour')+(D.moi&&D.moi.prenom?' '+E(D.moi.prenom):'')+'</h2>'
      +'<span class="k8-mt">'+[meta,etatJ||'rien d’urgent aujourd’hui'].filter(Boolean).join(' · ')+'</span></div>'
      +'<div class="k8-ac">'+(has('actions')?'<div data-slot="actions"></div>':'')+'</div></div>';

    /* ── Bas de page : favoris en une ligne, carte des projets repliée, cartes de suivi ── */
    const FV=(Array.isArray(D.favoris)?D.favoris:[]).filter(f=>f&&f.ref);
    const fav=has('favoris')&&FV.length?'<div class="k8-fv"><b>Favoris</b>'+FV.slice(0,8).map(f=>'<span class="f"'+act(null,null,f.ref,[f.t,f.s].filter(Boolean).join(' · '))+'>'+S(f.ico||'star')+E(f.t||'')+'</span>').join('')
      +(FV.length>8?'<span class="k8-mu">… et '+(FV.length-8)+' autres</span>':'')+'</div>':'';
    const suivi=['factures','semaines12'].filter(has);
    return tete
      +'<div class="k8-g">'+blocA+blocB+blocC+blocD+blocE+'</div>'
      +fav
      +(has('carte')?'<div class="k8-ca"><div data-slot="carte"></div></div>':'')
      +(suivi.length?'<div class="k8-sv">'+suivi.map(s=>'<div data-slot="'+s+'"></div>').join('')+'</div>':'');
  }

  function apres(box,D,O){
    const S=n=>(O&&O.svg&&O.svg(n))||'';
    /* repli : sans la rangée d'actions de l'app, une barre minimale */
    const ac=box.querySelector('.k8-ac');
    if(ac&&!ac.querySelector('.acts')) ac.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button>'
      +'<button class="nx-btn" data-fn="chrono">'+S('clock')+'Démarrer le minuteur</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
      +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>';
    /* boutons réduits à leur icône quand la place manque : le libellé reste en infobulle */
    box.querySelectorAll('.k8-ac .acts .nx-btn').forEach(b=>{ const t=(b.textContent||'').replace(/⌘K/,'').replace(/\s+/g,' ').trim(); if(t&&!b.title) b.title=t; if(t&&!b.getAttribute('aria-label')) b.setAttribute('aria-label',t); });
    box.querySelectorAll('.k8-ca,.k8-sv').forEach(w=>{ if(!w.children.length) w.remove(); });
    /* clavier : Entrée ou Espace sur un élément lien = clic */
    box.addEventListener('keydown',e=>{ if(e.key!=='Enter'&&e.key!==' ') return; const t=e.target;
      if(!t||!t.matches||t.tagName==='BUTTON'||!t.matches('.sgckp-v8 [role="link"]')) return; e.preventDefault(); t.click(); });
  }

  return {titre:'Tout sur un écran',
    sous:'Une grille dense de blocs de tailles différentes, lisible sans défiler : le plus urgent en grand, le temps à côté, le reste en petits chiffres.',
    css,rendre,apres};
})();

/* — proposition 9 — */
/* Cockpit · proposition 9 « Par projet » (maquette du 05.12.2026 ; Paulo : « fais-moi 5 nouvelles propositions »). Page de maquette seulement :
   rien n’est écrit dans la base.
   Idée : tout est rangé PAR PROJET au lieu de par type. De haut en bas : bandeau jaune (initiales, salutation, date · semaine ; à droite trois
   chiffres qui mènent plus bas : projets à suivre, éléments en retard, jours à compléter) et barre d’actions en texte ; bande « Mon temps »
   (semaine jour par jour, mois avec le prévu à ce jour, jours à compléter en étiquettes) ; bande « Hors projet » s’il reste quelque chose qui
   n’est rattaché à aucun projet (sauvegarde, registres, factures ou contrats sans projet connu…) ; puis « Projets à suivre » : un index des
   numéros, et une fiche par projet où il se passe quelque chose — carton jaune pâle au grand numéro (titre, maître de l’ouvrage, phase), à droite
   l’état du projet, mes heures 30 jours, dernière saisie, puis SOUS le projet ses éléments (mes tâches avec délai, tâches en retard de l’équipe,
   alertes de rentabilité, refus, à valider, factures échues, contrats non signés, commissions) ; les projets sans rien à signaler en liste courte
   (« Autres projets en cours ») ; enfin le suivi selon le profil et la carte des projets.
   Projet d’un élément : référence « p:<id> », sinon numéro de projet connu trouvé dans le texte (« 99TST · … », « Contrat 99TST · … »,
   « FA26.08_99TST.AC09 »). Les tâches en retard déjà dans « mes tâches » ne sont pas répétées. Classes préfixées « k9- ». */
SGCKP.variantes[9]={
  titre:'Par projet',
  sous:'Tout est rangé par projet : une fiche par projet qui demande quelque chose, ses tâches, alertes et refus dessous ; mon temps et le hors-projet en tête.',
  css:`
.sgckp-v9{color:var(--s-noir);--k9r:var(--s-rouge);--k9o:var(--s-orange);--k9v:var(--s-vert)}
.sgckp-v9 .k9-r{color:var(--k9r)!important}.sgckp-v9 .k9-o{color:var(--k9o)!important}.sgckp-v9 .k9-gr{color:var(--s-gris)!important;font-weight:400!important}
.sgckp-v9 .k9-b{background:none;border:0;padding:0;margin:0;font:inherit;color:inherit;cursor:pointer;text-align:left}
.sgckp-v9 .k9-b:focus-visible,.sgckp-v9 [data-go]:focus-visible{outline:2px solid var(--s-nuit);outline-offset:1px}
.sgckp-v9 .k9-mk{display:inline-block;width:9px;height:9px;flex:0 0 9px;background:var(--s-nuit)}
.sgckp-v9 .k9-n0>.k9-mk,.sgckp-v9 .k9-mk.k9-n0{background:var(--k9r)}
.sgckp-v9 .k9-n1>.k9-mk,.sgckp-v9 .k9-mk.k9-n1{background:var(--k9o)}
.sgckp-v9 .k9-n3>.k9-mk,.sgckp-v9 .k9-mk.k9-n3{background:var(--s-gris3)}
.sgckp-v9 .k9-lk{font-weight:700;color:var(--s-nuit);border-bottom:1.5px solid var(--s-nuit);cursor:pointer;white-space:nowrap}
.sgckp-v9 .k9-lk:hover{background:var(--s-jaune)}

/* ── bandeau jaune ── */
.sgckp-v9 .k9-tete{display:flex;align-items:stretch;flex-wrap:wrap;gap:14px 28px;background:var(--s-jaune2);border-top:2px solid var(--s-noir);padding:16px 22px}
.sgckp-v9 .k9-id{display:flex;align-items:stretch;gap:18px;flex:1 1 360px;min-width:0}
.sgckp-v9 .k9-ini{display:flex;align-items:center;font-size:36px;font-weight:700;color:var(--s-nuit);padding-right:18px;border-right:2px solid var(--s-noir);line-height:1;letter-spacing:.01em}
.sgckp-v9 .k9-nm{min-width:0;display:flex;flex-direction:column;justify-content:center}
.sgckp-v9 .k9-lb{font-size:11px;font-weight:700;color:var(--s-gris)}
.sgckp-v9 .k9-nm h2{margin:2px 0 0;font-size:28px;line-height:1.1;font-weight:700}
.sgckp-v9 .k9-meta{font-size:12.5px;color:var(--s-gris);margin-top:5px}
.sgckp-v9 .k9-tri{display:flex;align-items:stretch;flex:0 1 auto;min-width:0}
.sgckp-v9 .k9-tri>button{display:flex;flex-direction:column;justify-content:center;gap:5px;padding:2px 18px;border:0;border-left:1px solid var(--s-gris3);background:none;font:inherit;color:var(--s-noir);cursor:pointer;text-align:left;min-width:118px}
.sgckp-v9 .k9-tri>button:hover{background:var(--s-jaune3)}
.sgckp-v9 .k9-tri .k9-tl{display:flex;align-items:center;gap:7px}
.sgckp-v9 .k9-tri .k9-tv{font-size:26px;margin-top:0}

/* ── barre d’actions (boutons d’origine, déjà branchés), en texte ── */
.sgckp-v9 .k9-barre{border-bottom:1px solid var(--s-filet)}
.sgckp-v9 .k9-barre .acts{display:flex;flex-wrap:wrap;align-items:center;gap:2px 4px;margin:0;padding:4px 0;min-height:42px}
.sgckp-v9 .k9-barre .acts .nx-btn{height:32px;padding:0 10px;border:0;border-bottom:2px solid transparent;background:none;color:var(--s-noir);font-size:12.5px;font-weight:700;gap:7px;justify-content:flex-start}
.sgckp-v9 .k9-barre .acts .nx-btn:first-child{padding-left:0}
.sgckp-v9 .k9-barre .acts .nx-btn:hover{background:var(--s-jaune3)}
.sgckp-v9 .k9-barre .acts .nx-btn.pri{color:var(--s-nuit);border-bottom-color:var(--s-nuit)}
.sgckp-v9 .k9-barre .acts .nx-btn.on{background:var(--s-jaune)}
.sgckp-v9 .k9-barre .acts .nx-btn svg{width:16px;height:16px;flex:0 0 16px}
.sgckp-v9 .k9-barre .acts [data-fn="pal"]{margin-left:auto}

/* ── sections ── */
.sgckp-v9 .k9-sec{margin:28px 0 0;scroll-margin-top:12px}
.sgckp-v9 .k9-h{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 12px;padding:9px 0;border-top:2px solid var(--s-noir);border-bottom:1px solid var(--s-filet)}
.sgckp-v9 .k9-h h3{margin:0;font-size:15px;font-weight:700}
.sgckp-v9 .k9-h .k9-n{font-size:12px;font-weight:300;color:var(--s-gris)}
.sgckp-v9 .k9-h .k9-lk{margin-left:auto;font-size:12px}
.sgckp-v9 .k9-vide{display:flex;align-items:center;gap:10px;padding:16px 2px;color:var(--s-gris);font-size:13px;font-weight:300;line-height:1.4}
.sgckp-v9 .k9-vide>.k9-mk{background:var(--k9v)}

/* ── Mon temps : une bande ── */
.sgckp-v9 .k9-tps{display:grid;grid-template-columns:minmax(220px,1.05fr) minmax(220px,1fr) minmax(0,2.1fr);border-bottom:1px solid var(--s-filet)}
.sgckp-v9 .k9-tc{padding:14px 22px 15px 0;margin-right:22px;border-right:1px solid var(--s-filet);min-width:0}
.sgckp-v9 .k9-tc:last-child{border-right:0;margin-right:0;padding-right:0}
.sgckp-v9 .k9-tc[data-go]{cursor:pointer}
.sgckp-v9 .k9-tc[data-go]:hover .k9-tv{color:var(--s-nuit)}
.sgckp-v9 .k9-tl{font-size:11.5px;font-weight:700;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v9 .k9-tv{font-size:24px;font-weight:700;line-height:1;margin-top:8px;white-space:nowrap}
.sgckp-v9 .k9-tv small{font-size:12px;font-weight:400;color:var(--s-gris);margin-left:4px}
.sgckp-v9 .k9-ts{font-size:12px;color:var(--s-gris);margin-top:8px;line-height:1.35}
.sgckp-v9 .k9-ts b{font-weight:700;white-space:nowrap}
.sgckp-v9 .k9-sj{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:3px;margin-top:10px;max-width:270px}
.sgckp-v9 .k9-sd{display:flex;flex-direction:column;gap:2px;cursor:pointer;min-width:0}
.sgckp-v9 .k9-sd>b{font-size:10px;font-weight:700;color:var(--s-gris);text-align:center;white-space:nowrap;overflow:hidden}
.sgckp-v9 .k9-sb{display:block;height:18px;border:1px solid var(--s-gris3);background:#fff;position:relative}
.sgckp-v9 .k9-sf{position:absolute;left:0;right:0;bottom:0;background:var(--s-nuit)}
.sgckp-v9 .k9-sd.k9-we .k9-sb{background:var(--s-fond);border-color:var(--s-filet)}
.sgckp-v9 .k9-sd.k9-vd .k9-sb{border-color:var(--k9o);border-bottom-width:3px}
.sgckp-v9 .k9-sd.k9-auj .k9-sb{border:2px solid var(--s-nuit)}
.sgckp-v9 .k9-sd.k9-auj>b{color:var(--s-nuit)}
.sgckp-v9 .k9-sd:hover .k9-sb{background:var(--s-jaune3)}
.sgckp-v9 .k9-ja{height:5px;background:var(--s-nuit3);margin-top:12px;position:relative;max-width:300px}
.sgckp-v9 .k9-ja>span{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v9 .k9-ja>em{position:absolute;top:-3px;bottom:-3px;width:2px;margin-left:-1px;background:var(--s-noir)}
.sgckp-v9 .k9-jr{display:flex;flex-wrap:wrap;gap:4px;margin-top:10px}
.sgckp-v9 .k9-j{font-size:11.5px;font-weight:700;padding:2px 7px;border:1px solid var(--k9o);background:#fff;cursor:pointer;white-space:nowrap}
.sgckp-v9 .k9-j:hover{background:var(--s-jaune)}
.sgckp-v9 .k9-ok{display:flex;align-items:center;gap:9px;margin-top:10px;font-size:13px;font-weight:700}
.sgckp-v9 .k9-ok>.k9-mk{background:var(--k9v)}

/* ── Hors projet ── */
.sgckp-v9 .k9-hors{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:0 28px}
.sgckp-v9 .k9-hg{padding:12px 0 10px;border-bottom:1px solid var(--s-filet);min-width:0}
.sgckp-v9 .k9-hgt{display:flex;align-items:center;gap:9px;min-width:0}
.sgckp-v9 .k9-hgt[data-go]{cursor:pointer}
.sgckp-v9 .k9-hgt[data-go]:hover>b{border-bottom:1.5px solid var(--s-noir)}
.sgckp-v9 .k9-hgt>svg{width:16px;height:16px;flex:0 0 16px;color:var(--s-nuit)}
.sgckp-v9 .k9-hgt>b{font-size:13.5px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sgckp-v9 .k9-c{font-style:normal;font-size:11.5px;font-weight:700;color:var(--s-nuit);background:var(--s-nuit3);padding:0 6px;line-height:18px;margin-left:auto}
.sgckp-v9 .k9-hi{display:block;padding:5px 4px 4px 34px;cursor:pointer;min-width:0}
.sgckp-v9 .k9-hi:hover{background:var(--s-jaune3)}
.sgckp-v9 .k9-hi>b{display:block;font-size:13px;font-weight:400;line-height:1.3;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sgckp-v9 .k9-hi>span{display:block;font-size:11.5px;color:var(--s-gris);line-height:1.3;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.sgckp-v9 .k9-hp{padding:4px 4px 2px 34px;font-size:12px}

/* ── index des projets à suivre ── */
.sgckp-v9 .k9-ix{display:flex;flex-wrap:wrap;gap:6px;padding:12px 0 0}
.sgckp-v9 .k9-ixc{display:inline-flex;align-items:center;gap:7px;height:26px;padding:0 9px;border:1px solid var(--s-gris3);background:#fff;font:inherit;font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;white-space:nowrap}
.sgckp-v9 .k9-ixc:hover{background:var(--s-jaune3);border-color:var(--s-nuit)}
.sgckp-v9 .k9-ixc>small{font-size:11px;font-weight:400;color:var(--s-gris)}
.sgckp-v9 .k9-leg{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:11.5px;color:var(--s-gris);padding:8px 0 0}
.sgckp-v9 .k9-leg>span{display:inline-flex;align-items:center;gap:6px}

/* ── fiche de projet ── */
.sgckp-v9 .k9-fi{display:grid;grid-template-columns:236px minmax(0,1fr);border-top:2px solid var(--s-noir);margin-top:20px;scroll-margin-top:12px}
.sgckp-v9 .k9-fi.k9-plus{display:none}
.sgckp-v9 .k9-projs.k9-tout .k9-fi.k9-plus{display:grid}
.sgckp-v9 .k9-fi.k9-vu .k9-ca{background:var(--s-jaune)}
.sgckp-v9 .k9-ca{background:var(--s-jaune2);padding:14px 18px 16px;cursor:pointer;min-width:0;position:relative}
.sgckp-v9 .k9-ca:hover{background:var(--s-jaune)}
.sgckp-v9 .k9-num{font-size:30px;font-weight:700;color:var(--s-nuit);line-height:1;letter-spacing:.01em;overflow-wrap:anywhere;padding-right:20px}
.sgckp-v9 .k9-ti{font-size:14px;font-weight:700;margin-top:10px;line-height:1.25;overflow-wrap:anywhere}
.sgckp-v9 .k9-mo{font-size:12px;color:var(--s-gris);margin-top:4px;line-height:1.3}
.sgckp-v9 .k9-ph{display:flex;align-items:center;gap:7px;font-size:12px;margin-top:10px}
.sgckp-v9 .k9-ph>.k9-mk{width:7px;height:7px;flex-basis:7px}
.sgckp-v9 .k9-ext{font-size:11.5px;color:var(--s-gris);margin-top:8px;font-style:italic}
.sgckp-v9 .k9-fav{position:absolute;top:13px;right:13px;width:16px;height:16px;color:var(--s-nuit)}
.sgckp-v9 .k9-fav>svg{width:16px;height:16px;display:block}
.sgckp-v9 .k9-co{min-width:0;padding:0 0 2px 22px;border-bottom:1px solid var(--s-filet)}
.sgckp-v9 .k9-sts{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 24px;padding:12px 0 10px;border-bottom:1px solid var(--s-filet);font-size:12px;color:var(--s-gris)}
.sgckp-v9 .k9-st{display:inline-flex;align-items:center;gap:7px;font-weight:700;color:var(--s-nuit);align-self:center}
.sgckp-v9 .k9-st.k9-n0{color:var(--k9r)}.sgckp-v9 .k9-st.k9-n1{color:var(--k9o)}.sgckp-v9 .k9-st.k9-n3{color:var(--s-gris)}
.sgckp-v9 .k9-sts b{color:var(--s-noir);font-weight:700}
.sgckp-v9 .k9-lks{margin-left:auto;display:flex;gap:16px}
/* éléments du projet */
.sgckp-v9 .k9-el{display:grid;grid-template-columns:10px 164px minmax(0,1fr) auto;grid-template-areas:"m ty tx d";gap:0 12px;align-items:baseline;padding:9px 4px 9px 0;border-bottom:1px solid var(--s-filet);cursor:pointer}
.sgckp-v9 .k9-els>.k9-el:last-of-type{border-bottom:0}
.sgckp-v9 .k9-el:hover{background:var(--s-jaune3)}
.sgckp-v9 .k9-el>.k9-mk{grid-area:m;align-self:start;margin-top:5px}
.sgckp-v9 .k9-ty{grid-area:ty;font-size:11.5px;font-weight:700;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v9 .k9-el.k9-n0 .k9-ty{color:var(--k9r)}.sgckp-v9 .k9-el.k9-n1 .k9-ty{color:var(--k9o)}
.sgckp-v9 .k9-et{grid-area:tx;min-width:0}
.sgckp-v9 .k9-et>b{font-size:13.5px;font-weight:700;line-height:1.3}
.sgckp-v9 .k9-et>span{display:block;font-size:12px;color:var(--s-gris);margin-top:2px;line-height:1.35}
.sgckp-v9 .k9-tg{font-style:normal;font-size:10.5px;font-weight:700;color:var(--k9o);border:1.5px solid var(--k9o);padding:0 5px;line-height:16px;margin-left:8px;vertical-align:1px;white-space:nowrap}
.sgckp-v9 .k9-ed{grid-area:d;text-align:right;white-space:nowrap;display:flex;flex-direction:column;align-items:flex-end;gap:2px;align-self:start}
.sgckp-v9 .k9-ed>em{font-style:normal;font-weight:700;font-size:13px}
.sgckp-v9 .k9-ed>small{font-size:11.5px;color:var(--s-gris)}
.sgckp-v9 .k9-el.k9-cache{display:none}
.sgckp-v9 .k9-fi.k9-ouv .k9-el.k9-cache{display:grid}
.sgckp-v9 .k9-rien{padding:12px 0;color:var(--s-gris);font-size:13px;font-weight:300}
.sgckp-v9 .k9-tog{border:0;background:none;padding:0;font:inherit;font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;border-bottom:1.5px solid var(--s-nuit)}
.sgckp-v9 .k9-tog:hover{background:var(--s-jaune)}
.sgckp-v9 .k9-fplus{padding:6px 0 10px 22px}
.sgckp-v9 .k9-pplus{margin-top:16px;padding:10px 0;border-top:1px solid var(--s-filet)}

/* ── autres projets en cours ── */
.sgckp-v9 .k9-au{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:0 28px}
.sgckp-v9 .k9-ap{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 11px;align-items:center;padding:8px 4px;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v9 .k9-ap:hover{background:var(--s-jaune3)}
.sgckp-v9 .k9-anum{font-size:11.5px;font-weight:700;background:var(--s-jaune2);color:var(--s-nuit);padding:0 6px;line-height:20px;min-width:56px;text-align:center;white-space:nowrap}
.sgckp-v9 .k9-ap b{display:block;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v9 .k9-ap span{display:block;font-size:11.5px;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}
.sgckp-v9 .k9-aplus{padding:9px 4px;font-size:12px}

/* ── suivi selon le profil, carte ── */
.sgckp-v9 .k9-suivi{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:26px 32px;align-items:start;margin-top:30px}
.sgckp-v9 .k9-suivi>*{grid-column:auto!important;min-width:0;margin:0}
.sgckp-v9 .k9-carte{margin:30px 0 34px}
.sgckp-v9 .k9-carte>*{min-width:0}

/* ── zone plus étroite ── */
@container (max-width:1120px){
  .sgckp-v9 .k9-tps{grid-template-columns:repeat(2,minmax(0,1fr))}
  .sgckp-v9 .k9-tc:nth-child(2){border-right:0;margin-right:0;padding-right:0}
  .sgckp-v9 .k9-tc:last-child{grid-column:1/-1;border-top:1px solid var(--s-filet)}
  .sgckp-v9 .k9-el{grid-template-columns:10px minmax(0,1fr) auto;grid-template-areas:"m ty d" "m tx d"}
  .sgckp-v9 .k9-ty{margin-bottom:2px}
  .sgckp-v9 .k9-fi{grid-template-columns:200px minmax(0,1fr)}
}
@container (max-width:900px){
  .sgckp-v9 .k9-fi{grid-template-columns:minmax(0,1fr)}
  .sgckp-v9 .k9-ca{display:grid;grid-template-columns:auto minmax(0,1fr);gap:2px 16px;align-items:baseline;padding:12px 16px}
  .sgckp-v9 .k9-num{grid-row:1/span 4;font-size:26px;padding-right:0}
  .sgckp-v9 .k9-ti{margin-top:0}.sgckp-v9 .k9-ph{margin-top:6px}
  .sgckp-v9 .k9-co{padding-left:0}
  .sgckp-v9 .k9-fplus{padding-left:0}
  .sgckp-v9 .k9-suivi{grid-template-columns:minmax(0,1fr)}
  .sgckp-v9 .k9-tri{flex-basis:100%}
  .sgckp-v9 .k9-tri>button:first-child{border-left:0;padding-left:0}
}
@container (max-width:640px){
  .sgckp-v9 .k9-tps{grid-template-columns:minmax(0,1fr)}
  .sgckp-v9 .k9-tc{border-right:0;margin-right:0;padding-right:0;border-bottom:1px solid var(--s-filet)}
  .sgckp-v9 .k9-tc:last-child{border-bottom:0}
  .sgckp-v9 .k9-nm h2{font-size:23px}.sgckp-v9 .k9-ini{font-size:30px}
}
`,
  rendre(D,O){
    D=D||{};
    const E=x=>O.E(x==null?'':String(x)), S=n=>(O.svg&&O.svg(n))||'', H=x=>O.H(+x||0), SL=Array.isArray(D.slots)?D.slots:[];
    const s10=s=>String(s||'').slice(0,10);
    /* jours entre une date et aujourd’hui (négatif = passé), relatif calculé sur D.date */
    const ecart=s=>{ const a=Date.parse(s10(s)), b=Date.parse(s10(D.date)); return isNaN(a)||isNaN(b)?NaN:Math.round((a-b)/864e5); };
    const rel=s=>{ if(!s) return ''; const n=-ecart(s); if(isNaN(n)) return E(O.dfr(s)); return n<=0?'aujourd’hui':n===1?'hier':n<7?'il y a '+n+' jours':n<60?'il y a '+Math.round(n/7)+' sem.':'le '+E(O.dfr(s)); };
    const dIso=s=>{ const m=/(\d{2})\.(\d{2})\.(\d{4})/.exec(String(s||'')); return m?m[3]+'-'+m[2]+'-'+m[1]:null; };
    const lien=(go,arg,ref)=>ref?' data-ref="'+E(ref)+'"':go?' data-go="'+E(go)+'"'+(arg!=null&&arg!==''?' data-arg="'+E(arg)+'"':''):'';
    const esc=s=>String(s).replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
    const pl=(n,s,p)=>O.pl(n,s,p);
    const NIVL=['En retard','Prioritaire','À suivre','Activité'];   /* niveau 1 = tâches urgentes, refus, rentabilité, contrats non signés : pas seulement « à corriger » */

    /* ── projets : mes projets en cours, puis ceux que les éléments désignent ── */
    const F=new Map(), parNum=new Map();
    const fiche=(p,ext)=>({id:String(p.id),num:String(p.num||''),titre:String(p.titre||''),mo:String(p.mo||''),phase:String(p.phase||''),h30:+p.h30||0,h:+p.h||0,derniere:p.derniere||null,ext:!!ext,els:[]});
    (Array.isArray(D.projets)?D.projets:[]).forEach(p=>{ if(!p||p.id==null||p.id==='') return; const f=fiche(p,false); if(F.has(f.id)) return; F.set(f.id,f); if(f.num&&!parNum.has(f.num)) parNum.set(f.num,f); });
    const mesIds=new Set(F.keys());
    const nums=[...parNum.keys()].filter(n=>n.length>=3&&/[A-Za-z]/.test(n)).sort((a,b)=>b.length-a.length);
    const reNum=nums.length?new RegExp('(?:^|[^A-Za-z0-9])('+nums.map(esc).join('|')+')(?![A-Za-z0-9])'):null;
    const tete=str=>{ const m=/^\s*([A-Za-z0-9][A-Za-z0-9._\-]{1,15})\s+·\s+(.*)$/.exec(String(str||'')); return m?{num:m[1],reste:m[2]}:null; };
    const autre=(id,num,titre)=>{ id=String(id); if(F.has(id)) return F.get(id); if(num&&parNum.has(num)) return parNum.get(num);
      const f=fiche({id,num,titre},true); F.set(id,f); if(num) parNum.set(num,f); return f; };
    const projDe=(g,x)=>{ const m=/^p:(.+)$/.exec(String(x.ref||''));
      if(m){ const id=m[1];
        const src=g.k==='re'?x.t:(g.k==='ap'||g.k==='tr')?x.s:(x.t||x.s), h=tete(src);
        const titre=h?(g.k==='re'?h.reste:g.k==='ap'?h.reste.split(' — ')[0]:''):'';
        if(F.has(id)){ const f=F.get(id); if(!f.titre&&titre) f.titre=titre; if(!f.num&&h){ f.num=h.num; if(!parNum.has(h.num)) parNum.set(h.num,f); } return f; }   /* fiche créée par une tâche de l’équipe : le titre vient d’une alerte ou d’une commission */
        return autre(id,h?h.num:'',titre); }
      if(reNum){ const r=reNum.exec(String(x.t||'')+'  '+String(x.s||'')); if(r) return parNum.get(r[1])||null; }
      return null; };
    /* retire du texte d’un élément le numéro et le titre du projet (déjà sur la fiche) */
    const sansP=(txt,f)=>{ let r=String(txt||''); if(f.titre&&f.titre.length>2) r=r.split(f.titre).join('');
      if(f.num) r=r.replace(new RegExp('(^|\\s|·)'+esc(f.num)+'(?=\\s|·|$)','g'),'$1');
      return r.replace(/(\s*·\s*)+/g,' · ').replace(/^\s*·\s*|\s*·\s*$/g,'').replace(/\s{2,}/g,' ').trim(); };

    /* ── mes tâches ── */
    const T=Array.isArray(D.taches)?D.taches.filter(Boolean):[], hors=[];
    const duree=n=>n<14?pl(n,'jour'):n<60?Math.round(n/7)+' sem.':Math.round(n/30)+' mois';   /* « 65 jours » → « 2 mois » */
    const delai=(iso,ret)=>{ if(!iso) return '<em class="k9-gr">sans délai</em>'; const n=ecart(iso), r=ret||n<0;
      const d='<em'+(r?' class="k9-r"':'')+'>'+E(O.dfr(iso))+'</em>'; if(isNaN(n)) return d;
      return d+'<small'+(r?' class="k9-r"':'')+'>'+(n<0?'en retard de '+duree(-n):n===0?'aujourd’hui':n===1?'demain':'dans '+duree(n))+'</small>'; };
    const tSans=[];
    T.forEach(t=>{ const p=t.projet||{}, id=p.id!=null&&p.id!==''?String(p.id):null;
      const f=id?(F.get(id)||autre(id,String(p.num||''),String(p.titre||''))):null;
      const el={niv:t.retard?0:t.urgent?1:2,ty:t.retard?'Ma tâche en retard':t.urgent?'Ma tâche urgente':'Ma tâche',
        t:E(t.sujet||'(sans objet)')+(t.urgent&&t.retard?'<i class="k9-tg">Urgente</i>':''),s:'',d:delai(t.delai,t.retard),
        lien:id?lien('nx-pdom',id+'|Tâches'):lien(t.urgent?'taches-urgent':'taches-encours'),ord:0};
      if(f) f.els.push(el); else tSans.push(t); });
    if(tSans.length) hors.push({g:{k:'tx',t:'Mes tâches sans projet',ico:'task',go:'taches-encours'},niv:tSans.some(t=>t.retard)?0:2,
      items:tSans.map(t=>({t:t.sujet||'(sans objet)',s:t.delai?'délai '+O.dfr(t.delai)+(t.retard?' · en retard':''):'sans délai',go:'taches-encours'}))});

    /* ── points « À traiter » : rattachés à leur projet, sinon hors projet ── */
    const cles={}; T.forEach(t=>{ const p=t.projet||{}, k=String(t.sujet||'(sans objet)')+'|'+(p.id!=null&&p.id!==''?'p:'+p.id:''); cles[k]=(cles[k]||0)+1; });
    const LAB={tr:['Tâche en retard (équipe)',0],re:[sgSelonCout('Rentabilité','Heures du contrat'),1],vr:['Refusé par l’administrateur',1],va:['À valider',2],fe:['Facture échue',0],cs:['Contrat non signé',1],ap:['Commission d’apport',2]};
    const SANS={sv:1,rg:1};
    const elDe=(g,x,f)=>{ const L=LAB[g.k]||[g.t||'À traiter',2]; let t=String(x.t||''), s=String(x.s||''), d='';
      if(g.k==='re'){ t=s||sgSelonCout('Alerte de rentabilité','Heures du contrat dépassées'); s=''; }
      else if(g.k==='tr'){ const iso=dIso(s), n=iso?ecart(iso):NaN; s='';
        d=iso?'<em class="k9-r">'+E(O.dfr(iso))+'</em><small class="k9-r">'+(isNaN(n)||n>=0?'échéance':'en retard de '+duree(-n))+'</small>':''; }
      else if(g.k==='ap'){ const i=s.indexOf(' — '); s=i>=0?s.slice(i+3):sansP(s,f); }
      else if(g.k==='fe'){ const P=s.split(' · '), j=P.findIndex(z=>/^échue le/.test(z)), iso=j>=0?dIso(P[j]):null;
        if(iso){ d='<em class="k9-r">'+E(O.dfr(iso))+'</em><small class="k9-r">échue</small>'; P.splice(j,1); } s=P.join(' · '); }
      else if(g.k==='cs'){ const iso=dIso(s); if(iso){ d='<em>'+E(O.dfr(iso))+'</em><small>envoyé</small>'; s=''; } t=sansP(t,f)||'Contrat envoyé'; }
      else if(g.k==='vr'||g.k==='va'){ t=sansP(t,f)||'Document'; if(t==='Contrat') t='Contrat d’honoraires'; }
      else { t=sansP(t,f)||t; }
      const ln=x.go?lien(x.go,x.arg):g.k==='tr'?lien('nx-pdom',f.id+'|Tâches'):g.go?lien(g.go):x.ref?lien(null,null,x.ref):'';
      return {niv:L[1],ty:L[0],t:E(t),s:s?E(s):'',d,lien:ln,ord:1}; };
    let hm=null;
    (Array.isArray(D.aTraiter)?D.aTraiter:[]).forEach(g=>{ if(!g) return; const items=(Array.isArray(g.items)?g.items:[]).filter(Boolean);
      if(g.k==='hm'){ hm=g; return; }
      const reste=[];
      items.forEach(x=>{ if(g.k==='tr'){ const k=String(x.t||'')+'|'+String(x.ref||''); if(cles[k]){ cles[k]--; return; } }
        const f=SANS[g.k]?null:projDe(g,x); if(f) f.els.push(elDe(g,x,f)); else reste.push(x); });
      if(reste.length){ const ech=g.k==='sv'&&/échec/i.test(g.t||''); hors.push({g,items:reste,niv:ech||g.k==='fe'||g.k==='tr'?0:(g.k==='vr'||g.k==='cs'||g.k==='sv')?1:2}); } });
    hors.sort((a,b)=>a.niv-b.niv);

    /* ── fiches : projets où il se passe quelque chose (éléments ou mes heures ces 30 jours) ── */
    const favP=new Set((Array.isArray(D.favoris)?D.favoris:[]).map(f=>String(f&&f.ref||'')).filter(r=>/^p:/.test(r)).map(r=>r.slice(2)));
    const tous=[...F.values()];
    tous.forEach(f=>{ f.niv=f.els.length?Math.min(...f.els.map(e=>e.niv)):3; });
    const fiches=tous.filter(f=>f.els.length||f.h30>0)
      .sort((a,b)=>a.niv-b.niv||b.els.filter(e=>e.niv===b.niv).length-a.els.filter(e=>e.niv===a.niv).length||b.h30-a.h30||a.num.localeCompare(b.num,'fr',{numeric:true}));
    const autres=tous.filter(f=>!f.ext&&!f.els.length&&!(f.h30>0))
      .sort((a,b)=>String(b.derniere||'').localeCompare(String(a.derniere||''))||a.num.localeCompare(b.num,'fr',{numeric:true}));

    /* ── chiffres de tête ── */
    const nRet=fiches.reduce((s,f)=>s+f.els.filter(e=>e.niv===0).length,0)+hors.reduce((s,h)=>s+(h.niv===0&&h.g.k!=='sv'?(h.g.k==='tx'?tSans.filter(t=>t.retard).length:h.items.length):0),0);
    const J=(Array.isArray(D.joursSans)?D.joursSans:[]).map(s10).filter(s=>/^\d{4}-\d{2}-\d{2}$/.test(s)).sort();
    const nSuivre=fiches.length;
    const moi=D.moi||{};
    const tri='<div class="k9-tri">'
      +'<button type="button" data-k9vers="projs"><span class="k9-tl">Projets à suivre</span><span class="k9-tv">'+nSuivre+'</span></button>'
      +'<button type="button" data-k9vers="'+(nRet?'retard':'projs')+'"><span class="k9-tl">'+(nRet?'<i class="k9-mk k9-n0"></i>':'')+'En retard</span><span class="k9-tv'+(nRet?' k9-r':'')+'">'+nRet+'</span></button>'
      +'<button type="button" data-k9vers="temps"><span class="k9-tl">'+(J.length?'<i class="k9-mk k9-n1"></i>':'')+'Jours à compléter</span><span class="k9-tv'+(J.length?' k9-o':'')+'">'+J.length+'</span></button></div>';
    const teteH='<div class="k9-tete"><div class="k9-id"><div class="k9-ini">'+E(moi.ini||'—')+'</div><div class="k9-nm"><div class="k9-lb">Cockpit · par projet</div>'
      +'<h2>'+E(D.bonjour||'Bonjour')+(moi.prenom?' '+E(moi.prenom):'')+'</h2><div class="k9-meta">'+E(D.dateLib||'')+(D.semaineNo?(D.dateLib?' · ':'')+'semaine '+E(D.semaineNo):'')+'</div></div></div>'+tri+'</div>';
    const barre='<div class="k9-barre">'+(SL.includes('actions')?'<div data-slot="actions"></div>':'')+'</div>';

    /* ── Mon temps ── */
    const tp=D.temps||{}, sem=tp.semaine||{}, mo=tp.mois||{}, sj=Array.isArray(sem.jours)?sem.jours:[], mj=Array.isArray(mo.jours)?mo.jours:[];
    const jour=j=>{ const st=!j.ouvre?'k9-we':(+j.h||0)>0?'k9-pl':j.passe?'k9-vd':'k9-fu', r=Math.round(Math.min(1,j.prevu?(+j.h||0)/j.prevu:((+j.h||0)>0?1:0))*100)||0;
      const tip=O.jour(j.iso)+' · '+((+j.h||0)>0?H(j.h)+' h':j.ferie?'férié':!j.ouvre?'week-end':j.passe?'aucune heure saisie':j.auj?'aujourd’hui':'à venir');
      return '<span class="k9-sd '+st+(j.auj?' k9-auj':'')+'"'+lien('h-saisie','jour:'+s10(j.iso))+' title="'+E(tip)+'"><b>'+E(j.lib||'')+'</b><span class="k9-sb"><span class="k9-sf" style="height:'+r+'%"></span></span></span>'; };
    const vides=sj.filter(j=>j.ouvre&&j.passe&&!((+j.h||0)>0)).length;
    const cSem='<div class="k9-tc"'+lien('h-saisie')+'><div class="k9-tl">'+(D.semaineNo?'Semaine '+E(D.semaineNo):'Cette semaine')+'</div><div class="k9-tv">'+H(sem.h)+'<small>/ '+H(sem.prevu)+' h</small></div>'
      +(sj.length?'<div class="k9-sj">'+sj.map(jour).join('')+'</div>':'')
      +'<div class="k9-ts">'+(vides?'<b class="k9-o">'+pl(vides,'jour ouvré vide','jours ouvrés vides')+'</b> · ':'')+O.pct(+sem.h||0,+sem.prevu||0)+' % du prévu</div></div>';
    const pAD=mj.reduce((s,j)=>s+((j.passe||j.auj)?(+j.prevu||0):0),0), ec=(+mo.h||0)-pAD, pv=+mo.prevu||0;
    const sgn=v=>Math.abs(v)<0.005?'0.00':(v<0?'−':'+')+H(Math.abs(v));
    const cMois='<div class="k9-tc"'+lien('h-rapport')+'><div class="k9-tl">'+E(mo.lib||D.moisLib||'Ce mois')+'</div><div class="k9-tv">'+H(mo.h)+'<small>/ '+H(pv)+' h</small></div>'
      +'<div class="k9-ja"><span style="width:'+(pv?Math.min(100,Math.round((+mo.h||0)/pv*100)):0)+'%"></span>'+(pv?'<em style="left:'+Math.min(100,Math.round(pAD/pv*100))+'%" title="prévu à ce jour"></em>':'')+'</div>'
      +'<div class="k9-ts">prévu à ce jour '+H(pAD)+' h · <b'+(ec<-0.5?' class="k9-o"':'')+'>écart '+sgn(ec)+' h</b></div></div>';
    const cJours='<div class="k9-tc"><div class="k9-tl">Jours à compléter'+(J.length>=10?' · les 10 derniers jours ouvrés':J.length?' · '+J.length:'')+'</div>'
      +(J.length?'<div class="k9-jr">'+J.map(j=>'<span class="k9-j"'+lien('h-saisie','jour:'+j)+' title="'+E('Ouvrir ma feuille d’heures au '+O.dfr(j))+'">'+E(O.jourCourt(j))+'</span>').join('')+'</div>'
          +'<div class="k9-ts">Un clic ouvre ma feuille d’heures à ce jour · <span class="k9-lk"'+lien('h-saisie','jour:'+J[0])+'>Commencer au '+E(O.dfr(J[0]).slice(0,5))+'</span></div>'
        :'<div class="k9-ok"><i class="k9-mk"></i>Aucun jour à compléter parmi les dix derniers jours ouvrés.</div>')+'</div>';
    const temps='<section class="k9-sec" data-k9ancre="temps"><div class="k9-h"><h3>Mon temps</h3><span class="k9-n">semaine, mois, jours à compléter</span><span class="k9-lk"'+lien('h-saisie')+'>Ma feuille d’heures</span></div>'
      +'<div class="k9-tps">'+cSem+cMois+cJours+'</div></section>';

    /* ── Hors projet ── */
    const VISH=3, nHors=hors.reduce((s,h)=>s+h.items.length,0);
    const horsH=hors.length?'<section class="k9-sec" data-k9ancre="hors"'+(hors.some(h=>h.niv===0)&&!fiches.some(f=>f.niv===0)?' data-k9ret="1"':'')+'><div class="k9-h"><h3>Hors projet</h3><span class="k9-n">'+pl(nHors,'point rattaché à aucun projet','points rattachés à aucun projet')+'</span></div>'
      +'<div class="k9-hors">'+hors.map(h=>{ const g=h.g, n=h.items.length;
          return '<div class="k9-hg k9-n'+h.niv+'"><div class="k9-hgt"'+lien(g.go)+'><i class="k9-mk k9-n'+h.niv+'"></i>'+S(g.ico||'list')+'<b title="'+E(g.t||'')+'">'+E(g.t||'À traiter')+'</b><i class="k9-c">'+n+'</i></div>'
            +h.items.slice(0,VISH).map(x=>'<span class="k9-hi"'+(x.go?lien(x.go,x.arg):x.ref?lien(null,null,x.ref):lien(g.go))+'><b title="'+E(x.t)+'">'+E(x.t||'')+'</b>'+(x.s?'<span title="'+E(x.s)+'">'+E(x.s)+'</span>':'')+'</span>').join('')
            +(n>VISH?'<div class="k9-hp"><span class="k9-lk"'+lien(g.go)+'>… et '+pl(n-VISH,'autre','autres')+'</span></div>':'')+'</div>'; }).join('')+'</div></section>':'';

    /* ── fiches ── */
    const VISF=8, VISE=4;
    const ficheH=(f,i)=>{ const els=f.els.slice().sort((a,b)=>a.niv-b.niv||a.ord-b.ord), n=els.length;
      const ca='<div class="k9-ca"'+lien('nx-pdom',f.id)+' title="Ouvrir la page du projet">'
        +(favP.has(f.id)?'<span class="k9-fav" title="Dans mes favoris">'+S('star')+'</span>':'')
        +'<div class="k9-num">'+E(f.num||'—')+'</div><div class="k9-ti">'+E(f.titre||'(projet sans titre)')+'</div>'
        +(f.mo?'<div class="k9-mo">'+E(f.mo)+'</div>':'')
        +(f.phase?'<div class="k9-ph"><i class="k9-mk"></i>'+E(f.phase)+'</div>':'')
        +(f.ext?'<div class="k9-ext">Hors de mes projets en cours</div>':'')+'</div>';
      const cpt=[0,1,2].map(k=>els.filter(e=>e.niv===k).length);
      const etat=f.niv===3?'Rien à signaler':[cpt[0]?cpt[0]+' en retard':'',cpt[1]?pl(cpt[1],'prioritaire'):'',cpt[2]?cpt[2]+' à suivre':''].filter(Boolean).join(' · ');
      const sts='<div class="k9-sts"><span class="k9-st k9-n'+f.niv+'"><i class="k9-mk"></i>'+E(etat)+'</span>'
        +'<span>Mes heures · 30 jours <b>'+(f.h30>0?H(f.h30)+' h':'—')+'</b></span>'
        +'<span>Dernière saisie <b>'+(f.derniere?rel(f.derniere):'—')+'</b></span>'
        +(f.h>0?'<span>Au total <b>'+H(f.h)+' h</b></span>':'')
        +'<span class="k9-lks"><span class="k9-lk"'+lien('nx-pdom',f.id)+'>Page du projet</span><span class="k9-lk"'+lien(null,null,'p:'+f.id)+'>Tableau de bord</span></span></div>';
      const liste=n?'<div class="k9-els">'+els.map((e,j)=>'<div class="k9-el k9-n'+e.niv+(j>=VISE?' k9-cache':'')+'"'+e.lien+'><i class="k9-mk"></i><span class="k9-ty" title="'+E(e.ty)+'">'+E(e.ty)+'</span>'
          +'<span class="k9-et"><b>'+e.t+'</b>'+(e.s?'<span>'+e.s+'</span>':'')+'</span><span class="k9-ed">'+(e.d||'')+'</span></div>').join('')
          +(n>VISE?'<div class="k9-fplus"><button type="button" class="k9-tog" data-k9t="el" data-n="'+(n-VISE)+'">Afficher '+(n-VISE>1?'les '+(n-VISE)+' autres':'l’autre')+'</button></div>':'')+'</div>'
        :'<div class="k9-rien">Rien à signaler sur ce projet : mes heures récentes seulement.</div>';
      return '<article class="k9-fi k9-n'+f.niv+(i>=VISF?' k9-plus':'')+'" data-k9p="'+E(f.id)+'"'+(f.niv===0?' data-k9ret="1"':'')+'>'+ca+'<div class="k9-co">'+sts+liste+'</div></article>'; };
    const leg='<div class="k9-leg">'+[0,1,2,3].filter(k=>fiches.some(f=>f.niv===k)).map(k=>'<span><i class="k9-mk k9-n'+k+'"></i>'+NIVL[k]+'</span>').join('')+'</div>';
    const index=fiches.length>1?'<div class="k9-ix">'+fiches.map(f=>'<button type="button" class="k9-ixc k9-n'+f.niv+'" data-k9aller="'+E(f.id)+'" title="'+E((f.num?f.num+' · ':'')+(f.titre||''))+'"><i class="k9-mk"></i>'+E(f.num||'—')+(f.els.length?'<small>'+f.els.length+'</small>':'')+'</button>').join('')+'</div>'+leg:'';
    const P=Array.isArray(D.projets)?D.projets:[];
    const projs='<section class="k9-sec k9-projs" data-k9ancre="projs"><div class="k9-h"><h3>Projets à suivre</h3><span class="k9-n">'
      +(fiches.length?pl(fiches.length,'projet','projets')+' · tâches, alertes, refus et heures des 30 derniers jours':'aucun')+'</span><span class="k9-lk"'+lien('nx-mesprojets')+'>Mes projets</span></div>'
      +index
      +(fiches.length?fiches.map(ficheH).join('')
          +(fiches.length>VISF?'<div class="k9-pplus"><button type="button" class="k9-tog" data-k9t="fi" data-n="'+(fiches.length-VISF)+'">Afficher les '+(fiches.length-VISF)+' autres projets à suivre</button></div>':'')
        :'<div class="k9-vide"><i class="k9-mk"></i>'+(P.length?'Aucun projet ne demande votre attention : pas de tâche ouverte, pas d’alerte, et pas d’heure ces 30 derniers jours.':'Aucun projet en cours ne vous est attribué.')+'</div>')
      +'</section>';

    /* ── autres projets en cours ── */
    const VISA=12;
    const autresH=autres.length?'<section class="k9-sec"><div class="k9-h"><h3>Autres projets en cours</h3><span class="k9-n">'+pl(autres.length,'projet','projets')+' sans rien à signaler</span><span class="k9-lk"'+lien('nx-mesprojets')+'>Mes projets</span></div>'
      +'<div class="k9-au">'+autres.slice(0,VISA).map(f=>'<div class="k9-ap"'+lien('nx-pdom',f.id)+'><span class="k9-anum">'+E(f.num||'—')+'</span><div><b title="'+E(f.titre)+'">'+E(f.titre||'(projet sans titre)')+'</b>'
          +'<span>'+[f.phase?E(f.phase):'',f.derniere?'dernière saisie '+rel(f.derniere):'pas encore de saisie'].filter(Boolean).join(' · ')+'</span></div></div>').join('')+'</div>'
      +(autres.length>VISA?'<div class="k9-aplus"><span class="k9-lk"'+lien('nx-mesprojets')+'>… et '+pl(autres.length-VISA,'autre projet','autres projets')+'</span></div>':'')+'</section>':'';

    /* ── suivi selon le profil, puis la carte ── */
    const suivi=['equipe','factures','semaines12','favoris'].filter(k=>SL.includes(k));
    return teteH+barre+temps+horsH+projs+autresH
      +(suivi.length?'<div class="k9-suivi">'+suivi.map(k=>'<div data-slot="'+k+'"></div>').join('')+'</div>':'')
      +(SL.includes('carte')?'<div class="k9-carte"><div data-slot="carte"></div></div>':'');
  },
  apres(box,D,O){
    const KT='sgckp_v9_tout';
    const pr=box.querySelector('.k9-projs'), tog=pr&&pr.querySelector('[data-k9t="fi"]');
    const lib=b=>{ const n=+b.dataset.n||0; return n>1?'Afficher les '+n+' autres projets à suivre':'Afficher l’autre projet à suivre'; };
    const ouvrir=v=>{ if(!pr) return; pr.classList.toggle('k9-tout',v); if(tog) tog.textContent=v?'Réduire':lib(tog); try{ sessionStorage.setItem(KT,v?'1':''); }catch(_){} };
    let tout=false; try{ tout=sessionStorage.getItem(KT)==='1'; }catch(_){}
    if(tout&&tog) ouvrir(true);
    const vers=el=>{ if(!el) return; el.scrollIntoView({behavior:'smooth',block:'start'}); if(el.classList.contains('k9-fi')){ el.classList.add('k9-vu'); setTimeout(()=>el.classList.remove('k9-vu'),1200); } };
    box.addEventListener('click',e=>{
      const t=e.target.closest('[data-k9t]');
      if(t&&box.contains(t)){ e.stopPropagation();
        if(t.dataset.k9t==='fi') ouvrir(!pr.classList.contains('k9-tout'));
        else { const f=t.closest('.k9-fi'); if(!f) return; const o=f.classList.toggle('k9-ouv'); const n=+t.dataset.n||0; t.textContent=o?'Réduire':'Afficher '+(n>1?'les '+n+' autres':'l’autre'); }
        return; }
      const a=e.target.closest('[data-k9aller]');
      if(a&&box.contains(a)){ e.stopPropagation(); const f=box.querySelector('.k9-fi[data-k9p="'+(window.CSS&&CSS.escape?CSS.escape(a.dataset.k9aller):a.dataset.k9aller)+'"]'); if(!f) return;
        if(f.classList.contains('k9-plus')&&pr&&!pr.classList.contains('k9-tout')) ouvrir(true); vers(f); return; }
      const v=e.target.closest('[data-k9vers]');
      if(v&&box.contains(v)){ e.stopPropagation(); const k=v.dataset.k9vers;
        const el=k==='retard'?box.querySelector('[data-k9ret="1"]'):box.querySelector('[data-k9ancre="'+k+'"]'); vers(el); } });
    /* emplacements restés vides (bloc de l’app absent) : retirés */
    box.querySelectorAll('.k9-suivi,.k9-carte').forEach(w=>{ if(!w.children.length) w.remove(); });
    /* repli : sans la rangée d’actions d’origine, une barre minimale */
    if(!box.querySelector('.k9-barre .acts')){ const bar=box.querySelector('.k9-barre'), S=n=>(O.svg&&O.svg(n))||'';
      if(bar) bar.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button>'
        +'<button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>'; }
  }
};

/* — proposition 10 — */
/* Cockpit · proposition 10 « Le point du jour » (maquette du 05.12.2026 ; Paulo : « fais-moi 5 nouvelles propositions », après les propositions 1 à 5).
   Une lecture éditoriale : en tête, dans le bandeau jaune, un court texte rédigé à partir des données, qui fait le point comme le ferait un collègue
   (« Bonsoir Luc. Il vous manque des heures pour 10 jours ouvrés… ») — chiffres en gras, liens dans le texte ; un second paragraphe « Côté bureau » pour le
   chef de projet et l'administrateur ; à droite (zone large), quatre repères discrets. Dessous, la barre d'actions en texte, puis une LISTE DE CONTRÔLE
   numérotée : chaque point a son état (carré vide = à faire, rouge en retard, orange à rattraper ; carré vert coché = fait), son détail et son bouton
   d'action à droite ; les points faits descendent en fin de liste ; « Tout est à jour » quand il ne reste rien. Puis « Mes projets en cours » en liste,
   l'équipe et les favoris selon le profil, le suivi du bureau (administrateur) et la carte des projets. Rien n'est écrit dans la base.
   Classes préfixées « k10- » (le moteur a des règles globales .sub, .r, .g…). */
SGCKP.variantes[10]={
  titre:'Le point du jour',
  sous:'Un court texte fait le point comme un collègue, puis une liste de contrôle numérotée des actions à faire, mes projets et la carte.',
  css:`
.sgckp-v10{color:var(--s-noir);container:k10/inline-size}

/* ── bandeau : monogramme, sur-titre, texte du point, repères ── */
.sgckp-v10 .k10-tete{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 26px;background:var(--s-jaune2);border-top:2px solid var(--s-noir);padding:22px 26px 24px}
.sgckp-v10 .k10-tete.k10-sansini{grid-template-columns:minmax(0,1fr)}
.sgckp-v10 .k10-ini{display:flex;align-items:flex-start;font-size:40px;font-weight:700;color:var(--s-nuit);line-height:1;padding:2px 24px 0 0;border-right:2px solid var(--s-noir);letter-spacing:.01em}
.sgckp-v10 .k10-txt{min-width:0}
.sgckp-v10 .k10-sur{display:flex;flex-wrap:wrap;gap:2px 14px;font-size:11px;font-weight:700;color:var(--s-gris)}
.sgckp-v10 .k10-sur span+span{font-weight:400}
.sgckp-v10 .k10-lead{margin:10px 0 0;font-size:21px;line-height:1.5;font-weight:300;max-width:38em;text-wrap:pretty}
.sgckp-v10 .k10-lead b,.sgckp-v10 .k10-burp b{font-weight:700}
.sgckp-v10 .k10-a{color:var(--s-nuit);font-weight:400;cursor:pointer;text-decoration:none;border-bottom:1.5px solid var(--s-nuit)}
.sgckp-v10 .k10-a b{color:var(--s-nuit)}
.sgckp-v10 .k10-a:hover{background:var(--s-jaune)}
.sgckp-v10 .k10-pn{font-weight:700;color:var(--s-nuit)}
.sgckp-v10 .k10-bur{margin-top:16px;padding-top:12px;border-top:1px solid var(--s-gris3);max-width:56em}
.sgckp-v10 .k10-burp{margin:6px 0 0;font-size:15px;line-height:1.55;font-weight:300;text-wrap:pretty}
.sgckp-v10 .k10-rep{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0 22px;margin-top:20px;padding-top:12px;border-top:1px solid var(--s-gris3)}
.sgckp-v10 .k10-r{display:block;padding:4px 0 6px;cursor:pointer;min-width:0}
.sgckp-v10 .k10-r:hover .k10-rv{color:var(--s-nuit)}
.sgckp-v10 .k10-r .k10-rl{display:block;font-size:11px;font-weight:700;color:var(--s-gris);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v10 .k10-r .k10-rv{display:block;font-size:17px;font-weight:700;margin-top:4px;white-space:nowrap;line-height:1.15}
.sgckp-v10 .k10-r .k10-rv small{font-size:11px;font-weight:400;color:var(--s-gris);margin-left:3px}
.sgckp-v10 .k10-r .k10-rj{display:block;height:3px;background:#fff;margin-top:6px;position:relative}
.sgckp-v10 .k10-r .k10-rj i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v10 .k10-r .k10-rs{display:block;font-size:11.5px;color:var(--s-gris);margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v10 .k10-r .k10-rs.k10-rg{color:var(--s-rouge);font-weight:700}
@container k10 (min-width:1120px){
  .sgckp-v10 .k10-tete{grid-template-columns:auto minmax(0,1fr) 230px}
  .sgckp-v10 .k10-tete.k10-sansini{grid-template-columns:minmax(0,1fr) 230px}
  .sgckp-v10 .k10-rep{grid-column:auto;grid-template-columns:minmax(0,1fr);gap:0;margin:0;padding:0 0 0 22px;border-top:0;border-left:1px solid var(--s-gris3);align-content:start}
  .sgckp-v10 .k10-r{padding:6px 0 10px;border-bottom:1px solid var(--s-gris3)}
  .sgckp-v10 .k10-r:last-child{border-bottom:0}
}

/* ── barre d'actions en texte (boutons d'origine, déjà branchés) ── */
.sgckp-v10 .k10-act{border-bottom:1px solid var(--s-filet);padding:6px 0;margin:0 0 30px}
.sgckp-v10 .k10-act .acts{display:flex;flex-wrap:wrap;align-items:center;gap:2px 4px;margin:0}
.sgckp-v10 .k10-act .nx-btn{height:32px;padding:0 10px;border:0;border-radius:0;box-shadow:none;background:transparent;font-size:12.5px;font-weight:700;color:var(--s-noir);gap:7px}
.sgckp-v10 .k10-act .nx-btn:hover{background:var(--s-jaune3)}
.sgckp-v10 .k10-act .nx-btn.pri{background:var(--s-nuit);color:#fff;margin-right:6px}
.sgckp-v10 .k10-act .nx-btn.pri:hover{background:var(--s-nuit2)}
.sgckp-v10 .k10-act .nx-btn svg{width:16px;height:16px;flex:0 0 16px}
.sgckp-v10 .k10-act .nx-btn[data-fn="pal"]{margin-left:auto}

/* ── sections ── */
.sgckp-v10 .k10-sec{margin:0 0 34px;min-width:0}
.sgckp-v10 .k10-sec>h3{margin:0;padding:10px 0;font-size:15px;font-weight:700;display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 10px;border-top:2px solid var(--s-noir);border-bottom:1px solid var(--s-filet)}
.sgckp-v10 .k10-sec>h3 em{font-style:normal;font-size:12px;font-weight:300;color:var(--s-gris)}
.sgckp-v10 .k10-sec>h3 .k10-dr{margin-left:auto;display:flex;align-items:center;gap:14px}
.sgckp-v10 .k10-lk{font-size:12px;font-weight:700;color:var(--s-nuit);cursor:pointer;border-bottom:1.5px solid var(--s-nuit);white-space:nowrap}
.sgckp-v10 .k10-lk:hover{background:var(--s-jaune)}
.sgckp-v10 .k10-prog{display:flex;align-items:center;gap:3px}
.sgckp-v10 .k10-prog i{display:block;width:10px;height:10px;box-sizing:border-box;border:1.5px solid var(--s-noir);background:#fff}
.sgckp-v10 .k10-prog i.k10-sr{border-color:var(--s-rouge)}
.sgckp-v10 .k10-prog i.k10-so{border-color:var(--s-orange)}
.sgckp-v10 .k10-prog i.k10-sok{background:var(--s-vert);border-color:var(--s-vert)}
.sgckp-v10 .k10-vide{padding:14px 2px;font-size:12.5px;color:var(--s-gris);font-weight:300}

/* ── liste de contrôle ── */
.sgckp-v10 .k10-ok{display:flex;align-items:center;gap:14px;padding:14px 16px;margin:14px 0 6px;background:var(--s-nuit3)}
.sgckp-v10 .k10-ok>i{display:grid;place-items:center;width:26px;height:26px;flex:0 0 26px;background:var(--s-vert);color:var(--s-noir)}
.sgckp-v10 .k10-ok>i svg{width:17px;height:17px}
.sgckp-v10 .k10-ok b{display:block;font-size:17px;font-weight:700}
.sgckp-v10 .k10-ok span{display:block;font-size:12.5px;color:var(--s-gris);margin-top:2px}
.sgckp-v10 .k10-pt{display:grid;grid-template-columns:34px 20px minmax(0,1fr) auto;gap:0 14px;align-items:start;padding:14px 2px 14px 0;border-bottom:1px solid var(--s-filet)}
.sgckp-v10 .k10-no{font-size:22px;font-weight:700;color:var(--s-nuit);line-height:1;text-align:right}
.sgckp-v10 .k10-cs{display:grid;place-items:center;width:20px;height:20px;box-sizing:border-box;border:2px solid var(--s-noir);background:#fff;margin-top:1px}
.sgckp-v10 .k10-cs svg{width:14px;height:14px}
.sgckp-v10 .k10-pt.k10-sr .k10-cs{border-color:var(--s-rouge)}
.sgckp-v10 .k10-pt.k10-so .k10-cs{border-color:var(--s-orange)}
.sgckp-v10 .k10-pt.k10-sok .k10-cs{background:var(--s-vert);border-color:var(--s-vert);color:var(--s-noir)}
.sgckp-v10 .k10-pt.k10-sok .k10-no{color:var(--s-gris2)}
.sgckp-v10 .k10-c{min-width:0}
.sgckp-v10 .k10-h{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 10px}
.sgckp-v10 .k10-h>b{font-size:15px;font-weight:700;line-height:1.3}
.sgckp-v10 .k10-pt.k10-sok .k10-h>b{font-weight:400;color:var(--s-gris)}
.sgckp-v10 .k10-n{font-size:13px;font-weight:700;white-space:nowrap}
.sgckp-v10 .k10-pt.k10-sr .k10-n{color:var(--s-rouge)}
.sgckp-v10 .k10-pt.k10-so .k10-n{color:var(--s-orange)}
.sgckp-v10 .k10-et{align-self:center;font-size:10.5px;font-weight:700;line-height:15px;padding:0 5px;border:1px solid var(--s-gris2);color:var(--s-gris);white-space:nowrap}
.sgckp-v10 .k10-pt.k10-sr .k10-et{border-color:var(--s-rouge);color:var(--s-rouge)}
.sgckp-v10 .k10-pt.k10-so .k10-et{border-color:var(--s-orange);color:var(--s-orange)}
.sgckp-v10 .k10-pt.k10-sok .k10-et{border-color:var(--s-vert);background:var(--s-vert);color:var(--s-noir)}
.sgckp-v10 .k10-s{font-size:12.5px;color:var(--s-gris);margin-top:4px;line-height:1.4}
.sgckp-v10 .k10-js{display:flex;flex-wrap:wrap;gap:4px;margin-top:9px}
.sgckp-v10 .k10-js span{font-size:11.5px;font-weight:700;padding:3px 7px;border:1px solid var(--s-gris3);background:#fff;cursor:pointer;white-space:nowrap}
.sgckp-v10 .k10-js span:hover{background:var(--s-jaune);border-color:var(--s-noir)}
.sgckp-v10 .k10-dl{margin-top:8px;border-top:1px solid var(--s-filet);max-width:820px}
.sgckp-v10 .k10-li{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:0 14px;align-items:baseline;padding:6px 6px 6px 0;border-bottom:1px solid var(--s-filet);cursor:pointer;font-size:12.5px;line-height:1.35}
.sgckp-v10 .k10-li:hover{background:var(--s-jaune3)}
.sgckp-v10 .k10-li .k10-lt{min-width:0;overflow-wrap:anywhere}
.sgckp-v10 .k10-li .k10-lt b{font-weight:700}
.sgckp-v10 .k10-li .k10-lt span{color:var(--s-gris);font-weight:300}
.sgckp-v10 .k10-li .k10-lq{white-space:nowrap;text-align:right;color:var(--s-gris)}
.sgckp-v10 .k10-li .k10-lq.k10-rg{color:var(--s-rouge);font-weight:700}
.sgckp-v10 .k10-dl .k10-li.k10-x{display:none}
.sgckp-v10 .k10-dl.k10-ferme:not(.ouvert){border-top:0;margin-top:4px}
.sgckp-v10 .k10-dl.ouvert .k10-li.k10-x{display:grid}
.sgckp-v10 .k10-plus{display:flex;align-items:baseline;gap:18px;padding:8px 0 0;font-size:12px}
.sgckp-v10 .k10-plus button{border:0;background:none;padding:0;font:inherit;font-weight:700;color:var(--s-noir);cursor:pointer;border-bottom:1.5px solid var(--s-noir)}
.sgckp-v10 .k10-plus button:hover{background:var(--s-jaune)}
.sgckp-v10 .k10-bt{display:inline-flex;align-items:center;gap:7px;height:32px;padding:0 12px;border:1.5px solid var(--s-noir);border-radius:0;background:#fff;color:var(--s-noir);font:inherit;font-size:12.5px;font-weight:700;cursor:pointer;white-space:nowrap}
.sgckp-v10 .k10-bt:hover{background:var(--s-jaune)}
.sgckp-v10 .k10-bt svg{width:15px;height:15px;flex:0 0 15px}
.sgckp-v10 .k10-bt.k10-pri{background:var(--s-nuit);border-color:var(--s-nuit);color:#fff}
.sgckp-v10 .k10-bt.k10-pri:hover{background:var(--s-nuit2);border-color:var(--s-nuit2)}
.sgckp-v10 .k10-bt.k10-qq{border-color:transparent;background:transparent;color:var(--s-gris);font-weight:400;padding:0 8px}
.sgckp-v10 .k10-bt.k10-qq:hover{color:var(--s-noir);background:var(--s-jaune3)}

/* ── mes projets ── */
.sgckp-v10 .k10-cap,.sgckp-v10 .k10-pr{display:grid;grid-template-columns:84px minmax(0,1fr) 150px 84px;gap:0 14px}
.sgckp-v10 .k10-cap{padding:9px 2px 5px 0;font-size:11px;font-weight:700;color:var(--s-gris);border-bottom:1px solid var(--s-filet)}
.sgckp-v10 .k10-cap span:nth-child(n+3){text-align:right}
.sgckp-v10 .k10-pr{align-items:baseline;padding:10px 2px 10px 0;border-bottom:1px solid var(--s-filet);cursor:pointer}
.sgckp-v10 .k10-pr:hover{background:var(--s-jaune3)}
.sgckp-v10 .k10-pr .k10-pnu{font-size:14px;font-weight:700;color:var(--s-nuit);overflow-wrap:anywhere}
.sgckp-v10 .k10-pr .k10-pti{min-width:0}
.sgckp-v10 .k10-pr .k10-pti b{font-size:13.5px;font-weight:700;line-height:1.3}
.sgckp-v10 .k10-pr .k10-pti span{display:block;font-size:12px;color:var(--s-gris);font-weight:300;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v10 .k10-pr .k10-pde{font-size:12px;color:var(--s-gris);text-align:right;white-space:nowrap}
.sgckp-v10 .k10-pr .k10-phh{font-size:13px;font-weight:700;text-align:right;white-space:nowrap}
.sgckp-v10 .k10-pr .k10-phh.k10-pm{color:var(--s-gris2);font-weight:400}
.sgckp-v10 .k10-pplus{padding:9px 0 0;font-size:12px}

/* ── colonne de droite (équipe, favoris) ── */
.sgckp-v10 .k10-duo{display:grid;grid-template-columns:minmax(0,1fr);gap:0 40px;align-items:start}
.sgckp-v10 .k10-col{min-width:0}
.sgckp-v10 .k10-pe{display:grid;grid-template-columns:30px minmax(0,1fr) 70px 62px;gap:0 10px;align-items:center;padding:7px 2px 7px 0;border-bottom:1px solid var(--s-filet);cursor:pointer}
.sgckp-v10 .k10-pe:hover{background:var(--s-jaune3)}
.sgckp-v10 .k10-pe .k10-pin{display:grid;place-items:center;width:30px;height:30px;background:var(--s-nuit3);color:var(--s-nuit);font-size:11px;font-weight:700}
.sgckp-v10 .k10-pe b{font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sgckp-v10 .k10-pe .k10-pbr{display:block;height:5px;background:var(--s-nuit3);position:relative}
.sgckp-v10 .k10-pe .k10-pbr i{position:absolute;left:0;top:0;bottom:0;background:var(--s-nuit)}
.sgckp-v10 .k10-pe .k10-phh{text-align:right;font-size:12.5px;white-space:nowrap}
.sgckp-v10 .k10-fv{display:flex;align-items:center;gap:10px;padding:8px 2px 8px 0;border-bottom:1px solid var(--s-filet);cursor:pointer;min-width:0}
.sgckp-v10 .k10-fv:hover{background:var(--s-jaune3)}
.sgckp-v10 .k10-fv svg{width:15px;height:15px;flex:0 0 15px;color:var(--s-nuit)}
.sgckp-v10 .k10-fv b{font-size:13px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.sgckp-v10 .k10-fv span{font-size:12px;color:var(--s-gris);font-weight:300;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}

/* ── suivi du bureau (administrateur) et carte ── */
.sgckp-v10 .k10-burx{display:grid;grid-template-columns:repeat(auto-fit,minmax(440px,1fr));gap:30px;margin:0 0 34px}
.sgckp-v10 .k10-burx>*{margin:0;min-width:0;grid-column:auto}
.sgckp-v10 .k10-carte{margin:0 0 10px}

@container k10 (min-width:1100px){
  .sgckp-v10 .k10-duo.deux{grid-template-columns:minmax(0,1.55fr) minmax(0,1fr)}
}
@container k10 (max-width:820px){
  .sgckp-v10 .k10-lead{font-size:18px}
  .sgckp-v10 .k10-rep{grid-template-columns:repeat(2,minmax(0,1fr))}
  .sgckp-v10 .k10-cap,.sgckp-v10 .k10-pr{grid-template-columns:70px minmax(0,1fr) 76px}
  .sgckp-v10 .k10-cap span:nth-child(3),.sgckp-v10 .k10-pr .k10-pde{display:none}
  .sgckp-v10 .k10-burx{grid-template-columns:minmax(0,1fr)}
}
@container k10 (max-width:640px){
  .sgckp-v10 .k10-tete,.sgckp-v10 .k10-tete.k10-sansini{grid-template-columns:minmax(0,1fr);padding:18px 18px 20px}
  .sgckp-v10 .k10-ini{display:none}
  .sgckp-v10 .k10-pt{grid-template-columns:24px 20px minmax(0,1fr)}
  .sgckp-v10 .k10-pt>.k10-ac{grid-column:3;margin-top:10px}
}
`,
  rendre(D,O){
    D=D||{};
    const E=s=>O.E(s==null?'':String(s)), sv=n=>{ try{ return O.svg(n)||''; }catch(_){ return ''; } };
    const H=x=>O.H(+x||0), pl=(n,s,p)=>n+' '+(n>1?(p||s+'s'):s);
    const slots=D.slots||[], aSlot=n=>slots.indexOf(n)>=0;
    const G=(D.aTraiter||[]).filter(g=>g&&(g.items||[]).length);
    const gk=k=>G.find(g=>g.k===k);

    /* ── dates en toutes lettres ── */
    const p2=n=>String(n).padStart(2,'0'), now=new Date();
    const td=/^\d{4}-\d{2}-\d{2}/.test(String(D.date||''))?String(D.date).slice(0,10):now.getFullYear()+'-'+p2(now.getMonth()+1)+'-'+p2(now.getDate());
    const dt=s=>new Date(String(s||'').slice(0,10)+'T00:00'), ok=s=>!!s&&!isNaN(dt(s));
    const MOIS=['janvier','février','mars','avril','mai','juin','juillet','août','septembre','octobre','novembre','décembre'];
    const JOURS=['dimanche','lundi','mardi','mercredi','jeudi','vendredi','samedi'], an0=+td.slice(0,4);
    const dl=(s,jour)=>{ if(!ok(s)) return ''; const d=dt(s); return (jour?JOURS[d.getDay()]+' ':'')+(d.getDate()===1?'1er':d.getDate())+'\u00A0'+MOIS[d.getMonth()]+(d.getFullYear()!==an0?' '+d.getFullYear():''); };
    const ecart=s=>ok(s)?Math.round((dt(s)-dt(td))/864e5):null;
    const quand=s=>{ const e=ecart(s); return e===0?'aujourd’hui':e===1?'demain':'le '+dl(s,true); };

    /* ── petits morceaux de texte ── */
    const b=h=>'<b>'+h+'</b>';
    const aGo=(go,arg)=>' data-go="'+E(go)+'"'+(arg?' data-arg="'+E(arg)+'"':'');
    const lien=(attrs,html,ti)=>'<a class="k10-a"'+attrs+(ti?' title="'+E(ti)+'"':'')+'>'+html+'</a>';
    const lc=s=>s?s.charAt(0).toLowerCase()+s.slice(1):'';
    const liste=L=>L.length<2?(L[0]||''):L.slice(0,-1).join(', ')+' et '+L[L.length-1];
    const projLien=p=>{ const id=p&&p.id; const t=E((p&&(p.num||p.titre))||'(sans numéro)');
      return id!=null&&id!==''?lien(aGo('nx-pdom',String(id)),b(t),[p.num,p.titre].filter(Boolean).join(' · ')):'<span class="k10-pn">'+t+'</span>'; };

    /* ── heures : jours ouvrés passés sans heure (« À traiter », sinon jours du mois) ── */
    const sem=(D.temps&&D.temps.semaine)||{}, mois=(D.temps&&D.temps.mois)||{}, semJ=sem.jours||[], moisJ=mois.jours||[];
    let js=(D.joursSans||[]).map(s=>String(s).slice(0,10)).filter(ok), jsSrc='at';
    if(!js.length){ js=moisJ.filter(j=>j&&j.ouvre&&j.passe&&!(+j.h>0)).map(j=>String(j.iso||'').slice(0,10)).filter(ok); jsSrc='mois'; }
    js=[...new Set(js)].sort();
    const auj=semJ.find(j=>j&&j.auj)||moisJ.find(j=>j&&j.auj)||null, ouvreAuj=!!(auj&&auj.ouvre), hAuj=auj?(+auj.h||0):0;
    const moisNom=lc(String(mois.lib||D.moisLib||'').split(' ')[0]||'');
    const contigu=L=>{ if(L.length<2) return true; let n=0; for(let d=dt(L[0]);d<=dt(L[L.length-1]);d.setDate(d.getDate()+1)){ const w=d.getDay(); if(w>0&&w<6) n++; } return n===L.length; };
    const jl=s=>lien(aGo('h-saisie','jour:'+s),E(dl(s,true)),'Ouvrir ma feuille d’heures à ce jour');

    /* ── tâches ── */
    const T=(D.taches||[]).filter(Boolean), parDelai=(a,c)=>String(a.delai||'9999').localeCompare(String(c.delai||'9999'));
    const tRet=T.filter(t=>t.retard).sort(parDelai);
    const proche=t=>!t.retard&&ok(t.delai)&&ecart(t.delai)<=7;
    const tSem=T.filter(t=>proche(t)||(!t.retard&&t.urgent)).sort((a,c)=>(+proche(c)-+proche(a))||parDelai(a,c));
    const tPro=tSem.filter(proche), tUrg=tSem.filter(t=>!proche(t));
    const tache=t=>{ const p=t.projet||{}, s=E(t.sujet||'(sans objet)');
      return '«\u00A0'+(p.id!=null&&p.id!==''?lien(aGo('nx-pdom',String(p.id)),s,[p.num,p.titre].filter(Boolean).join(' · ')):s)+'\u00A0»'+(p.num?' ('+'<span class="k10-pn">'+E(p.num)+'</span>)':''); };
    /* tâches en retard de l'équipe (administrateur) : « Tâches en retard » sans les miennes */
    /* compteur par sujet et projet (référence « p:<id> ») : une tâche de l’équipe au même sujet sur le même projet reste listée */
    const cle=(s,r)=>String(s||'(sans objet)')+'|'+String(r||''), mesT={};
    tRet.forEach(t=>{ const k=cle(t.sujet,t.projet&&t.projet.id!=null&&t.projet.id!==''?'p:'+t.projet.id:''); mesT[k]=(mesT[k]||0)+1; });
    const trG=gk('tr'), trAutres=trG?(trG.items||[]).filter(x=>{ const k=cle(x.t,x.ref); if(mesT[k]>0){ mesT[k]--; return false; } return true; }):[];

    const P=(D.projets||[]).filter(Boolean);

    /* ── points de la liste de contrôle ── */
    const RANG={r:0,o:1,n:2};
    const itemLigne=x=>({t:x.t||'',s:x.s||'',go:x.go||null,arg:x.arg||null,ref:x.ref||null});
    const chf=n=>{ const s=String(Math.round(n)); return s.replace(/\B(?=(\d{3})+(?!\d))/g,"'"); };
    const totalCHF=g=>(g.items||[]).reduce((s,x)=>{ const m=/·\s*(-?[\d'’ ]+(?:\.\d+)?)\s*CHF/.exec(x.t||''); const v=m?parseFloat(m[1].replace(/['’ ]/g,'')):0; return s+(isFinite(v)?v:0); },0);
    const CFG={
      sv:{ord:5,u:null,etat:g=>/échec/i.test(g.t||'')?'r':'o',titre:g=>/échec/i.test(g.t||'')?'Rétablir la sauvegarde de la base':'Sauvegarder la base',bt:'Sauvegarder',
        s:g=>{ const x=g.items[0]||{}; return [x.t,x.s].filter(Boolean).join(' · '); },det:false},
      vr:{ord:6,u:['document','documents'],etat:'r',titre:'Corriger les documents refusés',bt:'Corriger',s:g=>g.items.length===1?'Renvoyé par l’administrateur, avec son motif : à corriger puis à renvoyer':'Renvoyés par l’administrateur, avec leur motif : à corriger puis à renvoyer'},
      fe:{ord:7,u:['facture','factures'],etat:'r',titre:'Relancer les factures échues',bt:'Relancer',s:g=>{ const v=totalCHF(g); return v?'Total à relancer : '+chf(v)+'\u00A0CHF':'Échéance de paiement dépassée'; }},
      va:{ord:8,u:['document','documents'],etat:'o',titre:'Valider les contrats et factures',bt:'Valider',s:()=>'Le PDF définitif n’est disponible qu’une fois validés'},
      re:{ord:9,u:['projet','projets'],etat:'o',titre:sgSelonCout('Examiner les projets en alerte de rentabilité','Examiner les projets au-delà des heures du contrat'),bt:'Examiner',s:()=>sgSelonCout('Coût au-delà des honoraires, facturation en retard ou phases hors budget','Phases au-delà des heures prévues')},
      cs:{ord:10,u:['contrat','contrats'],etat:'o',titre:'Relancer les contrats non signés',bt:'Relancer',s:()=>'Envoyés depuis plus de trente jours, toujours sans signature'},
      tr:{ord:11,u:['tâche','tâches'],etat:'o',titre:'Relancer l’équipe sur les tâches en retard',bt:'Voir',s:()=>'Tâches de l’équipe dont l’échéance est passée'},
      ap:{ord:12,u:['commission','commissions'],etat:'n',titre:'Verser les commissions d’apport',bt:'Verser',s:()=>'Exigibles au décompte final'},
      rg:{ord:13,u:null,etat:'n',titre:'Réunir les registres en double',bt:'Réunir',s:g=>(g.items[0]||{}).t||'',det:false},
      vp:{ord:14,u:['document','documents'],etat:'n',titre:'Suivre mes documents en attente de validation',bt:'Suivre',s:()=>'En attente de l’administrateur'}
    };
    const pts=[];
    /* 1 · heures des jours passés */
    pts.push({k:'hm',ord:1,ico:'timer',libO:'À rattraper',titre:'Compléter mes heures',n:js.length,u:['jour','jours'],etat:js.length?(js.length>=5?'r':'o'):'ok',
      s:js.length?(js.length===1?'Le '+dl(js[0],true):(contigu(js)?'Du ':'Entre le ')+dl(js[0],true)+(contigu(js)?' au ':' et le ')+dl(js[js.length-1],true))+' · un clic sur un jour l’ouvre dans ma feuille d’heures'
        :'Aucun jour ouvré passé sans heure',
      chips:js, bt:{lib:'Compléter',ico:'cal',go:'h-saisie',arg:js.length?'jour:'+js[0]:null}, btOk:{lib:'Ma feuille d’heures',go:'h-saisie'}});
    /* 2 · heures du jour (jour ouvré seulement) */
    if(ouvreAuj) pts.push({k:'aj',ord:3,ico:'clock',titre:'Saisir mes heures d’aujourd’hui',n:0,etat:hAuj>0?'ok':'n',
      s:hAuj>0?H(hAuj)+' h saisies aujourd’hui'+(+auj.prevu?' sur '+H(auj.prevu)+'\u00A0h prévues':''):(+auj.prevu?H(auj.prevu)+' h prévues aujourd’hui':'Rien de saisi pour le moment'),
      bt:{lib:'Saisir',ico:'timer',fn:'temps'}, btOk:{lib:'Ajouter',fn:'temps'}});
    /* 3 · mes tâches en retard */
    pts.push({k:'tr0',ord:2,ico:'urgent',titre:tRet.length===1?'Traiter ma tâche en retard':'Traiter mes tâches en retard',n:tRet.length,u:['tâche','tâches'],etat:tRet.length?'r':'ok',
      s:tRet.length?(tRet.length===1?'Échue depuis le '+dl(tRet[0].delai):'La plus ancienne est échue depuis le '+dl(tRet[0].delai)):(T.length?'Aucune tâche en retard':'Aucune tâche en cours'),
      det:tRet.map(t=>({t:t.sujet,s:[t.projet&&t.projet.num,t.projet&&t.projet.titre].filter(Boolean).join(' · '),q:'échue le '+O.dfr(t.delai),qc:'k10-rg',
        go:t.projet&&t.projet.id!=null?'nx-pdom':'taches-encours',arg:t.projet&&t.projet.id!=null?String(t.projet.id):null})),
      bt:{lib:'Traiter',ico:'task',go:'taches-encours'}, btOk:{lib:'Mes tâches',go:'taches-encours'}});
    /* 4 · échéances proches et tâches urgentes */
    pts.push({k:'ts',ord:4,ico:'cal',titre:'Préparer les échéances proches',n:tSem.length,u:['tâche','tâches'],etat:tSem.length?(tSem.some(t=>t.urgent)?'o':'n'):'ok',
      s:tSem.length?[tPro.length?'Prochaine échéance '+quand(tPro[0].delai):'',tUrg.length?pl(tUrg.length,'tâche urgente','tâches urgentes'):''].filter(Boolean).join(' · ')
        :'Aucune échéance dans les sept prochains jours',
      det:tSem.map(t=>({t:t.sujet,s:[t.projet&&t.projet.num,t.urgent?'urgente':''].filter(Boolean).join(' · '),q:t.delai?O.dfr(t.delai):'sans échéance',
        go:t.projet&&t.projet.id!=null?'nx-pdom':'taches-encours',arg:t.projet&&t.projet.id!=null?String(t.projet.id):null})),
      bt:{lib:'Voir',ico:'task',go:tPro.length?'taches-encours':'taches-urgent'}, btOk:{lib:'Mes tâches',go:'taches-encours'}});
    /* 5 · points du bureau et du profil (seulement s'ils existent) */
    G.forEach(g=>{ if(g.k==='hm'||g.k==='tr') return; const c=CFG[g.k]||{ord:20,u:['élément','éléments'],etat:'n',titre:g.t||'À traiter',bt:'Ouvrir',s:x=>x.items.length===1?(x.items[0].t||''):''};
      pts.push({k:g.k,ord:c.ord,ico:g.ico||'list',grp:g,titre:typeof c.titre==='function'?c.titre(g):c.titre,n:c.u?g.items.length:0,u:c.u,
        etat:typeof c.etat==='function'?c.etat(g):c.etat,s:c.s?c.s(g):'',det:c.det===false||(!CFG[g.k]&&g.items.length===1)?[]:g.items.map(itemLigne),bt:{lib:c.bt,ico:'next',go:g.go||'nx-home'}}); });
    if(trAutres.length) pts.push({k:'tr',ord:11,ico:'task',grp:trG,titre:CFG.tr.titre,n:trAutres.length,u:CFG.tr.u,etat:'o',s:CFG.tr.s(),det:trAutres.map(itemLigne),bt:{lib:'Voir',ico:'next',go:trG.go||'taches-encours'}});

    const aFaire=pts.filter(p=>p.etat!=='ok').sort((a,c)=>(RANG[a.etat]-RANG[c.etat])||(a.ord-c.ord));
    const faits=pts.filter(p=>p.etat==='ok').sort((a,c)=>a.ord-c.ord);
    const ordre=aFaire.concat(faits);
    const restePerso=aFaire.filter(p=>p.k!=='aj');   /* la saisie du jour n'est pas « en retard » */
    const toutAJour=!restePerso.length;
    const groupes=pts.filter(p=>p.grp).sort((a,c)=>a.ord-c.ord);

    /* ── le texte du point ── */
    const moi=D.moi||{}, salut=(D.bonjour||'Bonjour')+(moi.prenom?' '+moi.prenom:'')+'.';
    const ph=[E(salut)];
    /* heures */
    if(js.length){ const n=js.length, ici=jsSrc==='mois'?' ce mois-ci':'', auMoins=jsSrc==='at'&&n>=10?'au moins ':'';
      if(n===1) ph.push('Il vous manque les heures d’'+b('un jour ouvré')+ici+', le '+jl(js[0])+'.');
      else if(contigu(js)) ph.push('Il vous manque des heures pour '+b(E(auMoins+n+' jours ouvrés'))+ici+', du '+jl(js[0])+' au '+jl(js[n-1])+'.');
      else if(n<=3) ph.push('Il vous manque des heures pour '+b(E(n+' jours ouvrés'))+ici+' : '+liste(js.map(x=>'le '+jl(x)))+'.');
      else ph.push('Il vous manque des heures pour '+b(E(n+' jours ouvrés'))+ici+', entre le '+jl(js[0])+' et le '+jl(js[n-1])+'.');
      if(+sem.h>0) ph.push('Cette semaine, vous en êtes à '+b(E(H(sem.h)+'\u00A0h'))+(+sem.prevu?' sur '+E(H(sem.prevu))+'\u00A0h prévues':'')+'.'); }
    else if(+sem.prevu>0||+sem.h>0||+mois.h>0)
      ph.push('Vos heures sont à jour : '+b(E(H(sem.h)+'\u00A0h'))+' cette semaine'+(+sem.prevu?' sur '+E(H(sem.prevu))+'\u00A0h prévues':'')+(+mois.h>0&&moisNom?', '+b(E(H(mois.h)+'\u00A0h'))+' en '+E(moisNom):'')+'.');
    else ph.push('Vos heures sont à jour.');
    const pensez=ouvreAuj&&!(hAuj>0)&&!!D.bonjour&&D.bonjour!=='Bonjour';
    if(pensez) ph.push('Pensez aussi à '+lien(' data-fn="temps"','saisir celles d’aujourd’hui')+'.');
    /* tâches */
    if(tRet.length===1) ph.push('Une tâche est en retard depuis le '+E(dl(tRet[0].delai))+' : '+tache(tRet[0])+'.');
    else if(tRet.length>1) ph.push(lien(aGo('taches-encours'),b(E(tRet.length+' tâches')))+' sont en retard ; la plus ancienne, '+tache(tRet[0])+', attend depuis le '+E(dl(tRet[0].delai))+'.');
    if(tPro.length===1) ph.push((tRet.length?'Une autre':'Une tâche')+' arrive à échéance '+E(quand(tPro[0].delai))+' : '+tache(tPro[0])+'.');
    else if(tPro.length>1){ const z=tPro[tPro.length-1].delai, e=ecart(z); ph.push(lien(aGo('taches-encours'),b(E(tPro.length+' tâches')))+' arrivent à échéance d’ici '+E(e===0?'ce soir':e===1?'demain':'le '+dl(z,true))+'.'); }
    if(tUrg.length===1) ph.push('La tâche '+tache(tUrg[0])+' est marquée urgente.');
    else if(tUrg.length>1) ph.push(lien(aGo('taches-urgent'),b(E(tUrg.length+' tâches')))+' sont marquées urgentes.');
    if(T.length&&!tRet.length&&!tSem.length) ph.push(T.length===1?'Votre tâche en cours n’a pas d’échéance proche.':'Aucune de vos '+lien(aGo('taches-encours'),b(E(T.length+' tâches')))+' en cours n’est en retard ni proche de son échéance.');
    /* projets */
    if(!P.length) ph.push('Aucun projet en cours ne vous est attribué.');
    else if(P.length===1){ const p=P[0], pl1=projLien(p)+(p.num&&p.titre?' «\u00A0'+E(p.titre)+'\u00A0»':'');
      if(+p.h30>0) ph.push('Votre projet en cours, '+pl1+', a reçu '+b(E(H(p.h30)+'\u00A0h'))+' de votre part ces trente derniers jours'+(p.phase?' (phase : '+E(p.phase)+')':'')+'.');
      else if(ok(p.derniere)) ph.push('Votre projet en cours, '+pl1+', n’a pas reçu d’heure de votre part depuis le '+E(dl(p.derniere))+'.');
      else ph.push('Votre projet en cours, '+pl1+', n’a encore reçu aucune heure de votre part.'); }
    else { const act=P.filter(p=>+p.h30>0).sort((a,c)=>(+c.h30)-(+a.h30)), top=act[0];
      let s='Vous suivez '+lien(aGo('nx-mesprojets'),b(E(P.length+' projets')))+' en cours';
      if(act.length===1) s+=' ; seul '+projLien(top)+' a reçu de vos heures ces trente derniers jours ('+b(E(H(top.h30)+'\u00A0h'))+')';
      else if(act.length>1) s+=' ; vous avez travaillé sur '+b(E(String(act.length)))+' d’entre eux ces trente derniers jours, surtout '+projLien(top)+' ('+b(E(H(top.h30)+'\u00A0h'))+')';
      else s+=' ; aucun n’a reçu d’heure de votre part ces trente derniers jours';
      ph.push(s+'.'); }
    if(toutAJour) ph.push((pensez?'Pour le reste, '+b('tout est à jour')+'.':b('Tout est à jour.'))+' '+E(D.bonjour==='Bonsoir'?'Bonne soirée.':D.bonjour==='Bon après-midi'?'Bon après-midi.':'Bonne journée.'));

    /* second paragraphe : ce qui concerne le bureau ou le profil */
    const PHR={
      sv:g=>/échec/i.test(g.t||'')?'La sauvegarde de la base est '+b('en échec')+' ('+E(lc((g.items[0]||{}).t||''))+').':'La base est à sauvegarder ('+E(lc((g.items[0]||{}).t||''))+').',
      vr:g=>g.items.length===1?b('Un document')+' vous a été renvoyé par l’administrateur.':b(E(g.items.length+' documents'))+' vous ont été renvoyés par l’administrateur.',
      fe:g=>{ const v=totalCHF(g), n=g.items.length; return (n===1?b('Une facture')+' échue est à relancer':b(E(n+' factures'))+' échues sont à relancer')+(v?', pour '+b(E(chf(v)+'\u00A0CHF')):'')+'.'; },
      va:g=>g.items.length===1?b('Un contrat ou une facture')+' attend votre validation.':b(E(g.items.length+' contrats ou factures'))+' attendent votre validation.',
      re:g=>{ const it=g.items, pr=it.slice(0,2).map(x=>{ const num=String(x.t||'').split(' · ')[0]; return x.ref?lien(' data-ref="'+E(x.ref)+'"',b(E(num)),x.t):b(E(num)); });
        return it.length===1?'Le projet '+pr[0]+sgSelonCout(' est en alerte de rentabilité.',' dépasse les heures de son contrat.'):b(E(it.length+' projets'))+sgSelonCout(' sont en alerte de rentabilité, dont ',' dépassent les heures de leur contrat, dont ')+liste(pr)+'.'; },
      cs:g=>g.items.length===1?b('Un contrat')+' envoyé n’est toujours pas signé après trente jours.':b(E(g.items.length+' contrats'))+' envoyés ne sont toujours pas signés après trente jours.',
      tr:()=>trAutres.length===1?'Dans l’équipe, '+b('une tâche')+' est en retard.':'Dans l’équipe, '+b(E(trAutres.length+' tâches'))+' sont en retard.',
      ap:g=>g.items.length===1?b('Une commission d’apport')+' est à verser.':b(E(g.items.length+' commissions d’apport'))+' sont à verser.',
      rg:()=>'Des registres en double restent à réunir.',
      vp:g=>g.items.length===1?b('Un document')+' attend la validation de l’administrateur.':b(E(g.items.length+' documents'))+' attendent la validation de l’administrateur.'
    };
    const phrGrp=p=>{ const f=PHR[p.k]; return f?f(p.grp):E(p.titre)+' : '+b(E(String((p.grp.items||[]).length)))+'.'; };
    let bur='';
    if(groupes.length){ const vus=groupes.slice(0,3), reste=groupes.length-vus.length;
      bur='<div class="k10-bur"><div class="k10-sur"><span>'+E(D.admin?'Côté bureau':'À suivre aussi')+'</span></div><p class="k10-burp">'+vus.map(phrGrp).join(' ')
        +(reste?' Et '+(reste===1?b('un autre point')+' est':b(E(reste+' autres points'))+' sont')+' à traiter dans la liste ci-dessous.':'')+'</p></div>'; }

    /* repères (quatre chiffres discrets) */
    const jg=(h,pv)=>pv?'<span class="k10-rj"><i style="width:'+Math.max(0,Math.min(100,O.pct(+h||0,+pv)))+'%"></i></span>':'';
    const hv=(h,pv)=>E(H(h))+'<small>'+(+pv?'/ '+E(H(pv))+'\u00A0h':'h')+'</small>';
    const rep='<div class="k10-rep">'
      +'<a class="k10-r" data-go="h-saisie" title="Mon temps cette semaine — ouvrir ma feuille d’heures"><span class="k10-rl">'+E('Semaine'+(D.semaineNo?' '+D.semaineNo:''))+'</span><span class="k10-rv">'+hv(sem.h,sem.prevu)+'</span>'+jg(sem.h,sem.prevu)+'</a>'
      +'<a class="k10-r" data-go="h-rapport" title="Mon temps ce mois — rapport des heures"><span class="k10-rl">'+E(mois.lib||D.moisLib||'Ce mois')+'</span><span class="k10-rv">'+hv(mois.h,mois.prevu)+'</span>'+jg(mois.h,mois.prevu)+'</a>'
      +'<a class="k10-r" data-go="nx-mesprojets" title="Mes projets en cours"><span class="k10-rl">Mes projets</span><span class="k10-rv">'+E(String(P.length))+'<small>en cours</small></span></a>'
      +'<a class="k10-r" data-go="taches-encours" title="Mes tâches à exécuter"><span class="k10-rl">Mes tâches</span><span class="k10-rv">'+E(String(T.length))+'<small>à exécuter</small></span>'
        +(tRet.length?'<span class="k10-rs k10-rg">dont '+E(tRet.length+' en retard')+'</span>':'')+'</a></div>';

    const tete='<header class="k10-tete'+(moi.ini?'':' k10-sansini')+'">'+(moi.ini?'<div class="k10-ini">'+E(moi.ini)+'</div>':'')+'<div class="k10-txt">'
      +'<div class="k10-sur"><span>Le point du jour</span><span>'+E([D.dateLib,D.semaineNo?'semaine '+D.semaineNo:''].filter(Boolean).join(' · '))+'</span></div>'
      +'<p class="k10-lead">'+ph.join(' ')+'</p>'+bur+'</div>'+rep+'</header>';

    const actions='<div class="k10-act">'+(aSlot('actions')?'<div data-slot="actions"></div>':'')+'</div>';

    /* ── liste de contrôle ── */
    const cible=o=>o.ref?' data-ref="'+E(o.ref)+'"':o.fn?' data-fn="'+E(o.fn)+'"':o.go?aGo(o.go,o.arg):'';
    const etLib={r:'En retard',o:'Prioritaire',n:'À faire',ok:'Fait'};   /* « À rattraper » seulement pour les heures (libO) */
    const MAXD=3;
    const point=(p,i,premier,ferme)=>{ const fait=p.etat==='ok', bt=fait?p.btOk:p.bt;
      const det=(p.det||[]).filter(x=>x&&x.t), cach=ferme?det.length:(det.length>MAXD+1?det.length-MAXD:0);
      const libP=ferme?'Afficher le détail ('+det.length+')':'… et '+cach+' autres';
      const dlH=det.length&&!fait?'<div class="k10-dl'+(ferme?' k10-ferme':'')+'" data-k10="'+E(p.k)+'">'+det.map((x,j)=>'<div class="k10-li'+(cach&&(ferme||j>=MAXD)?' k10-x':'')+'"'+(cible(x)||(p.bt&&p.bt.go?aGo(p.bt.go):''))+'>'
          +'<span class="k10-lt"><b>'+E(x.t)+'</b>'+(x.s?' <span>· '+E(x.s)+'</span>':'')+'</span><span class="k10-lq'+(x.qc?' '+x.qc:'')+'">'+E(x.q||'')+'</span></div>').join('')
        +(cach?'<div class="k10-plus"><button type="button" data-k10-plus data-lib="'+E(libP)+'">'+E(libP)+'</button>'+(p.bt&&p.bt.go?'<span class="k10-lk"'+aGo(p.bt.go)+'>Tout voir</span>':'')+'</div>':'')+'</div>':'';
      const chips=p.chips&&p.chips.length&&!fait?'<div class="k10-js">'+p.chips.map(d=>'<span'+aGo('h-saisie','jour:'+d)+' title="Ouvrir ma feuille d’heures au '+E(O.dfr(d))+'">'+E(O.jourCourt(d))+'</span>').join('')+'</div>':'';
      return '<div class="k10-pt k10-s'+p.etat+'"><span class="k10-no">'+(i+1)+'</span><span class="k10-cs">'+(fait?sv('check'):'')+'</span>'
        +'<div class="k10-c"><div class="k10-h"><b>'+E(p.titre)+'</b>'+(p.n&&p.u?'<span class="k10-n">'+E(pl(p.n,p.u[0],p.u[1]))+'</span>':'')+'<span class="k10-et">'+E(p.etat==='o'&&p.libO?p.libO:etLib[p.etat]||'À faire')+'</span></div>'
        +(p.s?'<div class="k10-s">'+E(String(p.s).charAt(0).toUpperCase()+String(p.s).slice(1))+'</div>':'')+chips+dlH+'</div>'
        +'<div class="k10-ac">'+(bt?'<button type="button" class="k10-bt'+(fait?' k10-qq':premier?' k10-pri':'')+'"'+cible(bt)+'>'+(fait?'':sv(bt.ico||'next'))+E(bt.lib)+'</button>':'')+'</div></div>'; };
    const prog='<span class="k10-prog" title="'+E(aFaire.length+' à faire · '+faits.length+' fait'+(faits.length>1?'s':''))+'">'+ordre.map(p=>'<i class="k10-s'+p.etat+'"></i>').join('')+'</span>';
    const okBloc=toutAJour?'<div class="k10-ok"><i>'+sv('check')+'</i><div><b>Tout est à jour</b><span>'
        +E(aFaire.length?(aFaire.length===1&&aFaire[0].k==='aj'?'Il ne reste qu’à saisir vos heures du jour.':'Il reste '+pl(aFaire.length,'point')+' à traiter ci-dessous.'):'Rien à faire pour le moment : heures complètes, aucune tâche en retard, rien d’autre en attente.')+'</span></div></div>':'';
    const controle='<section class="k10-sec" data-sec="controle"><h3>Liste de contrôle<em>'+E(aFaire.length?(aFaire.length+' à faire'+(faits.length?' · '+faits.length+' fait'+(faits.length>1?'s':''):'')):'rien à faire')+'</em><span class="k10-dr">'+prog+'</span></h3>'
      +okBloc+ordre.map((p,i)=>point(p,i,i===0&&p.etat!=='ok',i>=3&&p.etat!=='ok')).join('')+'</section>';

    /* ── mes projets ── */
    const MAXP=8;
    const projets='<section class="k10-sec" data-sec="projets"><h3>Mes projets en cours<em>'+E(P.length?pl(P.length,'projet')+' · les plus actifs d’abord':'')+'</em><span class="k10-dr"><span class="k10-lk" data-go="nx-mesprojets">Mes projets</span></span></h3>'
      +(P.length?'<div class="k10-cap"><span>N°</span><span>Projet</span><span>Ma dernière saisie</span><span>Mes h., 30 j</span></div>'
        +P.slice(0,MAXP).map(p=>'<div class="k10-pr"'+(p.id!=null&&p.id!==''?aGo('nx-pdom',String(p.id)):aGo('nx-mesprojets'))+' title="Ouvrir la page du projet"><span class="k10-pnu">'+E(p.num||'—')+'</span>'
          +'<span class="k10-pti"><b>'+E(p.titre||'(sans titre)')+'</b>'+([p.mo,p.phase].filter(Boolean).length?'<span>'+E([p.mo,p.phase].filter(Boolean).join(' · '))+'</span>':'')+'</span>'
          +'<span class="k10-pde">'+E(ok(p.derniere)?O.rel(dt(p.derniere)):'aucune saisie')+'</span>'
          +'<span class="k10-phh'+(+p.h30>0?'':' k10-pm')+'">'+E(+p.h30>0?H(p.h30)+'\u00A0h':'—')+'</span></div>').join('')
        +(P.length>MAXP?'<div class="k10-pplus"><span class="k10-lk" data-go="nx-mesprojets">… et '+E(String(P.length-MAXP))+' autres projets</span></div>':'')
      :'<div class="k10-vide">Aucun projet en cours ne vous est attribué.</div>')+'</section>';

    /* ── équipe et favoris (selon le profil) ── */
    const droite=[];
    if(D.equipe){ const EQ=(D.equipeSemaine||[]).filter(Boolean), tot=EQ.reduce((s,x)=>s+(+x.h||0),0), ref=Math.max(+sem.prevu||0,...EQ.map(x=>+x.h||0),1), MAXE=8;
      droite.push('<section class="k10-sec" data-sec="equipe"><h3>'+E(D.admin?'Équipe cette semaine':'Sur mes projets cette semaine')+'<em>'+(tot?E(H(tot)+'\u00A0h · '+pl(EQ.length,'personne')):'')+'</em><span class="k10-dr"><span class="k10-lk" data-go="mg-heures">Temps de l’équipe</span></span></h3>'
        +(EQ.length?EQ.slice(0,MAXE).map(x=>'<div class="k10-pe" data-ref="s:'+E(x.id)+'"><span class="k10-pin">'+E(x.ini||'')+'</span><b>'+E(x.nom||'')+'</b><span class="k10-pbr"><i style="width:'+Math.min(100,Math.round((+x.h||0)/ref*100))+'%"></i></span><span class="k10-phh">'+E(H(x.h)+'\u00A0h')+'</span></div>').join('')
          +(EQ.length>MAXE?'<div class="k10-pplus"><span class="k10-lk" data-go="mg-heures">… et '+E(String(EQ.length-MAXE))+' autres</span></div>':'')
          :'<div class="k10-vide">'+E(D.admin?'Aucune heure saisie par l’équipe cette semaine.':'Aucune heure saisie sur vos projets cette semaine.')+'</div>')+'</section>'); }
    if(aSlot('favoris')){ const FV=(D.favoris||[]).filter(f=>f&&f.ref);
      droite.push('<section class="k10-sec" data-sec="favoris"><h3>Mes favoris<em>'+(FV.length?E(String(FV.length)):'')+'</em></h3>'
        +(FV.length?FV.slice(0,10).map(f=>'<div class="k10-fv" data-ref="'+E(f.ref)+'" title="'+E([f.t,f.s].filter(Boolean).join(' · '))+'">'+sv(f.ico||'pin')+'<b>'+E(f.t||'')+'</b>'+(f.s?'<span>'+E(f.s)+'</span>':'')+'</div>').join('')
          :'<div class="k10-vide">Épinglez un projet, un contact ou un membre depuis sa fiche pour le retrouver ici.</div>')+'</section>'); }
    const corps='<div class="k10-duo'+(droite.length?' deux':'')+'"><div class="k10-col">'+projets+'</div>'+(droite.length?'<div class="k10-col">'+droite.join('')+'</div>':'')+'</div>';

    /* ── suivi du bureau (administrateur) et carte ── */
    const burx=['factures','semaines12'].filter(aSlot);
    const bas=(burx.length?'<div class="k10-burx">'+burx.map(n=>'<div data-slot="'+n+'"></div>').join('')+'</div>':'')
      +(aSlot('carte')?'<div class="k10-carte"><div data-slot="carte"></div></div>':'');

    return tete+actions+controle+corps+bas;
  },
  apres(box,D,O){
    /* repli : sans la rangée d'actions de l'app, une barre minimale */
    const S=n=>{ try{ return (O&&O.svg&&O.svg(n))||''; }catch(_){ return ''; } };
    const ac=box.querySelector('.k10-act');
    if(ac&&!ac.querySelector('button')) ac.innerHTML='<div class="acts"><button class="nx-btn pri" data-fn="temps">'+S('timer')+'Saisir mon temps</button><button class="nx-btn" data-fn="chrono">'+S('clock')+'Démarrer le minuteur</button>'
      +'<button class="nx-btn" data-go="h-saisie">'+S('cal')+'Ma feuille d’heures</button><button class="nx-btn" data-go="frais">'+S('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+S('search')+'Rechercher</button></div>';
    box.querySelectorAll('.k10-burx,.k10-carte').forEach(w=>{ if(!w.querySelector('*')) w.remove(); });
    /* listes dépliées : gardées pendant la séance */
    const K='sgckp_v10_ouv'; let ouv=[]; try{ ouv=JSON.parse(sessionStorage.getItem(K)||'[]')||[]; }catch(_){ ouv=[]; }
    const maj=(dl,on)=>{ dl.classList.toggle('ouvert',on); const bt=dl.querySelector('[data-k10-plus]'); if(bt) bt.textContent=on?'Réduire la liste':bt.dataset.lib; };
    box.querySelectorAll('.k10-dl[data-k10]').forEach(dl=>{ if(ouv.indexOf(dl.dataset.k10)>=0) maj(dl,true); });
    box.addEventListener('click',e=>{ const bt=e.target.closest('[data-k10-plus]'); if(!bt) return; e.preventDefault(); e.stopPropagation();
      const dl=bt.closest('.k10-dl'); if(!dl) return; const on=!dl.classList.contains('ouvert'); maj(dl,on);
      const k=dl.dataset.k10; ouv=ouv.filter(x=>x!==k); if(on) ouv.push(k); try{ sessionStorage.setItem(K,JSON.stringify(ouv)); }catch(_){} });
  }
};

