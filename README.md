# Coffee Club

A tiny coffee voting web app. Each vote is saved in SQLite, and the page shows the server's current totals with the leading coffee highlighted.

## Requirements

- Python 3.9 or newer
- No third-party packages

## Run

1. Open a terminal in this folder.
2. Start the server:

   ```powershell
   python app.py
   ```

3. Visit [http://127.0.0.1:8000](http://127.0.0.1:8000).
4. Stop the server with `Ctrl+C`.

The app creates `coffee.sqlite3` in this folder on first launch. Votes stay in that file when the server stops and starts again. Set `COFFEE_DB_PATH` if you want to store the database somewhere else.

## API

- `GET /items` — list coffees ordered by vote count (highest first).
- `POST /items/<id>/vote` — add one vote and return the updated item and sorted list. Returns `404` for an unknown coffee.

## Tests

Run the built-in tests with:

```powershell
python -m unittest -v
```

## Screenshot

![Coffee Club voting page](screenshot.svg)

AUTHOR : DEEAPK.M


