/* ═══ 23. Annuaire : données, coordonnées, notes, catégories, menus et actions d'un contact ═════════════════════════════════════════════
   Servent au tableau dépliant de l'Annuaire (bloc 70, sg3_annuaire_liste.js, 24.12.2026), qui remplace la fiche pleine page et sa liste escamotable du
   21.10.2026. Mêmes fonctions et mêmes droits que l'écran d'origine du moteur (editOwner, editContact, bankDlg, delOwner, delContact, ownerInfo, pickOwner,
   addToGroup, pickProps… ; ch08aCan contactNew / contactEdit / contactDelete / contactExport et profil « contacts : écriture »).
   État : SGA (contact choisi, recherche de la séance, entités masquées montrées). */
const SGA={id:nxLS.get('sg3_annu_id',null),q:'',hid:false};
const SGA_TYPES=[['tous','Tous','contacts',()=>true],['societe','Sociétés','building',o=>+o.TYPECODE===0],['personne','Personnes','person',o=>+o.TYPECODE===1],['autres','Autres','users',o=>+o.TYPECODE>1]];
const SGA_ICO_T=['building','person','home','group','users'];   /* icônes de OWNER_T : Société, Personne, Famille, Communauté, Association */
const sgaNorm=s=>String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
function sgaPeut(k){ try{ if(typeof ch08aCan==='function'&&!ch08aCan(k)) return false; }catch(_){}
  try{ if(k!=='contactExport'&&typeof sgDroit==='function'&&!sgDroit('contacts','ecriture')) return false; }catch(_){} return true; }
/* index de la base : adresses par entité, adresses rattachées à une entité (personnes d'une société…), rôles et projets par entité */
function sgaIndex(){ const byO=new Map(), byC=new Map(), rel=new Map(), roles=new Map(), prj=new Map(), hay=new Map(), push=(m,k,v)=>(m.get(k)||m.set(k,[]).get(k)).push(v), add=(m,k,v)=>(m.get(k)||m.set(k,new Set()).get(k)).add(v);
  DS.all('contact').forEach(c=>{ const k=String(c.CONTACTOWNER_ID); byC.set(String(c.ID),c); push(byO,k,c); if(c.CONTACTRELATION_ID!=null&&String(c.CONTACTRELATION_ID)!==k) push(rel,String(c.CONTACTRELATION_ID),c); });
  DS.all('projectmember').forEach(m=>{ const c=byC.get(String(m.CONTACT_ID)); if(!c) return; const r=teamRole(m.TEAMROLECODE);
    [String(c.CONTACTOWNER_ID),...(c.CONTACTRELATION_ID!=null?[String(c.CONTACTRELATION_ID)]:[])].forEach(k=>{ if(r) add(roles,k,r); add(prj,k,String(m.PROJECT_ID)); }); });
  return {byO,byC,rel,roles,prj,hay}; }
const sgaNom=o=>ownerName(o)||'(sans nom)';
const sgaTri=o=>sgaNorm(+o.TYPECODE===1?[o.NAME1,o.NAME2].filter(Boolean).join(' '):ownerName(o)).replace(/^[^a-z0-9]+/,'');
const sgaLettre=o=>{ const c=sgaTri(o).charAt(0).toUpperCase(); return /[A-Z]/.test(c)?c:'#'; };
const sgaMono=o=>{ if(+o.TYPECODE===1) return nxIni([o.NAME2,o.NAME1].filter(Boolean).join(' '));
  const w=String(ownerName(o)).split(/[\s\-–/&,.()']+/).filter(x=>x&&/^[\p{L}\d]/u.test(x)&&!/^(sa|sàrl|sarl|ag|gmbh|de|du|des|la|le|les|l|d|et|und|en|à)$/i.test(x));
  return (w.length?w[0][0]+(w[1]?w[1][0]:(w[0][1]||'')):'?').toUpperCase(); };
/* adresses d'une entité : visibles d'abord, propres avant rattachées, principale (type 0) en tête */
const sgaAdrs=(ix,o)=>(ix.byO.get(String(o.ID))||[]).slice().sort((a,b)=>(+a.ISHIDDEN||0)-(+b.ISHIDDEN||0)||(a.CONTACTRELATION_ID!=null?1:0)-(b.CONTACTRELATION_ID!=null?1:0)||(+a.ADDRESSTYPECODE||0)-(+b.ADDRESSTYPECODE||0)||cmp(a.ID,b.ID));
const sgaCfc=(ix,o)=>[...new Set((ix.byO.get(String(o.ID))||[]).map(c=>c.BKP).filter(Boolean))];
const sgaRoles=(ix,o)=>[...(ix.roles.get(String(o.ID))||[])];
function sgaHay(ix,o){ const k=String(o.ID); let s=ix.hay.get(k); if(s!=null) return s; const cs=ix.byO.get(k)||[];
  s=sgaNorm([ownerName(o),o.NAME1,o.NAME2,o.UID,...cs.flatMap(c=>[c.NAME1,c.NAME2,c.NAME3,c.STREET,c.POSTALCODE,c.LOCATION,c.BKP,c.EMAIL1,c.COMPANYROLE,c.PROFESSION]),
    ...(ix.rel.get(k)||[]).map(c=>ownerName(DS.get('contactowner',c.CONTACTOWNER_ID)))].filter(Boolean).join(' ')); ix.hay.set(k,s); return s; }
/* ce que montre la fiche */
const sgaPersonnes=(ix,o)=>(ix.rel.get(String(o.ID))||[]).map(c=>({c,o:DS.get('contactowner',c.CONTACTOWNER_ID)})).filter(x=>x.o&&(SGA.hid||!+x.o.ISHIDDEN)).sort((a,b)=>sgaTri(a.o).localeCompare(sgaTri(b.o),'fr'));
function sgaProjets(ix,o){ const own=new Set((ix.byO.get(String(o.ID))||[]).map(c=>String(c.ID))), via=new Map((ix.rel.get(String(o.ID))||[]).map(c=>[String(c.ID),c])), out=new Map();
  DS.all('projectmember').forEach(m=>{ const k=String(m.CONTACT_ID); if(!own.has(k)&&!via.has(k)) return; const p=DS.get('project',m.PROJECT_ID); if(!p) return;
    const e=out.get(String(p.ID))||{p,r:new Set(),bkp:new Set(),fn:new Set(),via:new Set()}; out.set(String(p.ID),e); const r=teamRole(m.TEAMROLECODE);
    if(r) e.r.add(r); if(m.BKP) e.bkp.add(m.BKP); if(m.PROJECTROLE) e.fn.add(m.PROJECTROLE); if(m.PROJECTDIVISION) e.fn.add(m.PROJECTDIVISION);
    if(via.has(k)) e.via.add(ownerName(DS.get('contactowner',via.get(k).CONTACTOWNER_ID))); });
  return [...out.values()].sort((a,b)=>String(b.p.NUMBER||'').localeCompare(String(a.p.NUMBER||''),'fr',{numeric:true})); }
const sgaSoum=cs=>cs.flatMap(c=>DS.by('projecttenderer','CONTACT_ID',c.ID)).map(t=>({t,p:DS.get('project',t.PROJECT_ID)})).filter(x=>x.p).sort((a,b)=>String(b.p.NUMBER||'').localeCompare(String(a.p.NUMBER||''),'fr',{numeric:true}));
const sgaNotes=cs=>cs.flatMap(c=>DS.by('contactnote','CONTACT_ID',c.ID).filter(n=>+n.ISPUBLIC||n.OWNER===ME.id).map(n=>({n,c}))).sort((a,b)=>cmp(b.n.CHANGEDDATE,a.n.CHANGEDDATE));
const sgaProps=cs=>cs.flatMap(c=>contactProps(c).map(p=>({p,c})));
const sgaAdrLib=c=>(ADR_T[c.ADDRESSTYPECODE]||'Adresse')+(c.LOCATION?' · '+c.LOCATION:'');
function sgaTelHref(c,i){ const n=nxPhone(c,i); if(!n) return ''; const d=n.replace(/[^\d+]/g,''), cc=String(c['PHONECOUNTRY'+i]||'').replace(/\D/g,''); return 'tel:'+(cc&&!d.startsWith('+')?'+'+cc+d.replace(/^0/,''):d); }
const sgaCarte=c=>'https://map.search.ch/'+encodeURIComponent([c.STREET,locality(c)].filter(Boolean).join(', '));
const sgaWeb=u=>/^https?:/i.test(u)?u:'https://'+u;
const sgaAv=o=>+o.TYPECODE===1?'<span class="sga-av p">'+nxE(sgaMono(o))+'</span>':'<span class="sga-av">'+nxE(sgaMono(o))+'</span>';
function sgaCoord(c,o,court){ if(!c) return '<div class="nx-empty">Aucune adresse.'+(sgaPeut('contactNew')?' <a class="sga-lien" data-fn="nadr">Ajouter une adresse</a>':'')+'</div>';
  const rel=c.CONTACTRELATION_ID!=null&&String(c.CONTACTRELATION_ID)!==String(c.CONTACTOWNER_ID)?DS.get('contactowner',c.CONTACTRELATION_ID):null, L=adrLines(c);
  const lignes=[['phone','Téléphone',nxPhone(c,1),sgaTelHref(c,1)],['phone','Mobile',nxPhone(c,2),sgaTelHref(c,2)],['print','Fax',nxPhone(c,3),''],['mail','Courriel',c.EMAIL1,c.EMAIL1?'mailto:'+c.EMAIL1:''],
    ['share','Site internet',c.INTERNET,c.INTERNET?sgaWeb(c.INTERNET):''],['person','Fonction',c.COMPANYROLE||c.PROFESSION,''],['ruler','CFC',c.BKP,''],['info','Remarque',court?'':c.REMARK,'']].filter(x=>x[2]);
  return '<div class="sga-adr"><span class="h">'+nxE(ADR_T[c.ADDRESSTYPECODE]||'Adresse')+(rel?' · rattachée à <a class="sga-lien" data-ref="c:'+nxE(rel.ID)+'">'+nxE(ownerName(rel))+'</a>':'')+(+c.ISHIDDEN?' · <span class="nx-tag urg">masquée</span>':'')+'</span>'
    +'<div class="a">'+(L.length?L.map((x,i)=>i===0?'<b>'+nxE(x)+'</b>':nxE(x)).join('<br>'):'—')+'</div>'+(c.STREET||c.LOCATION?'<button class="sga-c" data-fn="lien" data-href="'+nxE(sgaCarte(c))+'">'+nxSvg('map')+'Voir sur la carte</button>':'')+'</div>'
    +lignes.map(([i,t,v,href])=>'<div class="sga-co">'+nxSvg(i)+'<em>'+nxE(t)+'</em>'+(href?'<a data-fn="lien" data-href="'+nxE(href)+'">'+nxE(v)+'</a>':'<span>'+nxE(v)+'</span>')+'</div>').join(''); }
function sgaNotesHtml(notes,max){ const L=max?notes.slice(0,max):notes; if(!L.length) return '<div class="nx-empty">Aucune note.</div>'; const ed=sgaPeut('contactEdit');
  return L.map(({n,c})=>'<div class="sga-note"><div><b>'+nxE(n.SUBJECT||'Note')+'</b>'+(n.CONTENT?'<br>'+nxE(n.CONTENT).replace(/\n/g,'<br>'):'')+'</div>'
    +(ed&&!max?'<span class="sga-ic"><button data-fn="note-mod" data-id="'+nxE(n.ID)+'" title="Modifier la note">'+nxSvg('edit')+'</button><button data-fn="note-sup" data-id="'+nxE(n.ID)+'" title="Supprimer la note">'+nxSvg('trash')+'</button></span>':'<span></span>')
    +'<small>'+nxE([n.OWNER,dfrT(n.CHANGEDDATE),+n.ISPUBLIC?'':'privée',sgaAdrLib(c)].filter(Boolean).join(' · '))+'</small></div>').join(''); }
function sgaTagsHtml(props,modif){ if(!props.length) return '<div class="nx-empty">Aucune catégorie.</div>'; const G=new Map();
  props.forEach(({p,c})=>{ const g=nm(propGroup(p))||'Catégories'; (G.get(g)||G.set(g,[]).get(g)).push({p,c}); });
  return [...G].map(([g,L])=>'<div class="sga-grp">'+nxE(g)+'</div><div class="sga-tags">'+L.map(({p,c})=>'<span class="nx-tag" title="'+nxE(sgaAdrLib(c))+'">'+nxE(nm(p))
    +(modif?'<button data-fn="cat-sup" data-id="'+nxE(c.ID)+'" data-p="'+nxE(p.ID)+'" title="Retirer la catégorie">×</button>':'')+'</span>').join('')+'</div>').join(''); }
/* ── menus : sections, icônes, raccourcis ; mêmes fermetures que les autres menus (clic dehors, Échap, défilement) ── */
function sgaMenu(anc,sections,pos){ closeMenus(); const m=h('div',{class:'menu sg-cmenu sga-menu',role:'menu'}); let dernier=null;
  sections.filter(Boolean).forEach(s=>{ if(s==='-'){ if(dernier&&dernier!=='-'){ m.append(h('hr')); dernier='-'; } return; } const L=(s.items||[]).filter(Boolean); if(!L.length) return;
    if(s.s) m.append(h('div',{class:'s'},s.s));
    L.forEach(it=>{ const d=h('div',{class:'i'+(it.danger?' d':'')+(it.dis?' dis':''),role:'menuitem'}); d.innerHTML=nxSvg(it.ico||'arrow')+'<span>'+nxE(it.t)+'</span><kbd>'+nxE(it.k||'')+'</kbd>';
      if(!it.dis) d.onclick=()=>{ closeMenus(); try{ const r=it.fn&&it.fn(); if(r&&typeof r.catch==='function') r.catch(e=>{ console.error(e); toast('✗ '+((e&&e.message)||e),true); }); }catch(e){ console.error(e); toast('✗ '+((e&&e.message)||e),true); } };
      m.append(d); }); dernier='i'; });
  if(m.lastChild&&m.lastChild.tagName==='HR') m.lastChild.remove(); if(!m.children.length) return null; document.body.append(m);
  if(pos) sgMenuPlacer(m,pos.x,pos.y); else { const r=anc.getBoundingClientRect(); sgMenuPlacer(m,Math.max(8,r.right-m.offsetWidth),r.bottom+4); }
  setTimeout(()=>document.addEventListener('mousedown',_mclose),0); return m; }
function sgaSections(o,ix,ouvrir){ const cs=sgaAdrs(ix,o), c0=cs[0]||null, nw=sgaPeut('contactNew'), ed=sgaPeut('contactEdit'), del=sgaPeut('contactDelete');
  return [ouvrir?{items:[{ico:'arrow',t:ouvrir.t,fn:ouvrir.fn},ed&&{ico:'edit',t:'Modifier l’entité…',fn:()=>editOwner(o,o.TYPECODE)}]}:null,ouvrir?'-':null,
    {s:'Coordonnées',items:[nw&&{ico:'plus',t:'Nouvelle adresse',fn:()=>editContact(null,o,null)},nw&&{ico:'person',t:'Rattacher une personne ou une entité',fn:()=>sgaRattacher(o)},
      ed&&(typeof sgBancaireVisible!=='function'||sgBancaireVisible())&&{ico:'wallet',t:'Coordonnées bancaires…',fn:()=>bankDlg(o)},c0&&{ico:'dup',t:'Copier l’adresse',fn:()=>ctCopy(adrLines(c0).join('\n'),'Adresse copiée.')}]},
    {s:'Classer',items:[c0&&ed&&{ico:'star',t:'Ajouter l’adresse à « Mes favoris »',fn:()=>addToGroup(favGroup(true),[c0])},c0&&ed&&{ico:'mail',t:'Ajouter à une liste de diffusion…',fn:()=>pickGroup(g=>addToGroup(g,[c0]))},
      c0&&ed&&{ico:'tag',t:'Catégories…',fn:()=>sgaChoisirAdr(cs,'Catégories : adresse',c=>pickProps(ps=>addProps([c],ps)))}]},
    {s:'Afficher',items:[{ico:'ruler',t:'CFC de toutes les adresses',fn:()=>ownerInfo(o,'CFC')},{ico:'list',t:'Propriétés de toutes les adresses',fn:()=>ownerInfo(o,'Propriétés')},
      {ico:'folder',t:'Projets comme intervenant',fn:()=>ownerInfo(o,'Intervenants')}]},
    '-',{items:[{ico:'print',t:'Imprimer la fiche',fn:()=>sgaImprimer(o)}]},'-',
    {items:[ed&&{ico:'eyeoff',t:+o.ISHIDDEN?'Réafficher dans les listes':'Masquer dans les listes',fn:()=>DS.save('contactowner',{...o,ISHIDDEN:+o.ISHIDDEN?0:1})},
      del&&{ico:'trash',t:'Supprimer l’entité…',danger:1,fn:()=>delOwner(o)}]}]; }
const sgaNouveau=anc=>sgaMenu(anc,[{s:'Nouveau contact',items:OWNER_T.map((t,i)=>({ico:SGA_ICO_T[i]||'plus',t,fn:()=>editOwner(null,i,(e,isNew)=>{ SGA.id=String(e.ID); if(isNew) editContact(null,e,null); sgaOuvrir(e.ID); })}))}]);
/* « Fonctions ▾ » de l'Annuaire : L = contacts affichés, masques() = montrer ou non les entités masquées */
function sgaMenuListe(anc,L,masques){ const exp=sgaPeut('contactExport'), t=v=>String(v).replace(/[\t\n]+/g,' ');
  sgaMenu(anc,[{s:'Liste',items:[{ico:'eyeoff',t:SGA.hid?'Ne plus montrer les entités masquées':'Montrer les entités masquées',fn:masques},exp&&{ico:'export',t:'Exporter les contacts affichés (CSV)',dis:!L.length,fn:()=>sgaCsv(L.map(x=>x.o))},
    exp&&{ico:'dup',t:'Copier le tableau',dis:!L.length,fn:()=>{ const c=sgtabCols('annuaire'); ctCopy([c.map(x=>x.t)].concat(L.map(x=>sgtabTexte(c,x))).map(l=>l.map(t).join('\t')).join('\n'),'Tableau copié (à coller dans un tableur).'); }},{ico:'list',t:'Liste des adresses',fn:()=>go('adr-liste')}]}]); }
/* actions de la fiche */
function sgaRattacher(o){ pickOwner(ownerName(o,true)+' : rattacher une personne ou une entité',e=>editContact(null,e,o)); }
function sgaChoisirAdr(cs,titre,fn){ if(cs.length<2){ if(cs[0]) fn(cs[0]); return; } const s=h('select',{class:'inp'},...cs.map((c,i)=>h('option',{value:i},sgaAdrLib(c)+(adrLines(c)[1]?' — '+adrLines(c)[1]:''))));
  dialog({title:titre,body:h('div',{class:'form',style:{gridTemplateColumns:'max-content 1fr',minWidth:'420px'}},h('label',{},'Adresse'),s),buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:()=>{ fn(cs[+s.value]); }}]}); }
function sgaNote(n,c){ const v=n?{...n}:{ID:null,CONTACT_ID:c.ID,OWNER:ME.id,ISPUBLIC:1,CHANGEDDATE:today()};
  const s=h('input',{class:'inp',value:v.SUBJECT||''}), t=h('textarea',{class:'inp',rows:8},v.CONTENT||''), pub=h('input',{type:'checkbox',checked:!!+v.ISPUBLIC||null});
  dialog({title:n?'Modifier la note':'Nouvelle note',body:h('div',{class:'form',style:{gridTemplateColumns:'max-content 1fr',minWidth:'520px'}},h('label',{},'Concerne'),s,h('label',{},'Texte'),t,h('label',{},'Publique'),h('label',{style:{textAlign:'left'}},pub,' visible par tous')),
    buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:()=>{ Object.assign(v,{SUBJECT:s.value.trim(),CONTENT:t.value,ISPUBLIC:pub.checked?1:0,CHANGEDDATE:today()}); return DS.save('contactnote',v); }}]}); }
function sgaImprimer(o){ const ix=sgaIndex(), cs=sgaAdrs(ix,o), pers=sgaPersonnes(ix,o), prj=sgaProjets(ix,o), E=nxE;
  const adr=c=>'<p><b>'+E(ADR_T[c.ADDRESSTYPECODE]||'Adresse')+'</b><br>'+adrLines(c).map(E).join('<br>')+[['Tél.',nxPhone(c,1)],['Mobile',nxPhone(c,2)],['Courriel',c.EMAIL1],['Site',c.INTERNET],['CFC',c.BKP]].filter(x=>x[1]).map(x=>'<br>'+x[0]+' '+E(x[1])).join('')+'</p>';
  const corps='<h1>'+E(sgaNom(o).toUpperCase())+'</h1><div class="date">'+E([OWNER_T[o.TYPECODE],o.UID?'IDE '+o.UID:''].filter(Boolean).join(' · ').toUpperCase())+'</div>'
    +'<h2>COORDONNÉES</h2>'+(cs.map(adr).join('')||'<p>—</p>')
    +(pers.length?'<h2>PERSONNES</h2><table><tr><th>Nom</th><th>Fonction</th><th>Téléphone</th><th>Courriel</th></tr>'+pers.map(x=>'<tr><td>'+E(sgaNom(x.o))+'</td><td>'+E(x.c.COMPANYROLE||x.c.PROFESSION||'')+'</td><td>'+E(nxPhone(x.c,1)||nxPhone(x.c,2))+'</td><td>'+E(x.c.EMAIL1||'')+'</td></tr>').join('')+'</table>':'')
    +(prj.length?'<h2>PROJETS</h2><table><tr><th>N°</th><th>Projet</th><th>Rôle</th><th>État</th></tr>'+prj.map(x=>'<tr><td>'+E(x.p.NUMBER||'')+'</td><td>'+E(x.p.TITLE||'')+'</td><td>'+E([...x.r].join(', '))+'</td><td>'+E(projState(x.p))+'</td></tr>').join('')+'</table>':'');
  sgDocOuvrir('Fiche contact — '+sgaNom(o),corps,'Fiche contact '+sgaNom(o)+'.html'); }
function sgaCsv(L){ const ix=sgaIndex(), q=v=>'"'+sgCsvSur(v).replace(/"/g,'""')+'"';
  const rows=[['Nom','Type','Rue','NPA','Localité','Téléphone','Mobile','Courriel','Site internet','CFC','Rôles','Projets']].concat(L.map(o=>{ const c=sgaAdrs(ix,o)[0]||{};
    return [sgaNom(o),OWNER_T[o.TYPECODE]||'',c.STREET,c.POSTALCODE,c.LOCATION,nxPhone(c,1),nxPhone(c,2),c.EMAIL1,c.INTERNET,sgaCfc(ix,o).join(' '),sgaRoles(ix,o).join(', '),(ix.prj.get(String(o.ID))||new Set()).size]; }));
  const b=new Blob(['﻿'+rows.map(r=>r.map(q).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}), a=h('a',{href:URL.createObjectURL(b),download:'Annuaire_'+today()+'.csv'});
  document.body.append(a); a.click(); a.remove(); toast(L.length+' contact'+(L.length>1?'s exportés.':' exporté.')); }
/* fiche d'un contact, d'où qu'on vienne : l'Annuaire, ce contact déplié (nouvelle entrée d'historique) */
function sgaOuvrir(id){ SGA.id=String(id); nxLS.set('sg3_annu_id',SGA.id); go('adr-entites',SGA.id); }
/* clic dans une ligne ou une fiche : lien, contact ou projet, action (data-fn) sur l'entité o */
function sgaClic(e,o){ const b=e.target.closest('[data-fn],[data-ref]'); if(!b||b.disabled) return; const f=b.dataset.fn, ix=()=>sgaIndex(), cs=()=>o?sgaAdrs(ix(),o):[], adr=()=>DS.get('contact',b.dataset.id);
  if(!f&&b.dataset.ref){ const [k,id]=String(b.dataset.ref).split(':'); if(k==='c') sgaOuvrir(id); else nxOpenRef(b.dataset.ref); return; }
  if(f==='lien'){ e.preventDefault(); const u=String(b.dataset.href||''); if(/^https?:\/\//i.test(u)) window.open(u,'_blank','noopener,noreferrer'); else if(/^(mailto|tel):/i.test(u)) location.href=u; }   /* aucun autre schéma (javascript:…) */
  else if(!o) return;
  else if(f==='pin'){ const on=nxTogglePin('c',o.ID); b.classList.toggle('on',on); try{ sgSide(); }catch(_){} }
  else if(f==='modifier') editOwner(o,o.TYPECODE); else if(f==='plus') sgaMenu(b,sgaSections(o,ix()));
  else if(f==='nadr') editContact(null,o,null); else if(f==='lier') sgaRattacher(o);
  else if(f==='npers') editOwner(null,1,(e,isNew)=>{ if(isNew) editContact(null,e,o); });   /* nouvelle personne rattachée : la fiche de l'entité reste ouverte */
  else if(f==='adr-mod'&&adr()) editContact(adr()); else if(f==='adr-sup'&&adr()) delContact(adr());
  else if(f==='adr-copie'&&adr()) ctCopy(adrLines(adr()).join('\n'),'Adresse copiée.'); else if(f==='adr-fav'&&adr()) addToGroup(favGroup(true),[adr()]);
  else if(f==='adr-liste'&&adr()) pickGroup(g=>addToGroup(g,[adr()]));
  else if(f==='adr-plus'&&adr()){ const c=adr(), ed=sgaPeut('contactEdit'); sgaMenu(b,[{s:sgaAdrLib(c),items:[ed&&{ico:'star',t:'Ajouter à « Mes favoris »',fn:()=>addToGroup(favGroup(true),[c])},ed&&{ico:'mail',t:'Ajouter à une liste de diffusion…',fn:()=>pickGroup(g=>addToGroup(g,[c]))}]},'-',{items:[sgaPeut('contactDelete')&&{ico:'trash',t:'Supprimer l’adresse…',danger:1,fn:()=>delContact(c)}]}]); }
  else if(f==='cat-ajout') sgaChoisirAdr(cs(),'Catégories : adresse',c=>pickProps(ps=>addProps([c],ps)));
  else if(f==='cat-sup') DS.commit([{t:'contact_property',id:b.dataset.id+'-'+b.dataset.p,val:null}]);
  else if(f==='note-nouv') sgaChoisirAdr(cs(),'Nouvelle note : adresse',c=>sgaNote(null,c));
  else if(f==='note-mod'){ const n=DS.get('contactnote',b.dataset.id); if(n) sgaNote(n,DS.get('contact',n.CONTACT_ID)); }
  else if(f==='note-sup'){ const n=DS.get('contactnote',b.dataset.id); if(n) confirmDlg('Supprimer cette note ?','Supprimer').then(ok=>{ if(ok) DS.del('contactnote',n.ID); }); } }
const SGA_TABLES=['contactowner','contact','projectmember','contact_property','contactnote','projecttenderer','property','staff'];
