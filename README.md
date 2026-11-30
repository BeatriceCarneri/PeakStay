# PeakStay

PeakStay is a mountain hut recommender built for a Python course. The user says **where** they want to go (region and municipality) and PeakStay suggests the staffed, active huts in Italy that best match their preferences. A second page offers data insights on Italian CAI bivouacs.

## Data

The dataset comes from the **Unico Rifugi CAI** API:

- Documentation: https://rifugi.cai.it/api/documentation
- JSON schema: https://rifugi.cai.it/docs/api-docs.json

On the first run the app downloads the whole dataset from the API and saves it to `data/shelters.json` (this takes a while); later runs read the local file. To refresh the data, delete `data/shelters.json`. The file is not tracked by Git.

The dataset includes huts, bivouacs and unstaffed shelters:

- the **recommender** shows only **staffed huts that are currently active**;
- the **insights** page analyses the **active bivouacs located in Italy**.

Text fields are cleaned when the data is loaded (for example, capitalisation variants in geographic names are unified).

## The app

The web interface is built with Streamlit and has two pages.

### Shelters Recommender

**User input**

- Region (required)
- Municipality (optional)
- Altitude range (optional, min-max slider with 50 m steps)
- Opening season (optional: year-round, summer, winter, ...)

**Output**

Cards with 3 huts each, showing locality, municipality, province, altitude and opening season, plus a "More info" section (official name, category, website, massif) and a button to replace a suggested hut with the next one. 

### Bivouacs Insights

Statistics and charts on CAI bivouacs, for Italy or for a single region:

- key indicators (count total and mean, median, maximum and standard deviation of altitude);
- altitude histogram, number of beds vs altitude (with a linear fit and Spearman's correlation, computed with `scipy`) and cumulative number of bivouacs by construction year;
- a clickable list of bivouacs with their details.

## How the recommender works

The recommender (`peakstay/recommender.py`) works in two steps.

**1. Filters.** A shelter that does not match is discarded.

- Region: only shelters of the selected region are considered.
- Altitude range (optional): only shelters within the selected minimum and maximum altitude.
- Opening season (optional): only shelters open in at least one of the selected seasons. Year-round shelters always pass, since they are open in every season.

**2. Scoring.** The remaining shelters are ranked with a weighted average of the active criteria.

| Criterion | Active when | Weight |
|-----------|-------------|--------|
| Municipality (`geo_score`) | a municipality is selected | 0.4 |
| Altitude (`altitude_score`) | an altitude range is selected | 0.6 |

Only the active criteria count: the final score is the sum of the weighted scores divided by the sum of the active weights. With both criteria active, altitude counts for 60% and municipality for 40%.

Shelters are sorted by score and, in case of ties, by altitude (highest first). The function returns all matching shelters and the app shows them 3 at a time. If no optional criterion is selected, all shelters have the same score and the list is ordered by altitude.

## How the insights page works

The insights page (`pages/insights.py`) filters and analyses the cleaned dataset in three steps:

1. **Scope filtering:** Only shelters of type `"Bivacco"` with status `"in attività"` located in Italy are included (foreign regions such as `"Savoia Francia"` and `"Svizzera"` are excluded).
2. **Statistical computation:** Descriptive metrics are computed with `numpy` on non-missing altitudes. Spearman's rank correlation between altitude and bed capacity (`posti_totali_service`) is computed with `scipy.stats.spearmanr` whenever at least 3 valid observations with non-constant values are present.
3. **Visualisation:** Charts are rendered with `matplotlib` and automatically adapt to regional sample sizes (hiding regression lines or displaying fallback messages when data is insufficient).

## Project structure

```
PeakStay/
├── app.py                          # Streamlit entry point
├── peakstay/                       # Python package
│   ├── __init__.py
│   ├── api.py                      # download of the shelters from the CAI API
│   ├── cleaning.py                 # data cleaning
│   ├── data.py                     # loading of the dataset (local file or API)
│   └── recommender.py              # filters, scoring and recommendations
├── pages/                          # Streamlit pages (recommender and insights)
│   ├── shelters.py                 # Shelters recommender
│   └── insights.py                 # Bivouacs Insights
├── notebooks/         
│   └── peakstay_walkthrough.ipynb  # data exploration
├── data/                           # downloaded dataset (not tracked by Git)
├── pyproject.toml                  # package configuration
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting started

```bash
# 1. clone the repository
git clone https://github.com/BeatriceCarneri/PeakStay.git
cd PeakStay

# 2. create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate

# 3. install the dependencies and the package
pip install -r requirements.txt
pip install -e .

# 4. run the app
streamlit run app.py
```

The first start is slower because the dataset is downloaded.

## Author

Beatrice Carneri, project for the Python course.
