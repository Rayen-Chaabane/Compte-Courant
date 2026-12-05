"""Pure helpers - there is NO tkinter in this file, so it is easy to test.

parse_*  turn what the user typed into a real value, or raise ValueError
         with a message that the window shows under the text box.
fmt_*    turn values back into text for the screen.
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation

DATE_FORMAT = "%Y-%m-%d"


def parse_label(text):
    """A label can be anything (even empty)."""
    return text.strip()


def parse_decimal(text):
    """'1 250,5' and '1250.5' both work. Returns a Decimal."""
    cleaned = text.strip().replace(" ", "").replace(",", ".")
    if not cleaned:
        raise ValueError("This field is required.")
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError("Enter a number, for example 1250.500") from None
    if not value.is_finite():                      # blocks "NaN" and "Infinity"
        raise ValueError("Enter a number, for example 1250.500")
    return value


def parse_rate(text):
    """A percentage: a Decimal that is not negative."""
    value = parse_decimal(text)
    if value < 0:
        raise ValueError("A rate cannot be negative.")
    return value


def parse_int(text):
    """A whole number of days, 0 or more."""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("This field is required.")
    try:
        value = int(cleaned)
    except ValueError:
        raise ValueError("Enter a whole number, for example 2") from None
    if value < 0:
        raise ValueError("Must be 0 or more.")
    return value


def parse_date(text):
    """YYYY-MM-DD -> datetime.date"""
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("This field is required.")
    try:
        return datetime.strptime(cleaned, DATE_FORMAT).date()
    except ValueError:
        raise ValueError("Use the format YYYY-MM-DD, e.g. 2025-03-31") from None


def fmt_money(value, places=3):
    """1234.5 -> '1 234.500'. None -> ''."""
    if value is None:
        return ""
    return f"{value:,.{places}f}".replace(",", " ")


def fmt_dinar(value):
    """Same as fmt_money but with the currency, or a dash when there is no value."""
    return "-" if value is None else f"{fmt_money(value)} DT"
