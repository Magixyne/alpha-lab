import pytest

from alphalab.brain.translator import translate
from alphalab.dsl import AlphaParseError


def test_translates_only_input_names_and_operator_calls():
    expression = """
        baseline = ops.ts_std(revenue, 20)
        revenue = cashflow
        ops.rank(baseline + revenue + close)
    """
    assert translate(expression) == (
        "baseline = ts_std_dev(sales, 20);\n"
        "revenue = cashflow_op;\n"
        "rank(baseline + revenue + close)"
    )


def test_requires_explicit_identifier_for_unmapped_fields():
    with pytest.raises(AlphaParseError, match="gross_profit"):
        translate("rank(gross_profit)")
    assert translate("rank(gross_profit)", {"gross_profit": "account_gp"}) == "rank(account_gp)"


def test_rejects_an_alias_captured_by_local_assignment():
    with pytest.raises(AlphaParseError, match="already bound"):
        translate("sales = close; rank(revenue + sales)")
