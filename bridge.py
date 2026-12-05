"""Bridge between the window and core/opperation.py."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from core import opperation as ops

INPUT_KEYS = ("label", "amount", "date_ope")


@dataclass
class Parameters:
    nbj: int
    closedate: date
    overdraft_rate: Decimal
    cpfd: Decimal
    dm: Decimal


@dataclass
class CalculationResult:
    interest: Decimal
    commission: Decimal
    cpfd: Decimal
    total_agios: Decimal
    real_cost: Decimal


def operations():
    return ops.operations


def count():
    return len(ops.operations)


def add(label, amount, date_ope):
    ops.add_op(label, amount, date_ope)


def update(index, label, amount, date_ope):
    ops.operations[index] = {"label": label, "amount": amount, "date_ope": date_ope}


def delete(index):
    del ops.operations[index]


def snapshot():
    return [{k: op[k] for k in INPUT_KEYS} for op in ops.operations]


def restore(rows):
    ops.operations[:] = [{k: row[k] for k in INPUT_KEYS} for row in rows]


def strip_results():
    for op in ops.operations:
        for key in list(op):
            if key not in INPUT_KEYS:
                del op[key]


def calculate(params):
    """Run the full banking calculation pipeline and return a CalculationResult."""
    ops.set_date_val(params.nbj)
    ops.sort_op()
    ops.calcul_solde()
    ops.calcul_nb_jour(params.closedate)
    interest = ops.interet_debiteur(params.overdraft_rate)
    commission = ops.commission_de_mouvement(params.dm)
    cpfd = ops.calcul_cpfd(params.cpfd)
    total_agios = (interest + commission + cpfd).quantize(Decimal("0.001"))
    real_cost = ops.calcul_cout_reel(total_agios)
    return CalculationResult(
        interest=interest,
        commission=commission,
        cpfd=cpfd,
        total_agios=total_agios,
        real_cost=real_cost,
    )