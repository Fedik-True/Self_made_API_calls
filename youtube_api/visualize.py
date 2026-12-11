import argparse
from pathlib import Path

import pandas as pd # Nacitanie, filtrovanie, triedenie a analyzovanie dat z CSV
import plotly.express as px # Vytvaranie interaktivnych grafov

from youtube_data import DATA_DIR, YoutubeData # Nacitam YoutubeData model

OUTPUT = Path(__file__).parent / "chart.html"

# Co sa da v grafe prepinat: stlpec v tabulke -> popis na tlacitku a na osi Y
METRICS = {
    'views': "Views",
    'likes': "Likes",
    'likes_per_1000': "Likes per 1,000 views",
}


def load_videos(csv_path):
    """Load the saved CSV and prepare it for the chart."""
    df = pd.read_csv(csv_path) # Otvori CSV a nacita jeho obsah do objektu nazyvaneho DataFrame
    df['published_at'] = pd.to_datetime(df['published_at']) # Prevedie hodnotu datumu z textoveho formatu na datumovy typ
    df = df.sort_values('published_at') # Zoradi riadky v CSV chronologicky od najstarsieho videa po najnovsie,
                                        #  ak by som pridal 'ascending=False', otocim poradie
    df['likes_per_1000'] = (df['likes'] / df['views'] * 1000).round(1) # Aby sa dali porovnat velke a male videa
    return df.reset_index(drop=True)


def short_title(title, length=34):
    """Dlhe nazvy by sa na osi X prekryvali."""
    title = title.replace("(SK Titulky)", "").strip()
    return title if len(title) <= length else title[:length - 1].rstrip() + "…"


def video_link(video_id, title):
    """Plotly vie v popise osi zobrazit HTML odkaz, takze staci obycajny <a>."""
    safe_title = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<a href="https://www.youtube.com/watch?v={video_id}" target="_blank">{safe_title}</a>'


def build_chart(df, title):
    """Build the area chart with clickable titles and a switch between metrics."""
    fig = px.area( # fig=Figure, jadro grafu, konfigurujem tu graf
        df,        # px.area vytvori graf s vyplnou, 'filled area chart'
        x='video_id', # ID je vzdy ine, dve videa s rovnakym nazvom by sa inak spojili do jedneho bodu
        y='views',
        title=title,
        template='plotly_dark',
        width=1400,
        height=700,
        markers=True,
        line_shape='linear',
        hover_name='title',
        hover_data={'published_at': '|%d.%m.%Y', 'likes': ':,', 'video_id': False},
        labels={
            'video_id': "Video",
            'views': "Views",
            'likes': "Likes",
            'published_at': "Published",
        },
        category_orders={
            'video_id': df['video_id'].tolist(),
        },
    )
    fig.update_traces(
        line=dict(
            color="#22D3EE",
            width=3,
        ),
        fillcolor="rgba(34, 211, 238, 0.20)",
        marker=dict(
            size=8,
            color="#FFFFFF",
        ),
        cliponaxis=False, # Inak je z prveho a posledneho bodu vidno iba polovica
    )

    # Nazvy na osi X su odkazy na video
    fig.update_xaxes(
        title=None,
        tickmode='array',
        tickvals=df['video_id'].tolist(),
        ticktext=[video_link(row.video_id, short_title(row.title)) for row in df.itertuples()],
        tickangle=-35,
    )

    # Tlacitka nad grafom vymenia hodnoty na osi Y, graf sa nemusi vytvarat znova
    fig.update_layout(
        margin=dict(t=110, b=170),
        updatemenus=[dict(
            type='buttons',
            direction='right',
            x=1,
            xanchor='right',
            y=1.04,
            yanchor='bottom',
            active=0,
            bgcolor="#94A3B8", # Plotly ma aktivne tlacitko vzdy svetle, preto tmavy text na oboch
            bordercolor="#22D3EE",
            font=dict(color="#0F172A"),
            buttons=[
                dict(
                    label=label,
                    method='update',
                    args=[
                        {'y': [df[column].tolist()], 'hovertemplate': f"<b>%{{hovertext}}</b><br>{label}: %{{y:,}}<extra></extra>"},
                        {'yaxis.title.text': label},
                    ],
                )
                for column, label in METRICS.items()
            ],
        )],
    )
    return fig


def newest_csv():
    """Najnovsie stiahnuty subor, nech neminam API kvotu pri kazdom spusteni."""
    files = sorted(DATA_DIR.glob("*.csv"), key=lambda path: path.stat().st_mtime)
    if not files:
        raise SystemExit("No CSV in data/. Run: python visualize.py @channel")
    return files[-1]


def main():
    parser = argparse.ArgumentParser(description="Chart of a YouTube channel's videos.")
    parser.add_argument('channel', nargs='?', help="e.g. @PPPiter_Official; without it the newest saved CSV is used")
    parser.add_argument('--csv', type=Path, help="use this CSV file")
    parser.add_argument('--no-open', action='store_true', help="only save chart.html, do not open the browser")
    args = parser.parse_args()

    if args.channel:
        csv_path = YoutubeData(args.channel).download_csv()
    else:
        csv_path = args.csv or newest_csv()

    df = load_videos(csv_path)
    if df.empty:
        raise SystemExit("The channel has no videos in this period.")

    fig = build_chart(df, title=f"{csv_path.stem.split('(')[0]} videos, {df['published_at'].dt.year.max()}")
    fig.write_html(OUTPUT)
    print(f"{len(df)} videos, chart saved in \n\t{OUTPUT}")
    if not args.no_open:
        fig.show() # Zobrazi graf


if __name__ == "__main__":
    main()
