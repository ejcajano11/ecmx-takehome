# Meter Data Ingestion System

## Overview

A Python-based meter data ingestion application that retrieves electricity readings from a mock utility API, validates and stores them in PostgreSQL, and provides a dashboard for monitoring ingestion results and hourly consumption.

## Architecture

```text
Mock Utility API
       |
       v
Python Ingestion Service
       |
       v
Validation and Processing
       |
       v
PostgreSQL
       |
       v
FastAPI Backend
       |
       v
Operator Dashboard
```

## Features

- Ingest meter readings for a specified date.
- Retry failed API requests with timeout handling.
- Validate incoming data.
- Prevent duplicate readings.
- Handle revised readings without overwriting newer revisions with older data.
- Support rerunning ingestion.
- Track customer ingestion status and errors.
- Aggregate readings into hourly consumption.
- Handle California daylight saving time.
- Display ingestion summaries and customer statuses.
- Visualize customer hourly usage and missing readings.

## Requirements

- Docker
- Docker Compose

## Running the Application

Start the application and its dependencies:

```bash
docker compose up --build
```

Run ingestion for a specific date:

```bash
docker compose run --rm app python -m ingest --date 2026-11-01
```

Run automated tests:

```bash
docker compose run --rm app pytest
```

Open the dashboard:

```text
http://localhost:8000/
```

## Main Design Decisions

- **PostgreSQL:** Used for persistent storage of customers, readings, and ingestion status.
- **Idempotent ingestion:** Repeated runs should not create duplicate readings.
- **Revision handling:** Only newer revisions replace existing readings.
- **Separate ingestion and API layers:** Keeps data processing independent from dashboard presentation.
- **Hourly aggregation:** Usage is calculated from the stored interval readings.
- **Dashboard:** Provides an operator-focused view of ingestion results and customer usage.

## Limitations and Future Improvements

- Expand automated test coverage, particularly around retries, revisions, missing readings, and daylight saving time.
- Improve dashboard filtering and error reporting.
- Add structured logging and monitoring.
- Consider background scheduling for automated ingestion.
- Improve handling and reporting of partially completed ingestion.

## Project Structure

```text
.
├── app/
│   ├── main.py
│   ├── database.py
│   └── static/
│       ├── index.html
│       ├── app.js
│       └── style.css
├── ingest/
│   └── ...
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── README.md
└── AI_USAGE.md
```

*The project structure is simplified to highlight the main components.*