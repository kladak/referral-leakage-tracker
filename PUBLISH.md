# Publishing this repo (not done)

This is a local git repo only. There is no remote, and nothing has been pushed.

Suggested public name: `referral-leakage-tracker` under github.com/kladak (Karim's existing GitHub). Alternative: `tennr-demo`.

After Karim OKs a public push:

```bash
cd /workspace/tennr-demo
# confirm .venv and .env are not in the commit (they are gitignored)
git status
git remote add origin git@github.com:kladak/referral-leakage-tracker.git
git branch -M main
git push -u origin main
```

Do not add secrets. All data is synthetic. Keep SYNK out of the README and any outreach copy. Use the repo URL in the Tennr and Stedi drafts only after the repo is public.
