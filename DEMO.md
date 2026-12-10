# ResolveAI lab demo

**What to say.** “ResolveAI helps a student decide what to check after a coding error. It retrieves a short guide from Python, pip or Git documentation and shows the command, expected output and source. The student can keep the fix after confirming it worked.”

1. Pick **Python import error**, then **Diagnose error**. Explain that the traceback establishes a missing import. It leaves open whether the IDE and terminal use different interpreters.
2. Expand **Similar lab case** to see the result of a reproduced exercise. Open **Why this step?** and follow the Python link. For a simulated example, compare `C:\Lab\.venv\Scripts\python.exe` with `C:\Python312\python.exe`. Then enter the first path into both fields. Show how the next check changes.
3. Use **Record my fix** to enter the outcome of a real test or a clearly labelled demo observation. Re-submit the same error and show the note reappearing under **Your previous fix**.
4. Try an unrelated error such as `AudioDeviceError: output device unavailable`. With AI enabled, inspect the generated hypothesis and its evidence labels. For a coursework example, choose Programming lab and describe an IDE build error on your PC. Switch off AI to try the local checks.

**Where AI fits.** The local search can run the whole demo offline after setup. With AI enabled, the selected text provider receives the submitted problem, lab context when selected and retrieved evidence. Open Why this step? to inspect the support for each check.

## Desktop demonstration

Open **ResolveAI.exe**, choose **Silent headphones**, and click **Troubleshoot**. When ResolveAI proposes **Sound output**, expand **View PowerShell command** and click **Allow**. Read the line marked **Default media output**. If it names the monitor while the user expects headphones, test the headphones in Windows Sound settings. If it already names the headphones, check the app's output selection next. The device names come from the demo PC. You can run this example with AI switched off.

To demonstrate Live, open **Diagnose → Live Troubleshooter**, start a session and ask “Which device is Windows sending my sound to?” Approve the proposed check to send its reading to Gemini and hear the explanation. Declining returns a declined status.

For a manual comparison, under Check my setup, pick Sound output and Run check. Point out the endpoint Windows marks as the default. Use Play test tone and confirm where it plays. Select the intended output in Windows Sound settings, click Check again and show the previous reading. Replay the tone. This demonstrates the student's observation alongside the Windows measurement.

For a software-only demo, choose Python package and enter the full interpreter path from your IDE. Check the import name in that environment. Use reading in diagnosis to review the measurement before sending a question to your selected text model.

## Lab sources walkthrough

Choose **Database lab** in Diagnose and load **SQLite constraint failure**. For an offline demonstration, switch off AI. Submit the report and open the SQLite entry under **Sources matched to your report**. The note explains which violations a foreign key check can identify after a rejected insert. Choose **Back to error → Sources** to see the references for this workspace and search them directly.
