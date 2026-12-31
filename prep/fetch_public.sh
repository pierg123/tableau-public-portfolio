#!/usr/bin/env bash
# Fetch the large public sources into data/raw (not committed) and rebuild the dashboard JSON files.
set -e
mkdir -p data/raw
curl -L -o data/raw/chr_analytic_2025.csv https://www.countyhealthrankings.org/sites/default/files/media/document/analytic_data2025_v3.csv
curl -L -o data/raw/chr_trends_2025.csv   https://www.countyhealthrankings.org/sites/default/files/media/document/chr_trends_csv_2025.csv
curl -L -o data/raw/steam_games.csv       https://huggingface.co/datasets/FronkonGames/steam-games-dataset/resolve/main/games.csv
git clone --depth 1 https://github.com/OpenBeta/climbing-data data/raw/climbing
python3 prep/prep_health.py data/raw/chr_analytic_2025.csv data/raw/chr_trends_2025.csv dashboards/public-data/health.json
python3 prep/prep_steam.py  data/raw/steam_games.csv dashboards/public-data/steam.json
python3 prep/prep_climb.py  data/raw/climbing dashboards/public-data/climb.json
python3 prep/prep_econ.py   data/public/gdp.csv data/public/population.csv data/public/country_codes.csv dashboards/public-data/econ.json
