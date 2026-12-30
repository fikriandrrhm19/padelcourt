"""Whole-IDR monetary helpers matching Decisions D-008 and D-013."""

from decimal import ROUND_HALF_UP, Decimal

from app.models.enums import PaymentStatus


def calculate_deposit_amount(total_amount: int, deposit_percent: int) -> int:
    """Compute deposit as whole IDR using ROUND_HALF_UP (zero fractional rupiah)."""
    if total_amount < 0:
        raise ValueError("total_amount cannot be negative.")
    if not (0 <= deposit_percent <= 100):
        raise ValueError("deposit_percent must be between 0 and 100.")
    raw = (Decimal(total_amount) * Decimal(deposit_percent)) / Decimal(100)
    return int(raw.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def derive_payment_status(amount_paid: int, deposit_amount: int, total_amount: int) -> PaymentStatus:
    """Derive payment status cleanly across standard and zero-deposit bookings.

    Matches the database CHECK constraint in `app/models/booking.py`:
    - `paid`: amount_paid == total_amount (includes 0 == 0 edge case)
    - `unpaid`: amount_paid < deposit_amount, or (deposit_amount == 0 and amount_paid == 0 and total_amount > 0)
    - `deposit_paid`: deposit_amount <= amount_paid < total_amount (with amount_paid > 0 when deposit_amount == 0)
    """
    if amount_paid < 0 or total_amount < 0 or deposit_amount < 0:
        raise ValueError("Monetary values cannot be negative.")
    if deposit_amount > total_amount:
        raise ValueError("deposit_amount cannot exceed total_amount.")
    if amount_paid > total_amount:
        raise ValueError("amount_paid cannot exceed total_amount.")

    if amount_paid == total_amount:
        return PaymentStatus.PAID
    if deposit_amount == 0:
        return PaymentStatus.UNPAID if amount_paid == 0 else PaymentStatus.DEPOSIT_PAID
    if amount_paid < deposit_amount:
        return PaymentStatus.UNPAID
    return PaymentStatus.DEPOSIT_PAID
