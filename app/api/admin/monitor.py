from fastapi import APIRouter, Depends
from app.core.deps import require_roles
from app.core.monitor import metrics
from app.models.user import User, UserRole
from app.schemas.common import Result

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value))])


@router.get("/stats", response_model=Result)
def get_stats(current_user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value))):
    return Result.success("查询成功", metrics.get_stats())


@router.post("/reset", response_model=Result)
def reset_stats(current_user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value))):
    metrics.reset()
    return Result.success("已重置", {"operator": current_user.username})
