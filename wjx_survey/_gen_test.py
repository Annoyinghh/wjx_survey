
import pathlib
content = pathlib.Path("_test_content.txt").read_text(encoding="utf-8")
pathlib.Path("test_survey_tasks.py").write_text(content, encoding="utf-8")
print("done")
