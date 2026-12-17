/* ══ SUBGestion 3 — coquille « charte Substances » ═════════════════════════════════════════════════
   Ajouté après le script de DeltaSub par subgestion3/construire.py (même document : DS, go, VIEWS…).
   Navigation : barre principale (logo + domaines, style du site substances.ch) → barre bleu nuit des modules du domaine
   → barre contextuelle (outils, filtre). Chaque domaine a une vue d'ensemble (dom-<k>). Fiches projet / contact / membre,
   Accueil, Données. Les modules de l'app Facturation (fx-<onglet>) s'affichent dans le cadre #fx-frame (document
   Facturation.html embarqué, compressé dans #fx-src), piloté par goTab ; données inchangées (localStorage sa_*, IndexedDB). */
'use strict';
const NXI={
  sortie:'<path d="M14 4h5v16h-5"/><path d="M10 8l-4 4 4 4"/><path d="M6 12h10"/>',
  home:'<path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2h-4v-7H9v7H5a2 2 0 0 1-2-2Z"/>',briefcase:'<rect x="3" y="7" width="18" height="13"/><path d="M9 7V4.5h6V7M3 12.5h18M11 12.5v2h2v-2"/>',
  folder:'<path d="M3 6.5V19a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1V8.5a1 1 0 0 0-1-1h-8l-2-3H4a1 1 0 0 0-1 1Z"/>',
  crane:'<path d="M2 21h20M5 21V8l7-5 7 5v13"/><path d="M9 21v-6h6v6M9 11h6"/>',
  contacts:'<rect x="4" y="3" width="16" height="18"/><circle cx="12" cy="10" r="3"/><path d="M7.5 17.5c.7-2 2.4-3 4.5-3s3.8 1 4.5 3"/>',
  clock:'<circle cx="12" cy="12" r="9.5"/><path d="M12 6.5V12l3.5 2"/>',
  users:'<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18.5 14.8c1.7.8 2.8 2.5 3 5.2"/>',
  wallet:'<rect x="3" y="6" width="18" height="14"/><path d="M3 10h18M16 15h2"/><path d="M6 6V4h12v2"/>',
  library:'<path d="M5 3v18M10 3v18M15 4l4.5 16.5"/>',
  settings:'<path d="M20 7h-9M14 17H5"/><circle cx="17" cy="17" r="3"/><circle cx="7" cy="7" r="3"/>',
  search:'<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>', side:'<rect x="3" y="3" width="18" height="18"/><path d="M9 3v18"/>',
  back:'<path d="m15 18-6-6 6-6"/>', fwd:'<path d="m9 18 6-6-6-6"/>', arrow:'<path d="M5 12h14M13 6l6 6-6 6"/>',
  plus:'<path d="M12 5v14M5 12h14"/>', more:'<circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/><circle cx="5" cy="12" r="1"/>',
  pin:'<path d="M12 17v5M9 10.8a2 2 0 0 1-1.1 1.8l-1.8.9A2 2 0 0 0 5 15.2V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.8a2 2 0 0 0-1.1-1.8l-1.8-.9A2 2 0 0 1 15 10.8V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/>',
  edit:'<path d="M14.5 4.5l5 5L8 21H3v-5Z"/><path d="M12 7l5 5"/>', minus:'<path d="M5 12h14"/>',
  dup:'<rect x="8" y="8" width="13" height="13"/><path d="M16 8V3H3v13h5"/>',
  doc:'<path d="M14 2H5v20h14V7Z"/><path d="M14 2v5h5M8 13h8M8 17h8M8 9h3"/>',
  print:'<path d="M6 9V2h12v7"/><path d="M6 18H2V9h20v9h-4"/><path d="M6 14h12v8H6z"/>',
  filter:'<path d="M3 4h18l-7 8.5V19l-4 2v-8.5Z"/>',
  wrench:'<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-7.9 7.9l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 7.9-7.9z"/>',
  archive:'<rect x="3.5" y="4.5" width="17" height="4.5"/><path d="M5.5 9v10.5h13V9"/><path d="M10 13h4"/>',
  person:'<circle cx="12" cy="7.5" r="4"/><path d="M4.5 21c.7-4.2 3.6-6.5 7.5-6.5s6.8 2.3 7.5 6.5"/>',
  rh:'<rect x="3" y="5" width="18" height="15"/><path d="M9 5V3h6v2"/><circle cx="9" cy="11" r="2.4"/><path d="M5.6 17c.5-1.8 1.8-2.8 3.4-2.8s2.9 1 3.4 2.8M14.5 10.5h3.5M14.5 14h3.5"/>',
  tree:'<rect x="3" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><path d="M6.5 10v6H14"/>',
  gear:'<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
  list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h1M3 12h1M3 18h1"/>',
  info:'<circle cx="12" cy="12" r="9.5"/><path d="M12 16.5v-5M12 7.5v.5"/>',
  analyse:'<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-6"/>',
  import:'<path d="M21 15v6H3v-6"/><path d="m7 10 5 5 5-5M12 15V3"/>', export:'<path d="M21 15v6H3v-6"/><path d="m17 8-5-5-5 5M12 3v12"/>',
  save:'<path d="M3 5v15h18V8h-9l-2-3Z"/>',
  share:'<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/>',
  pdf:'<path d="M14 2H5v20h14V7Z"/><path d="M14 2v5h5M8 13h8M8 17h5"/>', moon:'<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
  prev:'<path d="m15 18-6-6 6-6"/>', next:'<path d="m9 18 6-6-6-6"/>', first:'<path d="m11 17-5-5 5-5M18 17l-5-5 5-5"/>', last:'<path d="m13 17 5-5-5-5M6 17l5-5-5-5"/>',
  today:'<rect x="8" y="8" width="8" height="8" fill="currentColor"/>',
  /* plein écran (07.11.2026, Paulo : proposition 1 « Coins de cadrage » parmi 5) : coins ouverts = entrer, coins repliés = quitter (bouton actif) */
  plein:'<path d="M3 8V3h5M16 3h5v5M21 16v5h-5M8 21H3v-5"/>', pleinq:'<path d="M8 3v5H3M16 3v5h5M21 16h-5v5M3 16h5v5"/>',
  timer:'<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M9.5 2h5"/>',
  receipt:'<path d="M5 2v20l2.3-1.5L9.7 22l2.3-1.5 2.3 1.5 2.4-1.5L19 22V2l-2.3 1.5L14.3 2 12 3.5 9.7 2 7.3 3.5Z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
  building:'<path d="M4 22V2h12v20M16 8h4v14M2 22h20"/><path d="M8 6h4M8 10h4M8 14h4M10 18v4"/>',
  phone:'<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
  mail:'<rect x="2" y="4" width="20" height="16"/><path d="m2 5 10 8 10-8"/>', map:'<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
  cal:'<rect x="3" y="4" width="18" height="18"/><path d="M16 2v4M8 2v4M3 10h18"/>', check:'<path d="M20 6 9 17l-5-5"/>',
  task:'<rect x="3" y="5" width="6" height="6"/><path d="m3 17 2 2 4-4M13 6h8M13 12h8M13 18h8"/>',
  trend:'<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>', cmd:'<path d="M5 12h14M12 5l7 7-7 7"/>',
  coins:'<circle cx="9" cy="9" r="6"/><path d="M15.1 9.6A6 6 0 1 1 9.6 15.1"/>', ruler:'<path d="M3 17 17 3l4 4L7 21z"/><path d="m7 13 2 2M10 10l2 2M13 7l2 2"/>',
  pv:'<rect x="5" y="4" width="14" height="18"/><path d="M9 2h6v4H9zM8.5 11h7M8.5 15h7M8.5 19h4"/>', contrat:'<path d="M14 2H5v20h14V7Z"/><path d="M14 2v5h5"/><path d="M8 17c1.5-2 2.5-.5 3.5 0s2-.5 4.5-1.5"/>',
  calc:'<rect x="4" y="2" width="16" height="20"/><path d="M8 6h8v4H8zM8 14h.5M12 14h.5M16 14h.5M8 18h.5M12 18h.5M16 18h.5"/>',
  gauge:'<path d="M4 18a8 8 0 1 1 16 0"/><path d="m12 18 4-5"/>', urgent:'<path d="M12 3 2 21h20Z"/><path d="M12 10v5M12 18v.5"/>',
  db:'<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
  image:'<rect x="3" y="4" width="18" height="16"/><circle cx="9" cy="10" r="2"/><path d="m3 18 6-5 4 3 3-2 5 4"/>', tag:'<path d="M3 3h9l9 9-9 9-9-9Z"/><circle cx="8" cy="8" r="1.5"/>',
  star:'<path d="m12 3 2.8 5.8 6.2.9-4.5 4.4 1 6.2L12 17.4l-5.5 2.9 1-6.2L3 9.7l6.2-.9z"/>', group:'<circle cx="8" cy="9" r="3"/><circle cx="16" cy="9" r="3"/><path d="M2 20c.5-3 2.8-5 6-5s5.5 2 6 5M14 15.2c.6-.1 1.3-.2 2-.2 3.2 0 5.5 2 6 5"/>'
};
const nxSvg=(n,cls)=>'<svg'+(cls?' class="'+cls+'"':'')+' viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="square" stroke-linejoin="miter">'+(NXI[n]||NXI.list)+'</svg>';
icon=function(n){ return NXI[n]?nxSvg(n):`<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">${ICO[n]||''}</svg>`; };
/* barres d'outils : icône + libellé (masqué dans les colonnes étroites) */
const SG_LBL={plus:'Nouveau',edit:'Modifier',minus:'Supprimer',dup:'Dupliquer',doc:'Documents',print:'Imprimer',filter:'Filtre',wrench:'Configuration',person:'Intervenants',tree:'Subdivisions',
  gear:'Fonctions',list:'Liste',info:'Infos',analyse:'Analyse',import:'Importer',export:'Exporter',save:'Modèles',share:'Partager',pdf:'PDF',moon:'Veille'};
const sgIbtn0=ibtn;
ibtn=function(b){ if(b&&b.i==='today'&&/^Plein écran/.test(String(b.t||''))) b=Object.assign({},b,{i:b.on?'pleinq':'plein',t:b.on?'Quitter le plein écran':'Plein écran'});   /* bouton plein écran du moteur (soumission) : coins de cadrage au lieu du carré plein */
  const el=sgIbtn0(b);
  try{ if(b&&b.i&&!b.label&&el.tagName==='BUTTON'&&!/^(prev|next|first|last|today|plein|pleinq)$/.test(b.i)){ const t=String(b.t||'').replace(/\s*…$/,'').trim(), lb=t&&t.length<=16?t:SG_LBL[b.i];
    if(lb){ const s=document.createElement('span'); s.className='lb'; s.textContent=lb; el.insertBefore(s,el.querySelector('.dd')); } } }catch(_){}
  return el; };

/* icône du chapitre « Proposition » et de la carte des projets (21.11.2026) : carte pliée */
Object.assign(NXI,{carte:'<path d="M3 6.5l6-2.5 6 2.5 6-2.5v13.5l-6 2.5-6-2.5-6 2.5z"/><path d="M9 4v13.5M15 6.5V20"/>'});
/* ── Domaines et modules (ordre de la barre principale) ── */
const SG_DOM=[
  {k:'accueil',t:'Cockpit',ico:'home',items:[{v:'nx-home',t:'Aujourd’hui'}]},
  /* Affaires (18.10.2026) : liste des affaires | domaines d'affaire | contenu ; écrans du moteur repris sous affd-* (sg3_plus.js, bloc 20)
     pour que le menu reste distinct de Projets */
  {k:'affaires',t:'Affaires',ico:'briefcase',d:'Gestion des affaires du bureau : liste des affaires, domaines d’affaire et contenu.',items:[
    {v:'affd-gestion',t:'Liste des affaires',ico:'list',d:'Créer, modifier et configurer les affaires : phases, activités, tarifs.'},   /* « Gestion » renommé « Liste des affaires » (23.10.2026, demande de Paulo) */
    /* « Controlling » (affd-controlling) déplacé dans Réglages ▸ Archives le 23.10.2026, à la demande de Paulo (gardé pour un usage ultérieur) */
    /* « Mes affaires » (affd-mes) retiré du chapitre le 23.10.2026, à la demande de Paulo (l'écran reste défini, hors menu) */
    /* « Toutes les affaires » (affd-toutes) retiré du menu le 23.10.2026, à la demande de Paulo (l'écran reste défini, hors menu) */]},
  {k:'projets',t:'Projets',ico:'folder',d:'Les projets du bureau : intervenants, documents, séances, notes, tâches et contrats.',items:[
    {v:'nx-mesprojets',t:'Mes projets',ico:'person',hero:1,d:'La liste de vos projets ; un clic ouvre la page du projet et ses domaines : intervenants, documents, séances, notes, tâches, contrats…'},
    /* grp : sous-menu dépliable « Tâches » (18.10.2026) ; st = libellé court dans le sous-menu */
    {v:'taches-urgent',t:'Tâches urgentes',st:'Urgent',grp:'Tâches',ico:'urgent',d:'Les tâches à traiter en priorité.'},
    {v:'taches-encours',t:'Tâches en cours',st:'En cours',grp:'Tâches',ico:'task',d:'Les tâches en traitement.'},
    {v:'taches-regle',t:'Tâches réglées',st:'Réglé',grp:'Tâches',ico:'check',d:'Les tâches terminées.'}]},
  {k:'temps',t:'Heures',ico:'clock',d:'Saisie et contrôle des heures de travail.',items:[   /* chapitre « Temps » renommé « Heures » le 24.10.2026 (demande de Paulo) ; clé temps inchangée */
    {v:'h-saisie',t:'Feuille d’heures',ico:'timer',hero:1,d:'Saisie des heures par projet, jour après jour.'},
    /* Rapport des heures (04.12.2026, Paulo : « ajouter rapport des heures pour tous les utilisateurs comme dans Deltaproject » ; ex-« Rapports de temps »
       d'Archives ▸ Heures) : le rapport du moteur (h-rapport) — semaine, mois, année, vacances, journal mensuel — ouvert à tous les profils ; chacun voit le sien
       (ch08bMyStaffs), l'administrateur tous les collaborateurs */
    {v:'h-rapport',t:'Rapport des heures',ico:'analyse',d:'Heures saisies et prévues, soldes, vacances : par semaine, mois, année, journal mensuel.'},
    /* « Journal des heures » (h-journal) déplacé dans Archives ▸ Heures le 24.11.2026 (demande de Paulo) */
    /* Analyse des heures et ses quatre modules (15.11.2026, proposition 1 « Modules au menu » choisie par Paulo ; écrans : sg3_analyse_heures.js) : jamais pour le
       profil collaborateur (SG_VUE_DROIT, sg3_plus.js) ; les quatre anciennes entrées d'Administration (adm-ctl-*, adm-ana-*) y renvoient */
    /* les quatre modules retirés du menu de gauche le 24.11.2026 (demande de Paulo) : hide (écrans, droits et fil d'Ariane gardés), on y va par les tuiles de
       l'Analyse des heures, qui reste surlignée dans le menu (parent) */
    {v:'nx-ah',t:'Analyse des heures d’affaires',ico:'analyse',d:'Heures des affaires : chiffres de la période, affaires actives et accès aux deux modules.'},
    {v:'nx-ah-ctlh',hide:1,parent:'nx-ah',t:'Contrôle des heures d’affaires',ico:'check',d:'Vérifier et approuver les heures d’une affaire, semaine par semaine.'},
    {v:'nx-ah-anah',hide:1,parent:'nx-ah',t:'Critères d’analyse des heures',ico:'filter',d:'Analyser les heures d’une affaire par ouvrage, activité, phase et collaborateur ; statut Facturable / Facturé, documents et rapports.'},
    /* Contrôle des heures collaborateurs (ex-« Analyse des heures des collaborateurs », renommée le 27.11.2026 à la demande de Paulo) */
    /* Analyse des heures des collaborateurs (26.11.2026, Paulo : « ajoute ici analyse des heures collaborateurs » ; même principe que l'Analyse des heures
       d'affaires, par collaborateur ; accès comme elle) */
    /* Contrôle des frais et Critères d'analyse des frais : chapitre Notes de frais (25.11.2026) */]},
  /* chapitre « Notes de frais » (25.11.2026, Paulo : « avec le même principe, créer un menu note de frais » ; choix : saisie + Analyse des frais, les frais retirés de
     l'Analyse des heures) : même principe que Heures — la saisie, puis l'analyse (liste des affaires → page de l'affaire → tuiles, module affiché dessous ;
     sg3_analyse_heures.js). dom:'temps' : droits, code d'accès et visuel du chapitre Heures (visuel épuré de la saisie des notes de frais, sg3_temps.js) */
  {k:'ndf',t:'Notes de frais',ico:'receipt',d:'Saisie et contrôle des notes de frais.',items:[
    {v:'frais',t:'Notes de frais',dom:'temps',ico:'receipt',hero:1,d:'Notes de frais par collaborateur et par projet.'},   /* venu d'Archives ▸ Heures le 25.11.2026 */
    /* Rapport des notes de frais (05.12.2026, Paulo : « rapport des notes de frais avec le même fonctionnement et classement que les heures ») : sg3_rapport_frais.js */
    {v:'frais-rapport-sg',t:'Rapport des notes de frais',dom:'temps',ico:'analyse',d:'Notes de frais par semaine, mois, année ; journal mensuel et annuel.'},
    {v:'nx-af',t:'Analyse des frais',dom:'temps',ico:'analyse',d:'Frais des affaires : chiffres de la période, affaires actives et accès aux deux modules.'},
    {v:'nx-ah-ctlf',hide:1,parent:'nx-af',dom:'temps',t:'Contrôle des frais',ico:'receipt',d:'Vérifier et approuver les notes de frais d’une affaire, par mois ou par année.'},
    {v:'nx-ah-anaf',hide:1,parent:'nx-af',dom:'temps',t:'Critères d’analyse des frais',ico:'coins',d:'Analyser les frais d’une affaire par genre de frais, phase et collaborateur ; statut Facturable / Facturé, documents et rapports.'}]},
  {k:'contacts',t:'Contacts',ico:'contacts',d:'Entreprises, mandataires, maîtres d’ouvrage et personnes : coordonnées, catégories et listes.',items:[
    {v:'adr-entites',t:'Annuaire',ico:'contacts',hero:1,d:'Sociétés, personnes, familles… et leurs adresses.'},
    {v:'adr-liste',t:'Liste des adresses',ico:'list',d:'Toutes les adresses, triables et filtrables.'},   /* « Toutes les adresses » renommé le 24.10.2026 (demande de Paulo) */
    {v:'adr-groupes',t:'Listes de diffusion',ico:'group',d:'Groupes d’adresses pour les envois et les étiquettes.'},
    {v:'adr-props',t:'Catégories',ico:'tag',d:'Propriétés et catégories attribuées aux adresses.'}]},
  /* Chantier : retiré du menu de gauche à la demande (20.10.2026, menu:0) ; ses modules restent ouverts par la page du projet,
     le tableau de bord du projet (onglet Chantier), la vue d'ensemble « dom-chantier » et ⌘K */
  {k:'chantier',t:'Chantier',ico:'crane',menu:0,d:'Du coût estimé au décompte final : estimations, devis, appels d’offres, contrôle des coûts et PV.',items:[
    {v:'coplan',t:'Estimations',ico:'ruler',d:'Estimations du coût par éléments.'},
    {v:'devis',t:'Descriptifs & devis',ico:'doc',hero:1,d:'Devis descriptifs par CFC : positions, quantités et prix.'},
    {v:'soum',t:'Appels d’offres',ico:'mail',d:'Soumissions aux entreprises, offres et comparatifs.'},
    {v:'coco',t:'Contrôle des coûts',ico:'coins',d:'Budget, adjudications, avenants, factures et coût final prévisible.'},
    {v:'fx-pv-chantier',t:'PV de chantier',ico:'pv',d:'Procès-verbaux des séances de chantier : annotation, envoi, PDF.'}]},
  {k:'equipe',t:'Équipe',menu:0,ico:'users',d:'Les collaborateurs du bureau et le temps de l’équipe.',items:[]},   /* retiré du menu le 25.10.2026 : ses écrans sont dans Administration (sous-menu, dom:'equipe') */
  /* Ressources humaines (07.10.2026) : gestion du personnel, réservée à l'administrateur (droits « équipe : taux » et « réglages ») */
  {k:'rh',t:'Ressources humaines',menu:0,ico:'rh',d:'Gestion du personnel : contrats de travail, occupation et effectif, heures dues et vacances, bouclement annuel, coût de revient et planification.',items:[]},   /* retiré du menu le 25.10.2026 : ses écrans sont dans Administration (sous-menu, dom:'rh') */
  {k:'facturation',t:'Facturation',menu:0,ico:'receipt',d:'Contrats d’honoraires SIA, factures et acomptes, documents PDF du bureau et cockpit.',items:[]},   /* retiré du menu le 25.10.2026 : ses écrans sont dans Administration (sous-menu, dom:'facturation') */
  {k:'finances',t:'Finances',menu:0,ico:'wallet',d:'Contrats et facturation des projets, rentabilité, clients et indicateurs du bureau.',items:[]},   /* retiré du menu le 25.10.2026 : ses écrans sont dans Administration (sous-menu, dom:'finances') */
  {k:'biblio',t:'Bibliothèque',ico:'library',d:'Modèles de documents, de projets, d’adresses et ressources graphiques.',items:[
    {v:'tpl-documents',t:'Documents types',ico:'doc',hero:1,d:'Modèles de lettres, factures et documents.'},
    {v:'tpl-projectTemplates',t:'Projets types',ico:'folder',d:'Modèles pour créer des projets.'},
    {v:'tpl-staffTemplates',t:'Profils d’équipe',ico:'person',d:'Modèles de collaborateurs.'},
    {v:'tpl-timeTemplates',t:'Horaires types',ico:'clock',d:'Horaires et temps de travail.'},
    {v:'tpl-expensesTemplates',t:'Notes de frais types',ico:'receipt',d:'Types de frais.'},
    {v:'tpl-managementTemplates',t:'Gestion types',ico:'gear',d:'Modèles de management.'},
    {v:'tpl-addressTemplates',t:'Formats d’adresse',ico:'contacts',d:'Mise en forme des adresses.'},
    {v:'tpl-labelTemplates',t:'Étiquettes',ico:'tag',d:'Planches d’étiquettes.'}]},
  /* « Images » (tpl-images) et « Fonds de page » (tpl-backgrounds) retirés du menu le 30.10.2026 (demande de Paulo) : écrans du moteur gardés
     (DeltaSub.html seul), données gardées (collections image et arriereplan : les modèles d'impression du moteur s'en servent) */
  /* chapitre « Admin » (24.10.2026, demande de Paulo) : l'administration de l'app, retirée d'Équipe (Gestion des utilisateurs) et de Réglages ;
     mêmes droits que Réglages (sgVueOk : droit « réglages ») et protégé par le code d'accès comme lui (SG_ACC_DEF, sgAcces) */
  /* chapitre « Administration » (24.10.2026, demande de Paulo « un menu administration pour l'admin qui contient l'analyse des heures, le contrôle
     des heures ; les collaborateurs n'auront pas accès à ces informations ») : administrateur seulement (sgVueOk), protégé par le code d'accès */
  {k:'administration',t:'Administration',ico:'gauge',nav:0,d:'Contrôle et analyse des heures, équipe, ressources humaines, facturation et finances du bureau.',items:[
    /* les quatre tuiles du Controlling recopiées ici le 24.10.2026 (adm-ctl-heures, adm-ana-heures, adm-ctl-frais, adm-ana-frais) sont devenues, le 15.11.2026, les
       modules du chapitre Heures (nx-ah-*, sg3_analyse_heures.js, qui y renvoie ces identifiants) ; Administration garde le Contrôle des heures et la Situation des heures */
    /* Contrôle des heures collaborateurs déplacé du chapitre Heures (03.12.2026, Paulo : « déplacer contrôle dans administration ») ; dom:'temps' = mêmes droits et même visuel qu'avant */
    {v:'nx-ahc',dom:'temps',t:'Contrôle des heures collaborateurs',ico:'users',d:'Heures des collaborateurs : liste des collaborateurs et accès aux deux modules.'},
    /* Rapport des heures des collaborateurs (04.12.2026, Paulo : « la vision des heures des collaborateurs uniquement dans administration ») : le rapport du chapitre
       Heures avec le choix du collaborateur (sg3_feuille.js) ; dans Heures, chacun ne voit plus que le sien */
    {v:'h-rapport-adm',t:'Rapport des heures des collaborateurs',ico:'analyse',d:'Rapport des heures de chaque collaborateur : semaine, mois, année, journal, vacances, heures supplémentaires.'},
    {v:'frais-rapport-sg-adm',t:'Rapport des notes de frais des collaborateurs',ico:'analyse',d:'Rapport des notes de frais de chaque collaborateur : semaine, mois, année, journal mensuel et annuel.'},
    {v:'nx-situation',t:'Situation des heures',ico:'analyse',d:'Heures par projet, par collaborateur, par phase ou par mois ; export.'},
    /* Équipe, Ressources humaines, Facturation et Finances regroupés ici en sous-menus (25.10.2026, demandes de Paulo « glisser … dans admin ») :
       dom = chapitre d'origine (droits, code d'accès, visuel) ; les chapitres d'origine restent dans SG_DOM, hors menu (menu:0, items vides) */
    {v:'collab-actuels',grp:'Ressources humaines',dom:'equipe',t:'Collaborateurs',ico:'users',d:'L’équipe actuelle du bureau.'},
    {v:'collab-tous',hide:1,parent:'collab-actuels',grp:'Ressources humaines',dom:'equipe',t:'Tous les collaborateurs',ico:'group',d:'Collaborateurs actuels et anciens.'},
    {v:'collab-anciens',hide:1,parent:'collab-actuels',grp:'Ressources humaines',dom:'equipe',t:'Anciens collaborateurs',ico:'list',d:'Collaborateurs ayant quitté le bureau.'},
    {v:'mg-heures',grp:'Ressources humaines',dom:'equipe',t:'Temps de l’équipe',ico:'clock',d:'Heures de tous les collaborateurs par projet.'},
    {v:'nx-occupation',grp:'Ressources humaines',dom:'rh',t:'Occupation et effectif',ico:'gauge',d:'Taux d’occupation de chacun mois par mois, effectif et ETP, charge de travail du mois et échéances RH (temps d’essai, préavis, fins de contrat).'},
    {v:'nx-contrats-travail',grp:'Ressources humaines',dom:'rh',t:'Contrats de travail',ico:'contrat',d:'Engagements, avenants annuels, fins de contrat et décomptes de sortie, selon la CCT vaudoise.'},
    {v:'nx-cct',grp:'Ressources humaines',dom:'rh',t:'Heures dues et vacances',ico:'cal',d:'Heures dues et droit aux vacances selon la CCT vaudoise, jours fériés vaudois.'},
    {v:'nx-bouclement',grp:'Ressources humaines',dom:'rh',t:'Bouclement annuel',ico:'check',d:'Heures supplémentaires et soldes de vacances : validation, report sur l’année suivante.'},
    {v:'nx-coutrevient',grp:'Ressources humaines',dom:'rh',t:'Coût de revient',ico:'coins',d:'Coût horaire de chaque collaborateur : salaire, charges, frais généraux, heures productives ; taux internes.'},
    {v:'mg-planning',grp:'Ressources humaines',dom:'rh',t:'Planification RH',ico:'cal',d:'Disponibilité, occupation et attribution des collaborateurs aux projets ; marge et encaissements prévus.'},
    {v:'mg-collab',grp:'Ressources humaines',dom:'rh',t:'Suivi RH',ico:'person',d:'Durées prévues, heures à effectuer, soldes.'},
    {v:'fx-contrats',grp:'Facturation',dom:'facturation',t:'Contrats d’honoraires',ico:'contrat',d:'Liste des contrats : versions, envoi, signature, offre PDF.'},
    {v:'fx-calchono',grp:'Facturation',dom:'facturation',t:'Calcul d’honoraires',ico:'calc',d:'Calcul selon SIA 102, contrat et offre d’honoraires.'},
    {v:'fx-factures',grp:'Facturation',dom:'facturation',t:'Factures',ico:'receipt',d:'Factures, acomptes, échéances et paiements.'},
    {v:'fx-saisie',grp:'Facturation',dom:'facturation',t:'Saisie de facture',ico:'edit',d:'Établir une facture ou un acompte à partir d’un contrat.'},
    {v:'nx-valider',grp:'Facturation',dom:'facturation',t:'À valider',ico:'check',d:'Contrats et factures préparés par les chefs de projet : validation par l’administrateur.'},
    {v:'fx-cockpit',grp:'Facturation',dom:'facturation',t:'Cockpit',ico:'gauge',d:'Tableau de bord des honoraires et de la facturation.'},
    {v:'fx-cockpit2',grp:'Facturation',dom:'facturation',t:'Cockpit analytique',ico:'trend',d:'Analyses et tendances de la facturation.'},
    {v:'nx-renta',grp:'Finances',dom:'finances',t:'Rentabilité des projets',ico:'coins',d:'Honoraires, coût de revient, facturé, encaissé et marge de chaque projet, avec alertes.'},
    {v:'nx-apports',grp:'Finances',dom:'finances',t:'Apports de projets',ico:'person',d:'Commission des collaborateurs sur les mandats qu’ils apportent : projets concernés, taux selon le contrat de travail, versements et évolution du solde à verser.'},
    {v:'mg-controlling',grp:'Finances',dom:'finances',t:'Controlling',ico:'trend',d:'Controlling : membres, projets, marges.'},
    {v:'mg-contrats',grp:'Finances',dom:'finances',t:'Contrats des projets',ico:'contrat',d:'Contrats, sous-traitants, échéancier et encaissements.'},
    {v:'mg-factures',grp:'Finances',dom:'finances',t:'Facturation des projets',ico:'receipt',d:'Factures d’honoraires, encaissements et QR.'},
    {v:'fact-controle',grp:'Finances',dom:'finances',t:'Suivi des factures',ico:'check',d:'Factures planifiées, envoyées, rappels, payées.'},
    {v:'mg-mo',grp:'Finances',dom:'finances',t:'Clients',ico:'building',d:'Suivi par maître d’ouvrage.'},
    {v:'mg-reporting',grp:'Finances',dom:'finances',t:'Indicateurs',ico:'analyse',d:'Chiffres-clés, heures supplémentaires, comparaisons.'},
    {v:'mg-genres',grp:'Finances',dom:'finances',t:'Types de projets',ico:'tag',d:'Genres de projets et leur paramétrage.'}]},
  /* « Admin » renommé « Réglages » le 24.10.2026 (demande de Paulo) ; clé admin inchangée */
  {k:'admin',t:'Réglages',ico:'wrench',nav:0,d:'Comptes et droits des utilisateurs, accès protégé, administration, paramètres et préférences de l’app.',items:[
    {v:'nx-utilisateurs',t:'Gestion des utilisateurs',ico:'person',hero:1,d:'Comptes de l’app : identifiants, mots de passe, fonctions et droits.'},
    {v:'nx-profils',t:'Profils et accès',ico:'users',d:'Droits des chefs de projet et des collaborateurs ; profil de chaque compte.'},
    {v:'nx-acces',t:'Accès protégé',ico:'pin',d:'Code d’accès pour Facturation, Finances, Administration, Réglages et Configuration.'},
    {v:'config',t:'Administration',ico:'settings',d:'Paramètres, propriétés, droits et listes.'},
    {v:'nx-parametres',t:'Paramètres système',ico:'settings',d:'Pays, monnaie et TVA, présentation des adresses, protection des documents.'},
    {v:'nx-preferences',t:'Préférences',ico:'person',d:'Langue des documents, initiales et signature de l’utilisateur du poste.'}]},
  /* chapitre « Réglages » renommé « Configuration » le 24.10.2026 (demande de Paulo) ; clé reglages inchangée */
  {k:'reglages',t:'Configuration',ico:'settings',nav:0,d:'Données, sauvegardes et visuel de l’app.',items:[
    {v:'nx-data',t:'Données & sauvegarde',ico:'db',hero:1,d:'Export et import de la base de gestion.'},
    {v:'fx-backup',t:'Sauvegarde Facturation',ico:'save',d:'Contrats, factures et registres Facturation : export, import, sauvegarde automatique.'},
    {v:'nx-reunir',t:'Réunir les registres',ico:'group',d:'Un seul registre par donnée : adresses, heures, liens contrats ↔ projets.'}]},
  /* chapitre « Proposition » (21.11.2026, Paulo : « je valide la proposition 1, mais en attendant ne pas l'intégrer dans le cockpit, enregistre cette proposition
     dans un nouvel onglet Proposition, pour que je puisse travailler dedans avant de l'appliquer à l'app ») : propositions validées, gardées ici tant qu'elles ne
     sont pas reportées dans l'app ; administrateur seulement (sgVueOk, sg3_plus.js). Écrans : sg3_proposition.js (bloc 58). */
  {k:'proposition',t:'Proposition',ico:'carte',nav:0,d:'Propositions validées, à travailler ici avant de les reporter dans l’app.',items:[
    {v:'nx-carte',t:'Carte des projets',ico:'carte',hero:1,d:'Proposition 1 « Carte et panneau » pour le Cockpit, validée le 21.11.2026 : la position des projets sur la carte ; un clic sur un projet ouvre son résumé.'},
    /* cinq variantes de carte et d'organisation de la fenêtre (23.11.2026, Paulo : « conserve toutes les propositions dans Proposition, les 5 variantes ») :
       écrans de sg3_carte_variantes.js (bloc 60) */
    {v:'nx-carte-v1',grp:'Carte · variantes',t:'1 Atlas des régions',ico:'carte',d:'Plan au trait, communes hachurées selon la densité des projets, index numéroté par commune ou district.'},
    {v:'nx-carte-v2',grp:'Carte · variantes',t:'2 Relevé · densité',ico:'carte',d:'Relevé aux couleurs de la charte (cinq palettes à l’essai) : grille kilométrique de la densité des projets sur toute la largeur, relevés dessous qui filtrent la carte (année, type, distance, communes).'},
    {v:'nx-carte-v3',grp:'Carte · variantes',t:'3 Nuit · chantiers en cours',ico:'carte',d:'Carte en négatif : chantiers en cours en jaune, rayons et distances depuis le bureau, planning des chantiers.'},
    {v:'nx-carte-v4',grp:'Carte · variantes',t:'4 Flux · portefeuille',ico:'carte',d:'Diagramme de flux région → type → avancement relié à la carte.'},
    {v:'nx-carte-v5',grp:'Carte · variantes',t:'5 Billets · fiches',ico:'carte',d:'Plan au trait rouge, un billet par projet, parcours des phases du projet choisi.'},
    {v:'nx-carte-v6',grp:'Carte · variantes',t:'6 Planche · sites',ico:'carte',d:'Aquarelle verte : carte d’ensemble et une vignette du site de chaque projet, triée par activité, avancement, commune ou numéro.'},
    {v:'nx-carte-v7',grp:'Carte · variantes',t:'7 Chronologie',ico:'carte',d:'L’histoire du bureau mois par mois : projets actifs, commencés, finis ; lecture animée et frise des heures.'},
    {v:'nx-carte-v8',grp:'Carte · variantes',t:'8 Relief · colonnes',ico:'carte',d:'Plan incliné : une colonne par projet (heures saisies, prévues, des 30 jours ou honoraires), couleur = avancement.'},
    {v:'nx-carte-v9',grp:'Carte · variantes',t:'9 Réseau · équipe et clients',ico:'carte',d:'Arcs du bureau vers les projets d’un collaborateur ; projets d’un même maître de l’ouvrage reliés.'},
    {v:'nx-carte-v10',grp:'Carte · variantes',t:'10 Cartogramme · communes',ico:'carte',d:'Une case par commune, chiffres et finances par commune et par district.'},
    /* propositions d’organisation du Cockpit (05.12.2026, Paulo : « enregistrer les propositions dans Proposition et garder la version actuelle ») :
       écrans de sg3_cockpit_variantes.js (bloc 64) ; le Cockpit (nx-home) reste celui d’aujourd’hui */
    {v:'nx-ckp-1',grp:'Cockpit · propositions',t:'1 Ma journée',ico:'home',d:'Bandeau personnel, une seule liste « À faire » classée par priorité, mes projets à côté.'},
    {v:'nx-ckp-2',grp:'Cockpit · propositions',t:'2 Semaine en frise',ico:'home',d:'Le temps d’abord : la semaine et le mois en cases, les jours sans heures se voient d’un coup d’œil.'},
    {v:'nx-ckp-3',grp:'Cockpit · propositions',t:'3 Trois colonnes',ico:'home',d:'Heures, projets et tâches côte à côte : un grand chiffre puis la liste ; le bureau à part pour l’administrateur.'},
    {v:'nx-ckp-4',grp:'Cockpit · propositions',t:'4 Fil des priorités',ico:'home',d:'Une seule colonne à lire de haut en bas : en retard, cette semaine, à suivre, mes projets.'},
    {v:'nx-ckp-5',grp:'Cockpit · propositions',t:'5 Tuiles',ico:'home',d:'Grandes tuiles à lire d’un regard : un chiffre par sujet, toute la tuile ouvre son écran.'},
    {v:'nx-ckp-6',grp:'Cockpit · propositions',t:'6 Échéancier',ico:'home',d:'Six semaines sur une frise : un jour par colonne, heures et échéances posées à leur date, liste numérotée dessous.'},
    {v:'nx-ckp-7',grp:'Cockpit · propositions',t:'7 Onglets',ico:'home',d:'Une colonne fixe pour moi, mon temps et mes actions ; à droite des onglets, un seul sujet à la fois.'},
    {v:'nx-ckp-8',grp:'Cockpit · propositions',t:'8 Tout sur un écran',ico:'home',d:'Grille dense de blocs de tailles différentes, lisible sans défiler.'},
    {v:'nx-ckp-9',grp:'Cockpit · propositions',t:'9 Par projet',ico:'home',d:'Tout rangé par projet : une fiche par projet avec ses tâches, alertes et refus ; le hors-projet à part.'},
    {v:'nx-ckp-10',grp:'Cockpit · propositions',t:'10 Le point du jour',ico:'home',d:'Un court texte fait le point, puis une liste de contrôle numérotée des actions à faire.'}]},
  /* chapitre « Archives » (24.10.2026, demande de Paulo : « créer un menu archive, laisse-le vide pour le moment ») ; vide:1 = affiché à
     l'administrateur même sans module (sgSide) */
  {k:'archives',t:'Archives',ico:'archive',nav:0,vide:1,d:'Anciens modules et registres gardés pour consultation.',items:[
    {v:'aff-controlling',t:'Suivi & écarts',ico:'trend',d:'Contrôle des heures et des frais, critères d’analyse et rapports (ancien Controlling, venu du chapitre Projets le 24.10.2026).'},
    {v:'aff-gestion',t:'Registre',ico:'list',d:'Créer, modifier et configurer les projets : phases, activités, tarifs, intervenants, subdivisions, modèles (venu du chapitre Projets le 24.10.2026).'},
    /* « Favoris » (adr-favoris) et « Recherche avancée » (adr-chercher) retirés du menu le 15.11.2026 (Paulo, deux fois « supprimer ») : écrans du moteur gardés dans
       DeltaSub.html ; « Mes favoris » se lit dans Contacts ▸ Listes de diffusion, la recherche se fait dans l'Annuaire et la Liste des adresses ; go les y ramène (sg3_plus.js) */
    {v:'affd-controlling',dom:'reglages',t:'Controlling',ico:'trend',d:'Ancien Controlling du chapitre Affaires : contrôle des heures et des frais, critères d’analyse (gardé pour un usage ultérieur).'},
    {v:'mq-vignettes-pdf',grp:'Maquettes',dom:'reglages',t:'Vignettes des PDF',ico:'pdf',d:'Variante C du statut des PDF du devis (10.11.2026), gardée pour plus tard : maquette avec des données d’exemple.'},
    {v:'mq-ecritures-a',grp:'Maquettes',dom:'reglages',t:'Fenêtres des écritures · Avant / après',ico:'trend',d:'Proposition A des fenêtres de mutation, de paiement et de contrat du contrôle des coûts (11.11.2026), gardée pour plus tard : maquette avec des données d’exemple.'},
    {v:'mq-bon-arrete-4',grp:'Maquettes',dom:'reglages',t:'Bon de paiement et arrêté · Deux colonnes',ico:'pdf',d:'Variante 4 des maquettes du bon de paiement et de l’arrêté de compte (14.11.2026), gardée pour plus tard : maquette avec des données d’exemple.'},
    {v:'mq-conditions-1',grp:'Maquettes',dom:'reglages',t:'Conditions générales · propositions 1 à 5',ico:'pdf',d:'Propositions 1 à 5 de mise en page des conditions générales d’un appel d’offres (22.11.2026), gardées pour plus tard : maquette avec des données d’exemple.'},
    {v:'mq-conditions-2',grp:'Maquettes',dom:'reglages',t:'Conditions générales · propositions 6 à 10',ico:'pdf',d:'Propositions 6 à 10 de mise en page des conditions générales d’un appel d’offres (22.11.2026), gardées pour plus tard : maquette avec des données d’exemple.'},
    /* sous-menu « Heures » (Configuration → Archives le 24.10.2026, demande de Paulo) : dom:'temps' garde leurs droits, leur code d'accès et leur
       visuel — les collaborateurs ont toujours accès à leurs notes de frais et rapports de temps */
    {v:'h-journal',t:'Journal des heures',hide:1,grp:'Heures',dom:'temps',ico:'list',d:'Les saisies de la semaine, jour par jour, pour l’information du collaborateur (venu du chapitre Heures le 24.11.2026).'},
    /* « Rapports de temps » (h-rapport) remis dans le chapitre Heures le 04.12.2026 sous le nom « Rapport des heures » */
    {v:'h-dispo',t:'Disponibilités',grp:'Heures',dom:'temps',ico:'cal',d:'Disponibilité des collaborateurs.'},
    /* « Notes de frais » (frais) : chapitre Notes de frais depuis le 25.11.2026 */
    {v:'frais-rapport',t:'Rapport des notes de frais',grp:'Heures',dom:'temps',ico:'analyse',d:'Rapport des notes de frais.'},
    /* venus de Configuration le 24.10.2026 (demande de Paulo) : dom:'reglages' garde leurs droits (droit « Configuration »), leur code d'accès et
       leur visuel ; « Archives · » retiré des libellés */
    {v:'fx-carnet',dom:'reglages',t:'Carnet des PV',ico:'pv',reg:1,d:'Ancien carnet d’adresses de Facturation (remplacé par l’Annuaire).'},
    {v:'fx-rapport',dom:'reglages',t:'Rapport d’heures',ico:'analyse',reg:1,d:'Anciens rapports d’heures de Facturation.'},
    {v:'fx-devis',dom:'reglages',t:'Devis',ico:'doc',reg:1,d:'Anciens devis de Facturation (remplacés par Descriptifs & devis).'},
    {v:'fx-controle-cout',dom:'reglages',t:'Contrôle du coût',ico:'coins',reg:1,d:'Ancien contrôle du coût de Facturation (remplacé par Contrôle des coûts).'},
    {v:'fx-affaires',dom:'reglages',t:'Projets · Facturation',ico:'folder',reg:1,d:'Registre des projets de l’app Facturation.'},
    {v:'fx-collaborateurs',dom:'reglages',t:'Collaborateurs · Facturation',ico:'users',reg:1,d:'Registre des collaborateurs (taux, objectifs).'},
    {v:'fx-heures',dom:'reglages',t:'Heures · Facturation',ico:'clock',reg:1,d:'Registre des heures importées.'},
    {v:'fx-import-heures',dom:'reglages',t:'Import des heures (CSV)',ico:'import',reg:1,d:'Import d’heures depuis un fichier CSV.'},
    {v:'fx-analyse-globale',dom:'reglages',t:'Analyse globale',ico:'analyse',reg:1,d:'Analyse globale des projets et des heures.'},
    {v:'fx-affaire-detail',dom:'reglages',t:'Analyse de projet',hide:1},{v:'fx-collab-detail',dom:'reglages',t:'Fiche collaborateur · Facturation',hide:1}]}
];
const SG_D={}, NX_VIEW={};
SG_DOM.forEach(d=>{ SG_D[d.k]=d; if(d.k!=='accueil') NX_VIEW['dom-'+d.k]={d,t:'Vue d’ensemble'}; d.items.forEach(it=>{ if(!NX_VIEW[it.v]) NX_VIEW[it.v]={d,t:it.t,it}; }); });
/* domaine d'un écran pour les droits, le code d'accès et le visuel : celui de son chapitre, sauf écran rangé ailleurs dans le menu (it.dom) */
const nxDomVue=v=>{ const x=NX_VIEW[v]; return x?(x.it&&x.it.dom)||(x.d&&(x.d.k||x.d))||'':''; };
NX_VIEW['nx-projet']={d:SG_D.projets,t:'Fiche projet',fiche:1}; NX_VIEW['nx-pdom']={d:SG_D.projets,t:'Projet',fiche:1}; NX_VIEW['nx-contact']={d:SG_D.contacts,t:'Fiche contact',fiche:1}; NX_VIEW['nx-collab']={d:SG_D.equipe,t:'Fiche collaborateur',fiche:1};
const NX_KW={'nx-mesprojets':'mes projets liste affaires','affd-mes':'mes affaires','affd-toutes':'affaires','affd-gestion':'affaires gestion','affd-controlling':'controlling affaires','aff-mes':'affaires','aff-toutes':'affaires','aff-controlling':'controlling','aff-gestion':'affaires gestion','coplan':'estimations coûts éléments','devis':'cfc','soum':'soumissions','coco':'budget',
  'adr-entites':'adresses entités','h-saisie':'heures','h-journal':'heures journal semaine','h-rapport-adm':'rapport heures collaborateurs vacances heures supplementaires','frais-rapport-sg':'rapport notes de frais depenses journal','frais-rapport-sg-adm':'rapport notes de frais collaborateurs depenses','nx-ah':'controlling analyse heures affaires','nx-af':'controlling analyse frais notes affaires','nx-ah-ctlh':'controlling contrôle heures affaire approuver','nx-ah-anah':'controlling analyse heures affaire critères rapport','nx-ah-ctlf':'controlling contrôle frais affaire approuver','nx-ah-anaf':'controlling analyse frais affaire critères rapport','h-rapport':'heures','frais':'notes de frais','collab-actuels':'collaborateurs','mg-heures':'heures','mg-collab':'collaborateurs','mg-contrats':'honoraires',
  'mg-factures':'encaissements qr','mg-mo':'maître d’ouvrage','mg-reporting':'reporting','tpl-documents':'modèles','nx-data':'export import base','config':'administrateur paramètres',
  'fx-contrats':'contrats honoraires sia offre','fx-calchono':'nouveau contrat honoraires sia','fx-factures':'factures acomptes','fx-saisie':'nouvelle facture acompte','fx-backup':'export import facturation'};

const NX={hist:[],pos:-1,nav:false,booted:false,fromHist:false};
const nxLS={ get(k,d){ try{ const v=localStorage.getItem(k); return v==null?d:JSON.parse(v); }catch(_){ return d; } }, set(k,v){ try{ localStorage.setItem(k,JSON.stringify(v)); }catch(_){} } };
const nxE=s=>esc(s);
const nxNorm=s=>String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
/* heures toujours à deux décimales dans toute l'app (04.12.2026, Paulo : « pour toutes les heures dans l'app afficher deux décimales ») */
const nxH=v=>{ v=Math.round((+v||0)*100)/100; return num(v,2); };
const nxCHF=v=>num(Math.round(+v||0),0);
const nxIni=s=>{ const w=String(s||'').replace(/[^\p{L}\s-]/gu,' ').trim().split(/[\s-]+/).filter(Boolean); return ((w[0]||'?')[0]+(w.length>1?w[w.length-1][0]:(w[0]||'')[1]||'')).toUpperCase(); };
/* date et heure du bureau « AAAA-MM-JJTHH:MM » (toISOString rend l'heure universelle : la veille entre minuit et 1 h ou 2 h) */
const nxMaintenant=()=>{ const d=new Date(), z=n=>String(n).padStart(2,'0'); return diso(d)+'T'+z(d.getHours())+':'+z(d.getMinutes()); };
const nxDay=d=>d.toLocaleDateString('fr-CH',{weekday:'long',day:'numeric',month:'long',year:'numeric'});
const nxCap=s=>String(s).replace(/^./,x=>x.toUpperCase());
function dayStart(d){ return new Date(d.getFullYear(),d.getMonth(),d.getDate()); }
const nxRel=d=>{ const n=Math.round((dayStart(new Date())-dayStart(d))/864e5); return n<=0?'aujourd’hui':n===1?'hier':n<7?'il y a '+n+' j':n<60?'il y a '+Math.round(n/7)+' sem.':dfr(diso(d)); };
const nxStateTag=p=>p?'<span class="nx-tag s'+p.PROJECTSTATECODE+'">'+nxE(projState(p))+'</span>':'';
const nxMe=()=>ME.staff;
function nxFirstName(){ const s=nxMe(), c=s&&DS.get('contact',s.PERSON_ID), o=c&&DS.get('contactowner',c.CONTACTOWNER_ID); return (o&&o.TYPECODE===1&&o.NAME2)||(ME.u&&ME.u.NAME)||''; }
function nxWorkdays(y,m){ let n=0; const d=new Date(y,m,1); while(d.getMonth()===m){ const w=d.getDay(); if(w&&w<6) n++; d.setDate(d.getDate()+1); } return n; }
function nxTarget(staffId,y,m){ const t=DS.by('stafftargettime','STAFF_ID',staffId).find(x=>+x.TARGETTIMEYEAR===y); const v=t?+t['TARGETHOURS'+m]:NaN; return isFinite(v)&&v>0?v:nxWorkdays(y,m)*8.5; }
/* heures dues de la semaine : celles de la feuille d'heures (heures du mois réparties sur ses jours ouvrés, sans les fériés ; 10.12.2026) ; sans heures dues enregistrées : 8,5 h par jour */
function nxObjectifSemaine(me,mon,y,mo,mois){ if(!me||!mois) return 42.5; if(!targetFor(me.ID,y)) return mois/nxWorkdays(y,mo)*5;
  const dim=new Date(mon.getFullYear(),mon.getMonth(),mon.getDate()+6); return Math.round(hrMaps(me.ID,mon,dim).sum(mon,dim).P*100)/100; }
function nxRate(staffId,d){ const rs=DS.by('staffrate','STAFF_ID',staffId).filter(r=>r.VALIDFROM).sort((a,b)=>cmp(a.VALIDFROM,b.VALIDFROM)); const k=diso(d); let r=0; for(const x of rs){ if(x.VALIDFROM<=k) r=+x.RATE||0; } return r||(rs[0]?+rs[0].RATE||0:0); }
const nxCan=v=>(typeof sgVueOk!=='function'||sgVueOk(v))&&(typeof sgMenuVu!=='function'||sgMenuVu(v))&&(/^(fx-|nx-|dom-)/.test(v)||typeof ch08bViewOk!=='function'||ch08bViewOk(v));   // sgVueOk : profil d'accès (sg3_plus.js)

/* ═══ Logo officiel (charte : lettres « cryptées », parties grisées à 50 %) ═══ */
const SG_LOGO=`__LOGO__`;
const SG_SIGLE_PATH=`__SIGLE__`;

/* ═══ Navigation : menu à gauche (domaines → vue d'ensemble + modules, favoris) et en-tête ═══ */
function sgCur(){ const id=VIEW&&VIEW.id, m=NX_VIEW[id]; return {id,m,d:m?m.d:(id==='nx-home'?SG_D.accueil:null)}; }
function sgSide(){ const nav=document.getElementById('nx-nav'); if(!nav) return; const c=sgCur(), open=nxLS.get('nx_open3',{});
  let s='';
  SG_DOM.forEach(d=>{
    if(d.menu===0) return;   // chapitre retiré du menu de gauche (reste joignable autrement)
    if(d.k==='accueil'){ s+='<div class="nx-g'+(c.d===d?' cur':'')+'"><div class="nx-gt'+(c.id==='nx-home'?' on':'')+'" data-go="nx-home" title="Cockpit">'+nxSvg(d.ico)+'<span class="lb">Cockpit</span></div></div>'; return; }
    const its=d.items.filter(it=>!it.hide&&nxCan(it.v)), isOpen=open[d.k]!=null?open[d.k]:c.d===d;
    if(!its.length&&!(d.vide&&typeof sgAdmin==='function'&&sgAdmin()&&nxCan('dom-'+d.k))) return;   // domaine sans module permis pour ce profil (chapitre vide:1 : administrateur)
    s+='<div class="nx-g'+(isOpen?' open':'')+(c.d===d?' cur':'')+'"><div class="nx-gt'+(c.id==='dom-'+d.k?' on':'')+'" data-tg="'+d.k+'" title="'+nxE(d.t)+'">'+nxSvg(d.ico)+'<span class="lb">'+nxE(d.t)+(d.prov?'<i class="sg-prov" title="Chapitre provisoire">prov.</i>':'')+'</span>'+nxSvg('fwd','ch')+'</div><div class="nx-gi">'
      +((c.m&&c.m.d===d&&(c.m.fiche||(c.m.it&&c.m.it.hide&&!c.m.it.parent)))?'<div class="nx-it on fiche">'+nxE(VIEW.nxTitle||c.m.t)+'</div>':'')   // fiche ouverte juste sous le titre du chapitre (19.10.2026)
      +sgSideItems(d,its,c)+'</div></div>'; });
  const pins=nxLS.get('nx_pins3',[]).map(nxRef).filter(Boolean);
  if(pins.length) s+='<div class="nx-pins"><div class="nx-sep">Favoris</div>'+pins.map(r=>'<div class="nx-pin" data-ref="'+r.k+':'+nxE(r.id)+'" title="'+nxE(r.t)+'">'+(r.tag?'<i>'+nxE(r.tag)+'</i>':nxSvg(r.ico))+'<span>'+nxE(r.t)+'</span></div>').join('')+'</div>';
  nav.innerHTML=s; const on=nav.querySelector('.nx-it.on'); if(on) on.scrollIntoView({block:'nearest'}); }
/* tâches : une seule règle dans toute l'app, celle des listes Tâches du moteur (ptModuleRows) — tâche d'un projet en cours (état 2) ;
   ouverte = « en traitement » (état 1), réglée = état 3 ; la date de réglage n'entre pas en compte (une date saisie sans changer l'état laisse
   la tâche ouverte, comme dans les listes). Servent : Cockpit, « À traiter », vue d'ensemble Projets, colonne « Délai » (en retard) des listes
   Tâches (sg3_tableaux.js) ; tuile « Tâches » de la page du projet : même état 1, sans le test « projet en cours » ; les pastilles du menu et le
   profil collaborateur passent par ptModuleRows lui-même (sgTachesCompte), même règle (10.12.2026). Gardent encore l'ancienne règle (date de
   réglage), sans être affichés : sgFigs('projets') (remplacé par VIEWS['dom-projets']), onglet « notes » retiré du tableau de bord du projet, ancienne fiche projet
   de ce fichier (VIEWS['nx-projet'], remplacée dans sg3_plus.js), et
   les propositions du Cockpit (sg3_cockpit_variantes.js, Concepteur seulement). */
const sgTacheProjetEnCours=t=>+(DS.get('project',t.PROJECT_ID)||{}).PROJECTSTATECODE===2;
const sgTacheOuverte=t=>+t.PROJECTTASKSTATECODE===1&&sgTacheProjetEnCours(t);
const sgTacheReglee=t=>+t.PROJECTTASKSTATECODE===3&&sgTacheProjetEnCours(t);
/* tâches de l'utilisateur (comme les listes du moteur : projets en cours, en traitement ; urgentes = marquées urgentes) */
function sgTachesCompte(){ const me=ME.staff; if(!me||typeof ptModuleRows!=='function') return {u:0,p:0}; return {u:ptModuleRows('urgent',me.ID).length,p:ptModuleRows('pending',me.ID).length}; }
/* pastille (18.10.2026) : rouge = tâches urgentes, verte = tâches en cours */
const sgPastille=(n,cl,t)=>n?'<i class="sg-pt '+cl+'" title="'+nxE(t)+'">'+n+'</i>':'';
/* modules d'un domaine dans le menu ; les modules d'un même groupe (it.grp) forment un sous-menu dépliable (18.10.2026) */
/* sous-menu qui a sa propre page (17.12.2026, Paulo : « si je clique dans Heures, afficher les deux modules ») : clic sur le nom = la page, flèche = déplier / replier */
const SG_GRPV={};   /* « <domaine>:<sous-menu> » → écran */
function sgSideItems(d,its,c){ const sub=nxLS.get('nx_sub3',{}), tk=its.some(x=>x.grp==='Tâches')?sgTachesCompte():{u:0,p:0};
  const pt=it=>it.v==='taches-urgent'?sgPastille(tk.u,'r',tk.u+' tâche(s) urgente(s)'):it.v==='taches-encours'?sgPastille(tk.p,'v',tk.p+' tâche(s) en cours'):'';
  const one=(it,lb)=>'<div class="nx-it'+(c.id===it.v||(c.m&&c.m.it&&c.m.it.parent===it.v)?' on':'')+(it.reg?' reg':'')+'" data-go="'+it.v+'" title="'+nxE(it.t)+'">'+nxE(lb)+pt(it)+(it.reg?'<i>F</i>':'')+'</div>';
  let s=''; for(let i=0;i<its.length;i++){ const it=its[i];
    if(!it.grp){ s+=one(it,it.reg?it.t.replace(/\s*·\s*Facturation$/,''):it.t); continue; }
    const g=it.grp, L=[]; while(i<its.length&&its[i].grp===g) L.push(its[i++]); i--;
    const k=d.k+':'+g, cur=L.some(x=>x.v===c.id||(c.m&&c.m.it&&c.m.it.parent===x.v)), op=sub[k]!=null?sub[k]:cur||L.some(x=>x.ouv);   /* écran rangé sous une entrée (parent) : son sous-menu aussi ; ouv = ouvert d'office */
    const pg=g==='Tâches'?(tk.u?sgPastille(tk.u,'r',tk.u+' tâche(s) urgente(s)'):sgPastille(tk.p,'v',tk.p+' tâche(s) en cours')):'';
    s+='<div class="nx-sg'+(op?' open':'')+(cur?' cur':'')+'"><div class="nx-it nx-sgt'+(SG_GRPV[k]&&SG_GRPV[k]===c.id?' on':'')+'" data-sg="'+nxE(k)+'"><span>'+nxE(g)+pg+'</span>'+nxSvg('fwd','ch')+'</div><div class="nx-sgi">'+L.map(x=>one(x,x.st||x.t)).join('')+'</div></div>'; }
  return s; }
function sgSideClick(e){ const g=e.target.closest('[data-go]'), tg=e.target.closest('[data-tg]'), pin=e.target.closest('[data-ref]'), sg=e.target.closest('[data-sg]');
  if(g){ go(g.dataset.go); return; }
  if(sg){ const el=sg.parentNode, o=nxLS.get('nx_sub3',{}), gv=SG_GRPV[sg.dataset.sg]; if(gv&&!e.target.closest('.ch')){ o[sg.dataset.sg]=true; nxLS.set('nx_sub3',o); el.classList.add('open'); go(gv); return; } el.classList.toggle('open'); o[sg.dataset.sg]=el.classList.contains('open'); nxLS.set('nx_sub3',o); return; }
  if(pin){ nxOpenRef(pin.dataset.ref); return; }
  if(tg){ const k=tg.dataset.tg; if(document.getElementById('app').classList.contains('nx-mini')){ go('dom-'+k); return; }
    const el=tg.parentNode, o=nxLS.get('nx_open3',{});
    if(e.target.closest('.ch')){ el.classList.toggle('open'); o[k]=el.classList.contains('open'); nxLS.set('nx_open3',o); return; }   // flèche : déplier / replier seulement
    el.classList.add('open'); o[k]=true; nxLS.set('nx_open3',o); go('dom-'+k); } }                       // nom du chapitre : sa vue d'ensemble (18.10.2026 : plus d'entrée « Vue d'ensemble »)
function nxMini(on){ const a=document.getElementById('app'); a.classList.toggle('nx-mini',on==null?!a.classList.contains('nx-mini'):on); nxLS.set('nx_mini3',a.classList.contains('nx-mini')); }
function sgNav(){ const c=sgCur(), d=c.d||SG_D.accueil; sgSide();
  let title=c.m?c.m.t:'', crumbs=d.t;
  if(c.id==='nx-home'){ title='Aujourd’hui'; crumbs=nxCap(nxDay(new Date())); }
  else if(c.id==='dom-'+d.k){ title=d.t; crumbs='Vue d’ensemble'; }
  else if(VIEW&&VIEW.nxTitle){ title=VIEW.nxTitle; crumbs=d.t+' · '+c.m.t; }
  else if(c.m&&c.m.it&&c.m.it.reg){ crumbs=d.t+' · registre Facturation'; title=c.m.t.replace(/\s*·\s*Facturation$/,''); }
  else if(!c.m&&c.id){ title=c.id; crumbs=''; }
  const t=document.getElementById('nx-title'), cr=document.getElementById('nx-crumbs'); if(t) t.textContent=title; if(cr) cr.textContent=crumbs;
  const b=document.getElementById('nx-back'), f=document.getElementById('nx-fwd'); if(b) b.disabled=NX.pos<=0; if(f) f.disabled=NX.pos>=NX.hist.length-1;
  document.title=(title||'SUBGestion')+' — SUBGestion';
  const se=document.getElementById('search'); if(se&&!se.disabled) se.placeholder='Filtrer cette liste   /';
  nxSubSync(); }
/* Veille retirée de l'app (05.11.2026, Paulo : « supprimer de toute l'app, icône pas nécessaire ») : plus de bouton dans les documents ouverts, ch10dStart sans effet ; DeltaSub.html seul la garde */
if(typeof ch10dIsDoc==='function') ch10dIsDoc=()=>false;
function nxSubSync(){ const tl=document.getElementById('tools'), se=document.getElementById('search'), sub=document.getElementById('nx-sub'), cx=document.getElementById('sg-ctx');
  if(sub) sub.classList.toggle('empty',!(tl&&tl.querySelector('button,input,select,.seg'))&&!(se&&!se.disabled)&&!(cx&&cx.firstChild)); }
function sgDomGo(k){ const d=SG_D[k]; if(!d) return; go(k==='accueil'?'nx-home':'dom-'+k); }
function nxRef(r){ if(!r) return null;
  if(r.k==='p'){ const p=DS.get('project',r.id); return p&&{k:'p',id:r.id,t:p.TITLE||p.NUMBER,tag:p.NUMBER,ico:'folder',sub:projState(p)}; }
  if(r.k==='c'){ const o=DS.get('contactowner',r.id); return o&&{k:'c',id:r.id,t:ownerName(o),ico:o.TYPECODE===1?'person':'building',sub:OWNER_T[o.TYPECODE]||''}; }
  if(r.k==='s'){ const s=DS.get('staff',r.id); return s&&{k:'s',id:r.id,t:staffName(s),tag:s.INITIALS,ico:'users',sub:'Collaborateur'}; }
  return null; }
function nxOpenRef(ref){ const [k,id]=String(ref).split(':'); go(k==='p'?'nx-projet':k==='c'?'nx-contact':'nx-collab',id); }
function nxRecent(k,id){ const a=nxLS.get('nx_recent3',[]).filter(x=>!(x.k===k&&String(x.id)===String(id))); a.unshift({k,id:String(id)}); nxLS.set('nx_recent3',a.slice(0,10)); }
function nxPinned(k,id){ return nxLS.get('nx_pins3',[]).some(x=>x.k===k&&String(x.id)===String(id)); }
function nxTogglePin(k,id){ let a=nxLS.get('nx_pins3',[]); const on=a.some(x=>x.k===k&&String(x.id)===String(id));
  a=on?a.filter(x=>!(x.k===k&&String(x.id)===String(id))):[...a,{k,id:String(id)}]; nxLS.set('nx_pins3',a); sgSide(); toast(on?'Retiré des favoris.':'Ajouté aux favoris (menu et accueil).'); return !on; }
function nxFoot(){ const f=document.getElementById('nx-who'); if(!f) return; const s=nxMe(), n=(s&&staffName(s))||(ME.u&&ME.u.NAME)||'Utilisateur';
  f.innerHTML='<div class="nx-av" title="'+nxE(n)+' — '+(typeof dsEstBureau==='function'&&dsEstBureau()?'base du bureau (NAS)':'base locale de ce navigateur')+'">'+nxE(nxIni(n))+'</div><div class="who"><b>'+nxE(n)+'</b><span>Base locale</span></div>'; }
function nxNewMenu(el){ popMenu(el,[
  {t:'Projet',fn:()=>editProject()},{t:'Contact — société',fn:()=>editOwner(null,0)},{t:'Contact — personne',fn:()=>editOwner(null,1)},'-',
  {t:'Contrat d’honoraires',fn:()=>go('fx-calchono','new')},{t:'Facture ou acompte',fn:()=>go('fx-saisie','new')},'-',
  {t:'Saisie de temps',fn:()=>go('h-saisie')},{t:'Note de frais',fn:()=>go('frais')}]); }
/* commandes de base de données (export, import, modèles, export des données) : administrateur seulement, jamais pendant l'essai (09.12.2026) */
const NX_CMD_ADMIN=/base locale|importer une base|export des données|importer les modèles/i;
/* commandes qui ouvrent la fenêtre d'un écran de Réglages : même droit que cet écran (10.12.2026) — la recherche ⌘K les proposait encore à un chef de projet dont le compte
   porte ces droits dans l'ancien modèle, alors que l'écran et le serveur les lui refusent */
const NX_CMD_VUE={userAdmin:'nx-utilisateurs',systemPreferences:'nx-parametres'};
const sgAdminHorsEssai=()=>typeof sgAdmin==='function'&&sgAdmin()&&!(typeof sgEssaiOn==='function'&&sgEssaiOn());
function nxMenuCmds(){ try{ const adm=sgAdminHorsEssai(); return ch10aModel(ch10aCtx(false)).filter(m=>m.k!=='Edit'&&m.k!=='menuView')
    .map(m=>({t:m.titre,items:m.items.filter(it=>it!=='-'&&!it.dis&&(adm||!NX_CMD_ADMIN.test(String(it.t||'')))&&(!NX_CMD_VUE[it.k]||typeof sgVueOk!=='function'||sgVueOk(NX_CMD_VUE[it.k]))).map(it=>({t:String(it.t).replace(/\s*…$/,''),fn:()=>ch10aRun(it.act,it.arg)}))})).filter(m=>m.items.length); }
  catch(e){ console.error(e); return []; } }
function nxMoreMenu(el){ const adm=sgAdminHorsEssai();
  const its=adm?[{t:'Configuration',fn:()=>go('dom-reglages')},{t:'Données & sauvegarde',fn:()=>go('nx-data')},{t:'Sauvegarde Facturation',fn:()=>go('fx-backup')},'-',
    {t:'Exporter la base de gestion',fn:()=>lbExport()},{t:'Importer une base de gestion',fn:()=>lbImportDlg(false)}]:[];
  nxMenuCmds().forEach(m=>{ its.push('-'); m.items.forEach(x=>its.push({t:x.t,fn:x.fn})); });
  its.push('-',{t:'Raccourcis clavier',fn:nxKeysHelp}); popMenu(el,its); }
function nxKeysHelp(){ dialog({title:'Raccourcis clavier',body:h('div',{html:'<dl class="nx-dl" style="font-size:13px;min-width:380px">'
  +[['⌘ K','Rechercher partout : projets, contacts, contrats, factures, écrans, commandes'],['⌘ \\','Réduire le menu'],['/','Filtrer la liste de l’écran'],['⌥ ← / ⌥ →','Écran précédent / suivant'],['Échap','Fermer une fenêtre']]
  .map(([k,t])=>'<dt><span class="nx-tag">'+k+'</span></dt><dd>'+t+'</dd>').join('')+'</dl>'})}); }

/* ═══ Historique et synchronisation ═══ */
const nxGo0=go;
go=function(id,arg){
  const fromHist=NX.nav; NX.nav=false; NX.fromHist=fromHist;
  if(arg==null&&/^nx-(projet|contact|collab)$/.test(id)){ const a=nxLS.get('nx_arg3',{}); arg=a[id]; }
  if(arg==null&&!NX.booted){ const sv=nxLS.get('sg3_vue_arg',null); if(sv&&sv.id===id&&sv.arg!=null) arg=sv.arg; }   /* démarrage : le dernier écran rouvert avec son paramètre (19.10.2026) */
  nxGo0(id,arg); NX.fromHist=false;
  if(!VIEW||VIEW.id!==id) return;
  if(!/^fx-/.test(id)&&!(typeof arg==='string'&&/^(sync|new|nf:|newaff:)/.test(arg))) nxLS.set('sg3_vue_arg',{id,arg:arg==null?null:arg});
  if(/^nx-(projet|contact|collab)$/.test(id)&&arg!=null){ const a=nxLS.get('nx_arg3',{}); a[id]=String(arg); nxLS.set('nx_arg3',a); }
  if(!fromHist){ const top=NX.hist[NX.pos]; if(!top||top.id!==id||(arg!=='sync'&&String(top.arg)!==String(arg))){ NX.hist=NX.hist.slice(0,NX.pos+1); NX.hist.push({id,arg:arg==='sync'?undefined:arg}); if(NX.hist.length>60) NX.hist.shift(); NX.pos=NX.hist.length-1; } }
  NX.booted=true; sgNav(); nxFoot(); sgCtxSync();
};
function nxHist(d){ const p=NX.pos+d; if(p<0||p>=NX.hist.length) return; NX.pos=p; NX.nav=true; const x=NX.hist[p]; go(x.id,x.arg); }

/* ═══ Modules Facturation (cadre #fx-frame) ═══ */
const FX={p:null,w:null,ready:false};
function fxEnsure(){
  if(FX.p) return FX.p;
  FX.p=(async()=>{ const src=document.getElementById('fx-src'); if(!src) throw new Error('modules Facturation absents de ce fichier');
    const b=atob(src.textContent.replace(/\s+/g,'')), u=new Uint8Array(b.length); for(let i=0;i<b.length;i++) u[i]=b.charCodeAt(i);
    const html=await new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
    const L=document.getElementById('fx-layer'); let f=document.getElementById('fx-frame'); if(f) f.remove();
    f=document.createElement('iframe'); f.id='fx-frame'; f.title='Facturation'; L.append(f);
    try{ if(typeof window.sgCadreNe==='function') window.sgCadreNe(f.contentWindow); }catch(_){}   /* stockage du cadre enveloppé avant son code (sg3_essai.js) */
    const d=f.contentDocument; d.open(); d.write(html); d.close();
    const w=f.contentWindow; for(let i=0;i<200&&!(typeof w.goTab==='function'&&d.readyState!=='loading');i++) await new Promise(r=>setTimeout(r,30));
    await new Promise(r=>setTimeout(r,250)); FX.w=w; FX.ready=true; return w; })();
  FX.p.catch(e=>{ console.error(e); FX.p=null; });
  return FX.p; }
function sgFxReload(){ FX.p=null; FX.ready=false; const id=VIEW&&VIEW.id; fxEnsure().then(()=>{ if(id&&/^fx-/.test(id)) go(id); }).catch(()=>{}); }
function fxData(){ try{ const w=FX.ready&&FX.w; if(!w) return null; return {c:w.eval('typeof contrats!=="undefined"?contrats:[]')||[],f:w.eval('typeof factures!=="undefined"?factures:[]')||[]}; }catch(_){ return null; } }
const fxClient=(D,f)=>{ const c=D.c.find(x=>x.id===f.contrat_id); return f.cl_nom||(c&&(c.nom||c.affaire))||''; };
const fxUnpaid=f=>f.statut!=='Payée'&&!f.date_paiement&&!/annul/i.test(f.statut||'');
/* appelé par le cadre quand Facturation change d'onglet (ouverture d'un contrat depuis la liste, etc.) */
function sgFxOnTab(tab){ const v='fx-'+tab; if(!VIEW||!/^fx-/.test(VIEW.id)||VIEW.id===v||!NX_VIEW[v]) return; go(v,'sync'); }
function sgFxHome(name){ if(!VIEW||!/^fx-/.test(VIEW.id)) return; const m={'hub-affaires':'dom-chantier','hub-collabs':'dom-temps','hub-heures':'dom-temps','hub-admin':'dom-reglages'}; go(m[name]||'dom-administration'); }   /* Facturation : dans Administration depuis le 25.10.2026 */
SG_DOM.forEach(d=>d.items.filter(it=>/^fx-/.test(it.v)).forEach(it=>{ const tab=it.v.slice(3);
  VIEWS[it.v]={ render(m,arg){ document.getElementById('fx-layer').classList.add('on');
      const sync=arg==='sync'&&!NX.fromHist;
      fxEnsure().then(w=>{ if(!VIEW||VIEW.id!==it.v||sync) return;
        const a=String(arg||'');
        if(a==='new'&&tab==='calchono') w.newContratCalc();
        else if(a==='new'&&tab==='saisie'){ w.goTab('saisie'); w.newFacture(); }
        else if(a.startsWith('cv:')){ w.goTab(tab); sgVoirContrat(w,a.slice(3)); }   // contrat en PDF, dernière version (20.10.2026)
        else if(a.startsWith('c:')) w.editContratCalc(a.slice(2));
        else if(a.startsWith('f:')) w.editFactureSaisie(a.slice(2));
        else w.goTab(tab); }).catch(e=>toast('✗ Facturation : '+(e&&e.message||e),true)); },
    leave(){ document.getElementById('fx-layer').classList.remove('on'); } }; }));

/* ═══ Fonctionnement commun : confirmations, messages, accès aux fiches depuis les listes ═══ */
/* confirmation unique pour toute l'app (Facturation : chConfirm(message, onYes, {title, yesText, noText, yesColor})) */
function sgConfirm(message,onYes,opts){ opts=opts||{}; const destructif=/supprim|effac|retir|détruire|vider/i.test(String(message||''))||/b04a4a|c0392b|b23b2b|bd1e42/i.test(opts.yesColor||'');
  const bt=[]; if(opts.noText!==null) bt.push({t:opts.noText||'Annuler'});
  bt.push({t:opts.yesText||(destructif?'Supprimer':'Confirmer'),pri:true,fn:()=>{ try{ onYes&&onYes(); }catch(e){ console.error(e); toast('✗ '+(e.message||e),true); } }});
  if(!onYes&&opts.noText==null&&!opts.yesText) bt.splice(0,bt.length,{t:'OK',pri:true});
  const D=dialog({title:opts.title||'Confirmation',body:h('div',{style:{whiteSpace:'pre-line',maxWidth:'520px',lineHeight:'1.5'}},String(message||'')),buttons:bt});
  if(destructif){ const b=D.bd.parentNode.querySelector('.ft .btn.pri'); if(b) b.classList.add('danger'); }
  setTimeout(()=>{ const b=D.bd.parentNode.querySelector('.ft .btn'); if(b) b.focus(); },30); return D; }
function sgAlert(m){ return dialog({title:'Information',body:h('div',{style:{whiteSpace:'pre-line',maxWidth:'520px',lineHeight:'1.5'}},String(m==null?'':m)),buttons:[{t:'OK',pri:true}]}); }
/* « Fiche » : un projet, un contact ou un membre sélectionné dans une liste du moteur → accès direct à sa fiche */
function sgLigneRef(tr){ if(!tr||!tr.dataset.k) return null; const k=tr.dataset.k, txt=nxNorm(tr.textContent);
  const p=DS.get('project',k); if(p&&p.NUMBER&&txt.includes(nxNorm(p.NUMBER))) return {ref:'p:'+p.ID,t:'Fiche projet '+p.NUMBER};
  const o=DS.get('contactowner',k); if(o&&o.NAME1&&txt.includes(nxNorm(o.NAME1))) return {ref:'c:'+o.ID,t:'Fiche contact'};
  const st=DS.get('staff',k); if(st&&((st.INITIALS&&txt.includes(nxNorm(st.INITIALS)))||txt.includes(nxNorm(staffName(st)).split(' ')[0]))) return {ref:'s:'+st.ID,t:'Fiche collaborateur'};
  return null; }
function sgCtxSync(){ const box=document.getElementById('sg-ctx'); if(!box) return;
  const main=document.getElementById('main'), trs=main?[...main.querySelectorAll('table.g tr.on[data-k]')]:[];
  let r=null; for(const tr of trs){ r=sgLigneRef(tr); if(r) break; }
  box.innerHTML=r?'<button class="ib sg-fiche" data-ref="'+nxE(r.ref)+'" title="Ouvrir la fiche (vue d’ensemble, chiffres, liens)">'+nxSvg('arrow')+'<span class="lb">'+nxE(r.t)+'</span></button>':'';
  nxSubSync(); }

/* ═══ Petits graphiques (SVG) ═══ */
function nxBars(data,o){ o=o||{}; const W=o.w||640, H=o.h||170, pl=34, pb=22, pt=10, n=data.length||1, bw=(W-pl-8)/n;
  const max=Math.max(o.min||1,...data.map(d=>(d.a||0)+(d.b||0)),...(data.map(d=>d.t||0)));
  const st0=max/4, p10=Math.pow(10,Math.floor(Math.log10(st0))), step=[1,2,2.5,5,10].map(x=>x*p10).find(x=>x>=st0)||p10*10, nice=step*4, y=v=>pt+(H-pt-pb)*(1-v/nice);
  let s='<svg class="nx-chart" viewBox="0 0 '+W+' '+H+'" preserveAspectRatio="none" style="height:'+H+'px">';
  for(let i=0;i<=4;i++){ const v=nice*i/4, yy=y(v); s+='<line x1="'+pl+'" x2="'+(W-4)+'" y1="'+yy+'" y2="'+yy+'" stroke="'+(i?'#ececea':'#1d1d1b')+'" stroke-width="'+(i?1:1.5)+'"/><text x="'+(pl-6)+'" y="'+(yy+3.5)+'" text-anchor="end">'+Math.round(v)+'</text>'; }
  data.forEach((d,i)=>{ const x=pl+i*bw+bw*.2, w=bw*.6, a=d.a||0, b=d.b||0;
    if(a) s+='<rect x="'+x+'" y="'+y(a)+'" width="'+w+'" height="'+(y(0)-y(a))+'" fill="#003346"><title>'+nxE(d.l+' — '+(o.la||'')+' '+nxH(a)+' h')+'</title></rect>';
    if(b) s+='<rect x="'+x+'" y="'+y(a+b)+'" width="'+w+'" height="'+(y(a)-y(a+b))+'" fill="#b9c0c9"><title>'+nxE(d.l+' — '+(o.lb||'')+' '+nxH(b)+' h')+'</title></rect>';
    if(d.t) s+='<line x1="'+(x-2)+'" x2="'+(x+w+2)+'" y1="'+y(d.t)+'" y2="'+y(d.t)+'" stroke="#1d1d1b" stroke-width="1.5" stroke-dasharray="3 2"/>';
    if(!o.every||i%o.every===0) s+='<text x="'+(x+w/2)+'" y="'+(H-6)+'" text-anchor="middle">'+nxE(d.s||d.l)+'</text>'; });
  return s+'</svg>'; }
const nxLegend=(t)=>'<div class="nx-legend"><span><i style="background:#003346"></i>Facturable</span><span><i style="background:#b9c0c9"></i>Non facturable</span>'+(t?'<span><i style="background:#1d1d1b;height:2px;vertical-align:3px"></i>Objectif</span>':'')+'</div>';
const nxMiniBar=(v,max)=>'<span class="nx-mini-bar"><i style="width:'+Math.max(2,Math.min(100,max?v/max*100:0))+'%"></i></span>';
const nxCard=(cls,title,body,extra)=>'<div class="nx-card '+cls+'"><h4>'+title+(extra||'')+'</h4>'+body+'</div>';
const nxKpi=(ico,l,v,s,bar,go_,hero)=>'<div class="nx-kpi'+(go_?' lnk':'')+(hero?' hero':'')+'"'+(go_?' data-go="'+go_+'"':'')+'><div class="l">'+nxSvg(ico)+nxE(l)+'</div><div class="v">'+v+'</div>'+(s?'<div class="s">'+s+'</div>':'')+(bar!=null?'<div class="nx-bar"><i style="width:'+Math.max(0,Math.min(100,bar))+'%"></i></div>':'')+'</div>';
function nxPage(m,html){ const p=h('div',{class:'nx-page'}); p.innerHTML='<div class="nx-wrap">'+html+'</div>'; m.append(p);
  p.addEventListener('click',e=>{ const t=e.target.closest('[data-go],[data-ref],[data-fn]'); if(!t||!p.contains(t)) return;
    if(t.dataset.ref) nxOpenRef(t.dataset.ref); else if(t.dataset.go) go(t.dataset.go,t.dataset.arg); else if(t.dataset.fn&&p._fn&&p._fn[t.dataset.fn]) p._fn[t.dataset.fn](t); });
  p._fn={sgong:t=>sgOng(p,t)}; return p; }   /* sgong : onglets d'une page (sgPageNav), blocs montrés ou cachés sur place */
const sgIntro=(lbl,title,txt,extra)=>'<aside class="sg-intro"><div class="sg-lbl'+(lbl?'':' vide')+'">'+nxE(lbl||'')+'</div><h2>'+title+'</h2>'+(txt?'<p>'+txt+'</p>':'')+(extra||'')+'<div class="foot">substances.ch</div></aside>';
/* En-tête des pages de l'app = bandeau des listes (refonte d'ensemble, lot 2, 15.11.2026 ; Paulo : « refonte complète de l'app pour avoir une cohérence des éléments de
   l'app identique aux éléments définis dans l'app notamment dans devis ») : monogramme de la page, chapitre, titre, texte de présentation (deux lignes au plus, entier en
   infobulle), boutons à droite du bandeau, puis les chiffres en rangée — à la place de la colonne d'introduction (sgIntro), gardée pour les vues d'ensemble, le Cockpit
   et la page du projet. Mêmes arguments que sgIntro : les pages n'ont que le nom de la fonction à changer (chiffres « sg-figs » et boutons « acts » repris tels quels). */
const sgMono=t=>{ const s=String(t==null?'':t).replace(/<[^>]*>/g,' ').replace(/&amp;/g,'&').replace(/&[a-z]+;/g,' '), W=s.split(/[\s’'\-·/]+/).filter(w=>w&&!/^(de|des|du|d|la|le|les|l|et|à|a|au|aux|en|par|sur|pour|&)$/i.test(w));
  return (W.length>1?W[0][0]+W[1][0]:(W[0]||'').slice(0,2)).toLocaleUpperCase('fr'); };
const sgTete=(lbl,title,txt,extra,mono)=>{ const brut=String(txt||'').replace(/<[^>]*>/g,'').replace(/&amp;/g,'&').replace(/&nbsp;/g,' ').replace(/"/g,'&quot;');
  /* chiffres de la page (« sg-figs » : nombre puis légende) → chiffres des listes (« nx-kpi » : libellé puis valeur), pour qu'ils suivent aussi les visuels à l'essai */
  const ex=String(extra||'').replace(/<div class="sg-figs"([^>]*)>/g,'<div class="nx-kpis sg-tkp"$1>').replace(/<div class="sg-fig"><div class="n">([\s\S]*?)<\/div><div class="t">([\s\S]*?)<\/div><\/div>/g,(m,n,t)=>{ const l=String(t).trim(); return '<div class="nx-kpi"><div class="l">'+l.charAt(0).toLocaleUpperCase('fr')+l.slice(1)+'</div><div class="v">'+n+'</div></div>'; });
  /* une seule rangée de chiffres, comme le devis ouvert (15.11.2026) : au-delà de cinq chiffres, autant de colonnes que de chiffres (--sgk), valeurs à taille qui suit la largeur */
  const nK=(ex.match(/class="nx-kpi[ "]/g)||[]).length, ex2=nK>5?ex.replace(/<div class="nx-kpis sg-tkp"(?![^>]*style=)/,'<div class="nx-kpis sg-tkp sg-kn" style="--sgk:'+nK+'"'):ex;
  return '<header class="sg-tete"><div class="sgfh-tete"><div class="sgfh-id"><div class="sgfh-ini">'+nxE(mono||sgMono(title))+'</div><div class="sgfh-nm">'+(lbl?'<div class="lb">'+nxE(lbl)+'</div>':'')+'<h2>'+title+'</h2>'+(txt?'<div class="sgfh-meta" title="'+brut+'">'+txt+'</div>':'')+'</div></div></div>'+ex2+'</header>'; };
/* Navigation et paramètres d'une page = ceux du devis ouvert (15.11.2026, Paulo, deux captures à l'appui : « voici à quoi devrait ressembler la navigation et les
   paramètres pour toutes les fenêtres […] reprendre le principe de l'image 1 à appliquer sur toutes les pages de administration, heures, etc. ») : sous le bandeau et la
   rangée de chiffres, 1) la ligne des onglets — onglets à gauche, choix d'affichage en texte à droite (« CFC Tout · 3 · 2 · 1 » du devis) —, 2) la barre en texte —
   actions à gauche (icône + libellé), « Fonctions ▾ » à droite. Plus aucun bouton encadré dans le bandeau. À passer à sgTete après les chiffres (extra).
   sgPageNav({cle, onglets:[{t,arg,on,n,ti,fn}], choix:[{lb,si,items:[{t,fn,arg,on,ti}]}|{html}], gauche:[{t,i,fn,go,arg,ti,dis,dd,on,si}|'-'|{html}], droite:[…]})
   Onglet sans « fn » : blocs sgOngBloc(k,…) montrés ou cachés sur place (action commune « sgong » de nxPage), choix gardé par poste sous « cle » ; « si » = élément
   propre à un ou plusieurs onglets (caché ailleurs). Les clics passent par data-fn / data-go (nxPage) ; l'argument est dans b.dataset.arg. */
const sgKpi=(l,v,s,c,ti)=>'<div class="nx-kpi"'+(ti?' title="'+nxE(ti)+'"':'')+'><div class="l">'+nxE(l)+'</div><div class="v'+(c?' '+c:'')+'">'+v+'</div>'+(s?'<div class="s">'+s+'</div>':'')+'</div>';
const sgKpis=L=>'<div class="nx-kpis sg-tkp">'+L.filter(Boolean).join('')+'</div>';
const sgOngBloc=(k,cur,html)=>'<div class="sg-ob" data-sgv="'+k+'"'+(String(k).split(' ').includes(cur)?'':' hidden')+'>'+html+'</div>';
function sgOng(pg,b){ const nav=b.closest('.sg-onglets'), k=b.dataset.arg; if(!nav||k==null) return; if(nav.dataset.cle) nxLS.set(nav.dataset.cle,k);
  nav.querySelectorAll('button').forEach(x=>{ const on=x===b; x.classList.toggle('on',on); x.setAttribute('aria-selected',on?'true':'false'); });
  pg.querySelectorAll('[data-sgv],[data-sgs]').forEach(e=>{ e.hidden=!String(e.dataset.sgv||e.dataset.sgs).split(' ').includes(k); }); }
const sgPageNav=o=>{ o=o||{}; const cur=((o.onglets||[]).find(x=>x.on)||{}).arg;
  const at=x=>(x.fn?' data-fn="'+x.fn+'"':'')+(x.go?' data-go="'+x.go+'"':'')+(x.arg!=null?' data-arg="'+nxE(String(x.arg))+'"':'')+(x.ti?' title="'+nxE(x.ti)+'"':'')+(x.dis?' disabled':'')
    +(x.si?' data-sgs="'+x.si+'"'+(String(x.si).split(' ').includes(cur)?'':' hidden'):'');
  const tb=x=>x==='-'?'<span class="sg-tsep"></span>':x.html!=null?x.html:'<button type="button" class="sg-tb'+(x.on?' on':'')+'"'+at(x)+'>'+(x.i?nxSvg(x.i):'')+'<span>'+nxE(x.t)+'</span>'+(x.dd?'<span class="dd"></span>':'')+'</button>';
  const ong=(o.onglets||[]).length?'<div class="sg-onglets" role="tablist"'+(o.cle?' data-cle="'+o.cle+'"':'')+'>'+o.onglets.map(x=>'<button type="button" role="tab" aria-selected="'+(x.on?'true':'false')+'" class="'+(x.on?'on':'')+'"'
      +at(Object.assign({fn:'sgong'},x))+'>'+nxE(x.t)+(x.n!=null?'<small>'+nxE(String(x.n))+'</small>':'')+'</button>').join('')+'</div>':'';
  const ch=(o.choix||[]).filter(Boolean).map(g=>g.html!=null?g.html:'<span class="sg-nch-g"'+(g.si?' data-sgs="'+g.si+'"'+(String(g.si).split(' ').includes(cur)?'':' hidden'):'')+'>'+(g.lb?'<span class="lb">'+nxE(g.lb)+'</span>':'')
      +g.items.map(x=>'<button type="button" class="'+(x.on?'on':'')+'" aria-pressed="'+(x.on?'true':'false')+'"'+at(x)+'>'+nxE(x.t)+'</button>').join('')+'</span>').join('');
  const G=(o.gauche||[]).filter(Boolean), D=(o.droite||[]).filter(Boolean);
  return (ong||ch?'<div class="sg-nav">'+(ong||'<span class="sg-nfin"></span>')+(ch?'<div class="sg-nch">'+ch+'</div>':'')+'</div>':'')
    +(G.length||D.length?'<div class="sg-tbar">'+G.map(tb).join('')+'<span class="sg-tfin"></span>'+D.map(tb).join('')+'</div>':''); };
/* menu ouvert sous un bouton de la barre (« Fonctions ▾ », « Imprimer ▾ ») */
const sgMenuSous=(el,items)=>{ const r=el.getBoundingClientRect(); return sgMenuAt(r.left,r.bottom+2,items); };
/* Boutons d'action restés dans un bandeau jaune (listes, modules de la page du projet, Bibliothèque, Contacts…) → barre en texte sous les chiffres (15.11.2026, même
   principe que sgPageNav, pour toutes les pages sans les réécrire une à une) : les boutons sont DÉPLACÉS tels quels (attributs, gestionnaires, clics délégués gardés),
   « ⋯ » devient « Fonctions ▾ » à droite ; un bouton de retour (« ‹ … ») et les indications restent dans le bandeau ; les boutons d'action de la ligne des filtres
   (.sgsv-fil .dr) rejoignent la barre. Point d'insertion : après les chiffres et la ligne des filtres qui suivent le bandeau. Fenêtres et documents ouverts : pas touchés. */
const SG_TB_SAUTE='.nx-kpis,.sgsv-fil,.sgpc-dem,.sgpl-bar,.sg-nav';
function sgBandeauVersBarre(root){ if(!root) return;
  root.querySelectorAll('.sgfh-tete').forEach(bd=>{ if(bd.closest('.ov,.dlg,.sgdv,.sglv,.sg-visu')||!bd.parentNode) return;
    const act=[...bd.querySelectorAll('button.nx-btn')].filter(b=>!/^\s*‹/.test(b.textContent||'')), par=bd.parentNode;
    const run=[]; for(let n=bd.nextElementSibling;n;n=n.nextElementSibling){ if(n.matches(SG_TB_SAUTE)||(n.tagName==='DIV'&&!n.className&&(!n.children.length||n.firstElementChild.matches('.nx-kpis')))) run.push(n); else break; }
    /* chiffres toujours juste sous le bandeau (permis : la ligne des demandes passait avant) */
    const kp=run.find(x=>x.matches('.nx-kpis')); if(kp&&run[0]!==kp){ bd.after(kp); run.splice(run.indexOf(kp),1); run.unshift(kp); }
    let ref=run.length?run[run.length-1]:bd;
    const fil=run.filter(x=>x.matches('.sgsv-fil,.sgpl-bar')).flatMap(x=>[...x.querySelectorAll(x.matches('.sgsv-fil')?'.dr button.nx-btn':'button.nx-btn')]);
    if(!act.length&&!fil.length) return;
    let tb=ref.nextElementSibling; if(!tb||!tb.matches('.sg-tbar.sg-tbar-auto')){ tb=document.createElement('div'); tb.className='sg-tbar sg-tbar-auto'; tb.innerHTML='<span class="sg-tfin"></span>'; ref.after(tb); }
    const fin=tb.querySelector('.sg-tfin'), vides=new Set();
    [...act,...fil].forEach((b,i)=>{ vides.add(b.parentNode); const plus=/^\s*⋯\s*$/.test(b.textContent||'');
      b.classList.remove('nx-btn','pri','sm'); b.classList.add('sg-tb'); b.style.height='';
      if(plus){ b.innerHTML=nxSvg('gear')+'<span>Fonctions</span><span class="dd"></span>'; if(!b.title) b.title='Autres actions'; fin.after(b); return; }
      const tn=[...b.childNodes].reverse().find(n=>n.nodeType===3&&n.nodeValue.trim()); if(tn&&/\s*▾\s*$/.test(tn.nodeValue)){ tn.nodeValue=tn.nodeValue.replace(/\s*▾\s*$/,''); b.insertAdjacentHTML('beforeend','<span class="dd"></span>'); }
      if(i===act.length&&act.length) fin.before(Object.assign(document.createElement('span'),{className:'sg-tsep'}));
      fin.before(b); });
    vides.forEach(c=>{ if(c&&c!==bd&&!c.children.length&&!String(c.textContent||'').trim()&&!c.matches('.sgfh-tete')) c.remove(); }); }); }
{ const brancher=()=>{ const m=document.getElementById('main'); if(!m){ setTimeout(brancher,300); return; } let en=false;
    new MutationObserver(()=>{ if(en) return; en=true; try{ sgBandeauVersBarre(m); }catch(e){ console.error(e); } en=false; }).observe(m,{childList:true,subtree:true}); sgBandeauVersBarre(m); };
  brancher(); }

/* ═══ Accueil ═══ */
VIEWS['nx-home']={
  /* accueil personnel (07.10.2026) : selon la personne et son profil d'accès (sg3_plus.js : sgDroit, sgMesProjets…) — ses projets en
     cours, ses tâches à exécuter, son temps ; l'équipe, les factures et les montants seulement si son profil les permet */
  render(m){ const me=nxMe(), now=new Date(), y=now.getFullYear(), mo=now.getMonth(), mon=mondayOf(now), k0=dayKey(mon), kSun=dayKey(new Date(mon.getFullYear(),mon.getMonth(),mon.getDate()+6));
    const D_=(k,n)=>typeof sgDroit!=='function'||sgDroit(k,n), adm=typeof sgAdmin!=='function'||sgAdmin(), equipe=D_('heures','projets');
    const logs=DS.all('timelog'), mine=me?logs.filter(r=>String(r.STAFF_ID)===String(me.ID)):[];
    const sum=(a,f)=>a.reduce((s,r)=>s+(f(r)?+r.TIMEPERIOD||0:0),0);
    const wk=sum(mine,r=>tlKey(r)>=k0&&tlKey(r)<=kSun), mth=sum(mine,r=>+r.TIMEYEAR===y&&+r.TIMEMONTH===mo);
    const tMonth=me?nxTarget(me.ID,y,mo):0, tWeek=nxObjectifSemaine(me,mon,y,mo,tMonth);
    const teamM=logs.filter(r=>+r.TIMEYEAR===y&&+r.TIMEMONTH===mo), teamH=sum(teamM,()=>1), teamC=sum(teamM,r=>+r.ISCHARGEABLE);
    const lim30=dayKey(new Date(y,mo,now.getDate()-30)), per={};
    mine.forEach(r=>{ const k=tlKey(r), x=per[r.PROJECT_ID]||(per[r.PROJECT_ID]={h30:0,last:0}); if(k>=lim30) x.h30+=+r.TIMEPERIOD||0; if(k>x.last){ x.last=k; x.d=tlDate(r); } });
    const mesP=typeof sgMesProjets==='function'?sgMesProjets():new Set(Object.keys(per));
    let enCours=[...mesP].map(id=>DS.get('project',id)).filter(p=>p&&+p.PROJECTSTATECODE===2&&!(typeof sgInterne==='function'&&sgInterne(p)));
    const titreP=enCours.length||!adm?'Mes projets en cours':'Projets en cours du bureau';
    if(!enCours.length&&adm) enCours=DS.all('project').filter(p=>+p.PROJECTSTATECODE===2&&!(typeof sgInterne==='function'&&sgInterne(p)));
    const myP=enCours.map(p=>({p,...(per[p.ID]||{h30:0,last:0})})).sort((a,b)=>b.h30-a.h30||b.last-a.last||cmp(a.p.NUMBER,b.p.NUMBER)), maxP=Math.max(1,...myP.map(x=>x.h30));
    /* tâches ouvertes : sgTacheOuverte (règle des listes Tâches) ; jusqu'au 09.12.2026, toute tâche sans date de réglage */
    const mesStaffs=new Set(me?[String(me.ID)]:[]), tachesAll=DS.all('projecttask').filter(sgTacheOuverte);
    const taches=tachesAll.filter(t=>mesStaffs.has(String(t.STAFF_ID))).sort((a,b)=>(+b.ISURGENT-+a.ISURGENT)||cmp(a.DEADLINE||'9999',b.DEADLINE||'9999'));
    const weeks=[]; for(let i=11;i>=0;i--){ const d=new Date(mon); d.setDate(d.getDate()-7*i); weeks.push({d,k:dayKey(d),ke:dayKey(new Date(d.getFullYear(),d.getMonth(),d.getDate()+6)),a:0,b:0}); }
    const wk0=weeks[0].k; (equipe?logs:mine).forEach(r=>{ const k=tlKey(r); if(k<wk0) return; const w=weeks.find(x=>k>=x.k&&k<=x.ke); if(!w) return; if(+r.ISCHARGEABLE) w.a+=+r.TIMEPERIOD||0; else w.b+=+r.TIMEPERIOD||0; });
    weeks.forEach(w=>{ w.l='Semaine '+isoWeek(w.d)[1]; w.s=String(isoWeek(w.d)[1]); });
    const team=equipe?staffList().map(s=>({s,h:sum(logs.filter(r=>String(r.STAFF_ID)===String(s.ID)),r=>tlKey(r)>=k0&&tlKey(r)<=kSun)})).filter(x=>adm||x.h>0).sort((a,b)=>b.h-a.h):[];
    const pins=nxLS.get('nx_pins3',[]).map(nxRef).filter(Boolean), argent=!(typeof sgFinVerrou==='function'&&sgFinVerrou());
    const greet=now.getHours()<12?'Bonjour':now.getHours()<18?'Bon après-midi':'Bonsoir', fn=nxFirstName();
    const acts='<div class="acts"><button class="nx-btn pri" data-go="h-saisie">'+nxSvg('timer')+'Saisir mon temps</button><button class="nx-btn" data-go="h-saisie">'+nxSvg('cal')+'Ma feuille d’heures</button>'
      +(D_('projets_modifier','tous')?'<button class="nx-btn" data-fn="np">'+nxSvg('folder')+'Nouveau projet</button>':'')
      +(D_('contrats','validation')?'<button class="nx-btn" data-go="fx-calchono" data-arg="new">'+nxSvg('contrat')+'Nouveau contrat</button>':'')
      +(D_('factures','validation')?'<button class="nx-btn" data-go="fx-saisie" data-arg="new">'+nxSvg('receipt')+'Nouvelle facture</button>':'')
      +'<button class="nx-btn" data-go="frais">'+nxSvg('coins')+'Note de frais</button><button class="nx-btn" data-fn="pal">'+nxSvg('search')+'Rechercher <span class="nx-kbd" style="margin-left:auto">⌘K</span></button>'
      +(typeof sgTacheCockpitProjets==='function'&&sgTacheCockpitProjets().length?'<button class="nx-btn" data-fn="tache">'+nxSvg('task')+'Tâches</button>':'')+'</div>';
    const tache=t=>{ const p=DS.get('project',t.PROJECT_ID), late=t.DEADLINE&&t.DEADLINE<today();
      const dom=p&&(typeof sgPdomListe!=='function'||sgPdomListe().some(([,L])=>L.includes('Tâches')));   /* la tâche elle-même : page du projet ▸ Tâches (le tableau de bord n'a plus d'onglet des tâches, 10.12.2026) */
      return '<div class="nx-row" '+(dom?'data-go="nx-pdom" data-arg="'+nxE(p.ID)+'|Tâches"':'data-go="taches-encours"')+'>'+nxSvg('task')+'<div class="t"><b>'+nxE(t.SUBJECT||'(sans objet)')+'</b><span>'+nxE(p?projLabel(p):'')+'</span></div>'
        +(+t.ISURGENT?'<span class="nx-tag urg">Urgent</span>':'')+'<span class="m"'+(late?' style="color:var(--s-rouge)"':'')+'>'+(t.DEADLINE?dfr(t.DEADLINE):'')+'</span></div>'; };
    const right='<div class="nx-kpis">'
      +nxKpi('timer','Mon temps cette semaine',nxH(wk)+'<small>/ '+nxH(tWeek)+' h</small>',me&&tWeek?Math.round(wk/tWeek*100)+' % de l’objectif':'',tWeek?wk/tWeek*100:0,'h-saisie',1)
      +nxKpi('cal','Mon temps ce mois',nxH(mth)+'<small>/ '+nxH(tMonth)+' h</small>',MOISL[mo]+' '+y,tMonth?mth/tMonth*100:0,'h-rapport')
      +nxKpi('folder',titreP,String(enCours.length),'en cours',null,'nx-mesprojets')
      +(equipe?nxKpi('users',adm?'Temps de l’équipe ce mois':'Temps sur mes projets ce mois',nxH(teamH)+'<small>h</small>',adm?(teamH?Math.round(teamC/teamH*100):0)+' % facturable':'',adm?(teamH?teamC/teamH*100:0):null,(typeof sgVueOk!=='function'||sgVueOk('mg-heures'))?'mg-heures':null)   /* part facturable (texte et jauge) : administrateur seulement (05.12.2026, Paulo, essai « Chef de projet » : « supprimer chez collaborateur et chef de projet ») */

              :nxKpi('task','Mes tâches à exécuter',String(taches.length),taches.filter(t=>t.DEADLINE&&t.DEADLINE<today()).length+' en retard',null,'taches-encours'))
      +'</div><div class="nx-grid">'
      +nxCard('c7',titreP,myP.length?'<div class="b flush">'+myP.slice(0,8).map(x=>'<div class="nx-row" data-ref="p:'+nxE(x.p.ID)+'"><span class="nx-tag num">'+nxE(x.p.NUMBER)+'</span><div class="t"><b>'+nxE(x.p.TITLE)+'</b><span>'+(x.d?'Ma dernière saisie '+nxRel(x.d):'Pas encore de saisie')+'</span></div>'
        +nxMiniBar(x.h30,maxP)+'<span class="m">'+nxH(x.h30)+' h</span></div>').join('')+(myP.length>8?'<div class="nx-row" data-go="nx-mesprojets"><div class="t"><span>… et '+(myP.length-8)+' autre(s)</span></div></div>':'')+'</div>'
        :'<div class="nx-empty">Aucun projet en cours dans votre équipe.</div>','<span class="n">mes heures, 30 jours</span><span class="a" data-go="nx-mesprojets">Mes projets</span>')
      +nxCard('c5','Mes tâches à exécuter',taches.length?'<div class="b flush">'+taches.slice(0,8).map(tache).join('')+'</div>':'<div class="nx-empty">Aucune tâche qui vous est attribuée.</div>','<span class="a" data-go="taches-encours">Tâches</span>')
      +(argent&&D_('factures','lecture')&&(typeof sgAdmin!=='function'||sgAdmin())?nxCard('c5','Factures à suivre','<div class="b flush" id="sg-home-fx"><div class="nx-empty">Chargement de la facturation…</div></div>','<span class="a" data-go="fx-factures">Factures</span>'):'')   /* Factures à suivre : administrateur seulement (05.12.2026, Paulo, essai « Chef de projet » : « supprimer pour chef de projet et collaborateur ») */
      +(adm?nxCard('c7',equipe?(adm?'Temps de l’équipe — 12 semaines':'Temps sur mes projets — 12 semaines'):'Mon temps — 12 semaines','<div class="b">'+nxBars(weeks,{la:'facturable',lb:'non facturable'})+nxLegend()+'</div>','<span class="a" data-go="h-rapport">Rapports</span>'):'')   /* carte des 12 semaines : administrateur seulement — retirée pour le chef de projet (05.12.2026, Paulo : « supprimer chez chef de projet »), puis pour le collaborateur (même jour, « supprimer pour collaborateur ») */
      +(equipe?nxCard('c5',adm?'Équipe cette semaine':'Sur mes projets cette semaine','<div class="b flush">'+(team.length?team.map(x=>'<div class="nx-person" data-ref="s:'+nxE(x.s.ID)+'"><div class="nx-av">'+nxE(nxIni(staffName(x.s)))+'</div><div class="t"><b>'+nxE(staffName(x.s))+'</b><span>'+nxE(x.s.INITIALS||'')+'</span></div>'+nxMiniBar(x.h,tWeek)+'<span class="m" style="min-width:48px;text-align:right">'+nxH(x.h)+' h</span></div>').join(''):'<div class="nx-empty">Aucune saisie cette semaine.</div>')+'</div>'):'')
      +((typeof SG_ACC==='undefined'||SG_ACC.profil!=='collab')?nxCard('c5','Favoris',pins.length?'<div class="b flush">'+pins.map(r=>'<div class="nx-row" data-ref="'+r.k+':'+nxE(r.id)+'">'+nxSvg(r.ico)+'<div class="t"><b>'+nxE(r.t)+'</b><span>'+nxE(r.tag||r.sub||'')+'</span></div></div>').join('')+'</div>':'<div class="nx-empty">Épinglez un projet, un contact ou un collaborateur depuis sa fiche pour le retrouver ici.</div>'):'')   /* Favoris : pas pour le collaborateur (05.12.2026, Paulo : « supprimer pour collaborateur ») */
      +'</div>';
    const pg=nxPage(m,'<div class="sg-split">'+sgIntro('',nxE(greet)+(fn?' <br>'+nxE(fn):''),nxE(nxCap(nxDay(now)))+' · semaine '+isoWeek(now)[1],acts)+'<div>'+right+'</div></div>');
    pg._fn.np=()=>editProject(); pg._fn.pal=()=>nxPal(); pg._fn.tache=()=>sgTacheCockpit();
    pg.querySelectorAll('.nx-kpi.lnk').forEach(k=>k.onclick=()=>go(k.dataset.go));
    if(document.getElementById('sg-home-fx')) fxEnsure().then(()=>{ const box=document.getElementById('sg-home-fx'); if(!box) return; const D=fxData(); if(!D){ box.innerHTML='<div class="nx-empty">Facturation indisponible.</div>'; return; }
      const td=today(), lst=D.f.filter(fxUnpaid).sort((a,b)=>cmp(a.ech,b.ech)).slice(0,6);
      box.innerHTML=lst.length?lst.map(f=>{ const late=f.ech&&f.ech<td; return '<div class="nx-row" data-go="fx-saisie" data-arg="f:'+nxE(f.id)+'">'+nxSvg('receipt')+'<div class="t"><b>'+nxE(f.num||'(sans numéro)')+'</b><span>'+nxE(fxClient(D,f))+'</span></div><span class="m">'+nxCHF((+f._ttc||0)+(+f._fttc||0))+' CHF</span>'
        +'<span class="nx-tag '+(late?'urg':'s3')+'">'+(late?'Échue':'Échéance')+' '+(f.ech?dfr(f.ech):'')+'</span></div>'; }).join(''):'<div class="nx-empty">Aucune facture ouverte.</div>'; }).catch(()=>{}); },
  refresh(ts){ if(hit(ts,'timelog','project','projecttask','staff')) go('nx-home'); }
};

/* ═══ Vues d'ensemble des domaines ═══ */
/* catégorie d'un projet d'après son titre (18.10.2026 : la base n'a pas de genre « expertise » ni « faisabilité ») */
const sgCatProjet=p=>{ const t=String((p&&p.TITLE)||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase(); return /\bexpert/.test(t)?'expertise':/faisabilit/.test(t)?'faisabilite':'architecture'; };
const SG_CAT_L={architecture:'Projet',expertise:'Expertise',faisabilite:'Faisabilité'};   // « architecture » affiché « Projets » (18.10.2026)
async function sgFigs(k){ const n=t=>DS.all(t).length, f=(v,t)=>({v,t});
  if(k==='projets'){ const ps=DS.all('project'), c=s=>ps.filter(p=>+p.PROJECTSTATECODE===s).length, ext=ps.filter(p=>!(typeof sgInterne==='function'&&sgInterne(p)));
    const cat=(k2,t)=>{ const L=ext.filter(p=>sgCatProjet(p)===k2); return f(L.length,t+' · '+L.filter(p=>+p.PROJECTSTATECODE===2).length+' en cours'); };   // 18.10.2026 : catégories séparées
    return [f(ps.length,'projets au total'),cat('architecture','projets'),cat('expertise','expertises'),cat('faisabilite','faisabilités'),
      f(c(2),'en cours'),f(c(3),'en attente'),f(c(4),'terminés'),(n=>f(n,n>1?'tâches ouvertes':'tâche ouverte'))(DS.all('projecttask').filter(t=>!t.DONEDATE).length)]; }
  if(k==='chantier'){ await DS.need(['costplanning','costestimate','costcontrol']); return [f(n('costplanning'),'estimations'),f(n('costestimate'),'devis'),f(n('devisdocument'),'appels d’offres'),f(n('costcontrol'),'contrôles des coûts')]; }
  if(k==='contacts') return [f(DS.all('contactowner').filter(o=>!+o.ISHIDDEN).length,'entités'),f(n('contact'),'adresses'),f(n('contactgroup'),'listes'),f(n('property'),'catégories')];
  if(k==='temps'){ const me=nxMe(), now=new Date(), mon=mondayOf(now), k0=dayKey(mon), mine=me?DS.by('timelog','STAFF_ID',me.ID):[];
    const wk=mine.filter(r=>tlKey(r)>=k0).reduce((s,r)=>s+(+r.TIMEPERIOD||0),0), mo=mine.filter(r=>+r.TIMEYEAR===now.getFullYear()&&+r.TIMEMONTH===now.getMonth()).reduce((s,r)=>s+(+r.TIMEPERIOD||0),0);
    return [f(nxH(wk)+' h','ma semaine'),f(nxH(mo)+' h','mon mois')]; }
  /* Notes de frais (25.11.2026, Paulo : « ajoute comme pour les heures les tuiles en lien avec frais ») : mes frais du mois et ce qui reste à me rembourser —
     les deux chiffres des frais quittent la vue d'ensemble Heures */
  if(k==='ndf'){ const me=nxMe(), now=new Date(), mine=me?DS.by('projectcost','STAFF_ID',me.ID):[], mo=mine.filter(r=>+r.DATEYEAR===now.getFullYear()&&+r.DATEMONTH===now.getMonth());
    const ex=mine.filter(r=>+r.ISREFUNDABLE&&!+r.ISREFUNDED);
    return [f(mo.length,mo.length>1?'notes de frais ce mois':'note de frais ce mois'),f(nxCHF(mo.reduce((s,r)=>s+pcAmount(r),0)),'CHF ce mois'),f(ex.length,'dépenses à rembourser'),f(nxCHF(ex.reduce((s,r)=>s+pcAmount(r),0)),'CHF à rembourser')]; }
  if(k==='administration'){ if(typeof sgAdmin==='function'&&!sgAdmin()) return [];   /* chiffres du contrôle des heures : administrateur seulement */
    const now=new Date(), L=DS.all('timelog').filter(r=>+r.TIMEYEAR===now.getFullYear()&&+r.TIMEMONTH===now.getMonth()&&!+r.ISHOLIDAY);
    const c=s=>L.filter(r=>(+r.TIMELOGSTATECODE||0)===s).length;
    return [f(nxH(L.reduce((t,r)=>t+(+r.TIMEPERIOD||0),0))+' h','heures du bureau ce mois'),f(L.filter(r=>SGC_ETAT(r)==='ctl').length,'inscriptions à contrôler ce mois'),f(c(1),'refusées ce mois')]; }
  if(k==='admin'){ const U=typeof sgComptes==='function'?sgComptes():[], on=U.filter(u=>+u.ISENABLED), a=typeof sgAcces==='function'?sgAcces():{};
    return [f(on.length,'comptes activés'),f(typeof sgProfilDe==='function'?on.filter(u=>sgProfilDe(u)==='admin').length:'—','administrateurs'),f(a.hash?'Défini':'Aucun','code d’accès sur ce poste')]; }
  if(k==='equipe'){ const st=DS.all('staff'); return [f(st.filter(s=>+s.ISACTIVE).length,'collaborateurs actuels'),f(st.filter(s=>!+s.ISACTIVE).length,'anciens collaborateurs')]; }
  if(k==='rh'&&typeof sgRhChiffres==='function') return sgRhChiffres(f);
  if(k==='facturation'){ await fxEnsure(); const D=fxData(); if(!D) return []; const y=String(new Date().getFullYear()), op=D.f.filter(fxUnpaid);
    return [f(D.c.filter(c=>!c.annule).length,'contrats'),f(D.c.filter(c=>c.signe).length,'signés'),f(D.f.filter(x=>String(x.date||'').startsWith(y)).length,'factures '+y),f(op.length,'factures ouvertes'),
      f(nxCHF(op.reduce((s,x)=>s+(+x._ttc||0)+(+x._fttc||0),0)),'CHF ouverts')]; }
  if(k==='finances'){ const pc=DS.all('projectcontract').filter(c=>!+c.ISSUBCONTRACT); return [f(pc.length,'contrats des projets'),f(nxCHF(pc.reduce((s,c)=>s+(+c.CONTRACTAMOUNT||0),0)),'CHF sous contrat')]; }
  if(k==='biblio'){ await DS.need(['modele','modeledocument']); return [f(n('modele'),'modèles'),f(n('modeledocument'),'documents types')]; }
  if(k==='reglages') return [f(num(DS.all('timelog').length,0),'saisies de temps'),f(n('project'),'projets'),f(n('contactowner'),'contacts'),f(DS.seq,'version de la base')];
  return []; }
SG_DOM.filter(d=>d.k!=='accueil').forEach(d=>{ VIEWS['dom-'+d.k]={ render(m){
    const its=d.items.filter(it=>!it.hide&&nxCan(it.v)), main=its.filter(it=>!it.reg), reg=its.filter(it=>it.reg);
    const libres=main.filter(it=>!it.grp), grps=[...new Set(main.filter(it=>it.grp).map(it=>it.grp))];   /* sous-menus : une rubrique chacun (25.10.2026) */
    const tile=it=>'<div class="sg-tile'+(it.hero?' hero':'')+'" data-go="'+it.v+'"><div class="ti">'+nxSvg(it.ico)+'<h3>'+nxE(it.t)+'</h3></div><p>'+nxE(it.d||'')+'</p><div class="ft">'+(it.reg?'<span class="nx-tag fx">Registre Facturation</span>':'')+nxSvg('arrow','go')+'</div></div>';
    const html='<div class="sg-split">'+sgIntro(d.t,nxE(d.t),nxE(d.d||''),'<div class="sg-figs" id="sg-figs"></div>')
      +(its.length?'':'<div class="nx-empty">Aucun module pour le moment.</div>')+'<div class="sg-tiles">'+libres.map(tile).join('')+grps.map(g=>'<div class="sg-gt">'+nxE(g)+'</div>'+main.filter(it=>it.grp===g).map(tile).join('')).join('')+(reg.length?'<div class="sg-gt">Registres et archives de l’app Facturation</div>'+reg.map(tile).join(''):'')+'</div></div>';
    nxPage(m,html);
    sgFigs(d.k).then(fs=>{ const b=document.getElementById('sg-figs'); if(b&&VIEW&&VIEW.id==='dom-'+d.k) b.innerHTML=fs.map(x=>'<div class="sg-fig"><div class="n">'+nxE(x.v)+'</div><div class="t">'+nxE(x.t)+'</div></div>').join(''); }).catch(e=>console.error(e)); } }; });

/* ═══ Fiche projet ═══ */
VIEWS['nx-projet']={
  render(m,arg){ const p=DS.get('project',arg); if(!p){ nxPage(m,'<div class="nx-empty">Projet introuvable. Choisissez un projet avec ⌘K.</div>'); return; }
    VIEW.nxTitle=(p.NUMBER?p.NUMBER+' · ':'')+(p.TITLE||''); nxRecent('p',p.ID);
    const logs=DS.by('timelog','PROJECT_ID',p.ID), now=new Date(), lim30=dayKey(new Date(now.getFullYear(),now.getMonth(),now.getDate()-30));
    let tot=0, h30=0, chg=0, cost=0; const bySt={}, byPh={}, byM={};
    logs.forEach(r=>{ const v=+r.TIMEPERIOD||0, d=tlDate(r); tot+=v; if(tlKey(r)>=lim30) h30+=v; if(+r.ISCHARGEABLE) chg+=v; cost+=v*nxRate(r.STAFF_ID,d);
      bySt[r.STAFF_ID]=(bySt[r.STAFF_ID]||0)+v; if(r.PHASE_ID!=null) byPh[r.PHASE_ID]=(byPh[r.PHASE_ID]||0)+v; const mk=d.getFullYear()*12+d.getMonth(); byM[mk]=(byM[mk]||0)+v; });
    const costs=DS.by('projectcost','PROJECT_ID',p.ID).reduce((s,r)=>s+pcAmount(r),0);
    const contr=DS.by('projectcontract','PROJECT_ID',p.ID).filter(c=>!+c.ISSUBCONTRACT).reduce((s,c)=>s+(+c.CONTRACTAMOUNT||0),0);
    const mks=Object.keys(byM).map(Number), mEnd=now.getFullYear()*12+now.getMonth(), mStart=Math.max(mks.length?Math.min(...mks):mEnd-11,mEnd-23), months=[];
    for(let k=Math.min(mStart,mEnd-11);k<=mEnd;k++) months.push({l:MOISL[k%12]+' '+Math.floor(k/12),s:MOIS[k%12].replace('.',''),a:byM[k]||0});
    const team=Object.entries(bySt).map(([id,v])=>({s:DS.get('staff',id),v})).filter(x=>x.s).sort((a,b)=>b.v-a.v);
    const mem=DS.by('projectmember','PROJECT_ID',p.ID).filter(x=>!+x.ISHIDDEN&&+x.TEAMROLECODE!==12&&+x.TEAMROLECODE!==90).sort((a,b)=>(ROLE_ORD[a.TEAMROLECODE]??99)-(ROLE_ORD[b.TEAMROLECODE]??99)||cmp(a.SORTORDER,b.SORTORDER));
    const phases=DS.by('projectphase','PROJECT_ID',p.ID).sort((a,b)=>cmp(a.NUMBER,b.NUMBER));
    const notes=DS.by('projectnote','PROJECT_ID',p.ID).sort((a,b)=>cmp(b.CHANGEDDATE,a.CHANGEDDATE)), tasks=DS.by('projecttask','PROJECT_ID',p.ID).sort((a,b)=>cmp(a.DEADLINE,b.DEADLINE));
    const last=logs.slice().sort((a,b)=>tlKey(b)-tlKey(a)||cmp(b.TIMEHOUR1,a.TIMEHOUR1)).slice(0,8), mo=projMO(p), pin=nxPinned('p',p.ID);
    const html='<div class="nx-hero"><div class="ic">'+nxE(String(p.NUMBER||'').slice(0,5)||nxIni(p.TITLE))+'</div><div class="tx"><h2>'+nxE(p.TITLE||p.NUMBER)+'</h2><div class="meta"><span class="nx-tag num">'+nxE(p.NUMBER||'')+'</span>'+nxStateTag(p)
      +(mo?'<span>'+nxSvg('person')+nxE(mo)+'</span>':'')+(p.LOCATION?'<span>'+nxSvg('map')+nxE(p.LOCATION)+'</span>':'')+(p.PROJECTSTARTDATE?'<span>'+nxSvg('cal')+dfr(p.PROJECTSTARTDATE)+(p.PROJECTENDDATE?' → '+dfr(p.PROJECTENDDATE):'')+'</span>':'')
      +(+p.ISINTERNAL?'<span class="nx-tag">Interne</span>':'')+'</div></div><div class="nx-acts"><button class="nx-btn'+(pin?' on':'')+'" data-fn="pin">'+nxSvg('pin')+(pin?'Favori':'Favori')+'</button>'
      +'<button class="nx-btn" data-fn="mem">'+nxSvg('users')+'Intervenants</button><button class="nx-btn" data-fn="ph">'+nxSvg('list')+'Phases</button><button class="nx-btn" data-fn="more">'+nxSvg('more')+'</button><button class="nx-btn pri" data-fn="edit">'+nxSvg('edit')+'Modifier</button></div></div>'
      +'<div class="nx-kpis">'+nxKpi('clock','Temps total',nxH(tot)+'<small>h</small>',nxH(h30)+' h ces 30 derniers jours',null,null,1)+nxKpi('trend','Part facturable',(tot?Math.round(chg/tot*100):0)+'<small>%</small>',nxH(chg)+' h facturables',tot?chg/tot*100:0)
      +nxKpi('coins','Coût de revient',nxCHF(cost)+'<small>CHF</small>','au taux de chaque collaborateur')+nxKpi('receipt','Notes de frais',nxCHF(costs)+'<small>CHF</small>','frais saisis sur le projet')
      +nxKpi('wallet','Contrats',nxCHF(contr)+'<small>CHF</small>',contr&&cost?'temps consommé : '+Math.round(cost/contr*100)+' % du contrat':'montant des contrats',contr?cost/contr*100:null)+'</div>'
      +'<div class="nx-grid">'+nxCard('c8','Temps par mois','<div class="b">'+nxBars(months,{every:months.length>14?2:1})+'</div>')
      +nxCard('c4','Équipe','<div class="b flush">'+(team.length?team.slice(0,9).map(x=>'<div class="nx-person" data-ref="s:'+nxE(x.s.ID)+'"><div class="nx-av">'+nxE(nxIni(staffName(x.s)))+'</div><div class="t"><b>'+nxE(staffName(x.s))+'</b><span>'+Math.round(x.v/tot*100)+' % du temps</span></div><span class="m">'+nxH(x.v)+' h</span></div>').join(''):'<div class="nx-empty">Aucune saisie de temps.</div>')+'</div>')
      +nxCard('c6','Intervenants','<div class="b flush">'+(mem.length?mem.map(x=>{ const c=DS.get('contact',x.CONTACT_ID), o=c&&DS.get('contactowner',c.CONTACTOWNER_ID);
          return '<div class="nx-person"'+(o?' data-ref="c:'+nxE(o.ID)+'"':'')+'><div class="nx-av ext">'+nxE(nxIni(contactName(c)))+'</div><div class="t"><b>'+nxE(contactName(c)||'—')+'</b><span>'+nxE(teamRole(x.TEAMROLECODE))+(x.BKP?' · CFC '+nxE(x.BKP):'')+'</span></div>'+(c&&c.PHONENUMBER1?'<span class="m">'+nxE([c.PHONEAREA1,c.PHONENUMBER1].filter(Boolean).join(' '))+'</span>':'')+'</div>'; }).join(''):'<div class="nx-empty">Aucun intervenant.</div>')+'</div>','<span class="n">'+mem.length+'</span><span class="a" data-fn="mem">Gérer</span>')
      +nxCard('c6','Phases',phases.length?'<div class="b flush"><table class="nx-tbl"><tr><th>Phase</th><th class="r">Temps</th><th class="r">Budget</th><th></th></tr>'+phases.map(f=>{ const v=byPh[f.ID]||0, b=+f.TIMEBUDGET||0;
          return '<tr><td>'+nxE((f.NUMBER!=null?f.NUMBER+' · ':'')+nm(f))+'</td><td class="r">'+nxH(v)+' h</td><td class="r">'+(b?nxH(b)+' h':'—')+'</td><td style="width:100px">'+(b?nxMiniBar(v,b):'')+'</td></tr>'; }).join('')+'</table></div>':'<div class="nx-empty">Aucune phase configurée.</div>','<span class="a" data-fn="ph">Configurer</span>')
      +nxCard('c7','Dernières saisies',last.length?'<div class="b flush"><table class="nx-tbl"><tr><th>Date</th><th>Collaborateur</th><th>Activité</th><th class="r">Durée</th></tr>'+last.map(r=>{ const s=DS.get('staff',r.STAFF_ID), a=DS.get('projectactivity',r.ACTIVITY_ID)||DS.get('activity',r.ACTIVITY_ID);
          return '<tr><td>'+dfr(diso(tlDate(r)))+'</td><td>'+nxE(s?s.INITIALS||staffName(s):'')+'</td><td style="max-width:280px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'+nxE([nm(a),r.DESCRIPTION].filter(Boolean).join(' — '))+'</td><td class="r">'+nxH(r.TIMEPERIOD)+' h</td></tr>'; }).join('')+'</table></div>':'<div class="nx-empty">Aucune saisie.</div>','<span class="a" data-go="aff-controlling">Suivi & écarts</span>')
      +nxCard('c5','Notes & tâches','<div class="b flush">'+(notes.length||tasks.length?tasks.map(t=>'<div class="nx-row">'+nxSvg('task')+'<div class="t"><b>'+nxE(t.SUBJECT||'')+'</b><span>'+(t.DONEDATE?'Réglée le '+dfr(t.DONEDATE):t.DEADLINE?'Échéance '+dfr(t.DEADLINE):'')+'</span></div>'+(+t.ISURGENT&&!t.DONEDATE?'<span class="nx-tag urg">Urgent</span>':'')+'</div>').join('')
          +notes.map(n=>'<div class="nx-row" style="cursor:default">'+nxSvg('doc')+'<div class="t"><b>'+nxE(n.SUBJECT||'Note')+'</b><span>'+nxE([n.OWNER,dfrT(n.CHANGEDDATE),n.CONTENT].filter(Boolean).join(' · '))+'</span></div></div>').join(''):'<div class="nx-empty">Aucune note ni tâche.</div>')+'</div>')
      +nxCard('c12','Contrats et factures du bureau','<div class="b flush" id="sg-p-fx"><div class="nx-empty">Recherche dans la facturation…</div></div>','<span class="a" data-go="fx-contrats">Contrats d’honoraires</span>')
      +'</div>';
    const pg=nxPage(m,html);
    Object.assign(pg._fn,{edit:()=>editProject(p),mem:()=>cfgMembers(p),ph:()=>cfgPhases(p),pin:b=>{ const on=nxTogglePin('p',p.ID); b.classList.toggle('on',on); },
      more:b=>popMenu(b,[{t:'Activités',fn:()=>cfgActivities(p)},{t:'Tarifs de facturation',fn:()=>cfgRates(p)},{t:'Subdivisions',fn:()=>cfgSubprojects(p)},'-',
        {t:'Mes projets',fn:()=>go('nx-mesprojets')},{t:'Suivi & écarts',fn:()=>go('aff-controlling')},{t:'Contrôle des coûts',fn:()=>go('coco')},{t:'Contrats des projets',fn:()=>go('mg-contrats')}])});
    /* contrats et factures de l'app Facturation : code d'affaire = numéro du projet */
    fxEnsure().then(()=>{ const box=document.getElementById('sg-p-fx'); if(!box) return; const D=fxData(); if(!D) return;
      const key=nxNorm(p.NUMBER), cs=D.c.filter(c=>nxNorm(c.affaire)===key||nxNorm(c.affaire).startsWith(key)), ids=new Set(cs.map(c=>c.id)), fs=D.f.filter(f=>ids.has(f.contrat_id)).sort((a,b)=>cmp(b.date,a.date));
      box.innerHTML=(cs.length||fs.length)?'<table class="nx-tbl"><tr><th>Document</th><th>Client</th><th>Date</th><th class="r">Montant TTC</th><th>État</th></tr>'
        +cs.map(c=>'<tr class="nx-row" data-go="fx-calchono" data-arg="c:'+nxE(c.id)+'" style="display:table-row"><td><b>Contrat '+nxE(c.affaire||'')+'</b></td><td>'+nxE(c.nom||'')+'</td><td>'+nxE(c.date?dfrT(c.date):'')+'</td><td class="r">'+(c.httc?nxCHF(c.httc):'')+'</td><td>'+(c.annule?'<span class="nx-tag s5">Annulé</span>':c.signe?'<span class="nx-tag s2">Signé</span>':c.envoye?'<span class="nx-tag s3">Envoyé</span>':'<span class="nx-tag">Brouillon</span>')+'</td></tr>').join('')
        +fs.map(f=>'<tr class="nx-row" data-go="fx-saisie" data-arg="f:'+nxE(f.id)+'" style="display:table-row"><td>'+nxE(f.num||'')+' <span style="color:var(--s-gris)">'+nxE(f.type||'')+'</span></td><td>'+nxE(fxClient(D,f))+'</td><td>'+nxE(f.date?dfrT(f.date):'')+'</td><td class="r">'+nxCHF((+f._ttc||0)+(+f._fttc||0))+'</td><td>'+(fxUnpaid(f)?'<span class="nx-tag s3">'+nxE(f.statut||'Ouverte')+'</span>':'<span class="nx-tag s2">Payée</span>')+'</td></tr>').join('')+'</table>'
        :'<div class="nx-empty">Aucun contrat ni facture de l’app Facturation pour le projet '+nxE(p.NUMBER)+'.</div>'; }).catch(()=>{}); },
  refresh(ts){ if(hit(ts,'project','projectmember','projectphase','timelog','projectcost','projectcontract','projectnote','projecttask')) go('nx-projet',VIEW.arg); }
};

/* ═══ Fiche contact (entité) ═══ */
function nxPhone(c,i){ const n=c['PHONENUMBER'+i]; return n?[c['PHONEAREA'+i],n].filter(Boolean).join(' '):''; }
VIEWS['nx-contact']={
  render(m,arg){ const o=DS.get('contactowner',arg); if(!o){ nxPage(m,'<div class="nx-empty">Contact introuvable.</div>'); return; }
    const name=ownerName(o); VIEW.nxTitle=name; nxRecent('c',o.ID);
    const cs=DS.by('contact','CONTACTOWNER_ID',o.ID), ids=new Set(cs.map(c=>String(c.ID)));
    const mem=DS.all('projectmember').filter(x=>ids.has(String(x.CONTACT_ID))), prj={};
    mem.forEach(x=>{ const p=DS.get('project',x.PROJECT_ID); if(!p) return; const e=prj[p.ID]||(prj[p.ID]={p,r:new Set()}); e.r.add(teamRole(x.TEAMROLECODE)); });
    const plist=Object.values(prj).sort((a,b)=>cmp(b.p.PROJECTSTARTDATE,a.p.PROJECTSTARTDATE));
    const props=[...new Set(cs.flatMap(c=>DS.by('contact_property','CONTACT_ID',c.ID).map(x=>nm(DS.get('property',x.PROPERTIES_ID)))).filter(Boolean))];
    const notes=cs.flatMap(c=>DS.by('contactnote','CONTACT_ID',c.ID)).sort((a,b)=>cmp(b.CHANGEDDATE,a.CHANGEDDATE));
    const st=DS.all('staff').find(s=>ids.has(String(s.PERSON_ID))), pin=nxPinned('c',o.ID);
    const adr=cs.map(c=>{ const tel=nxPhone(c,1), mob=nxPhone(c,2), lines=[c.NAME1,c.NAME2,c.NAME3].filter(Boolean).filter(x=>x!==name);
      return '<div class="nx-addr"><div class="h"><b>'+nxE(ADR_T[c.ADDRESSTYPECODE]||'Adresse')+'</b>'+(c.BKP?'<span class="nx-tag num">CFC '+nxE(c.BKP)+'</span>':'')+(c.COMPANYROLE||c.PROFESSION?'<span class="nx-tag">'+nxE(c.COMPANYROLE||c.PROFESSION)+'</span>':'')+'</div><dl class="nx-dl">'
        +((lines.length||c.STREET||c.LOCATION)?'<dt>Adresse</dt><dd>'+[...lines,c.STREET,c.POBOX,[c.POSTALCODE,c.LOCATION].filter(Boolean).join(' ')].filter(Boolean).map(nxE).join('<br>')+'</dd>':'')
        +(tel?'<dt>Téléphone</dt><dd><a href="tel:'+nxE((c.PHONECOUNTRY1||'')+tel.replace(/^0/,'').replace(/\s/g,''))+'">'+nxE(tel)+'</a></dd>':'')
        +(mob?'<dt>Mobile</dt><dd><a href="tel:'+nxE((c.PHONECOUNTRY2||'')+mob.replace(/^0/,'').replace(/\s/g,''))+'">'+nxE(mob)+'</a></dd>':'')
        +(c.EMAIL1?'<dt>Courriel</dt><dd><a href="mailto:'+nxE(c.EMAIL1)+'">'+nxE(c.EMAIL1)+'</a></dd>':'')
        +(c.INTERNET?'<dt>Site</dt><dd><a href="'+nxE(/^https?:/i.test(c.INTERNET)?c.INTERNET:'https://'+c.INTERNET)+'" target="_blank" rel="noopener">'+nxE(c.INTERNET)+'</a></dd>':'')
        +(c.REMARK?'<dt>Remarque</dt><dd>'+nxE(c.REMARK)+'</dd>':'')+'</dl></div>'; }).join('');
    const html='<div class="nx-hero"><div class="ic">'+(o.TYPECODE===1?nxE(nxIni(name)):nxSvg('building'))+'</div><div class="tx"><h2>'+nxE(name)+'</h2><div class="meta"><span class="nx-tag">'+nxE(OWNER_T[o.TYPECODE]||'')+'</span>'
      +(o.UID?'<span>IDE '+nxE(o.UID)+'</span>':'')+(o.CREATED?'<span>'+nxSvg('cal')+'Créé le '+dfr(o.CREATED)+'</span>':'')+(st?'<span class="nx-tag num" data-ref="s:'+nxE(st.ID)+'" style="cursor:pointer">Collaborateur</span>':'')+'</div></div>'
      +'<div class="nx-acts"><button class="nx-btn'+(pin?' on':'')+'" data-fn="pin">'+nxSvg('pin')+'Favori</button><button class="nx-btn" data-fn="adr">'+nxSvg('plus')+'Adresse</button><button class="nx-btn" data-go="adr-entites">'+nxSvg('contacts')+'Annuaire</button><button class="nx-btn pri" data-fn="edit">'+nxSvg('edit')+'Modifier</button></div></div>'
      +'<div class="nx-grid">'+nxCard('c5','Coordonnées','<div class="b flush">'+(adr||'<div class="nx-empty">Aucune adresse.</div>')+'</div>','<span class="n">'+cs.length+'</span>')
      +nxCard('c7','Projets',plist.length?'<div class="b flush">'+plist.map(x=>'<div class="nx-row" data-ref="p:'+nxE(x.p.ID)+'"><span class="nx-tag num">'+nxE(x.p.NUMBER)+'</span><div class="t"><b>'+nxE(x.p.TITLE)+'</b><span>'+nxE([...x.r].join(', '))+'</span></div>'+nxStateTag(x.p)+'</div>').join('')+'</div>':'<div class="nx-empty">Intervenant d’aucun projet.</div>','<span class="n">'+plist.length+'</span>')
      +(props.length?nxCard('c5','Catégories','<div class="b" style="display:flex;flex-wrap:wrap;gap:6px">'+props.map(x=>'<span class="nx-tag">'+nxE(x)+'</span>').join('')+'</div>'):'')
      +((notes.length||o.REMARK)?nxCard('c7','Notes','<div class="b flush">'+(o.REMARK?'<div class="nx-row" style="cursor:default">'+nxSvg('info')+'<div class="t"><b>Remarque</b><span style="white-space:normal">'+nxE(o.REMARK)+'</span></div></div>':'')
        +notes.map(n=>'<div class="nx-row" style="cursor:default">'+nxSvg('doc')+'<div class="t"><b>'+nxE(n.SUBJECT||'Note')+'</b><span>'+nxE([n.OWNER,dfrT(n.CHANGEDDATE),n.CONTENT].filter(Boolean).join(' · '))+'</span></div></div>').join('')+'</div>'):'')
      +'</div>';
    const pg=nxPage(m,html);
    Object.assign(pg._fn,{edit:()=>editOwner(o,o.TYPECODE),adr:()=>editContact(null,o),pin:b=>{ const on=nxTogglePin('c',o.ID); b.classList.toggle('on',on); }}); },
  refresh(ts){ if(hit(ts,'contactowner','contact','projectmember','contact_property','contactnote')) go('nx-contact',VIEW.arg); }
};

/* ═══ Fiche membre ═══ */
VIEWS['nx-collab']={
  render(m,arg){ const s=DS.get('staff',arg); if(!s){ nxPage(m,'<div class="nx-empty">Collaborateur introuvable.</div>'); return; }
    const name=staffName(s); VIEW.nxTitle=name; nxRecent('s',s.ID);
    const now=new Date(), y=now.getFullYear(), mo=now.getMonth(), logs=DS.by('timelog','STAFF_ID',s.ID);
    const months=MOIS.map((l,i)=>({l:MOISL[i]+' '+y,s:l.replace('.',''),a:0,b:0,t:nxTarget(s.ID,y,i)})), prj={};
    let yr=0, yrC=0; logs.forEach(r=>{ if(+r.TIMEYEAR!==y) return; const v=+r.TIMEPERIOD||0; yr+=v; if(+r.ISCHARGEABLE){ yrC+=v; months[+r.TIMEMONTH].a+=v; } else months[+r.TIMEMONTH].b+=v; prj[r.PROJECT_ID]=(prj[r.PROJECT_ID]||0)+v; });
    const mth=months[mo].a+months[mo].b, tM=months[mo].t, tY=months.slice(0,mo+1).reduce((a,x)=>a+x.t,0);
    const pl=Object.entries(prj).map(([id,v])=>({p:DS.get('project',id),v})).filter(x=>x.p).sort((a,b)=>b.v-a.v).slice(0,10);
    /* droits (09.12.2026) : la fiche d'un autre membre ne montre que son identité et ses coordonnées professionnelles, sauf « équipe : taux » ou
       administrateur ; taux interne : administrateur seulement (sgSalairesVisibles, 10.12.2026) ; solde de vacances : en plus, sa propre fiche */
    const soi=!!(ME.staff&&String(ME.staff.ID)===String(s.ID)), rh=sgAdmin()||sgDroit('equipe','taux'), detail=rh||soi;
    const c=DS.get('contact',s.PERSON_ID), o=c&&DS.get('contactowner',c.CONTACTOWNER_ID), rate=sgSalairesVisibles()?nxRate(s.ID,now):null, pin=nxPinned('s',s.ID);
    const html='<div class="nx-hero"><div class="ic">'+nxE(nxIni(name))+'</div><div class="tx"><h2>'+nxE(name)+'</h2><div class="meta">'+(s.INITIALS?'<span class="nx-tag num">'+nxE(s.INITIALS)+'</span>':'')
      +'<span class="nx-tag '+(+s.ISACTIVE?'s2':'s5')+'">'+(+s.ISACTIVE?'Actif':'Ancien collaborateur')+'</span>'+(s.JOININGDATE?'<span>'+nxSvg('cal')+'Depuis le '+dfr(s.JOININGDATE)+(s.QUITTINGDATE?' · jusqu’au '+dfr(s.QUITTINGDATE):'')+'</span>':'')
      +(c&&c.EMAIL1?'<span>'+nxSvg('mail')+'<a href="mailto:'+nxE(c.EMAIL1)+'" style="color:inherit">'+nxE(c.EMAIL1)+'</a></span>':'')+'</div></div>'
      +'<div class="nx-acts"><button class="nx-btn'+(pin?' on':'')+'" data-fn="pin">'+nxSvg('pin')+'Favori</button>'+(o?'<button class="nx-btn" data-ref="c:'+nxE(o.ID)+'">'+nxSvg('contacts')+'Coordonnées</button>':'')
      +(soi||sgAdmin()?'<button class="nx-btn" data-go="h-rapport">'+nxSvg('analyse')+'Rapports</button><button class="nx-btn pri" data-go="h-saisie">'+nxSvg('timer')+'Feuille d’heures</button>':'')+'</div></div>'
      +(!detail?'<div class="nx-empty">Fiche d’un collaborateur : ses heures, ses vacances et ses projets ne sont visibles que par lui-même et par l’administrateur.</div>':'<div class="nx-kpis">'+nxKpi('clock','Temps ce mois',nxH(mth)+'<small>/ '+nxH(tM)+' h</small>',MOISL[mo],tM?mth/tM*100:0,null,1)+nxKpi('cal','Temps '+y,nxH(yr)+'<small>/ '+nxH(tY)+' h</small>','objectif à fin '+MOISL[mo].toLowerCase(),tY?yr/tY*100:0)
      +nxKpi('trend','Part facturable '+y,(yr?Math.round(yrC/yr*100):0)+'<small>%</small>',nxH(yrC)+' h facturables',yr?yrC/yr*100:0)
      +(s.HOLIDAYBALANCE!=null?nxKpi('cal','Solde de vacances',nxH(s.HOLIDAYBALANCE)+'<small>h</small>',s.HOLIDAYBALANCECHANGEDDATE?'au '+dfr(s.HOLIDAYBALANCECHANGEDDATE):''):'')
      +(rate?nxKpi('coins','Taux horaire',num(rate,0)+'<small>CHF/h</small>','taux interne en vigueur'):'')+'</div>'
      +'<div class="nx-grid">'+nxCard('c8','Temps par mois '+y,'<div class="b">'+nxBars(months,{la:'facturable',lb:'non facturable'})+nxLegend(1)+'</div>')
      +nxCard('c4','Projets '+y,pl.length?'<div class="b flush">'+pl.map(x=>'<div class="nx-row" data-ref="p:'+nxE(x.p.ID)+'"><span class="nx-tag num">'+nxE(x.p.NUMBER)+'</span><div class="t"><b>'+nxE(x.p.TITLE)+'</b></div><span class="m">'+nxH(x.v)+' h</span></div>').join('')+'</div>':'<div class="nx-empty">Aucune saisie cette année.</div>')
      +'</div>')+'';
    const pg=nxPage(m,html); pg._fn.pin=b=>{ const on=nxTogglePin('s',s.ID); b.classList.toggle('on',on); }; },
  refresh(ts){ if(hit(ts,'staff','timelog','stafftargettime')) go('nx-collab',VIEW.arg); }
};

/* ═══ Données & sauvegarde ═══ */
VIEWS['nx-data']={
  render(m){ const li=DS.linfo||{}, n=t=>DS.all(t).length, cmds=nxMenuCmds();
    const html='<div class="sg-split">'+sgTete('Configuration','Données &amp; sauvegarde','Toutes les données sont dans ce navigateur (sans serveur). Exportez-les régulièrement : base de gestion ci-contre, facturation dans « Sauvegarde Facturation ».')
      +'<div><div class="nx-kpis">'+nxKpi('folder','Projets',String(n('project')),null,null,null,1)+nxKpi('contacts','Contacts',String(n('contactowner')),n('contact')+' adresses')+nxKpi('clock','Saisies de temps',num(n('timelog'),0))+nxKpi('users','Collaborateurs',String(n('staff')))+'</div>'
      +'<div class="nx-grid">'+nxCard('c6','Base de gestion','<div class="b"><p style="margin:0 0 14px;font-weight:300">L’export télécharge toute la base (projets, contacts, temps, chantier, finances, bibliothèque) dans un fichier <b>.json.gz</b>. L’import <b>remplace</b> la base de ce navigateur.</p>'
        +'<div style="display:flex;gap:8px;flex-wrap:wrap"><button class="nx-btn pri" data-fn="exp">'+nxSvg('export')+'Exporter</button><button class="nx-btn" data-fn="imp">'+nxSvg('import')+'Importer</button></div></div>')
      +nxCard('c6','Facturation','<div class="b"><p style="margin:0 0 14px;font-weight:300">Contrats, factures et registres de l’app Facturation : export, import et sauvegarde automatique sur le disque.</p><button class="nx-btn" data-go="fx-backup">'+nxSvg('save')+'Sauvegarde Facturation</button></div>')
      +nxCard('c6','Origine de la base','<div class="b"><dl class="nx-dl"><dt>Source</dt><dd>'+nxE(li.source||'—')+'</dd><dt>Importée le</dt><dd>'+nxE(li.imported?dfrT(li.imported.slice(0,10))+' '+li.imported.slice(11,16):'—')+'</dd><dt>Version</dt><dd>'+nxE(String(DS.seq))+'</dd></dl></div>')
      +(cmds.length?nxCard('c6','Outils','<div class="b" style="display:flex;flex-wrap:wrap;gap:8px">'+cmds.flatMap((g,gi)=>g.items.map((x,i)=>'<button class="nx-btn" data-fn="c'+gi+'_'+i+'">'+nxE(x.t)+'</button>')).join('')+'</div>'):'')+'</div></div></div>';
    const pg=nxPage(m,html); pg._fn.exp=()=>lbExport(); pg._fn.imp=()=>lbImportDlg(false);
    cmds.forEach((g,gi)=>g.items.forEach((x,i)=>{ pg._fn['c'+gi+'_'+i]=x.fn; })); }
};

/* ═══ Palette de recherche (⌘K) ═══ */
const PAL={on:false,items:[],sel:0,all:[]};
function nxPalIndex(){ const it=[];
  /* 09.12.2026 : seulement les chapitres et commandes permis au profil (vue d'ensemble : nxCan ; commandes : droit de l'action) */
  const adm=typeof sgAdmin==='function'&&sgAdmin(), dr=(k,n)=>typeof sgDroit!=='function'||sgDroit(k,n), vu=v=>typeof sgVueOk!=='function'||sgVueOk(v);
  SG_DOM.forEach(d=>{ if(d.k!=='accueil'&&!(d.menu===0&&!d.items.length)&&nxCan('dom-'+d.k)) it.push({g:'Écrans',t:d.t,s:'Vue d’ensemble',ico:d.ico,run:()=>go('dom-'+d.k),q:d.t+' '+(d.d||'')});
    d.items.filter(x=>!x.hide&&nxCan(x.v)).forEach(x=>it.push({g:'Écrans',t:x.t,s:d.t,ico:x.ico||d.ico,run:()=>go(x.v),q:x.t+' '+d.t+' '+(NX_KW[x.v]||'')})); });
  [['Nouveau projet','plus',()=>editProject(),adm||dr('projets_modifier','tous')],['Nouveau contact — société','plus',()=>editOwner(null,0),dr('contacts','ecriture')],['Nouveau contact — personne','plus',()=>editOwner(null,1),dr('contacts','ecriture')],
   ['Nouveau contrat d’honoraires','contrat',()=>go('fx-calchono','new'),vu('fx-calchono')],['Nouvelle facture ou acompte','receipt',()=>go('fx-saisie','new'),vu('fx-saisie')],['Saisir mon temps','timer',()=>go('h-saisie'),vu('h-saisie')],
   ['Nouvelle dépense','coins',()=>go('frais'),vu('frais')],['Exporter la base de gestion','export',()=>lbExport(),sgAdminHorsEssai()&&vu('nx-data')],['Importer une base de gestion','import',()=>lbImportDlg(false),sgAdminHorsEssai()&&vu('nx-data')],['Réduire / déployer le menu','side',()=>nxMini(),true],['Raccourcis clavier','cmd',nxKeysHelp,true]]
    .forEach(([t,ico,run,ok])=>{ if(ok) it.push({g:'Commandes',t,ico,run,q:t}); });
  nxMenuCmds().forEach(m=>m.items.forEach(x=>it.push({g:'Commandes',t:x.t,s:m.t,ico:'cmd',run:x.fn,q:x.t+' '+m.t})));
  DS.all('project').filter(p=>typeof sgProjetPermis!=='function'||sgProjetPermis(p.ID)).forEach(p=>it.push({g:'Projets',t:p.TITLE||p.NUMBER,s:p.NUMBER,tag:projState(p),ico:'folder',run:()=>go('nx-projet',p.ID),q:(p.NUMBER||'')+' '+(p.TITLE||'')+' '+(p.LOCATION||''),w:+p.PROJECTSTATECODE===2?2:+p.PROJECTSTATECODE===5?0:1}));
  DS.all('staff').forEach(s=>it.push({g:'Équipe',t:staffName(s),s:s.INITIALS,ico:'users',run:()=>go('nx-collab',s.ID),q:staffName(s)+' '+(s.INITIALS||''),w:+s.ISACTIVE?2:0}));
  const loc={}; DS.all('contact').forEach(c=>{ if(!loc[c.CONTACTOWNER_ID]) loc[c.CONTACTOWNER_ID]=[c.LOCATION,c.EMAIL1].filter(Boolean).join(' '); });
  DS.all('contactowner').filter(o=>!+o.ISHIDDEN).forEach(o=>{ const n=ownerName(o); it.push({g:'Contacts',t:n,s:(loc[o.ID]||'').split(' ')[0],ico:o.TYPECODE===1?'person':'building',run:()=>go('nx-contact',o.ID),q:n+' '+(loc[o.ID]||''),w:1}); });
  const D=(vu('fx-calchono')||vu('fx-saisie')||vu('fx-contrats')||vu('fx-factures'))?fxData():null;   /* contrats et factures : profil qui y a droit, projets permis seulement */
  if(D&&!adm&&!dr('projets_voir','tous')&&typeof sgProjetDuContrat==='function'){ const ok=c=>{ const p=sgProjetDuContrat(c); return !!p&&sgProjetPermis(p.ID); }, cs=D.c.filter(ok), ids=new Set(cs.map(c=>c.id)); D.c=cs; D.f=D.f.filter(f=>ids.has(f.contrat_id)); }
  if(D){ if(!(vu('fx-calchono')||vu('fx-contrats'))) D.c=[]; if(!(vu('fx-saisie')||vu('fx-factures'))) D.f=[]; }   /* contrats et factures chacun selon son droit (09.12.2026) */
  if(D){ D.c.forEach(c=>it.push({g:'Facturation',t:'Contrat '+(c.affaire||'')+(c.nom?' — '+c.nom:''),s:c.projet||'',tag:c.annule?'annulé':c.signe?'signé':c.envoye?'envoyé':'',ico:'contrat',run:()=>go('fx-calchono','c:'+c.id),q:'contrat '+(c.affaire||'')+' '+(c.nom||'')+' '+(c.projet||''),w:c.annule?0:1}));
    D.f.forEach(f=>it.push({g:'Facturation',t:'Facture '+(f.num||''),s:fxClient(D,f),tag:f.statut||'',ico:'receipt',run:()=>go('fx-saisie','f:'+f.id),q:'facture '+(f.num||'')+' '+fxClient(D,f)+' '+(f.type||''),w:fxUnpaid(f)?2:0})); }
  it.forEach(x=>x.n=nxNorm(x.q)); return it; }
function nxPalSearch(q){ const qs=nxNorm(q).split(/\s+/).filter(Boolean);
  if(!qs.length){ const rec=nxLS.get('nx_recent3',[]).map(nxRef).filter(Boolean).map(r=>({g:'Récents',t:r.t,s:r.tag||r.sub,ico:r.ico,run:()=>nxOpenRef(r.k+':'+r.id)}));
    return [...rec,...PAL.all.filter(x=>x.g==='Commandes').slice(0,7),...PAL.all.filter(x=>x.g==='Écrans'&&x.s==='Vue d’ensemble')]; }
  const out=[]; for(const x of PAL.all){ if(!qs.every(w=>x.n.includes(w))) continue; const t=nxNorm(x.t+' '+(x.s||''));
    const sc=(t.startsWith(qs[0])?40:0)+(nxNorm(x.s||'').startsWith(qs[0])?30:0)+(x.n.split(/\s+/).some(w=>w.startsWith(qs[0]))?15:0)+(x.w||0)*5+({Écrans:12,Commandes:8,Projets:6,Facturation:5,Équipe:6,Contacts:0}[x.g]||0)-t.length/40;
    out.push([sc,x]); }
  out.sort((a,b)=>b[0]-a[0]); const per={}, res=[];
  out.forEach(([,x])=>{ per[x.g]=(per[x.g]||0)+1; if(per[x.g]<=(x.g==='Écrans'||x.g==='Commandes'||x.g==='Équipe'?6:8)) res.push(x); });
  const ord=['Récents','Écrans','Projets','Facturation','Contacts','Équipe','Commandes']; return res.sort((a,b)=>ord.indexOf(a.g)-ord.indexOf(b.g)); }
function nxPalDraw(){ const box=document.getElementById('nx-pres'); let g='', s='';
  PAL.items.forEach((x,i)=>{ if(x.g!==g){ g=x.g; s+='<div class="nx-pg">'+nxE(g)+'</div>'; }
    s+='<div class="nx-po'+(i===PAL.sel?' on':'')+'" data-i="'+i+'"><span class="ic">'+nxSvg(x.ico)+'</span><span class="t">'+nxE(x.t)+(x.s?'<span>'+nxE(x.s)+'</span>':'')+'</span>'+(x.tag?'<span class="k">'+nxE(x.tag)+'</span>':'')+'</div>'; });
  box.innerHTML=s||'<div class="nx-empty" style="padding:22px 18px">Aucun résultat.</div>'; const on=box.querySelector('.nx-po.on'); if(on) on.scrollIntoView({block:'nearest'}); }
function nxPal(){ const P=document.getElementById('nx-pal'); if(!NX.booted) return; closeMenus();
  PAL.all=nxPalIndex(); P.classList.add('on'); PAL.on=true; const i=document.getElementById('nx-pq'); i.value=''; PAL.items=nxPalSearch(''); PAL.sel=0; nxPalDraw(); setTimeout(()=>i.focus(),0);
  if(!FX.ready) fxEnsure().then(()=>{ if(PAL.on){ PAL.all=nxPalIndex(); PAL.items=nxPalSearch(i.value); nxPalDraw(); } }).catch(()=>{}); }
function nxPalClose(){ document.getElementById('nx-pal').classList.remove('on'); PAL.on=false; }
function nxPalRun(i){ const x=PAL.items[i]; if(!x) return; nxPalClose(); try{ x.run(); }catch(e){ console.error(e); toast('✗ '+(e.message||e),true); } }

/* ═══ Démarrage de la coquille ═══ */
(function(){
  document.getElementById('sg-logo').innerHTML=SG_LOGO+'<svg class="sig" viewBox="0 0 64 64">'+SG_SIGLE_PATH+'<rect x="48" y="49" width="7" height="7" fill="#fff266"/></svg>'; document.getElementById('sg-logo').onclick=()=>go('nx-home');
  const bl=document.getElementById('boot-logo'); if(bl) bl.innerHTML=SG_LOGO;
  document.getElementById('nx-qbtn').insertAdjacentHTML('afterbegin',nxSvg('search')); document.getElementById('nx-qbtn').onclick=()=>nxPal();
  document.getElementById('nx-nav').addEventListener('click',sgSideClick);
  const mb=document.getElementById('nx-minibtn'); mb.innerHTML=nxSvg('side'); mb.onclick=()=>nxMini();
  if(nxLS.get('nx_mini3',false)) document.getElementById('app').classList.add('nx-mini');
  const mq=matchMedia('(max-width: 1000px)'); const auto=()=>{ if(mq.matches) document.getElementById('app').classList.add('nx-mini'); else if(!nxLS.get('nx_mini3',false)) document.getElementById('app').classList.remove('nx-mini'); };
  mq.addEventListener('change',auto); auto();
  document.getElementById('nx-back').innerHTML=nxSvg('back'); document.getElementById('nx-fwd').innerHTML=nxSvg('fwd');
  document.getElementById('nx-back').onclick=()=>nxHist(-1); document.getElementById('nx-fwd').onclick=()=>nxHist(1);
  const nb=document.getElementById('nx-new'); nb.innerHTML=nxSvg('plus')+'Créer'; nb.onclick=()=>nxNewMenu(nb);
  const mo=document.getElementById('nx-more'); mo.innerHTML=nxSvg('more'); mo.onclick=()=>nxMoreMenu(mo);
  const ico=document.createElement('link'); ico.rel='icon'; ico.href='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#003346"/>'+SG_SIGLE_PATH+'<rect x="48" y="49" width="7" height="7" fill="#fff266"/></svg>'); document.head.append(ico);
  const pq=document.getElementById('nx-pq'), P=document.getElementById('nx-pal');
  pq.addEventListener('input',()=>{ PAL.items=nxPalSearch(pq.value); PAL.sel=0; nxPalDraw(); });
  pq.addEventListener('keydown',e=>{ if(e.key==='ArrowDown'||e.key==='ArrowUp'){ e.preventDefault(); const n=PAL.items.length; if(n){ PAL.sel=(PAL.sel+(e.key==='ArrowDown'?1:-1)+n)%n; nxPalDraw(); } }
    else if(e.key==='Enter'){ e.preventDefault(); nxPalRun(PAL.sel); } else if(e.key==='Escape'){ e.preventDefault(); nxPalClose(); } });
  P.addEventListener('mousedown',e=>{ if(e.target===P) nxPalClose(); });
  document.getElementById('nx-pres').addEventListener('click',e=>{ const o=e.target.closest('.nx-po'); if(o) nxPalRun(+o.dataset.i); });
  document.getElementById('nx-pres').addEventListener('mousemove',e=>{ const o=e.target.closest('.nx-po'); if(o&&+o.dataset.i!==PAL.sel){ PAL.sel=+o.dataset.i; document.querySelectorAll('#nx-pres .nx-po').forEach((x,i)=>x.classList.toggle('on',i===PAL.sel)); } });
  document.addEventListener('keydown',e=>{ const mod=e.metaKey||e.ctrlKey, inField=e.target.closest&&e.target.closest('input,textarea,select,[contenteditable]');
    if(mod&&!e.altKey&&(e.key==='k'||e.key==='K')){ e.preventDefault(); e.stopPropagation(); PAL.on?nxPalClose():nxPal(); return; }
    if(PAL.on) return;
    if(mod&&e.key==='\\'){ e.preventDefault(); nxMini(); return; }
    if(e.altKey&&!mod&&(e.key==='ArrowLeft'||e.key==='ArrowRight')&&!inField&&!document.querySelector('.ov')){ e.preventDefault(); nxHist(e.key==='ArrowLeft'?-1:1); return; }
    if(e.key==='/'&&!mod&&!inField&&!document.querySelector('.ov')){ const se=document.getElementById('search'); e.preventDefault(); if(se&&!se.disabled) se.focus(); else nxPal(); } },true);
  new MutationObserver(nxSubSync).observe(document.getElementById('tools'),{childList:true,subtree:true});
  document.getElementById('main').addEventListener('click',e=>{ if(e.target.closest('table.g')) setTimeout(sgCtxSync,0); });
  document.getElementById('main').addEventListener('keyup',e=>{ if(/^Arrow/.test(e.key)) setTimeout(sgCtxSync,0); });
  document.getElementById('sg-ctx').addEventListener('click',e=>{ const b=e.target.closest('[data-ref]'); if(b) nxOpenRef(b.dataset.ref); });
  const ok0=NET.ok; NET.ok=function(){ try{ ok0.apply(this,arguments); }catch(_){} nxFoot(); };
  /* facturation préparée en arrière-plan après l'ouverture */
  window.addEventListener('load',()=>setTimeout(()=>{ if(!FX.p) fxEnsure().catch(()=>{}); },2500));
})();
