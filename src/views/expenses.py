import flet as ft

from core import reporting
from views import management_forms


def _status(value):
    return ft.Container(content=ft.Text(value), visible=bool(value))


def view(
    page, shop, expenses, schedules, role, status,
    on_save, on_update, on_delete, on_save_schedule, on_update_schedule, on_stop_schedule,
):
    can_manage = role in ("owner", "manager")
    can_delete = role == "owner"
    schedule_by_id = {row["id"]: row for row in schedules}

    def add_expense():
        management_forms.expense_form(page, shop, on_save, can_manage, schedules)

    def edit_expense(expense):
        management_forms.expense_form(
            page, shop, on_save, can_manage, schedules, expense, on_update,
        )

    def add_schedule():
        management_forms.recurring_expense_form(page, shop, on_save_schedule, can_manage)

    def edit_schedule(schedule):
        management_forms.recurring_expense_form(
            page, shop, on_save_schedule, can_manage, on_update_schedule, schedule,
        )

    def stop_handler(schedule_id):
        async def stop():
            await on_stop_schedule(schedule_id)
        return stop

    def delete_handler(expense):
        async def delete():
            page.pop_dialog()
            await on_delete(expense["id"])

        def confirm():
            page.show_dialog(
                ft.AlertDialog(
                    title=ft.Text("Remove paid expense?"),
                    content=ft.Text(
                        f"{expense['title']} · {int(expense['amount']):,} {shop['currency']}\n\n"
                        "This removes the entry and changes historical expense totals."
                    ),
                    actions=[
                        ft.TextButton(content="Cancel", on_click=lambda: page.pop_dialog()),
                        ft.Button(content="Remove", on_click=delete),
                    ],
                )
            )
        return confirm

    schedule_rows = []
    for schedule in schedules:
        if not schedule.get("active"):
            continue

        schedule_rows.append(
            ft.Container(
                padding=ft.Padding.all(10),
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, ft.Colors.BLUE_GREY_100),
                border_radius=12,
                content=ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(schedule["title"], weight=ft.FontWeight.BOLD),
                                ft.Text(
                                    f"{int(schedule['amount']):,} {shop['currency']} · "
                                    f"{reporting.FREQUENCIES.get(schedule['frequency'], schedule['frequency'])} · "
                                    f"from {schedule['starts_on']}",
                                    size=12,
                                ),
                            ],
                            spacing=3,
                            expand=True,
                        ),
                        ft.TextButton(
                            "Edit",
                            on_click=lambda e, current=schedule: edit_schedule(current),
                            disabled=not can_manage,
                        ),
                        ft.TextButton(
                            "Stop", on_click=stop_handler(schedule["id"]), disabled=not can_manage,
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                ),
            )
        )
    if not schedule_rows:
        schedule_rows = [ft.Text("No recurring costs set up.")]

    expense_rows = []
    for row in expenses:
        linked_schedule = schedule_by_id.get(row.get("schedule_id"))
        details = (
            f"{row['created_at'][:19].replace('T', ' ')}  ·  {row['category']}  ·  "
            f"{int(row['amount']):,} {shop['currency']}"
        )
        if linked_schedule:
            details += f"  ·  {linked_schedule['title']}"

        expense_rows.append(
            ft.Container(
                content=ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(row["title"], weight=ft.FontWeight.BOLD),
                                ft.Text(details, size=12),
                                ft.Text(row.get("description") or "", size=12),
                            ],
                            spacing=3,
                            expand=True,
                        ),
                        ft.Column(
                            [
                                ft.TextButton(
                                    "Edit",
                                    on_click=lambda e, current=row: edit_expense(current),
                                    disabled=not can_manage,
                                ),
                                ft.TextButton(
                                    "Remove",
                                    on_click=delete_handler(row),
                                    disabled=not can_delete,
                                ),
                            ],
                            spacing=0,
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                ),
                padding=ft.Padding.all(12),
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, ft.Colors.BLUE_GREY_100),
                border_radius=12,
            )
        )
    if not expense_rows:
        expense_rows = [ft.Text("No paid expenses recorded yet.")]

    return ft.Column(
        [
            ft.Text("Expenses", size=22, weight=ft.FontWeight.BOLD),
            _status(status),
            ft.Row(
                [
                    ft.Button(content="Record paid expense", on_click=add_expense, disabled=not can_manage),
                    ft.OutlinedButton(content="Add recurring cost", on_click=add_schedule, disabled=not can_manage),
                ],
                wrap=True,
                spacing=8,
            ),
            ft.Text("Recurring costs", weight=ft.FontWeight.BOLD),
            *schedule_rows,
            ft.Text("Paid expenses", weight=ft.FontWeight.BOLD),
            *expense_rows,
        ],
        expand=True,
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
    )
