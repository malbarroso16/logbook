from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Static
from textual.containers import Vertical
from cli import api_client
import httpx


class ImportScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    ImportScreen { padding: 1; }
    #import-box { width: 70; padding: 2 4; border: round $primary; margin: 2 4; height: auto; align-horizontal: center; }
    #status-msg { text-align: center; margin: 1 0; }
    DataTable { height: 1fr; margin-top: 1; }
    """

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="import-box"):
            yield Static("Import Transactions from CSV", classes="form-title")
            yield Label("Path to CSV file")
            yield Input(placeholder=r"C:\Users\You\Downloads\transactions.csv", id="inp-path")
            yield Static(
                "[dim]CSV must have columns: date, amount, type, category, description[/dim]",
                id="hint",
            )
            yield Static("", id="status-msg")
            yield Button("Upload & Import", id="btn-import", variant="success")
        yield DataTable(id="result-table", cursor_type="row")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#result-table", DataTable)
        table.add_columns("Row", "Status", "Details")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-import":
            path = self.query_one("#inp-path", Input).value.strip()
            if path:
                self.run_worker(self._do_import(path), exclusive=True)

    async def _do_import(self, file_path: str) -> None:
        status = self.query_one("#status-msg", Static)
        table = self.query_one("#result-table", DataTable)
        table.clear()
        status.update("[dim]Uploading...[/dim]")
        try:
            from pathlib import Path
            p = Path(file_path)
            if not p.exists():
                status.update(f"[red]File not found: {file_path}[/red]")
                return
            from cli.config import get_token, get_base_url
            with open(p, "rb") as f:
                r = httpx.post(
                    f"{get_base_url()}/import/csv/",
                    files={"csv_file": (p.name, f, "text/csv")},
                    headers={"Authorization": f"Bearer {get_token()}"},
                )
            r.raise_for_status()
            job_id = r.json()["job_id"]
            status.update("[dim]Processing... (polling every 2s)[/dim]")
            result = api_client.poll_task(f"import/{job_id}/", max_attempts=90)
            status.update(
                f"[green]Done — Inserted: {result['inserted_rows']}  "
                f"Skipped: {result['skipped_rows']}  "
                f"Failed: {result['failed_rows']}[/green]"
            )
            for row in result.get("result_detail", []):
                table.add_row(
                    str(row.get("row", "")),
                    row.get("status", ""),
                    str(row.get("errors", "") or ""),
                )
        except api_client.PollTimeoutError as e:
            status.update(f"[yellow]{e}[/yellow]")
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    def action_go_back(self) -> None:
        self.app.pop_screen()
