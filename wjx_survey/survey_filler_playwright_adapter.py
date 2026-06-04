import logging
import random
import time
import traceback

logger = logging.getLogger(__name__)

try:
    from ai_answer import AIAnswerGenerator
    _ai_gen = AIAnswerGenerator()
except Exception:
    _ai_gen = None


class SurveyFillerPlaywright:
    def __init__(self):
        self.use_ai = False
        self.weights = {}
        self._browser = None
        self._context = None
        self._page = None
        self._pw = None

    def _launch(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(
            channel="chrome",
            headless=False,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu",
                  "--disable-blink-features=AutomationControlled",
                  "--headless=new",
                  "--window-size=1920,1080"]
        )
        self._context = self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"),
        )
        self._page = self._context.new_page()

    def fill_survey(self, url, weights=None):
        if weights:
            self.weights = weights
        try:
            self._launch()
            clean_url = url.split("#")[0]
            print(f"[PW] Opening: {clean_url}")
            self._page.goto(clean_url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(random.uniform(2, 4))
            self._page.wait_for_selector(".field", timeout=15000)
            fc = self._page.locator(".field").count()
            print(f"[PW] {fc} questions found")

            page_num = 1
            page_retry = 0
            while page_num <= 10:
                print(f"[PW] Page {page_num} (retry {page_retry}/3)")
                self._fill_page()
                time.sleep(random.uniform(0.5, 1.5))
                btn, txt = self._find_btn()
                if not btn:
                    self._fallback_submit()
                    break
                btn.scroll_into_view_if_needed()
                time.sleep(random.uniform(0.3, 0.8))
                if "submit" in txt.lower():
                    print("[PW] Submitting...")
                    btn.click()
                    break
                pb = self._cur_page()
                btn.click()
                time.sleep(2)
                vf = self._check_validation()
                if not vf:
                    pa = self._cur_page()
                    if pb >= 0 and pa >= 0 and pb == pa:
                        vf = True
                if vf:
                    page_retry += 1
                    if page_retry >= 3:
                        return False
                    self._dismiss()
                    continue
                page_retry = 0
                for _ in range(5):
                    if self._vis_count() > 0:
                        break
                    time.sleep(1)
                page_num += 1

            time.sleep(4)
            ok = self._success()
            if not ok:
                ok = self._captcha(3)
            print("[PW] Success!" if ok else "[PW] Failed")
            return ok
        except Exception as e:
            print(f"[PW] Error: {e}")
            traceback.print_exc()
            return False

    def _fill_page(self):
        filled_ids = set()
        for scan in range(1, 6):
            rf = 0
            for field in self._page.locator(".field").all():
                try:
                    if not field.is_visible():
                        continue
                    qid = field.get_attribute("id") or ""
                    if qid in filled_ids or self._answered(field):
                        continue
                    field.scroll_into_view_if_needed()
                    time.sleep(random.uniform(0.05, 0.15))
                    if self._fill_q(field, qid):
                        filled_ids.add(qid)
                        rf += 1
                except Exception:
                    continue
            if rf == 0 and scan >= 2:
                break

    def _fill_q(self, field, qid):
        mx = field.locator("table, .tablelist, .matrix-table")
        if mx.count() > 0:
            rows = []
            for row in field.locator("tr").all():
                try:
                    if not row.is_visible():
                        continue
                    r = row.locator(".rate-off, a.jqRadio, .jqRadio, .scale-rating a, td a.jqCheckbox, td a.jqRadio")
                    if r.count() > 0:
                        rows.append((row, r))
                except Exception:
                    pass
            if len(rows) >= 2:
                n = 0
                for row, radios in rows:
                    try:
                        ck = row.locator(".rate-on, .jqChecked, .rate-hover")
                        if ck.count() > 0:
                            continue
                        c = radios.count()
                        if c > 0:
                            radios.nth(random.randint(0, c-1)).click()
                            time.sleep(random.uniform(0.05, 0.1))
                            n += 1
                    except Exception:
                        pass
                if n > 0:
                    return True

        opts = field.locator(".ui-radio, .ui-checkbox, .jqRadio, .jqCheckbox, ul.ulradiocheck li")
        if opts.count() > 0:
            c = opts.count()
            if qid and qid in self.weights:
                wm = self.weights[qid]
                idx = list(wm.keys())
                wv = list(wm.values())
                t = sum(wv)
                if t > 0:
                    ci = int(random.choices(idx, weights=[w/t for w in wv], k=1)[0])
                    if 0 <= ci < c:
                        opts.nth(ci).click()
                        return True
            opts.nth(random.randint(0, c-1)).click()
            return True

        inputs = field.locator("input[type=\"text\"], textarea")
        if inputs.count() > 0:
            for i in range(inputs.count()):
                inp = inputs.nth(i)
                try:
                    if not inp.is_visible() or inp.input_value():
                        continue
                    ans = self._answer(field)
                    inp.fill(ans)
                    inp.evaluate("el=>{el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));el.dispatchEvent(new Event('blur',{bubbles:true}));}")
                except Exception:
                    try:
                        inp.evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));}", ans)
                    except Exception:
                        pass
            return True

        srt = field.locator(".ui-li-static, .sortable li")
        if srt.count() > 1:
            ids = list(range(srt.count()))
            random.shuffle(ids)
            for idx in ids:
                item = srt.nth(idx)
                try:
                    cls = item.get_attribute("class") or ""
                    if "check" in cls:
                        continue
                    item.scroll_into_view_if_needed()
                    item.click()
                    time.sleep(random.uniform(0.08, 0.15))
                    cls = item.get_attribute("class") or ""
                    if "check" not in cls:
                        item.evaluate("el=>el.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,view:window}))")
                except Exception:
                    pass
            return True

        rates = field.locator(".rate-off, .scale-rating a")
        if rates.count() > 0:
            rates.nth(random.randint(0, rates.count()-1)).click()
            return True

        sels = field.locator("select")
        if sels.count() > 0:
            for i in range(sels.count()):
                sel = sels.nth(i)
                try:
                    if not sel.is_visible():
                        continue
                    ops = sel.locator("option")
                    valid = [j for j in range(ops.count()) if (ops.nth(j).get_attribute("value") or "") not in ("", "0")]
                    if valid:
                        sel.select_option(index=random.choice(valid))
                        sel.evaluate("el=>el.dispatchEvent(new Event('change',{bubbles:true}))")
                except Exception:
                    pass
            return True
        return False

    def _answer(self, field):
        if _ai_gen:
            try:
                lb = field.locator(".field-label")
                if lb.count() > 0:
                    t = lb.first.text_content()
                    if t:
                        return _ai_gen.generate_answer(t.strip())
            except Exception:
                pass
        lt = ""
        try:
            lb = field.locator(".field-label")
            if lb.count() > 0:
                lt = (lb.first.text_content() or "").lower()
        except Exception:
            pass
        s = ["张","王","李","赵","陈","刘","杨","黄","周","吴","徐","孙","马","朱"]
        g = ["伟","芳","娜","敏","静","杰","强","丽","艳","洋","明","勇","军","平","东","健"]
        if any(x in lt for x in ["姓名","名字","联系人","你的名字","您的名字"]):
            nm = random.choice(s) + random.choice(g)
            if random.random() > 0.5: nm += random.choice(g)
            return nm
        if any(x in lt for x in ["手机","电话","联系电话","联系方式"]):
            return "1" + random.choice(["3","5","7","8","9"]) + "".join(random.choices("0123456789", k=9))
        if any(x in lt for x in ["邮箱","email","电子邮箱"]):
            return "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=8)) + random.choice(["@qq.com","@163.com"])
        return random.choice(["满意","挺好的","支持","不错","挺满意"])

    def _answered(self, field):
        ck = field.locator(".jqChecked, .ui-radio-on, .ui-checkbox-on")
        if ck.count() > 0: return True
        inputs = field.locator("input[type=\"text\"], textarea")
        for i in range(inputs.count()):
            try:
                inp = inputs.nth(i)
                if inp.is_visible() and inp.input_value(): return True
            except Exception: pass
        return False

    def _find_btn(self):
        for bid in ["#ctlNext", "#divNext"]:
            try:
                el = self._page.locator(bid)
                if el.count() > 0 and el.first.is_visible():
                    return el.first, (el.first.text_content() or "").strip()
            except Exception: pass
        try:
            sub = self._page.locator("input[type=\"submit\"], button[type=\"submit\"], .submitBtn")
            if sub.count() > 0:
                return sub.first, (sub.first.text_content() or "").strip()
        except Exception: pass
        return None, ""

    def _cur_page(self):
        try: return self._page.evaluate("typeof cur_page!=='undefined'?cur_page:-1")
        except Exception: return -1

    def _check_validation(self):
        errs = self._page.locator(".ui-popup-active,.layui-layer,.error-tip,.field-error,.err-tip,.jqErrTip,.divErrTip")
        for i in range(errs.count()):
            try:
                el = errs.nth(i)
                if el.is_visible() and (el.text_content() or "").strip(): return True
            except Exception: pass
        return False

    def _dismiss(self):
        for i in range(self._page.locator(".layui-layer-btn0,.ui-popup-btn,.layui-layer-close").count()):
            try:
                el = self._page.locator(".layui-layer-btn0,.ui-popup-btn,.layui-layer-close").nth(i)
                if el.is_visible(): el.click(); time.sleep(0.3)
            except Exception: pass

    def _fallback_submit(self):
        btns = self._page.locator("input[type=\"submit\"], button[type=\"submit\"], .submitBtn")
        if btns.count() > 0: btns.first.click()

    def _vis_count(self):
        n = 0
        for i in range(self._page.locator(".field").count()):
            try:
                if self._page.locator(".field").nth(i).is_visible(): n += 1
            except Exception: pass
        return n

    def _success(self):
        url = self._page.url.lower()
        for kw in ["complete","finish","s="]:
            if kw in url: return True
        for sel in [".smile_icon",".icon-smile",".sm-success","#divSuccess",".submit-success",".complete-page"]:
            try:
                if self._page.locator(sel).first.is_visible(): return True
            except Exception: pass
        content = self._page.content()
        for ind in ["提交成功","您的答卷已经安全提交","谢谢您的参与","感谢您的配合","答卷已提交"]:
            if ind in content:
                try:
                    if self._page.locator(".field").count() == 0: return True
                except Exception: pass
        return False

    def _captcha(self, attempts=3):
        for _ in range(attempts):
            for sel in ["#sm-btn-wrapper",".sm-btn-wrapper","[id*=\"sm-btn\"]","#nc_1_wrapper",".nc_wrapper",".captcha-box",".verify-wrap"]:
                try:
                    el = self._page.locator(sel).first
                    if el.is_visible():
                        el.scroll_into_view_if_needed(); time.sleep(0.5)
                        el.click(); print(f"[PW] Captcha clicked: {sel}"); time.sleep(3)
                        if self._success(): return True
                except Exception: pass
            for txt in ["需要安全校验","安全校验","请重新提交"]:
                try:
                    if self._page.get_by_text(txt).count() > 0:
                        for bs in [".layui-layer-btn0",".ui-popup-btn",".layui-layer-close"]:
                            try:
                                b = self._page.locator(bs).first
                                if b.is_visible(): b.click(); time.sleep(1); break
                            except Exception: pass
                        for ss in ["#ctlNext","#submit_button",".submitBtn"]:
                            try:
                                s = self._page.locator(ss).first
                                if s.is_visible(): s.click(); time.sleep(4)
                                if self._success(): return True
                            except Exception: pass
                except Exception: pass
            time.sleep(3)
        return False

    def close(self):
        try:
            if self._browser: self._browser.close()
            if self._pw: self._pw.stop()
        except Exception: pass
        self._browser = self._context = self._page = self._pw = None
