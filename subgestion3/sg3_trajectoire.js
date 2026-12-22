/* ═══ 69. Fiche projet ▸ Contrat : honoraires, travail et factures depuis le début (22.12.2026) ═══════════════════════════════════════════════
   Paulo : « proposition de 5 variantes de monitoring des infos » (1 Voyants, 2 Trajectoire, 3 Balance, 4 100 francs, 5 Tableau de contrôle ; maquettes :
   subgestion3/_backup_20261222_maquette_contrat/), puis « récupérer uniquement ce graphique et introduire dans la feuille actuelle » : le graphique de la
   variante 2, entre les tuiles et les contrats ; le reste de l'onglet ne change pas.
   · Coût de revient cumulé (heures × taux interne à la date), en rouge au-delà des honoraires ; facturé HT en escalier, un rond par facture ; honoraires HT des
     contrats = trait horizontal, avec le mois où le travail les dépasse. Sans montant de contrat : le travail se compare au facturé, pas de trait.
   · Pointillé : au rythme des 92 derniers jours de saisie, si le projet n'est pas terminé et a des heures depuis moins de 120 jours.
   Coût de revient = montant lié aux salaires : sgTauxVisibles() seulement (administrateur, finances déverrouillées). Mêmes calculs que sgRenta. ═══ */
function sgtjDonnees(p,x,taux){ const J=864e5, L=DS.by('timelog','PROJECT_ID',p.ID).filter(r=>+r.TIMEPERIOD).map(r=>({d:+tlDate(r),c:+r.TIMEPERIOD*taux(r.STAFF_ID,tlDate(r))})).sort((a,b)=>a.d-b.d), hon=x.contratHT||0; let cout=0, ep=null; const Q=[];
  L.forEach(r=>{ cout+=r.c; if(hon&&ep==null&&cout>hon) ep=r.d; const l=Q[Q.length-1]; if(l&&l.d===r.d) l.v=cout; else Q.push({d:r.d,v:cout}); });
  const T=x.fs.map(f=>({f,d:f.date?+new Date(String(f.date).slice(0,10)+'T00:00'):NaN,ht:sgFactHon(f)/(1+sgTauxFacture(f,x.cs.find(c=>c.id===f.contrat_id))/100),ouv:fxUnpaid(f)})).filter(f=>f.ht), fs=T.filter(f=>isFinite(f.d)).sort((a,b)=>a.d-b.d), sans=T.filter(f=>!isFinite(f.d));
  const der=L.length?L[L.length-1].d:0, ry=der&&!sgTermine(p)&&(Date.now()-der)/J<120?L.filter(r=>der-r.d<92*J).reduce((a,r)=>a+r.c,0)/3:0, fin=hon&&ep==null&&ry>0?der+(hon-cout)/ry*30.4*J:null;
  return {Q,fs,sans,hon,cout,fa:T.reduce((a,f)=>a+f.ht,0),ep,der,ry,fin}; }
/* vrai si le graphique a quelque chose à montrer à cette personne */
const sgtjVisible=(p,x)=>sgTauxVisibles()&&(x.fs.length>0||DS.by('timelog','PROJECT_ID',p.ID).some(r=>+r.TIMEPERIOD));
function sgtjDessiner(p,box,x,taux){ const E=nxE, d=sgtjDonnees(p,x,taux), W=Math.max(320,Math.floor(box.clientWidth)||900), z=h('div',{class:'sgtj'}); box.innerHTML=''; box.append(z); if(!d.Q.length&&!d.fs.length){ z.innerHTML='<div class="nx-empty">Aucune heure ni facture datée.</div>'; return; }
  const J=864e5, F=nxCHF, f1=v=>v.toFixed(1), mois=t=>{ const q=new Date(t); return MOISL[q.getMonth()].toLowerCase()+' '+q.getFullYear(); }, bulle=(...a)=>' data-t="'+E(a.filter(Boolean).join('\n'))+'"';
  /* échelle de temps : de la première heure ou facture à la dernière, plus la prévision (400 jours au plus) */
  const G=58, GD=W<620?96:132, HT=280, top=26, w=W-G-GD, t0=Math.min(d.Q.length?d.Q[0].d:1/0,d.fs.length?d.fs[0].d:1/0), t1=Math.max(d.der,d.fs.length?d.fs[d.fs.length-1].d:0), pr=d.ry>0, z1=pr?Math.max(t1,Math.min(d.fin!=null?d.fin+20*J:d.der+120*J,d.der+400*J)):t1+10*J, cp=pr?d.cout+(z1-d.der)/(30.4*J)*d.ry:d.cout;
  const mx=Math.max(1,d.hon,d.cout,d.fa,cp)*1.05, X=t=>G+(t-t0)/(z1-t0)*w, Y=v=>top+HT-v/mx*HT, y0=Y(0), yh=Y(d.hon), s0=mx/4, p10=Math.pow(10,Math.floor(Math.log10(s0))), pas=[1,2,2.5,5,10].map(k=>k*p10).find(k=>k>=s0); let s='';
  for(let v=0;v<=mx;v+=pas) s+=(v?'<line class="gr" x1="'+G+'" x2="'+(G+w)+'" y1="'+f1(Y(v))+'" y2="'+f1(Y(v))+'"/>':'')+'<text class="p e" x="'+(G-8)+'" y="'+f1(Y(v)+4)+'">'+F(v)+'</text>';
  if(d.fs.length){ let q=0, c='M'+f1(X(d.fs[0].d))+' '+f1(y0); d.fs.forEach(f=>{ c+='H'+f1(X(f.d)); q+=f.ht; c+='V'+f1(Y(q)); }); c+='H'+f1(X(t1)); s+='<path class="fa" d="'+c+'V'+f1(y0)+'Z"/><path class="fl" d="'+c+'"/>'; }
  if(d.Q.length){ const c='M'+f1(X(d.Q[0].d))+' '+f1(y0)+d.Q.map(q=>'L'+f1(X(q.d))+' '+f1(Y(q.v))).join(''); s+='<path class="co" d="'+c+'"'+(d.hon?' clip-path="url(#sgtjB)"':'')+'/>'+(d.hon?'<path class="co dp" d="'+c+'" clip-path="url(#sgtjH)"/>':''); }
  if(pr) s+='<path class="pj" d="M'+f1(X(d.der))+' '+f1(Y(d.cout))+'L'+f1(X(z1))+' '+f1(Y(cp))+'"/>';
  if(d.hon) s+='<line class="ho" x1="'+G+'" x2="'+(G+w)+'" y1="'+f1(yh)+'" y2="'+f1(yh)+'"/>';
  const m=d.ep!=null?[d.ep,'honoraires dépassés en '+mois(d.ep),'dp']:d.fin!=null&&d.fin<=z1?[d.fin,'honoraires épuisés en '+mois(d.fin)+', à ce rythme','']:null;
  if(m){ const cx=X(m[0]), g=cx>G+270; s+='<circle class="pt '+m[2]+'" cx="'+f1(cx)+'" cy="'+f1(yh)+'" r="5"/><text class="g hal'+(m[2]?' dt':'')+(g?' e':'')+'" x="'+f1(cx+(g?-11:11))+'" y="'+f1(g?yh-10:yh+20)+'">'+m[1]+'</text>'; }
  s+='<line class="ba" x1="'+G+'" x2="'+(G+w)+'" y1="'+y0+'" y2="'+y0+'"/>'; const A=[]; for(let a=new Date(t0).getFullYear();a<=new Date(z1).getFullYear();a++) A.push([a,X(Math.max(t0,+new Date(a,0,1)))]);
  A.forEach(([a,xa],i)=>{ if((i+1<A.length?A[i+1][1]:G+w)-xa>34) s+='<line class="ba" x1="'+f1(xa)+'" x2="'+f1(xa)+'" y1="'+y0+'" y2="'+(y0+6)+'"/><text class="g" x="'+f1(xa+4)+'" y="'+(y0+19)+'">'+a+'</text>'; });
  /* valeurs à droite, à la hauteur de leur ligne, jamais l'une sur l'autre */
  const B=[d.hon&&['Honoraires HT',d.hon,''],d.Q.length&&['Coût de revient',d.cout,d.hon&&d.cout>d.hon?' dt':''],d.fs.length&&['Facturé HT',d.fa,'']].filter(Boolean).map(b=>({b,y:Y(b[1])})).sort((a,b)=>a.y-b.y); B.forEach((l,i)=>{ if(i) l.y=Math.max(l.y,B[i-1].y+34); }); for(let i=B.length-1,lim=y0-16;i>=0;i--,lim-=34) B[i].y=Math.min(B[i].y,lim);
  B.forEach(({b,y})=>{ s+='<text class="p" x="'+(G+w+12)+'" y="'+f1(y)+'">'+b[0]+'</text><text class="v'+b[2]+'" x="'+(G+w+12)+'" y="'+f1(y+16)+'">'+F(b[1])+'</text>'; });
  /* survol : l'état à la fin de chaque mois ; chaque facture */
  const val=(L,t,k)=>{ let v=0; for(const q of L){ if(q.d>t) break; v=k?v+q[k]:q.v; } return v; }, fin1=Math.max(t1,d.der); for(let q=new Date(t0),a=new Date(q.getFullYear(),q.getMonth(),1);+a<=fin1;){ const n=new Date(a.getFullYear(),a.getMonth()+1,1), t=+n-1, c=val(d.Q,t), xa=X(Math.max(t0,+a)), xb=X(Math.min(z1,+n)); s+='<rect class="su" x="'+f1(xa)+'" y="'+top+'" width="'+f1(Math.max(1,xb-xa))+'" height="'+HT+'"'+bulle('Fin '+mois(+a),'coût de revient '+F(c)+' CHF'+(d.hon?', '+Math.round(c/d.hon*100)+' % des honoraires':''),'facturé '+F(val(d.fs,t,'ht'))+' CHF HT')+'/>'; a=n; }
  d.fs.forEach(f=>{ s+='<circle class="fp" cx="'+f1(X(f.d))+'" cy="'+y0+'" r="4.5"'+bulle(f.f.type||'Facture',f.f.num||'',dfrT(f.f.date)+' · '+F(f.ht)+' CHF HT',f.ouv?'non payée':'payée')+'/>'; });
  const lg=(c,t)=>'<span><i class="'+c+'"></i>'+t+'</span>', de='<defs><clipPath id="sgtjB"><rect x="0" y="'+f1(yh)+'" width="'+W+'" height="'+(HT+40)+'"/></clipPath><clipPath id="sgtjH"><rect x="0" y="0" width="'+W+'" height="'+f1(Math.max(0,yh))+'"/></clipPath></defs>';
  z.innerHTML='<svg width="'+W+'" height="'+(y0+30)+'" role="img" aria-label="'+E((d.hon?'Honoraires '+F(d.hon)+' CHF HT, ':'')+'coût de revient '+F(d.cout)+' CHF, facturé '+F(d.fa)+' CHF HT')+'">'+(d.hon?de:'')+s+'</svg><div class="sgtj-lg">'+lg('co','Coût de revient cumulé')+(d.hon&&d.cout>d.hon?lg('dp','Au-delà des honoraires'):'')+(d.fs.length?lg('fa','Facturé HT'):'')+(d.hon?lg('ho','Honoraires des contrats HT'):'')+(pr?lg('pj','Au rythme des 3 derniers mois : '+F(d.ry)+' CHF par mois'):'')
    +(d.sans.length?'<span>'+d.sans.length+' facture'+(d.sans.length>1?'s':'')+' sans date, pas dessinée'+(d.sans.length>1?'s':'')+'</span>':'')+'</div>'; sgcalBulle(z);
  const ro=new ResizeObserver(()=>{ if(!z.isConnected) ro.disconnect(); else if(box.clientWidth&&Math.abs(box.clientWidth-W)>2){ ro.disconnect(); setTimeout(()=>{ if(z.isConnected) sgtjDessiner(p,box,x,taux); },0); } }); ro.observe(box); }
