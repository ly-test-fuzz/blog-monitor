"""RSS/Atom feed 爬虫实现"""
import feedparser
from datetime import datetime
from typing import List, Optional
import requests

from .base import BaseCrawler, BlogPost


class RssCrawler(BaseCrawler):
    """RSS/Atom feed 爬虫，支持标准 RSS 2.0 和 Atom 格式"""

    def __init__(self, name: str, base_url: str, session: requests.Session,
                 proxy_session: requests.Session, config: dict):
        super().__init__(name, base_url, session, proxy_session, config)

    def fetch_latest_posts(self, limit: int = 10) -> List[BlogPost]:
        """获取最新的 RSS feed 文章

        Args:
            limit: 获取文章数量限制

        Returns:
            博客文章列表
        """
        # 获取 feed 内容
        feed_content = self.fetch_with_retry(self.base_url)

        # 使用 feedparser 解析
        feed = feedparser.parse(feed_content)

        if feed.bozo and feed.bozo_exception:
            print(f"[{self.name}] RSS 解析警告: {feed.bozo_exception}")

        posts = []
        for entry in feed.entries[:limit]:
            title = entry.get('title', 'Untitled')
            link = entry.get('link', '')

            if not link:
                # 有些 feed 使用 href 或其他字段
                link = entry.get('href', '')

            if not title or not link:
                continue

            # 解析发布时间
            published_at = self._parse_published_date(entry)

            posts.append(BlogPost(
                title=title.strip(),
                url=link,
                published_at=published_at
            ))

        return posts

    def _parse_published_date(self, entry: feedparser.FeedParserDict) -> Optional[datetime]:
        """从 RSS entry 解析发布时间

        Args:
            entry: feedparser entry 对象

        Returns:
            datetime 对象或 None
        """
        # feedparser 提供多种时间字段
        date_fields = ['published_parsed', 'updated_parsed', 'created_parsed']

        for field in date_fields:
            if hasattr(entry, field) and entry.get(field):
                time_tuple = entry.get(field)
                try:
                    return datetime(
                        time_tuple.tm_year,
                        time_tuple.tm_mon,
                        time_tuple.tm_mday,
                        time_tuple.tm_hour,
                        time_tuple.tm_min,
                        time_tuple.tm_sec
                    )
                except (TypeError, ValueError):
                    continue

        return None

    def parse_page(self, html: str) -> List[BlogPost]:
        """解析 RSS feed 内容（RSS crawler 直接在 fetch_latest_posts 中解析）

        Note:
            对于 RSS crawler，parse_page 方法不直接使用，
            因为 feedparser 直接返回结构化数据，无需 HTML 解析。
            此方法保留是为了兼容 BaseCrawler 接口。

        Args:
            html: feed 内容（XML 格式）

        Returns:
            博客文章列表
        """
        feed = feedparser.parse(html)
        posts = []

        for entry in feed.entries:
            title = entry.get('title', 'Untitled')
            link = entry.get('link', '') or entry.get('href', '')

            if not title or not link:
                continue

            published_at = self._parse_published_date(entry)
            posts.append(BlogPost(
                title=title.strip(),
                url=link,
                published_at=published_at
            ))

        return posts