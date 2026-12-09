# NexIntel — AI-Powered Company Intelligence & Research System

**Turn a company name into structured business intelligence using a coordinated AI-agent workflow.**

NexIntel is a personal AI engineering project that explores how multiple specialized agents can work together to research companies, discover relevant professionals, and generate structured, evidence-backed research briefs.

Built with **Python, FastAPI, LangGraph, and Treg**, the project demonstrates agent orchestration, external tool integration, API development, guardrails, and a browser-based research interface.

> **Project status:** Personal portfolio project. Local demo mode is available. Live integrations depend on provider configuration and successful API validation.

---

## Project Preview

<!-- Add application screenshot here when ready -->

**Application UI**

`Coming soon — NexIntel interface preview`

<!-- Add demo video link here when ready -->

**Working Demo**

`Coming soon — project walkthrough and live execution`

---

## What NexIntel Does

Given a company name, NexIntel coordinates a research workflow that aims to:

- Discover relevant information from public web sources.
- Gather company-related intelligence.
- Identify relevant professionals and potential decision-makers.
- Organize the collected findings into a structured research brief.
- Present evidence, sources, execution status, and API activity through a web interface.

The objective is to reduce repetitive research work and demonstrate how an agent-based system can transform an initial company query into a more organized research output.

---

## Key Features

| Feature | Description |
|---|---|
| Multi-agent workflow | Four specialized research stages coordinated through LangGraph. |
| Web research | Retrieves relevant public information through external tools. |
| Company intelligence | Collects company-related information using the configured research workflow. |
| People research | Attempts to identify relevant professionals associated with a company. |
| Research brief generation | Combines findings into a structured report. |
| Evidence and sources | Displays available supporting source information. |
| Execution visibility | Shows agent statuses and API call activity. |
| Cost awareness | Tracks available Treg API cost information. |
| Demo mode | Allows the application to be explored without live provider calls. |
| Report download | Provides a downloadable research output. |
| API documentation | Exposes FastAPI's interactive API documentation. |

---

## System Architecture

NexIntel follows a modular architecture that separates the browser interface, API layer, agent orchestration, external tools, and validation logic.

```mermaid
flowchart TD
    A["User enters company name"] --> B["Web Interface"]
    B --> C["FastAPI Backend"]
    C --> D["Input Validation & Guardrails"]
    D --> E["LangGraph Workflow"]

    E --> F["Web Research Agent"]
    F --> G["Company Intelligence Agent"]
    G --> H["People Research Agent"]
    H --> I["Research Writer Agent"]

    F -.-> J["Treg API"]
    G -.-> J
    H -.-> J

    I --> K["Structured Research Brief"]
    K --> L["Evidence & Sources"]
    K --> M["Browser Results & Download"]
```

### Agent Workflow

The workflow consists of four specialized stages:

**01 — Web Research**

Searches the public web for relevant information and potential evidence.

**02 — Company Intelligence**

Collects company-related information and enriches the research context.

**03 — People Research**

Attempts to identify relevant professionals and potential decision-makers.

**04 — Research Writer**

Combines the available findings into a structured research brief.

The supervisor coordinates the workflow using deterministic routing, making execution predictable and easier to inspect.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| FastAPI | Backend API and request handling |
| LangGraph | Multi-agent workflow orchestration |
| Treg API | External research tool integration |
| Groq | LLM integration for supported generation tasks |
| Pydantic | Request validation and structured data |
| HTML | Browser interface |
| CSS | Interface styling and layout |
| JavaScript | Frontend interactions and API communication |
| Uvicorn | ASGI application server |
| python-dotenv | Environment configuration |

---

## Project Structure

```text
NexIntel/
│
├── main.py                 # FastAPI application and endpoints
├── graph.py                # LangGraph workflow and agent coordination
├── treg_tools.py           # External Treg tool integration
├── guardrails.py           # Input validation and data filtering
├── requirements.txt        # Python dependencies
├── .env.example            # Environment configuration template
│
├── templates/
│   └── index.html          # Main application interface
│
├── static/
│   ├── style.css           # Application styling
│   ├── script.js           # Frontend interactions
│   ├── favicon.png         # Browser and application icon
│   └── favicon.ico         # Browser favicon
│
└── README.md
```

*Additional diagnostic or configuration files may be present depending on the project revision.*

---

## Getting Started

### 1. Prerequisites

- Python 3.11 recommended.
- Git.
- A terminal.
- API credentials for live research mode.

### 2. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd NexIntel
```

### 3. Create a virtual environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create your local environment file:

**macOS / Linux**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Keep API credentials inside `.env`.

Never commit API keys, tokens, or other secrets to GitHub.

### 6. Start the application

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open the application:

- **Web interface:** http://127.0.0.1:8000
- **API documentation:** http://127.0.0.1:8000/docs
- **Health check:** http://127.0.0.1:8000/health

---

## Demo Mode vs Live Mode

### Demo Mode

Start with demo mode to explore the interface and understand the research workflow without making live provider calls.

- No live research provider calls are required.
- The application uses explicitly fictional demonstration data.
- Demo output must not be treated as evidence about the company entered.

### Live Research Mode

Live mode requires valid provider credentials and compatible tool configurations.

1. Obtain an API key from [Treg](https://treg.to/).
2. Configure the required LLM provider credentials.
3. Set the appropriate environment variables in `.env`.
4. Set `DEMO_MODE=false`.
5. Verify the configured tool contracts.
6. Restart the application and test with a well-known company.

The Treg integration includes configurable request methods and payloads because provider tool contracts may vary.

Useful diagnostic resources:

- [Treg API catalog](https://treg.to/catalog/endpoints/treg.web.search)
- [Treg integration documentation](https://treg.to/integrate.md)
- [Treg official documentation](https://treg.to/llms.txt)

**Important:** Live provider calls, company enrichment, and people lookup should be considered individually validated only after successful end-to-end testing. A successful API request does not automatically establish the accuracy of the resulting research.

---

## Engineering Decisions

A few implementation choices are intentional:

**Deterministic orchestration**

The supervisor uses predictable routing instead of relying on an LLM to decide every workflow transition. This makes the execution easier to understand, debug, and reproduce.

**Modular design**

API handling, workflow orchestration, external tool integration, and guardrails are separated into dedicated modules.

**Guardrails and data filtering**

Input validation and contact-data filtering help reduce malformed requests and unnecessary exposure of personal information.

**Cost awareness**

The external research integration exposes available cost information so that API usage can be monitored. Provider-reported costs and final settlement amounts may differ.

**Evidence-aware output**

The application surfaces available evidence and sources, while leaving room for human review rather than treating generated output as automatically verified fact.

---

## Current Limitations

NexIntel is a portfolio-stage engineering project, not a production-ready sales platform.

- The supervisor uses deterministic routing rather than LLM-driven planning.
- Company selection is evidence-assisted and does not guarantee correct entity identification.
- Citation validation checks identifiers, not whether a source fully supports every generated claim.
- Some company and people providers may not return source URLs.
- Contact-data filtering is best effort.
- Demo data is fictional and is not evidence about a searched company.
- Live provider contracts and end-to-end behavior require validation against the configured API catalog.
- Automatic retry after a timeout is not implemented.
- Provider timeouts may result in uncertain API charges.
- Authentication and rate limiting are not included. Do not expose the local application publicly without appropriate security controls.

---

## Learning Outcomes

This project demonstrates practical engineering work across several areas:

- Building API-driven Python applications.
- Designing modular backend architecture.
- Orchestrating multi-step workflows with LangGraph.
- Integrating external APIs and research tools.
- Managing structured state across workflow stages.
- Implementing input validation and guardrails.
- Building a browser interface connected to a FastAPI backend.
- Handling API errors, execution visibility, and usage costs.
- Separating demonstration behavior from live integrations.

---

## Future Improvements

- Add a complete recorded working demonstration.
- Add application screenshots and workflow visualizations.
- Improve source validation and evidence-to-claim verification.
- Add stronger handling for API timeouts and provider failures.
- Introduce authentication and rate limiting before any public deployment.
- Improve company identity resolution and research coverage.
- Expand automated testing for individual agents and end-to-end workflows.

---

## Author

**Shubham Sinha**

AI Engineering | Python | LLM Applications | Agentic AI

[LinkedIn](<YOUR_LINKEDIN_URL>) · [GitHub](<YOUR_GITHUB_PROFILE_URL>)

---

*Built as an independent AI engineering portfolio project to explore practical applications of agent orchestration, external research tools, and evidence-aware business intelligence.*