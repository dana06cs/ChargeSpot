from datetime import datetime, timezone, timedelta

RIYADH_TZ = timezone(timedelta(hours=3))


def now_riyadh():
    return datetime.now(RIYADH_TZ).replace(tzinfo=None)