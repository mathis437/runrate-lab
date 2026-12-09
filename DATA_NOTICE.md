# Data notice

The experiments use the **monthly series of the M4 forecasting competition**
(Makridakis, Spiliotis and Assimakopoulos, *The M4 Competition: 100,000 time series and 61 forecasting methods*, International Journal of Forecasting, 2020).

- Source: the public repository <https://github.com/Mcompetitions/M4-methods> (`Dataset/Train/Monthly-train.csv`, `Dataset/M4-info.csv`).
- **The raw series are not redistributed here.** `python -m runrate fetch` downloads the file from upstream and checks its SHA-256 against `data/UPSTREAM.json`.
- What is committed: the list of the 300 sampled series ids and their split (`data/sample_ids.csv`), the backtest outputs, and `docs/demo_data.json`, which contains the 150 held-out series **rescaled to an index (12 months before the target year = 100)** together with forecasts. Please check the upstream terms before reusing the series themselves.
- M4 dates are synthetic and are not used. "Month 1" always means the first month of a series' last complete 12-month blocks.
