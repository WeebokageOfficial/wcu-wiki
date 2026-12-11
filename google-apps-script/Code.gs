/**
 * WCU Master Doc -> Supabase. Paste this ENTIRE file into the bound Code.gs.
 * Script properties: SUPABASE_SERVICE_ROLE_KEY (secret), SUPABASE_URL (optional).
 * Then reload the Doc and choose WCU Wiki -> Enable 15-minute sync.
 * Read DOCUMENT_TEMPLATE.md before enabling: the Doc is authoritative for text.
 * Never put the secret in the document, website, repository or execution logs.
 */
'use strict';

const WCU_SYNC = Object.freeze({
  url: 'https://rdngnlxqphidchfhhgrb.supabase.co',
  begin: 'WCU_SYNC_BEGIN',
  end: 'WCU_SYNC_END',
  handler: 'syncOnSchedule',
  columns: ['slug', 'title', 'aliases', 'category', 'stories', 'universe_code',
    'subtitle', 'infobox', 'summary', 'sections'],
  stories: ['curse-of-isekai', 'miku-reborn', 'belong-to-you',
    'genocide-of-rohans', 'spinoffs', 'becoming-you', 'possessed-mind'],
  categories: ['lore', 'character', 'location', 'term'],
  maxPayloadBytes: 4 * 1024 * 1024
});

function onOpen() {
  DocumentApp.getUi().createMenu('WCU Wiki')
    .addItem('Sync Now', 'syncNow')
    .addItem('Validate / Preview', 'previewSync')
    .addSeparator()
    .addItem('Enable 15-minute sync', 'installSyncTrigger')
    .addItem('Disable automatic sync', 'removeSyncTrigger')
    .addToUi();
}

function syncNow() {
  try {
    const count = runSync_(false);
    DocumentApp.getUi().alert('WCU Wiki', count +
      ' article(s) synced. Existing images were preserved.', DocumentApp.getUi().ButtonSet.OK);
    return count;
  } catch (error) {
    DocumentApp.getUi().alert('WCU sync failed', error.message, DocumentApp.getUi().ButtonSet.OK);
    throw error;
  }
}

// Time-driven executions have no open editor or UI. Read the stored Doc/tab IDs.
function syncOnSchedule() {
  return runSync_(true);
}

function previewSync() {
  const rows = parseBody_(getManualSource_().body);
  DocumentApp.getUi().alert('WCU preview — nothing sent',
    rows.length + ' valid article(s):\n' + rows.map(row => row.slug).join('\n'),
    DocumentApp.getUi().ButtonSet.OK);
  return rows.length;
}

function installSyncTrigger() {
  return withLock_(function () {
    const source = getActiveSource_();
    parseBody_(source.body); // A broken/empty template must not enable sync.
    getConfig_(); // Check credentials without printing them or sending a request.
    const props = PropertiesService.getScriptProperties();
    props.setProperties({ WCU_DOCUMENT_ID: source.id, WCU_TAB_ID: source.tabId });
    // Idempotent for the installing account. Do not remove unrelated triggers.
    removeOwnedSyncTriggers_();
    ScriptApp.newTrigger(WCU_SYNC.handler).timeBased().everyMinutes(15).create();
    DocumentApp.getUi().alert('WCU Wiki',
      'Automatic sync enabled for this document tab, approximately every 15 minutes. ' +
      'Choose Sync Now for the first immediate sync. Only one owner should install the trigger.',
      DocumentApp.getUi().ButtonSet.OK);
  });
}

function removeSyncTrigger() {
  withLock_(removeOwnedSyncTriggers_);
  DocumentApp.getUi().alert('WCU Wiki',
    'Your automatic WCU sync trigger is disabled. Manual sync is still available.',
    DocumentApp.getUi().ButtonSet.OK);
}

function removeOwnedSyncTriggers_() {
  ScriptApp.getProjectTriggers().forEach(function (trigger) {
    if (trigger.getHandlerFunction() === WCU_SYNC.handler) ScriptApp.deleteTrigger(trigger);
  });
}

function withLock_(operation) {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(2000)) throw new Error('Another sync is running. Please try again shortly.');
  try { return operation(); } finally { lock.releaseLock(); }
}

function getActiveSource_() {
  const doc = DocumentApp.getActiveDocument();
  if (!doc) throw new Error('Open the master Google Doc and use its WCU Wiki menu.');
  // Required manual read: getBody() is the active document tab's body.
  const body = doc.getBody();
  const tab = typeof doc.getActiveTab === 'function' ? doc.getActiveTab() : null;
  return { id: doc.getId(), tabId: tab ? tab.getId() : '', body: body };
}

function getManualSource_() {
  const source = getActiveSource_(), props = PropertiesService.getScriptProperties();
  const id = props.getProperty('WCU_DOCUMENT_ID'), tabId = props.getProperty('WCU_TAB_ID');
  if (id && id !== source.id) throw new Error('This script is configured for a different document.');
  if (tabId && tabId !== source.tabId) {
    throw new Error('Select the master document tab used when you enabled automatic sync.');
  }
  return source;
}

function getScheduledSource_() {
  const props = PropertiesService.getScriptProperties(), id = props.getProperty('WCU_DOCUMENT_ID');
  const tabId = props.getProperty('WCU_TAB_ID');
  if (!id) throw new Error('First choose WCU Wiki -> Enable 15-minute sync in the master Doc.');
  const doc = DocumentApp.openById(id);
  if (tabId) {
    const tab = doc.getTab(tabId);
    if (!tab) throw new Error('The saved master tab no longer exists. Re-enable sync in the correct tab.');
    return { id: id, tabId: tabId, body: tab.asDocumentTab().getBody() };
  }
  return { id: id, tabId: '', body: doc.getBody() };
}

function runSync_(scheduled) {
  return withLock_(function () {
    const props = PropertiesService.getScriptProperties();
    try {
      const source = scheduled ? getScheduledSource_() : getManualSource_();
      // Validate EVERY article before making the single, atomic bulk request.
      const rows = parseBody_(source.body);
      postEntries_(rows, getConfig_());
      props.setProperties({ WCU_LAST_SYNC_AT: new Date().toISOString(),
        WCU_LAST_SYNC_COUNT: String(rows.length), WCU_LAST_SYNC_ERROR: '' });
      console.log('WCU sync completed: ' + rows.length + ' article(s).');
      return rows.length;
    } catch (error) {
      props.setProperties({ WCU_LAST_SYNC_ERROR_AT: new Date().toISOString(),
        WCU_LAST_SYNC_ERROR: String(error.message).slice(0, 1000) });
      throw error;
    }
  });
}

function getConfig_() {
  const props = PropertiesService.getScriptProperties();
  const url = (props.getProperty('SUPABASE_URL') || WCU_SYNC.url).trim().replace(/\/+$/, '');
  const key = (props.getProperty('SUPABASE_SERVICE_ROLE_KEY') || '').trim();
  if (!/^https:\/\/[a-z0-9-]+\.supabase\.co$/i.test(url)) {
    throw new Error('SUPABASE_URL must be an HTTPS Supabase project URL without a path.');
  }
  if (!key) throw new Error('Add SUPABASE_SERVICE_ROLE_KEY in Apps Script -> Project Settings -> Script properties.');
  if (key.indexOf('sb_secret_') === 0 && key.length > 30) return { url: url, key: key, jwt: false };
  // A legacy service_role key is a JWT. Reject an accidentally pasted anon/user JWT.
  try {
    const parts = key.split('.');
    if (parts.length !== 3) throw new Error('not a JWT');
    const payload = parts[1] + '='.repeat((4 - parts[1].length % 4) % 4);
    const claims = JSON.parse(Utilities.newBlob(Utilities.base64DecodeWebSafe(payload)).getDataAsString());
    if (claims.role !== 'service_role') throw new Error('not service_role');
  } catch (_) {
    throw new Error('Use the server-side service_role key (or sb_secret_ key), not the public publishable/anon key.');
  }
  return { url: url, key: key, jwt: true };
}

function postEntries_(rows, config) {
  // Explicit allowlist: image_url, id and updated_at are NEVER submitted.
  const payload = JSON.stringify(rows.map(function (row) {
    const safe = {};
    WCU_SYNC.columns.forEach(function (column) { safe[column] = row[column]; });
    return safe;
  }));
  if (Utilities.newBlob(payload).getBytes().length > WCU_SYNC.maxPayloadBytes) {
    throw new Error('Sync exceeds the 4 MB safety limit. No articles were sent.');
  }
  const endpoint = config.url + '/rest/v1/wiki_entries?on_conflict=slug&columns=' + WCU_SYNC.columns.join(',');
  const headers = { apikey: config.key, Prefer: 'resolution=merge-duplicates,return=minimal' };
  if (config.jwt) headers.Authorization = 'Bearer ' + config.key;
  let response;
  try {
    response = UrlFetchApp.fetch(endpoint, { method: 'post', contentType: 'application/json',
      headers: headers, payload: payload, muteHttpExceptions: true, followRedirects: false });
  } catch (_) {
    throw new Error('The Supabase network request failed. Try Sync Now again; the slug upsert is safe to repeat.');
  }
  const status = response.getResponseCode();
  if (status >= 200 && status < 300) return;
  // Do not log request headers, keys, article text or raw provider error bodies.
  let code = '';
  try { code = String(JSON.parse(response.getContentText()).code || ''); } catch (_) {}
  code = /^[a-zA-Z0-9_-]{1,30}$/.test(code) ? ', code ' + code : '';
  const help = status === 401 || status === 403 ? ' Check the server-side key and database permissions.' :
    status === 404 ? ' Check that schema.sql has been applied and the Data API is enabled.' :
    status === 429 ? ' Rate limit reached; try again later.' : ' Check Supabase API/database logs for details.';
  throw new Error('Supabase sync failed (HTTP ' + status + code + ').' + help);
}

/** Read native Google Docs headings OR literal Markdown headings, not rendered HTML. */
function bodyTokens_(body) {
  const tokens = [];
  for (let i = 0; i < body.getNumChildren(); i++) {
    const element = body.getChild(i), type = element.getType();
    if (type !== DocumentApp.ElementType.PARAGRAPH && type !== DocumentApp.ElementType.LIST_ITEM) {
      tokens.push({ unsupported: true, at: 'document element ' + (i + 1) });
      continue;
    }
    const paragraph = type === DocumentApp.ElementType.PARAGRAPH ? element.asParagraph() : element.asListItem();
    const text = paragraph.getText().replace(/\r\n?/g, '\n');
    const style = typeof paragraph.getHeading === 'function' ? paragraph.getHeading() : null;
    let level = 0;
    for (let n = 1; n <= 6; n++) if (style === DocumentApp.ParagraphHeading['HEADING' + n]) level = n;
    if (style === DocumentApp.ParagraphHeading.TITLE || style === DocumentApp.ParagraphHeading.SUBTITLE) level = 7;
    if (level && text.trim().indexOf('\n') !== -1) {
      tokens.push({ unsupported: true, at: 'multiline heading in paragraph ' + (i + 1) });
      continue;
    }
    text.split('\n').forEach(function (line, j) {
      const markdown = line.match(/^\s*(#{1,6})[ \t]+(.+?)\s*$/);
      if (markdown && level && markdown[1].length !== level) {
        tokens.push({ unsupported: true, at: 'conflicting heading styles in paragraph ' + (i + 1) });
        return;
      }
      tokens.push({ level: markdown ? markdown[1].length : level,
        text: markdown ? markdown[2].trim() : line.trim(), list: type === DocumentApp.ElementType.LIST_ITEM,
        at: 'paragraph ' + (i + 1) + ', line ' + (j + 1) });
    });
  }
  return tokens;
}

function parseBody_(body) { return parseTokens_(bodyTokens_(body)); }

function parseTokens_(tokens) {
  let started = false, ended = false, entry = null, block = null;
  const entries = [], slugs = new Set();
  function fail(message, token) { throw new Error((token ? token.at + ': ' : '') + message); }
  function finish() {
    if (!entry) return;
    ['metadata', 'summary', 'infobox'].forEach(function (name) {
      if (!entry.seen.has(name)) fail('Missing Heading 2 "' + name + '" in ' + entry.title + '.');
    });
    const row = validateEntry_(entry);
    if (slugs.has(row.slug)) fail('Duplicate slug "' + row.slug + '". Nothing was sent.');
    slugs.add(row.slug); entries.push(row); entry = null;
  }
  tokens.forEach(function (token) {
    if (!token.unsupported && token.text === WCU_SYNC.begin) {
      if (started || ended || token.level || token.list) fail('Use exactly one plain WCU_SYNC_BEGIN line.', token);
      started = true; return;
    }
    if (!token.unsupported && token.text === WCU_SYNC.end) {
      if (!started || ended || token.level || token.list) fail('Use exactly one plain WCU_SYNC_END line after BEGIN.', token);
      finish(); ended = true; return;
    }
    if (!started || ended) return; // Notes outside the explicit sync region are not published.
    if (token.unsupported) fail('Unsupported element/style inside the sync region (' + token.at + '). Use paragraphs and Heading 1/2 only.', token);
    if (!token.text && !token.level) return;
    if (token.list && (token.level || !block || ['metadata', 'infobox'].indexOf(block.kind) !== -1)) {
      fail('Use normal paragraphs for headings, metadata and infobox properties.', token);
    }
    if (token.level === 1) {
      finish(); entry = { title: token.text, metadata: Object.create(null), infobox: Object.create(null),
        summary: [], sections: [], seen: new Set() }; block = null; return;
    }
    if (!entry) fail('Start each article with Heading 1 (or # Title).', token);
    if (token.level === 2) {
      const name = token.text.toLowerCase();
      if (['metadata', 'summary', 'infobox'].indexOf(name) !== -1) {
        if (entry.seen.has(name)) fail('Duplicate block "' + token.text + '" in ' + entry.title + '.', token);
        entry.seen.add(name); block = { kind: name };
      } else {
        if (entry.sections.some(section => section.heading === token.text)) fail('Duplicate article section "' + token.text + '".', token);
        const section = { heading: token.text, lines: [] };
        entry.sections.push(section); block = { kind: 'section', section: section };
      }
      return;
    }
    if (token.level) fail('Only Heading 1 and Heading 2 are supported inside the sync region.', token);
    if (!block) fail('Add Heading 2 "Metadata" before the article fields.', token);
    if (block.kind === 'metadata' || block.kind === 'infobox') {
      const colon = token.text.indexOf(':');
      if (colon < 1) fail('Expected "key: value" in ' + block.kind + '.', token);
      const key = token.text.slice(0, colon).trim(), value = token.text.slice(colon + 1).trim();
      const target = block.kind === 'metadata' ? entry.metadata : entry.infobox;
      if (block.kind === 'metadata' && ['slug', 'aliases', 'category', 'stories', 'universe_code', 'subtitle'].indexOf(key) === -1) {
        fail('Unknown metadata key "' + key + '". Do not add image_url or other database fields.', token);
      }
      if (['__proto__', 'prototype', 'constructor'].indexOf(key) !== -1 || Object.prototype.hasOwnProperty.call(target, key)) {
        fail('Duplicate or invalid property "' + key + '".', token);
      }
      target[key] = value;
    } else {
      (block.kind === 'summary' ? entry.summary : block.section.lines).push((token.list ? '- ' : '') + token.text);
    }
  });
  if (!started || !ended) fail('The master tab must contain plain WCU_SYNC_BEGIN and WCU_SYNC_END lines. Nothing was sent.');
  if (!entries.length) fail('No complete articles found between the markers. Nothing was sent.');
  return entries;
}

function validateEntry_(entry) {
  const meta = entry.metadata;
  const label = entry.title || '(untitled)';
  function text(value, field, max, required) {
    if (typeof value !== 'string' || value.length > max || (required && !value.trim())) {
      throw new Error(label + ': invalid ' + field + ' (maximum ' + max + ' characters).');
    }
    return value.trim();
  }
  ['slug', 'aliases', 'category', 'stories', 'universe_code', 'subtitle'].forEach(function (key) {
    if (!Object.prototype.hasOwnProperty.call(meta, key)) throw new Error(label + ': missing metadata field ' + key + '.');
  });
  function array(field, max, itemMax, allowEmpty) {
    let value;
    try { value = JSON.parse(meta[field]); } catch (_) {
      throw new Error(label + ': ' + field + ' must be a one-line JSON array, using straight double quotes.');
    }
    if (!Array.isArray(value) || value.length > max || (!allowEmpty && !value.length) ||
      value.some(item => typeof item !== 'string' || !item.trim() || item.length > itemMax)) {
      throw new Error(label + ': invalid ' + field + ' array.');
    }
    value = value.map(item => item.trim());
    if (new Set(value).size !== value.length) throw new Error(label + ': duplicate values in ' + field + '.');
    return value;
  }
  const row = { slug: text(meta.slug, 'slug', 120, true), title: text(entry.title, 'title', 160, true),
    aliases: array('aliases', 50, 160, true), category: meta.category,
    stories: array('stories', WCU_SYNC.stories.length, 100, false),
    universe_code: text(meta.universe_code, 'universe_code', 100, false),
    subtitle: text(meta.subtitle, 'subtitle', 300, false), infobox: entry.infobox,
    summary: text(entry.summary.join('\n\n'), 'summary', 10000, true),
    sections: entry.sections.map(section => ({ heading: text(section.heading, 'section heading', 200, true),
      content: text(section.lines.join('\n\n'), 'section content', 30000, true) })) };
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(row.slug)) throw new Error(label + ': slug must be lowercase words separated by hyphens.');
  if (WCU_SYNC.categories.indexOf(row.category) === -1) throw new Error(label + ': category must be lore, character, location or term.');
  if (row.stories.some(story => WCU_SYNC.stories.indexOf(story) === -1)) throw new Error(label + ': unknown story ID.');
  if (!row.sections.length || row.sections.length > 60) throw new Error(label + ': provide 1–60 nonempty article sections.');
  const pairs = Object.entries(row.infobox);
  if (pairs.length > 50) throw new Error(label + ': infobox supports up to 50 properties.');
  pairs.forEach(function (pair) { text(pair[0], 'infobox label', 120, true); text(pair[1], 'infobox value', 2000, true); });
  if (JSON.stringify(row).length > 120000) throw new Error(label + ': article exceeds the 120,000-character safety limit.');
  return row;
}
