# WCU Wiki

Single-page Wiki für `wcu.weebokage.com` mit Supabase PostgreSQL, Storage und Google Auth. Keine Build-Pipeline und keine generierten HTML-Seiten pro Artikel. Die Oberfläche bleibt deutsch, bestehende Lore-Texte bleiben erhalten.

## Einrichtung

1. Den Inhalt von [`supabase/schema.sql`](supabase/schema.sql) im [SQL Editor des Projekts](https://supabase.com/dashboard/project/rdngnlxqphidchfhhgrb/sql/new) ausführen. Die Migration ist wiederholbar und erstellt:
   - `public.wiki_entries` mit typisierten Spalten, JSONB-Infobox/Abschnitten, Indizes, Validierungen und automatischem `updated_at`.
   - Den öffentlichen Storage-Bucket `wcu-images` (6 MB pro Bild; JPEG, PNG, WebP, GIF und AVIF).
   - Öffentliche Leserechte und durch RLS geschützte Schreib-/Löschrechte.
   - Einen Import vorhandener Online-Artikel aus `wiki_pages`, falls die alte Tabelle existiert. Vorhandene `wiki_entries` werden dabei nicht überschrieben; Browserrechte auf die alte Tabelle werden entzogen. Die alte Tabelle bleibt als Sicherung erhalten.
2. Google OAuth in Supabase aktivieren. Der öffentliche Projekt-URL und Publishable-Key stehen bereits in `config.js`. Keine Secret-/Service-Role-Keys im Frontend verwenden.
3. In Google Cloud die Callback-URL `https://rdngnlxqphidchfhhgrb.supabase.co/auth/v1/callback` für den OAuth-Webclient erlauben. Google Client-ID und Client-Secret ausschließlich in Supabase hinterlegen. Bei Google-Testbetrieb das Admin-Konto als Testnutzer hinzufügen.
4. In Supabase Authentication → URL Configuration die Site URL `https://wcu.weebokage.com` und Redirect-URLs `https://wcu.weebokage.com/` sowie für Entwicklung `http://localhost:8080/` erlauben.
5. Über **Admin Login → Mit Google anmelden → Admin Manager → Seed Initial Data** die 15 ursprünglichen Artikel importieren. Wiederholte Klicks ergänzen nur fehlende Slugs und überschreiben keine bereits gespeicherten Artikel oder Bilder.

**Aktuelle Admin-Adresse: `weegepie420@gmail.com` (zwei „e“).** Das ist die zuletzt ausdrücklich angeforderte Adresse. Die frühere Adresse `weeegepie420@gmail.com` und `gradygadroen@gmail.com` besitzen keine Schreibrechte mehr. Die Datenbank prüft die exakte JWT-E-Mail und den Google-Provider in den signierten App-Metadaten. Die sichtbaren Admin-Bedienelemente spiegeln diese Regel; RLS sichert auch direkte API-Anfragen ab.

Die Migration wurde lokal mit PostgreSQL getestet, wird aber nicht automatisch auf dem Live-Projekt ausgeführt. Dafür reichen die öffentlichen Projektwerte nicht aus.

## Architektur und Links

- `stories.js`: Navigation und Metadaten der fünf Geschichten.
- `store.js`: Supabase-Zugriffe, Datenmodell-Zuordnung, paginiertes Laden aller Einträge, CRUD, Bild-Uploads und Seed-Import.
- `app.js`: dynamische Ansichten, Hash-Router, Themes, Suche, automatische Wiki-Verlinkung, Admin-Drawer und Editor.
- `seed-data.js`: ursprüngliches `WCU_WIKI_PAGES`-Array; ausschließlich beim Admin-Seed dynamisch geladen.
- `supabase/schema.sql`: vollständige SQL-Migration einschließlich Storage-Policies.

Artikel werden ausschließlich aus `wiki_entries` geladen. Ein leeres oder nicht erreichbares Backend wird ausdrücklich angezeigt; statische Artikel erscheinen nicht als versteckter Fallback. Auch mehr als 1.000 Einträge werden in Batches geladen, damit Suche und `autoLinkWikiText` den vollständigen Index erhalten.

Shareable Links:

```text
https://wcu.weebokage.com/#/wiki/rohan-nakamura
https://wcu.weebokage.com/?page=rohan-nakamura
https://wcu.weebokage.com/#/wiki/rohan-nakamura?section=0
```

Query-Links werden beim Öffnen in die kanonische Hash-Route umgewandelt. Story-/Kategorie-Filter, Zurück/Vorwärts-Navigation, Inhaltsverzeichnis und direkte Artikelaufrufe verwenden weiterhin dieselbe `index.html`.

## Admin Manager und Bilder

Der Manager filtert nach **Geschichte → Kategorie**. Beim Wechsel der Geschichte wird die Kategorie zurückgesetzt. Artikel können erstellt, bearbeitet oder nach Bestätigung gelöscht werden. Bestehende Slugs bleiben unveränderlich. Texte werden als Klartext mit `## Überschriften` bearbeitet und sicher dargestellt; Namen und Aliase aus allen geladenen Datenbankartikeln werden automatisch verlinkt.

Auf jeder Artikelseite und im Editor steht für Admins eine Dropzone mit Dateiauswahl bereit. Gespeichert wird über die Storage API unter:

```text
wcu-images/character/rohan-nakamura.png
wcu-images/location/birmingham.webp
wcu-images/lore/universe-codes.jpg
wcu-images/term/cursed-eye.png
```

Diese Ordner sind virtuelle Storage-Präfixe und entstehen beim ersten Upload. Dateiendungen werden aus dem MIME-Typ bestimmt. SVGs und Dateien über 6 MB werden abgelehnt; dieselben Limits gelten serverseitig im Bucket. Der öffentliche Bucket dient zum Ausliefern der Bilder, seine Objektmetadaten sind öffentlich lesbar. Ausschließlich der Admin darf hochladen, ersetzen oder löschen. Zusätzliche restriktive Policies schützen diesen Bucket auch dann, wenn bereits allgemeinere Storage-Policies existieren.

Bei vorhandenen Artikeln speichert der Upload sofort `image_url` und aktualisiert die Vorschau. Unsaved Texte im Editor bleiben bestehen. Neue Artikel merken sich ausgewählte Bilder bis zur ersten Veröffentlichung; dann werden zunächst der Datensatz und anschließend das Bild gespeichert. Schlägt dieser Upload fehl, bleibt der bereits erstellte Artikel im Editor, damit ein erneuter Versuch keinen doppelten Eintrag anlegt. Die aktualisierte Bild-URL bekommt einen Versionsparameter, und Uploads verwenden `cacheControl: 0`.

PostgreSQL und Storage bilden keine gemeinsame Transaktion: Nach erfolgreichem Upload kann das Speichern von `image_url` noch scheitern; die Oberfläche meldet das ausdrücklich. Ein erneuter Versuch ist möglich. Beim Löschen eines Artikels bleiben Bilddateien erhalten; ebenso bei einem Wechsel der Kategorie oder des Bildformats. Nicht mehr benötigte Bilder können im Supabase Storage Dashboard entfernt werden. Gleichzeitige Textbearbeitungen verwenden den zuletzt gespeicherten Stand.

## Lokal starten und testen

```sh
python3 -m http.server 8080
```

`http://localhost:8080` öffnen. Fonts und Supabase JS werden extern geladen; Systemschriften dienen als Font-Fallback. Themes `rohan`, `miku`, `teto` und `grace`, View Transitions, mobile Navigation und `prefers-reduced-motion` bleiben erhalten.

Die Tests verändern keine Live-Daten. Sie benötigen Python mit `playwright`, einen laufenden HTTP-Server und Chromium/Brave. `test_ui.py` verwendet den echten Supabase-JS-Client mit abgefangenen HTTP-Antworten. `test_migration.py` führt SQL gegen isoliertes PostgreSQL via [PGlite](https://pglite.dev/docs/) aus und simuliert Supabase-Auth/Storage-Schemas.

```sh
python3 -m venv /tmp/wcu-tests
/tmp/wcu-tests/bin/pip install playwright
WCU_TEST_URL=http://localhost:8080 WCU_BROWSER=/opt/brave.com/brave/brave /tmp/wcu-tests/bin/python tests/test_ui.py
WCU_TEST_URL=http://localhost:8080 WCU_BROWSER=/opt/brave.com/brave/brave /tmp/wcu-tests/bin/python tests/test_migration.py
```

Geprüft werden Migration/Reruns, alte Online-Daten, alle 15 Seed-Datensätze, öffentliche Reads, Admin-/Fremdkonto-RLS, Storage-Pfade und -Schreibrechte, Paginierung, Hash-/Query-Links, Themes, Filter, Seed ohne Überschreiben, Editor, Picker/Drop-Uploads und Fehlerbehandlung. Nach Einrichtung im Live-Projekt zusätzlich den tatsächlichen Google-OAuth-Roundtrip und echte Storage-Uploads mit dem Admin-Konto prüfen.

Referenzen: [Google OAuth](https://supabase.com/docs/guides/auth/social-sign-in/auth-google), [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [Storage access control](https://supabase.com/docs/guides/storage/security/access-control), [Standard uploads](https://supabase.com/docs/guides/storage/uploads/standard-uploads).

## Import der gelieferten Quellenbibliothek

Alle fünf Textdateien und das JPEG in `sources/` wurden gelesen bzw. visuell geprüft. Daraus wurden **102 Artikel** erstellt: **37 Charaktere, 29 Orte, 24 Lore-Artikel und 12 Begriffe**. Jeder Artikel enthält Quellenangaben mit Kapitel-/Seiten- oder Referenzabschnitt. Die unvollständigen Manuskripte werden als Auszüge behandelt; spätere Entwicklungen aus dem Master Reference sind ausdrücklich als solche gekennzeichnet.

- [`content/source-library.json`](content/source-library.json): vollständige Artikel, Quelleninventar mit SHA-256-Prüfsummen und Bildzuordnung.
- [`content/SOURCE-REPORT.md`](content/SOURCE-REPORT.md): Artikelübersicht und Entscheidungen bei widersprüchlichen oder unvollständigen Quellen.
- [`supabase/import_sources.sql`](supabase/import_sources.sql): eigenständig ausführbare SQL-Datei mit Schema und Quellenartikeln. Im Supabase SQL Editor ausführen. Sie ergänzt fehlende Einträge und korrigiert nur nachweislich unveränderte ursprüngliche Seed-Artikel. Eigene Textänderungen bleiben erhalten.
- **Admin Manager → Quellenbibliothek importieren**: importiert die Artikel über das angemeldete Google-Konto und kopiert das gelieferte Cover nach `wcu-images/lore/possessed-mind.jpg`. Kann auch nach dem SQL-Import ausgeführt werden, um das Cover in Storage zu übernehmen. Wiederholungen überspringen unveränderte Artikel und erhalten bereits hochgeladene oder individuell gesetzte Bilder. Fehlgeschlagene Bildimporte können wiederholt werden.

Die lokal bereitgestellte Coverdatei liegt unverändert unter `assets/wiki/lore/possessed-mind.jpg`. Der SQL-Import setzt zunächst die öffentlich erreichbare Asset-URL dieser Website als Bildadresse. Deshalb die neuen Website-Dateien vor dem SQL-Import bereitstellen. Die Admin-Aktion überträgt anschließend die Bilddatei über die Storage API und ersetzt diese Adresse durch die Storage-URL. SQL allein kann keine Bildbytes in Supabase Storage hochladen.

Gureisu behält den alten Slug `grace-gureisu`, ist aber korrekt als Yamatos Halb-Kitsune beschrieben. Grace hat einen eigenen Artikel unter `grace`. Die 2514-Versionen von Rohan/Ayato und Rohan 2531 sind ebenfalls getrennt. Yue Ming und Yue Mei werden nicht zusammengeführt. Die beiden neuen Story-Filter `becoming-you` und `possessed-mind` erlauben direkte Auswahl im Archiv und Admin Manager.

Die ältere Aktion **Seed Initial Data** bleibt für die ursprünglichen 15 Datensätze erhalten. Für die neu extrahierten Inhalte ist **Quellenbibliothek importieren** vorgesehen. Drei alte Artikel, für die keine der gelieferten Quellen eine tragfähige eigenständige Beschreibung liefert (`codename-666`, `retired-miku-standalone`, `universe-codes`), werden durch den Quellenimport weder erfunden noch gelöscht. Sie bleiben bei bereits erfolgtem Seed erhalten.

Nach Änderungen an den redaktionellen Einträgen oder dem Schema die erzeugten Dateien aktualisieren:

```sh
python3 scripts/build_source_library.py
```

Zusätzliche Tests:

```sh
WCU_TEST_URL=http://localhost:8080 WCU_BROWSER=/opt/brave.com/brave/brave /tmp/wcu-tests/bin/python tests/test_sources.py
```

Die Tests prüfen Quelleninventar/Prüfsummen, Eintragsstruktur, SQL-Import samt Korrekturen und Wiederholungen sowie den Admin-Import mit Cover-Upload, Konflikterhaltung und Wiederaufnahme nach Uploadfehlern. Der Quellenimport deaktiviert keine RLS-Regeln. Der öffentliche Publishable-Key kann weder das Schema anlegen noch die Admin-Anmeldung ersetzen.

## Schreibzimmer: Edit with Miku / Edit with Teto

Die Admin-Seite liegt unter `#/admin` (weiterhin dieselbe SPA). Nach dem Google-Login über **Schreibzimmer / Admin** öffnen. Dort gibt es einen allgemeinen Chat-Einstieg, manuelle Erstellung, den nach Geschichte → Kategorie gefilterten Admin Manager sowie gemeinsame Sprite-Einstellungen.

Alle Assistenten-Schaltflächen heißen **Edit with Miku** oder **Edit with Teto**. Das Miku-/Teto-Theme wählt die entsprechende Figur; Rohan und Grace wählen zufällig. Ein hochgeladenes Sprite steht als eigenes Element neben der Schaltfläche, mit einer bereits vor dem Öffnen sichtbaren Sprechblase darüber. Sprite und Sprechblase erscheinen animiert; das Sprite bewegt sich sanft im Leerlauf. Pro Figur und Seitenbesuch erzeugt Gemini drei kurze Begrüßungen, aus denen zufällig gewählt wird. Die Anfrage startet erst, wenn eine Sprechblase für einen Admin sichtbar wird; mehrere Schaltflächen teilen denselben Cache. Während des Ladens oder bei einem API-Fehler bleibt ein zufälliger lokaler Begrüßungstext sichtbar. Die Edge Function für diesen neuen `mode: greeting` erneut deployen. Antworten und Artikelentwürfe erzeugt Gemini mit der ausgewählten Persönlichkeit. Artikeltexte bleiben sachlich. Animationen beachten „Bewegung reduzieren“.

Im allgemeinen Chat einen vorhandenen Artikel benennen oder einen neuen beschreiben. Gemini ordnet zunächst genau einen Zielartikel anhand des Datenbankindexes zu. Bei Mehrdeutigkeit fragt es nach. Erst danach lädt der Server den vollständigen Artikel für den Entwurf; bestehende Artikel werden niemals anhand des kurzen Indexes überschrieben. **Neues Gespräch** löst im allgemeinen Chat die Artikelauswahl wieder auf. Ein Entwurf bearbeitet jeweils einen Artikel.

Die Vorschau lässt sich zwischen **Entwurf** und **Bisher** umschalten und nennt geänderte Felder. Erst **Änderungen veröffentlichen** schreibt nach Supabase. Bild und bestehendes URL-Kürzel bleiben erhalten. Neuere Änderungen verhindern die Veröffentlichung eines veralteten Entwurfs. Die letzte veröffentlichte Bearbeitung eines bestehenden Artikels kann während desselben Besuchs einmal zurückgenommen werden, ebenfalls mit Konfliktprüfung.

TXT-/Markdown-Anhänge: höchstens fünf Dateien, zusammen 80.000 Zeichen. Für Bücher einzelne Kapitel verwenden. Texte werden mit der nächsten Nachricht an Gemini gesendet. Gespräche und Entwürfe bleiben im aktuellen Tab bis zum Neuladen erhalten; Abmelden verwirft sie. Fehler behalten Nachricht und bisherigen Entwurf.

### Einmalig aktivieren

1. Bei bereits eingerichtetem Wiki [`supabase/assistant_settings.sql`](supabase/assistant_settings.sql) im Supabase SQL Editor ausführen. Für neue Installationen enthält `schema.sql` (und `import_sources.sql`) diese Migration bereits. Sie erstellt `wiki_assistant_settings` und den öffentlichen Bucket `wcu-assistant-sprites`, mit Schreibrechten ausschließlich für das freigeschaltete Google-Admin-Konto. Erlaubte Pfade: `miku/sprite.{ext}` und `teto/sprite.{ext}`. PNG, WebP, GIF, JPEG und AVIF bis 6 MB.
2. Einen Gemini-API-Schlüssel in [Google AI Studio](https://aistudio.google.com/api-keys) erstellen und in [Supabase → Edge Functions → Secrets](https://supabase.com/dashboard/project/rdngnlxqphidchfhhgrb/functions/secrets) als **`GEMINI_API_KEY`** speichern. Ausschließlich serverseitig speichern, nicht in `config.js` und nicht im Chat.
3. Die Edge Function aus diesem Projekt bereitstellen:

   ```sh
   supabase login
   supabase functions deploy wiki-assistant --project-ref rdngnlxqphidchfhhgrb --no-verify-jwt
   ```

4. Aktualisierte Website-Dateien veröffentlichen, einschließlich `ai-editor.js` und `supabase/functions/shared/draft-schema.js`. Mit `weegepie420@gmail.com` per Google anmelden, Schreibzimmer öffnen, Sprites hochladen und einen Entwurf testen.

Die Funktion verwendet die [Gemini GenerateContent API](https://ai.google.dev/api/generate-content) mit [strukturierten JSON-Ausgaben](https://ai.google.dev/gemini-api/docs/structured-output), standardmäßig `gemini-3.5-flash-lite`, maximal 16.000 Ausgabe-Tokens je Modellaufruf. Ein anderes geeignetes Modell über **`GEMINI_MODEL`** einstellen. Allgemeine neue Gespräche benötigen einen zusätzlichen Modellaufruf zur Artikelauswahl. Der Browser erhält den Gemini-Schlüssel nie. Es werden keine OpenAI-Aufrufe mehr verwendet.

`verify_jwt=false` deaktiviert nur die Gateway-Vorprüfung. Der Handler prüft jeden Token remote über Supabase Auth und verlangt die exakte bestätigte Google-Admin-Adresse, bevor er Gemini aufruft. Wiki-Lesezugriffe verwenden die Rechte des aufrufenden Nutzers, keinen Service-Role-Key. Der KI-Endpunkt erstellt Entwürfe und kann nichts speichern oder löschen. Veröffentlichung und Sprite-Uploads unterliegen weiterhin RLS.

Optionale Secrets:

- `WCU_ALLOWED_ORIGINS`: erlaubte Origins, kommagetrennt. Standard: `https://wcu.weebokage.com,http://localhost:8080,http://localhost:8091`.
- `WCU_SUPABASE_PUBLISHABLE_KEY`: nur falls die automatisch bereitgestellten `SUPABASE_PUBLISHABLE_KEYS`/`SUPABASE_ANON_KEY` nicht verfügbar sind; hier passt der öffentliche Projekt-Key.

Gemini liest den aktuellen Artikel und einen begrenzten Index (bis 300 Artikel). Kein automatischer Zugriff auf `sources/` oder das Web; zusätzliche Quellen einfügen oder anhängen. Ohne bereitgestellte Funktion und Gemini-Secret bleibt der Chat mit einer verständlichen Fehlermeldung inaktiv.

Tests ohne Live-Schlüssel und ohne bezahlte Modellaufrufe:

```sh
WCU_TEST_URL=http://localhost:8091 WCU_BROWSER=/opt/brave.com/brave/brave /tmp/wcu-test-venv/bin/python tests/test_ai_editor.py
WCU_TEST_URL=http://localhost:8091 WCU_BROWSER=/opt/brave.com/brave/brave /tmp/wcu-test-venv/bin/python tests/test_admin_companions.py
```

Die Tests simulieren Supabase Auth, Datenbank, Storage und Gemini. Ein echter Gemini-Roundtrip und die Supabase-Deno-Bereitstellung müssen nach der Aktivierung geprüft werden.

### Editor lädt nicht / GitHub Pages

`ai-editor.js` importiert `supabase/functions/shared/draft-schema.js`. Beide Dateien müssen öffentlich als JavaScript erreichbar sein. Der Ordner heißt bewusst `shared` ohne führenden Unterstrich, damit GitHub Pages ihn auch bei Jekyll-Verarbeitung ausliefert. Die Datei `.nojekyll` im Website-Stamm deaktiviert zusätzlich die Jekyll-Verarbeitung. Bei einem älteren Deployment, das noch `_shared` importiert, die aktualisierten Dateien veröffentlichen und mit Strg+F5 neu laden. Ein 404 beim Modulimport verhindert bereits das Öffnen des Editors; ein fehlendes Gemini-Secret betrifft erst das Senden einer Nachricht.

## Interface languages

The header language selector offers **English** (default), **Deutsch**, and **Bahasa Indonesia**. The choice is saved locally as `wcu-language` and updates the document language, navigation, forms, editor controls, status messages, and accessible labels. `i18n.js` contains the UI catalogue; tagged UI templates translate literal copy while preserving interpolated article content, names, filenames, URLs, and user input. Language changes keep the current route, theme and unpublished chat draft. Existing article prose stays in its authored language; the assistant translates article prose only when explicitly requested.

Gemini receives `language: en | de | id` for conversations and greetings. Greetings are cached once per character, language, and page visit, with localized fallback lines when the API is unavailable. Publish `i18n.js` alongside the updated HTML/JS/CSS, and redeploy `wiki-assistant` to activate the language setting on Gemini requests. No database migration is needed.

Language integration checks (mocked API, no paid requests):

```sh
WCU_TEST_URL=http://localhost:8091 WCU_BROWSER=/opt/brave.com/brave/brave /tmp/wcu-test-venv/bin/python tests/test_i18n.py
```

## Sync a master Google Doc

The complete AI-powered bound Google Apps Script is in [`google-apps-script/Code.gs`](google-apps-script/Code.gs), with [free-form writing guidance](google-apps-script/DOCUMENT_TEMPLATE.md) and [installation instructions](google-apps-script/README.md). Write naturally in the master tab; Gemini extracts and validates article records. The menu includes **Sync Now**, **Force Full Sync**, **Validate / Preview**, and optional 15-minute scheduling. Unchanged text skips API requests; only successful database writes advance the document hash. Text-only slug upserts preserve uploaded images. Store `GEMINI_API_KEY` and the private Supabase server key in Apps Script properties, never in the website or Doc text.
