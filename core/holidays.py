

#converts strings into date datetime.strptime
#The Python tools (the json module, built in)
#You need to learn four functions:
#json.load(file): reads a JSON file into Python objects
#json.dump(obj, file): writes Python objects to a file
#json.loads(text) and json.dumps(obj): the same, but with a string instead of a file (the s means string)

import json
import os
from datetime import datetime, timedelta

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_HOLIDAYS_PATH = os.path.join(_BASE_DIR, "holidays.json")
if not os.path.exists(_HOLIDAYS_PATH):
    _HOLIDAYS_PATH = "holidays.json"

with open(_HOLIDAYS_PATH, encoding="utf-8") as f:
    data = json.load(f)


def holidays_starting_days():
    holidays_days = set()
    for holiday in data:
        start = datetime.strptime("2000-" + holiday["start"], "%Y-%m-%d").date()
        for k in range(holiday["days"]):
            d = start + timedelta(days=k)
            holidays_days.add((d.month, d.day))
    return holidays_days


def days_to(date_val):
    target = (date_val.month, date_val.day)
    for holiday in data:
        start = datetime.strptime("2000-" + holiday["start"], "%Y-%m-%d").date()
        if (start.month, start.day) == target:
            return holiday["days"]
    return 1
