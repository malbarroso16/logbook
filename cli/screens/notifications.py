from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header
from textual.containers import Horizontal
from cli import api_client


class NotificationsScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    NotificationsScreen { padding: 1; }
    #btn-row { height: 3; margin-bottom: 1; }
    #btn-row Button { width: 1fr; margin-right: 1; }
    DataTable { height: 1fr; }
    """

    _selected_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="btn-row"):
            yield Button("Refresh", id="btn-refresh", variant="primary")
            yield Button("Mark Selected Read", id="btn-read-one", variant="default")
            yield Button("Mark All Read", id="btn-read-all", variant="success")
        yield DataTable(id="notif-table", cursor_type="row")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#notif-table", DataTable)
        table.add_columns("Type", "Message", "Month", "Read")
        self.run_worker(self._fetch(), exclusive=True)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key:
            self._selected_id = str(event.row_key.value)

    async def _fetch(self) -> None:
        table = self.query_one("#notif-table", DataTable)
        table.clear()
        try:
            data = api_client.request("GET", "notifications/")
            for n in data:
                read_label = "✓" if n["is_read"] else "[yellow]●[/yellow]"
                table.add_row(n["type"], n["message"], n["month"][:7], read_label, key=n["id"])
        except Exception as e:
            table.add_row("Error", str(e), "", "")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-refresh":
            self.run_worker(self._fetch(), exclusive=True)
        elif event.button.id == "btn-read-one":
            if not self._selected_id:
                self.notify("Select a notification first.", severity="warning")
            else:
                self.run_worker(self._mark_one_read(self._selected_id), exclusive=True)
        elif event.button.id == "btn-read-all":
            self.run_worker(self._mark_all_read(), exclusive=True)

    async def _mark_one_read(self, notif_id: str) -> None:
        try:
            api_client.request("PATCH", f"notifications/{notif_id}/read/")
            await self._fetch()
        except Exception as e:
            self.notify(f"Error: {e}", severity="error")

    async def _mark_all_read(self) -> None:
        try:
            api_client.request("POST", "notifications/read-all")
            await self._fetch()
        except Exception:
            pass

    def action_go_back(self) -> None:
        self.app.pop_screen()
