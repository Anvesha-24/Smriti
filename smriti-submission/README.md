# Smriti — Memory Rescue

A voice-first prototype for people experiencing memory difficulties and their family caregivers. **Use invented names and memories only.** This is not a clinical tool or production-ready health-data service.

## Run (Windows, macOS or Linux)

Install Docker Desktop, start it, and open a terminal in this folder:

```sh
docker compose up --build
```

Open http://localhost:3000 in Chrome or Edge. No .env, API key or model download is required. The database persists in a named Docker volume. First build requires internet access for Python packages and the base image. Browser recognition may require an internet connection and browser support; the browser may send speech to its own service. Browser speech synthesis depends on installed voices. Text remains available if speech fails. This release does not use a local Whisper model or external LLM.

Without Docker, for development only (Python 3.11+):

```sh
python -m pip install -r requirements-dev.txt
python -m uvicorn app:app --host 127.0.0.1 --port 3000
```

On Windows you can use `py` instead of `python` if that is your installed launcher. A virtual environment is recommended.

## Demonstrate the core flow

1. In Chrome at localhost:3000, create a patient space using the synthetic name Sunita. Copy the one-time invite code.
2. Open a separate incognito window or different browser profile at the same URL. Enter the synthetic caregiver name Priya and the code, then join.
3. In Sunita's window, choose English (India), tap the microphone and say `Where is my bank passbook?`.
4. Smriti has no answer and asks permission to contact family. Tap the microphone and say `Yes` (or use the confirmation button).
5. The request appears in Priya's window (polling every 3.5 seconds). Click Answer by voice, tap the microphone and say `I kept it in the second drawer of the cupboard`. Confirm by saying Yes.
6. In Sunita's window the answer appears with the caregiver's name. Ask `Where is my passbook?` aloud. It retrieves the newly stored response and reads it aloud. No second request is needed.
7. Try `I kept my keys under the pillow`, confirm, then ask `Where are my keys?`. For diary: `I went to the park today`, confirm, then ask `What did I do today?`.
8. Show the memory timeline and source evidence. Test a different household to demonstrate separation.

Hindi/Hinglish recognition is selectable; parsing supports a narrow set of English and Romanized Hindi patterns and a small alias vocabulary. It is not general multilingual language understanding. Spoken templates are English. The clarification example `Where is my bank wali book?` works on text, but live transcription may vary. Test it yourself before using it in the recording.

## Design

- Browser microphone recognition → conservative intent parsing → explicit confirmation → SQLite persistence → scoped retrieval → templated answers → browser speech synthesis.
- Separate bearer-token sessions for patient/caregiver, with a one-time invite code. Credentials are random and stored hashed server-side. They are not passwords or external API keys.
- Memory Rescue records pending questions, deduplicates outstanding requests by subject, and commits a caregiver answer and its new source-attributed memory in the same database transaction.
- Memory history is append-only within the prototype; conflicting reports are shown with attribution. A report is not independently verified truth.
- SQLite WAL, indexes and household-scoped queries keep the demo small. Polling provides updates across browser windows. The current retrieval is structured/lexical, not embeddings or an LLM-based RAG pipeline.
- Limitations: no production identity recovery, session revocation, account deletion, encryption-at-rest management, proactive notifications outside the open app, semantic embeddings, comprehensive temporal reasoning or full Hindi output. Diary uses recording date rather than inferred event date. No voice cloning. Do not deploy with real personal data. For scale, move persistence to PostgreSQL, add revocation/deletion and consent management, and introduce model/provider interfaces and validated multilingual extraction.

## Tests

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

API tests cover startup, paired roles, complete rescue workflow, deduplication, authorization, one-time invites, cross-household isolation, spatial descriptions, diary, conflicting records, supported cross-language text and database persistence.

Manual checks still required: Docker clean build, browser microphone and speech synthesis, end-to-end voice workflow, restart with persistent volume. The text alternative is useful for debugging but cannot substitute for the voice demo.

## Release checklist

See SUBMISSION.md. Review and extend the code yourselves; do not represent AI-generated work as independently team-written. Confirm the hackathon's AI assistance/originality rules before submitting.

## Windows shortcuts and additional checks

Double-click `START-WINDOWS.bat` after Docker Desktop is running. Open http://localhost:3000 when Uvicorn starts. `TEST-WINDOWS.bat` creates a local virtual environment and runs API tests (requires Python and network for the first install). The browser test is optional: with the app running, install Playwright (`python -m pip install playwright` and `python -m playwright install chromium`), then run `python scripts/browser_smoke.py`. It exercises the real UI via text recovery, not speech recognition. The browser script could not be executed to completion in the authoring environment because local navigation was blocked.

Historical follow-up example: save two locations for keys, ask where the keys are, then ask `Where were they before that?`. This returns the immediately previous stored report, not a reconstructed real-world timeline. Ambiguous compound object recordings are rejected; record one location at a time.

The pitch deck, test evidence and recording instructions are in `deliverables/`. Start with `deliverables/START-HERE.md`.
