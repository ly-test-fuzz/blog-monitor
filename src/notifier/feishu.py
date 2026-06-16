"""飞书 Webhook 通知模块"""
import requests
import json
import time
from typing import List, Optional
from src.crawlers.base import BlogPost


class FeishuNotifier:
    """飞书 Webhook 消息发送器"""

    def __init__(self, webhook_url: str, max_retries: int = 3, retry_delay: float = 2.0):
        """
        初始化飞书通知器
        
        Args:
            webhook_url: 飞书机器人 Webhook URL
            max_retries: 最大重试次数
            retry_delay: 重试间隔（秒）
        """
        self.webhook_url = webhook_url
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    def format_message(self, blog_name: str, posts: List[BlogPost]) -> dict:
        """
        格式化博客更新消息为飞书卡片格式
        
        Args:
            blog_name: 博客名称
            posts: 新文章列表
            
        Returns:
            飞书卡片消息字典
        """
        if not posts:
            return {}

        # 构建文章列表内容
        elements = []
        for post in posts:
            elements.append({
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"[**{post.title}**]({post.url})"
                }
            })

        # 构建交互式卡片消息
        card = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "template": "blue",
                    "title": {
                        "tag": "plain_text",
                        "content": f"📝 {blog_name} 有新文章更新"
                    }
                },
                "elements": elements
            }
        }

        return card

    def send_message(self, blog_name: str, posts: List[BlogPost]) -> bool:
        """
        发送消息到飞书
        
        Args:
            blog_name: 博客名称
            posts: 新文章列表
            
        Returns:
            发送成功返回 True，失败返回 False
        """
        if not posts:
            return True

        card = self.format_message(blog_name, posts)
        if not card:
            return True

        last_error = None

        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.post(
                    self.webhook_url,
                    json=card,
                    headers={'Content-Type': 'application/json'},
                    timeout=30
                )

                result = response.json()
                if result.get('code') == 0 or result.get('StatusCode') == 0:
                    return True
                else:
                    last_error = result
                    if attempt < self.max_retries:
                        print(f"发送飞书消息失败 (尝试 {attempt}/{self.max_retries}): {result}")
                        time.sleep(self.retry_delay)
                    else:
                        print(f"发送飞书消息最终失败：{result}")

            except requests.exceptions.RequestException as e:
                last_error = e
                if attempt < self.max_retries:
                    print(f"发送飞书消息失败 (尝试 {attempt}/{self.max_retries}): {e}")
                    time.sleep(self.retry_delay)
                else:
                    print(f"发送飞书消息最终失败：{e}")

        return False

    def notify_new_posts(self, blog_name: str, posts: List[BlogPost]) -> bool:
        """
        通知新文章
        
        Args:
            blog_name: 博客名称
            posts: 新文章列表
            
        Returns:
            发送成功返回 True，失败返回 False
        """
        return self.send_message(blog_name, posts)
