# Notification System

## 1. Introduction

The Media Review System includes a notification feature that informs users when another user reviews media they have added to their favourites.

For example:

1. Alice adds *Interstellar* to her favourites.
2. Bob submits a review for *Interstellar*.
3. The system identifies Alice as a user who should receive a notification.
4. The system prints a notification message for Alice.

The implementation uses the **Observer Design Pattern**.

The notification system is implemented in:

```text
src/mediareviewsystem/notifications.py
```

It works with the `users`, `media`, `reviews`, and `favourites` tables in SQLite.

## 2. Functional Requirements

The notification feature should:

- Identify users who have favourited a particular media item.
- Identify other users who have reviewed that media item.
- Exclude the reviewer from receiving a notification about their own review.
- Notify each eligible favourite owner.
- Support multiple notification recipients.
- Avoid affecting the review data when notifications are checked.

### Example

Suppose the database contains:

| User | Media | Action |
|---|---|---|
| Alice | Interstellar | Added to favourites |
| Bob | Interstellar | Submitted a review |
| Charlie | Interstellar | Submitted a review |

When notifications are checked for Interstellar:

- Alice receives a notification about Bob's review.
- Alice receives a notification about Charlie's review.
- Bob does not receive a notification about his own review.
- Charlie does not receive a notification about his own review unless they independently qualify as a favourite owner.

## 3. Observer Design Pattern

The Observer Pattern is a behavioural design pattern.

It defines a relationship between:

- **Subject:** The object being observed.
- **Observer:** An object that wants to receive updates when something happens to the subject.

When the subject has an update to communicate, it notifies its registered observers.

### 3.1 Real-world analogy

Consider a YouTube channel.

- The channel is the subject.
- Subscribers are observers.
- When the channel publishes a video, subscribers receive notifications.

The channel does not need to know the internal details of every subscriber. It only needs to notify its registered observers.

### 3.2 Mapping the pattern to our project

| Observer Pattern concept | Project implementation |
|---|---|
| Subject | `NotificationManager` |
| Observer | `User` |
| Subscribe | `NotificationManager.subscribe()` |
| Notify | `NotificationManager.notify()` |
| Observer update | `User.update()` |

The `NotificationManager` maintains a list of observers and sends notifications to them.

The `User` class represents an observer that receives and displays a notification.

### 3.3 Why use Observer?

Without the Observer Pattern, notification logic could become mixed with review-management logic.

For example, the review function would need to know how to identify recipients and how to print each notification.

The Observer Pattern separates these responsibilities.

Benefits include:

- Separation of responsibilities.
- Multiple observers can receive the same event.
- The notification manager does not need to know the internal implementation of each observer.
- The notification mechanism can be extended later.

## 4. Current Notification Implementation

The current implementation is intentionally simple.

It does not use a separate notification model, repository, service, event object, or persistent notifications table.

Instead, it uses two classes and one database-checking function.

### 4.1 User observer

```python
class User:
    def __init__(self, user_id):
        self.user_id = user_id

    def update(self, media_title, username):
        print(
            f"Notification for user {self.user_id}: "
            f"{username} reviewed your favourite media '{media_title}'."
        )
```

Explanation:

- `__init__()` receives and stores the ID of the user who should receive the notification.
- `update()` is the method called when the observer is notified.
- It receives the media title and the username of the reviewer.
- It prints the notification.

The observer is responsible for displaying the message.

### 4.2 NotificationManager

```python
class NotificationManager:
    def __init__(self):
        self.observers = []

    def subscribe(self, user):
        self.observers.append(user)

    def notify(self, media_title, username):
        for user in self.observers:
            user.update(media_title, username)
```

Explanation:

**`__init__()`**

Creates an empty list to store observers.

**`subscribe(user)`**

Adds a user observer to the list.

**`notify(media_title, username)`**

Loops through all registered observers and calls their `update()` method.

The manager does not directly print the message. It delegates that responsibility to each observer.

### 4.3 How the classes work together

Consider:

```python
manager = NotificationManager()

alice = User(1)
bob = User(2)

manager.subscribe(alice)
manager.subscribe(bob)

manager.notify("Interstellar", "Charlie")
```

Possible output:

```text
Notification for user 1: Charlie reviewed your favourite media 'Interstellar'.
Notification for user 2: Charlie reviewed your favourite media 'Interstellar'.
```

Both observers receive the same notification information.

In the actual project, the observer list is populated using the users returned by the database query.

## 5. Identifying Notification Recipients

The function `check_notifications(media_id)` retrieves the information needed to identify eligible recipients.

It is implemented in `notifications.py`.

The database query joins four tables:

- `favourites`
- `media`
- `reviews`
- `users`

The query:

```sql
SELECT favourites.user_id, media.title, users.username
FROM favourites
JOIN media ON favourites.media_id = media.media_id
JOIN reviews ON reviews.media_id = media.media_id
JOIN users ON reviews.user_id = users.user_id
WHERE favourites.media_id = ?
AND reviews.user_id != favourites.user_id
```

### 5.1 Understanding the joins

**Favourites and media**

```sql
JOIN media ON favourites.media_id = media.media_id
```

Connects a favourite record to the media item.

**Reviews and media**

```sql
JOIN reviews ON reviews.media_id = media.media_id
```

Finds reviews submitted for the same media item.

**Users and reviews**

```sql
JOIN users ON reviews.user_id = users.user_id
```

Retrieves the username of the person who submitted each review.

### 5.2 Understanding the conditions

```sql
WHERE favourites.media_id = ?
```

Restricts the query to the requested media ID.

The `?` is a parameter placeholder. The actual ID is supplied separately:

```python
(media_id,)
```

This is parameterized SQL and avoids constructing SQL by directly inserting user input into the query string.

The second condition:

```sql
AND reviews.user_id != favourites.user_id
```

Excludes a user from receiving a notification about their own review.

### 5.3 Example result

Suppose the query returns:

```python
[
    (1, "Interstellar", "bob"),
    (1, "Interstellar", "charlie"),
]
```

Each tuple contains:

1. The favourite owner's user ID.
2. The media title.
3. The reviewer's username.

The function uses these values to create and notify the appropriate observer.

## 6. Complete Notification Flow

The current `check_notifications()` function follows this process:

1. Open a SQLite connection.
2. Execute the notification query.
3. Fetch the matching rows.
4. Close the database connection.
5. Check whether any notification records were found.
6. For every returned row:
   - Create a `NotificationManager`.
   - Create a `User` observer for the favourite owner.
   - Subscribe the observer.
   - Notify the observer.

Simplified flow:

```text
User runs notification command
          |
          v
check_notifications(media_id)
          |
          v
Query favourites, media, reviews, users
          |
          v
Are there matching records?
       /       \
     No         Yes
     |           |
     v           v
Print no       For each result:
notifications  Create User observer
                 |
                 v
              Subscribe observer
                 |
                 v
              Notify observer
                 |
                 v
              Print message
```

### 6.1 Why close the database connection before notifying?

The database query is completed before notification messages are printed.

The function does not need an open database connection while the observers are being notified.

Closing the connection promptly releases the database resource and keeps database access separate from notification output.

## 7. Running Notifications Through the CLI

The CLI supports:

```powershell
uv run python .\media_review.py --notification 1
```

Here, `1` is the media ID.

The CLI calls:

```python
check_notifications(media_id)
```

If eligible users and reviews exist, the notification messages are printed.

Otherwise, the output is:

```text
No new notifications.
```

### Example notification output

```text
Notification for user 1: bob reviewed your favourite media 'Interstellar'.
Notification for user 1: csvtester reviewed your favourite media 'Interstellar'.
```

The exact output depends on the current database records.

## 8. Current Limitations

The notification system works, but it is important to understand what it does not implement.

### 8.1 Notifications are not stored

There is no `notifications` table in the current database.

Messages are printed directly to the console. Once the program finishes, the notification messages are not stored for later retrieval.

### 8.2 Read status is not tracked

The system does not track whether a user has read a notification.

There is no `is_read` field or read/unread functionality.

### 8.3 Repeated checks can print the same notifications

The current query retrieves matching favourite and review records each time it runs.

Therefore, running:

```powershell
uv run python .\media_review.py --notification 1
```

multiple times can print the same notification messages repeatedly.

The output says `No new notifications.` when there are no matching records, but the system does not maintain a persistent definition of which messages are new.

### 8.4 Notification processing is synchronous

The notification messages are printed during the command execution.

There is no background worker, message broker, or asynchronous notification queue.

### 8.5 No unsubscribe functionality

The current `NotificationManager` has a `subscribe()` method but does not implement `unsubscribe()`.

This is sufficient for the current short-lived notification flow.

## 9. Future Enhancements

The following features are possible extensions. They are not part of the current implementation.

### 9.1 Persistent notifications table

A future version could introduce a table like:

```sql
CREATE TABLE notifications (
    notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    media_id INTEGER NOT NULL,
    review_id INTEGER,
    message TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    FOREIGN KEY (media_id)
        REFERENCES media(media_id)
        ON DELETE CASCADE,

    FOREIGN KEY (review_id)
        REFERENCES reviews(review_id)
        ON DELETE SET NULL
);
```

This is a proposed design, not a table currently created by `database.py`.

It would allow the application to:

- Store notifications.
- Display notification history.
- Identify unread notifications.
- Mark notifications as read.
- Retrieve notifications after restarting the application.

### 9.2 Unsubscribe support

A future `unsubscribe()` method could remove an observer from the manager's list.

For example:

```python
def unsubscribe(self, user):
    if user in self.observers:
        self.observers.remove(user)
```

This would allow an observer to stop receiving updates.

### 9.3 Asynchronous notifications

A larger application could use a background worker or message queue to process notifications separately from the review submission.

This would be useful if notification delivery became slow or involved external services such as email or push notifications.

### 9.4 Preventing duplicate notifications

A persistent notification table could use a suitable uniqueness rule, such as a combination of recipient and review ID.

This would help prevent the same review from generating duplicate stored notifications for the same recipient.

The current implementation does not have this persistence or duplicate-prevention mechanism.

## 10. Testing Strategy

Notification behaviour is covered in the existing test suite:

```text
tests/test_reviews.py
```

The test suite uses a temporary SQLite database through the existing fixture.

Important behaviours to test include:

- A user who favourited media can be identified as a recipient.
- A review by another user can generate a notification.
- The reviewer is excluded from receiving a notification about their own review.
- Multiple eligible recipients can be notified.
- No matching records produce the no-notifications message.

Run the complete test suite:

```powershell
uv run pytest -v
```

The project currently has 27 tests passing. If notification code changes, rerun the suite to check that existing functionality remains intact.

## 11. Important Design Decisions

| Decision | Reason |
|---|---|
| Observer Pattern | Separates notification management from notification display. |
| `User` as observer | Each observer represents a notification recipient. |
| `NotificationManager` | Maintains observers and sends updates. |
| SQLite joins | Finds favourite owners and reviewers using existing project tables. |
| Exclude the reviewer | A user should not receive a notification about their own review. |
| Print notifications | Keeps the current implementation simple. |
| No persistent notification table | Avoids adding storage and read-status complexity to the current scope. |

## 12. Whiteboard and Interview Preparation

### Q1. What is the Observer Design Pattern?

It is a behavioural design pattern where a subject maintains a list of observers and notifies them when an event or change occurs.

### Q2. How is Observer Pattern used in this project?

`NotificationManager` maintains observers. Each `User` object acts as an observer. When the manager calls `notify()`, it calls the `update()` method of each subscribed user.

### Q3. Why not put notification printing directly inside the review function?

Doing so would mix review-management responsibilities with notification responsibilities. The Observer Pattern keeps these concerns separate.

### Q4. Why do we use a list of observers?

A single media review may need to notify multiple users who have favourited that media item.

A list allows the manager to maintain and notify multiple observers.

### Q5. Why exclude the reviewer?

A user should not be notified that they reviewed their own favourite media. The SQL condition:

```sql
reviews.user_id != favourites.user_id
```

excludes that case.

### Q6. Are notifications stored in the database?

No. The current implementation prints notifications directly. It does not have a persistent notifications table.

### Q7. Can the same notification appear more than once?

Yes. Because notifications are not stored or marked as read, running the notification command again can print the same matching messages.

### Q8. Is this asynchronous?

No. It is synchronous. The notification messages are printed as part of the command execution.

### Q9. What would you add to support notification history?

I would introduce a notifications table containing the recipient, relevant media/review reference, message, timestamp, and read status. Then I would implement functions to retrieve and update notification records.

### Q10. Why is the current implementation kept simple?

The current project needs to demonstrate the Observer Pattern and notify users about reviews of their favourite media. A persistent notification service or message broker would add complexity beyond that requirement.

## 13. Final Summary

The Media Review System implements a basic notification mechanism using the Observer Design Pattern.

- `User` represents an observer.
- `NotificationManager` maintains observers and sends updates.
- `check_notifications()` retrieves matching favourite and review records from SQLite.
- Users are notified when another user reviews media they have favourited.
- The reviewer is excluded from receiving their own notification.

The implementation is synchronous and console-based. Notifications are not persisted, read status is not tracked, and repeated checks can print the same messages.

These limitations are understood design trade-offs, not evidence that the current Observer Pattern implementation is incomplete.