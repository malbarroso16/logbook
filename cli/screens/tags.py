from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Select, Static, TabbedContent, TabPane
from textual.containers import Horizontal, Vertical, ScrollableContainer
from cli import api_client


class TagsScreen(Screen):
    BINDINGS = [("escape", "go_back", "Back")]

    CSS = """
    TagsScreen { padding: 0 1; }
    DataTable { height: 1fr; }
    #action-row { height: 3; margin-top: 1; }
    #action-row Button { width: 1fr; margin: 0 1; }
    #form-box { width: 60; height: auto; padding: 2 4; border: round $primary; margin: 2 4; align-horizontal: center; }
    #form-box Label { margin-top: 1; }
    #form-box Input { margin-bottom: 1; }
    #form-box Select { margin-bottom: 1; }
    #status-msg { text-align: center; height: 1; margin: 1 0; }
    #edit-status-msg { text-align: center; height: 1; margin: 1 0; }
    #attach-status-msg { text-align: center; height: 1; margin: 1 0; }
    #detach-status-msg { text-align: center; height: 1; margin: 1 0; }
    #btn-row { layout: horizontal; height: 3; }
    #btn-row Button { width: 1fr; margin: 0 1; }
    """

    _selected_id: str | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent():
            with TabPane("My Tags", id="tab-list"):
                yield DataTable(id="tags-table", cursor_type="row")
                with Horizontal(id="action-row"):
                    yield Button("Refresh", id="btn-refresh")
                    yield Button("Edit Selected", id="btn-edit", variant="primary")
                    yield Button("Delete Selected", id="btn-delete", variant="error")
            with TabPane("Add Tag", id="tab-add"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("New Tag", classes="form-title")
                        yield Label("Tag name")
                        yield Input(placeholder="e.g. business, personal", id="inp-name")
                        yield Static("", id="status-msg")
                        yield Button("Create Tag", id="btn-save", variant="success")
            with TabPane("Edit Tag", id="tab-edit"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("Edit Tag", classes="form-title")
                        yield Label("New tag name")
                        yield Input(placeholder="e.g. business, personal", id="edit-name")
                        yield Static("", id="edit-status-msg")
                        with Horizontal(id="btn-row"):
                            yield Button("Update", id="btn-update", variant="success")
                            yield Button("Cancel", id="btn-cancel-edit")
            with TabPane("Attach Tag", id="tab-attach"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("Attach Tag to Object", classes="form-title")
                        yield Label("Tag ID (UUID)")
                        yield Input(placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", id="inp-tag-id")
                        yield Label("Object type")
                        yield Select(
                            [("Transaction", "transaction"), ("Budget", "budget")],
                            id="inp-object-type", value="transaction",
                        )
                        yield Label("Object ID (UUID)")
                        yield Input(placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", id="inp-object-id")
                        yield Static("", id="attach-status-msg")
                        yield Button("Attach Tag", id="btn-attach", variant="success")
            with TabPane("Detach Tag", id="tab-detach"):
                with ScrollableContainer():
                    with Vertical(id="form-box"):
                        yield Static("Detach Tag from Object", classes="form-title")
                        yield Label("Tag ID (UUID)")
                        yield Input(placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", id="inp-detach-tag-id")
                        yield Label("Object type")
                        yield Select(
                            [("Transaction", "transaction"), ("Budget", "budget")],
                            id="inp-detach-object-type", value="transaction",
                        )
                        yield Label("Object ID (UUID)")
                        yield Input(placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", id="inp-detach-object-id")
                        yield Static("", id="detach-status-msg")
                        yield Button("Detach Tag", id="btn-detach", variant="error")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#tags-table", DataTable)
        table.add_columns("Tag Name", "Created")
        self.run_worker(self._fetch_tags(), exclusive=True)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key:
            self._selected_id = str(event.row_key.value)

    async def _fetch_tags(self) -> None:
        table = self.query_one("#tags-table", DataTable)
        table.clear()
        try:
            data = api_client.request("GET", "tags/")
            for t in data.get("results", []):
                table.add_row(
                    t["name"],
                    str(t.get("created_at", ""))[:10],
                    key=t["id"],
                )
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            table.add_row("Error", str(e))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn = event.button.id
        if btn == "btn-refresh":
            self.run_worker(self._fetch_tags(), exclusive=True)
        elif btn == "btn-save":
            self.run_worker(self._save_tag(), exclusive=True)
        elif btn == "btn-edit":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._load_edit_form(self._selected_id), exclusive=True)
        elif btn == "btn-delete":
            if not self._selected_id:
                self.notify("Select a row first.", severity="warning")
            else:
                self.run_worker(self._delete_tag(self._selected_id), exclusive=True)
        elif btn == "btn-update":
            self.run_worker(self._do_update(), exclusive=True)
        elif btn == "btn-cancel-edit":
            self.query_one(TabbedContent).active = "tab-list"
        elif btn == "btn-attach":
            self.run_worker(self._attach_tag(), exclusive=True)
        elif btn == "btn-detach":
            self.run_worker(self._detach_tag(), exclusive=True)

    async def _save_tag(self) -> None:
        status = self.query_one("#status-msg", Static)
        name = self.query_one("#inp-name", Input).value.strip()
        if not name:
            status.update("[red]Tag name is required.[/red]")
            return
        try:
            api_client.request("POST", "tags/", json={"name": name})
            status.update("[green]Tag created.[/green]")
            await self._fetch_tags()
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    async def _load_edit_form(self, tag_id: str) -> None:
        try:
            tag = api_client.request("GET", f"tags/{tag_id}/")
            self.query_one("#edit-name", Input).value = tag["name"]
            self.query_one("#edit-status-msg", Static).update("")
            self.query_one(TabbedContent).active = "tab-edit"
        except Exception as e:
            self.notify(f"Could not load tag: {e}", severity="error")

    async def _do_update(self) -> None:
        if not self._selected_id:
            return
        status = self.query_one("#edit-status-msg", Static)
        name = self.query_one("#edit-name", Input).value.strip()
        if not name:
            status.update("[red]Tag name is required.[/red]")
            return
        status.update("[dim]Updating...[/dim]")
        try:
            api_client.request("PATCH", f"tags/{self._selected_id}/", json={"name": name})
            status.update("[green]Tag updated.[/green]")
            await self._fetch_tags()
            self.query_one(TabbedContent).active = "tab-list"
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    async def _delete_tag(self, tag_id: str) -> None:
        try:
            api_client.request("DELETE", f"tags/{tag_id}/")
            self.notify("Tag deleted.")
            self._selected_id = None
            await self._fetch_tags()
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            self.notify(f"Error: {e}", severity="error")

    async def _attach_tag(self) -> None:
        status = self.query_one("#attach-status-msg", Static)
        tag_id = self.query_one("#inp-tag-id", Input).value.strip()
        object_type = self.query_one("#inp-object-type", Select).value
        object_id = self.query_one("#inp-object-id", Input).value.strip()
        if not all([tag_id, object_id]):
            status.update("[red]Tag ID and Object ID are required.[/red]")
            return
        try:
            api_client.request("POST", f"tags/{tag_id}/attach/", json={
                "content_type": object_type,
                "object_id": object_id,
            })
            status.update("[green]Tag attached.[/green]")
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    async def _detach_tag(self) -> None:
        status = self.query_one("#detach-status-msg", Static)
        tag_id = self.query_one("#inp-detach-tag-id", Input).value.strip()
        object_type = self.query_one("#inp-detach-object-type", Select).value
        object_id = self.query_one("#inp-detach-object-id", Input).value.strip()
        if not all([tag_id, object_id]):
            status.update("[red]Tag ID and Object ID are required.[/red]")
            return
        try:
            api_client.request("DELETE", f"tags/{tag_id}/detach/", json={
                "content_type": object_type,
                "object_id": object_id,
            })
            status.update("[green]Tag detached.[/green]")
        except api_client.NotAuthenticatedError:
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())
        except Exception as e:
            status.update(f"[red]{e}[/red]")

    def action_go_back(self) -> None:
        self.app.pop_screen()
