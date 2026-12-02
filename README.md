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
| Stimulus library | Your own photos (camera or Photos), picture choice per item, photos-first / rotate-all / drawings-only, shareable library files |
| Session data | Results by code and by task, tagging for untagged trials, full log, Share CSV file / Copy CSV / Copy summary |

## Using it in a session

- **Pick the tag first** (top left of every task). Every trial is tagged with it, and the tag stays visible on the score bar, also in Present mode.
- **Present** hides the menus for the learner-facing view. Exit by pressing and holding the button for about a second.
- Score with the bar at the bottom: Correct, Prompted, Incorrect, No response. In arrays the learner's tap scores itself.
- At the end of a session, open **Session data** and tap **Share CSV file**.
- Enter learner initials, not full names. Records stay on the iPad until the RBT starts a new session.

## Your own photos

- Open **Stimulus library**, tap **Take photo** or **Choose photos**, and name each photo. An existing name adds it as another picture of that item; a new name makes a new item under **My photos**.
- Tap any picture on an item to turn it on or off. Tasks rotate through the pictures that are on, and the trial log notes when a photo was shown.
- **Share library file** sends photos and choices to other iPads; **Import library** loads them there. Photos of a learner's family or home are clinical information: keep them on ACT-managed iPads.

## Notes

- This kit supplies stimuli and trial records. Item wording, criteria and scoring come from each instrument's published protocol; the kit stores only area names and codes. It is not affiliated with or endorsed by the publishers of VB-MAPP, ABLLS-R, AFLS or PEAK.
- Built-in pictures are emoji artwork (Apple's set on iPads, Noto Color Emoji elsewhere). Coins, bills, signs and clocks are simplified generic drawings; practice with the real thing too.
- Files: `index.html` (the app), `sw.js` (offline cache), `manifest.webmanifest` and icons (home-screen install).

## Tests

Browser tests (Playwright) cover every page in every skin, tagging, the photo library, iPad sizes and offline use. Run them from the repo root with `bash tests/run_all.sh`.
