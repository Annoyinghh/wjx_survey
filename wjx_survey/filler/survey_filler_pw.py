"""
Playwright-based survey filler for WJX
Translates Selenium logic to async Playwright with Browser Context pooling
"""
import asyncio
import json
import logging
import random
import time
import traceback

from playwright.async_api import BrowserContext, Page

from .captcha_handler import detect_captcha, handle_captcha, check_success
from .browser_pool import BrowserPool

try:
    from ai_answer import AIAnswerGenerator
    _ai_gen = AIAnswerGenerator()
except Exception:
    _ai_gen = None

logger = logging.getLogger(__name__)


class PlaywrightFiller:
    def __init__(self, pool: BrowserPool, proxy: str = None):
        self.pool = pool
        self.proxy = proxy
        self.use_ai = False
        self.weights = {}
        self._context = None
        self._page = None

    async def fill_survey(self, url: str, weights: dict = None) -> bool:
        if weights:
            self.weights = weights
        try:
            self._context = self.pool.get_context(proxy=self.proxy)
            self._page = await self._context.new_page()
            clean_url = url.split("#")[0]
            logger.info("Opening survey: %s", clean_url)
            await self._page.goto(clean_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(random.uniform(2, 4))
            await self._page.wait_for_selector(".field", timeout=15000)
            field_count = await self._page.locator(".field").count()
            logger.info("Survey has %d questions", field_count)

            page_num = 1
            max_pages = 10
            page_retry = 0
            max_retries = 3

            while page_num <= max_pages:
                logger.info("Filling page %d (retry %d/%d)", page_num, page_retry, max_retries)
                filled = await self._fill_current_page()
                await asyncio.sleep(random.uniform(0.5, 1.5))
                next_btn, btn_text = await self._find_next_button()
                if not next_btn:
                    logger.warning("No next/submit button found")
                    await self._try_fallback_submit()
                    break
                await next_btn.scroll_into_view_if_needed()
                await asyncio.sleep(random.uniform(0.3, 0.8))

                is_submit = "submit" in btn_text.lower()
                if is_submit:
                    logger.info("Submit button found, submitting...")
                    await next_btn.click()
                    break
                else:
                    logger.info("Next page button: %s", btn_text)
                    page_before = await self._get_cur_page_js()
                    await next_btn.click()
                    await asyncio.sleep(2)
                    validation_failed = await self._check_validation_errors()
                    if not validation_failed:
                        page_after = await self._get_cur_page_js()
                        if page_before >= 0 and page_after >= 0 and page_before == page_after:
                            validation_failed = True
                    if validation_failed:
                        page_retry += 1
                        if page_retry >= max_retries:
                            logger.warning("Max retries reached, skipping")
                            return False
                        await self._dismiss_popups()
                        continue
                    page_retry = 0
                    for _ in range(5):
                        cnt = await self._count_visible_questions()
                        if cnt > 0:
                            break
                        await asyncio.sleep(1)
                    page_num += 1

            await asyncio.sleep(4)
            success = await check_success(self._page)
            if not success:
                success = await handle_captcha(self._page, max_attempts=3)
            if success:
                logger.info("Survey submitted successfully!")
            else:
                logger.warning("Could not confirm submission")
                try:
                    await self._page.screenshot(path=f"failure_pw_{int(time.time())}.png")
                except Exception:
                    pass
            return success
        except Exception as e:
            logger.error("Survey fill error: %s", e)
            traceback.print_exc()
            return False
        finally:
            await self._cleanup()

    async def _fill_current_page(self) -> int:
        total_filled = 0
        filled_ids = set()
        for scan in range(1, 6):
            round_filled = 0
            fields = await self._page.locator(".field").all()
            for field in fields:
                try:
                    if not await field.is_visible():
                        continue
                    q_id = await field.get_attribute("id") or ""
                    if q_id in filled_ids:
                        continue
                    if await self._is_already_answered(field):
                        continue
                    await field.scroll_into_view_if_needed()
                    await asyncio.sleep(random.uniform(0.05, 0.15))
                    filled = await self._fill_question(field, q_id)
                    if filled:
                        filled_ids.add(q_id)
                        round_filled += 1
                        total_filled += 1
                except Exception as e:
                    logger.debug("Error filling question: %s", e)
                    continue
            logger.info("Scan %d: filled %d questions", scan, round_filled)
            if round_filled == 0 and scan >= 2:
                break
        return total_filled

    async def _fill_question(self, field, q_id: str) -> bool:
        matrix_table = field.locator("table, .tablelist, .matrix-table")
        if await matrix_table.count() > 0:
            rows = await field.locator("tr").all()
            rows_with_radios = []
            for row in rows:
                try:
                    if not await row.is_visible():
                        continue
                    radios = row.locator(".rate-off, a.jqRadio, .jqRadio, .scale-rating a, td a.jqCheckbox, td a.jqRadio")
                    count = await radios.count()
                    if count > 0:
                        rows_with_radios.append((row, radios))
                except Exception:
                    pass
            if len(rows_with_radios) >= 2:
                return await self._fill_matrix(q_id, rows_with_radios)

        options = field.locator(".ui-radio, .ui-checkbox, .jqRadio, .jqCheckbox, ul.ulradiocheck li")
        opt_count = await options.count()
        if opt_count > 0:
            return await self._fill_choice(q_id, options)

        inputs = field.locator("input[type=\"text\"], textarea")
        if await inputs.count() > 0:
            return await self._fill_text(field, q_id, inputs)

        sort_items = field.locator(".ui-li-static, .sortable li")
        sort_count = await sort_items.count()
        if sort_count > 1:
            return await self._fill_sorting(q_id, sort_items, sort_count)

        rates = field.locator(".rate-off, .scale-rating a")
        rate_count = await rates.count()
        if rate_count > 0:
            await rates.nth(random.randint(0, rate_count - 1)).click()
            return True

        selects = field.locator("select")
        if await selects.count() > 0:
            return await self._fill_select(selects)
        return False

    async def _fill_choice(self, q_id: str, options) -> bool:
        count = await options.count()
        if q_id and q_id in self.weights:
            weight_map = self.weights[q_id]
            indices = list(weight_map.keys())
            weights_vals = list(weight_map.values())
            total = sum(weights_vals)
            if total > 0:
                probs = [w / total for w in weights_vals]
                chosen_idx = int(random.choices(indices, weights=probs, k=1)[0])
                if 0 <= chosen_idx < count:
                    await options.nth(chosen_idx).click()
                    return True
        await options.nth(random.randint(0, count - 1)).click()
        return True

    async def _fill_text(self, field, q_id: str, inputs) -> bool:
        filled = False
        count = await inputs.count()
        for i in range(count):
            inp = inputs.nth(i)
            try:
                if not await inp.is_visible():
                    continue
                val = await inp.input_value()
                if val:
                    continue
                answer = await self._generate_answer(field)
                await inp.fill(answer)
                await inp.evaluate("el => { el.dispatchEvent(new Event('input', {bubbles:true})); el.dispatchEvent(new Event('change', {bubbles:true})); el.dispatchEvent(new Event('blur', {bubbles:true})); }")
                filled = True
            except Exception:
                try:
                    await inp.evaluate("(el, val) => { el.value = val; el.dispatchEvent(new Event('input', {bubbles:true})); el.dispatchEvent(new Event('change', {bubbles:true})); }", answer)
                    filled = True
                except Exception:
                    pass
        return filled

    async def _fill_matrix(self, q_id: str, rows_with_radios) -> bool:
        filled_rows = 0
        for row, radios in rows_with_radios:
            try:
                checked = row.locator(".rate-on, .jqChecked, .rate-hover")
                if await checked.count() > 0:
                    continue
                count = await radios.count()
                if count > 0:
                    chosen = radios.nth(random.randint(0, count - 1))
                    await chosen.scroll_into_view_if_needed()
                    await asyncio.sleep(random.uniform(0.03, 0.08))
                    await chosen.click()
                    await asyncio.sleep(random.uniform(0.05, 0.1))
                    filled_rows += 1
            except Exception:
                pass
        return filled_rows > 0

    async def _fill_sorting(self, q_id: str, sort_items, total: int) -> bool:
        indices = list(range(total))
        random.shuffle(indices)
        clicked = 0
        for idx in indices:
            item = sort_items.nth(idx)
            try:
                cls = await item.get_attribute("class") or ""
                if "check" in cls:
                    continue
                await item.scroll_into_view_if_needed()
                await asyncio.sleep(random.uniform(0.05, 0.1))
                await item.click()
                await asyncio.sleep(random.uniform(0.08, 0.15))
                cls = await item.get_attribute("class") or ""
                if "check" not in cls:
                    await item.evaluate("el => el.dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true, view:window}))")
                    await asyncio.sleep(0.1)
                clicked += 1
            except Exception:
                pass
        return clicked > 0

    async def _fill_select(self, selects) -> bool:
        filled = False
        count = await selects.count()
        for i in range(count):
            sel = selects.nth(i)
            try:
                if not await sel.is_visible():
                    continue
                opts = sel.locator("option")
                opt_count = await opts.count()
                valid = []
                for j in range(opt_count):
                    v = await opts.nth(j).get_attribute("value") or ""
                    if v and v != "0":
                        valid.append(j)
                if valid:
                    await sel.select_option(index=random.choice(valid))
                    await sel.evaluate("el => el.dispatchEvent(new Event('change', {bubbles:true}))")
                    filled = True
            except Exception:
                pass
        return filled

    async def _generate_answer(self, field) -> str:
        if _ai_gen:
            try:
                label = field.locator(".field-label")
                if await label.count() > 0:
                    q_text = await label.first.text_content()
                    if q_text:
                        return _ai_gen.generate_answer(q_text.strip())
            except Exception:
                pass
        label_text = ""
        try:
            label = field.locator(".field-label")
            if await label.count() > 0:
                label_text = (await label.first.text_content() or "").lower()
        except Exception:
            pass
        if any(x in label_text for x in ["姓名", "名字", "联系人", "你的名字", "您的名字"]):
            surnames = ["张","王","李","赵","陈","刘","杨","黄","周","吴","徐","孙","马","朱"]
            given = ["伟","芳","娜","敏","静","杰","强","丽","艳","洋","明","勇","军","平","东","健"]
            name = random.choice(surnames) + random.choice(given)
            if random.random() > 0.5:
                name += random.choice(given)
            return name
        if any(x in label_text for x in ["手机", "电话", "联系电话", "联系方式"]):
            return "1" + random.choice(["3","5","7","8","9"]) + "".join(random.choices("0123456789", k=9))
        if any(x in label_text for x in ["邮箱", "email", "电子邮箱"]):
            return "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=8)) + random.choice(["@qq.com", "@163.com"])
        return random.choice(["满意", "挺好的", "支持", "不错", "挺满意"])

    async def _is_already_answered(self, field) -> bool:
        checked = field.locator(".jqChecked, .ui-radio-on, .ui-checkbox-on")
        if await checked.count() > 0:
            return True
        inputs = field.locator("input[type=\"text\"], textarea")
        for i in range(await inputs.count()):
            try:
                inp = inputs.nth(i)
                if await inp.is_visible():
                    val = await inp.input_value()
                    if val:
                        return True
            except Exception:
                pass
        return False

    async def _find_next_button(self):
        for btn_id in ["#ctlNext", "#divNext"]:
            try:
                el = self._page.locator(btn_id)
                if await el.count() > 0:
                    first = el.first
                    if await first.is_visible():
                        text = (await first.text_content() or "").strip()
                        return first, text
            except Exception:
                pass
        try:
            submit = self._page.locator("input[type=\"submit\"], button[type=\"submit\"], .submitBtn")
            if await submit.count() > 0:
                text = (await submit.first.text_content() or "").strip()
                return submit.first, text
        except Exception:
            pass
        return None, ""

    async def _get_cur_page_js(self) -> int:
        try:
            return await self._page.evaluate("typeof cur_page !== 'undefined' ? cur_page : -1")
        except Exception:
            return -1

    async def _check_validation_errors(self) -> bool:
        errors = self._page.locator(".ui-popup-active, .layui-layer, .error-tip, .field-error, .err-tip, .jqErrTip, .divErrTip")
        for i in range(await errors.count()):
            try:
                el = errors.nth(i)
                if await el.is_visible():
                    text = (await el.text_content() or "").strip()
                    if text:
                        return True
            except Exception:
                pass
        return False

    async def _dismiss_popups(self):
        btns = self._page.locator(".layui-layer-btn0, .ui-popup-btn, .layui-layer-close")
        for i in range(await btns.count()):
            try:
                el = btns.nth(i)
                if await el.is_visible():
                    await el.click()
                    await asyncio.sleep(0.3)
            except Exception:
                pass

    async def _try_fallback_submit(self):
        btns = self._page.locator("input[type=\"submit\"], button[type=\"submit\"], .submitBtn")
        if await btns.count() > 0:
            await btns.first.click()

    async def _count_visible_questions(self) -> int:
        fields = self._page.locator(".field")
        count = 0
        for i in range(await fields.count()):
            try:
                if await fields.nth(i).is_visible():
                    count += 1
            except Exception:
                pass
        return count

    async def _cleanup(self):
        if self._context:
            try:
                self.pool.release_context(self._context)
            except Exception:
                pass
            self._context = None
            self._page = None
