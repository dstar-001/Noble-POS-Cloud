from datetime import timedelta

import flet as ft

from core import reporting


def _period_card(title, stats, currency):
    def amount(value):
        return f"{value:,} {currency}"

    def metric(label, value, prominent=False):
        return ft.Row(
            [
                ft.Text(label, size=12, color=ft.Colors.BLUE_GREY_700),
                ft.Text(
                    amount(value),
                    size=15 if prominent else 12,
                    weight=ft.FontWeight.BOLD if prominent else ft.FontWeight.NORMAL,
                    color=(ft.Colors.ERROR if value < 0 else ft.Colors.PRIMARY) if prominent else None,
                    text_align=ft.TextAlign.RIGHT,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    return ft.Container(
        padding=ft.Padding.all(12),
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, ft.Colors.BLUE_GREY_100),
        border_radius=14,
        content=ft.Column(
            [
                ft.Text(title, weight=ft.FontWeight.BOLD, size=16),
                metric("Gross profit", stats["gross_profit"]),
                metric("Expenses paid", stats["paid_expenses"]),
                metric("Recurring cost allocated", stats["recurring_allocated"]),
                ft.Divider(thickness=1, color=ft.Colors.BLUE_GREY_100),
                metric("Net after expenses paid", stats["net_after_paid"], prominent=True),
                metric("Operating net profit", stats["operating_net"], prominent=True),
            ],
            spacing=5,
        ),
    )


def view(shop, sales, expenses, schedules, role, status, on_void):
    today = reporting.today()
    tomorrow = today + timedelta(days=1)
    monday = reporting.week_start(today)
    today_stats = reporting.period_totals(sales, expenses, schedules, today, tomorrow)
    week_stats = reporting.period_totals(sales, expenses, schedules, monday, tomorrow)
    reason = ft.TextField(label="Reason required to void a sale")

    def void_handler(sale_id):
        async def void():
            await on_void(sale_id, reason.value)
        return void

    rows = []
    for sale in sales:
        customer = (sale.get("customers") or {}).get("name") or "Walk-in"
        rows.append(
            ft.Row(
                [
                    ft.Text(
                        f"{sale.get('receipt_no') or sale['id'][:8]} · "
                        f"{reporting.local_date(sale.get('created_at'))} · {customer} · "
                        f"{sale['payment_type']} · {int(sale['total']):,} {shop['currency']} · {sale['status']}",
                        expand=True,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.TextButton(
                        "Void",
                        on_click=void_handler(sale["id"]),
                        visible=role in ("owner", "manager") and sale.get("status") == "completed",
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
    if not rows:
        rows = [ft.Text("No sales recorded this week.", color=ft.Colors.BLUE_GREY_600)]

    return ft.Column(
        [
            ft.Text("Sales and reports", size=22, weight=ft.FontWeight.BOLD),
            ft.Text(status, visible=bool(status)),
            _period_card(f"Today · {today.isoformat()}", today_stats, shop["currency"]),
            _period_card(f"This week · from {monday.isoformat()}", week_stats, shop["currency"]),
            ft.Text(
                "Net after paid expenses subtracts costs paid in the period; credit sales count on sale date. "
                "Operating net spreads recurring costs over covered days plus one-off expenses. "
                "Weeks start Monday (Tanzania time); older sales without stored cost data are excluded.",
                size=11,
                color=ft.Colors.BLUE_GREY_600,
            ),
            ft.Divider(),
            ft.Text("Sales this week", weight=ft.FontWeight.BOLD),
            reason,
            *rows,
        ],
        expand=True,
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
    )
