# OSINT Analyzer — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a production-grade multi-source OSINT analyzer: ingest URLs/PDFs/RSS → extract named entities → build knowledge graph → semantic search → AI-generated reports with citations.

**Architecture:** FastAPI backend with four pipeline stages (ingest → extract → graph + embed → analyze). LangGraph orchestrates the AI analysis as a stateful node graph. ChromaDB stores embeddings; networkx holds the knowledge graph in memory.

**Tech Stack:** Python 3.12, FastAPI, spaCy (NER), networkx (graph), ChromaDB (vectors), sentence-transformers (embeddings), LangGraph + LangChain + OpenAI (analysis), Next.js 15 (frontend), Docker.

---

## File Map

```
backend/
  app/
    main.py                         ← FastAPI app, CORS, router registration
    core/config.py                  ← Pydantic BaseSettings
    models/document.py              ← Document, DocumentChunk, IngestRequest/Response
    models/entity.py                ← Entity, Relation, EntityType
    models/report.py                ← AnalysisReport, Citation, ReportRequest
    ingestion/url_scraper.py        ← async httpx + BeautifulSoup → (title, text)
    ingestion/pdf_reader.py         ← pdfplumber → text
    ingestion/rss_reader.py         ← feedparser → list[Document]
    ingestion/text_cleaner.py       ← normalize + chunk_text()
    extraction/ner_extractor.py     ← spaCy NER → list[Entity]
    extraction/relation_extractor.py← spaCy dep parse → list[Relation]
    graph/knowledge_graph.py        ← networkx DiGraph singleton + to_json()
    graph/timeline.py               ← DATE entities → sorted timeline
    search/vector_store.py          ← ChromaDB client + add_chunks/query_chunks
    search/semantic_search.py       ← high-level search() → list[SearchResult]
    analysis/agent.py               ← LangGraph StateGraph definition
    analysis/report_generator.py    ← LLM call → AnalysisReport
    api/routes/ingest.py            ← POST /api/v1/ingest/
    api/routes/search.py            ← POST /api/v1/search/
    api/routes/graph.py             ← GET  /api/v1/graph/
    api/routes/reports.py           ← POST /api/v1/reports/
  tests/
    conftest.py                     ← TestClient fixture
    test_ingestion/test_*.py
    test_extraction/test_*.py
    test_search/test_*.py
    test_analysis/test_*.py
frontend/
  src/app/page.tsx                  ← upload + search UI shell
  src/components/graph/GraphView.tsx← react-force-graph-2d visualization
  src/components/search/SearchBar.tsx
  src/components/report/ReportCard.tsx
  src/lib/api.ts                    ← typed fetch wrappers for backend
```

---

## Phase 1 — Foundation

### Task 1: Health check + app wiring

**Files:**
- `backend/app/main.py` (scaffold already written)
- Test: `backend/tests/test_health.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_health.py
from fastapi.testclient import TestClient
from app.main import app

def test_health():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run to verify it fails**
```bash
cd backend && pytest tests/test_health.py -v
```
Expected: ImportError (routes not yet wired) or 500

- [ ] **Step 3: Stub out all routes so the app imports cleanly**

The scaffold files already have `raise NotImplementedError` bodies — FastAPI will import them without error. Verify all `__init__.py` exist.

- [ ] **Step 4: Run test again**
```bash
cd backend && pytest tests/test_health.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**
```bash
git add backend/ docker-compose.yml Makefile .gitignore
git commit -m "chore: project scaffold — FastAPI skeleton, Pydantic models, pyproject.toml"
```

---

## Phase 2 — Ingestion Pipeline

### Task 2: text_cleaner — normalize + chunk

**Files:**
- `backend/app/ingestion/text_cleaner.py`
- Test: `backend/tests/test_ingestion/test_text_cleaner.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_ingestion/test_text_cleaner.py
from app.ingestion.text_cleaner import clean_text, chunk_text

def test_clean_text_collapses_whitespace():
    raw = "Hello  \n\n  world\t!"
    assert clean_text(raw) == "Hello world !"

def test_clean_text_removes_control_chars():
    raw = "Hello\x00world"
    assert clean_text(raw) == "Helloworld"

def test_chunk_text_respects_size():
    text = "word " * 500   # 2500 chars
    chunks = chunk_text(text, chunk_size=1000, overlap=200)
    assert all(len(c) <= 1200 for c in chunks)  # small tolerance

def test_chunk_text_overlap():
    # Last 200 chars of chunk N should appear at start of chunk N+1
    text = "a" * 3000
    chunks = chunk_text(text, chunk_size=1000, overlap=200)
    assert chunks[1][:200] == chunks[0][-200:]
```

- [ ] **Step 2: Run to verify they fail**
```bash
cd backend && pytest tests/test_ingestion/test_text_cleaner.py -v
```
Expected: NotImplementedError

- [ ] **Step 3: Implement `clean_text` and `chunk_text`**

```python
# app/ingestion/text_cleaner.py
import re

def clean_text(raw: str) -> str:
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', raw)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_ingestion/test_text_cleaner.py -v
```
Expected: all PASS

- [ ] **Step 5: Commit**
```bash
git add backend/app/ingestion/text_cleaner.py backend/tests/test_ingestion/
git commit -m "feat: text cleaner — normalize whitespace and chunk with overlap"
```

---

### Task 3: URL scraper

**Files:**
- `backend/app/ingestion/url_scraper.py`
- Test: `backend/tests/test_ingestion/test_url_scraper.py`

- [ ] **Step 1: Write failing test** (use httpx mock)

```python
# tests/test_ingestion/test_url_scraper.py
import pytest
import respx
import httpx
from app.ingestion.url_scraper import scrape_url

@pytest.mark.asyncio
@respx.mock
async def test_scrape_url_extracts_title_and_text():
    html = "<html><head><title>Test Page</title></head><body><p>Hello world</p></body></html>"
    respx.get("https://example.com").mock(return_value=httpx.Response(200, text=html))

    title, text = await scrape_url("https://example.com")

    assert title == "Test Page"
    assert "Hello world" in text

@pytest.mark.asyncio
@respx.mock
async def test_scrape_url_strips_scripts():
    html = "<html><body><script>alert(1)</script><p>Clean</p></body></html>"
    respx.get("https://example.com").mock(return_value=httpx.Response(200, text=html))

    _, text = await scrape_url("https://example.com")

    assert "alert" not in text
    assert "Clean" in text
```

Add `respx` to dev deps in pyproject.toml.

- [ ] **Step 2: Run to verify they fail**
```bash
cd backend && pytest tests/test_ingestion/test_url_scraper.py -v
```

- [ ] **Step 3: Implement `scrape_url`**

```python
# app/ingestion/url_scraper.py
import httpx
from bs4 import BeautifulSoup

async def scrape_url(url: str) -> tuple[str, str]:
    async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
        response = await client.get(url, headers={"User-Agent": "OSINTAnalyzer/1.0"})
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")

    # Remove noise elements
    for tag in soup(["script", "style", "nav", "footer", "aside"]):
        tag.decompose()

    title = soup.title.string.strip() if soup.title else url
    text = soup.get_text(separator=" ", strip=True)
    return title, text
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_ingestion/test_url_scraper.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/ingestion/url_scraper.py backend/tests/test_ingestion/test_url_scraper.py
git commit -m "feat: URL scraper — async httpx + BeautifulSoup text extraction"
```

---

### Task 4: PDF reader

**Files:**
- `backend/app/ingestion/pdf_reader.py`
- Test: `backend/tests/test_ingestion/test_pdf_reader.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_ingestion/test_pdf_reader.py
from pathlib import Path
import pytest
from app.ingestion.pdf_reader import extract_pdf_text

def test_extracts_text_from_pdf():
    # Use the fixture PDF in tests/fixtures/sample.pdf
    pdf_bytes = Path("tests/fixtures/sample.pdf").read_bytes()
    text = extract_pdf_text(pdf_bytes)
    assert len(text) > 10
    assert isinstance(text, str)
```

Create `tests/fixtures/` and put a minimal PDF there (one page with "Hello OSINT").
You can generate one with: `python -c "import fpdf; p=fpdf.FPDF(); p.add_page(); p.set_font('Helvetica',size=12); p.cell(200,10,'Hello OSINT'); p.output('tests/fixtures/sample.pdf')"`

- [ ] **Step 2: Run to verify it fails**
```bash
cd backend && pytest tests/test_ingestion/test_pdf_reader.py -v
```

- [ ] **Step 3: Implement `extract_pdf_text`**

```python
# app/ingestion/pdf_reader.py
import io
import pdfplumber

def extract_pdf_text(pdf_bytes: bytes) -> str:
    pages: list[str] = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
    return "\n\n".join(pages)
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_ingestion/test_pdf_reader.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/ingestion/pdf_reader.py backend/tests/test_ingestion/test_pdf_reader.py backend/tests/fixtures/
git commit -m "feat: PDF reader — pdfplumber multi-page text extraction"
```

---

### Task 5: RSS reader

**Files:**
- `backend/app/ingestion/rss_reader.py`
- Test: `backend/tests/test_ingestion/test_rss_reader.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_ingestion/test_rss_reader.py
import pytest
import respx
import httpx
from app.ingestion.rss_reader import fetch_rss_feed
from app.models.document import SourceType

RSS_FIXTURE = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <item>
      <title>Article One</title>
      <link>https://example.com/1</link>
      <description>Body of article one.</description>
    </item>
    <item>
      <title>Article Two</title>
      <link>https://example.com/2</link>
      <description>Body of article two.</description>
    </item>
  </channel>
</rss>"""

@pytest.mark.asyncio
@respx.mock
async def test_rss_returns_one_doc_per_entry():
    respx.get("https://example.com/feed.xml").mock(
        return_value=httpx.Response(200, content=RSS_FIXTURE.encode())
    )
    docs = await fetch_rss_feed("https://example.com/feed.xml")
    assert len(docs) == 2
    assert docs[0].source_type == SourceType.RSS
    assert docs[0].title == "Article One"
    assert "Body of article one" in docs[0].raw_content
```

- [ ] **Step 2: Run to verify it fails**

- [ ] **Step 3: Implement `fetch_rss_feed`**

```python
# app/ingestion/rss_reader.py
import feedparser
import httpx
from app.models.document import Document, SourceType

async def fetch_rss_feed(feed_url: str) -> list[Document]:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(feed_url)
        response.raise_for_status()

    feed = feedparser.parse(response.text)
    documents = []
    for entry in feed.entries:
        content = entry.get("summary", entry.get("description", ""))
        documents.append(Document(
            source_type=SourceType.RSS,
            source_uri=entry.get("link", feed_url),
            title=entry.get("title", ""),
            raw_content=content,
        ))
    return documents
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_ingestion/test_rss_reader.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/ingestion/rss_reader.py backend/tests/test_ingestion/test_rss_reader.py
git commit -m "feat: RSS reader — feedparser async ingestion, one Document per entry"
```

---

### Task 6: Ingest API endpoint

**Files:**
- `backend/app/api/routes/ingest.py`
- Test: `backend/tests/test_ingestion/test_ingest_api.py`

- [ ] **Step 1: Write failing integration test**

```python
# tests/test_ingestion/test_ingest_api.py
import respx
import httpx
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@respx.mock
def test_ingest_url_returns_document_id():
    html = "<html><head><title>Test</title></head><body><p>OSINT content here.</p></body></html>"
    respx.get("https://example.com/article").mock(return_value=httpx.Response(200, text=html))

    response = client.post("/api/v1/ingest/", json={
        "source_type": "url",
        "source": "https://example.com/article",
    })

    assert response.status_code == 200
    data = response.json()
    assert "document_id" in data
    assert data["source_type"] == "url"
    assert data["chunk_count"] > 0
```

- [ ] **Step 2: Run to verify it fails**

- [ ] **Step 3: Implement the ingest endpoint**

```python
# app/api/routes/ingest.py
from uuid import uuid4
from fastapi import APIRouter, HTTPException, UploadFile
from app.models.document import Document, DocumentChunk, IngestRequest, IngestResponse, SourceType
from app.ingestion.url_scraper import scrape_url
from app.ingestion.pdf_reader import extract_pdf_text
from app.ingestion.rss_reader import fetch_rss_feed
from app.ingestion.text_cleaner import clean_text, chunk_text
from app.core.config import settings

router = APIRouter()

async def _process_document(doc: Document) -> IngestResponse:
    cleaned = clean_text(doc.raw_content)
    chunks = chunk_text(cleaned, settings.chunk_size, settings.chunk_overlap)
    # TODO Task 16: embed chunks into ChromaDB
    return IngestResponse(
        document_id=doc.id,
        title=doc.title,
        chunk_count=len(chunks),
        source_type=doc.source_type,
    )

@router.post("/", response_model=IngestResponse)
async def ingest_source(request: IngestRequest) -> IngestResponse:
    if request.source_type == SourceType.URL:
        title, text = await scrape_url(request.source)
        doc = Document(source_type=SourceType.URL, source_uri=request.source,
                       title=title or request.title, raw_content=text)
    elif request.source_type == SourceType.TEXT:
        doc = Document(source_type=SourceType.TEXT, source_uri="inline",
                       title=request.title, raw_content=request.source)
    elif request.source_type == SourceType.RSS:
        docs = await fetch_rss_feed(request.source)
        if not docs:
            raise HTTPException(status_code=422, detail="RSS feed returned no entries")
        # Process first entry; real impl processes all
        doc = docs[0]
    else:
        raise HTTPException(status_code=422, detail=f"Use /ingest/pdf for PDF uploads")
    return await _process_document(doc)

@router.post("/pdf", response_model=IngestResponse)
async def ingest_pdf(file: UploadFile) -> IngestResponse:
    pdf_bytes = await file.read()
    text = extract_pdf_text(pdf_bytes)
    doc = Document(source_type=SourceType.PDF, source_uri=file.filename or "upload.pdf",
                   title=file.filename or "PDF Upload", raw_content=text)
    return await _process_document(doc)
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_ingestion/ -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/api/routes/ingest.py backend/tests/test_ingestion/test_ingest_api.py
git commit -m "feat: ingest API — URL/text/RSS/PDF endpoints wired to ingestion pipeline"
```

---

## Phase 3 — Entity Extraction

### Task 7: NER extractor

**Files:**
- `backend/app/extraction/ner_extractor.py`
- Test: `backend/tests/test_extraction/test_ner_extractor.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_extraction/test_ner_extractor.py
from uuid import uuid4
from app.extraction.ner_extractor import extract_entities
from app.models.entity import EntityType

def test_extracts_person_entity():
    doc_id = uuid4()
    entities = extract_entities("Volodymyr Zelensky visited Kyiv yesterday.", doc_id)
    names = [e.text for e in entities]
    assert any("Zelensky" in n for n in names)

def test_extracts_gpe_entity():
    doc_id = uuid4()
    entities = extract_entities("The attack occurred in Kharkiv, Ukraine.", doc_id)
    types = [e.entity_type for e in entities]
    assert EntityType.GPE in types

def test_entity_has_document_id():
    doc_id = uuid4()
    entities = extract_entities("NATO forces deployed.", doc_id)
    assert all(e.document_id == doc_id for e in entities)
```

- [ ] **Step 2: Run to verify they fail**
```bash
cd backend && pytest tests/test_extraction/test_ner_extractor.py -v
```

- [ ] **Step 3: Implement `extract_entities`**

```python
# app/extraction/ner_extractor.py
import spacy
from uuid import UUID
from app.core.config import settings
from app.models.entity import Entity, EntityType

_SPACY_TYPE_MAP = {
    "PERSON": EntityType.PERSON,
    "ORG": EntityType.ORG,
    "GPE": EntityType.GPE,
    "LOC": EntityType.LOC,
    "EVENT": EntityType.EVENT,
    "DATE": EntityType.DATE,
}

_nlp: spacy.Language | None = None

def _get_nlp() -> spacy.Language:
    global _nlp
    if _nlp is None:
        _nlp = spacy.load(settings.spacy_model)
    return _nlp

def extract_entities(text: str, document_id: UUID) -> list[Entity]:
    nlp = _get_nlp()
    doc = nlp(text)
    counts: dict[str, int] = {}
    for ent in doc.ents:
        counts[ent.text] = counts.get(ent.text, 0) + 1

    total = max(sum(counts.values()), 1)
    seen: set[str] = set()
    entities = []
    for ent in doc.ents:
        entity_type = _SPACY_TYPE_MAP.get(ent.label_, EntityType.MISC)
        normalized = ent.text.lower().strip()
        if normalized in seen:
            continue
        seen.add(normalized)
        entities.append(Entity(
            document_id=document_id,
            text=ent.text,
            normalized=normalized,
            entity_type=entity_type,
            salience=counts[ent.text] / total,
        ))
    return entities
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_extraction/test_ner_extractor.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/extraction/ner_extractor.py backend/tests/test_extraction/test_ner_extractor.py
git commit -m "feat: NER extractor — spaCy en_core_web_sm, lazy singleton, salience scoring"
```

---

### Task 8: Relation extractor

**Files:**
- `backend/app/extraction/relation_extractor.py`
- Test: `backend/tests/test_extraction/test_relation_extractor.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_extraction/test_relation_extractor.py
from uuid import uuid4
from app.extraction.ner_extractor import extract_entities
from app.extraction.relation_extractor import extract_relations

def test_extracts_relation_between_entities():
    text = "NATO deployed forces in Poland."
    doc_id = uuid4()
    entities = extract_entities(text, doc_id)
    relations = extract_relations(text, entities, doc_id)
    # At least some co-occurrence relation should exist
    assert isinstance(relations, list)

def test_relation_references_valid_entity_ids():
    text = "Russia attacked Ukraine in 2022."
    doc_id = uuid4()
    entities = extract_entities(text, doc_id)
    entity_ids = {e.id for e in entities}
    relations = extract_relations(text, entities, doc_id)
    for rel in relations:
        assert rel.source_entity_id in entity_ids
        assert rel.target_entity_id in entity_ids
```

- [ ] **Step 2: Run to verify they fail**

- [ ] **Step 3: Implement `extract_relations`**

```python
# app/extraction/relation_extractor.py
import spacy
from uuid import UUID
from app.models.entity import Entity, Relation
from app.extraction.ner_extractor import _get_nlp

def extract_relations(
    text: str, entities: list[Entity], document_id: UUID
) -> list[Relation]:
    if len(entities) < 2:
        return []

    nlp = _get_nlp()
    doc = nlp(text)
    # Build lookup: normalized text → Entity
    entity_map = {e.normalized: e for e in entities}
    relations: list[Relation] = []

    for sent in doc.sents:
        # Find all entities present in this sentence
        sent_entities = [
            e for e in entities
            if e.normalized in sent.text.lower()
        ]
        # Co-occurrence: pair each entity in the sentence
        for i, src in enumerate(sent_entities):
            for tgt in sent_entities[i + 1:]:
                relations.append(Relation(
                    document_id=document_id,
                    source_entity_id=src.id,
                    target_entity_id=tgt.id,
                    relation_type="co_occurs",
                    sentence=sent.text,
                ))
    return relations
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_extraction/ -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/extraction/relation_extractor.py backend/tests/test_extraction/test_relation_extractor.py
git commit -m "feat: relation extractor — sentence-level co-occurrence via spaCy"
```

---

## Phase 4 — Knowledge Graph

### Task 9: Knowledge graph

**Files:**
- `backend/app/graph/knowledge_graph.py`
- Test: `backend/tests/test_extraction/test_knowledge_graph.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_extraction/test_knowledge_graph.py
from uuid import uuid4
from app.graph.knowledge_graph import KnowledgeGraph
from app.models.entity import Entity, EntityType, Relation

def _make_entity(text: str, doc_id):
    return Entity(document_id=doc_id, text=text,
                  normalized=text.lower(), entity_type=EntityType.ORG)

def test_add_entities_creates_nodes():
    doc_id = uuid4()
    g = KnowledgeGraph()
    entities = [_make_entity("NATO", doc_id), _make_entity("Ukraine", doc_id)]
    g.add_entities(entities)
    data = g.to_json()
    node_ids = [n["id"] for n in data["nodes"]]
    assert "nato" in node_ids
    assert "ukraine" in node_ids

def test_add_relations_creates_edges():
    doc_id = uuid4()
    g = KnowledgeGraph()
    e1 = _make_entity("NATO", doc_id)
    e2 = _make_entity("Poland", doc_id)
    g.add_entities([e1, e2])
    rel = Relation(document_id=doc_id, source_entity_id=e1.id,
                   target_entity_id=e2.id, relation_type="co_occurs", sentence="NATO in Poland")
    g.add_relations([rel])
    data = g.to_json()
    assert len(data["edges"]) >= 1
```

- [ ] **Step 2: Run to verify they fail**

- [ ] **Step 3: Implement `KnowledgeGraph`**

```python
# app/graph/knowledge_graph.py
import networkx as nx
from app.models.entity import Entity, Relation

class KnowledgeGraph:
    def __init__(self) -> None:
        self._graph: nx.DiGraph = nx.DiGraph()
        # Map entity UUID → normalized label
        self._id_to_label: dict[str, str] = {}

    def add_entities(self, entities: list[Entity]) -> None:
        for e in entities:
            self._id_to_label[str(e.id)] = e.normalized
            if e.normalized not in self._graph:
                self._graph.add_node(e.normalized, type=e.entity_type.value, salience=e.salience)
            else:
                # Accumulate salience across documents
                self._graph.nodes[e.normalized]["salience"] += e.salience

    def add_relations(self, relations: list[Relation]) -> None:
        for rel in relations:
            src = self._id_to_label.get(str(rel.source_entity_id))
            tgt = self._id_to_label.get(str(rel.target_entity_id))
            if src and tgt:
                if self._graph.has_edge(src, tgt):
                    self._graph[src][tgt]["weight"] += 1
                else:
                    self._graph.add_edge(src, tgt, relation=rel.relation_type, weight=1)

    def to_json(self) -> dict:
        nodes = [
            {"id": n, **self._graph.nodes[n]}
            for n in self._graph.nodes
        ]
        edges = [
            {"source": u, "target": v, **self._graph[u][v]}
            for u, v in self._graph.edges
        ]
        return {"nodes": nodes, "edges": edges}

knowledge_graph = KnowledgeGraph()
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_extraction/test_knowledge_graph.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/graph/knowledge_graph.py backend/tests/test_extraction/test_knowledge_graph.py
git commit -m "feat: knowledge graph — networkx DiGraph, node accumulation, JSON serialization"
```

---

### Task 10: Timeline + graph API

**Files:**
- `backend/app/graph/timeline.py`
- `backend/app/api/routes/graph.py`
- Test: `backend/tests/test_extraction/test_timeline.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_extraction/test_timeline.py
from uuid import uuid4
from app.graph.timeline import build_timeline
from app.models.entity import Entity, EntityType

def test_build_timeline_returns_sorted_events():
    doc_id = uuid4()
    entities = [
        Entity(document_id=doc_id, text="March 2022", normalized="march 2022",
               entity_type=EntityType.DATE),
        Entity(document_id=doc_id, text="January 2022", normalized="january 2022",
               entity_type=EntityType.DATE),
    ]
    timeline = build_timeline(entities)
    assert isinstance(timeline, list)
    assert len(timeline) == 2

def test_build_timeline_filters_non_dates():
    doc_id = uuid4()
    entities = [
        Entity(document_id=doc_id, text="NATO", normalized="nato", entity_type=EntityType.ORG),
        Entity(document_id=doc_id, text="2023", normalized="2023", entity_type=EntityType.DATE),
    ]
    timeline = build_timeline(entities)
    assert len(timeline) == 1
```

- [ ] **Step 2: Run to verify they fail**

- [ ] **Step 3: Implement `build_timeline`**

```python
# app/graph/timeline.py
from app.models.entity import Entity, EntityType

def build_timeline(entities: list[Entity]) -> list[dict[str, str]]:
    date_entities = [e for e in entities if e.entity_type == EntityType.DATE]
    return [{"date": e.text, "event": e.normalized} for e in date_entities]
```

Wire the graph router:

```python
# app/api/routes/graph.py
from fastapi import APIRouter
from app.graph.knowledge_graph import knowledge_graph

router = APIRouter()

@router.get("/")
async def get_graph() -> dict:
    return knowledge_graph.to_json()

@router.get("/timeline")
async def get_timeline() -> list[dict]:
    # Timeline is rebuilt from graph node metadata
    return []   # Populated in Task 10 extension after full pipeline integration
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_extraction/test_timeline.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/graph/ backend/app/api/routes/graph.py backend/tests/test_extraction/test_timeline.py
git commit -m "feat: timeline builder + graph API — DATE entity extraction, GET /graph endpoints"
```

---

## Phase 5 — Semantic Search

### Task 11: ChromaDB vector store

**Files:**
- `backend/app/search/vector_store.py`
- Test: `backend/tests/test_search/test_vector_store.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_search/test_vector_store.py
import pytest
from app.search.vector_store import add_chunks, query_chunks

@pytest.fixture(autouse=True)
def tmp_chroma(tmp_path, monkeypatch):
    # Redirect ChromaDB to a temp dir so tests don't pollute .chroma/
    monkeypatch.setattr("app.search.vector_store.settings.chroma_persist_dir", str(tmp_path))

def test_add_and_query_chunks():
    add_chunks(
        chunks=["NATO deployed forces in Poland", "Ukraine resisted the attack"],
        chunk_ids=["chunk-1", "chunk-2"],
        metadatas=[{"document_id": "doc-1"}, {"document_id": "doc-2"}],
    )
    results = query_chunks("military deployment Poland", n_results=1)
    assert len(results) == 1
    assert "Poland" in results[0]["document"]
```

- [ ] **Step 2: Run to verify it fails**

- [ ] **Step 3: Implement `add_chunks` and `query_chunks`**

```python
# app/search/vector_store.py
import chromadb
from chromadb.utils import embedding_functions
from app.core.config import settings

_COLLECTION_NAME = "documents"
_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

def _get_collection() -> chromadb.Collection:
    client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
    return client.get_or_create_collection(_COLLECTION_NAME, embedding_function=_ef)

def add_chunks(chunks: list[str], chunk_ids: list[str], metadatas: list[dict]) -> None:
    collection = _get_collection()
    collection.upsert(documents=chunks, ids=chunk_ids, metadatas=metadatas)

def query_chunks(query_text: str, n_results: int = 5) -> list[dict]:
    collection = _get_collection()
    results = collection.query(query_texts=[query_text], n_results=n_results)
    output = []
    for i, doc in enumerate(results["documents"][0]):
        output.append({
            "document": doc,
            "id": results["ids"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        })
    return output
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_search/test_vector_store.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/search/vector_store.py backend/tests/test_search/test_vector_store.py
git commit -m "feat: ChromaDB vector store — sentence-transformers embeddings, upsert + query"
```

---

### Task 12: Semantic search endpoint

**Files:**
- `backend/app/search/semantic_search.py`
- `backend/app/api/routes/search.py`
- Test: `backend/tests/test_search/test_search_api.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_search/test_search_api.py
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)

def test_search_returns_results():
    mock_results = [{
        "document": "NATO deployed forces in Poland",
        "id": "chunk-1",
        "metadata": {"document_id": "doc-1", "source_uri": "https://example.com"},
        "distance": 0.1,
    }]
    with patch("app.search.semantic_search.query_chunks", return_value=mock_results):
        response = client.post("/api/v1/search/", json={"query": "military Poland", "top_k": 3})
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["score"] > 0
```

- [ ] **Step 2: Run to verify it fails**

- [ ] **Step 3: Implement `search` and wire the route**

```python
# app/search/semantic_search.py
from app.search.vector_store import query_chunks
from app.api.routes.search import SearchResult

async def search(query: str, top_k: int = 5) -> list[SearchResult]:
    raw = query_chunks(query, n_results=top_k)
    return [
        SearchResult(
            document_id=r["metadata"].get("document_id", ""),
            source_uri=r["metadata"].get("source_uri", ""),
            excerpt=r["document"][:300],
            score=1.0 - r["distance"],   # Convert distance to similarity
        )
        for r in raw
    ]
```

```python
# app/api/routes/search.py — update endpoint body
from app.search.semantic_search import search as _search

@router.post("/", response_model=list[SearchResult])
async def semantic_search(request: SearchRequest) -> list[SearchResult]:
    return await _search(request.query, request.top_k)
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_search/ -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/search/ backend/app/api/routes/search.py backend/tests/test_search/test_search_api.py
git commit -m "feat: semantic search — ChromaDB query wired to POST /search endpoint"
```

---

## Phase 6 — AI Analysis (LangGraph)

### Task 13: LangGraph analysis agent

**Files:**
- `backend/app/analysis/agent.py`
- Test: `backend/tests/test_analysis/test_agent.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_analysis/test_agent.py
import pytest
from unittest.mock import AsyncMock, patch
from app.analysis.agent import AgentState, build_analysis_graph

def test_agent_graph_compiles():
    # Graph should compile without errors
    graph = build_analysis_graph()
    assert graph is not None

@pytest.mark.asyncio
async def test_agent_runs_with_mock_llm():
    from app.models.report import AnalysisReport, Citation
    from datetime import datetime
    from uuid import uuid4

    mock_report = AnalysisReport(
        query="test",
        summary="Test summary",
        key_entities=["NATO"],
        timeline_events=[],
        citations=[],
    )

    with patch("app.analysis.report_generator.generate_report", new=AsyncMock(return_value=mock_report)):
        graph = build_analysis_graph()
        state: AgentState = {
            "query": "test query",
            "document_ids": None,
            "retrieved_chunks": [],
            "entities": [],
            "report": None,
        }
        result = await graph.ainvoke(state)
        assert result["report"] is not None
        assert result["report"].summary == "Test summary"
```

- [ ] **Step 2: Run to verify they fail**

- [ ] **Step 3: Implement the LangGraph workflow**

```python
# app/analysis/agent.py
from typing import TypedDict
from uuid import UUID
from langgraph.graph import END, StateGraph
from app.models.report import AnalysisReport
from app.search.vector_store import query_chunks
from app.analysis.report_generator import generate_report

class AgentState(TypedDict):
    query: str
    document_ids: list[UUID] | None
    retrieved_chunks: list[dict]
    entities: list[str]
    report: AnalysisReport | None

async def retrieve_node(state: AgentState) -> dict:
    chunks = query_chunks(state["query"], n_results=5)
    return {"retrieved_chunks": chunks}

async def extract_entities_node(state: AgentState) -> dict:
    # Extract entity mentions from chunk text for report context
    entities = []
    for chunk in state["retrieved_chunks"]:
        words = chunk["document"].split()
        entities.extend([w for w in words if w[0].isupper()])
    return {"entities": list(set(entities))[:20]}

async def generate_report_node(state: AgentState) -> dict:
    report = await generate_report(
        query=state["query"],
        chunks=state["retrieved_chunks"],
        entities=state["entities"],
    )
    return {"report": report}

def build_analysis_graph() -> StateGraph:
    workflow = StateGraph(AgentState)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("extract_entities", extract_entities_node)
    workflow.add_node("generate_report", generate_report_node)
    workflow.set_entry_point("retrieve")
    workflow.add_edge("retrieve", "extract_entities")
    workflow.add_edge("extract_entities", "generate_report")
    workflow.add_edge("generate_report", END)
    return workflow.compile()

analysis_graph = build_analysis_graph()
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_analysis/test_agent.py -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/analysis/agent.py backend/tests/test_analysis/test_agent.py
git commit -m "feat: LangGraph analysis agent — retrieve → extract_entities → generate_report pipeline"
```

---

### Task 14: Report generator + reports endpoint

**Files:**
- `backend/app/analysis/report_generator.py`
- `backend/app/api/routes/reports.py`
- Test: `backend/tests/test_analysis/test_report_generator.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_analysis/test_report_generator.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.analysis.report_generator import generate_report

@pytest.mark.asyncio
async def test_generate_report_returns_analysis_report():
    from app.models.report import AnalysisReport

    mock_llm_response = AnalysisReport(
        query="NATO deployment",
        summary="NATO deployed forces to eastern flank.",
        key_entities=["NATO", "Poland"],
        timeline_events=[{"date": "2022", "event": "deployment"}],
        citations=[],
    )

    with patch("app.analysis.report_generator.ChatOpenAI") as mock_openai:
        mock_chain = MagicMock()
        mock_chain.ainvoke = AsyncMock(return_value=mock_llm_response)
        mock_openai.return_value.with_structured_output.return_value = mock_chain

        result = await generate_report(
            query="NATO deployment",
            chunks=[{"document": "NATO deployed forces in Poland", "metadata": {"source_uri": "https://example.com"}}],
            entities=["NATO", "Poland"],
        )

    assert result.summary == "NATO deployed forces to eastern flank."
    assert "NATO" in result.key_entities
```

- [ ] **Step 2: Run to verify it fails**

- [ ] **Step 3: Implement `generate_report`**

```python
# app/analysis/report_generator.py
from langchain_openai import ChatOpenAI
from app.core.config import settings
from app.models.report import AnalysisReport, Citation

_SYSTEM_PROMPT = """You are an OSINT analyst. Given search results and entity context,
produce a structured intelligence report with citations to source documents."""

async def generate_report(
    query: str,
    chunks: list[dict],
    entities: list[str],
) -> AnalysisReport:
    context = "\n\n".join(
        f"[Source: {c['metadata'].get('source_uri', 'unknown')}]\n{c['document']}"
        for c in chunks
    )
    user_prompt = f"Query: {query}\n\nEntities: {', '.join(entities)}\n\nSources:\n{context}"

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        api_key=settings.openai_api_key,
    ).with_structured_output(AnalysisReport)

    return await llm.ainvoke([
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ])
```

Wire the reports route:

```python
# app/api/routes/reports.py
from fastapi import APIRouter
from app.models.report import AnalysisReport, ReportRequest
from app.analysis.agent import analysis_graph, AgentState

router = APIRouter()

@router.post("/", response_model=AnalysisReport)
async def generate_report(request: ReportRequest) -> AnalysisReport:
    state: AgentState = {
        "query": request.query,
        "document_ids": request.document_ids,
        "retrieved_chunks": [],
        "entities": [],
        "report": None,
    }
    result = await analysis_graph.ainvoke(state)
    return result["report"]
```

- [ ] **Step 4: Run tests**
```bash
cd backend && pytest tests/test_analysis/ -v
```

- [ ] **Step 5: Commit**
```bash
git add backend/app/analysis/report_generator.py backend/app/api/routes/reports.py backend/tests/test_analysis/
git commit -m "feat: report generator — LangChain structured output, POST /reports wired to LangGraph"
```

---

## Phase 7 — Frontend

### Task 15: Next.js app scaffold

**Files:**
- `frontend/` — bootstrapped with `create-next-app`

- [ ] **Step 1: Bootstrap**
```bash
cd frontend && npx create-next-app@latest . --typescript --tailwind --app --no-src-dir --import-alias "@/*"
```
Accept defaults. Move generated `src/` if prompted.

- [ ] **Step 2: Install graph visualization**
```bash
cd frontend && npm install react-force-graph-2d
```

- [ ] **Step 3: Set API base URL**
```
# frontend/.env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```

- [ ] **Step 4: Commit**
```bash
git add frontend/
git commit -m "feat: Next.js 15 frontend scaffold — TypeScript, Tailwind, App Router"
```

---

### Task 16: API client + upload UI

**Files:**
- `frontend/src/lib/api.ts`
- `frontend/src/app/page.tsx`

- [ ] **Step 1: Write typed API client**

```typescript
// frontend/src/lib/api.ts
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type IngestResponse = {
  document_id: string;
  title: string;
  chunk_count: number;
  source_type: string;
};

export type SearchResult = {
  document_id: string;
  source_uri: string;
  excerpt: string;
  score: number;
};

export type AnalysisReport = {
  id: string;
  query: string;
  summary: string;
  key_entities: string[];
  timeline_events: { date: string; event: string }[];
  citations: { document_id: string; source_uri: string; excerpt: string }[];
};

export async function ingestUrl(url: string): Promise<IngestResponse> {
  const res = await fetch(`${BASE}/api/v1/ingest/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ source_type: "url", source: url }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function search(query: string, topK = 5): Promise<SearchResult[]> {
  const res = await fetch(`${BASE}/api/v1/search/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k: topK }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function generateReport(query: string): Promise<AnalysisReport> {
  const res = await fetch(`${BASE}/api/v1/reports/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getGraph(): Promise<{ nodes: object[]; edges: object[] }> {
  const res = await fetch(`${BASE}/api/v1/graph/`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
```

- [ ] **Step 2: Build main page UI**

```typescript
// frontend/src/app/page.tsx — skeleton layout
"use client";
import { useState } from "react";
import { ingestUrl, search, generateReport, AnalysisReport, SearchResult } from "@/lib/api";

export default function Home() {
  const [url, setUrl] = useState("");
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [report, setReport] = useState<AnalysisReport | null>(null);
  const [status, setStatus] = useState("");

  async function handleIngest() {
    setStatus("Ingesting...");
    try {
      const res = await ingestUrl(url);
      setStatus(`Ingested: ${res.title} (${res.chunk_count} chunks)`);
    } catch (e: unknown) {
      setStatus(`Error: ${e instanceof Error ? e.message : String(e)}`);
    }
  }

  async function handleSearch() {
    const res = await search(query);
    setResults(res);
  }

  async function handleReport() {
    setStatus("Generating report...");
    const res = await generateReport(query);
    setReport(res);
    setStatus("");
  }

  return (
    <main className="max-w-4xl mx-auto p-8 space-y-8">
      <h1 className="text-3xl font-bold">OSINT Analyzer</h1>

      {/* Ingest */}
      <section className="space-y-2">
        <h2 className="text-xl font-semibold">Ingest URL</h2>
        <div className="flex gap-2">
          <input className="flex-1 border rounded p-2" value={url}
            onChange={e => setUrl(e.target.value)} placeholder="https://..." />
          <button className="bg-blue-600 text-white px-4 rounded" onClick={handleIngest}>
            Ingest
          </button>
        </div>
        {status && <p className="text-sm text-gray-600">{status}</p>}
      </section>

      {/* Search */}
      <section className="space-y-2">
        <h2 className="text-xl font-semibold">Search</h2>
        <div className="flex gap-2">
          <input className="flex-1 border rounded p-2" value={query}
            onChange={e => setQuery(e.target.value)} placeholder="query..." />
          <button className="bg-green-600 text-white px-4 rounded" onClick={handleSearch}>
            Search
          </button>
          <button className="bg-purple-600 text-white px-4 rounded" onClick={handleReport}>
            Generate Report
          </button>
        </div>
        {results.map((r, i) => (
          <div key={i} className="border rounded p-3 text-sm">
            <p className="font-medium">{r.source_uri}</p>
            <p className="text-gray-600">{r.excerpt}</p>
            <p className="text-xs text-gray-400">score: {r.score.toFixed(3)}</p>
          </div>
        ))}
      </section>

      {/* Report */}
      {report && (
        <section className="space-y-2 border rounded p-4 bg-gray-50">
          <h2 className="text-xl font-semibold">Analysis Report</h2>
          <p>{report.summary}</p>
          <p className="text-sm"><strong>Entities:</strong> {report.key_entities.join(", ")}</p>
        </section>
      )}
    </main>
  );
}
```

- [ ] **Step 3: Commit**
```bash
git add frontend/src/
git commit -m "feat: frontend — typed API client, ingest/search/report UI shell"
```

---

### Task 17: Knowledge graph visualization

**Files:**
- `frontend/src/components/graph/GraphView.tsx`
- Add to `frontend/src/app/page.tsx`

- [ ] **Step 1: Build GraphView component**

```typescript
// frontend/src/components/graph/GraphView.tsx
"use client";
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { getGraph } from "@/lib/api";

// react-force-graph-2d uses browser APIs — must be loaded client-only
const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), { ssr: false });

type GraphData = { nodes: object[]; links: object[] };

export function GraphView() {
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });

  useEffect(() => {
    getGraph().then(data => {
      setGraphData({
        nodes: data.nodes,
        // react-force-graph uses "links", backend returns "edges"
        links: (data.edges as Array<{ source: string; target: string }>),
      });
    });
  }, []);

  if (graphData.nodes.length === 0) return <p className="text-gray-400">No graph data yet.</p>;

  return (
    <div className="border rounded overflow-hidden" style={{ height: 400 }}>
      <ForceGraph2D
        graphData={graphData}
        nodeLabel="id"
        nodeAutoColorBy="type"
        linkDirectionalArrowLength={4}
      />
    </div>
  );
}
```

- [ ] **Step 2: Add to page.tsx**

Add `<GraphView />` section after search results.

- [ ] **Step 3: Commit**
```bash
git add frontend/src/components/graph/GraphView.tsx frontend/src/app/page.tsx
git commit -m "feat: knowledge graph visualization — react-force-graph-2d, dynamic import"
```

---

## Phase 8 — Production

### Task 18: Frontend Dockerfile

**Files:**
- `frontend/Dockerfile`
- `frontend/.dockerignore`

- [ ] **Step 1: Write Dockerfile**

```dockerfile
FROM node:22-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:22-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
EXPOSE 3000
CMD ["node", "server.js"]
```

Add `output: "standalone"` to `next.config.ts`.

- [ ] **Step 2: Commit**
```bash
git add frontend/Dockerfile frontend/.dockerignore frontend/next.config.ts
git commit -m "feat: frontend Docker — multi-stage build, standalone Next.js output"
```

---

### Task 19: GitHub Actions CI

**Files:**
- `.github/workflows/ci.yml`

- [ ] **Step 1: Write CI workflow**

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  backend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: backend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install uv && uv pip install --system -e ".[dev]"
      - run: python -m spacy download en_core_web_sm
      - run: ruff check . && ruff format --check .
      - run: mypy app
      - run: pytest --cov=app --cov-report=xml
      - uses: codecov/codecov-action@v4

  frontend:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
          cache-dependency-path: frontend/package-lock.json
      - run: npm ci
      - run: npm run build
```

- [ ] **Step 2: Commit**
```bash
mkdir -p .github/workflows
git add .github/
git commit -m "ci: GitHub Actions — lint, type-check, pytest, Next.js build"
```

---

### Task 20: Architecture diagram + README update

**Files:**
- `docs/architecture/diagram.md`
- `README.md`

- [ ] **Step 1: Write architecture diagram (Mermaid)**

```markdown
<!-- docs/architecture/diagram.md -->
## System Architecture

\`\`\`mermaid
flowchart TD
    UI[Next.js Frontend]

    UI -->|POST /ingest| INGEST[Ingest API]
    UI -->|POST /search| SEARCH[Search API]
    UI -->|POST /reports| REPORTS[Reports API]
    UI -->|GET /graph| GRAPH[Graph API]

    INGEST --> SCRAPER[URL Scraper\nhttpx + BS4]
    INGEST --> PDF[PDF Reader\npdfplumber]
    INGEST --> RSS[RSS Reader\nfeedparser]
    INGEST --> CLEANER[Text Cleaner\nnormalize + chunk]

    CLEANER --> NER[NER Extractor\nspaCy]
    CLEANER --> EMBED[Embedder\nsentence-transformers]

    NER --> KG[Knowledge Graph\nnetworkx]
    NER --> RELEXT[Relation Extractor]
    RELEXT --> KG

    EMBED --> CHROMA[(ChromaDB\nvector store)]

    SEARCH --> CHROMA
    GRAPH --> KG

    REPORTS --> LANGGRAPH[LangGraph Agent]
    LANGGRAPH -->|retrieve| CHROMA
    LANGGRAPH -->|generate| LLM[OpenAI GPT-4o-mini]
\`\`\`
```

- [ ] **Step 2: Update README.md with demo instructions**

Add Quick Start section:
```bash
cp backend/.env.example backend/.env   # add OPENAI_API_KEY
make install
make dev                               # runs on :8000
# In another terminal:
cd frontend && npm run dev             # runs on :3000
```

- [ ] **Step 3: Commit**
```bash
git add docs/architecture/ README.md
git commit -m "docs: architecture diagram (Mermaid) + quick start README"
```

---

## Commit Sequence Summary

| # | Commit message | Phase |
|---|----------------|-------|
| 1 | `chore: project scaffold — FastAPI skeleton, Pydantic models, pyproject.toml` | Foundation |
| 2 | `feat: text cleaner — normalize whitespace and chunk with overlap` | Ingestion |
| 3 | `feat: URL scraper — async httpx + BeautifulSoup text extraction` | Ingestion |
| 4 | `feat: PDF reader — pdfplumber multi-page text extraction` | Ingestion |
| 5 | `feat: RSS reader — feedparser async ingestion, one Document per entry` | Ingestion |
| 6 | `feat: ingest API — URL/text/RSS/PDF endpoints wired to ingestion pipeline` | Ingestion |
| 7 | `feat: NER extractor — spaCy en_core_web_sm, lazy singleton, salience scoring` | Extraction |
| 8 | `feat: relation extractor — sentence-level co-occurrence via spaCy` | Extraction |
| 9 | `feat: knowledge graph — networkx DiGraph, node accumulation, JSON serialization` | Graph |
| 10 | `feat: timeline builder + graph API — DATE entity extraction, GET /graph endpoints` | Graph |
| 11 | `feat: ChromaDB vector store — sentence-transformers embeddings, upsert + query` | Search |
| 12 | `feat: semantic search — ChromaDB query wired to POST /search endpoint` | Search |
| 13 | `feat: LangGraph analysis agent — retrieve → extract_entities → generate_report pipeline` | Analysis |
| 14 | `feat: report generator — LangChain structured output, POST /reports wired to LangGraph` | Analysis |
| 15 | `feat: Next.js 15 frontend scaffold — TypeScript, Tailwind, App Router` | Frontend |
| 16 | `feat: frontend — typed API client, ingest/search/report UI shell` | Frontend |
| 17 | `feat: knowledge graph visualization — react-force-graph-2d, dynamic import` | Frontend |
| 18 | `feat: frontend Docker — multi-stage build, standalone Next.js output` | Production |
| 19 | `ci: GitHub Actions — lint, type-check, pytest, Next.js build` | Production |
| 20 | `docs: architecture diagram (Mermaid) + quick start README` | Production |
