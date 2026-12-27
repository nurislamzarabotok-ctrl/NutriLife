import asyncio
import json
import logging
import os
from io import BytesIO
from pathlib import Path

from aiohttp import web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from ai_service import AIService
from config import load_settings
from db import Database
from security import (
    derive_webhook_secret,
    escape_html,
    is_admin,
    normalize_recovery_code,
    sanitize_user_text,
    sha256_bytes,
    sign_book_token,
)
from texts import TEXTS

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("nutrilife")

settings = load_settings()
db = Database(settings.db_path, pepper=settings.book_token_secret or "nutrilife-pepper")
ai = AIService(settings)
router = Router()

PDF_RU = "21_Дневное_Меню_для_Снижения_Веса_(без_пустых_страниц).pdf"
PDF_KZ = "21_Күндік_Мәзір_Артық_Салмақтан_Арылуға_(бос_беттерсіз).pdf"


class UserStates(StatesGroup):
    waiting_receipt = State()
    ai_chat = State()
    waiting_recovery_code = State()
    support_chat = State()
    refund_reason = State()
    refund_phone = State()


class AdminStates(StatesGroup):
    replying_ticket = State()


def t(lang: str, key: str) -> str:
    return TEXTS.get(lang, TEXTS["ru"]).get(key, TEXTS["ru"].get(key, ""))


def user_lang(user_id: int) -> str:
    u = db.get_user(user_id)
    return u["lang"] if u and u["lang"] in ("ru", "kz") else "ru"


def main_reply_kb(lang: str, paid: bool) -> ReplyKeyboardMarkup:
    if paid:
        rows = [
            [KeyboardButton(text=t(lang, "btn_book")), KeyboardButton(text=t(lang, "btn_audio"))],
            [KeyboardButton(text=t(lang, "btn_ai")), KeyboardButton(text=t(lang, "btn_support"))],
            [KeyboardButton(text=t(lang, "btn_my_code")), KeyboardButton(text=t(lang, "btn_lang"))],
        ]
    else:
        rows = [
            [KeyboardButton(text=t(lang, "btn_buy"))],
            [KeyboardButton(text=t(lang, "btn_demo")), KeyboardButton(text=t(lang, "btn_ai"))],
            [KeyboardButton(text=t(lang, "btn_restore")), KeyboardButton(text=t(lang, "btn_lang"))],
        ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def back_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t(lang, "btn_back"))]], resize_keyboard=True)


def admin_order_kb(order_id: int, status: str) -> InlineKeyboardMarkup:
    if status == "pending":
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Одобрить доступ", callback_data=f"ord:approve:{order_id}"),
                    InlineKeyboardButton(text="❌ Отклонить", callback_data=f"ord:reject:{order_id}"),
                ]
            ]
        )
    if status == "approved":
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔄 Отозвать доступ (Отменить)", callback_data=f"ord:revoke:{order_id}")]
            ]
        )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Пересмотреть → Одобрить доступ", callback_data=f"ord:approve:{order_id}")]
        ]
    )


def admin_ticket_kb(ticket_id: int, ticket_type: str, revealed: bool, status: str) -> InlineKeyboardMarkup:
    rows = []
    if status == "open":
        rows.append([InlineKeyboardButton(text=f"💬 Ответить анонимно (#{ticket_id})", callback_data=f"tkt:reply:{ticket_id}")])
        if not revealed:
            rows.append([InlineKeyboardButton(text="👁 Показать имя клиента", callback_data=f"tkt:reveal:{ticket_id}")])
        if ticket_type == "refund":
            rows.append(
                [
                    InlineKeyboardButton(text="💸 Возврат выполнен (отозвать доступ)", callback_data=f"tkt:refund_ok:{ticket_id}"),
                    InlineKeyboardButton(text="❌ Отклонить возврат", callback_data=f"tkt:refund_no:{ticket_id}"),
                ]
            )
        else:
            rows.append([InlineKeyboardButton(text="✅ Закрыть тикет", callback_data=f"tkt:close:{ticket_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_backup_to_admins(bot: Bot, reason: str = "Автобэкап") -> None:
    if not settings.admin_ids:
        return
    raw = db.export_backup_json().encode("utf-8")
    doc = BufferedInputFile(raw, filename="nutrilife_backup.json")
    for aid in settings.admin_ids:
        try:
            await bot.send_document(
                aid,
                document=doc,
                caption=f"💾 <b>{escape_html(reason)}</b>\nСохраните этот файл. Для восстановления на новом сервере просто ответьте на него командой /restore.",
            )
        except Exception as e:
            logger.warning("Backup send failed for admin %s: %s", aid, e)


async def send_audio_track(bot: Bot, chat_id: int, track: dict, lang: str) -> None:
    loc = track.get(lang, track["ru"])
    caption = f"🎧 <b>{escape_html(loc['title'])}</b>\n<i>{escape_html(loc['effect'])}</i>\n\n🌿 {escape_html(loc['best_for'])}"
    cached_id = db.get_audio_file_id(track["id"])
    if cached_id:
        await bot.send_audio(
            chat_id,
            audio=cached_id,
            caption=caption,
            title=loc["title"],
            performer=loc["performer"],
            duration=track.get("duration_sec", 0),
        )
        return

    file_path = settings.media_dir / "audio" / track["file"]
    if not file_path.exists():
        await bot.send_message(chat_id, f"⚠️ Аудиофайл {track['id']} временно недоступен.")
        return

    msg = await bot.send_audio(
        chat_id,
        audio=FSInputFile(file_path, filename=f"{track['id']}.mp3"),
        caption=caption,
        title=loc["title"],
        performer=loc["performer"],
        duration=track.get("duration_sec", 0),
    )
    if msg.audio:
        db.set_audio_file_id(track["id"], msg.audio.file_id)


async def send_welcome(message: Message, lang: str, paid: bool) -> None:
    caption = t(lang, "welcome_paid_caption" if paid else "welcome_caption")
    kb = main_reply_kb(lang, paid)
    poster_path = settings.media_dir / "poster_nutrilife.png"
    if poster_path.exists():
        await message.answer_photo(photo=FSInputFile(poster_path), caption=caption, reply_markup=kb)
    else:
        await message.answer(caption, reply_markup=kb)


# ============================================================
# START & NAVIGATION
# ============================================================
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.clear()
    payload = (message.text or "").split(maxsplit=1)
    start_arg = payload[1].strip() if len(payload) > 1 else ""
    init_lang = "kz" if start_arg.endswith("_kz") else None
    u = db.upsert_user(
        message.from_user.id,
        username=message.from_user.username or "",
        full_name=message.from_user.full_name or "",
        lang=init_lang,
    )

    # Support 1-click Admin activation link: https://t.me/<bot>?start=activate_NL-XXXX-XXXX
    if start_arg.startswith("activate_"):
        raw_code = start_arg[len("activate_"):]
        norm = normalize_recovery_code(raw_code)
        if norm:
            ok, personal_code, note = db.redeem_gift_code(
                norm,
                message.from_user.id,
                message.from_user.username or "",
                message.from_user.full_name or "",
            )
            if ok:
                lang = u["lang"]
                await message.answer(
                    t(lang, "order_approved").format(code=personal_code),
                    reply_markup=main_reply_kb(lang, True),
                )
                uname = f"@{escape_html(message.from_user.username)}" if message.from_user.username else "без username"
                note_txt = f" ({escape_html(note)})" if note else ""
                for aid in settings.admin_ids:
                    try:
                        await bot.send_message(
                            aid,
                            f"🎉 <b>Выданный доступ активирован{note_txt}!</b>\n"
                            f"👤 Клиент: {escape_html(message.from_user.full_name)} ({uname})\n"
                            f"🆔 ID: <code>{message.from_user.id}</code>",
                        )
                    except Exception:
                        pass
                await send_backup_to_admins(bot, f"Автобэкап после активации доступа{note_txt}")
                return

    await send_welcome(message, u["lang"], bool(u["has_access"]))


@router.message(F.text.in_({TEXTS["ru"]["btn_back"], TEXTS["kz"]["btn_back"]}))
async def handle_back(message: Message, state: FSMContext) -> None:
    await state.clear()
    lang = user_lang(message.from_user.id)
    paid = db.has_access(message.from_user.id)
    await message.answer("🌿 Главное меню:" if lang == "ru" else "🌿 Басты мәзір:", reply_markup=main_reply_kb(lang, paid))


@router.message(F.text.in_({TEXTS["ru"]["btn_lang"], TEXTS["kz"]["btn_lang"]}))
async def toggle_language(message: Message, state: FSMContext) -> None:
    await state.clear()
    cur = user_lang(message.from_user.id)
    nxt = "kz" if cur == "ru" else "ru"
    db.set_lang(message.from_user.id, nxt)
    paid = db.has_access(message.from_user.id)
    await message.answer(
        "✅ Тіл қазақшаға ауыстырылды!" if nxt == "kz" else "✅ Язык переключён на русский!",
        reply_markup=main_reply_kb(nxt, paid),
    )


# ============================================================
# FREE DEMO
# ============================================================
@router.message(F.text.in_({TEXTS["ru"]["btn_demo"], TEXTS["kz"]["btn_demo"]}))
async def handle_demo(message: Message, bot: Bot) -> None:
    lang = user_lang(message.from_user.id)
    await message.answer(t(lang, "demo_text"))
    demo_track = ai.kb["audio"]["tracks"][0]  # aud1 (Утренний ручей)
    await send_audio_track(bot, message.chat.id, demo_track, lang)


# ============================================================
# PAYMENT & RECEIPT -> ADMIN APPROVAL
# ============================================================
@router.message(F.text.in_({TEXTS["ru"]["btn_buy"], TEXTS["kz"]["btn_buy"]}))
async def handle_buy(message: Message, state: FSMContext) -> None:
    lang = user_lang(message.from_user.id)
    if db.has_access(message.from_user.id):
        await message.answer("✨ У вас уже есть полный доступ!" if lang == "ru" else "✨ Сізде толық доступ бар!", reply_markup=main_reply_kb(lang, True))
        return

    await state.set_state(UserStates.waiting_receipt)
    text = t(lang, "pay_instructions").format(
        price=f"{settings.price_kzt:,}".replace(",", " "),
        phone=escape_html(settings.kaspi_phone),
        recipient=escape_html(settings.kaspi_recipient),
    )
    # Optional Kaspi QR if client placed one in bot/media/kaspi_qr.(png|jpg|jpeg)
    qr_file = None
    for ext in ("png", "jpg", "jpeg"):
        cand = settings.media_dir / f"kaspi_qr.{ext}"
        if cand.exists():
            qr_file = cand
            break
    if qr_file:
        await message.answer_photo(photo=FSInputFile(qr_file), caption=text, reply_markup=back_kb(lang))
    else:
        await message.answer(text, reply_markup=back_kb(lang))


@router.message(UserStates.waiting_receipt, F.photo | F.document)
async def handle_receipt_upload(message: Message, state: FSMContext, bot: Bot) -> None:
    lang = user_lang(message.from_user.id)
    uid = message.from_user.id
    db.upsert_user(uid, message.from_user.username or "", message.from_user.full_name or "")

    receipt_type = "photo"
    mime_type = "image/jpeg"
    if message.photo:
        file_id = message.photo[-1].file_id
    elif message.document:
        receipt_type = "document"
        mime_type = message.document.mime_type or "application/pdf"
        if message.document.file_size and message.document.file_size > 12 * 1024 * 1024:
            await message.answer("⚠️ Файл слишком большой (максимум 12 МБ). Отправьте скриншот или PDF квитанции.")
            return
        file_id = message.document.file_id
    else:
        return

    # Download bytes for SHA-256 duplicate fingerprint & optional AI helper hint
    raw_bytes = b""
    try:
        buf = BytesIO()
        await bot.download(file_id, destination=buf)
        raw_bytes = buf.getvalue()
    except Exception as e:
        logger.warning("Receipt download failed: %s", e)

    r_hash = sha256_bytes(raw_bytes) if raw_bytes else ""
    dup = db.is_duplicate_receipt(r_hash)
    ai_hint = ""
    if raw_bytes and mime_type.startswith("image/"):
        ai_hint = await ai.inspect_receipt_hint(raw_bytes, mime_type)

    order_id = db.create_order(uid, settings.price_kzt, file_id, receipt_type, r_hash, ai_hint)
    await state.clear()
    await message.answer(t(lang, "receipt_received").format(order_id=order_id), reply_markup=main_reply_kb(lang, False))

    # Notify Admin(s)
    dup_warn = f"\n🚨 <b>ВНИМАНИЕ: ЭТОТ ЖЕ ЧЕК УЖЕ БЫЛ ОДОБРЕН В ЗАЯВКЕ #{dup['id']}!</b>" if dup else ""
    ai_note = f"\n🤖 <i>Подсказка ИИ:</i> {escape_html(ai_hint)}" if ai_hint else ""
    uname = f"@{escape_html(message.from_user.username)}" if message.from_user.username else "без username"
    admin_caption = (
        f"🧾 <b>Новая заявка #{order_id} — {settings.price_kzt} ₸</b>\n"
        f"👤 Клиент: {escape_html(message.from_user.full_name)} ({uname})\n"
        f"🆔 ID: <code>{uid}</code>{dup_warn}{ai_note}\n\n"
        "Проверьте поступление на Kaspi и нажмите кнопку ниже 👇"
    )
    kb = admin_order_kb(order_id, "pending")
    for aid in settings.admin_ids:
        try:
            if receipt_type == "photo":
                await bot.send_photo(aid, photo=file_id, caption=admin_caption, reply_markup=kb)
            else:
                await bot.send_document(aid, document=file_id, caption=admin_caption, reply_markup=kb)
        except Exception as e:
            logger.error("Failed notifying admin %s: %s", aid, e)


@router.message(UserStates.waiting_receipt)
async def handle_receipt_wrong_type(message: Message) -> None:
    lang = user_lang(message.from_user.id)
    await message.answer(
        "📸 Пожалуйста, отправьте именно <b>скриншот (фото)</b> или <b>PDF-файл</b> квитанции из Kaspi."
        if lang == "ru"
        else "📸 Kaspi чегінің <b>скриншотын (фото)</b> немесе <b>PDF-файлын</b> жіберіңіз."
    )


# ============================================================
# ADMIN ORDER CALLBACKS (APPROVE / REJECT / UNDO-REVOKE)
# ============================================================
@router.callback_query(F.data.startswith("ord:"))
async def handle_admin_order_cb(cb: CallbackQuery, bot: Bot) -> None:
    if not is_admin(cb.from_user.id, settings.admin_ids):
        await cb.answer("⛔ Нет прав администратора.", show_alert=True)
        return

    parts = cb.data.split(":")
    if len(parts) != 3 or not parts[2].isdigit():
        await cb.answer("Некорректные данные.")
        return
    action, order_id = parts[1], int(parts[2])
    order = db.get_order(order_id)
    if not order:
        await cb.answer("Заявка не найдена.", show_alert=True)
        return

    buyer_id = int(order["user_id"])
    buyer_lang = user_lang(buyer_id)

    if action == "approve":
        db.set_order_status(order_id, "approved")
        code = db.grant_access(buyer_id)
        try:
            await cb.message.edit_reply_markup(reply_markup=admin_order_kb(order_id, "approved"))
        except Exception:
            pass
        await cb.answer("✅ Доступ одобрен! (Можно отменить кнопкой ниже)")
        try:
            await bot.send_message(
                buyer_id,
                t(buyer_lang, "order_approved").format(code=code),
                reply_markup=main_reply_kb(buyer_lang, True),
            )
        except Exception as e:
            logger.warning("Could not message buyer %s: %s", buyer_id, e)
        await send_backup_to_admins(bot, f"Автобэкап после одобрения заявки #{order_id}")

    elif action == "reject":
        db.set_order_status(order_id, "rejected")
        try:
            await cb.message.edit_reply_markup(reply_markup=admin_order_kb(order_id, "rejected"))
        except Exception:
            pass
        await cb.answer("❌ Заявка отклонена (можно пересмотреть кнопкой ниже)")
        try:
            await bot.send_message(buyer_id, t(buyer_lang, "order_rejected").format(order_id=order_id))
        except Exception:
            pass

    elif action == "revoke":
        db.set_order_status(order_id, "revoked")
        db.revoke_access(buyer_id)
        try:
            await cb.message.edit_reply_markup(reply_markup=admin_order_kb(order_id, "revoked"))
        except Exception:
            pass
        await cb.answer("🔄 Доступ отозван! Можно снова одобрить при необходимости.")
        try:
            await bot.send_message(
                buyer_id,
                t(buyer_lang, "access_revoked"),
                reply_markup=main_reply_kb(buyer_lang, False),
            )
        except Exception:
            pass


# ============================================================
# PAID CABINET: INTERACTIVE 3D BOOK + PDFS + DAY READER
# ============================================================
@router.message(F.text.in_({TEXTS["ru"]["btn_book"], TEXTS["kz"]["btn_book"]}))
async def handle_book_menu(message: Message) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    if not db.has_access(uid):
        await message.answer("🔒 Сначала активируйте доступ (4 990 ₸)." if lang == "ru" else "🔒 Алдымен доступты белсендіріңіз (4 990 ₸).")
        return

    buttons = []
    if settings.webapp_url and settings.book_token_secret and len(settings.book_token_secret) >= 16:
        token = sign_book_token(uid, settings.book_token_secret)
        app_url = f"{settings.webapp_url}/?mode=app&lang={lang}&token={token}"
        buttons.append(
            [
                InlineKeyboardButton(
                    text="📖 Открыть 3D-книгу «Нутри Рецепты»" if lang == "ru" else "📖 3D «Нутри Рецептілер» кітабын ашу",
                    web_app=WebAppInfo(url=app_url),
                )
            ]
        )

    buttons.append(
        [
            InlineKeyboardButton(text="📥 PDF (Русский)", callback_data="pdf:ru"),
            InlineKeyboardButton(text="📥 PDF (Қазақша)", callback_data="pdf:kz"),
        ]
    )
    buttons.append(
        [
            InlineKeyboardButton(text="📅 Дни 1–7", callback_data="days:1"),
            InlineKeyboardButton(text="📅 Дни 8–14", callback_data="days:8"),
            InlineKeyboardButton(text="📅 Дни 15–21", callback_data="days:15"),
        ]
    )
    buttons.append(
        [
            InlineKeyboardButton(
                text="✨ Золотые правила и ГИ-гид" if lang == "ru" else "✨ Алтын ережелер және ГИ-гид",
                callback_data="book:rules",
            )
        ]
    )

    await message.answer(t(lang, "book_menu"), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@router.callback_query(F.data.startswith("pdf:"))
async def handle_pdf_download(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not db.has_access(uid):
        await cb.answer("🔒 Доступ закрыт.", show_alert=True)
        return
    parts = cb.data.split(":")
    if len(parts) != 2 or parts[1] not in ("ru", "kz"):
        await cb.answer("Некорректный запрос.")
        return
    which = parts[1]
    fname = PDF_KZ if which == "kz" else PDF_RU
    fpath = settings.media_dir / "pdfs" / fname
    if not fpath.exists():
        await cb.answer("Файл PDF не найден на сервере.", show_alert=True)
        return
    await cb.answer("📥 Отправляю PDF...")
    await cb.message.answer_document(
        FSInputFile(fpath, filename=f"NutriLife_21_Days_{which.upper()}.pdf"),
        caption="📖 <b>NutriLife — 21-дневная книга рецептов</b>" if which == "ru" else "📖 <b>NutriLife — 21 күндік рецептілер кітабы</b>",
    )


@router.callback_query(F.data.startswith("days:"))
async def handle_days_week(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not db.has_access(uid):
        await cb.answer("🔒 Доступ закрыт.", show_alert=True)
        return
    parts = cb.data.split(":")
    if len(parts) != 2 or not parts[1].isdigit():
        await cb.answer()
        return
    lang = user_lang(uid)
    start_day = int(parts[1])
    if not (1 <= start_day <= 21):
        await cb.answer()
        return
    rows = []
    for d in range(start_day, min(start_day + 7, 22)):
        day_obj = ai.kb["days"][d - 1]
        loc = day_obj.get(lang, day_obj["ru"])
        rows.append([InlineKeyboardButton(text=f"День {d}: {loc['title'][:42]}", callback_data=f"day:{d}")])
    await cb.answer()
    await cb.message.answer(
        f"📅 <b>Выберите день ({start_day}–{min(start_day + 6, 21)}):</b>" if lang == "ru" else f"📅 <b>Күнді таңдаңыз ({start_day}–{min(start_day + 6, 21)}):</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


@router.callback_query(F.data.startswith("day:"))
async def handle_single_day(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not db.has_access(uid):
        await cb.answer("🔒 Доступ закрыт.", show_alert=True)
        return
    parts = cb.data.split(":")
    if len(parts) != 2 or not parts[1].isdigit():
        await cb.answer()
        return
    lang = user_lang(uid)
    day_num = int(parts[1])
    if not (1 <= day_num <= 21):
        await cb.answer()
        return
    d = ai.kb["days"][day_num - 1]
    loc = d.get(lang, d["ru"])
    text = (
        f"🥗 <b>{'День' if lang == 'ru' else 'Күн'} {day_num} — {escape_html(loc['title'])}</b>\n"
        f"<i>{escape_html(loc['tag'])} • {d['kcal']}</i>\n\n"
        f"✨ <b>{'Польза' if lang == 'ru' else 'Пайдасы'}:</b> {escape_html(loc['benefits'])}\n\n"
        f"{escape_html(loc['content'][:3200])}"
    )
    await cb.answer()
    await cb.message.answer(text)


@router.callback_query(F.data == "book:rules")
async def handle_book_rules(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not db.has_access(uid):
        await cb.answer("🔒 Доступ закрыт.", show_alert=True)
        return
    lang = user_lang(uid)
    rules_list = ai.kb["rules"].get(lang, ai.kb["rules"]["ru"])
    gi = ai.kb["insulin_guide"].get(lang, ai.kb["insulin_guide"]["ru"])
    q = ai.kb["closing_quote"].get(lang, ai.kb["closing_quote"]["ru"])
    msg = (
        f"✨ <b>{'Золотые правила NutriLife' if lang == 'ru' else 'NutriLife алтын ережелері'}:</b>\n"
        + "\n".join(f"{i+1}. {escape_html(r)}" for i, r in enumerate(rules_list))
        + f"\n\n✅ <b>{escape_html(gi['allowed_title'])}:</b>\n• "
        + "\n• ".join(escape_html(x) for x in gi["allowed"])
        + f"\n\n🚫 <b>{escape_html(gi['forbidden_title'])}:</b>\n• "
        + "\n• ".join(escape_html(x) for x in gi["forbidden"])
        + f"\n\n🌿 <i>{escape_html(q['quote'])}</i>\n<b>{escape_html(q['author'])}</b>"
    )
    await cb.answer()
    await cb.message.answer(msg[:4050])


# ============================================================
# PAID CABINET: CATEGORIZED BACKGROUND MEDITATIVE AUDIO
# ============================================================
@router.message(F.text.in_({TEXTS["ru"]["btn_audio"], TEXTS["kz"]["btn_audio"]}))
async def handle_audio_menu(message: Message) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    if not db.has_access(uid):
        await message.answer("🔒 Сначала активируйте доступ (4 990 ₸)." if lang == "ru" else "🔒 Алдымен доступты белсендіріңіз (4 990 ₸).")
        return

    rows = []
    for cat in ai.kb["audio"]["categories"]:
        loc = cat.get(lang, cat["ru"])
        cnt = sum(1 for tr in ai.kb["audio"]["tracks"] if tr["category"] == cat["id"])
        rows.append([InlineKeyboardButton(text=f"{cat['icon']} {loc['name']} ({cnt})", callback_data=f"acat:{cat['id']}")])
    await message.answer(t(lang, "audio_menu"), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))


@router.callback_query(F.data.startswith("acat:"))
async def handle_audio_category(cb: CallbackQuery) -> None:
    uid = cb.from_user.id
    if not db.has_access(uid):
        await cb.answer("🔒 Доступ закрыт.", show_alert=True)
        return
    lang = user_lang(uid)
    cat_id = cb.data.split(":")[1]
    cat = next((c for c in ai.kb["audio"]["categories"] if c["id"] == cat_id), None)
    if not cat:
        await cb.answer()
        return
    cat_loc = cat.get(lang, cat["ru"])
    tracks = [tr for tr in ai.kb["audio"]["tracks"] if tr["category"] == cat_id]

    rows = []
    for tr in tracks:
        tloc = tr.get(lang, tr["ru"])
        rows.append([InlineKeyboardButton(text=f"🎵 {tloc['title']} ({tr['duration']})", callback_data=f"atrk:{tr['id']}")])
    if len(tracks) > 1:
        rows.append(
            [
                InlineKeyboardButton(
                    text="▶️ Включить всю категорию (плейлист в фоне)" if lang == "ru" else "▶️ Барлық тректі қосу (фондық плейлист)",
                    callback_data=f"aall:{cat_id}",
                )
            ]
        )

    await cb.answer()
    await cb.message.answer(
        f"{cat['icon']} <b>{escape_html(cat_loc['name'])}</b>\n<i>{escape_html(cat_loc['desc'])}</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
    )


@router.callback_query(F.data.startswith("atrk:"))
async def handle_audio_track_send(cb: CallbackQuery, bot: Bot) -> None:
    uid = cb.from_user.id
    if not db.has_access(uid):
        await cb.answer("🔒 Доступ закрыт.", show_alert=True)
        return
    lang = user_lang(uid)
    tid = cb.data.split(":")[1]
    track = next((tr for tr in ai.kb["audio"]["tracks"] if tr["id"] == tid), None)
    if not track:
        await cb.answer()
        return
    await cb.answer("🎧 Загружаю аудио...")
    await send_audio_track(bot, cb.message.chat.id, track, lang)


@router.callback_query(F.data.startswith("aall:"))
async def handle_audio_category_all(cb: CallbackQuery, bot: Bot) -> None:
    uid = cb.from_user.id
    if not db.has_access(uid):
        await cb.answer("🔒 Доступ закрыт.", show_alert=True)
        return
    lang = user_lang(uid)
    cat_id = cb.data.split(":")[1]
    tracks = [tr for tr in ai.kb["audio"]["tracks"] if tr["category"] == cat_id]
    await cb.answer("▶️ Отправляю плейлист...")
    for tr in tracks:
        await send_audio_track(bot, cb.message.chat.id, tr, lang)


# ============================================================
# AI ASSISTANT IN TELEGRAM
# ============================================================
@router.message(F.text.in_({TEXTS["ru"]["btn_ai"], TEXTS["kz"]["btn_ai"]}))
async def handle_ai_enter(message: Message, state: FSMContext) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    paid = db.has_access(uid)
    limit = settings.ai_paid_daily_limit if paid else settings.ai_free_daily_limit
    await state.set_state(UserStates.ai_chat)
    await message.answer(t(lang, "ai_prompt").format(rem=limit), reply_markup=back_kb(lang))


@router.message(UserStates.ai_chat, F.text)
async def handle_ai_message(message: Message) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    paid = db.has_access(uid)
    limit = settings.ai_paid_daily_limit if paid else settings.ai_free_daily_limit

    allowed, rem = db.consume_ai_quota(uid, limit)
    if not allowed:
        extra = "" if paid else ("Откройте полный пакет за 4 990 ₸ для расширенного ИИ!" if lang == "ru" else "Кеңейтілген ИИ үшін 4 990 ₸ пакетін ашыңыз!")
        await message.answer(t(lang, "ai_limit_reached").format(extra=extra))
        return

    wait_msg = await message.answer("🌿 Думаю..." if lang == "ru" else "🌿 Ойланудамын...")
    reply = await ai.ask(message.text, lang, paid)
    await wait_msg.edit_text(f"{escape_html(reply)}\n\n<i>🤖 Осталось вопросов сегодня: {rem}</i>" if lang == "ru" else f"{escape_html(reply)}\n\n<i>🤖 Бүгін қалған сұрақтар: {rem}</i>")


# ============================================================
# RECOVERY CODE (RESTORE ACCESS ON NEW ACCOUNT)
# ============================================================
@router.message(F.text.in_({TEXTS["ru"]["btn_my_code"], TEXTS["kz"]["btn_my_code"]}))
async def handle_my_code(message: Message) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    u = db.get_user(uid)
    if not u or not u["has_access"]:
        await message.answer("🔒 У вас пока нет активного доступа.")
        return
    code = u["recovery_code"] or db.grant_access(uid)
    await message.answer(t(lang, "my_code_text").format(code=code))


@router.message(F.text.in_({TEXTS["ru"]["btn_restore"], TEXTS["kz"]["btn_restore"]}))
async def handle_restore_enter(message: Message, state: FSMContext) -> None:
    lang = user_lang(message.from_user.id)
    await state.set_state(UserStates.waiting_recovery_code)
    await message.answer(t(lang, "restore_prompt"), reply_markup=back_kb(lang))


@router.message(UserStates.waiting_recovery_code, F.text)
async def handle_restore_submit(message: Message, state: FSMContext, bot: Bot) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    norm = normalize_recovery_code(message.text)
    if not norm:
        await message.answer(t(lang, "restore_fail"))
        return

    # First check if it's a single-use Admin activation/gift code
    ok_gift, gift_personal_code, gift_note = db.redeem_gift_code(
        norm, uid, message.from_user.username or "", message.from_user.full_name or ""
    )
    if ok_gift:
        await state.clear()
        await message.answer(
            t(lang, "order_approved").format(code=gift_personal_code),
            reply_markup=main_reply_kb(lang, True),
        )
        note_txt = f" ({escape_html(gift_note)})" if gift_note else ""
        for aid in settings.admin_ids:
            try:
                await bot.send_message(
                    aid,
                    f"🎉 <b>Код доступа активирован{note_txt}!</b>\n"
                    f"👤 Клиент: {escape_html(message.from_user.full_name)} | ID: <code>{uid}</code>",
                )
            except Exception:
                pass
        await send_backup_to_admins(bot, f"Автобэкап после активации кода{note_txt}")
        return

    ok, old_uid, new_code = db.transfer_access_by_code(
        norm, uid, message.from_user.username or "", message.from_user.full_name or ""
    )
    if not ok:
        await message.answer(t(lang, "restore_fail"))
        return

    await state.clear()
    await message.answer(t(lang, "restore_ok").format(code=new_code), reply_markup=main_reply_kb(lang, True))
    for aid in settings.admin_ids:
        try:
            await bot.send_message(
                aid,
                f"🔄 <b>Восстановление доступа по коду</b>\nСтарый ID: <code>{old_uid}</code> → Новый ID: <code>{uid}</code>",
            )
        except Exception:
            pass


# ============================================================
# ANONYMOUS 2-WAY SUPPORT & REFUND (24H)
# ============================================================
@router.message(F.text.in_({TEXTS["ru"]["btn_support"], TEXTS["kz"]["btn_support"]}))
async def handle_support_menu(message: Message) -> None:
    lang = user_lang(message.from_user.id)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✉️ Написать в поддержку (анонимно)" if lang == "ru" else "✉️ Қолдауға жазу (анонимді)",
                    callback_data="sup:write",
                )
            ],
            [
                InlineKeyboardButton(
                    text="💸 Запросить возврат (гарантия 24ч)" if lang == "ru" else "💸 Қаражатты қайтару (24 сағ)",
                    callback_data="sup:refund",
                )
            ],
        ]
    )
    await message.answer(t(lang, "support_menu"), reply_markup=kb)


@router.callback_query(F.data == "sup:write")
async def cb_support_write(cb: CallbackQuery, state: FSMContext) -> None:
    lang = user_lang(cb.from_user.id)
    await state.set_state(UserStates.support_chat)
    await cb.answer()
    await cb.message.answer(t(lang, "support_write_prompt"), reply_markup=back_kb(lang))


@router.message(UserStates.support_chat, F.text)
async def handle_support_message(message: Message, bot: Bot) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    body = sanitize_user_text(message.text, 1200)
    ticket = db.get_or_create_open_ticket(uid, "support")
    db.add_ticket_message(ticket["id"], "client", body)

    await message.answer(t(lang, "support_sent").format(ticket_id=ticket["id"]))

    # STRICT ANONYMITY: Admin does NOT see client name/username unless revealed!
    if ticket["identity_revealed"]:
        u = db.get_user(uid)
        who = f"{escape_html(u['full_name'])} (@{escape_html(u['username'])})" if u else f"Аноним #{ticket['id']}"
    else:
        who = f"Анонимный клиент (Тикет #{ticket['id']})"

    admin_text = f"💬 <b>Сообщение в поддержку • Тикет #{ticket['id']}</b>\n👤 От: <b>{who}</b>\n\n{escape_html(body)}"
    kb = admin_ticket_kb(ticket["id"], "support", bool(ticket["identity_revealed"]), "open")
    for aid in settings.admin_ids:
        try:
            await bot.send_message(aid, admin_text, reply_markup=kb)
        except Exception:
            pass


@router.callback_query(F.data == "sup:refund")
async def cb_refund_start(cb: CallbackQuery, state: FSMContext) -> None:
    lang = user_lang(cb.from_user.id)
    await state.set_state(UserStates.refund_reason)
    await cb.answer()
    await cb.message.answer(t(lang, "refund_step1"), reply_markup=back_kb(lang))


@router.message(UserStates.refund_reason, F.text)
async def handle_refund_reason(message: Message, state: FSMContext) -> None:
    lang = user_lang(message.from_user.id)
    await state.update_data(refund_reason=sanitize_user_text(message.text, 500))
    await state.set_state(UserStates.refund_phone)
    await message.answer(t(lang, "refund_step2"), reply_markup=back_kb(lang))


@router.message(UserStates.refund_phone, F.text)
async def handle_refund_phone(message: Message, state: FSMContext, bot: Bot) -> None:
    uid = message.from_user.id
    lang = user_lang(uid)
    data = await state.get_data()
    reason = data.get("refund_reason", "")
    phone = sanitize_user_text(message.text, 60)
    await state.clear()

    ticket = db.create_refund_ticket(uid, reason, phone)
    db.add_ticket_message(ticket["id"], "client", f"Запрос возврата: {reason} | Kaspi: {phone}")

    await message.answer(t(lang, "refund_sent").format(ticket_id=ticket["id"]), reply_markup=main_reply_kb(lang, db.has_access(uid)))

    admin_text = (
        f"💸 <b>ЗАПРОС НА ВОЗВРАТ • Тикет #{ticket['id']}</b>\n"
        f"👤 От: <b>Анонимный клиент #{ticket['id']}</b> <i>(имя скрыто)</i>\n"
        f"📝 Причина: {escape_html(reason)}\n"
        f"📱 Kaspi для возврата: <code>{escape_html(phone)}</code>\n\n"
        "После перевода 4 990 ₸ нажмите «💸 Возврат выполнен», чтобы автоматически закрыть доступ и уведомить клиента."
    )
    kb = admin_ticket_kb(ticket["id"], "refund", False, "open")
    for aid in settings.admin_ids:
        try:
            await bot.send_message(aid, admin_text, reply_markup=kb)
        except Exception:
            pass


# ============================================================
# ADMIN ANONYMOUS TICKET ACTIONS & DASHBOARD
# ============================================================
@router.callback_query(F.data.startswith("tkt:"))
async def handle_admin_ticket_cb(cb: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    if not is_admin(cb.from_user.id, settings.admin_ids):
        await cb.answer("⛔ Нет прав администратора.", show_alert=True)
        return

    parts = cb.data.split(":")
    if len(parts) != 3 or not parts[2].isdigit():
        await cb.answer()
        return
    action, ticket_id = parts[1], int(parts[2])
    ticket = db.get_ticket(ticket_id)
    if not ticket:
        await cb.answer("Тикет не найден.", show_alert=True)
        return

    client_id = int(ticket["user_id"])
    client_lang = user_lang(client_id)

    if action == "reply":
        await state.set_state(AdminStates.replying_ticket)
        await state.update_data(reply_ticket_id=ticket_id)
        await cb.answer()
        await cb.message.answer(
            f"✍️ Напишите ответ для <b>Анонимного тикета #{ticket_id}</b>.\n"
            "Клиент увидит его как «💬 Поддержка NutriLife» (ваше имя полностью скрыто).\n"
            "Для отмены отправьте /cancel."
        )

    elif action == "reveal":
        info = db.reveal_ticket_identity(ticket_id)
        if info:
            uname = f"@{escape_html(info['username'])}" if info.get("username") else "без username"
            await cb.answer("Профиль раскрыт")
            await cb.message.answer(
                f"👁 <b>Профиль по тикету #{ticket_id}:</b>\n"
                f"Имя: {escape_html(info.get('full_name', ''))}\n"
                f"Username: {uname}\n"
                f"ID: <code>{client_id}</code>"
            )
            try:
                await cb.message.edit_reply_markup(
                    reply_markup=admin_ticket_kb(ticket_id, ticket["ticket_type"], True, ticket["status"])
                )
            except Exception:
                pass

    elif action == "close":
        db.set_ticket_status(ticket_id, "closed")
        await cb.answer("✅ Тикет закрыт")
        try:
            await cb.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        try:
            await bot.send_message(
                client_id,
                f"✅ Обращение #{ticket_id} закрыто поддержкой NutriLife. Если возникнут вопросы — пишите снова!"
                if client_lang == "ru"
                else f"✅ #{ticket_id} өтінімі жабылды. Сұрақ туындаса қайта жаза аласыз!",
            )
        except Exception:
            pass

    elif action == "refund_ok":
        db.set_ticket_status(ticket_id, "refunded")
        db.revoke_access(client_id)
        await cb.answer("💸 Возврат зафиксирован, доступ клиента отозван.")
        try:
            await cb.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        try:
            await bot.send_message(
                client_id,
                "💸 <b>Возврат средств выполнен!</b>\nДоступ к материалам NutriLife закрыт. Спасибо, что попробовали наш проект 🌿"
                if client_lang == "ru"
                else "💸 <b>Қаражат қайтарылды!</b>\nNutriLife доступы жабылды. Рахмет 🌿",
                reply_markup=main_reply_kb(client_lang, False),
            )
        except Exception:
            pass

    elif action == "refund_no":
        db.set_ticket_status(ticket_id, "closed")
        await cb.answer("Заявка на возврат отклонена.")
        try:
            await cb.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        try:
            await bot.send_message(
                client_id,
                "ℹ️ По заявке на возврат получен отказ. Если нужно обсудить детали — напишите в анонимную поддержку."
                if client_lang == "ru"
                else "ℹ️ Қайтару өтінімі қабылданбады. Сұрақ болса анонимді қолдауға жазыңыз.",
            )
        except Exception:
            pass


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Отменено.")


@router.message(AdminStates.replying_ticket, F.text)
async def handle_admin_ticket_reply(message: Message, state: FSMContext, bot: Bot) -> None:
    if not is_admin(message.from_user.id, settings.admin_ids):
        await state.clear()
        return
    data = await state.get_data()
    ticket_id = int(data.get("reply_ticket_id", 0))
    ticket = db.get_ticket(ticket_id)
    await state.clear()
    if not ticket:
        await message.answer("Тикет не найден.")
        return

    reply_text = sanitize_user_text(message.text, 1500)
    db.add_ticket_message(ticket_id, "admin", reply_text)
    client_id = int(ticket["user_id"])
    client_lang = user_lang(client_id)

    try:
        await bot.send_message(
            client_id,
            f"💬 <b>Поддержка NutriLife (Тикет #{ticket_id}):</b>\n\n{escape_html(reply_text)}\n\n"
            + ("<i>Чтобы ответить, нажмите «💬 Поддержка / Возврат» → «✉️ Написать в поддержку».</i>"
               if client_lang == "ru"
               else "<i>Жауап беру үшін «💬 Қолдау / Қайтару» → «✉️ Қолдауға жазу» басыңыз.</i>"),
        )
        await message.answer(f"✅ Анонимный ответ отправлен клиенту по тикету #{ticket_id}!")
    except Exception as e:
        await message.answer(f"⚠️ Не удалось доставить сообщение клиенту: {escape_html(str(e))}")


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not is_admin(message.from_user.id, settings.admin_ids):
        return
    st = db.get_stats()
    orders = db.list_recent_orders(8)
    tickets = db.list_open_tickets(6)

    lines = [
        "🛠 <b>Панель управления NutriLife</b>",
        f"👥 Всего пользователей: <b>{st['total_users']}</b>",
        f"💎 С полным доступом: <b>{st['paid_users']}</b>",
        f"⏳ Ожидают проверки чека: <b>{st['pending_orders']}</b>",
        f"💬 Открытых тикетов: <b>{st['open_tickets']}</b>",
        "",
        "<b>Последние заявки:</b>",
    ]
    rows = []
    for o in orders:
        icon = {"approved": "✅", "rejected": "❌", "revoked": "🔄"}.get(o["status"], "⏳")
        lines.append(f"{icon} Заявка #{o['id']} | ID <code>{o['user_id']}</code> | {o['status']}")
        act = "revoke" if o["status"] == "approved" else "approve"
        lbl = f"🔄 Отозвать #{o['id']}" if act == "revoke" else f"✅ Одобрить #{o['id']}"
        rows.append([InlineKeyboardButton(text=lbl, callback_data=f"ord:{act}:{o['id']}")])

    if tickets:
        lines.append("\n<b>Открытые анонимные тикеты:</b>")
        for tk in tickets:
            kind = "💸 Возврат" if tk["ticket_type"] == "refund" else "💬 Вопрос"
            lines.append(f"• {kind} #{tk['id']}")
            rows.append([InlineKeyboardButton(text=f"💬 Ответить #{tk['id']}", callback_data=f"tkt:reply:{tk['id']}")])

    rows.append([InlineKeyboardButton(text="🎟 Выдать 1-клик ссылку доступа клиенту", callback_data="adm:grant")])
    lines.append("\nКоманды: /grant Имя (1-клик ссылка доступа) • /backup • /restore")
    await message.answer("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows) if rows else None)


async def _issue_grant_link(bot: Bot, admin_id: int, note: str = "") -> str:
    code = db.create_gift_code(admin_id, note=note)
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=activate_{code}"
    label = f" для <b>{escape_html(note)}</b>" if note else ""
    return (
        f"🎟 <b>Одноразовая ссылка доступа{label} создана!</b>\n\n"
        f"Просто перешлите эту ссылку клиенту (в WhatsApp / Instagram / Telegram):\n"
        f"{link}\n\n"
        f"Или код для кнопки «🔄 Восстановить доступ»: <code>{code}</code>\n"
        f"<i>Как только клиент нажмёт «Start», доступ откроется мгновенно (код одноразовый — повторно его никто не использует).</i>"
    )


@router.message(Command("grant"))
async def cmd_grant(message: Message, bot: Bot) -> None:
    if not is_admin(message.from_user.id, settings.admin_ids):
        return
    parts = (message.text or "").split(maxsplit=1)
    note = sanitize_user_text(parts[1], 80) if len(parts) > 1 else ""
    txt = await _issue_grant_link(bot, message.from_user.id, note)
    await message.answer(txt)


@router.callback_query(F.data == "adm:grant")
async def cb_admin_grant(cb: CallbackQuery, bot: Bot) -> None:
    if not is_admin(cb.from_user.id, settings.admin_ids):
        await cb.answer("⛔ Нет прав администратора.", show_alert=True)
        return
    await cb.answer("🎟 Ссылка создана!")
    txt = await _issue_grant_link(bot, cb.from_user.id)
    await cb.message.answer(txt)


@router.message(Command("backup"))
async def cmd_backup(message: Message, bot: Bot) -> None:
    if not is_admin(message.from_user.id, settings.admin_ids):
        return
    await send_backup_to_admins(bot, "Ручной бэкап базы NutriLife")


@router.message(Command("restore"))
async def cmd_restore(message: Message, bot: Bot) -> None:
    if not is_admin(message.from_user.id, settings.admin_ids):
        return
    reply = message.reply_to_message
    if not reply or not reply.document:
        await message.answer("Ответьте командой /restore на ранее сохранённый файл `nutrilife_backup.json`.")
        return
    if reply.document.file_size and reply.document.file_size > 5 * 1024 * 1024:
        await message.answer("❌ Файл бэкапа слишком большой (лимит 5 МБ).")
        return
    buf = BytesIO()
    await bot.download(reply.document.file_id, destination=buf)
    try:
        res = db.import_backup_json(buf.getvalue().decode("utf-8"))
        await message.answer(
            f"✅ <b>База успешно восстановлена!</b>\nПользователей: {res['users']} • Заявок: {res['orders']}"
        )
    except Exception as e:
        await message.answer(f"❌ Ошибка восстановления: {escape_html(str(e))}")


# ============================================================
# LIGHTWEIGHT HEALTH & WEBHOOK SERVER (ZERO-SLEEP ON RENDER!)
# ============================================================
async def start_health_server(port: int) -> web.AppRunner:
    app = web.Application()

    async def health(_request: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "service": "NutriLife Bot", "mode": "polling"})

    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("Health server listening on 0.0.0.0:%s", port)
    return runner


async def run_webhook_server(bot: Bot, dp: Dispatcher, base_url: str, port: int) -> None:
    webhook_base = base_url.rstrip("/")
    webhook_path = "/webhook"
    webhook_url = f"{webhook_base}{webhook_path}"
    secret_token = derive_webhook_secret(settings.bot_token, settings.book_token_secret)

    app = web.Application()

    async def health(_request: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "service": "NutriLife Bot", "mode": "webhook"})

    app.router.add_get("/", health)
    app.router.add_get("/health", health)

    async def on_startup(_app: web.Application) -> None:
        await bot.set_webhook(
            url=webhook_url,
            secret_token=secret_token,
            drop_pending_updates=False,
            allowed_updates=["message", "callback_query"],
        )
        logger.info("Telegram Webhook registered: %s", webhook_url)

    app.on_startup.append(on_startup)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=secret_token).register(app, path=webhook_path)
    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("NutriLife Webhook server listening on 0.0.0.0:%s", port)
    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()


async def main() -> None:
    if not settings.bot_token or "REPLACE_WITH" in settings.bot_token:
        raise RuntimeError("Укажите настоящий BOT_TOKEN в файле bot/.env!")

    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    logger.info("NutriLife Bot starting! Admins: %s", settings.admin_ids)

    # On Render (auto-injects RENDER_EXTERNAL_URL) or when WEBHOOK_URL is set, use Webhook mode
    # so Telegram wakes Render automatically on every message and never misses a client!
    webhook_base = (os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").strip()
    if webhook_base.startswith("https://"):
        await run_webhook_server(bot, dp, webhook_base, settings.port)
    else:
        runner = await start_health_server(settings.port)
        try:
            await bot.delete_webhook(drop_pending_updates=False)
            await dp.start_polling(bot)
        finally:
            await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
