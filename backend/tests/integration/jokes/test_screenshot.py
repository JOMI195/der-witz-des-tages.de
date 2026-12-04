from unittest.mock import MagicMock, patch

import requests

from jokes.sharableImage import screenshot


def test_endpoint_is_rewritten_to_the_chrome_service():
    response = MagicMock()
    response.json.return_value = {
        "webSocketDebuggerUrl": "ws://0.0.0.0:9222/devtools/x"
    }

    with patch("jokes.sharableImage.screenshot.requests.get", return_value=response):
        assert screenshot.get_chrome_browser_endpoint() == "ws://chrome:9222/devtools/x"


def test_unreachable_chrome_yields_no_endpoint():
    with patch(
        "jokes.sharableImage.screenshot.requests.get",
        side_effect=requests.ConnectionError,
    ):
        assert screenshot.get_chrome_browser_endpoint() is None


def test_screenshot_is_taken_over_cdp_and_the_browser_closed():
    playwright = MagicMock()
    browser = playwright.__enter__.return_value.chromium.connect_over_cdp.return_value
    page = browser.new_context.return_value.new_page.return_value
    page.screenshot.return_value = b"png"

    with (
        patch(
            "jokes.sharableImage.screenshot.sync_playwright", return_value=playwright
        ),
        patch(
            "jokes.sharableImage.screenshot.get_chrome_browser_endpoint",
            return_value="ws://chrome:9222/x",
        ),
    ):
        assert screenshot.capture_screenshot("<html></html>", (1080, 1920)) == b"png"

    browser.new_context.assert_called_once_with(
        viewport={"width": 1080, "height": 1920}
    )
    page.set_content.assert_called_once_with("<html></html>")
    page.screenshot.assert_called_once_with(type="jpeg", quality=92)
    browser.close.assert_called_once_with()


def test_no_chrome_means_no_screenshot():
    with (
        patch(
            "jokes.sharableImage.screenshot.sync_playwright", return_value=MagicMock()
        ),
        patch(
            "jokes.sharableImage.screenshot.get_chrome_browser_endpoint",
            return_value=None,
        ),
    ):
        assert screenshot.capture_screenshot("<html></html>") is None
