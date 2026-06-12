from .development import *  # noqa: F401, F403

# Override DB host for local pytest runs (outside Docker, where "db" doesn't resolve)
DATABASES["default"]["HOST"] = "127.0.0.1"  # noqa: F405

# Run Celery tasks synchronously in-process — no broker or result backend needed
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
