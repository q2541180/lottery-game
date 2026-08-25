import asyncio
import datetime
import random
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

# 全局共享的开奖历史与数据状态（所有访问链接的人看到的都是同一份）
GAME_STATE = {
    "issue": 1,
    "next_draw_time": 0,  # 下一次开奖的时间戳
    "current_draw": None,  # 最新一期的开奖结果
    "history": [],  # 历史开奖记录
}


def draw_lottery():
    """执行一次开奖逻辑"""
    now = datetime.datetime.now()
    num1 = random.randint(0, 9)
    num2 = random.randint(0, 9)
    num3 = random.randint(0, 9)
    total = num1 + num2 + num3

    big_small = "大" if total >= 14 else "小"
    even_odd = "双" if total % 2 == 0 else "单"

    result = {
        "issue": f"{GAME_STATE['issue']:03d}",
        "time": now.strftime("%H:%M:%S"),
        "numbers": f"{num1}, {num2}, {num3}",
        "total": total,
        "big_small": big_small,
        "even_odd": even_odd,
    }

    GAME_STATE["current_draw"] = result
    # 保留最近 10 期记录
    GAME_STATE["history"].insert(0, result)
    if len(GAME_STATE["history"]) > 10:
        GAME_STATE["history"].pop()

    GAME_STATE["issue"] += 1
    GAME_STATE["next_draw_time"] = int(now.timestamp()) + 60


@app.on_event("startup")
async def start_game_loop():
    """后台任务：每 60 秒自动开奖一次"""
    draw_lottery()  # 启动时先开第一期

    async def loop():
        while True:
            await asyncio.sleep(60)
            draw_lottery()

    asyncio.create_task(loop())


@app.get("/api/data")
async def get_data():
    """供前端调用的实时数据接口"""
    now_ts = int(datetime.datetime.now().timestamp())
    countdown = max(0, GAME_STATE["next_draw_time"] - now_ts)
    return {
        "current": GAME_STATE["current_draw"],
        "history": GAME_STATE["history"],
        "countdown": countdown,
    }


@app.get("/", response_class=HTMLResponse)
async def get_html():
    """实时展示开奖结果的网页前端"""
    return """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>🎲 1分钟极速开奖大厅</title>
        <style>
            body { font-family: sans-serif; background: #f4f6f9; text-align: center; padding: 20px; color: #333; }
            .card { background: white; max-width: 500px; margin: 0 auto 20px; padding: 20px; border-radius: 12px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); }
            .balls { font-size: 2rem; font-weight: bold; color: #e74c3c; margin: 15px 0; }
            .tag { display: inline-block; padding: 4px 12px; border-radius: 6px; font-weight: bold; color: white; margin: 0 5px; }
            .big { background-color: #e67e22; }
            .small { background-color: #3498db; }
            .odd { background-color: #9b59b6; }
            .even { background-color: #2ecc71; }
            .countdown { font-size: 1.2rem; color: #7f8c8d; font-weight: bold; }
            table { width: 100%; border-collapse: collapse; margin-top: 10px; }
            th, td { padding: 8px; border-bottom: 1px solid #eee; font-size: 0.9rem; }
            th { background: #f8f9fa; }
        </style>
    </head>
    <body>
        <div class="card">
            <h2>🎲 极速开奖大厅 (全网同步)</h2>
            <div class="countdown">距离下期开奖还有: <span id="timer">--</span> 秒</div>
            <hr style="border:0; border-top:1px solid #eee; margin:15px 0;">
            <div id="latest">
                <div>正在加载最新开奖数据...</div>
            </div>
        </div>

        <div class="card">
            <h3>📜 近期开奖历史</h3>
            <table>
                <thead>
                    <tr><th>期号</th><th>时间</th><th>号码</th><th>和值</th><th>形态</th></tr>
                </thead>
                <tbody id="history-body"></tbody>
            </table>
        </div>

        <script>
            async function updateData() {
                try {
                    const res = await fetch('/api/data');
                    const data = await res.json();
                    
                    // 更新倒计时
                    document.getElementById('timer').innerText = data.countdown;
                    
                    // 更新最新开奖
                    const cur = data.current;
                    const bsClass = cur.big_small === '大' ? 'big' : 'small';
                    const eoClass = cur.even_odd === '单' ? 'odd' : 'even';
                    
                    document.getElementById('latest').innerHTML = `
                        <div><strong>第 #${cur.issue} 期</strong> (${cur.time})</div>
                        <div class="balls">${cur.numbers}</div>
                        <div>
                            和值: <strong>${cur.total}</strong> | 
                            <span class="tag ${bsClass}">${cur.big_small}</span>
                            <span class="tag ${eoClass}">${cur.even_odd}</span>
                        </div>
                    `;

                    // 更新历史表格
                    const rows = data.history.map(item => `
                        <tr>
                            <td>#${item.issue}</td>
                            <td>${item.time}</td>
                            <td>${item.numbers}</td>
                            <td>${item.total}</td>
                            <td>${item.big_small} | ${item.even_odd}</td>
                        </tr>
                    `).join('');
                    document.getElementById('history-body').innerHTML = rows;

                } catch (e) {
                    console.error("加载失败", e);
                }
            }

            // 每秒轮询一次，自动同步倒计时和最新结果
            setInterval(updateData, 1000);
            updateData();
        </script>
    </body>
    </html>
    `