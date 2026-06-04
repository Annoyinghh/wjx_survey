import codecs
import os

bat_path = 'start_all.bat'

with codecs.open(bat_path, 'r', 'utf-8') as f:
    content = f.read()

# Replace LF with CRLF
content = content.replace('\r\n', '\n').replace('\n', '\r\n')

# Add explicit chcp 936 at top
content = "@echo off\r\nchcp 936 >nul\r\n" + content.replace("@echo off\r\n", "").replace("chcp 65001 >nul\r\n", "")

with codecs.open(bat_path, 'w', 'gbk') as f:
    f.write(content)
