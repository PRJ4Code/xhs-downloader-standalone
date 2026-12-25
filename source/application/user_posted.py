"""获取小红书账号主页发布的全部作品链接。

小红书账号主页作品接口带有动态签名校验，并且需要登录状态才能查看他人主页作品。
这里复用项目已有的 Playwright 依赖，驱动本机浏览器打开账号主页，
拦截浏览器自身发出的 ``user_posted`` 接口响应，并自动滚动加载全部作品。
"""

from __future__ import annotations

import asyncio
import glob
import os
import re
import shutil
from pathlib import Path
from random import uniform
from typing import TYPE_CHECKING
from urllib.parse import parse_qs, quote, urlparse

from ..translation import _

if TYPE_CHECKING:
    from ..module import Manager

__all__ = ["UserPosted", "PlaywrightUnavailable"]

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/140.0.0.0 Safari/537.36"
)
NOTE_ID_PATTERN = re.compile(r"^[0-9a-fA-F]{24}$")
NOTE_PATH_PATTERN = re.compile(r"/(?:explore|discovery/item)/([0-9a-fA-F]{24})")
PROFILE_PATH_PATTERN = re.compile(r"/user/profile/([0-9a-zA-Z]+)")
LOGIN_COOKIE_NAMES = {
    "web_session",
    "sessionid",
    "galaxy_creator_session_id",
}
LOGIN_TEXT_MARKERS = (
    "登录即可查看",
    "登录后查看",
    "请先登录",
    "扫码登录",
)


class PlaywrightUnavailable(RuntimeError):
    """本机缺少 Playwright 或可用浏览器。"""


class UserPosted:
    """通过真实浏览器读取账号主页作品，返回带 xsec_token 的作品链接。"""

    API_MARKER = "/api/sns/web/v1/user_posted"
    MAX_SCROLL = 600
    IDLE_LIMIT = 4

    def __init__(self, manager: "Manager"):
        self.manager = manager
        self.print = manager.print
        self.timeout = max(getattr(manager, "timeout", 10), 10) * 1000
        self.proxy = getattr(manager, "proxy", None)
        # 翻页请求之间加入接近真实浏览行为的随机冷却时间，避免高频触发风控。
        base_delay = float(getattr(manager, "avg_delay", 6.0) or 6.0)
        self.page_delay = max(4.0, min(base_delay, 12.0))
        self.cookie_dict = self._load_cookie_dict()

    # ------------------------------------------------------------------ #
    # 浏览器与上下文
    # ------------------------------------------------------------------ #
    @staticmethod
    def find_browser_executables() -> list[str]:
        candidates: list[str] = []
        env_path = os.environ.get("XHS_BROWSER_EXECUTABLE")
        if env_path:
            candidates.append(env_path)

        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            candidates.extend(
                sorted(
                    glob.glob(
                        os.path.join(
                            local_app_data,
                            "ms-playwright",
                            "chromium-*",
                            "chrome-win",
                            "chrome.exe",
                        )
                    ),
                    reverse=True,
                )
            )
            candidates.extend(
                [
                    os.path.join(
                        local_app_data,
                        "Google",
                        "Chrome",
                        "Application",
                        "chrome.exe",
                    ),
                    os.path.join(
                        local_app_data,
                        "Microsoft",
                        "Edge",
                        "Application",
                        "msedge.exe",
                    ),
                ]
            )
        candidates.extend(
            [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            ]
        )
        for command in (
            "google-chrome",
            "google-chrome-stable",
            "chromium",
            "chromium-browser",
            "microsoft-edge",
        ):
            if path := shutil.which(command):
                candidates.append(path)
        result = []
        for path in candidates:
            if path and Path(path).is_file() and path not in result:
                result.append(path)
        return result

    @staticmethod
    def _require_playwright():
        try:
            from playwright.async_api import async_playwright
        except ImportError as error:
            raise PlaywrightUnavailable(
                _(
                    "缺少 playwright 依赖，请在项目根目录执行："
                    ".venv\\Scripts\\python -m pip install playwright"
                )
            ) from error
        return async_playwright

    async def _launch(self, playwright, headless: bool = True):
        args = [
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
        ]
        proxy = {"server": self.proxy} if self.proxy else None
        errors = []
        for executable in self.find_browser_executables():
            try:
                return await playwright.chromium.launch(
                    executable_path=executable,
                    headless=headless,
                    args=args,
                    proxy=proxy,
                )
            except Exception as error:
                errors.append(f"{executable}: {error}")
        try:
            return await playwright.chromium.launch(
                headless=headless,
                args=args,
                proxy=proxy,
            )
        except Exception as error:
            errors.append(str(error))
        raise PlaywrightUnavailable(
            _(
                "未找到可用于小红书网页的浏览器。请安装 Chrome / Edge，"
                "或执行：python -m playwright install chromium\n{errors}"
            ).format(errors="\n".join(errors[:2]))
        )

    async def _new_context(self, browser, headless: bool = True):
        kwargs = {
            "locale": "zh-CN",
            "user_agent": DEFAULT_USER_AGENT,
        }
        if headless:
            kwargs["viewport"] = {"width": 1366, "height": 900}
        context = await browser.new_context(**kwargs)
        if self.cookie_dict:
            cookies = []
            for name, value in self.cookie_dict.items():
                if not name or not value:
                    continue
                for domain in (".xiaohongshu.com", ".rednote.com"):
                    cookies.append(
                        {
                            "name": str(name),
                            "value": str(value),
                            "domain": domain,
                            "path": "/",
                        }
                    )
            if cookies:
                try:
                    await context.add_cookies(cookies)
                except Exception:
                    pass
        try:
            await context.add_init_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
            )
        except Exception:
            pass
        return context

    # ------------------------------------------------------------------ #
    # Cookie 与登录状态
    # ------------------------------------------------------------------ #
    @staticmethod
    def _parse_cookie_string(value: str) -> dict[str, str]:
        text = (value or "").strip().strip('"').strip("'")
        if text.lower().startswith("cookie:"):
            text = text.split(":", 1)[1]
        text = "; ".join(line.strip() for line in text.splitlines() if line.strip())
        result: dict[str, str] = {}
        for item in text.split(";"):
            item = item.strip()
            if not item or "=" not in item:
                continue
            name, value = item.split("=", 1)
            name = name.strip()
            if name:
                result[name] = value.strip()
        return result

    def _load_cookie_dict(self) -> dict[str, str]:
        raw = getattr(self.manager, "cookie", "") or ""
        cookies = self._parse_cookie_string(raw)
        if cookies:
            return cookies
        try:
            from http.cookies import SimpleCookie

            cookie = SimpleCookie()
            cookie.load(raw)
            return {key: morsel.value for key, morsel in cookie.items()}
        except Exception:
            return {}

    def _has_login_state(self) -> bool:
        return bool(set(self.cookie_dict) & LOGIN_COOKIE_NAMES)

    @staticmethod
    def _note_url(note_id: str, token: str | None) -> str:
        url = f"https://www.xiaohongshu.com/explore/{note_id}"
        if token:
            url += (
                f"?xsec_token={quote(token, safe='')}"
                "&xsec_source=pc_user"
            )
        return url

    @staticmethod
    def _parse_profile_url(url: str) -> tuple[str, str | None, str | None]:
        path = url if url.startswith("http") else f"https://{url}"
        parsed = urlparse(path)
        match = PROFILE_PATH_PATTERN.search(parsed.path)
        if not match:
            raise ValueError(f"无法解析小红书账号主页链接：{url}")
        query = parse_qs(parsed.query)
        token = query.get("xsec_token", [None])[0] or None
        source = query.get("xsec_source", [None])[0] or "pc_user"
        return match.group(1), token, source

    # ------------------------------------------------------------------ #
    # 响应与页面解析
    # ------------------------------------------------------------------ #
    @staticmethod
    def _iter_api_notes(payload: dict):
        data = payload.get("data")
        if not isinstance(data, dict):
            return []
        notes = data.get("notes") or data.get("items") or []
        result = []
        for item in notes:
            if not isinstance(item, dict):
                continue
            card = item.get("note_card") or item.get("noteCard") or item
            note_id = (
                item.get("note_id")
                or item.get("noteId")
                or item.get("id")
                or card.get("note_id")
                or card.get("noteId")
                or card.get("id")
            )
            token = (
                item.get("xsec_token")
                or item.get("xsecToken")
                or card.get("xsec_token")
                or card.get("xsecToken")
            )
            if note_id and NOTE_ID_PATTERN.match(str(note_id)):
                result.append({"note_id": str(note_id), "xsec_token": token})
        return result

    @staticmethod
    def _payload_has_more(payload: dict) -> bool:
        data = payload.get("data")
        if not isinstance(data, dict):
            return False
        value = data.get("has_more")
        if value is None:
            value = data.get("hasMore")
        return bool(value)

    @staticmethod
    def _payload_login_required(payload: dict) -> bool:
        code = payload.get("code")
        message = str(payload.get("msg") or payload.get("message") or "")
        return code == -101 or ("登录" in message and code not in (0, None))

    async def _collect_state_notes(self, page, items: dict) -> int:
        """从页面 SSR 状态中提取作品与 xsec_token。

        账号本人查看自己主页时，页面直接使用 SSR 数据渲染，不会调用
        ``user_posted`` 接口，而且 DOM 链接中不带 xsec_token，因此必须从
        ``window.__INITIAL_STATE__.user.notes`` 中读取完整数据。
        """

        added = 0
        try:
            notes = await page.evaluate(
                """() => {
                    const state = window.__INITIAL_STATE__;
                    if (!state || !state.user) return [];
                    const unwrap = (value, depth = 0) => {
                        if (!value || depth > 5) return value;
                        if (Array.isArray(value)) return value.map(item => unwrap(item, depth + 1));
                        if (typeof value === 'object' && value.__v_isRef) {
                            if ('_value' in value) return unwrap(value._value, depth + 1);
                            if ('_rawValue' in value) return unwrap(value._rawValue, depth + 1);
                        }
                        return value;
                    };
                    const result = [];
                    const seen = new Set();
                    const collect = (node, depth = 0) => {
                        if (!node || depth > 8 || result.length > 5000) return;
                        node = unwrap(node);
                        if (Array.isArray(node)) {
                            node.forEach(item => collect(item, depth + 1));
                            return;
                        }
                        if (typeof node !== 'object') return;
                        const card = node.noteCard || node.note_card;
                        const noteId = node.id || node.noteId || node.note_id
                            || (card && (card.noteId || card.note_id || card.id));
                        const token = node.xsecToken || node.xsec_token
                            || (card && (card.xsecToken || card.xsec_token));
                        if (noteId && /^[0-9a-fA-F]{24}$/.test(String(noteId)) && !seen.has(String(noteId))) {
                            seen.add(String(noteId));
                            result.push({note_id: String(noteId), xsec_token: token || null});
                        }
                        for (const key of ['notes', 'list', 'items', '_value', '_rawValue']) {
                            if (node && key in node) collect(node[key], depth + 1);
                        }
                    };
                    collect(state.user.notes);
                    return result;
                }"""
            )
        except Exception:
            return 0
        for note in notes or []:
            note_id = str(note.get("note_id") or "")
            token = note.get("xsec_token")
            if not note_id or not NOTE_ID_PATTERN.match(note_id):
                continue
            existing = items.get(note_id)
            if existing is None:
                items[note_id] = {"note_id": note_id, "xsec_token": token}
                added += 1
            elif token and not existing.get("xsec_token"):
                existing["xsec_token"] = token
        return added

    async def _get_posted_count(self, page) -> int:
        """读取账号主页显示的已发布作品总数，用于判断是否已加载完整。"""

        try:
            value = await page.evaluate(
                """() => {
                    const state = window.__INITIAL_STATE__;
                    if (!state || !state.user) return 0;
                    const unwrap = (value, depth = 0) => {
                        if (!value || depth > 5) return value;
                        if (Array.isArray(value)) return value.map(item => unwrap(item, depth + 1));
                        if (typeof value === 'object' && value.__v_isRef) {
                            if ('_value' in value) return unwrap(value._value, depth + 1);
                            if ('_rawValue' in value) return unwrap(value._rawValue, depth + 1);
                        }
                        return value;
                    };
                    const user = unwrap(state.user) || {};
                    const data = unwrap(user.userPageData) || {};
                    const count = data.posted ?? data.noteCount ?? data.notesCount ?? 0;
                    const number = Number(count);
                    return Number.isFinite(number) ? number : 0;
                }"""
            )
            return int(value or 0)
        except Exception:
            return 0

    async def _collect_dom_notes(self, page, items: dict) -> int:
        """从已渲染的作品卡片中补充作品链接，作为接口响应之外的兜底。"""

        added = 0
        try:
            links = await page.eval_on_selector_all(
                'a[href*="/explore/"], a[href*="/discovery/item/"]',
                "els => els.map(e => e.getAttribute('href')).filter(Boolean)",
            )
        except Exception:
            return 0
        for href in links:
            parsed = urlparse(href)
            match = NOTE_PATH_PATTERN.search(parsed.path)
            if not match:
                continue
            note_id = match.group(1)
            token = parse_qs(parsed.query).get("xsec_token", [None])[0]
            existing = items.get(note_id)
            if existing is not None:
                if token and not existing.get("xsec_token"):
                    existing["xsec_token"] = token
                continue
            # 没有 xsec_token 的作品链接无法获取详情数据，不再加入任务。
            if not token:
                continue
            items[note_id] = {"note_id": note_id, "xsec_token": token}
            added += 1
        return added

    async def fetch_user_notes(self, profile_url: str) -> dict:
        """获取账号主页的全部作品，返回状态和作品列表。"""

        result = {
            "status": "error",
            "items": [],
            "message": _("获取账号作品列表失败"),
        }
        try:
            user_id, xsec_token, xsec_source = self._parse_profile_url(profile_url)
        except ValueError as error:
            result["message"] = str(error)
            return result

        if not self._has_login_state():
            result["status"] = "login_required"
            result["message"] = _(
                "小红书账号主页作品需要登录后查看，请在设置中填写已登录的小红书网页版 Cookie（需包含 web_session）"
            )
            return result

        try:
            async_playwright = self._require_playwright()
        except PlaywrightUnavailable as error:
            result["message"] = str(error)
            return result

        url = f"https://www.xiaohongshu.com/user/profile/{user_id}"
        if xsec_token:
            url += (
                f"?xsec_token={quote(xsec_token, safe='')}"
                f"&xsec_source={quote(xsec_source or 'pc_user', safe='')}"
            )
        try:
            async with async_playwright() as playwright:
                browser = await self._launch(playwright, headless=True)
                try:
                    context = await self._new_context(browser, headless=True)
                    page = await context.new_page()

                    items: dict[str, dict] = {}
                    flags = {
                        "login_required": False,
                        "error": None,
                        "done": False,
                        "api_ok": False,
                    }
                    changed = asyncio.Event()
                    pending: list[asyncio.Task] = []

                    async def handle_response(response):
                        if self.API_MARKER not in response.url:
                            return
                        try:
                            payload = await response.json()
                        except Exception:
                            try:
                                from json import loads

                                payload = loads(await response.text())
                            except Exception:
                                payload = None
                        if not isinstance(payload, dict):
                            changed.set()
                            return
                        if self._payload_login_required(payload):
                            flags["login_required"] = True
                            changed.set()
                            return
                        if payload.get("code") not in (0, None) and not payload.get("success"):
                            flags["error"] = str(
                                payload.get("msg")
                                or payload.get("message")
                                or _("账号作品接口返回异常")
                            )
                            changed.set()
                            return
                        if payload.get("code") == 0 or payload.get("success"):
                            flags["api_ok"] = True
                        notes = self._iter_api_notes(payload)
                        for note in notes:
                            items.setdefault(note["note_id"], note)
                        if not self._payload_has_more(payload) and (
                            notes or flags["api_ok"]
                        ):
                            flags["done"] = True
                        changed.set()

                    def on_response(response):
                        if self.API_MARKER not in response.url:
                            return
                        pending.append(asyncio.create_task(handle_response(response)))

                    page.on("response", on_response)

                    async def flush_pending():
                        if pending:
                            tasks = list(pending)
                            pending.clear()
                            await asyncio.gather(*tasks, return_exceptions=True)

                    async def wait_changed(seconds: float) -> bool:
                        try:
                            await asyncio.wait_for(changed.wait(), timeout=seconds)
                            return True
                        except asyncio.TimeoutError:
                            return False

                    changed.clear()
                    navigation_error = None
                    try:
                        await page.goto(
                            url,
                            wait_until="domcontentloaded",
                            timeout=45000,
                        )
                    except Exception as error:
                        navigation_error = str(error)

                    await wait_changed(12)
                    await flush_pending()
                    await self._collect_state_notes(page, items)
                    await self._collect_dom_notes(page, items)
                    posted_count = await self._get_posted_count(page)
                    if posted_count and len(items) >= posted_count:
                        flags["done"] = True

                    # 未登录时页面会提示登录，提前结束避免无意义滚动。
                    if not items and not flags["login_required"]:
                        try:
                            body_text = await page.evaluate(
                                "document.body ? document.body.innerText.slice(0, 2000) : ''"
                            )
                        except Exception:
                            body_text = ""
                        if any(marker in body_text for marker in LOGIN_TEXT_MARKERS):
                            flags["login_required"] = True
                        elif "当前网络存在风险" in body_text:
                            flags["error"] = _("小红书触发安全验证，请稍后重试或更换网络")
                        elif flags["api_ok"] and not flags["done"]:
                            # 已成功得到空列表时无需继续滚动。
                            flags["done"] = True

                    idle = 0
                    scrolls = 0
                    while (
                        not flags["done"]
                        and not flags["login_required"]
                        and not flags["error"]
                        and not (
                            navigation_error
                            and not items
                            and not flags["api_ok"]
                        )
                        and scrolls < self.MAX_SCROLL
                    ):
                        changed.clear()
                        before = len(items)
                        try:
                            await page.evaluate(
                                "window.scrollTo(0, document.documentElement.scrollHeight)"
                            )
                        except Exception:
                            break
                        await wait_changed(2.5)
                        await flush_pending()
                        await self._collect_state_notes(page, items)
                        await self._collect_dom_notes(page, items)
                        posted_count = posted_count or await self._get_posted_count(page)
                        if posted_count and len(items) >= posted_count:
                            flags["done"] = True
                        if len(items) > before:
                            idle = 0
                        else:
                            idle += 1
                        scrolls += 1
                        if flags["done"] or flags["login_required"] or flags["error"]:
                            break
                        if idle >= self.IDLE_LIMIT:
                            break
                        # 每加载一页后随机等待一段时间再继续滚动，降低触发风控的概率。
                        await asyncio.sleep(
                            uniform(self.page_delay * 0.8, self.page_delay * 1.3)
                        )

                    await context.close()

                    if flags["login_required"]:
                        result["status"] = "login_required"
                        result["message"] = _(
                            "小红书登录状态无效或已过期，请重新填写已登录的小红书网页版 Cookie（需包含 web_session）"
                        )
                    elif flags["error"]:
                        result["status"] = "error"
                        result["message"] = _(
                            "获取账号作品列表失败：{error}"
                        ).format(error=flags["error"])
                    elif items:
                        result["status"] = "ok"
                        result["items"] = [
                            {
                                **item,
                                "url": self._note_url(
                                    item["note_id"],
                                    item.get("xsec_token"),
                                ),
                            }
                            for item in items.values()
                        ]
                        result["message"] = _(
                            "已获取账号全部作品，共 {count} 个"
                        ).format(count=len(result["items"]))
                    elif flags["api_ok"]:
                        result["status"] = "ok"
                        result["message"] = _("该账号没有可下载的作品")
                    elif navigation_error:
                        result["status"] = "error"
                        result["message"] = _(
                            "打开账号主页失败，请检查网络或 Cookie：{error}"
                        ).format(error=navigation_error)
                    else:
                        result["status"] = "error"
                        result["message"] = _(
                            "未获取到账号作品数据，请检查 Cookie 是否有效或稍后重试"
                        )
                finally:
                    await browser.close()
        except PlaywrightUnavailable as error:
            result["message"] = str(error)
        except Exception as error:
            result["message"] = _("浏览器获取账号作品失败：{error}").format(
                error=error
            )
        return result
