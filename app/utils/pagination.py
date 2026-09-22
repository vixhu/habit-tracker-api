from math import ceil


def page_window(page: int | None, limit: int | None):
    if page is None:
        return None

    page = max(int(page), 1)
    limit = min(max(int(limit or 20), 1), 100)
    return page, limit, (page - 1) * limit


def page_meta(page: int, limit: int, total: int):
    return {
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": ceil(total / limit) if total else 0,
    }
