# WCU Master Google Doc sync

`Code.gs` is a complete container-bound Google Apps Script, independent of the website's JavaScript. It was checked against `supabase/schema.sql`, the 102 source entries in `supabase/import_sources.sql`, and the frontend's article validation limits.

## Install once

1. Open the **master tab** of your WCU Master Google Doc. Choose **Extensions → Apps Script**, replace `Code.gs` with the full contents of this folder's `Code.gs`, and save. Use the V8 runtime (the current Apps Script default).
2. In **Apps Script → Project Settings → Script properties**, add:

   | Property | Value |
   | --- | --- |
   | `SUPABASE_URL` | `https://rdngnlxqphidchfhhgrb.supabase.co` |
   | `SUPABASE_SERVICE_ROLE_KEY` | Your private **service_role JWT** from Supabase; a current `sb_secret_...` server key also works. |

   Never use the website's `sb_publishable_...` key here. A legacy `service_role` JWT is sent in both `apikey` and `Authorization: Bearer …`; an `sb_secret_...` key goes in `apikey` only because it is not a JWT. No key belongs in the Doc text, website files or Git. These server keys bypass RLS; keep edit access to the bound Doc/script limited to trusted people, who can access its script properties.
3. Format your intended master content according to `DOCUMENT_TEMPLATE.md`. It contains two real entries taken from the project's source import, rather than invented example lore. Replace/update those examples with your own complete entries before syncing; copying the examples verbatim will upsert their source-import text.
4. Reload the Doc. **WCU Wiki → Validate / Preview** checks every article without contacting Supabase and lists the slugs that would be synced.
5. Choose **WCU Wiki → Enable 15-minute sync** and authorize Google’s requested access. This records the current document ID and tab ID, validates the configuration/content, and installs one clock trigger for the installing account. Enable this once, using the account that should own scheduled runs. Only duplicate WCU sync triggers belonging to that account are replaced; unrelated triggers remain intact.
6. Choose **WCU Wiki → Sync Now** for the first immediate sync. Afterward the clock trigger runs approximately every 15 minutes, including when the Doc is closed. **Disable automatic sync** removes your scheduled WCU trigger and leaves manual sync available.

No new Supabase migration, Edge Function, Google web-app deployment, or Gemini key is needed. The existing `wiki_entries` table and enabled Supabase Data API are required. The script does not read or write Storage.

## Exact document format

Copy `DOCUMENT_TEMPLATE.md` into the Doc as ordinary text. Either:

- Keep literal Markdown markers: `# Title` and `## Metadata`, etc.; or
- Remove the markers and apply Google Docs **Heading 1** / **Heading 2** to those same lines.

The parser accepts both approaches, including matching native styles plus markers. Do not mix conflicting heading levels. Do not wrap the sync region in a Google Docs table/code-block building block. The contents must be normal document paragraphs (lists are also supported in summary/article prose).

Use exactly one **normal-text**, standalone `WCU_SYNC_BEGIN` line and one `WCU_SYNC_END` line. Only the text between them is synced. You may keep a document title, notes or unrelated prose outside them. Keep all wiki entries in the selected master tab; this implementation does not merge multiple tabs.

Repeat this structure for every entry:

```markdown
# Article title

## Metadata
slug: lowercase-hyphenated-slug
aliases: ["Alias one", "Alias two"]
category: character
stories: ["curse-of-isekai"]
universe_code: Prime / Home-Dimension
subtitle: Short article description

## Infobox
Status: Alive
Occupation: Example occupation

## Summary
One or more paragraphs summarizing the article.

## Biography
Article prose. Each additional Heading 2 becomes another section.
```

Rules:

- **Heading 1:** article title, at most 160 characters. Each new Heading 1 ends the previous entry.
- **Required Heading 2 blocks:** `Metadata`, `Infobox`, `Summary`, once per entry. These reserved block names are case-insensitive. Keep the metadata block first. Do not translate their names or the metadata keys.
- **Other Heading 2 blocks:** article sections, at least one, up to 60. Each needs a unique, nonempty heading (up to 200 characters) and nonempty content (up to 30,000 characters). Native Heading 3–6 and Title/Subtitle styles are rejected inside the sync region.
- **Metadata:** all six keys are required, one `key: value` per paragraph/line. Keys are lowercase and case-sensitive. `aliases` and `stories` are one-line JSON arrays using straight double quotes. Use `aliases: []` for no aliases. `subtitle:` and `universe_code:` may be explicitly blank, which clears those fields. They allow 300 and 100 characters respectively. Aliases allow up to 50 nonempty, unique strings of at most 160 characters each.
- **Slug:** at most 120 characters, lowercase letters/digits with single separating hyphens; keep it stable once an entry exists. Duplicate slugs abort the whole sync. Renaming a slug creates a new entry and leaves the old one in Supabase.
- **Category:** exactly `character`, `location`, `lore`, or `term`.
- **Stories:** one or more distinct IDs from `curse-of-isekai`, `miku-reborn`, `belong-to-you`, `genocide-of-rohans`, `spinoffs`, `becoming-you`, `possessed-mind`. Use IDs, not display titles.
- **Infobox:** one `Label: Value` per paragraph/line. Labels can contain spaces. Only the first colon separates key/value, so values can contain URLs, times or other colons. Duplicate labels, empty values and unsafe object keys are rejected. Up to 50 properties, labels up to 120 characters and values up to 2,000. For no infobox properties, leave the block empty, retaining its heading.
- **Summary:** nonempty plain text, up to 10,000 characters. Paragraphs in prose are joined with blank lines; list items become plain-text bullet lines. Rich formatting, embedded images, and hyperlinks' formatting are not uploaded. Text itself, including pasted URL text, remains.
- Do not use Markdown `#` / `##` at the beginning of a prose line unless it is intentionally a structural heading. Unknown metadata keys (including `image_url`), unsupported elements in the sync region, invalid arrays and incomplete sections cause an error **before any HTTP request**.
- Each complete article is limited to 120,000 JSON characters, matching the editor's limit. The complete request is capped at 4 MB to keep one atomic bulk POST instead of partially successful batches.

A template cannot prevent all editing mistakes; this parser reports the offending paragraph/field and refuses to publish malformed documents.

## What changes in Supabase

The complete parsed document region is posted in **one transaction** to:

```text
https://rdngnlxqphidchfhhgrb.supabase.co/rest/v1/wiki_entries?on_conflict=slug&columns=slug,title,aliases,category,stories,universe_code,subtitle,infobox,summary,sections
```

With `Prefer: resolution=merge-duplicates,return=minimal`, matching slugs receive the Doc's complete text/metadata and new slugs are inserted. The body and column allowlist both exclude **`image_url`**, **`id`** and **`updated_at`**. Existing uploaded cover/portrait URLs are therefore untouched. New rows get the table's default empty image; the database trigger stamps `updated_at` automatically. Future/new columns are not reset by this script.

This is **one-way, Doc-authoritative sync**, unlike the initial source import's conditional seed corrections. It replaces the listed fields on matching slugs on each successful run, including changes made through the Admin Manager/AI editor since the last run. Keep the master Doc up to date if you edit those fields elsewhere. Entries absent from the Doc are **not deleted**. No image bytes or Storage objects are touched.

Overlapping executions in the same bound script are prevented with a script lock. HTTP failures are surfaced without logging secrets, headers, raw provider errors or article payloads. Script properties `WCU_LAST_SYNC_AT`, `WCU_LAST_SYNC_COUNT`, `WCU_LAST_SYNC_ERROR_AT` and `WCU_LAST_SYNC_ERROR` record the latest results. Scheduled errors are also visible in **Apps Script → Executions**. A failed/uncertain request can be repeated safely because the slug upsert is idempotent for the same document contents.

## Verified references

- [PostgREST upsert and explicit payload columns](https://docs.postgrest.org/en/stable/references/api/tables_views.html#upsert)
- [Google Docs tabs and getBody behavior](https://developers.google.com/apps-script/guides/docs/tabs)
- [Apps Script 15-minute clock triggers](https://developers.google.com/apps-script/reference/script/clock-trigger-builder#everyMinutes(Integer))
- [Script properties](https://developers.google.com/apps-script/guides/properties)
- [Supabase server-side API keys](https://supabase.com/docs/guides/api/api-keys)

## Local verification

Run a local HTTP server from the repository root, then:

```sh
WCU_TEST_URL=http://localhost:8091 WCU_BROWSER=/opt/brave.com/brave/brave /tmp/wcu-test-venv/bin/python tests/test_google_doc_sync.py
```

These tests evaluate the actual `Code.gs` in a JavaScript runtime with mocked Apps Script services and run its payload columns through PostgreSQL/PGlite. They do not use a real Google account, a live service key, or live Supabase writes. Real Google authorization and the first live sync still need to be verified in your bound Doc.
