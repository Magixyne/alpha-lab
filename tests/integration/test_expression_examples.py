from datetime import date, timedelta

import polars as pl
import pytest
from polars.testing import assert_frame_equal

from alphalab import dsl
from alphalab.api import AlphaLabClient


def test_momentum_and_mean_reversion_in_both_apis(tmp_path):
    features = tmp_path / "data" / "features"
    features.mkdir(parents=True)
    dates = [date(2025, 1, 2) + timedelta(days=i) for i in range(25)]
    close = pl.DataFrame({
        "Date": dates,
        "SEC1": [20.0 + i for i in range(25)],
        "SEC2": [20.0 + 2 * i for i in range(25)],
        "SEC3": [80.0 - i for i in range(25)],
        "SEC4": [20.0 + 3 * i for i in range(25)],
    })
    sector = pl.DataFrame({"Date": dates, **{sid: [group] * 25 for sid, group in zip(
        ("SEC1", "SEC2", "SEC3", "SEC4"), ("A", "A", "B", "B"), strict=True
    )}})
    close.write_ipc(features / "close.arrow")
    sector.write_ipc(features / "sector.arrow")
    client = AlphaLabClient(data_path=str(tmp_path))

    for sign, expected in (("", (-2.5, 2.5, -10.0, 10.0)), ("-", (2.5, -2.5, 10.0, -10.0))):
        expression = f"signal = {sign}ts_delta(close, 5); group_neutralize(signal, sector)"
        local = client.query(expression, start=dates[0], end=dates[-1])
        standalone = dsl.compute(expression, close=close, sector=sector)
        assert_frame_equal(local, standalone)
        assert local.row(-1)[1:] == pytest.approx(expected)
