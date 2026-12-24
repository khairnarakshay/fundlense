---
name: create-django-api
description: Plan and implement a new FundLense Django REST endpoint with approval before edits. Use fundlense-api directly for fixes to existing endpoints.
---

# Create a Django REST endpoint

Use the request following `$create-django-api` as the requirement. If the endpoint's purpose is missing, ask for it.

1. Read [the API workflow](../fundlense-api/SKILL.md). Inspect the owning app, URL includes, models, serializers, services, permissions, consumers and nearby tests.
2. Present the proposed method and path, request and response examples with synthetic data, ownership rules, affected files, schema impact and tests. Identify any unresolved decisions.
3. Pause before editing until the user approves the plan. If the user already approved this plan, proceed without asking again.
4. Implement the approved scope using the API workflow. Add regression coverage, run focused checks and report the resulting contract, changed files and any unverified behavior.
