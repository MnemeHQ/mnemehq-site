from app.db.client import session


def monthly_totals(month: str):
    return session.execute("select sum(total) from orders where month = :m", {"m": month})
