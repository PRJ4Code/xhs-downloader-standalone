# XHS-Downloader (Standalone Edition)

This directory is a standalone Xiaohongshu (RedNote) downloader extracted from `TikXHSKuai`, based on the open-source project [XHS-Downloader](https://github.com/JoeanAmier/XHS-Downloader) (v2.9.0). It keeps only the Xiaohongshu download functionality and provides a unified terminal interface, a legacy GUI, TUI, API, MCP, and CLI modes.

## Features

- Download single works: images, albums, videos, livePhoto
- Download work cover images
- Download all works from an author's profile page (requires a logged-in web Cookie)
- Batch download multiple profiles from an account list file
- Automatically skip already-downloaded works (`download_record` toggle)
- File integrity handling and resumable downloads
- Customizable image format, file naming format, author archive, and per-work folders
- Persist work metadata (`txt` / `md`)
- Multiple run modes: terminal menu, legacy GUI, TUI, API, MCP, CLI
- Clipboard reading and clipboard monitoring download (non-Docker environments)
- Userscript integration for pushing download tasks

## Why choose this project?

Most Xiaohongshu downloaders on the market only let you **paste one work link and download a single note** at a time. Archiving a whole creator means copying links one by one - slow, tedious and easy to miss something.

**XHS-Downloader Standalone supports whole-profile batch downloading out of the box:**

- 🚀 **One profile link, the entire account**: paste `https://www.xiaohongshu.com/user/profile/AUTHOR_ID` and it walks the profile to download **all images, albums, videos and live photos** published by that account in one go - no more copying links one by one
- 📚 **Multi-account batch mode**: feed it an account list (`xhs_accounts.txt`), one creator per line, and let it archive all of their works unattended
- 🛡️ **Built-in risk-control protection**: batch rate limiting (default max 20 works per batch and a 60 s pause between batches) plus download concurrency 1 by default, all configurable, to avoid triggering rate limits or forced logout
- 🧩 **Many ways to run**: terminal menu, desktop GUI (pywebview), full-screen TUI, CLI, HTTP API, MCP, and browser userscript integration
- 📦 **Complete file management**: image formats (JPEG/PNG/WEBP/HEIC/AUTO), video quality preference, author archiving, per-work folders, naming rules, mtime sync, cover/live-photo downloads
- 🔁 **Resume and dedupe**: download-history database skips already downloaded works and unfinished files resume from where they stopped
- 📝 **Metadata export**: save work info as TXT / Markdown with title, author, tags, engagement data and download URLs
- 💻 **Ready to run**: Windows x64 executable available in Releases (extract and run), or run from source with Python 3.12+

> While others are still copying links one by one, you can already archive an entire creator's catalogue.
>
> ⚠️ Whole-profile batch downloading requires a logged-in web Cookie; tune the request rate carefully. Batch downloading carries risks of rate limiting, forced logout or even account suspension, and you bear all consequences. See the Risk Notice below.

## Requirements

- Python >= 3.12
- Dependencies listed in `requirements.txt` / `pyproject.toml`

## Quick Start

### Option 1: Double-click (Windows)

Double-click `start.bat` to enter the terminal menu. It prefers the project `.venv` interpreter and falls back to the system `python`.

You can also launch other modes with arguments:

```bat
start.bat GUI
start.bat TUI
start.bat API
```

### Option 2: Command line

```powershell
# Use the project virtual environment (recommended)
.venv\Scripts\python.exe main.py

# Or use global Python
python main.py
```

If dependencies are missing:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

With `uv`:

```powershell
uv sync --no-dev
uv run main.py
```

## Default Terminal Menu

Running `main.py` without arguments opens the interactive terminal menu:

```
1. Download a single work                  (下载单个作品)
2. Download all works from a profile       (下载账号主页全部作品)
3. Batch download from an account file     (读取账号文件批量下载)
4. Set Xiaohongshu Cookie (paste directly) (设置小红书 Cookie（直接粘贴）)
5. Enable/disable skip-already-downloaded  (启用/禁用已下载作品自动跳过)
```

Menu details:

- **Download a single work**: Enter one work link or share text; the link is extracted and downloaded automatically. Enter `Q` to return to the main menu. Profile links are rejected with a hint to use option 2. Only one work link is accepted at a time.
- **Download all works from a profile**: Enter a profile link (share text is supported). The program iterates the profile and downloads all video and image works. A valid logged-in Cookie is required.
- **Batch download from an account file**: Reads an account list text file, downloads each account in turn, and prints success/failure statistics. Press Enter to use `xhs_accounts.txt` in the project root, or enter another txt file path.
- **Set Xiaohongshu Cookie (paste directly)**: Paste a full Cookie string to save it to the settings file. Press Enter with empty input to read from the clipboard; enter `Q` to cancel. Automatically strips a `Cookie:` prefix and extra newlines/quotes.
- **Enable/disable skip-already-downloaded**: Toggles `download_record`. When enabled, successfully downloaded work IDs are recorded and skipped on subsequent runs.

## Batch Download from an Account File

By default the program reads `xhs_accounts.txt` in the project root. Put one account per line, supporting:

1. Profile link: `https://www.xiaohongshu.com/user/profile/AUTHOR_ID`
2. Share text containing a profile link
3. A 24-character author ID (automatically converted to a profile link)

Rules:

- Lines starting with `#` and content after `#` are treated as comments; blank lines are ignored
- Supports `UTF-8-SIG`, `UTF-8`, and `GB18030` encodings
- Duplicate accounts in the same file are deduplicated
- Unrecognized lines are skipped with a warning
- A success/failure summary is printed after batch processing

## Cookie

- Downloading all works from a profile requires a logged-in Xiaohongshu web session. Paste the full Cookie in menu option 4 (it must include `web_session`).
- Without a Cookie, videos may only be available in low resolution; configuring a Cookie is recommended for higher quality (a normal Cookie may be used without logging in).
- The Cookie is stored in `Volume/settings.json`. Do not share it or commit it to public repositories.

### How to find your Cookie

> Prerequisite: log in to the Xiaohongshu web version (https://www.xiaohongshu.com) in your browser first.

**Method 1: Copy from DevTools Network requests (recommended, most complete)**

1. Open https://www.xiaohongshu.com in Chrome / Edge and make sure you are logged in.
2. Press `F12` to open DevTools, switch to the **Network** panel and enable the **Fetch/XHR** filter.
3. Press `F5` to reload, then click any request sent to `xiaohongshu.com` (e.g. `user/me`, `feed`).
4. In **Headers** -> **Request Headers**, find **`Cookie`**, select and copy its full value.
5. Paste it into the program as-is (`name=value; name2=value2`); the program strips a leading `Cookie:` prefix and extra whitespace automatically.

**Method 2: Inspect cookies in the Application panel**

1. `F12` -> **Application** -> **Storage** -> **Cookies** -> `https://www.xiaohongshu.com`.
2. Find fields such as `web_session` and join them as `name=value` pairs separated by semicolons, e.g. `a1=xxxx; webId=xxxx; web_session=xxxx; ...`.
3. Paste the assembled string into the program.

**Method 3: Console (may miss HttpOnly fields)**

Run `document.cookie` in the DevTools **Console** on the logged-in Xiaohongshu page. Note that `web_session` and other critical login cookies are HttpOnly and **may not appear** in `document.cookie`; if login state is reported as invalid, use Method 1 or 2 instead.

**Where to paste it**

- Terminal menu: option 4 "Set Xiaohongshu Cookie (paste directly)".
- GUI: Settings -> Network -> Cookie, then save.
- TUI: Cookie field in the settings screen.
- CLI / config: `--cookie "..."` or the `cookie` field in `Volume/settings.json`.

> The Cookie is your login credential: never share it or commit it to a public repository. Cookies expire; copy a fresh one if the program reports an invalid/expired login. Batch downloading a profile carries rate-limiting/logout/ban risks; tune `max_workers`, `batch_size` and `batch_pause` and use at your own risk.

## Run Modes

| Mode | Command | Description |
| --- | --- | --- |
| Terminal menu (default) | `python main.py` | Numbered interactive menu |
| Legacy GUI | `python main.py GUI` | Desktop window based on pywebview |
| TUI | `python main.py TUI` | Full-screen terminal UI (Textual) |
| API server | `python main.py API` | FastAPI service, default port 5556 |
| MCP server | `python main.py MCP` | MCP service, default streamable-http on port 5556 |
| Generate auth token | `python main.py TOKEN` | Prints the current API/MCP auth token |
| CLI mode | `python main.py -u "link"` | Scriptable download mode, see below |

## Supported Links

- `https://www.xiaohongshu.com/explore/WORK_ID?xsec_token=XXX`
- `https://www.xiaohongshu.com/discovery/item/WORK_ID?xsec_token=XXX`
- `https://www.rednote.com/discovery/item/WORK_ID?xsec_token=XXX`
- `https://www.xiaohongshu.com/user/profile/AUTHOR_ID/WORK_ID?xsec_token=XXX`
- `https://www.rednote.com/user/profile/AUTHOR_ID/WORK_ID?xsec_token=XXX`
- `https://www.xiaohongshu.com/user/profile/AUTHOR_ID` (profile link; downloads all works of that account, requires logged-in Cookie)
- `https://xhslink.com/share-code`
- `https://xhslink.cn/share-code`

CLI mode accepts multiple work links (wrapped in quotes and separated by spaces); valid links are extracted automatically. Profile links are also accepted to download all works of the account.

## CLI Mode

Show all options:

```powershell
python main.py -h
```

Common options:

| Option | Short | Description |
| --- | --- | --- |
| `--url` | `-u` | Work or profile link; separate multiple links with spaces |
| `--index` | `-i` | Image indices to download, e.g. `"1 3 5"`; image/album works only |
| `--cookie` | `-ck` | Xiaohongshu web Cookie |
| `--proxy` | `-p` | Network proxy |
| `--proxy_download` | `-pd` | Whether to use the proxy for file downloads |
| `--work_path` | `-wp` | Root path for saved works |
| `--folder_name` | `-fn` | Folder name, default `Download` |
| `--name_format` | `-nf` | File naming format |
| `--image_format` | `-if` | Image format: `PNG` / `WEBP` / `JPEG` / `HEIC` / `AUTO` |
| `--video_preference` | `-vp` | Video preference: `resolution` / `bitrate` / `size` |
| `--album_download_mode` | `-adm` | Album download mode: `images` / `video` |
| `--download_record` | `-dr` | Record download history and skip downloaded works |
| `--folder_mode` | `-fm` | Store each work in its own folder |
| `--author_archive` | `-aa` | Archive works by author folder |
| `--write_mtime` | `-wm` | Set file mtime to publish time |
| `--note_format` | `-nfmt` | Metadata format: `txt` / `md` / `all` |
| `--update_settings` | `-us` | Write the supplied options to the settings file |
| `--settings` | `-s` | Read a specific settings file |
| `--language` | `-l` | Language: `zh_CN` / `en_US` |
| `--version` | `-v` | Show version |

Examples:

```powershell
# Download a single work
python main.py -u "https://www.xiaohongshu.com/explore/WORK_ID?xsec_token=XXX"

# Download images 1, 3, 5 of an album
python main.py -u "WORK_LINK" -i "1 3 5"

# Download all works from a profile
python main.py -u "https://www.xiaohongshu.com/user/profile/AUTHOR_ID"

# Apply options and save them to the settings file
python main.py -u "WORK_LINK" --image_format WEBP --update_settings
```

Notes:

- Boolean options accept `true`, `false`, `1`, `0`, `yes`, `no`, `on`, `off` (case-insensitive).
- When `--index` is set, multiple work links are not supported; only the first one is processed.
- Reading cookies from browsers is no longer functional; obtain and paste the Cookie manually.

## Server Modes

### Auth Token

API and MCP modes print the auth token at startup. The token remains valid permanently and is bound to `Volume/auth_secret.key`. To rotate the token, delete that file; a new secret will be generated on the next startup or token request, and old tokens become invalid.

### API Mode

```powershell
python main.py API
```

- Listens on `0.0.0.0:5556` by default
- Interactive docs: `http://127.0.0.1:5556/docs`, `http://127.0.0.1:5556/redoc`
- Business endpoint: `POST /xhs/detail`
- Requests must include `Authorization: Bearer <token>`; missing or invalid tokens return `403`

Request body (JSON):

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `url` | string | Yes | Xiaohongshu work link; multiple links not supported |
| `download` | bool | No | Whether to download files |
| `index` | list[int] | No | Image indices for albums; ignored when `download=false` |
| `cookie` | string | No | Cookie for the request |
| `proxy` | string | No | Proxy for the request |
| `check_record` | bool | No | Skip works that already have a download record |

Example:

```python
from curl_cffi.requests import post

server = "http://127.0.0.1:5556/xhs/detail"
data = {
    "url": "https://www.xiaohongshu.com/explore/WORK_ID?xsec_token=XXX",
    "download": True,
    "index": [1, 3],
}
headers = {"Authorization": "Bearer <token printed at API startup>"}
response = post(server, json=data, headers=headers, timeout=10)
print(response.json())
```

### MCP Mode

```powershell
# fastmcp is required
pip install "fastmcp>=4.1.0"
python main.py MCP
```

Starts with `streamable-http` on `0.0.0.0:5556` and prints the auth token. Provides two tools:

- `get_detail_data`: Return work metadata for a link without downloading files
- `download_detail`: Download work files; optional `index` for image indices and `return_data` to return metadata

MCP client configuration example (replace the token):

```json
{
  "mcpServers": {
    "xhs-downloader": {
      "type": "streamable-http",
      "url": "http://127.0.0.1:5556/mcp",
      "headers": {
        "Authorization": "Bearer <auth-token>"
      }
    }
  }
}
```

## Data Directory and Settings

Data is stored under `Volume/` in the project root:

| Path | Description |
| --- | --- |
| `Volume/Download` | Default download directory, with per-author subfolders |
| `Volume/settings.json` | Settings file |
| `Volume/ExploreID.db` | Downloaded work ID records |
| `Volume/ExploreData.db` | Work metadata (when `record_data` is enabled) |
| `Volume/MappingData.db` | Author remark mapping data |
| `Volume/Temp` | Temporary files |
| `Volume/auth_secret.key` | API / MCP auth secret |

Common settings (edit in `Volume/settings.json` or via GUI/TUI settings):

| Setting | Default | Description |
| --- | --- | --- |
| `work_path` | `""` (project root) | Root path for saved works |
| `folder_name` | `Download` | Download folder name |
| `name_format` | `发布时间 作者昵称 作品标题` | File naming format |
| `cookie` | `""` | Xiaohongshu web Cookie |
| `proxy` | `null` | Network proxy |
| `proxy_download` | `false` | Use proxy for file downloads |
| `timeout` | `10` | Request timeout (seconds) |
| `avg_delay` | `6.0` | Average request delay (seconds) |
| `max_retry` | `5` | Max retries on request failure |
| `record_data` | `false` | Save work metadata |
| `image_format` | `JPEG` | Image download format |
| `image_download` | `true` | Download image works |
| `video_download` | `true` | Download video works |
| `album_download_mode` | `images` | Album mode: `images` / `video` |
| `cover_download` | `false` | Download covers |
| `live_download` | `false` | Download livePhoto files |
| `video_preference` | `resolution` | Video preference: `resolution` / `bitrate` / `size` |
| `folder_mode` | `false` | One folder per work |
| `author_archive` | `true` | Archive by author |
| `write_mtime` | `false` | Set file mtime to publish time |
| `download_record` | `true` | Record history and skip downloaded works |
| `note_format` | `""` | Metadata format: `txt` / `md` / `all` |
| `language` | `zh_CN` | UI language: `zh_CN` / `en_US` |
| `script_server` | `false` | Enable userscript push server |

## Userscript

`static/XHS-Downloader.js` is a Tampermonkey userscript that extracts work links from feeds, profiles, favorites, likes, albums, and search results, and can push download tasks to the main program.

To use the integration:

1. Set `script_server` to `true` in `Volume/settings.json`
2. Keep the program running (TUI, MCP, and API modes are supported)
3. Fill the auth token into the userscript settings (from `python main.py TOKEN` or the token printed at API/MCP startup)
4. On a work page, choose "Push download task" from the userscript menu

## Secondary Development

See `example.py`:

- `example()`: Configure parameters and use the `XHS` class from code for extraction/download
- `example_api()`: Call the local API service
- `test()`: Read a link from the clipboard for testing

## Risk Control and Offline Pages

Xiaohongshu has strict risk control, and pages frequently go offline, links expire, or APIs return errors. Common symptoms include:

- The browser shows "note unavailable", "content expired", or asks you to log in again
- Downloads return empty data, `403`, verification challenges, or repeated failures
- Profile pages return empty lists, cannot paginate, or report too-frequent access
- Links that worked before suddenly all fail

Common causes and workarounds:

1. **Expired links**: Work links and `xsec_token` are time-limited. Obtain fresh links by sharing again from the Xiaohongshu app or website instead of reusing old ones.
2. **Invalid or logged-out Cookie**: Get a fresh web login Cookie and paste it in menu option 4 (make sure it contains `web_session`), or check whether `cookie` in `Volume/settings.json` has expired.
3. **Too-frequent requests**: Increase `avg_delay` (e.g. 10-20 seconds), keep a reasonable `max_retry`, and download profiles in batches instead of running a large account file at once.
4. **IP risk control**: Configure `proxy` to change the egress IP; enable `proxy_download` as well if files should also be downloaded through the proxy.
5. **Duplicate processing**: Keep `download_record` enabled so already-downloaded works are skipped and unnecessary requests are avoided.
6. **Temporary restriction**: When seeing 403, captchas, or frequent-access warnings, pause for a while before retrying; do not retry rapidly.
7. **Invisible works**: Works deleted by the author, set to private, followers-only, or removed for violations will also appear offline and cannot be downloaded by the program.

> The program only provides basic protections such as rate limiting, retries, and record-based skipping. It cannot bypass platform risk control. Keep download rates reasonable and use it for personal study and research only.

## Notes

- Work links carry date information; old links may be blocked by risk control, so use freshly obtained links.
- For proxied requests, set `proxy`; to also proxy file downloads, enable `proxy_download`.
- Reading cookies from browsers is no longer available; obtain the Cookie manually.
- Download records are stored in `Volume/ExploreID.db`; work metadata in `Volume/ExploreData.db`.
- A built-in request delay mechanism is included to avoid excessive request rates.
- If profile downloads return 403 or no data, check that the Cookie is logged in and includes `web_session`.
- Android / iOS are not supported for running this program directly.

## Disclaimer and Credits

This project is modified and organized based on [JoeanAmier/XHS-Downloader](https://github.com/JoeanAmier/XHS-Downloader), following the original project's license (see `LICENSE`). This project is for learning and research only; do not use it for any illegal or commercial purposes. Users are responsible for any consequences of use.

## Risk Notice and Disclaimer

- **Batch downloading all works from an account homepage carries risk**: it frequently accesses Xiaohongshu APIs and may lead to rate limiting, captcha/verification challenges, session invalidation (forced logout in your browser), or even account restrictions/suspension; configuring and using cookies also carries account security risks.
- Evaluate the risks yourself and tune `max_workers`, `batch_size` (max 20) and `batch_pause` to avoid high-frequency requests.
- **You bear all consequences of using this feature (including configuring cookies and batch downloading all works under an account). The author and contributors of this project assume no responsibility.**
