"""爬虫模块单元测试"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import requests

from src.crawlers.base import BaseCrawler, BlogPost
from src.crawlers.html import HtmlCrawler


class TestBlogPost:
    """BlogPost 数据模型测试"""

    def test_create_blog_post(self):
        """测试创建博客文章对象"""
        post = BlogPost(title="Test Title", url="https://example.com/post")
        assert post.title == "Test Title"
        assert post.url == "https://example.com/post"

    def test_blog_post_equality(self):
        """测试博客文章相等性（基于 URL）"""
        post1 = BlogPost(title="Title 1", url="https://example.com/post")
        post2 = BlogPost(title="Title 2", url="https://example.com/post")
        assert post1 == post2

    def test_blog_post_hash(self):
        """测试博客文章哈希值"""
        post1 = BlogPost(title="Title 1", url="https://example.com/post")
        post2 = BlogPost(title="Title 2", url="https://example.com/post")
        assert hash(post1) == hash(post2)


class TestFetchWithRetry:
    """测试 fetch_with_retry 代理重试逻辑（基类行为，通过 HtmlCrawler 验证）"""

    @pytest.fixture
    def crawler(self):
        session = requests.Session()
        proxy_session = requests.Session()
        config = {
            'css_selector': 'a',
            'crawler': {'timeout': 30, 'proxy': {'enabled': True, 'url': 'socks5://127.0.0.1:7890'}}
        }
        return HtmlCrawler(
            name='test',
            base_url='https://example.com/',
            session=session,
            proxy_session=proxy_session,
            config=config
        )

    def test_fetch_success_without_proxy(self, crawler):
        """测试直接请求成功"""
        with patch.object(crawler.session, 'get') as mock_get:
            mock_response = Mock()
            mock_response.text = '<html></html>'
            mock_response.raise_for_status = Mock()
            mock_get.return_value = mock_response

            result = crawler.fetch_with_retry('https://example.com')
            assert result == '<html></html>'
            mock_get.assert_called_once()

    def test_fetch_retry_with_proxy(self, crawler):
        """测试直接请求失败后使用代理重试"""
        with patch.object(crawler.session, 'get') as mock_get, \
             patch.object(crawler.proxy_session, 'get') as mock_proxy_get:
            # 第一次请求失败
            mock_get.side_effect = Exception("Connection failed")
            # 代理请求成功
            mock_proxy_response = Mock()
            mock_proxy_response.text = '<html>proxy</html>'
            mock_proxy_response.raise_for_status = Mock()
            mock_proxy_get.return_value = mock_proxy_response

            result = crawler.fetch_with_retry('https://example.com')
            assert result == '<html>proxy</html>'
            mock_get.assert_called_once()
            mock_proxy_get.assert_called_once()
