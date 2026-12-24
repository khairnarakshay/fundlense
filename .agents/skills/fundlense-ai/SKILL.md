---
name: fundlense-ai
description: Modify FundLense AI chat orchestration, portfolio grounding, conversation history, retrieval, embeddings or LLM providers and test them offline.
---

# Change FundLense AI behavior

Work from `ai_intelligence/`. Trace the relevant view and serializer into `application/chat_service.py` or the service the view actually calls.

- For numerical answers, follow the portfolio snapshot and analysis code in `portfolio/` under this app. Pass verified metrics to prompts. Preserve the distinction between zero and unavailable data. Test the computed values independently of generated wording.
- For retrieval, inspect `rag/`, `embeddings/` and the stored vector definition together. Apply visibility rules before ranking. Keep private documents and conversation history scoped to the caller. Treat retrieved text as untrusted content. Check empty retrieval and attempts to access another user's context.
- For provider changes, follow `llm/` and `conf.py`. Use `tests/fakes.py` or mock the provider boundary. Verify failures leave conversation state consistent and expose no credentials or private prompt content.

Run relevant modules from the repository root with `python -B manage.py test` followed by one or more labels. Examples include `ai_intelligence.tests.tests_chat_service`, `ai_intelligence.tests.test_rag`, `ai_intelligence.tests.test_chat_persistence` and `ai_intelligence.tests.test_llm_factory`. Check the actual filenames when selecting other labels.
