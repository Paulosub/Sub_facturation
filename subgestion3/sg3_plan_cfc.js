/* ═══ Bloc 65 · Plan CFC de l'affaire chargé comme dans l'ancien logiciel (09.12.2026) ═══
   Paulo : « charger les CFC dans devis comme dans Deltaproject dans l'app qui sera déployée dans le NAS », puis « afficher la liste des CFC lorsque je crée
   un nouveau devis ». L'ancien logiciel copie le plan CFC standard (catalog ISSTANDARDCATALOG, français : « CFC », 796 positions) dans chaque affaire
   (projectcatalog CATALOGTYPECODE 0 + projectcatalogpos) ; l'affaire peut ensuite l'adapter. Le devis (Liste CFC), le choix du CFC d'une soumission
   (svPickCfc), l'attribution CFC des estimations (ecCfcCatalog) et l'import d'un devis d'une autre affaire lisent CE plan. Une affaire créée dans l'app
   n'en avait pas : Liste CFC vide (« Aucun plan comptable CFC dans cette affaire. »), soumission impossible (« Aucun catalogue n'a été attribué. »).
   Ici : copie du plan standard (même forme que 99TST, m40_couts.js) — à la création d'une affaire (sgEditAffaire, même enregistrement), et, pour une
   affaire qui n'en a pas encore, juste avant d'ouvrir un devis, une soumission, une estimation, le choix du CFC d'une nouvelle soumission ou l'import d'un
   devis. Écrit seulement par qui peut modifier le chantier de l'affaire (droit « chantier : écriture » et projet modifiable), jamais pendant l'essai d'un
   profil ; sinon rien n'est écrit et l'écran du moteur reste tel quel. Un plan déjà présent (même incomplet ou adapté) n'est jamais touché.
   Serveur du NAS : projectcatalog / projectcatalogpos font partie de SG_T_CHANTIER (même règle d'écriture) et sont gardés à la reprise quand
   l'app les a écrits (PROTECTED_IF_EDITED, serveur_deltasub.py). Limite : un plan déjà présent n'est jamais complété (un en-tête suffit). Débogage : window.SGPCFC. */
const SGPCFC_T=['catalog','catalogpos','projectcatalog','projectcatalogpos'];
function sgPlanCfcStd(){ return DS.all('catalog').find(c=>+c.ISSTANDARDCATALOG&&+c.LANGUAGECODE===2&&!+c.ISHIDDEN)||DS.all('catalog').find(c=>+c.ISSTANDARDCATALOG&&+c.LANGUAGECODE===2)||DS.get('catalog',101)||null; }
function sgPlanCfcManque(pid){ return pid!=null&&!DS.by('projectcatalog','PROJECT_ID',pid).some(c=>+c.CATALOGTYPECODE===0); }
/* opérations de la copie (tables chargées par l'appelant : SGPCFC_T) ; [] si le plan standard est introuvable ou vide */
function sgPlanCfcOps(pid){ const std=sgPlanCfcStd(); if(!std) return [];
  const cmpC=typeof cfcCmp==='function'?cfcCmp:(a,b)=>String(a)<String(b)?-1:String(a)>String(b)?1:0;
  const src=DS.by('catalogpos','CATALOG_ID',std.ID).slice().sort((a,b)=>cmpC(a.CODE,b.CODE)); if(!src.length) return [];
  const [cid]=DS.newIds('projectcatalog'), ids=DS.newIds('projectcatalogpos',src.length);
  return [{t:'projectcatalog',id:cid,val:{ID:cid,CATALOGTYPECODE:0,ISLICENCEREQUIRED:0,LANGUAGECODE:2,NAME:'CFC',TITLE:'CFC standard',VERSION:0,PROJECT_ID:pid}},
    ...src.map((x,i)=>({t:'projectcatalogpos',id:ids[i],val:{ID:ids[i],TEXT1:x.TEXT1??null,HINT:null,UNIT:null,TEXT2:x.TEXT2??null,CODE:x.CODE,PROJECTCATALOG_ID:cid}}))]; }
/* qui peut écrire le plan : comme le planning (projet modifiable) + droit « chantier : écriture » ; jamais pendant l'essai d'un profil (visite) */
function sgPlanCfcPeut(p){ try{ if(!p) return false; if(typeof SGESSAI!=='undefined'&&SGESSAI.etat().on) return false; if(!sgDroit('chantier','ecriture')) return false;
  return !!(sgAdmin()||sgDroit('projets_modifier','tous')||(sgDroit('projets_modifier','siens')&&sgMesProjets().has(String(p.ID)))); }catch(_){ return false; } }
const SGPCFC_COURS=new Map();
/* tables à charger pour une copie : le plan standard ; les plans des affaires (table lourde, ~18 Mo) seulement en base locale sans compteur
   d'identifiants (la numérotation doit alors voir les positions existantes) — relecture du 09.12.2026 */
function sgPlanCfcBesoin(){ const t=['catalog','catalogpos','projectcatalog'];
  if(!(typeof dsEstBureau==='function'&&dsEstBureau())&&!(+(DS.ids||{}).projectcatalogpos)) t.push('projectcatalogpos'); return t; }
/* assure le plan CFC de l'affaire ; renvoie true si un plan vient d'être copié. Une seule copie à la fois par affaire. Plan présent ou pas
   le droit : rien n'est chargé (projectcatalog, en-têtes des plans, est chargé au démarrage). */
async function sgPlanCfcAssurer(p){ if(!p||p.ID==null) return false; const pid=p.ID;
  if(SGPCFC_COURS.has(pid)) return SGPCFC_COURS.get(pid);
  if(!sgPlanCfcManque(pid)||!sgPlanCfcPeut(p)) return false;
  const pr=(async()=>{ const T=sgPlanCfcBesoin(); if(T.some(t=>!DS.loaded.has(t))) toast('Chargement du plan CFC…'); await DS.need(T);
    if(!sgPlanCfcManque(pid)) return false;   /* copié entre-temps (autre poste, relevé du NAS) */
    const ops=sgPlanCfcOps(pid); if(!ops.length) return false;
    try{ await DS.commit(ops); }catch(e){ console.warn('Plan CFC non chargé',e); return false; }
    toast('Plan CFC standard chargé dans l’affaire '+(p.NUMBER||'')+' ('+(ops.length-1)+' positions).'); return true; })();
  SGPCFC_COURS.set(pid,pr); try{ return await pr; } finally{ SGPCFC_COURS.delete(pid); } }
{ /* points d'entrée du moteur : la copie se fait AVANT l'écran (le devis lit son plan à l'ouverture) ; une erreur ne bloque jamais l'ouverture */
  const projDoc=(t,id)=>{ const d=DS.get(t,id); return d&&DS.get('project',d.PROJECT_ID); };
  const avant=async p=>{ try{ await sgPlanCfcAssurer(p); }catch(e){ console.warn(e); } };
  if(typeof dvOpen==='function'){ const f0=dvOpen; dvOpen=async function(id){ await avant(projDoc('costestimatedocument',id)); return f0.apply(this,arguments); }; }
  if(typeof svOpenDoc==='function'){ const f0=svOpenDoc; svOpenDoc=async function(id){ await DS.need(['devisdocument']).catch(()=>{}); await avant(projDoc('devisdocument',id)); return f0.apply(this,arguments); }; }
  if(typeof ecOpen==='function'){ const f0=ecOpen; ecOpen=async function(id){ await DS.need(['costplanningdocument']).catch(()=>{}); await avant(projDoc('costplanningdocument',id)); return f0.apply(this,arguments); }; }
  if(typeof svPickCfc==='function'){ const f0=svPickCfc; svPickCfc=async function(p){ await avant(p); return f0.apply(this,arguments); }; }
  if(typeof ch02dImportFromProject==='function'){ const f0=ch02dImportFromProject; ch02dImportFromProject=async function(p){ await avant(p); return f0.apply(this,arguments); }; }
  window.SGPCFC={besoin:sgPlanCfcBesoin,std:sgPlanCfcStd,manque:sgPlanCfcManque,ops:sgPlanCfcOps,peut:sgPlanCfcPeut,assurer:sgPlanCfcAssurer};
}
