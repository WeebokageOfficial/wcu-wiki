'use strict';
const $ = s => document.querySelector(s);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const categoryLabels = {all:'Alle Artikel',character:'Charaktere',lore:'Lore & Ereignisse',location:'Orte',term:'Begriffe'};
const categories=new Proxy(categoryLabels,{get:(target,key)=>typeof target[key]==='string'?I18n.t(target[key]):target[key]});
const icons = {all:'◫',character:'♙',lore:'⌘',location:'◎',term:'≡'};
const themes = {rohan:['Rohan','#8bd1fb','#c6a36a'],miku:['Miku','#39c5bb','#f29cbb'],teto:['Teto','#e74761','#ed9fb5'],grace:['Grace','#9edcf1','#eda9cc']};
let pages = [], db = null, user = null, isAdmin = false, currentTheme = 'rohan';
let archiveState = 'loading', archiveError = '';
let managerFilters = {story:'all',category:'all'}, pendingImage = null, pendingPreview = null, activeUploads = new Set(), authRevision = 0;
let filters = {category:'all',story:'all'}, currentPage = null, toastTimer;
let assistantSprites={miku:'',teto:''};
function assistantCharacter(){return ['miku','teto'].includes(currentTheme)?currentTheme:(Math.random()<.5?'miku':'teto')}
const companionLines={miku:['Hey! Welche Geschichte bringen wir heute zum Klingen? ♪','Eine neue Idee? Ich bin ganz Ohr!','Bereit für die nächste Strophe deiner Welt?'],teto:['Du bringst die Lore, ich bringe den Schwung. Deal?','Ein neuer Plot-Twist? Hah, jetzt wird’s interessant!','Na los, her mit deinen Ideen! Dieses Kapitel wartet auf uns.']};
const companionGreetingCache=new Map();
let companionGreetingObserver=null;
function companionGreetingKey(character){return I18n.language+':'+character}
function companionLine(character){const state=companionGreetingCache.get(companionGreetingKey(character));const lines=state?.lines||companionLines[character],line=lines[Math.floor(Math.random()*lines.length)];return state?.lines?line:I18n.t(line)}
function assistantButton(attributes,character=assistantCharacter()){
 const name=character==='miku'?'Miku':'Teto',sprite=safeImageRaw(assistantSprites[character]);
 return I18n.html`<div class="companion-control" data-character="${character}"><button class="primary-button companion-button" ${attributes} data-companion="${character}"><span>Edit with ${name}</span><span aria-hidden="true">✧</span></button><div class="companion-idle"><div class="companion-idle-bubble" data-greeting="${character}" aria-label="${name} sagt">${esc(companionLine(character))}</div><div class="companion-idle-sprite" aria-hidden="true">${sprite?`<img src="${esc(sprite)}" alt="">`:`<span>${name[0]}</span>`}</div></div></div>`;
}
function refreshCompanionButtons(randomize=false){
 document.querySelectorAll('[data-companion]').forEach(button=>{
  const character=['miku','teto'].includes(currentTheme)?currentTheme:(randomize?assistantCharacter():button.dataset.companion),holder=document.createElement('div');holder.innerHTML=assistantButton('',character);
  let control=button.closest('.companion-control');
  if(!control){control=holder.firstElementChild;button.replaceWith(control);control.firstElementChild.replaceWith(button)}
  else if(control.dataset.character!==character||control.querySelector('.companion-idle-sprite img')?.getAttribute('src')!==(safeImageRaw(assistantSprites[character])||undefined))control.querySelector('.companion-idle').replaceWith(holder.querySelector('.companion-idle'));
  control.dataset.character=character;button.dataset.companion=character;
  button.innerHTML=I18n.html`<span>Edit with ${character==='miku'?'Miku':'Teto'}</span><span aria-hidden="true">✧</span>`;
 });
 observeCompanionGreetings();
}
function observeCompanionGreetings(){
 if(!isAdmin||!db)return;
 companionGreetingObserver??=new IntersectionObserver(entries=>{for(const entry of entries)if(entry.isIntersecting){companionGreetingObserver.unobserve(entry.target);requestCompanionGreeting(entry.target.dataset.greeting)}},{threshold:.1});
 companionGreetingObserver.disconnect();
 document.querySelectorAll('[data-greeting]').forEach(bubble=>companionGreetingObserver.observe(bubble));
}
async function requestCompanionGreeting(character){
 if(!isAdmin||!db)return;
 const key=companionGreetingKey(character),language=I18n.language;if(companionGreetingCache.has(key))return;
 const state={lines:null};companionGreetingCache.set(key,state);
 try{
  const {data:auth,error:authError}=await db.auth.getSession();if(authError||!auth.session?.access_token||!isAdmin)return;
  const {data,error}=await db.functions.invoke('wiki-assistant',{headers:{Authorization:'Bearer '+auth.session.access_token},body:{mode:'greeting',character,language}});
  if(error||!Array.isArray(data?.greetings)||data.greetings.length!==3||data.greetings.some(line=>typeof line!=='string'||!line.trim()||line.length>180)||!isAdmin||companionGreetingCache.get(key)!==state)return;
  state.lines=data.greetings;if(I18n.language!==language)return;
  document.querySelectorAll(`[data-greeting="${character}"]`).forEach(bubble=>{bubble.textContent=companionLine(character);bubble.dataset.generated='true';if(!matchMedia('(prefers-reduced-motion: reduce)').matches)bubble.animate([{opacity:.3,transform:'translateY(6px) scale(.95)'},{opacity:1,transform:'none'}],{duration:350,easing:'ease-out'})});
 }catch{/* The random local greeting stays visible when Gemini is unavailable. */}
}
async function loadAssistantSprites(){const {data,error}=await db.from('wiki_assistant_settings').select('character,sprite_url');if(!error){assistantSprites={miku:'',teto:''};for(const row of data||[])if(row.character in assistantSprites)assistantSprites[row.character]=row.sprite_url;refreshCompanionButtons();if(location.hash==='#/admin')render()}}
function renderAdmin(){
 currentPage=null;document.title='Admin — WCU Wiki';$('#breadcrumb').innerHTML=I18n.t('Archiv <span>/</span> Admin');
 if(!isAdmin){$('#content').innerHTML=I18n.html`<div class="page-heading"><div class="eyebrow">WCU / ADMIN</div><h1>Dein Schreibzimmer.</h1><p>${user?I18n.t('Dieses Konto hat keinen Admin-Zugriff.'):I18n.t('Melde dich mit deinem freigeschalteten Google-Konto an.')}</p><button class="primary-button" data-admin-login>${user?I18n.t('Konto öffnen'):I18n.t('Admin Login ↗')}</button></div>`;return}
 $('#content').innerHTML=I18n.html`<header class="page-heading"><div class="section-head"><div class="eyebrow">WCU / SCHREIBZIMMER</div>${themePicker()}</div><h1>Geschichten wachsen hier.</h1><p>${pages.length} Artikel. Deine Welten. Ein Platz für jede neue Idee.</p></header><section class="admin-assistant-panel reveal"><div><span class="eyebrow">DEIN SCHREIBPARTNER / GEMINI</span><h2>Was gibt es Neues im WCU?</h2><p>Nenne einen Artikel und beschreibe deine Änderung, oder erzähl von einer neuen Figur. Dein Schreibpartner macht daraus einen Entwurf.</p>${assistantButton('data-ai-general')}<p class="muted small">Ein Artikel pro Entwurf. Du prüfst und veröffentlichst.</p></div><div class="admin-note">Notizen rein.<br><em>Geschichte raus.</em><span>↗</span></div></section><section class="admin-section"><div class="section-head"><div><div class="eyebrow">DAS ARCHIV PFLEGEN</div><h2>Artikel & Quellen</h2></div><button class="text-button" data-manager>Story → Kategorie → Artikel ↗</button></div><div class="manager-actions">${assistantButton('data-ai-new')}<button class="text-button" data-new>+ Manuell erstellen</button></div></section><section class="admin-section"><div class="eyebrow">DEINE SCHREIBPARTNER</div><h2>Gib ihnen ein Gesicht.</h2><p class="muted">Transparente PNGs, WebP oder animierte GIFs sehen besonders gut aus. Maximal 6 MB. Die Sprites werden für alle Admin-Sitzungen gespeichert.</p><div class="sprite-settings">${['miku','teto'].map(character=>I18n.html`<div class="sprite-card" data-character="${character}"><div class="sprite-preview">${safeImageRaw(assistantSprites[character])?`<img src="${esc(safeImageRaw(assistantSprites[character]))}" alt="${character} Sprite">`:`<span>${character==='miku'?'M':'T'}</span>`}</div><div><h3>${character==='miku'?'Miku':'Teto'}</h3><label class="text-button sprite-file-label">Sprite hochladen ↗<input class="sr-only" type="file" accept="image/png,image/webp,image/gif,image/jpeg,image/avif" data-sprite-upload="${character}"></label><p class="small muted" data-sprite-status role="status"></p></div></div>`).join('')}</div></section>`;
}
async function uploadAssistantSprite(input){
 if(!isAdmin||!db)return;const character=input.dataset.spriteUpload,file=input.files[0];if(!file)return;
 const status=input.closest('.sprite-card').querySelector('[data-sprite-status]');input.disabled=true;
 try{WikiStore.validateImage(file);status.textContent=I18n.t('Sprite wird hochgeladen …');const ext={'image/png':'png','image/webp':'webp','image/gif':'gif','image/jpeg':'jpg','image/avif':'avif'}[file.type];const path=character+'/sprite.'+ext;
 const {error}=await db.storage.from('wcu-assistant-sprites').upload(path,file,{upsert:true,contentType:file.type,cacheControl:'0'});if(error)throw error;
 const {data}=db.storage.from('wcu-assistant-sprites').getPublicUrl(path);const sprite_url=data.publicUrl+'?v='+crypto.randomUUID();
 const result=await db.from('wiki_assistant_settings').upsert({character,sprite_url},{onConflict:'character'});if(result.error)throw result.error;
 assistantSprites[character]=sprite_url;render();notify(I18n.t('Sprite gespeichert.'));
 }catch(error){status.textContent=I18n.t('Upload fehlgeschlagen: ')+error.message+I18n.t(' Falls noch nicht eingerichtet: assistant_settings.sql ausführen.')}finally{input.disabled=false;input.value=''}
}
function notify(message){$('#toast').textContent=message;$('#toast').classList.add('visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('visible'),5000)}
function routeLink(category='all',story='all'){return '#'+new URLSearchParams({category,story})}
function setTheme(theme,event){
 if(!themes[theme])theme='rohan';
 const apply=()=>{currentTheme=theme;document.documentElement.dataset.theme=theme;try{localStorage.setItem('wcu-theme',theme)}catch{}document.querySelectorAll('[data-theme-choice]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.themeChoice===theme)));refreshCompanionButtons(true);document.querySelector('meta[name="theme-color"]').content=getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()};
 if(theme===currentTheme){apply();return}
 document.documentElement.style.setProperty('--theme-x',(event?.clientX??innerWidth*.8)+'px');document.documentElement.style.setProperty('--theme-y',(event?.clientY??innerHeight*.5)+'px');
 if(document.startViewTransition&&!matchMedia('(prefers-reduced-motion: reduce)').matches)document.startViewTransition(apply);else{document.documentElement.classList.add('theme-fallback');apply();setTimeout(()=>document.documentElement.classList.remove('theme-fallback'),700)}
}
function themePicker(){return I18n.html`<div class="theme-picker" role="group" aria-label="Farbwelt wählen"><span>DEINE FARBWELT</span>${Object.entries(themes).map(([id,[name,color,secondary]])=>`<button class="theme-button" style="--swatch:${color};--swatch-secondary:${secondary}" data-theme-choice="${id}" aria-label="${name}-Theme" title="${name}" aria-pressed="${id===currentTheme}"><i aria-hidden="true"></i><span>${name}</span></button>`).join('')}</div>`}
function navigation(){
 $('#story-count').textContent=String(WCU_STORIES.length-1).padStart(2,'0');
 $('#navigation').innerHTML=Object.entries(categories).map(([id,label])=>`<a class="nav-item ${!currentPage&&location.hash!=='#/admin'&&filters.category===id?'active':''}" ${!currentPage&&location.hash!=='#/admin'&&filters.category===id?'aria-current="page"':''} href="${routeLink(id,filters.story)}"><span class="nav-icon" aria-hidden="true">${icons[id]}</span>${label}<span class="nav-count">${pages.filter(p=>id==='all'||p.category===id).length.toString().padStart(2,'0')}</span></a>`).join('');
 $('#stories').innerHTML=WCU_STORIES.slice(1).map(s=>`<a class="story-nav ${filters.story===s.id?'active':''}" href="${routeLink('all',s.id)}"><i class="story-dot" style="--story:${s.accent}"></i>${esc(I18n.t(s.title))}</a>`).join('');
 $('#admin-navigation').innerHTML=isAdmin?I18n.html`<a class="nav-item ${location.hash==='#/admin'?'active':''}" ${location.hash==='#/admin'?'aria-current="page"':''} href="#/admin">✎ &nbsp; Schreibzimmer / Admin</a>`:'';
 $('#login').innerHTML=user?`${isAdmin?'Admin':I18n.t('Konto')} <span>↗</span>`:I18n.t('Admin Login <span>↗</span>');
}
function card(p,i){return `<a class="article-card reveal" style="--i:${Math.min(i,8)}" href="#/wiki/${encodeURIComponent(p.slug)}"><div class="article-meta"><span>${esc(categories[p.category]||p.category)}</span><span>↗</span></div><h3>${esc(p.title)}</h3><p>${esc(p.subtitle)}</p><div class="article-card-bottom"><span>${esc(p.universeCode)}</span><span>→</span></div></a>`}
function storyCoverCode(story){return ({'curse-of-isekai':'2501','miku-reborn':'2157','belong-to-you':'2531','genocide-of-rohans':'666','spinoffs':'WCU','becoming-you':'SOUL','possessed-mind':'2514','the-usurper':'4020'})[story.id]||'WCU'}
function renderHome(){
 const story=WCU_STORIES.find(s=>s.id===filters.story)||WCU_STORIES[0];
 const filtered=pages.filter(p=>(filters.category==='all'||p.category===filters.category)&&(filters.story==='all'||p.stories.includes(filters.story)));
 $('#breadcrumb').innerHTML=I18n.html`Archiv <span>/</span> ${filters.story==='all'?I18n.t('Übersicht'):esc(story.title)}`;
 $('#content').innerHTML=I18n.html`<section class="hero reveal"><div class="hero-content"><div class="eyebrow"><i class="status-dot"></i> DAS OFFIZIELLE WCU-ARCHIV <span>— EST. 2501</span></div><h1>Viele Welten.<br><em>Ein Universum.</em></h1><p>Helden, die Grenzen überschreiten. Geschichten, die zusammenfinden. Entdecke das Weebokage Connected Universe.</p><a class="primary-button" href="#articles">Das Archiv entdecken <span>↗</span></a></div><div class="hero-art" aria-hidden="true"><div class="orb"></div><div class="orbit"></div><div class="orbit two"></div><span class="art-code">REALITY / 2501</span></div><div class="hero-bottom">WCU — EVERYTHING IS CONNECTED</div></section>
 <div class="toolbar"><div class="stats"><span><strong>${pages.length.toString().padStart(2,'0')}</strong> Artikel</span><span><strong>${String(WCU_STORIES.length-1).padStart(2,'0')}</strong> Geschichten</span><span><strong>∞</strong> Verbindungen</span></div>${themePicker()}</div>
 <section aria-labelledby="story-heading"><div class="section-head"><div><div class="eyebrow">01 / DIE GESCHICHTEN</div><h2 id="story-heading">Wähle deine Realität.</h2></div><a class="text-button" href="${routeLink()}">Alle Welten ↗</a></div><div class="story-grid">${WCU_STORIES.slice(1).map((s,i)=>`<a class="story-card reveal ${filters.story===s.id?'active':''}" style="--story:${s.accent};--i:${i}" href="${routeLink('all',s.id)}"><div class="book-art"><span class="book-tag">WCU / ${String(i+1).padStart(2,'0')}</span><span class="book-number">${esc(storyCoverCode(s))}</span></div><div class="story-info"><span class="small">${esc(I18n.t(s.status))}</span><h3>${esc(I18n.t(s.title))}</h3><span class="arrow">↗</span></div></a>`).join('')}</div></section>
 <section id="articles" aria-labelledby="articles-heading"><div class="section-head"><div><div class="eyebrow">02 / DAS WISSEN DIESER WELTEN</div><h2 id="articles-heading">${filters.story==='all'?I18n.t('Im Archiv.'):esc(story.title)}</h2></div>${isAdmin?I18n.t('<button class="text-button" data-new>+ Artikel erstellen</button>'):''}</div><div class="article-top"><nav class="category-tabs" aria-label="Artikel filtern">${Object.entries(categories).map(([id,label])=>`<a class="${filters.category===id?'active':''}" href="${routeLink(id,filters.story)}">${label}</a>`).join('')}</nav><span class="muted small">${filtered.length} EINTRÄGE</span></div><div class="article-grid">${filtered.length?filtered.map(card).join(''):`<p class="empty">${archiveState==='loading'?I18n.t('Artikel werden geladen …'):archiveState==='error'?I18n.t('Das Archiv konnte nicht geladen werden.'): I18n.t('In dieser Kategorie gibt es noch keine Artikel.')}</p>`}</div></section>`;
}
function autoLinkWikiText(value,current){
 value=String(value??'');
 const dictionary=[];
 const context=pages.find(page=>page.slug===current);
 const alternateBranch=context?.stories.includes('possessed-mind')&&!context?.stories.includes('curse-of-isekai');
 const targets=alternateBranch?{'Rohan':'rohan-2514','Rohan Nakamura':'rohan-2514','Ayato':'ayato-2514','Kurayami Ayato':'ayato-2514'}:{};
 pages.forEach(p=>[p.title,...(p.aliases||[])].filter(Boolean).forEach(term=>{
  const slug=targets[term]&&pages.some(page=>page.slug===targets[term])?targets[term]:p.slug;
  if(slug!==current)dictionary.push({term,slug});
 }));
 dictionary.sort((a,b)=>b.term.length-a.term.length);
 if(!dictionary.length)return esc(value);
 const byTerm=new Map(dictionary.map(d=>[d.term,d.slug]));
 const pattern=dictionary.map(d=>d.term.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|');
 let out='',last=0;
 for(const match of String(value).matchAll(new RegExp(pattern,'gu'))){const start=match.index,end=start+match[0].length;if((start&&/[\p{L}\p{N}_]/u.test(value[start-1]))||(end<value.length&&/[\p{L}\p{N}_]/u.test(value[end])))continue;out+=esc(value.slice(last,start))+`<a class="wiki-link" href="#/wiki/${encodeURIComponent(byTerm.get(match[0]))}">${esc(match[0])}</a>`;last=end}
 return out+esc(value.slice(last));
}
function safeImage(url){try{const u=new URL(url);return u.protocol==='https:'&&!u.hostname.endsWith('placehold.co')?esc(u.href):''}catch{return ''}}
function renderArticle(p){
 $('#breadcrumb').innerHTML=I18n.html`<a href="#">Archiv</a> <span>/</span> ${esc(p.title)}`;
 const image=safeImage(p.image), initials=p.title.split(/\s+/).slice(0,2).map(x=>x[0]).join('');
 $('#content').innerHTML=I18n.html`<div class="section-head"><a class="text-button" href="${routeLink(filters.category,filters.story)}">← Zurück zum Archiv</a>${themePicker()}</div><article class="reveal"><header class="page-heading"><div class="section-head"><div class="eyebrow">${esc(categories[p.category])} <span>/ ${esc(p.universeCode)}</span></div>${isAdmin?I18n.html`<div class="article-admin-actions">${assistantButton('data-ai-edit')}<button class="text-button" data-edit>Felder bearbeiten ↗</button></div>`:''}</div><h1>${esc(p.title)}</h1><p>${esc(p.subtitle)}</p><div class="article-stories">${p.stories.map(id=>WCU_STORIES.find(s=>s.id===id)).filter(Boolean).map(s=>`<a class="tag" href="${routeLink('all',s.id)}">${esc(I18n.t(s.title))}</a>`).join('')}</div></header><div class="article-layout"><div class="article-body"><p class="lead">${autoLinkWikiText(p.summary,p.slug)}</p><nav class="toc" aria-label="Inhaltsverzeichnis"><strong>IN DIESEM ARTIKEL</strong>${p.sections.map((s,i)=>`<a href="#/wiki/${encodeURIComponent(p.slug)}?section=${i}">${String(i+1).padStart(2,'0')} — ${esc(s.heading)}</a>`).join('')}</nav>${p.sections.map((s,i)=>`<section id="section-${i}"><h2>${esc(s.heading)}</h2><p>${autoLinkWikiText(s.content,p.slug)}</p></section>`).join('')}</div><aside class="infobox"><div class="infobox-title">${esc(p.title)}</div><div class="portrait ${p.infobox?.['Image type']==='Book cover'?'book-cover':''}"><div class="orb"></div><span>${esc(initials)}</span>${image?`<img src="${image}" alt="${esc(p.title)}" loading="lazy">`:''}</div>${isAdmin?uploadMarkup('entry-upload'):''}${Object.entries(p.infobox||{}).map(([k,v])=>`<div class="info-row"><strong>${esc(k)}</strong>${autoLinkWikiText(v,p.slug)}</div>`).join('')}</aside></div></article>`;
 document.querySelectorAll('.portrait img').forEach(img=>img.addEventListener('error',()=>img.remove()));
}
function render(){
 renderArchiveStatus();
 const hash=location.hash.slice(1);
 if(hash==='/admin'){renderAdmin()}
 else if(hash.startsWith('/wiki/')){const [slug,query]=hash.slice(6).split('?');currentPage=pages.find(p=>p.slug===decodeSlug(slug));if(currentPage){renderArticle(currentPage);document.title=currentPage.title+' — WCU Wiki';const section=new URLSearchParams(query).get('section');if(section!==null)requestAnimationFrame(()=>document.getElementById('section-'+section)?.scrollIntoView({behavior:'smooth'}))}else{$('#content').innerHTML=I18n.html`<div class="empty"><h1>${archiveState==='loading'?I18n.t('Archiv wird geladen …'):archiveState==='error'?I18n.t('Artikel gerade nicht verfügbar.'):I18n.t('Artikel nicht gefunden.')}</h1><p><a class="wiki-link" href="#">Zurück zum Archiv</a></p></div>`}}
 else{currentPage=null;const params=new URLSearchParams(hash);filters={category:categories[params.get('category')]?params.get('category'):'all',story:WCU_STORIES.some(s=>s.id===params.get('story'))?params.get('story'):'all'};renderHome();document.title=I18n.t('WCU — Das Multiversum-Archiv');if(hash==='articles')requestAnimationFrame(()=>$('#articles').scrollIntoView({behavior:'smooth'}))}
 navigation();refreshCompanionButtons();
 if(isAdmin)bindUpload($('#entry-upload'),{page:currentPage});
}
function search(){const query=$('#search').value.trim().toLowerCase();const found=query?pages.filter(p=>[p.title,p.universeCode,p.summary,...(p.aliases||[])].some(v=>v.toLowerCase().includes(query))):pages.slice(0,6);$('#search-results').innerHTML=found.length?found.map(p=>`<a href="#/wiki/${encodeURIComponent(p.slug)}" data-search-result><span>${esc(p.title)}</span><small>${esc(p.universeCode)} ↗</small></a>`).join(''):I18n.t('<p class="muted">Keine passenden Artikel gefunden.</p>')}
function openSearch(){$('#search-dialog').showModal();search();$('#search').focus()}
function decodeSlug(slug){try{return decodeURIComponent(slug)}catch{return ''}}
function renderArchiveStatus(){
 const box=$('#archive-status');
 box.innerHTML=archiveState==='error'?I18n.html`${esc(I18n.t(archiveError))} <button class="text-button" data-reload>Erneut versuchen ↻</button>`:archiveState==='loading'?I18n.t('Das Archiv wird geladen …'):'';
 box.hidden=archiveState==='ready';
}
function showAccount(){
 $('#account-content').innerHTML=user?I18n.html`<span class="tag">${isAdmin?'ADMINISTRATOR':I18n.t('LESEKONTO')}</span><p>Angemeldet als <strong>${esc(user.email)}</strong>. ${isAdmin?I18n.t('Du kannst Artikel und Bilder verwalten.'):I18n.t('Dieses Konto hat keinen Admin-Zugriff.')}</p>${isAdmin?I18n.t('<a class="primary-button" href="#/admin" data-admin-page>Schreibzimmer / Admin ↗</a> <button class="text-button" data-manager>Admin Manager ↗</button> '):''}<button class="text-button" id="logout">Abmelden</button>`:I18n.html`<p>Melde dich mit deinem Google-Konto an, um das Wiki zu verwalten.</p><button class="primary-button" id="google-login" ${db?'':'disabled'}>Mit Google anmelden ↗</button><p class="small muted" style="margin-top:20px">${db?I18n.t('Die Anmeldung erfolgt über Google.'):I18n.t('Die Verbindung zur Anmeldung ist noch nicht verfügbar.')}</p>`;
 $('#account-dialog').showModal();
 $('#logout')?.addEventListener('click',async()=>{const {error}=await db.auth.signOut();if(error){notify(error.message);return}applyUser(null);$('#account-dialog').close();notify(I18n.t('Du bist abgemeldet.'))});
 $('#google-login')?.addEventListener('click',async()=>{
  const button=$('#google-login');button.disabled=true;
  sessionStorage.setItem('wcu-return-route',location.hash);
  try{const {error}=await db.auth.signInWithOAuth({provider:'google',options:{redirectTo:location.origin+location.pathname}});if(error)throw error}catch(error){notify(error.message);button.disabled=false}
 });
}
function openManager(){
 if(!isAdmin)return;
 $('#account-dialog').close();
 $('#manager-story').innerHTML=WCU_STORIES.map(s=>`<option value="${s.id}">${esc(I18n.t(s.title))}</option>`).join('');
 $('#manager-category').innerHTML=Object.entries(categories).map(([id,label])=>`<option value="${id}">${label}</option>`).join('');
 managerFilters={story:filters.story,category:filters.category};
 $('#manager-story').value=managerFilters.story;$('#manager-category').value=managerFilters.category;
 $('#manager-status').textContent='';renderManager();$('#manager-dialog').showModal();
}
function renderManager(){
 if(!isAdmin)return;
 const filtered=pages.filter(p=>(managerFilters.story==='all'||p.stories.includes(managerFilters.story))&&(managerFilters.category==='all'||p.category===managerFilters.category));
 $('#manager-entries').innerHTML=filtered.length?filtered.map(p=>I18n.html`<div class="manager-entry"><div><a href="#/wiki/${encodeURIComponent(p.slug)}" data-manager-view>${esc(p.title)}</a><small>${esc(categories[p.category])} · ${esc(p.universeCode)}</small></div><div>${assistantButton(`data-manager-ai="${esc(p.slug)}"`)}<button class="text-button" data-manager-edit="${esc(p.slug)}">Felder</button><button class="text-button danger" data-delete="${esc(p.slug)}">Löschen</button></div></div>`).join(''):I18n.t('<p class="empty">Keine Artikel für diese Auswahl.</p>');
 refreshCompanionButtons();
}
async function deleteEntry(slug){
 if(!isAdmin||activeUploads.has(slug))return;
 const page=pages.find(p=>p.slug===slug);
 if(!page||!confirm(I18n.html`„${page.title}“ endgültig aus dem Wiki löschen?`))return;
 try{await WikiStore.remove(db,slug);pages=pages.filter(p=>p.slug!==slug);render();renderManager();notify(I18n.t('Artikel gelöscht.'))}catch(error){$('#manager-status').textContent=I18n.t('Löschen fehlgeschlagen: ')+error.message}
}
function updateEntry(entry){const i=pages.findIndex(p=>p.slug===entry.slug);if(i<0)pages.push(entry);else pages[i]=entry;render();renderManager()}
function uploadMarkup(id){return I18n.html`<div class="upload-box" id="${id}"><label class="upload-drop" tabindex="0"><span>Bild hierher ziehen oder auswählen ↗</span><input type="file" accept="image/jpeg,image/png,image/webp,image/gif,image/avif" class="sr-only"><small>JPEG, PNG, WebP, GIF oder AVIF · maximal 6 MB</small></label><div class="upload-preview"></div><p class="upload-status" role="status"></p></div>`}
function clearPendingImage(){pendingImage=null;if(pendingPreview)URL.revokeObjectURL(pendingPreview);pendingPreview=null}
function showUploadPreview(box,url){const target=box.querySelector('.upload-preview');target.replaceChildren();if(url){const img=document.createElement('img');img.src=url;img.alt=I18n.t('Bildvorschau');target.append(img)}}
function bindUpload(box,{page,editor=false}={}){
 if(!box)return;
 const input=box.querySelector('input'),drop=box.querySelector('.upload-drop'),status=box.querySelector('.upload-status');
 if(page?.image)showUploadPreview(box,safeImageRaw(page.image));
 async function accept(file){
  if(!file||!isAdmin)return;
  try{WikiStore.validateImage(file)}catch(error){status.textContent=error.message;return}
  if(editor&&!$('#editor').elements.original.value){
   clearPendingImage();pendingImage=file;pendingPreview=URL.createObjectURL(file);showUploadPreview(box,pendingPreview);status.textContent=I18n.t('Bild ausgewählt. Es wird beim Veröffentlichen des neuen Artikels gespeichert.');return;
  }
  const slug=editor?$('#editor').elements.original.value:page?.slug;
  const entry=pages.find(p=>p.slug===slug);if(!entry||activeUploads.has(slug))return;
  activeUploads.add(slug);input.disabled=true;box.setAttribute('aria-busy','true');status.textContent=I18n.t('Bild wird hochgeladen …');
  const saveButton=$('#editor [type="submit"]');if(editor)saveButton.disabled=true;
  try{
   const saved=await WikiStore.upload(db,entry,file);
   if(editor){$('#editor').elements.image.value=saved.image;showUploadPreview(box,safeImageRaw(saved.image));status.textContent=I18n.t('Bild gespeichert.')}
   updateEntry(saved);notify(I18n.t('Bild gespeichert.'));
  }catch(error){status.textContent=I18n.t('Upload fehlgeschlagen: ')+error.message;notify(I18n.t('Upload fehlgeschlagen: ')+error.message)}finally{activeUploads.delete(slug);input.disabled=false;box.removeAttribute('aria-busy');if(editor)saveButton.disabled=false;input.value=''}
 }
 input.addEventListener('change',()=>accept(input.files[0]));
 drop.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();input.click()}});
 for(const name of ['dragenter','dragover'])box.addEventListener(name,e=>{e.preventDefault();box.classList.add('dragging')});
 box.addEventListener('dragleave',()=>box.classList.remove('dragging'));
 box.addEventListener('drop',e=>{e.preventDefault();box.classList.remove('dragging');accept(e.dataTransfer.files[0])});
}
function safeImageRaw(url){try{const u=new URL(url);return u.protocol==='https:'?u.href:''}catch{return ''}}
let assistantModule=null;
async function openAIEditor(entry=null,general=false,button=null){
 if(!isAdmin||!db)return;
 // Measure before closing the manager drawer or waiting for the module to load.
 const origin=button?.getBoundingClientRect(),sourceSprite=button?.closest('.companion-control')?.querySelector('.companion-idle-sprite'),spriteOrigin=sourceSprite?.getBoundingClientRect();
 let loading=true;
 try{
  assistantModule=await import('./ai-editor.js');
  loading=false;
  if(!isAdmin)return;
  $('#account-dialog').close();$('#manager-dialog').close();
  assistantModule.openAssistant({client:db,entry,general,character:button?.dataset.companion||assistantCharacter(),sprites:assistantSprites,language:I18n.language,greeting:button?.closest('.companion-control')?.querySelector('[data-greeting]')?.textContent,origin,spriteOrigin,sourceSprite,canEdit:()=>isAdmin,getEntry:slug=>pages.find(p=>p.slug===slug),
   defaults:{category:managerFilters.category==='all'?null:managerFilters.category,stories:managerFilters.story==='all'?[]:[managerFilters.story]},
   save:(draft,existing,version)=>WikiStore.save(db,draft,existing,version),
   onSave:saved=>{updateEntry(saved);location.hash='/wiki/'+saved.slug}});
 }catch(error){console.error('WCU editor:',error);notify(loading?I18n.t('Die Editor-Dateien konnten nicht geladen werden. Bitte die aktuelle Website bereitstellen und mit Strg+F5 neu laden.'):I18n.t('Der Editor konnte nicht gestartet werden. Bitte mit Strg+F5 neu laden.'))}
}
function openEditor(page){
 if(!isAdmin||!db)return;$('#account-dialog').close();clearPendingImage();const form=$('#editor');form.reset();$('#editor-title').textContent=page?I18n.t('Artikel bearbeiten'):I18n.t('Neuer Wiki-Artikel');
 for(const key of ['title','slug','subtitle','universeCode','summary','category','image'])form.elements[key].value=page?.[key]??(key==='category'?(managerFilters.category==='all'?'character':managerFilters.category):'');
 form.elements.original.value=page?.slug||'';form.elements.slug.readOnly=!!page;
 form.elements.aliases.value=(page?.aliases||[]).join(', ');form.elements.infobox.value=Object.entries(page?.infobox||{}).map(([k,v])=>`${k}: ${v}`).join('\n');form.elements.body.value=(page?.sections||[]).map(s=>`## ${s.heading}\n${s.content}`).join('\n\n');
 $('#editor-stories').innerHTML=WCU_STORIES.slice(1).map(s=>`<label><input type="checkbox" name="stories" value="${s.id}" ${(page?page.stories.includes(s.id):managerFilters.story===s.id)?'checked':''}>${esc(I18n.t(s.title))}</label>`).join('');$('#editor-status').textContent='';$('#editor-upload').innerHTML=uploadMarkup('editor-image-upload');bindUpload($('#editor-image-upload'),{page,editor:true});$('#editor-dialog').showModal();
}
$('#editor').addEventListener('submit',async event=>{
 event.preventDefault();if(!isAdmin||!db)return;if(activeUploads.has($('#editor').elements.original.value)){notify(I18n.t('Bitte warten, bis der Bild-Upload abgeschlossen ist.'));return}const form=event.currentTarget, values=new FormData(form), status=$('#editor-status'),button=form.querySelector('[type=submit]');
 const text=k=>String(values.get(k)||'').trim();const sections=[];let section;
 for(const line of text('body').split('\n')){if(line.startsWith('## ')){section={heading:line.slice(3).trim(),content:''};sections.push(section)}else if(line.trim()||section){if(!section){section={heading:I18n.t('Überblick'),content:''};sections.push(section)}section.content+=(section.content?'\n':'')+line}}
 const infobox={};for(const line of text('infobox').split('\n')){const at=line.indexOf(':');if(at>0)infobox[line.slice(0,at).trim()]=line.slice(at+1).trim()}
 const article={slug:text('slug'),title:text('title'),subtitle:text('subtitle'),category:text('category'),universeCode:text('universeCode'),summary:text('summary'),image:text('image'),aliases:text('aliases').split(',').map(s=>s.trim()).filter(Boolean),stories:values.getAll('stories'),infobox,sections:sections.map(s=>({...s,content:s.content.trim()}))};
 if(!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(article.slug)||!article.title||!article.summary){status.textContent=I18n.t('Bitte Titel, gültiges URL-Kürzel und Zusammenfassung angeben.');return}
 if(article.image&&!safeImage(article.image)){status.textContent=I18n.t('Bitte eine gültige HTTPS-Bildadresse verwenden.');return}
 if(!article.stories.length||!article.sections.length||article.sections.some(s=>!s.heading||!s.content)){status.textContent=I18n.t('Bitte mindestens eine Geschichte und vollständige Textabschnitte angeben.');return}
 if(!text('original')&&pages.some(p=>p.slug===article.slug)){status.textContent=I18n.t('Dieses URL-Kürzel ist bereits vergeben.');return}
 button.disabled=true;status.textContent=I18n.t('Wird veröffentlicht …');
 try{
  let saved=await WikiStore.save(db,article,!!text('original'));
  // If an upload fails, keep the already-created entry editable for a safe retry.
  form.elements.original.value=saved.slug;form.elements.slug.readOnly=true;updateEntry(saved);
  if(pendingImage){saved=await WikiStore.upload(db,saved,pendingImage);form.elements.image.value=saved.image;updateEntry(saved);clearPendingImage()}
  $('#editor-dialog').close();$('#manager-dialog').close();location.hash='/wiki/'+saved.slug;render();notify(I18n.t('Artikel veröffentlicht.'));
 }catch(error){status.textContent=I18n.t('Speichern fehlgeschlagen: ')+error.message}finally{button.disabled=false}
});
function applyUser(nextUser){
 user=nextUser;isAdmin=WikiStore.isAdmin(user);
 if(!isAdmin){companionGreetingObserver?.disconnect();companionGreetingCache.clear();assistantModule?.closeAssistant();$('#manager-dialog').close();$('#editor-dialog').close();clearPendingImage()}
 render();
}
async function refreshAuth(){
 const revision=++authRevision;
 const {data,error}=await db.auth.getUser();
 if(revision!==authRevision)return;
 applyUser(error?null:data.user);
 if(user){const route=sessionStorage.getItem('wcu-return-route');sessionStorage.removeItem('wcu-return-route');if(route)location.hash=route}
}
async function loadEntries(){
 archiveState='loading';render();
 try{pages=await WikiStore.list(db);archiveState='ready';archiveError='';render();renderManager()}
 catch(error){archiveState='error';archiveError=I18n.t('Das Online-Archiv konnte nicht geladen werden. Bitte später erneut versuchen.');render();console.error('WCU entries:',error)}
}
let connecting=false;
async function initBackend(){
 if(connecting)return;
 if(db){await loadEntries();return}
 const config=window.WCU_CONFIG;
 if(!config?.supabaseUrl||!config?.supabaseKey){archiveState='error';archiveError=I18n.t('Das Online-Archiv ist noch nicht eingerichtet.');render();return}
 connecting=true;
 try{
  const {createClient}=await import('https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm');
  db=createClient(config.supabaseUrl,config.supabaseKey);
  db.auth.onAuthStateChange((event)=>{
   if(event==='SIGNED_OUT'){++authRevision;applyUser(null)}
   else setTimeout(()=>refreshAuth().catch(error=>{applyUser(null);notify(I18n.t('Anmeldung konnte nicht geprüft werden.'))}),0);
  });
  await Promise.all([loadEntries(),refreshAuth(),loadAssistantSprites()]);
 }catch(error){archiveState='error';archiveError=I18n.t('Die Verbindung zum Online-Archiv ist fehlgeschlagen.');render();console.error('WCU backend:',error)}finally{connecting=false}
}
$('#manager-story').addEventListener('change',()=>{managerFilters.story=$('#manager-story').value;managerFilters.category='all';$('#manager-category').value='all';renderManager()});
$('#manager-category').addEventListener('change',()=>{managerFilters.category=$('#manager-category').value;renderManager()});
$('#seed').addEventListener('click',async()=>{
 if(!isAdmin)return;const button=$('#seed');button.disabled=true;$('#manager-status').textContent=I18n.t('Initialdaten werden importiert …');
 try{const count=await WikiStore.seed(db);await loadEntries();$('#manager-status').textContent=I18n.html`${count} Artikel importiert. Vorhandene Artikel bleiben unverändert.`}catch(error){$('#manager-status').textContent=I18n.t('Import fehlgeschlagen: ')+error.message}finally{button.disabled=false}
});
$('#import-sources').addEventListener('click',async()=>{
 if(!isAdmin)return;
 const button=$('#import-sources'),seedButton=$('#seed'),status=$('#manager-status');button.disabled=true;seedButton.disabled=true;
 try{
  const {importSourceLibrary}=await import('./source-import.js');
  const result=await importSourceLibrary(db,WikiStore,progress=>{status.textContent=I18n.html`Quellenimport ${progress.done}/${progress.total}: ${progress.title}`});
  await loadEntries();
  status.textContent=I18n.html`${result.inserted} neue Artikel, ${result.updated} korrigierte Seed-Artikel, ${result.unchanged} unverändert, ${result.images} Cover hochgeladen.`;
  if(result.skipped.length)status.textContent+=I18n.html` Eigene Änderungen beibehalten: ${result.skipped.join(', ')}.`;
  if(result.errors.length)status.textContent+=I18n.t(' Fehler — erneut versuchen: ')+result.errors.map(e=>`${e.slug}: ${e.message}`).join('; ');
 }catch(error){status.textContent=I18n.t('Quellenimport fehlgeschlagen: ')+error.message}finally{button.disabled=false;seedButton.disabled=false}
});
$('#editor-dialog').addEventListener('close',clearPendingImage);
// Accept ?page=slug links, then canonicalize to the existing hash router.
const initialQuery=new URLSearchParams(location.search);
if(initialQuery.has('page')){
 const slug=initialQuery.get('page');const section=initialQuery.get('section');
 initialQuery.delete('page');initialQuery.delete('section');
 history.replaceState(null,'',location.pathname+(initialQuery.size?'?'+initialQuery:'')+'#/wiki/'+encodeURIComponent(slug)+(section!==null?'?section='+encodeURIComponent(section):''));
}
window.addEventListener('hashchange',()=>{render();if(!location.hash.includes('?section=')&&location.hash!=='#articles')window.scrollTo({top:0,behavior:'instant'});$('#sidebar').classList.remove('open');$('#menu').setAttribute('aria-expanded','false')});
document.addEventListener('click',event=>{const target=event.target.closest('button,a');if(!target)return;if(target.dataset.themeChoice)setTheme(target.dataset.themeChoice,event);if(target.hasAttribute('data-close'))target.closest('dialog').close();if(target.hasAttribute('data-search-result'))$('#search-dialog').close();if(target.hasAttribute('data-new'))openEditor();if(target.hasAttribute('data-ai-edit'))openAIEditor(currentPage,false,target);if(target.hasAttribute('data-ai-new'))openAIEditor(null,false,target);if(target.dataset.managerAi)openAIEditor(pages.find(p=>p.slug===target.dataset.managerAi),false,target);if(target.hasAttribute('data-manager'))openManager();if(target.hasAttribute('data-reload'))initBackend();if(target.hasAttribute('data-manager-view'))$('#manager-dialog').close();if(target.dataset.managerEdit)openEditor(pages.find(p=>p.slug===target.dataset.managerEdit));if(target.dataset.delete)deleteEntry(target.dataset.delete);if(target.hasAttribute('data-edit'))openEditor(currentPage)});
document.querySelectorAll('dialog').forEach(d=>d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}}));
$('#search-open').addEventListener('click',openSearch);$('#search').addEventListener('input',search);$('#login').addEventListener('click',showAccount);$('#menu').addEventListener('click',()=>{$('#menu').setAttribute('aria-expanded',String($('#sidebar').classList.toggle('open')))});
document.addEventListener('keydown',e=>{if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)&&!document.querySelector('dialog[open]')){e.preventDefault();openSearch()}if(e.key==='Escape'){$('#sidebar').classList.remove('open');$('#menu').setAttribute('aria-expanded','false')}});
try{currentTheme=localStorage.getItem('wcu-theme')||'rohan'}catch{}setTheme(currentTheme);render();initBackend();

document.addEventListener('change',event=>{if(event.target.matches('[data-sprite-upload]'))uploadAssistantSprite(event.target)});
document.addEventListener('click',event=>{const button=event.target.closest('button,a');if(!button)return;if(button.hasAttribute('data-ai-general'))openAIEditor(null,true,button);if(button.hasAttribute('data-admin-login'))showAccount();if(button.hasAttribute('data-admin-page'))$('#account-dialog').close()});

window.addEventListener('wcu-language-change',()=>{render();renderManager();if($('#manager-dialog').open){const storyValue=$('#manager-story').value,categoryValue=$('#manager-category').value;$('#manager-story').innerHTML=WCU_STORIES.map(story=>`<option value="${story.id}">${esc(I18n.t(story.title))}</option>`).join('');$('#manager-category').innerHTML=Object.entries(categories).map(([id,label])=>`<option value="${id}">${label}</option>`).join('');$('#manager-story').value=storyValue;$('#manager-category').value=categoryValue}if($('#search-dialog').open)search();assistantModule?.refreshLanguage?.()});
