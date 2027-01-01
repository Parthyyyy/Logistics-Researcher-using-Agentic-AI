# Logistics research crew

[![CI](https://github.com/Parthyyyy/Logistics-Researcher-using-Agentic-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Parthyyyy/Logistics-Researcher-using-Agentic-AI/actions/workflows/ci.yml)

Give it a logistics topic and two AI agents write a report. The scout searches the web for figures and links, then the analyst turns them into a summary, a table, a chart and recommendations. After that you can ask questions about the report.

The language model runs on your own computer with Ollama, so there is no API key and no cost.

```mermaid
flowchart LR
  T[Topic] --> S[Scout] <--> W[Web search]
  S -->|facts and links| A[Analyst] --> R[Report]
  R --> Q[Your questions] --> L[Answer from the report]
```

## Run it

1. Install [Ollama](https://ollama.com/download) and get the model, about 4.7 GB: `ollama pull llama3`
2. With Python 3.11 or newer:

```
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000. On a PC with an RTX 5060, a report took between 20 seconds and a minute. Without a graphics card it takes much longer.

### With Docker

Ollama keeps running on your computer, outside the container:

```
docker build -t logistics-researcher .
docker run -p 5000:5000 -e OLLAMA_BASE_URL=http://host.docker.internal:11434 logistics-researcher
```

`k8s/app.yaml` does the same on the Kubernetes that comes with Docker Desktop.

## Settings

| Variable | Default | Use |
|---|---|---|
| `OLLAMA_MODEL` | `llama3` | Any model you have pulled. Larger ones follow the report format better |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Where Ollama runs |
| `SECRET_KEY` | new at each start | Keeps chats open after a restart |
| `REPORTS_DIR` | `reports` | Where reports are saved |

## Check a change

```
pip install -r requirements-dev.txt
ruff check .
pytest
```

The tests replace the language model and the web search, so they run offline.

## Limits

- A small model makes mistakes. It sometimes leaves figures or links out, so check a number before you use it.
- Web search limits how often it can be used. If it refuses, wait a few minutes.
- Everyone who can open the page sees all reports. There is no sign-in.

## Background

A group project by six students for the Agentic AI part of the Datagami skill course at Medi-Caps University, 2026.
