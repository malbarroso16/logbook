from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Static, TabbedContent, TabPane
from textual.containers import Horizontal, Vertical
from cli import api_client


class AnalyticsScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    AnalyticsScreen { padding: 0 1; }
    #summary-box { padding: 2; border: round $primary; margin: 1; }
    #summary-grid { layout: grid; grid-size: 3; grid-gutter: 2; height: auto; }
    .stat-box { border: round $secondary; padding: 1 2; text-align: center; }
    .stat-label { color: $text-muted; }
    .stat-value { text-style: bold; }
    DataTable { height: 1fr; }
    #filter-row { height: 5; margin-bottom: 1; }
    #filter-row Input { width: 24; margin-right: 1; }
    #filter-row Button { width: 14; }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent():
            with TabPane("Summary", id="tab-summary"):
                with Vertical(id="summary-box"):
                    with Horizontal(id="filter-row"):
                        yield Input(placeholder="From (YYYY-MM-DD)", id="sum-from")
                        yield Input(placeholder="To (YYYY-MM-DD)", id="sum-to")
                        yield Button("Load", id="btn-summary", variant="primary")
                    with Horizontal(id="summary-grid"):
                        with Vertical(classes="stat-box"):
                            yield Static("INCOME", classes="stat-label")
                            yield Static("—", id="stat-income", classes="stat-value")
                        with Vertical(classes="stat-box"):
                            yield Static("EXPENSES", classes="stat-label")
                            yield Static("—", id="stat-expenses", classes="stat-value")
                        with Vertical(classes="stat-box"):
                            yield Static("NET", classes="stat-label")
                            yield Static("—", id="stat-net", classes="stat-value")
            with TabPane("By Category", id="tab-category"):
                with Horizontal(id="filter-row"):
                    yield Input(placeholder="From (YYYY-MM-DD)", id="cat-from")
                    yield Input(placeholder="To (YYYY-MM-DD)", id="cat-to")
                    yield Button("Load", id="btn-categories", variant="primary")
                yield DataTable(id="cat-table", cursor_type="row")
            with TabPane("By Month", id="tab-month"):
                yield Button("Load", id="btn-months", variant="primary")
                yield DataTable(id="month-table", cursor_type="row")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#cat-table", DataTable).add_columns("Category", "Bar", "Total")
        self.query_one("#month-table", DataTable).add_columns("Month", "Total Expenses")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-summary":
            from_d = self.query_one("#sum-from", Input).value.strip()
            to_d = self.query_one("#sum-to", Input).value.strip()
            self.run_worker(self._load_summary(from_d, to_d), exclusive=True)
        elif event.button.id == "btn-categories":
            from_d = self.query_one("#cat-from", Input).value.strip()
            to_d = self.query_one("#cat-to", Input).value.strip()
            self.run_worker(self._load_categories(from_d, to_d), exclusive=True)
        elif event.button.id == "btn-months":
            self.run_worker(self._load_months(), exclusive=True)

    async def _load_summary(self, from_date: str, to_date: str) -> None:
        params = {}
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date
        try:
            data = api_client.request("GET", "analytics/summary", params=params)
            inc = float(data.get("total_income", 0))
            exp = float(data.get("total_expenses", 0))
            net = float(data.get("net", 0))
            self.query_one("#stat-income", Static).update(f"[green]PHP {inc:,.2f}[/green]")
            self.query_one("#stat-expenses", Static).update(f"[red]PHP {exp:,.2f}[/red]")
            colour = "green" if net >= 0 else "red"
            self.query_one("#stat-net", Static).update(f"[{colour}]PHP {net:,.2f}[/{colour}]")
        except Exception as e:
            self.query_one("#stat-income", Static).update(f"[red]{e}[/red]")

    async def _load_categories(self, from_date: str, to_date: str) -> None:
        table = self.query_one("#cat-table", DataTable)
        table.clear()
        params = {}
        if from_date:
            params["from"] = from_date
        if to_date:
            params["to"] = to_date
        try:
            data = api_client.request("GET", "analytics/by-category", params=params)
            results = data.get("results", [])
            max_val = max((float(r["total"]) for r in results), default=1)
            for r in results:
                val = float(r["total"])
                bar_pct = max(val / max_val, 0.02)
                bar_len = int(bar_pct * 35)
                bar = f"[green]{'█' * bar_len}[/green]"
                table.add_row(r["category__name"], bar, f"PHP {val:,.2f}")
        except Exception as e:
            table.add_row("Error", str(e), "")

    async def _load_months(self) -> None:
        table = self.query_one("#month-table", DataTable)
        table.clear()
        try:
            data = api_client.request("GET", "analytics/by-month")
            for r in data.get("results", []):
                table.add_row(str(r.get("month", ""))[:7], f"PHP {float(r['total']):,.2f}")
        except Exception as e:
            table.add_row("Error", str(e))

    def action_go_back(self) -> None:
        self.app.pop_screen()
