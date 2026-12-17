/* ═══ 62. ESSAI DES PROFILS : « voir l'app comme » (03.12.2026) ═══════════════════════════════════════════════════════
   Paulo : « afin de tester l'app je souhaite afficher 3 types de collaborateur afin de vérifier ce que chacun peut voir et définir pour chacun les
   accès ». L'administrateur choisit un profil (Administrateur, Chef de projet, Collaborateur) et un membre de l'équipe : l'app s'affiche comme
   pour cette personne — menu, écrans permis, « ses projets » (équipe du projet et heures saisies, d'après le membre choisi), feuille d'heures à
   son nom, droits du profil réglés dans Réglages ▸ Profils et accès. Bandeau orange en bas de l'écran : profil et membre (modifiables),
   « Régler les accès » (quitte l'essai et ouvre Profils et accès), « Quitter l'essai ».
   Pendant l'essai, rien n'est enregistré : DS.commit refusé avec un message, et depuis le 09.12.2026 aussi les données Facturation (contrats,
   factures, PV de chantier, carnet : écritures sa_* du cadre refusées, cadre rechargé sur les données enregistrées), leur envoi au serveur du
   bureau (SGKV), les validations, l'import et la restauration d'une base. Sur ce poste toutes les données restent chargées (sur le NAS, le serveur ne
   transmettrait que le périmètre du profil) ; depuis le 10.12.2026, l'essai retire à la lecture (DS.all, DS.by, DS.get) les montants liés aux salaires et les
   coordonnées bancaires que le serveur ne transmet jamais au profil essayé (voir « données retirées »). Essai gardé pendant la séance de l'onglet (sessionStorage « sg3_essai »).
   Réservé à l'administrateur réel (SG_ACC d'origine). Débogage : window.SGESSAI. */
(function(){
  const K='sg3_essai', ESS={reel:null,me:null,meu:null,on:false,p:null,sid:null,uid:null};
  const lire=()=>{ try{ return JSON.parse(sessionStorage.getItem(K)||'null'); }catch(_){ return null; } };
  const garder=v=>{ try{ v?sessionStorage.setItem(K,JSON.stringify(v)):sessionStorage.removeItem(K); }catch(_){} };
  const e=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);
  const ESS_ADM=['userAdmin','admin','superadmin'];
  const reelAdmin=()=>['admin','concepteur'].includes((ESS.on?ESS.reel:SG_ACC).profil);
  const reelConcepteur=()=>(ESS.on?ESS.reel:SG_ACC).profil==='concepteur';
  const profilsOk=()=>Object.entries(SG_PROFILS).filter(([k])=>k!=='concepteur'||reelConcepteur());   /* l'administrateur ne se donne pas la vue Concepteur (09.12.2026) */
  /* cadre Facturation : écritures des données partagées (sa_*) refusées pendant l'essai ; réglages d'affichage, brouillons et marques techniques permis */
  let refusT=0, rechT=null, rechD=0;
  function refusCadre(w){ const t=Date.now(); if(t-refusT>4000){ refusT=t; toast('Essai « '+SG_PROFILS[ESS.p]+' » : rien n’est enregistré (Facturation). Quittez l’essai pour modifier.',true); }
    clearTimeout(rechT); rechT=setTimeout(()=>{ if(!ESS.on||Date.now()-rechD<5000||Date.now()-(w.__sgEssaiNe||0)<3000) return; rechD=Date.now(); try{ sgKvRecharger(); }catch(_){} },500); }
  function garderCadre(w){ if(!w||w.__sgEssaiGarde||!w.Storage) return; w.__sgEssaiGarde=1; w.__sgEssaiNe=Date.now(); const P=w.Storage.prototype, s0=P.setItem, r0=P.removeItem;
    const non=(st,k)=>ESS.on&&st===w.localStorage&&/^sa_/.test(String(k))&&!sgKvLibreEssai(String(k));   /* clés libres pendant l'essai : sgKvLibreEssai de sg3_plus.js */
    const note=(st,k,ch,v)=>{ if(st===w.localStorage&&typeof sgKvCadreEcrit==='function') try{ sgKvCadreEcrit(String(k),ch,v); }catch(_){} };   /* écriture notée par la coquille (sg3_plus.js) */
    P.setItem=function(k,v){ if(non(this,k)){ if(w.localStorage.getItem(k)!==String(v)) refusCadre(w); return; } const ch=this.getItem(k)!==String(v);
      if(this===w.sessionStorage&&k==='sa_import_ok'&&(ESS.on||SGKV.importe)){ if(!ESS.on) sgKvImport(String(v)); return; }   /* import d'une sauvegarde : réussite annoncée après la réponse du serveur */
      try{ s0.call(this,k,v); }catch(x){ if(!sgKvLiberer()) throw x; s0.call(this,k,v); } note(this,k,ch,String(v)); };
    P.removeItem=function(k){ if(non(this,k)){ if(w.localStorage.getItem(k)!==null) refusCadre(w); return; } const ch=this.getItem(k)!==null; r0.call(this,k); note(this,k,ch,null); }; }
  window.sgCadreNe=garderCadre;   /* seul point d'accroche : appelée par fxEnsure (sg3.js), seul endroit qui crée le cadre, AVANT que le cadre n'exécute son code —
     aucune écriture ne lui échappe, même au chargement ; ce fichier est lu avant toute création du cadre (10.12.2026) */
  /* import d'une base (remplace la base du navigateur, sans DS.commit) : jamais pendant l'essai */
  if(typeof lbImportDlg==='function'){ const i0=lbImportDlg; lbImportDlg=function(){ if(sgEssaiRefus('importer une base')) return; return i0.apply(this,arguments); }; }
  /* membres proposés : collaborateurs actuels ; d'office, celui d'un compte qui a ce profil, sinon le membre de l'utilisateur */
  const membres=()=>staffList().slice().sort((a,b)=>cmp(staffName(a),staffName(b)));
  const reelStaff=()=>{ if(!ESS.on) return ME.staff; const u=ESS.meu.get.call(ME); return ESS.me&&ESS.me.get?ESS.me.get.call({u}):null; };
  function membreDe(p){ if(p==='admin'||p==='concepteur'){ const r=reelStaff(); if(r) return r; }   // administrateur : d'office l'utilisateur réel
    const us=DS.all('appuser').filter(u=>+u.ISENABLED&&sgProfilDe(u)===p);
    for(const u of us){ const l=DS.by('appuser_staff','APPUSER_ID',u.ID)[0], s=l&&DS.get('staff',l.STAFFS_ID); if(s&&+s.ISACTIVE!==0) return s; }
    return reelStaff()||membres()[0]||null; }
  /* écritures bloquées pendant l'essai (DS.commit est remplacé au démarrage en mode bureau : enveloppé à chaque entrée dans l'essai) */
  /* DS.newIds aussi (09.12.2026) : DS.save réserve ses identifiants AVANT DS.commit — sans cela l'essai consommait des numéros (compteur de la base locale,
     réservation /api/ids du serveur du bureau). Pendant l'essai : numéros provisoires négatifs, rien n'est réservé (l'enregistrement est refusé ensuite) */
  let provisoire=0;
  function bloquer(){ if(DS._sgEssai) return; const c0=DS.commit, n0=DS.newIds; DS._sgEssai=c0; DS._sgEssaiIds=n0;
    const refus=()=>{ toast('Essai « '+SG_PROFILS[ESS.p]+' » : rien n’est enregistré. Quittez l’essai pour modifier.',true); const x=new Error('essai'); x.conflict=true; return Promise.reject(x); };
    DS.commit=function(){ if(ESS.on) return refus(); return c0.apply(this,arguments); };
    if(typeof n0==='function') DS.newIds=function(t,n){ if(ESS.on) return Array.from({length:n===undefined?1:Math.max(0,+n||0)},()=>--provisoire); return n0.apply(this,arguments); }; }
  /* droits d'administration de l'ancien logiciel refusés à un profil autre qu'administrateur quand le membre n'a pas de compte à lui */
  { const c0=ch08aCan; ch08aCan=function(key,u){ if(ESS.on&&ESS.p!=='admin'&&ESS.p!=='concepteur'&&ESS.uid==null&&(u===undefined||u===ME.u)&&ESS_ADM.includes(key)) return false; return c0.apply(this,arguments); }; }
  /* ── données retirées à la lecture pendant l'essai, comme le serveur du bureau ──
     ⚠ JUMELLES de SG_T_SALAIRES, SG_T_COUTS, SG_T_BANQUE, SG_T_BANQUE_DOC, SG_BANQUE_CLES, SG_COCO_LISTES et _sg_fichier_droit (serveur_deltasub.py) : les modifier ensemble ; fichiers : SGCC.fichierBancaire (sg3_coco.js).
     Le droit lui-même est décidé par sgSalairesVisibles et sgBancaireVisible (sg3_plus.js). */
  const T_SALAIRES=['staffrate','sgcoutrevient','sgbouclement','sgcontrattravail','sgapport'], T_BANQUE=['bankaccount','qrbill','qrbillaccount'], T_BANQUE_DOC=['costcontrol','cocodoc'],
    T_COUTS={planningrole:['INTERNALRATE'],planningroletemplate:['INTERNALRATE'],planningtime:['INTERNALRATE'],planningstaff:['STAFFRATE'],planningcostfactor:['INTERNALCOSTFACTOR'],planningmonth:['INTERNALCOSTFACTOR']},
    CLES_BANQUE=['banque','comptesMO','comptes'], LISTES=['listeColonnes','listePresentations','listePresActive'], copies=new WeakMap();
  const sansBanque=x=>Array.isArray(x)?x.map(sansBanque):x&&typeof x==='object'?Object.fromEntries(Object.entries(x).filter(([k])=>!CLES_BANQUE.includes(k)).map(([k,y])=>[k,LISTES.includes(k)?y:sansBanque(y)])):x;
  const collab=()=>SG_ACC.profil==='collab';
  /* fichiers déposés : droit de lire d'après le dossier (documents du chantier, contrats et calculs d'honoraires, factures) */
  const fichierOk=r=>{ const d=String(r.DOSSIER||r.ID); if(d.startsWith('Construction/')) return sgDroit('chantier','lecture');
    const m=/^ProjectDocuments\/Documents\/[^/]+\/(Contracts|FeeCalculations|Invoices)(\/|$)/.exec(d); return !m||sgDroit(m[1]==='Invoices'?'factures':'contrats','lecture'); };
  const cachee=t=>(T_SALAIRES.includes(t)&&!sgSalairesVisibles())||(T_BANQUE.includes(t)&&!sgBancaireVisible());
  /* enregistrement tel que le profil essayé le reçoit (copie gardée : le même objet à chaque lecture) ; null : caché */
  const vu=(t,r)=>{ if(!r) return r; if(t==='depotfichier') return !fichierOk(r)||(collab()&&SGCC.fichierBancaire(r))?null:r;
    let c=copies.get(r); if(!c){ c=T_COUTS[t]?Object.fromEntries(Object.entries(r).filter(([k])=>!T_COUTS[t].includes(k))):sansBanque(r); copies.set(r,c); } return c; };
  const reduite=t=>(!!T_COUTS[t]&&!sgSalairesVisibles())||t==='depotfichier'||(T_BANQUE_DOC.includes(t)&&collab());
  { const a0=DS.all, b0=DS.by, g0=DS.get;
    DS.all=function(t){ if(!ESS.on) return a0.call(this,t); return cachee(t)?[]:reduite(t)?a0.call(this,t).map(r=>vu(t,r)).filter(Boolean):a0.call(this,t); };
    DS.get=function(t,id){ const r=g0.call(this,t,id); return !ESS.on||!r?r:cachee(t)?null:reduite(t)?vu(t,r):r; };
    DS.by=function(t,f,v){ return ESS.on&&(cachee(t)||reduite(t))?this.all(t).filter(r=>r[f]===v):b0.call(this,t,f,v); }; }
  function debloquer(){ if(DS._sgEssai){ DS.commit=DS._sgEssai; delete DS._sgEssai; } if(DS._sgEssaiIds){ DS.newIds=DS._sgEssaiIds; delete DS._sgEssaiIds; } }
  function appliquer(p,sid,muet){
    if(!SG_PROFILS[p]) return; if(p==='concepteur'&&!reelConcepteur()){ toast('Le profil Concepteur ne peut pas être essayé depuis ce compte.',true); return; }
    if(!ESS.on){ if(!reelAdmin()){ toast('Seul l’administrateur peut tester les profils.',true); return; }
      ESS.reel=SG_ACC; ESS.me=Object.getOwnPropertyDescriptor(ME,'staff'); ESS.meu=Object.getOwnPropertyDescriptor(ME,'u'); }
    const s=DS.get('staff',sid)||membreDe(p); ESS.on=true; ESS.p=p; ESS.sid=s?s.ID:null;
    SG_ACC=Object.assign({},ESS.reel,{profil:p,droits:(p==='admin'||p==='concepteur')?{...SG_TOUT}:sgDroitsRole(p),auth:true,essai:true});   // auth : écrans jugés par le profil (ch08bViewOk)
    Object.defineProperty(ME,'staff',{configurable:true,get(){ return ESS.sid!=null?DS.get('staff',ESS.sid):null; }});
    /* compte de l'ancien logiciel du membre (droits « gestion des utilisateurs », « administrateur »…) : le sien s'il en a un, sinon celui de
       l'utilisateur réel, mais sans les droits d'administration pour un profil autre qu'administrateur (voir l'enveloppe de ch08aCan) */
    const g0=ESS.meu.get, reelU=g0.call(ME);
    const lus=s?DS.by('appuser_staff','STAFFS_ID',s.ID).map(l=>DS.get('appuser',l.APPUSER_ID)).filter(u=>u&&+u.ISENABLED&&!(reelU&&u.ID===reelU.ID)):[];
    const lu=lus.find(u=>sgProfilDe(u)===p)||lus[0]; ESS.uid=lu?lu.ID:null;   // jamais le compte de l'utilisateur réel
    Object.defineProperty(ME,'u',{configurable:true,get(){ return ESS.uid!=null?DS.get('appuser',ESS.uid):g0.call(ME); }});
    const entree=!ESS.reelEntre; ESS.reelEntre=true; SG_AT={n:0,groupes:[]};   // « À traiter » : points du profil précédent oubliés, refaits au prochain dessin
    bloquer(); garder({p,sid:ESS.sid}); bandeau();
    try{ if(entree&&typeof FX!=='undefined'&&FX.ready) sgKvRecharger(); }catch(_){}   // cadre rechargé : il ne garde rien de la séance réelle
    try{ document.body.dataset.profil=p; }catch(_){} sgSide(); sgNav(); try{ nxFoot(); }catch(_){}
    if(VIEW&&!sgVueOk(VIEW.id)) go('nx-home'); else if(VIEW) go(VIEW.id,VIEW.arg);
    if(!muet) toast('Vous voyez l’app comme « '+SG_PROFILS[p]+' »'+(s?' — '+staffName(s):'')+'.'); }
  function quitter(apres){ if(!ESS.on) return; ESS.on=false; SG_ACC=ESS.reel; ESS.reel=null;
    if(ESS.me) Object.defineProperty(ME,'staff',ESS.me); else delete ME.staff; ESS.me=null;
    if(ESS.meu) Object.defineProperty(ME,'u',ESS.meu); ESS.meu=null; ESS.uid=null;
    debloquer(); garder(null); ESS.reelEntre=false; SG_AT={n:0,groupes:[]}; const b=document.getElementById('sg-essai'); if(b) b.remove(); document.documentElement.classList.remove('sg-essai-on');
    try{ if(typeof FX!=='undefined'&&FX.ready) sgKvRecharger(); }catch(_){}   // cadre rechargé sur les données enregistrées
    try{ document.body.dataset.profil=SG_ACC.profil; }catch(_){} sgSide(); sgNav(); try{ nxFoot(); }catch(_){}
    if(apres) go(apres); else if(VIEW) go(VIEW.id,VIEW.arg); toast('Essai terminé : retour à votre profil.'); }
  function bandeau(){ let b=document.getElementById('sg-essai'); if(!b){ b=document.createElement('div'); b.id='sg-essai'; document.body.append(b); }
    document.documentElement.classList.add('sg-essai-on');
    b.innerHTML='<span class="t">Essai</span><span>Vous voyez l’app comme</span>'
      +'<select data-e="p">'+profilsOk().map(([k,t])=>'<option value="'+k+'"'+(k===ESS.p?' selected':'')+'>'+e(t)+'</option>').join('')+'</select>'
      +'<select data-e="s" title="Collaborateur : définit « ses projets » et la feuille d’heures">'+membres().map(s=>'<option value="'+nxE(s.ID)+'"'+(s.ID===ESS.sid?' selected':'')+'>'+e(staffName(s))+'</option>').join('')+'</select>'
      +'<span class="i">rien n’est enregistré</span><button data-e="reg">Régler les accès</button><button data-e="q" class="q">Quitter l’essai</button>';
    b.querySelector('[data-e="p"]').onchange=ev=>appliquer(ev.target.value,ev.target.value===ESS.p?ESS.sid:membreDe(ev.target.value)&&membreDe(ev.target.value).ID);
    b.querySelector('[data-e="s"]').onchange=ev=>appliquer(ESS.p,+ev.target.value);
    b.querySelector('[data-e="reg"]').onclick=()=>quitter('nx-profils');
    b.querySelector('[data-e="q"]').onclick=()=>quitter(); }
  const css=document.createElement('style'); css.id='sg-essai-css';
  css.textContent='#sg-essai{position:fixed;left:50%;bottom:14px;transform:translateX(-50%);z-index:850;display:flex;align-items:center;gap:10px;flex-wrap:wrap;'
    +'background:#D7860D;color:#fff;padding:8px 12px;font-size:13px;box-shadow:0 4px 18px rgba(0,0,0,.22);max-width:calc(100vw - 32px)}'
    +'#sg-essai .t{font-weight:700;text-transform:uppercase;letter-spacing:.08em;font-size:11.5px;border-right:1px solid rgba(255,255,255,.6);padding-right:10px}'
    +'#sg-essai select{font:inherit;font-size:13px;border:0;background:#fff;color:#1d1d1b;padding:4px 6px;border-radius:0}'
    +'#sg-essai .i{opacity:.85;font-size:12px}#sg-essai button{font:inherit;font-size:13px;border:1px solid #fff;background:transparent;color:#fff;padding:4px 10px;cursor:pointer}'
    +'#sg-essai button.q{background:#fff;color:#1d1d1b}#sg-essai button:hover{background:rgba(255,255,255,.18)}#sg-essai button.q:hover{background:#FFF266}'
    +'.sg-essai-c .b{display:flex;gap:14px;flex-wrap:wrap}.sg-essai-c .pf{flex:1 1 220px;border-top:2px solid var(--s-noir,#1d1d1b);padding:12px 0 4px}'
    +'.sg-essai-c .pf b{display:block;font-size:15px;margin-bottom:4px}.sg-essai-c .pf p{margin:0 0 10px;color:var(--s-gris,#706F6F);font-size:12.5px;font-weight:300;min-height:34px}'
    +'.sg-essai-c .pf select{width:100%;margin-bottom:8px}';
  document.head.append(css);
  /* Réglages ▸ Profils et accès : carte « Tester l'app comme… » en tête */
  const AIDE={concepteur:'Comme l’administrateur, avec le chapitre Proposition (programmation de l’app).',admin:'Tout le bureau, toutes les fonctions.',cdp:'Ses projets (équipe et heures), droits de la colonne « Chef de projet ».',collab:'Ses projets en cours, ses heures et ses frais, droits de la colonne « Collaborateur ».'};
  { const r0=VIEWS['nx-profils'].render; VIEWS['nx-profils'].render=function(m){ r0.apply(this,arguments);
      const ref=m.querySelector('.nx-card'); if(!ref) return; const L=membres();
      const card=document.createElement('div'); card.className='nx-card c12 sg-essai-c'; card.style.marginBottom='24px';
      card.innerHTML='<h4>Tester l’app comme…</h4><div class="b">'+profilsOk().map(([k,t])=>{ const d=membreDe(k);
          return '<div class="pf"><b>'+e(t)+'</b><p>'+e(AIDE[k])+'</p><select class="inp" data-es="'+k+'" title="Collaborateur : définit « ses projets »">'
            +L.map(s=>'<option value="'+nxE(s.ID)+'"'+(d&&d.ID===s.ID?' selected':'')+'>'+e(staffName(s))+'</option>').join('')+'</select>'
            +'<button class="btn" data-eg="'+k+'">Voir l’app comme '+e(t.toLowerCase())+'</button></div>'; }).join('')
        +'</div><div class="b" style="display:block;color:var(--s-gris,#706F6F);font-size:12.5px;font-weight:300;padding-top:0">L’essai ne change rien : ni la base, ni les contrats, factures et PV de Facturation. Il montre le menu, les écrans et les projets que verrait la personne (sur ce poste toutes les données restent chargées ; sur le NAS, le serveur ne transmettrait que son périmètre). Un bandeau orange permet de changer de profil ou de quitter l’essai.</div>';
      ref.parentNode.insertBefore(card,ref);
      card.querySelectorAll('[data-eg]').forEach(bt=>bt.onclick=()=>{ const k=bt.dataset.eg, s=card.querySelector('[data-es="'+k+'"]'); appliquer(k,s?+s.value:null); go('nx-home'); }); }; }
  /* reprise de l'essai après un rechargement de l'onglet */
  (async()=>{ const v=lire(); if(!v) return; for(let i=0;i<600&&!(typeof NX!=='undefined'&&NX.booted);i++) await new Promise(r=>setTimeout(r,100));
    try{ await sgAccPret(); }catch(_){} if(!reelAdmin()){ garder(null); return; } appliquer(v.p,v.sid,true); })();
  window.SGESSAI={appliquer,quitter,etat:()=>({...ESS,reel:!!ESS.reel,reelProfil:ESS.reel?ESS.reel.profil:null})};   /* reelProfil : Proposition ▸ Cockpit · propositions ouvertes pendant l’essai (05.12.2026) */
})();
