# Round 2 submission — 30 November, 11:59 PM IST

## Required
- [ ] Public GitHub URL, verified signed out
- [ ] Team-owned original contributions consistent with organizer rules
- [ ] Docker Compose configuration and port 3000 tested from a fresh clone, no .env or secret keys
- [ ] Voice capture and playback tested in actual browser
- [ ] Two separate browser profiles successfully complete Memory Rescue by voice
- [ ] Persistent data verified after container restart (do not use down -v)
- [ ] Public/unlisted YouTube demo ≤ 3 minutes, tested signed out
- [ ] PDF pitch deck includes actual readable text on all four required topics
- [ ] One final submission only; optional live link is not a requirement

## Demo script (2m40s–2m55s)
0:00–0:25: Older adults with memory difficulties struggle with notes, search and repeated calls to family. Smriti makes shared personal information accessible through speech.
0:25–0:55: Ask where the passbook is. Show the missing-information response and speak consent to ask family.
0:55–1:25: Switch to paired caregiver window. Open request and speak the answer. Confirm it.
1:25–1:55: Switch back. Show the received response, ask again by voice, and hear the attributed answer.
1:55–2:20: Demonstrate a saved location and a diary summary if tested. Show evidence and source.
2:20–2:45: Explain key-free startup and the persistent, permission-scoped database. Mention actual limitations and launch pilot.

## Pitch deck outline
1. Problem & solution: Everyday Access for All; replacing notes/search/caregiver coordination with voice; Memory Rescue.
2. Users & reach: early-stage cognitive impairment in Indian households, family caregivers. Verify the national dementia estimate before citing; distinguish potential users from pilot reach.
3. Dependencies & resilience: browser speech recognition and synthesis; may depend on browser/network/installed voices; text recovery; SQLite/FastAPI; no paid API key; future local speech and semantic retrieval. Do not claim full RAG or local speech is implemented.
4. Launch: proposed supervised pilot with consenting households via memory clinics and elder-care organizations; assess independent task completion, successful voice rescue, caregiver time, errors; expand language coverage based on actual feedback.

## Evidence log
API tests run in authoring environment; see test output delivered with project. Record your own Docker/browser tests here before recording. No claim of clinical efficacy or production security.
