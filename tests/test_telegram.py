"""Telegram 通知模块单元测试"""
import pytest
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from telegram.error import TelegramError

from src.crawlers.base import BlogPost


class TestTelegramNotifier:
    """Telegram 通知器测试"""

    @pytest.fixture
    def notifier(self):
        """创建通知器实例（mock Bot 避免网络依赖）"""
        with patch('src.notifier.telegram.Bot') as mock_bot_class:
            mock_bot = MagicMock()
            mock_bot_class.return_value = mock_bot
            from src.notifier.telegram import TelegramNotifier
            notifier = TelegramNotifier(
                bot_token="test_token_123",
                chat_id="test_chat_id"
            )
            notifier.bot = mock_bot
            return notifier

    @pytest.fixture
    def sample_posts(self):
        """样例博客文章列表"""
        return [
            BlogPost(title="文章标题 1", url="https://example.com/post1"),
            BlogPost(title="文章标题 2", url="https://example.com/post2"),
        ]

    def test_format_message_with_posts(self, notifier, sample_posts):
        """测试格式化消息（有文章）"""
        message = notifier.format_message("测试博客", sample_posts)
        assert "测试博客" in message
        assert "文章标题 1" in message
        assert "文章标题 2" in message
        assert "https://example.com/post1" in message

    def test_format_message_empty_posts(self, notifier):
        """测试格式化消息（无文章）"""
        message = notifier.format_message("测试博客", [])
        assert message == ""

    def test_format_message_markdown_links(self, notifier, sample_posts):
        """测试消息包含 Markdown 链接格式"""
        message = notifier.format_message("测试博客", sample_posts)
        # 检查 Markdown 链接格式 [title](url)
        assert "[文章标题 1](https://example.com/post1)" in message

    @pytest.mark.asyncio
    async def test_send_message_async_success(self, notifier):
        """测试异步发送消息成功"""
        notifier.bot.send_message = AsyncMock(return_value=Mock())
        result = await notifier.send_message_async("测试消息")
        assert result is True
        notifier.bot.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_message_async_failure(self, notifier):
        """测试异步发送消息失败"""
        notifier.bot.send_message = AsyncMock(side_effect=TelegramError("发送失败"))
        result = await notifier.send_message_async("测试消息")
        assert result is False

    def test_send_message_sync(self, notifier):
        """测试同步发送消息"""
        with patch.object(notifier, 'send_message_async', new_callable=AsyncMock) as mock_async:
            mock_async.return_value = True
            result = notifier.send_message("测试消息")
            assert result is True

    def test_notify_new_posts_with_posts(self, notifier, sample_posts):
        """测试通知新文章（有文章）"""
        with patch.object(notifier, 'send_message') as mock_send:
            mock_send.return_value = True
            result = notifier.notify_new_posts("测试博客", sample_posts)
            assert result is True
            mock_send.assert_called_once()

    def test_notify_new_posts_empty(self, notifier):
        """测试通知新文章（无文章）"""
        with patch.object(notifier, 'send_message') as mock_send:
            result = notifier.notify_new_posts("测试博客", [])
            assert result is True
            mock_send.assert_not_called()


class TestTelegramNotifierIntegration:
    """Telegram 通知器集成测试（需要真实 token）"""

    @pytest.mark.integration
    @pytest.mark.skip(reason="需要真实的 Telegram Bot Token")
    def test_real_send_message(self):
        """测试真实发送消息"""
        from src.notifier.telegram import TelegramNotifier
        notifier = TelegramNotifier(
            bot_token="YOUR_REAL_TOKEN",
            chat_id="YOUR_REAL_CHAT_ID"
        )
        posts = [BlogPost(title="测试文章", url="https://example.com/test")]
        result = notifier.notify_new_posts("测试", posts)
        assert result is True
