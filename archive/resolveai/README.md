# ResolveAI

ResolveAI helps a coding lab keep the fixes that work on its machines. Students paste an error, run a diagnostic check and keep a shareable issue with their attempts. A teaching assistant can review the issue and publish a short solution for the next student.

## Run the workspace

On Windows, double-click **Start-ResolveAI.cmd** in the project folder. It installs any missing core dependencies, builds the web app and opens **http://127.0.0.1:8765**. The launcher displays the TA desk key. Keep the launcher window open while using the app. First-time setup needs Python 3.10+, Node 22.12+ and access to the package registries.

For development, open two terminals:

```bash
cd backend
python -m venv .venv
# Activate .venv first. On Windows use .venv\Scripts\activate.
pip install -r requirements-lab.txt
uvicorn main:app --port 8000
```

```bash
cd frontend
npm ci
npm run dev
```

The Vite dev server proxies API requests to port 8000. To see your local TA key, run `python launch_lab.py --show-key` in the backend environment. Set `LAB_TA_KEY` in the backend environment or .env for a shared installation. Point `SQLITE_DB_PATH` to durable storage there. The default launcher listens on the local machine. A shared lab deployment requires a network-accessible host. Docker Compose serves the web app on port 80 and persists data through the backend data mount.

## Walk through a lab issue

1. On Diagnose, load **Python import error** and submit it.
2. Run the displayed IDE and terminal checks. Paste their executable paths. The workspace gives a different next step when the paths match and when they differ.
3. Record an attempt. Select **Worked for me** or **Ask a TA**. Both enter the review queue. Each issue link can be reopened in another tab.
4. Open **TA desk**, enter the key and open the issue. Review the log and attempts. Write the public title and the exact fix before selecting **Approve for this lab**.
5. Open a separate browser profile, submit the same import error and inspect **Why this step?**. The case now appears as a TA-approved fix. In **Lab fixes**, it is searchable alongside the reference guides.

Issue links give read access to the log and attempts. Only the creating browser can update student progress. Clearing browser storage loses access to that browser’s history. Publication copies the TA’s title and solution and the environment into the shared library. Older saved diagnoses remain available at their original links with the fields previously recorded.

## Diagnosis and evaluation

The ten built-in Python, pip and Git guides work without a model. Each check has an expected result and an exact guide passage. The 55 starter cases are reference material. Only a TA-reviewed issue receives the lab approval label.

For an unfamiliar error, the workspace tries the configured model with manuals and similar cases. If inference is unavailable, it searches the case references and can hand the issue to a TA. To enable dense retrieval and model-backed comparisons, install the full stack in the backend environment with `pip install -r requirements.txt`, set `OPENROUTER_API_KEY` in `backend/.env` for the default `nvidia/nemotron-3-ultra-550b-a55b:free` model (or set `LLM_PROVIDER=ollama` for local inference) and run `python -m data.seed_loader`. Ollama requires the configured model to be installed and running. The embedding model is fetched at first use.

**TA desk → Evaluation** runs the same prompt in four modes using one provider. Inspect the cited passages, reproduce the proposed fix and grade both the outcome and source support. The comparison reports run time and aggregates the reviewer’s grades for each provider in this browser. Unavailable runs show an error.

## Verification

Run `npm run build` and `npm run lint` in frontend. Run `python -m pytest tests` in backend with the development dependencies installed. The workflow tests cover every guide, saved links, different interpreter paths, owner permissions, concurrent approval, reuse by another student and filtering of invalid model citations. Ten additional checks reproduce errors in temporary Python and Git environments. The externally managed environment exercise uses a temporary marker file.
