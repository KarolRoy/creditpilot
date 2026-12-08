---
title: Role-Aware RAG System Design
roles: [admin]
category: model-technical
source: CreditPilot app (code)
last_reviewed: 2026-12-04
---

# Role-Aware RAG System Design

## How are documents organized and parsed during ingestion?
Knowledge documents live under `learn/` across four folders: `learn/common/` (all roles), `learn/borrower/` (`borrower` + `admin`), `learn/lender/` (`lender` + `admin`), and `learn/admin/` (`admin` only). Every markdown file includes YAML front matter (`title`, `roles`, `category`, `source`, `last_reviewed`). `ingest.py` parses front matter, splits content cleanly by `## Question?` headings (falling back to token-bounded chunks with 10-15% overlap if a section exceeds 500 tokens), strips footer `Related questions` / `Sources` lines from chunk text, and embeds all chunks into `models/chatbot/index.joblib`.

## How is role-based access control enforced before retrieval?
Role filtering is enforced **before** scoring or ranking any candidate chunks—never solely via system-prompt instructions. When `retrieve(question, role=...)` runs, it selects only chunk indices whose `roles` metadata includes the active role (`borrower` -> `common` + `borrower`; `lender` -> `common` + `lender`; `admin` -> all chunks). Consequently, `borrower` and `lender` queries can mathematically never retrieve `admin` chunks (such as AUC, leakage, or hyperparameter documents).

## How does hybrid retrieval and similarity thresholding work?
Retrieval combines **BM25 lexical scoring** (with query-term weighting and length normalization over chunk headings + bodies) with **vector similarity** (TF-IDF cosine or Gemini `gemini-embedding-001` cosine when `EMBED_BACKEND=gemini`) using weighted reciprocal/normalized score fusion. After filtering to role-allowed chunks, if the top hit falls below the relevance threshold (`MIN_SCORE` and minimum lexical/semantic signal), the pipeline skips calling the LLM and returns a deterministic role-specific fallback.

## How are small-talk intents, prompts, and citations handled?
Before running retrieval, `rag.py` detects greetings (`hi`, `hello`), thanks (`thank you`), and help/capability questions (`what can you do`, `help`) and returns a fixed role-appropriate reply immediately. For valid grounded queries, `rag.py` selects a role-specific system prompt (short plain answers for borrowers, underwriting-focused answers for lenders, full technical answers for admins), sends only the top 4-6 filtered chunks to Gemini (`gemini-2.5-flash` / fallback flash models), and returns friendly source labels (`Document Title — Section Heading`) rather than raw filenames.

**Related questions:** What is the model architecture? What are common examiner questions for Admin?
**Sources:** CreditPilot app (code)
