#!/usr/bin/env python3
"""一键构建 Windows 可执行文件并打包发布 zip。

用法（在项目根目录，使用项目虚拟环境）：
    .venv\\Scripts\\python.exe scripts\\build_release.py
    .venv\\Scripts\\python.exe scripts\\build_release.py --skip-build   # 仅重新压缩已有 dist
    .venv\\Scripts\\python.exe scripts\\build_release.py --install     # 缺少 PyInstaller 时自动安装

产物：
    dist\\XHS-Downloader\
        XHS-Downloader.exe   <- 位于最外层，解压即可见
        runtime\\            <- Python 依赖与运行时
        static\\             <- GUI 页面、样式、图标
        locale\\             <- 多语言翻译
    dist\\XHS-Downloader-v<version>-windows-x64.zip  （zip 根目录即上述内容，无多余套壳目录）
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_NAME = "XHS-Downloader"
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
APP_DIR = DIST_DIR / APP_NAME


def load_version() -> str:
    with open(ROOT / "pyproject.toml", "rb") as f:
        return tomllib.load(f)["project"]["version"]


def ensure_pyinstaller(install: bool) -> None:
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        if not install:
            sys.exit(
                "未安装 PyInstaller。请先执行：\n"
                f"  {sys.executable} -m pip install pyinstaller\n"
                "或加 --install 参数自动安装。"
            )
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])


def build() -> None:
    shutil.rmtree(APP_DIR, ignore_errors=True)
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        # 依赖与数据都放在 exe 同级目录，程序按 sys.executable 所在目录查找 static/locale
        # 依赖统一放进 runtime/，让 zip 根目录只剩 exe 与少量资源目录
        "--contents-directory",
        "runtime",
        "--name",
        APP_NAME,
        "--icon",
        str(ROOT / "static" / f"{APP_NAME}.ico"),
        "--collect-all",
        "webview",
        "--collect-all",
        "textual",
        "--collect-all",
        "curl_cffi",
        "--collect-all",
        "uvicorn",
        "--collect-all",
        "fastapi",
        "--hidden-import",
        "source",
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(BUILD_DIR / "pyinstaller"),
        "--specpath",
        str(BUILD_DIR),
        str(ROOT / "main.py"),
    ]
    subprocess.check_call(cmd, cwd=ROOT)


def copy_resources() -> None:
    """把程序运行时需要的 static/locale 放到 exe 同级目录。

    程序在 frozen 模式下以 exe 所在目录作为 ROOT 查找 static、locale，
    因此不能只放进 PyInstaller 的 runtime 内容目录。
    """
    static_dst = APP_DIR / "static"
    shutil.rmtree(static_dst, ignore_errors=True)
    (static_dst / "GUI").parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "static" / "GUI", static_dst / "GUI")
    for name in (f"{APP_NAME}.ico", f"{APP_NAME}.tcss"):
        shutil.copy2(ROOT / "static" / name, static_dst / name)
    locale_dst = APP_DIR / "locale"
    shutil.rmtree(locale_dst, ignore_errors=True)
    shutil.copytree(ROOT / "locale", locale_dst)


def make_zip(version: str) -> Path:
    # 清理构建/测试时生成的用户数据，确保不把个人配置打进发布包
    shutil.rmtree(APP_DIR / "Volume", ignore_errors=True)
    out = DIST_DIR / f"{APP_NAME}-v{version}-windows-x64.zip"
    if out.exists():
        out.unlink()
    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for dirpath, dirnames, filenames in os.walk(APP_DIR):
            dirnames.sort()
            filenames.sort()
            for name in filenames:
                full = Path(dirpath) / name
                arc = full.relative_to(APP_DIR)
                zf.write(full, arc.as_posix())
                count += 1
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    print(f"\n打包完成：{out}")
    print(f"文件数：{count}")
    print(f"大小：{out.stat().st_size / 1024 / 1024:.1f} MB")
    print(f"SHA256：{digest}")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="构建并打包 XHS-Downloader 发布包")
    parser.add_argument("--skip-build", action="store_true", help="跳过 PyInstaller，仅重新压缩 dist 目录")
    parser.add_argument("--install", action="store_true", help="缺少 PyInstaller 时自动安装")
    args = parser.parse_args()

    version = load_version()
    if not args.skip_build:
        ensure_pyinstaller(args.install)
        build()
    if not (APP_DIR / f"{APP_NAME}.exe").is_file():
        sys.exit(f"未找到构建产物：{APP_DIR / (APP_NAME + '.exe')}")
    copy_resources()
    make_zip(version)


if __name__ == "__main__":
    main()
