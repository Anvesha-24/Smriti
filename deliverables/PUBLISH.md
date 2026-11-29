# Publish the GitHub repository (Windows)

Create a new **public** repository named `smriti-memory-rescue` on https://github.com/new. Do not initialize it with a README, license or gitignore because those files already exist or may be added by your team. Open the extracted project's root in VS Code. After reviewing and contributing your own code, run:

```powershell
git --version
git init
git add .
git status
git commit -m "Build Smriti voice-first memory rescue prototype"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/smriti-memory-rescue.git
git push -u origin main
```

Replace YOUR-USERNAME with your own GitHub username. If Git asks for identity, configure `git config user.name "Your Name"` and `git config user.email "your-email"` in this repo. Authenticate using GitHub's browser sign-in or VS Code. Never share a token or password in chat. Review `git status` and the staged files before committing; local database, .env and virtual environments are ignored.

Open the public repo in an incognito browser. Ask a teammate or friend to run:

```powershell
git clone https://github.com/YOUR-USERNAME/smriti-memory-rescue.git
cd smriti-memory-rescue
docker compose config
docker compose up --build
```

Verify http://localhost:3000, complete the voice rescue scenario, and restart with `docker compose restart`. Verify that the saved memory remains. Do not use `docker compose down -v` because it deletes the prototype's persisted data. Submit only after successful testing. You can omit the optional live link.
