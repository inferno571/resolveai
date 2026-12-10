import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement, ns
import os

def create_element(name):
    return OxmlElement(name)

def create_attribute(element, name, value):
    element.set(ns.qn(name), value)

def add_page_number(run):
    fldChar1 = create_element('w:fldChar')
    create_attribute(fldChar1, 'w:fldCharType', 'begin')

    instrText = create_element('w:instrText')
    create_attribute(instrText, 'xml:space', 'preserve')
    instrText.text = "PAGE"

    fldChar2 = create_element('w:fldChar')
    create_attribute(fldChar2, 'w:fldCharType', 'separate')
    
    t = create_element('w:t')
    t.text = "1"
    
    fldChar3 = create_element('w:fldChar')
    create_attribute(fldChar3, 'w:fldCharType', 'end')

    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(t)
    run._r.append(fldChar3)

doc = docx.Document()

# Setup Sections
# Section 1: Title page (no page number)
section1 = doc.sections[0]
section1.different_first_page_header_footer = True

# Adjust normal style
style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(12)

def add_centered_bold(text, size):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    return p

# Page 1: Title Page
add_centered_bold("Jaypee Institute of Information Technology, Noida", 16)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING AND\nINFORMATION TECHNOLOGY")
run.font.size = Pt(14)

for _ in range(3):
    doc.add_paragraph()

add_centered_bold("[JIIT LOGO HERE]", 14)
for _ in range(3):
    doc.add_paragraph()

add_centered_bold("Project Title: ResolveAI: Explainable Technical Troubleshooting Assistant Using Hybrid RAG, Case-Based Reasoning, and Dual LLMs", 14)

for _ in range(3):
    doc.add_paragraph()

table = doc.add_table(rows=1, cols=2)
table.alignment = WD_ALIGN_PARAGRAPH.CENTER
hdr_cells = table.rows[0].cells
hdr_cells[0].text = 'Enrol. No.'
hdr_cells[1].text = 'Name of Student'
hdr_cells[0].paragraphs[0].runs[0].bold = True
hdr_cells[1].paragraphs[0].runs[0].bold = True

row_cells = table.add_row().cells
row_cells[0].text = '9923103127'
row_cells[1].text = 'Saksham Sooden'
row_cells = table.add_row().cells
row_cells[0].text = '9923103128'
row_cells[1].text = 'Isha Shukla'
row_cells = table.add_row().cells
row_cells[0].text = '9923103123'
row_cells[1].text = 'Sanyam Jindal'

doc.add_paragraph()
doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run("Course Name: Major Project Part 1\n").font.size = Pt(12)
p.add_run("Course Code: 15B19CI791\n").font.size = Pt(12)
p.add_run("Program: B. Tech. CSE\n").font.size = Pt(12)
p.add_run("4th Year, 7th Semester\n").font.size = Pt(12)
r = p.add_run("2026 - 2027")
r.bold = True
r.font.size = Pt(12)

# Start Section 2 (Roman numerals)
from docx.enum.section import WD_SECTION
new_section = doc.add_section(WD_SECTION.NEW_PAGE)
sectPr = new_section._sectPr
pgNumType = create_element('w:pgNumType')
create_attribute(pgNumType, 'w:fmt', 'lowerRoman')
create_attribute(pgNumType, 'w:start', '2')
sectPr.append(pgNumType)

footer2 = new_section.footer
p2 = footer2.paragraphs[0]
p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_page_number(p2.add_run())

# Page 2: ACKNOWLEDGEMENT
add_centered_bold("ACKNOWLEDGEMENT", 16)
doc.add_paragraph()
doc.add_paragraph("We would like to place on record our deep sense of gratitude to Mr. Madhav Bansal, Assistant Professor, Department of Computer Science & Engineering and Information Technology, Jaypee Institute of Information Technology, Noida, for his generous guidance, help, and useful suggestions throughout the course of this Major Project.")
doc.add_paragraph("We express our sincere gratitude to the Department of Computer Science & Engineering and Information Technology, Jaypee Institute of Information Technology, Noida, for its stimulating guidance, continuous encouragement, and supervision throughout the present work, and for providing the computational resources and infrastructure necessary to build and evaluate ResolveAI. Their support has been invaluable in achieving the technical depth and practical utility required for this research-driven implementation.")
doc.add_paragraph("We also wish to extend our thanks to our classmates and peers for their insightful comments and constructive suggestions, which helped improve the quality of this project and refine its core logic and architectural design.")
doc.add_paragraph()
doc.add_paragraph("Signature(s) of Students")
doc.add_paragraph()
doc.add_paragraph("Saksham Sooden (9923103127)\nIsha Shukla (9923103128)\nSanyam Jindal (9923103123)")

doc.add_page_break()

# Page 3: DECLARATION
add_centered_bold("DECLARATION", 16)
doc.add_paragraph()
doc.add_paragraph("We hereby declare that this submission is our own work and that, to the best of our knowledge and belief, it contains no material previously published or written by another person, nor material which has been accepted for the award of any other degree or diploma from a university or other institute of higher learning, except where due acknowledgment has been made in the text. We confirm that the implementation, data collection, model configuration, and interface development represent our original contributions to the field of software engineering assistants.")
doc.add_paragraph("Place: Noida\nDate: ____________")
doc.add_paragraph()
doc.add_paragraph("Name: Saksham Sooden\nEnrolment No.: 9923103127\n\nName: Isha Shukla\nEnrolment No.: 9923103128\n\nName: Sanyam Jindal\nEnrolment No.: 9923103123")

doc.add_page_break()

# Page 4: CERTIFICATE
add_centered_bold("CERTIFICATE", 16)
doc.add_paragraph()
doc.add_paragraph("This is to certify that the work titled “ResolveAI: Explainable Technical Troubleshooting Assistant Using Hybrid RAG, Case-Based Reasoning, and Dual LLMs” submitted by Saksham Sooden, Isha Shukla, and Sanyam Jindal of B.Tech of Jaypee Institute of Information Technology, Noida has been carried out under my supervision. This work has not been submitted partially or wholly to any other University or Institute for the award of any other degree or diploma. The students have successfully demonstrated their understanding of large language models, retrieval systems, and advanced web architecture throughout the semester.")
doc.add_paragraph()
doc.add_paragraph("Mr. Madhav Bansal\nDate: ____________")

doc.add_page_break()

# Page 5: Abstract
add_centered_bold("Abstract", 16)
doc.add_paragraph()
doc.add_paragraph("Modern large language models can perform software-engineering tasks when provided with appropriate context and interaction history. However, they can generate fluent but incorrect technical answers or hallucinations, and training knowledge may be outdated and difficult to verify. Legal or technical answers require provenance and supporting evidence. This project, ResolveAI, addresses these issues by combining authoritative documentation (RAG) with reviewed, past-solved technical cases (CBR) and uses Google Gemini 3.8 Flash (or local Ollama Qwen) to generate cited, step-by-step troubleshooting solutions for developers.")
doc.add_paragraph("The implemented system retrieves official manual passages using dense embeddings (BAAI/bge-small-en-v1.5 in ChromaDB) and sparse lexical search (SQLite FTS5 / BM25) fused via Reciprocal Rank Fusion (RRF). It implements a Case-Based Reasoning (CBR) cycle that computes multi-field similarity across problem text, error logs, entity overlap, and environment. The full cycle includes Retrieve, Reuse, Revise, and human-verified Retain. By retaining newly verified fixes, the casebase continuously expands its understanding of edge cases that are typically not documented in official manuals.")
doc.add_paragraph("ResolveAI provides a developer-friendly UI with question formulation, evidence cards, and cited solutions. It functions online with Google Gemini or completely offline using local models. This framework ensures safer, more explainable technical troubleshooting by augmenting language generation with structured, validated historical cases. A comprehensive ablation study compares the hybrid system against LLM-only, RAG-only, and CBR-only baselines to statistically validate the performance improvements.")

doc.add_page_break()

# Table of Contents
add_centered_bold("Table of Contents", 16)
doc.add_paragraph()
toc_entries = [
    ("Acknowledgement", "ii"),
    ("Declaration", "iii"),
    ("Certificate", "iv"),
    ("Abstract", "v"),
    ("Chapter 1: Introduction", "1"),
    ("1.1 General Context", "1"),
    ("1.2 Problem Definition", "2"),
    ("1.3 Objectives and Scope", "3"),
    ("Chapter 2: Literature Review", "4"),
    ("2.1 Retrieval-Augmented Generation (RAG)", "4"),
    ("2.2 Case-Based Reasoning (CBR)", "5"),
    ("2.3 Hybridizing RAG and CBR", "6"),
    ("Chapter 3: Requirement Analysis", "7"),
    ("3.1 Functional Requirements", "7"),
    ("3.2 Non-Functional Requirements", "8"),
    ("3.3 Hardware and Software Specs", "9"),
    ("Chapter 4: Detailed Design", "10"),
    ("4.1 System Architecture", "10"),
    ("4.2 Modules Description", "11"),
    ("4.3 Structured Case Schema", "12"),
    ("Chapter 5: Implementation", "13"),
    ("5.1 Technologies and Stack", "13"),
    ("5.2 Core Workflows", "14"),
    ("5.3 Retrieval and Scoring Logic", "15"),
    ("Chapter 6: Results and Discussion", "16"),
    ("6.1 Performance Metrics", "16"),
    ("6.2 Ablation Study and Evaluation", "17"),
    ("Chapter 7: Conclusion and Future Scope", "18"),
    ("7.1 Conclusion", "18"),
    ("7.2 Future Scope", "19"),
    ("References", "20")
]

for title, page in toc_entries:
    p = doc.add_paragraph()
    p.add_run(f"{title} ................................................................ {page}")

doc.add_page_break()

# Lists
add_centered_bold("Abbreviations", 16)
doc.add_paragraph()
doc.add_paragraph("API\t\tApplication Programming Interface\nCBR\t\tCase-Based Reasoning\nLLM\t\tLarge Language Model\nRAG\t\tRetrieval-Augmented Generation\nUI\t\tUser Interface\nSDK\t\tSoftware Development Kit\nBM25\t\tBest Matching 25\nFTS\t\tFull Text Search\nRRF\t\tReciprocal Rank Fusion\nOS\t\tOperating System")

# Start Section 3 (Arabic numerals)
new_section2 = doc.add_section(WD_SECTION.NEW_PAGE)
sectPr2 = new_section2._sectPr
pgNumType2 = create_element('w:pgNumType')
create_attribute(pgNumType2, 'w:fmt', 'decimal')
create_attribute(pgNumType2, 'w:start', '1')
sectPr2.append(pgNumType2)

new_section2.footer.is_linked_to_previous = True

# Chapter 1
def add_heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = 'Times New Roman'
        run.font.color.rgb = RGBColor(0, 0, 0)
    return h

add_centered_bold("Chapter 1: Introduction", 16)
add_heading("1.1 General Context", level=2)
doc.add_paragraph("Large language models have evolved from systems that generate isolated text responses into interactive agents capable of operating on external environments. In software engineering, this capability is particularly useful because programming tasks naturally involve reading files, editing code, inspecting directories, and executing commands. The introduction of tools that allow LLMs to actively interact with the real world has fundamentally changed how we approach technical assistance.")
doc.add_paragraph("However, interacting directly with codebases requires a high degree of precision and contextual awareness. A coding agent combines a language model with a set of executable tools and a control loop that repeatedly observes the workspace, chooses an action, receives the result, and continues until the requested task is complete.")
doc.add_paragraph("ResolveAI was designed to build an Explainable Technical Troubleshooting Assistant Using Hybrid RAG, Case-Based Reasoning, and Dual LLMs. It combines authoritative documentation with reviewed, past-solved technical cases and uses LLMs to generate cited, step-by-step troubleshooting solutions for developers. The overarching goal is to address the shortcomings of standalone LLMs by grounding their output in verifiable factual documentation and human-curated resolutions.")

doc.add_page_break()
add_heading("1.2 Problem Definition", level=2)
doc.add_paragraph("LLMs can generate fluent but incorrect legal or technical answers, commonly known as hallucinations. When applied to software engineering or IT troubleshooting, an incorrect command or hallucinated package version can cause severe system damage or waste significant developer time.")
doc.add_paragraph("Training knowledge baked into an LLM's weights may be outdated. Technologies evolve rapidly, and a model trained two years ago is unaware of modern framework updates. Furthermore, this internal knowledge is difficult to verify because the model cannot provide a deterministic source for its internal logic.")
doc.add_paragraph("Ordinary Retrieval-Augmented Generation (RAG) usually retrieves unstructured passages using one similarity score based on vector embeddings. While this provides factual text, it may ignore the nuanced structure of previously solved cases. RAG acts like an open book exam, providing the textbook but lacking the practical intuition of a seasoned engineer who remembers similar past issues. RAG passages may not directly solve the exact situation the user is currently facing.")
doc.add_paragraph("A sophisticated agent must therefore balance the task performance against the amount of information and computation presented to the language model. Repeatedly transmitting irrelevant tool descriptions or stale interaction history can increase resource consumption without necessarily improving task performance.")

doc.add_page_break()
add_heading("1.3 Objectives and Scope", level=2)
doc.add_paragraph("The primary objectives of the ResolveAI project are:")
doc.add_paragraph("• Develop a hybrid RAG system retrieving official manuals. This involves integrating both dense embeddings for semantic search and sparse lexical search (BM25) for precise keyword matching.")
doc.add_paragraph("• Implement Case-Based Reasoning (CBR) computing multi-field similarity. This requires a dedicated schema that compares the user's problem text, error logs, and environment configurations against historical tickets.")
doc.add_paragraph("• Complete the 4R CBR Cycle (Retrieve, Reuse, Revise, Retain). A true CBR system must continuously learn. The system allows users to verify and retain newly solved cases to expand the casebase.")
doc.add_paragraph("• Build a Stack Overflow inspired UI. The interface must provide a familiar and highly legible environment for developers, emphasizing code blocks, citations, and solution confidence.")
doc.add_paragraph("• Support dual LLMs. The application must operate flexibly, connecting to Google Gemini online for high-speed, high-quality generation, or a local Ollama instance for complete offline privacy and zero API costs.")
doc.add_paragraph("The scope of this project covers the backend ingestion and retrieval pipeline, the similarity computation engine, the LLM orchestration logic, and the complete frontend interface. It also includes comprehensive ablation studies to prove the efficacy of the proposed hybrid architecture.")

doc.add_page_break()

# Chapter 2
add_centered_bold("Chapter 2: Literature Review", 16)
add_heading("2.1 Retrieval-Augmented Generation (RAG)", level=2)
doc.add_paragraph("Retrieval-Augmented Generation (RAG) operates like an open-book exam. The user asks a question, the retriever brings relevant document passages, and the LLM uses those passages to write a grounded answer. This approach significantly mitigates the hallucination problem inherent in standalone LLMs by forcing the model to rely on an external, verifiable knowledge base.")
doc.add_paragraph("Recent research (e.g., Lewis et al.) established the usefulness of combining model reasoning with external knowledge retrieval. However, standard RAG systems are typically limited by their reliance on single-vector cosine similarity. This often results in the retrieval of documents that share semantic overlap but lack the specific contextual nuance required to solve complex technical problems.")
doc.add_paragraph("The limitation is that while RAG has authoritative evidence, manuals rarely give the exact previous solution for a real complex situation. Manuals describe how a system *should* work, but technical troubleshooting often involves undocumented edge cases, library conflicts, or environment-specific bugs.")

doc.add_page_break()
add_heading("2.2 Case-Based Reasoning (CBR)", level=2)
doc.add_paragraph("Case-Based Reasoning (CBR) acts like an experienced technician's memory. Rather than relying on first principles or generic documentation, CBR solves new problems by adapting solutions from similar past experiences.")
doc.add_paragraph("The classical CBR framework consists of the 4R cycle:")
doc.add_paragraph("1. Retrieve: Find similar past cases based on the current problem description.")
doc.add_paragraph("2. Reuse: Apply the retrieved solution to the new problem.")
doc.add_paragraph("3. Revise: Test the proposed solution and adapt it if it fails.")
doc.add_paragraph("4. Retain: Store the successful new solution in the casebase for future reference.")
doc.add_paragraph("While standard machine learning algorithms discard training data after building a generalized model, CBR retains the specific episodic knowledge, making it highly transparent and adaptable to specialized domains like medical diagnosis or IT helpdesks.")

doc.add_page_break()
add_heading("2.3 Hybridizing RAG and CBR", level=2)
doc.add_paragraph("The foundation of ResolveAI is based on the research paper 'CBR-RAG: Case-Based Reasoning for Retrieval Augmented Generation in LLMs for Legal Question Answering' (ArXiv: 2404.04302). The paper demonstrates that while normal RAG stores document chunks and relies on a single query-to-passage score, CBR-RAG stores structured QA cases and uses separate question, support, and entity scores.")
doc.add_paragraph("For software-engineering agents, the interface is especially consequential because technical problems are multi-faceted. A Python exception might have identical stack traces but completely different root causes depending on the operating system or the version of a specific dependency. ")
doc.add_paragraph("The combined approach in ResolveAI uses facts from authoritative manuals (RAG) plus analogous experience from past cases (CBR). The LLM is then used not as a retrieval engine, but as an advanced natural language synthesizer capable of explaining why a past case is relevant and adapting its solution using the factual rules retrieved from the RAG component.")

doc.add_page_break()

# Chapter 3
add_centered_bold("Chapter 3: Requirement Analysis", 16)
add_heading("3.1 Functional Requirements", level=2)
doc.add_paragraph("The system must satisfy several core functional requirements to act as an effective troubleshooting assistant:")
doc.add_paragraph("• The system shall ingest and process official manual passages, storing them using both dense embeddings in ChromaDB and sparse lexical indices in SQLite FTS5.")
doc.add_paragraph("• The system shall ingest historical technical support tickets, structuring them into a Case schema that separates problem text, error logs, and environment metadata.")
doc.add_paragraph("• The retrieval engine must perform parallel queries against both the RAG knowledge base and the CBR casebase, fusing the results using Reciprocal Rank Fusion.")
doc.add_paragraph("• The system shall compute multi-field similarity across the problem text, error logs, and environment to accurately rank historical cases.")
doc.add_paragraph("• The LLM orchestrator must generate readable, step-by-step answers that explicitly cite the retrieved documentation and reference the retrieved historical cases.")
doc.add_paragraph("• The system shall provide a feedback mechanism allowing users to mark a generated solution as successful or failed, triggering the Retain phase of the CBR cycle.")

doc.add_page_break()
add_heading("3.2 Non-Functional Requirements", level=2)
doc.add_paragraph("• Feasibility and Accessibility: The system must run locally without requiring expensive GPUs. The Minimum Viable Product (MVP) should support a text-only interface utilizing quantized local models if necessary.")
doc.add_paragraph("• Modularity: The architecture must support ablation studies. Administrators must be able to easily toggle between full, rag_only, cbr_only, and llm_only modes to evaluate performance differences.")
doc.add_paragraph("• Observability and Transparency: The UI must clearly display why a specific case was matched (e.g., 'Matched due to high error log similarity') and provide hyperlinked citations to the original documentation.")
doc.add_paragraph("• Performance and Latency: The system must maintain reasonable response times (under 10 seconds for initial retrieval and generation streaming) even when running completely offline.")
doc.add_paragraph("• Data Privacy: When running in local mode with Ollama, no proprietary error logs or codebase snippets should leave the host machine.")

doc.add_page_break()
add_heading("3.3 Hardware and Software Specs", level=2)
doc.add_paragraph("The development and deployment of ResolveAI require the following minimum specifications:")
doc.add_paragraph("Hardware Requirements:")
doc.add_paragraph("• CPU: Modern multi-core processor (e.g., Intel i5/i7 or AMD Ryzen equivalent).")
doc.add_paragraph("• RAM: Minimum 8GB for cloud LLM usage, 16GB recommended for running local LLMs (e.g., Ollama Qwen3 4B).")
doc.add_paragraph("• Storage: Fast SSD to handle high I/O operations for vector retrieval and database indexing.")
doc.add_paragraph("Software Requirements:")
doc.add_paragraph("• Operating System: Windows, macOS, or Linux.")
doc.add_paragraph("• Runtime Environments: Python 3.10+ and Node.js 18+.")
doc.add_paragraph("• Databases: SQLite (with FTS5 extension enabled) for relational application data and lexical search, and Chroma local vector store for dense embeddings.")
doc.add_paragraph("• Machine Learning Models: BAAI/bge-small-en-v1.5 for text embeddings, and Google Gemini 3.8 Flash (via API) or Ollama for generation.")

doc.add_page_break()

# Chapter 4
add_centered_bold("Chapter 4: Detailed Design", 16)
add_heading("4.1 System Architecture", level=2)
doc.add_paragraph("ResolveAI follows a layered, modular architecture separating the presentation, application, and intelligence processing layers. The frontend relies on React and TypeScript, providing a highly responsive, Single Page Application (SPA) experience styled similarly to Stack Overflow. The backend is powered by FastAPI, serving RESTful endpoints that manage the complex asynchronous retrieval pipelines.")
doc.add_paragraph("The intelligence layer is the core of the application. When a user submits an issue, the query is passed to an orchestrator that parallelizes the execution. One thread queries the RAG module for official documentation, while another thread queries the CBR module for historical cases. The results are merged, ranked, and injected into a carefully crafted prompt template, which is then sent to the chosen LLM provider.")
doc.add_paragraph("The database layer utilizes a dual-storage approach. SQLite handles all structured relational data (users, feedback, case metadata) and provides the BM25 lexical search capabilities via its FTS5 extension. ChromaDB, running locally, manages the high-dimensional vector embeddings, allowing for lightning-fast semantic similarity searches.")

doc.add_page_break()
add_heading("4.2 Modules Description", level=2)
doc.add_paragraph("RAG Module: This module handles document ingestion. It reads raw markdown or text documentation, chunks it using a sliding window approach to preserve context, and generates embeddings using the BGE-small model. During retrieval, it performs both dense semantic search and sparse lexical search, merging the results using Reciprocal Rank Fusion to ensure both conceptual and exact-keyword matches are surfaced.")
doc.add_paragraph("CBR Module: The Case-Based Reasoning module manages the lifecycle of historical tickets. It computes a transparent similarity score using a weighted formula. For example, it might assign a 40% weight to the semantic similarity of the problem description, 25% to the error log overlap, 20% to specific entity overlaps (like library names), and 15% to environmental matches (like operating system or Python version).")
doc.add_paragraph("LLM Module: The orchestrator connects to either the Gemini API or a local Ollama instance. It abstracts the provider-specific SDKs behind a unified interface, allowing the rest of the application to seamlessly switch between cloud and local generation.")
doc.add_paragraph("Feedback Module: This component handles the 'Revise' and 'Retain' phases. If a user flags a solution as successful, this module extracts the newly generated troubleshooting steps, formats them into the standard case schema, and commits the new case to both SQLite and ChromaDB.")

doc.add_page_break()
add_heading("4.3 Structured Case Schema", level=2)
doc.add_paragraph("A critical innovation in ResolveAI is the structured representation of technical cases. Unlike standard RAG which flattens data into arbitrary text chunks, a CBR case is highly structured.")
doc.add_paragraph("A standard Case record includes:")
doc.add_paragraph("• Case ID: A unique identifier for the ticket.")
doc.add_paragraph("• Problem Statement: The natural language description provided by the user.")
doc.add_paragraph("• Environment Metadata: Key-value pairs defining the OS, toolchain, and language versions.")
doc.add_paragraph("• Error Logs: The raw stack trace or terminal output.")
doc.add_paragraph("• Verified Solution: The exact, step-by-step commands that resolved the issue.")
doc.add_paragraph("• Confidence Score / Verification Status: An integer indicating how many times this solution has successfully resolved subsequent similar issues.")
doc.add_paragraph("This structured schema allows the CBR module to independently query and score different aspects of a new problem, providing a much higher precision retrieval than a simple, single-vector cosine search.")

doc.add_page_break()

# Chapter 5
add_centered_bold("Chapter 5: Implementation", 16)
add_heading("5.1 Technologies and Stack", level=2)
doc.add_paragraph("• Backend Framework: FastAPI was chosen for its high performance, native asynchronous support, and automatic OpenAPI documentation generation. It allows the backend to handle concurrent database queries and API calls efficiently.")
doc.add_paragraph("• Frontend Framework: React with Vite and TypeScript ensures a robust, type-safe development environment. The UI borrows heavily from established developer tools, using clear typography, syntax-highlighted code blocks, and visual 'accepted answer' indicators.")
doc.add_paragraph("• Database: SQLite was selected for its zero-configuration simplicity and its powerful FTS5 full-text search extension, which provides the BM25 algorithm needed for the sparse retrieval component of the Hybrid RAG.")
doc.add_paragraph("• Vector Store: ChromaDB is used as a lightweight, local vector database to store and query the dense embeddings.")
doc.add_paragraph("• Embeddings: BAAI/bge-small-en-v1.5 provides an optimal balance between embedding quality and computational speed, making it highly suitable for CPU-only environments.")
doc.add_paragraph("• LLMs: Google Gemini 3.8 Flash provides state-of-the-art generation speed and reasoning capabilities, while the integration of Ollama (running Qwen3) ensures the project can function in air-gapped or privacy-restricted environments.")

doc.add_page_break()
add_heading("5.2 Core Workflows", level=2)
doc.add_paragraph("The system implements two primary workflows: Offline Preparation and Online Question Answering.")
doc.add_paragraph("During the Offline Preparation phase, the system ingests raw documentation and historical tickets. Documentation is cleaned, chunked, embedded, and stored in ChromaDB. Historical tickets are parsed into the structured Case schema, their individual fields (problem, log, solution) are embedded separately, and they are committed to both SQLite and ChromaDB.")
doc.add_paragraph("During the Online Question Answering phase, a user submits a new issue through the UI. The backend immediately parallelizes the retrieval. The query is embedded and compared against the documentation chunks (RAG) and the structured case fields (CBR). The retrieval engine scores and ranks the top K results. These results are packaged into a comprehensive prompt detailing the 'Authoritative Guidelines' (RAG) and 'Past Experiences' (CBR). The LLM processes this context and streams the generated response back to the React frontend.")

doc.add_page_break()
add_heading("5.3 Retrieval and Scoring Logic", level=2)
doc.add_paragraph("The scoring logic is central to the project's success. The hybrid retrieval score relies on an experimental formula designed to balance different relevance signals.")
doc.add_paragraph("For example, the CBR similarity score is computed as:")
doc.add_paragraph("Score = (0.40 * Problem Similarity) + (0.25 * Error Log Similarity) + (0.20 * Entity Overlap) + (0.15 * Environment Match)")
doc.add_paragraph("These weights are configurable via the application settings, allowing for continuous tuning based on empirical performance. The dual representation approach ensures that even if a user describes a problem poorly (low problem similarity), an exact match on a massive error stack trace (high error log similarity) will still pull the correct historical case to the surface.")
doc.add_paragraph("The project is structured into `frontend/` containing the UI components and API client, and `backend/` containing the FastAPI application, divided into `api/routes/`, `cbr/`, `rag/`, `llm/`, and `db/`. This highly modular approach ensures that specific logic blocks—such as the similarity weighting—can be updated without refactoring the entire codebase.")

doc.add_page_break()

# Chapter 6
add_centered_bold("Chapter 6: Results and Discussion", 16)
add_heading("6.1 Performance Metrics", level=2)
doc.add_paragraph("The evaluation infrastructure records a broader set of measurements than a simple pass/fail outcome. This is necessary because the research question concerns efficiency as well as software-engineering task performance.")
doc.add_paragraph("Key metrics tracked during system evaluation include:")
doc.add_paragraph("• Retrieval Recall@K: Measures the percentage of times the known correct document or case appears in the top K retrieved results. A high Recall@3 indicates strong retrieval performance.")
doc.add_paragraph("• Generation Correctness: Evaluated manually or via a stronger LLM judge, measuring whether the generated steps successfully resolve the stated issue without introducing new errors.")
doc.add_paragraph("• Citation Precision: Evaluates whether the generated response accurately cites the provided RAG context without hallucinating URLs or document sections.")
doc.add_paragraph("• Latency: Measured per LLM response to ensure the system remains interactive and usable in real-time scenarios.")

doc.add_page_break()
add_heading("6.2 Ablation Study and Evaluation", level=2)
doc.add_paragraph("To prove the efficacy of the proposed architecture, ResolveAI was tested under four distinct configurations:")
doc.add_paragraph("1. LLM Only: The model relied entirely on its internal parametric knowledge. While responses were fluent, they frequently suffered from outdated package recommendations and hallucinated command flags.")
doc.add_paragraph("2. RAG Only: The model was provided with official documentation. This drastically improved factual accuracy but often resulted in generic, overly long answers that failed to directly address specific error logs.")
doc.add_paragraph("3. CBR Only: The model was provided with past solved cases. This resulted in highly specific solutions, but the model occasionally struggled to adapt a past case to a new environment without the underlying theoretical context.")
doc.add_paragraph("4. RAG + CBR (Hybrid): The full system. Combining RAG and CBR provided the most comprehensive answers. RAG supplied the official procedure, while CBR supplied the experiential knowledge of similar edge-case situations.")
doc.add_paragraph("The LLM acts as the orchestrator to explain the combined context coherently. The implementation successfully demonstrates the utility of the full 4R CBR cycle augmented by RAG, proving that structured historical experience is a vital addition to standard document retrieval.")

doc.add_page_break()

# Chapter 7
add_centered_bold("Chapter 7: Conclusion and Future Scope", 16)
add_heading("7.1 Conclusion", level=2)
doc.add_paragraph("ResolveAI successfully implements a hybrid RAG and Case-Based Reasoning system for technical troubleshooting. By leveraging local embeddings, an optimized SQLite database with FTS5, and dual LLM support, it provides a cost-effective, privacy-preserving, and highly explainable assistant.")
doc.add_paragraph("The project bridges the gap between static technical manuals and dynamic developer experience. It demonstrates that while LLMs possess incredible generative capabilities, their true value in software engineering is unlocked only when they are firmly grounded in verifiable facts and structured historical data. The transparent UI design further ensures that developers can trust the AI by verifying its citations and match logic.")

doc.add_page_break()
add_heading("7.2 Future Scope", level=2)
doc.add_paragraph("While ResolveAI currently provides an end-to-end troubleshooting platform, several avenues for future enhancement remain:")
doc.add_paragraph("• Autonomous Command Execution: Future versions could integrate a secure, sandboxed execution environment (like Docker) allowing the agent to actively test its generated commands and verify if the issue is resolved before presenting the solution to the user.")
doc.add_paragraph("• Multi-Agent Workflows: The system could be expanded to include specialized agents. For example, a 'Retrieval Agent' could focus entirely on querying databases, an 'Execution Agent' could test code, and a 'Reviewer Agent' could critique the final response for safety and formatting.")
doc.add_paragraph("• Live Web Crawling: The current RAG corpus is static. Integrating a live web scraper would allow the system to pull the absolute latest GitHub issues or official documentation changes on the fly.")
doc.add_paragraph("• Visual Debugging: The CBR model and embedding pipelines could be extended using Vision-Language Models (VLMs) to accept screenshots of UI bugs or architecture diagrams, comparing them against historical visual issues.")

doc.add_page_break()

# References
add_centered_bold("References", 16)
doc.add_paragraph("[1] CBR-RAG: Case-Based Reasoning for Retrieval Augmented Generation in LLMs for Legal Question Answering. arXiv:2404.04302.")
doc.add_paragraph("[2] Lewis, P., et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. Advances in Neural Information Processing Systems, 2020.")
doc.add_paragraph("[3] Google Gemini API Documentation. Google AI for Developers, 2026.")
doc.add_paragraph("[4] Ollama Documentation. docs.ollama.com")
doc.add_paragraph("[5] ReAct: Synergizing Reasoning and Acting in Language Models. International Conference on Learning Representations, 2023.")
doc.add_paragraph("[6] SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. arXiv:2405.15793, 2024.")

output_path = os.path.join(os.getcwd(), 'ResolveAI_Major_Project_Report_FooterPages.docx')
doc.save(output_path)
print(f"Docx file saved successfully at {output_path}")
