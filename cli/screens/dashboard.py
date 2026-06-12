from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Static
from textual.containers import Horizontal, Vertical, Center
from cli.config import load_config, clear_config


class DashboardScreen(Screen):
    """
    Main hub screen. Shown after login.
    Every feature of the app is reachable from here via a button.
    The user stays on this screen (or sub-screens) until they log out or press Q.
    """

    BINDINGS = [("q", "quit", "Quit"), ("escape", "quit", "Quit")]

    CSS = """
    DashboardScreen {
        background: $background;
    }
    #welcome {
        text-align: center;
        color: $primary;
        text-style: bold;
        padding: 1 0;
    }
    #menu-grid {
        layout: grid;
        grid-size: 3;
        grid-gutter: 1;
        padding: 1 4;
        height: auto;
    }
    Button {
        width: 100%;
        height: 5;
    }
    #btn-logout {
        margin-top: 1;
        width: 30;
    }
    #footer-hint {
        text-align: center;
        color: $text-muted;
        padding-bottom: 1;
    }
    """

    def compose(self) -> ComposeResult:
        cfg = load_config()
        email = cfg.get("email", "")
        yield Header(show_clock=True)
        yield Static(f"Logbook  —  {email}", id="welcome")
        with Vertical(id="menu-grid"):
            yield Button("Transactions", id="btn-txn", variant="primary")
            yield Button("Budgets", id="btn-budget", variant="primary")
            yield Button("Notifications", id="btn-notify", variant="primary")
            yield Button("Recurring", id="btn-recurring", variant="primary")
            yield Button("Analytics", id="btn-analytics", variant="primary")
            yield Button("Tags", id="btn-tags", variant="primary")
            yield Button("Reports", id="btn-reports", variant="primary")
            yield Button("Import CSV", id="btn-import", variant="primary")
            yield Button("Settings", id="btn-settings", variant="default")
        with Center():
            yield Button("Log Out", id="btn-logout", variant="warning")
        yield Static("Press [bold]Q[/bold] or [bold]Esc[/bold] to quit", id="footer-hint")
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        from cli.screens.transactions import TransactionsScreen
        from cli.screens.budgets import BudgetsScreen
        from cli.screens.notifications import NotificationsScreen
        from cli.screens.recurring import RecurringScreen
        from cli.screens.analytics import AnalyticsScreen
        from cli.screens.tags import TagsScreen
        from cli.screens.reports import ReportsScreen
        from cli.screens.imports import ImportScreen

        routes = {
            "btn-txn": TransactionsScreen,
            "btn-budget": BudgetsScreen,
            "btn-notify": NotificationsScreen,
            "btn-recurring": RecurringScreen,
            "btn-analytics": AnalyticsScreen,
            "btn-tags": TagsScreen,
            "btn-reports": ReportsScreen,
            "btn-import": ImportScreen,
        }
        if event.button.id in routes:
            self.app.push_screen(routes[event.button.id]())
        elif event.button.id == "btn-logout":
            clear_config()
            from cli.screens.login import LoginScreen
            self.app.switch_screen(LoginScreen())

    def action_quit(self) -> None:
        self.app.exit()
