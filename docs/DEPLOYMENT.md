# Deployment (Streamlit Community Cloud)

**Status: prepared, NOT deployed.** No public URL exists yet - deploying needs your GitHub account.

Suitability: suitable. Only relative paths are used, `requirements.txt` is complete, data files are small (~2 MB), no secrets or APIs.

Steps you must do:
1. Create a GitHub account/repo (e.g. `sahulat-data-intelligence`) and push this folder (`git init`, `git add .`, `git commit`, `git push`).
2. Go to https://share.streamlit.io → sign in with GitHub → **New app**.
3. Repository: yours · Branch: `main` · Main file path: `app.py` → **Deploy**.
4. Copy the public URL it gives you into the README.
