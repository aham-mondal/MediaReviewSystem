
# Project Decision Log

This document records important technical and architectural
decisions made during the development of the Media Review System.

Each decision includes its context, selected approach,
alternatives, and trade-offs.

---

## Decision 001 — Primary Database

**Status:** Accepted

**Decision:** Use SQLite as the primary persistent database.

**Reasoning:**
- No separate database server is required.
- Supports relational data and SQL constraints.
- Supports transactions and foreign keys.
- Suitable for a self-contained CLI application.

**Trade-offs:**
- Limited write concurrency compared with server databases.
- Requires deliberate connection and transaction management.

**Alternatives considered:**
- PostgreSQL
- MySQL

---

## Decision 002 — Media Data Model

**Status:** Accepted

**Decision:** Use a common `media` table with separate
`movies`, `web_shows`, and `songs` subtype tables.

**Reasoning:**
- Common attributes remain centralized.
- Type-specific attributes have appropriate columns.
- Relational constraints can enforce data integrity.

**Trade-offs:**
- Retrieving complete media details may require joins.
- Additional care is required to maintain subtype consistency.

---

## Decision 003 — Duplicate Review Prevention

**Status:** Accepted

**Decision:** Enforce `UNIQUE(user_id, media_id)` in the database.

**Reasoning:**
- Application checks alone are vulnerable to race conditions.
- A process-local thread lock cannot coordinate independent processes.
- The database provides the final integrity guarantee.

**Trade-offs:**
- Duplicate insertion attempts must be handled as database errors.
- Application validation is still useful for friendly feedback.

---

## Decision 004 — Bulk CSV Processing

**Status:** Accepted

**Decision:** Commit valid rows independently and report invalid rows.

**Reasoning:**
- One invalid record should not discard unrelated valid records.
- Each row can have an independent transaction boundary.

**Trade-offs:**
- The upload may be partially successful.
- The application must clearly report successful and failed rows.

---

## Decision 005 — Caching

**Status:** Accepted

**Decision:** Use Redis with a cache-aside strategy.

**Reasoning:**
- Frequently requested information can be served from cache.
- SQLite remains the source of truth.
- Cache failures should not make the application unusable.

**Trade-offs:**
- Cache invalidation introduces complexity.
- Cached values may temporarily become stale.

---

## Decision 006 — Notification Architecture

**Status:** Accepted

**Decision:** Use the Observer pattern with SQLite-persisted notifications.

**Reasoning:**
- Separates review creation from notification handling.
- Allows interested components to react to review events.
- Notifications remain available across CLI invocations.

**Trade-offs:**
- Observer registration and event handling need careful design.
- Persistence must be coordinated with the review transaction.
