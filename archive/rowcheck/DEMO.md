# Rowcheck demo

**Opening line.** “A CSV can look right in a spreadsheet and still import into the wrong columns. Rowcheck reads the actual file, points to the affected line and offers a corrected copy when it can preserve every cell.”

1. Open **orders.csv** from the sample buttons. The header defines four fields. Line 4 contains five. Open the RFC 4180 citation. The program can count fields, but only the author can tell whether “Pune, West” was one intended value. There is no automatic download for this file.
2. Choose **Check another file → inventory.csv**. This export has a leading UTF-8 signature and uses semicolons. Download the corrected CSV, then drop it back into the inspector. The three data rows pass. The value “Folder, blue” remains one cell.
3. Open **Sources** and search “Why is there a hidden character in my header?” The retrieved note links to the Python codecs manual. Search “How do I make pancakes?” to demonstrate an empty result.

**Where does RAG fit?** The parser establishes the file facts. BM25 ranks notes from three named publications. The optional language model selects which retrieved notes answer a documentation question. The server checks the IDs and displays the corresponding notes. Local search and file inspection work with no API key.

**Boundary.** Passing means the file meets the structural checks. A total or date in the wrong business format needs a separate schema.
