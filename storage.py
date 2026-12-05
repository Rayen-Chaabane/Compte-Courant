"""storage.py - everything that reads or writes files. No tkinter in here either.

  settings.json   remembers the theme, window size and last parameters
  *.json          a "session": parameters + operations, so you can come back later
  *.csv           the table, ready to open in Excel
"""
"""Reading and writing files: settings.json, session files (.json), CSV export."""
import csv
import json
import os

from utils import parse_date, parse_decimal

SETTINGS_FILE = "settings.json"
PARAM_KEYS = ("nbj", "close", "rate", "cpfd", "dm")


def load_settings():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as file:
            data = json.load(file)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=2)
    except OSError:
        pass


def save_session(path, parameters, operations):
    payload = {
        "parameters": {k: parameters.get(k, "") for k in PARAM_KEYS},
        "operations": [
            {"label": op["label"], "amount": str(op["amount"]), "date_ope": str(op["date_ope"])}
            for op in operations
        ],
    }
    with open(path, "w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2, ensure_ascii=False)


def load_session(path):
    with open(path, encoding="utf-8") as file:
        try:
            data = json.load(file)
        except ValueError as error:
            raise ValueError(f"This file is not valid JSON: {error}") from None

    if not isinstance(data, dict) or not isinstance(data.get("operations"), list):
        raise ValueError("This does not look like a Compte Courant session file.")

    raw_params = data.get("parameters", {})
    if not isinstance(raw_params, dict):
        raw_params = {}
    parameters = {k: str(raw_params.get(k, "")) for k in PARAM_KEYS}

    operations = []
    for index, item in enumerate(data["operations"], start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Operation #{index} is damaged.")
        try:
            operations.append({
                "label": str(item.get("label", "")),
                "amount": parse_decimal(str(item["amount"])),
                "date_ope": parse_date(str(item["date_ope"])),
            })
        except (KeyError, ValueError) as error:
            raise ValueError(f"Operation #{index} is invalid: {error}") from None
    return parameters, operations


def export_csv(path, operations, calculated, result=None):
    """Write the table to a semicolon-separated CSV (Excel-friendly)."""
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow(["Label", "Date operation", "Date valeur", "Amount", "Solde", "Nj", "Id", "CD"])
        for op in operations:
            if calculated:
                writer.writerow([
                    op["label"], op["date_ope"], op.get("date_val", ""),
                    op["amount"], op.get("solde", ""), op.get("nj", ""),
                    op.get("Id", ""), op.get("CD", ""),
                ])
            else:
                writer.writerow([op["label"], op["date_ope"], "", op["amount"], "", "", "", ""])
        if calculated and result is not None:
            writer.writerow([])
            writer.writerow(["Total debit interest", result.interest])
            writer.writerow(["Total movement commission", result.commission])
            writer.writerow(["CPFD", result.cpfd])
            writer.writerow(["Total agios (Id + CD + CPFD)", result.total_agios])
            writer.writerow(["Real overdraft cost (%)", result.real_cost])