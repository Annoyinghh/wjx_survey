import sys
import time
from survey_parser_http import SurveyParserHTTP
from survey_filler_http import SurveyFillerHTTP

url = "https://v.wjx.cn/vm/Pb1FYkb.aspx"
print("Testing HTTP Filler...")
parser = SurveyParserHTTP()
survey_data = parser.parse_survey(url)

if not survey_data:
    print("Failed to parse")
    sys.exit(1)

filler = SurveyFillerHTTP()
# Set max retries to 1 for testing
success = filler.fill_survey(url)
print(f"HTTP Filler success: {success}")
