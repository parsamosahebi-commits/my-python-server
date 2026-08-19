import asyncio
import os
import json
from datetime import datetime, timedelta
from splusthon import SoroushClient, events
from splusthon.sessions import StringSession

# ========== تنظیمات شما ==========
# شماره تلفن دیگر ثابت نیست و در زمان اجرا پرسیده می‌شود
SESSION_FILE = "sesdsssiion.txt"
AUTO_CONFIG_FILE = "auttto_config.json"
LICENSE_FILE = "licnse.json"
# ===================================

# ========== سیستم تاریخ انقضا (قطع کامل) ==========
def load_license():
    default = {
        "start_date": None,
        "expiry_date": None,
        "is_active": True,
        "first_run": False,
        "permanently_blocked": False  # قطع کامل
    }
    if os.path.exists(LICENSE_FILE):
        try:
            with open(LICENSE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data
        except:
            return default
    return default

def save_license(data):
    with open(LICENSE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def init_license():
    license_data = load_license()
    if license_data.get("first_run", False):
        return
    now = datetime.now()
    expiry = now + timedelta(days=30)
    license_data["start_date"] = now.isoformat()
    license_data["expiry_date"] = expiry.isoformat()
    license_data["is_active"] = True
    license_data["first_run"] = True
    license_data["permanently_blocked"] = False
    save_license(license_data)
    print(f"✅ اشتراک ۳۰ روزه فعال شد!")
    print(f"📅 تاریخ شروع: {now.strftime('%Y/%m/%d %H:%M')}")
    print(f"📅 تاریخ انقضا: {expiry.strftime('%Y/%m/%d %H:%M')}")

def check_license():
    license_data = load_license()
    
    # قطع کامل
    if license_data.get("permanently_blocked", False):
        return False, "⛔ بات به طور کامل قطع شده است!"
    
    if not license_data.get("is_active", True):
        return False, "⛔ اشتراک غیرفعال شده است!"
    
    if license_data.get("expiry_date") is None:
        return True, "✅ اشتراک نامحدود"
    
    try:
        expiry = datetime.fromisoformat(license_data["expiry_date"])
        now = datetime.now()
        if now > expiry:
            # قطع کامل بعد از انقضا
            license_data["permanently_blocked"] = True
            license_data["is_active"] = False
            save_license(license_data)
            return False, "⛔ بات به طور کامل قطع شد! اشتراک منقضی شده است."
        remaining = expiry - now
        days = remaining.days
        hours = remaining.seconds // 3600
        minutes = (remaining.seconds % 3600) // 60
        return True, f"✅ {days} روز و {hours} ساعت و {minutes} دقیقه باقی‌مانده"
    except:
        return True, "✅ اشتراک فعال"

# ===================================

# ========== ذخیره و بازیابی تنظیمات خودکار ==========
def save_auto_config(chat_id, command, count, delay, text=""):
    config = {
        'chat_id': chat_id,
        'command': command,
        'count': count,
        'delay': delay,
        'text': text
    }
    with open(AUTO_CONFIG_FILE, "w") as f:
        json.dump(config, f)
    print(f"✅ تنظیمات خودکار ذخیره شد: {command} {count} {delay}")

def load_auto_config():
    if os.path.exists(AUTO_CONFIG_FILE):
        try:
            with open(AUTO_CONFIG_FILE, "r") as f:
                return json.load(f)
        except:
            return None
    return None

def clear_auto_config():
    if os.path.exists(AUTO_CONFIG_FILE):
        os.remove(AUTO_CONFIG_FILE)
        print("✅ تنظیمات خودکار پاک شد!")
# ===================================

if os.path.exists(SESSION_FILE):
    try:
        with open(SESSION_FILE, "r") as f:
            session_string = f.read().strip()
        if session_string:
            session = StringSession(session_string)
            print("✅ سشن قبلی پیدا شد!")
        else:
            session = StringSession()
            print("🆕 سشن جدید ساخته شد!")
    except:
        session = StringSession()
        print("🆕 سشن جدید ساخته شد!")
else:
    session = StringSession()
    print("🆕 سشن جدید ساخته شد!")

client = SoroushClient(session)

saved_message = None
forward_tasks = {}
spam_tasks = {}
spam_configs = {}
reply_tasks = {}
reply_configs = {}
custom_text = "سلام!"
reply_text = "✅"

stats = {
    'spam': 0,
    'forward': 0,
    'reply': 0,
    'total': 0
}

sent_messages = []

@client.on(events.NewMessage)
async def handler(event):
    global saved_message, custom_text, reply_text, stats, sent_messages
    
    # ========== بررسی اعتبار اشتراک (قطع کامل) ==========
    is_valid, license_msg = check_license()
    if not is_valid:
        await event.reply(f"""
⛔⛔⛔ **بات به طور کامل قطع شده است!** ⛔⛔⛔

{license_msg}

این بات دیگر هیچ فعالیتی نخواهد داشت.
برای اطلاعات بیشتر با پشتیبانی تماس بگیرید.
        """)
        # قطع کامل و عدم پردازش هیچ دستوری
        return
    
    chat_id = event.chat_id
    text = event.message.text or ""
    
    try:
        me = await client.get_me()
        if event.sender_id != me.id:
            return
    except:
        pass
    
    print(f"📩 پیام دریافت شد: {text}")
    
    # ========== /help ==========
    if text == "/help":
        _, license_msg = check_license()
        await event.reply(f"""
🔥 راهنمای سریع

📝 تنظیم متن:
/settex [متن]  → متن اسپم
/setreply [متن] → متن ریپلای

🚀 اسپم:
/start [تعداد] [زمان] → اسپم

💬 ریپلای:
/reply [تعداد] [زمان] → ریپلای (ریپلای کن)

📤 فوروارد:
/setfor → ذخیره پیام (ریپلای کن)
/for [تعداد] [زمان] → فوروارد

🔄 خودکار:
/autospam [تعداد] [زمان] → ذخیره اسپم خودکار
/autoreply [تعداد] [زمان] → ذخیره ریپلای خودکار
/autofor → ذخیره فوروارد خودکار
/autoclear → پاک کردن تنظیمات خودکار

🗑️ پاک کردن:
/deletetex → پاک کردن همه
/deletetex all → پاک کردن گروهی

📊 آمار:
/stats → آمار

🛑 توقف:
/stop → توقف همه
/stopspam → توقف اسپم
/stopreply → توقف ریپلای
/stopfor → توقف فوروارد

💡 تعداد 0 = بی‌نهایت | زمان حداقل 0.01

━━━━━━━━━━━━━━━━━━━━
📋 **وضعیت اشتراک:**
{license_msg}
        """)
        return
    
    # ========== /status ==========
    elif text == "/status":
        _, license_msg = check_license()
        await event.reply(f"""
📋 **وضعیت بات:**

{license_msg}

📊 مجموع پیام‌های ارسال شده: {stats['total']}
        """)
        return
    
    # ========== ادامه دستورات ==========
    elif text.startswith("/autospam"):
        parts = text.split()
        try:
            count = int(parts[1]) if len(parts) > 1 else 10
            delay = float(parts[2]) if len(parts) > 2 else 0.1
        except:
            await event.reply("❌ /autospam [تعداد] [زمان]\nمثال: /autospam 100 0.1")
            return
        if delay <= 0:
            delay = 0.1
        save_auto_config(chat_id, 'start', count, delay, custom_text)
        await event.reply(f"""
✅ اسپم خودکار ذخیره شد!
📊 تعداد: {count}
⏱️  زمان: {delay}s
📝 متن: {custom_text}
🔄 بعد از هر ریاستارت، خودکار شروع میشه!
        """)
        return
    
    elif text.startswith("/autoreply"):
        parts = text.split()
        try:
            count = int(parts[1]) if len(parts) > 1 else 5
            delay = float(parts[2]) if len(parts) > 2 else 0.5
        except:
            await event.reply("❌ /autoreply [تعداد] [زمان]\nمثال: /autoreply 5 0.5")
            return
        if delay <= 0:
            delay = 0.1
        if saved_message is None:
            await event.reply("❌ اول با /setfor یک پیام ذخیره کن!")
            return
        save_auto_config(chat_id, 'reply', count, delay, reply_text)
        await event.reply(f"""
✅ ریپلای خودکار ذخیره شد!
📊 تعداد: {count}
⏱️  زمان: {delay}s
💬 متن: {reply_text}
🔄 بعد از هر ریاستارت، خودکار شروع میشه!
        """)
        return
    
    elif text == "/autofor":
        if saved_message is None:
            await event.reply("❌ اول با /setfor یک پیام ذخیره کن!")
            return
        save_auto_config(chat_id, 'for', 10, 0.5, "")
        await event.reply("""
✅ فوروارد خودکار ذخیره شد!
🔄 بعد از هر ریاستارت، خودکار شروع میشه!
        """)
        return
    
    elif text == "/autoclear":
        clear_auto_config()
        await event.reply("""
✅ تنظیمات خودکار پاک شد!
🔄 بعد از ریاستارت، هیچ کاری انجام نمیشه.
        """)
        return
    
    elif text == "/stats":
        await event.reply(f"""
📊 آمار کلی:
📨 اسپم: {stats['spam']}
🔄 فوروارد: {stats['forward']}
💬 ریپلای: {stats['reply']}
━━━━━━━━━━━━━━━
📌 مجموع: {stats['total']}
📝 متن اسپم: {custom_text}
💬 متن ریپلای: {reply_text}
        """)
        return
    
    elif text.startswith("/deletetex"):
        if not sent_messages:
            await event.reply("❌ هیچ پیامی نیست!")
            return
        parts = text.split()
        all_mode = len(parts) > 1 and parts[1].lower() == "all"
        total = len(sent_messages)
        msg = await event.reply(f"🗑️ در حال پاک کردن {total} پیام..." + (" ⚡" if all_mode else ""))
        deleted_count = 0
        if all_mode:
            chunk_size = 10
            for i in range(0, len(sent_messages), chunk_size):
                chunk = sent_messages[i:i+chunk_size]
                try:
                    await client.delete_messages(chat_id, chunk)
                    deleted_count += len(chunk)
                except Exception as e:
                    print(f"❌ خطا: {e}")
                    for msg_id in chunk:
                        try:
                            await client.delete_messages(chat_id, msg_id)
                            deleted_count += 1
                        except:
                            pass
        else:
            for msg_id in sent_messages:
                try:
                    await client.delete_messages(chat_id, msg_id)
                    deleted_count += 1
                except Exception as e:
                    print(f"❌ خطا: {e}")
        sent_messages = []
        stats = {'spam': 0, 'forward': 0, 'reply': 0, 'total': 0}
        await msg.edit(f"✅ {deleted_count} پیام پاک شد!")
        return
    
    elif text.startswith("/settex"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await event.reply(f"❌ متن اسپم: {custom_text}\nمثال: /settex متن جدید")
            return
        custom_text = parts[1]
        await event.reply(f"✅ متن اسپم: {custom_text}")
        print(f"📝 متن اسپم: {custom_text}")
        return
    
    elif text.startswith("/setreply"):
        parts = text.split(maxsplit=1)
        if len(parts) < 2:
            await event.reply(f"❌ متن ریپلای: {reply_text}\nمثال: /setreply متن جدید")
            return
        reply_text = parts[1]
        await event.reply(f"✅ متن ریپلای: {reply_text}")
        print(f"💬 متن ریپلای: {reply_text}")
        return
    
    elif text == "/setfor":
        if not event.message.reply_to_msg_id:
            await event.reply("❌ روی پیام ریپلای کن!")
            return
        try:
            msg_id = event.message.reply_to_msg_id
            replied_msg = await client.get_messages(chat_id, ids=msg_id)
            if replied_msg is None:
                await event.reply("❌ پیام پیدا نشد!")
                return
            saved_message = {
                'chat_id': chat_id,
                'msg_id': msg_id
            }
            msg_text = replied_msg.text or "📎"
            preview = msg_text[:50] + "..." if len(msg_text) > 50 else msg_text
            await event.reply(f"✅ پیام ذخیره شد!\n📝 {preview}")
            print(f"✅ پیام ذخیره شد - آیدی: {msg_id}")
        except Exception as e:
            await event.reply(f"❌ خطا: {str(e)}")
        return
    
    elif text.startswith("/reply"):
        if not event.message.reply_to_msg_id:
            await event.reply("❌ روی پیام ریپلای کن!")
            return
        parts = text.split()
        count = 5
        delay = 0.5
        try:
            if len(parts) >= 2:
                count = int(parts[1])
            if len(parts) >= 3:
                delay = float(parts[2])
        except:
            await event.reply("❌ /reply [تعداد] [زمان]\nمثال: /reply 5 0.5")
            return
        if delay <= 0:
            delay = 0.1
        target_msg_id = event.message.reply_to_msg_id
        reply_msg = reply_text
        reply_configs[chat_id] = {
            'target_msg_id': target_msg_id,
            'text': reply_msg,
            'count': count,
            'delay': delay
        }
        if chat_id in reply_tasks:
            reply_tasks[chat_id].cancel()
        task = asyncio.create_task(reply_loop(chat_id))
        reply_tasks[chat_id] = task
        count_text = "∞" if count == 0 else count
        await event.reply(f"✅ ریپلای شروع شد!\n📊 {count_text} | ⏱️ {delay}s")
        return
    
    elif text.startswith("/start"):
        parts = text.split()
        count = 10
        delay = 0.01
        try:
            if len(parts) >= 2:
                count = int(parts[1])
            if len(parts) >= 3:
                delay = float(parts[2])
        except:
            await event.reply("❌ /start [تعداد] [زمان]\nمثال: /start 10 0.01")
            return
        if delay <= 0:
            delay = 0.01
        spam_msg = custom_text
        if chat_id in spam_tasks:
            spam_tasks[chat_id].cancel()
        spam_configs[chat_id] = {
            'text': spam_msg,
            'count': count,
            'delay': delay
        }
        task = asyncio.create_task(spam_loop(chat_id))
        spam_tasks[chat_id] = task
        count_text = "∞" if count == 0 else count
        await event.reply(f"✅ اسپم شروع شد!\n📊 {count_text} | ⏱️ {delay}s\n📝 {spam_msg}")
        return
    
    elif text.startswith("/for"):
        if saved_message is None:
            await event.reply("❌ اول /setfor کن!")
            return
        parts = text.split()
        try:
            count = int(parts[1]) if len(parts) > 1 else 5
            delay = float(parts[2]) if len(parts) > 2 else 0.01
        except:
            await event.reply("❌ /for [تعداد] [زمان]\nمثال: /for 10 0.01")
            return
        if delay <= 0:
            delay = 0.01
        if chat_id in forward_tasks:
            forward_tasks[chat_id].cancel()
        task = asyncio.create_task(forward_loop(chat_id, count, delay))
        forward_tasks[chat_id] = task
        count_text = "∞" if count == 0 else count
        await event.reply(f"✅ فوروارد شروع شد!\n📊 {count_text} | ⏱️ {delay}s")
        return
    
    elif text == "/stop":
        stopped = False
        if chat_id in spam_tasks and not spam_tasks[chat_id].done():
            spam_tasks[chat_id].cancel()
            stopped = True
        if chat_id in forward_tasks and not forward_tasks[chat_id].done():
            forward_tasks[chat_id].cancel()
            stopped = True
        if chat_id in reply_tasks and not reply_tasks[chat_id].done():
            reply_tasks[chat_id].cancel()
            stopped = True
        if stopped:
            await event.reply("⛔ همه متوقف شد!")
        else:
            await event.reply("⚠️ چیزی در حال اجرا نیست!")
        return
    
    elif text == "/stopspam":
        if chat_id in spam_tasks and not spam_tasks[chat_id].done():
            spam_tasks[chat_id].cancel()
            await event.reply("⛔ اسپم متوقف شد!")
        else:
            await event.reply("⚠️ اسپم در حال اجرا نیست!")
        return
    
    elif text == "/stopreply":
        if chat_id in reply_tasks and not reply_tasks[chat_id].done():
            reply_tasks[chat_id].cancel()
            await event.reply("⛔ ریپلای متوقف شد!")
        else:
            await event.reply("⚠️ ریپلای در حال اجرا نیست!")
        return
    
    elif text == "/stopfor":
        if chat_id in forward_tasks and not forward_tasks[chat_id].done():
            forward_tasks[chat_id].cancel()
            await event.reply("⛔ فوروارد متوقف شد!")
        else:
            await event.reply("⚠️ فوروارد در حال اجرا نیست!")
        return

async def reply_loop(chat_id):
    global stats, sent_messages
    config = reply_configs.get(chat_id)
    if not config:
        return
    count = config['count']
    target_msg_id = config['target_msg_id']
    text = config['text']
    i = 0
    while True:
        try:
            i += 1
            msg = await client.send_message(chat_id, text, reply_to=target_msg_id)
            sent_messages.append(msg.id)
            stats['reply'] += 1
            stats['total'] += 1
            print(f"💬 ریپلای {i}/{count if count > 0 else '∞'}")
            await asyncio.sleep(config['delay'])
            if count > 0 and i >= count:
                break
        except asyncio.CancelledError:
            print(f"⛔ ریپلای متوقف شد")
            break
        except Exception as e:
            print(f"❌ خطا: {e}")
            await asyncio.sleep(1)
    if chat_id in reply_tasks:
        del reply_tasks[chat_id]

async def spam_loop(chat_id):
    global stats, sent_messages
    config = spam_configs.get(chat_id)
    if not config:
        return
    count = config['count']
    i = 0
    while True:
        try:
            i += 1
            msg = await client.send_message(chat_id, config['text'])
            sent_messages.append(msg.id)
            stats['spam'] += 1
            stats['total'] += 1
            print(f"📨 اسپم {i}/{count if count > 0 else '∞'}")
            await asyncio.sleep(config['delay'])
            if count > 0 and i >= count:
                break
        except asyncio.CancelledError:
            print(f"⛔ اسپم متوقف شد")
            break
        except Exception as e:
            print(f"❌ خطا: {e}")
            await asyncio.sleep(1)
    if chat_id in spam_tasks:
        del spam_tasks[chat_id]

async def forward_loop(chat_id, count, delay):
    global stats, sent_messages, saved_message
    i = 0
    while True:
        try:
            i += 1
            msg = await client.forward_messages(chat_id, saved_message['msg_id'], saved_message['chat_id'])
            if hasattr(msg, 'id'):
                sent_messages.append(msg.id)
            stats['forward'] += 1
            stats['total'] += 1
            print(f"🔄 فوروارد {i}/{count if count > 0 else '∞'}")
            await asyncio.sleep(delay)
            if count > 0 and i >= count:
                break
        except asyncio.CancelledError:
            print(f"⛔ فوروارد متوقف شد")
            break
        except Exception as e:
            print(f"❌ خطا: {e}")
            await asyncio.sleep(1)
    if chat_id in forward_tasks:
        del forward_tasks[chat_id]

# ========== اجرای خودکار بعد از ریاستارت ==========
async def auto_start():
    config = load_auto_config()
    if config is None:
        return
    chat_id = config['chat_id']
    command = config['command']
    count = config['count']
    delay = config['delay']
    print(f"🔄 اجرای خودکار: {command} {count} {delay}")
    await asyncio.sleep(5)
    try:
        if command == 'start':
            text = config.get('text', custom_text)
            await client.send_message(chat_id, f"/start {count} {delay}")
            print(f"✅ اسپم خودکار شروع شد! {count} {delay}")
        elif command == 'reply':
            if saved_message:
                text = config.get('text', reply_text)
                await client.send_message(chat_id, f"/reply {count} {delay}")
                print(f"✅ ریپلای خودکار شروع شد! {count} {delay}")
            else:
                print("❌ پیامی برای ریپلای خودکار ذخیره نشده!")
        elif command == 'for':
            if saved_message:
                await client.send_message(chat_id, f"/for {count} {delay}")
                print(f"✅ فوروارد خودکار شروع شد! {count} {delay}")
            else:
                print("❌ پیامی برای فوروارد خودکار ذخیره نشده!")
    except Exception as e:
        print(f"❌ خطا در اجرای خودکار: {e}")

# ========== keep_alive ==========
async def keep_alive(phone):
    while True:
        try:
            await asyncio.sleep(30)
            await client.send_message(phone, "🔄")
        except:
            await asyncio.sleep(10)

# ========== main ==========
async def main():
    print("🚀 در حال اتصال به سروش...")
    
    # تنظیم اولین اجرا (۳۰ روز)
    init_license()
    
    # نمایش وضعیت اشتراک
    is_valid, msg = check_license()
    print(f"📋 {msg}")
    
    # 📱 دریافت شماره تلفن از کاربر در ترمینال
    phone = input("📱 شماره تلفن خود را وارد کنید (مثلاً 09123456789): ").strip()
    if not phone:
        print("❌ شماره تلفن نمی‌تواند خالی باشد.")
        return
    
    try:
        await client.start(phone=phone)
        session_string = client.session.save()
        with open(SESSION_FILE, "w") as f:
            f.write(session_string)
        print("✅ سشن ذخیره شد!")
        me = await client.get_me()
        print(f"👤 آیدی: {me.id}")
        print(f"📱 شماره: {me.phone}")
        print("✅ ربات آماده است!")
        await auto_start()
    except Exception as e:
        print(f"❌ خطا: {e}")
        print(f"🔄 rm {SESSION_FILE}")
        return
    
    print("""
🔥 ربات روشن شد!
📌 /help → راهنما
📌 /status → وضعیت اشتراک
📌 /autospam → ذخیره اسپم خودکار
📌 /autoclear → پاک کردن تنظیمات خودکار
    """)
    
    asyncio.create_task(keep_alive(phone))
    await client.run_until_disconnected()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⛔ ربات متوقف شد!")