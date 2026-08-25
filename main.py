from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import random
import time
from datetime import datetime

app = FastAPI()

INTERVAL = 60  # 开奖间隔：60秒/期

def get_issue_info(now_ts: float):
    """根据绝对时间计算当前期号和上一期开奖结果（全网统一）"""
    # 计算当天的绝对秒数
    dt = datetime.fromtimestamp(now_ts)
    day_str = dt.strftime("%Y%m%d")
    
    # 当天第几期 (例如 00:01 是第 1 期)
    seconds_today = dt.hour * 3600 + dt.minute * 60 + dt.second
    current_issue_num = (seconds_today // INTERVAL) + 1
    
    # 距离下一期开奖还剩多少秒
    remaining_seconds = INTERVAL - (seconds_today % INTERVAL)
    
    current_issue_id = f"{day_str}-{current_issue_num:04d}"
    
    return current_issue_id, remaining_seconds, day_str, current_issue_num

def generate_draw_by_seed(seed_str: str):
    """基于种子生成固定的开奖结果（保证全网绝对一致）"""
    rng = random.Random(seed_str)
    red_balls = sorted(rng.sample(range(1, 34), 6))
    blue_ball = rng.randint(1, 16)
    return {"red": red_balls, "blue": blue_ball}

@app.get("/api/state")
def get_state():
    now_ts = time.time()
    issue_id, countdown, day_str, issue_num = get_issue_info(now_ts)
    
    # 获取最近 10 期的统一公告结果
    history = []
    for i in range(1, 11):
        prev_num = issue_num - i
        if prev_num <= 0:
            continue
        prev_issue_id = f"{day_str}-{prev_num:04d}"
        draw_res = generate_draw_by_seed(prev_issue_id)
        draw_res["issue"] = prev_issue_id
        history.append(draw_res)
        
    return {
        "current_issue": issue_id,
        "countdown": countdown,
        "latest_result": history[0] if history else None,
        "history": history
    }

@app.get("/", response_class=HTMLResponse)
def index():
    return """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>全网统一官方开奖公告</title>
        <style>
            body { font-family: sans-serif; text-align: center; background: #f0f2f5; padding: 20px; }
            .card { background: white; padding: 20px; border-radius: 12px; max-width: 500px; margin: 15px auto; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
            .ball { display: inline-block; width: 36px; height: 36px; line-height: 36px; border-radius: 50%; color: white; font-weight: bold; margin: 3px; }
            .red { background: #ff4d4f; } .blue { background: #1890ff; }
            .timer { font-size: 26px; color: #ff4d4f; font-weight: bold; margin: 10px 0; }
            .issue { color: #666; font-size: 14px; }
            ul { list-style: none; padding: 0; text-align: left; }
            li { padding: 8px 0; border-bottom: 1px solid #eee; display: flex; justify-content: space-between; font-size: 14px; }
        </style>
    </head>
    <body>
        <div class="card">
            <h2>📢 全网统一开奖公告</h2>
            <div class="issue">当前等待期号：<span id="cur-issue">-</span></div>
            <div>距离下期开奖：</div>
            <div class="timer" id="timer">-- 秒</div>
            
            <hr style="border:0;border-top:1px solid #eee;margin:15px 0;">
            
            <h3>最新一期开奖结果</h3>
            <div class="issue" id="latest-issue">加载中...</div>
            <div id="balls" style="margin-top:10px;">--</div>
        </div>

        <div class="card">
            <h3>📜 往期开奖公告历史</h3>
            <ul id="history"></ul>
        </div>

        <script>
            async function updateState() {
                try {
                    const res = await fetch('/api/state');
                    const data = await res.json();
                    
                    document.getElementById('cur-issue').innerText = data.current_issue;
                    document.getElementById('timer').innerText = data.countdown + ' 秒';
                    
                    if (data.latest_result) {
                        document.getElementById('latest-issue').innerText = '期号：' + data.latest_result.issue;
                        let html = '';
                        data.latest_result.red.forEach(n => {
                            html += `<span class="ball red">${n < 10 ? '0'+n : n}</span>`;
                        });
                        html += `<span class="ball blue">${data.latest_result.blue < 10 ? '0'+data.latest_result.blue : data.latest_result.blue}</span>`;
                        document.getElementById('balls').innerHTML = html;
                    }
                    
                    let historyHtml = '';
                    data.history.forEach(item => {
                        const redStr = item.red.map(n => n < 10 ? '0'+n : n).join(' ');
                        const blueStr = item.blue < 10 ? '0'+item.blue : item.blue;
                        historyHtml += `<li><span>${item.issue}</span> <span><b style="color:#ff4d4f">${redStr}</b> + <b style="color:#1890ff">${blueStr}</b></span></li>`;
                    });
                    document.getElementById('history').innerHTML = historyHtml;
                } catch (e) {
                    console.error("同步失败", e);
                }
            }
            setInterval(updateState, 1000);
            updateState();
        </script>
    </body>
    </html>
    """
