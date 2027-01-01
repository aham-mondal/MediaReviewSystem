# Bulk Review from a CSV File

## 1. The file

CSV means "comma-separated values". The first line names the columns:

```csv
media_id,rating,comment
1,5,Excellent movie
2,4,"Good, but long"
```

Put quotes around a comment that contains a comma.

```powershell
python media_review.py --bulk-review reviews.csv --user-id 1
```

Every row is a review by that one user. Several users import in separate
terminals with their own IDs.

## 2. Flow

```text
read_review_file()        read the file and check the header
        ▼
remove_repeated_media()   keep the first row for each media ID
        ▼
ThreadPoolExecutor        up to 5 threads
        ▼
process_review_row()      convert values → add_review()
        ▼
print each result, then "Finished: X added, Y not added."
```

## 3. Threads in simple words

A **thread** is a worker inside one program. With 5 workers, 5 rows can be in
progress at once.

- `executor.submit(function, args)` gives a job to a worker and returns a
  **future**, a receipt for the result.
- `future.result()` waits for that job and returns its value.
- We read futures in file order, so the output is in file order.
- Leaving the `with` block waits for all threads to finish.

Each result shows the worker's name, for example `[worker_0]`, so you can show
in a demo that several threads were used. Which worker takes which row can
change from run to run.

**Honest point:** SQLite allows only **one write at a time**, so threads do not
make the writing much faster. Each thread has its own database connection, and
SQLite makes them take turns.

## 4. What can go wrong

| Problem | Result |
|---|---|
| File not found | message, nothing imported |
| Wrong header | message, nothing imported |
| Text instead of a number, or a missing value | that row is reported |
| Extra comma without quotes | that row is reported |
| Unknown media, duplicate review, rating 9 | that row is reported |
| Same media ID twice in the file | first row used, later ones skipped |

Each row is its own transaction, so good rows stay saved when others fail.

Small details: `utf-8-sig` handles files saved by Excel, and
`skipinitialspace=True` allows spaces after commas.

## 5. Questions you may be asked

**Why reuse `add_review()`?** Bulk reviews then follow the same rules, clear
the cache and send alerts, with no repeated code.

**Why skip repeated media?** Threads finish in any order, so otherwise either
row might be the one saved.

**Why at most 5 workers?** A small fixed limit. More would only queue for the
database.

**How to make it all-or-nothing?** Use one connection and one transaction for
the whole file, without threads writing separately.
