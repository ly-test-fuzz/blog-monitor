"""博客监控主程序"""
import yaml
import sys
import os
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.crawlers.manager import CrawlerManager
from src.crawlers.rss import RssCrawler
from src.crawlers.html import HtmlCrawler
from src.notifier.telegram import TelegramNotifier
from src.notifier.feishu import FeishuNotifier
from src.storage.store import PostStore
from src.scheduler import Scheduler


def load_config(config_path: str = "config.yaml") -> dict:
    """加载配置文件"""
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def create_monitor(config: dict):
    """创建监控实例"""
    # 初始化爬虫管理器
    manager = CrawlerManager(config)
    manager.register_rss_crawler(RssCrawler)
    manager.register_html_crawler(HtmlCrawler)

    # 初始化通知器
    tg_config = config.get('telegram', {})
    proxy_config = config.get('crawler', {}).get('proxy', {})
    proxy_url = proxy_config.get('url') if proxy_config.get('enabled', False) else None

    telegram_notifier = None
    if tg_config.get('enabled', False):
        telegram_notifier = TelegramNotifier(
            bot_token=tg_config.get('bot_token', ''),
            chat_id=tg_config.get('chat_id', ''),
            proxy_url=proxy_url
        )
        print("Telegram 通知已启用")

    # 初始化飞书通知器（默认启用）
    feishu_config = config.get('feishu', {})
    feishu_notifier = None
    if feishu_config.get('enabled', True):  # 默认启用飞书
        feishu_notifier = FeishuNotifier(
            webhook_url=feishu_config.get('webhook_url', '')
        )
        print("飞书 Webhook 通知已启用")

    # 初始化存储
    store = PostStore()

    return manager, telegram_notifier, feishu_notifier, store


def check_updates(manager: CrawlerManager, telegram_notifier: Optional[TelegramNotifier],
                  feishu_notifier: Optional[FeishuNotifier], store: PostStore,
                  dry_run: bool = False):
    """检查博客更新

    Args:
        manager: 爬虫管理器
        telegram_notifier: Telegram 通知器（可选，未启用时为 None）
        feishu_notifier: 飞书通知器（可选，未启用时为 None）
        store: 文章存储
        dry_run: 如果为 True，只检测不发送消息
    """
    print("开始检查博客更新...")
    if dry_run:
        print("(dry-run 模式：只检测，不发送消息)")

    results = manager.fetch_all()

    for blog_name, posts in results.items():
        new_posts = store.filter_new_posts(posts)
        if new_posts:
            print(f"发现 {blog_name} 有 {len(new_posts)} 篇新文章")
            for post in new_posts:
                print(f"  - {post.title}")

            if not dry_run:
                # 发送通知
                send_success = True
                enabled_notifiers = []

                # 统计启用的通知器
                if telegram_notifier:
                    enabled_notifiers.append('Telegram')
                if feishu_notifier:
                    enabled_notifiers.append('飞书')

                # 发送 Telegram 通知（如果启用）
                if telegram_notifier:
                    try:
                        tg_success = telegram_notifier.notify_new_posts(blog_name, new_posts)
                        if tg_success:
                            print(f"  [Telegram] 发送成功")
                        else:
                            print(f"  [Telegram] 发送失败")
                            send_success = False
                    except Exception as e:
                        print(f"  [Telegram] 发送异常: {e}")
                        send_success = False

                # 发送飞书通知（如果启用）
                if feishu_notifier:
                    try:
                        feishu_success = feishu_notifier.notify_new_posts(blog_name, new_posts)
                        if feishu_success:
                            print(f"  [飞书] 发送成功")
                        else:
                            print(f"  [飞书] 发送失败")
                            send_success = False
                    except Exception as e:
                        print(f"  [飞书] 发送异常: {e}")
                        send_success = False

                # 只有全部通知器都成功才标记已发送
                if send_success:
                    for post in new_posts:
                        store.mark_sent(post)
                    print(f"  已标记 {len(new_posts)} 篇文章为已发送")
                else:
                    print(f"  通知发送未完全成功，下次将重新尝试")
        else:
            print(f"{blog_name} 没有新文章")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='博客监控工具')
    parser.add_argument('--once', action='store_true', help='只运行一次')
    parser.add_argument('--dry-run', action='store_true', help='只检测新文章，不发送通知')
    parser.add_argument('--config', default='config.yaml', help='配置文件路径')
    args = parser.parse_args()

    config = load_config(args.config)
    manager, telegram_notifier, feishu_notifier, store = create_monitor(config)

    def task():
        check_updates(manager, telegram_notifier, feishu_notifier, store, dry_run=args.dry_run)

    if args.once or args.dry_run:
        task()
    else:
        scheduler = Scheduler(
            interval_minutes=config.get('scheduler', {}).get('check_interval', 60)
        )
        scheduler.run_once(task)
        scheduler.set_task(task)
        scheduler.start()


if __name__ == '__main__':
    main()
