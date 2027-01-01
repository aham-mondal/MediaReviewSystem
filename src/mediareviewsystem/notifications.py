"""Notifications, built with the Observer Pattern.

When a new review is added:
  1. A ReviewSubject is created for that review.
  2. Every user who favourited the media subscribes as an observer.
  3. The subject notifies them, and each observer saves an alert.

The saved alert is shown the next time the CLI is used.
"""

from mediareviewsystem.database import get_connection


# Observer: a user who wants to hear about new reviews.
class UserObserver:
    def __init__(self, user_id):
        self.user_id = user_id

    def update(self, connection, review_id):
        # Save the alert so it can be shown later.
        connection.execute(
            "INSERT INTO notifications (user_id, review_id) VALUES (?, ?)",
            (self.user_id, review_id)
        )


# Subject: keeps a list of observers and tells them about a review.
class ReviewSubject:
    def __init__(self):
        self.observers = []

    def subscribe(self, observer):
        self.observers.append(observer)

    def notify(self, connection, review_id):
        for observer in self.observers:
            observer.update(connection, review_id)


def notify_new_review(connection, review_id, media_id, reviewer_id):
    """Alert everyone who favourited the media, except the reviewer.

    The caller passes its own connection, so the review and the alerts
    are saved together in one transaction.
    """
    rows = connection.execute(
        "SELECT user_id FROM favourites WHERE media_id = ? AND user_id != ?",
        (media_id, reviewer_id)
    ).fetchall()

    subject = ReviewSubject()

    for (user_id,) in rows:
        subject.subscribe(UserObserver(user_id))

    subject.notify(connection, review_id)


def show_unread(condition, value):
    """Print unread alerts matching the condition, then mark them as read.

    The condition is text written in this file, never typed by a user.
    The value is passed separately as a query parameter.
    """
    connection = get_connection()

    try:
        alerts = connection.execute(
            f"""
            SELECT
                notifications.notification_id,
                notifications.user_id,
                users.username,
                media.title
            FROM notifications
            JOIN reviews ON notifications.review_id = reviews.review_id
            JOIN users ON reviews.user_id = users.user_id
            JOIN media ON reviews.media_id = media.media_id
            WHERE notifications.is_read = 0 AND {condition}
            ORDER BY notifications.notification_id
            """,
            (value,)
        ).fetchall()

        for notification_id, user_id, reviewer, title in alerts:
            print(
                f"Notification for user {user_id}: "
                f"{reviewer} reviewed your favourite media '{title}'."
            )
            connection.execute(
                "UPDATE notifications SET is_read = 1 "
                "WHERE notification_id = ?",
                (notification_id,)
            )

        connection.commit()
        return len(alerts)

    finally:
        connection.close()


# Used by --notification <media_id>.
def check_notifications(media_id):
    if show_unread("reviews.media_id = ?", media_id) == 0:
        print("No new notifications.")


# Used whenever the CLI knows which user is running it.
def show_user_notifications(user_id):
    show_unread("notifications.user_id = ?", user_id)
