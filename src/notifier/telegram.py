"""Telegram 通知模块"""
import asyncio
import time
from typing import List, Optional
from telegram import Bot
from telegram.request import HTTPXRequest
from telegram.error import TelegramError

from src.crawlers.base import BlogPost


class TelegramNotifier:
    """Telegram 消息发送器"""

    def __init__(self, bot_token: str, chat_id: str, proxy_url: Optional[str] = None,
                 max_retries: int = 3, retry_delay: float = 2.0):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.proxy_url = proxy_url
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        # 如果配置了代理，使用代理创建 Bot
        if proxy_url:
            request = HTTPXRequest(proxy=proxy_url)
            self.bot = Bot(token=bot_token, request=request)
            print(f"Telegram Bot 使用代理: {proxy_url}")
        else:
            self.bot = Bot(token=bot_token)

    def format_message(self, blog_name: str, posts: List[BlogPost]) -> str:
        """格式化博客更新消息"""
        if not posts:
            return ""

        lines = [f"📝 {blog_name} 有新文章更新：\n"]
        for post in posts:
            lines.append(f"• [{post.title}]({post.url})")

        return "\n".join(lines)

    async def send_message_async(self, text: str) -> bool:
        """异步发送消息，带重试机制"""
        last_error = None

        for attempt in range(1, self.max_retries + 1):
            try:
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=text,
                    parse_mode='Markdown',
                    disable_web_page_preview=True
                )
                return True
            except TelegramError as e:
                last_error = e
                if attempt < self.max_retries:
                    print(f"发送 Telegram 消息失败 (尝试 {attempt}/{self.max_retries}): {e}")
                    await asyncio.sleep(self.retry_delay)
                else:
                    print(f"发送 Telegram 消息最终失败: {e}")

        return False

    def send_message(self, text: str) -> bool:
        """同步发送消息"""
        return asyncio.run(self.send_message_async(text))

    def notify_new_posts(self, blog_name: str, posts: List[BlogPost]) -> bool:
        """通知新文章"""
        if not posts:
            return True
        message = self.format_message(blog_name, posts)
        return self.send_message(message)
