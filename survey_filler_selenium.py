import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import random
import json
import traceback
import threading
import os

# 导入智能答案生成器
try:
    from ai_answer import AIAnswerGenerator
    _ai_gen = AIAnswerGenerator()
except Exception:
    _ai_gen = None

# 全局锁，防止多线程同时初始化 chromedriver 导致文件冲突
_driver_init_lock = threading.Lock()

class SurveyFillerSelenium:
    def __init__(self):
        self.use_ai = False
        self.weights = {}
        self.driver = None

    def _init_driver(self):
        # 检查已有的 chromedriver，避免每次联网下载
        existing_driver = os.path.join(
            os.environ.get('APPDATA', ''),
            'undetected_chromedriver', 'undetected_chromedriver.exe'
        )
        
        max_retries = 3
        for attempt in range(max_retries):
            # 必须在循环内创建 ChromeOptions，防止重试时报 'you cannot reuse the ChromeOptions object' 错误
            options = uc.ChromeOptions()
            options.add_argument('--headless=new')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--disable-blink-features=AutomationControlled')

            try:
                with _driver_init_lock:
                    kwargs = {
                        'options': options,
                        'version_main': 148,
                        'use_subprocess': True,
                    }
                    # 如果已有 chromedriver，直接使用，跳过联网下载
                    if os.path.exists(existing_driver):
                        kwargs['driver_executable_path'] = existing_driver
                        print(f"使用已有 chromedriver: {existing_driver}")
                    
                    self.driver = uc.Chrome(**kwargs)
                self.driver.set_page_load_timeout(30)
                return  # 成功，直接返回
            except Exception as e:
                print(f"初始化 Chrome 第 {attempt + 1} 次尝试失败: {e}")
                
                # 如果是因为 chromedriver 与 Chrome 浏览器版本不匹配 (session not created)
                if "session not created" in str(e).lower() or "chromedriver" in str(e).lower():
                    if os.path.exists(existing_driver):
                        try:
                            print(f"检测到已有的 chromedriver 与当前 Chrome 浏览器版本不匹配，正在删除以触发重新下载: {existing_driver}")
                            os.remove(existing_driver)
                        except Exception as del_err:
                            print(f"删除不匹配的 chromedriver 失败: {del_err}")
                            
                if attempt < max_retries - 1:
                    time.sleep(2 * (attempt + 1))
                else:
                    raise

    def _safe_click(self, element):
        """安全点击：先尝试普通点击，失败则用 JS 点击"""
        try:
            element.click()
        except Exception:
            self.driver.execute_script("arguments[0].click();", element)

    def _fill_current_page_questions(self):
        """填写当前页面上可见的问题 (支持动态显示/关联逻辑)"""
        total_filled = 0
        max_scans = 5
        
        # 辅助函数获取当前可见问题的唯一标识列表
        def get_visible_sig():
            sig = []
            questions = self.driver.find_elements(By.CSS_SELECTOR, '.field')
            for idx, q in enumerate(questions):
                try:
                    if q.is_displayed():
                        q_id = q.get_attribute('id') or f"index_{idx}"
                        sig.append(q_id)
                except Exception:
                    pass
            return sig

        filled_q_ids = set()
        scan_signatures = {}
        
        for scan_count in range(1, max_scans + 1):
            # 执行这一轮的填写
            questions = self.driver.find_elements(By.CSS_SELECTOR, '.field')
            round_filled = 0
            
            for q in questions:
                try:
                    if not q.is_displayed():
                        continue
                        
                    q_id = q.get_attribute('id') or ''
                    
                    # 避免本函数已填过的题目二次填写
                    if q_id in filled_q_ids:
                        continue
                    
                    # 检查该题是否已经有选中的答案或输入框有值
                    already_selected = q.find_elements(By.CSS_SELECTOR, '.jqChecked, .ui-radio-on, .ui-checkbox-on')
                    has_input_value = False
                    inputs = q.find_elements(By.CSS_SELECTOR, 'input[type="text"], textarea')
                    for inp in inputs:
                        if inp.is_displayed() and inp.get_attribute('value'):
                            has_input_value = True
                            break
                    
                    if already_selected or has_input_value:
                        continue
                    
                    # 滚动并填写
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", q)
                    time.sleep(random.uniform(0.1, 0.3))
                    
                    # ========== 矩阵/量表题优先检测（每行需要单独选择） ==========
                    # 判断是否是矩阵题：包含 <table> 且有多行含 radio 的 <tr>
                    is_matrix = False
                    matrix_table = q.find_elements(By.CSS_SELECTOR, 'table, .tablelist, .matrix-table')
                    if matrix_table:
                        all_rows = q.find_elements(By.CSS_SELECTOR, 'tr')
                        rows_with_radios = []
                        for row in all_rows:
                            try:
                                if not row.is_displayed():
                                    continue
                                row_radios = row.find_elements(By.CSS_SELECTOR, 
                                    '.rate-off, a.jqRadio, .jqRadio, '
                                    '.scale-rating a, td a.jqCheckbox, td a.jqRadio')
                                if row_radios:
                                    rows_with_radios.append((row, row_radios))
                            except Exception:
                                pass
                        if len(rows_with_radios) >= 2:
                            is_matrix = True
                    
                    if is_matrix:
                        row_filled_count = 0
                        for row, row_radios in rows_with_radios:
                            try:
                                # 跳过已选中的行
                                row_checked = row.find_elements(By.CSS_SELECTOR,
                                    '.rate-on, .jqChecked, .rate-hover')
                                if row_checked:
                                    continue
                                if row_radios:
                                    chosen = random.choice(row_radios)
                                    self.driver.execute_script(
                                        "arguments[0].scrollIntoView({block: 'center'});", chosen)
                                    time.sleep(random.uniform(0.05, 0.1))
                                    self._safe_click(chosen)
                                    time.sleep(random.uniform(0.05, 0.15))
                                    row_filled_count += 1
                            except Exception:
                                pass
                        if row_filled_count > 0:
                            print(f"矩阵题 {q_id}: 填写了 {row_filled_count} 行")
                        filled_q_ids.add(q_id)
                        round_filled += 1
                        total_filled += 1
                        continue
                    
                    # ========== 普通选项（单选/多选） ==========
                    options = q.find_elements(By.CSS_SELECTOR, 
                        '.ui-radio, .ui-checkbox, .jqRadio, .jqCheckbox, '
                        'ul.ulradiocheck li, a[class*="radio"], a[class*="checkbox"]')
                    if options:
                        self._fill_choice_question(q_id, options)
                        time.sleep(random.uniform(0.1, 0.2))
                        filled_q_ids.add(q_id)
                        round_filled += 1
                        total_filled += 1
                        continue
                        
                    # 填空
                    if inputs:
                        for inp in inputs:
                            if inp.is_displayed() and not inp.get_attribute('value'):
                                self._fill_text_question(q_id, inp)
                        time.sleep(random.uniform(0.1, 0.2))
                        filled_q_ids.add(q_id)
                        round_filled += 1
                        total_filled += 1
                        continue
                        
                    # 排序（WJX 排序题是 toggle 行为，只能点击未选中的项）
                    sort_items = q.find_elements(By.CSS_SELECTOR, '.ui-li-static, .sortable li')
                    if sort_items and len(sort_items) > 1:
                        # 筛选出尚未选中的项（避免 toggle 取消已选中的项）
                        unselected = []
                        for i, item in enumerate(sort_items):
                            try:
                                cls = item.get_attribute('class') or ''
                                if 'check' not in cls:
                                    unselected.append((i, item))
                            except Exception:
                                pass
                        
                        if unselected:
                            random.shuffle(unselected)
                            newly_clicked = 0
                            for idx, item in unselected:
                                try:
                                    # 逐个滚动到排序选项
                                    self.driver.execute_script(
                                        "arguments[0].scrollIntoView({block: 'center'});", item)
                                    time.sleep(random.uniform(0.08, 0.15))
                                    
                                    # 方法1: 普通 click
                                    self._safe_click(item)
                                    time.sleep(random.uniform(0.1, 0.2))
                                    
                                    item_class = item.get_attribute('class') or ''
                                    if 'check' not in item_class:
                                        # 方法2: JS 派发完整的 MouseEvent
                                        self.driver.execute_script("""
                                            var evt = new MouseEvent('click', {
                                                bubbles: true, cancelable: true, view: window
                                            });
                                            arguments[0].dispatchEvent(evt);
                                        """, item)
                                        time.sleep(0.15)
                                        item_class = item.get_attribute('class') or ''
                                    
                                    if 'check' in item_class:
                                        newly_clicked += 1
                                except Exception as sort_err:
                                    print(f"排序项 {idx} 点击异常: {sort_err}")
                            
                            # 统计当前已选中的总数
                            total_checked = sum(
                                1 for it in sort_items
                                if 'check' in (it.get_attribute('class') or ''))
                            print(f"排序题 {q_id}: 共 {len(sort_items)} 项，"
                                  f"本轮新选 {newly_clicked} 项，累计已选 {total_checked} 项")
                            
                            # 只有全部选中才标记为已填写，否则下一轮扫描继续补选
                            if total_checked >= len(sort_items):
                                filled_q_ids.add(q_id)
                            round_filled += 1
                            total_filled += 1
                        else:
                            # 所有项已选中
                            filled_q_ids.add(q_id)
                        continue
                    
                    # 非矩阵的单行量表
                    rates = q.find_elements(By.CSS_SELECTOR, '.rate-off, .scale-rating a')
                    if rates:
                        self._safe_click(random.choice(rates))
                        filled_q_ids.add(q_id)
                        round_filled += 1
                        total_filled += 1
                        continue
                    
                    # 下拉框 select
                    selects = q.find_elements(By.TAG_NAME, 'select')
                    for sel in selects:
                        try:
                            if not sel.is_displayed():
                                continue
                            opts = sel.find_elements(By.TAG_NAME, 'option')
                            # 排除第一个空选项（通常是 "请选择"）
                            valid_opts = [o for o in opts 
                                         if o.get_attribute('value') and o.get_attribute('value') != '0']
                            if valid_opts:
                                chosen = random.choice(valid_opts)
                                chosen.click()
                                # 触发 change 事件
                                self.driver.execute_script(
                                    "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
                                    sel)
                                time.sleep(random.uniform(0.1, 0.2))
                                filled_q_ids.add(q_id)
                                round_filled += 1
                                total_filled += 1
                        except Exception:
                            pass
                    if q_id in filled_q_ids:
                        continue
                        
                except Exception as e:
                    print(f"填写问题 {q_id} 时出错: {e}")
                    continue
            
            print(f"第 {scan_count} 次填写扫描完成，本轮填写了 {round_filled} 个问题")
            
            # 获取填写后的可见问题签名，用于相邻轮次的对比
            after_sig = get_visible_sig()
            scan_signatures[scan_count] = after_sig
            
            # 第一次和第二次的结果没变直接跳，有变化才进行第三次，第三次和第四次比较这样
            if scan_count == 2:
                if scan_signatures[1] == scan_signatures[2]:
                    print("第 1 次和第 2 次扫描结果无变化，跳过后续扫描")
                    break
                else:
                    print("第 1 次和第 2 次扫描结果有变化，继续第 3 次扫描")
            elif scan_count == 4:
                if scan_signatures[3] == scan_signatures[4]:
                    print("第 3 次和第 4 次扫描结果无变化，跳过后续扫描")
                    break
                else:
                    print("第 3 次和第 4 次扫描结果有变化，继续第 5 次扫描")
            
        print(f"当前页共填写/补填了 {total_filled} 个可见问题 (实际扫描轮数: {scan_count})")
        return total_filled

    def _count_visible_questions(self):
        """统计当前可见的问题数量"""
        count = 0
        questions = self.driver.find_elements(By.CSS_SELECTOR, '.field')
        for q in questions:
            try:
                if q.is_displayed():
                    count += 1
            except Exception:
                pass
        return count

    def _fill_choice_question(self, q_id, options):
        """填写选择题（单选/多选），支持权重"""
        if q_id and q_id in self.weights:
            weight_map = self.weights[q_id]
            indices = list(weight_map.keys())
            weights_vals = list(weight_map.values())
            total = sum(weights_vals)
            if total > 0:
                probs = [w / total for w in weights_vals]
                chosen_idx = int(random.choices(indices, weights=probs, k=1)[0])
                if 0 <= chosen_idx < len(options):
                    self._safe_click(options[chosen_idx])
                    return
        # 没有权重或权重无效，随机选
        self._safe_click(random.choice(options))

    def _fill_text_question(self, q_id, input_elem):
        """填写填空题，使用智能答案生成器"""
        # 尝试获取问题文本以生成更合理的回答
        answer = None
        if _ai_gen:
            try:
                # 获取问题所在的 field 容器的文本
                parent_field = input_elem.find_element(By.XPATH, "ancestor::div[contains(@class,'field')]")
                q_text = parent_field.find_element(By.CSS_SELECTOR, '.field-label').text
                if q_text:
                    answer = _ai_gen.generate_answer(q_text)
            except Exception:
                pass
        
        if not answer:
            # 尝试获取问题标签文本以确定是否需要特定的格式（姓名/手机/邮箱）
            q_label = ""
            try:
                parent_field = input_elem.find_element(By.XPATH, "ancestor::div[contains(@class,'field')]")
                q_label = parent_field.find_element(By.CSS_SELECTOR, '.field-label').text.lower()
            except Exception:
                pass
                
            if any(x in q_label for x in ["姓名", "名字", "联系人", "你的名字", "您的名字"]):
                # 随机生成一个中文姓名
                first_names = ["张", "王", "李", "赵", "陈", "刘", "杨", "黄", "周", "吴", "徐", "孙", "马", "朱"]
                last_names = ["伟", "芳", "娜", "敏", "静", "杰", "强", "丽", "艳", "洋", "明", "勇", "军", "平", "东", "健"]
                answer = random.choice(first_names) + random.choice(last_names)
                if random.random() > 0.5:
                    answer += random.choice(last_names)
            elif any(x in q_label for x in ["手机", "电话", "联系电话", "联系方式"]):
                # 随机手机号
                answer = "1" + random.choice(["3", "5", "7", "8", "9"]) + "".join(random.choices("0123456789", k=9))
            elif any(x in q_label for x in ["邮箱", "email", "电子邮箱"]):
                answer = "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=8)) + "@qq.com"
            else:
                answer = random.choice(["满意", "挺好的", "支持", "不错", "挺满意"])
        
        try:
            input_elem.clear()
            input_elem.send_keys(answer)
            # 触发所有相关的 input/change/blur/propertychange 事件以确保前端验证脚本检测到输入
            self.driver.execute_script(
                "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));"
                "arguments[0].dispatchEvent(new Event('change', { bubbles: true }));"
                "arguments[0].dispatchEvent(new Event('propertychange', { bubbles: true }));"
                "arguments[0].dispatchEvent(new Event('blur', { bubbles: true }));",
                input_elem
            )
        except Exception:
            self.driver.execute_script(
                "arguments[0].value = arguments[1];"
                "arguments[0].dispatchEvent(new Event('input', { bubbles: true }));"
                "arguments[0].dispatchEvent(new Event('change', { bubbles: true }));"
                "arguments[0].dispatchEvent(new Event('propertychange', { bubbles: true }));"
                "arguments[0].dispatchEvent(new Event('blur', { bubbles: true }));",
                input_elem, answer
            )

    def fill_survey(self, url, weights=None):
        """使用无头浏览器填写问卷（支持多页）"""
        try:
            if weights:
                self.weights = weights
                
            if not self.driver:
                self._init_driver()
                
            # 清理 URL
            clean_url = url.split('#')[0]
            print(f"正在打开问卷: {clean_url}")
            self.driver.get(clean_url)
            time.sleep(random.uniform(2, 4))
            
            # 等待问题加载
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'field'))
            )
            
            # 统计总题目数
            all_questions = self.driver.find_elements(By.CLASS_NAME, 'field')
            print(f"问卷共有 {len(all_questions)} 个问题")
            
            # 循环处理每一页
            page = 1
            max_pages = 10  # 安全上限
            page_retry_count = 0
            max_page_retries = 3  # 单页最多重试3次，防止验证码或必填项缺失导致死循环
            
            while page <= max_pages:
                print(f"--- 正在填写第 {page} 页 (当前重试: {page_retry_count}/{max_page_retries}) ---")
                
                # 填写当前页的问题
                filled_count = self._fill_current_page_questions()
                
                time.sleep(random.uniform(0.5, 1.5))
                
                # 查找"下一页"或"提交"按钮
                try:
                    ctl_next = None
                    try:
                        ctl_next = self.driver.find_element(By.ID, 'ctlNext')
                    except Exception:
                        pass
                    
                    div_next = None
                    try:
                        div_next = self.driver.find_element(By.ID, 'divNext')
                    except Exception:
                        pass
                    
                    next_btn = None
                    btn_text = ""
                    
                    # 优先选择当前可见的按钮
                    if ctl_next and ctl_next.is_displayed():
                        next_btn = ctl_next
                        js_text = self.driver.execute_script("return arguments[0].innerText || arguments[0].textContent;", next_btn)
                        btn_text = (next_btn.text or next_btn.get_attribute('value') or js_text or '').strip()
                        print(f"找到可见的 ctlNext 按钮，文字: {repr(btn_text)}")
                    elif div_next and div_next.is_displayed():
                        # 在 divNext 下查找 <a> 标签
                        a_tags = div_next.find_elements(By.TAG_NAME, 'a')
                        if a_tags:
                            next_btn = a_tags[0]
                            js_text = self.driver.execute_script("return arguments[0].innerText || arguments[0].textContent;", next_btn)
                            btn_text = (next_btn.text or next_btn.get_attribute('value') or js_text or '').strip()
                            print(f"找到可见的 divNext 下的 <a> 按钮，文字: {repr(btn_text)}")
                        else:
                            next_btn = div_next
                            js_text = self.driver.execute_script("return arguments[0].innerText || arguments[0].textContent;", next_btn)
                            btn_text = (next_btn.text or next_btn.get_attribute('value') or js_text or '').strip()
                            print(f"找到可见的 divNext 容器，文字: {repr(btn_text)}")
                    else:
                        # 兜底
                        next_btn = ctl_next or div_next
                        if next_btn:
                            js_text = self.driver.execute_script("return arguments[0].innerText || arguments[0].textContent;", next_btn)
                            btn_text = (next_btn.text or next_btn.get_attribute('value') or js_text or '').strip()
                            print(f"使用未显示的按钮作为兜底，文字: {repr(btn_text)}")
                    
                    if not next_btn:
                        raise Exception("无法在页面上找到下一页或提交按钮")
                        
                    # 滚动到按钮
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", next_btn)
                    time.sleep(random.uniform(0.5, 1.0))
                    
                    if '提交' in btn_text or 'submit' in btn_text.lower():
                        # 这是最后一页，点击提交
                        print("找到提交按钮，正在提交...")
                        self._safe_click(next_btn)
                        break
                    else:
                        # 还有下一页，记录当前 URL 或页面状态
                        print(f"点击'下一页' (按钮文字: {btn_text})")
                        
                        # 记录点击前的当前页码 (WJX 内部 JS 变量)
                        page_before = self.driver.execute_script(
                            "try { return typeof cur_page !== 'undefined' ? cur_page : -1; } catch(e) { return -1; }")
                        
                        self._safe_click(next_btn)
                        
                        # 等待页面过渡
                        time.sleep(2)
                        
                        # 检查是否有验证错误（包括 WJX 特有的内联验证提示）
                        validation_failed = False
                        try:
                            error_msgs = self.driver.find_elements(By.CSS_SELECTOR, 
                                '.ui-popup-active, .layui-layer, .error-tip, '
                                '.field-error, [style*="color: red"], .err-tip, '
                                '.jqErrTip, .divErrTip, .err-tip-bar, '
                                '.field .errtip, .field .jqErrTip1')
                            if error_msgs:
                                visible_errors = [e for e in error_msgs 
                                                  if e.is_displayed() and e.text.strip()]
                                if visible_errors:
                                    err_texts = [e.text.strip()[:50] for e in visible_errors[:3]]
                                    print(f"检测到验证错误: {err_texts}")
                                    validation_failed = True
                        except Exception:
                            pass
                        
                        # 通过 WJX 内部 cur_page 变量判断是否真正翻页
                        if not validation_failed:
                            page_after = self.driver.execute_script(
                                "try { return typeof cur_page !== 'undefined' ? cur_page : -1; } catch(e) { return -1; }")
                            if page_before >= 0 and page_after >= 0 and page_before == page_after:
                                print(f"页面未切换 (cur_page={page_after})，可能存在未检测到的验证错误")
                                validation_failed = True
                        
                        if validation_failed:
                            page_retry_count += 1
                            print(f"验证失败，重试 {page_retry_count}/{max_page_retries}")
                            
                            # 诊断：用 JS 扫描每个可见题目，找出有错误标记的题
                            try:
                                diag = self.driver.execute_script("""
                                    var results = [];
                                    var fields = document.querySelectorAll('.field');
                                    for (var i = 0; i < fields.length; i++) {
                                        var f = fields[i];
                                        if (!f.offsetParent) continue;
                                        var id = f.id || ('idx_' + i);
                                        var label = '';
                                        var lbl = f.querySelector('.field-label, .topichtml, .div_titlehd');
                                        if (lbl) label = lbl.innerText.substring(0, 60);
                                        // 检查各种未填写/错误标记
                                        var hasRadio = f.querySelectorAll('.ui-radio, .jqRadio, a[class*=radio]').length;
                                        var hasChecked = f.querySelectorAll('.jqChecked, .ui-radio-on, .ui-checkbox-on, .rate-on').length;
                                        var hasText = 0;
                                        var inputs = f.querySelectorAll('input[type=text], textarea');
                                        for (var j = 0; j < inputs.length; j++) {
                                            if (inputs[j].offsetParent && inputs[j].value) hasText++;
                                        }
                                        var hasSelect = f.querySelectorAll('select').length;
                                        var selectVal = '';
                                        if (hasSelect) {
                                            var sel = f.querySelector('select');
                                            selectVal = sel ? sel.value : '';
                                        }
                                        var hasSort = f.querySelectorAll('.ui-li-static').length;
                                        var sortChecked = f.querySelectorAll('.ui-li-static.check').length;
                                        var hasMatrix = f.querySelectorAll('tr').length;
                                        var errEl = f.querySelector('.err-tip, .jqErrTip, .errtip, [style*="red"]');
                                        var errText = errEl ? errEl.innerText : '';
                                        var unfilled = (hasRadio > 0 && hasChecked == 0) || 
                                                       (hasSort > 0 && sortChecked < hasSort) ||
                                                       (hasSelect > 0 && (!selectVal || selectVal == '0'));
                                        if (unfilled || errText) {
                                            results.push({
                                                id: id, label: label, err: errText.substring(0,50),
                                                radio: hasRadio, checked: hasChecked, text: hasText,
                                                select: hasSelect, selectVal: selectVal,
                                                sort: hasSort, sortOk: sortChecked, matrix: hasMatrix
                                            });
                                        }
                                    }
                                    return results;
                                """)
                                if diag:
                                    print(f"诊断发现 {len(diag)} 个可能未填/有错的题目:")
                                    for d in diag:
                                        print(f"  {d['id']}: {d['label']} "
                                              f"[radio:{d['radio']}/checked:{d['checked']} "
                                              f"select:{d['select']}(val={d['selectVal']}) "
                                              f"sort:{d['sortOk']}/{d['sort']} "
                                              f"matrix_rows:{d['matrix']} "
                                              f"err:{repr(d['err'])}]")
                                else:
                                    print("诊断未发现明显未填的题目，可能是答案格式/逻辑验证问题")
                            except Exception as diag_err:
                                print(f"诊断异常: {diag_err}")
                            
                            if page_retry_count >= max_page_retries:
                                print("该页面重试次数过多，可能存在无法填写的必填项或验证码，跳过当前问卷。")
                                try:
                                    self.driver.save_screenshot(
                                        f"validation_fail_page{page}_{int(time.time())}.png")
                                except:
                                    pass
                                return False
                            
                            # 尝试关闭弹框（如果有的话）
                            try:
                                close_btns = self.driver.find_elements(By.CSS_SELECTOR,
                                    '.layui-layer-btn0, .ui-popup-btn, .layui-layer-close')
                                for btn in close_btns:
                                    if btn.is_displayed():
                                        self._safe_click(btn)
                                        time.sleep(0.5)
                            except Exception:
                                pass
                            
                            # 清除 filled_q_ids 以便重新填写本页
                            # （下一次 _fill_current_page_questions 会重新扫描）
                            continue
                        
                        # 成功翻页，重置重试计数
                        page_retry_count = 0
                        
                        # 等待新的问题变为可见
                        wait_count = 0
                        while wait_count < 5:
                            new_visible = self._count_visible_questions()
                            if new_visible > 0:
                                break
                            time.sleep(1)
                            wait_count += 1
                        
                        page += 1
                        
                except Exception as e:
                    # 找不到按钮，可能是单页问卷或已到最后
                    print(f"未找到下一页/提交按钮: {e}")
                    # 尝试查找其他可能的提交按钮
                    try:
                        submit_btns = self.driver.find_elements(By.CSS_SELECTOR, 
                            'input[type="submit"], button[type="submit"], .submitBtn')
                        if submit_btns:
                            self._safe_click(submit_btns[0])
                    except Exception:
                        pass
                    break
            
            print("已完成所有页面，等待响应...")
            time.sleep(4)

            # 检查是否出现成功页面
            page_source = self.driver.page_source
            current_url = self.driver.current_url.lower()

            # 1. 优先通过 URL 判断
            if 'complete' in current_url or 'finish' in current_url or 's=' in current_url:
                print("已跳转到完成页面，提交成功！")
                return True

            # 2. 检查成功提示 DOM 元素（问卷星典型的提交成功页面结构）
            try:
                success_dom = self.driver.find_elements(By.CSS_SELECTOR,
                    '.smile_icon, .icon-smile, .sm-success, #divSuccess, '
                    '.submit-success, .complete-page')
                if success_dom:
                    visible_success = [e for e in success_dom if e.is_displayed()]
                    if visible_success:
                        print("检测到成功提示DOM，问卷提交成功！")
                        return True
            except Exception:
                pass

            # 3. 通过真实的提交成功提示语判断 (排除开头 intro 的普通 "感谢")
            success_indicators = [
                "提交成功", "您的答卷已经安全提交", "谢谢您的参与",
                "感谢您的配合", "提交答卷成功", "处理成功",
                "答卷已提交", "感谢您的参与"
            ]
            for indicator in success_indicators:
                if indicator in page_source and "欢迎参加本次答题" not in page_source:
                    # 再加一层保险：确认当前页不是问卷页
                    if len(self.driver.find_elements(By.CSS_SELECTOR, '.field')) == 0:
                        print(f"根据页面内容判断 ({indicator})，问卷提交成功！")
                        return True

            # 3. 检查是否触发了验证码 / 安全校验
            captcha_handled = False
            for captcha_attempt in range(3):
                page_source = self.driver.page_source
                current_url = self.driver.current_url.lower()
                
                # 再次检查是否已成功（验证码可能已自动通过）
                if 'complete' in current_url or 'finish' in current_url or 's=' in current_url:
                    print("已跳转到完成页面，提交成功！")
                    return True
                    
                # 检查是否有验证码弹窗
                has_captcha = False
                
                # 情况1: "请完成安全验证" 弹窗 + "点击开始智能验证"
                try:
                    smart_verify_btns = self.driver.find_elements(By.CSS_SELECTOR,
                        '#sm-btn-wrapper, .sm-btn-wrapper, [id*="sm-btn"], '
                        '#nc_1_wrapper, .nc_wrapper, #nc_1__scale_text, '
                        '.sm-pop-inner, .captcha-box, .verify-wrap')
                    # 也尝试通过文字查找
                    if not smart_verify_btns:
                        all_elements = self.driver.find_elements(By.XPATH,
                            "//*[contains(text(), '点击开始智能验证') or "
                            "contains(text(), '点击完成验证') or "
                            "contains(text(), '请完成安全验证')]")
                        if all_elements:
                            smart_verify_btns = all_elements
                    
                    if smart_verify_btns:
                        has_captcha = True
                        print(f"检测到智能验证弹窗 (第{captcha_attempt+1}次尝试)")
                        for btn in smart_verify_btns:
                            try:
                                if btn.is_displayed():
                                    self.driver.execute_script(
                                        "arguments[0].scrollIntoView({block: 'center'});", btn)
                                    time.sleep(0.5)
                                    self._safe_click(btn)
                                    print(f"已点击智能验证按钮: {btn.text[:30] if btn.text else btn.tag_name}")
                                    time.sleep(3)
                                    break
                            except Exception:
                                pass
                except Exception as e:
                    print(f"查找智能验证按钮异常: {e}")
                
                # 情况2: "需要安全校验，请重新提交！" 弹窗
                try:
                    retry_dialogs = self.driver.find_elements(By.XPATH,
                        "//*[contains(text(), '需要安全校验') or "
                        "contains(text(), '安全校验') or "
                        "contains(text(), '请重新提交')]")
                    if retry_dialogs:
                        has_captcha = True
                        print("检测到'需要安全校验'弹窗，点击确认后重试提交")
                        # 找确认按钮并点击
                        confirm_btns = self.driver.find_elements(By.XPATH,
                            "//a[contains(text(), '确认') or contains(text(), '确定')] | "
                            "//button[contains(text(), '确认') or contains(text(), '确定')]")
                        # 也用 CSS 查找 layui 弹窗按钮
                        confirm_btns += self.driver.find_elements(By.CSS_SELECTOR,
                            '.layui-layer-btn0, .ui-popup-btn, .dialog-btn, '
                            '.jconfirm-btn, .swal2-confirm')
                        for btn in confirm_btns:
                            try:
                                if btn.is_displayed():
                                    self._safe_click(btn)
                                    print("已点击确认按钮")
                                    time.sleep(2)
                                    break
                            except Exception:
                                pass
                        
                        # 重新点击提交按钮
                        try:
                            submit_btn = self.driver.find_element(By.CSS_SELECTOR,
                                '#ctlNext, #submit_button, .submitBtn')
                            if not submit_btn:
                                submit_btn = self.driver.find_element(By.XPATH,
                                    "//a[contains(text(), '提交')] | //button[contains(text(), '提交')]")
                            if submit_btn and submit_btn.is_displayed():
                                self.driver.execute_script(
                                    "arguments[0].scrollIntoView({block: 'center'});", submit_btn)
                                time.sleep(1)
                                self._safe_click(submit_btn)
                                print("已重新点击提交按钮")
                                time.sleep(4)
                        except Exception as e:
                            print(f"重新点击提交异常: {e}")
                except Exception:
                    pass
                
                if not has_captcha:
                    # 没有验证码弹窗了，检查是否成功
                    break
                    
                # 等待验证完成
                time.sleep(3)
                
                # 验证后再检查是否成功
                current_url = self.driver.current_url.lower()
                if 'complete' in current_url or 'finish' in current_url or 's=' in current_url:
                    print("验证码已通过，提交成功！")
                    return True
                    
                try:
                    success_dom = self.driver.find_elements(By.CSS_SELECTOR,
                        '.smile_icon, .icon-smile, .sm-success, #divSuccess, '
                        '.submit-success, .complete-page')
                    if success_dom:
                        visible_success = [e for e in success_dom if e.is_displayed()]
                        if visible_success:
                            print("验证码已通过，检测到成功提示DOM！")
                            return True
                except Exception:
                    pass
                    
                page_source = self.driver.page_source
                for indicator in success_indicators:
                    if indicator in page_source and "欢迎参加本次答题" not in page_source:
                        if len(self.driver.find_elements(By.CSS_SELECTOR, '.field')) == 0:
                            print(f"验证码已通过 ({indicator})，提交成功！")
                            return True

            print("未能确认提交成功，保存截图用于排查")
            try:
                self.driver.save_screenshot(f"failure_screenshot_{int(time.time())}.png")
            except:
                pass
            return False
        except Exception as e:
            print(f"填写问卷过程发生错误: {e}")
            traceback.print_exc()
            return False

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None
