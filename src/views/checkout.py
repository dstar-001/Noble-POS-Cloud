import flet as ft


def _open_payment_dialog(page, shop, customers, cart, on_checkout):
    subtotal = sum(int(row["price"]) * int(row["quantity"]) for row in cart)
    payment = ft.Dropdown(
        label="Payment method",
        value="CASH",
        options=[ft.DropdownOption(text=value) for value in ("CASH", "MOBILE_MONEY", "CARD", "CREDIT")],
    )
    customer = ft.Dropdown(
        label="Customer (required for credit)",
        options=[
            ft.DropdownOption(text=f"{row['id']} :: {row['name']} (balance {int(row['balance']):,})")
            for row in customers
        ],
    )
    discount = ft.TextField(label=f"Discount ({shop['currency']})", value="0")
    paid = ft.TextField(label=f"Amount received ({shop['currency']}; credit = 0)", value="0")
    reference = ft.TextField(label="Mobile money / card reference (optional)")
    total_label = ft.Text(weight=ft.FontWeight.BOLD, size=18)
    tax_label = ft.Text()

    def calculate_totals():
        try:
            discount_amount = max(0, int((discount.value or "0").replace(",", "").strip()))
        except ValueError:
            discount_amount = 0
        discount_amount = min(discount_amount, subtotal)
        taxable = subtotal - discount_amount
        tax = round(taxable * float(shop.get("tax_rate") or 0) / 100)
        total = taxable + tax
        return discount_amount, tax, total

    def update_totals():
        discount_amount, tax, total = calculate_totals()
        tax_label.value = f"Subtotal {subtotal:,}  ·  Discount {discount_amount:,}  ·  Tax {tax:,} {shop['currency']}"
        total_label.value = f"Total  {total:,} {shop['currency']}"
        page.update()

    update_totals()
    discount.on_change = update_totals

    async def complete():
        selection = customer.value or ""
        customer_id = selection.split(" :: ", 1)[0] if " :: " in selection else None
        page.pop_dialog()
        await on_checkout(
            payment.value or "CASH", paid.value, customer_id,
            discount.value or "0", reference.value or "",
        )

    def cancel():
        page.pop_dialog()

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text("Payment details"),
            content=ft.Column(
                [
                    tax_label,
                    total_label,
                    payment,
                    customer,
                    discount,
                    paid,
                    reference,
                ],
                tight=True,
                spacing=12,
            ),
            scrollable=True,
            actions=[
                ft.TextButton(content="Back", on_click=cancel),
                ft.Button(content="Complete sale", on_click=complete),
            ],
        )
    )


def _open_receipt_dialog(page, receipt_text, on_save_receipt):
    async def save():
        page.pop_dialog()
        await on_save_receipt()

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text("Latest receipt"),
            content=ft.Text(receipt_text, selectable=True, font_family="monospace"),
            scrollable=True,
            actions=[
                ft.TextButton(content="Close", on_click=page.pop_dialog),
                ft.Button(content="Save as text file", on_click=save),
            ],
        )
    )


def view(page, shop, inventory, customers, cart, status, receipt_text, on_scan, on_add, on_remove, on_checkout, on_save_receipt, search_query=""):
    subtotal = sum(int(row["price"]) * int(row["quantity"]) for row in cart)

    async def search_submitted(event):
        await on_scan(event.control.value or "", quantity.value)

    search = ft.TextField(
        label="Search products",
        hint_text="Barcode or name · press Enter",
        value=search_query,
        prefix_icon=ft.Icons.SEARCH,
        filled=True,
        fill_color=ft.Colors.WHITE,
        border_radius=12,
        dense=True,
        expand=True,
        autofocus=True,
        on_submit=search_submitted,
    )
    quantity = ft.TextField(
        label="Qty",
        value="1",
        width=64,
        text_align=ft.TextAlign.CENTER,
        keyboard_type=ft.KeyboardType.NUMBER,
        filled=True,
        fill_color=ft.Colors.WHITE,
        border_radius=12,
        dense=True,
    )

    def open_payment():
        _open_payment_dialog(page, shop, customers, cart, on_checkout)

    def open_receipt():
        _open_receipt_dialog(page, receipt_text, on_save_receipt)

    def add_handler(item_id):
        async def add():
            await on_add(item_id, quantity.value)
        return add

    def remove_handler(item_id):
        async def remove():
            await on_remove(item_id)
        return remove

    products = []
    for item in inventory:
        stock = int(item["stock_qty"])
        products.append(
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, ft.Colors.BLUE_GREY_100),
                border_radius=14,
                content=ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(item["name"], weight=ft.FontWeight.W_600, size=15),
                                ft.Text(
                                    f"{int(item['price']):,} {shop['currency']}",
                                    color=ft.Colors.BLUE_GREY_700,
                                    size=13,
                                ),
                            ],
                            spacing=3,
                            expand=True,
                        ),
                        ft.Container(
                            padding=ft.Padding.symmetric(horizontal=8, vertical=5),
                            border_radius=9,
                            bgcolor=ft.Colors.BLUE_GREY_50,
                            content=ft.Text(
                                f"{stock} in stock",
                                size=11,
                                color=ft.Colors.BLUE_GREY_700,
                                no_wrap=True,
                            ),
                        ),
                        ft.FilledButton(
                            content="Add",
                            on_click=add_handler(item["id"]),
                            disabled=stock <= 0,
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                ),
            )
        )

    if products:
        product_list = ft.ListView(
            expand=True,
            controls=products,
            spacing=8,
            padding=ft.Padding.only(top=2, bottom=4),
        )
    else:
        product_list = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                [
                    ft.Icon(ft.Icons.INVENTORY_2, size=30, color=ft.Colors.BLUE_GREY_400),
                    ft.Text("No products yet", weight=ft.FontWeight.BOLD),
                    ft.Text("Add your first item in Inventory to start selling."),
                ],
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
        )

    if cart:
        cart_content = ft.ListView(
            height=min(92, max(48, len(cart) * 44)),
            controls=[
                ft.Row(
                    [
                        ft.Text(f"{row['name']} × {row['quantity']}", expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        ft.Text(f"{int(row['price']) * int(row['quantity']):,} {shop['currency']}", size=12),
                        ft.IconButton(
                            icon=ft.Icons.CLOSE,
                            icon_size=16,
                            tooltip="Remove from sale",
                            on_click=remove_handler(row["id"]),
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=4,
                )
                for row in cart
            ],
            spacing=0,
            padding=0,
        )
    else:
        cart_content = None

    sale_card = ft.Container(
        padding=ft.Padding.all(10),
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, ft.Colors.BLUE_GREY_100),
        border_radius=16,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Row(
                            [
                                ft.Text("Current sale", weight=ft.FontWeight.BOLD, size=15),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                                    border_radius=10,
                                    bgcolor=ft.Colors.TEAL_50,
                                    content=ft.Text(f"{len(cart)} items", size=11, color=ft.Colors.TEAL_800),
                                ),
                            ],
                            spacing=6,
                            tight=True,
                        ),
                        ft.Text(
                            f"{subtotal:,} {shop['currency']}",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                *([cart_content] if cart_content is not None else []),
                ft.Row(
                    [
                        ft.FilledButton(
                            content="Payment details",
                            on_click=open_payment,
                            disabled=not bool(cart),
                            expand=True,
                        ),
                        *(
                            [ft.OutlinedButton(content="Receipt", on_click=open_receipt)]
                            if receipt_text else []
                        ),
                    ],
                    spacing=8,
                ),
            ],
            spacing=4,
        ),
    )

    return ft.Column(
        [
            ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("Checkout", size=24, weight=ft.FontWeight.BOLD),
                        ],
                        spacing=0,
                        expand=True,
                    ),
                    ft.Icon(ft.Icons.SHOPPING_BAG, size=23, color=ft.Colors.PRIMARY),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Container(
                content=ft.Text(status, size=12, color=ft.Colors.BLUE_GREY_700),
                visible=bool(status),
            ),
            ft.Row([search, quantity], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Row(
                [
                    ft.Text("Products", weight=ft.FontWeight.BOLD),
                    ft.Text(f"{len(inventory)} available", size=12, color=ft.Colors.BLUE_GREY_600),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            product_list,
            sale_card,
        ],
        expand=True,
        spacing=8,
    )
