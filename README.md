# ResolveAI

ResolveAI helps students troubleshoot common Python, pip and Git lab errors. Paste terminal output, run a diagnostic check and compare the result with the expected output. Each step includes a link to the manual that supports it.

## Windows desktop

Double-click **ResolveAI.exe** in this project to use your existing configuration. To use it on another Windows x64 PC, extract **dist/ResolveAI-Windows.zip** and open **ResolveAI.exe** inside the extracted folder. Keep the runtime files together. The portable build includes Python and the compiled interface and opens a dedicated Microsoft Edge application window.

On **Diagnose**, describe a symptom and click **Troubleshoot**. For example, choose **Silent headphones**. ResolveAI proposes a sound output check and shows what it reads. **Allow** runs the check once and displays the Windows reading. **Decline** continues with the original report alone. The permission card lets you choose whether the text model receives the reading for interpretation.

Under **Check my setup**, you can also choose a check and run it manually. The results stay on the device until you choose **Use reading in diagnosis** and submit the report with AI enabled. Checks use Windows APIs or fixed PowerShell scripts. **Check again** compares two readings in the current view. The Python probe uses the specified local interpreter and checks standard paths without importing the module. Editable installs, user-site packages and custom IDE paths can require a manual import check.

Open **Check my setup → Provider keys** for Gemini and OpenRouter credentials. Under **Diagnose → Text model**, choose Gemini 4 Hydrogen, Gemini 3.8 Flash, Gemini 3.5 Flash-Lite or NVIDIA via OpenRouter. ResolveAI remembers your choice. To change providers, choose another model. The selected model handles check selection, guide matching and text diagnosis. The result shows the model that answered. Windows protects saved keys for the current account. The portable archive contains no personal keys. Open **Diagnose → Live Troubleshooter** to start a voice or screen-sharing session. It accepts typed questions and optional microphone input, plays spoken answers, and can send one frame per second from a selected window or screen. Use **Stop sharing**, **Mute microphone** or **End session** at any time. Live Troubleshooter can request a Windows check. Each request needs your approval before the app reads the PC and sends its result to the session. Voice and screen sharing require a Google key with Live API access. If the session fails, choose **Use NVIDIA text troubleshooting**. [Gemini Live](https://ai.google.dev/gemini-api/docs/live-api)

To rebuild on Windows with the project dependencies installed, run `backend\.venv\Scripts\python.exe desktop\build.py`. This uses the installed CPython runtime, npm and the Windows .NET Framework C# compiler.

## Browser version

Double-click **Start-ResolveAI.cmd** on Windows or run `bash Start-ResolveAI.command` on macOS. First setup requires Python 3.10+, Node 22.12+ and internet access for dependencies. The launcher opens a browser and prints the local address. Keep the launcher window open during the demo. If Windows denies or occupies the preferred port, the launcher automatically tries another local port and opens that address.

## One walkthrough

Choose **Python import error**, then **Diagnose error**. Print the interpreter path in the failing IDE and in the terminal where the package was installed. Paste both paths into **Compare your results**. Different paths suggest checking the IDE's interpreter selection. Matching paths suggest checking the package installation and import name. The comparison uses the supplied path strings. The app never runs the pasted command.

Under **Why this step?**, open the Python reference for `sys.executable`. After verifying a fix yourself, choose **Record my fix**. The same browser can recall that note for the same matched error line. Notes are personal observations, so check the project environment before reusing them.

## Sources and retrieval

The offline index contains 203 passages from 30 references. These include 196 Python, pip and Git manual excerpts and seven lab notes drawn from GCC, SQLite, PostgreSQL, Microsoft Learn, Texas Instruments and Wokwi documentation. The six guides cover missing imports, indentation, invalid JSON, missing requirements files, working outside a Git repository and an existing Git remote. Expand **Why this step?** for a retrieved passage and its upstream link. Use **Sources** to search the full collection.

See [RAG_PIPELINE.md](RAG_PIPELINE.md) for all source URLs, dataset counts, a worked diagnosis, method citations, the retrieval benchmark and its limitations. With a Gemini or OpenRouter key configured through **Configure-API.cmd**, AI is enabled by default. Unfamiliar errors get generated diagnostic checks. Describe the problem on your own PC. For coursework, choose a lab subject to get subject-specific checks online or offline. The normal demo works locally without a key.

## Verify

In `backend`, run `python -m pip install -r requirements.txt pytest` and `python -m pytest`. In `frontend`, use `npm ci`, `npm run build` and `npm run lint`. For development, use `python -m flask --app main run --port 8000` and `npm run dev` in the respective folders.

[DEMO.md](DEMO.md) contains a short presentation walkthrough. Earlier reports and the broader lab workspace are in `archive/resolveai/`. Their feature lists describe the earlier version.
