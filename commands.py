"""Provisional 14-byte command convention; confirm against PCB firmware."""
from decimal import Decimal, InvalidOperation
from protocol import encode, scaled

PARAMETERS = ("Current", "Voltage")

def request(board, cmd, values, order, crc):
    if cmd == 2:
        # No selector in the documented header: request both values.
        return encode(board, 2, (0, 0), order, crc)
    if cmd == 3 and len(values) == 2:
        return encode(board, 3, [scaled(v) for v in values], order, crc)
    raise ValueError("Unsupported prototype command")

def approved_limits(fields):
    """Explicit, inclusive limits; never assume encoding limits are safe."""
    limits = []
    for low, high in fields:
        try:
            a, b = scaled(low), scaled(high)
        except (ValueError, InvalidOperation, TypeError, ArithmeticError):
            raise ValueError("Enter valid minimum and maximum for both parameters (up to 2 decimals).")
        if a > b:
            raise ValueError("Minimum cannot exceed maximum.")
        limits.append((a, b))
    if len(limits) != 2:
        raise ValueError("Provide limits for both parameters.")
    return limits

def selected_set(pair, index, value, limits):
    """Preserve other field from verified GET; validate the whole wire pair."""
    if len(pair) != 2 or index not in (0, 1) or len(limits) != 2:
        raise ValueError("GET both values before SET.")
    try:
        changed = scaled(value)
    except (ValueError, InvalidOperation, TypeError, ArithmeticError):
        raise ValueError("Enter a valid value with at most two decimals.")
    result = list(pair)
    result[index] = changed
    for name, raw, (low, high) in zip(PARAMETERS, result, limits):
        if not low <= raw <= high:
            raise ValueError(f"{name} outside configured range {low/100:.2f}–{high/100:.2f}.")
    return result

def engineering_pair(raw):
    return [f"{v/100:.2f}" for v in raw]
