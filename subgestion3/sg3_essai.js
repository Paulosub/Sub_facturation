/* ═══ 62. ESSAI DES PROFILS : « voir l'app comme » (03.12.2026) ═══════════════════════════════════════════════════════
   Paulo : « afin de tester l'app je souhaite afficher 3 types de collaborateur afin de vérifier ce que chacun peut voir et définir pour chacun les
   accès ». L'administrateur choisit un profil (Administrateur, Chef de projet, Collaborateur) et un membre de l'équipe : l'app s'affiche comme
   pour cette personne — menu, écrans permis, « ses projets » (équipe du projet et heures saisies, d'après le membre choisi), feuille d'heures à
   son nom, droits du profil réglés dans Réglages ▸ Profils et accès. Bandeau orange en bas de l'écran : profil et membre (modifiables),
   « Régler les accès » (quitte l'essai et ouvre Profils et accès), « Quitter l'essai ».
   Pendant l'essai, rien n'est enregistré dans la base (DS.commit refusé avec un message) : c'est une visite. Limites : sur ce poste toutes les
   données restent chargées (sur le NAS avec mot de passe, le serveur ne transmettrait que le périmètre du profil) ; les modules Facturation
   (cadre) gardent leurs propres enregistrements. Essai gardé pendant la séance de l'onglet (sessionStorage « sg3_essai »).
   Réservé à l'administrateur réel (SG_ACC d'origine). Débogage : window.SGESSAI. */
(function(){
  const K='sg3_essai', ESS={reel:null,me:null,meu:null,on:false,p:null,sid:null,uid:null};
  const lire=()=>{ try{ return JSON.parse(sessionStorage.getItem(K)||'null'); }catch(_){ return null; } };
  const garder=v=>{ try{ v?sessionStorage.setItem(K,JSON.stringify(v)):sessionStorage.removeItem(K); }catch(_){} };
  const e=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);
  const ESS_ADM=['userAdmin','admin','superadmin'];
  const reelAdmin=()=>['admin','concepteur'].includes((ESS.on?ESS.reel:SG_ACC).profil);
  /* membres proposés : collaborateurs actuels ; d'office, celui d'un compte qui a ce profil, sinon le membre de l'utilisateur */
  const membres=()=>staffList().slice().sort((a,b)=>cmp(staffName(a),staffName(b)));
  const reelStaff=()=>{ if(!ESS.on) return ME.staff; const u=ESS.meu.get.call(ME); return ESS.me&&ESS.me.get?ESS.me.get.call({u}):null; };
  function membreDe(p){ if(p==='admin'||p==='concepteur'){ const r=reelStaff(); if(r) return r; }   // administrateur : d'office l'utilisateur réel
    const us=DS.all('appuser').filter(u=>+u.ISENABLED&&u.USERID!=='mayday'&&sgProfilDe(u)===p);
    for(const u of us){ const l=DS.by('appuser_staff','APPUSER_ID',u.ID)[0], s=l&&DS.get('staff',l.STAFFS_ID); if(s&&+s.ISACTIVE!==0) return s; }
    return reelStaff()||membres()[0]||null; }
  /* écritures bloquées pendant l'essai (DS.commit est remplacé au démarrage en mode bureau : enveloppé à chaque entrée dans l'essai) */
  function bloquer(){ if(DS._sgEssai) return; const c0=DS.commit; DS._sgEssai=c0;
    DS.commit=function(){ if(ESS.on){ toast('Essai « '+SG_PROFILS[ESS.p]+' » : rien n’est enregistré. Quittez l’essai pour modifier.',true); const x=new Error('essai'); x.conflict=true; return Promise.reject(x); }
      return c0.apply(this,arguments); }; }
  /* droits d'administration de l'ancien logiciel refusés à un profil autre qu'administrateur quand le membre n'a pas de compte à lui */
  { const c0=ch08aCan; ch08aCan=function(key,u){ if(ESS.on&&ESS.p!=='admin'&&ESS.p!=='concepteur'&&ESS.uid==null&&(u===undefined||u===ME.u)&&ESS_ADM.includes(key)) return false; return c0.apply(this,arguments); }; }
  function debloquer(){ if(DS._sgEssai){ DS.commit=DS._sgEssai; delete DS._sgEssai; } }
  function appliquer(p,sid,muet){
    if(!SG_PROFILS[p]) return; if(!ESS.on){ if(!reelAdmin()){ toast('Seul l’administrateur peut tester les profils.',true); return; }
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
    bloquer(); garder({p,sid:ESS.sid}); bandeau();
    try{ document.body.dataset.profil=p; }catch(_){} sgSide(); sgNav(); try{ nxFoot(); }catch(_){}
    if(VIEW&&!sgVueOk(VIEW.id)) go('nx-home'); else if(VIEW) go(VIEW.id,VIEW.arg);
    if(!muet) toast('Vous voyez l’app comme « '+SG_PROFILS[p]+' »'+(s?' — '+staffName(s):'')+'.'); }
  function quitter(apres){ if(!ESS.on) return; ESS.on=false; SG_ACC=ESS.reel; ESS.reel=null;
    if(ESS.me) Object.defineProperty(ME,'staff',ESS.me); else delete ME.staff; ESS.me=null;
    if(ESS.meu) Object.defineProperty(ME,'u',ESS.meu); ESS.meu=null; ESS.uid=null;
    debloquer(); garder(null); const b=document.getElementById('sg-essai'); if(b) b.remove(); document.documentElement.classList.remove('sg-essai-on');
    try{ document.body.dataset.profil=SG_ACC.profil; }catch(_){} sgSide(); sgNav(); try{ nxFoot(); }catch(_){}
    if(apres) go(apres); else if(VIEW) go(VIEW.id,VIEW.arg); toast('Essai terminé : retour à votre profil.'); }
  function bandeau(){ let b=document.getElementById('sg-essai'); if(!b){ b=document.createElement('div'); b.id='sg-essai'; document.body.append(b); }
    document.documentElement.classList.add('sg-essai-on');
    b.innerHTML='<span class="t">Essai</span><span>Vous voyez l’app comme</span>'
      +'<select data-e="p">'+Object.entries(SG_PROFILS).map(([k,t])=>'<option value="'+k+'"'+(k===ESS.p?' selected':'')+'>'+e(t)+'</option>').join('')+'</select>'
      +'<select data-e="s" title="Membre : définit « ses projets » et la feuille d’heures">'+membres().map(s=>'<option value="'+s.ID+'"'+(s.ID===ESS.sid?' selected':'')+'>'+e(staffName(s))+'</option>').join('')+'</select>'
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
      card.innerHTML='<h4>Tester l’app comme…</h4><div class="b">'+Object.entries(SG_PROFILS).map(([k,t])=>{ const d=membreDe(k);
          return '<div class="pf"><b>'+e(t)+'</b><p>'+e(AIDE[k])+'</p><select class="inp" data-es="'+k+'" title="Membre : définit « ses projets »">'
            +L.map(s=>'<option value="'+s.ID+'"'+(d&&d.ID===s.ID?' selected':'')+'>'+e(staffName(s))+'</option>').join('')+'</select>'
            +'<button class="btn" data-eg="'+k+'">Voir l’app comme '+e(t.toLowerCase())+'</button></div>'; }).join('')
        +'</div><div class="b" style="display:block;color:var(--s-gris,#706F6F);font-size:12.5px;font-weight:300;padding-top:0">L’essai ne change rien dans la base : il montre le menu, les écrans et les projets que verrait la personne. Un bandeau orange permet de changer de profil ou de quitter l’essai.</div>';
      ref.parentNode.insertBefore(card,ref);
      card.querySelectorAll('[data-eg]').forEach(bt=>bt.onclick=()=>{ const k=bt.dataset.eg, s=card.querySelector('[data-es="'+k+'"]'); appliquer(k,s?+s.value:null); go('nx-home'); }); }; }
  /* reprise de l'essai après un rechargement de l'onglet */
  (async()=>{ const v=lire(); if(!v) return; for(let i=0;i<600&&!(typeof NX!=='undefined'&&NX.booted);i++) await new Promise(r=>setTimeout(r,100));
    try{ await sgAccPret(); }catch(_){} if(!reelAdmin()){ garder(null); return; } appliquer(v.p,v.sid,true); })();
  window.SGESSAI={appliquer,quitter,etat:()=>({...ESS,reel:!!ESS.reel,reelProfil:ESS.reel?ESS.reel.profil:null})};   /* reelProfil : Proposition ▸ Cockpit · propositions ouvertes pendant l’essai (05.12.2026) */
})();
