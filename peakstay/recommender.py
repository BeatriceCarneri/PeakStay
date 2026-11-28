"""Scoring and ranking of shelters."""

import numpy as np
import pandas as pd


def geo_score(df, municipality):
    """Score from 0 to 1 for how close each shelter is to the search area."""
    # start from 0 for every shelter
    score = pd.Series(0.0, index=df.index)
    score[df["municipality_geo"] == municipality] = 1.0
    return score


def altitude_score(df, target_altitude_min=None, target_altitude_max=None):
    """Score from 0 to 1 for how close each altitude is to the target."""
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
              seasons=None, w_geo=0.2, w_alt=0.3, top_n=70):
    """Return the top_n recommended shelters in the selected region."""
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

    return sub.sort_values(by=["score", "altitude_geo"], ascending=[False, False]).head(top_n)
