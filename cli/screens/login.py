from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Input, Static
from textual.containers import Center, Middle, Vertical
import httpx
from cli.config import save_config, get_base_url


class LoginScreen(Screen):
    """
    Full-screen login form.
    Shown on startup when no token exists, and whenever a session expires.
    The user can switch between Login and Register modes via a button.
    """

    CSS = """
    LoginScreen {
        align: center middle;
    }
    #login-box {
        width: 60;
        height: auto;
        border: round $primary;
        padding: 2 4;
        background: $surface;
    }
    #title {
        text-align: center;
        text-style: bold;
        color: $primary;
        margin-bottom: 1;
    }
    #subtitle {
        text-align: center;
        color: $text-muted;
        margin-bottom: 2;
    }
    Input {
        margin-bottom: 1;
    }
    #error-msg {
        color: $error;
        text-align: center;
        height: 1;
        margin-bottom: 1;
    }
    #btn-submit {
        width: 100%;
        margin-bottom: 1;
    }
    #btn-switch {
        width: 100%;
    }
    """

    def __init__(self):
        super().__init__()
        self._mode = "login"  # "login" or "register"

    def compose(self) -> ComposeResult:
        with Center():
            with Middle():
                with Vertical(id="login-box"):
                    yield Static("Logbook", id="title")
                    yield Static("Personal Finance Tracker", id="subtitle")
                    yield Input(placeholder="Email address", id="email")
                    yield Input(placeholder="Password", password=True, id="password")
                    yield Static("", id="error-msg")
                    yield Button("Log In", variant="primary", id="btn-submit")
                    yield Button("Create an account instead", variant="default", id="btn-switch")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-switch":
            self._toggle_mode()
        elif event.button.id == "btn-submit":
            self._submit()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self._submit()

    def _toggle_mode(self) -> None:
        self._mode = "register" if self._mode == "login" else "login"
        submit_btn = self.query_one("#btn-submit", Button)
        switch_btn = self.query_one("#btn-switch", Button)
        if self._mode == "register":
            submit_btn.label = "Create Account"
            switch_btn.label = "Log in instead"
        else:
            submit_btn.label = "Log In"
            switch_btn.label = "Create an account instead"
        self.query_one("#error-msg", Static).update("")

    def _submit(self) -> None:
        email = self.query_one("#email", Input).value.strip()
        password = self.query_one("#password", Input).value
        error = self.query_one("#error-msg", Static)

        if not email or not password:
            error.update("Email and password are required.")
            return

        error.update("")
        self.run_worker(self._do_auth(email, password), exclusive=True)

    async def _do_auth(self, email: str, password: str) -> None:
        """Run the API call in a worker so the UI stays responsive."""
        base = get_base_url()
        error = self.query_one("#error-msg", Static)
        try:
            if self._mode == "login":
                r = httpx.post(f"{base}/auth/login", json={"email": email, "password": password})
            else:
                r = httpx.post(
                    f"{base}/auth/register",
                    json={"email": email, "password": password, "default_currency": "PHP"},
                )
            r.raise_for_status()
            data = r.json()
            save_config({
                "access": data["access"],
                "refresh": data["refresh"],
                "base_url": base,
                "email": email,
            })
            from cli.screens.dashboard import DashboardScreen
            self.app.switch_screen(DashboardScreen())
        except httpx.HTTPStatusError:
            msg = (
                "Invalid email or password."
                if self._mode == "login"
                else "Registration failed. Email may already be in use."
            )
            error.update(msg)
        except httpx.ConnectError:
            error.update("Cannot connect to API. Is Docker running?")
