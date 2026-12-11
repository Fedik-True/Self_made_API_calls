# Self-made API calls

Small Python projects that ask an API for data, save it and turn it into something you can look at.

![Likes per 1,000 views for each video of a channel](docs/likes-per-1000-views.png)

## YouTube channel in one chart

One command finds every video a channel uploaded this year, saves the numbers to a CSV and draws an interactive chart. Video titles are links, and buttons switch between views, likes and likes per 1,000 views.

That last one is why I finished it. The most watched video of this channel has the worst like rate, and the best rate belongs to one that is nowhere near the top in views.

```powershell
cd youtube_api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

python visualize.py              # chart from the saved CSV, no API key needed
python visualize.py @SomeChannel # fresh data, needs YOUTUBE_API_KEY in .env
python -m unittest               # 11 tests, no internet needed
```

**Python · YouTube Data API v3 · pandas · Plotly**

A few things it does that aren't obvious:

- the API returns 50 videos per page, so it walks the pages and then asks for statistics in batches of 50
- when a channel hides likes or turns off comments, the API leaves the field out. The CSV gets an empty cell, not a zero
- the key lives in `.env`, which never goes to Git

More detail (in Slovak) is in [youtube_api/README.md](youtube_api/README.md). The story behind it, with screenshots, is on [my portfolio](https://kukucafrederik.netlify.app/en/projects/youtube-api/).

## Who wrote what

The download and the first version of the chart are mine, by hand. Clickable titles, switching between metrics, the tests and this README I finished with Claude Code.
