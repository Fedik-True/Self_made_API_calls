# YouTube kanál v jednom grafe

Stiahne štatistiky všetkých videí kanála za tento rok cez YouTube Data API, uloží ich do CSV a nakreslí interaktívny graf.

- názvy videí na osi X sú odkazy, kliknutie otvorí video na YouTube
- tlačidlami nad grafom sa prepína medzi zhliadnutiami, likes a likes na 1 000 zhliadnutí
- graf sa kreslí z uloženého CSV, takže skúšanie grafov nemíňa API kvótu

## Spustenie

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

python visualize.py                       # graf z posledného stiahnutého CSV, API kľúč netreba
python visualize.py @PPPiter_Official     # stiahne čerstvé dáta a nakreslí ich
python -m unittest                        # testy, bez internetu aj bez kľúča
```

Na sťahovanie treba vlastný kľúč z [Google Cloud Console](https://console.cloud.google.com/) (YouTube Data API v3). Patrí do súboru `.env`, ktorý sa do gitu neukladá:

```
YOUTUBE_API_KEY=...
```

## Ako to funguje

1. `youtube_data.py` nájde podľa mena kanála zoznam všetkých nahratých videí.
2. Prejde ho po stránkach (API vracia najviac 50 videí naraz) a nechá iba videá od 1. januára.
3. Štatistiky si vypýta v dávkach po 50, takže aj veľký kanál stojí len pár volaní.
4. `visualize.py` z CSV urobí graf a uloží ho do `chart.html`.

Keď má video vypnuté komentáre alebo skryté likes, API to pole vôbec nepošle. V CSV preto ostane prázdne miesto, nie nula.

## Čo tu písal kto

Sťahovanie dát a prvú verziu grafu som napísal sám. Klikateľné názvy, prepínanie metrík, testy a tento README som dokončil s Claude Code.
