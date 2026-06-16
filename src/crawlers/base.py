"""爬虫基础类和数据模型定义"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime
import requests


@dataclass
class BlogPost:
    """博客文章数据模型"""
    title: str
    url: str
    published_at: Optional[datetime] = None

    def __hash__(self):
        return hash(self.url)

    def __eq__(self, other):
        if isinstance(other, BlogPost):
            return self.url == other.url
        return False


class BaseCrawler(ABC):
    """爬虫基类，所有具体爬虫实现需要继承此类"""

    def __init__(self, name: str, base_url: str, session: requests.Session = None,
                 proxy_session: requests.Session = None, config: dict = None):
        self.name = name
        self.base_url = base_url
        self.session = session
        self.proxy_session = proxy_session
        self.config = config or {}

    def fetch_with_retry(self, url: str) -> str:
        """获取页面内容，失败时使用代理重试

        当爬虫配置了 use_proxy 时，默认直接走代理（不先尝试直连）；
        否则先直连，失败后再回退到代理。

        Args:
            url: 请求的 URL

        Returns:
            页面 HTML 内容

        Raises:
            Exception: 如果请求失败
        """
        timeout = self.config.get('crawler', {}).get('timeout', 30)
        proxy_config = self.config.get('crawler', {}).get('proxy', {})
        proxy_enabled = proxy_config.get('enabled', False)

        # 配置了 use_proxy 的站点：直接走代理，不先试直连
        if self.config.get('use_proxy'):
            if not proxy_enabled or not self.proxy_session:
                raise Exception(f"[{self.name}] 配置了 use_proxy 但代理未启用")
            try:
                response = self.proxy_session.get(url, timeout=timeout, verify=False)
                response.raise_for_status()
                print(f"[{self.name}] 代理请求成功")
                return response.text
            except Exception as e:
                raise Exception(f"[{self.name}] 代理请求失败: {e}")

        # 默认：第一次尝试不使用代理
        try:
            response = self.session.get(url, timeout=timeout, verify=False)
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"[{self.name}] 直接请求失败: {e}，尝试使用代理...")

        # 第二次尝试：使用代理
        if not proxy_enabled or not self.proxy_session:
            raise Exception(f"直接请求失败且代理未启用")

        try:
            response = self.proxy_session.get(url, timeout=timeout, verify=False)
            response.raise_for_status()
            print(f"[{self.name}] 代理请求成功")
            return response.text
        except Exception as e:
            raise Exception(f"代理请求也失败: {e}")

    @abstractmethod
    def fetch_latest_posts(self, limit: int = 10) -> List[BlogPost]:
        """获取最新的博客文章列表

        Args:
            limit: 获取文章数量限制

        Returns:
            博客文章列表
        """
        pass

    @abstractmethod
    def parse_page(self, html: str) -> List[BlogPost]:
        """解析页面HTML，提取博客文章信息

        Args:
            html: 页面HTML内容

        Returns:
            博客文章列表
        """
        pass
