from datetime import datetime
from decimal import Decimal
from core.opperation import *
from core.parametre import ask_parametres

nbj = int(input("how many bank days ? "))
closedate, Overdraft_rate, cpfd_rate, dm = ask_parametres()

while True:
    label = input("what's your label ? ")
    amount = Decimal(input("what's your amount ? ").replace(",", "."))
    date_ope = datetime.strptime(input("what's your date ? "), "%Y-%m-%d").date()
    add_op(label, amount, date_ope)
    answer = input("do you want to add another operation ? y/n ")
    if answer.lower() == "n":
        break

set_date_val(nbj)
sort_op()
calcul_solde()
calcul_nb_jour(closedate)

Id = interet_debiteur(Overdraft_rate)
CD = commission_de_mouvement(dm)
CPFD = calcul_cpfd(cpfd_rate)
total_agios = (Id + CD + CPFD).quantize(Decimal("0.001"))
real_cost = calcul_cout_reel(total_agios)

print("\n" + f"{'Label':<20}{'Dop':<15}{'Dval':<15}{'Amount':<12}{'Solde':<12}{'Nj':<5}{'Id':<10}{'CD':<10}")
print("-" * 100)
for op in operations:
    print(f"{op['label']:<20}{str(op['date_ope']):<15}{str(op['date_val']):<15}"
          f"{op['amount']:<12.3f}{op['solde']:<12.3f}{op['nj']:<5}{op['Id']:<10.3f}{op['CD']:<10.3f}")

print(f"\nTotal debit interest (Id)    : {Id:.3f} DT")
print(f"Total movement comm. (CD)    : {CD:.3f} DT")
print(f"CPFD                         : {CPFD:.3f} DT")
print(f"Total Agios (Id + CD + CPFD) : {total_agios:.3f} DT")
print(f"Real overdraft cost          : {real_cost:.4f} %")