# AlphaLab

[![Tests](https://github.com/dafu-zhu/alpha-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/dafu-zhu/alpha-lab/actions/workflows/tests.yml)
[![Coverage](https://codecov.io/gh/dafu-zhu/alpha-lab/branch/main/graph/badge.svg)](https://codecov.io/gh/dafu-zhu/alpha-lab)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)

A local-first alpha research platform that brings [WorldQuant BRAIN](https://platform.worldquantbrain.com/)-style development to your own machine — same expression syntax, same operators, no latency, no transfer costs, no platform limits.

The long-term goal is a **full local proxy of WorldQuant BRAIN** — data, operators, simulation, and backtesting — to support rapid alpha research and development.

Get started with `uv sync`:

```python
from alphalab.api.client import AlphaLabClient

client = AlphaLabClient(data_path="/path/to/your/data")

alpha = client.query("""
regime = ts_rank(ts_sum(volume, 5)/ts_sum(volume, 60), 60) > 0.5;
fundamental = group_rank(ts_delta(income/sharesout, 21), subindustry);
timing = group_rank(-ts_delta(vwap, 5), subindustry);
trade_when(regime, 2*fundamental + timing, -1)
""")
```

See the [API reference](docs/api/index.qmd) and the [expression guide](docs/guide.qmd) for supported workflows.

## Architecture

![AlphaLab API Architecture](assets/image/dsl-architecture.svg)

## Features

- **68 operators** across time-series, cross-sectional, group, arithmetic, logical, and transformational categories. See the [operator reference](docs/operators.qmd).
- **68 data fields** including price and volume, fundamentals, derived ratios, and GICS classifications, stored as wide tables (date × security ID). See the [field reference](docs/fields.qmd).
- **Zero latency** — data lives on disk, not across a wire. Expression evaluation runs in-process on Arrow columnar memory.
- **Zero cost** — no API metering, no compute credits, no data transfer fees. All sources are free ([Alpaca](https://alpaca.markets/), [SEC EDGAR](https://www.sec.gov/edgar)).
- **No platform limits** — unlimited simulations, no queue, no daily submission caps. Iterate as fast as your machine allows.
- **Survivorship-bias-free** — 20,000+ securities tracked back to 1986, including delisted stocks, symbol changes, and mergers.

Data is sourced from [Alpaca](https://alpaca.markets/) (daily OHLCV, 2017+), [SEC EDGAR](https://www.sec.gov/edgar) (fundamentals, 2009+), and a bundled security master derived from CRSP, SEC, Nasdaq, and yfinance (1986+). The [storage reference](docs/reference/storage.qmd) describes the local Parquet and Arrow layout.

## Quick Start

### Prerequisites

- Python 3.12+, [uv](https://docs.astral.sh/uv/)
- Free [Alpaca](https://app.alpaca.markets/signup) account (prices + calendar)
- Email address (for [SEC EDGAR](https://www.sec.gov/os/webmaster-faq#code-support) User-Agent)

### Install

```bash
git clone https://github.com/dafu-zhu/alpha-lab.git
cd alpha-lab
uv sync
cp .env.example .env   # then fill in credentials
```

Please find more about the environment variables in [`.env.example`](.env.example).

### Build & Download

```bash
uv run alab --master                         # Build security master + calendar
uv run alab --all --start 2017 --end 2025    # Download everything (~45 min first run)
```

For individual downloads and feature builds, see the [CLI reference](docs/cli.qmd).

### Research

```python
from alphalab import dsl
from alphalab.api import AlphaLabClient

client = AlphaLabClient(data_path="/path/to/your/data")

# Look up any symbol (resolves across ticker changes)
client.lookup("AAPL")

# Load pre-built feature tables
client.get("close", symbols=["AAPL", "MSFT"], start="2024-01-01")

# Alpha expressions — same syntax as WorldQuant BRAIN
client.query("rank(-ts_delta(close, 5))")

# Standalone DSL for custom data
result = dsl.compute("rank(x - y)", x=my_close_df, y=my_vwap_df)
```

To translate a local expression before pasting it into BRAIN, run `uv run alab --translate 'rank(revenue / assets)'`.

## Documentation

- [API Reference](docs/api/index.qmd)
- [Operators](docs/operators.qmd)
- [Operator Optimization Methodology](docs/reference/operator-optimization.qmd)
- [Data Fields](docs/fields.qmd)
- [Expression Guide](docs/guide.qmd)
- [CLI Reference](docs/cli.qmd)
- [Storage Layout](docs/reference/storage.qmd)
- [Backtest Criteria](docs/reference/backtest.qmd)
- [Testing](tests/README.md) — Test structure, markers, and fixtures

## Roadmap

This project is under active development toward a full local WorldQuant BRAIN experience.

- [x] **Data engine** — 68 fields from Alpaca, SEC EDGAR and the security master
- [x] **Alpha engine** — 68 operators with expression parsing and field auto-loading
- [ ] **Backtest engine** — Simulator in [PR #53](https://github.com/dafu-zhu/alpha-lab/pull/53) pending [market-data acceptance](https://github.com/dafu-zhu/alpha-lab/issues/54)
- [x] **WQ field translation** — Translate mapped fields and supply account-specific identifiers when needed
- [ ] **More operators** — Expand operator coverage toward full WQ BRAIN parity
- [ ] **More data fields** — Short interest, analyst estimates, ETF holdings, options-derived

## Development

```bash
uv run pytest                    # All tests
uv run pytest -m unit            # Unit tests only (~14s)
uv run pytest --cov=src/alphalab  # With coverage
```

<details>
<summary>Rebuilding the security master from WRDS</summary>

The bundled `security_master.parquet` is pre-built from CRSP via WRDS. To rebuild from scratch (requires [WRDS](https://wrds-www.wharton.upenn.edu/) account):

```bash
export WRDS_USERNAME=your_username
export WRDS_PASSWORD=your_password
uv add wrds
uv run python scripts/build_security_master.py
uv remove wrds
```

</details>

## Acknowledgments

[SEC EDGAR](https://www.sec.gov/edgar) · [Alpaca](https://alpaca.markets/) · [Nasdaq](https://www.nasdaqtrader.com/) · [WRDS/CRSP](https://wrds-www.wharton.upenn.edu/) · [WorldQuant BRAIN](https://platform.worldquantbrain.com/) (inspiration)
