# fastapi-crm-attribution-audit

A small FastAPI sandbox for investigating CRM attribution blockers when contact activity events do not contain a reliable actor / user ID.

This project focuses on a common integration problem in CRM-style systems:

- a contact activity event exists
- the lead owner is known
- but the actual rep who made the call / email / text is missing from the payload

When that happens, systems often fall back to the assigned lead owner and misattribute performance.

This repository is not a VinSolutions implementation and does not attempt to mirror any private or inaccessible CRM environment.
Instead, it recreates the attribution decision problem itself in a minimal, testable way.

---

## What this project simulates

A CRM event flow where:

- `lead owner` and `actual actor` may be different
- contact activity events may not include `actor_user_id`
- attribution may require additional audit hints from secondary sources
- some events can be resolved
- some can only be inferred
- some should remain explicitly unresolved

---

## Attribution outcomes modeled

This sandbox classifies events into the following outcomes:

- `resolved`
  - the event payload includes a reliable actor / user ID
- `inferred`
  - the actor is not present in the event, but a strong nearby audit hint points to a single user
- `fallback_to_owner`
  - no strong audit hint exists, so the assigned lead owner is used as a fallback
- `conflicted`
  - multiple strong audit hints point to different users
- `unknown`
  - there is not enough information to attribute the activity safely

The purpose is not to force false certainty.
The purpose is to separate what is known, inferred, assumed, and unresolved.

---

## Why this exists

In real CRM integrations, the hardest problems are often not CRUD or framework issues.

The real blocker is often this:

- the event exists
- the action matters
- but the actor is missing

That turns attribution into an audit problem rather than a simple mapping problem.

This sandbox was built to practice and demonstrate that exact investigation pattern.

---

## Tech stack

- FastAPI
- SQLAlchemy
- SQLite
- Pydantic

---

## Project structure

    fastapi-crm-attribution-audit/
    ├── app/
    │   ├── main.py
    │   ├── db.py
    │   ├── models.py
    │   ├── schemas.py
    │   └── services.py
    ├── requirements.txt
    ├── Dockerfile
    ├── .dockerignore
    └── README.md

---

## Data model overview

### User
Represents a salesperson or user in the CRM context.

### Lead
Represents a lead and its assigned owner.

### ContactActivityEvent
Represents an outbound activity event such as:

- call
- email
- text
- appointment

The key problem is that `actor_user_id` may be missing.

### ActivityAuditHint
Represents secondary evidence that may help attribution, such as:

- note author
- call log user
- history modifier
- manual override

---

## API endpoints

### `POST /events/contact-activity`
Create a contact activity event.

### `POST /audit-hints`
Create a secondary attribution hint.

### `GET /audit/attribution/{external_event_id}`
Evaluate attribution for a single event.

### `GET /audit/unresolved`
List events that remain `unknown` or `conflicted`.

---

## Example scenarios

This repository supports patterns like:

### 1. Resolved
The event payload already contains `actor_user_id`.

### 2. Inferred
The event has no actor, but a strong nearby audit hint points to one rep.

### 3. Fallback to owner
The event has no actor and no strong hint, so the lead owner is used.

### 4. Conflicted
Multiple strong hints point to different reps.

### 5. Unknown
There is no actor, no strong hint, and no safe owner fallback.

---

## Run locally

### 1. Clone the repository

    git clone https://github.com/hiro-kuroe/fastapi-crm-attribution-audit
    cd fastapi-crm-attribution-audit

### 2. Create and activate a virtual environment

#### Windows (cmd)

    python -m venv venv
    venv\Scripts\activate

#### macOS / Linux

    python3 -m venv venv
    source venv/bin/activate

### 3. Install dependencies

    pip install -r requirements.txt

### 4. Start the API

    uvicorn app.main:app --reload

### 5. Open Swagger UI

    http://localhost:8000/docs

---    

## Run with Docker

### 1. Build the image

    docker build -t fastapi-crm-attribution-audit .

### 2. Run the container

    docker run -p 8000:8000 fastapi-crm-attribution-audit

### 3. Open Swagger UI

    http://localhost:8000/docs
    
---

## Quick test flow in Swagger

A simple way to test the attribution logic:

### Step 1: Create a contact activity event

Use `POST /events/contact-activity` with:

    {
      "external_event_id": "evt_002",
      "external_lead_id": "lead_123",
      "activity_type": "email",
      "occurred_at": "2026-03-28T14:00:00",
      "assigned_user_id_snapshot": "user_owner_1",
      "actor_user_id": null,
      "source": "crm_event"
    }

### Step 2: Create an audit hint

Use `POST /audit-hints` with:

    {
      "external_lead_id": "lead_123",
      "hint_type": "note_author",
      "external_hint_user_id": "user_rep_9",
      "hint_timestamp": "2026-03-28T14:01:00",
      "confidence": 0.92
    }

### Step 3: Evaluate attribution

Use `GET /audit/attribution/{external_event_id}` with:

    evt_002

Expected result:

- `attribution_status: inferred`
- `attributed_user_id: user_rep_9`

This demonstrates the case where the event itself does not contain an actor ID, but a strong nearby audit hint allows attribution to be inferred.

---

## Current purpose

This is an investigation sandbox, not a production-ready CRM integration.

It is useful for:

- modeling attribution blockers
- testing audit-first logic
- explaining why owner-based attribution can fail
- demonstrating explicit unresolved outcomes
- preparing for real-world CRM/API investigation work

---

## Important limitation

This project does not connect to any real CRM platform by default.

It does not include:

- private API access
- vendor-specific authentication
- production event subscriptions
- proprietary payload schemas
- tenant-specific business rules

To use this against a real environment, the input schemas, available hint sources, and attribution rules would need to be adapted to the actual accessible payloads and systems.

---

## Positioning

This project is built around one core idea:

When actor data is missing, attribution is not just a coding task.
It becomes a structured audit problem.

That is the problem this repository is meant to study.