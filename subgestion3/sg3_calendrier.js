/* ═══ 68. Fiche projet ▸ Vue d'ensemble : calendrier des heures (22.12.2026) ═══════════════════════════════════════════════════════════════
   Paulo : « proposer 5 visuel des données » (1 Trajectoire, 2 Calendrier, 3 Cascade, 4 Carrés, 5 Tableau ; maquettes :
   subgestion3/_backup_20261222_maquette_fiche_projet/), puis « valider calendrier ». Remplace les trois tuiles, le graphique des phases, les
   heures par mois (qui s'arrêtaient aux 24 derniers mois) et la carte Équipe.
   · Chiffres : heures saisies, prévues au contrat, écart (au-delà du contrat : depuis quel mois ; ou reste), phase actuelle.
   · Une colonne par mois, de la première à la dernière heure saisie (par trimestre dès 48 mois, ou si la place manque), COMMUNE aux heures par
     mois, aux phases et à l'équipe : quand, sur quoi, par qui. Case plus foncée = plus d'heures, même échelle pour les phases et l'équipe.
   · Contrat épuisé : trait rouge au mois où le cumul dépasse les heures prévues ; barres rouges ensuite.
   · Projet sans heures prévues : mêmes lignes, sans écart ni rouge. Profil qui ne reçoit que ses heures (sgHeuresPartielles) : « mes heures »,
     jamais comparées au contrat. Un clic sur une personne ouvre sa fiche, comme avant.
   Dessin en SVG à la largeur de la page, refait quand elle change : les textes ne sont jamais étirés. ═══ */
const SGCAL_TEINTES=[.16,.34,.54,.76,1];
/* heures du projet, par phase (ordre des phases, « Sans phase » à la fin) et par personne (du plus d'heures au moins) ; mois du dépassement */
function sgcalDonnees(p){ const part=sgHeuresPartielles(), L=DS.by('timelog','PROJECT_ID',p.ID).filter(r=>+r.TIMEPERIOD).sort((a,b)=>tlKey(a)-tlKey(b)), fini=sgTermine(p), pa=fini?null:sgPhaseActuelle(p);
  const F=DS.by('projectphase','PROJECT_ID',p.ID).sort((a,b)=>cmp(a.NUMBER,b.NUMBER)).map(f=>({id:String(f.ID),lib:sgPhNom(f),pr:part?0:+f.TIMEBUDGET||0,h:0,m:{},cur:!!pa&&pa.ph.ID===f.ID})), P=new Map(F.map(f=>[f.id,f])), T=new Map(), M={}, sans={lib:'Sans phase',pr:0,h:0,m:{}};
  const hp=F.reduce((a,f)=>a+f.pr,0); let tot=0, trop=null;
  const plus=(o,m,v)=>{ o.h+=v; o.m[m]=(o.m[m]||0)+v; };
  L.forEach(r=>{ const v=+r.TIMEPERIOD, m=+r.TIMEYEAR*12+ +r.TIMEMONTH, id=String(r.STAFF_ID), f=P.get(String(r.PHASE_ID))||sans; let t=T.get(id); if(!t){ const s=DS.get('staff',id); T.set(id,t={ref:s?id:'',lib:s?staffName(s):'(collaborateur retiré)',h:0,m:{}}); }
    const x=M[m]||(M[m]={h:0,ph:{},st:{}}); plus(f,m,v); plus(t,m,v); x.h+=v; x.ph[f.lib]=(x.ph[f.lib]||0)+v; x.st[t.lib]=(x.st[t.lib]||0)+v; tot+=v; if(hp&&!trop&&tot>hp+1e-6) trop={m,avant:x.h-(tot-hp)}; });
  return {part,fini,pa,hp,tot,trop,M,F:F.filter(f=>f.pr||f.h).concat(sans.h?[sans]:[]),T:[...T.values()].sort((a,b)=>b.h-a.h),m0:L.length?+L[0].TIMEYEAR*12+ +L[0].TIMEMONTH:0,m1:L.length?+L[L.length-1].TIMEYEAR*12+ +L[L.length-1].TIMEMONTH:0}; }
function sgcalChiffres(d){ const c=(l,v,cl)=>'<div'+(cl?' class="'+cl+'"':'')+'><span>'+l+'</span><b>'+v+'</b></div>', h=v=>nxH(v)+'<i>h</i>', e=d.tot-d.hp, mois=m=>MOISL[m%12].toLowerCase()+' '+Math.floor(m/12);
  return '<div class="sgcal-cl">'+c(d.part?'Mes heures saisies':'Heures saisies',h(d.tot))+(d.part?'':d.hp?c('Prévues au contrat',h(d.hp))+(d.trop?c('Au-delà du contrat depuis '+mois(d.trop.m),'+'+h(e),'dep'):c('Reste au contrat',h(-e))):c('Prévues au contrat','aucune','tx nul'))+(d.part?'':c('Phase actuelle',d.fini?'Terminé':d.pa?nxE(sgPhNom(d.pa.ph)):'—','tx'))+'</div>'; }
/* infobulle d'un graphique de la fiche projet : textes de l'attribut data-t (première ligne en gras) ; dans la page, position absolue — .nx-wrap est un conteneur
   de requêtes, une position fixe s'y rapporterait. z : conteneur du graphique, en position relative (aussi sg3_trajectoire.js) */
function sgcalBulle(z){ const b=h('div',{class:'sgcal-bu'}); b.hidden=true; z.append(b); z.addEventListener('mouseleave',()=>{ b.hidden=true; });
  z.addEventListener('mousemove',e=>{ const t=e.target.closest('[data-t]'); if(!t){ b.hidden=true; return; } if(b._t!==t.dataset.t){ b._t=t.dataset.t; b.innerHTML=b._t.split('\n').map((l,i)=>i?'<div>'+nxE(l)+'</div>':'<b>'+nxE(l)+'</b>').join(''); } b.hidden=false;
    const r=z.getBoundingClientRect(), bas=e.clientY+20+b.offsetHeight>innerHeight; b.style.left=Math.max(0,Math.min(z.clientWidth-b.offsetWidth,e.clientX-r.left+14))+'px'; b.style.top=(e.clientY-r.top+(bas?-b.offsetHeight-10:16))+'px'; }); }
function sgcalDessiner(p,box){ const E=nxE, d=sgcalDonnees(p), W=Math.max(320,Math.floor(box.clientWidth)||900), z=h('div',{class:'sgcal'}); box.innerHTML=''; box.append(z);
  if(!d.tot){ z.innerHTML=sgcalChiffres(d)+'<div class="nx-empty">Aucune heure saisie.</div>'+(d.F.length?'<h3 class="sgcal-h">Heures prévues par phase</h3><dl class="sgcal-pr">'+d.F.map(f=>'<dt>'+E(f.lib)+'</dt><dd>'+nxH(f.pr)+' h</dd>').join('')+'</dl>':''); return; }
  /* largeurs d'après les vrais textes */
  const cx=document.createElement('canvas').getContext('2d'), fam=getComputedStyle(z).fontFamily, lg=(t,g)=>{ cx.font=(g?'700':'400')+' 12.5px '+fam; return cx.measureText(t).width; }, couper=(t,max)=>{ if(lg(t,1)<=max) return t; let s=t; while(s.length>3&&lg(s+'…',1)>max) s=s.slice(0,-1); return s.trimEnd()+'…'; };
  const pc=t=>Math.round(t.h/d.tot*100), dr=[...d.F.map(f=>nxH(f.h)+(f.pr?' / '+nxH(f.pr):'')),...d.T.map(t=>nxH(t.h)+' · '+pc(t)+' %')];
  const GD=Math.ceil(Math.max(...dr.map(t=>lg(t,1)),80))+18, GL=Math.ceil(Math.min(Math.max(...[...d.F,...d.T].map(x=>lg(x.lib,1)),lg('Heures par trimestre',1))+18,W*(W<900?.2:.22)+24)), n=d.m1-d.m0+1, pas=n>=48||(W-GL-GD)/n<7?3:1;
  /* colonnes : mois, ou trimestres civils ; un petit espace entre les années */
  const c0=pas>1?Math.floor(d.m0/3)*3:d.m0, nb=Math.floor((d.m1-c0)/pas)+1, som=(o,i)=>{ let s=0; for(let k=0;k<pas;k++) s+=o[c0+i*pas+k]||0; return s; }, C=Array.from({length:nb},(_,i)=>{ const m=c0+i*pas, x={i,m:m%12,a:Math.floor(m/12),h:0,ph:{},st:{}}; for(let k=0;k<pas;k++){ const y=d.M[m+k]; if(!y) continue; x.h+=y.h; ['ph','st'].forEach(q=>Object.entries(y[q]).forEach(([l,v])=>{ x[q][l]=(x[q][l]||0)+v; })); }
    x.lib=pas>1?MOISL[x.m]+' à '+MOISL[x.m+2].toLowerCase()+' '+x.a:MOISL[x.m]+' '+x.a; x.an=i===0||x.m<pas; return x; });
  /* colonne du dépassement : ses heures encore dans le contrat (avant) restent dans la couleur des heures */
  const it=d.trop?Math.floor((d.trop.m-c0)/pas):-1; let avant=0; if(d.trop){ avant=d.trop.avant; for(let m=c0+it*pas;m<d.trop.m;m++) avant+=(d.M[m]||{h:0}).h; }
  let sep=0; const nAn=C.filter(c=>c.an).length, w=(W-GL-GD-(nAn-1)*5)/nb, g=w>9?2:w>4?1:.5, cw=w-g; C.forEach(c=>{ if(c.i&&c.an) sep+=5; c.x=GL+c.i*w+sep; });
  const top=o=>Object.entries(o).sort((a,b)=>b[1]-a[1]).slice(0,4).map(([l,v])=>l+' '+nxH(v)+' h'), bulle=(...a)=>' data-t="'+E(a.flat().filter(Boolean).join('\n'))+'"', f1=v=>v.toFixed(1);
  const mxC=Math.max(...C.map(c=>c.h)), mxK=Math.max(...[...d.F,...d.T].flatMap(x=>C.map(c=>som(x.m,c.i)))), cran=v=>Math.min(4,Math.floor(v/mxK*5-1e-9)), T0=d.trop?34:20, HB=78, RH=26; let y=T0+HB, s='';
  /* heures par mois */
  const haut=C.find(c=>c.h===mxC), xh=haut.x+cw/2; s+='<text class="g m" x="'+f1(Math.max(GL+18,Math.min(W-GD-18,xh)))+'" y="'+(T0-6)+'">'+nxH(mxC)+'</text><text class="g" x="0" y="'+(y-3)+'">'+(d.part?'Mes heures':'Heures')+' par '+(pas>1?'trimestre':'mois')+'</text>';
  C.forEach(c=>{ const a=it<0||c.i<it?c.h:c.i>it?0:avant, ha=a/mxC*HB, ht=c.h/mxC*HB; if(ha>.05) s+='<rect class="hr" x="'+f1(c.x)+'" y="'+f1(y-ha)+'" width="'+f1(cw)+'" height="'+f1(ha)+'"/>'; if(ht-ha>.05) s+='<rect class="dp" x="'+f1(c.x)+'" y="'+f1(y-ht)+'" width="'+f1(cw)+'" height="'+f1(ht-ha)+'"/>';
    s+='<rect class="su" x="'+f1(c.x)+'" y="'+T0+'" width="'+f1(w)+'" height="'+HB+'"'+bulle(c.lib,nxH(c.h)+' h',c.h?top(c.ph):'',c.h&&d.T.length>1?top(c.st):'')+'/>'; });
  s+='<line class="ba" x1="'+GL+'" x2="'+f1(W-GD)+'" y1="'+y+'" y2="'+y+'"/>';
  const ini=pas===1&&w>=11; C.forEach(c=>{ if(ini) s+='<text class="p m" x="'+f1(c.x+cw/2)+'" y="'+(y+14)+'">'+MOISL[c.m].charAt(0).toLowerCase()+'</text>'; if(c.an){ const fin=C.slice(c.i+1).find(k=>k.an), l=(fin?fin.x:W-GD)-c.x; if(l>28) s+='<text class="g" x="'+f1(c.x)+'" y="'+(y+(ini?29:16))+'">'+c.a+'</text>'; } }); y+=ini?42:30;
  /* phases, puis équipe : mêmes colonnes */
  const bloc=(t,r,L,lig)=>{ s+='<text class="t" x="0" y="'+(y+14)+'">'+t+'</text><text class="p f" x="'+W+'" y="'+(y+14)+'">'+r+'</text><line class="tr" x1="0" x2="'+W+'" y1="'+(y+22)+'" y2="'+(y+22)+'"/>'; y+=27;
    L.forEach(x=>{ s+=lig(x)+C.map(c=>{ const v=som(x.m,c.i); return '<rect class="'+(v?'hr':'vi')+'" x="'+f1(c.x)+'" y="'+(y+2)+'" width="'+f1(cw)+'" height="'+(RH-4)+'"'+(v?' style="fill-opacity:'+SGCAL_TEINTES[cran(v)]+'"':'')+bulle(x.lib+' · '+c.lib,v?nxH(v)+' h':'aucune heure')+'/>'; }).join(''); y+=RH; }); y+=20; };
  bloc('Phases',d.hp?'saisies / prévues':'heures',d.F,f=>{ const dep=f.pr&&f.h>f.pr; return (f.cur?'<rect class="cu" x="0" y="'+(y+2)+'" width="'+(GL-8)+'" height="'+(RH-4)+'"/>':'')+'<text class="'+(f.cur?'g cu-t':'')+'" x="'+(f.cur?6:0)+'" y="'+(y+17)+'"'+bulle(f.lib+(f.cur?' · phase actuelle':''),nxH(f.h)+' h saisies'+(f.pr?' sur '+nxH(f.pr)+' h prévues':d.hp?', rien de prévu au contrat':''),!f.pr?'':dep?nxH(f.h-f.pr)+' h au-delà du contrat':'reste '+nxH(f.pr-f.h)+' h')+'>'+E(couper(f.lib,GL-(f.cur?18:10)))+'</text><text class="f'+(dep?' dt':'')+'" x="'+W+'" y="'+(y+17)+'"><tspan class="g">'+nxH(f.h)+'</tspan>'+(f.pr?' / '+nxH(f.pr):'')+'</text>'; });
  if(!d.part) bloc('Équipe','heures · part',d.T,t=>'<g'+(t.ref?' class="lk" data-ref="s:'+E(t.ref)+'"':'')+bulle(t.lib,nxH(t.h)+' h, '+pc(t)+' % des heures du projet',t.ref?'Ouvrir la fiche':'')+'><rect class="su" x="0" y="'+y+'" width="'+(GL-6)+'" height="'+RH+'"/><text x="0" y="'+(y+17)+'">'+E(couper(t.lib,GL-10))+'</text></g><text class="f" x="'+W+'" y="'+(y+17)+'"><tspan class="g">'+nxH(t.h)+'</tspan> · '+(t.h&&pc(t)<1?'&lt; 1':pc(t))+' %</text>');
  y-=20; if(it>=0){ const x=C[it].x-g/2-.5, gau=x+lg('contrat épuisé',1)+8>W; s+='<line class="cr" x1="'+f1(x)+'" x2="'+f1(x)+'" y1="2" y2="'+y+'"/><text class="g dt'+(gau?' f':'')+'" x="'+f1(x+(gau?-6:6))+'" y="11">contrat épuisé</text>'; }
  z.innerHTML=sgcalChiffres(d)+'<h3 class="sgcal-h">Quand, sur quoi'+(d.part?'':', par qui')+'<em>une colonne par '+(pas>1?'trimestre':'mois')+', de la première à la dernière heure saisie</em></h3><svg width="'+W+'" height="'+(y+4)+'" role="img" aria-label="'+E('Calendrier des heures du projet : '+nxH(d.tot)+' h saisies')+'">'+s+'</svg>'
    +'<div class="sgcal-lg"><span>Heures par case</span>'+SGCAL_TEINTES.map((t,i)=>'<span><i style="opacity:'+t+'"></i>'+num(mxK*i/5,mxK<20?1:0)+' à '+num(mxK*(i+1)/5,mxK<20?1:0)+'</span>').join('')+(d.trop?'<span><i class="dp"></i>au-delà du contrat</span>':'')+'</div>';
  sgcalBulle(z);
  const ro=new ResizeObserver(()=>{ if(!z.isConnected) ro.disconnect(); else if(box.clientWidth&&Math.abs(box.clientWidth-W)>2){ ro.disconnect(); setTimeout(()=>{ if(z.isConnected) sgcalDessiner(p,box); },0); } }); ro.observe(box); }
