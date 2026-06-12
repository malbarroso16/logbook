from django.core.management.base import BaseCommand

from apps.transactions.models import Category

SYSTEM_CATEGORIES = [
    ("Housing", "expense", "#EF4444"),
    ("Groceries", "expense", "#F97316"),
    ("Transport", "expense", "#EAB308"),
    ("Utilities", "expense", "#3B82F6"),
    ("Dining", "expense", "#EC4899"),
    ("Healthcare", "expense", "#8B5CF6"),
    ("Entertainment", "expense", "#06B6D4"),
    ("Clothing", "expense", "#F59E0B"),
    ("Salary", "income", "#22C55E"),
    ("Freelance", "income", "#10B981"),
    ("Investment", "income", "#6366F1"),
]


class Command(BaseCommand):
    help = "Seed default system-wide categories (user=NULL). Safe to re-run."

    def handle(self, *args, **options):
        created = 0
        for name, cat_type, color in SYSTEM_CATEGORIES:
            _, was_created = Category.objects.get_or_create(
                user=None,
                name=name,
                defaults={"type": cat_type, "color": color},
            )
            if was_created:
                created += 1
        self.stdout.write(self.style.SUCCESS(f"Seeded {created} new system categories."))
