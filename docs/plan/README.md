# 04-project-osint-analyzer — Plan

## Global Context

**This project's role:** Main portfolio piece for DefTech job applications.
**Phase:** 2+ (weeks 15-17). Last project before active job search.
**Target companies:** CyberHarbor (LLM/RAG), Everstar (LLM Systems), Osavul (OSINT AI)
**Previous:** [03-staff-ai-product](../../03-staff-ai-product/)

## What To Build

Multi-source OSINT analyzer: ingest → extract → analyze → report.

**Features:**
- Multi-source ingestion (URLs, PDFs, text, RSS feeds)
- Entity extraction (named entities, locations, organizations)
- Knowledge graph construction (entity relationships)
- Semantic search across all ingested sources
- AI-generated analysis reports with citations
- Timeline reconstruction from multiple sources

**Stack:** Python (FastAPI + LangChain + LangGraph) + React/Next.js + Docker

## Why This Impresses DefTech Employers

| What they see | What it proves |
|---------------|---------------|
| OSINT domain | Understands defense intelligence workflows |
| Multi-source RAG | Beyond basic "chat with PDF" |
| Entity extraction | NLP competency |
| Knowledge graph | Data modeling, not just API calls |
| Production deployment | Docker, tests, CI/CD |

## Completion Criteria

- [ ] Working demo with 3+ data sources
- [ ] Entity extraction producing structured output
- [ ] Semantic search with relevance scoring
- [ ] AI-generated report from analyzed data
- [ ] Deployed demo (fly.io / Railway)
- [ ] Clean GitHub repo with architecture diagram
- [ ] Can demo in 5 minutes to a hiring manager
