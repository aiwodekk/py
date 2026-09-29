from datetime import datetime, timezone, timedelta

LOCAL_TZ = timezone(timedelta(hours=8), name="Asia/Shanghai")

# 这些表的时间列由前端按北京时间墙上时钟直接写入，数据库里存的就是本地时间，
# 不能再按 UTC 解释，否则读出来会凭空多 8 小时。
LOCAL_NAIVE_TABLES = {"course_rule"}


def to_local(value):
    """将数据库时间(统一视为 UTC)转换为北京时间 naive datetime，用于 Excel 等格式化输出。"""
    if value is None or not isinstance(value, datetime):
        return value
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(LOCAL_TZ).replace(tzinfo=None)


def to_local_iso(value):
    """将数据库时间(统一视为 UTC)转换为北京时间 ISO 字符串带 +08:00 时区偏移。"""
    if not isinstance(value, datetime):
        return value
    value = to_local(value)
    return value.isoformat()


def as_stored_iso(value):
    """按数据库中存的值原样输出 ISO 字符串，不做任何时区转换。"""
    if not isinstance(value, datetime):
        return value
    return value.isoformat()


def as_local(value):
    """把本地墙上时钟的 naive datetime 视为北京时间，用于与 now() 比较。"""
    if value is None or not isinstance(value, datetime):
        return value
    if value.tzinfo is None:
        return value.replace(tzinfo=LOCAL_TZ)
    return value.astimezone(LOCAL_TZ)
