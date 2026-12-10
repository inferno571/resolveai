# Rowcheck

Rowcheck answers one question before a CSV import: **can this file be read as a UTF-8, comma-separated table with named columns?** Drop in a file to see the first broken record, the reason it failed and the relevant documentation. When only the separator or leading UTF-8 signature needs changing, download a corrected copy.

## Run it

Double-click **Start-Rowcheck.cmd** on Windows. On macOS run `bash Start-Rowcheck.command`. The launcher builds the interface and opens **http://127.0.0.1:8770**. First setup requires Python 3.10+, Node 22.12+ and internet for package installation. Normal inspection and source search work offline after setup.

## Where the answers come from

| Source | What it supports |
| --- | --- |
| [RFC 4180, section 2](https://www.rfc-editor.org/rfc/rfc4180.html#section-2) | Record width, spaces and quoting conventions |
| [Python 3.14 CSV documentation](https://docs.python.org/3.14/library/csv.html) | Separators, dictionary headers and physical line numbers |
| [Python 3.14 codecs documentation](https://docs.python.org/3.14/library/codecs.html#encodings-and-unicode) | UTF-8 decoding and the byte-order mark |

The complete reference collection is in `backend/rowcheck/references.json`. It contains eight **editor-written summaries** of specific sections with links. Findings use a direct rule-to-source mapping. The Sources view ranks these summaries using BM25. With an OpenRouter key configured, you can opt into an extractive RAG answer: the model selects relevant passages from the retrieved set. The backend constructs the answer from verified passage IDs. Unknown IDs and free-form model output are discarded. If the provider fails, the interface shows the local search results and labels the fallback.

Double-click **Configure-API.cmd** to enable the optional model setting, then restart Rowcheck. Only a question submitted with that option enabled and the retrieved source notes go to OpenRouter. CSV uploads are parsed in memory by the application server.

## What the checker measures

1. Decode the original bytes. Inspect the first record for comma, tab, semicolon or pipe separators. If several appear outside quotes, ask the user to pick a separator.
2. Parse records with Python's CSV reader. Keep physical line numbers, check quoting, and compare each field count with the header. Empty and repeated column names are flagged for name-based imports.
3. Show measurements and cited guidance. A format conversion preserves cell strings, including whitespace, leading zeroes and embedded line breaks. The download endpoint rechecks the file and compares the converted rows before returning a delimiter conversion.

The target is a table with a header. Dates, totals and other business values are outside the check. An unquoted delimiter inside a value can produce a width mismatch. Only the original data can establish which cells belong together. Limits are 2 MiB per file, 50,000 data rows and 256 columns. The preview displays the header and up to six data records, with up to 12 fields and 120 characters per cell.

## Present it

Open **Try a sample → orders.csv** for a row that needs a human decision. Then open **inventory.csv**, download the corrected copy and recheck it to see the checks pass. See [DEMO.md](DEMO.md) for the short viva explanation.

## Verify or develop

From `backend`, run `python -m pip install -r requirements.txt pytest` and `python -m pytest`. From `frontend`, run `npm ci`, `npm run build` and `npm run lint`. For live development, use `python -m flask --app main run --port 8000` and `npm run dev` in the corresponding folders.

The active backend is `backend/main.py` and `backend/rowcheck/`. The active interface is `frontend/src/`. Earlier ResolveAI code, reports and presentation material are in `archive/resolveai/`; those reports describe the earlier project.
