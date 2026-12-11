-- WCU Wiki migration. Run in Supabase SQL Editor as the project owner.
-- Safe to rerun. Latest access rule: weegepie420@gmail.com ONLY (two e's).
begin;

create or replace function public.is_wiki_admin()
returns boolean language sql stable security invoker set search_path = '' as $$
 select coalesce(
   (auth.jwt() ->> 'email') = 'weegepie420@gmail.com'
   and (auth.jwt() -> 'app_metadata' -> 'providers') ? 'google', false
 );
$$;
revoke all on function public.is_wiki_admin() from public;
grant execute on function public.is_wiki_admin() to anon, authenticated;

create or replace function public.wiki_sections_valid(value jsonb)
returns boolean language sql immutable set search_path = '' as $$
 select case when jsonb_typeof(value) = 'array' then not exists (
  select 1 from jsonb_array_elements(value) section
  where jsonb_typeof(section) <> 'object'
    or not (section ?& array['heading','content'])
    or jsonb_typeof(section->'heading') <> 'string'
    or jsonb_typeof(section->'content') <> 'string'
    or length(trim(section->>'heading')) = 0
 ) else false end;
$$;

create table if not exists public.wiki_entries (
 id uuid primary key default gen_random_uuid(),
 slug text not null unique check (length(slug) <= 120 and slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
 title text not null check (length(trim(title)) between 1 and 160),
 aliases text[] not null default '{}',
 category text not null check (category in ('lore','character','location','term')),
 stories text[] not null default '{}',
 universe_code text not null default '',
 subtitle text not null default '',
 image_url text not null default '' check (image_url = '' or image_url ~ '^https://'),
 infobox jsonb not null default '{}'::jsonb check (jsonb_typeof(infobox) = 'object'),
 summary text not null default '',
 sections jsonb not null default '[]'::jsonb check (public.wiki_sections_valid(sections)),
 updated_at timestamptz not null default now()
);
create index if not exists wiki_entries_story_index on public.wiki_entries using gin (stories);
create index if not exists wiki_entries_category_index on public.wiki_entries (category);
alter table public.wiki_entries enable row level security;
revoke all on public.wiki_entries from anon, authenticated;
grant select on public.wiki_entries to anon, authenticated;
grant insert, update, delete on public.wiki_entries to authenticated;
-- Server-side Google Docs sync: RLS bypass does not replace SQL grants.
grant usage on schema public to service_role;
grant select, insert, update on public.wiki_entries to service_role;


drop policy if exists wiki_entries_read on public.wiki_entries;
create policy wiki_entries_read on public.wiki_entries for select to anon, authenticated using (true);
drop policy if exists wiki_entries_insert on public.wiki_entries;
create policy wiki_entries_insert on public.wiki_entries for insert to authenticated with check ((select public.is_wiki_admin()));
drop policy if exists wiki_entries_update on public.wiki_entries;
create policy wiki_entries_update on public.wiki_entries for update to authenticated using ((select public.is_wiki_admin())) with check ((select public.is_wiki_admin()));
drop policy if exists wiki_entries_delete on public.wiki_entries;
create policy wiki_entries_delete on public.wiki_entries for delete to authenticated using ((select public.is_wiki_admin()));

-- Preserve existing edits from the previous JSON-based schema, when present.
-- Existing rows in wiki_entries always win on a repeated migration.
do $$
begin
 if to_regclass('public.wiki_pages') is not null then
  execute $migration$
   insert into public.wiki_entries (slug,title,aliases,category,stories,universe_code,subtitle,image_url,infobox,summary,sections,updated_at)
   select slug,content->>'title',
    array(select jsonb_array_elements_text(coalesce(content->'aliases','[]'::jsonb))),
    content->>'category',array(select jsonb_array_elements_text(coalesce(content->'stories','[]'::jsonb))),
    coalesce(content->>'universeCode',''),coalesce(content->>'subtitle',''),coalesce(content->>'image',''),
    coalesce(content->'infobox','{}'::jsonb),coalesce(content->>'summary',''),coalesce(content->'sections','[]'::jsonb),updated_at
   from public.wiki_pages on conflict (slug) do nothing
  $migration$;
  execute 'revoke all on public.wiki_pages from anon, authenticated';
 end if;
 -- Retain the old allowlist as historical data, but revoke all browser access.
 if to_regclass('public.wiki_admins') is not null then
  execute 'revoke all on public.wiki_admins from anon, authenticated';
 end if;
end;
$$;

create or replace function public.wiki_entries_stamp_update()
returns trigger language plpgsql set search_path = '' as $$
begin
 new.updated_at = clock_timestamp();
 return new;
end;
$$;
drop trigger if exists wiki_entries_stamp_update on public.wiki_entries;
create trigger wiki_entries_stamp_update before insert or update on public.wiki_entries for each row execute function public.wiki_entries_stamp_update();

insert into storage.buckets (id,name,public,file_size_limit,allowed_mime_types)
values ('wcu-images','wcu-images',true,6291456,array['image/jpeg','image/png','image/webp','image/gif','image/avif'])
on conflict (id) do update set public=true,file_size_limit=excluded.file_size_limit,allowed_mime_types=excluded.allowed_mime_types;
-- Storage directories are virtual; the first upload creates the category prefix.
-- Never INSERT object metadata directly: file bytes must go through the Storage API.
drop policy if exists wcu_images_read on storage.objects;
create policy wcu_images_read on storage.objects for select to anon, authenticated using (bucket_id = 'wcu-images');
drop policy if exists wcu_images_insert on storage.objects;
create policy wcu_images_insert on storage.objects for insert to authenticated
 with check (bucket_id = 'wcu-images' and (select public.is_wiki_admin()) and name ~ '^(character|location|lore|term)/[a-z0-9]+(-[a-z0-9]+)*\.(jpg|jpeg|png|webp|gif|avif)$');
drop policy if exists wcu_images_update on storage.objects;
create policy wcu_images_update on storage.objects for update to authenticated
 using (bucket_id = 'wcu-images' and (select public.is_wiki_admin()))
 with check (bucket_id = 'wcu-images' and (select public.is_wiki_admin()) and name ~ '^(character|location|lore|term)/[a-z0-9]+(-[a-z0-9]+)*\.(jpg|jpeg|png|webp|gif|avif)$');
drop policy if exists wcu_images_delete on storage.objects;
create policy wcu_images_delete on storage.objects for delete to authenticated using (bucket_id = 'wcu-images' and (select public.is_wiki_admin()));
-- Restrictive guards prevent unrelated pre-existing broad Storage policies from
-- granting writes to this bucket. Other buckets keep their existing policies.
drop policy if exists wcu_images_insert_guard on storage.objects;
create policy wcu_images_insert_guard on storage.objects as restrictive for insert to anon, authenticated
 with check (bucket_id <> 'wcu-images' or ((select public.is_wiki_admin()) and name ~ '^(character|location|lore|term)/[a-z0-9]+(-[a-z0-9]+)*\.(jpg|jpeg|png|webp|gif|avif)$'));
drop policy if exists wcu_images_update_guard on storage.objects;
create policy wcu_images_update_guard on storage.objects as restrictive for update to anon, authenticated
 using (bucket_id <> 'wcu-images' or (select public.is_wiki_admin()))
 with check (bucket_id <> 'wcu-images' or ((select public.is_wiki_admin()) and name ~ '^(character|location|lore|term)/[a-z0-9]+(-[a-z0-9]+)*\.(jpg|jpeg|png|webp|gif|avif)$'));
drop policy if exists wcu_images_delete_guard on storage.objects;
create policy wcu_images_delete_guard on storage.objects as restrictive for delete to anon, authenticated
 using (bucket_id <> 'wcu-images' or (select public.is_wiki_admin()));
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
