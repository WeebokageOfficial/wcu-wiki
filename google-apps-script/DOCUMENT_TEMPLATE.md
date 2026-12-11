# Writing your WCU Master Doc

There is no required template anymore. Write in your own style, with paragraphs, lists, headings or dialogue. Gemini reads the entire selected master tab and extracts characters, locations, lore and terms into English wiki articles.

For better extraction, make these things clear whenever you know them:

- Which story an event or character belongs to.
- A character's full name, nicknames and aliases.
- Whether appearances in different stories refer to the same person.
- Which universe an event takes place in.
- Whether something is a confirmed fact, an in-world rumor or an unresolved contradiction.

You do not need to write slugs, categories, JSON arrays, infobox blocks or sync markers. Story titles can be written naturally, such as Curse of Isekai or Miku Reborn.

All text in the selected tab is sent to Gemini. Keep private notes in another tab. Embedded pictures are not extracted; use the wiki's existing image uploader. Existing article images remain unchanged by this sync.

After writing, choose **WCU Wiki → Validate / Preview**, then **Sync Now**, or wait for the next enabled scheduled run. Preview calls Gemini but does not publish to Supabase. AI extraction can make mistakes; inspect important articles after syncing.
