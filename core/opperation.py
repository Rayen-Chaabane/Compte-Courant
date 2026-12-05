from datetime import datetime, timedelta
from decimal import Decimal
from core.holidays import holidays_starting_days, days_to

operations = []


def add_op(label, amount, date_ope):
    op = {
        "label": label,
        "amount": amount,
        "date_ope": date_ope
    }
    operations.append(op)


def set_date_val(nbj):
    holidays = holidays_starting_days()
    for op in operations:
        dval = op["date_ope"]
        dval += timedelta(days=nbj) if op["amount"] > 0 else timedelta(days=-nbj)
        while (dval.month, dval.day) in holidays or dval.weekday() in (5, 6):
            if dval.weekday() in (5, 6):
                dval += timedelta(days=1) if op["amount"] > 0 else timedelta(days=-1)
            else:
                shift = days_to(dval)
                dval += timedelta(days=shift) if op["amount"] > 0 else timedelta(days=-shift)
        op["date_val"] = dval


def sort_op():
    operations.sort(key=lambda op: op["date_val"])


def calcul_solde():
    solde = Decimal(0)
    for op in operations:
        solde += op["amount"]
        op["solde"] = solde


def calcul_nb_jour(closedate):
    for i in range(len(operations) - 1):
        operations[i]["nj"] = (operations[i + 1]["date_val"] - operations[i]["date_val"]).days
    operations[-1]["nj"] = (closedate - operations[-1]["date_val"]).days


def interet_debiteur(Overdraft_rate):
    Id = Decimal(0)
    for op in operations:
        if op["solde"] < 0:
            interet = -op["solde"] * op["nj"] * Overdraft_rate / Decimal(36000)
            op["Id"] = interet.quantize(Decimal("0.001"))
            Id += op["Id"]
        else:
            op["Id"] = Decimal(0)
    return Id


def commission_de_mouvement(dm):
    CD = Decimal(0)
    for op in operations:
        if op["amount"] < 0:
            commision = -op["amount"] * dm / Decimal(100)
            op["CD"] = commision.quantize(Decimal("0.001"))
            CD += op["CD"]
        else:
            op["CD"] = Decimal(0)
    return CD


def calcul_cpfd(cpfd_rate):
    """Commission du Plus Fort Découvert: sum of each month's highest overdraft * cpfd_rate%."""
    max_overdraft_by_month = {}
    for op in operations:
        solde = op.get("solde", Decimal(0))
        if solde < 0:
            dval = op["date_val"]
            month_key = (dval.year, dval.month)
            overdraft = -solde
            if overdraft > max_overdraft_by_month.get(month_key, Decimal(0)):
                max_overdraft_by_month[month_key] = overdraft
    total_pfd = sum(max_overdraft_by_month.values(), Decimal(0))
    return (total_pfd * cpfd_rate / Decimal(100)).quantize(Decimal("0.001"))


def calcul_cout_reel(total_agios):
    """Real cost of overdraft (%) = (Total Agios * 36500) / Total Nombre Débiteur."""
    total_nd = Decimal(0)
    for op in operations:
        solde = op.get("solde", Decimal(0))
        nj = op.get("nj", 0)
        if solde < 0 and nj > 0:
            total_nd += (-solde) * Decimal(nj)
    if total_nd == 0:
        return Decimal("0.0000")
    return (total_agios * Decimal(36500) / total_nd).quantize(Decimal("0.0001"))
