/* ═══ Cockpits de Facturation (22.12.2026) : mêmes chiffres, mêmes légendes, dessinés à l'encre ═══
   Les cockpits calculent (ckCompute, ck2Compute : intacts), puis appellent de petites fonctions qui rendent un graphique en texte (ckHBars, ckLine…). Seules ces
   fonctions sont remplacées, dans le cadre, par des dessins à la largeur réelle de leur case. Partout le même code : hachure = engagé, pas encore facturé ;
   aplat d'encre = facturé ; noir = encaissé ; alerte = en retard. Lecture seule ; si quelque chose échoue, les graphiques d'origine restent. */
function plCockpitsCadre(){
  const E=escH, F=(v,d)=>CHF(v,d==null?0:d), M3=i=>MO[i].slice(0,3), K='var(--p-bk)', I='var(--p-enc)', G='var(--p-g2)', G3='var(--p-g3)';
  const an=()=>typeof cockpitYear==='number'?cockpitYear:new Date().getFullYear(), cette=new Date().getFullYear();
  const court=v=>v>=1e6?(v/1e6).toFixed(2)+' mio':v>=1e4?Math.round(v/1e3)+' k':F(v);
  /* genre d'une série d'après sa couleur d'origine */
  const GENRE={'#1fa8e0':'eng','#e03b3b':'fac','#7dae5a':'rec','#9cc97e':'eng','#e6c200':'fac','#e0552b':'clair','#9aa0a6':'vide','#5ba3d0':'ret','#2e4b9e':'fac','#5aa84b':'clair'};
  const genre=c=>GENRE[String(c||'').toLowerCase()]||'fac';
  const seriesAn=y=>y===an()?'fac':y===an()-1?'clair':'pale';

  window.ckLegend=items=>'<div class="ck-legend plk-leg">'+items.map(i=>{ const y=/^\d{4}$/.test(i.l)?+i.l:null, g=i.c==='#5AA84B'?'clair':i.c==='#9aa0a6'&&y?'rec':y?seriesAn(y):genre(i.c); return '<div><span class="plk-s '+g+'"></span>'+E(i.l)+'</div>'; }).join('')+'</div>';
  /* barres horizontales : libellé, barre, montant */
  window.ckHBars=(items,o)=>{ o=o||{}; if(!items.length) return '<div class="plk-vide">Aucune donnée</div>'; const cls=o.w===600?' nu court':o.w===520?' nu long':'', max=(!cls&&o.max)||Math.max(...items.map(i=>i.v))||1, n=Math.round(max/(o.step||max/5));
    let ax=''; for(let i=0;i<=n;i++) if(n<=6||i%2===0) ax+='<i style="left:'+i/n*100+'%">'+court(i*max/n)+'</i>';
    return '<div class="plk-hb'+cls+'">'+items.map((it,i)=>{ const y=/^\d{4}$/.test(it.l)?+it.l:null; return '<div class="r" title="'+E(it.t||(it.l+' : '+CHF(it.v)+' Fr.'))+'"><span class="l">'+E(it.l)+'</span><span class="b"><i class="plk-s '+(y?seriesAn(y):o.rang?'fac':items.length>5?'fac':genre(it.c))+'" style="width:'+Math.max(0,it.v/max*100)+'%"></i></span><span class="v">'+F(it.v)+'</span></div>'; }).join('')
      +(cls?'':'<div class="ax"><span></span><span class="b">'+ax+'</span><span></span></div>')+'</div>'; };
  /* montants par année : tiges et points, l'exercice choisi en grand */
  window.ckYearBars=(arr,o)=>{ if(!arr.length) return '<div class="plk-vide">Aucune donnée</div>'; const L=arr.slice().sort((a,b)=>a.y-b.y), max=Math.max(...L.map(d=>d.v),(o&&o.max)||0)||1;
    return '<div class="plk-an">'+L.map(d=>'<div class="'+(d.y===an()?'on':'')+(d.y===cette?' cours':'')+'" title="'+d.y+' : '+CHF(d.v)+' Fr.'+(d.y===cette?' (année en cours)':'')+'"><span class="t"><i style="height:'+d.v/max*100+'%"><b>'+(d.v?Math.round(d.v/1e3):'')+'</b></i></span><em>'+d.y+'</em></div>').join('')+'</div>'; };
  /* factures ouvertes et reste à facturer */
  window.ckStacked=(seg,total,o)=>{ const S=seg.filter(g=>g.v>0), t=total||1;
    return '<div class="plk-st"><div class="h"><span>Factures ouvertes <b>'+E(String((o&&o.overlay)||'').replace(/^ouvert : /,''))+'</b></span><strong>'+F(total)+'<small>Fr.</small></strong></div><div class="b">'
      +S.map(g=>'<i class="plk-s '+genre(g.c)+'" style="flex:'+Math.max(g.v/t,.004)+' 1 0" title="'+E(g.l+' : '+CHF(g.v)+' Fr.')+'">'+(g.v/t>.07?'<b>'+F(g.v)+'</b>':'')+'</i>').join('')+'</div></div>'; };
  /* évolution annuelle et tendance (droite de régression) */
  window.ckLine=cfg=>{ const V=cfg.total||[], Y=cfg.years||[], n=V.length; if(n<2) return '<div class="plk-vide">Historique insuffisant (une seule année)</div>';
    const w=640,h=250,x0=10,x1=w-10,y0=34,y1=h-30, max=Math.max(...V)*1.05||1, X=i=>x0+20+(x1-x0-40)*i/(n-1), P=v=>y1-(y1-y0)*v/max;
    let sx=0,sy=0,sxy=0,sxx=0; V.forEach((v,i)=>{ sx+=i; sy+=v; sxy+=i*v; sxx+=i*i; }); const b=(n*sxy-sx*sy)/(n*sxx-sx*sx), a=(sy-b*sx)/n, yc=v=>P(Math.max(0,v));
    let s='<path d="M'+x0+' '+y1+'H'+x1+'" stroke="'+I+'"/>'; V.forEach((v,i)=>{ s+='<path d="M'+X(i)+' '+y1+'V'+P(v)+'" stroke="'+G+'" stroke-dasharray="2 3"/>'; });
    s+='<path d="M'+X(0)+' '+yc(a)+'L'+X(n-1)+' '+yc(a+b*(n-1))+'" stroke="'+K+'" stroke-dasharray="5 4" fill="none"/><rect x="'+(x1-72)+'" y="'+(yc(a+b*(n-1))-24)+'" width="72" height="18" fill="'+K+'"/><text x="'+(x1-36)+'" y="'+(yc(a+b*(n-1))-11)+'" text-anchor="middle" style="fill:var(--p-wh)">tendance</text>';
    s+='<path d="M'+V.map((v,i)=>X(i)+' '+P(v)).join('L')+'" fill="none" stroke="'+I+'" stroke-width="2"/>';
    V.forEach((v,i)=>{ const c=Y[i]===cette; s+='<g><title>'+Y[i]+' : '+CHF(v)+' Fr.'+(c?' (en cours)':'')+'</title><circle cx="'+X(i)+'" cy="'+P(v)+'" r="'+(Y[i]===an()?6:4)+'" fill="'+(c?'var(--p-papier)':I)+'" stroke="'+I+'" stroke-width="2"/>'+(Y[i]===an()||v===Math.max(...V)?'<text x="'+X(i)+'" y="'+(i&&V[i-1]>v&&P(v)<y1-30?P(v)+22:P(v)-12)+'" text-anchor="middle">'+court(v)+'</text>':'')+'<text x="'+X(i)+'" y="'+(h-10)+'" text-anchor="middle" style="fill:'+(Y[i]===an()?K:G3)+'">'+Y[i]+'</text></g>'; });
    return '<svg viewBox="0 0 '+w+' '+h+'" class="plk-svg">'+s+'</svg>'; };
  /* reçu et facturé, mois par mois : une rangée par année, même échelle partout */
  window.ckVBars=rows=>{ const ans=[...new Set(rows[0].vals.map(v=>v.y))].sort((a,b)=>b-a), max=Math.max(...rows.flatMap(r=>r.vals.map(v=>v.v)))||1, val=(r,y,t)=>(r.vals.find(v=>v.y===y&&v.t===t)||{v:0}).v;
    return '<div class="plk-pm"><div class="r tete"><span></span>'+rows.map((r,i)=>'<span class="m">'+E(M3(i))+'</span>').join('')+'<span class="s">facturé</span><span class="s">reçu</span></div>'
      +ans.map(y=>{ const f=rows.reduce((s,r)=>s+val(r,y,'facturé'),0), e=rows.reduce((s,r)=>s+val(r,y,'reçu'),0); return '<div class="r'+(y===an()?' on':'')+'"><span class="a">'+y+'</span>'+rows.map(r=>{ const a=val(r,y,'facturé'), b=val(r,y,'reçu'); return '<span class="m" title="'+E(r.mois+' '+y+' — facturé : '+CHF(a)+' Fr. · reçu : '+CHF(b)+' Fr.')+'"><i class="fa" style="height:'+a/max*100+'%"></i><i class="re" style="height:'+b/max*100+'%"></i></span>'; }).join('')+'<span class="s">'+(f?F(f):'—')+'</span><span class="s">'+(e?F(e):'—')+'</span></div>'; }).join('')+'</div><div class="ck-legend plk-leg plk-pml"><div><span class="plk-s"></span>facturé (date de la facture)</div><div><span class="plk-s rec"></span>reçu (date de paiement)</div></div>'; };
  /* un mois, trois exercices : trois anneaux */
  window.ckGauge=g=>{ const c=50, R=[[42,7,I],[31,7,'var(--pl-e2)'],[22,2,K]], arc=(r,q)=>{ q=Math.max(0,Math.min(.9999,q)); const t=q*2*Math.PI; return 'M'+c+' '+(c-r)+'A'+r+' '+r+' 0 '+(q>.5?1:0)+' 1 '+(c+r*Math.sin(t)).toFixed(2)+' '+(c-r*Math.cos(t)).toFixed(2); };
    return '<svg viewBox="0 0 100 100" class="plk-svg">'+R.map(([r,l,k],i)=>'<circle cx="50" cy="50" r="'+r+'" fill="none" stroke="'+G+'"/>'+(g.r[i]>0?'<path d="'+arc(r,g.r[i])+'" fill="none" stroke="'+k+'" stroke-width="'+l+'"/>':'')).join('')+'<path d="M50 3V14" stroke="'+K+'"/></svg>'; };

  /* ── Cockpit analytique ── */
  window.ck2Area=(mois,moisP,o)=>{ o=o||{}; const w=900,h=300,x0=48,x1=w-14,y0=30,y1=h-30, B=o.moisBest||[], max=Math.max(1,...mois,...moisP,...B,o.avgPrev||0,o.avgBest||0)*1.06, X=i=>x0+14+(x1-x0-28)*i/11, P=v=>y1-(y1-y0)*v/max, tr=A=>'M'+A.map((v,i)=>X(i).toFixed(1)+' '+P(v).toFixed(1)).join('L');
    const pas=[1,2,2.5,5,10].map(x=>x*Math.pow(10,Math.floor(Math.log10(max/4)))).find(x=>x>=max/4)||max/4, now=new Date(), fin=(o.prevYear+1)===now.getFullYear()?now.getMonth():11, vus=mois.slice(0,fin+1);
    let s='<defs><pattern id="plkh" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V5" stroke="'+I+'" stroke-width="1.1"/></pattern></defs>';
    for(let v=0;v<=max;v+=pas) s+='<path d="M'+x0+' '+P(v)+'H'+x1+'" stroke="'+(v?G:I)+'"/><text x="'+(x0-8)+'" y="'+(P(v)+4)+'" text-anchor="end" style="fill:'+G3+'">'+(v?Math.round(v/1e3)+' k':'0')+'</text>';
    MO.forEach((m,i)=>{ s+='<text x="'+X(i)+'" y="'+(h-9)+'" text-anchor="middle" style="fill:'+(i===fin&&fin<11?K:G3)+'">'+M3(i)+'</text>'; });
    s+='<path d="'+tr(vus)+'L'+X(vus.length-1)+' '+P(0)+'L'+X(0)+' '+P(0)+'Z" fill="url(#plkh)" opacity=".5"/>';
    if(B.some(v=>v>0)) s+='<path d="'+tr(B)+'" fill="none" stroke="'+K+'" stroke-width="1.2"/>';
    if(moisP.some(v=>v>0)) s+='<path d="'+tr(moisP)+'" fill="none" stroke="var(--pl-e2)" stroke-width="1.6" stroke-dasharray="5 4"/>';
    s+='<path d="'+tr(vus)+'" fill="none" stroke="'+I+'" stroke-width="2.6"/>'; vus.forEach((v,i)=>{ s+='<g><title>'+E(MO[i])+' : '+CHF(v)+' Fr.</title><circle cx="'+X(i)+'" cy="'+P(v)+'" r="4" fill="'+(v?I:'var(--p-papier)')+'" stroke="'+I+'" stroke-width="1.6"/></g>'; });
    const moy=[[o.avgPrev,o.prevYear],[o.avgBest,o.bestYear]].filter(x=>x[0]>0).sort((a,b)=>b[0]-a[0]); let der=-99; moy.forEach(([v,y])=>{ const p=P(v), t='moyenne '+y+' : '+Math.round(v/1e3)+' k', l=t.length*6.7+12; let ty=p-20; if(ty<der+20) ty=der+20; der=ty; s+='<path d="M'+x0+' '+p+'H'+x1+'" stroke="'+K+'" stroke-dasharray="2 4"/><rect x="'+(x1-l)+'" y="'+ty+'" width="'+l+'" height="18" fill="'+K+'"/><text x="'+(x1-6)+'" y="'+(ty+13)+'" text-anchor="end" style="fill:var(--p-wh)">'+E(t)+'</text>'; });
    return '<svg viewBox="0 0 '+w+' '+h+'" class="plk-svg">'+s+'</svg>'; };
  const ANN={'Payée':I,'Envoyée':'var(--pl-e2)','En attente':'url(#plkd)','Impayée':'var(--p-rd)'};
  window.ck2Donut=stat=>{ const t=stat.reduce((a,s)=>a+s.v,0)||1, r=60, C=2*Math.PI*r; let d=0, s='<defs><pattern id="plkd" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V5" stroke="'+I+'" stroke-width="1.1"/></pattern></defs><circle cx="75" cy="75" r="73" fill="none" stroke="'+I+'"/><circle cx="75" cy="75" r="47" fill="none" stroke="'+I+'"/>';
    stat.forEach(x=>{ if(x.v<=0) return; const l=x.v/t*C; s+='<circle cx="75" cy="75" r="'+r+'" fill="none" stroke="'+(ANN[x.k]||I)+'" stroke-width="25" stroke-dasharray="'+l.toFixed(2)+' '+(C-l).toFixed(2)+'" stroke-dashoffset="'+(-d).toFixed(2)+'" transform="rotate(-90 75 75)"><title>'+E(x.k+' : '+CHF(x.v)+' Fr.')+'</title></circle>'; d+=l; });
    return '<svg viewBox="0 0 150 150" width="150" height="150">'+s+'</svg>'; };
  window.ck2Gauge2=p=>{ p=Math.max(0,Math.min(100,p)); return '<div class="plk-av"><strong>'+p.toFixed(0)+'<small>%</small></strong><div class="b"><i style="width:'+p+'%"></i></div><div class="e"><span>facturé</span><span>engagé</span></div></div>'; };
  window.ck2BarList=(items,def,force)=>{ if(!items||!items.length) return '<div class="plk-vide">Aucune donnée</div>'; const max=force||Math.max(...items.map(i=>i.v))||1, G2={'#e6ac00':'eng','#0a6e84':'fac','#2e9e5b':'fac','#1f8aa3':'fac'};
    return '<div class="ck2-blist'+(force?' plk-ent':'')+'">'+items.map((i,n)=>'<div class="ck2-blrow"><div class="bl-top"><span class="bn">'+E(i.nom)+'</span><span class="bv">'+F(i.v)+(i.vAll!=null?' <small>· cumul '+F(i.vAll)+'</small>':'')+'</span></div><div class="bl-track"><i class="plk-s '+(force?['eng','fac','rec'][n]:G2[String(i.c||def).toLowerCase()]||'fac')+'" style="width:'+Math.max(.5,Math.min(100,i.v/max*100)).toFixed(1)+'%"></i></div></div>').join('')+'</div>'; };
}
{ const fx0=fxEnsure; fxEnsure=function(){ const neuf=!FX.p, p=fx0.apply(this,arguments); if(neuf) p.then(w=>plTente(()=>w.eval('('+plCockpitsCadre+')()'))).catch(()=>{}); return p; }; }
