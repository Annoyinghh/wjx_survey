import sys
import time
from survey_filler_selenium import SurveyFillerSelenium

url = "https://v.wjx.cn/vm/Pb1FYkb.aspx"
print("Testing Selenium Filler...")

filler = SurveyFillerSelenium()
try:
    success = filler.fill_survey(url)
    print(f"Selenium Filler success: {success}")
except Exception as e:
    print(f"Exception: {e}")
finally:
    if filler.driver:
        filler.driver.quit()
