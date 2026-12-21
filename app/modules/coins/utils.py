from decimal import Decimal


def to_decimal(val) -> Decimal | None:
    if val is None:
        return None
    return Decimal(str(val))
