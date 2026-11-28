"""
PeakStay - a recommender of staffed CAI mountain shelters.

The package is organised in modules, each one with a single responsibility:

- ``api``         : download the shelters from the Unico Rifugi CAI web API
- ``cleaning``    : clean the raw data (text, altitude) and build the DataFrame
- ``data``        : load the dataset (local file or API) and return it cleaned
- ``recommender`` : filter and score the shelters according to the user's criteria
"""

__version__ = "0.1.0"