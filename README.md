# Blog Monitor

博客/RSS 监控工具，定时抓取指定网站的新文章并推送通知。支持 RSS 订阅和 HTML 页面解析两种模式，可作为 irreader 推送功能的开源替代方案。

## 功能

- 支持 RSS/Atom feed 订阅
- 支持 HTML 页面 CSS 选择器解析（兼容 irreader 导出的选择器格式）
- 支持从 irreader `.irr` 文件和标准 OPML 文件批量导入订阅源
- 多通知渠道：Telegram Bot、飞书 Webhook
- SQLite 去重，避免重复推送
- 代理支持（SOCKS5/HTTP）
- 定时轮询，可配置检查间隔

## 快速开始

### 安装

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 配置

复制示例配置并编辑：

```bash
cp config.yaml.example config.yaml
```

编辑 `config.yaml`，配置通知渠道和订阅源。

### 运行

```bash
# 单次检查（调试用）
python main.py --once

# 只检测不发送通知
python main.py --dry-run

# 持续运行（定时检查）
python main.py

# 后台运行
./start.sh
```

## 导入订阅源

### 从 irreader 导入

导出 irreader 的 `.irr` 文件，然后：

```bash
python scripts/import_irr.py -i export.irr -o config.yaml
```

### 从 OPML 导入

```bash
python scripts/import_opml.py -i feeds.opml -o config.yaml
```

## 配置说明

```yaml
# 通知渠道（至少启用一个）
telegram:
  bot_token: "your-bot-token"
  chat_id: "your-chat-id"
  enabled: true

feishu:
  webhook_url: "https://open.feishu.cn/open-apis/bot/v2/hook/your-hook-id"
  enabled: true

# 爬虫设置
crawler:
  request_interval: 2    # 请求间隔（秒）
  timeout: 30            # 请求超时（秒）
  proxy:
    enabled: false
    url: socks5://127.0.0.1:7897

# 调度设置
scheduler:
  check_interval: 60     # 检查间隔（分钟）

# 订阅源列表
blogs:
  - name: "示例 RSS"
    url: "https://example.com/feed"
    type: rss
    enabled: true

  - name: "示例 HTML"
    url: "https://example.com/blog"
    type: html
    enabled: true
    css_selector: 'article > a'
```

### CSS 选择器

HTML 类型的订阅源需要配置 CSS 选择器来定位文章链接。选择器需要指向 `<a>` 标签，工具会自动提取链接的 `href` 和文本内容作为文章 URL 和标题。

支持的选择器语法：
- 标签名：`article`, `div`, `a`
- 类选择器：`.class-name`
- ID 选择器：`#id`
- 属性选择器：`[attr="value"]`
- 子选择器：`parent > child`
- 后代选择器：`parent child`
- nth-child：`:nth-child(n)`

## 项目结构

```
blog-monitor/
├── main.py                 # 主入口
├── config.yaml.example     # 配置模板
├── requirements.txt        # Python 依赖
├── start.sh                # 后台启动脚本
├── src/
│   ├── crawlers/
│   │   ├── base.py         # 爬虫基类和数据模型
│   │   ├── html.py         # HTML 页面爬虫
│   │   ├── rss.py          # RSS feed 爬虫
│   │   └── manager.py      # 爬虫管理器
│   ├── notifier/
│   │   ├── telegram.py     # Telegram 通知
│   │   └── feishu.py       # 飞书 Webhook 通知
│   ├── storage/
│   │   └── store.py        # SQLite 去重存储
│   └── scheduler.py        # 定时调度
├── scripts/
│   ├── import_irr.py       # irreader .irr 导入
│   └── import_opml.py      # OPML 导入
└── tests/                  # 测试
```

## License

MIT
