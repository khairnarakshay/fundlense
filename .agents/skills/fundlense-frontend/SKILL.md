---
name: fundlense-frontend
description: Build or debug FundLense server-rendered Django pages, shared templates and authenticated JavaScript interactions.
---

# Change a FundLense page

1. Trace `frontend/urls.py` through `frontend/views.py` to the page template. Inspect `frontend/templates/base/base.html` for available blocks, shared scripts and navigation before adding assets.
2. Check the actual endpoint and response fields. For authenticated JSON calls inspect `frontend/static/js/secureFetch.js`. Its `secureFetch(url, method, bodyData)` returns parsed JSON, can return null on session expiry and throws for other failed HTTP responses. Guard null before accessing data and clear loading indicators in all paths.
3. Reuse the existing auth guard, alerts and loader where applicable. Keep user and model output escaped. Use text nodes for plain text and preserve CSRF handling for writes.
4. Extend `frontend/tests.py` for route, access and template behavior. For browser changes, exercise success, empty, error and expired-session states with synthetic data. Check narrow screens and keyboard operation. Distinguish browser checks from Django rendering tests in the report.
