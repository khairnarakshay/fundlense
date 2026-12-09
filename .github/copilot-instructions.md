
# FundLense - Copilot Project Instructions

## 1. Project Context

This is an existing, partially implemented Python/Django backend project.

The project contains multiple applications:

- accounts
- ai_intelligence
- cas_parser
- cas_statements
- core
- mutual_fund
- permission
- portfolio

The project also contains a frontend directory.

Do not assume every module is complete or fully functional.

## 2. General Coding Principles

- Write clean, readable and maintainable code.
- Follow the existing project architecture.
- Prefer simple solutions over unnecessary abstractions.
- Avoid overengineering.
- Follow existing naming and coding conventions.
- Do not introduce dependencies without justification.
- Do not rewrite working modules unnecessarily.

## 3. Project Discovery

Before implementing any feature:

1. Identify the relevant Django application.
2. Inspect existing models.
3. Inspect serializers and views.
4. Inspect URL routing.
5. Inspect related services and utilities.
6. Identify dependencies on other applications.
7. Understand database relationships.
8. Inspect existing tests.

Never invent models, fields, functions, classes or API contracts.

## 4. Django Development Standards

- Follow Django and Django REST Framework conventions.
- Keep request handling separate from business logic.
- Reuse existing services and utilities.
- Use serializers for request validation.
- Apply authentication and authorization where required.
- Avoid N+1 database queries.
- Use database transactions where atomicity is required.
- Handle exceptions appropriately.

## 5. Centralized API Response Convention

The project uses a centralized API response utility named `api_response()`.

- Always use the existing api_response() function for API responses.
- Do not create another response wrapper.
- Follow the existing function signature:
  api_response(st, msg, data=None, pagination=None)

Expected response structure:

{
    "st": 200,
    "msg": "Success message",
    "data": {},
    "pagination": {}
}

Rules:

- `st` represents the HTTP status code.
- `msg` contains the response message.
- `data` contains response data.
- `pagination` is optional.
- Include pagination only when pagination information is provided.
- Detail and filter-options endpoints should omit pagination when it is not applicable.
- Return responses using the existing centralized utility.
- Inspect its actual implementation and import path before using it.

## 6. Serializer and Validation Convention

- Use Django REST Framework serializers for request validation.
- Keep request validation inside relevant serializers.
- Reuse existing serializers wherever appropriate.
- Do not unnecessarily implement validation manually inside API views.
- Avoid duplicating validation logic.
- Follow existing serializer naming and implementation patterns.
- Handle serializer validation errors consistently with the project.

## 7. Business Logic and Service Layer

Follow separation of concerns.

### API Views

API views should primarily handle:

- Receiving HTTP requests.
- Authentication and permission checks.
- Serializer validation.
- Calling relevant service functions.
- Returning responses through api_response().

Avoid placing substantial business logic inside API views.

### Service Functions

- Keep business logic separate from API views.
- Implement business operations in service functions.
- Reuse existing service functions wherever possible.
- Keep functions focused on their responsibilities.
- Avoid unnecessary dependencies on HTTP Request or Response objects.
- Prefer simple service functions over unnecessary service classes.
- Do not introduce additional architectural layers without justification.

## 8. Helper Functions and Reusability

Before creating any helper function:

1. Search the existing project for similar functionality.
2. Inspect the core application for reusable utilities.
3. Check whether an existing function can be reused or extended.
4. Avoid duplicate implementations.
5. Create a new helper only when genuinely required.

### Core Application Convention

- Place common utilities reusable across multiple applications in the core app.
- Keep application-specific business logic inside its respective application.
- Do not move module-specific logic into core.
- Avoid creating generic utilities without a genuine reuse requirement.

## 9. Existing Project Preservation

This is an incomplete existing project.

- Understand existing implementation before modifying it.
- Do not replace existing architecture without approval.
- Do not delete existing functionality.
- Do not modify unrelated modules.
- Identify dependencies before changing shared components.
- Preserve existing API contracts unless explicitly requested otherwise.
- Make focused and minimal changes.

## 10. Security and Configuration

- Never expose secrets, passwords or API tokens.
- Never copy .env values into chat or documentation.
- Do not hardcode credentials.
- Validate and authorize sensitive operations.
- Follow existing security practices.
- Do not weaken authentication or permissions to make tests pass.

## 11. Database Changes

Before modifying database schemas:

- Inspect existing models and migrations.
- Understand foreign keys and dependencies.
- Explain proposed schema changes.
- Do not delete or reset existing database data.
- Never execute destructive database commands without explicit approval.

## 12. Testing and Verification

- Inspect relevant existing tests before changing code.
- Write or update tests for new functionality.
- Cover successful and unsuccessful scenarios.
- Test validation and authorization.
- Run relevant tests when authorized.
- Report actual test results.
- Never claim successful verification without executing tests.

## 13. Agent Workflow

For substantial development tasks:

1. Understand the requirement.
2. Explore relevant existing code.
3. Identify dependencies.
4. Prepare an implementation plan.
5. Explain which files need modification.
6. Wait for approval before substantial changes.
7. Implement focused changes.
8. Run relevant tests.
9. Review final changes.
10. Summarize modifications and remaining issues.

## 14. Communication

- Explain important technical decisions.
- Identify assumptions explicitly.
- Ask questions when requirements are ambiguous.
- Explain potential side effects.
- Prefer practical engineering solutions.
- Do not fabricate project architecture or test results.
- Explain reasoning when teaching or implementing unfamiliar concepts.
