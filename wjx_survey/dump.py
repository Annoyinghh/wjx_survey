import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
import time
import os

options = uc.ChromeOptions()
options.add_argument('--disable-gpu')

# Try to find existing chromedriver
chromedriver_path = None
appdata_dir = os.environ.get('APPDATA')
if appdata_dir:
    p = os.path.join(appdata_dir, 'undetected_chromedriver', 'undetected_chromedriver.exe')
    if os.path.exists(p):
        chromedriver_path = p

driver = uc.Chrome(options=options, driver_executable_path=chromedriver_path)
try:
    driver.get('https://v.wjx.cn/vm/Pb1FYkb.aspx')
    time.sleep(2)
    # Just click submit repeatedly to trigger captcha
    for i in range(3):
        btn = driver.find_elements(By.CSS_SELECTOR, '#ctlNext, #submit_button, .submitBtn')
        if btn:
            driver.execute_script("arguments[0].scrollIntoView();", btn[0])
            time.sleep(1)
            btn[0].click()
            print('Clicked submit')
            time.sleep(2)
            
    # Now dump the HTML of anything related to sm-btn or nc
    print("DUMPING ALL IFRAMES AND ELEMENTS...")
    iframes = driver.find_elements(By.TAG_NAME, 'iframe')
    print(f"Found {len(iframes)} iframes.")
    
    # Check main frame
    elements = driver.find_elements(By.XPATH, '//*[contains(@id, "sm-btn") or contains(@class, "sm-btn") or contains(@id, "nc_") or contains(@id, "SM_")]')
    print('Found elements in main frame:', len(elements))
    for el in elements:
        print(el.get_attribute('outerHTML'))
        
    for idx, iframe in enumerate(iframes):
        print(f"Switching to iframe {idx}")
        driver.switch_to.frame(iframe)
        elements = driver.find_elements(By.XPATH, '//*[contains(@id, "sm-btn") or contains(@class, "sm-btn") or contains(@id, "nc_") or contains(@id, "SM_")]')
        print(f'Found elements in iframe {idx}:', len(elements))
        for el in elements:
            print(el.get_attribute('outerHTML'))
        driver.switch_to.default_content()
        
finally:
    driver.quit()
