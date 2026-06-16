"""通用 HTML 爬虫实现 - 使用配置化的 CSS 选择器解析页面"""
from typing import List
from urllib.parse import urljoin
from lxml import etree
import requests

from .base import BaseCrawler, BlogPost


class HtmlCrawler(BaseCrawler):
    """通用 HTML 爬虫，通过 CSS 选择器配置解析页面

    支持从 irreader 导出的 CSS 选择器格式，无需为每个网站编写专用爬虫。
    """

    def __init__(self, name: str, base_url: str, session: requests.Session,
                 proxy_session: requests.Session, config: dict):
        super().__init__(name, base_url, session, proxy_session, config)
        # CSS 选择器配置（从 config 或 blog 配置中获取）
        self.css_selector = config.get('css_selector', '')

    def fetch_latest_posts(self, limit: int = 10) -> List[BlogPost]:
        """获取最新的博客文章

        Args:
            limit: 获取文章数量限制

        Returns:
            博客文章列表
        """
        if not self.css_selector:
            print(f"[{self.name}] 未配置 CSS 选择器，无法解析页面")
            return []

        html = self.fetch_with_retry(self.base_url)
        posts = self.parse_page(html)
        return posts[:limit]


    def parse_page(self, html: str) -> List[BlogPost]:
        """使用 CSS 选择器解析页面

        Args:
            html: 页面 HTML 内容

        Returns:
            博客文章列表
        """
        tree = etree.HTML(html)
        posts = []

        # 将 CSS 选择器转换为 XPath
        # irreader 使用 CSS 选择器格式，需要转换为 lxml XPath
        xpath = self._css_to_xpath(self.css_selector)

        try:
            links = tree.xpath(xpath)
        except etree.XPathEvalError as e:
            print(f"[{self.name}] XPath 解析错误: {e}, 原始 CSS: {self.css_selector}")
            return posts

        for link in links:
            # 获取标题：优先取链接内的标题元素(h1-h6)以拿到干净标题，
            # 其次退回链接全文本，最后退回 title 属性。
            # 注意：link.text 可能是子元素前的空白换行（truthy 但 strip 后为空），
            # 不能直接用作判空依据，必须先规范化空白再判空。
            title = ''
            heading = link.xpath('.//h1 | .//h2 | .//h3 | .//h4 | .//h5 | .//h6')
            if heading:
                title = heading[0].xpath('string(.)')
            if not title or not title.strip():
                title = link.xpath('string(.)')
            if not title or not title.strip():
                title = link.get('title', '')

            # 规范化空白：合并换行/连续空格
            title = ' '.join((title or '').split())
            url = link.get('href', '')

            if not title or not url:
                continue

            full_url = urljoin(self.base_url, url)

            posts.append(BlogPost(title=title, url=full_url))

        return posts

    def _css_to_xpath(self, css_selector: str) -> str:
        """将 CSS 选择器转换为 XPath

        支持 irreader 导出的 CSS 选择器格式：
        - 类选择器: .class -> [contains(@class, "class")]
        - ID 选择器: #id -> [@id="id"]
        - 属性选择器: [attr="value"] -> [@attr="value"]
        - 子选择器: parent > child -> parent/child
        - 后代选择器: parent child -> parent//child
        - nth-child: :nth-child(n) -> [n]

        Args:
            css_selector: CSS 选择器字符串

        Returns:
            XPath 表达式
        """
        if not css_selector:
            return ''

        import re

        # 先提取属性选择器（保护其中的空格）
        attr_pattern = r'\[([a-zA-Z_-][a-zA-Z0-9_-]*)="([^"]*)"\]'
        attr_matches = list(re.finditer(attr_pattern, css_selector))

        # 保护属性值中的空格，用占位符替换
        protected = css_selector
        placeholders = {}
        for i, match in enumerate(attr_matches):
            placeholder = f'__ATTR{i}__'
            placeholders[placeholder] = match.group(0)
            protected = protected.replace(match.group(0), placeholder)

        # 标准化子选择器：确保 > 两边没有多余空格
        # 先移除 > 两边的空格
        protected = re.sub(r'\s*>\s*', '/', protected)

        # 处理后代选择器 (空格)
        # 按空格分割，过滤空字符串，用 // 连接
        parts = [p for p in protected.split() if p]
        if len(parts) > 1:
            protected = '//'.join(parts)

        # 还原属性选择器
        for placeholder, original in placeholders.items():
            protected = protected.replace(placeholder, original)

        xpath = protected

        # 处理 .class 形式 -> contains(@class, "class")
        xpath = re.sub(r'\.([a-zA-Z_-][a-zA-Z0-9_-]*)', r'[contains(@class, "\1")]', xpath)

        # 处理 ID 选择器 (#id)
        xpath = re.sub(r'#([a-zA-Z_-][a-zA-Z0-9_-]*)', r'[@id="\1"]', xpath)

        # 处理属性选择器 [attr="value"] -> [@attr="value"]
        # 对于 class 属性，使用 contains 以支持多类名
        xpath = re.sub(r'\[class="([^"]*)"\]', r'[contains(@class, "\1")]', xpath)
        xpath = re.sub(r'\[([a-zA-Z_-][a-zA-Z0-9_-]*)=', r'[@\1=', xpath)

        # 处理 :nth-child(n)
        xpath = re.sub(r':nth-child\((\d+)\)', r'[\1]', xpath)

        # 处理 :first-child -> [1]
        xpath = xpath.replace(':first-child', '[1]')

        # 处理 :last-child -> last()
        xpath = xpath.replace(':last-child', '[last()]')

        # 将元素标签名转换为小写（XPath 对 HTML 元素名大小写敏感）
        xpath = re.sub(r'(^|//|/)([A-Z][A-Z0-9]*)', lambda m: m.group(1) + m.group(2).lower(), xpath)

        # 添加根路径前缀
        if not xpath.startswith('/'):
            xpath = '//' + xpath

        return xpath