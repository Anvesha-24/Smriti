# Smriti | Round 2 handoff

Deadline: November 30, 11:59 PM IST (one submission only).

1. Extract the ZIP to a normal local folder. Open the folder containing `docker-compose.yml` in VS Code. Start Docker Desktop and double-click `START-WINDOWS.bat` or run `docker compose up --build` in the VS Code terminal. Open http://localhost:3000 in Chrome. Do not create a .env or add keys. If Docker is unavailable, use the Python development instructions in README.md, but verify Docker before submitting.
2. Test the two-browser voice scenario in DEMO-SCRIPT.md. If voice does not work, troubleshoot microphone permissions and browser/network; try Chrome and Edge, but don't present text as voice. Keep the patient and caregiver windows separate. Only fictional information should be used.
3. Make and test your own substantive team contributions; check organizer AI-assisted coding rules. The code here is AI-assisted, not evidence of independently authored team code. Review everything before submitting.
4. Publish the folder in a new public GitHub repository using the commands in PUBLISH.md. Do not upload personal data, API tokens, local databases or .env. Ask someone else to clone it, run `docker compose up --build`, and verify the page opens with no keys. Test microphone and persistence; do not delete the data volume.
5. Open `pitch-deck.pdf` and review it. It is written for the actual prototype, not the planned LLM/semantic-RAG roadmap. Update statements if you change implementation. The broader dementia prevalence figure is not a count of eligible users.
6. Record your real demo (under 3 minutes) following DEMO-SCRIPT.md. Upload it to YouTube as Public or Unlisted and check the link in a signed-out browser. The recording must show voice working; a script or backend test is not the demo video.
7. Submit the public GitHub URL, YouTube URL and PDF. Optional live link can be omitted. Do not submit twice.

## Verification status at handoff

- 12 API tests passed in the authoring environment; JavaScript syntax validated.
- Python HTTP startup and key-free main page smoke check performed; see HTTP-SMOKE.txt.
- Docker configuration supplied but Docker is not installed in the authoring environment.
- Browser test attempted but local navigation was blocked. Actual microphone recognition, playback and clean Docker build remain mandatory manual checks.
- GitHub repository and YouTube video have not been published. They require your own accounts and actual live recording. No live hosting is provided.
