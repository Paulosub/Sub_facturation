/* ═══ SUBGestion 4 « Planche » — dessins et graphiques ajoutés aux écrans (22.12.2026, refonte visuelle à l'essai) ═══
   Lecture seule : rien n'est écrit dans la base, aucun outil n'est retiré ni déplacé. Chaque ajout est une enveloppe de l'écran d'origine
   (il est dessiné d'abord, puis complété) ; une erreur ici laisse l'écran d'origine intact (plTente). */
const PL_ENCRES=[['sombre','Bleu nuit et jaune (sombre)','#FFF266','#003346'],['nuit','Bleu nuit','#003346','#FFFFFF'],['noir','Noir','#1D1D1B','#FFFFFF'],['jaune','Bleu nuit sur jaune','#003346','#FEF6B0'],['bleu','Bleu','#3F4193','#FFFFFF'],['rouge','Rouge','#BD1E42','#FFFFFF']];   /* nuanciers de la charte, p. 23-24 */
const plEncre=()=>{ const v=nxLS.get('sg4_encre','sombre'); return PL_ENCRES.some(x=>x[0]===v)?v:'sombre'; };
function plEncrer(k){ nxLS.set('sg4_encre',k); document.documentElement.setAttribute('data-encre',k); try{ const w=typeof fxWin==='function'?fxWin():document.getElementById('fx-frame').contentWindow; w.document.documentElement.setAttribute('data-encre',k); }catch(e){} }
const plTente=f=>{ try{ return f(); }catch(e){ console.error('planche',e); } };
const plDessin=(k,cls)=>h('div',{class:'pl-dessin'+(cls?' '+cls:''),'aria-hidden':'true',html:PL_ILLU[k]||''});
const plH2=n=>String(Math.round(n*100)/100);

/* un seul visuel dans cette version ; le bouton du pied du menu et la page « Visuel de l'app » choisissent l'encre */
sgVisuel=function(){ return 'planche'; };
sgVisuelNom=function(){ return 'Planche'; };
sgVisuelAppliquer=function(){ document.documentElement.setAttribute('data-visuel','planche'); document.documentElement.setAttribute('data-encre',plEncre()); sgVisuelCadre(); const b=document.getElementById('sg-visuel'); if(b){ b.innerHTML=nxSvg('visuel'); b.title='Version de couleur (charte)'; } };
sgVisuelCadre=function(){ try{ const d=document.getElementById('fx-frame').contentWindow.document.documentElement; d.setAttribute('data-visuel','planche'); d.setAttribute('data-encre',plEncre()); d.setAttribute('data-vdom',document.documentElement.dataset.vdom||''); }catch(e){} };
sgVisuelMenu=function(btn){ popMenu(btn,PL_ENCRES.map(([k,n])=>({t:(k===plEncre()?'✓ ':'')+n,f:()=>{ plEncrer(k); if(VIEW&&/^nx-(visuel|home)$/.test(VIEW.id)) go(VIEW.id); }}))); };
SG_VISUELS.length=0; SG_VISUELS.push(['planche','Planche','Refonte à l’essai.']);
if(NX_VIEW['nx-visuel']) NX_VIEW['nx-visuel'].it.d='Couleurs de la charte, sur ce poste.';
VIEWS['nx-visuel'].render=function(m){ nxPage(m,'<div class="sg-split">'+sgTete('Configuration','Visuel de l’app','Six versions, toutes aux couleurs et à la typographie de la charte Substances. Le choix vaut pour ce poste ; les données et les documents PDF ne changent pas.')
  +'<div><div class="pl-encres">'+PL_ENCRES.map(([k,n,e,p])=>'<button type="button" data-enc="'+k+'" style="background: '+p+';color: '+(k==='sombre'?'#FFFFFF':'#1D1D1B')+'"><i style="background: '+e+'"></i><span>'+nxE(n)+(k===plEncre()?' · utilisée':'')+'</span></button>').join('')+'</div></div></div>');
  m.querySelectorAll('[data-enc]').forEach(b=>b.onclick=()=>{ plEncrer(b.dataset.enc); go('nx-visuel'); }); };
sgVisuelAppliquer();

/* cartouche : semaine, date, heure — à droite de l'en-tête */
plTente(()=>{ const hd=document.getElementById('nx-head'), c=h('div',{class:'pl-cart','aria-hidden':'true'}); hd.append(c);
  const maj=()=>{ const d=new Date(), p=n=>String(n).padStart(2,'0'); c.innerHTML='<div><small>Semaine</small><b>'+isoWeek(d)[1]+'</b></div><div><small>'+nxE(nxCap(d.toLocaleDateString('fr-CH',{weekday:'long'})))+'</small><b>'+p(d.getDate())+'.'+p(d.getMonth()+1)+'.'+d.getFullYear()+'</b></div><div><small>Heure</small><b>'+p(d.getHours())+':'+p(d.getMinutes())+'</b></div>'; };
  maj(); setInterval(maj,20000); });

/* enveloppe d'un écran : après son dessin d'origine */
function plApres(v,f){ const V=VIEWS[v]; if(!V||!V.render) return; const r0=V.render; V.render=function(m){ const r=r0.apply(this,arguments); plTente(()=>f(m,arguments[1],this)); return r; }; }
/* dessin refait à la largeur réelle de sa case */
function plLargeur(el,f){ let w0=0; const d=()=>{ const w=Math.round(el.clientWidth); if(!w||w===w0) return; w0=w; plTente(()=>f(w)); }; const o=new ResizeObserver(d); o.observe(el); requestAnimationFrame(d); d(); }

/* ── Cockpit : la semaine, jour par jour ── */
function plSemaine(me){ const now=new Date(), y=now.getFullYear(), mo=now.getMonth(), mon=mondayOf(now), J=['Lu','Ma','Me','Je','Ve','Sa','Di'];
  const L=DS.by('timelog','STAFF_ID',me.ID), jours=J.map((l,i)=>{ const d=new Date(mon.getFullYear(),mon.getMonth(),mon.getDate()+i), k=dayKey(d); return {l,d,k,h:L.filter(r=>tlKey(r)===k).reduce((s,r)=>s+(+r.TIMEPERIOD||0),0)}; });
  const tM=nxTarget(me.ID,y,mo), obj=nxObjectifSemaine(me,mon,y,mo,tM)||0, tot=jours.reduce((s,j)=>s+j.h,0);
  return {jours:jours.filter((j,i)=>i<5||j.h),obj,tot,k0:dayKey(now),oj:obj/5}; }
function plSemaineSvg(S,w){ const H=236, x0=34, x1=w-8, yb=H-40, max=Math.max(10,Math.ceil(Math.max(S.oj,...S.jours.map(j=>j.h))+1)), Y=v=>yb-(yb-26)*v/max, n=S.jours.length, X=i=>x0+(x1-x0)*(i+.5)/n;
  let s=''; for(let v=0;v<=max;v+=2) s+='<path d="M'+x0+' '+Y(v)+'H'+(x0+5)+'" stroke="var(--p-enc)"/><text class="g" x="'+(x0-8)+'" y="'+(Y(v)+4)+'" text-anchor="end">'+v+'</text>';
  s+='<path d="M'+x0+' 20V'+yb+'H'+x1+'" fill="none" stroke="var(--p-enc)"/>';
  if(S.oj){ const yo=Y(S.oj), t='Objectif '+nxH(S.oj)+' h'; s+='<path d="M'+x0+' '+yo+'H'+x1+'" stroke="var(--p-bk)" stroke-dasharray="4 4"/><rect x="'+(x1-t.length*6.8-12)+'" y="'+(yo-22)+'" width="'+(t.length*6.8+12)+'" height="18" fill="var(--p-bk)"/><text class="d" x="'+(x1-6)+'" y="'+(yo-9)+'" text-anchor="end">'+nxE(t)+'</text>'; }
  S.jours.forEach((j,i)=>{ const x=X(i), auj=j.k===S.k0, fut=j.k>S.k0;
    if(j.h) s+='<path d="M'+x+' '+yb+'V'+Y(j.h)+'" stroke="var(--p-enc)" stroke-width="1.5"/>';
    if(!fut||j.h) s+='<circle cx="'+x+'" cy="'+Y(j.h)+'" r="5" fill="'+(j.h?'var(--p-enc)':'var(--p-wh)')+'" stroke="var(--p-enc)" stroke-width="1.5"/>';
    if(j.h) s+='<text x="'+x+'" y="'+(Y(j.h)-12)+'" text-anchor="middle">'+nxH(j.h)+'</text>';
    if(auj) s+='<rect x="'+(x-25)+'" y="'+(yb+7)+'" width="50" height="31" fill="var(--p-enc)"/>';
    s+='<text'+(auj?' class="s"':'')+' x="'+x+'" y="'+(yb+20)+'" text-anchor="middle">'+j.l+'</text><text class="'+(auj?'s':'g')+'" x="'+x+'" y="'+(yb+33)+'" text-anchor="middle">'+String(j.d.getDate()).padStart(2,'0')+'.'+String(j.d.getMonth()+1).padStart(2,'0')+'</text>'; });
  return '<svg class="pl-graph" viewBox="0 0 '+w+' '+H+'" width="'+w+'" height="'+H+'" role="img" aria-label="Mes heures jour par jour, cette semaine">'+s+'</svg>'; }
plApres('nx-home',m=>{ const it=m.querySelector('.sg-intro'), me=nxMe(); if(!it||!me) return; const S=plSemaine(me);
  const b=h('section',{class:'pl-semaine'}); b.innerHTML='<div><div class="t"><span>Semaine '+isoWeek(new Date())[1]+'</span></div><div class="hr">'+nxH(S.tot)+'<small>h</small></div><dl><dt>Objectif de la semaine</dt><dd>'+nxH(S.obj)+' h</dd><dt>Écart</dt><dd>'+(S.tot-S.obj<0?'−':'+')+nxH(Math.abs(S.tot-S.obj))+' h</dd></dl></div>'
    +'<div><div class="t"><span>Mes heures par jour</span></div><div class="gr"></div></div><div class="pl-c3"></div>';
  b.lastElementChild.append(plDessin('coupe')); b.lastElementChild.classList.add('pl-dessin','coin'); it.after(b);
  const hr=b.querySelector('.hr'); if(nxH(S.tot).length>5) hr.style.fontSize='84px';
  const gr=b.querySelector('.gr'); plLargeur(gr,w=>{ gr.innerHTML=plSemaineSvg(S,w); }); });

/* ── page du projet : le parcours SIA, comme une ligne de transport ──
   heures de la feuille d'heures par phase partielle ; phase reconnue par son nom, sinon par son numéro SIA 102 */
const PL_ST=[['2','Faisabilité'],['31','Avant-projet'],['32','Projet'],['33','Autorisation'],['41','Appel d’offres'],['51','Projet d’exécution'],['52','Exécution'],['53','Mise en service']];
function plStation(ph,sp){ const t=((sp&&nm(sp))||''), T=t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,''), n=String((sp&&sp.NUMBER)||'').replace(/\D/g,'');
  if(/avant.projet/.test(T)) return '31'; if(/autorisation|enquete|permis/.test(T)) return '33'; if(/projet d.execution/.test(T)) return '51'; if(/mise en service|achevement|garantie/.test(T)) return '53';
  if(/appel|soumission|adjudication/.test(T)) return '41'; if(/faisabilit|preliminaire|objectif/.test(T)) return '2'; if(/execution|chantier|direction des travaux/.test(T)) return '52'; if(/projet/.test(T)) return '32';
  const x=(n.match(/(31|32|33|41|51|52|53)$/)||[])[1]; if(x) return x;
  const P=((ph&&nm(ph))||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,''); if(/faisabilit|preliminaire|objectif/.test(P)) return '2';
  const g=ph?sgSiaGroupe(ph):null; return {1:'2',2:'2',3:'32',4:'41',5:'52'}[g]||null; }
function plParcours(p){ const part=sgHeuresPartielles(), H={}, B={}; PL_ST.forEach(([k])=>{ H[k]=0; B[k]=0; });
  DS.by('timelog','PROJECT_ID',p.ID).forEach(r=>{ if(r.PHASE_ID==null) return; const k=plStation(DS.get('projectphase',r.PHASE_ID),r.SUBPHASE_ID!=null?DS.get('projectsubphase',r.SUBPHASE_ID):null); if(k) H[k]+=+r.TIMEPERIOD||0; });
  DS.by('projectphase','PROJECT_ID',p.ID).forEach(ph=>{ const S=DS.by('projectsubphase','PHASE_ID',ph.ID); if(S.some(s=>+s.TIMEBUDGET)) S.forEach(s=>{ const k=plStation(ph,s); if(k) B[k]+=+s.TIMEBUDGET||0; }); else { const k=plStation(ph,null); if(k) B[k]+=+ph.TIMEBUDGET||0; } });
  const a=sgTermine(p)?null:sgPhaseActuelle(p), cur=a?plStation(a.ph,a.sp):null, fin=sgTermine(p), ici=fin?PL_ST.length-1:PL_ST.findIndex(([k])=>k===cur);
  return {H,B,ici,fin,part,vide:!Object.values(H).some(Boolean)&&!Object.values(B).some(Boolean)}; }
function plParcoursSvg(Q,w){ const n=PL_ST.length, x0=46, x1=w-46, dx=(x1-x0)/(n-1), X=i=>x0+dx*i, ya=64, yb=126, NIV=[ya,ya,ya,yb,yb,ya,ya,ya], R=16, HT=196;
  /* tracé : coudes arrondis entre deux niveaux, à mi-distance des stations */
  const seg=(i)=>{ const a=NIV[i], b=NIV[i+1], x=X(i), x2=X(i+1), xm=(x+x2)/2; if(a===b) return 'M'+x+' '+a+'H'+x2; const s=b>a?1:-1; return 'M'+x+' '+a+'H'+(xm-R)+'Q'+xm+' '+a+' '+xm+' '+(a+s*R)+'V'+(b-s*R)+'Q'+xm+' '+b+' '+(xm+R)+' '+b+'H'+x2; };
  let s=''; for(let i=0;i<n-1;i++) s+=i<Q.ici?'<path d="'+seg(i)+'" fill="none" stroke="var(--p-enc)" stroke-width="7"/>':'<path d="'+seg(i)+'" fill="none" stroke="var(--p-enc)" stroke-width="7" stroke-dasharray="1.5 4.5"/>';
  PL_ST.forEach(([k,l],i)=>{ const x=X(i), y=NIV[i], fait=i<Q.ici, la=i===Q.ici, anc=i===0?'start':i===n-1?'end':'middle', tx=i===0?x-14:i===n-1?x+14:x, h0=Q.H[k], b0=Q.B[k], dep=b0&&h0>b0;
    s+='<g><title>'+nxE(l+' — '+nxH(h0)+' h saisies'+(b0?' sur '+nxH(b0)+' h prévues':''))+'</title>'
      +'<circle cx="'+x+'" cy="'+y+'" r="'+(la?14:10)+'" fill="'+(la?'var(--p-enc)':'var(--p-wh)')+'" stroke="var(--p-enc)" stroke-width="'+(la?0:3)+'"/>'
      +(la?'<circle cx="'+x+'" cy="'+y+'" r="5" fill="var(--p-wh)"/>':fait&&h0?'<circle cx="'+x+'" cy="'+y+'" r="3.5" fill="var(--p-enc)"/>':'')
      +'<text x="'+tx+'" y="'+(y+34)+'" text-anchor="'+anc+'">'+nxE(l)+'</text>'
      +(h0||b0?'<text class="m" x="'+tx+'" y="'+(y+51)+'" text-anchor="'+anc+'"'+(dep?' style="fill:var(--p-rdt)"':'')+'>'+Math.round(h0).toLocaleString('de-CH')+(b0&&!Q.part?' / '+Math.round(b0).toLocaleString('de-CH'):'')+' h</text>':'')
      +'</g>';
    if(la){ const t=Q.fin?'Terminé':'En cours', lw=t.length*7+16, fx=Math.max(4,Math.min(w-lw-4,x-lw/2)); s+='<rect x="'+fx+'" y="'+(y-48)+'" width="'+lw+'" height="22" fill="var(--p-bk)"/><path d="M'+(x-6)+' '+(y-26)+'h12l-6 7z" fill="var(--p-bk)"/><text class="d" x="'+(fx+lw/2)+'" y="'+(y-33)+'" text-anchor="middle">'+t+'</text>'; } });
  return '<svg viewBox="0 0 '+w+' '+HT+'" width="'+w+'" height="'+HT+'" role="img" aria-label="Parcours du projet par phases SIA">'+s+'</svg>'; }
plApres('nx-pdom',(m,arg)=>{ const [pid,dom]=String(arg||'').split('|'), p=DS.get('project',pid); if(!p||(dom&&!/^#/.test(dom))) return; const it=m.querySelector('.sg-intro'); if(!it) return;
  m.querySelector('.nx-page').classList.add('pl-projet'); const Q=plParcours(p); if(Q.vide) return;
  const b=h('section',{class:'pl-ligne'}), g=h('div'); b.append(g); it.after(b); plLargeur(g,w=>{ g.innerHTML=plParcoursSvg(Q,Math.max(760,w)); }); });

/* ── vues d'ensemble des chapitres : un dessin par chapitre ; Heures : la course du soleil à Cully, juste à l'instant ── */
function plSoleil(R){ const la=46.489*Math.PI/180, C=R+26, rad=Math.PI/180, P=(alt,az)=>{ const r=R*Math.tan((90-alt)/2*rad); return [C+r*Math.sin(az*rad),C-r*Math.cos(az*rad)]; };
  const pos=(dec,ha)=>{ const d=dec*rad, H=ha*rad, sa=Math.sin(la)*Math.sin(d)+Math.cos(la)*Math.cos(d)*Math.cos(H), alt=Math.asin(sa), az=Math.atan2(-Math.sin(H),Math.tan(d)*Math.cos(la)-Math.sin(la)*Math.cos(H)); return [alt/rad,((az/rad)+360)%360]; };
  const course=dec=>{ let s='',on=false; for(let a=-180;a<=180;a+=2){ const [al,az]=pos(dec,a); if(al<0){ on=false; continue; } const [x,y]=P(al,az); s+=(on?'L':'M')+x.toFixed(1)+' '+y.toFixed(1); on=true; } return s; };
  const d=new Date(), j=Math.floor((d-new Date(d.getFullYear(),0,0))/864e5), B=2*Math.PI*(j-81)/364, dec=23.45*Math.sin(2*Math.PI*(284+j)/365), eot=9.87*Math.sin(2*B)-7.53*Math.cos(B)-1.5*Math.sin(B), ts=d.getUTCHours()+d.getUTCMinutes()/60+6.73/15+eot/60;
  let s=''; for(let a=0;a<90;a+=10){ s+='<circle cx="'+C+'" cy="'+C+'" r="'+(R*Math.tan((90-a)/2*rad)).toFixed(1)+'"'+(a%30?' opacity=".35"':'')+'/>'; } for(let a=0;a<360;a+=15){ const [x,y]=P(0,a); s+='<path d="M'+C+' '+C+'L'+x.toFixed(1)+' '+y.toFixed(1)+'"'+(a%90?' opacity=".35"':'')+'/>'; }
  for(let a=0;a<360;a+=5){ const q=a*rad, l=a%45?5:9; s+='<path d="M'+(C+R*Math.sin(q)).toFixed(1)+' '+(C-R*Math.cos(q)).toFixed(1)+'L'+(C+(R+l)*Math.sin(q)).toFixed(1)+' '+(C-(R+l)*Math.cos(q)).toFixed(1)+'"/>'; }
  [23.45,0,-23.45].forEach(q=>{ s+='<path d="'+course(q)+'" stroke-width="1.4"/>'; }); for(let hh=-8;hh<=8;hh++){ let t='',on=false; for(let q=-23.45;q<=23.46;q+=2.345){ const [al,az]=pos(q,hh*15); if(al<0){ on=false; continue; } const [x,y]=P(al,az); t+=(on?'L':'M')+x.toFixed(1)+' '+y.toFixed(1); on=true; } s+='<path d="'+t+'" opacity=".7"/>'; }
  s+='<path d="'+course(dec)+'" stroke-width="3"/>'; const [al,az]=pos(dec,(ts-12)*15); if(al>0){ const [x,y]=P(al,az); s+='<circle cx="'+x.toFixed(1)+'" cy="'+y.toFixed(1)+'" r="8" fill="currentColor"/>'; }
  return '<svg viewBox="0 0 '+2*C+' '+2*C+'" fill="none" stroke="currentColor" stroke-width="1" role="img" aria-label="Course du soleil à Cully aujourd’hui"><title>Course du soleil à Cully : solstices, équinoxe et, en trait épais, aujourd’hui'+(al>0?' ; le point est sa position maintenant':'')+'</title>'+s+'</svg>'; }
const PL_CHAP={affaires:'axo',projets:'coupe',ndf:'table',contacts:'table',chantier:'chantier',biblio:'meuble',administration:'ossature',admin:'assemblage',reglages:'assemblage',archives:'meuble',proposition:'axo'};
Object.keys(VIEWS).filter(v=>/^dom-/.test(v)).forEach(v=>plApres(v,m=>{ const k=v.slice(4), it=m.querySelector('.sg-intro,.sg-pv-h,.sg-tete'); if(!it||it.querySelector('.pl-dessin')) return;
  const d=k==='temps'?h('div',{class:'pl-dessin soleil',html:plSoleil(230)}):plDessin(PL_CHAP[k]||'assemblage'); it.classList.add('pl-chap'); it.append(d); }));
