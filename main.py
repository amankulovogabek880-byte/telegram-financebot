import requests
import json
import time
import os

TOKEN = "8425649251:AAGurFpQswVNomN98rwujdvESCsLi0spKpA"
URL = f"https://api.telegram.org/bot{TOKEN}/"
DB_FILE = "xarajatlar.json"

# =================================
# DATABASE
# =================================
data = {"x_tmp": {}, "xarajatlar": {}}

if os.path.exists(DB_FILE):
    loaded = json.load(open(DB_FILE, "r", encoding="utf-8"))
    data["x_tmp"] = loaded.get("x_tmp", {})
    old_list = loaded.get("xarajatlar", [])
    data["xarajatlar"] = {}
    if isinstance(old_list, list):
        data["xarajatlar"]["unknown"] = old_list
    elif isinstance(old_list, dict):
        data["xarajatlar"] = old_list

def db_save():
    json.dump(data, open(DB_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=4)

# =================================
# TELEGRAM FUNKSIYALARI
# =================================
def send_message(chat_id, text, reply_markup=None):
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    requests.post(URL + "sendMessage", json=payload)

def send_buttons(chat_id, text, buttons):
    markup = {"inline_keyboard": buttons}
    send_message(chat_id, text, markup)

def get_updates(offset=None):
    params = {"timeout": 10, "offset": offset}
    resp = requests.get(URL + "getUpdates", params=params)
    return resp.json()

def answer_callback(cb_id):
    requests.post(URL + "answerCallbackQuery", json={"callback_query_id": cb_id})

# =================================
# MENYU
# =================================
def show_main_menu(chat_id):
    buttons = [
        [{"text": "1️⃣ Xarajat qo'shish", "callback_data": "menu:add"}],
        [{"text": "2️⃣ Statistika", "callback_data": "menu:stats"}],
        [{"text": "3️⃣ Barcha xarajatlar", "callback_data": "menu:list"}],
        [{"text": "0️⃣ Chiqish", "callback_data": "menu:exit"}]
    ]
    send_buttons(chat_id, "📋 Asosiy menyu. Tanlang:", buttons)

# =================================
# XARAJAT FUNKSIYALARI
# =================================
def ask_status_buttons(chat_id, uid):
    buttons = [
        [{"text": "✔ Kerakli", "callback_data": f"status:kerakli:{uid}"}],
        [{"text": "❌ Keraksiz", "callback_data": f"status:keraksiz:{uid}"}]
    ]
    send_buttons(chat_id, "Bu xarajat qanaqa?", buttons)

def add_expense(chat_id, uid, text):
    try:
        parts = text.split()
        nomi = parts[0]
        miqdor = float(parts[1])
        kategoriya = parts[2] if len(parts) > 2 else "Boshqa"
    except:
        send_message(chat_id, "❌ Format noto‘g‘ri!\nMasalan: coffee 15000 taom")
        return
    data["x_tmp"][uid] = {"nomi": nomi, "miqdor": miqdor, "kategoriya": kategoriya}
    ask_status_buttons(chat_id, uid)

def save_expense(chat_id, uid, status):
    temp = data["x_tmp"].get(uid)
    if not temp:
        send_message(chat_id, "❌ Avval xarajat yozing.")
        return
    new_exp = {**temp, "status": status}
    if uid not in data["xarajatlar"]:
        data["xarajatlar"][uid] = []
    data["xarajatlar"][uid].append(new_exp)
    data["x_tmp"][uid] = {}
    db_save()
    send_message(chat_id,
                 f"✔ Saqlandi!\n{new_exp['nomi']} - {new_exp['miqdor']} so'm\nKategoriya: {new_exp['kategoriya']}\nStatus: {new_exp['status']}")
    show_main_menu(chat_id)

def list_expenses(chat_id, uid):
    x = data["xarajatlar"].get(uid, [])
    if not x:
        send_message(chat_id, "📭 Sizning xarajatingiz yo‘q.")
        return
    txt = "📋 *Sizning xarajatlaringiz:*\n\n"
    for i, item in enumerate(x, start=1):
        status = item.get("status", "Noma'lum")
        txt += f"{i}. {item['nomi']} - {item['miqdor']} so‘m - {item['kategoriya']} ({status})\n"
    send_message(chat_id, txt)

def stats(chat_id, uid):
    x = data["xarajatlar"].get(uid, [])
    kerakli = sum(i["miqdor"] for i in x if i.get("status") == "kerakli")
    keraksiz = sum(i["miqdor"] for i in x if i.get("status") == "keraksiz")
    txt = (
        "📊 *Sizning Statistikangiz:*\n\n"
        f"✔ Kerakli: {kerakli} so‘m\n"
        f"❌ Keraksiz: {keraksiz} so‘m\n"
        f"Balans: {kerakli - keraksiz} so‘m"
    )
    send_message(chat_id, txt)

# =================================
# MAIN LOOP
# =================================
def main():
    offset = None
    print("💵 Finance Tracker Bot ishga tushdi...")
    while True:
        updates = get_updates(offset)
        if "result" in updates:
            for u in updates["result"]:
                offset = u["update_id"] + 1

                # CALLBACK
                if "callback_query" in u:
                    cb = u["callback_query"]
                    cb_id = cb["id"]
                    chat_id = cb["message"]["chat"]["id"]
                    uid = str(cb["from"]["id"])
                    data_cb = cb["data"]
                    answer_callback(cb_id)

                    if data_cb.startswith("menu:"):
                        action = data_cb.split(":")[1]
                        if action == "add":
                            send_message(chat_id, "Xarajat kiriting: Masalan `coffee 15000 taom`")
                        elif action == "stats":
                            stats(chat_id, uid)
                        elif action == "list":
                            list_expenses(chat_id, uid)
                        elif action == "exit":
                            send_message(chat_id, "Dasturdan chiqildi.")
                        continue

                    if data_cb.startswith("status:"):
                        _, status, tmp_uid = data_cb.split(":")
                        save_expense(chat_id, tmp_uid, status)
                        continue

                # MESSAGE
                if "message" not in u:
                    continue

                msg = u["message"]
                chat_id = msg["chat"]["id"]
                uid = str(msg["from"]["id"])
                text = msg.get("text", "")

                if text == "/start":
                    send_message(chat_id, "👋 Salom! Finance Tracker Bot ishga tayyor.")
                    show_main_menu(chat_id)
                    continue

                add_expense(chat_id, uid, text)

        time.sleep(0.05)

if __name__ == "__main__":
    main()
