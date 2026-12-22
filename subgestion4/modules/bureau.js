/* ═══ SUBGestion 4 « Planche » — famille « bureau » : graphiques en lecture seule (Cockpit, fiche d'un collaborateur, occupation) ═══
   Rien n'est écrit dans la base. nxBars garde ses paramètres : mêmes données, dessinées en HTML (le texte n'est plus étiré avec la case). */
nxBars=function(data,o){ o=o||{}; const max=Math.max(o.min||1,...data.map(d=>Math.max((d.a||0)+(d.b||0),d.t||0))), s0=max/4, p10=Math.pow(10,Math.floor(Math.log10(s0)));
  const pas=[1,2,2.5,5,10].map(x=>x*p10).find(x=>x>=s0)||p10*10, haut=pas*4, pc=v=>(v/haut*100).toFixed(2)+'%', dense=data.length>16;
  return '<div class="pl-barres" style="--h:'+((o.h||170)+30)+'px" role="img"><div class="ax">'+[0,1,2,3,4].map(i=>'<em style="bottom:'+i*25+'%">'+Math.round(pas*i)+'</em>').join('')+'</div><div class="zo">'
    +data.map((d,i)=>{ const a=d.a||0, b=d.b||0, n=a+b, ti=[d.l,a?(o.la?o.la+' ':'')+nxH(a)+' h':'',b?(o.lb?o.lb+' ':'')+nxH(b)+' h':'',d.t?'objectif '+nxH(d.t)+' h':''].filter(Boolean).join(' — ');
      return '<div class="co" title="'+nxE(ti)+'"><div class="pi">'+(a?'<i class="a" style="bottom:0;height:'+pc(a)+'"></i>':'')+(b?'<i class="z" style="bottom:'+pc(a)+';height:'+pc(b)+'"></i>':'')
        +(d.t?'<i class="o" style="bottom:'+pc(d.t)+'"></i>':'')+(n&&!dense?'<em style="bottom:'+pc(n)+'">'+Math.round(n)+'</em>':'')+'</div><div class="la">'+(!o.every||i%o.every===0?nxE(d.s||d.l):'')+'</div></div>'; }).join('')+'</div></div>'; };

/* Occupation et effectif : chaque mois porte son taux en bande (aplat jusqu'au mois en cours, hachure ensuite) ; colonnes reconnues à leur titre, donc
   justes quelle que soit la présentation choisie */
function plOccupation(t,m){ if(t.dataset.pl) return; t.dataset.pl='1'; const M=['janv','févr','mars','avr','mai','juin','juil','août','sept','oct','nov','déc'];
  const an=m.querySelector('.sg-nch button.on'), y=an&&/^\d{4}$/.test(an.textContent.trim())?+an.textContent:new Date().getFullYear(), d=new Date(), ici=d.getFullYear()*12+d.getMonth();
  const col=[...t.querySelectorAll('thead th')].map(th=>M.indexOf(th.textContent.trim().replace('.','').toLowerCase()));
  t.querySelectorAll('thead th').forEach((th,i)=>{ if(col[i]>=0&&y*12+col[i]===ici) th.classList.add('pl-cur'); });
  t.querySelectorAll('tbody tr:not(.tot)').forEach(tr=>[...tr.children].forEach((td,i)=>{ if(!(col[i]>=0)) return; const v=parseFloat(td.textContent.replace(',','.')), k=y*12+col[i];
    td.classList.add('pl-oc'); if(k>ici) td.classList.add('fut'); if(k===ici) td.classList.add('cur'); td.style.setProperty('--o',td.classList.contains('sgocc-nul')||!isFinite(v)?0:Math.max(0,Math.min(120,v))); })); }
/* la page attend ses données avant de se dessiner : on la complète dès que son tableau arrive, tant que l'écran est ouvert */
plApres('nx-occupation',m=>{ const f=()=>{ const t=m.querySelector('#sg-occ-t'); if(t) plTente(()=>plOccupation(t,m)); }; f();
  const o=new MutationObserver(()=>{ if(!VIEW||VIEW.id!=='nx-occupation'){ o.disconnect(); return; } f(); }); o.observe(m,{childList:true,subtree:true}); });
