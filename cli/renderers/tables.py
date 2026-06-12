from rich.console import Console
from rich.table import Table

console = Console()


def transactions_table(transactions: list[dict]) -> Table:
    t = Table(title="Transactions", show_lines=True)
    t.add_column("ID", style="dim", width=8)
    t.add_column("Date")
    t.add_column("Type")
    t.add_column("Category")
    t.add_column("Amount", justify="right")
    t.add_column("Notes")
    for tx in transactions:
        amount = float(tx.get("amount", 0))
        color = "green" if tx.get("type") == "income" else "red"
        t.add_row(
            str(tx.get("id", ""))[:8],
            tx.get("date", ""),
            f"[{color}]{tx.get('type', '')}[/{color}]",
            str(tx.get("category", "")),
            f"[{color}]₱{amount:,.2f}[/{color}]",
            tx.get("notes", "") or "",
        )
    return t


def budgets_table(budgets: list[dict]) -> Table:
    t = Table(title="Budgets", show_lines=True)
    t.add_column("Category")
    t.add_column("Month")
    t.add_column("Limit", justify="right")
    t.add_column("Spent", justify="right")
    t.add_column("Remaining", justify="right")
    t.add_column("Used %", justify="right")
    for b in budgets:
        pct = float(b.get("utilisation_pct", 0))
        color = "red" if pct >= 100 else "yellow" if pct >= 80 else "green"
        t.add_row(
            str(b.get("category", "")),
            b.get("month", ""),
            f"₱{float(b.get('limit_amount', 0)):,.2f}",
            f"₱{float(b.get('spent', 0)):,.2f}",
            f"₱{float(b.get('remaining', 0)):,.2f}",
            f"[{color}]{pct:.1f}%[/{color}]",
        )
    return t


def recurring_table(schedules: list[dict]) -> Table:
    t = Table(title="Recurring Schedules")
    t.add_column("ID", style="dim", width=8)
    t.add_column("Category")
    t.add_column("Amount", justify="right")
    t.add_column("Type")
    t.add_column("Frequency")
    t.add_column("Next Due")
    for s in schedules:
        t.add_row(
            str(s.get("id", ""))[:8],
            str(s.get("category", "")),
            f"₱{float(s.get('amount', 0)):,.2f}",
            s.get("type", ""),
            s.get("frequency", ""),
            s.get("next_due_date", ""),
        )
    return t


def analytics_bar_chart(results: list[dict], key: str, label: str) -> None:
    if not results:
        console.print("[dim]No data.[/dim]")
        return
    max_val = max(float(r["total"]) for r in results) or 1
    bar_width = 30
    for r in results:
        val = float(r["total"])
        filled = int(val / max_val * bar_width)
        bar = "█" * filled + "░" * (bar_width - filled)
        console.print(f"  {r[key]:<20} {bar} ₱{val:>12,.2f}")


def tags_table(tags: list[dict]) -> Table:
    t = Table(title="Tags")
    t.add_column("ID", style="dim", width=8)
    t.add_column("Name")
    t.add_column("Created")
    for tag in tags:
        t.add_row(
            str(tag.get("id", ""))[:8],
            tag.get("name", ""),
            tag.get("created_at", "")[:10],
        )
    return t


def reports_table(reports: list[dict]) -> Table:
    t = Table(title="Reports")
    t.add_column("ID", style="dim", width=8)
    t.add_column("Month")
    t.add_column("Status")
    t.add_column("Created")
    for r in reports:
        status = r.get("status", "")
        color = "green" if status == "complete" else "yellow" if status == "pending" else "red"
        t.add_row(
            str(r.get("id", ""))[:8],
            r.get("month", ""),
            f"[{color}]{status}[/{color}]",
            r.get("created_at", "")[:10],
        )
    return t
