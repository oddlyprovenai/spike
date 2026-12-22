"""date_calc and unit_convert: exact answers where a 4B model guesses."""
import datetime as dt

import pytest

from spike.tools.builtin import default_registry
from spike.tools.units import DateCalc, UnitConvert, add_months, business_days


async def run(tool, **args):
    return await tool.run(args)


def test_both_tools_are_in_the_default_registry(tmp_path):
    reg = default_registry(tmp_path)
    assert reg.get("date_calc") and reg.get("unit_convert")


async def test_days_and_business_days_between_dates():
    r = await run(DateCalc(), operation="between", start="2026-12-18", end="2027-01-04")
    assert r.ok and r.data == {"days": 17, "business_days": 11}
    back = await run(DateCalc(), operation="between", start="2027-01-04", end="2026-12-18")
    assert back.data == {"days": -17, "business_days": -11}


async def test_adding_months_clips_to_the_month_end_and_counts_leap_years():
    assert (await run(DateCalc(), operation="add", start="2027-01-31", months=1)).data["date"] == "2027-02-28"
    assert (await run(DateCalc(), operation="add", start="2028-01-31", months=1)).data["date"] == "2028-02-29"
    assert (await run(DateCalc(), operation="add", start="2026-12-22", days=-30, years=1)).data["date"] == "2027-11-22"
    assert add_months(dt.date(2026, 3, 31), -1) == dt.date(2026, 2, 28)


async def test_weekday_and_bad_input():
    assert (await run(DateCalc(), operation="weekday", start="2026-12-25")).data["weekday"] == "Friday"
    bad = await run(DateCalc(), operation="between", start="25/12/2026", end="2027-01-01")
    assert not bad.ok and "YYYY-MM-DD" in bad.content
    assert not (await run(DateCalc(), operation="add", start="9999-12-01", months=2)).ok


def test_business_days_match_a_day_by_day_count():
    start = dt.date(2026, 1, 1)
    for n in range(0, 40):
        end = start + dt.timedelta(days=n)
        slow = sum(1 for i in range(1, n + 1) if (start + dt.timedelta(days=i)).weekday() < 5)
        assert business_days(start, end) == slow


@pytest.mark.parametrize("value, src, dst, want", [
    (1, "mi", "km", "1.609344"), (100, "km/h", "mph", "62.1371192237"), (5, "lb", "kg", "2.26796185"),
    (1, "gal", "l", "3.785411784"), (1, "GiB", "MB", "1073.741824"), (2, "pulgadas", "cm", "5.08"),
    (100, "°F", "C", "37.7777777778"), (-40, "c", "f", "-40"), (0, "k", "c", "-273.15"), (1, "kwh", "kcal",
                                                                                          "860.4206500956")])
async def test_unit_conversions_are_exact(value, src, dst, want):
    r = await run(UnitConvert(), value=value, from_unit=src, to_unit=dst)
    assert r.ok and r.content.split(" = ")[1].split()[0] == want


async def test_mismatched_or_unknown_units_are_refused():
    assert "cannot convert" in (await run(UnitConvert(), value=1, from_unit="kg", to_unit="m")).content
    assert "unknown unit" in (await run(UnitConvert(), value=1, from_unit="parsec", to_unit="m")).content
    assert "temperature" in (await run(UnitConvert(), value=1, from_unit="c", to_unit="m")).content


def test_specialists_with_the_tools_are_told_to_use_them():
    from spike.orchestrator.orchestrator import Orchestrator, OrchestratorOptions
    from spike.specialists.catalog import load_catalog

    cat = load_catalog()
    finance = cat.get("finance")
    prompt = Orchestrator.system_message(None, finance, OrchestratorOptions()).content  # self is unused here
    assert "dates and day counts with date_calc" in prompt and "unit conversions with unit_convert" in prompt
    off = Orchestrator.system_message(None, finance, OrchestratorOptions(tools_enabled=False)).content
    assert "date_calc" not in off
