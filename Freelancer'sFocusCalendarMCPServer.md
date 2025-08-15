# Freelancer's Focus Calendar MCP Server

## Core Features

- Event CRUD with title, time, description, client, tags

- Webhook reminders with signed callbacks and retries

- Calendar views: day/week/month with filters

- Google Calendar two-way sync (incremental)

- API Key security and Google OAuth2

- OpenAPI docs and examples

## Tech Stack

{
  "Web": {
    "arch": "html",
    "component": null
  },
  "iOS": null,
  "Android": null
}

## Design

API-first FastAPI service; SQLite + SQLModel for MVP; APScheduler for reminders; google-api-python-client for GCal; clear modular layers (api, schemas, models, services).

## Plan

Note: 

- [ ] is holding
- [/] is doing
- [X] is done

---

[X] Initialize project skeleton

[X] Event CRUD

[X] Calendar views

[ ] Webhook reminders

[ ] Google Calendar sync

[ ] Security & Docs
