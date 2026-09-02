import hashlib
import pathlib
import posixpath
from typing import Optional

from app.core.config import get_settings

settings = get_settings()

SUPPORTED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

MIME_MAP = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
}


def _ensure_storage_dir() -> pathlib.Path:
    path = pathlib.Path(settings.file_storage_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def validate_file(filename: Optional[str], size: int) -> Optional[str]:
    if not filename or size <= 0:
        return "文件不能为空"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED_EXTENSIONS:
        return "不支持的文件类型"
    if size > settings.FILE_SIZE_LIMIT_MB * 1024 * 1024:
        return "文件过大"
    return None


def store_file(file_bytes: bytes, original_filename: str) -> str:
    storage_dir = _ensure_storage_dir()
    md5 = hashlib.md5(file_bytes).hexdigest()
    store_path = storage_dir / md5
    while store_path.exists():
        if store_path.stat().st_size == len(file_bytes):
            return md5
        md5 = hashlib.md5(store_path.name.encode("utf-8")).hexdigest()
        store_path = storage_dir / md5
    store_path.write_bytes(file_bytes)
    return md5


def get_file_path(filename: str) -> Optional[pathlib.Path]:
    """前端可能传入 `/files/xxx`、`files/xxx` 或纯 `xxx`，统一取 basename 再查找。"""
    if not filename:
        return None
    name = posixpath.basename(filename.replace("\\", "/"))
    if not name or name in (".", ".."):
        return None
    storage_dir = _ensure_storage_dir()
    path = storage_dir / name
    if path.exists() and path.is_file():
        return path
    return None


def get_mime_type(filename: str) -> str:
    """根据文件名判断 MIME 类型。
    存储的文件以纯 MD5 命名(无扩展名)，因此始终返回 image/jpeg，
    与 Java 原版行为一致——系统仅存储图片，默认当作 jpeg 处理。
    若传入含扩展名的原始文件名，会优先匹配对应类型。
    """
    if "." in filename:
        ext = filename.rsplit(".", 1)[-1].lower()
        if ext in MIME_MAP:
            return MIME_MAP[ext]
    return "image/jpeg"
