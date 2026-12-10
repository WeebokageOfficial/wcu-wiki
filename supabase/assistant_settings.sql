-- Run after schema.sql on an existing installation. Safe to repeat.
begin;
create table if not exists public.wiki_assistant_settings (
 character text primary key check (character in ('miku','teto')),
 sprite_url text not null default '' check (sprite_url='' or sprite_url ~ '^https://'),
 updated_at timestamptz not null default now()
);
alter table public.wiki_assistant_settings enable row level security;
revoke all on public.wiki_assistant_settings from anon, authenticated;
grant select on public.wiki_assistant_settings to anon, authenticated;
grant insert, update, delete on public.wiki_assistant_settings to authenticated;
drop policy if exists assistant_settings_read on public.wiki_assistant_settings;
create policy assistant_settings_read on public.wiki_assistant_settings for select to anon,authenticated using (true);
drop policy if exists assistant_settings_write on public.wiki_assistant_settings;
create policy assistant_settings_write on public.wiki_assistant_settings for all to authenticated using ((select public.is_wiki_admin())) with check ((select public.is_wiki_admin()));
drop trigger if exists assistant_settings_stamp on public.wiki_assistant_settings;
create trigger assistant_settings_stamp before update on public.wiki_assistant_settings for each row execute function public.wiki_entries_stamp_update();
insert into public.wiki_assistant_settings(character) values ('miku'),('teto') on conflict do nothing;
insert into storage.buckets (id,name,public,file_size_limit,allowed_mime_types)
values ('wcu-assistant-sprites','wcu-assistant-sprites',true,6291456,array['image/jpeg','image/png','image/webp','image/gif','image/avif'])
on conflict (id) do update set public=true,file_size_limit=excluded.file_size_limit,allowed_mime_types=excluded.allowed_mime_types;
-- Storage directories are virtual; the first upload creates the category prefix.
-- Never INSERT object metadata directly: file bytes must go through the Storage API.
drop policy if exists wcu_sprites_read on storage.objects;
create policy wcu_sprites_read on storage.objects for select to anon, authenticated using (bucket_id = 'wcu-assistant-sprites');
drop policy if exists wcu_sprites_insert on storage.objects;
create policy wcu_sprites_insert on storage.objects for insert to authenticated
 with check (bucket_id = 'wcu-assistant-sprites' and (select public.is_wiki_admin()) and name ~ '^(miku|teto)/sprite\.(jpg|jpeg|png|webp|gif|avif)$');
drop policy if exists wcu_sprites_update on storage.objects;
create policy wcu_sprites_update on storage.objects for update to authenticated
 using (bucket_id = 'wcu-assistant-sprites' and (select public.is_wiki_admin()))
 with check (bucket_id = 'wcu-assistant-sprites' and (select public.is_wiki_admin()) and name ~ '^(miku|teto)/sprite\.(jpg|jpeg|png|webp|gif|avif)$');
drop policy if exists wcu_sprites_delete on storage.objects;
create policy wcu_sprites_delete on storage.objects for delete to authenticated using (bucket_id = 'wcu-assistant-sprites' and (select public.is_wiki_admin()));
-- Restrictive guards prevent unrelated pre-existing broad Storage policies from
-- granting writes to this bucket. Other buckets keep their existing policies.
drop policy if exists wcu_sprites_insert_guard on storage.objects;
create policy wcu_sprites_insert_guard on storage.objects as restrictive for insert to anon, authenticated
 with check (bucket_id <> 'wcu-assistant-sprites' or ((select public.is_wiki_admin()) and name ~ '^(miku|teto)/sprite\.(jpg|jpeg|png|webp|gif|avif)$'));
drop policy if exists wcu_sprites_update_guard on storage.objects;
create policy wcu_sprites_update_guard on storage.objects as restrictive for update to anon, authenticated
 using (bucket_id <> 'wcu-assistant-sprites' or (select public.is_wiki_admin()))
 with check (bucket_id <> 'wcu-assistant-sprites' or ((select public.is_wiki_admin()) and name ~ '^(miku|teto)/sprite\.(jpg|jpeg|png|webp|gif|avif)$'));
drop policy if exists wcu_sprites_delete_guard on storage.objects;
create policy wcu_sprites_delete_guard on storage.objects as restrictive for delete to anon, authenticated
 using (bucket_id <> 'wcu-assistant-sprites' or (select public.is_wiki_admin()));
commit;
