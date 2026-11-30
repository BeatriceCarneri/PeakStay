"""Shared data loading for the PeakStay app."""

from pathlib import Path

import pandas as pd
import streamlit as st

from peakstay.api import fetch_all_shelters, load_raw, save_raw
from peakstay.cleaning import build_dataframe, clean_altitude, clean_construction_year, normalize_text

RAW_PATH = Path(__file__).parent.parent / "data" / "shelters.json"


@st.cache_data
def load_all_shelters():
    """
    Load all CAI shelters and return a cleaned DataFrame.

    If ``RAW_PATH`` exists on disk, the data is read from the local JSON file;
    otherwise, all pages are downloaded from the API and cached locally. The
    result is flattened, cleaned and cached by Streamlit.

    Returns
    -------
    pandas.DataFrame
        Table with one row per shelter, numeric ``altitude_geo`` and normalized
        geographical text columns.
    """
    if RAW_PATH.exists():
        shelters = load_raw(RAW_PATH)
    else:
        shelters = fetch_all_shelters()
        save_raw(shelters, RAW_PATH)

    df = build_dataframe(shelters)
    df = clean_altitude(df)
    df = clean_construction_year(df)
    df = normalize_text(df)
    return df
