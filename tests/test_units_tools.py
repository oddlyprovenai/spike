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


async def test_text_stats_counts_words_and_checks_a_requested_length():
    from spike.tools.text_stats import TextStats

    text = "Érase una vez un cactus. Vivía solo, ¿sabes?\n\nUn día llegó la lluvia… y sonrió. It's done!"
    r = await TextStats().run({"text": text, "min_words": 10, "max_words": 15})
    assert r.data["words"] == 17 and r.data["sentences"] == 5 and r.data["paragraphs"] == 2
    assert "TOO LONG by 2 words" in r.content and r.data["within_limits"] == 0
    ok = await TextStats().run({"text": "uno dos tres", "max_words": 3})
    assert "length OK" in ok.content and ok.data["within_limits"] == 1
    assert (await TextStats().run({"text": ""})).data["words"] == 0


def test_user_and_project_rules_close_the_system_message():
    from spike.orchestrator.orchestrator import Orchestrator, OrchestratorOptions
    from spike.specialists.catalog import load_catalog

    opts = OrchestratorOptions(custom_instructions="Tutéame.", project_instructions="End with CACTUS.")
    prompt = Orchestrator.system_message(None, load_catalog().get("core"), opts, extra="# Skill\nbe brief").content
    assert prompt.index("# Skill") < prompt.index("Tutéame.") < prompt.index("End with CACTUS.")
    assert prompt.rstrip().endswith("End with CACTUS.")


async def test_read_file_reads_a_line_range_and_says_where_to_continue(tmp_path):
    from spike.tools.builtin import ReadFile, Workspace

    (tmp_path / "big.py").write_text("\n".join(f"line {i}" for i in range(1, 251)))
    tool = ReadFile(Workspace(tmp_path))
    r = await tool.run({"path": "big.py", "start_line": 99, "line_count": 3})
    assert r.content.splitlines() == [" 99| line 99", "100| line 100", "101| line 101",
                                      "[lines 99-101 of 250; continue with start_line=102]"]
    end = await tool.run({"path": "big.py", "start_line": 249})
    assert end.content.endswith("[lines 249-250 of 250; end of file]")
    assert not (await tool.run({"path": "big.py", "start_line": 300})).ok
    cut = await tool.run({"path": "big.py", "max_chars": 50})
    assert "read the rest with start_line=" in cut.content and "250 lines" in cut.content
    assert (await tool.run({"path": "big.py"})).content.endswith("line 250")
