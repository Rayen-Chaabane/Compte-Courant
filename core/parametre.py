from datetime import datetime 
from decimal import Decimal
def ask_parametres():
    closedate=datetime.strptime(input("what's your clossing date ? "),"%Y-%m-%d").date()
    Overdraft_rate=Decimal(input("what's your Overdraft rate (intérêts débiteurs)% ? ").replace(",","."))
    cpfd=Decimal(input("what's your CPFD % (commission du plus fort découvert) ? ").replace(",","."))
    dm=Decimal(input("what's your Debit-movement commission % ? ").replace(",","."))
    return closedate, Overdraft_rate, cpfd, dm
