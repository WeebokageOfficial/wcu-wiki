'use strict';
// Database/storage boundary. The view model retains its original field names.
const WikiStore = (() => {
  const ADMIN_EMAIL = 'weegepie420@gmail.com';
  const BUCKET = 'wcu-images';
  const MIME_EXTENSIONS = {'image/jpeg':'jpg','image/png':'png','image/webp':'webp','image/gif':'gif','image/avif':'avif'};
  const MAX_IMAGE_BYTES = 6 * 1024 * 1024;
  function fromRow(row) {
    return {id:row.id,slug:row.slug,title:row.title,aliases:row.aliases || [],category:row.category,
      stories:row.stories || [],universeCode:row.universe_code || '',subtitle:row.subtitle || '',
      image:row.image_url || '',infobox:row.infobox || {},summary:row.summary || '',
      sections:row.sections || [],updatedAt:row.updated_at};
  }
  function toRow(entry) {
    return {slug:entry.slug,title:entry.title,aliases:entry.aliases,category:entry.category,
      stories:entry.stories,universe_code:entry.universeCode,subtitle:entry.subtitle,
      image_url:entry.image || '',infobox:entry.infobox,summary:entry.summary,sections:entry.sections};
  }
  function isAdmin(user) {
    return user?.email === ADMIN_EMAIL && !!user.email_confirmed_at &&
      (user.app_metadata?.providers || [user.app_metadata?.provider]).includes('google');
  }
  async function list(client) {
    const entries = [];
    for (let offset=0;;offset+=500) {
      const {data,error} = await client.from('wiki_entries').select('*').order('slug').range(offset,offset+499);
      if(error) throw error;
      entries.push(...data.map(fromRow));
      if(data.length < 500) return entries;
    }
  }
  async function save(client,entry,existing=false,expectedUpdatedAt=null) {
    let query = existing
      ? client.from('wiki_entries').update(toRow(entry)).eq('slug',entry.slug)
      : client.from('wiki_entries').insert(toRow(entry));
    if(existing&&expectedUpdatedAt)query=query.eq('updated_at',expectedUpdatedAt);
    const {data,error} = await query.select('*').single();
    if(error){if(expectedUpdatedAt&&error.code==='PGRST116')throw new Error(I18n.t('Der Artikel wurde inzwischen geändert. Bitte den aktuellen Stand neu laden.'));throw error;}
    return fromRow(data);
  }
  async function remove(client,slug) {
    const {data,error} = await client.from('wiki_entries').delete().eq('slug',slug).select('slug');
    if(error) throw error;
    if(!data.length) throw new Error(I18n.t('Artikel wurde nicht gelöscht. Bitte Anmeldung und Rechte prüfen.'));
  }
  function validateImage(file) {
    if(!file || !MIME_EXTENSIONS[file.type]) throw new Error(I18n.t('Bitte JPEG, PNG, WebP, GIF oder AVIF wählen.'));
    if(file.size===0 || file.size>MAX_IMAGE_BYTES) throw new Error(I18n.t('Das Bild muss zwischen 1 Byte und 6 MB groß sein.'));
    return MIME_EXTENSIONS[file.type];
  }
  async function upload(client,entry,file) {
    const extension=validateImage(file);
    if(!/^(character|location|lore|term)$/.test(entry.category) || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(entry.slug)) throw new Error(I18n.t('Bitte zuerst einen gültigen Artikel speichern.'));
    const path=`${entry.category}/${entry.slug}.${extension}`;
    const bucket=client.storage.from(BUCKET);
    const {error}=await bucket.upload(path,file,{upsert:true,contentType:file.type,cacheControl:'0'});
    if(error) throw error;
    const {data:{publicUrl}}=bucket.getPublicUrl(path);
    const image=publicUrl+'?v='+crypto.randomUUID();
    // Update only the image: uploading must not overwrite unsaved or concurrent text edits.
    const result=await client.from('wiki_entries').update({image_url:image}).eq('slug',entry.slug).select('*').single();
    if(result.error) throw new Error(I18n.t('Bild hochgeladen, aber Bildadresse nicht gespeichert: ')+result.error.message);
    return fromRow(result.data);
  }
  async function seed(client) {
    const {WCU_WIKI_PAGES}=await import('./seed-data.js');
    const rows=WCU_WIKI_PAGES.map(toRow);
    // Repeated clicks never overwrite live edits or resurrect static entries during ordinary loads.
    const {data,error}=await client.from('wiki_entries').upsert(rows,{onConflict:'slug',ignoreDuplicates:true}).select('slug');
    if(error) throw error;
    return data.length;
  }
  return {fromRow,toRow,isAdmin,list,save,remove,upload,validateImage,seed};
})();
