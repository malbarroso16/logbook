from textual.app import App
from cli.config import get_token


class LogbookApp(App):
    """
    Root Textual application.
    On startup, checks for a stored JWT token.
    - Token found → show Dashboard.
    - No token    → show Login screen.
    The app runs continuously until the user quits with Q or Ctrl+C.
    """

    TITLE = "Logbook"
    SUB_TITLE = "Personal Finance Tracker"

    CSS = """
    Screen {
        background: $background;
    }
    .form-title {
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
        text-align: center;
    }
    """

    def on_mount(self) -> None:
        if get_token():
            from cli.screens.dashboard import DashboardScreen
            self.push_screen(DashboardScreen())
        else:
            from cli.screens.login import LoginScreen
            self.push_screen(LoginScreen())
