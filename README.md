# PeakStay

PeakStay is a mountain hut recommender built for a Python course. The user says **where** they want to go (region and municipality) and PeakStay suggests the staffed, active huts that best match their preferences. A second page offers data insights on CAI bivouacs.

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

Cards with 3 huts each, showing locality, municipality, province, altitude and opening season, plus a "More info" section (official name, category, website, massif) and a button to replace a suggested hut with the next one. Coordinates are not used by the recommender.

### Bivouacs Insights

Statistics and charts on CAI bivouacs, for the whole of Italy or for a single region:

- key indicators (count, mean, median, maximum, standard deviation and interquartile range of altitude);
- altitude histogram, number of beds vs altitude (with a linear fit and Spearman's correlation, computed with `scipy`) and cumulative number of bivouacs by construction year;
- comparison of altitudes between regions (boxplot);
- a clickable list of bivouacs with their details.

## Project structure

```
PeakStay/
├── peakstay/          # Python package
│   ├── api.py         # download of the shelters from the CAI API
│   ├── cleaning.py    # data cleaning
│   ├── data.py        # loading of the dataset (local file or API)
│   └── recommender.py # scoring and recommendations
├── pages/             # Streamlit pages (recommender and insights)
├── notebooks/         # data exploration
├── data/              # downloaded dataset (not tracked by Git)
├── tests/             # tests
├── app.py             # Streamlit entry point
├── requirements.txt   # dependencies
└── pyproject.toml     # package configuration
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