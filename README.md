# WJX Survey Suite

自动填写问卷星（wjx.cn）问卷的桌面工具。通过本地 Web 界面配置和提交批量填写任务，支持代理 IP 轮换和 AI 生成答案。

## 架构

```
┌───────────────────┐    ┌──────────────────┐    ┌─────────┐
│  Web 控制台        │───>│  WJX AutoFiller  │───>│  Redis  │
│  localhost:5002   │    │  (Flask)         │    │ :6379   │
└───────────────────┘    └────────┬─────────┘    └────┬────┘
                                  │                   │
                          ┌───────┴───────┐    ┌──────┴─────┐
                          │  Selenium 引擎 │    │  ProxyPool │
                          │  (无头 Chrome) │    │  :5555     │
                          └───────┬───────┘    └────────────┘
                                  │
                          ┌───────┴───────┐
                          │   wjx.cn      │
                          └───────────────┘
```

**三大组件：**

| 组件 | 端口 | 说明 |
|------|------|------|
| **WJX AutoFiller** | 5002 | Flask Web 应用，提供控制台界面，调度填写任务 |
| **ProxyPool** | 5555 | 代理池服务，从公共源抓取代理，存储在 Redis，提供 API |
| **Redis** | 6379 | 代理存储后端 |

## 功能特性

- **批量自动填写** — 输入问卷链接和数量，自动并发填写
- **代理 IP 轮换** — 从 ProxyPool 获取代理，预验证能访问 wjx.cn 后才使用
- **多种题型支持** — 单选、多选、矩阵题、填空、下拉框、滑块、排序、量表等
- **智能验证码处理** — 滑块验证码和阿里云智能验证的模拟人工操作
- **AI 答案生成** — 可选接入 OpenAI 生成开放题答案
- **权重配置** — 可自定义各选项的选中权重
- **实时进度** — Web 界面实时显示填写进度和成功/失败计数

## 快速开始

### 前置要求

- Windows 10/11
- [Google Chrome](https://www.google.com/chrome/) 已安装
- Python 3.9+（Anaconda 或标准 CPython）

### 一键启动

双击 `start_all.bat`，会依次启动：

1. **Redis** — 等待端口 6379 就绪
2. **ProxyPool** — 等待端口 5555 就绪
3. **WJX AutoFiller** — 打开浏览器访问 http://localhost:5002

> 首次使用需要先打包 exe（见下方构建说明），或直接 `python wjx_survey/app.py` 开发运行。

### 一键停止

双击 `stop_all.bat`，自动关闭所有服务进程。

### 开发运行

```bash
# 安装依赖
pip install -r wjx_survey/requirements.txt
pip install -r ProxyPool/requirements.txt

# 启动 Redis
cd Redis && redis-server.exe redis.windows.conf

# 启动 ProxyPool
cd ProxyPool && python run.py

# 启动 AutoFiller
cd wjx_survey && python app.py
```

## 构建 EXE

```bash
cd wjx_survey
pyinstaller build.spec --noconfirm
```

产物在 `wjx_survey/dist/WJX_AutoFiller.exe`。

## 项目结构

```
WJX_Survey_Suite/
├── start_all.bat            # 一键启动脚本
├── stop_all.bat             # 一键停止脚本
├── Redis/                   # Windows 版 Redis
├── ProxyPool/               # 代理池服务
│   ├── run.py               # 入口
│   ├── proxypool/
│   │   ├── scheduler.py     # 调度器（抓取/测试/API 三进程）
│   │   ├── processors/
│   │   │   ├── getter.py    # 代理抓取
│   │   │   ├── tester.py    # 代理验证
│   │   │   └── server.py    # Flask API
│   │   └── crawlers/        # 各代理源爬虫
│   └── requirements.txt
└── wjx_survey/              # 问卷自动填写主程序
    ├── app.py               # Flask Web 服务
    ├── survey_filler_selenium.py  # Selenium 填写引擎
    ├── survey_filler_http.py      # HTTP 填写引擎
    ├── build.spec           # PyInstaller 打包配置
    ├── templates/index.html # Web 控制台页面
    └── requirements.txt
```

## API 接口

### WJX AutoFiller (localhost:5002)

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/config` | GET/POST | 读取/保存配置 |
| `/submit` | POST | 提交填写任务 |
| `/progress` | GET | 获取实时进度 |
| `/stop` | POST | 停止当前任务 |
| `/api/history` | GET | 历史记录 |

### ProxyPool (localhost:5555)

| 接口 | 方法 | 说明 |
|------|------|------|
| `/random` | GET | 获取随机代理 |
| `/all` | GET | 获取全部代理 |
| `/count` | GET | 代理池数量 |

## 配置说明

在 Web 控制台可配置：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| 并发线程数 | 3 | 同时填写的浏览器实例数 |
| 失败重试次数 | 3 | 单个任务最大重试次数 |
| 填写间隔(秒) | 2-8 | 每次填写之间的随机等待 |
| ktimes(秒) | 60-180 | 填写耗时模拟范围 |

## License

MIT
