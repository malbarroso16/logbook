from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Static, TabbedContent, TabPane
from textual.containers import Horizontal, Vertical, ScrollableContainer
from cli import api_client


class BudgetsScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    BudgetsScreen { padding: 0 1; }
    DataTable { height: 1fr; }
    #action-row { height: 3; margin-top: 1; }
    #action-row Button { width: 1fr; margin: 0 1; }
    #form-box { width: 60; height: auto; padding: 2 4; border: round $primary; margin: 2 4; align-horizontal: center; }
    #form-box Label { margin-top: 1; }
    #form-box Input { margin-bottom: 1; }
    #status-msg { text-align: center; height: 1; margin: 1 0; }
    #edit-status-msg { text-align: center; height: 1; margin: 1 0; }
    #btn-row { layout: horizontal; height: 3; }
    #btn-row Button { width: 1fr; margin: 0 1; }
    """

    _selected_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent():
            with TabPane("My Budgets", id="tab-list"):
                yield DataTable(id="budget-table", cursor_type="row")
                with Horizontal(id="action-row"):
                    yield Button("Refresh", id="btn-refresh")
                    yield Button("Edit Selected", id="btn-edit", variant="primary")
                    yield Button("Delete Selected", id="btn-delete", variant="error")
            with TabPane("Add Budget", id="tab-add"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("New Budget Envelope", classes="form-title")
                        yield Label("Category name")
                        yield Input(placeholder="e.g. Groceries", id="inp-category")
                        yield Label("Month (YYYY-MM)")
                        yield Input(placeholder="2026-06", id="inp-month")
                        yield Label("Spending limit (PHP)")
                        yield Input(placeholder="5000.00", id="inp-limit")
                        yield Static("", id="status-msg")
                        yield Button("Create Budget", id="btn-save", variant="success")
            with TabPane("Edit Budget", id="tab-edit"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("Edit Budget", classes="form-title")
                        yield Static("", id="edit-info")
                        yield Label("New spending limit (PHP)")
                        yield Input(placeholder="5000.00", id="edit-limit")
                        yield Static("", id="edit-status-msg")
                        with Horizontal(id="btn-row"):
                            yield Button("Update", id="btn-update", variant="success")
                            yield Button("Cancel", id="btn-cancel-edit")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#budget-table", DataTable)
        table.add_columns("Category", "Month", "Limit", "Spent", "Remaining", "Utilisation")
        self.run_worker(self._fetch_budgets(), exclusive=True)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key:
            self._selected_id = str(event.row_key.value)

    async def _fetch_budgets(self) -> None:
        table = self.query_one("#budget-table", DataTable)
        table.clear()
        try:
            data = api_client.request("GET", "budgets/")
            for b in data.get("results", []):
                pct = float(b.get("utilisation_pct", 0))
                bar_colour = "red" if pct >= 100 else "yellow" if pct >= 80 else "green"
                bar_filled = int(pct / 5)
                bar = f"[{bar_colour}]{'█' * bar_filled}{'░' * (20 - bar_filled)}[/{bar_colour}] {pct:.0f}%"
                table.add_row(
                    b["category"]["name"],
                    b["month"],
                    f"PHP {float(b['limit_amount']):,.2f}",
                    f"PHP {float(b['spent']):,.2f}",
                    f"PHP {float(b['remaining']):,.2f}",
                    bar,
                    key=b["id"],
                )
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            table.add_row("Error", str(e), "", "", "", "")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn = event.button.id
        if btn == "btn-refresh":
            self.run_worker(self._fetch_budgets(), exclusive=True)
        elif btn == "btn-save":
            self.run_worker(self._save_budget(), exclusive=True)
        elif btn == "btn-edit":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._load_edit_form(self._selected_id), exclusive=True)
        elif btn == "btn-delete":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._delete_budget(self._selected_id), exclusive=True)
        elif btn == "btn-update":
            self.run_worker(self._do_update(), exclusive=True)
        elif btn == "btn-cancel-edit":
            self.query_one(TabbedContent).active = "tab-list"

    async def _save_budget(self) -> None:
        status = self.query_one("#status-msg", Static)
        category_name = self.query_one("#inp-category", Input).value.strip()
        month = self.query_one("#inp-month", Input).value.strip()
        limit = self.query_one("#inp-limit", Input).value.strip()
        if not all([category_name, month, limit]):
            status.update("[red]All fields required.[/red]")
            return
        if len(month) == 7:
            month = month + "-01"
        try:
            cats_raw = api_client.request("GET", "categories/")
            cats = cats_raw if isinstance(cats_raw, list) else cats_raw.get("results", [])
            cat_id = next((c["id"] for c in cats if c["name"].lower() == category_name.lower()), None)
            if not cat_id:
                new_cat = api_client.request("POST", "categories/", json={"name": category_name, "type": "expense"})
                cat_id = new_cat["id"]
            api_client.request("POST", "budgets/", json={"category_id": cat_id, "month": month, "limit_amount": limit})
            status.update("[green]Budget created.[/green]")
            await self._fetch_budgets()
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    async def _load_edit_form(self, budget_id: str) -> None:
        try:
            b = api_client.request("GET", f"budgets/{budget_id}/")
            info = f"[dim]{b['category']['name']} · {b['month']}[/dim]"
            self.query_one("#edit-info", Static).update(info)
            self.query_one("#edit-limit", Input).value = str(b["limit_amount"])
            self.query_one("#edit-status-msg", Static).update("")
            self.query_one(TabbedContent).active = "tab-edit"
        except Exception as e:
            self.notify(f"Could not load budget: {e}", severity="error")

    async def _do_update(self) -> None:
        if not self._selected_id:
            return
        status = self.query_one("#edit-status-msg", Static)
        limit = self.query_one("#edit-limit", Input).value.strip()
        if not limit:
            status.update("[red]Spending limit is required.[/red]")
            return
        status.update("[dim]Updating...[/dim]")
        try:
            api_client.request("PATCH", f"budgets/{self._selected_id}/", json={"limit_amount": limit})
            status.update("[green]Budget updated.[/green]")
            await self._fetch_budgets()
            self.query_one(TabbedContent).active = "tab-list"
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    async def _delete_budget(self, budget_id: str) -> None:
        try:
            api_client.request("DELETE", f"budgets/{budget_id}/")
            self.notify("Budget deleted.")
            self._selected_id = None
            await self._fetch_budgets()
        except Exception as e:
            self.notify(f"Error: {e}", severity="error")

    def action_go_back(self) -> None:
        self.app.pop_screen()
