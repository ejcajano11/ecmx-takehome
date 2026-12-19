# AI Usage Documentation

## Overview

AI was used as a development assistant for technical guidance, troubleshooting, code review, and documentation.

I made the final decisions on the application's architecture, implementation approach, database behavior, and user experience. AI suggestions were evaluated and modified based on the actual requirements and application behavior.

## How AI Was Used

- **Technical Guidance:** Helped explain Python, PostgreSQL, Docker, API handling, and frontend concepts.
- **Troubleshooting:** Assisted in investigating database errors, Docker issues, API problems, and JavaScript bugs.
- **Code Review:** Suggested improvements to existing code, which I reviewed before implementing.
- **Documentation:** Assisted in organizing and writing project documentation.

## Key Decisions Made by Me

- Developed the application incrementally instead of generating everything at once.
- Kept Customer Ingestion Status permanently visible in a table.
- Used a modal for customer-specific hourly usage.
- Chose to highlight missing readings in the hourly chart.
- Decided to disable hourly usage access for customers with failed ingestion.
- Validated implementation behavior using actual database records and controlled test scenarios.

## Validation and Responsibility

AI suggestions were not accepted blindly. Some required corrections because they did not match the actual database schema or application behavior.

I executed the commands, inspected database records, tested functionality, and decided which changes to keep.

**I am responsible for the final implementation and can explain the technical decisions and behavior of the application.**