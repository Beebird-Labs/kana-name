# Kana Name

A browser-based name-to-katakana app by Beebird Labs.

Source: https://github.com/Beebird-Labs/kana-name

GitHub Pages publishes the generated `docs/` directory from `main`. Run `npm run build` before pushing source changes. The organization’s Pages domain determines the hosted app address.

A static, browser-local app for finding documented name spellings, making rough language-aware katakana estimates, and constructing names with a romaji-assisted syllabary.

## Open the app

Double-click **Kana Name.html** in this folder. It opens in your regular browser and works offline. No server, installation, ChatGPT account, or API key is needed. All three modes and the name library are included, along with the Jarred and Jarod aliases for Jared.

Known names shows seven random names under **A SAMPLING OF NAMES** on opening and whenever the search is cleared. Samples respect the selected language filter. Both name fields capitalize name parts as you type, preserving internal capitals.

Full names with several parts, such as **Mary Jane Smith** or **Jean-Pierre Dupont**, are supported. Known names combines each part's documented spelling into one result when every part is in the library, joined with a middle dot (・). Each part can be switched between its published spellings. Best guess uses library spellings for the parts it recognizes and simple spelling rules for the rest.

## Choose a font

Use **Font** on the name card to choose System default, Dela Gothic One, Rampart One, Mochiy Pop P One, or Noto Sans JP (900). The choice applies to your katakana preview and printed labels in all three modes. Copy still copies plain katakana text.

The additional fonts are bundled katakana subsets from Google Fonts under the SIL Open Font License 1.1. Their licences are in `dist/fonts/` and embedded in the standalone HTML. Run `python3 scripts/vendor_fonts.py` only when refreshing these assets (requires internet), then rebuild.

## Print a thermal label

Choose a spelling in any mode and select **Print label**. The preview uses a 3-inch-wide × 2-inch-high label (76.2 × 50.8 mm), with a black こんにちは / 私の名前は heading, a thin divider, large katakana, and optional original-name and romaji lines. Names shrink to stay on one line without clipping. Names made in Build your own print without an original-name line. The main card shows katakana and small sound cards with individual romaji guides, which wrap and stay visible on narrow screens; the badge heading appears only in the print preview and label.

Select **Print label** in the preview, choose your installed thermal printer, and set the paper to **3 × 2 inches**, scale to **100% / actual size**, margins to **none**, and headers and footers to **off**. The app supplies the page size; the browser and printer driver control the final settings. Printing also works from the offline HTML file.

## Edit the app

Edit `dist/index.html`, `dist/styles.css`, `dist/app.js`, or `dist/kana.js`. With Node.js installed, run `npm run build` to regenerate **Kana Name.html** and the GitHub Pages `docs/` folder, and `npm test` to run the existing checks. There are no npm dependencies to install.

For development using the separate source files, run `npm run dev` and open http://127.0.0.1:4173. Python 3 is needed for that optional development server.

## Name data and attribution

The 2026-12-05 dictionary snapshot is adapted from JMnedict / ENAMDICT, © James William Breen and the Electronic Dictionary Research and Development Group. The adapted dictionary collection is CC BY-SA 4.0. Records retain source entry sequence numbers. A small number of additions cite Wiktionary contributors (CC BY-SA 4.0), the Japan Foundation Madrid, or the Shogakukan Spanish–Japanese dictionary hosted on Kotobank. Only factual name/spelling pairs are included from the last two sources. Another 48 reviewed given names cite the University of Texas at Austin’s JOSHU katakana name table; that first batch uses spellings corroborated in Tuttle Publishing’s *Japanese Hiragana & Katakana for Beginners* name reference. Where UT Austin and Tuttle list different spellings, Tuttle’s forms are preferred: 156 names have Tuttle forms first, including 17 further additions. Other independently documented dictionary alternatives remain available. Another 128 given names use UT Austin’s listed spellings, accepted by the user without requiring second-source corroboration. Tuttle entries link to the relevant publisher PDF page. The decision audit is retained in `reviews/tuttle-spelling-decisions-2026-12-05.json`. The review evidence is retained in `reviews/ut-austin-name-review-2026-12-05.json`, and the accepted entries are maintained in `scripts/inputs/supplement.json` so dictionary refreshes preserve them. This source review is closed: all remaining 1,409 pending candidates were dropped from consideration at the user’s request; they remain archived as evidence, not as future work.

English, Spanish, and Brazilian Portuguese subsets use Faker's locale name lists (MIT, copyright Faker contributors), supplemented with names used in Brazil and individually cited additions. Names can appear in several subsets; tags describe name usage, not an assertion that every variant matches that language's pronunciation. The full dictionary also includes names from other languages. Accent-insensitive search groups accented spellings for lookup. User-supplied alternate Latin spellings are maintained in `scripts/inputs/aliases.json`; they are searchable in Known names and reuse the canonical entry’s katakana in Best guess when there is no exact dictionary entry. Results and printed labels preserve the spelling entered, including when selecting another katakana alternative.

- Dictionary documentation: https://www.edrdg.org/enamdict/enamdict_doc.html
- EDRDG licence: https://www.edrdg.org/edrdg/licence.html
- CC BY-SA 4.0: https://creativecommons.org/licenses/by-sa/4.0/
- Faker source: https://github.com/faker-js/faker/tree/next/src/locales
- Wiktionary: https://en.wiktionary.org/
- UT Austin JOSHU name table: https://laits.utexas.edu/japanese/joshu/tables/table_katakana_names.php
- Tuttle name reference: https://tuttlepublishing.com/content/docs/9784805311448/600%20Common%20Names.pdf

The user-supplied South African name **Renaut → レノー** is retained in the supplement with **Renaud** and **Renault** as aliases. These entries are marked as user-supplied, and labels preserve the spelling entered.

Japanese With Anime is an additional cited source for given names and surnames. The initial 610-entry review added 176 names and 372 spelling variants, including alternatives for existing names. Tuttle remains preferred, and existing first-choice spellings are preserved. The decisions and deferred entries are recorded in `reviews/japanese-with-anime-review-2026-12-05.json`. Only factual name/katakana pairs are included. New names without established filter-language evidence appear under All names.

## Updating data

The library includes given names and surnames, excludes Japanese-only names and retains shared-origin names such as Naomi, Ken, Mari, and Yuri. `scripts/inputs/name-policy.json` records approved names, protected shared-origin names, and Japanese-only exclusions. Review origin evidence before approving a new name, including a supplement entry; katakana and locale tags are not origin evidence. Unknown dictionary names are withheld in ignored `scripts/.cache/pending-name-review.json`, rather than automatically added. These withheld entries are not scheduled work. Existing approved spellings can still be refreshed. Use `--source /path/to/JMnedict.xml.gz` for an offline refresh from a saved snapshot.

Before each monthly release, run `python3 scripts/update_names.py` to download the latest JMnedict snapshot and regenerate `dist/names.json` and `dist/meta.json`. Refresh the three Faker input lists from the links above if language coverage needs updating. Review changes, run `npm test`, check the three modes in the browser, and run `npm run build` to regenerate the standalone HTML file. The script caches the downloaded XML under ignored `scripts/.cache/`; credentials are never required. No recurring automation is configured.

## Practical limits

Published alternatives are preserved rather than silently collapsed into a universal pronunciation. Best guess first checks the library, then uses simple spelling rules; unfamiliar English spellings, regional sounds and silent letters may need refinement in Build your own. It is not a learned pronunciation model. Search and conversion run locally; the app makes no conversion API requests. The app uses system fonts and bundled katakana fonts, and makes no automatic external network requests. Source links open external sites only when you choose them. Updating the dictionary is an optional maintenance step that requires an internet connection.
