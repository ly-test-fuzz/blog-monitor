"""爬虫管理器"""
import requests
import urllib3
from typing import Dict, Type, List, Optional
from .base import BaseCrawler, BlogPost

# 禁用 SSL 证书验证警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class CrawlerManager:
    """爬虫管理器，负责注册和管理所有爬虫"""

    def __init__(self, config: dict):
        self.config = config
        self._crawlers: Dict[str, BaseCrawler] = {}
        self._rss_crawler_class: Optional[Type[BaseCrawler]] = None
        self._html_crawler_class: Optional[Type[BaseCrawler]] = None

        # 创建普通 session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': config.get('crawler', {}).get(
                'user_agent',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
        })

        # 创建带代理的 session
        self.proxy_session = requests.Session()
        self.proxy_session.headers.update({
            'User-Agent': config.get('crawler', {}).get(
                'user_agent',
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )
        })

        # 配置代理
        proxy_config = config.get('crawler', {}).get('proxy', {})
        if proxy_config.get('enabled', False):
            proxy_url = proxy_config.get('url', '')
            if proxy_url:
                self.proxy_session.proxies = {
                    'http': proxy_url,
                    'https': proxy_url
                }

    def register_rss_crawler(self, crawler_class: Type[BaseCrawler]):
        """注册 RSS 爬虫类（用于 type='rss' 的博客）"""
        self._rss_crawler_class = crawler_class

    def register_html_crawler(self, crawler_class: Type[BaseCrawler]):
        """注册通用 HTML 爬虫类（用于 type='html' 的博客）"""
        self._html_crawler_class = crawler_class

    def get_crawler(self, name: str, base_url: str, blog_type: str = None,
                    css_selector: str = None, use_proxy: bool = False) -> BaseCrawler:
        """获取或创建爬虫实例

        Args:
            name: 博客名称
            base_url: 博客 URL
            blog_type: 博客类型（'rss' 或 'html'）
            css_selector: CSS 选择器（仅 HTML 类型需要）
            use_proxy: 是否默认走代理（True 时不先尝试直连，直接用代理 session）

        Returns:
            爬虫实例
        """
        # 对于 RSS 类型，使用统一的 RSS 爬虫
        if blog_type == 'rss':
            if self._rss_crawler_class is None:
                raise ValueError("RSS 爬虫未注册，请先调用 register_rss_crawler()")
            # RSS 爬虫按 URL+代理策略缓存
            cache_key = f"rss:{base_url}:{use_proxy}"
            if cache_key not in self._crawlers:
                rss_config = dict(self.config)
                if use_proxy:
                    rss_config['use_proxy'] = True
                self._crawlers[cache_key] = self._rss_crawler_class(
                    name=name,
                    base_url=base_url,
                    session=self.session,
                    proxy_session=self.proxy_session,
                    config=rss_config
                )
            return self._crawlers[cache_key]

        # 对于 HTML 类型，使用通用 HTML 爬虫
        if blog_type == 'html':
            if self._html_crawler_class is None:
                raise ValueError("HTML 爬虫未注册，请先调用 register_html_crawler()")
            # HTML 爬虫按 URL+代理策略缓存，传入 CSS 选择器配置
            cache_key = f"html:{base_url}:{use_proxy}"
            if cache_key not in self._crawlers:
                # 创建包含 CSS 选择器的配置
                html_config = dict(self.config)
                html_config['css_selector'] = css_selector or ''
                if use_proxy:
                    html_config['use_proxy'] = True
                self._crawlers[cache_key] = self._html_crawler_class(
                    name=name,
                    base_url=base_url,
                    session=self.session,
                    proxy_session=self.proxy_session,
                    config=html_config
                )
            return self._crawlers[cache_key]

        raise ValueError(f"未知的博客类型: {blog_type!r}（仅支持 'rss' / 'html'）")

    def fetch_all(self) -> Dict[str, List[BlogPost]]:
        """获取所有已启用博客的最新文章"""
        results = {}
        blogs = self.config.get('blogs', [])
        for blog in blogs:
            if not blog.get('enabled', True):
                continue
            name = blog['name']
            url = blog['url']
            blog_type = blog.get('type')  # 获取博客类型
            css_selector = blog.get('css_selector')  # 获取 CSS 选择器（HTML 类型）
            use_proxy = blog.get('use_proxy', False)  # 是否默认走代理
            try:
                crawler = self.get_crawler(name, url, blog_type=blog_type,
                                           css_selector=css_selector,
                                           use_proxy=use_proxy)
                posts = crawler.fetch_latest_posts()
                results[name] = posts
            except Exception as e:
                print(f"爬取 {name} 失败: {e}")
                results[name] = []
        return results
