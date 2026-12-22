/* ═══ 28. Heures ▸ fenêtre « Nouvelle saisie » / « Modifier la saisie », en colonnes (22.12.2026) ═══════════════════════════════════════════
   Demande de Paulo : « proposition d'amélioration de la fenêtre heures », cinq propositions en maquette, puis « valider par colonne » : la
   proposition 4 « Colonnes » (maquettes : subgestion3/_backup_20261222_maquette_saisie/). Remplace la présentation en quatre étapes du 24.10.2026.
   C'est toujours la fenêtre du moteur (hsEdit) : ses listes, champs et boutons restent dans la fenêtre, masqués (.sgsc-x), et chaque choix fait
   ici clique la ligne ou remplit le champ correspondant. Rien n'est donc récrit : projets proposés, activités attribuées, champs obligatoires,
   chevauchements, période bloquée, phase terminée, facturable, état « Corrigé », envoi et conflits = le moteur. DeltaSub.html seul garde la
   fenêtre d'origine.
   · Bandeau : jour ‹ ›, de – à (8:45, 845, 8h45, 8.75 ; ↑ ↓ = 15 minutes), durée (modifiable), durées usuelles, chevauchement signalé.
   · Colonnes : Projet (recherche ; derniers projets de la personne en tête), Activité (groupes en intertitres s'il y en a plusieurs), Phase
     (phases partielles sous leur phase, heures saisies / prévues — sauf si le profil ne reçoit que ses propres heures), Commentaire (derniers
     commentaires de la personne sur ce projet), Ouvrage seulement si le projet en a.
   · Un projet choisi reprend la dernière activité et la dernière phase de la personne sur ce projet, si elles sont encore permises.
   · Nouvelle saisie sans heure donnée (« Nouvelle saisie », Journal) : commence à la fin de la dernière saisie du jour, une heure.
   · Le pied dit ce qui manque. « Facturable » n'est pas montré (Paulo, 24.10.2026). ═══ */
const SGSC_DU=[15,30,45,60,90,120,180,240];
const SGSC_I={g:'<svg viewBox="0 0 16 16"><path d="M10 3 5 8l5 5"/></svg>',d:'<svg viewBox="0 0 16 16"><path d="m6 3 5 5-5 5"/></svg>',x:'<svg viewBox="0 0 16 16"><path d="m3.5 3.5 9 9m0-9-9 9"/></svg>',q:'<svg viewBox="0 0 16 16"><circle cx="7" cy="7" r="4.5"/><path d="m10.5 10.5 3.5 3.5"/></svg>'};
const sgscT=x=>sgfhTxt(x), sgscS=x=>sgscT(x).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase(), sgscH=m=>m==null?'':hm(Math.floor(m/60),m%60);
/* heure écrite librement → minutes, ou null : 8 · 8:45 · 8h45 · 845 · 8.75 (décimale) · 8.15 (minutes) */
function sgscHeure(s){ s=String(s||'').trim().toLowerCase(); let m, v=null;
  if((m=s.match(/^(\d{1,2})\s*[h:]\s*(\d{0,2})$/))) v=[+m[1],+m[2]||0];
  else if((m=s.match(/^(\d{1,2})[.,](\d{1,2})$/))) v=[+m[1],/^(5|25|50|75)$/.test(m[2])?Math.round(+('0.'+m[2])*60):+m[2]];
  else if((m=s.match(/^(\d{1,2})$/))) v=[+m[1],0]; else if((m=s.match(/^(\d{1,2})(\d{2})$/))) v=[+m[1],+m[2]];
  return v&&v[1]<60&&v[0]*60+v[1]<=1440?v[0]*60+v[1]:null; }
/* durée écrite librement → minutes, ou null : 2.25 · 2,25 · 2h15 · 2:15 */
function sgscDuree(s){ s=String(s||'').trim().toLowerCase(); let m; if((m=s.match(/^(\d{1,2})\s*[h:]\s*(\d{1,2})$/))) return +m[1]*60+ +m[2]; m=s.match(/^(\d{1,2}(?:[.,]\d+)?|[.,]\d+)\s*h?$/); return m?Math.round(+m[1].replace(',','.')*60):null; }

function sgscHabiller(dlg,r,pre){ const bd=dlg.querySelector('.bd'), body=bd&&bd.firstElementChild; if(!body||body.children.length<6||body.querySelector('.sgsc')) return;
  const [rowK,top,,form,,bottom]=body.children, radios=[...rowK.querySelectorAll('input[type=radio]')], work=radios[0], hol=radios[1];
  const g3=top.firstElementChild, b3=bottom.children[0], c3=bottom.children[1]; if(!work||!hol||!g3||!b3||!c3||!form.classList.contains('form')) return;
  const [Lproj,Lag,Lact]=[...g3.children], [Lsub,Lph,Lsp]=[...b3.children], [cSub,cPh]=[...c3.children], fc=[...form.children];
  const ctl=t=>{ const i=fc.findIndex(x=>x.tagName==='LABEL'&&x.textContent.trim()===t); return i>=0?fc[i+1]:null; };
  const jour=ctl('Jour'), heure=ctl('Heure'), desc=ctl('Commentaire'), statut=ctl('Statut'), dIn=jour&&jour.querySelector('input[type=date]'), [t1,t2]=heure?[...heure.querySelectorAll('input')]:[];
  if(!dIn||!t1||!t2||!desc||!statut) return;
  const sid=r?r.STAFF_ID:HS.staff, st=DS.get('staff',sid), ro=!!work.disabled, neuf=!r, E=x=>esc(String(x==null?'':x));
  /* ── lecture de l'état du moteur ── */
  const lig=b=>[...b.querySelectorAll('tbody tr')], cle=b=>{ const t=b.querySelector('tbody tr.on'); return t?t.dataset.k:null; }, de=(L,k)=>k==null?null:L.find(x=>String(x.ID)===String(k))||null;
  const pris=(b,k)=>{ if(ro||cle(b)===String(k)) return; const t=lig(b).find(x=>x.dataset.k===String(k)); if(t) t.click(); };
  const projets=()=>lig(Lproj).map(t=>P0.get(t.dataset.k)).filter(Boolean), P0=new Map(DS.all('project').map(p=>[String(p.ID),p]));
  const pj=()=>P0.get(cle(Lproj))||null, ordre=(a,b)=>cmp(a.SORTORDER,b.SORTORDER), num=(a,b)=>cmp(a.NUMBER,b.NUMBER);
  const acts=()=>{ const p=pj(), R=[], cur=cle(Lact); if(!p) return R; DS.by('projectactivitygroup','PROJECT_ID',p.ID).sort(ordre).forEach(g=>{ const A=DS.by('projectactivity','PROJECTACTIVITYGROUP_ID',g.ID).sort(ordre), al=A.filter(a=>DS.get('projectactivity_staff',a.ID+'-'+sid));
    (al.length?al.concat(A.filter(a=>String(a.ID)===cur&&!al.includes(a))):A).forEach(a=>R.push({g,a})); }); return R; };   /* activités attribuées : règle du moteur */
  const phs=()=>{ const p=pj(), R=[]; if(p) DS.by('projectphase','PROJECT_ID',p.ID).sort(num).forEach(f=>{ const S=DS.by('projectsubphase','PROJECTPHASE_ID',f.ID).sort(num); if(S.length) S.forEach(s=>R.push({f,s})); else R.push({f,s:null}); }); return R; };
  const ous=()=>{ const p=pj(); return p?DS.by('subproject','PROJECT_ID',p.ID).sort(ordre):[]; };
  const hist=DS.by('timelog','STAFF_ID',sid).filter(x=>!x.ISHOLIDAY&&(!r||x.ID!==r.ID)).sort((a,b)=>tlKey(b)-tlKey(a)||tlT1(b)-tlT1(a));
  const M={get a(){ return t1.value?+t1.value.slice(0,2)*60+ +t1.value.slice(3,5):null; },get b(){ return !t2.value?null:t2.value==='23:59'?1440:+t2.value.slice(0,2)*60+ +t2.value.slice(3,5); },get vac(){ return hol.checked; },get d(){ return new Date((dIn.value||diso(new Date()))+'T00:00'); }};
  const pose=(a,b)=>{ if(ro) return; t1.value=sgscH(Math.min(a,1439)); t2.value=b>=1440?'23:59':sgscH(b); t1.dispatchEvent(new Event('input')); };
  const autres=d=>{ const k=tlKey({TIMEYEAR:d.getFullYear(),TIMEMONTH:d.getMonth(),TIMEDAY:d.getDate()}); return DS.by('timelog','STAFF_ID',sid).filter(x=>tlKey(x)===k&&(!r||x.ID!==r.ID)); };
  const heurt=()=>M.a==null||M.b==null?null:autres(M.d).find(x=>tlT1(x)<M.b&&M.a<tlT2(x));
  const err=()=>{ if(ro) return ''; if(M.a==null||M.b==null) return 'Heure à indiquer'; if(M.b<=M.a) return 'La fin doit être après le début'; if(hsFrozen(M.d,sid)) return 'Saisie bloquée pour cette période'; const x=heurt(); return x?`Déjà saisi de ${sgscH(tlT1(x))} à ${sgscH(tlT2(x))}`:''; };
  const oblig=()=>{ const p=pj()||{}, v=M.vac; return {p:!v,act:!v,ph:!v&&!!p.ISTIMEPHASEMANDATORY,ou:!v&&!!p.ISTIMESUBPROJECTMANDATORY,com:!v&&!!p.ISTIMEDESCMANDATORY}; };
  const manque=()=>{ if(ro||M.vac) return []; if(!pj()) return ['p']; const o=oblig(), R=[]; if(!cle(Lact)) R.push('act'); if(o.ph&&(!cle(Lph)||(!cle(Lsp)&&lig(Lsp).length))) R.push('ph'); if(o.ou&&!cle(Lsub)) R.push('ou'); if(o.com&&!desc.value.trim()) R.push('com'); return R; };
  const NOM={p:'le projet',act:'l’activité',ph:'la phase',ou:'l’ouvrage',com:'le commentaire'};
  /* ── choix : une ligne d'ici = la ligne du moteur ── */
  const choix={
    p(k){ if(cle(Lproj)===k) return; pris(Lproj,k); const x=hist.find(y=>String(y.PROJECT_ID)===k); if(!x) return;   /* dernière activité et dernière phase de la personne sur ce projet */
      const a=acts().find(y=>String(y.a.ID)===String(x.ACTIVITY_ID)); if(a) choix.act(a.a.ID); const f=phs().find(y=>String(y.f.ID)===String(x.PHASE_ID)&&String(y.s?y.s.ID:'')===String(x.SUBPHASE_ID||'')); if(f&&!(f.s&&f.s.ISTERMINATED)) choix.ph(f.f.ID+':'+(f.s?f.s.ID:'')); },
    act(k){ const a=acts().find(y=>String(y.a.ID)===String(k)); if(a){ pris(Lag,a.g.ID); pris(Lact,a.a.ID); } },
    ph(k){ const [f,s]=String(k).split(':'); if(cle(Lph)===f&&(cle(Lsp)||'')===s){ if(!oblig().ph) cPh.click(); return; } pris(Lph,f); if(s) pris(Lsp,s); },
    ou(k){ if(cle(Lsub)===String(k)){ if(!oblig().ou) cSub.click(); } else pris(Lsub,k); } };
  /* ── lignes des colonnes ── */
  const ligne=(k,v,t,o={})=>`<button type="button" class="sgsc-o${o.on?' on':''}${o.dis?' dis':''}" data-c="${k}" data-v="${E(v)}"${o.dis?' aria-disabled="true" title="Phase terminée"':''}${o.on?' aria-current="true"':''}>${o.b?`<b>${E(o.b)}</b>`:''}<span>${E(t)}</span>${o.dis?'<small>terminée</small>':''}${o.x||''}</button>`, inter=t=>`<div class="sgsc-h">${E(t)}</div>`;
  const nomPh=o=>sgscT(typeof sgPhNom==='function'?sgPhNom(o):nm(o)), partiel=typeof sgHeuresPartielles==='function'&&sgHeuresPartielles();
  const jauge=(o,ch)=>{ if(partiel) return ''; const b=+o.TIMEBUDGET||0, s=DS.by('timelog',ch,o.ID).reduce((t,x)=>t+(+x.TIMEPERIOD||0),0); return b||s?`<span class="hb" title="Heures saisies${b?' / prévues':''} sur cette phase">${Math.round(s)}${b?' / '+Math.round(b):''} h${b?`<i style="--w:${Math.min(100,s/b*100)}%${s>b?';--c:var(--s-rouge)':''}"></i>`:''}</span>`:''; };
  let Q='';
  const COL={
    p(){ const L=projets(), cur=cle(Lproj), q=sgscS(Q), l=p=>ligne('p',p.ID,sgscT(p.TITLE),{b:p.NUMBER,on:String(p.ID)===cur});
      if(q) return L.filter(p=>q.split(' ').every(m=>sgscS(p.NUMBER+' '+p.TITLE).includes(m))).map(l).join('')||'<div class="sgsc-h">Aucun projet</div>';
      const S=new Set(L.map(p=>String(p.ID))), rec=[]; for(const x of hist){ const k=String(x.PROJECT_ID); if(S.has(k)&&!rec.includes(k)){ rec.push(k); if(rec.length>=5) break; } }
      return (rec.length&&L.length>8?inter('Derniers projets')+rec.map(k=>l(P0.get(k))).join('')+inter('Tous mes projets'):'')+(L.map(l).join('')||'<div class="sgsc-h">Aucun projet</div>'); },
    act(){ const A=acts(), n=new Set(A.map(x=>x.g.ID)).size, cur=cle(Lact); let g=null; return A.map(x=>{ const t=n>1&&x.g.ID!==g?inter(sgscT(nm(x.g))):''; g=x.g.ID; return t+ligne('act',x.a.ID,sgscT(nm(x.a)),{on:String(x.a.ID)===cur}); }).join('')||(pj()?'<div class="sgsc-h">Aucune activité</div>':''); },
    ph(){ const cf=cle(Lph), cs=cle(Lsp); let f=null; return phs().map(x=>{ const t=x.s&&x.f.ID!==f?inter(nomPh(x.f)):''; f=x.f.ID; const o=x.s||x.f, on=String(x.f.ID)===cf&&(x.s?String(x.s.ID)===cs:true), dis=!!(x.s&&x.s.ISTERMINATED);
      return t+ligne('ph',x.f.ID+':'+(x.s?x.s.ID:''),nomPh(o),{on,dis,x:dis?'':jauge(o,x.s?'SUBPHASE_ID':'PHASE_ID')}); }).join('')||(pj()?'<div class="sgsc-h">Aucune phase</div>':''); },
    ou(){ const cur=cle(Lsub); return ous().map(o=>`<button type="button" class="${String(o.ID)===cur?'on':''}" data-c="ou" data-v="${E(o.ID)}">${E(sgscT([o.CODE,o.DESCRIPTION].filter(Boolean).join(' ')))}</button>`).join(''); },
    com(){ const p=pj(), V=new Set(), R=[]; if(!p||ro||M.vac) return ''; for(const x of hist){ const c=sgscT(x.DESCRIPTION), k=sgscS(c); if(String(x.PROJECT_ID)!==String(p.ID)||!c||c.length>70||V.has(k)) continue; V.add(k); R.push(c); if(R.length>=4) break; } return R.length?`<div class="sgsc-h">Derniers commentaires</div>${R.map(c=>`<button type="button" data-c="com" data-v="${E(c)}">${E(c)}</button>`).join('')}`:''; } };
  /* ── fenêtre ── */
  dlg.classList.add('sgsc-dlg'); dlg.setAttribute('role','dialog'); dlg.setAttribute('aria-label',ro?'Saisie en lecture seule':neuf?'Nouvelle saisie':'Modifier la saisie');
  const etatT=neuf?'':sgscT(statut.textContent), dis=ro?' disabled':'';
  const nb=h('div',{class:'sgsc'+(ro?' ro':''),html:`<header class="sgsc-te"><div class="l1"><span>${ro?'Saisie verrouillée, lecture seule':neuf?'Nouvelle saisie':'Modifier la saisie'} · <b>${E(st?staffName(st):'')}</b>${etatT?` · <em class="${/^refus/i.test(etatT)?'rf':''}">${E(etatT)}</em>`:''}</span>
      <div class="sgsc-ty"><button type="button" data-f="vac0"${dis}>Temps de travail</button><button type="button" data-f="vac1"${dis}>Vacances</button></div><button type="button" class="x" data-f="x" title="Fermer (Échap)" aria-label="Fermer">${SGSC_I.x}</button></div>
    <div class="l2"><div class="jr"><button type="button" data-f="j-" title="Jour précédent" aria-label="Jour précédent"${dis}>${SGSC_I.g}</button><label class="d" title="Choisir une date"><span data-jour></span><input type="date" data-i="d" tabindex="-1" aria-label="Date"${dis}></label><button type="button" data-f="j+" title="Jour suivant" aria-label="Jour suivant"${dis}>${SGSC_I.d}</button></div>
      <div class="hh"><input data-i="a" aria-label="De" autocomplete="off"${dis}><span>–</span><input data-i="b" aria-label="À" autocomplete="off"${dis}></div><div class="du"><input data-i="du" aria-label="Durée en heures" title="Durée : 1.5 ou 1h30" autocomplete="off"${dis}><small>h</small></div></div>
    <div class="l3"><span>Durée</span>${SGSC_DU.map(x=>`<button type="button" data-f="du" data-v="${x}"${dis}>${x/60}</button>`).join('')}<em data-err></em></div></header>
    <div class="sgsc-cc"><section data-col="p"><h4>Projet<small></small></h4><div class="q">${SGSC_I.q}<input data-i="q" placeholder="Numéro ou nom" aria-label="Rechercher un projet" autocomplete="off"${dis}></div><div class="l"></div></section>
      <section data-col="act"><h4>Activité<small></small></h4><div class="l"></div></section><section data-col="ph"><h4>Phase${partiel?'':' <i>saisies / prévues</i>'}<small></small></h4><div class="l"></div></section>
      <section data-col="com"><h4>Commentaire<small></small></h4><div class="dt"><textarea data-i="com" rows="4"${ro?' readonly':''}></textarea><div class="ou"><h5>Ouvrage<small></small></h5><div class="ch"></div></div><div class="dc"></div></div></section></div>`});
  const cache=h('div',{class:'sgsc-x','aria-hidden':'true'}); cache.append(...body.childNodes); body.append(nb,cache); body.style.minWidth='0'; cache.querySelectorAll('input,button,a,select').forEach(x=>x.tabIndex=-1);
  const $n=s=>nb.querySelector(s), I=k=>$n(`[data-i="${k}"]`), ft=dlg.querySelector('.ft'), bt=t=>[...ft.querySelectorAll('.btn')].find(b=>b.textContent.trim()===t);
  ['OK & continuer','OK & jour suivant'].forEach(t=>{ const b=bt(t); if(b) b.remove(); });   /* retirés le 24.10.2026 à la demande de Paulo */
  const sup=bt('Supprimer'), ok=bt('OK'), pied=h('div',{class:'sgsc-m','aria-live':'polite'}); if(sup) sup.classList.add('sgsc-sup'); if(ok) ok.textContent='Enregistrer'; ft.insertBefore(pied,sup?sup.nextSibling:ft.firstChild);
  { const x=(r||(pre&&pre.copy)||{}).DESCRIPTION; if(/\n/.test(x||'')) desc.value=x.replace(/\s*\n\s*/g,' ').trim(); }   /* un champ d'une ligne collait les mots de part et d'autre d'un retour */
  I('com').value=desc.value;
  /* ── mises à jour : chaque partie séparément, rien n'est remplacé sous le curseur ni entre l'appui et le relâchement d'un clic ── */
  const majTete=()=>{ const d=M.d, j=JOURS_L[d.getDay()], f=document.activeElement, du=M.a!=null&&M.b!=null&&M.b>M.a?M.b-M.a:null; $n('[data-jour]').textContent=j.charAt(0).toUpperCase()+j.slice(1)+' '+d.getDate()+' '+MOIS_L[d.getMonth()]+(d.getFullYear()!==new Date().getFullYear()?' '+d.getFullYear():''); I('d').value=dIn.value;
    [['a',sgscH(M.a)],['b',sgscH(M.b)],['du',du?(du/60).toFixed(2):'']].forEach(([k,v])=>{ const i=I(k); if(i!==f||i._sg) i.value=v; i._sg=0; }); nb.querySelectorAll('[data-f="du"]').forEach(b=>b.classList.toggle('on',+b.dataset.v===du)); $n('[data-f="vac0"]').classList.toggle('on',!M.vac); $n('[data-f="vac1"]').classList.toggle('on',M.vac); nb.classList.toggle('vac',M.vac); };
  const majEtat=()=>{ const e=err(), m=manque(), o=oblig(); $n('[data-err]').textContent=e; pied.innerHTML=ro?'':e?`<b>${E(e)}</b>`:m.length?`Il manque <b>${m.map(k=>NOM[k]).join(', ')}</b>`:'Prêt à enregistrer'; if(ok) ok.classList.toggle('sgsc-no',!!(e||m.length));
    ['p','act','ph'].forEach(k=>$n(`[data-col="${k}"]>h4>small`).textContent=m.includes(k)||(k==='act'&&m.includes('p'))?'à choisir':''); $n('[data-col="com"]>h4>small').textContent=m.includes('com')?'obligatoire':''; $n('.ou h5 small').textContent=m.includes('ou')?'à choisir':''; I('com').placeholder=o.com?'Ce qui a été fait (obligatoire pour ce projet)':'Ce qui a été fait'; };
  const voir=b=>{ const t=b.querySelector('.on'); if(t) b.scrollTop=Math.max(0,t.offsetTop-b.clientHeight/2+t.offsetHeight/2); else b.scrollTop=0; };
  const majCol=(k,centre)=>{ const b=$n(`[data-col="${k}"] .l`), y=b.scrollTop; b.innerHTML=COL[k](); if(centre) voir(b); else b.scrollTop=y; };
  const majSuite=()=>{ $n('.ou').hidden=!ous().length||M.vac; $n('.ou .ch').innerHTML=COL.ou(); $n('.dc').innerHTML=COL.com(); };
  const tout=centre=>{ majTete(); majCol('p',centre); majCol('act',true); majCol('ph',true); majSuite(); majEtat(); };
  const jourA=d=>{ dIn.value=diso(d); dIn.dispatchEvent(new Event('change')); if(neuf&&heurt()&&M.b>M.a){ const f=Math.max(...autres(d).map(tlT2)), n=M.b-M.a; if(f<1440) pose(f,Math.min(1440,f+n)); } majTete(); majEtat(); };   /* nouvelle saisie : heures gardées si elles sont libres ce jour-là, sinon à la suite */
  const heureA=(k,v)=>{ const n=Math.max(15,(M.b||0)-(M.a||0)); if(k==='a') pose(v,M.b!=null&&M.b>M.a?Math.min(1440,v+n):Math.min(1440,v+60)); else if(k==='b') pose(M.a==null?0:M.a,v); else pose(M.a==null?480:M.a,Math.min(1440,(M.a==null?480:M.a)+v)); };
  const lire=i=>{ const k=i.dataset.i, v=k==='du'?sgscDuree(i.value):sgscHeure(i.value); if(v==null||(k==='du'&&v<=0)){ toast(k==='du'?'Durée non reconnue : 1.5 ou 1h30.':'Heure non reconnue : 8:45, 845, 8h45 ou 8.75.',true); } else heureA(k,v); i._sg=1; majTete(); majEtat(); };
  const HI=['a','b','du'];
  nb.addEventListener('click',e=>{ const b=e.target.closest('button'); if(!b||!nb.contains(b)) return; const f=b.dataset.f, c=b.dataset.c;
    if(f==='x'){ const a=bt('Annuler')||bt('Fermer'); if(a) a.click(); return; } if(ro||b.disabled) return;
    if(f==='vac0'||f==='vac1'){ const x=f==='vac1'?hol:work; x.checked=true; x.dispatchEvent(new Event('change',{bubbles:true})); return tout(true); }
    if(f==='j-'||f==='j+'){ const d=M.d; d.setDate(d.getDate()+(f==='j+'?1:-1)); return jourA(d); } if(f==='du'){ heureA('du',+b.dataset.v); majTete(); return majEtat(); }
    if(!c||b.classList.contains('dis')) return; const v=b.dataset.v, clav=e.detail===0;
    if(c==='com'){ desc.value=v; I('com').value=v; I('com').focus(); return majEtat(); }
    choix[c](v); if(c==='p'){ if(Q){ Q=''; I('q').value=''; majCol('p',true); } else majCol('p'); majCol('act',true); majCol('ph',true); majSuite(); } else if(c==='ou') majSuite(); else majCol(c); majEtat();
    const n=manque(); if(clav||!n.length||n[0]!=='com'){ const s=nb.querySelector(`[data-c="${c}"].on`); if(s) s.focus({preventScroll:true}); } else I('com').focus({preventScroll:true}); });   /* tout est choisi sauf le commentaire : le curseur y va */
  nb.addEventListener('input',e=>{ const k=e.target.dataset.i; if(k==='com'){ desc.value=e.target.value.replace(/\s*\n\s*/g,' '); majEtat(); } else if(k==='q'){ Q=e.target.value; majCol('p',!Q); if(Q) $n('[data-col="p"] .l').scrollTop=0; } });
  nb.addEventListener('change',e=>{ const k=e.target.dataset.i; if(HI.includes(k)) lire(e.target); else if(k==='d'&&e.target.value) jourA(new Date(e.target.value+'T00:00')); });
  nb.addEventListener('focusin',e=>{ if(HI.includes(e.target.dataset.i)) e.target.select(); });
  nb.addEventListener('mousedown',e=>{ const d=e.target.closest('.d'); if(d&&!ro) try{ I('d').showPicker(); e.preventDefault(); }catch(_){} });
  dlg.addEventListener('keydown',e=>{ const t=e.target, k=t.dataset&&t.dataset.i, fl=e.key==='ArrowUp'?-1:e.key==='ArrowDown'?1:0;
    if(e.key==='Enter'&&(e.metaKey||e.ctrlKey||k==='com')){ e.preventDefault(); e.stopPropagation(); if(ok&&!e.repeat) ok.click(); return; }
    if(HI.includes(k)){ if(e.key==='Enter'){ e.preventDefault(); lire(t); t.select(); } else if(fl){ e.preventDefault(); if(k==='a'&&M.a!=null) heureA('a',Math.max(0,Math.min(1425,M.a-fl*15))); else if(k==='b'&&M.b!=null) heureA('b',Math.max((M.a||0)+15,Math.min(1440,M.b-fl*15))); else if(k==='du'&&M.b>M.a) heureA('du',Math.max(15,M.b-M.a-fl*15)); t._sg=1; majTete(); majEtat(); t.select(); } return; }
    if(k==='q'){ const L=[...nb.querySelectorAll('[data-col="p"] .sgsc-o')]; if(e.key==='Escape'&&Q){ e.preventDefault(); e.stopPropagation(); Q=''; t.value=''; majCol('p',true); } else if(e.key==='Enter'){ e.preventDefault(); if(Q&&L[0]) L[0].click(); } else if(fl>0&&L[0]){ e.preventDefault(); L[0].focus(); } return; }
    const o=t.closest&&t.closest('.sgsc-o'); if(!o) return; const l=o.closest('.l'), L=[...l.querySelectorAll('.sgsc-o:not(.dis)')], i=L.indexOf(o);
    if(fl){ e.preventDefault(); if(fl<0&&i===0&&o.dataset.c==='p') I('q').focus(); else (L[i+fl]||o).focus(); } else if(e.key==='ArrowLeft'||e.key==='ArrowRight'){ e.preventDefault(); const C=['p','act','ph'], n=C[C.indexOf(o.dataset.c)+(e.key==='ArrowRight'?1:-1)]; const z=n?nb.querySelector(`[data-col="${n}"] .sgsc-o.on`)||nb.querySelector(`[data-col="${n}"] .sgsc-o:not(.dis)`):e.key==='ArrowRight'?I('com'):null; if(z) z.focus(); } });
  /* bouton « Enregistrer » avec un champ manquant : le curseur va au premier ; le moteur garde le dernier mot et son message */
  if(ok) ok.addEventListener('click',()=>{ const m=manque(); if(!m.length||err()) return; const z=m[0]==='com'?I('com'):m[0]==='p'?I('q'):m[0]==='ou'?$n('.ou .ch button'):$n(`[data-col="${m[0]}"] .sgsc-o:not(.dis)`); if(z) setTimeout(()=>z.focus(),0); });
  tout(true); bd.scrollTop=0; const m=manque(), f0=ro?dlg.querySelector('.ft .btn'):m.includes('p')?I('q'):I('com'); if(f0){ f0.focus({preventScroll:true}); if(f0===I('com')) f0.select(); }
  setTimeout(()=>['p','act','ph'].forEach(k=>voir($n(`[data-col="${k}"] .l`))),0); }
{ const hsEdit0=hsEdit;
  hsEdit=function(r,pre){ const sid=HS.staff;
    if(!r&&sid&&!(pre&&(pre.copy||pre.h1!=null))){ const d=(pre&&pre.date)||new Date(), k=tlKey({TIMEYEAR:d.getFullYear(),TIMEMONTH:d.getMonth(),TIMEDAY:d.getDate()}), L=DS.by('timelog','STAFF_ID',sid).filter(x=>tlKey(x)===k), f=L.length?Math.max(...L.map(tlT2)):480, z=Math.min(1440,f+60);
      if(f<1440) pre={...pre,date:d,h1:Math.floor(f/60),m1:f%60,h2:Math.floor(z/60),m2:z%60}; }
    const n0=document.querySelectorAll('.dlg').length, res=hsEdit0.call(this,r,pre), L=document.querySelectorAll('.dlg');
    if(L.length>n0) try{ sgscHabiller(L[L.length-1],r,pre); }catch(e){ console.error(e); }
    return res; }; }
