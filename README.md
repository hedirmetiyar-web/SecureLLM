# SecureLLM – Plattform zur Erkennung und Abwehr von Sicherheitsbedrohungen in LLM-Anwendungen

**Abschlussprojekt (Diplom-Ingenieurin Telekommunikation, Vertiefung Netzwerke & Cloud-Infrastrukturen) · ENET'COM Sfax · Feb.–Jun. 2026**
Durchgeführt in der Forschungseinheit *Data Engineering and Semantics (DES)*, Universität Sfax

SecureLLM sichert die Interaktion mit großen Sprachmodellen nach dem Prinzip **Defense in Depth**: Jede Nutzeranfrage durchläuft eine Pipeline aus mehreren Sicherheitsschichten, bevor sie das LLM erreicht. Die Plattform beantwortet Fragen auf Basis eigener Dokumente (RAG) und schützt dabei vor Prompt Injection, Datenleckage und Data Poisoning (OWASP LLM Top 10).

## Ergebnisse

| Bereich | Ergebnis |
|---|---|
| **Gesamt-Accuracy** | **97,7 %** auf 1.000 Testanfragen |
| Modul 1 – Injection-Filter | Accuracy 98,3 % · Recall 98,89 % · F1 95,44 % |
| Modul 2 – PII-Maskierung | Accuracy 99,75 % · **Recall 100 %** (keine personenbezogenen Daten an das LLM) |
| Modul 3 – Sicherer RAG | Accuracy 98 % |
| Fallstudie Bankwesen | 15 Szenarien, 100 % erfolgreich |
| Latenz | ca. 1,6 s pro Anfrage |

## Architektur

```
Nutzeranfrage
    │
    ▼
[ Modul 1: Injection-Filter ]  ──► blockiert
    │   Übersetzung ins Englische, Deobfuskation (Leetspeak, fragmentierte Wörter),
    │   Base64/Hex-Dekodierung, Heuristiken & Regex, ML-Klassifikator (TF-IDF + LR)
    ▼
[ Modul 2: PII-Maskierung ]
    │   3 Schichten: Regex → GLiNER → Microsoft Presidio
    ▼
[ Modul 3: Sicherer RAG ]  ──► Zugriff verweigert (RBAC)
    │   FAISS-Retrieval, rollenbasierter Zugriff, SHA-256-Integritätsprüfung,
    │   gehärteter System-Prompt, LLM-Fallback bei Fragen außerhalb des Kontexts
    ▼
[ LLM: LLaMA 3.3 70B über Groq ]
    │
    ▼
Antwort über FastAPI (/ask) ── Monitoring im Streamlit-Dashboard
```

## Module im Detail

**Modul 1 – Filter gegen Prompt Injection**
- Mehrsprachige Normalisierung: automatische Übersetzung ins Englische (deep-translator), Unicode-Normalisierung, Leetspeak-Dekodierung, Rekonstruktion fragmentierter Wörter (`i-g-n-o-r-e` → `ignore`)
- Erkennung von Base64- und Hex-kodierten Angriffen
- Über 100 verdächtige Ausdrücke in acht Angriffsfamilien sowie Regex-Muster
- Whitelist für legitime Bildungsfragen (z. B. „Was ist Prompt Injection?") zur Vermeidung von False Positives
- ML-Klassifikator (TF-IDF + logistische Regression), trainiert auf 2.176 gelabelten Beispielen, Schwellwert 0,60 (Youden-Index)

**Modul 2 – Erkennung und Maskierung personenbezogener Daten (PII)**
- Vorab Übersetzung ins Englische, damit PII in allen Sprachen erkannt werden
- Schicht 1: Regex für strukturierte Daten (E-Mail, Kreditkarte, IBAN, Telefon, Passwort, CVV, PIN, Autorisierungscode)
- Schicht 2: GLiNER (`gliner_multi-v2.1`) für mehrsprachige Named Entity Recognition
- Schicht 3: Microsoft Presidio (mit spaCy `en_core_web_lg`)
- Konsistente Maskierung pro Sitzung

**Modul 3 – Sicherer RAG**
- Prüfung jedes Dokuments auf indirekte Prompt Injection vor der Indexierung
- Mehrsprachige Embeddings (sentence-transformers) und Vektorsuche mit FAISS, Relevanzschwelle für Ergebnisse
- Rollenbasierter Zugriff (RBAC): Dokumente sind nach Rollen klassifiziert (z. B. USER, MODERATOR, ADMIN)
- SHA-256-Integritätsprüfung gegen manipulierte Dokumente (Data Poisoning)
- Gehärteter System-Prompt: Antworten nur aus dem gelieferten Kontext, keine Offenlegung interner Quellen
- Automatische Aufnahme neuer Dokumente (Watchdog)

**API & Monitoring**
- REST-API mit FastAPI: `POST /ask`, `GET /stats`, `GET /health` (Swagger-UI unter `/docs`)
- Streamlit-Dashboard mit Plotly: Statistiken, Alarme und Verlauf der Interaktionen

## Projektstruktur

```
SecureLLM/
├── api.py                  # REST-API (FastAPI)
├── dashboard.py            # Monitoring-Dashboard (Streamlit)
├── auto_ingest.py          # Automatische Dokumentenaufnahme (Watchdog)
├── pipeline_global.py      # Gesamt-Pipeline
├── backend/                # LLM-Anbindung (Groq)
├── modules/
│   ├── filter/             # Modul 1: Injection-Filter
│   ├── pii/                # Modul 2: PII-Maskierung
│   └── rag/                # Modul 3: Ingestion, Retrieval, RAG-Pipeline, Testdokumente
├── train_model.py          # Training des ML-Klassifikators
├── test_*.py               # Tests (Filter, PII, RAG, Angriffe)
├── Dockerfile.api / Dockerfile.dashboard / docker-compose.yml
└── requirements.txt
```

## Installation und Start

```bash
git clone https://github.com/hedirmetiyar-web/SecureLLM.git
cd SecureLLM
python -m venv venv
venv\Scripts\activate          # Windows  (Linux/macOS: source venv/bin/activate)
pip install -r requirements.txt
```

`.env.example` nach `.env` kopieren und einen eigenen Groq-API-Key eintragen.

```bash
uvicorn api:app --reload        # API  → http://localhost:8000/docs
streamlit run dashboard.py      # Dashboard
```

Alternativ mit Docker: `docker compose up --build`

> Hinweis: Modelle, Vektorindex, Daten und Logs sind nicht im Repository enthalten und werden lokal erzeugt.

## Technologien

Python · FastAPI · Uvicorn · Streamlit · Plotly · LangChain · Groq (LLaMA 3.3 70B) · sentence-transformers · FAISS · GLiNER · spaCy · Microsoft Presidio · scikit-learn · deep-translator · Watchdog · Docker

## Autorin

**Hedir Metiyar** – Junior-Ingenieurin, KI & Cloud-Sicherheit · Böblingen
✉️ hedirmetiyar@gmail.com
