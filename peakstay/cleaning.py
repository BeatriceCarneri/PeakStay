"""Data cleaning and normalization helpers for CAI shelter records."""

import json

import pandas as pd

# Opening-season values that need special handling (all lowercase, stripped)
SEASON_ALIASES = {
    "apertura annuale": "year-round",
    "annuale": "year-round",
    "estiva": "summer",
    "invernale": "winter",
    "fine settimana": "weekends",
    "periodo natalizio": "christmas period",
    "scialpinismo primaverile": "spring ski mountaineering",
}

IGNORED_SEASONS = {"aperto tutti i festivi escluso natale e pasqua"}


def parse_seasons(blocks):
    """
    Extract and normalize opening seasons from ``openingTime_contact`` blocks.

    Italian labels are mapped through ``SEASON_ALIASES`` and entries listed in
    ``IGNORED_SEASONS`` are discarded.

    Parameters
    ----------
    blocks : list of dict or None
        Structured items from the ``data`` list of the ``openingTime_contact``
        field.

    Returns
    -------
    set of str
        Normalized English season names (e.g. ``"summer"``, ``"year-round"``).
    """
    seasons = set()
    for block in blocks or []:
        raw_type = (block.get("attributes") or {}).get("type")
        try:
            values = json.loads(raw_type) if isinstance(raw_type, str) else (raw_type or [])
        except json.JSONDecodeError:
            values = [raw_type]
        for value in values:
            value = str(value).strip().lower()
            value = SEASON_ALIASES.get(value, value)
            if value and value not in IGNORED_SEASONS:
                seasons.add(value)
    return seasons


def flatten(shelter):
    """
    Flatten one raw shelter dictionary into a single-level record.

    Parameters
    ----------
    shelter : dict
        Raw shelter payload returned by the CAI API, containing ``id_cai``,
        ``title``, ``media`` and ``fields``.

    Returns
    -------
    dict
        Flat dictionary with ``id_cai``, ``title``, ``image_url``, ``seasons``
        and one key per field name.
    """
    media_list = shelter.get("media") or []
    image_url = media_list[0].get("original_url") if media_list else None

    row = {
        "id_cai": shelter["id_cai"],
        "title": shelter["title"],
        "image_url": image_url,
    }
    fields = shelter.get("fields") or []
    for f in fields:
        row[f["name"]] = f["value"]

    opening = next(
        (f.get("data") for f in fields if f.get("name") == "openingTime_contact"),
        None,
    )
    row["seasons"] = parse_seasons(opening)
    return row


def build_dataframe(shelters):
    """
    Convert the raw shelters list into a tabular DataFrame.

    Parameters
    ----------
    shelters : list of dict
        Raw shelter payloads as returned by ``fetch_all_shelters`` or
        ``load_raw``.

    Returns
    -------
    pandas.DataFrame
        One row per shelter, built by applying ``flatten`` to each record.
    """
    return pd.DataFrame([flatten(s) for s in shelters])


def clean_altitude(df):
    """
    Convert ``altitude_geo`` to numeric values, coercing invalid entries to NaN.

    Parameters
    ----------
    df : pandas.DataFrame
        Shelters table containing an ``altitude_geo`` column.

    Returns
    -------
    pandas.DataFrame
        The input DataFrame with ``altitude_geo`` cast to numeric dtype.
    """
    df["altitude_geo"] = pd.to_numeric(df["altitude_geo"], errors="coerce")
    return df


def clean_construction_year(df, col="buildYear_certification"):
    """
    Convert the construction year column to nullable integers and discard invalid years.

    Values outside the plausible range ``[1800, 2030]`` (such as negative years)
    are replaced with ``pd.NA``.

    Parameters
    ----------
    df : pandas.DataFrame
        Shelters table containing the construction year column.
    col : str, optional
        Name of the construction year column. Default is
        ``"constructionYear_general"``.

    Returns
    -------
    pandas.DataFrame
        The input DataFrame with cleaned ``Int64`` construction years.
    """
    if col in df.columns:
        years = pd.to_numeric(df[col], errors="coerce")
        df[col] = years.where((years >= 1800) & (years <= 2030)).astype("Int64")
    return df


def keep_staffed_open(df):
    """
    Keep only staffed shelters that are currently operative.

    Parameters
    ----------
    df : pandas.DataFrame
        Shelters table containing ``type`` and ``status`` columns.

    Returns
    -------
    pandas.DataFrame
        Filtered copy containing only rows where ``type`` is
        ``"Rifugio custodito"`` and ``status`` is ``"In attività"``, with a
        reset index.
    """
    df = df.copy()
    is_staffed = df["type"].str.strip() == "Rifugio custodito" 
    is_open = df["status"].str.strip() == "In attività"    
    return df[is_staffed & is_open].reset_index(drop=True)


def _match_key(s):
    """
    Build a normalized comparison key to group spelling variants of the same place.

    Ignores case, accents, hyphens, apostrophes and extra whitespace.

    Parameters
    ----------
    s : pandas.Series
        String series of geographical names.

    Returns
    -------
    pandas.Series
        Lowercase ASCII keys with punctuation and repeated spaces collapsed.
    """
    s = s.str.normalize("NFKD").str.replace(r"[\u0300-\u036f]", "", regex=True)
    s = s.str.replace(r"[-'’`]", " ", regex=True)
    return s.str.replace(r"\s+", " ", regex=True).str.strip().str.lower()


def normalize_text(df):
    """
    Strip whitespace and unify case, accent and punctuation variants of place names.

    Applies canonical spelling selection across ``region_geo``,
    ``municipality_geo``, ``massif_geo`` and ``locality_geo``.

    Parameters
    ----------
    df : pandas.DataFrame
        Shelters table containing geographical text columns.

    Returns
    -------
    pandas.DataFrame
        Copy of ``df`` with standardized place names and capitalized initials.
    """
    df = df.copy()
    cols = ["region_geo", "municipality_geo", "massif_geo", "locality_geo"]

    def pick_best(group):
        valid = group.dropna()
        if valid.empty:
            return pd.NA
        counts = valid.value_counts()
        best = sorted(
            counts.index,
            key=lambda x: (
                x.isupper() or x.islower(),          # avoid all-caps or all-lowercase
                -counts[x],                          # then the most frequent spelling
                -sum(not c.isascii() for c in x),    # then the one with accents
            ),
        )
        return best[0]

    for col in cols:
        if col in df.columns:
            s = df[col].str.strip()
            df[col] = s.groupby(_match_key(s), dropna=False).transform(pick_best)
            df[col] = df[col].str[0].str.upper() + df[col].str[1:]
    return df