# Digital Stimulus Kit

One iPad app with the stimuli and trial scoring for four assessments: **VB-MAPP, ABLLS-R, AFLS and PEAK**. Pick a skin and the menus, tag codes and session summaries switch to that instrument. It works offline once it has been opened online, and data stays on the device.

## On an RBT iPad mini

1. Open the site in Safari.
2. Tap **Share**, then **Add to Home Screen**, then **Add**.
3. Launch it from the home screen icon. It runs full screen, works without internet in clients' homes, and keeps its session data and photos between launches.

## Skins

Choose the skin from the **Skin** menu at the top. The choice is remembered on the device.

| Skin | Menu organized by | Tag codes on each trial |
| --- | --- | --- |
| VB-MAPP | Milestone domains (Mand, Tact, Listener, VP-MTS…) | Milestone and level, e.g. `Tact 5` |
| ABLLS-R | The 25 lettered skill areas (A Cooperation & reinforcers … Z Fine motor) | Area letter and item number, e.g. `G12` |
| AFLS | Modules and skill areas (Basic living, Home, Community, School, Vocational, Independent living) | Area and item, e.g. `Community: Money 4` |
| PEAK | Modules (DT, G, E, T) | Module and program code, e.g. `PEAK-E 4B` |

Each task suggests the areas that usually fit it, and every area of the instrument is still available. **Session data** groups results by the codes of the current skin, and the CSV has instrument, code and (for VB-MAPP) level columns.

## Pages

| Page | What it does |
| --- | --- |
| Requests (mand) | Reinforcer board and action board with prompt levels, mands per minute, photo reinforcers |
| Labels (tact) | ~250 objects in 14 categories, actions, colors, shapes, adjectives, prepositions, emotions, community helpers |
| Receptive (listener) | Arrays (field 2–10, spoken instruction, auto-scored tap), own body parts, directions at three levels |
| Visual performance / matching | Identical, non-identical, color and shape matching; sorting; patterns; block design; size order; inset puzzles |
| Imitation, echoic, intraverbal | Leveled card decks with answer keys |
| Function, feature, class | Questions with distractors that never share the answer |
| Scenes | Six picture scenes for labeling, searching and free description |
| Reading, writing & math | Letters, sight words, word–picture match, numbers, counting, give-me-N, more/fewer, number–quantity, tracing pad |
| Spelling | Build picture words or spoken sight words from letter tiles |
| Money | Coins and bills: name, touch, value, count, make an amount, enough money?, next-dollar |
| Time & calendar | Read a clock, match digital to analog, set the clock, days and months, find dates on this month's calendar |
| Signs & safety | 26 community and safety signs: name, touch, meaning, which sign means… |
| Self-help routines | 24 task analyses (basic living, home, community, school, vocational) scored per step I/V/G/M/P/X, a learner-facing visual schedule, and your own routines |
| Sequencing | Put the steps of a routine in order |
| Preference assessment | Paired choice and MSWO with ranked results |
| Equivalence (PEAK-E) | Picture / abstract symbol / made-up word classes; train A→B and B→C with feedback, test reflexivity, symmetry, transitivity and equivalence with none |
| Transformation (PEAK-T) | Same/different, opposites, bigger/smaller, derived comparison with symbols, perspective taking (I/you, here/there, now/then) |
| Play, social & group | Session timer, renamable tallies, interval sampling with a beep |
| Picture bank | 2,148 real photos from ACT's picture library in 31 topics (animals, food, actions, emotions, clothes, vehicles, body parts, opposites, go-togethers, sequencing, telling time, coins, sight words and more): browse, tact, listener arrays, identical and non-identical matching, match the opposite, what goes with it, put the steps in order. In every skin's menu |
| Stimulus library | Your own photos (camera or Photos), picture choice per item, photos-first / rotate-all / drawings-only, shareable library files |
| Your own materials | A plain trial scorer for items that need real objects, people or places |
| Session list | A learner's targets in order, each opening its task already set up; send the list to a therapist as a link |
| Outcomes | One learner's assessment results over time: score every item, a grid colored by the assessment that first reached each point, a summary by domain and a target list |
| Session data | Results by code and by task, tagging for untagged trials, full log, Share CSV file / Copy CSV / Copy summary |

## Using it in a session

- **Pick the tag first** (top left of every task). Every trial is tagged with it, and the tag stays visible on the score bar, also in Present mode.
- **Present** hides the menus for the learner-facing view. Exit by pressing and holding the button for about a second.
- Score with the bar at the bottom: Correct, Prompted, Incorrect, No response. In arrays the learner's tap scores itself.
- At the end of a session, open **Session data** and tap **Share CSV file**.
- Enter learner initials, not full names. Records stay on the iPad until the RBT starts a new session.

## ABLLS-R items and tasks

Picking a skill and item opens the kit task that fits it and fills in the settings; the field size stays with the assessor. The same tasks open from a score row, a target or the session list. Items with no ready-made task open **Your own materials**. That includes picking one on a task page, so the last task's pictures never stay up under another item's code. **Sort into groups** sorts by category, function or feature (`SORTS`, the kit's own groups). The item-to-task list is `ABL_TK` in `index.html` (codes and the kit's own task names only).

A session list link (`#plan?ablls=C17~4,G4`) holds item codes and field sizes, never the learner. An iPad home-screen app does not share data with Safari, so there the therapist pastes the link into **Session list**.

## Score levels from your own ABLLS-R file

On a task page, the button **(item): goal and score levels** opens the item's row over the task, with a short note on how to score. On the Score tab, **Score levels** draws one item's row from the ABLLS-R PDF that staff load on that device (**Choose the PDF**, once). The file stays in the browser's storage and is never uploaded or committed here; the kit holds only the row positions (`PROTO`) for ACT's 93-page copy. Pages are drawn with pdf.js 3.11.174 (Apache 2.0, `vendor/pdfjs/`).

## Shared scores

Off until `sync-config.js` has the two links from [`sync/README.md`](sync/README.md). Then staff sign in once a month per device, and the same initials show the same assessments and trials on every signed-in device.

## Outcomes

Open **Outcomes** in any skin. It is the kit's version of ACT's ABLLS-R Tracker.

- Type the learner's initials at the top, then start an assessment (date, assessor, label). A new assessment can start from the previous scores, so new gains show in their own color. **Show a sample learner** fills the page with made-up scores for demos.
- **Summary**: total points, change since the last assessment, points over time, and progress by domain. **Grid**: one box per point, colored by the first assessment that reached it. **Score**: tap a score, NT (needs testing) or CD (cannot do), star a target, add a note. **Targets**: current targets, suggested next items, and **Practice**, which opens the matching page with the tag already set.
- Scored trials tagged to an item appear beside it as kit trials (correct without prompts / total). They never change a score. Starting a new session clears the trial log but keeps these counts.
- ABLLS-R has 544 items and 1,484 points, following the score column of the published protocol. Until December 2026 the kit used the tracker's item list, which had wrong points for some items. Scores saved then that no longer fit are set aside and flagged **Score again**; every other score is kept as it was.
- VB-MAPP has 170 milestones scored 0, ½ or 1. The kit does not hold item lists for AFLS and PEAK, so those skins list the items you tag or add, on a not yet / emerging / mastered scale that is the kit's own, not the published score.
- Outcomes stay on the device and do not sync with the tracker sheet. **Save outcomes file** backs a learner up or moves them to another iPad (**Import file** there); **Export CSV** and **Print** are for the chart.

## Your own photos

- Open **Stimulus library**, tap **Take photo** or **Choose photos**, and name each photo. An existing name adds it as another picture of that item; a new name makes a new item under **My photos**.
- Tap any picture on an item to turn it on or off. Tasks rotate through the pictures that are on, and the trial log notes when a photo was shown.
- **Share library file** sends photos and choices to other iPads; **Import library** loads them there. Photos of a learner's family or home are clinical information: keep them on ACT-managed iPads.

## Picture bank

- Open **Picture bank**, pick a **Topic** (and a **Set** where a topic has them, such as Quarter past in Telling time or Animal puppets in Animals), then pick a **Task**. Trials are tagged to the milestone or code you choose, like every other page.
- Bank photos also join the built-in items they match: 470 photos attach to 153 common objects, plus actions (running, sleeping …) and emotions (happy, sad, mad …). Tact, Listener, matching and LRFFC then rotate real photos alongside the drawings. In **Stimulus library** they carry a small "bank" badge; tap one to turn it off for that item, or untick **Use picture-bank photos** to turn the bank off entirely. Toys and puppets count as more pictures of the animal or object (a toy dog is another dog).
- Tap **Save for offline** on the Picture bank page once on Wi-Fi to store all 2,148 photos (about 51 MB) on the iPad. Photos already viewed are saved automatically.
- Source: Dropbox `/Josh Pritchard/All Language pictures`. To rebuild after adding photos there: unzip the folder and run `python3 tools/build_bank.py <unzipped folder> . tools/labels_override.json` from the repo root. It resizes to 640 px, turns file names into clean labels and writes `bank/bank.json`. `labels_override.json` holds labels for the 182 photos that only had camera file names (the 144 clocks in Telling time, plus books, dolls, teddy bears, sunglasses and faces).

## Notes

- This kit supplies stimuli and trial records. Item wording, criteria and scoring come from each instrument's published protocol; the kit stores only area names and codes. It is not affiliated with or endorsed by the publishers of VB-MAPP, ABLLS-R, AFLS or PEAK.
- Built-in pictures are emoji artwork (Apple's set on iPads, Noto Color Emoji elsewhere). Coins, bills, signs and clocks are simplified generic drawings; practice with the real thing too.
- Files: `index.html` (the app), `sw.js` (offline cache), `manifest.webmanifest` and icons (home-screen install).

## E-paper cards

`cards.html` (the **E-paper cards** button at the top) sends a stimulus to an e-paper card loader: pick a
picture-bank photo, a word or emoji, or a stimulus photo, check the 6-colour preview and tap **Send to card**.
The loader's firmware and wiring guide are in `firmware/loader/`. Card pictures are stored in the kit's
Supabase project (`supabase/*.sql`, settings in `cards-config.js`): the page adds a job to `card_jobs`, the
loader polls for it and reports back through the public ntfy.sh relay, so send stimulus pictures only, never photos of learners or their homes.

## Tests

Browser tests (Playwright) cover every page in every skin, tagging, the photo library, iPad sizes and offline use. Run them from the repo root with `bash tests/run_all.sh`.
