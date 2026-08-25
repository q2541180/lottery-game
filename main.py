from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import random
import time
from threading import Thread

app = FastAPI()

# 全局游戏状态
GAME_STATE = {
    "current_draw": None,
    "history": [],
    "next_draw_time": time.time() + 60
}

def generate_draw():
    """生成一组彩票号码（例如 6 个红球 + 1 个蓝球）"""
    red_balls = sorted(random.sample(range(1, 34), 6))
    blue_ball = random.randint(1, 16)
    return {"red": red_balls, "blue": blue_ball, "time": time.strftime("%H:%M:%S")}

# 初始生成第一期
GAME_STATE["current_draw"] = generate_draw()

def auto_draw_loop():
    """后台定时任务：每 60 秒自动开奖一次"""
    while True:
        time.sleep(1)
        if time.time() >= GAME_STATE["next_draw_time"]:
            # 将当前期数压入历史记录
            if GAME_STATE["current_draw"]:
                GAME_STATE["history"].insert(0, GAME_STATE["current_draw"])
                # 最多只保留最近 10 期历史
                if len(GAME_STATE["history"]) > 10:
                    GAME_STATE["history"].pop()
            
            # 生成新一期并重置倒计时
            GAME_STATE["current_draw"] = generate_draw()
            GAME_STATE["next_draw_time"] = time.time() + 60

# 启动后台开奖线程
thread = Thread(target=auto_draw_loop, daemon=True)
thread.start()


@app.get("/api/state")
def get_state():
    """获取当前开奖状态与倒计时的 API"""
    countdown = max(0, int(GAME_STATE["next_draw_time"] - time.time()))
    return {
        "current": GAME_STATE["current_draw"],
        "history": GAME_STATE["history"],
        "countdown": countdown,
    }


@app.get("/", response_class=HTMLResponse)
def index():
    """前端游戏页面"""
    return """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>自动开奖游戏</title>
        <style>
            body { font-family: Arial, sans-serif; text-align: center; background-color: #f4f4f9; padding: 20px; }
            .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); max-width: 500px; margin: 20px auto; }
            .ball { display: inline-block; width: 40px; height: 40px; line-height: 40px; border-radius: 50%; color: white; font-weight: bold; margin: 4px; }
            .red { background-color: #ff4d4f; }
            .blue { background-color: #1890ff; }
            .timer { font-size: 24px; color: #ff7a45; font-weight: bold; margin: 15px 0; }
            ul { list-style: none; padding: 0; text-align: left; }
            li { padding: 8px 0; border-bottom: 1px solid #eee; display: flex; justify-content: space-between; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>🎰 实时彩票开奖</h1>
            <div>下一期倒计时：</div>
            <div class="timer" id="timer">60 秒</div>
            
            <h3>最新中奖号码</h3>
            <div id="balls">加载中...</div>
        </div>

        <div class="card">
            <h3>📜 往期开奖历史</h3>
            <ul id="history"></ul>
        </div>

        <script>
            async function fetchState() {
                try {
                    const res = await fetch('/api/state');
                    const data = await res.json();
                    
                    // 更新倒计时
                    document.getElementById('timer').innerText = data.countdown + ' 秒';
                    
                    // 更新当前号码
                    if (data.current) {
                        let html = '';
                        data.current.red.forEach(n => {
                            html += `<span class="ball red">${n < 10 ? '0'+n : n}</span>`;
                        });
                        html += `<span class="ball blue">${data.current.blue < 10 ? '0'+data.current.blue : data.current.blue}</span>`;
                        document.getElementById('balls').innerHTML = html;
                    }
                    
                    // 更新历史记录
                    let historyHtml = '';
                    data.history.forEach(item => {
                        const redStr = item.red.map(n => n < 10 ? '0'+n : n).join(' ');
                        const blueStr = item.blue < 10 ? '0'+item.blue : item.blue;
                        historyHtml += `<li><span>${item.time}</span> <span><b style="color:#ff4d4f">${redStr}</b> + <b style="color:#1890ff">${blueStr}</b></span></li>`;
                    });
                    document.getElementById('history').innerHTML = historyHtml;
                } catch (err) {
                    console.error('获取状态失败:', err);
                }
            }

            // 每秒刷新一次数据
            setInterval(fetchState, 1000);
            fetchState();
        </script>
    </body>
    </html>
    """
