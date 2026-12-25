"""小红书下载器终端交互界面。

界面风格与抖音 / 快手下载器保持一致：启动横幅 + 编号菜单 + 简洁输入提示。
"""

from __future__ import annotations

from pathlib import Path
from re import compile
from typing import Any

from rich.console import Console
from rich.style import Style
from rich.text import Text, TextType

from ..application import XHS
from ..module import (
    ERROR,
    INFO,
    LICENCE,
    MASTER,
    PROJECT,
    PROMPT,
    REPOSITORY,
    ROOT,
    WARNING,
    Settings,
)
from ..translation import _

__all__ = ["TerminalUI"]


class ColorConsole(Console):
    """与快手 / 抖音下载器一致的彩色控制台。"""

    def print(
        self,
        *objects: Any,
        style: str | Style | None = None,
        highlight: bool | None = False,
        **kwargs,
    ) -> None:
        super().print(*objects, style=style or "bold bright_white", highlight=highlight, **kwargs)

    def input(
        self,
        prompt: TextType = "",
        style: str | Style | None = None,
        **kwargs,
    ) -> str:
        return super().input(Text(prompt, style=style or "bold turquoise2"), **kwargs)

    def info(self, message: str) -> None:
        self.print(message, style=f"bold {INFO}")

    def warning(self, message: str) -> None:
        self.print(message, style=f"bold {WARNING}")

    def error(self, message: str) -> None:
        self.print(message, style=f"bold {ERROR}")


def choose(
    title: str,
    options: tuple | list,
    console: ColorConsole,
) -> str:
    screen = f"{title}:\n"
    for index, option in enumerate(options, start=1):
        screen += f"{index: >2d}. {option}\n"
    return console.input(screen)


class TerminalUI:
    WIDTH = 50
    LINE = ">" * WIDTH
    ACCOUNT_ID = compile(r"^[0-9a-fA-F]{24}$")
    URL_PATTERN = compile(r"https?://\S+")
    PROFILE_ID_PATTERN = compile(r"/user/profile/([0-9a-zA-Z]+)")
    DEFAULT_ACCOUNT_FILE = "xhs_accounts.txt"

    def __init__(self):
        self.console = ColorConsole()
        self.settings = Settings()
        self.parameter: dict = self.settings.run()
        self.xhs: XHS | None = None
        self.running = True
        self._menu = ()

    async def __aenter__(self):
        await self._init_xhs()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        if self.xhs:
            await self.xhs.__aexit__(exc_type, exc_value, traceback)

    async def _init_xhs(self) -> None:
        self.parameter = self.settings.run()
        self.xhs = XHS(**self.parameter)
        await self.xhs.__aenter__()

    async def _reload_xhs(self) -> None:
        if self.xhs:
            await self.xhs.__aexit__(None, None, None)
        await self._init_xhs()

    async def run(self) -> None:
        self._welcome()
        while self.running:
            self._update_menu()
            value = choose(
                _("请选择 XHS-Downloader 功能"),
                [name for name, _ in self._menu],
                self.console,
            ).strip()
            if value.upper() in ("Q", "QUIT", "EXIT", "退出"):
                self.running = False
                break
            try:
                number = int(value) - 1
            except ValueError:
                continue
            if 0 <= number < len(self._menu):
                await self._menu[number][1]()

    def _welcome(self) -> None:
        self.console.print(self.LINE, style=MASTER)
        self.console.print()
        self.console.print(PROJECT.center(self.WIDTH), style=MASTER)
        self.console.print()
        self.console.print(self.LINE, style=MASTER)
        self.console.print()
        self.console.print(_("项目地址：{repo}").format(repo=REPOSITORY), style=MASTER)
        self.console.print(
            _("开源协议：{licence}").format(licence=LICENCE), style=MASTER
        )
        self.console.print()

    def _update_menu(self) -> None:
        record_state = _("启用") if self.parameter.get("download_record") else _("禁用")
        self._menu = (
            (_("下载单个作品"), self.detail_enquire),
            (_("下载账号主页全部作品"), self.user_enquire),
            (_("读取账号文件批量下载"), self.accounts_file_enquire),
            (_("设置小红书 Cookie（直接粘贴）"), self.input_cookie),
            (_("{}已下载作品自动跳过").format(record_state), self.toggle_record),
        )

    async def detail_enquire(self) -> None:
        prompt = _("请输入单个小红书作品链接（输入 Q 返回主菜单）：")
        while self.running:
            text = self.console.input(prompt).strip()
            if not text:
                continue
            if text.upper() == "Q":
                break
            has_note_link = any(
                pattern.search(text)
                for pattern in (
                    self.xhs.USER,
                    self.xhs.LINK_XHS,
                    self.xhs.SHARE,
                    self.xhs.SHORT,
                )
            )
            if not has_note_link and self.xhs.PROFILE.search(text):
                self.console.warning(_("该链接是账号主页，请使用第 2 项下载账号主页全部作品。"))
                continue
            try:
                links = await self.xhs.extract_links(text)
            except Exception as error:
                self.console.error(_("处理失败：{error}").format(error=error))
                continue
            if not links:
                self.console.warning(_("未识别到小红书作品链接！"))
                continue
            if len(links) > 1:
                self.console.warning(_("第 1 项仅支持下载单个作品，请只输入一个作品链接。"))
                continue
            try:
                await self.xhs.extract(
                    links[0],
                    download=True,
                    check_record=True,
                )
            except Exception as error:
                self.console.error(_("处理失败：{error}").format(error=error))

    async def user_enquire(self) -> None:
        prompt = _("请输入小红书账号主页链接（输入 Q 返回主菜单）：")
        while self.running:
            text = self.console.input(prompt).strip()
            if not text:
                continue
            if text.upper() == "Q":
                break
            try:
                await self.xhs.extract(
                    text,
                    download=True,
                    check_record=True,
                )
            except Exception as error:
                self.console.error(_("处理失败：{error}").format(error=error))

    @staticmethod
    def _project_root() -> Path:
        # apps/xiaohongshu -> 项目根目录
        return ROOT.parent.parent

    def _read_account_file(self, path: Path) -> list[str]:
        text = ""
        for encoding in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                text = path.read_text(encoding=encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            self.console.error(_("账号文件编码无法识别：{path}").format(path=path))
            return []
        accounts: list[str] = []
        seen: set[str] = set()
        for raw_line in text.splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue
            if self.URL_PATTERN.search(line):
                account = line
                profile_match = self.PROFILE_ID_PATTERN.search(line)
                key = profile_match.group(1) if profile_match else line
            else:
                token = line.split()[0]
                if not self.ACCOUNT_ID.match(token):
                    self.console.warning(
                        _("跳过无法识别的账号行：{line}").format(line=raw_line.strip())
                    )
                    continue
                account = f"https://www.xiaohongshu.com/user/profile/{token}"
                key = token
            if key in seen:
                continue
            seen.add(key)
            accounts.append(account)
        return accounts

    async def accounts_file_enquire(self) -> None:
        default_path = ROOT.joinpath(self.DEFAULT_ACCOUNT_FILE)
        raw = self.console.input(
            _("请输入账号文件路径（直接回车使用默认账号文件，输入 Q 返回主菜单）：")
        ).strip()
        if raw.upper() == "Q":
            return
        if not raw:
            path = default_path
        else:
            path = Path(raw.strip('"').strip("'")).expanduser()
            if not path.is_absolute():
                for base in (Path.cwd(), ROOT, self._project_root()):
                    candidate = base.joinpath(path)
                    if candidate.is_file():
                        path = candidate
                        break
        if not path.is_file():
            self.console.warning(
                _("账号文件不存在：{path}").format(path=path)
            )
            return
        accounts = self._read_account_file(path)
        if not accounts:
            self.console.warning(
                _("账号文件中没有可用的账号：{path}").format(path=path)
            )
            return
        self.console.info(
            _("已读取账号文件：{path}，共 {count} 个账号").format(
                path=path,
                count=len(accounts),
            )
        )
        success = 0
        failed = 0
        for index, account in enumerate(accounts, start=1):
            self.console.info(
                _("【{index}/{total}】开始处理账号：{account}").format(
                    index=index,
                    total=len(accounts),
                    account=account,
                )
            )
            try:
                result = await self.xhs.extract(
                    account,
                    download=True,
                    check_record=True,
                )
                if result:
                    success += 1
                else:
                    failed += 1
            except Exception as error:
                failed += 1
                self.console.error(_("处理失败：{error}").format(error=error))
        self.console.info(
            _("账号文件批量下载完成：成功 {success} 个，失败 {failed} 个").format(
                success=success,
                failed=failed,
            )
        )

    @staticmethod
    def _normalize_cookie_input(text: str) -> str:
        text = (text or "").strip().strip('"').strip("'")
        if text.lower().startswith("cookie:"):
            text = text.split(":", 1)[1].strip()
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "; ".join(lines).strip("; ")

    async def input_cookie(self) -> None:
        text = self.console.input(
            _("请粘贴浏览器 Cookie（直接回车读取剪贴板，输入 Q 取消）：")
        ).strip()
        if text.upper() == "Q":
            return
        if not text:
            try:
                from pyperclip import paste

                text = paste() or ""
            except Exception as error:
                self.console.error(_("读取剪贴板失败：{error}").format(error=error))
                return
        cookie = self._normalize_cookie_input(text)
        if not cookie or "=" not in cookie:
            self.console.warning(_("Cookie 格式无效，请复制完整的 Cookie 字符串！"))
            return
        if "web_session" not in cookie:
            self.console.warning(
                _(
                    "未检测到 web_session 字段，可能不是已登录的小红书网页版 Cookie；"
                    "已保存，但下载账号主页作品前请确认已登录。"
                )
            )
        data = self.settings.run()
        data["cookie"] = cookie
        self.settings.update(data)
        self.parameter = data
        await self._reload_xhs()
        self.console.info(
            _("Cookie 已保存到配置文件！现在可以下载账号主页全部作品。")
        )

    async def toggle_record(self) -> None:
        data = self.settings.run()
        data["download_record"] = not data.get("download_record", True)
        self.settings.update(data)
        self.parameter = data
        await self._reload_xhs()
        if data["download_record"]:
            self.console.info(
                _("已启用已下载作品自动跳过：下载成功的作品会记录作品 ID，再次处理时自动跳过。")
            )
        else:
            self.console.info(
                _("已禁用已下载作品自动跳过：重复处理作品时不会再自动跳过。")
            )
