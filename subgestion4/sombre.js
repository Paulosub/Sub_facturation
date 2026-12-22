/* ═══ SUBGestion 4, version sombre (22.12.2026, Paulo : « une version identique à cette référence », puis « corriger en prenant en compte la charte graphique de Substances ») ═══
   Le Cockpit reprend la grille de la référence, avec les données de la personne : rien n'est inventé, rien n'est écrit dans la base.
   Référence → app : Today's focus → ma journée · Completed tasks → mes tâches réglées · Paid invoices → factures payées de l'année (administrateur ;
   sinon mon mois) · Total balance → mes heures (7 jours, 5 semaines, 5 mois, 12 mois) · MJ fast hours et ses portraits → mes projets et leurs
   croquis (dessins d'illustration, pas les vrais bâtiments) · Aesthetic-usability effect → à traiter aujourd'hui (nombre en grand, comme l'étiquette de classeur de la charte) · ChatGPT API usage → ma semaine ·
   Work-life balance → vacances restantes · Custom dashboard → ma feuille d'heures. Les cartes d'origine du Cockpit restent dessous. */
const arOn=()=>document.documentElement.dataset.encre==='sombre';
const AR={per:'5m',i:0,sel:null};
const arFleche='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.3"><path d="M5 19 19 5M8 5h11v11"/></svg>';
const arTete=(t,d)=>'<div class="t"><span>'+nxE(t)+'</span>'+(d||'')+'</div>';
const arPts=k=>'<button type="button" class="pts" data-ar="'+k+'" title="Actions" aria-label="Actions">:</button>';
const arVal=(v,s)=>'<div class="v"><b>'+v+'</b>'+(s?'<span>/ '+s+'</span>':'')+'</div>';

/* heures par tranche : 7 derniers jours, 5 dernières semaines, 5 ou 12 derniers mois (en cours compris) */
function arHeures(me,per){ const L=DS.by('timelog','STAFF_ID',me.ID), n=new Date(), T=[], p2=x=>String(x).padStart(2,'0'), S=(a,b)=>{ const x=dayKey(a), y=dayKey(b); return L.reduce((s,r)=>{ const k=tlKey(r); return k>=x&&k<=y?s+(+r.TIMEPERIOD||0):s; },0); };
  if(per==='7j') for(let i=6;i>=0;i--){ const d=new Date(n.getFullYear(),n.getMonth(),n.getDate()-i); T.push({l:JOURS_L[d.getDay()].slice(0,2)+' '+p2(d.getDate())+'.'+p2(d.getMonth()+1),h:S(d,d)}); }
  else if(per==='5s'){ const m=mondayOf(n); for(let i=4;i>=0;i--){ const a=new Date(m.getFullYear(),m.getMonth(),m.getDate()-7*i), b=new Date(a.getFullYear(),a.getMonth(),a.getDate()+6); T.push({l:'Semaine '+isoWeek(a)[1],h:S(a,b)}); } }
  else for(let i=(per==='12m'?11:4);i>=0;i--){ const a=new Date(n.getFullYear(),n.getMonth()-i,1); T.push({l:MOISL[a.getMonth()].slice(0,4).replace(/[.]$/,'')+', '+a.getFullYear(),h:S(a,new Date(a.getFullYear(),a.getMonth()+1,0))}); }
  return T; }
function arGraph(el,me){ const T=arHeures(me,AR.per), max=Math.max(1,...T.map(x=>x.h)), tot=T.reduce((s,x)=>s+x.h,0); let c=AR.sel!=null&&T[AR.sel]?AR.sel:T.findIndex(x=>x.h===max); if(c<0) c=T.length-1;
  el.innerHTML=arTete('Mes heures','<span class="per">'+[['7j','7J','7 derniers jours'],['5s','5S','5 dernières semaines'],['5m','5M','5 derniers mois'],['12m','12M','12 derniers mois']].map(([k,l,t])=>'<button type="button" data-per="'+k+'" title="'+t+'"'+(k===AR.per?' class="on"':'')+'>'+l+'</button>').join('')+'</span>')
    +'<div class="gr"><div class="v"><b>'+nxH(tot)+'</b></div><div class="bs n'+T.length+'">'+T.map((x,i)=>'<button type="button" data-b="'+i+'" class="'+(i===c?'on':'')+(i>T.length/2?' d':'')+'" aria-label="'+nxE(x.l+' : '+nxH(x.h)+' h')+'"><i style="height:'+Math.max(1.5,x.h/max*100)+'%">'+(i===c?'<em>'+nxH(x.h)+'<small>'+nxE(x.l)+'</small></em>':'')+'</i></button>').join('')+'</div></div>';
  el.querySelectorAll('[data-per]').forEach(b=>b.onclick=e=>{ e.stopPropagation(); AR.per=b.dataset.per; AR.sel=null; arGraph(el,me); });
  el.querySelectorAll('[data-b]').forEach(b=>b.onclick=e=>{ e.stopPropagation(); AR.sel=+b.dataset.b; arGraph(el,me); }); }

/* à traiter : une diapositive par groupe, comme les cinq points de la référence */
const AR_AT={fe:'Factures échues',cs:'Contrats à signer',hm:'Jours sans heures',tr:'Tâches en retard',re:'Projets en alerte',rg:'Registres en double',sv:'Sauvegarde en échec',va:'À valider',vr:'Refusé, à corriger'};
function arTraiter(el){ if(!el||!el.isConnected) return; const G=((typeof SG_AT!=='undefined'&&SG_AT.groupes)||[]).slice(0,8), n=G.length; AR.i=n?((AR.i%n)+n)%n:0; const g=G[AR.i];
  const x=g&&g.items[0], tx=g?[x.t,x.s].filter(Boolean).join(' — ')+(g.items.length>1?' … et '+(g.items.length-1)+' autre'+(g.items.length>2?'s':''):''):'Heures, tâches et validations sont à jour.';
  el.innerHTML='<div class="nb0" aria-hidden="true">'+(g?String(g.items.length).padStart(2,'0'):'00')+'</div><div class="bas"><h3>'+nxE(g?(AR_AT[g.k]||g.t):'Rien d’urgent')+'</h3><p>'+nxE(tx)+'</p>'+(n>1?'<div class="pt">'+G.map((q,i)=>'<button type="button" data-i="'+i+'" class="'+(i===AR.i?'on':'')+'" title="'+nxE(q.t)+'" aria-label="'+nxE(q.t)+'"></button>').join('')+'</div>':'')+'</div>';
  el.querySelectorAll('[data-i]').forEach(b=>b.onclick=e=>{ e.stopPropagation(); AR.i=+b.dataset.i; arTraiter(el); });
  el.onclick=()=>{ if(!g) return; if(g.go&&sgVueOk(String(g.go))) go(g.go); else if(x&&x.ref) go('nx-pdom',String(x.ref).slice(2)); }; }

/* factures de l'année : payées sur émises — définitions du cockpit de Facturation (ckFactOk, ckPayee, ckTTC) */
function arFactures(el){ fxEnsure().then(w=>{ if(!el.isConnected) return; const D=fxData(); if(!D) return; const K=w.eval('({ckFactOk,ckPayee,ckTTC})'), y=new Date().getFullYear();
    const F=D.f.filter(f=>K.ckFactOk(f)&&String(f.date||'').slice(0,4)===String(y)), P=F.filter(K.ckPayee), S=L=>Math.round(L.reduce((a,f)=>a+K.ckTTC(f),0)).toLocaleString('de-CH');
    el.innerHTML=arTete('Factures payées '+y,arPts('fact'))+arVal(P.length,F.length)+'<div class="pied"><span>Total TTC</span><span>'+S(P)+' / '+S(F)+'</span></div>'; }).catch(()=>{}); }

function arProjets(me){ const last={}; DS.by('timelog','STAFF_ID',me.ID).forEach(r=>{ const k=tlKey(r); if(r.PROJECT_ID!=null&&(!last[r.PROJECT_ID]||k>last[r.PROJECT_ID])) last[r.PROJECT_ID]=k; });
  const ok=p=>p&&!sgInterne(p)&&(typeof sgProjetPermis!=='function'||sgProjetPermis(p.ID)), L=Object.keys(last).sort((a,b)=>last[b]>last[a]?1:-1).map(i=>DS.get('project',i)).filter(ok);
  const lim=dayKey(new Date(Date.now()-30*864e5)), ass=[...sgProjetsAssignes()].map(i=>DS.get('project',i)).filter(p=>p&&+p.PROJECTSTATECODE===2&&!sgInterne(p));
  const libre=[0,1,2,3,4,5], six=L.slice(0,6).map(p=>{ let k=[...String(p.NUMBER||p.ID)].reduce((s,c)=>(s*31+c.charCodeAt(0))%997,7)%6; while(!libre.includes(k)) k=(k+1)%6; libre.splice(libre.indexOf(k),1); return {p,k}; });
  return {six,actifs:ass.filter(p=>last[p.ID]>=lim).length,n:ass.length}; }

function arBento(pg,me){ const S=plSemaine(me), b=h('section',{class:'a-bento'}), g=h('div',{class:'a-grille'}); b.append(g);
  const auj=(S.jours.find(j=>j.k===S.k0)||{h:0}).h, T=DS.all('projecttask').filter(t=>String(t.STAFF_ID)===String(me.ID)), reg=T.filter(sgTacheReglee).length, ouv=T.filter(sgTacheOuverte).length, Q=arProjets(me);
  const now=new Date(), H=typeof hrHoliday==='function'?hrHoliday(me,new Date(now.getFullYear(),0,1),now):null, vac=H&&H.start>0?{v:H.saldo,f:H.saldo/H.start,l:'Vacances, heures'}:{v:S.tot,f:S.obj?S.tot/S.obj:0,l:'Heures, semaine'};
  const mois=DS.by('timelog','STAFF_ID',me.ID).reduce((s,r)=>+r.TIMEYEAR===now.getFullYear()&&+r.TIMEMONTH===now.getMonth()?s+(+r.TIMEPERIOD||0):s,0), om=nxTarget(me.ID,now.getFullYear(),now.getMonth());
  const js=S.jours.slice(0,5).filter(j=>j.h>0).length, fr=Math.max(0,Math.min(1,vac.f)), R=46, C=2*Math.PI*R, argent=sgAdmin()&&!sgFinVerrou()&&sgDroit('factures','lecture');
  const c=(k,html,o)=>{ const e=h('div',{class:'c '+k}); e.innerHTML=html; if(o){ e.classList.add('lnk'); e.onclick=ev=>{ if(!ev.target.closest('button')) go(o); }; } g.append(e); return e; };
  c('jour',arTete('Ma journée',arPts('jour'))+arVal(nxH(auj),nxH(S.oj)+' h'),'h-saisie');
  c('tach',arTete('Tâches réglées',arPts('tach'))+arVal(reg,reg+ouv),'taches-encours');
  const cf=c('fact',argent?arTete('Factures payées',arPts('fact')):arTete('Ce mois')+arVal(nxH(mois),nxH(om)+' h')+'<div class="pied"><span>Écart</span><span>'+(mois<om?'−':'+')+nxH(Math.abs(mois-om))+' h</span></div>',argent?'fx-factures':'h-rapport'); if(argent) arFactures(cf);
  arGraph(c('bal',''),me);
  c('proj',arTete('Projets actifs','<button type="button" class="rond" data-ar="proj" title="Mes projets" aria-label="Mes projets">'+arFleche+'</button>')+arVal(Q.actifs,Q.n)
    +'<div class="der"><span>Derniers projets</span><div class="vg">'+Q.six.map(({p,k})=>'<button type="button" data-p="'+nxE(p.ID)+'" title="'+nxE((p.NUMBER||'')+' · '+(p.TITLE||''))+'"><img alt="" src="'+PL_VIGN[k]+'"><em>'+nxE(p.NUMBER||'')+'</em></button>').join('')+'</div></div>');
  const at=c('trai',''); at.id='ar-trai'; arTraiter(at);
  c('sem',arTete('Ma semaine')+arVal(nxH(S.tot),nxH(S.obj)+' h')+'<div class="jg"><i style="width:'+Math.min(100,S.obj?S.tot/S.obj*100:0)+'%"></i></div>','h-saisie');
  c('rond_','<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="'+R+'" class="p"/><circle cx="50" cy="50" r="'+R+'" class="f" stroke-dasharray="'+(C*fr)+' '+C+'" transform="rotate(-90 50 50)"/></svg><div class="m"><b>'+nxH(vac.v)+'</b><span>'+nxE(vac.l)+'</span></div>','h-rapport');
  c('feui','<button type="button" class="rond" data-ar="feui" title="Ouvrir ma feuille d’heures" aria-label="Ouvrir ma feuille d’heures">'+arFleche+'</button><h3>Ma feuille<br>d’heures</h3><span class="x">'+js+'/ 5 jours saisis</span>','h-saisie');
  const A={ jour:e=>popMenu(e,[{t:'Saisir mon temps',f:()=>sgSaisieRapide({})},{t:'Minuteur',f:()=>sgMinuteurMenu(e)},{t:'Ma feuille d’heures',f:()=>go('h-saisie')}]),
    tach:e=>popMenu(e,[{t:'En cours',f:()=>go('taches-encours')},{t:'Urgent',f:()=>go('taches-urgent')},{t:'Réglé',f:()=>go('taches-regle')},...(typeof sgTacheCockpitProjets==='function'&&sgTacheCockpitProjets().length?['-',{t:'Nouvelle tâche',f:()=>sgTacheCockpit()}]:[])]),
    fact:e=>popMenu(e,[{t:'Factures',f:()=>go('fx-factures')},...(sgDroit('factures','validation')?[{t:'Nouvelle facture',f:()=>go('fx-saisie','new')}]:[])]), proj:()=>go('nx-mesprojets'), feui:()=>go('h-saisie') };
  g.addEventListener('click',e=>{ const x=e.target.closest('[data-ar]'), p=e.target.closest('[data-p]'); if(x) A[x.dataset.ar](x); else if(p) go('nx-pdom',p.dataset.p); });
  return b; }
plApres('nx-home',m=>{ if(!arOn()) return; const me=nxMe(), it=m.querySelector('.sg-intro'); if(!me||!it) return; it.before(arBento(m.querySelector('.nx-page'),me)); });
{ const s0=sgAtMaj; sgAtMaj=function(A){ const r=s0.apply(this,arguments); plTente(()=>arTraiter(document.getElementById('ar-trai'))); return r; }; }

/* bandeau du haut : les neuf points (réduire le menu), les relevés, la personne */
plTente(()=>{ const hd=document.getElementById('nx-head'), d=h('button',{type:'button',class:'a-pts',title:'Réduire ou agrandir le menu','aria-label':'Réduire ou agrandir le menu',html:'<svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor">'+[0,1,2].flatMap(i=>[0,1,2].map(j=>'<rect x="'+(1+i*9)+'" y="'+(1+j*9)+'" width="4" height="4"/>')).join('')+'</svg>'}); d.onclick=()=>nxMini(); hd.prepend(d);
  const t=h('div',{class:'a-rel'}); hd.append(t);
  const maj=()=>{ if(!arOn()||!NX.booted) return; const me=nxMe(), n=new Date(), y=n.getFullYear(), mo=n.getMonth(), S=L=>L.reduce((s,r)=>s+(+r.TIMEPERIOD||0),0), ds=r=>+r.TIMEYEAR===y&&+r.TIMEMONTH===mo, c=(l,v)=>'<div><small>'+nxE(l)+'</small><b>'+nxE(v)+'</b></div>'; let x='';
    if(me){ const h0=S(DS.by('timelog','STAFF_ID',me.ID).filter(ds)), ob=nxTarget(me.ID,y,mo); x+=c('Ce mois',nxH(h0)+' h')+c('Objectif',nxH(ob)+' h'); }
    if(sgAdmin()){ const L=DS.all('timelog').filter(ds), e=S(L); x+=c('Équipe',nxH(e)+' h')+c('Facturable',(e?Math.round(S(L.filter(r=>+r.ISCHARGEABLE))/e*100):0)+' %'); }
    const nom=nxFirstName(); t.innerHTML=x+'<div class="moi"><i>'+nxE(nxIni(me?staffName(me):nom))+'</i><span><b>'+nxE(nom)+'</b><small>'+nxE(({admin:'Administrateur',cdp:'Chef de projet',collab:'Collaborateur',concepteur:'Concepteur'})[SG_ACC.profil]||'')+'</small></span></div>'; };
  setInterval(maj,60000); const e0=plEncrer; plEncrer=function(){ const r=e0.apply(this,arguments); maj(); return r; }; plApres('nx-home',maj); const g0=go; let fait=false; go=function(){ const r=g0.apply(this,arguments); if(!fait&&arOn()&&NX.booted){ fait=true; setTimeout(()=>plTente(maj),300); } return r; }; });
