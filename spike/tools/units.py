"""Exact date arithmetic and unit conversion: a 4B model miscounts days across months and mixes up unit factors, so
both are tools that answer from rules, never from the model's guess."""
from __future__ import annotations

import calendar
import datetime as dt
from decimal import Decimal, InvalidOperation
from typing import Any

from spike.tools.base import Tool, ToolResult

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _date(value: Any, field: str) -> dt.date:
    text = str(value or "").strip()
    if text.lower() in ("today", "hoy", ""):
        return dt.date.today()
    try:
        return dt.date.fromisoformat(text[:10])
    except ValueError as exc:
        raise ValueError(f"{field}: use YYYY-MM-DD (got {text!r})") from exc


def add_months(day: dt.date, months: int) -> dt.date:
    """Same day of the month, clipped to the month's end (Jan 31 + 1 month = Feb 28 or 29)."""
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    if not 1 <= year <= 9999:
        raise ValueError("result is outside the years 1 to 9999")
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


def business_days(start: dt.date, end: dt.date) -> int:
    """Monday to Friday from start (excluded) to end (included); negative when end is before start."""
    sign = 1 if end >= start else -1
    a, b = (start, end) if sign == 1 else (end, start)
    total = (b - a).days
    weeks, rest = divmod(total, 7)
    count = weeks * 5
    for i in range(1, rest + 1):
        if (a + dt.timedelta(days=weeks * 7 + i)).weekday() < 5:
            count += 1
    return sign * count


class DateCalc(Tool):
    name = "date_calc"
    description = ("Exact calendar arithmetic. operation 'between': days, weeks and business days (Mon-Fri) from start "
                   "to end. operation 'add': start plus days, weeks, months and years (negative subtracts; month ends "
                   "are clipped). operation 'weekday': the day of the week of start. Dates are YYYY-MM-DD or 'today'.")
    parameters = {"type": "object", "properties": {
        "operation": {"type": "string", "enum": ["between", "add", "weekday"]},
        "start": {"type": "string"}, "end": {"type": "string"},
        "days": {"type": "integer"}, "weeks": {"type": "integer"}, "months": {"type": "integer"},
        "years": {"type": "integer"}}, "required": ["operation", "start"]}
    risk = "safe"
    default_policy = "allow"

    async def run(self, args: dict[str, Any]) -> ToolResult:
        try:
            op = str(args.get("operation", "")).strip().lower()
            start = _date(args.get("start"), "start")
            if op == "weekday":
                return ToolResult(ok=True, content=f"{start.isoformat()} is a {WEEKDAYS[start.weekday()]}",
                                  data={"weekday": WEEKDAYS[start.weekday()]})
            if op == "between":
                end = _date(args.get("end"), "end")
                days = (end - start).days
                work = business_days(start, end)
                return ToolResult(ok=True, data={"days": days, "business_days": work},
                                  content=(f"from {start} to {end}: {days} days ({abs(days) // 7} weeks and "
                                           f"{abs(days) % 7} days), {work} business days (Mon-Fri, start excluded, "
                                           "end included; public holidays not counted)"))
            if op == "add":
                months = int(args.get("months") or 0) + 12 * int(args.get("years") or 0)
                day = add_months(start, months)
                day += dt.timedelta(days=int(args.get("days") or 0) + 7 * int(args.get("weeks") or 0))
                return ToolResult(ok=True, content=f"{day.isoformat()} ({WEEKDAYS[day.weekday()]})",
                                  data={"date": day.isoformat()})
            return ToolResult(ok=False, content="error: operation must be between, add or weekday")
        except (ValueError, OverflowError) as exc:
            return ToolResult(ok=False, content=f"error: {exc}")


# factor to the base unit of each kind (exact decimals where the definition is exact)
_UNITS: dict[str, tuple[str, str]] = {}
_KINDS: dict[str, dict[str, str]] = {
    "length": {"m": "1", "km": "1000", "cm": "0.01", "mm": "0.001", "um": "0.000001", "nm": "0.000000001",
               "in": "0.0254", "ft": "0.3048", "yd": "0.9144", "mi": "1609.344", "nmi": "1852"},
    "mass": {"kg": "1", "g": "0.001", "mg": "0.000001", "t": "1000", "lb": "0.45359237", "oz": "0.028349523125",
             "st": "6.35029318"},
    "volume": {"l": "1", "ml": "0.001", "cl": "0.01", "dl": "0.1", "m3": "1000", "cm3": "0.001",
               "gal": "3.785411784", "qt": "0.946352946", "pt": "0.473176473", "cup": "0.2365882365",
               "floz": "0.0295735295625", "tbsp": "0.01478676478125", "tsp": "0.00492892159375",
               "ukgal": "4.54609", "ukpt": "0.56826125"},
    "area": {"m2": "1", "km2": "1000000", "cm2": "0.0001", "ha": "10000", "a": "100", "ft2": "0.09290304",
             "in2": "0.00064516", "acre": "4046.8564224", "mi2": "2589988.110336"},
    "speed": {"m/s": "1", "km/h": "0.2777777777777777777777777778", "mph": "0.44704", "kn": "0.5144444444444444444444444444",
              "ft/s": "0.3048"},
    "time": {"s": "1", "ms": "0.001", "min": "60", "h": "3600", "d": "86400", "wk": "604800"},
    "data": {"b": "1", "kb": "1000", "mb": "1000000", "gb": "1000000000", "tb": "1000000000000",
             "kib": "1024", "mib": "1048576", "gib": "1073741824", "tib": "1099511627776"},
    "energy": {"j": "1", "kj": "1000", "cal": "4.184", "kcal": "4184", "wh": "3600", "kwh": "3600000"},
    "pressure": {"pa": "1", "kpa": "1000", "bar": "100000", "atm": "101325", "psi": "6894.757293168361",
                 "mmhg": "133.322387415"},
}
_ALIASES = {"meter": "m", "meters": "m", "metre": "m", "metres": "m", "metro": "m", "metros": "m",
            "kilometer": "km", "kilometers": "km", "kilometro": "km", "kilometros": "km", "kilómetros": "km",
            "inch": "in", "inches": "in", "pulgada": "in", "pulgadas": "in", "foot": "ft", "feet": "ft", "pie": "ft",
            "pies": "ft", "yard": "yd", "yards": "yd", "mile": "mi", "miles": "mi", "milla": "mi", "millas": "mi",
            "kilogram": "kg", "kilograms": "kg", "kilo": "kg", "kilos": "kg", "gram": "g", "grams": "g",
            "gramo": "g", "gramos": "g", "pound": "lb", "pounds": "lb", "lbs": "lb", "libra": "lb", "libras": "lb",
            "ounce": "oz", "ounces": "oz", "onza": "oz", "onzas": "oz", "liter": "l", "liters": "l", "litre": "l",
            "litres": "l", "litro": "l", "litros": "l", "gallon": "gal", "gallons": "gal", "galón": "gal",
            "galones": "gal", "fl oz": "floz", "fl_oz": "floz", "km/hr": "km/h", "kph": "km/h", "kmh": "km/h",
            "knot": "kn", "knots": "kn", "nudos": "kn", "hour": "h", "hours": "h", "hora": "h", "horas": "h",
            "minute": "min", "minutes": "min", "minuto": "min", "minutos": "min", "second": "s", "seconds": "s",
            "segundo": "s", "segundos": "s", "day": "d", "days": "d", "día": "d", "días": "d", "dia": "d",
            "dias": "d", "week": "wk", "weeks": "wk", "semana": "wk", "semanas": "wk", "m²": "m2", "km²": "km2",
            "hectare": "ha", "hectares": "ha", "hectárea": "ha", "hectáreas": "ha", "acres": "acre", "byte": "b",
            "bytes": "b", "m³": "m3", "°c": "c", "ºc": "c", "celsius": "c", "°f": "f", "ºf": "f", "fahrenheit": "f",
            "kelvin": "k"}
for _kind, _table in _KINDS.items():
    for _unit, _factor in _table.items():
        _UNITS[_unit] = (_kind, _factor)
_TEMPS = {"c", "f", "k"}


def _unit(name: Any) -> str:
    key = str(name or "").strip().lower()
    return _ALIASES.get(key, key)


def _to_kelvin(value: Decimal, unit: str) -> Decimal:
    if unit == "c":
        return value + Decimal("273.15")
    if unit == "f":
        return (value - 32) * 5 / 9 + Decimal("273.15")
    return value


def _from_kelvin(value: Decimal, unit: str) -> Decimal:
    if unit == "c":
        return value - Decimal("273.15")
    if unit == "f":
        return (value - Decimal("273.15")) * 9 / 5 + 32
    return value


def convert(value: Decimal, src: str, dst: str) -> Decimal:
    if src in _TEMPS or dst in _TEMPS:
        if not (src in _TEMPS and dst in _TEMPS):
            raise ValueError("a temperature converts only to another temperature (C, F, K)")
        return _from_kelvin(_to_kelvin(value, src), dst)
    if src not in _UNITS or dst not in _UNITS:
        unknown = src if src not in _UNITS else dst
        raise ValueError(f"unknown unit {unknown!r}")
    (kind_a, fa), (kind_b, fb) = _UNITS[src], _UNITS[dst]
    if kind_a != kind_b:
        raise ValueError(f"cannot convert {kind_a} ({src}) to {kind_b} ({dst})")
    return value * Decimal(fa) / Decimal(fb)


def _shown(value: Decimal) -> str:
    rounded = round(value, 10).normalize()
    text = format(rounded, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


class UnitConvert(Tool):
    name = "unit_convert"
    description = ("Convert a quantity exactly between units of the same kind: length (m, km, cm, mm, in, ft, yd, mi, "
                   "nmi), mass (kg, g, mg, t, lb, oz, st), volume (l, ml, m3, gal, qt, pt, cup, floz, tbsp, tsp, "
                   "ukgal), area (m2, km2, ha, ft2, acre), speed (m/s, km/h, mph, kn), time (s, min, h, d, wk), data "
                   "(b, kb, mb, gb, kib, mib, gib), energy (j, kj, cal, kcal, wh, kwh), pressure (pa, kpa, bar, atm, "
                   "psi, mmhg) and temperature (c, f, k). US units unless the name says uk.")
    parameters = {"type": "object", "properties": {
        "value": {"type": "number"}, "from_unit": {"type": "string"}, "to_unit": {"type": "string"}},
        "required": ["value", "from_unit", "to_unit"]}
    risk = "safe"
    default_policy = "allow"

    async def run(self, args: dict[str, Any]) -> ToolResult:
        src, dst = _unit(args.get("from_unit")), _unit(args.get("to_unit"))
        try:
            value = Decimal(str(args.get("value")))
            if not value.is_finite():
                raise ValueError("value must be a finite number")
            out = convert(value, src, dst)
        except (InvalidOperation, ValueError) as exc:
            return ToolResult(ok=False, content=f"error: {exc}")
        shown = _shown(out)
        return ToolResult(ok=True, content=f"{_shown(value)} {src} = {shown} {dst}", data={"value": float(out)})
