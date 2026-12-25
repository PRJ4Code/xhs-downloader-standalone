# 小红书下载工具（独立版）

本目录是从 `TikXHSKuai` 中整理出来的小红书下载工具，基于开源项目 [XHS-Downloader](https://github.com/JoeanAmier/XHS-Downloader)（v2.9.0），仅保留小红书下载功能，并提供统一终端界面、旧版 GUI、TUI、API、MCP 与命令行模式。

## 功能特性

- 下载单个作品：图文、图集、视频、livePhoto（动图）
- 下载作品封面文件
- 下载账号主页全部作品（需配置已登录的网页版 Cookie）
- 读取账号文件批量下载多个博主主页作品
- 自动跳过已下载作品（`download_record` 开关）
- 作品文件完整性处理与断点续传
- 自定义图文下载格式、文件命名格式、作者归档、单作品文件夹
- 持久化保存作品信息（`txt` / `md`）
- 支持终端菜单、旧版 GUI、TUI、API、MCP、命令行多种运行方式
- 支持浏览器剪贴板读取与监听下载（非 Docker 环境）
- 支持用户脚本联动推送下载任务

## 风险提示与免责声明

- **账号主页批量下载存在风险**：批量下载账号下的全部图文和视频作品时，程序会较频繁地访问小红书接口，可能导致账号被限流、触发验证码、登录状态失效（浏览器账号被强制下线），甚至被平台限制或封禁；同时 Cookie 配置、保存与使用也可能带来账号安全风险。
- 请自行评估风险并合理设置下载并发数（`max_workers`）、每批作品数量（`batch_size`，上限 20）与批次间隔时间（`batch_pause`），避免高频请求。
- **使用本功能（包括配置 Cookie、批量下载账号下全部作品）所产生的一切后果由使用者自行承担，本项目的作者及贡献者不承担任何责任。** 完整免责声明请见 GUI「免责声明」页面。

## 为什么选择这个项目？

市面上常见的小红书下载工具，大多只能**粘贴一个作品链接，下一次单条图文/视频**；想搬空一个博主，只能一条一条复制，费时费力还容易漏。

**XHS-Downloader 独立版直接支持「整号批量下载」：**

- 🚀 **一个主页链接，下载账号全部作品**：输入 `https://www.xiaohongshu.com/user/profile/作者ID`，自动遍历该账号主页，把TA发过的所有**图文、图集、视频、livePhoto** 一次性打包下载，无需逐条复制链接
- 📚 **多账号批量处理**：支持账号清单文件（`xhs_accounts.txt`），一行一个博主，挂机即可批量采集多个账号的全部作品
- 🛡️ **内置风控保护**：批次限速（默认每批最多 20 条、批间暂停 60 秒）+ 下载并发默认 1，可自由调整，尽量避免高频请求触发限流或掉登录
- 🧩 **多种使用方式**：终端交互菜单、桌面 GUI（pywebview）、全屏 TUI、CLI、HTTP API、MCP、浏览器用户脚本联动，总有一种适合你
- 📦 **文件管理齐全**：自定义图文格式（JPEG/PNG/WEBP/HEIC/AUTO）、视频画质偏好、作者归档、单作品文件夹、文件命名规则、修改时间同步、封面/动图下载
- 🔁 **断点续传与去重**：下载记录数据库自动跳过已下载作品，支持从断点继续下载未完成文件
- 📝 **作品数据留档**：一键导出作品信息（TXT / Markdown），标题、作者、标签、互动数据、下载地址一并保存
- 💻 **开箱即用**：提供 Windows x64 可执行文件（Release 下载解压即运行），也支持 Python 3.12+ 源码运行

> 别人还在一条一条复制链接，你已经把一个账号的全部作品搬回家了。
>
> ⚠️ 整号批量下载请使用已登录的网页版 Cookie，并合理设置频率；批量下载存在被限流、强制下线甚至封禁的风险，后果由使用者自行承担，详见下方「风险提示与免责声明」。

## 环境要求

- Python >= 3.12
- 依赖见 `requirements.txt` / `pyproject.toml`

## 快速开始

### 方式一：双击启动（Windows）

双击 `start.bat` 即可启动终端菜单。`start.bat` 会优先使用项目内的 `.venv` 解释器，不存在时使用系统 `python`。

也可以带参数启动其他模式，例如：

```bat
start.bat GUI
start.bat TUI
start.bat API
```

### 方式二：命令行启动

```powershell
# 使用项目虚拟环境（推荐）
.venv\Scripts\python.exe main.py

# 或使用全局 Python
python main.py
```

首次使用如缺少依赖，可执行：

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

使用 `uv`：

```powershell
uv sync --no-dev
uv run main.py
```

## 默认终端菜单

直接运行 `main.py` 默认进入交互式终端菜单：

```
1. 下载单个作品
2. 下载账号主页全部作品
3. 读取账号文件批量下载
4. 设置小红书 Cookie（直接粘贴）
5. 启用/禁用已下载作品自动跳过
```

各菜单项说明：

- **下载单个作品**：输入单个作品链接或分享文本，程序自动提取链接并下载。输入 `Q` 返回主菜单；如果输入的是账号主页链接会提示改用第 2 项；一次只支持一个作品链接。
- **下载账号主页全部作品**：输入账号主页链接（支持分享文本），程序会遍历该账号主页并下载全部视频与图文作品。需要有效的登录 Cookie。
- **批量限速保护**：批量下载账号主页作品时按 `batch_size`（默认 20，最大 20）分批处理，每批完成后暂停 `batch_pause` 秒（默认 60 秒）再继续；下载文件并发数由 `max_workers` 控制（默认 1）。可在设置或配置文件中调整。
- **读取账号文件批量下载**：读取账号清单文本文件，逐个账号下载并输出成功/失败统计。直接回车使用项目根目录下的 `xhs_accounts.txt`，也可输入其他 txt 文件路径。
- **设置小红书 Cookie（直接粘贴）**：粘贴完整 Cookie 保存到配置文件；直接回车会尝试读取剪贴板；输入 `Q` 取消。支持自动去掉 `Cookie:` 前缀和多余换行引号。
- **启用/禁用已下载作品自动跳过**：切换 `download_record` 配置，启用后已成功下载的作品 ID 会被记录，再次处理时自动跳过。

## 账号文件批量下载

默认读取项目根目录下的 `xhs_accounts.txt`，每行填写一个博主账号，支持以下格式：

1. 账号主页链接：`https://www.xiaohongshu.com/user/profile/作者ID`
2. 包含账号主页链接的分享文本
3. 24 位纯作者 ID（程序会自动拼接为账号主页链接）

规则说明：

- 以 `#` 开头的行及行内 `#` 之后的内容视为注释，空行会被忽略
- 支持 `UTF-8-SIG`、`UTF-8`、`GB18030` 编码的文本文件
- 同一文件内重复账号会自动去重
- 无法识别的行会给出警告并跳过
- 批量处理结束后输出成功与失败数量统计

## Cookie 说明

- 下载账号主页全部作品需要小红书网页版登录状态，请在菜单第 4 项粘贴完整 Cookie（需包含 `web_session` 字段）。
- 未配置 Cookie 时，视频作品可能只能下载低分辨率文件；建议配置 Cookie 以获取更高画质（无需登录也可配置普通 Cookie）。
- Cookie 保存在 `Volume/settings.json` 中，请勿公开或提交到公开仓库。

### 如何找到 Cookie

> 前提：先在浏览器中正常登录小红书网页版（https://www.xiaohongshu.com）。

**方法一：从浏览器开发者工具的网络请求中复制（推荐，最完整）**

1. 用 Chrome / Edge 打开 https://www.xiaohongshu.com 并确认已登录。
2. 按 `F12` 打开开发者工具，切换到 **网络（Network）** 面板，勾选 **Fetch/XHR** 过滤。
3. 按 `F5` 刷新页面，在请求列表中点击任意一条发往 `xiaohongshu.com` 的请求（例如 `user/me`、`feed` 等）。
4. 在右侧 **标头（Headers）** → **请求标头（Request Headers）** 中找到 **`Cookie`** 一项，全选复制它的值。
5. 粘贴到程序中即可（保留 `name=value; name2=value2` 的原始格式，程序会自动处理 `Cookie:` 前缀与多余空白）。

**方法二：从 Application 面板逐个查看**

1. `F12` → **应用（Application）** → **存储（Storage）** → **Cookie** → `https://www.xiaohongshu.com`。
2. 在列表中找到 `web_session` 等字段，把各字段按 `name=value` 形式用分号拼接，例如：
   ```
   a1=xxxx; webId=xxxx; web_session=xxxx; ...
   ```
3. 复制拼接后的完整字符串粘贴到程序中。

**方法三：控制台快速获取（可能缺少 HttpOnly 字段）**

在已登录的小红书页面打开开发者工具 **控制台（Console）**，执行：

```js
document.cookie
```

注意：`web_session` 等关键登录字段是 HttpOnly 的，`document.cookie` **可能不包含**；如果复制后程序提示登录状态无效，请改用方法一或方法二。

**粘贴到程序的位置**

- 终端菜单：选择第 4 项「设置小红书 Cookie（直接粘贴）」并粘贴。
- GUI：程序设置 → 网络设置 → Cookie，保存配置。
- TUI：程序设置界面中的 Cookie 输入框。
- CLI / 配置文件：`--cookie "..."` 或 `Volume/settings.json` 中的 `cookie` 字段。

**注意**

- Cookie 等同于你的小红书登录凭证，**不要分享、截图或提交到任何公开仓库**。
- Cookie 会过期；若程序提示「登录状态无效或已过期」，重新按上述步骤复制一份即可。
- 批量下载账号主页作品存在被限流、强制下线甚至封禁的风险，请合理设置 `max_workers`、`batch_size`、`batch_pause`，后果由使用者自行承担。

![获取 Cookie 示意图](static/screenshot/获取Cookie示意图.png)

## 运行模式

| 模式 | 启动命令 | 说明 |
| --- | --- | --- |
| 终端菜单（默认） | `python main.py` | 编号交互式菜单 |
| 旧版图形界面 | `python main.py GUI` | 基于 pywebview 的桌面窗口 |
| TUI | `python main.py TUI` | 全屏终端界面（Textual） |
| API 服务 | `python main.py API` | FastAPI 服务，默认端口 5556 |
| MCP 服务 | `python main.py MCP` | MCP 服务，默认 streamable-http 端口 5556 |
| 生成鉴权令牌 | `python main.py TOKEN` | 输出当前 API/MCP 鉴权令牌 |
| 命令行模式 | `python main.py -u "链接"` | 适合脚本化调用，见下方说明 |

## 支持的链接

- `https://www.xiaohongshu.com/explore/作品ID?xsec_token=XXX`
- `https://www.xiaohongshu.com/discovery/item/作品ID?xsec_token=XXX`
- `https://www.rednote.com/discovery/item/作品ID?xsec_token=XXX`
- `https://www.xiaohongshu.com/user/profile/作者ID/作品ID?xsec_token=XXX`
- `https://www.rednote.com/user/profile/作者ID/作品ID?xsec_token=XXX`
- `https://www.xiaohongshu.com/user/profile/作者ID`（账号主页链接，下载该账号全部作品，需已登录 Cookie）
- `https://xhslink.com/分享码`
- `https://xhslink.cn/分享码`

命令行模式下可传入多个作品链接（使用引号包围、空格分隔），程序会自动提取有效链接；账号主页链接同样可用于下载该账号全部作品。

## 命令行模式

查看参数说明：

```powershell
python main.py -h
```

常用参数：

| 参数 | 缩写 | 说明 |
| --- | --- | --- |
| `--url` | `-u` | 作品链接或账号主页链接，多个链接用空格分隔 |
| `--index` | `-i` | 指定下载的图片序号，如 `"1 3 5"`，仅对图文/图集生效 |
| `--cookie` | `-ck` | 小红书网页版 Cookie |
| `--proxy` | `-p` | 网络代理 |
| `--proxy_download` | `-pd` | 下载文件时是否使用代理 |
| `--work_path` | `-wp` | 作品保存根路径 |
| `--folder_name` | `-fn` | 保存文件夹名称，默认 `Download` |
| `--name_format` | `-nf` | 文件命名格式 |
| `--image_format` | `-if` | 图文下载格式：`PNG` / `WEBP` / `JPEG` / `HEIC` / `AUTO` |
| `--video_preference` | `-vp` | 视频偏好：`resolution` / `bitrate` / `size` |
| `--album_download_mode` | `-adm` | 图集下载形式：`images` / `video` |
| `--download_record` | `-dr` | 是否记录下载历史并跳过已下载作品 |
| `--max_workers` | `-mw` | 下载文件的最大并发数，默认 `1` |
| `--batch_size` | `-bs` | 批量处理时每批最多作品数量，默认 `20`（上限 20） |
| `--batch_pause` | `-bp` | 批次之间暂停时间（秒），默认 `60` |
| `--folder_mode` | `-fm` | 每个作品文件存至单独文件夹 |
| `--author_archive` | `-aa` | 按作者分文件夹归档 |
| `--write_mtime` | `-wm` | 将文件修改时间设为作品发布时间 |
| `--note_format` | `-nfmt` | 作品信息保存格式：`txt` / `md` / `all` |
| `--update_settings` | `-us` | 将本次参数更新写入配置文件 |
| `--settings` | `-s` | 读取指定配置文件 |
| `--language` | `-l` | 语言：`zh_CN` / `en_US` |
| `--version` | `-v` | 查看版本 |

示例：

```powershell
# 下载单个作品
python main.py -u "https://www.xiaohongshu.com/explore/作品ID?xsec_token=XXX"

# 下载图集第 1、3、5 张图片
python main.py -u "作品链接" -i "1 3 5"

# 下载账号主页全部作品
python main.py -u "https://www.xiaohongshu.com/user/profile/作者ID"

# 指定参数并写入配置文件
python main.py -u "作品链接" --image_format WEBP --update_settings
```

说明：

- `bool` 类型参数支持 `true`、`false`、`1`、`0`、`yes`、`no`、`on`、`off`（不区分大小写）。
- 设置 `--index` 时不支持传入多个作品链接，即使传入多个也只处理首个链接。
- 从浏览器读取 Cookie 的功能已失效，请手动获取并粘贴 Cookie。

## 服务器模式

### 鉴权令牌

API 和 MCP 模式启动时会在终端输出鉴权令牌。令牌默认永久有效，与 `Volume/auth_secret.key` 文件绑定；如需更换令牌，删除该文件后重新启动程序会自动生成新密钥，旧令牌随即失效。

### API 模式

```powershell
python main.py API
```

- 默认监听 `0.0.0.0:5556`
- 接口文档：`http://127.0.0.1:5556/docs`、`http://127.0.0.1:5556/redoc`
- 业务接口：`POST /xhs/detail`
- 请求头需携带 `Authorization: Bearer <令牌>`，未携带或令牌无效返回 `403`

请求体（JSON）参数：

| 参数 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `url` | string | 是 | 小红书作品链接，不支持多链接 |
| `download` | bool | 否 | 是否下载作品文件 |
| `index` | list[int] | 否 | 指定图集图片序号，`download=false` 时不生效 |
| `cookie` | string | 否 | 请求使用的 Cookie |
| `proxy` | string | 否 | 请求使用的代理 |
| `check_record` | bool | 否 | 是否跳过已有下载记录的作品 |

示例：

```python
from curl_cffi.requests import post

server = "http://127.0.0.1:5556/xhs/detail"
data = {
    "url": "https://www.xiaohongshu.com/explore/作品ID?xsec_token=XXX",
    "download": True,
    "index": [1, 3],
}
headers = {"Authorization": "Bearer API模式启动时输出的鉴权令牌"}
response = post(server, json=data, headers=headers, timeout=10)
print(response.json())
```

### MCP 模式

```powershell
# 需先安装 fastmcp
pip install "fastmcp>=4.1.0"
python main.py MCP
```

默认以 `streamable-http` 方式启动，监听 `0.0.0.0:5556`，启动时输出鉴权令牌。提供两个工具：

- `get_detail_data`：输入作品链接，返回作品信息数据，不下载文件
- `download_detail`：输入作品链接，下载作品文件；可选 `index` 指定图片序号、`return_data` 决定是否返回作品数据

MCP 客户端配置示例（将令牌替换为实际值）：

```json
{
  "mcpServers": {
    "xhs-downloader": {
      "type": "streamable-http",
      "url": "http://127.0.0.1:5556/mcp",
      "headers": {
        "Authorization": "Bearer <鉴权令牌>"
      }
    }
  }
}
```

## 数据目录与配置

默认数据保存在项目根目录下的 `Volume/`：

| 路径 | 说明 |
| --- | --- |
| `Volume/Download` | 默认下载目录，按作者用户名建立子目录 |
| `Volume/settings.json` | 配置文件 |
| `Volume/ExploreID.db` | 已下载作品 ID 记录 |
| `Volume/ExploreData.db` | 作品信息数据（开启 `record_data` 时） |
| `Volume/MappingData.db` | 作者备注映射数据 |
| `Volume/Temp` | 临时文件目录 |
| `Volume/auth_secret.key` | API / MCP 鉴权密钥 |

常用配置项（可在 `Volume/settings.json` 或 GUI/TUI 设置中修改）：

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `work_path` | `""`（项目根目录） | 作品保存根路径 |
| `folder_name` | `Download` | 作品保存文件夹名 |
| `name_format` | `发布时间 作者昵称 作品标题` | 文件命名格式 |
| `cookie` | `""` | 小红书网页版 Cookie |
| `proxy` | `null` | 网络代理 |
| `proxy_download` | `false` | 下载文件是否使用代理 |
| `timeout` | `10` | 请求超时（秒） |
| `avg_delay` | `6.0` | 请求间隔均值（秒） |
| `max_retry` | `5` | 请求失败最大重试次数 |
| `record_data` | `false` | 是否保存作品信息数据 |
| `image_format` | `JPEG` | 图文下载格式 |
| `image_download` | `true` | 是否下载图文作品 |
| `video_download` | `true` | 是否下载视频作品 |
| `album_download_mode` | `images` | 图集下载形式：`images` / `video` |
| `cover_download` | `false` | 是否下载封面 |
| `live_download` | `false` | 是否下载 livePhoto 动图 |
| `video_preference` | `resolution` | 视频清晰度偏好：`resolution` / `bitrate` / `size` |
| `folder_mode` | `false` | 每个作品单独文件夹 |
| `author_archive` | `true` | 按作者归档 |
| `write_mtime` | `false` | 修改文件时间为发布时间 |
| `download_record` | `true` | 记录下载历史并跳过已下载作品 |
| `note_format` | `""` | 作品信息保存格式：`txt` / `md` / `all` |
| `language` | `zh_CN` | 界面语言：`zh_CN` / `en_US` |
| `script_server` | `false` | 是否开启用户脚本推送服务器 |

## 用户脚本

项目 `static/XHS-Downloader.js` 为 Tampermonkey 用户脚本，可用于提取作品、账号、收藏、点赞、专辑、搜索等页面的作品链接，并支持向主程序推送下载任务。

使用联动功能时：

1. 将 `Volume/settings.json` 中 `script_server` 设为 `true`
2. 保持程序运行（TUI、MCP、API 模式均支持）
3. 在用户脚本设置中填写鉴权令牌（`python main.py TOKEN` 或启动 API/MCP 时输出的令牌）
4. 在浏览器作品页通过脚本菜单选择“推送下载任务”

## 二次开发

可参考 `example.py`：

- `example()`：通过代码设置参数调用 `XHS` 类进行采集/下载
- `example_api()`：调用本地 API 服务
- `test()`：从剪贴板读取链接测试

## 风控与网页下线处理

小红书风控较严格，经常会出现网页下线、链接失效或接口返回异常的情况。常见表现包括：

- 浏览器打开作品链接提示“笔记暂不可见”“内容已失效”或要求重新登录
- 下载时接口返回空数据、`403`、风控验证或频繁失败
- 账号主页返回空列表、无法翻页或提示访问频繁
- 之前能下载的旧链接突然全部失败

常见原因与应对方式：

1. **链接过期**：作品链接和 `xsec_token` 具有时效性，请重新从小红书 App 或网页分享获取最新链接后再下载，不要长期使用旧链接。
2. **Cookie 失效或未登录**：重新获取网页版登录 Cookie，在菜单第 4 项粘贴保存（确认包含 `web_session`），或检查 `Volume/settings.json` 中的 `cookie` 是否已过期。
3. **请求过于频繁**：适当增大 `avg_delay`（例如 10～20 秒），保留合理重试次数 `max_retry`，分批下载账号作品，避免一次性批量跑大量账号。
4. **IP 被风控**：配置 `proxy` 更换出口 IP；如需代理下载文件，同时开启 `proxy_download`。
5. **重复处理**：保持 `download_record` 开启，自动跳过已下载作品，减少不必要的请求。
6. **被临时限制**：出现 403、验证码或频繁提示时，先暂停一段时间再尝试，不要连续快速重试。
7. **作品本身不可见**：作者删除、设为私密、仅粉丝可见或违规下架的作品同样会表现为下线，此类情况无法通过程序下载。

> 程序仅提供限速、重试与记录跳过等基础保护，无法绕过平台风控；请合理控制下载频率，仅用于个人学习研究。

## 其他说明

- 作品链接携带日期信息，旧链接可能被风控，建议使用最新获取的作品链接。
- 请求数据使用代理时可配置 `proxy`，下载文件使用代理还需开启 `proxy_download`。
- 从浏览器读取 Cookie 的功能已不可用，请手动获取 Cookie。
- 下载记录保存在 `Volume/ExploreID.db`，作品数据默认保存在 `Volume/ExploreData.db`。
- 程序内置请求延时机制以避免请求频率过高。
- 遇到账号主页下载 403/无数据时，请先检查 Cookie 是否已登录且包含 `web_session`。
- Android / iOS 平台不支持直接运行本项目程序。

## 声明与致谢

本项目基于 [JoeanAmier/XHS-Downloader](https://github.com/JoeanAmier/XHS-Downloader) 修改整理，遵循原项目开源协议（见 `LICENSE`）。本项目仅供学习与研究使用，请勿用于任何违法或商业用途，使用产生的后果由使用者自行承担。
