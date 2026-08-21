"""Calculate Amazon selling prices from landed cost and target profit margins."""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP


COMMISSION_RATE = Decimal("0.15")
MONEY = Decimal("0.01")


def money(value: Decimal) -> str:
    return f"{value.quantize(MONEY, rounding=ROUND_HALF_UP):,.2f}"


def selling_price(landed_cost: Decimal, target_margin: Decimal) -> Decimal:
    """Return price where margin = profit / selling price."""
    denominator = Decimal("1") - COMMISSION_RATE - target_margin
    if denominator <= 0:
        raise ValueError("Target margin must be lower than 85%.")
    return landed_cost / denominator


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Calculate Amazon prices using a 15%% referral fee."
    )
    parser.add_argument("--purchase-price", required=True, type=Decimal, help="Unit purchase price")
    parser.add_argument("--purchase-shipping", required=True, type=Decimal, help="Domestic/procurement shipping per unit")
    parser.add_argument("--international-shipping", required=True, type=Decimal, help="International shipping per unit")
    parser.add_argument("--min-margin", default=Decimal("0.30"), type=Decimal, help="Minimum target profit margin; default 0.30")
    parser.add_argument("--max-margin", default=Decimal("0.50"), type=Decimal, help="Maximum target profit margin; default 0.50")
    args = parser.parse_args()

    values = [args.purchase_price, args.purchase_shipping, args.international_shipping]
    if any(value < 0 for value in values):
        parser.error("Costs cannot be negative.")
    if not Decimal("0") <= args.min_margin <= args.max_margin < Decimal("0.85"):
        parser.error("Margins must satisfy 0 <= min-margin <= max-margin < 0.85.")

    procurement_total = args.purchase_price + args.purchase_shipping
    landed_cost = procurement_total + args.international_shipping

    print(f"Procurement total: {money(procurement_total)}")
    print(f"Landed cost:       {money(landed_cost)}")
    print(f"Amazon fee rate:   {COMMISSION_RATE:.0%}")

    for label, margin in (("Minimum", args.min_margin), ("Maximum", args.max_margin)):
        price = selling_price(landed_cost, margin)
        fee = price * COMMISSION_RATE
        profit = price - landed_cost - fee
        print(f"{label} margin ({margin:.0%}):")
        print(f"  Selling price:   {money(price)}")
        print(f"  Amazon fee:      {money(fee)}")
        print(f"  Profit:          {money(profit)}")
        print(f"  Profit margin:   {(profit / price):.2%}")


if __name__ == "__main__":
    main()
