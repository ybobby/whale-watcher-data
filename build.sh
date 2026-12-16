set -e
mkdir -p public
python3 scripts/agg.py data/whale-alerts.log /tmp/whale-data.json data/prices.csv > /dev/null
python3 scripts/site.py /tmp/whale-data.json public/index.html data/prices.csv
