/* ═══ 66. Fenêtres des tâches au graphisme de l'app (14.12.2026) ══════════════════════════════════════════════════════════════════════════
   Paulo (fenêtres « Sélection des tâches » et « Nouveau » annotées) : « changer le visuel pour adapter à l'app visuellement, graphiquement »,
   puis, le même jour : « supprimer la première fenêtre, garder la deuxième » — « Nouvelle tâche » ouvre directement la saisie (le catalogue
   de tâches types reste dans la base et dans DeltaSub.html). Les fenêtres restent celles du moteur (ptEditFull, ptEditReduced, ptEditCourt) : mêmes champs, mêmes règles, mêmes droits,
   mêmes boutons et mêmes gestionnaires. Elles sont habillées comme la saisie d'heures (bloc 28) : en-tête jaune pâle au numéro du projet, filet
   noir, sections numérotées (1 Tâche, 2 Suivi, 3 Attribution, 4 Notes) à libellés au-dessus des champs. Les éléments du moteur sont déplacés
   tels quels ; le titre de la fenêtre est déplacé dans l'en-tête (les libellés ne sont jamais mis en capitales : les tests les lisent).
   DeltaSub.html seul garde les fenêtres d'origine. Styles en fin de sg3.css (`sgpt-*`). ═══ */
const sgptDerniere=n0=>{ const L=document.querySelectorAll('.dlg'); return L.length>n0?L[L.length-1]:null; };
/* en-tête jaune : grand numéro du projet (ou « — »), titre de la fenêtre, désignation et ligne d'information */
function sgptEntete(dlg,p,info){ const tt=dlg.querySelector(':scope>.tt');
  const no=h('span',{class:'sgpt-no'}), ds=h('div',{class:'sgpt-ds'}), inf=h('div',{class:'sgpt-inf'},info||'');
  const maj=x=>{ no.textContent=x?x.NUMBER||'—':'—'; no.title=x?x.TITLE||'':''; ds.textContent=x?x.TITLE||'':'Projet à choisir'; };
  maj(p); const txt=h('div',{class:'sgpt-qui'},tt||h('b',{},''),ds,inf);
  return {el:h('div',{class:'sgpt-ent'},no,txt),maj,inf}; }
const sgptSec=(n,t,...k)=>h('section',{class:'sgpt-s'},h('div',{class:'sgpt-h'},h('span',{class:'no'},n),h('b',{},t)),...k);
const sgptCh=(lib,el,cls)=>h('div',{class:'sgpt-c'+(cls?' '+cls:'')},h('span',{class:'lb'},lib||''),el);

/* formulaire d'une tâche (formRows : libellé | champ) → en-tête + sections */
function sgptHabiller(dlg,opt){ const bd=dlg.querySelector('.bd'), body=bd&&bd.firstElementChild; if(!body||body.querySelector('.sgpt')||dlg.classList.contains('sgpt-dlg')) return;
  const form=body.querySelector(':scope>.form'); if(!form) return;
  const M={}, K=[]; { const fc=[...form.children]; for(let i=0;i+1<fc.length;i+=2){ const l=fc[i].textContent.trim(), c=fc[i+1]; if(l) M[l]=c; else K.push(c); } }
  const sansLib=re=>K.find(c=>re.test(c.textContent));
  const urg=sansLib(/Urgent/), regle=sansLib(/Réglé/), autorise=sansLib(/peut la régler/);
  const projet=M['Projet'], prjSel=projet&&projet.tagName==='SELECT'?projet:null;
  const lecture=body.querySelector('.pt-lecture');
  let p=opt&&opt.p||null; const info=[];
  if(M['Création']) info.push('créée par '+M['Création'].textContent.trim());
  if(M['Affaire']&&!p) p=DS.all('project').find(x=>ptProj(x)===M['Affaire'].textContent.trim())||null;
  const E=sgptEntete(dlg,p,info.join(' · '));
  if(prjSel) prjSel.addEventListener('change',()=>E.maj(DS.get('project',+prjSel.value||null)));
  dlg.classList.add('sgpt-dlg');
  const nb=h('div',{class:'sgpt'},E.el,lecture||''); let n=0; const sec=(t,...k)=>{ const x=k.filter(Boolean); if(x.length) nb.append(sgptSec(String(++n),t,...x)); };
  /* 1 Tâche */
  sec('Tâche',projet&&sgptCh('Projet',projet,'full'),M['Concerne']&&sgptCh('Concerne',M['Concerne'],'full'),M['Description']&&sgptCh('Description',M['Description'],'full'));
  /* 2 Suivi */
  const g=h('div',{class:'sgpt-g'});
  if(M['Statut']) g.append(sgptCh('Statut',M['Statut']));
  if(M['Priorité']) g.append(sgptCh('Priorité',M['Priorité']));
  if(M['Délai']) g.append(sgptCh('Délai',M['Délai']));
  if(urg&&urg!==M['Délai']) g.append(sgptCh('',urg,'case'));
  if(regle) g.append(sgptCh('',regle,'case large'));
  sec('Suivi',g.children.length&&g);
  /* 3 Attribution */
  const a=h('div',{class:'sgpt-g deux'});
  if(M['Responsable']) a.append(sgptCh('Responsable',M['Responsable']));
  if(M['Entité']) a.append(sgptCh('Entité',M['Entité']));
  if(autorise) a.append(sgptCh('',autorise,'case large'));
  if(M['Ouvrage']) a.append(sgptCh('Ouvrage',M['Ouvrage'],'large'));
  sec('Attribution',a.children.length&&a);
  /* 4 Notes */
  sec('Notes',M['Notes']&&sgptCh('',M['Notes'],'full'));
  const fy=[...form.children]; form.remove(); body.replaceChildren(nb); body.style.minWidth='0';
  /* élément non reconnu (libellé nouveau) : on le garde visible plutôt que de le perdre */
  fy.forEach(c=>{ if(!nb.contains(c)&&c.tagName!=='LABEL'&&c.textContent.trim()&&c!==M['Création']&&c!==M['Affaire']) nb.append(sgptCh('',c,'full')); });
  { const f=[...nb.querySelectorAll('input:not([type=hidden]),select,textarea,button')].find(x=>!x.disabled&&x.getClientRects().length)||dlg; if(f===dlg) dlg.tabIndex=-1; f.focus({preventScroll:true}); }
  bd.scrollTop=0; }

{ const habiller=(n0,fn)=>{ const d=sgptDerniere(n0); if(d) try{ fn(d); }catch(e){ console.error(e); } }, n=()=>document.querySelectorAll('.dlg').length;
  const full0=ptEditFull, reduit0=ptEditReduced, court0=ptEditCourt, cat0=ptPickCatalog;
  ptEditFull=function(t0,p){ const n0=n(), r=full0.apply(this,arguments); habiller(n0,d=>sgptHabiller(d,{p:p||DS.get('project',t0.PROJECT_ID)})); return r; };
  ptEditReduced=function(t0){ const n0=n(), r=reduit0.apply(this,arguments); habiller(n0,d=>sgptHabiller(d,{p:DS.get('project',(DS.get('projecttask',t0.ID)||t0).PROJECT_ID)})); return r; };
  ptEditCourt=function(t0){ const n0=n(), r=court0.apply(this,arguments); habiller(n0,d=>sgptHabiller(d,{p:DS.get('project',t0.PROJECT_ID)})); return r; };
  /* plus de fenêtre « Sélection des tâches » (catalogue) : la fenêtre de saisie s'ouvre aussitôt ; sans le droit « libre », la règle du moteur (fenêtre courte ou message) */
  ptPickCatalog=function(p){ if(ptCreer(p)!=='libre') return cat0.apply(this,arguments); ptEditFull(ptNew(p),p); }; }

/* ── « Nouvelle tâche » depuis le Cockpit (14.12.2026, Paulo : « ajoute ici un bouton », puis « ce n'est pas une note mais une tâche à
   définir au collaborateur ou chef de projet ») ──
   Administrateur et chef de projet : responsable (collaborateur ou chef de projet), ses projets en cours dans une liste, phase, date de fin,
   priorité, texte. Collaborateur : la fenêtre courte du moteur (tâche pour lui-même, règle du serveur). La tâche est celle de Projets ▸ Tâches
   (projecttask, « En traitement ») ; s'y ajoutent PHASE_ID et SUBPHASE_ID. ── */
const sgTacheCockpitProjets=()=>sgTacheProjets();   /* en cours, et où la personne peut créer une tâche */

/* ── « Rédiger » : mots-clés → texte de note (14.12.2026, Paulo : « la version B et C pour tester la formulation ») ──
   C = textes types, sans IA : seulement ce que les mots-clés disent, mis en phrases d'architecte. B = IA installée sur le Mac (Ollama, 127.0.0.1) :
   rien ne sort du poste. Aucun fait, nom, date ni montant ajouté ; « Revenir à mon texte » rend la saisie d'origine. */
const sgNotePhrase=s=>{ s=String(s||'').trim().replace(/\s+/g,' '); if(!s) return ''; s=s[0].toUpperCase()+s.slice(1); return /[.!?…]$/.test(s)?s:s.replace(/[,;:]+$/,'')+'.'; };
/* thèmes du métier : [repère, titre, étapes à faire, étapes quand c'est déjà envoyé] ; le premier repère trouvé l'emporte */
const SG_THEMES=[
  [/r[ée]ception (des|de) (travaux|l.ouvrage)|\br[ée]ception de chantier/,'Réception des travaux',['convoquer l’entreprise et le maître de l’ouvrage','faire la visite et dresser le procès-verbal de réception','noter les défauts et fixer le délai de correction','réclamer les garanties et les plans conformes']],
  [/appel.{0,4}offre|soumission/,'Appel d’offres',['vérifier que le dossier est complet (soumission, plans, conditions générales, délai de rentrée)','transmettre le dossier et noter la date d’envoi','relancer avant l’échéance','contrôler et comparer les offres à réception'],['confirmer la réception du dossier','relancer avant l’échéance','contrôler et comparer les offres à réception']],
  [/permis|enqu[êe]te|camac/,'Dossier de mise à l’enquête',['compléter les formulaires, plans et annexes','réunir les signatures (maître de l’ouvrage, propriétaire)','déposer à la commune et noter la date','suivre les demandes complémentaires et les oppositions'],['suivre les demandes complémentaires et les oppositions','informer le maître de l’ouvrage de l’avancement']],
  [/s[ée]ance|rendez|rdv|r[ée]union/,'Séance',['fixer la date et le lieu','préparer l’ordre du jour et les documents','convoquer les participants','rédiger et diffuser le procès-verbal']],
  [/visite|chantier|contr[ôo]le sur place/,'Visite de chantier',['contrôler l’avancement et la conformité des travaux','prendre des photos','consigner les remarques au procès-verbal de chantier','transmettre les points ouverts aux entreprises']],
  [/offre|devis|comparatif/,'Analyse de l’offre',['contrôler les quantités, les prix et les conditions (rabais, escompte, prorata, TVA)','comparer avec les autres offres et le devis général','préparer la proposition d’adjudication au maître de l’ouvrage']],
  [/facture|paiement|acompte|d[ée]compte/,'Contrôle de facture',['vérifier la facture par rapport au contrat et aux travaux exécutés','préparer le bon de paiement','faire valider par le maître de l’ouvrage','suivre l’échéance']],
  [/plan|dessin|d[ée]tail/,'Mise à jour des plans',['mettre à jour les plans et contrôler les cotes','indiquer l’indice et la date de la modification','diffuser aux intervenants concernés'],['confirmer la réception des plans','recueillir les remarques des intervenants','reporter les corrections']],
  [/pv|proc[èe]s.verbal/,'Procès-verbal',['rédiger le procès-verbal','faire relire','diffuser aux participants et suivre les points ouverts']],
  [/ma[iî]tre (de l.|d.)ouvrage|\bmo\b|client/,'Point avec le maître de l’ouvrage',['préparer les éléments à présenter','informer le maître de l’ouvrage','noter sa décision et la communiquer à l’équipe']],
  [/relanc/,'Relance',['contacter la personne concernée','noter la réponse reçue','fixer un nouveau délai si nécessaire']]];
const SG_METIERS=/ma[cç]onnerie|b[ée]ton|charpente|couverture|ferblanterie|[ée]lectricit[ée]|chauffage|sanitaire|ventilation|menuiserie|pl[âa]trerie|peinture|carrelage|serrurerie|[ée]chafaudage|d[ée]molition|terrassement|[ée]tanch[ée]it[ée]|fa[çc]ade|vitrage|parquet|paysag\w*|cuisine|ascenseur|g[ée]om[èe]tre|ing[ée]nieur civil/;
function sgNoteTypes(concerne,mots,delai){
  const u=(mots+' '+concerne).replace(/[’]/g,"'"), a=u.toLowerCase();
  const metier=(a.match(SG_METIERS)||[])[0];
  const m=u.match(new RegExp('entrep\\w+\\s+(?:de\\s+\\S+\\s+|du\\s+\\S+\\s+|(?:'+SG_METIERS.source+')\\s+)?([A-Za-zÀ-ÿ][\\wÀ-ÿ&-]{2,})','i'))||u.match(/(?:chez|avec)\s+([A-ZÀ-Ü][\wÀ-ÿ&-]{2,})/);
  const nom=m&&!/^(pour|des|les|une|qui|que|dans|sur)$/i.test(m[1])?m[1][0].toUpperCase()+m[1].slice(1):'';
  const fait=/envoy[ée]|transmis|remis|d[ée]pos[ée]/.test(a), T=SG_THEMES.find(t=>t[0].test(a));
  const nomTheme=T?T[1]:sgNotePhrase(concerne||mots).replace(/\.$/,'');
  const titre=[nomTheme,T&&metier?'— '+metier:'',T&&nom?'— entreprise '+nom:''].filter(Boolean).join(' ');
  const L=[];
  L.push(sgNotePhrase(titre)+(fait?' Le dossier a été transmis'+(nom?' à l’entreprise '+nom:'')+' ; il reste à en assurer le suivi.':''));
  const etapes=T?(fait&&T[3]?T[3]:T[2]):['préciser le résultat attendu','exécuter la tâche et noter l’avancement','informer le responsable du projet une fois terminé'];
  L.push('','À faire :',...etapes.map((e,i)=>'– '+e+(i<etapes.length-1?' ;':'.')));
  const connu=/appel|offre|soumission|envoy|transmis|remis|attend|attente|retour|entrep|s[ée]ance|rdv|permis|enqu|plan|factur|relanc|d[ée]lai|urgent|chantier|visite|^\s*$/i;
  const reste=String(mots).split(/[\n;,]+/).map(x=>x.trim()).filter(x=>x&&!connu.test(x));
  if(reste.length) L.push('','À noter : '+reste.map(sgNotePhrase).join(' '));
  if(/urgent|priorit/.test(a)) L.push('','À traiter en priorité.');
  const d=delai?dfrT(delai):((u.match(/\b\d{1,2}\.\d{1,2}(?:\.\d{2,4})?\b/)||[])[0]||'');
  if(d) L.push('','Délai : '+d.replace(/\.$/,'')+'.');
  return {titre:titre.replace(/\.$/,''),texte:L.join('\n')}; }
/* ── Textes types du bureau (14.12.2026, Paulo : « définir quelques textes types ensemble […] qu'il puisse enrichir au fur et à mesure ;
   que l'IA apprenne les mots et phrases ajoutés ») ──
   Collection propre sgtextes {NOM, MOTS, TEXTE, PAR, MODIFIE}, commune au bureau (NAS : écrite par l'administrateur seulement, règle des
   collections sans projet). Dans le texte : {entreprise}, {metier}, {delai} sont remplacés. Le bouton « textes types » prend d'abord le texte
   du bureau qui correspond le mieux aux mots-clés ; l'IA du Mac reçoit les textes proches et des tâches passées comme exemples : elle reprend
   ainsi le vocabulaire du bureau, sans entraînement du modèle. ── */
const sgSansAccent=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const sgMotsDe=s=>[...new Set((sgSansAccent(s).match(/[a-z]{4,}/g)||[]).filter(w=>!/^(pour|avec|dans|sans|sous|entreprise|faire|suite|projet)$/.test(w)))];
const sgProches=(liste,texteDe,entree,n)=>{ const m=sgMotsDe(entree); return liste.map(x=>({x,s:sgMotsDe(texteDe(x)).filter(w=>m.some(v=>v.startsWith(w.slice(0,5))||w.startsWith(v.slice(0,5)))).length})).filter(y=>y.s>0).sort((a,b)=>b.s-a.s).slice(0,n).map(y=>y.x); };
const sgTextes=()=>DS.all('sgtextes').slice().sort((a,b)=>cmp(a.NOM,b.NOM));
function sgTexteBureau(concerne,mots,delai){ const t=sgProches(sgTextes(),x=>x.NOM+' '+(x.MOTS||''),concerne+' '+mots,1)[0]; if(!t) return null;
  const r=sgNoteTypes(concerne,mots,delai), u=(mots+' '+concerne).replace(/[’]/g,"'"), metier=(u.toLowerCase().match(SG_METIERS)||[])[0]||'…';
  const ent=(r.titre.match(/entreprise (.+)$/)||[])[1]||'…', d=delai?dfrT(delai):'';
  let x=String(t.TEXTE||'').replace(/\{entreprise\}/g,ent).replace(/\{metier\}/g,metier).replace(/\{delai\}/g,d||'à fixer');
  if(d&&!/\{delai\}/.test(t.TEXTE||'')) x+='\n\nDélai : '+d+'.';
  return {titre:t.NOM,texte:x}; }
function sgExemples(entree){ const T=sgProches(sgTextes(),x=>x.NOM+' '+(x.MOTS||'')+' '+x.TEXTE,entree,3).map(x=>x.TEXTE);
  const P=sgProches(DS.all('projecttask').filter(x=>x.DESCRIPTION&&x.DESCRIPTION.length>40),x=>x.SUBJECT+' '+x.DESCRIPTION,entree,3).map(x=>x.DESCRIPTION);
  return [...T,...P].map(x=>'« '+String(x).slice(0,600)+' »').join('\n'); }
/* fiche d'un texte type (nouveau ou modifié) */
function sgTexteEd(x,apres){ const v=x?{...x}:{ID:null}, ids=sgIdsGardes();
  const nom=h('input',{class:'inp',maxlength:120,value:v.NOM||''}), mots=h('input',{class:'inp',maxlength:200,value:v.MOTS||''}), tx=h('textarea',{class:'inp',rows:10,maxlength:4096,style:{width:'100%'}},v.TEXTE||'');
  const D=dialog({title:v.ID?'Modifier le texte type':'Nouveau texte type',body:h('div',{style:{minWidth:'560px'}},formRows([['Nom',nom],['Mots-clés',mots],['Texte',tx],['',h('span',{style:{fontSize:'12px',color:'var(--s-gris)'}},'{entreprise}, {metier} et {delai} sont remplacés à la rédaction.')]],560)),
    buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:async()=>{ if(!nom.value.trim()||!tx.value.trim()) return false;
      if(v.ID==null) v.ID=ids('sgtextes')[0]; Object.assign(v,{NOM:nom.value.trim(),MOTS:mots.value.trim(),TEXTE:tx.value.trim(),PAR:ME.id,MODIFIE:today()});
      await DS.commit([{t:'sgtextes',id:v.ID,val:v,bseq:x&&x.ID!=null?((DS.S.sgtextes||{})[String(x.ID)]||0):0}]); if(apres) apres(); }}]});
  return D; }
/* liste : un clic insère le texte dans la tâche ; l'administrateur les gère */
function sgTexteListe(inserer){ const box=h('div',{style:{width:'560px',height:'300px',overflow:'auto',borderTop:'2px solid var(--s-noir)'}}), o={}, adm=sgAdmin();
  const draw=()=>grid(box,Object.assign(o,{noSort:true,cols:[{k:'n',t:'Texte type',w:200,f:x=>esc(x.NOM)},{k:'m',t:'Mots-clés',f:x=>esc(x.MOTS||'')}],rows:sgTextes(),onDbl:()=>ptOk().click(),empty:'Aucun texte type : « Enregistrer comme texte type » sous la description, ou « Nouveau ».'}));
  draw();
  const sel=()=>DS.get('sgtextes',o.sel);
  const boutons=[...(adm?[{t:'Nouveau',fn:()=>{ sgTexteEd(null,draw); return false; }},{t:'Modifier',fn:()=>{ if(sel()) sgTexteEd(sel(),draw); return false; }},
      {t:'Supprimer',fn:async()=>{ const x=sel(); if(x&&await confirmDlg('Supprimer le texte type « '+x.NOM+' » ?','Supprimer')){ await DS.del('sgtextes',x.ID); o.sel=null; draw(); } return false; }}]:[]),
    {t:'Annuler'},{t:'Insérer',pri:true,fn:()=>{ const x=sel(); if(!x) return false; inserer(x); }}];
  dialog({title:'Textes types du bureau',body:box,buttons:boutons}); }
const SG_IA='http://127.0.0.1:11434';
const SG_IA_REGLES='Tu es l’assistant d’un bureau d’architectes en Suisse romande. À partir du concerne et des mots-clés, rédige la description d’une tâche : une phrase qui dit l’objet, puis « À faire : » et 3 à 5 étapes en tirets avec le vocabulaire du métier (SIA), puis le délai s’il est donné. Français correct, fautes corrigées, phrases courtes. N’invente aucun nom, date ni montant. Réponds seulement par le texte.';
async function sgNoteIA(concerne,phase,mots){
  let M; try{ M=((await (await fetch(SG_IA+'/api/tags',{signal:AbortSignal.timeout(4000)})).json()).models||[]).map(m=>m.name); }
  catch(e){ throw new Error('L’IA du Mac ne répond pas : le logiciel Ollama doit être installé et ouvert sur cet ordinateur.'); }
  if(!M.length) throw new Error('Aucun modèle d’IA installé sur ce Mac (dans le Terminal : ollama pull mistral-small3.2).');
  const modele=M.find(n=>/mistral/i.test(n))||M[0];
  const r=await fetch(SG_IA+'/api/generate',{method:'POST',body:JSON.stringify({model:modele,system:SG_IA_REGLES,stream:false,options:{temperature:0.2},prompt:(sgExemples(concerne+' '+mots)?'Exemples de tournures et de vocabulaire du bureau (reprends le style, pas les noms ni les dates) :\n'+sgExemples(concerne+' '+mots)+'\n\n':'')+'Concerne : '+(concerne||'—')+'\nPhase : '+(phase||'—')+'\nMots-clés : '+(mots||'—')}),signal:AbortSignal.timeout(180000)});
  const j=await r.json(); if(!r.ok||!j.response) throw new Error('L’IA du Mac n’a pas répondu : '+(j.error||r.status)+'.'); return j.response.trim(); }

/* projets où le collaborateur est dans l'équipe (mêmes personnes que « ses projets ») */
const sgNoteProjetsDe=(L,st)=>{ if(!st) return L; const ids=new Set(DS.all('projectmember').filter(m=>m.RESPCONTACT_ID===st.PERSON_ID||m.CONTACT_ID===st.PERSON_ID).map(m=>String(m.PROJECT_ID))); return L.filter(p=>ids.has(String(p.ID))); };
function sgTacheCockpit(){ const L=sgTacheCockpitProjets(); if(!L.length){ toast('Aucun projet en cours où créer une tâche.',true); return; }
  if(!sgAdmin()&&SG_ACC.profil==='collab'){ ptEditCourt(ptNewSienne(null),L); return; }
  const moi=ME.staff||null, ids=sgIdsGardes();
  const opt=(v,t,sel)=>h('option',{value:v,selected:sel||null},t), inp=(a)=>h('input',{class:'inp',...a});
  const col=h('select',{class:'inp'},opt('','Choisir …'),...staffList().map(s=>opt(s.ID,staffName(s))));
  const tous=h('input',{type:'checkbox'}), q=inp({type:'search',placeholder:'Rechercher un projet (numéro, nom)'}), liste=h('div',{class:'sgpt-plist'}), vide=h('p',{class:'sgpt-vide'});
  const ph=h('select',{class:'inp'}), sp=h('select',{class:'inp'}), ouv=h('select',{class:'inp'});
  const subj=inp({maxlength:255}), date=inp({type:'date'}), txt=h('textarea',{class:'inp',rows:10,maxlength:4096,style:{width:'100%'}});
  const prio=h('select',{class:'inp'},...Object.entries(PT_PRIO).map(([k,x])=>opt(k,x))), urg=h('input',{type:'checkbox'}), autorise=h('input',{type:'checkbox'});
  const ouvC=sgptCh('Ouvrage',ouv), o={}; let choisi=null;
  const collab=()=>DS.get('staff',+col.value||null);
  const remplir=(s,l,txtVide,lib)=>s.replaceChildren(opt('',txtVide),...l.map(x=>opt(x.ID,lib(x))));
  /* phases présentes dans le projet : des heures au contrat (phase ou phase partielle) ou des heures saisies ; projet sans rien de tel : toutes */
  let Ph=[], Sp=[];
  const presentes=p=>{ const T=p?DS.by('timelog','PROJECT_ID',p.ID):[], vuP=new Set(T.map(r=>String(r.PHASE_ID))), vuS=new Set(T.map(r=>String(r.SUBPHASE_ID)));
    const tout=p?DS.by('projectphase','PROJECT_ID',p.ID).sort((a,b)=>cmp(a.NUMBER,b.NUMBER)):[], sous=f=>DS.by('projectsubphase','PROJECTPHASE_ID',f.ID).sort((a,b)=>cmp(a.NUMBER,b.NUMBER));
    const okS=x=>+x.TIMEBUDGET>0||vuS.has(String(x.ID)), okP=f=>+f.TIMEBUDGET>0||vuP.has(String(f.ID))||sous(f).some(okS), G=tout.filter(okP);
    Ph=G.length?G:tout; Sp=f=>{ const L=sous(f); return G.length?L.filter(okS):L; }; };
  const partielles=()=>{ const f=Ph.find(x=>String(x.ID)===ph.value); remplir(sp,f?Sp(f):[],'—',x=>nmFr(x)); };
  const phases=()=>{ const p=choisi;
    presentes(p); remplir(ph,Ph,'—',x=>nmFr(x));
    const O=p?DS.by('subproject','PROJECT_ID',p.ID).sort((a,b)=>cmp(a.SORTORDER,b.SORTORDER)):[]; remplir(ouv,O,'—',x=>[x.CODE,x.DESCRIPTION].filter(Boolean).join(' ')); ouvC.style.display=O.length?'':'none';
    partielles(); };
  let E=null, ok=null;
  const maj=()=>{ if(ok) ok.disabled=!(choisi&&collab()&&subj.value.trim()); };
  const choisir=p=>{ if((choisi&&choisi.ID)===(p&&p.ID)) return; choisi=p; if(E) E.maj(p); phases(); maj(); };
  const dessiner=()=>{ const st=collab(), mot=q.value.trim().toLowerCase();
    const R=(tous.checked||!st?L:sgNoteProjetsDe(L,st)).filter(p=>!mot||(p.NUMBER+' '+p.TITLE).toLowerCase().includes(mot));
    if(choisi&&!R.some(p=>p.ID===choisi.ID)) choisir(null);
    o.sel=choisi?choisi.ID:null;
    grid(liste,Object.assign(o,{noSort:true,cols:[{k:'n',t:'N°',w:100,f:p=>esc(p.NUMBER)},{k:'t',t:'Projet',f:p=>esc(p.TITLE)}],rows:R,onSel:p=>choisir(p)}));
    vide.textContent=R.length?'':(st&&!tous.checked?'Aucun projet attribué à '+staffName(st)+(mot?' pour cette recherche.':' : cochez « Tous les projets ».'):'Aucun projet trouvé.'); vide.style.display=R.length?'none':''; };
  const nb=h('div',{class:'sgpt'});
  nb.append(sgptSec('1','Responsable',h('div',{class:'sgpt-g deux'},sgptCh('Collaborateur ou chef de projet',col),sgptCh('',h('label',{},autorise,' Peut la régler et la commenter'),'case'))),
    sgptSec('2','Projet',h('div',{class:'sgpt-outils'},q,h('label',{},tous,' Tous les projets')),liste,vide),
    sgptSec('3','Phase',h('div',{class:'sgpt-g deux'},sgptCh('Phase',ph),sgptCh('Phase partielle',sp),ouvC)),
    sgptSec('4','Tâche',h('div',{class:'sgpt-g'},sgptCh('Date de fin',date),sgptCh('Priorité',prio),sgptCh('',h('label',{},urg,' Urgent'),'case')),sgptCh('Concerne',subj,'full'),sgptCh('Description',txt,'full')));
  const D=dialog({title:'Nouvelle tâche',body:h('div',{},nb),buttons:[{t:'Annuler'},{t:'OK',pri:true,fn:async()=>{
    const p=choisi, st=collab(), su=subj.value.trim(); if(!p||!st||!su) return false;
    const v={...ptNew(p),ID:ids('projecttask')[0],SUBJECT:su,DESCRIPTION:txt.value.trim()||null,PROJECTTASKSTATECODE:1,ISUNTOUCHED:0,STAFF_ID:st.ID,
      DEADLINE:date.value||null,ISURGENT:urg.checked?1:0,PROJECTTASKPRIORITYCODE:+prio.value,PHASE_ID:+ph.value||null,SUBPHASE_ID:+sp.value||null,SUBPROJECT_ID:+ouv.value||null};
    if(autorise.checked) v.COLLABAUTORISE=1;
    await DS.commit([{t:'projecttask',id:v.ID,val:v,bseq:0}]); toast('Tâche donnée à '+staffName(st)+' ('+p.NUMBER+').'); }}]});
  /* « Rédiger » sous le texte */
  let avant=null;
  const btn=(t,fn)=>h('button',{class:'btn sgpt-red',type:'button',onclick:fn},t);
  const poser=x=>{ if(avant==null) avant=txt.value; txt.value=x; rev.style.display=''; maj(); };
  const pret=()=>{ if(subj.value.trim()||txt.value.trim()) return true; toast('Écrivez un concerne ou quelques mots-clés.',true); return false; };
  const bC=btn('Rédiger (textes types)',()=>{ if(!pret()) return; const m=avant!=null?avant:txt.value, r=sgTexteBureau(subj.value,m,date.value)||sgNoteTypes(subj.value,m,date.value); if(!subj.value.trim()) subj.value=r.titre; poser(r.texte); });
  const bB=btn('Rédiger avec l’IA du Mac',async()=>{ if(!pret()) return; const l=bB.textContent; bB.disabled=true; bB.textContent='Rédaction en cours …';
    try{ const x=await sgNoteIA(subj.value.trim(),ph.value?ph.options[ph.selectedIndex].text:'',avant!=null?avant:txt.value.trim()); if(bB.isConnected) poser(x); }
    catch(e){ toast(e.message,true); } finally{ bB.disabled=false; bB.textContent=l; } });
  const rev=btn('Revenir à mon texte',()=>{ if(avant!=null){ txt.value=avant; avant=null; rev.style.display='none'; maj(); } }); rev.style.display='none';
  txt.placeholder='Quelques mots-clés, puis « Rédiger » — p. ex. envoyé appel d’offres, entreprise Exemple, attente retour';
  const bL=btn('Textes types …',()=>sgTexteListe(x=>{ if(!subj.value.trim()) subj.value=x.NOM; const m=txt.value, r=sgTexteBureau(x.NOM,x.NOM+' '+(x.MOTS||'')+' '+subj.value,date.value); poser(r&&r.texte||x.TEXTE); }));
  const bE=sgAdmin()?btn('Enregistrer comme texte type',()=>{ if(!txt.value.trim()){ toast('La description est vide.',true); return; } sgTexteEd({ID:null,NOM:subj.value.trim(),MOTS:sgMotsDe(subj.value).join(' '),TEXTE:txt.value.trim()},()=>toast('Texte type enregistré.')); }):'';
  txt.after(h('div',{class:'sgpt-outils sgpt-rediger'},bC,bB,bL,bE,rev));
  const dlg=D.bd.parentNode; E=sgptEntete(dlg,null,'La tâche apparaît dans Projets ▸ Tâches et chez la personne responsable.'); dlg.classList.add('sgpt-dlg'); nb.prepend(E.el);
  ok=dlg.querySelector('.ft .btn.pri');
  col.onchange=()=>{ choisir(null); dessiner(); maj(); };
  tous.onchange=q.oninput=dessiner; ph.onchange=partielles; subj.oninput=txt.oninput=maj;
  urg.onchange=maj; phases(); dessiner(); maj(); col.focus(); }
