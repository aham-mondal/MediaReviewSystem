# Notifications and the Observer Pattern

## 1. What it does

When a **new review** is added for a media item, every user who **favourited**
it gets an alert (except the reviewer). The alert is shown the next time the
CLI is used. There is no server or Pub-Sub.

## 2. Observer Pattern

One **subject** keeps a list of **observers** and tells them all when something
happens. Think of a YouTube channel and its subscribers.

| Pattern word | Our code |
|---|---|
| Subject | `ReviewSubject` |
| Observer | `UserObserver` |
| Subscribe | `subscribe()` |
| Notify | `notify()` |
| Observer reacts | `update()` saves an alert |

## 3. Draw this

```text
Bob adds a review for Interstellar
        │
        ▼
notify_new_review()  ── who favourited it? → Alice, Carol
        │
        ▼
   ReviewSubject
    ├── subscribe(UserObserver(Alice))
    └── subscribe(UserObserver(Carol))
        │ notify()
        ▼
 each observer.update() → one row in "notifications" (is_read = 0)

Later: Alice runs any command with her ID
        → her unread alerts are printed → is_read = 1
```

## 4. Why save alerts in a table?

Every CLI command is a separate program run that ends immediately. Alice is not
"connected" when Bob writes his review, so the alert must be stored until she
next uses the app. Objects in memory would be lost.

The review and alerts use the **same connection and one commit**. If the review
is rejected, no alert is left behind.

## 5. When alerts appear

| You run | What is shown |
|---|---|
| A command with your user ID (`--review`, `--bulk-review`, `--update-review`, `--favourite`, `--unfavourite`, `--favourites`, `--recommend`) | your unread alerts |
| `--notification <media_id>` | all unread alerts for that media |

Once shown, an alert is marked as read and is not shown again.

Commands such as `--list` show nothing, because the app does not know who you
are.

## 6. Questions you may be asked

**Why Observer?** The review code calls one function. How each user is alerted
stays inside the observer. An email observer with its own `update()` could be
added without changing the subject.

**Is it real-time?** The alert is created at the moment of the review. It is
*displayed* the next time the user runs a command.

**Reviews written before I favourited?** No alert; they are not new.

**Do updates send alerts?** No, only new reviews.

**Limitations?** Without login, `--notification` shows and marks read every
user's alerts for that media. Two terminals reading at the same instant could
both print an alert. Removing a favourite does not remove alerts already saved.
