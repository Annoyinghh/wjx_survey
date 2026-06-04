import os
import json
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, render_template, request, jsonify

# ================= Configuration =================
CONFIG_FILE = 'config.json'
DB_FILE = 'wjx_survey.db'

def load_config():
    default_config = {
        'proxy_api': '',
        'proxy_list': '',
        'openai_api_key': '',
        'api_base_url': 'https://api.openai.com/v1',
        'model': 'gpt-3.5-turbo',
        'threads': 3,
        'ktimes_min': 60,
        'ktimes_max': 180,
        'max_retries': 3,
        'wait_min': 2,
        'wait_max': 8,
        'captcha_platform': '',
        'captcha_key': ''
    }
    if not os.path.exists(CONFIG_FILE):
        return default_config
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Merge defaults
            for k, v in default_config.items():
                if k not in data:
                    data[k] = v
            return data
    except Exception as e:
        print(f"Error loading config: {e}")
        return default_config

def save_config(config_data):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config_data, f, indent=4, ensure_ascii=False)

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS survey_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        survey_url TEXT,
        total_count INTEGER,
        success_count INTEGER,
        failed_count INTEGER,
        duration INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()

init_db()

# ================= Flask App =================
app = Flask(__name__)
app.secret_key = 'wjx_local_desktop_secret'

# Using HTTP filler (local desktop uses HTTP by default as per PRD)
from survey_filler_http import SurveyFillerHTTP as SurveyFiller
from survey_parser_http import SurveyParserHTTP as SurveyParser

progress_data = {
    'current': 0,
    'total': 0,
    'success_count': 0,
    'failed_count': 0,
    'is_running': False,
    'should_stop': False
}
progress_lock = threading.Lock()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/config', methods=['GET', 'POST'])
def handle_config():
    if request.method == 'POST':
        data = request.json
        save_config(data)
        return jsonify({'status': 'success', 'message': '设置已保存'})
    return jsonify(load_config())

@app.route('/api/history', methods=['GET'])
def get_history():
    conn = sqlite3.connect(DB_FILE)
    try:
        c = conn.cursor()
        c.execute('SELECT id, survey_url, total_count, success_count, failed_count, duration, created_at FROM survey_records ORDER BY id DESC LIMIT 100')
        records = c.fetchall()
        keys = ['id', 'survey_url', 'total_count', 'success_count', 'failed_count', 'duration', 'created_at']
        return jsonify({
            'status': 'success',
            'data': [dict(zip(keys, r)) for r in records]
        })
    finally:
        conn.close()

@app.route('/parse', methods=['POST'])
def parse_survey():
    url = request.form.get('url')
    parser = SurveyParser()
    survey_data = parser.parse_survey(url)
    
    if survey_data:
        return jsonify({
            'status': 'success',
            'data': survey_data
        })
    else:
        return jsonify({
            'status': 'error',
            'message': '解析问卷失败'
        })

@app.route('/submit', methods=['POST'])
def submit():
    try:
        url = request.form.get('url')
        count = int(request.form.get('count', 1))
        use_ai = request.form.get('useAI') == 'true'
        weights_json = request.form.get('weights', '{}')
        
        try:
            weights_dict = json.loads(weights_json)
        except json.JSONDecodeError:
            weights_dict = {}
        
        with progress_lock:
            if progress_data['is_running']:
                return jsonify({'status': 'error', 'message': '已有任务正在运行中'})
            progress_data['current'] = 0
            progress_data['total'] = count
            progress_data['success_count'] = 0
            progress_data['failed_count'] = 0
            progress_data['is_running'] = True
            progress_data['should_stop'] = False
            
        config = load_config()
        max_workers = int(config.get('threads', 3))
        
        engine = request.form.get('engine', 'selenium')
        
        def fill_single_survey(attempt_index):
            with progress_lock:
                if progress_data['should_stop']:
                    return False
            
            filler = None
            try:
                if engine == 'selenium':
                    from survey_filler_selenium import SurveyFillerSelenium
                    filler = SurveyFillerSelenium()
                else:
                    from survey_filler_http import SurveyFillerHTTP
                    filler = SurveyFillerHTTP()
                    filler.config = config 
                
                filler.use_ai = use_ai
                filler.weights = weights_dict
                
                result = filler.fill_survey(url, weights=weights_dict)
                
                with progress_lock:
                    if result:
                        progress_data['success_count'] += 1
                    else:
                        progress_data['failed_count'] += 1
                    progress_data['current'] = progress_data['success_count'] + progress_data['failed_count']
                
                return result
            except Exception as e:
                print(f"Task Exception: {e}")
                with progress_lock:
                    progress_data['failed_count'] += 1
                    progress_data['current'] = progress_data['success_count'] + progress_data['failed_count']
                return False
            finally:
                if filler is not None:
                    if hasattr(filler, 'close'):
                        filler.close()
                    elif hasattr(filler, 'driver') and filler.driver:
                        try:
                            filler.driver.quit()
                        except:
                            pass

        def run_fill_tasks():
            start_time = time.time()
            try:
                attempt = 0
                max_attempts = count * 3
                
                from concurrent.futures import wait, FIRST_COMPLETED
                with ThreadPoolExecutor(max_workers=max_workers) as pool:
                    futures = set()
                    
                    for _ in range(min(max_workers, count)):
                        attempt += 1
                        futures.add(pool.submit(fill_single_survey, attempt))
                    
                    while futures:
                        done, futures = wait(futures, return_when=FIRST_COMPLETED)
                        
                        for future in done:
                            try:
                                future.result()
                            except Exception as e:
                                print(f"Task Error: {e}")
                                
                            with progress_lock:
                                current_success = progress_data['success_count']
                                should_stop = progress_data['should_stop']

                            if current_success < count and not should_stop and attempt < max_attempts:
                                attempt += 1
                                futures.add(pool.submit(fill_single_survey, attempt))
                                
                        with progress_lock:
                            if progress_data['should_stop'] or progress_data['success_count'] >= count or attempt >= max_attempts:
                                break
            finally:
                end_time = time.time()
                duration = int(end_time - start_time)
                
                with progress_lock:
                    progress_data['is_running'] = False
                    final_success = progress_data['success_count']
                    final_failed = progress_data['failed_count']
                
                # Record to DB
                try:
                    conn = sqlite3.connect(DB_FILE)
                    c = conn.cursor()
                    c.execute('INSERT INTO survey_records (survey_url, total_count, success_count, failed_count, duration) VALUES (?, ?, ?, ?, ?)',
                              (url, count, final_success, final_failed, duration))
                    conn.commit()
                    conn.close()
                except Exception as e:
                    print(f"Failed to record history: {e}")

        # Start background thread
        thread = threading.Thread(target=run_fill_tasks, daemon=True)
        thread.start()
        
        return jsonify({
            'status': 'success',
            'message': '任务已开始'
        })
    except Exception as e:
        with progress_lock:
            progress_data['is_running'] = False
        return jsonify({
            'status': 'error',
            'message': f'提交失败：{str(e)}'
        })

@app.route('/progress')
def get_progress():
    with progress_lock:
        return jsonify({
            'status': 'success',
            'data': progress_data.copy()
        })

@app.route('/stop', methods=['POST'])
def stop_task():
    with progress_lock:
        if progress_data['is_running']:
            progress_data['should_stop'] = True
            return jsonify({'status': 'success', 'message': '正在停止任务...'})
        else:
            return jsonify({'status': 'error', 'message': '当前没有正在运行的任务'})

if __name__ == '__main__':
    # Desktop app port and run mode
    port = int(os.environ.get('PORT', 5002))
    app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False)
