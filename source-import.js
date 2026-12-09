// Admin-only import operation. Public browsing still reads PostgreSQL exclusively.
const sorted = value => Array.isArray(value) ? value.map(sorted) : value && typeof value==='object'
  ? Object.fromEntries(Object.keys(value).sort().map(key=>[key,sorted(value[key])])) : value;
const sameText = (store,a,b) => {
  const left=store.toRow(a),right=store.toRow(b);
  delete left.image_url;delete right.image_url;
  return JSON.stringify(sorted(left))===JSON.stringify(sorted(right));
};
const placeholder = url => !url || /^https:\/\/placehold\.co\//.test(url);
async function readJson(path){const response=await fetch(new URL(path,import.meta.url));if(!response.ok)throw new Error(`Quelldatei nicht erreichbar (${response.status}): ${path}`);return response.json()}
export async function importSourceLibrary(client,store,onProgress=()=>{}){
  const [pack,legacy,current]=await Promise.all([
    readJson('./content/source-library.json'),readJson('./content/legacy-seed.json'),store.list(client)
  ]);
  const bySlug=new Map(current.map(entry=>[entry.slug,entry]));
  const baselines=new Map(legacy.map(entry=>[entry.slug,entry]));
  const result={inserted:0,updated:0,unchanged:0,skipped:[],images:0,errors:[]};
  const eligible=new Set();
  for(const [index,entry] of pack.entries.entries()){
    onProgress({done:index,total:pack.entries.length,title:entry.title});
    const existing=bySlug.get(entry.slug);
    try{
      if(existing && sameText(store,existing,entry)){
        result.unchanged++;eligible.add(entry.slug);continue;
      }
      if(existing && (!baselines.has(entry.slug)||!sameText(store,existing,baselines.get(entry.slug)))){
        result.skipped.push(entry.slug);continue;
      }
      const next={...entry,image:existing&&!placeholder(existing.image)?existing.image:entry.image};
      let saved;
      if(existing){
        // Do not race a manual edit made after this import read the row.
        const {data,error}=await client.from('wiki_entries').update(store.toRow(next))
          .eq('slug',entry.slug).eq('updated_at',existing.updatedAt).select('*').single();
        if(error)throw error;saved=store.fromRow(data);result.updated++;
      }else{saved=await store.save(client,next);result.inserted++}
      bySlug.set(entry.slug,saved);eligible.add(entry.slug);
    }catch(error){result.errors.push({slug:entry.slug,message:error.message})}
  }
  for(const image of pack.images){
    const entry=bySlug.get(image.entrySlug),source=pack.entries.find(e=>e.slug===image.entrySlug);
    if(!entry||!eligible.has(entry.slug))continue;
    // Preserve images already uploaded by the admin, including the result of earlier runs.
    if(!placeholder(entry.image)&&entry.image!==source.image)continue;
    onProgress({done:pack.entries.length,total:pack.entries.length,title:'Cover: '+entry.title});
    try{
      const response=await fetch(new URL('./'+image.asset,import.meta.url));
      if(!response.ok)throw new Error('Coverdatei konnte nicht geladen werden.');
      const file=new File([await response.blob()],image.storagePath.split('/').pop(),{type:image.mimeType});
      await store.upload(client,entry,file);result.images++;
    }catch(error){result.errors.push({slug:entry.slug,message:'Cover: '+error.message})}
  }
  onProgress({done:pack.entries.length,total:pack.entries.length,title:'Fertig'});
  return result;
}
