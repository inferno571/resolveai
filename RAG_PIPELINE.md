# How ResolveAI finds evidence for a coding error

**Viva version.** “When a student pastes an error, ResolveAI identifies a supported issue, retrieves passages from the official Python, pip or Git manuals, and offers a check the student can run. The student can open the exact passage behind the check. For a missing Python module, comparing the IDE and terminal interpreter paths helps decide what to investigate next.”

## A diagnosis you can demonstrate

Pick **Python import error** and click **Diagnose error**. The sample says that importing NumPy failed even though pip reported it installed. That establishes a failed import. It leaves the cause open.

| What the app does | What the student learns |
| --- | --- |
| Matches the final error text to the missing-module guide | The first question is which Python installation ran the import. Reinstalling a package immediately would leave that question unanswered. |
| Shows `print(sys.executable)` in the IDE and the corresponding terminal command | Both checks retrieve the same passage, `py-library-sys-b091e6b4832e`. Expand **Why this step?** to read what the interpreter attribute measures. |
| Compares the two paths the student enters | Different paths give a reason to check the IDE’s interpreter selection. Matching paths lead to checking the package installation and import name. A path comparison alone cannot establish whether NumPy is installed. |
| Shows the related lab case when its wording fits | The reproduced exercise demonstrates how the wrong interpreter caused a similar symptom. The student verifies the outcome by retrying their own import. |

The quoted manual, the lab’s suggested check, and the student’s observed result are three distinct pieces of evidence. The Python manual defines the interpreter attribute. The lab authored the comparison. Only the student’s output establishes what happened on their machine. [Python documentation for sys.executable](https://docs.python.org/3.12/library/sys.html#sys.executable)

## What is actually in the dataset?

The frozen Python, pip and Git snapshot contains **23 source documents, 196 passage records and 12,828 whitespace-delimited words**. It supports **six guided issues** through **12 authored steps**. Students can search the entire collection in **Sources**, including passages outside those twelve steps.

| Publisher and installed version | Documents | Passages | Words | Material collected |
| --- | ---: | ---: | ---: | --- |
| Python 3.12.10 | 15 | 147 | 11,107 | Selected manual sections about imports, environments, paths, syntax, indentation and JSON |
| pip 25.0.1 | 3 | 19 | 387 | Installed command descriptions and selected option help for install, show and list |
| Git for Windows 2.55.0.windows.4 | 5 | 30 | 1,334 | Selected command descriptions and options for repository discovery, worktrees and remotes |
| **Total** | **23** | **196** | **12,828** | **194 distinct passage texts. Identical text at different source locations keeps its provenance.** |

The index also includes seven project-written notes linked to upstream lab references. Together the two collections contain 30 documents and 203 passages. Programming adds GCC compile and link stages. Database covers SQLite constraints and PostgreSQL readiness. Networks covers Windows adapter configuration and DNS lookups. Digital electronics covers NAND truth tables and logic analyzer captures. The UI labels each summary as a source note. [Lab notes and original source links](backend/resolveai/corpus/lab_notes.json)

The Python and Git inputs are the HTML manuals distributed with the installed software. The pip input comes directly from its installed CLI help definitions. The seven reproduced lab cases and personal fix notes are separate from the official document collection. The app loads the frozen snapshot at startup. Upstream web links let students consult the manuals, whose current wording can change. [Corpus snapshot and document fingerprints](backend/resolveai/corpus/snapshot.json) · [Upstream license notices](backend/resolveai/corpus/licenses)

## From manual to answer

1. **Select and extract.** The importer has an explicit list of upstream pages, section anchors and CLI options. It extracts manual prose and normalizes whitespace. It records the publisher, installed version, URL and input SHA-256 fingerprint. For pip, the fingerprint covers the selected option records. [Importer and source allowlist](backend/tools/build_corpus.py)
2. **Split and index.** Paragraphs from each selected section are packed into passages of at most 110 words. Longer paragraphs are split at word boundaries. Each passage gets a stable ID derived from its document, URL and text. The index counts words in the passage and gives the section title double weight. That helps distinctive identifiers such as `--show-toplevel` surface the relevant command. [Passage index](backend/resolveai/evidence.py)
3. **Route the error.** ResolveAI inspects the final exception in a chained traceback. Known signatures and supported symptom phrases determine eligible guides. BM25 ranks those candidates. Multiple explicit errors prompt the student to submit one at a time. An unfamiliar error goes to AI diagnosis when AI is enabled. Selecting a college lab also routes directly to contextual diagnosis. Offline, students can use the lab checklist. [Guide selection](backend/resolveai/diagnose.py)
4. **Retrieve the evidence.** For each eligible guide, the error and guide title retrieve up to two context passages. Each displayed step separately retrieves its best passage from the editorially approved document and sections for that step. This narrower search matters: a paragraph about Python’s module search path can match an import error yet say nothing about what `sys.executable` prints. In the Sources tab, the same passage index searches the whole corpus and returns up to three results. [Step-to-source mappings](backend/resolveai/guides.json)
5. **Assemble the answer and citations.** Local mode displays the selected guide’s checks, original retrieved text, section title, version and link. Optional AI mode sends the final error segment, candidate guide titles and retrieved context passages to the selected text model. For a matched general error the model selects a supplied guide. For a lab report, unmatched error or declined match, the generator receives the report, optional lab subject, and up to four matching passages. Lab reports search the selected workspace, and general reports search the full index. It returns a hypothesis and up to three checks. A source ID is resolved against the passages actually sent. Checks without a matching ID are labelled as AI suggestions without local evidence. An ID match verifies provenance, while the student must still check that the passage supports the advice. The backend validates its response and assembles the commands and citations locally. If the provider fails, a single eligible guide still works offline. Ambiguous candidates require clarification. [Model contract](backend/resolveai/model.py)
6. **Check the outcome.** Where a comparison is available, the student enters what their tools actually printed. A separately labelled lab case illustrates a previous outcome. A personal fix can be saved locally for the same error. Neither a high retrieval score nor a similar case proves the cause on the current computer. [Reproduced cases](backend/resolveai/cases.json)

**What “RAG” means here.** Classic retrieval-augmented generation conditions a generator on retrieved external knowledge. ResolveAI uses a narrower design. Offline mode is document retrieval plus authored troubleshooting guidance. Online mode supports guide selection and generates checks for unfamiliar or lab-specific reports. Each lab has its own references. When no passage matches, the lab results say so. BM25 supplies lexical relevance scores. Those scores have no interpretation as the probability that a repair will succeed. [Lewis et al., NeurIPS 2020](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html) · [Robertson and Zaragoza, 2009, *The Probabilistic Relevance Framework: BM25 and Beyond*](https://doi.org/10.1561/1500000019)

## How much does it help?

A fixed, project-authored benchmark compares the returned sections against one expected document and section for each of 12 questions. It exercises the unrestricted Sources search, where all 203 passages compete. Exact command lookups and natural-language paraphrases are both included.

| Measure | Observed result |
| --- | --- |
| Expected section ranked first | 8 of 12 questions |
| Expected section appeared in the first three results | 11 of 12 questions |
| Example success | “Which git command shows the root directory of my working tree?” retrieved the documentation for `git rev-parse --show-toplevel` first. |
| Example limitation | “Where do I see the environment prefix for the base interpreter?” missed the designated `sys.base_prefix` section in the first three results. |

These are engineering checks on a small benchmark selected by the project author. They measure retrieval quality. Time saved, repair success on unfamiliar machines and the incremental value of the online model still need a student study. A fair study would give participants equivalent broken projects, alternate ordinary manual search and ResolveAI across participants, and record correct repairs, elapsed time and whether the cited passage supported the chosen action. Citation support and answer correctness deserve separate checks. [Benchmark and expected sections](backend/tools/evaluate_retrieval.py) · [Gao et al., EMNLP 2023, *Enabling Large Language Models to Generate Text with Citations*](https://aclanthology.org/2023.emnlp-main.398/)

## Complete upstream source list

The links below identify every document represented in the snapshot. Python chunks also link to the specific section or API member. Git and pip passages give the exact section or option beside the manual link.

- **Python runtime and imports (8).** [sys](https://docs.python.org/3.12/library/sys.html), [search-path initialization](https://docs.python.org/3.12/library/sys_path_init.html), [venv reference](https://docs.python.org/3.12/library/venv.html), [virtual environments tutorial](https://docs.python.org/3.12/tutorial/venv.html), [modules tutorial](https://docs.python.org/3.12/tutorial/modules.html), [import system](https://docs.python.org/3.12/reference/import.html), [importlib](https://docs.python.org/3.12/library/importlib.html), [built-in exceptions](https://docs.python.org/3.12/library/exceptions.html).
- **Python syntax, data and paths (7).** [Lexical analysis](https://docs.python.org/3.12/reference/lexical_analysis.html), [errors tutorial](https://docs.python.org/3.12/tutorial/errors.html), [tabnanny](https://docs.python.org/3.12/library/tabnanny.html), [py_compile](https://docs.python.org/3.12/library/py_compile.html), [json](https://docs.python.org/3.12/library/json.html), [pathlib](https://docs.python.org/3.12/library/pathlib.html), [os.path](https://docs.python.org/3.12/library/os.path.html).
- **pip (3).** [pip install](https://pip.pypa.io/en/stable/cli/pip_install/), [pip show](https://pip.pypa.io/en/stable/cli/pip_show/), [pip list](https://pip.pypa.io/en/stable/cli/pip_list/).
- **Git (5).** [git rev-parse](https://git-scm.com/docs/git-rev-parse), [git status](https://git-scm.com/docs/git-status), [git worktree](https://git-scm.com/docs/git-worktree), [git remote](https://git-scm.com/docs/git-remote), [git clone](https://git-scm.com/docs/git-clone).

## Verify it yourself

**In the app:** double-click `Start-ResolveAI.cmd`, run the import sample, and expand **Why this step?**. In **Sources**, search `git remote get-url`. Compare the retrieved text and section label with the linked manual.

**For a project reviewer:** run `python backend/tools/evaluate_retrieval.py` to print the rank for each benchmark question. From the backend directory, run `python -m pytest` to check guide routing, source provenance, citation consistency, reproduced lab examples and launcher fallback.

**To rebuild the dataset:** the normal app uses the committed snapshot. Rebuilding requires the matching installed manuals, pip 25.0.1, Beautiful Soup 4 and Git. Point the importer at the installed Python HTML directory, Git HTML directory and Git license file, using `python backend/tools/build_corpus.py --help` for the flags. Run the benchmark and tests after changing the inputs. The shipped snapshot’s SHA-256 is `1d838f7314981f7ffc5ae9dc9d3e7660c170da7d8892dd85e232c4386fb94224`.
