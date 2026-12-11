// Shared by the browser and the Edge Function; no secrets or provider credentials.
export const STORY_IDS=['curse-of-isekai','miku-reborn','belong-to-you','genocide-of-rohans','spinoffs','becoming-you','possessed-mind','the-usurper'];
const text={type:'string'};
const object=properties=>({type:'object',properties,required:Object.keys(properties),additionalProperties:false});
export const DRAFT_SCHEMA=object({
 message:text,
 draft:{anyOf:[{type:'null'},object({
  slug:text,title:text,subtitle:text,category:{type:'string',enum:['character','location','lore','term']},
  stories:{type:'array',items:{type:'string',enum:STORY_IDS}},universeCode:text,
  aliases:{type:'array',items:text},summary:text,
  infobox:{type:'array',items:object({key:text,value:text})},
  sections:{type:'array',items:object({heading:text,content:text})}
 })]}
});
function fail(message){throw new Error(message)}
function string(value,name,max,required=false){
 if(typeof value!=='string'||value.length>max||(required&&!value.trim()))fail(`Ungültiges Feld: ${name}.`);
 return value.trim();
}
export function validateDraft(input,{slug=null,image=''}={}){
 if(!input||typeof input!=='object'||Array.isArray(input))fail('Kein gültiger Artikelentwurf.');
 const entry={
  slug:string(input.slug,'URL-Kürzel',120,true),title:string(input.title,'Titel',160,true),
  subtitle:string(input.subtitle,'Untertitel',300),category:input.category,
  universeCode:string(input.universeCode,'Realität',100),summary:string(input.summary,'Zusammenfassung',10000,true),
  image,stories:input.stories,aliases:input.aliases,infobox:{},sections:[]
 };
 if(!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(entry.slug)||(slug&&entry.slug!==slug))fail('Das URL-Kürzel bestehender Artikel darf nicht geändert werden.');
 if(!['character','location','lore','term'].includes(entry.category))fail('Ungültige Kategorie.');
 if(!Array.isArray(entry.stories)||!entry.stories.length||entry.stories.length>STORY_IDS.length||entry.stories.some(s=>!STORY_IDS.includes(s)))fail('Bitte eine gültige Geschichte auswählen.');
 entry.stories=[...new Set(entry.stories)];
 if(!Array.isArray(entry.aliases)||entry.aliases.length>50)fail('Ungültige Aliase.');
 entry.aliases=[...new Set(entry.aliases.map(a=>string(a,'Alias',160,true)))];
 if(!input.infobox||typeof input.infobox!=='object')fail('Ungültige Infobox.');
 const pairs=Array.isArray(input.infobox)?input.infobox:Object.entries(input.infobox||{}).map(([key,value])=>({key,value}));
 if(pairs.length>50)fail('Die Infobox ist zu groß.');
 for(const pair of pairs){
  const key=string(pair?.key,'Infobox-Bezeichnung',120,true),value=string(pair?.value,'Infobox-Wert',2000);
  if(['__proto__','prototype','constructor'].includes(key)||Object.hasOwn(entry.infobox,key))fail('Ungültige oder doppelte Infobox-Bezeichnung.');
  Object.defineProperty(entry.infobox,key,{value,enumerable:true,writable:true,configurable:true});
 }
 if(!Array.isArray(input.sections)||!input.sections.length||input.sections.length>60)fail('Bitte vollständige Artikelabschnitte angeben.');
 entry.sections=input.sections.map(s=>({heading:string(s?.heading,'Überschrift',200,true),content:string(s?.content,'Abschnitt',30000,true)}));
 if(JSON.stringify(entry).length>120000)fail('Der Artikelentwurf ist zu groß.');
 return entry;
}
export function diffDraft(before,after){
 const fields=[['title','Titel'],['subtitle','Untertitel'],['category','Kategorie'],['stories','Geschichten'],['universeCode','Realität'],['aliases','Aliase'],['summary','Zusammenfassung'],['infobox','Infobox'],['sections','Artikeltext']];
 return fields.filter(([key])=>JSON.stringify(before?.[key])!==JSON.stringify(after?.[key])).map(([key,label])=>({key,label}));
}
