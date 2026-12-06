"""Profit periods and recurring-expense accrual for East Africa Time."""

from calendar import monthrange
from datetime import date, datetime, time, timedelta, timezone


EAT = timezone(timedelta(hours=3), name="East Africa Time")
UTC = timezone.utc
FREQUENCIES = {
    "daily": "Daily",
    "every_2_days": "Every 2 days",
    "weekly": "Weekly",
    "biweekly": "Every 2 weeks",
    "monthly": "Monthly",
}
_FIXED_DAYS = {"daily": 1, "every_2_days": 2, "weekly": 7, "biweekly": 14}


def today() -> date:
    return datetime.now(EAT).date()


def week_start(day: date | None = None) -> date:
    day = day or today()
    return day - timedelta(days=day.weekday())


def week_start_utc_iso() -> str:
    local_start = datetime.combine(week_start(), time.min, EAT)
    return local_start.astimezone(UTC).isoformat()


def local_date(timestamp: str | None) -> date | None:
    if not timestamp:
        return None
    parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(EAT).date()


def period_totals(sales, expenses, schedules, start: date, end_exclusive: date) -> dict[str, int]:
    period_sales = [
        sale for sale in sales
        if sale.get("status") == "completed"
        and _within(local_date(sale.get("created_at")), start, end_exclusive)
    ]
    period_expenses = [
        expense for expense in expenses
        if _within(local_date(expense.get("created_at")), start, end_exclusive)
    ]

    gross_profit = sum(
        int(sale.get("profit") or 0) - int(sale.get("tax") or 0)
        for sale in period_sales
        if int(sale.get("profit") or 0) != 0
    )
    paid_expenses = sum(int(expense.get("amount") or 0) for expense in period_expenses)
    one_off_expenses = sum(
        int(expense.get("amount") or 0)
        for expense in period_expenses
        if not expense.get("schedule_id")
    )
    recurring_allocated = sum(
        accrued_amount(schedule, start, end_exclusive)
        for schedule in schedules
        if schedule.get("active", True)
        or (schedule.get("ended_on") and date.fromisoformat(schedule["ended_on"]) >= start)
    )
    return {
        "sale_count": len(period_sales),
        "gross_profit": gross_profit,
        "paid_expenses": paid_expenses,
        "one_off_expenses": one_off_expenses,
        "recurring_allocated": recurring_allocated,
        "net_after_paid": gross_profit - paid_expenses,
        "operating_net": gross_profit - one_off_expenses - recurring_allocated,
    }


def accrued_amount(schedule: dict, start: date, end_exclusive: date) -> int:
    """Allocate a recurring charge by the portion of its service cycle in a period."""
    frequency = schedule.get("frequency")
    if frequency not in FREQUENCIES or end_exclusive <= start:
        return 0
    anchor = date.fromisoformat(schedule["starts_on"])
    amount = int(schedule.get("amount") or 0)
    if amount <= 0 or anchor >= end_exclusive:
        return 0

    range_end = end_exclusive
    ended_on = schedule.get("ended_on")
    if ended_on:
        range_end = min(range_end, date.fromisoformat(ended_on) + timedelta(days=1))
    if range_end <= start:
        return 0

    index = _nearby_cycle_index(anchor, start, frequency)
    due = _occurrence(anchor, index, frequency)
    total = 0.0
    while due < range_end:
        next_due = _occurrence(anchor, index + 1, frequency)
        cycle_days = max(1, (next_due - due).days)
        overlap_start = max(start, due)
        overlap_end = min(range_end, next_due)
        overlap_days = max(0, (overlap_end - overlap_start).days)
        if overlap_days:
            total += amount * overlap_days / cycle_days
        due = next_due
        index += 1
    return round(total)


def _within(value: date | None, start: date, end_exclusive: date) -> bool:
    return value is not None and start <= value < end_exclusive


def _nearby_cycle_index(anchor: date, start: date, frequency: str) -> int:
    if start <= anchor:
        return 0
    if frequency == "monthly":
        months = (start.year - anchor.year) * 12 + start.month - anchor.month
        return max(0, months - 1)
    return max(0, (start - anchor).days // _FIXED_DAYS[frequency] - 1)


def _occurrence(anchor: date, index: int, frequency: str) -> date:
    if frequency != "monthly":
        return anchor + timedelta(days=index * _FIXED_DAYS[frequency])
    month_index = anchor.month - 1 + index
    year = anchor.year + month_index // 12
    month = month_index % 12 + 1
    day = min(anchor.day, monthrange(year, month)[1])
    return date(year, month, day)
