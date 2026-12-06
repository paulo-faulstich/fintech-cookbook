"""Template recipe: a payment and its refund on the shared ledger. Replace with the real recipe."""
from cookbook import Ledger, format_amount
from cookbook.fakes import Fakes


def run(seed: int = 7) -> Ledger:
    f = Fakes(seed)
    merchant = f.merchants(1)[0]
    customer = f.customers(1)[0]
    payment = f.payments([merchant], [customer], n=1)[0]

    ledger = Ledger()
    ledger.transfer("cash", f"merchant_payable:{merchant.id}", payment.amount, memo=f"payment {payment.id}",
                    idempotency_key=payment.id)
    refund = payment.amount // 2
    ledger.transfer(f"merchant_payable:{merchant.id}", "cash", refund, memo=f"partial refund of {payment.id}",
                    idempotency_key=f"{payment.id}:refund:1")
    ledger.check()

    print(f"{merchant.name} took {format_amount(payment.amount, 'USD')} from {customer.name}")
    print(f"refunded {format_amount(refund, 'USD')}; merchant is owed "
          f"{format_amount(ledger.balance(f'merchant_payable:{merchant.id}', normal='credit'), 'USD')}")
    return ledger


if __name__ == "__main__":
    run()
