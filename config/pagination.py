from rest_framework.pagination import CursorPagination


class StandardCursorPagination(CursorPagination):
    ordering = "-created_at"
    page_size = 20
