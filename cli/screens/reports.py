from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Static, TabbedContent, TabPane
from textual.containers import Vertical
from cli import api_client


class ReportsScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    ReportsScreen { padding: 1; }
    #generate-box { width: 60; padding: 2 4; border: round $primary; margin: 1 4; height: auto; align-horizontal: center; }
    DataTable { height: 1fr; margin-top: 1; }
    #status-msg { height: 1; text-align: center; margin: 1 0; }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent():
            with TabPane("My Reports", id="tab-list"):
                yield Button("Refresh", id="btn-refresh", variant="primary")
                yield DataTable(id="report-table", cursor_type="row")
            with TabPane("Generate Report", id="tab-gen"):
                with Vertical(id="generate-box"):
                    yield Static("Generate Monthly PDF Report", classes="form-title")
                    yield Label("Month (YYYY-MM)")
                    yield Input(placeholder="2026-06", id="inp-month")
                    yield Static("", id="status-msg")
                    yield Button("Generate", id="btn-generate", variant="success")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#report-table", DataTable)
        table.add_columns("Month", "Status", "File")
        self.run_worker(self._fetch_reports(), exclusive=True)

    async def _fetch_reports(self) -> None:
        table = self.query_one("#report-table", DataTable)
        table.clear()
        try:
            data = api_client.request("GET", "reports/")
            for r in data.get("results", []):
                table.add_row(
                    r["month"][:7],
                    r["status"],
                    r.get("file_path") or "—",
                    key=r["id"],
                )
        except Exception as e:
            table.add_row("Error", str(e), "")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-refresh":
            self.run_worker(self._fetch_reports(), exclusive=True)
        elif event.button.id == "btn-generate":
            month = self.query_one("#inp-month", Input).value.strip()
            if month:
                if len(month) == 7:
                    month = month + "-01"
                self.run_worker(self._generate_report(month), exclusive=True)

    async def _generate_report(self, month: str) -> None:
        status = self.query_one("#status-msg", Static)
        status.update("[dim]Enqueueing report...[/dim]")
        try:
            data = api_client.request("POST", "reports/generate/", json={"month": month})
            report_id = data["report_id"]
            status.update("[dim]Generating PDF... (polling every 2s)[/dim]")
            result = api_client.poll_task(f"reports/{report_id}/", max_attempts=60)
            status.update(f"[green]Report ready: {result.get('file_path', '')}[/green]")
            await self._fetch_reports()
        except api_client.TaskFailedError as e:
            status.update(f"[red]Task failed: {e}[/red]")
        except api_client.PollTimeoutError as e:
            status.update(f"[yellow]{e}[/yellow]")
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    def action_go_back(self) -> None:
        self.app.pop_screen()
