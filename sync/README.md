# Shared scores

Typing a learner's initials on any signed-in device brings up the same assessments and trials. Scores live in one private Google Sheet, and only the organization's own Google accounts can sign in. Each device keeps its own copy, so the kit still works offline and catches up later.

## Set up (once, about 10 minutes, with a work account that will stay)

1. Make a new Google Sheet named **Stimulus Kit Scores**. Share it with nobody, or only with people who may see every learner.
2. **Extensions > Apps Script**. Replace the code with `Code.gs` from this folder. In **Project Settings**, tick *Show "appsscript.json" manifest file* and paste in `appsscript.json`.
3. Pick **setup** and press **Run**, then allow the permissions: this one sheet, and the email address of whoever signs in.
4. **Deploy > New deployment > Web app** named *Sign-in*. Execute as **Me**, access **Anyone within (your organization)**. Its link goes in `signIn` in `sync-config.js`.
5. **Deploy > New deployment > Web app** named *Kit*. Execute as **Me**, access **Anyone**. Its link goes in `api`. The kit is a public page, so its requests cannot carry a Google sign-in; this link answers only with a device token.
6. Publish the kit. Staff open **Outcomes > Share across devices**.

After changing `Code.gs`, use **Deploy > Manage deployments** to give *both* deployments the new version, so the links stay the same.

## Who can see what

- Any staff member who signs in can open any learner whose initials they type. Openings are listed in the **Log** tab.
- A device stays signed in for 30 days (`TOKEN_DAYS`). To cut one off sooner, type `yes` in the last column of its row in **Devices**.
- Two learners with the same initials would share one record. Use codes that are unique.
- Deleting an assessment deletes it for everyone. The sheet's version history still has it.

## How it merges

Each item keeps the time it last changed, and the newer change wins, item by item (`mergeAsm`, the same in the kit and in `Code.gs`). Trials are stored per device, session, day and learner. `tests/test_sync.py` runs two browsers against `Code.gs` with stand-ins for Google's services.
