import logging, re, random, asyncio
from telegram import Update, ChatPermissions, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, CallbackQueryHandler, filters

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
user_message_times, user_sticker_times, user_points, user_ranks, current_question = {}, {}, {}, {}, {}
user_total_messages, group_settings = {}, {"photos": True, "polls": True, "sleep_mode": False}

pending_subscribe_msgs = {}

OMAR_USER_ID, OMAR_USERNAME, CHANNEL_USERNAME, CHANNEL_LINK = 8694000475, "@Lerex08", "@Lerex089", "https://t.me"
DEV_SIGNATURE = "--- المطور عمر ---"
RULES_TEXT = "قوانين المجموعة: يمنع نشر الروابط والاعلانات والشتائم الكفرية وإعادة التوجيه."
BLACK_RESPONSES = ["شو بدك هلق؟ حل عني وعن سماي 😡", "نعم يا فصعون القروب شو بدك؟ 🤨", "سد حنكك هلق مو فاضيلك عم اطبخ 🤫", "مين نادى بلاك؟ روح نام بكرا عندك مدرسة 🥱"]
CULTURAL_QUESTIONS = [{"q": "ما هو اطول نهر في العالم؟", "a": "النيل"}, {"q": "ما هي عاصمة فرنسا？", "a": "باريس"}]

async def delete_msg_after_timer(context, chat_id, message_id, seconds):
    await asyncio.sleep(seconds)
    try: await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception: pass

async def delete_sub_msg_after_30_seconds(context, chat_id, message_id, user_key):
    await asyncio.sleep(30)
    try:
        if user_key in pending_subscribe_msgs and pending_subscribe_msgs[user_key] == message_id:
            await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
            pending_subscribe_msgs.pop(user_key, None)
    except Exception: pass

async def unmute_user_after_20_seconds(context, chat_id, user_id):
    await asyncio.sleep(20)
    try:
        await context.bot.restrict_chat_member(
            chat_id=chat_id, user_id=user_id,
            permissions=ChatPermissions(
                can_send_messages=True, can_send_audios=True, can_send_documents=True,
                can_send_photos=group_settings["photos"], can_send_videos=True, can_send_other_messages=True, can_add_web_page_previews=True
            )
        )
    except Exception: pass

async def handle_check_subscription_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    chat_id = update.effective_chat.id
    user_key = f"{chat_id}_{user.id}"
    
    try:
        channel_member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user.id)
        if channel_member.status not in ["left", "kicked"]:
            if user_key in pending_subscribe_msgs:
                msg_id = pending_subscribe_msgs[user_key]
                try: await context.bot.delete_message(chat_id=chat_id, message_id=msg_id)
                except Exception: pass
                pending_subscribe_msgs.pop(user_key, None)
            
            success_msg = await context.bot.send_message(chat_id=chat_id, text=f"تم تفعيل حسابك بالقروب بعد الاشتراك بالقناة يا {user.first_name}! ✨")
            asyncio.create_task(delete_msg_after_timer(context, chat_id, success_msg.message_id, 5))
        else:
            await context.bot.send_message(chat_id=chat_id, text="انضم لقناة مؤامرة أولاً ثم اضغط على زر التحقق.")
    except Exception: pass

async def filter_and_protect_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message: return
    chat_id, user = update.effective_chat.id, update.message.from_user
    text = (update.message.text or "").lower()
    clean_text = text.strip()

    if update.message.forward_origin and user.id != OMAR_USER_ID:
        try: await update.message.delete()
        except Exception: pass
        return

    if update.message.sticker and user.id != OMAR_USER_ID:
        try: await update.message.delete()
        except Exception: pass
        return

    if not update.message.text: return
    user_points[user.id] = user_points.get(user.id, 0) + 1
    user_total_messages[user.id] = user_total_messages.get(user.id, 0) + 1

    if user.id != OMAR_USER_ID:
        try:
            channel_member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user.id)
            if channel_member.status in ["left", "kicked"]:
                await update.message.delete()
                
                user_key = f"{chat_id}_{user.id}"
                if user_key in pending_subscribe_msgs:
                    try: await context.bot.delete_message(chat_id=chat_id, message_id=pending_subscribe_msgs[user_key])
                    except Exception: pass

                design_text = f"عذرا عزيزي {user.first_name}! يمنع التفاعل قبل الانضمام لقناتنا الرسمية: مؤامرة. اشترك بالقناة اولا ثم اضغط على زر التحقق بالاسفل لتفعيل حسابك والكتابة!"
                keyboard = [
                    [InlineKeyboardButton("اضغط هنا للاشتراك بالقناة", url=CHANNEL_LINK)],
                    [InlineKeyboardButton("اشتركت اضغط للتحقق", callback_data="check_sub")]
                ]
                alert_msg = await context.bot.send_message(chat_id=chat_id, text=design_text, reply_markup=InlineKeyboardMarkup(keyboard))
                pending_subscribe_msgs[user_key] = alert_msg.message_id
                asyncio.create_task(delete_sub_msg_after_30_seconds(context, chat_id, alert_msg.message_id, user_key))
                return
        except Exception: pass

    if "سلام" in text:
        await update.message.reply_text("وعليكم السلام يا غالي نورت القروب 🤍")
        return
    if "قوانين" in text or "القوانين" in text:
        await update.message.reply_text(f"{RULES_TEXT}\n{DEV_SIGNATURE}")
        return
    if "عمر" in text:
        await update.message.reply_text("مطوري الوحش 🔥💪")
        return
    if "بلاك" in text:
        await update.message.reply_text(random.choice(BLACK_RESPONSES))
        return
    if "تفاعلي" in text:
        await update.message.reply_text(f"📊 إحصائيات تفاعلك يا {user.first_name}:\n✉️ رسايلك: {user_total_messages.get(user.id, 0)}\n💰 نقاطك: {user_points.get(user.id, 0)}")
        return
    if "المتفجرين" in text:
        sorted_users = sorted(user_total_messages.items(), key=lambda x: x, reverse=True)[:5]
        top_text = "🔥 أعلى 5 أعضاء تفاعلاً اليوم:\n\n"
        for i, (u_id, count) in enumerate(sorted_users, 1): top_text += f"{i}. عضو (أيدي: {u_id}) -> تفاعل: {count} رسالة\n"
        await update.message.reply_text(top_text)
        return
    if "سؤال" in text:
        q_item = random.choice(CULTURAL_QUESTIONS)
        current_question[chat_id] = q_item
        await update.message.reply_text(f"❓ سؤال ثقافي سريع: {q_item['q']}")
        return

    if chat_id in current_question and clean_text == current_question[chat_id]["a"].lower():
        user_points[user.id] = user_points.get(user.id, 0) + 50
        await update.message.reply_text(f"🎉 إجابة صحيحة يا {user.first_name}! ربحت 50 نقطة.")
        current_question.pop(chat_id, None)
        return

    member_check = await context.bot.get_chat_member(chat_id=chat_id, user_id=user.id)
    is_admin = member_check.status in ["administrator", "creator"] or user.id == OMAR_USER_ID
    if is_admin:
        if "قفل الصور" in text:
            group_settings["photos"] = False; await update.message.reply_text("تم قفل الصور."); return
        if "فتح الصور" in text:
            group_settings["photos"] = True; await update.message.reply_text("تم فتح الصور."); return
        if clean_text.startswith("كتم "):
            try:
                mins = int(clean_text[4:].strip())
                if update.message.reply_to_message:
                    target = update.message.reply_to_message.from_user
                    await context.bot.restrict_chat_member(chat_id=chat_id, user_id=target.id, permissions=ChatPermissions(can_send_messages=False))
                    await update.message.reply_text(f"تم كتم العضو @{target.username} لمدة {mins} دقائق.")
            except Exception: pass
            return

    blasphemy_words = ["الله", "رب", "دين"]
    insult_words = ["كلب", "كلبة", "حمار", "غبي", "حيوان", "تفه", "تفو", "عرص", "ديوث", "بقر", "بقرة", "خنزير"]
    targeting_keys = ["يا", "انت", "انتي", "أنت", "أنتِ"]

    is_blasphemy, is_insult = False, False
    for b_word in blasphemy_words:
        if b_word in text:
            for target in targeting_keys:
                if re.search(r'\b' + re.escape(target) + r'.*' + re.escape(b_word), text): is_blasphemy = True; break
        if is_blasphemy: break

    if not is_blasphemy:
        for i_word in insult_words:
            if i_word in text:
                if clean_text == i_word or clean_text == f"ال{i_word}": is_insult = True; break
                for target in targeting_keys:
                    if re.search(r'\b' + re.escape(target) + r'.*' + re.escape(i_word), text): is_insult = True; break
            if is_insult: break

    if is_blasphemy and user.id != OMAR_USER_ID:
        try:
            await update.message.delete()
            await context.bot.restrict_chat_member(chat_id=chat_id, user_id=user.id, permissions=ChatPermissions(can_send_messages=False))
            asyncio.create_task(unmute_user_after_20_seconds(context, chat_id, user.id))
            await context.bot.send_message(chat_id=chat_id, text=f"تنبيه! العضو @{user.username} كفر وتم كتمه تلقائياً 20 ثانية!")
            try: await context.bot.send_message(chat_id=OMAR_USER_ID, text=f"🚨 تقرير لعمر: حالة كفر! المخالف: {user.first_name} قال: {update.message.text}")
            except Exception: pass
        except Exception: pass
    elif is_insult and user.id != OMAR_USER_ID:
        try: await context.bot.send_message(chat_id=OMAR_USER_ID, text=f"📝 تقرير لعمر: شتيمة بالجروب من: {user.first_name} قال: {update.message.text}")
        except Exception: pass

async def post_init_callback(application):
    print("🚀 البوت المتطور المفتوح بدون شرطة جاهز ويعمل الآن بنجاح...")

