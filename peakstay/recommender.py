"""Scoring and ranking of shelters."""

import numpy as np
import pandas as pd


def geo_score(df, municipality):
    """
    Compute a binary proximity score for each shelter based on municipality.

    Parameters
    ----------
    df : pandas.DataFrame
        Shelters table containing a ``municipality_geo`` column.
    municipality : str
        Target municipality name.

    Returns
    -------
    pandas.Series
        Series indexed like ``df`` with ``1.0`` where ``municipality_geo``
        matches ``municipality`` and ``0.0`` elsewhere.
    """
    # start from 0 for every shelter
    score = pd.Series(0.0, index=df.index)
    score[df["municipality_geo"] == municipality] = 1.0
    return score


def altitude_score(df, target_altitude_min=None, target_altitude_max=None):
    """
    Compute a normalized score between 0 and 1 for shelter altitude.

    Within ``[target_altitude_min, target_altitude_max]``, higher altitudes
    receive scores closer to ``1.0``. Missing values and altitudes outside the
    target range receive ``0.0``.

    Parameters
    ----------
    df : pandas.DataFrame
        Shelters table containing an ``altitude_geo`` column.
    target_altitude_min : float, optional
        Minimum preferred altitude in meters. Defaults to the minimum altitude
        in ``df``.
    target_altitude_max : float, optional
        Maximum preferred altitude in meters. Defaults to the maximum altitude
        in ``df``.

    Returns
    -------
    pandas.Series
        Series indexed like ``df`` with altitude scores in ``[0.0, 1.0]``.
    """
    alt = df["altitude_geo"].to_numpy(dtype=float)

    if target_altitude_min is None:
        target_altitude_min = np.nanmin(alt)

    if target_altitude_max is None:
        target_altitude_max = np.nanmax(alt)

    span = target_altitude_max - target_altitude_min

    if span == 0:
        score = np.where(alt == target_altitude_max, 1.0, 0.0)
        return pd.Series(score, index=df.index)
    
    # "relative error" between 0 and 1:
    score = 1.0 - (target_altitude_max - alt) / span
    score = np.nan_to_num(score, nan=0.0)
    score = np.where((score >= 0.0) & (score <= 1.0), score, 0.0)
    return pd.Series(score, index=df.index)


def recommend(df, region, municipality=None, target_altitude_min=None, target_altitude_max=None,
              seasons=None, w_geo=0.4, w_alt=0.6):
    """
    Filter and rank shelters in a region according to user preferences.

    Shelters are filtered by region, optional altitude bounds and opening
    seasons (always including ``"year-round"`` shelters when a season filter is
    set), then scored using a weighted combination of geographical and altitude
    scores.

    Parameters
    ----------
    df : pandas.DataFrame
        Staffed shelters table with ``region_geo``, ``municipality_geo``,
        ``altitude_geo`` and ``seasons`` columns.
    region : str
        Selected Italian region.
    municipality : str, optional
        Preferred municipality within ``region``.
    target_altitude_min : float, optional
        Minimum altitude in meters.
    target_altitude_max : float, optional
        Maximum altitude in meters.
    seasons : iterable of str, optional
        Preferred opening seasons. Shelters open ``"year-round"`` are always
        matched alongside the requested seasons.
    w_geo : float, optional
        Weight assigned to ``geo_score`` when ``municipality`` is provided.
        Default is 0.4.
    w_alt : float, optional
        Weight assigned to ``altitude_score`` when altitude bounds are
        provided. Default is 0.6.

    Returns
    -------
    pandas.DataFrame
        Filtered shelters sorted by descending ``score`` and ``altitude_geo``.
        Empty if no shelter matches the filters.
    """
    # Only shelters in the selected region are taken into consideration
    sub = df[df["region_geo"] == region].copy()

    if target_altitude_min is not None:
        sub = sub[sub["altitude_geo"] >= target_altitude_min]

    if target_altitude_max is not None:
        sub = sub[sub["altitude_geo"] <= target_altitude_max]

    if seasons:
        selected = set(seasons) | {"year-round"}
        sub = sub[
            sub["seasons"].apply(
                lambda s: bool(selected & set(s)) if isinstance(s, (set, list)) else False
            )
        ]

    if sub.empty:
        return sub

    total_score = pd.Series(0.0, index=sub.index)
    total_weight = 0.0

    if municipality is not None:
        total_score += w_geo * geo_score(sub, municipality)
        total_weight += w_geo

    if (target_altitude_min is not None) or (target_altitude_max is not None):
        total_score += w_alt * altitude_score(sub, target_altitude_min, target_altitude_max)
        total_weight += w_alt

    if total_weight > 0:
        sub["score"] = total_score / total_weight
    else:
        sub["score"] = 0.0

    return sub.sort_values(by=["score", "altitude_geo"], ascending=[False, False])