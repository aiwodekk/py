from datetime import datetime, timezone, timedelta

LOCAL_TZ = timezone(timedelta(hours=8), name="Asia/Shanghai")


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