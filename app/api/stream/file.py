from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from app.core.deps import get_current_user
from app.core.config import get_settings
from app.models.user import User
from app.schemas.common import Result
from app.utils.storage import validate_file, store_file, get_file_path, get_mime_type

settings = get_settings()
router = APIRouter()


def mount_static(app):
    app.mount("/files", StaticFiles(directory=settings.file_storage_path), name="static_files")


@router.post("/uploadImage", response_model=Result)
async def upload_image(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    content = await file.read()
    filename = file.filename or "unknown"
    err = validate_file(filename, len(content))
    if err:
        return Result.error(400, err)
    md5 = store_file(content, filename)
    url = f"/files/{md5}"
    return Result.success("存储成功", url)


@router.get("/getImage")
async def get_image(url: str):
    path = get_file_path(url)
    if path is None:
        return Result.error(404, "文件不存在")
    return RedirectResponse(url=f"/files/{url}")
