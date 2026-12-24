---
name: fundlense-api
description: Add or change FundLense Django REST Framework endpoints, including validation, ownership checks, pagination and response contracts.
---

# Change a FundLense endpoint

1. Resolve the prefix in `FundLens/urls.py` and the suffix in the app's `urls.py`. Check the page or API consumer and a neighboring endpoint before choosing field names, methods and status codes.
2. Inspect DRF defaults and view overrides. Filter private querysets by the authenticated user before lookup, aggregation or pagination. Verify ownership of supplied foreign keys. Preserve intentional public authentication flows.
3. Validate input with the app's serializer. Keep HTTP handling in the view and domain work in the owning service. Reuse `core/pagination.py` where applicable. Use an atomic transaction for writes that must succeed together.
4. For standard JSON endpoints use `core.response.api_response(st, msg, data=None, pagination=None)`. The helper sets the HTTP status from `st`, maps absent data to an empty object and omits absent pagination. Preserve specialized response contracts.
5. Exercise the URL with valid, malformed and unauthenticated requests. For private resources, use two users and assert the second cannot read or mutate the first user's records. Check the HTTP status, envelope and database effects. Cover page boundaries for lists.
