"""Open a campaign's reference zip safely and find its logo files. Nothing in the archive is ever executed or opened by a program
other than the image reader: only image and video files are written out, with caps on size and count and a zip-slip check."""
from __future__ import annotations

import re
import zipfile
from pathlib import Path, PurePosixPath

from .core import AppError

MAX_ZIP_BYTES = 100 * 1024 ** 2         # the archive itself
MAX_UNPACKED = 300 * 1024 ** 2          # all files together, as the archive declares them
MAX_FILES = 200
MAX_RATIO = 200                         # declared size over packed size: a zip bomb is far above this
IMAGE = (".png", ".jpg", ".jpeg", ".webp")
VIDEO = (".mp4", ".mov", ".m4v", ".webm")
TONE_WORDS = re.compile(r"(?<![a-z])(black|white|dark|light|negative|positive|inverse|inverted|reversed|noir|blanc)(?![a-z])", re.I)   # not : "_BLACK_" has none


def extract(zip_path: Path, out_dir: Path) -> list[Path]:
    """Write the image and video files of the archive into `out_dir` (flat names) and return them. Refuses oversized or hostile archives."""
    if zip_path.stat().st_size > MAX_ZIP_BYTES:
        raise AppError("The reference zip is larger than 100 MB, so it was not opened.", "zip_too_big")
    try:
        archive = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        raise AppError("The reference file is not a zip archive.", "bad_zip") from None
    with archive:
        infos = [i for i in archive.infolist() if not i.is_dir()]
        if len(infos) > MAX_FILES:
            raise AppError(f"The reference zip holds more than {MAX_FILES} files, so it was not opened.", "zip_too_many")
        if sum(i.file_size for i in infos) > MAX_UNPACKED or any(i.file_size > MAX_RATIO * max(i.compress_size, 1) and i.file_size > 1 << 20 for i in infos):
            raise AppError("The reference zip unpacks to far more than it should, so it was not opened.", "zip_bomb")
        out_dir.mkdir(parents=True, exist_ok=True)
        root, written = out_dir.resolve(), []
        for info in infos:
            name = PurePosixPath(info.filename.replace("\\", "/"))
            if name.is_absolute() or ".." in name.parts or "__MACOSX" in name.parts or name.name.startswith("."):
                continue                              # zip-slip and metadata folders: skipped, never written
            if name.suffix.lower() not in IMAGE + VIDEO or info.flag_bits & 0x1:
                continue                              # only pictures and videos (encrypted entries cannot be read)
            target = (root / name.name).resolve()
            if root not in target.parents:
                continue
            with archive.open(info) as src, open(target, "wb") as dst:
                left = info.file_size
                while left > 0:
                    chunk = src.read(min(1 << 20, left))
                    if not chunk:
                        break
                    dst.write(chunk)
                    left -= len(chunk)
            written.append(target)
    return written


def base_name(path: Path) -> str:
    """The name of a logo without its tone word, date and copy marks: black and white versions of one logo share it."""
    stem = TONE_WORDS.sub(" ", path.stem.lower())
    stem = re.sub(r"(?<![a-z])(copy of|final|v\d+)(?![a-z])|\d{4,8}", " ", stem)
    return re.sub(r"[^a-z]+", " ", stem).strip()


def tone(path: Path) -> str:
    """'dark' or 'light': the mean brightness of the visible pixels of the logo (transparent pixels do not count). 'unknown' on failure."""
    try:
        from . import brand_assets

        info = brand_assets._stream_info(path)
        frames = brand_assets._frames(path, info, count=1, width=96)
        px = frames[0].reshape(-1, 4).astype(float)
        seen = px[px[:, 3] > 40]
        if len(seen) < 10:
            return "unknown"
        luma = (0.2126 * seen[:, 0] + 0.7152 * seen[:, 1] + 0.0722 * seen[:, 2]).mean()
        return "dark" if luma < 110 else "light" if luma > 150 else "unknown"
    except Exception:
        return "unknown"


def logo_groups(files: list[Path]) -> list[list[Path]]:
    """Candidate logos as groups of variants. Images whose name says logo (or, when none does, every image) are candidates; variants
    that differ only by a tone word are one group. Best group first (name says logo, then more variants)."""
    images = [f for f in files if f.suffix.lower() in IMAGE]
    named = [f for f in images if "logo" in f.stem.lower()]
    groups: dict[str, list[Path]] = {}
    for f in named or images:
        groups.setdefault(base_name(f), []).append(f)
    return sorted(groups.values(), key=lambda g: (-len(g), g[0].name))
