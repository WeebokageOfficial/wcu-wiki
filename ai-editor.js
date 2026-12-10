import { validateDraft, diffDraft } from './supabase/functions/shared/draft-schema.js';

const $=selector=>document.querySelector(selector);
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const clone=value=>value?JSON.parse(JSON.stringify(value)):null;
const sessions=new Map();
let active=null,options=null,dialog=null,stopEntrance=null,entranceFrame=null;
const greetings={miku:['Hey! Welche Geschichte bringen wir heute zum Klingen? ♪','Eine neue Idee? Ich bin ganz Ohr! Lass uns daraus ein schönes Kapitel machen.','Bereit für die nächste Strophe deiner Welt? Erzähl mir alles!'],teto:['Na los, her mit deinen Ideen! Dieses Kapitel schreibt sich nicht von allein.','Du bringst die Lore, ich bringe den Schwung. Deal?','Ein neuer Plot-Twist? Hah, jetzt wird’s interessant!']};
function companionStage(){
 const character=options.character==='teto'?'teto':'miku',name=character==='miku'?'Miku':'Teto';
 let sprite='';try{const url=new URL(options.sprites?.[character]);if(url.protocol==='https:')sprite=url.href}catch{}
 const greeting=options.greeting||I18n.t(greetings[character][Math.floor(Math.random()*greetings[character].length)]);
 return `<div class="companion-stage" data-character="${character}"><div class="companion-speech" role="status">${esc(greeting)}</div><div class="companion-sprite">${sprite?`<img src="${esc(sprite)}" alt="${name}">`:I18n.html`<span aria-label="${name}; Sprite im Admin-Bereich hochladen">${name[0]}<small>${name}</small></span>`}</div></div>`;
}
const originalFieldLabels={character:'Charakter',location:'Ort',lore:'Lore',term:'Begriff'};
const fieldLabels=new Proxy(originalFieldLabels,{get:(target,key)=>I18n.t(target[key]||key)});
function sessionKey(entry){return entry?.slug||'__new__'}
function createDialog(){
 if(dialog)return;
 dialog=document.createElement('dialog');dialog.id='ai-dialog';dialog.setAttribute('aria-labelledby','ai-title');
 dialog.innerHTML=I18n.html`<div class="dialog-head"><div><div class="eyebrow">WCU / DEIN SCHREIBPARTNER</div><h2 id="ai-title" tabindex="-1" autofocus>Edit with Miku</h2></div><button class="icon-button" data-ai-close aria-label="Schließen">✕</button></div>
 <div class="ai-layout"><section class="ai-conversation" aria-label="Gespräch"><div id="ai-companion"></div><div id="ai-context"></div><div id="ai-messages" role="log" aria-label="Gesprächsverlauf" aria-live="polite"></div>
 <form id="ai-form"><label for="ai-instruction">Was möchtest du ändern?</label><textarea id="ai-instruction" rows="4" maxlength="20000" required placeholder="Zum Beispiel: Ergänze Graces Hintergrundgeschichte. Hier sind die neuen Details …"></textarea><div id="ai-attachments"></div><div class="ai-compose-actions"><label class="text-button ai-file-label">+ Textdatei anhängen<input id="ai-files" type="file" accept=".txt,.md,text/plain,text/markdown" multiple class="sr-only"></label><button class="primary-button" id="ai-send" type="submit">Senden ↗</button></div><p class="muted small ai-hint">Beschreibe die Änderung oder füge neue Informationen ein. TXT- und Markdown-Dateien kannst du anhängen.</p></form><p id="ai-status" role="status" aria-live="polite"></p>
 </section><section class="ai-review" aria-label="Artikelvorschau"><div class="ai-review-head"><h3>Dein Artikel</h3><div class="ai-preview-tabs" role="group" aria-label="Vorschau wählen"><button type="button" data-ai-version="draft" aria-pressed="true">Entwurf</button><button type="button" data-ai-version="before" aria-pressed="false">Bisher</button></div></div><div id="ai-changes"></div><div id="ai-preview"></div><div class="ai-publish-actions"><button class="primary-button" id="ai-publish" disabled>Änderungen veröffentlichen ↗</button><button class="text-button" id="ai-undo" hidden>Letzte Änderung zurücknehmen</button></div><p class="muted small">Gespeichert wird erst, wenn du veröffentlichst. Vorher kannst du den Entwurf im Gespräch weiter ändern.</p></section></div><div class="ai-bottom"><button class="text-button" id="ai-reset">Neues Gespräch</button><span class="muted small">Dein Gespräch bleibt während dieses Besuchs in diesem Tab erhalten.</span></div>`;
 document.body.append(dialog);I18n.register(dialog);
 dialog.addEventListener('close',cancelEntrance);
 dialog.querySelector('[data-ai-close]').addEventListener('click',()=>dialog.close());
 dialog.addEventListener('click',event=>{if(event.target===dialog){const rect=dialog.getBoundingClientRect();if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom)dialog.close()}});
 $('#ai-form').addEventListener('submit',sendMessage);
 $('#ai-instruction').addEventListener('input',()=>{if(active)active.input=$('#ai-instruction').value});
 $('#ai-files').addEventListener('change',attachFiles);
 $('#ai-attachments').addEventListener('click',e=>{const target=e.target.closest('[data-ai-remove-file]');if(!target||active.busy)return;active.sources.splice(Number(target.dataset.aiRemoveFile),1);renderAttachments()});
 $('#ai-publish').addEventListener('click',publish);
 $('#ai-undo').addEventListener('click',undo);
 $('#ai-reset').addEventListener('click',()=>{
  if(!active||active.busy)return;
  if((active.draft||active.messages.length||active.input||active.sources.length)&&!confirm(I18n.t('Das Gespräch und den unveröffentlichten Entwurf verwerfen?')))return;
  const entry=options.general?null:(options.getEntry?.(active.original?.slug)||active.original);
  active=newSession(entry,active.defaults);sessions.set(options.general?'__general__':sessionKey(entry),active);render();
 });
 dialog.querySelectorAll('[data-ai-version]').forEach(button=>button.addEventListener('click',()=>{active.version=button.dataset.aiVersion;renderPreview()}));
}
function newSession(entry,defaults){return {original:clone(entry),draft:null,messages:[],sources:[],input:'',busy:false,status:'',version:'draft',defaults:clone(defaults)||{},undo:null,requestId:0}}
function canEdit(){return !!options?.canEdit?.()}
export function openAssistant(nextOptions){
 if(!nextOptions.canEdit())return;
 cancelEntrance();createDialog();options=nextOptions;
 const key=options.general?'__general__':sessionKey(options.entry);
 active=sessions.get(key)||newSession(options.entry,options.defaults);sessions.set(key,active);
 render();$('#ai-companion').innerHTML=companionStage();if(!dialog.open)dialog.showModal();
 // Keep focus at the visible heading: focusing the off-screen composer can trigger
 // delayed browser scrolling (or the mobile keyboard) even with preventScroll.
 $('#ai-title').focus({preventScroll:true});
 dialog.scrollTo({top:0,left:0,behavior:'instant'});
 entranceFrame=requestAnimationFrame(()=>{
  entranceFrame=null;if(!dialog.open)return;
  dialog.scrollTo({top:0,left:0,behavior:'instant'});
  animateCompanionEntrance();
 });
}
function cancelEntrance(){
 if(entranceFrame!==null){cancelAnimationFrame(entranceFrame);entranceFrame=null}
 stopEntrance?.();stopEntrance=null;
}
function animateCompanionEntrance(){
 stopEntrance?.();
 const stage=$('#ai-companion .companion-stage'),target=stage.querySelector('.companion-sprite'),source=options.sourceSprite;
 const animations=[];let flight=null,cancelled=false;
 const cleanup=()=>{cancelled=true;for(const animation of animations)animation.cancel();flight?.remove();stage.classList.remove('is-jumping');source?.classList.remove('companion-away')};
 stopEntrance=cleanup;
 if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 animations.push(dialog.animate([{opacity:0},{opacity:1}],{duration:180,easing:'ease-out'}));
 const destination=target.getBoundingClientRect(),origin=options.spriteOrigin;
 // A manual popover lives above the modal's top layer, so the leap is never clipped by its scroll area.
 if(!origin?.width||!origin?.height||!HTMLElement.prototype.showPopover){
  const jump=target.animate([{transform:'translateY(90px) scale(.8)',opacity:0},{transform:'translateY(-28px) scale(1.04)',opacity:1,offset:.65},{transform:'none',opacity:1}],{duration:650,easing:'ease-out'});
  animations.push(jump);return;
 }
 flight=target.cloneNode(true);flight.className='companion-sprite companion-flight';flight.setAttribute('popover','manual');flight.setAttribute('aria-hidden','true');flight.dataset.character=options.character;
 Object.assign(flight.style,{left:destination.left+'px',top:destination.top+'px',width:destination.width+'px',height:destination.height+'px'});
 dialog.append(flight);flight.showPopover();stage.classList.add('is-jumping');source?.classList.add('companion-away');
 const dx=origin.left+origin.width/2-destination.left-destination.width/2,dy=origin.bottom-destination.bottom;
 const sx=origin.width/destination.width,sy=origin.height/destination.height;
 const apex=Math.max(16-destination.top,Math.min(dy,0)-110),direction=dx<0?-1:1;
 const jump=flight.animate([
  {transform:`translate(${dx}px,${dy}px) scale(${sx},${sy}) rotate(0deg)`,offset:0},
  {transform:`translate(${dx}px,${dy+8}px) scale(${sx*1.08},${sy*.9}) rotate(${-direction*4}deg)`,offset:.09},
  {transform:`translate(${dx*.48}px,${apex}px) scale(1.06) rotate(${direction*9}deg)`,offset:.5},
  {transform:'translate(0,-18px) scale(1.02) rotate(-2deg)',offset:.85},
  {transform:'translate(0,0) scale(1) rotate(0deg)',offset:1}
 ],{duration:760,easing:'cubic-bezier(.3,0,.35,1)',fill:'forwards'});
 animations.push(jump);
 jump.finished.then(()=>{
  if(cancelled)return;
  flight.remove();stage.classList.remove('is-jumping');
  animations.push(target.animate([{transform:'scale(1.08,.88)'},{transform:'translateY(-4px) scale(.98,1.03)',offset:.65},{transform:'none'}],{duration:280,easing:'ease-out'}));
 }).catch(()=>{});
}
export function refreshLanguage(){if(active&&dialog?.open){options.language=I18n.language;render()}}
export function closeAssistant(){
 cancelEntrance();
 // Discard all admin conversation data on sign-out, including late responses.
 for(const session of sessions.values())session.requestId++;
 sessions.clear();active=null;options=null;dialog?.close();
 if(dialog){for(const selector of ['#ai-companion','#ai-messages','#ai-context','#ai-attachments','#ai-changes','#ai-preview','#ai-status'])$(selector).replaceChildren();$('#ai-instruction').value='';$('#ai-files').value='';}
}
function render(){
 if(!active)return;
 $('#ai-title').textContent=I18n.t('Edit with ')+(options.character==='teto'?'Teto':'Miku');
 $('#ai-context').textContent=active.original?active.original.title:(options.general?I18n.t('Das ganze Archiv · Nenne einen Artikel oder erstelle etwas Neues'):I18n.t('Neuer Wiki-Artikel'));
 $('#ai-messages').innerHTML=active.messages.length?active.messages.map(message=>`<div class="ai-message ${message.role}"><span>${message.role==='user'?I18n.t('DU'):(options.character==='teto'?'TETO':'MIKU')}</span><p>${esc(message.content)}</p></div>`).join(''):I18n.t('<div class="ai-welcome"><h3>Erzähl mir, was sich ändert.</h3><p>Du brauchst keine Formulare auszufüllen. Schreib deine Korrekturen, füge eine Szene ein oder hänge neue Notizen an. Ich bereite daraus einen Artikelentwurf vor.</p></div>');
 $('#ai-instruction').value=active.input;
 renderAttachments();renderPreview();renderBusy();
 $('#ai-status').textContent=I18n.t(active.status);
 const latest=active.messages.filter(m=>m.role==='assistant').at(-1);if(latest&&$('#ai-companion .companion-speech'))$('#ai-companion .companion-speech').textContent=latest.content.length>220?latest.content.slice(0,220)+' …':latest.content;
}
function renderAttachments(){
 $('#ai-attachments').innerHTML=active.sources.map((s,index)=>I18n.html`<span class="ai-attachment">${esc(s.name)}<button type="button" data-ai-remove-file="${index}" aria-label="${esc(s.name)} entfernen" ${active.busy?'disabled':''}>✕</button></span>`).join('');
}
function renderBusy(){
 const busy=active.busy;
 for(const selector of ['#ai-send','#ai-files','#ai-reset'])$(selector).disabled=busy;
 $('#ai-instruction').disabled=busy;
 $('#ai-publish').disabled=busy||!active.draft||!canEdit()||!diffDraft(active.original,active.draft).length;
 $('#ai-undo').hidden=!active.undo;$('#ai-undo').disabled=busy||!canEdit()||!!active.draft;
 $('#ai-send').textContent=busy?I18n.t('Bitte warten …'):I18n.t('Senden ↗');
 dialog.setAttribute('aria-busy',String(busy));
}
function renderPreview(){
 dialog.querySelectorAll('[data-ai-version]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.aiVersion===active.version)));
 const entry=active.version==='before'?active.original:(active.draft||active.original);
 const changes=active.draft?diffDraft(active.original,active.draft):[];
 $('#ai-changes').textContent=active.draft?(changes.length?I18n.t('Geändert: ')+changes.map(c=>I18n.t(c.label)).join(', '):I18n.t('Der Entwurf entspricht dem bisherigen Artikel.')):I18n.t('Noch keine unveröffentlichten Änderungen.');
 if(!entry){$('#ai-preview').innerHTML=I18n.t('<p class="muted">Hier erscheint dein Artikelentwurf.</p>');return}
 $('#ai-preview').innerHTML=`<div class="article-meta"><span>${esc(fieldLabels[entry.category]||entry.category)}</span><span>${esc(entry.universeCode)}</span></div><h2>${esc(entry.title)}</h2><p class="muted">${esc(entry.subtitle)}</p><p class="ai-lead">${esc(entry.summary)}</p>${Object.keys(entry.infobox||{}).length?`<dl class="ai-preview-info">${Object.entries(entry.infobox).map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>`:''}${(entry.sections||[]).map(section=>`<section><h3>${esc(section.heading)}</h3><p>${esc(section.content)}</p></section>`).join('')}`;
}
async function attachFiles(event){
 const session=active;let additions=[];
 try{
  if(session.sources.length+event.target.files.length>5)throw new Error(I18n.t('Bitte höchstens fünf Textdateien anhängen.'));
  for(const file of event.target.files){
   if(!/\.(txt|md)$/i.test(file.name)||file.name.length>200||file.size>320000)throw new Error(I18n.t('Bitte eine TXT- oder Markdown-Datei mit höchstens 80.000 Zeichen wählen.'));
   const text=await file.text();
   if(text.includes('\0'))throw new Error(I18n.t('Diese Datei enthält keinen lesbaren Klartext.'));
   additions.push({name:file.name,text});
  }
  if([...session.sources,...additions].reduce((n,s)=>n+s.text.length,0)>80000)throw new Error(I18n.t('Deine angehängten Texte dürfen zusammen höchstens 80.000 Zeichen enthalten.'));
  if(session!==active||!canEdit())return;
  session.sources.push(...additions);session.status=I18n.t('Textdatei angehängt. Sie wird mit deiner nächsten Nachricht gelesen.');render();
 }catch(error){if(session===active){session.status=error.message;render()}}finally{event.target.value=''}
}
async function sendMessage(event){
 event.preventDefault();const session=active;if(!session||session.busy||!canEdit())return;
 const instruction=$('#ai-instruction').value.trim();if(!instruction)return;
 session.input=instruction;session.busy=true;session.status=I18n.t('Ich bereite deinen Entwurf vor …');
 const requestId=++session.requestId;render();
 try{
  const {data,error}=await options.client.auth.getSession();
  if(error||!data.session?.access_token)throw new Error(I18n.t('Bitte erneut mit Google anmelden.'));
  if(session.requestId!==requestId||!canEdit())return;
  const {data:result,error:invokeError}=await options.client.functions.invoke('wiki-assistant',{
   headers:{Authorization:'Bearer '+data.session.access_token},
   body:{slug:session.original?.slug||null,baseUpdatedAt:session.original?.updatedAt||null,
    instruction,general:options.general,character:options.character,language:I18n.language,history:session.messages.slice(-12),draft:session.draft,sources:session.sources,defaults:session.defaults}
  });
  if(invokeError){
   let message=I18n.t('Der KI-Editor ist gerade nicht erreichbar. Bitte später erneut versuchen.');
   if(invokeError.context instanceof Response){
    const response=invokeError.context;
    try{const detail=await response.json();message=detail.error||detail.message||message}catch{}
    if(response.status===404)message=I18n.t('Der KI-Editor ist noch nicht aktiviert. Bitte die KI-Verbindung in Supabase einrichten.');
   }
   throw new Error(message);
  }
  if(session.requestId!==requestId||!canEdit())return;
  if(!result||typeof result.message!=='string')throw new Error(I18n.t('Die KI-Antwort konnte nicht gelesen werden. Bitte erneut versuchen.'));
  if(options.general&&!session.original&&result.baseEntry){
   const known=options.getEntry(result.baseEntry.slug);
   if(!known||typeof result.baseEntry.updatedAt!=='string')throw new Error(I18n.t('Der Zielartikel konnte nicht sicher geladen werden.'));
   session.original=clone(result.baseEntry);
  }
  const draft=result.draft?validateDraft(result.draft,{slug:session.original?.slug||null,image:session.original?.image||''}):null;
  if(draft&&!session.original&&options.getEntry(draft.slug))throw new Error(I18n.t('Dieser Artikel existiert bereits. Öffne ihn zum Bearbeiten.'));
  session.messages.push({role:'user',content:instruction},{role:'assistant',content:result.message});
  if(draft){session.draft=draft;session.version='draft'}
  session.input='';session.status=draft?I18n.t('Entwurf bereit. Prüfe die Vorschau oder beschreibe weitere Änderungen.'):I18n.t('Antworte auf die Rückfrage, damit ich den Entwurf vervollständigen kann.');
 }catch(error){if(session.requestId===requestId)session.status=error.message}
 finally{session.busy=false;if(active===session&&canEdit()){render();$('#ai-messages').scrollTop=$('#ai-messages').scrollHeight;if(dialog.open&&['ai-instruction','ai-send'].includes(document.activeElement.id))$('#ai-instruction').focus({preventScroll:true})}}
}
async function publish(){
 const session=active;if(!session?.draft||session.busy||!canEdit())return;
 session.busy=true;session.status=I18n.t('Änderungen werden veröffentlicht …');render();
 try{
  const before=clone(session.original);
  const draft=validateDraft(session.draft,{slug:before?.slug||null,image:before?.image||''});
  const saved=await options.save(draft,!!before,before?.updatedAt||null);
  if(!canEdit())return;
  sessions.delete(sessionKey(before));session.original=clone(saved);session.draft=null;
  session.undo=before?{before,after:clone(saved)}:null;session.version='draft';
  session.status=I18n.t('Artikel veröffentlicht. Du kannst direkt die nächste Änderung beschreiben.');
  sessions.set(saved.slug,session);options.onSave(saved);
 }catch(error){session.status=I18n.t('Speichern fehlgeschlagen: ')+error.message}
 finally{session.busy=false;if(active===session&&canEdit())render()}
}
async function undo(){
 const session=active;if(!session?.undo||session.busy||!canEdit())return;
 session.busy=true;session.status=I18n.t('Vorheriger Stand wird wiederhergestellt …');render();
 try{
  const saved=await options.save(session.undo.before,true,session.undo.after.updatedAt);
  if(!canEdit())return;
  session.original=clone(saved);session.draft=null;session.undo=null;session.messages=[];session.status=I18n.t('Vorheriger Artikelstand wiederhergestellt.');options.onSave(saved);
 }catch(error){session.status=I18n.t('Wiederherstellen fehlgeschlagen: ')+error.message}
 finally{session.busy=false;if(active===session&&canEdit())render()}
}
