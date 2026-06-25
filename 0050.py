import os
import time
from datetime import datetime
import requests

# ==================== 🛠️ 系統基礎參數設定 ====================
TELEGRAM_TOKEN = "8770373003:AAGG7CrKXSs91GMOs39Ao_MzT2Crg8H-SDE"
CHAT_ID = "-1004342958295"

LOG_FILE_PATH = r"C:\XQ_Signal\falcon_log.txt"
STRATEGY_BUDGET = 50000
# ==========================================================

# 全局變數
daily_history_tracks = []
GLOBAL_SENT_REGISTRY = set()

# 🎯 0050 完整成分股代碼對照表
STOCK_NAME_MAP = {
    "2330": "台積電", "2454": "聯發科", "2317": "鴻海", "2308": "台達電",
    "2303": "聯電", "2881": "富邦金", "2882": "國泰金", "2412": "中華電",
    "2891": "中信金", "3711": "日月光投控", "2382": "廣達", "2886": "兆豐金",
    "1301": "台塑", "2884": "玉山金", "1303": "南亞", "2892": "第一金",
    "2357": "華碩", "2885": "元大金", "3008": "大立光", "2880": "華南金",
    "2327": "國巨", "2912": "統一超", "1216": "統一", "2883": "開發金",
    "2002": "中鋼", "2887": "台新金", "2207": "和泰車", "2395": "研華",
    "5880": "合庫金", "1326": "台化", "2379": "瑞昱", "3045": "台灣大",
    "2890": "永豐金", "3034": "聯詠", "2345": "智邦", "2603": "長榮",
    "4904": "遠傳", "1101": "台泥", "2301": "光寶科", "2408": "南亞科", 
    "2609": "陽明", "2615": "萬海", "5871": "中租-KY", "6505": "台塑化", 
    "2801": "彰銀", "2888": "新光金", "1402": "遠東新", "2105": "正新", 
    "9904": "寶成", "1102": "亞泥", "0050": "元大台灣50"
}

def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "Markdown"}
    try:
        response = requests.post(url, json=payload, timeout=5)
        return response.status_code == 200
    except Exception as e:
        print(f"⚠️ 網路異常: {e}")
        return False

def build_notification_text(action, symbol, name, price, score):
    current_clock = datetime.now().strftime("%H:%M:%S")
    short_time = current_clock[:5]
    clean_symbol = symbol.split('.')[0]

    # 名稱轉換核心
    if name.lower() == 'x' and clean_symbol in STOCK_NAME_MAP:
        real_name = STOCK_NAME_MAP[clean_symbol]
    else:
        real_name = name

    # 紀錄今日歷史軌跡
    if action == "Buy":
        track_entry = f"{short_time} | 📈 買進 | {clean_symbol} {real_name} | {price:,.2f} 元 ({score}分)"
        daily_history_tracks.append(track_entry)
    elif action == "Sell":
        track_entry = f"{short_time} | 📉 賣出 | {clean_symbol} {real_name} | {price:,.2f} 元"
        daily_history_tracks.append(track_entry)

    history_block = "\n".join(daily_history_tracks)

    if action == "Buy":
        estimated_shares = int(STRATEGY_BUDGET / price)
        message = (
            f"⚡ 【Alpha 獵鷹自動化交易系統(0050)】\n\n"
            f"🔴 最新買進訊號\n"
            f"標的： {clean_symbol} {real_name}\n"
            f"價格： {price:,.2f} 元\n"
            f"預估股數： {estimated_shares:,} 股\n"
            f"推薦分數： {score} 分\n"
            f"觸發時間： {current_clock}\n\n"
            f"⏳ 今日歷史軌跡：\n"
            f"{history_block}"
        )
    else:
        message = (
            f"⚡ 【Alpha 獵鷹自動化交易系統(0050)】\n\n"
            f"🟢 最新賣出訊號\n"
            f"標的： {clean_symbol} {real_name}\n"
            f"價格： {price:,.2f} 元\n"
            f"觸發時間： {current_clock}\n\n"
            f"⏳ 今日歷史軌跡：\n"
            f"{history_block}"
        )
    return message, real_name

def monitor_falcon_log():
    print("🦅 Alpha 獵鷹守護進程【雙向去重鐵壁版】已啟動...")
    print(f"📂 監控目標檔案: {LOG_FILE_PATH}")
    
    log_dir = os.path.dirname(LOG_FILE_PATH)
    if not os.path.exists(log_dir): os.makedirs(log_dir)
    if not os.path.exists(LOG_FILE_PATH):
        with open(LOG_FILE_PATH, "w", encoding="utf-8") as f: f.write("")

    last_snapshot_size = 0

    while True:
        try:
            if not os.path.exists(LOG_FILE_PATH):
                time.sleep(0.5)
                continue

            current_size = os.path.getsize(LOG_FILE_PATH)

            if current_size != last_snapshot_size:
                time.sleep(0.1) # 穩健停頓，等待寫入完成
                
                with open(LOG_FILE_PATH, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()

                    for line in lines:
                        clean_line = line.strip()
                        if not clean_line: continue

                        parts = clean_line.split(",")
                        if len(parts) < 7: continue

                        _, _, action, symbol, name, price_str, score_str = parts[:7]
                        clean_sym = symbol.split('.')[0]
                        
                        # 🔒 終極鐵壁去重金鑰 (包含 action，讓 Buy 與 Sell 的防禦鎖各自獨立)
                        signal_key = f"{clean_sym}_{action}"
                        
                        if signal_key in GLOBAL_SENT_REGISTRY:
                            continue

                        price = float(price_str)
                        score = int(score_str)

                        notification_msg, real_name = build_notification_text(
                            action, symbol, name, price, score
                        )

                        # 在發送前鎖定
                        GLOBAL_SENT_REGISTRY.add(signal_key)

                        print(f"📥 偵測到 XQ 原始訊號: {clean_line}")
                        send_success = send_telegram_message(notification_msg)

                        if send_success:
                            print(f"🚀 【{real_name}】{action} 訊號已成功送達 Telegram！")
                        else:
                            print(f"🛑 傳送失敗，解除鎖定...")
                            GLOBAL_SENT_REGISTRY.remove(signal_key)

                last_snapshot_size = os.path.getsize(LOG_FILE_PATH)

        except Exception as e:
            print(f"⚠️ 監控異常: {e}")

        time.sleep(0.5)

if __name__ == "__main__":
    monitor_falcon_log()