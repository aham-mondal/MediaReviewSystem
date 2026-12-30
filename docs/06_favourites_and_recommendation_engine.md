# Favourites and Recommendation Engine

## 1. Introduction

The Media Review System allows users to mark media items as favourites and receive recommendations based on their review history.

These are two related but different features.

**Favourites** allow users to maintain a personal collection of media they like.

**Recommendations** suggest other media items based on the genres of media they have rated positively.

For example:

- Alice favourites Interstellar.
- Alice gives Interstellar a rating of 5.
- The recommendation system identifies Sci-Fi as a positively rated genre.
- It recommends other Sci-Fi media that Alice has not already reviewed.

The implementation is located in:

`src/mediareviewsystem/operations.py`

---

## 2. Favourites Management

### 2.1 What Is a Favourite?

A favourite is a media item that a user has explicitly marked as one of their preferred items.

For example:

| User | Media | Favourite |
|---|---|---|
| Alice | Interstellar | Yes |
| Alice | Breaking Bad | Yes |
| Bob | Blinding Lights | Yes |

A user can favourite multiple media items.

A media item can also be favourited by multiple users.

Therefore, favourites represent a many-to-many relationship between users and media.

### 2.2 Why Do We Need a Separate Favourites Table?

The relationship between users and media cannot be represented properly by storing a single favourite media ID in the users table.

A user may have several favourites.

Likewise, the same media item may be favourited by several users.

A separate junction table represents this relationship.

Conceptually:

```text
USERS                  MEDIA
+---------+            +---------+
| user_id |            | media_id|
| username|            | title   |
+---------+            +---------+
     |                      |
     |                      |
     +----------+-----------+
                |
                v
            FAVOURITES
         +--------------+
         | user_id      |
         | media_id     |
         +--------------+
```

### 2.3 Favourites Table

The table stores the relationship between a user and a media item.

Its important columns are:

| Column | Purpose |
|---|---|
| `user_id` | User who favourited the media |
| `media_id` | Media item that was favourited |

The schema uses a composite primary key:

```sql
PRIMARY KEY (user_id, media_id)
```

This ensures that the same user cannot favourite the same media item more than once.

It also contains foreign keys referencing the `users` and `media` tables.

Conceptually:

```sql
CREATE TABLE IF NOT EXISTS favourites (
    user_id INTEGER NOT NULL,
    media_id INTEGER NOT NULL,
    PRIMARY KEY (user_id, media_id),
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    FOREIGN KEY (media_id)
        REFERENCES media(media_id)
        ON DELETE CASCADE
);
```

The exact table definition in `database.py` is the source of truth.

### 2.4 Why Use a Composite Primary Key?

Consider the following records:

| user_id | media_id | Allowed? |
|---:|---:|---|
| 1 | 1 | Yes |
| 1 | 2 | Yes |
| 2 | 1 | Yes |
| 1 | 1 | No |

The combination of user ID and media ID uniquely identifies a favourite relationship.

The same user can favourite different media, and different users can favourite the same media.

Only duplicate combinations are rejected.

### 2.5 Why Use Foreign Keys?

A favourite should reference an existing user and media item.

Foreign keys prevent relationships with nonexistent records.

The `ON DELETE CASCADE` behaviour also means that dependent favourite records can be removed when the referenced user or media item is deleted.

SQLite foreign-key enforcement is enabled through `get_connection()`.

---

## 3. Adding a Favourite

### 3.1 Implementation

The project provides:

```python
add_favourite(user_id, media_id)
```

This function adds a favourite relationship between a user and a media item.

It uses:

```sql
INSERT OR IGNORE INTO favourites (
    user_id,
    media_id
)
VALUES (?, ?);
```

### 3.2 Understanding INSERT OR IGNORE

Normally, inserting an existing `(user_id, media_id)` combination would violate the primary key constraint.

SQLite would raise an integrity error.

`INSERT OR IGNORE` tells SQLite to ignore the insertion when a constraint conflict occurs.

For example:

```sql
INSERT OR IGNORE INTO favourites
VALUES (1, 1);
```

If Alice has already favourited media item 1, the duplicate insertion is ignored.

The existing record remains unchanged.

### 3.3 Why Use It?

It makes the favourite operation safe to repeat.

The CLI can request the same favourite relationship more than once without creating duplicate records.

However, `OR IGNORE` is not a substitute for validating all inputs. It does not mean that every invalid operation should silently be accepted.

### 3.4 CLI Usage

```powershell
uv run python .\media_review.py --favourite 1 --user-id 1
```

This requests that user 1 favourite media item 1.

---

## 4. Removing a Favourite

### 4.1 Implementation

The project provides:

```python
remove_favourite(user_id, media_id)
```

The operation removes the relationship between the supplied user and media item.

Conceptually, the SQL statement is:

```sql
DELETE FROM favourites
WHERE user_id = ?
AND media_id = ?;
```

Both IDs are important.

Deleting by media ID alone could remove the favourite relationships belonging to other users.

### 4.2 CLI Usage

```powershell
uv run python .\media_review.py --unfavourite 1 --user-id 1
```

This removes media item 1 from user 1's favourites.

### 4.3 What If the Favourite Does Not Exist?

The DELETE statement does not remove any records when there is no matching relationship.

This is a safe outcome.

The application can inspect the affected row count if it needs to distinguish between a successful deletion and no matching favourite.

---

## 5. Retrieving Favourites

### 5.1 Implementation

The project provides:

```python
get_favourites(user_id)
```

It retrieves the media items favourited by a particular user.

The query joins the `favourites` table with `media`:

```sql
SELECT
    media.media_id,
    media.title,
    media.media_type
FROM favourites
JOIN media
    ON favourites.media_id = media.media_id
WHERE favourites.user_id = ?;
```

### 5.2 Why Use a JOIN?

The favourites table stores IDs, not the complete media details.

For example:

| user_id | media_id |
|---:|---:|
| 1 | 1 |
| 1 | 3 |

To display the media title and type, the application needs information from the `media` table.

A JOIN connects the two tables through `media_id`.

### 5.3 CLI Usage

```powershell
uv run python .\media_review.py --favourites 1
```

This displays the media items favourited by user 1.

### 5.4 Example Output

An illustrative result might be:

```text
(1, 'Interstellar', 'movie')
(3, 'Blinding Lights', 'song')
```

The actual result depends on the records in the database.

### 5.5 What If the User Has No Favourites?

The query returns an empty result.

The CLI can display an appropriate message instead of treating an empty list as a database error.

---

## 6. Recommendation Engine

### 6.1 What Is a Recommendation Engine?

A recommendation engine suggests items that a user may be interested in.

Recommendation systems are used by platforms such as:

- Netflix.
- Spotify.
- YouTube.
- Amazon.

Different recommendation systems use different types of information.

Examples include:

- User ratings.
- Viewing or listening history.
- Search history.
- Favourite items.
- Similar users.
- Item categories and genres.

Our project implements a simple **content-based recommendation approach using genres and review ratings**.

It does not implement machine learning or collaborative filtering.

### 6.2 What Is Content-Based Filtering?

Content-based filtering recommends items based on the characteristics of items a user has previously liked.

In our project, the main characteristic is genre.

For example:

| Media | Genre | User rating |
|---|---|---:|
| Interstellar | Sci-Fi | 5 |
| Breaking Bad | Crime | 3 |
| Another Sci-Fi Film | Sci-Fi | Not reviewed |

The system identifies Sci-Fi as a positively rated genre and can recommend another Sci-Fi item.

### 6.3 Recommendation Rules

The current recommendation function follows these rules:

1. Find the genres of media items the user rated 4 or higher.
2. Find other media items belonging to those genres.
3. Exclude media items the user has already reviewed.
4. Return the remaining media records.

A rating of 4 or 5 is treated as positive feedback.

A rating below 4 does not contribute to the preferred-genre selection.

---

## 7. Recommendation Query

### 7.1 Current Implementation

The recommendation function is:

```python
get_recommendations(user_id)
```

Its SQL query follows this structure:

```sql
SELECT
    media_id,
    title,
    media_type,
    genre
FROM media
WHERE genre IN (
    SELECT media.genre
    FROM reviews
    JOIN media
        ON reviews.media_id = media.media_id
    WHERE reviews.user_id = ?
    AND reviews.rating >= 4
)
AND media_id NOT IN (
    SELECT media_id
    FROM reviews
    WHERE user_id = ?
);
```

### 7.2 Understanding the First Subquery

```sql
SELECT media.genre
FROM reviews
JOIN media
    ON reviews.media_id = media.media_id
WHERE reviews.user_id = ?
AND reviews.rating >= 4
```

This finds the genres of media items that the supplied user has rated 4 or higher.

For example, suppose Alice has these reviews:

| Media | Genre | Rating |
|---|---|---:|
| Interstellar | Sci-Fi | 5 |
| Breaking Bad | Crime | 3 |
| Blinding Lights | Pop | 4 |

The qualifying genres are:

```text
Sci-Fi
Pop
```

Crime is not included because the rating is below 4.

### 7.3 Understanding IN

The outer query uses:

```sql
WHERE genre IN (...)
```

`IN` checks whether a value matches any value returned by the subquery.

In this case, it selects media items whose genre matches one of the user's positively rated genres.

### 7.4 Understanding the Second Subquery

```sql
SELECT media_id
FROM reviews
WHERE user_id = ?
```

This finds all media IDs already reviewed by the user.

The outer query uses:

```sql
AND media_id NOT IN (...)
```

This excludes those media items from the recommendations.

### 7.5 Why Exclude Already Reviewed Media?

A recommendation should normally introduce an item the user has not already reviewed.

For example:

If Alice has already reviewed Interstellar, the recommendation engine should not recommend that same media record again.

The second subquery implements this rule.

---

## 8. Complete Recommendation Example

Assume the following media records exist:

| media_id | Title | Genre |
|---:|---|---|
| 1 | Interstellar | Sci-Fi |
| 2 | Breaking Bad | Crime |
| 3 | Blinding Lights | Pop |
| 4 | Another Sci-Fi Film | Sci-Fi |
| 5 | Another Crime Series | Crime |
| 6 | Another Pop Song | Pop |

Suppose Alice has reviewed:

| media_id | Title | Genre | Rating |
|---:|---|---|---:|
| 1 | Interstellar | Sci-Fi | 5 |
| 2 | Breaking Bad | Crime | 3 |
| 3 | Blinding Lights | Pop | 4 |

### Step 1: Identify Positively Rated Genres

Alice rated Interstellar 5 and Blinding Lights 4.

Therefore:

```text
Preferred genres:
- Sci-Fi
- Pop
```

### Step 2: Find Media in Those Genres

The system finds:

- Interstellar.
- Another Sci-Fi Film.
- Blinding Lights.
- Another Pop Song.

### Step 3: Exclude Already Reviewed Media

Alice has already reviewed:

- Interstellar.
- Breaking Bad.
- Blinding Lights.

Therefore, the remaining recommendations are:

| media_id | Title | Genre |
|---:|---|---|
| 4 | Another Sci-Fi Film | Sci-Fi |
| 6 | Another Pop Song | Pop |

### Step 4: Return Recommendations

The function returns the matching media records.

This is a simple recommendation algorithm based on genre preferences.

---

## 9. CLI Usage

### 9.1 Get Recommendations

```powershell
uv run python .\media_review.py --recommend 1
```

This requests recommendations for user ID 1.

### 9.2 Example from the Project Database

The existing database contains duplicate media titles.

Alice, user ID 1, has a positive review for media ID 1, Interstellar, whose genre is Sci-Fi.

Another record, media ID 4, is also titled Interstellar and has the Sci-Fi genre.

Because Alice has not reviewed media ID 4, the recommendation query can return it.

An observed result was:

```text
(4, 'Interstellar', 'movie', 'Sci-Fi')
```

This illustrates an important distinction:

The recommendation engine excludes media records by `media_id`, not by title.

Therefore, two records with the same title can be treated as separate media items.

---

## 10. Important Edge Cases

### 10.1 User Has No Reviews

If a user has no reviews rated 4 or higher, the first subquery returns no preferred genres.

The recommendation query therefore returns no recommendations.

### 10.2 User Has Only Low Ratings

Suppose a user has rated every item 1, 2 or 3.

None of those reviews qualify for preferred-genre selection.

The result is an empty recommendation list.

This is expected behaviour for the current algorithm.

### 10.3 User Has Already Reviewed Every Matching Item

The first subquery may identify preferred genres, but the second subquery excludes all matching items already reviewed by the user.

If nothing remains, the result is empty.

### 10.4 User Has No Favourites

Favourites do not affect the current recommendation query.

A user can receive recommendations even without favouriting anything.

Likewise, adding a favourite does not automatically change the genres used by the recommendation algorithm.

### 10.5 Duplicate Titles

The query identifies media records by their IDs.

If two media records share the same title but have different IDs, they can appear as separate records.

### 10.6 No Preferred Genre in the Catalog

If the user has a qualifying review but there are no other media items in the same genre, no recommendations are returned.

### 10.7 Repeated Genres

A user might positively review multiple media items from the same genre.

The `IN` condition still works correctly. A genre matching multiple entries does not create duplicate copies of a media record in the result merely because the subquery returns that genre more than once.

---

## 11. Understanding the Difference Between Favourites and Recommendations

These features should not be confused.

| Feature | Favourites | Recommendations |
|---|---|---|
| Purpose | Save preferred media | Suggest other media |
| User action | Explicitly favourite an item | Generated by the application |
| Current data source | `favourites` table | `reviews` and `media` tables |
| Main rule | One favourite per user/media pair | Genre of reviews rated 4 or higher |
| Excludes previously reviewed items | Not applicable | Yes |
| Uses rating | No | Yes |

The recommendation engine does not currently use the favourites table.

That is an intentional distinction in the current implementation.

---

## 12. Database Operations and Transactions

The favourite operations use SQLite connections obtained through `get_connection()`.

The normal operation flow is:

1. Open a connection.
2. Execute the SQL statement.
3. Commit successful changes.
4. Roll back when an operation fails, where handled.
5. Close the connection.

The `get_connection()` function returns a regular connection. It is not a context manager.

Retrieval operations do not need to commit because they do not modify database records.

Foreign-key enforcement is enabled for each connection.

---

## 13. Testing Strategy

The favourites and recommendation functions are tested in:

`tests/test_reviews.py`

The tests cover the relevant behaviour.

### 13.1 Adding a Favourite

Test that a valid user can favourite an existing media item.

### 13.2 Removing a Favourite

Test that a favourite relationship can be removed.

### 13.3 Recommendation Behaviour

The tests verify that recommendations are generated from positively rated genres and that already reviewed media are excluded.

### 13.4 Test Isolation

The tests use a temporary SQLite database.

This avoids modifying the actual project database during test execution.

### 13.5 Run Tests

```powershell
uv run pytest -v
```

The latest verified full project test run contained 27 passing tests.

---

## 14. Design Decisions and Trade-offs

### 14.1 Use a Separate Favourites Table

This supports a many-to-many relationship without duplicating media or user records.

### 14.2 Use a Composite Primary Key

The combination of user ID and media ID uniquely identifies a favourite relationship.

### 14.3 Use INSERT OR IGNORE

This makes repeated favourite requests safe against duplicate relationship insertion.

### 14.4 Use Genre-Based Recommendations

Genre matching provides a simple way to recommend similar media without requiring machine learning.

### 14.5 Use a Rating Threshold of 4

The current algorithm treats ratings of 4 and 5 as positive feedback.

This is a simple business rule that can be changed later.

### 14.6 Exclude Already Reviewed Media

The recommendation query avoids returning media records the user has already reviewed.

### 14.7 Keep the Implementation Simple

The current algorithm uses SQL subqueries and does not require a separate recommendation service or machine-learning framework.

---

## 15. Limitations of the Current Recommendation Engine

The current implementation is intentionally basic.

It has several limitations:

1. It considers genre, but not director, creator, artist or other media attributes.
2. It uses a fixed positive-rating threshold of 4.
3. It does not consider how recently the user reviewed an item.
4. It does not consider favourite history.
5. It does not consider similar users.
6. It does not rank recommendations by predicted user preference.
7. It does not provide fallback recommendations when no genres qualify.
8. It does not use machine learning.

These limitations are acceptable for demonstrating a basic content-based recommendation approach.

---

## 16. Possible Future Improvements

### 16.1 Include Favourites in Recommendations

The recommendation engine could also use the genres of favourited media.

For example:

If Alice favourites a Sci-Fi movie, the system could suggest other Sci-Fi media even if she has not submitted a review.

This would require changing the recommendation query to consider the `favourites` table.

### 16.2 Add a Fallback Strategy

If a user has no qualifying reviews, the system could suggest:

- Popular media.
- Top-rated media.
- Recently added media.
- Media from commonly selected genres.

The current implementation does not include this fallback.

### 16.3 Rank Recommendations

Instead of returning recommendations without a ranking, the system could rank them by:

- Average rating.
- Number of reviews.
- Similarity to the user's review history.

### 16.4 Improve Genre Matching

Genre is currently treated as a text value.

A more advanced database design could use a separate genres table and a many-to-many media/genre relationship.

This would support media items belonging to multiple genres.

### 16.5 Collaborative Filtering

Collaborative filtering recommends items based on the behaviour of similar users.

For example:

- Alice and Bob both rate several movies highly.
- Bob likes another movie Alice has not watched.
- The system may recommend that movie to Alice.

This approach requires more user interaction data and a more advanced algorithm.

### 16.6 Hybrid Recommendation System

A hybrid system combines content-based filtering and collaborative filtering.

It could consider both:

- The characteristics of media items.
- The preferences and behaviour of similar users.

This is beyond the scope of the current project.

---

## 17. Whiteboard and Interview Questions

### Q1. Why do we need a separate favourites table?

Because users can favourite multiple media items, and the same media can be favourited by multiple users. This is a many-to-many relationship.

### Q2. Why use a composite primary key?

It ensures that the same user cannot favourite the same media item more than once.

### Q3. What does INSERT OR IGNORE do?

It tells SQLite to ignore an insertion that conflicts with a constraint rather than raising an error for that conflict.

### Q4. How do you remove a favourite without affecting other users?

Use both `user_id` and `media_id` in the DELETE statement's WHERE clause.

### Q5. Why use JOIN when retrieving favourites?

The favourites table contains IDs. JOIN retrieves descriptive media information such as the title and media type.

### Q6. What type of recommendation system is implemented?

A basic content-based recommendation system using genre and review ratings.

### Q7. Why is it content-based?

Because recommendations are based on characteristics of media items the user has previously rated positively.

### Q8. What determines a preferred genre?

A genre qualifies when the user has reviewed media in that genre with a rating of at least 4.

### Q9. Why exclude previously reviewed media?

To avoid recommending items the user has already reviewed.

### Q10. Why use IN in the recommendation query?

IN checks whether a media item's genre matches one of the genres returned by the subquery.

### Q11. Why use NOT IN?

NOT IN excludes media IDs that already appear in the user's review history.

### Q12. Does the current recommendation engine use favourites?

No. It uses review ratings and genres. The favourites feature is separate.

### Q13. What happens if a user has only given ratings below 4?

No preferred genres qualify, so the current algorithm returns no recommendations.

### Q14. What happens if the user has already reviewed every matching item?

Those items are excluded, so the query returns an empty result.

### Q15. Why not use machine learning?

The current project needs a simple and understandable recommendation feature. Genre matching demonstrates the basic concept without introducing unnecessary complexity.

### Q16. What is collaborative filtering?

It recommends items based on patterns of behaviour among users with similar preferences.

### Q17. What is the difference between content-based and collaborative filtering?

Content-based filtering uses item characteristics. Collaborative filtering uses patterns in user behaviour and preferences.

### Q18. What is a hybrid recommendation system?

It combines multiple recommendation approaches, commonly content-based and collaborative filtering.

### Q19. Why does the recommendation query use media IDs rather than titles?

Titles may not be unique. Media IDs identify individual records reliably.

### Q20. What would you improve in the recommendation engine?

I would consider using favourite history, adding a fallback for users without qualifying reviews, and ranking recommendations by average rating or other relevant signals.

---

## 18. Whiteboard Exercise

Design a basic favourite and recommendation system.

### Requirements

1. Users can favourite media items.
2. Users can remove favourites.
3. Users can view their favourite media.
4. Recommendations should use positively rated genres.
5. Already reviewed media should not be recommended.

### Step 1: Identify Tables

- `users`
- `media`
- `reviews`
- `favourites`

### Step 2: Define Favourite Relationships

A user can favourite multiple media records.

A media record can be favourited by multiple users.

Use a composite primary key:

```sql
PRIMARY KEY (user_id, media_id)
```

### Step 3: Add a Favourite

```sql
INSERT OR IGNORE INTO favourites (
    user_id,
    media_id
)
VALUES (?, ?);
```

### Step 4: Remove a Favourite

```sql
DELETE FROM favourites
WHERE user_id = ?
AND media_id = ?;
```

### Step 5: Retrieve Favourites

```sql
SELECT
    media.media_id,
    media.title,
    media.media_type
FROM favourites
JOIN media
    ON favourites.media_id = media.media_id
WHERE favourites.user_id = ?;
```

### Step 6: Identify Preferred Genres

Find the genres of media that the user rated 4 or higher.

### Step 7: Exclude Already Reviewed Media

Use a subquery to find media IDs already reviewed by the user and exclude them from the recommendations.

### Step 8: Explain the Limitations

The algorithm is content-based and genre-driven. It does not learn from similar users, and it does not use favourite history.

---

## 19. Final Summary

The favourites and recommendation functionality provides two separate capabilities.

**Favourites:**

- Uses a separate `favourites` table.
- Represents a many-to-many relationship.
- Uses a composite primary key.
- Supports adding, removing and retrieving favourites.
- Uses `INSERT OR IGNORE` to avoid duplicate favourite relationships.

**Recommendations:**

- Uses a simple content-based approach.
- Identifies genres from reviews rated 4 or higher.
- Recommends other media in those genres.
- Excludes media the user has already reviewed.
- Does not currently use favourites or machine learning.

The central design distinction is:

**Favourites record explicit user choices, while recommendations are generated from the user's positive review history.**