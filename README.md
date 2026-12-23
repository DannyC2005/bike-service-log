# Bike Service Log

A small app that tells you which mountain bike parts need service, based on the hours you've ridden.

Built with Python, FastAPI and SQLite. The page is plain HTML and JavaScript. I built it with AI coding tools.

## Run it

You need Python 3.10 or newer.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python demo.py
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 for the list of parts, or http://127.0.0.1:8000/docs to try the API directly. The demo bike and rides are made up.

Run the tests with `pytest`.

## How it works

Add your parts on the page, then upload rides as a CSV file with the columns `ride_id`, `bike`, `date` and `minutes`. Each part has a number of hours it can go between services. A part shows as "soon" at 80% of those hours and "due" at 100%.

- Uploading the same file twice is safe. A ride that's already saved is skipped.
- If any row has a problem, nothing is saved and you get a list of what to fix.
- If a saved ride shows up again with different details, the upload stops instead of guessing which one is right.
- Rides on the day a part is installed count toward it. Rides on the day of a service don't count toward the next one, because the app only knows dates, not times.

The API can also list your rides (`/rides`) and add up the hours you rode each month (`/bikes/{id}/hours`).

## Limits

It's made for one person on one computer. There's no login, so don't put it on the internet as it is.
