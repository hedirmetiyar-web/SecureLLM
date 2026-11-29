# SecureLLM – Sicherheitsschicht für LLM-Anwendungen mit RAG

**Abschlussprojekt (Ingenieurdiplom Telekommunikation, ENET'COM Sfax) · Feb.–Jun. 2026**
Forschungseinheit für Dateningenieurwesen und Semantik (DES), Fakultät der Wissenschaften Sfax

SecureLLM ist ein KI-Assistent, der Fragen auf Basis eigener Dokumente beantwortet (Retrieval-Augmented Generation) – mit einer Sicherheitsschicht, die Nutzeranfragen und Modellantworten prüft, bevor sie weitergegeben werden.

## Funktionen

- **RAG-Pipeline:** Dokumente aufbereiten, Chunking, Embeddings, Speicherung in Vektordatenbanken (FAISS, ChromaDB), Retrieval und Antwortgenerierung
- **LLM-Anbindung:** LLaMA 3.3 über die Groq-API, Orchestrierung mit LangChain
- **Prompt-Injection-Filter:** Erkennung und Blockierung manipulativer Anfragen
- **PII-Erkennung und -Maskierung:** personenbezogene Daten werden vor der Verarbeitung erkannt und maskiert
- **Rollenbasierter Zugriff (RBAC):** Nutzer erhalten nur Antworten aus Dokumenten, für die sie berechtigt sind
- **Monitoring-Dashboard:** Nachvollziehbarkeit und Auditierung aller KI-Interaktionen (Streamlit)
- **REST-API** mit FastAPI, containerisiert mit Docker

## Ergebnisse

- **97,7 % Erkennungsrate** bei Angriffstests nach **OWASP LLM Top 10** (Prompt Injection, Datenleckage, Data Poisoning)
- Testergebnisse: `resultats_test_securellm.csv`, `rapport_test_securellm.json`

## Architektur

```
Nutzeranfrage
    │
    ▼
[ Prompt-Injection-Filter ] ──► blockiert
    │
    ▼
[ PII-Erkennung / Maskierung ]
    │
    ▼
[ RBAC-Prüfung ] ──► Zugriff verweigert
    │
    ▼
[ RAG: Retrieval aus FAISS / ChromaDB ]
    │
    ▼
[ LLM (LLaMA 3.3 über Groq) ]
    │
    ▼
[ Ausgabefilter ] ──► Antwort + Logging im Dashboard
```

## Projektstruktur

```
SecureLLM/
├── api.py                  # REST-API (FastAPI)
├── dashboard.py            # Monitoring-Dashboard (Streamlit)
├── pipeline_global.py      # Gesamt-Pipeline
├── pipeline_hybride.py     # Hybride Pipeline
├── backend/                # LLM-Anbindung
├── modules/
│   ├── filter/             # Prompt-Injection-Filter
│   ├── pii/                # PII-Erkennung und -Maskierung
│   └── rag/                # Ingestion, Retrieval, RAG-Pipeline, Testdokumente
├── test_*.py               # Tests (Filter, PII, RAG, Angriffe)
├── Dockerfile.api
├── Dockerfile.dashboard
├── docker-compose.yml
└── requirements.txt
```

## Installation und Start

1. Repository klonen:
   ```bash
   git clone https://github.com/hedirmetiyar-web/SecureLLM.git
   cd SecureLLM
   ```
2. Umgebungsvariablen anlegen: `.env.example` nach `.env` kopieren und einen eigenen Groq-API-Key eintragen.
3. Mit Docker starten:
   ```bash
   docker compose up --build
   ```
   Alternativ lokal:
   ```bash
   pip install -r requirements.txt
   python download_gliner.py
   ```

> Hinweis: Modelle, Vektordatenbanken und Logs sind nicht im Repository enthalten und werden lokal erzeugt.

## Technologien

Python · LangChain · Groq (LLaMA 3.3) · Hugging Face Transformers · GLiNER · PyTorch · FAISS · ChromaDB · FastAPI · Streamlit · Docker · Docker Compose

## Autorin

**Hedir Metiyar** – Junior-Ingenieurin, KI & Cloud-Sicherheit · Böblingen
✉️ hedirmetiyar@gmail.com
