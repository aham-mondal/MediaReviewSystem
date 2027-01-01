# Review Management

## 1. Rules

| Rule | Enforced by |
|---|---|
| Rating is 1 to 5 | `CHECK` constraint |
| One review per user per media | `UNIQUE(user_id, media_id)` |
| User and media must exist | foreign keys |
| Comment may be empty | default `''` |

A user can review **many different** media, but each one only once. To change a
review, use `--update-review`.

## 2. Commands

```powershell
python media_review.py --review 1 5 "Excellent" --user-id 1
python media_review.py --review 1 5 "Excellent"              # asks for your ID
python media_review.py --update-review 1 4 "Still good" --user-id 1
python media_review.py --reviews 1
python media_review.py --top-rated
```

## 3. Adding a review

1. `INSERT` the review and keep its new ID (`cursor.lastrowid`).
2. Save alerts for users who favourited that media.
3. `commit()`: both are saved, or neither.
4. Delete `reviews:<media_id>` from Redis, because it is now out of date.

## 4. Updating a review

`UPDATE ... WHERE user_id = ? AND media_id = ?`. `cursor.rowcount` says how
many rows changed: 1 means updated, 0 means there was no review. The cache is
cleared only when something changed. Updates do **not** send alerts, because
the requirement is about new reviews.

## 5. Reading reviews

A `JOIN` fetches the username from `users`, because `reviews` only stores
`user_id`:

```sql
SELECT users.username, reviews.rating, reviews.review_text
FROM reviews
JOIN users ON reviews.user_id = users.user_id
WHERE reviews.media_id = ?
```

The result is cached in Redis. See [09 Redis](09_redis_caching.md).

## 6. Top-rated

```sql
SELECT media.title, ROUND(AVG(reviews.rating), 2), COUNT(*)
FROM media
JOIN reviews ON media.media_id = reviews.media_id
GROUP BY media.media_id
ORDER BY AVG(reviews.rating) DESC, COUNT(*) DESC
```

- `GROUP BY`: one result per media item.
- `AVG`: average rating. `ROUND(..., 2)`: two decimals.
- `COUNT(*)`: number of reviews, which also breaks ties.
- Media with no reviews are not listed.

## 7. Questions you may be asked

**Why not store the average in the `media` table?** It can be calculated from
the reviews, so storing it risks the two disagreeing.

**Why group by `media_id` and not title?** Two items can share a title.

**Same user, same media, twice at once?** One insert succeeds; the other gets
an integrity error from the `UNIQUE` rule.

**Weakness of top-rated?** One 5-star review ranks above many 4.9 reviews. A
minimum review count would fix it.

**Can reviews be deleted?** There is no command for it.
