/* ── Coûts et chantier (modules/chantier.css) : trois dessins en lecture seule, tirés de ce qui est déjà affiché. Rien n'est lu ni écrit dans la base.
   1. Contrôle des coûts : sous chaque chiffre du bandeau, sa part du devis général révisé, à une échelle commune (hachure = prévu, aplat = engagé, payé, probable) ; colonne « État du coût » : signe de chaque ligne.
   2. Comparatif des offres : colonnes de l'entreprise proposée sur lavis, montant le plus bas de chaque ligne souligné, écart de chaque offre sur une règle centrée sur la proposée.
   3. Estimation ▸ Aperçu : même graphique, à une seule encre, avec le code et le montant de chaque barre (l'export « Enregistrer le diagramme » garde le dessin d'origine). */
plTente(()=>{
  const nb=t=>{ const m=String(t||'').replace(/[’'\s\u00a0\u202f]/g,'').replace('−','-').match(/[-+]?\d+(?:\.\d+)?/); return m?parseFloat(m[0]):NaN; };
  const poser=(el,cls,cle,html)=>{ let i=el.querySelector(':scope>.'+cls); if(!i){ i=document.createElement('i'); i.className=cls; i.setAttribute('aria-hidden','true'); if(cls==='ch-j') i.title='Part du devis général révisé (trait : devis général révisé)'; el.append(i); } if(i._cle!==cle){ i._cle=cle; i.innerHTML=html; } };

  /* 1. bandeau du contrôle des coûts */
  const CC=[['Devis général','p'],['Variation','v'],['DG révisé','p'],['Contrats','f'],['Paiements','f'],['Coût probable','f'],['État du coût','e']];
  function coco(kp){ const C=[...kp.children], v={}, k=C.map(c=>{ const l=(c.querySelector('.l')||{}).textContent||'', x=CC.find(y=>l.startsWith(y[0])); if(x) v[x[0]]=nb((c.querySelector('.v')||{}).textContent); return x; });
    const dg=v['Devis général']||0, dr=v['DG révisé']||0, cp=v['Coût probable']||0, max=Math.max(dg,dr,cp,v.Contrats||0,v.Paiements||0); if(!(max>0)||!dr) return;
    const p=x=>Math.max(0,Math.min(100,100*x/max)).toFixed(2);
    C.forEach((c,i)=>{ if(!k[i]) return; const [n,s]=k[i]; let a=0,b=v[n]||0; if(s==='v'){ a=Math.min(dg,dr); b=Math.max(dg,dr); } if(s==='e'){ a=Math.min(cp,dr); b=Math.max(cp,dr); }
      poser(c,'ch-j',s+p(a)+'|'+p(b)+'|'+p(dr),'<b class="j'+s+'" style="left:'+p(a)+'%;width:'+Math.max(b>a?.8:0,p(b)-p(a)).toFixed(2)+'%"></b>'+(s==='f'||s==='e'?'<u style="left:'+p(dr)+'%"></u>':'')); }); }

  function etat(t){ const H=[...t.querySelectorAll('thead tr:last-child th')], i=H.findIndex(h=>/^[ÉE]tat du co/.test(h.textContent.trim())); if(i<0) return;
    t.querySelectorAll('tbody tr,tfoot tr').forEach(r=>{ if(r.cells.length!==H.length) return; const v=nb(r.cells[i].textContent); r.cells[i].classList.toggle('ch-dep',v>0); r.cells[i].classList.toggle('ch-eco',v<0); }); }

  /* 2. comparatif des offres en colonnes, classement au pied */
  function comparatif(t){ const E=[...t.querySelectorAll('thead th.sgcp-e')], n=E.length; if(!n) return; const n0=t.querySelectorAll('thead tr.sgcp-h1 th[rowspan]').length, pr=E.findIndex(e=>e.querySelector('.svc-prop'));
    t.querySelectorAll('thead tr.sgcp-h2 th').forEach((h,i)=>h.classList.toggle('ch-prop',i>>1===pr));
    t.querySelectorAll('tbody tr').forEach(r=>{ const c=r.cells; if(c.length!==n0+2*n) return; const v=E.map((_,j)=>nb(c[n0+2*j+1].textContent)), ok=v.filter(x=>x>0), min=Math.min(...ok), u=ok.length>1&&min<Math.max(...ok)&&!r.classList.contains('sgct-gris');
      E.forEach((_,j)=>{ const a=c[n0+2*j], b=c[n0+2*j+1]; a.classList.toggle('ch-prop',j===pr); b.classList.toggle('ch-prop',j===pr); b.classList.toggle('ch-min',u&&v[j]===min); }); }); }
  function classement(t){ const L=[...t.tBodies[0].rows].map(r=>[r.cells[r.cells.length-1],nb(r.cells[r.cells.length-1].textContent)]).filter(x=>x[1]>0); if(L.length<2) return; const R=Math.max(5,...L.map(x=>Math.abs(x[1]-100)))*1.08;
    L.forEach(([c,e])=>{ const d=50*(e-100)/R, a=d<0?50+d:50; poser(c,'ch-ec',a.toFixed(1)+'|'+d.toFixed(1),'<b style="left:'+a.toFixed(1)+'%;width:'+Math.abs(d).toFixed(1)+'%"></b>'); }); }

  let att=0; const maj=()=>{ att=0; plTente(()=>{ const m=document.getElementById('main'); if(!m) return; const kp=m.querySelector('.sgce-kp'); if(kp) coco(kp); m.querySelectorAll('table.sgce-t').forEach(etat);
    m.querySelectorAll('.svd-tb.sgcp-cl').forEach(comparatif); m.querySelectorAll('.sgsm-tot table.g').forEach(t=>{ const h=t.tHead&&t.tHead.rows[0]; if(h&&/cart/.test(h.cells[h.cells.length-1].textContent)) classement(t); }); }); };
  new MutationObserver(()=>{ if(!att&&document.querySelector('#main :is(.sgce-kp,.sgsm-ed)')) att=requestAnimationFrame(maj); }).observe(document.getElementById('main'),{childList:true,subtree:true,characterData:true});

  /* 3. graphique de l'estimation */
  if(typeof ecaChart==='function'){ const c0=ecaChart; ecaChart=function(el,c,yLabel){ const r=c0.apply(this,arguments); plTente(()=>{ if(!el||!el._svg||!c||!c.S||!c.S.length||c.S.some(s=>(+s[1]||0)<0)) return;
    const W=Math.max(520,el.clientWidth-48||760), H=236, S=c.S, n=S.length, x0=8, yb=H-44, h0=yb-30, max=Math.max(1,...S.map(s=>+s[1]||0)), pas=Math.min(150,(W-x0)/n), lg=Math.min(58,pas*.56), court=n>3, tot=S.reduce((a,s)=>a+(+s[1]||0),0), pc=yLabel!=='%';
    let s=''; S.forEach(([nom,v],i)=>{ v=+v||0; const x=x0+pas*i, h=Math.max(v?1:0,h0*v/max), k=court?String(nom).split(' ')[0]:nom;
      s+='<g><title>'+nxE(nom)+' : '+num(v)+'</title><rect x="'+x+'" y="'+(yb-h)+'" width="'+lg+'" height="'+h+'" fill="url(#ch-hach)" stroke="var(--p-enc)"/>'
        +'<text x="'+x+'" y="'+(yb-h-7)+'">'+num(v,0)+'</text><text class="c" x="'+x+'" y="'+(yb+17)+'">'+nxE(k)+'</text>'+(pc&&tot?'<text class="g" x="'+x+'" y="'+(yb+33)+'">'+(100*v/tot).toFixed(1)+' %</text>':'')+'</g>'; });
    el.innerHTML='<div class="ch-gt">'+nxE(c.title||'')+'</div><svg class="ch-g" viewBox="0 0 '+W+' '+H+'" width="'+W+'" height="'+H+'"><defs><pattern id="ch-hach" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V5" stroke="var(--p-enc)" stroke-width="1.6"/></pattern></defs>'
      +s+'<path d="M0 '+yb+'H'+W+'" stroke="var(--p-enc)"/></svg>'+(court&&S.some(x=>/\s/.test(String(x[0]).trim()))?'<div class="ch-gl">'+S.map(x=>'<span>'+nxE(x[0])+'</span>').join('')+'</div>':''); }); return r; }; }
});
