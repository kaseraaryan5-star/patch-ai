from datetime import datetime


def due_date(days):
    today = datetime.today()
    return today.add(days=days)
