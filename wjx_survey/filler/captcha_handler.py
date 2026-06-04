"""
Captcha handler for WJX surveys
Handles smart verification popups and security checks
"""
import asyncio
import logging
import random

logger = logging.getLogger(__name__)

CAPTCHA_SELECTORS = [
    "#sm-btn-wrapper",
    ".sm-btn-wrapper",
    "[id*=\"sm-btn\"]",
    "#nc_1_wrapper",
    ".nc_wrapper",
    ".sm-pop-inner",
    ".captcha-box",
    ".verify-wrap",
]

SECURITY_TEXTS = [
    "点击开始智能验证",
    "点击完成验证",
    "请完成安全验证",
]

DIALOG_TEXTS = [
    "需要安全校验",
    "安全校验",
    "请重新提交",
]

SUCCESS_INDICATORS = [
    "提交成功",
    "您的答卷已经安全提交",
    "谢谢您的参与",
    "感谢您的配合",
    "提交答卷成功",
    "处理成功",
    "答卷已提交",
    "感谢您的参与",
]

SUCCESS_URL_KEYWORDS = ["complete", "finish", "s="]

SUCCESS_DOM_SELECTORS = [
    ".smile_icon",
    ".icon-smile",
    ".sm-success",
    "#divSuccess",
    ".submit-success",
    ".complete-page",
]

CONFIRM_BTN_SELECTORS = [
    ".layui-layer-btn0",
    ".ui-popup-btn",
    ".dialog-btn",
    ".jconfirm-btn",
    ".swal2-confirm",
]


async def detect_captcha(page):
    for sel in CAPTCHA_SELECTORS:
        try:
            el = page.locator(sel).first
            if await el.is_visible():
                return True
        except Exception:
            pass
    for text in SECURITY_TEXTS:
        try:
            if await page.get_by_text(text).count() > 0:
                return True
        except Exception:
            pass
    return False


async def handle_captcha(page, max_attempts=3):
    for attempt in range(max_attempts):
        logger.info("Captcha attempt %d/%d", attempt + 1, max_attempts)
        for sel in CAPTCHA_SELECTORS:
            try:
                el = page.locator(sel).first
                if await el.is_visible():
                    await el.scroll_into_view_if_needed()
                    await asyncio.sleep(0.5)
                    await el.click()
                    await asyncio.sleep(3)
                    if await check_success(page):
                        return True
            except Exception:
                pass
        for text in DIALOG_TEXTS:
            try:
                if await page.get_by_text(text).count() > 0:
                    await _dismiss_dialog(page)
                    await _resubmit(page)
                    await asyncio.sleep(4)
                    if await check_success(page):
                        return True
            except Exception:
                pass
        await asyncio.sleep(3)
    return False


async def _dismiss_dialog(page):
    for sel in CONFIRM_BTN_SELECTORS:
        try:
            el = page.locator(sel).first
            if await el.is_visible():
                await el.click()
                await asyncio.sleep(1)
                return
        except Exception:
            pass


async def _resubmit(page):
    for sel in ["#ctlNext", "#submit_button", ".submitBtn"]:
        try:
            el = page.locator(sel).first
            if await el.is_visible():
                await el.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
                await el.click()
                return
        except Exception:
            pass


async def check_success(page):
    url = page.url.lower()
    for kw in SUCCESS_URL_KEYWORDS:
        if kw in url:
            return True
    for sel in SUCCESS_DOM_SELECTORS:
        try:
            if await page.locator(sel).first.is_visible():
                return True
        except Exception:
            pass
    content = await page.content()
    for indicator in SUCCESS_INDICATORS:
        if indicator in content:
            try:
                if await page.locator(".field").count() == 0:
                    return True
            except Exception:
                pass
    return False
