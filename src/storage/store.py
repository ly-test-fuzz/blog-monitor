"""文章存储模块，用于记录已发送的文章避免重复"""
import os
import sqlite3
from typing import Set
from src.crawlers.base import BlogPost


class PostStore:
    """文章存储，记录已发送的文章URL（使用SQLite3）"""

    def __init__(self, storage_path: str = "data/sent_posts.db"):
        self.storage_path = storage_path
        self._init_db()

    def _init_db(self):
        """初始化数据库和表"""
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with sqlite3.connect(self.storage_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sent_posts (
                    url TEXT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def is_sent(self, post: BlogPost) -> bool:
        """检查文章是否已发送"""
        with sqlite3.connect(self.storage_path) as conn:
            cursor = conn.execute(
                "SELECT 1 FROM sent_posts WHERE url = ?", (post.url,)
            )
            return cursor.fetchone() is not None

    def mark_sent(self, post: BlogPost):
        """标记文章为已发送"""
        with sqlite3.connect(self.storage_path) as conn:
            conn.execute(
                "INSERT OR IGNORE INTO sent_posts (url) VALUES (?)", (post.url,)
            )
            conn.commit()

    def filter_new_posts(self, posts: list) -> list:
        """过滤出未发送的新文章"""
        return [p for p in posts if not self.is_sent(p)]

    def get_all_sent_urls(self) -> Set[str]:
        """获取所有已发送的文章URL"""
        with sqlite3.connect(self.storage_path) as conn:
            cursor = conn.execute("SELECT url FROM sent_posts")
            return {row[0] for row in cursor.fetchall()}
