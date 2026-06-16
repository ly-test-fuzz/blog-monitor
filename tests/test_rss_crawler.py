"""RSS 爬虫模块单元测试"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime
import requests
import feedparser

from src.crawlers.base import BlogPost
from src.crawlers.rss import RssCrawler


class TestRssCrawler:
    """RSS 爬虫测试"""

    @pytest.fixture
    def crawler(self):
        """创建爬虫实例"""
        session = requests.Session()
        proxy_session = requests.Session()
        config = {'crawler': {'timeout': 30, 'proxy': {'enabled': True}}}
        return RssCrawler(
            name='test_rss',
            base_url='https://example.com/rss',
            session=session,
            proxy_session=proxy_session,
            config=config
        )

    @pytest.fixture
    def sample_rss_feed(self):
        """RSS 2.0 样例 feed"""
        return '''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Test Feed</title>
        <link>https://example.com</link>
        <item>
            <title>文章标题 1</title>
            <link>https://example.com/post-1</link>
            <pubDate>Mon, 06 Apr 2025 10:00:00 +0000</pubDate>
        </item>
        <item>
            <title>文章标题 2</title>
            <link>https://example.com/post-2</link>
            <pubDate>Tue, 07 Apr 2025 11:00:00 +0000</pubDate>
        </item>
        <item>
            <title>文章标题 3</title>
            <link>https://example.com/post-3</link>
        </item>
    </channel>
</rss>'''

    @pytest.fixture
    def sample_atom_feed(self):
        """Atom 样例 feed"""
        return '''<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
    <title>Test Atom Feed</title>
    <entry>
        <title>Atom 文章 1</title>
        <link href="https://example.com/atom-post-1"/>
        <published>2025-04-06T10:00:00Z</published>
    </entry>
    <entry>
        <title>Atom 文章 2</title>
        <link href="https://example.com/atom-post-2"/>
        <updated>2025-04-07T11:00:00Z</updated>
    </entry>
</feed>'''

    def test_parse_rss_feed(self, crawler, sample_rss_feed):
        """测试解析 RSS feed"""
        posts = crawler.parse_page(sample_rss_feed)
        assert len(posts) == 3
        assert posts[0].title == "文章标题 1"
        assert posts[0].url == "https://example.com/post-1"
        assert posts[0].published_at is not None
        assert posts[2].published_at is None  # 无发布日期

    def test_parse_atom_feed(self, crawler, sample_atom_feed):
        """测试解析 Atom feed"""
        posts = crawler.parse_page(sample_atom_feed)
        assert len(posts) == 2
        assert posts[0].title == "Atom 文章 1"
        assert posts[0].url == "https://example.com/atom-post-1"
        assert posts[0].published_at is not None

    def test_fetch_latest_posts(self, crawler, sample_rss_feed):
        """测试获取最新文章"""
        with patch.object(crawler, 'fetch_with_retry') as mock_fetch:
            mock_fetch.return_value = sample_rss_feed
            posts = crawler.fetch_latest_posts(limit=2)
            assert len(posts) == 2
            assert posts[0].title == "文章标题 1"
            mock_fetch.assert_called_once_with(crawler.base_url)

    def test_parse_published_date(self, crawler):
        """测试解析发布日期"""
        # 创建 mock entry - FeedParserDict 支持属性访问
        entry = feedparser.FeedParserDict()
        entry.title = "Test"
        entry.link = "https://example.com"

        # 模拟 published_parsed - 使用实际的 struct_time
        from time import struct_time
        time_struct = struct_time(
            (2025, 4, 6, 10, 30, 0, 0, 96, 0)
        )
        # FeedParserDict 需要通过字典方式设置才能用 get() 获取
        entry['published_parsed'] = time_struct

        result = crawler._parse_published_date(entry)
        assert result is not None
        assert result.year == 2025
        assert result.month == 4
        assert result.day == 6
        assert result.hour == 10
        assert result.minute == 30

    def test_parse_published_date_none(self, crawler):
        """测试无发布日期的情况"""
        entry = feedparser.FeedParserDict()
        entry.title = "Test"
        entry.link = "https://example.com"

        result = crawler._parse_published_date(entry)
        assert result is None

    def test_skip_empty_entries(self, crawler):
        """测试跳过空条目"""
        rss_feed = '''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
    <channel>
        <title>Test Feed</title>
        <item>
            <title></title>
            <link>https://example.com/post-1</link>
        </item>
        <item>
            <title>有效文章</title>
            <link></link>
        </item>
        <item>
            <title>完整文章</title>
            <link>https://example.com/post-3</link>
        </item>
    </channel>
</rss>'''
        posts = crawler.parse_page(rss_feed)
        assert len(posts) == 1
        assert posts[0].title == "完整文章"

    def test_handle_bozo_feed(self, crawler):
        """测试处理格式错误的 feed（bozo）"""
        malformed_feed = '''<?xml version="1.0"?>
<rss>
    <channel>
        <item>
            <title>文章</title>
            <link>https://example.com/post</link>
        </item>
    </channel>
</rss>'''
        # feedparser 会标记 bozo 但仍尝试解析
        posts = crawler.parse_page(malformed_feed)
        # 应该能解析出文章（即使格式不完美）
        assert len(posts) >= 1


class TestRssCrawlerWithManager:
    """测试 RSS 爬虫与 Manager 的集成"""

    @pytest.fixture
    def manager_config(self):
        """管理器配置"""
        return {
            'crawler': {
                'timeout': 30,
                'user_agent': 'Mozilla/5.0',
                'proxy': {'enabled': False}
            },
            'blogs': [
                {'name': 'html_blog', 'url': 'https://html.example.com', 'enabled': True},
                {'name': 'rss_feed', 'url': 'https://rss.example.com/feed', 'type': 'rss', 'enabled': True},
            ]
        }

    def test_manager_registers_rss_crawler(self, manager_config):
        """测试 Manager 注册 RSS 爬虫"""
        from src.crawlers.manager import CrawlerManager

        manager = CrawlerManager(manager_config)
        manager.register_rss_crawler(RssCrawler)

        # 应该能获取 RSS 爬虫
        crawler = manager.get_crawler('rss_feed', 'https://rss.example.com/feed', blog_type='rss')
        assert isinstance(crawler, RssCrawler)
        assert crawler.name == 'rss_feed'

    def test_manager_fetch_all_with_rss(self, manager_config):
        """测试 Manager fetch_all 支持 RSS 类型"""
        from src.crawlers.manager import CrawlerManager

        manager = CrawlerManager(manager_config)
        manager.register_rss_crawler(RssCrawler)

        # 只测试 RSS 爬虫的获取逻辑
        sample_feed = '''<?xml version="1.0"?>
<rss><channel><item><title>Test</title><link>https://example.com</link></item></channel></rss>'''

        with patch.object(manager._rss_crawler_class, '__call__', side_effect=lambda *a, **kw: RssCrawler(*a, **kw)):
            with patch.object(RssCrawler, 'fetch_latest_posts', return_value=[BlogPost(title='Test', url='https://example.com')]):
                results = manager.fetch_all()
                assert 'rss_feed' in results


class TestRssIntegration:
    """RSS 爬虫集成测试（需要网络）"""

    @pytest.mark.integration
    @pytest.mark.skip(reason="需要网络连接")
    def test_real_rss_fetch(self):
        """测试真实获取 RSS feed"""
        session = requests.Session()
        session.headers.update({'User-Agent': 'Mozilla/5.0'})
        proxy_session = requests.Session()
        config = {'crawler': {'timeout': 30, 'proxy': {'enabled': False}}}

        crawler = RssCrawler(
            name='anquanke',
            base_url='https://api.anquanke.com/data/v1/rss',
            session=session,
            proxy_session=proxy_session,
            config=config
        )

        posts = crawler.fetch_latest_posts(limit=5)
        assert len(posts) > 0
        assert all(post.title for post in posts)
        assert all(post.url for post in posts)