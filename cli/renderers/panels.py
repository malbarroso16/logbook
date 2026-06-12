from rich.console import Console
from rich.panel import Panel

console = Console()


def notification_panel(n: dict) -> Panel:
    icon = "●" if not n.get("is_read") else "○"
    return Panel(
        f"{icon} {n.get('message', '')}\n[dim]{n.get('created_at', '')}[/dim]",
        title=f"[yellow]{n.get('type', '')}[/yellow]",
        border_style="yellow" if not n.get("is_read") else "dim",
    )


def summary_panel(data: dict) -> Panel:
    income = float(data.get("total_income", 0))
    expenses = float(data.get("total_expenses", 0))
    net = float(data.get("net", 0))
    nc = "green" if net >= 0 else "red"
    from_d = data.get("from", "")
    to_d = data.get("to", "")
    return Panel(
        f"[green]Income:   ₱{income:>14,.2f}[/green]\n"
        f"[red]Expenses: ₱{expenses:>14,.2f}[/red]\n"
        f"[{nc}]Net:      ₱{net:>14,.2f}[/{nc}]",
        title=f"Financial Summary  {from_d} → {to_d}",
        border_style="cyan",
    )
