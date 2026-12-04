from datetime import date, timedelta

import polars as pl

from alphalab.data.features.coverage import audit_coverage


def test_coverage_ranks_on_twenty_sessions_without_future_data(tmp_path):
    features = tmp_path / "data" / "features"
    features.mkdir(parents=True)
    symbols = [f"SID{i:03}" for i in range(801)]
    dates = [date(2025, 1, 1) + timedelta(days=i) for i in range(21)]
    # Last name has the lowest dollar volume despite trading the most shares.
    prices = {s: [10.0] * 21 for s in symbols}
    prices[symbols[-1]] = [0.01] * 20 + [100.0]
    prices["MISSING_BAR"] = [500.0] * 21
    pl.DataFrame({"Date": dates, **prices}).write_ipc(features / "close.arrow")
    volume = {s: [100.0] * 21 for s in symbols}
    volume[symbols[-1]] = [1000.0] * 21
    volume["MISSING_BAR"] = [None] + [1000.0] * 20
    pl.DataFrame({"Date": dates, **volume}).write_ipc(features / "volume.arrow")
    equity = {s: [1.0] for s in symbols[:-1]}
    equity[symbols[0]] = [float("nan")]
    pl.DataFrame({"Date": [dates[19]], **equity}).write_ipc(features / "equity.arrow")

    day, size, counts = audit_coverage(tmp_path, dates[19])

    assert (day, size) == (dates[19], 800)
    assert counts["close"] == 800
    assert counts["equity"] == 799
    assert counts["sector"] is None
