from sqlalchemy.orm import Session
from app.models.order import Orders, OrderSignature


def record_signature(db: Session, order: Orders, signature_url: str) -> int:
    """追加一条签署历史，并把 orders.signature_url 同步为最新版本。

    返回本次新增的版本号。
    """
    latest = (
        db.query(OrderSignature.version)
        .filter(OrderSignature.order_id == order.id)
        .order_by(OrderSignature.version.desc())
        .limit(1)
        .first()
    )
    version = (latest[0] if latest else 0) + 1
    db.add(OrderSignature(order_id=order.id, version=version, signature_url=signature_url))
    order.signature_url = signature_url
    db.flush()
    return version
