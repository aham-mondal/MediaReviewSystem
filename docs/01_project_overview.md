
# Media Review and Recommendation System

## 1. Project Overview

The Media Review and Recommendation System is a Python-based,
command-line application that allows users to manage media,
submit reviews, discover highly rated content, and receive
personalized recommendations.

The application supports three media categories:

- Movies
- Web Shows
- Songs

The project is designed to demonstrate practical backend
engineering concepts, including relational database design,
object-oriented programming, software architecture,
concurrency, caching, design patterns, and automated testing.

## 2. Project Objectives

The primary objectives are:

1. Build a modular and maintainable Python application.
2. Implement user and media management.
3. Allow users to create, update, and delete reviews.
4. Prevent duplicate reviews by the same user for the same media.
5. Generate recommendations using review data and user preferences.
6. Support bulk review submissions through CSV files.
7. Handle concurrent operations safely.
8. Introduce Redis caching to improve read performance.
9. Implement notifications using the Observer design pattern.
10. Establish automated testing and proper documentation.

## 3. Technology Stack

| Technology | Intended responsibility |
|---|---|
| Python | Application development |
| SQLite | Primary persistent database |
| Redis | Caching |
| uv | Python project and dependency management |
| argparse | Command-line interface |
| pytest | Automated testing |
| Git | Version control |

## 4. High-Level Architecture

The application is intended to use a layered architecture.

### Presentation Layer
Receives user commands and displays results.

### Service Layer
Contains business logic, validation, and application workflows.

### Repository Layer
Handles database operations and separates SQL from business logic.

### Data Layer
SQLite stores persistent application data. Redis acts as an
optional cache rather than the primary source of truth.

Additional components will support media creation, notifications,
recommendations, configuration, and testing.

## 5. Core Functional Modules

- User Management
- Media Management
- Review Management
- Favorites
- Notifications
- Recommendations
- Bulk CSV Processing
- Caching
- CLI Interface

## 6. Important Architectural Decisions

### 6.1 Database Choice

SQLite will be the primary database.

It provides relational tables, constraints, transactions,
and persistent storage without requiring a separate database
server.

Its concurrency limitations will be studied and addressed
through appropriate connection management, transactions,
timeouts, and bounded retries.

### 6.2 Media Data Model

A common media table will store shared attributes.

Separate tables will store movie-specific, web-show-specific,
and song-specific attributes.

### 6.3 Duplicate Review Prevention

The database will enforce a UNIQUE constraint on the combination
of user_id and media_id.

Application-level validation will provide user-friendly feedback,
but the database constraint will be the final integrity guarantee.

### 6.4 Bulk Upload Behaviour

Valid CSV rows will be committed independently.

Invalid rows will be reported without preventing other valid rows
from being processed.

Fatal database or system failures will be handled separately.

### 6.5 Caching

SQLite remains the source of truth.

Redis will use a cache-aside strategy, with expiration and
invalidation rules. The application must remain functional
when Redis is unavailable.

### 6.6 Notifications

The Observer pattern will be used to identify users who
favorited media when another user submits a review.

Notifications will be persisted in SQLite.

## 7. Security and Reliability Considerations

- Parameterized SQL queries.
- Database constraints and input validation.
- Secure password hashing when authentication is introduced.
- Environment-based configuration.
- No committed credentials or secrets.
- Proper exception handling and logging.
- Safe transaction and resource management.
- Automated testing of normal and failure scenarios.

## 8. Development Methodology

The project follows an incremental, project-based learning approach.

Each feature will be introduced through:

1. Essential theoretical foundations.
2. Design and architectural reasoning.
3. Guided implementation.
4. Code review and debugging.
5. Testing and edge-case analysis.
6. Documentation.
7. Whiteboard explanation and design defence.

## 9. Current Development Status

- [x] Project directory created.
- [x] Git repository initialized.
- [x] Main branch configured.
- [x] Python project initialized using uv.
- [x] Initial .gitignore created.
- [ ] Application architecture implemented.
- [ ] Database schema implemented.
- [ ] Core application modules implemented.
- [ ] Testing and documentation completed.

## 10. Project Scope

This is initially a command-line application.

A graphical interface, web application, machine learning
recommendation engine, or distributed deployment is outside
the initial scope unless introduced as a justified extension.
