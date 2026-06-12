from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Button, DataTable, Footer, Header, Input,
    Label, Select, Static, TabbedContent, TabPane,
)
from textual.containers import Horizontal, Vertical, ScrollableContainer
from cli import api_client


class TransactionsScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    TransactionsScreen { padding: 0 1; }
    #filter-row { height: 5; margin-bottom: 1; }
    #filter-row Input { width: 20; margin-right: 1; }
    #filter-row Button { width: 14; }
    DataTable { height: 1fr; }
    #action-row { height: 3; margin-top: 1; }
    #action-row Button { width: 1fr; margin: 0 1; }
    #form-box { width: 60; height: auto; padding: 2 4; border: round $primary; margin: 2 4; align-horizontal: center; }
    #form-box Label { margin-top: 1; }
    #form-box Input { margin-bottom: 1; }
    #form-box Select { margin-bottom: 1; }
    #status-msg { text-align: center; height: 1; margin: 1 0; }
    #edit-status-msg { text-align: center; height: 1; margin: 1 0; }
    #btn-row { layout: horizontal; height: 3; }
    #btn-row Button { width: 1fr; margin: 0 1; }
    """

    _selected_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent():
            with TabPane("List", id="tab-list"):
                with Horizontal(id="filter-row"):
                    yield Input(placeholder="From (YYYY-MM-DD)", id="filter-from")
                    yield Input(placeholder="To (YYYY-MM-DD)", id="filter-to")
                    yield Select(
                        [("All types", ""), ("Income", "income"), ("Expense", "expense")],
                        id="filter-type", value="",
                    )
                    yield Button("Search", id="btn-search", variant="primary")
                yield DataTable(id="txn-table", cursor_type="row")
                with Horizontal(id="action-row"):
                    yield Button("Refresh", id="btn-refresh")
                    yield Button("Edit Selected", id="btn-edit", variant="primary")
                    yield Button("Delete Selected", id="btn-delete", variant="error")
            with TabPane("Add Transaction", id="tab-add"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("New Transaction", classes="form-title")
                        yield Label("Amount (PHP)")
                        yield Input(placeholder="e.g. 1850.00", id="inp-amount")
                        yield Label("Type")
                        yield Select(
                            [("Expense", "expense"), ("Income", "income")],
                            id="inp-type", value="expense",
                        )
                        yield Label("Category name")
                        yield Input(placeholder="e.g. Groceries", id="inp-category")
                        yield Label("Date (YYYY-MM-DD)")
                        yield Input(placeholder="2026-06-07", id="inp-date")
                        yield Label("Notes (optional)")
                        yield Input(placeholder="Any notes...", id="inp-notes")
                        yield Static("", id="status-msg")
                        with Horizontal(id="btn-row"):
                            yield Button("Save", id="btn-save", variant="success")
                            yield Button("Clear", id="btn-clear")
            with TabPane("Edit Transaction", id="tab-edit"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("Edit Transaction", classes="form-title")
                        yield Label("Amount (PHP)")
                        yield Input(placeholder="e.g. 1850.00", id="edit-amount")
                        yield Label("Type")
                        yield Select(
                            [("Expense", "expense"), ("Income", "income")],
                            id="edit-type", value="expense",
                        )
                        yield Label("Category name")
                        yield Input(placeholder="e.g. Groceries", id="edit-category")
                        yield Label("Date (YYYY-MM-DD)")
                        yield Input(placeholder="2026-06-07", id="edit-date")
                        yield Label("Notes (optional)")
                        yield Input(placeholder="Any notes...", id="edit-notes")
                        yield Static("", id="edit-status-msg")
                        with Horizontal(id="btn-row"):
                            yield Button("Update", id="btn-update", variant="success")
                            yield Button("Cancel", id="btn-cancel-edit")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#txn-table", DataTable)
        table.add_columns("Date", "Amount", "Type", "Category", "Notes")
        self._load_transactions()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key:
            self._selected_id = str(event.row_key.value)

    def _load_transactions(self, from_date: str = "", to_date: str = "", txn_type: str = "") -> None:
        self.run_worker(self._fetch_transactions(from_date, to_date, txn_type), exclusive=True)

    async def _fetch_transactions(self, from_date: str, to_date: str, txn_type: str) -> None:
        table = self.query_one("#txn-table", DataTable)
        table.clear()
        params: dict = {}
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date
        if txn_type:
            params["type"] = txn_type
        try:
            data = api_client.request("GET", "transactions/", params=params)
            for txn in data.get("results", []):
                amt = float(txn["amount"])
                sign = "-" if txn["type"] == "expense" else "+"
                table.add_row(
                    txn["date"],
                    f"{sign}PHP {amt:,.2f}",
                    txn["type"],
                    txn["category"]["name"],
                    txn.get("notes") or "",
                    key=txn["id"],
                )
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            table.add_row("Error", str(e), "", "", "")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn = event.button.id
        if btn == "btn-search":
            from_date = self.query_one("#filter-from", Input).value.strip()
            to_date = self.query_one("#filter-to", Input).value.strip()
            txn_type = self.query_one("#filter-type", Select).value
            self._load_transactions(from_date, to_date, txn_type or "")
        elif btn == "btn-refresh":
            self._load_transactions()
        elif btn == "btn-save":
            self._save_transaction()
        elif btn == "btn-clear":
            for inp_id in ("#inp-amount", "#inp-category", "#inp-date", "#inp-notes"):
                self.query_one(inp_id, Input).value = ""
            self.query_one("#inp-type", Select).value = "expense"
            self.query_one("#status-msg", Static).update("")
        elif btn == "btn-edit":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._load_edit_form(self._selected_id), exclusive=True)
        elif btn == "btn-delete":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._delete_transaction(self._selected_id), exclusive=True)
        elif btn == "btn-update":
            self.run_worker(self._do_update(), exclusive=True)
        elif btn == "btn-cancel-edit":
            self.query_one(TabbedContent).active = "tab-list"

    def _save_transaction(self) -> None:
        amount = self.query_one("#inp-amount", Input).value.strip()
        txn_type = self.query_one("#inp-type", Select).value
        category = self.query_one("#inp-category", Input).value.strip()
        date = self.query_one("#inp-date", Input).value.strip()
        notes = self.query_one("#inp-notes", Input).value.strip()
        status = self.query_one("#status-msg", Static)
        if not all([amount, category, date]):
            status.update("[red]Amount, category, and date are required.[/red]")
            return
        status.update("[dim]Saving...[/dim]")
        self.run_worker(self._do_save(amount, txn_type, category, date, notes), exclusive=True)

    async def _resolve_category(self, name: str, txn_type: str) -> str:
        cats_raw = api_client.request("GET", "categories/")
        cats = cats_raw if isinstance(cats_raw, list) else cats_raw.get("results", [])
        cat_id = next((c["id"] for c in cats if c["name"].lower() == name.lower()), None)
        if not cat_id:
            new_cat = api_client.request("POST", "categories/", json={"name": name, "type": txn_type})
            cat_id = new_cat["id"]
        return cat_id

    async def _do_save(self, amount, txn_type, category_name, date, notes) -> None:
        status = self.query_one("#status-msg", Static)
        try:
            cat_id = await self._resolve_category(category_name, txn_type)
            api_client.request("POST", "transactions/", json={
                "amount": amount,
                "type": txn_type,
                "category_id": cat_id,
                "date": date,
                "notes": notes,
            })
            status.update("[green]Transaction saved.[/green]")
            self._load_transactions()
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            status.update(f"[red]Error: {e}[/red]")

    async def _load_edit_form(self, txn_id: str) -> None:
        try:
            txn = api_client.request("GET", f"transactions/{txn_id}/")
            self.query_one("#edit-amount", Input).value = str(txn["amount"])
            self.query_one("#edit-type", Select).value = txn["type"]
            self.query_one("#edit-category", Input).value = txn["category"]["name"]
            self.query_one("#edit-date", Input).value = txn["date"]
            self.query_one("#edit-notes", Input).value = txn.get("notes") or ""
            self.query_one("#edit-status-msg", Static).update("")
            self.query_one(TabbedContent).active = "tab-edit"
        except Exception as e:
            self.notify(f"Could not load transaction: {e}", severity="error")

    async def _do_update(self) -> None:
        if not self._selected_id:
            return
        status = self.query_one("#edit-status-msg", Static)
        amount = self.query_one("#edit-amount", Input).value.strip()
        txn_type = self.query_one("#edit-type", Select).value
        category_name = self.query_one("#edit-category", Input).value.strip()
        date = self.query_one("#edit-date", Input).value.strip()
        notes = self.query_one("#edit-notes", Input).value.strip()
        if not all([amount, category_name, date]):
            status.update("[red]Amount, category, and date are required.[/red]")
            return
        status.update("[dim]Updating...[/dim]")
        try:
            cat_id = await self._resolve_category(category_name, txn_type)
            api_client.request("PATCH", f"transactions/{self._selected_id}/", json={
                "amount": amount,
                "type": txn_type,
                "category_id": cat_id,
                "date": date,
                "notes": notes,
            })
            status.update("[green]Updated.[/green]")
            self._load_transactions()
            self.query_one(TabbedContent).active = "tab-list"
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            status.update(f"[red]Error: {e}[/red]")

    async def _delete_transaction(self, txn_id: str) -> None:
        try:
            api_client.request("DELETE", f"transactions/{txn_id}/")
            self.notify("Transaction deleted.")
            self._selected_id = None
            self._load_transactions()
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            self.notify(f"Error: {e}", severity="error")

    def action_go_back(self) -> None:
        self.app.pop_screen()
