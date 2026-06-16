"""通用 HTML 爬虫模块单元测试"""
import pytest
from unittest.mock import Mock, patch
import requests

from src.crawlers.base import BlogPost
from src.crawlers.html import HtmlCrawler


class TestHtmlCrawler:
    """通用 HTML 爬虫测试"""

    @pytest.fixture
    def crawler(self):
        """创建爬虫实例"""
        session = requests.Session()
        proxy_session = requests.Session()
        config = {
            'crawler': {'timeout': 30, 'proxy': {'enabled': True}},
            'css_selector': 'DIV[class="blog-header"]>A'
        }
        return HtmlCrawler(
            name='test_html',
            base_url='https://example.com/blog',
            session=session,
            proxy_session=proxy_session,
            config=config
        )

    @pytest.fixture
    def sample_html(self):
        """样例 HTML 页面"""
        return '''
        <html>
        <body>
            <div class="blog-header">
                <a href="/post-1">文章标题 1</a>
            </div>
            <div class="blog-header">
                <a href="/post-2">文章标题 2</a>
            </div>
            <div class="blog-header">
                <a href="/post-3">文章标题 3</a>
            </div>
        </body>
        </html>
        '''

    def test_css_to_xpath_simple(self, crawler):
        """测试简单 CSS 选择器转换"""
        # 类选择器 -> 使用 contains 以支持多类名
        xpath = crawler._css_to_xpath('.blog-link')
        assert 'contains(@class, "blog-link")' in xpath

    def test_css_to_xpath_child_selector(self, crawler):
        """测试子选择器转换"""
        css = 'DIV[class="blog-header"]>A'
        xpath = crawler._css_to_xpath(css)
        assert '/' in xpath  # 子选择器应转换为 /

    def test_css_to_xpath_attribute(self, crawler):
        """测试属性选择器转换"""
        css = 'A[href="/test"]'
        xpath = crawler._css_to_xpath(css)
        assert '@href=' in xpath

    def test_css_to_xpath_nth_child(self, crawler):
        """测试 nth-child 转换"""
        css = 'div > a:nth-child(2)'
        xpath = crawler._css_to_xpath(css)
        assert '[2]' in xpath

    def test_parse_page_with_css_selector(self, crawler, sample_html):
        """测试使用 CSS 选择器解析页面"""
        posts = crawler.parse_page(sample_html)
        assert len(posts) == 3
        assert posts[0].title == "文章标题 1"
        # URL 是相对于 base_url 的
        assert "post-1" in posts[0].url

    def test_fetch_latest_posts(self, crawler, sample_html):
        """测试获取最新文章"""
        with patch.object(crawler, 'fetch_with_retry') as mock_fetch:
            mock_fetch.return_value = sample_html
            posts = crawler.fetch_latest_posts(limit=2)
            assert len(posts) == 2
            mock_fetch.assert_called_once_with(crawler.base_url)

    def test_no_css_selector(self):
        """测试未配置 CSS 选择器的情况"""
        session = requests.Session()
        proxy_session = requests.Session()
        config = {'crawler': {'timeout': 30, 'proxy': {'enabled': True}}}
        crawler = HtmlCrawler(
            name='test_no_css',
            base_url='https://example.com',
            session=session,
            proxy_session=proxy_session,
            config=config
        )
        posts = crawler.fetch_latest_posts()
        assert len(posts) == 0

    def test_irreader_css_selectors(self):
        """测试 irreader 导出的 CSS 选择器格式"""
        session = requests.Session()
        proxy_session = requests.Session()

        # 测试 watchTowr 格式
        css_selector = 'ARTICLE[class="gh-card post"]>A[class="gh-card-link"]'
        config = {
            'crawler': {'timeout': 30},
            'css_selector': css_selector
        }
        crawler = HtmlCrawler(
            name='watchtowr',
            base_url='https://labs.watchtowr.com/',
            session=session,
            proxy_session=proxy_session,
            config=config
        )

        sample_html = '''
        <html><body>
            <article class="gh-card post">
                <a class="gh-card-link" href="/test-post/">Test Article</a>
            </article>
        </body></html>
        '''
        posts = crawler.parse_page(sample_html)
        assert len(posts) == 1
        assert posts[0].title == "Test Article"

    def test_irreader_complex_css(self):
        """测试 irreader 复杂 CSS 选择器"""
        session = requests.Session()
        proxy_session = requests.Session()

        # 测试 atum 格式（带 style 属性）
        css_selector = 'DIV[class="blog-header"]>A[style="color: inherit; text-decoration: none;"]'
        config = {
            'crawler': {'timeout': 30},
            'css_selector': css_selector
        }
        crawler = HtmlCrawler(
            name='atum',
            base_url='https://atum.li/cn/',
            session=session,
            proxy_session=proxy_session,
            config=config
        )

        sample_html = '''
        <html><body>
            <div class="blog-header">
                <a style="color: inherit; text-decoration: none;" href="/cn/blog/test/">测试文章</a>
            </div>
        </body></html>
        '''
        posts = crawler.parse_page(sample_html)
        assert len(posts) == 1

    def test_skip_empty_links(self, crawler):
        """测试跳过空链接"""
        html = '''
        <html><body>
            <div class="blog-header">
                <a href="/post-1">有效文章</a>
            </div>
            <div class="blog-header">
                <a href="">空链接</a>
            </div>
            <div class="blog-header">
                <a href="/post-2"></a>
            </div>
        </body></html>
        '''
        posts = crawler.parse_page(html)
        # 只应该返回有标题的链接
        assert len(posts) >= 1
        assert posts[0].title == "有效文章"


class TestHtmlCrawlerWithManager:
    """测试 HTML 爬虫与 Manager 的集成"""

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
                {'name': 'html_blog', 'url': 'https://html.example.com',
                 'type': 'html', 'css_selector': 'div > a', 'enabled': True},
            ]
        }

    def test_manager_registers_html_crawler(self, manager_config):
        """测试 Manager 注册 HTML 爬虫"""
        from src.crawlers.manager import CrawlerManager

        manager = CrawlerManager(manager_config)
        manager.register_html_crawler(HtmlCrawler)

        # 应该能获取 HTML 爬虫
        crawler = manager.get_crawler(
            'html_blog',
            'https://html.example.com',
            blog_type='html',
            css_selector='div > a'
        )
        assert isinstance(crawler, HtmlCrawler)
        assert crawler.css_selector == 'div > a'

    def test_manager_fetch_all_with_html(self, manager_config):
        """测试 Manager fetch_all 支持 HTML 类型"""
        from src.crawlers.manager import CrawlerManager

        manager = CrawlerManager(manager_config)
        manager.register_html_crawler(HtmlCrawler)

        sample_html = '''
        <html><body>
            <div><a href="/test">Test Post</a></div>
        </body></html>
        '''

        with patch.object(HtmlCrawler, 'fetch_with_retry', return_value=sample_html):
            results = manager.fetch_all()
            assert 'html_blog' in results


class TestHtmlIntegration:
    """HTML 爬虫集成测试（需要网络）"""

    @pytest.mark.integration
    @pytest.mark.skip(reason="需要网络连接")
    def test_real_html_fetch(self):
        """测试真实获取 HTML 页面"""
        session = requests.Session()
        session.headers.update({'User-Agent': 'Mozilla/5.0'})
        proxy_session = requests.Session()
        config = {
            'crawler': {'timeout': 30, 'proxy': {'enabled': False}},
            'css_selector': 'ARTICLE[class="gh-card post"]>A[class="gh-card-link"]'
        }

        crawler = HtmlCrawler(
            name='watchtowr',
            base_url='https://labs.watchtowr.com/',
            session=session,
            proxy_session=proxy_session,
            config=config
        )

        posts = crawler.fetch_latest_posts(limit=5)
        assert len(posts) > 0
        assert all(post.title for post in posts)
        assert all(post.url for post in posts)