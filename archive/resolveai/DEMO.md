# Five-minute demonstration

## The claim

“ResolveAI combines assignment knowledge with reviewed lab experience. It shows where its help comes from and retains a verified fix so a later student can retrieve it.”

Do not claim improved accuracy until you run and grade a controlled comparison. Do not claim retraining, automatic exam integrity, official college assignments, or a production-scale deployment.

## Rehearse once

1. Start the app. Open **TA desk → Demo readiness**. Six assignments and nonzero document chunks should appear. Run **Test live generation** after configuring the key if you plan to show the LLM.
2. Open **Assignment mentor → Week 2 CSV data validation**. Select the first example: `CSV DictReader raises KeyError for the name column although the header looks correct.` Leave AI off for the deterministic demonstration; enable it in a separate rehearsal after the live test succeeds.
3. Submit. Show the assignment header passage (RAG), the related delimiter case (CBR), and the component scores under **Why this case matched**. A similar case is a candidate, not proof of the same cause.
4. In a terminal at the project root, run `python demo/csv_bom_demo.py` (`python3` on macOS). The fixture reproduces a KeyError caused by a UTF-8 BOM and verifies that `utf-8-sig` fixes that particular file.
5. Choose **Record attempt / ask a TA**. Paste the controlled result into the attempt box and select **Ask a TA**.
6. Open **TA desk**, enter the launcher's key, and open the queued issue. Use the reviewed fields below. Select **Approve for this lab**.
7. Return through **Assignment evidence & Case Learning Replay**. Click **Replay with current case memory**. The approved BOM case should now appear as newly retrieved. The original answer remains unchanged. Export the replay JSON.
8. Ask the same question in a new session. The reviewed case is now available to the next query. End with an unrelated question inside this assignment, such as `How do I implement Dijkstra shortest paths?`, and show the insufficient-evidence response.

Replay depends on a case being added after the original question. After the first rehearsal, that case already exists: use a separate demo database before the presentation, or demonstrate a different new case. Do not delete a real lab database to reset a demo.

## Reviewed fields for the controlled fixture

- **Title:** CSV DictReader KeyError name column with a BOM header
- **Symptom:** CSV DictReader raises KeyError for the name column although the header looks correct.
- **Checks:** Printed repr(reader.fieldnames); the first header contained a BOM. Ran the controlled CSV fixture.
- **Solution:** Inspect repr(reader.fieldnames). If this UTF-8 file has a BOM, reopen with encoding="utf-8-sig" and verify the name column.
- **Evidence:** Controlled demo fixture reproduced KeyError with utf-8 and read name and mark correctly with utf-8-sig. This is not a collected college-lab outcome.

## What to put in the PPT/report

1. Problem: generic chatbot answers do not preserve the assignment context and local fixes reviewed by teaching staff.
2. Architecture: question + selected assignment → scoped document retrieval and weighted case retrieval → source-bound help → attempt → TA revision → retained case.
3. Demonstration: two screenshots of the same saved question, before approval and after Replay; show source IDs and the newly retained case.
4. Evaluation: compare the four existing pipelines on a fixed test set using the same model, corpus and prompts. Grade reproducible correctness, source support, appropriate abstention, and latency; retain failures. Freeze the case memory for a fair ablation and evaluate learning separately on held-out or later cases. Do not evaluate only on the case just inserted.
5. Limits/future work: obtain official assignments, add instructor-managed course import and authentication, evaluate relevance thresholds and paraphrases, and study allowed assistance under an instructor-defined assessment policy.

The evidence workbench and Replay make the contribution inspectable. They do not substitute for measured experiments or understanding the system.

## Five-day focus

- Day 1: configure API; rehearse the complete flow on the actual presentation laptop.
- Day 2: replace or supplement the sample pack with authorized college material; agree on a small evaluation set.
- Day 3: run and grade the four modes; export real results, including failures.
- Day 4: prepare slides/report with actual screenshots and results; each teammate rehearses one architecture and one failure-handling explanation.
- Day 5: freeze changes and rehearse with and without internet. Keep the reference-mode demo available.

## Engineering evidence from this build

- Backend automated suite: 60 tests passed before final packaging checks; see the delivered verification note for the final count.
- Actual BGE/Chroma integration: 85 chunks indexed; CSV, SQL and Git retrieved scoped hybrid evidence and semantic case matches; SQL-in-Git query abstained.
- Browser flow: question → attempt → TA review → Replay showed one saved case, two current cases, and one newly retrieved reviewed case. Desktop and 390-pixel layout inspected.
- Hosted LLM: not live-verified without the user's new key. Mocked provider tests validate response handling, not external service availability.
