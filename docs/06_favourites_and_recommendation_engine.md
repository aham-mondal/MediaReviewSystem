# Favourites and Recommendations

## 1. Favourites

A user marks media they want to follow. This decides **who gets alerts**.

```powershell
python media_review.py --favourite 1 --user-id 1
python media_review.py --favourites 1
python media_review.py --unfavourite 1 --user-id 1
```

Table: `favourites(favourite_id, user_id, media_id)` with
`UNIQUE(user_id, media_id)`.

`INSERT OR IGNORE` does nothing if the pair already exists. `rowcount` is then
0 and the app says it is already a favourite. It does **not** ignore foreign
key errors, so an unknown media ID is still rejected.

## 2. Recommendations

```powershell
python media_review.py --recommend 1
```

Idea: **"You liked this genre, so here is more of it."**

1. Find the genres of media you rated **4 or 5**.
2. Find media in those genres.
3. Remove media you already reviewed.
4. Order by title.

```sql
SELECT media_id, title, media_type, genre
FROM media
WHERE genre IN (
    SELECT media.genre
    FROM reviews
    JOIN media ON reviews.media_id = media.media_id
    WHERE reviews.user_id = ? AND reviews.rating >= 4
)
AND media_id NOT IN (
    SELECT media_id FROM reviews WHERE user_id = ?
)
ORDER BY title
```

The queries inside brackets are **subqueries**. `IN` means "is in this list".

## 3. Example

Bob rates Interstellar (Sci-Fi) 5. He is recommended Inception and Stranger
Things, which are also Sci-Fi. Interstellar is left out because he already
reviewed it. Genre matters, not media type, so a web show can be suggested
after a movie.

## 4. Questions you may be asked

**What kind of recommendation is this?** Content-based filtering: it uses a
property of the item (genre). It is not machine learning.

**What is collaborative filtering?** Recommending what similar users liked. It
is not used here.

**Why might I get nothing?** You have not rated anything 4 or higher, or you
have reviewed everything in those genres.

**Do favourites affect recommendations?** No, only ratings do.

**How would you improve it?** Order by average rating, and suggest top-rated
media to new users.
