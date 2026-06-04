import sys
with open('e:\\PycharmProjects\\wjx_survey\\survey_filler_selenium.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

start_idx = -1
for i, line in enumerate(lines):
    if '# 3. 检查是否触发了验证码 / 安全校验' in line:
        start_idx = i
        break

end_idx = -1
for i in range(start_idx, len(lines)):
    if 'if not captcha_handled and not has_captcha:' in lines[i] or 'if not has_captcha:' in lines[i] or 'if not has_captcha_elements:' in lines[i]:
        end_idx = i + 2  # include the next lines too up to the break
        break

if start_idx == -1 or end_idx == -1:
    print('Failed to find indices')
    sys.exit(1)

new_block = '''            # 3. 检查是否触发了验证码 / 安全校验
            for captcha_attempt in range(5):
                current_url = self.driver.current_url.lower()
                
                # 再次检查是否已成功（验证码可能已自动通过）
                if 'complete' in current_url or 'finish' in current_url or 's=' in current_url:
                    print("已跳转到完成页面，提交成功！")
                    return True
                    
                has_captcha_elements = False
                
                # 情况0: "需要安全校验，请重新提交！" 弹窗 (WJX会在安全拦截时提示这个)
                try:
                    retry_dialogs = self.driver.find_elements(By.XPATH,
                        "//*[contains(text(), '需要安全校验') or "
                        "contains(text(), '安全校验') or "
                        "contains(text(), '请重新提交')]")
                    dialog_displayed = any(d.is_displayed() for d in retry_dialogs)
                    if dialog_displayed:
                        has_captcha_elements = True
                        print("检测到'需要安全校验'弹窗，点击确认后重试提交")
                        confirm_btns = self.driver.find_elements(By.XPATH,
                            "//a[contains(text(), '确认') or contains(text(), '确定')] | "
                            "//button[contains(text(), '确认') or contains(text(), '确定')]")
                        confirm_btns += self.driver.find_elements(By.CSS_SELECTOR,
                            '.layui-layer-btn0, .ui-popup-btn, .dialog-btn, .jconfirm-btn, .swal2-confirm')
                        for btn in confirm_btns:
                            if btn.is_displayed():
                                self._safe_click(btn)
                                print("已点击确认按钮")
                                time.sleep(2)
                                break
                        
                        # 重新点击提交按钮
                        submit_btn = self.driver.find_elements(By.CSS_SELECTOR, '#ctlNext, #submit_button, .submitBtn')
                        if not submit_btn:
                            submit_btn = self.driver.find_elements(By.XPATH, "//a[contains(text(), '提交')] | //button[contains(text(), '提交')]")
                        for btn in submit_btn:
                            if btn.is_displayed():
                                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", btn)
                                time.sleep(1)
                                self._safe_click(btn)
                                print("已重新点击提交按钮")
                                time.sleep(3)
                                break
                        continue
                except Exception as e:
                    pass

                # 情况1: 滑块已经出现
                try:
                    slider_btn = self.driver.find_elements(By.XPATH, '//*[@id="nc_1_n1z"] | //*[@id="nc_1__scale_text"]/span | //span[contains(@class, "nc_1_n1z")] | //span[contains(@class, "btn_slide")] | //div[@id="nc_1_n1z"]')
                    if slider_btn and slider_btn[0].is_displayed():
                        has_captcha_elements = True
                        print("检测到滑块验证按钮，执行拟人拖拽...")
                        slider_bg = self.driver.find_elements(By.XPATH, '//*[@id="nc_1__scale_text"] | //*[contains(@class, "nc-lang-cnt")] | //*[contains(@class, "scale_text")]')
                        width = 300
                        if slider_bg and slider_bg[0].is_displayed():
                            width = slider_bg[0].size.get("width", 300)
                        
                        # 生成拟人轨迹
                        distance = width + 20
                        tracks = []
                        current = 0
                        mid = distance * 4 / 5
                        t = 0.2
                        v = 0
                        while current < distance:
                            if current < mid:
                                a = random.uniform(2, 5)
                            else:
                                a = -random.uniform(2, 5)
                            v0 = v
                            v = v0 + a * t
                            move = v0 * t + 1 / 2 * a * t * t
                            current += move
                            tracks.append(round(move))
                        if distance - sum(tracks) != 0:
                            tracks.append(distance - sum(tracks))
                            
                        from selenium.webdriver.common.action_chains import ActionChains
                        action = ActionChains(self.driver)
                        action.click_and_hold(slider_btn[0]).perform()
                        time.sleep(random.uniform(0.1, 0.3))
                        for x in tracks:
                            y_jitter = random.choice([-1, 0, 1])
                            action.move_by_offset(xoffset=x, yoffset=y_jitter).perform()
                        time.sleep(random.uniform(0.4, 0.8))
                        action.release().perform()
                        print("滑块拖拽完成")
                        time.sleep(4)
                        continue
                except Exception as e:
                    print(f"滑块处理异常: {e}")

                # 情况2: 只有"点击开始智能验证"按钮 (尚未出现滑块)
                try:
                    smart_verify_btns = self.driver.find_elements(By.CSS_SELECTOR,
                        '#sm-btn-wrapper, .sm-btn-wrapper, [id*="sm-btn"], #SM_BTN_1, #nc_1_wrapper')
                    if not smart_verify_btns:
                        smart_verify_btns = self.driver.find_elements(By.XPATH,
                            "//*[contains(text(), '点击开始智能验证') or "
                            "contains(text(), '点击完成验证') or "
                            "contains(text(), '请完成安全验证')]")
                    
                    clicked_verify = False
                    for btn in smart_verify_btns:
                        if btn.is_displayed():
                            has_captcha_elements = True
                            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center', behavior: 'smooth'});", btn)
                            time.sleep(0.5)
                            self._safe_click(btn)
                            print(f"已点击智能验证按钮: {btn.text[:30] if btn.text else btn.tag_name}")
                            clicked_verify = True
                            time.sleep(3)
                            break
                    if clicked_verify:
                        continue
                except Exception as e:
                    pass

                # 如果这轮没有任何验证码元素出现，就退出重试循环
                if not has_captcha_elements:
                    break
'''
lines[start_idx:end_idx] = [new_block + '\n']

with open('e:\\PycharmProjects\\wjx_survey\\survey_filler_selenium.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)
print('Patch successful')
