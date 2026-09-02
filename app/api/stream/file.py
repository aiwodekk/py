from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.core.deps import get_current_user
from app.core.config import get_settings
from app.models.user import User
from app.schemas.common import Result
from app.utils.storage import validate_file, store_file, get_file_path, get_mime_type

settings = get_settings()
router = APIRouter()


class FallbackStaticFiles(StaticFiles):
    """文件以纯 MD5 名存储(无扩展名)。前端访问时可能自动拼接 .png/.jpg 等后缀，
    这里在磁盘上找不到原名时，去掉已知图片扩展名再找一次，实现 MD5 图片回显。
    """

    _IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")

    def lookup_path(self, path, stat_result=None):
        full, stat = super().lookup_path(path, stat_result)
        if stat:
            return full, stat
        for ext in self._IMAGE_EXTS:
            if path.endswith(ext):
                stripped = path[: -len(ext)]
                full2, stat2 = super().lookup_path(stripped, stat_result)
                if stat2:
                    return full2, stat2
        return full, stat


def mount_static(app):
    app.mount(
        "/files",
        FallbackStaticFiles(directory=settings.file_storage_path),
        name="static_files",
    )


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
    return FileResponse(path, media_type=get_mime_type(path.name))
