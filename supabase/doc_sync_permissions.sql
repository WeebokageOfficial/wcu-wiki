-- Run once in the Supabase SQL Editor as the project owner. Safe to rerun.
-- Does not change public/admin RLS policies, images or article data.
begin;
-- Server-side Google Docs sync: RLS bypass does not replace SQL grants.
grant usage on schema public to service_role;
grant select, insert, update on public.wiki_entries to service_role;
commit;
