from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Select, Static, TabbedContent, TabPane
from textual.containers import Horizontal, Vertical, ScrollableContainer
from cli import api_client


class RecurringScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    RecurringScreen { padding: 0 1; }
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
            with TabPane("Schedules", id="tab-list"):
                yield DataTable(id="recurring-table", cursor_type="row")
                with Horizontal(id="action-row"):
                    yield Button("Refresh", id="btn-refresh")
                    yield Button("Edit Selected", id="btn-edit", variant="primary")
                    yield Button("Deactivate Selected", id="btn-delete", variant="error")
            with TabPane("Add Schedule", id="tab-add"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("New Recurring Schedule", classes="form-title")
                        yield Label("Category name")
                        yield Input(placeholder="e.g. Utilities", id="inp-category")
                        yield Label("Amount (PHP)")
                        yield Input(placeholder="e.g. 1200.00", id="inp-amount")
                        yield Label("Type")
                        yield Select(
                            [("Expense", "expense"), ("Income", "income")],
                            id="inp-type", value="expense",
                        )
                        yield Label("Frequency")
                        yield Select(
                            [("Monthly", "monthly"), ("Weekly", "weekly"), ("Daily", "daily"), ("Yearly", "yearly")],
                            id="inp-frequency", value="monthly",
                        )
                        yield Label("Start date (YYYY-MM-DD)")
                        yield Input(placeholder="2026-06-01", id="inp-start")
                        yield Static("", id="status-msg")
                        yield Button("Create Schedule", id="btn-save", variant="success")
            with TabPane("Edit Schedule", id="tab-edit"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("Edit Schedule", classes="form-title")
                        yield Static("", id="edit-info")
                        yield Label("Amount (PHP)")
                        yield Input(placeholder="e.g. 1200.00", id="edit-amount")
                        yield Label("Type")
                        yield Select(
                            [("Expense", "expense"), ("Income", "income")],
                            id="edit-type", value="expense",
                        )
                        yield Label("Frequency")
                        yield Select(
                            [("Monthly", "monthly"), ("Weekly", "weekly"), ("Daily", "daily"), ("Yearly", "yearly")],
                            id="edit-frequency", value="monthly",
                        )
                        yield Label("Notes (optional)")
                        yield Input(placeholder="Any notes...", id="edit-notes")
                        yield Static("", id="edit-status-msg")
                        with Horizontal(id="btn-row"):
                            yield Button("Update", id="btn-update", variant="success")
                            yield Button("Cancel", id="btn-cancel-edit")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#recurring-table", DataTable)
        table.add_columns("Category", "Amount", "Type", "Frequency", "Next Due", "Active")
        self.run_worker(self._fetch_schedules(), exclusive=True)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key:
            self._selected_id = str(event.row_key.value)

    async def _fetch_schedules(self) -> None:
        table = self.query_one("#recurring-table", DataTable)
        table.clear()
        try:
            data = api_client.request("GET", "recurring/")
            for s in data.get("results", []):
                active_label = "Yes" if s.get("is_active") else "[dim]No[/dim]"
                table.add_row(
                    s["category"]["name"] if isinstance(s.get("category"), dict) else str(s.get("category", "")),
                    f"PHP {float(s['amount']):,.2f}",
                    s["type"],
                    s["frequency"],
                    str(s.get("next_due_date", "")),
                    active_label,
                    key=s["id"],
                )
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            table.add_row("Error", str(e), "", "", "", "")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn = event.button.id
        if btn == "btn-refresh":
            self.run_worker(self._fetch_schedules(), exclusive=True)
        elif btn == "btn-save":
            self.run_worker(self._save_schedule(), exclusive=True)
        elif btn == "btn-edit":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._load_edit_form(self._selected_id), exclusive=True)
        elif btn == "btn-delete":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._deactivate_schedule(self._selected_id), exclusive=True)
        elif btn == "btn-update":
            self.run_worker(self._do_update(), exclusive=True)
        elif btn == "btn-cancel-edit":
            self.query_one(TabbedContent).active = "tab-list"

    async def _save_schedule(self) -> None:
        status = self.query_one("#status-msg", Static)
        category_name = self.query_one("#inp-category", Input).value.strip()
        amount = self.query_one("#inp-amount", Input).value.strip()
        txn_type = self.query_one("#inp-type", Select).value
        frequency = self.query_one("#inp-frequency", Select).value
        start_date = self.query_one("#inp-start", Input).value.strip()
        if not all([category_name, amount, start_date]):
            status.update("[red]Category, amount, and start date are required.[/red]")
            return
        try:
            cats_raw = api_client.request("GET", "categories/")
            cats = cats_raw if isinstance(cats_raw, list) else cats_raw.get("results", [])
            cat_id = next((c["id"] for c in cats if c["name"].lower() == category_name.lower()), None)
            if not cat_id:
                new_cat = api_client.request("POST", "categories/", json={"name": category_name, "type": txn_type})
                cat_id = new_cat["id"]
            api_client.request("POST", "recurring/", json={
                "category": cat_id,
                "amount": amount,
                "type": txn_type,
                "frequency": frequency,
                "start_date": start_date,
                "next_due_date": start_date,
            })
            status.update("[green]Schedule created.[/green]")
            await self._fetch_schedules()
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    async def _load_edit_form(self, schedule_id: str) -> None:
        try:
            s = api_client.request("GET", f"recurring/{schedule_id}/")
            cat_name = s["category"]["name"] if isinstance(s.get("category"), dict) else str(s.get("category", ""))
            self.query_one("#edit-info", Static).update(f"[dim]{cat_name} · starts {s.get('start_date', '')}[/dim]")
            self.query_one("#edit-amount", Input).value = str(s["amount"])
            self.query_one("#edit-type", Select).value = s["type"]
            self.query_one("#edit-frequency", Select).value = s["frequency"]
            self.query_one("#edit-notes", Input).value = s.get("notes") or ""
            self.query_one("#edit-status-msg", Static).update("")
            self.query_one(TabbedContent).active = "tab-edit"
        except Exception as e:
            self.notify(f"Could not load schedule: {e}", severity="error")

    async def _do_update(self) -> None:
        if not self._selected_id:
            return
        status = self.query_one("#edit-status-msg", Static)
        amount = self.query_one("#edit-amount", Input).value.strip()
        txn_type = self.query_one("#edit-type", Select).value
        frequency = self.query_one("#edit-frequency", Select).value
        notes = self.query_one("#edit-notes", Input).value.strip()
        if not amount:
            status.update("[red]Amount is required.[/red]")
            return
        status.update("[dim]Updating...[/dim]")
        try:
            api_client.request("PATCH", f"recurring/{self._selected_id}/", json={
                "amount": amount,
                "type": txn_type,
                "frequency": frequency,
                "notes": notes,
            })
            status.update("[green]Schedule updated.[/green]")
            await self._fetch_schedules()
            self.query_one(TabbedContent).active = "tab-list"
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    async def _deactivate_schedule(self, schedule_id: str) -> None:
        try:
            api_client.request("DELETE", f"recurring/{schedule_id}/")
            self.notify("Schedule deactivated.")
            self._selected_id = None
            await self._fetch_schedules()
        except Exception as e:
            self.notify(f"Error: {e}", severity="error")

    def action_go_back(self) -> None:
        self.app.pop_screen()
