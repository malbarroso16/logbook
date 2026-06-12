import logging
from pathlib import Path

from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def generate_monthly_report(self, report_id: str):
    """Generate a PDF monthly report for a user."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from apps.reports.models import Report
    from apps.transactions.models import Transaction

    report = Report.objects.get(pk=report_id)
    report.status = Report.STATUS_PROCESSING
    report.celery_task_id = self.request.id
    report.save()

    try:
        transactions = (
            Transaction.objects.filter(
                user=report.user,
                date__year=report.month.year,
                date__month=report.month.month,
            )
            .select_related("category")
            .order_by("date")
        )

        reports_dir = Path(settings.REPORTS_DIR)
        reports_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{report.user.email.replace('@', '_')}_{report.month:%Y-%m}.pdf"
        filepath = str(reports_dir / filename)

        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []
        month_label = report.month.strftime("%B %Y")

        elements.append(Paragraph(f"Logbook Monthly Report — {month_label}", styles["Title"]))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(f"User: {report.user.email}", styles["Normal"]))
        elements.append(Spacer(1, 12))

        table_data = [["Date", "Category", "Type", "Amount (PHP)", "Notes"]]
        total_income = 0.0
        total_expense = 0.0
        for txn in transactions:
            table_data.append(
                [
                    txn.date.strftime("%Y-%m-%d"),
                    txn.category.name,
                    txn.type.title(),
                    f"P{float(txn.amount):,.2f}",
                    txn.notes or "",
                ]
            )
            if txn.type == "income":
                total_income += float(txn.amount)
            else:
                total_expense += float(txn.amount)

        table_data.append(["", "", "Total Income", f"P{total_income:,.2f}", ""])
        table_data.append(["", "", "Total Expenses", f"P{total_expense:,.2f}", ""])
        table_data.append(["", "", "Net", f"P{total_income - total_expense:,.2f}", ""])

        t = Table(table_data, repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                ]
            )
        )
        elements.append(t)
        doc.build(elements)

        report.status = Report.STATUS_COMPLETE
        report.file_path = filepath
        report.completed_at = timezone.now()
        report.save()

    except Exception as exc:
        logger.exception("Report generation failed for report_id=%s", report_id)
        report.status = Report.STATUS_FAILED
        report.error = str(exc)
        report.save()
        raise
