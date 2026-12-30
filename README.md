# DataDocAI — Dataset Documentation Review Coordinator

An evidence-first Streamlit prototype for dataset profiling, metadata-based data dictionary review, data-quality analysis, human approval, and downloadable reports.

## Features
- Upload CSV and Excel datasets.
- Upload optional metadata CSV/Excel with `Column` and `Description` fields.
- Profile data types, missing values, unique values, sample values, and duplicate rows.
- Create a data dictionary without inventing undocumented business definitions.
- Optional Groq LLM drafting and verification.
- RAG retrieval using `all-MiniLM-L6-v2` embeddings and ChromaDB, with a lightweight lexical fallback if vector dependencies are unavailable.
- Quality review with missing-value, repeated-value, duplicate-row, and IQR outlier checks.
- Human approval, Excel export, PDF report, and SQLite review history.

## Run locally (VS Code / PowerShell)
1. Install Python 3.11 or 3.12.
2. Extract this ZIP and open the `DataDocAI` folder in VS Code.
3. In the terminal:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

4. Optional: open `.env` and add your Groq API key. The app can still profile and quality-check data without it; descriptions without metadata remain undocumented.
5. Run:

```powershell
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Create a GitHub repository and upload the contents of this folder (not the ZIP itself).
2. Go to https://share.streamlit.io/ and choose **New app**.
3. Select your repository, branch, and `app.py` as the main file.
4. In **Advanced settings → Secrets**, optionally add:

```toml
GROQ_API_KEY = "your_actual_key"
GROQ_MODEL = "openai/gpt-oss-20b"
```

5. Deploy. Do not commit `.env` or API keys to GitHub.

## Metadata file format
Create a CSV or Excel file with two columns:

| Column | Description |
|---|---|
| Student_ID | Unique identifier assigned to each student |
| Attendance | Number of attendance sessions recorded |

Only use definitions that your team or dataset owner can verify. Without a supplied definition, DataDocAI marks the field as undocumented rather than guessing.

## Important implementation note
The supplied project brief mentions Gemini in its recommended stack but its detailed implementation describes Groq + ChatGroq. This prototype follows the detailed Groq implementation. LangGraph is listed in the dependency stack for the planned agent workflow; the current UI runs the four agent stages in a deterministic sequence so it remains straightforward to deploy and debug. LLM verification is an aid, not a guarantee of correctness.
