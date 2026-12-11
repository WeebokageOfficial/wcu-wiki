# AI-powered WCU Master Doc sync

Write your master document freely. `Code.gs` reads the entire selected Google Docs tab with `body.getText()`, asks Gemini to inventory subjects with source evidence and then generate articles in batches, validates every entry, then sends one atomic text-only Supabase upsert. No headings, markers, metadata blocks or JSON arrays are required in your document.

## Setup / upgrade

1. In your master Google Doc, choose **Extensions → Apps Script**. Replace the entire old `Code.gs` with this folder's `Code.gs` and save.
2. In **Project Settings → Script properties**, keep `SUPABASE_SERVICE_ROLE_KEY` and add **`GEMINI_API_KEY`** from Google AI Studio. `SUPABASE_URL` is optional; the default is `https://rdngnlxqphidchfhhgrb.supabase.co`.
3. Keep secrets out of the Doc, website, repository and chat. The Supabase key must be a private service_role JWT or `sb_secret_...` server key, never the public publishable/anon key. Trusted editors of the bound document/script can access its properties. Server keys bypass RLS.
4. Open your master tab and reload the Doc. Choose **WCU Wiki → Validate / Preview** to extract and validate without changing Supabase. This DOES call Gemini and uses its API quota. It lists proposed categories and slugs and flags entries without story tags; it is not a full article review screen.
5. Choose **Sync Now** for the first live sync. Authorize the requested Google document and external-request permissions. No web-app deployment, Edge Function or new database migration is needed.
6. Choose **Enable 15-minute sync** once from the intended master tab. This saves `WCU_DOCUMENT_ID` / `WCU_TAB_ID` and creates one trigger for your Google account. Existing triggers calling `syncOnSchedule` continue working after replacing the code. Enable again only to rebind the document/tab or replace your own duplicate triggers. Unrelated triggers remain intact.

## Menu behavior

- **Sync Now:** syncs changed text; unchanged text is skipped.
- **Force Full Sync:** re-extracts and upserts even when text is unchanged. Use after changing extraction instructions or repairing website text that should match the Doc.
- **Validate / Preview:** calls Gemini and validates all entries, lists their categories/slugs and flags missing story tags, but makes no Supabase request and changes no saved hash. A later sync extracts again; AI output can vary.
- **Check document source:** shows the document/tab IDs, character count and first 500 characters locally in a dialog. Makes no API calls and does not log document text. Use this when Gemini returns zero entries; other tabs, linked documents and image text are not read.
- **Enable 15-minute sync:** validates nonempty text and credentials locally, saves the tab binding, installs an approximately 15-minute trigger. It does not call either API immediately.
- **Disable automatic sync:** removes only your scheduled WCU sync triggers. Manual sync and existing articles remain available.

Scheduled runs open the saved document/tab even when the Doc is closed. Other tabs, comments and embedded image content are not read. Text in the entire selected tab is sent to Gemini; there is no excluded notes region anymore. Delete obsolete template examples/markers if you no longer want them treated as source material.

## Writing freely

See `DOCUMENT_TEMPLATE.md` for optional writing guidance. Natural paragraphs, headings and lists are fine. State story names and distinguish people with similar names. Unknown story affiliations use an empty stories array, unknown universe codes use an empty string, and unsupported infobox facts are omitted. The model translates the article presentation into English without adding external facts.

Supported story IDs: `curse-of-isekai`, `miku-reborn`, `belong-to-you`, `genocide-of-rohans`, `spinoffs`, `becoming-you`, `possessed-mind`, `the-usurper`. Categories: `lore`, `character`, `location`, `term`.

Gemini is instructed to merge the same entity across stories and extract stated aliases for automatic links. Semantic correctness and consistent naming remain AI limitations: validate important results in the wiki. Different canonical names can generate different slugs on later runs, leaving old entries behind. Existing entries are matched strictly by slug; there is no fuzzy identity reconciliation.

## Data protection and failures

The exact upsert allowlist is `slug,title,aliases,category,stories,universe_code,subtitle,infobox,summary,sections`. `image_url`, `id`, and `updated_at` are never submitted. A second allowlist immediately before POST protects against accidental additional fields. Existing cover images and UUIDs remain untouched; new entries use database defaults. The database stamps `updated_at` itself.

The Doc is authoritative for article text. Website manual/AI text edits can be replaced at the next successful changed-document or forced sync. Missing entries are never deleted. All rows must validate before one bulk POST. Empty extraction, duplicate slugs, invalid fields, blocked/truncated Gemini output, non-2xx responses and network errors stop the sync. No partial chunk writes are performed. Requests over 4 MB are rejected; very large documents can also exceed Gemini output limits or Apps Script execution time. Shorten the master tab if extraction is consistently incomplete; text is never silently truncated.

A script lock prevents overlapping preview/sync/trigger setup. MD5 of the exact document text is stored in `WCU_LAST_DOC_HASH` only after Supabase returns HTTP 200–299, together with the document/tab binding. Identical text from a different tab is not skipped. Failed requests and previews never advance this hash. Subsequent scheduled runs retry changed text. MD5 is used for change detection, not security. Formatting-only changes do not change `body.getText()`.

Success/failure status is recorded in `WCU_LAST_SYNC_AT`, `WCU_LAST_SYNC_COUNT`, `WCU_LAST_SYNC_ERROR`, and `WCU_LAST_SYNC_ERROR_AT`. Inspect **Apps Script → Executions** for scheduled failures. Provider bodies, document text and keys are not deliberately logged or included in errors. The model endpoint contains the API key as required, so keep script execution/request access restricted.

## Gemini API contract

Uses the requested `gemini-2.5-flash:generateContent` endpoint, `systemInstruction`, `responseMimeType: application/json`, and `responseSchema`. Inventory calls return strict subject records with source evidence; article calls return a strict array of article records. For the OpenAPI-style response schema, infobox dictionaries travel as `[{key,value}]` pairs, then are converted and validated as the exact JSON object required by `wiki_entries`. Only a completed `STOP` candidate is accepted. No automatic model fallback is used; API model availability/quota errors are reported without advancing the hash.

References: [Gemini structured outputs](https://ai.google.dev/gemini-api/docs/structured-output), [Apps Script digest](https://developers.google.com/apps-script/reference/utilities/utilities#computedigestalgorithm,-value), [PostgREST upsert](https://docs.postgrest.org/en/stable/references/api/tables_views.html#upsert).

## Verification

`tests/test_google_doc_sync.py` executes the actual Code.gs with Google/Gemini service doubles in Chromium and verifies repeated upserts against the project's schema in PostgreSQL (PGlite). No live provider calls or private credentials are used.

## HTTP 403 / PostgreSQL 42501

The role may lack SQL grants even with a valid server key. Run `supabase/doc_sync_permissions.sql` once in your Supabase project's SQL Editor. It grants only schema usage plus SELECT/INSERT/UPDATE on wiki_entries to service_role; it does not change browser access or RLS. Then retry Sync Now. If the error persists, confirm the key and project URL belong to the same project and inspect Supabase API logs for the denied object. Never paste the private key into chat.

## Classification and completeness

Extraction uses a source-backed checklist rather than two free-form full-article passes:

1. Split source text into passages of at most 10,000 characters, with 500-character overlap. Every source character is preserved.
2. Ask Gemini for an inventory of subjects in each passage, including a literal source quote for each. Reject invalid categories/slugs, ungrounded quotes and category conflicts. Merge repeat slugs across passages.
3. Generate at most eight articles per call. Each call receives the full original document plus its target checklist. It must preserve every target slug/category. Detailed facts should go into sections rather than being compressed into the summary.
4. Check that every inventoried subject has exactly one valid article before the single atomic Supabase upsert. Missing/reclassified articles stop the entire sync; the hash stays unchanged.

This prevents silent loss between the inventory and article generation. It does NOT prove that Gemini inventoried every possible subject or retained every fact. Review the categorized preview and important article content. Inventory can still use inconsistent slugs for a subject across passages; existing duplicate/incorrect database rows are never automatically deleted.

Named stories, projects, arcs, organizations, powers, artifacts and worldbuilding concepts are `lore`; people and distinct universe variants are `character`; named worlds/places are `location`; remaining defined vocabulary is `term`. A story and a character sharing its name need separate entries. For example, when present in the source, The Usurper: A Curse of Isekai Story is lore, while Grace-4020 is a character. The Usurper now has its own `the-usurper` story-filter ID in the website, Apps Script and shared AI editor schema. Other unlisted projects use an explicitly related parent tag or an empty array.

The preview marks entries with no story affiliation as `[no story tag]`. Such entries are visible in the wiki's unfiltered **All** archive but excluded from a specific story filter. This is different from a missing database entry; never invent a story affiliation just to make a filtered view display it.

Calls per extraction: one inventory call per passage plus one article call per eight subjects. Preview costs the same extraction work as sync. Unchanged scheduled runs still make no API calls. The script limits the inventory to 300 subjects and checks a four-minute budget between requests. A single slow provider request can exceed that budget; Google Apps Script also has its own execution timeout. If the task cannot fit, no Supabase write/hash update occurs; reduce the master tab size. There is no background job resume or partial publication.

After replacing Code.gs, choose **Force Full Sync** to apply the new pipeline even if document text is unchanged.
