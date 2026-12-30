# 📊 Dataset Documentation Review Coordinator – DataDocAI

An Agentic AI-powered system for automated dataset profiling, documentation generation, metadata verification, and data quality assessment.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B)
![AI](https://img.shields.io/badge/AI-Agentic%20AI-purple)
![LLM](https://img.shields.io/badge/LLM-Groq-green)
![RAG](https://img.shields.io/badge/Architecture-RAG-orange)
![Status](https://img.shields.io/badge/Status-Development-success)

---

## 📌 Project Overview

Organizations often manage large tabular datasets containing missing values, inconsistent records, and incomplete metadata. Manually analysing and documenting these datasets can be time-consuming and challenging.

**DataDocAI** addresses this problem through an Agentic AI-powered approach that combines Large Language Models (LLMs), Retrieval-Augmented Generation (RAG), and multiple specialized AI agents.

The system analyses uploaded datasets, generates a structured data dictionary, verifies descriptions against available evidence, and identifies potential data quality issues.

An important feature of DataDocAI is its evidence-based documentation approach. It does not invent undocumented definitions. Instead, uncertain or unsupported information is flagged for human review.

## 🎯 Project Objectives

- Automatically analyse uploaded datasets.
- Generate data dictionaries using available metadata.
- Identify missing values and duplicate records.
- Detect potential numerical outliers.
- Generate meaningful column descriptions using available evidence.
- Verify AI-generated documentation.
- Generate comprehensive data quality reports.
- Reduce hallucinations through evidence-based generation.
- Support human review and approval.

## ✨ Key Features

1. **Dataset Upload:** Upload CSV and Excel files.
2. **Automated Data Profiling:** Analyse rows, columns, data types, unique values, and missing values.
3. **AI-Powered Documentation:** Generate column descriptions using available metadata.
4. **RAG Integration:** Retrieve relevant dataset evidence using embeddings and vector search.
5. **Description Verification:** Check whether generated descriptions are supported by retrieved evidence.
6. **Quality Assessment:** Identify missing values, duplicate records, and potential outliers.
7. **Human-in-the-Loop:** Flag uncertain descriptions for manual review.
8. **Report Generation:** Generate downloadable data dictionaries and quality reports.

## 🤖 Multi-Agent Architecture

DataDocAI uses four specialized AI agents coordinated through a structured workflow.

### 1. Data Profiling Agent

- Analyses the uploaded dataset.
- Identifies column names and data types.
- Calculates missing and unique values.
- Detects duplicate records.
- Generates descriptive statistics.

**Technology:** Python, Pandas, NumPy.

### 2. Documentation Agent

- Generates textual context for each dataset column.
- Creates embeddings using Sentence Transformers.
- Stores embeddings in ChromaDB.
- Retrieves relevant evidence using similarity search.
- Generates descriptions using a Groq language model.

**Technology:** LangChain, Hugging Face, ChromaDB, Groq.

### 3. Verification Agent

- Reviews AI-generated column descriptions.
- Compares descriptions with retrieved evidence.
- Identifies unsupported claims.
- Assigns verification statuses.
- Flags uncertain descriptions for human review.

**Technology:** Groq, LangChain, Python.

### 4. Quality Review Agent

- Calculates missing-value percentages.
- Identifies duplicate records.
- Analyses column-wise data quality.
- Detects potential numerical outliers using the IQR method.
- Generates recommendations based on detected issues.

**Technology:** Python, Pandas, NumPy.

## 🔄 System Workflow

```text
             Dataset Upload
                   |
                   v
          Data Profiling Agent
                   |
                   v
          Documentation Agent
                   |
                   v
          RAG and Evidence Retrieval
                   |
                   v
           Verification Agent
                   |
                   v
          Quality Review Agent
                   |
                   v
          Human Review & Approval
                   |
                   v
          Final Documentation
                   |
                   v
          Quality Report
```

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Data Processing | Pandas, NumPy |
| LLM | Groq API |
| Agent Framework | LangGraph |
| LLM Integration | LangChain |
| Embeddings | Hugging Face Sentence Transformers |
| Vector Database | ChromaDB |
| Validation | Pydantic |
| Data Visualization | Plotly |
| Database | SQLite |
| Excel Handling | OpenPyXL |
| Report Generation | ReportLab |
| Version Control | Git and GitHub |
| Deployment | Streamlit Community Cloud |

## 📂 Project Structure

```text
DataDocAI/
│
├── app.py
├── requirements.txt
├── README.md
├── .env
├── .gitignore
│
├── agents/
│   ├── profiling_agent.py
│   ├── documentation_agent.py
│   ├── verification_agent.py
│   └── quality_agent.py
│
├── utils/
│   ├── data_processing.py
│   ├── rag_pipeline.py
│   ├── report_generator.py
│   └── database.py
│
└── assets/
```

*The structure above illustrates the intended organization; individual filenames may differ in the implementation.*

## ⚙️ Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/thoshitham/Dataset-Documentation-Review-Coordinator.git
```

### Step 2: Navigate to the Project Directory

```bash
cd Dataset-Documentation-Review-Coordinator
```

### Step 3: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment:

**Windows:**

```bash
.venv\Scripts\activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure API Key

Create a `.env` file in the project directory.

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Get your API key from:

https://console.groq.com/keys

### Step 6: Run the Application

```bash
python -m streamlit run app.py
```

The application will open in your browser at:

```text
http://localhost:8501
```

## 🌐 Deployment

DataDocAI can be deployed using Streamlit Community Cloud.

1. Push the project to GitHub.
2. Open https://share.streamlit.io/
3. Connect your GitHub account.
4. Select the project repository.
5. Choose `app.py` as the main file.
6. Add your Groq API key under Streamlit Secrets.
7. Click **Deploy**.

Example Streamlit secrets:

```toml
GROQ_API_KEY = "your_groq_api_key"
GROQ_MODEL = "openai/gpt-oss-20b"
```

## 🛡️ Reliability and Hallucination Prevention

DataDocAI follows an evidence-based documentation approach.

- Uses available metadata and retrieved dataset evidence.
- Avoids inventing undocumented column definitions.
- Identifies unsupported descriptions.
- Flags uncertain information for human review.
- Treats potential outliers as observations requiring investigation, not automatically as errors.
- Keeps the original uploaded dataset unchanged during quality analysis.

## 🚀 Future Enhancements

- Support for additional dataset formats.
- Integration with external business glossaries.
- Improved semantic verification.
- Advanced data validation rules.
- Enhanced visualization dashboards.
- Version comparison for dataset documentation.
- Expanded multi-agent collaboration.

## 👩‍💻 Project Information

**Project Title:** Dataset Documentation Review Coordinator

**Application Name:** DataDocAI

**Project Category:** Generative AI | Agentic AI | Data Engineering

**GitHub Repository:**

https://github.com/thoshitham/Dataset-Documentation-Review-Coordinator

## 🙌 Acknowledgements

We acknowledge the open-source communities and developers behind Python, Streamlit, LangChain, LangGraph, Hugging Face, ChromaDB, and other technologies used in this project.

---

# 🎉 Happy Dataset Documenting!

**Thank you for exploring DataDocAI! 🚀**

*Making dataset documentation smarter, more reliable, and evidence-driven.*
