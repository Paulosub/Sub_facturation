/* ── Feuille d'heures : surfaces des saisies et graduations (lecture seule) ──
   Une matière par projet, tirée de l'encre et du noir (--sh1 à --sh8, modules/heures.css), projets internes en gris (--sh0) ; colonnes de l'agenda
   nommées pour la feuille de style ; heure courante écrite sur son trait. Gestes, contenu et calculs : ceux de sg3_feuille.js, inchangés. */
plTente(()=>{ SGFH_PAL.splice(0,SGFH_PAL.length,...SGFH_PAL.map((_,i)=>'var(--sh'+(i+1)+')')); SGFH_COL.clear();
  const mat=c=>(/^var\(--sh(\d)\)$/.exec(String(c||''))||[])[1]||'0';
  const c0=sgfhCouleurs; sgfhCouleurs=function(){ const R=c0.apply(this,arguments), f=R.c; R.c=id=>'var(--sh'+mat(f(id))+')'; return R; };
  const b0=sgfhBloc; sgfhBloc=function(b,r,D){ const x=b0.apply(this,arguments); plTente(()=>{ b.dataset.sh=r.ISHOLIDAY?'v':mat(D.co.c(r.PROJECT_ID)); }); return x; };
  const h0=sgfhHabiller; sgfhHabiller=function(cal){ const x=h0.apply(this,arguments); plTente(()=>{ const tete=cal.children[0], sc=cal.children[1], g=sc&&sc.firstElementChild; if(!g) return;
      sc.classList.add('pl-ag'); g.style.setProperty('--px',(parseFloat(g.style.height)||1152)/24+'px');
      [...g.children].forEach((c,i)=>{ c.classList.add(c._d?'pl-j':'pl-hr'); const t=tete.children[i]; if(c._d&&t){ c.classList.toggle('off',t.classList.contains('off')); c.classList.toggle('auj',t.classList.contains('auj')); } });
      const n=g.querySelector('.sgfh-now'), d=new Date(); if(n) n.dataset.h=String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0'); }); return x; }; });
/* Administration ▸ Heures et Notes de frais : la page des collaborateurs porte sa classe (feuille modules/heures.css) */
['adm-heures','adm-frais'].forEach(v=>plApres(v,m=>{ const b=m.querySelector('.sgsv-box'); if(b) b.classList.add('pl-admh'); }));
/* fenêtre d'une note de frais : sa classe (listes en colonnes jointives, comme l'inscription d'heures) */
plTente(()=>{ const e0=editCost; editCost=function(){ const n0=document.querySelectorAll('.dlg').length, x=e0.apply(this,arguments), L=document.querySelectorAll('.dlg'); if(L.length>n0) L[L.length-1].classList.add('pl-ndf'); return x; }; });
