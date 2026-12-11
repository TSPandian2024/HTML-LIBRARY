# MyCreatorHub prototype

This bundle keeps the **HTML Snippet Library** and **YouTube Diary** as separate apps. `companion.py` is the shared search window that reads both apps' JSON catalogs and opens the selected app, linked file, saved HTML preview, or YouTube video.

## Included

- `companion.py` — searches both JSON catalogs from one window.
- `HTML LIBRARY 2.html` — your supplied Snippet Library app.
- `youtube_diary.html` — your supplied YouTube Diary app.
- `sample_snippet_catalog.json` — two sample records from the original companion package. Use it only to see how catalog entries look; replace it with your own library export.

## What this set is for

- Use the Snippet Library for short, searchable notes and recovery pointers: file paths, addresses, prompts, and small JSON/JS/HTML/text snippets. It can also preview or save source files when you explicitly import them.
- Re-importing a file with identical contents does not create another entry, even if its filename differs. JSON catalog imports also skip duplicate contents.
- Use the YouTube Diary to record your own video's 11-character ID, topic, description/review note, subject, audience, hints, and related local filename. Reusing an existing video ID updates that entry instead of adding a duplicate.
- Use the Companion's dark, high-contrast search window to find either kind of record by title, description, path, ID, notes, tags, or saved source content.

The YouTube Diary is a manual index, not an automatic import from a YouTube channel. Copy each video link or ID into a new diary entry and add its description and searchable clues.

## First setup

1. Extract this bundle into your synced Google Drive folder, for example `My Drive/MyCreatorHub/`. Keep the two HTML apps and `companion.py` together there.
2. Start the YouTube Diary in Chrome or Edge, choose **Link MyCreatorHub Folder**, and select that synced folder. It reads or creates `youtube_index.json` there. Diary edits are written to that file.
3. Open the HTML Snippet Library and use **Export JSON**. Save the export in the same synced folder, for example as `snippet-library.json`.
4. Start `companion.py` from Command Prompt or PowerShell:

   ```powershell
   python companion.py
   ```

   If `python` is not recognized on Windows, try `py companion.py`.

5. In the companion, browse to `snippet-library.json`, `youtube_index.json`, both HTML app files, and the synced `MyCreatorHub` root. Click **Reload both catalogs**.
6. Search using any clues you remember. Select a result to see its details, then use **Open linked file**, **Open source app**, **Watch video**, or **Preview saved HTML**.

## Keeping the catalogs current

- After editing entries in the Snippet Library, export its JSON again to the same `snippet-library.json` path, then click **Reload both catalogs** in the companion.
- The YouTube Diary writes changes to `youtube_index.json` after you link the folder. Reload the companion after editing diary entries.
- Keep the actual files in the synced folder and use relative paths in catalog entries when possible. For example: `Animations/11.1.3-minute-hand.html`.
- Before moving to another computer, let Google Drive finish syncing. On that computer, browse to the local synced folder paths once in the companion. The stored settings are local to each Windows account.
- The Snippet Library also keeps its working data in browser storage. Its JSON export is the portable catalog copy; import that JSON into the library on another computer if you need the entries there too.

## Prototype limits

- The companion reads the two JSON catalogs; it does not yet edit them or synchronize live changes between the HTML apps.
- Snippet Library changes require a fresh JSON export. Diary changes are saved directly to its linked `youtube_index.json`.
- The companion can search metadata and any text stored in the catalog. It does not yet inspect arbitrary files that have not been imported or indexed.
- Inline HTML previews are written to a temporary preview folder before opening in your browser. Use this for your own trusted HTML files.
- This prototype has no cloud server or AI service. It works with local files and the Google Drive for Desktop synced folder.

## Preserving your data

The bundle contains copies of the supplied apps; it does not modify your originals. Keep a backup of your existing JSON exports and files before importing or replacing anything. The sample catalog is only example data.
