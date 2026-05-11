# Felix FinBoard

Felix FinBoard 是一个个人金融行情观察面板，用于快速查看 A 股三大指数和个人自选股行情。项目采用 Next.js + TypeScript + Tailwind CSS 构建前端，FastAPI 提供行情数据服务，SQLite 作为第一版本地缓存数据库。

**Repository description:** A quiet personal A-share market dashboard with Next.js, FastAPI, AKShare, SQLite caching, watchlist persistence, dark mode, and stealth mode.

> 本站仅用于个人行情观察和技术学习，不提供证券投资建议、荐股服务或交易服务。行情数据可能存在延迟，请以交易所或券商官方数据为准。

## 功能清单

- 三大指数：上证指数、深证成指、创业板指。
- 指数卡片：最新点位、涨跌额、涨跌幅、更新时间、日内走势图。
- 指数大图：可切换三大指数日内分时走势。
- 自选股：支持用股票代码或中文名称添加，支持删除和持久化保存。
- 自选股行情：最新价、涨跌额、涨跌幅、成交额、更新时间、迷你走势图。
- 排序：按涨跌幅、名称、成交额排序。
- 状态：loading、error、empty、cache、realtime、refreshing。
- 模式：浅色/深色模式、低调模式，状态保存到 localStorage。
- 缓存：先读 SQLite 缓存，交易时段按节奏刷新，行情源失败时返回缓存。

## 技术栈

前端：

- Next.js App Router
- TypeScript
- Tailwind CSS
- Recharts

后端：

- FastAPI
- AKShare
- SQLite
- 可替换的 `MarketDataProvider` 抽象

## 目录结构

```text
.
├── app/                  # Next.js 页面与 API 代理
├── components/           # 前端组件
├── lib/                  # 前端类型、格式化、API 客户端
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── data/finboard.db  # 初始化后生成
│   └── app/
│       ├── api/
│       ├── db/
│       ├── services/
│       └── utils/
└── README.md
```

## 本地启动

### 1. 后端环境

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. python -m app.db.init_db
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

健康检查：

```bash
curl http://127.0.0.1:8000/api/health
```

### 2. 前端环境

回到项目根目录：

```bash
npm install
cp .env.example .env.local
npm run dev
```

打开：

```text
http://127.0.0.1:3000
```

## 环境变量

前端：

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
BACKEND_INTERNAL_URL=http://127.0.0.1:8000
```

后端：

```env
FINBOARD_DB_PATH=backend/data/finboard.db
FINBOARD_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
FINBOARD_SCHEDULER_ENABLED=true
FINBOARD_SCHEDULER_INITIAL_DELAY_SECONDS=10
AKSHARE_TIMEOUT_SECONDS=20
AKSHARE_INTRADAY_TIMEOUT_SECONDS=6
AKSHARE_RETRY_ATTEMPTS=2
```

不要提交 `.env` 或 `.env.local`。

## AKShare 配置

安装 `backend/requirements.txt` 会安装 AKShare。第一版使用以下 AKShare 接口：

- `stock_zh_index_spot_em`：指数实时行情。
- `index_zh_a_hist_min_em`：指数分时行情。
- `stock_zh_a_spot_em`：A 股实时行情与股票搜索。
- `stock_zh_a_hist_min_em`：个股分时行情。

如果 AKShare 或上游行情源暂不可用，后端会返回已有缓存，并将 `data_status` 标记为 `cache` 或 `exception`。页面会显示“行情源暂不可用，当前显示缓存数据”，不会清空已有行情。

指数/个股分时在 AKShare 分时接口断连时，会在 Provider 内部尝试 Eastmoney 真实分时接口作为降级数据源；API 层仍只依赖 `MarketDataProvider` 抽象。

## 刷新策略

后端内置轻量调度线程：

- 09:25 预加载。
- 09:30-11:30 每 30 秒刷新。
- 11:30-13:00 午休阶段使用 5 分钟节奏或缓存。
- 13:00-15:00 每 30 秒刷新。
- 15:05 附近拉取收盘快照。
- 非交易时间不频繁请求数据源，直接返回缓存。

也可以手动刷新：

```bash
curl -X POST http://127.0.0.1:8000/api/refresh
```

## 生产部署

当前项目已准备好在 Ubuntu Server 24.04 LTS 上运行。推荐生产路径：

```text
/opt/felix-finboard
```

端口规划：

- FastAPI 后端：`127.0.0.1:8012`
- Next.js 前端：`127.0.0.1:3012`
- Nginx 对外：`https://finboard.xiangfuxing.tech`

仓库内提供了可直接参考的部署文件：

- `deploy/felix-finboard-backend.service`
- `deploy/felix-finboard-frontend.service`
- `deploy/nginx-felix-finboard.conf`

### 前端部署到 Vercel

1. 将项目推送到 Git 仓库。
2. 在 Vercel 导入项目。
3. 配置环境变量：

```env
NEXT_PUBLIC_API_BASE_URL=https://你的后端域名
BACKEND_INTERNAL_URL=https://你的后端域名
```

4. 构建命令使用默认 `npm run build`。

### 后端部署到云服务器

示例路径：

```bash
sudo mkdir -p /opt/felix-finboard
sudo chown -R $USER:$USER /opt/felix-finboard
cd /opt/felix-finboard
git clone <your-repo> .
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. python -m app.db.init_db
```

构建前端：

```bash
cd /opt/felix-finboard
npm ci
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8012 BACKEND_INTERNAL_URL=http://127.0.0.1:8012 npm run build
```

systemd 示例：

```ini
[Unit]
Description=Felix FinBoard FastAPI
After=network.target

[Service]
WorkingDirectory=/opt/felix-finboard/backend
Environment=FINBOARD_DB_PATH=/opt/felix-finboard/backend/data/finboard.db
Environment=FINBOARD_CORS_ORIGINS=https://你的前端域名
ExecStart=/opt/felix-finboard/backend/.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8012
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Nginx 可反向代理 `/api/` 到 `127.0.0.1:8012`，页面请求代理到 `127.0.0.1:3012`，并在绑定域名后启用 HTTPS。

部署后检查：

```bash
curl http://127.0.0.1:8012/api/health
curl -I http://127.0.0.1:3012
curl -H "Host: finboard.xiangfuxing.tech" http://127.0.0.1/api/health
curl -I https://finboard.xiangfuxing.tech
```

## 定时任务

默认使用后端内置调度。如果你希望用系统层定时任务兜底，可以添加 cron：

```cron
*/1 9-15 * * 1-5 curl -fsS -X POST http://127.0.0.1:8000/api/refresh >/dev/null 2>&1
```

生产环境建议保留后端缓存，不要让前端直接请求 AKShare 或第三方行情源。

## 数据库

SQLite 数据库默认位于：

```text
backend/data/finboard.db
```

初始化：

```bash
cd backend
PYTHONPATH=. python -m app.db.init_db
```

当前表：

- `watchlist`
- `quote_cache`
- `intraday_cache`
- `refresh_log`

后续切换 PostgreSQL 时，优先替换 `backend/app/db/database.py` 和 `CacheService` 的连接实现，API 与 Provider 抽象可以保持不变。

## 常见问题

### 页面显示缓存或异常

说明后端无法从 AKShare 或上游行情源获取最新数据。先检查：

```bash
curl http://127.0.0.1:8000/api/health
```

如果 `akshare.ok=false`，检查依赖安装、网络、上游接口可用性。

### 添加股票提示“未找到股票”

后端会先通过 AKShare 的 A 股行情列表解析股票代码或名称。确认输入为 A 股代码或完整/部分中文名称。

### 刷新失败会清空页面吗

不会。刷新失败只显示错误提示，已有缓存数据仍保留。

### 为什么没有交易接口

Felix FinBoard 的边界是个人行情观察和技术学习，不提供交易、荐股、买卖点或收益承诺。

## 免责声明

本站仅用于个人行情观察和技术学习，不提供证券投资建议、荐股服务或交易服务。行情数据可能存在延迟，请以交易所或券商官方数据为准。
