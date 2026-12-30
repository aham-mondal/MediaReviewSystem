from mediareviewsystem.database import get_connection

# Observer: receives notifications
class User:
    def __init__(self, user_id):
        self.user_id = user_id

    def update(self, media_title, username):
        print(
            f"Notification for user {self.user_id}: "
            f"{username} reviewed your favourite media '{media_title}'."
        )


# Subject: manages observers
class NotificationManager:
    def __init__(self):
        self.observers = []

    def subscribe(self, user):
        self.observers.append(user)

    def notify(self, media_title, username):
        for user in self.observers:
            user.update(media_title, username)


# Check notifications for a particular media item
def check_notifications(media_id):
    connection = get_connection()

    try:
        notifications = connection.execute(
            """
            SELECT
                favourites.user_id,
                media.title,
                users.username
            FROM favourites
            JOIN media
                ON favourites.media_id = media.media_id
            JOIN reviews
                ON reviews.media_id = media.media_id
            JOIN users
                ON reviews.user_id = users.user_id
            WHERE favourites.media_id = ?
            AND reviews.user_id != favourites.user_id
            """,
            (media_id,)
        ).fetchall()

    finally:
        connection.close()

    if not notifications:
        print("No new notifications.")
        return

    for user_id, media_title, username in notifications:
        manager = NotificationManager()
        manager.subscribe(User(user_id))
        manager.notify(media_title, username)
