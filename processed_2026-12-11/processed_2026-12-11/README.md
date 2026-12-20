# YouBike Taipei – processed data

Processed inputs for predicting YouBike station availability in Taipei (+15, +30, +60 min), 2025-11-30 .. 2026-11-29.

**Start with [docs/processed.md](docs/processed.md).** It lists the five files, every column, how the files join,
and **what is known at time *t*** (a prediction at *t* may only use data obtainable before *t*; the files do not
enforce this). The other docs define the source columns:

- [docs/ubike.md](docs/ubike.md): YouBike availability and station info (TDX)
- [docs/weather.md](docs/weather.md): CODiS hourly observations and their special codes
- [docs/weather_forecast.md](docs/weather_forecast.md): ECMWF IFS forecast runs and which run is available at *t*
- [docs/mrt.md](docs/mrt.md): MRT stations and exits
- [docs/codis-readme.pdf](docs/codis-readme.pdf): official CODiS data description

Data, Parquet (zstd), read with pandas + pyarrow:

```python
import pandas as pd
st = pd.read_parquet("data/processed/bike_station.parquet")
wk = pd.read_parquet("data/processed/bike_availability/2026-10-18_2026-10-24.parquet")  # one week
```

A week of the every-minute bike data (from 2026-08-31) needs about 4 GB of memory to load: read a few weeks at a
time, or only the columns you need. See [VERSION.txt](VERSION.txt) for the build and row counts. Paths inside the
docs such as `scripts/...` refer to the project repository, which is not part of this zip.

Sources and licences: see the end of docs/processed.md (OpenStreetMap ODbL, Open-Meteo CC BY 4.0, TDX, CWA, data.taipei).
