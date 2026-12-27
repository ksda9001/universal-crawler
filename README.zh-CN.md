# Universal Crawler

[English](README.md) · 简体中文

使用 Python 异步核心、命令行和 FastAPI 本地网页界面的爬虫工具，将授权的 HTTP(S) 页面及资源归档到本地，并记录清单与 SQLite 任务状态。

> 请仅访问自己拥有、管理或获得明确抓取授权的网站。当前实现不自动执行 robots.txt 限制，使用者仍需要事先核查并遵守站点规则、访问控制和频率限制；不得未经授权采集私人或受版权保护的数据。GUI 适合本地使用，仓库的 Compose 端口映射若不限制网络/防火墙可能对其他主机开放。

## 完整本地练习：归档自己的两页测试站

完成下文 backend 环境安装后，创建全新测试目录（若已存在请改名，避免覆盖）并用 Python 只监听本机：

```sh
mkdir fixture-demo
printf '<a href="about.html">About</a>\n' > fixture-demo/index.html
printf '<h1>Demo about page</h1>\n' > fixture-demo/about.html
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory fixture-demo
```

打开另一个终端回到 backend，以未使用的输出目录运行：

```sh
.venv/bin/universal-crawler crawl http://127.0.0.1:8000/ --output ./downloads/fixture-demo-01 --max-depth 1 --max-urls 5 --concurrency 1 --per-host 1 --no-third-party-assets
```

预期终端给出 Crawl ... downloaded=... failed=... skipped=... 汇总，输出中有 manifest.json、crawler.sqlite 与本地文件；manifest 应包含入口和 about.html 的结果。具体数量及状态以实际结果为准。在 Windows 上可用 PowerShell 的 New-Item、Set-Content 创建相同测试页，使用 .venv\\Scripts\\python.exe 或 .venv\\Scripts\\universal-crawler.exe。测试完成后 Ctrl+C 停止本地 HTTP 服务。

如果没有结果，先确认浏览器可以访问 http://127.0.0.1:8000/、两个文件都存在，输出目录可写，并检查 manifest 的 skip/error；无需对外站点增加并发或重试。

## 功能

- 同站 HTML 递归抓取及资源下载。
- 从 HTML 属性与 CSS `url(...)`、`@import` 提取链接。
- 可选择下载第三方静态资源，默认跳过第三方 HTML。
- `manifest.json` 记录状态、类型、本地路径、体积、跳过原因和错误；SQLite 保存任务及资源状态。
- 支持 CLI、本地 GUI 与 Docker 打包。

## 环境与测试

需要 Python 3.11+ 或 Docker。在仓库根目录：

```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

Windows 可使用 `.venv\Scripts\python.exe` 替代 `.venv/bin/python`。

## 本地 GUI

在 `backend/` 目录执行：

```bash
.venv/bin/python -m uvicorn universal_crawler.server:create_app --factory --host 127.0.0.1 --port 8787
```

打开 http://127.0.0.1:8787/。Docker 用户可在根目录运行 `docker compose up --build`（限制为本地网络）。已有卷映射将宿主机 `./downloads` 挂载到容器 `/app/downloads`，GUI 中使用容器路径。

## CLI

先通过本地测试页面（例如 8000 端口的静态测试服务器）验证：

```bash
.venv/bin/universal-crawler crawl http://127.0.0.1:8000/ --output ./downloads/fixture --max-depth 1 --max-urls 20 --concurrency 2 --per-host 1 --no-third-party-assets
```

可设置超时、重试、深度、URL 上限和是否下载第三方资源。保持低请求限额，遇到访问拒绝或意外的服务压力时停止任务。

## 输出

```text
downloads/fixture/
  manifest.json
  crawler.sqlite
  files/
    http/
      .../
```

同站 HTML 递归受深度和 URL 数量限制。默认包含同站资源和引用的第三方静态资源，排除第三方 HTML 及 mailto、tel、javascript、data 等不支持的协议。归档不保证离线重建后端、认证流程或动态应用。

## 项目结构

- `backend/universal_crawler/`：CLI、服务、抓取引擎、解析、作用域、存储及 GUI 静态文件。
- `backend/tests/`：CLI、引擎、解析/存储、URL 作用域、服务与容器打包测试。
- `Dockerfile`、`docker-compose.yml`：容器打包。

## 许可

未发现独立 LICENSE；复用及再分发前请确认授权。第三方资源遵循各自许可。
