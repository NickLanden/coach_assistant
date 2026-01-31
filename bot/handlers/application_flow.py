"""Conversation flow for creating participation applications."""

import asyncio
import json
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

from bot.config import REGULATIONS_DIR
from bot.messages import (
    APP_ASK_ATHLETE_FULL_NAME,
    APP_ASK_COACH,
    APP_ASK_ORG,
    APP_ASK_ORG_USE_PREV,
    APP_ASK_RANK,
    APP_ASK_WEIGHT,
    APP_ASK_YEAR_BIRTH,
    APP_ATHLETE_ADDED,
    APP_BTN_ADD,
    APP_BTN_BACK,
    APP_BTN_CONFIRM,
    APP_BTN_EDIT_ATHLETE,
    APP_BTN_EDIT_MENU,
    APP_BTN_EDIT_COACH,
    APP_BTN_EDIT_DATES,
    APP_BTN_EDIT_EVENT,
    APP_BTN_EDIT_EVENT_NAME,
    APP_BTN_EDIT_FIO,
    APP_BTN_EDIT_ORG,
    APP_BTN_EDIT_PLACE,
    APP_BTN_EDIT_RANK,
    APP_BTN_EDIT_WEIGHT,
    APP_BTN_EDIT_YEAR,
    APP_BTN_FINISH,
    APP_CONFIRM_ATHLETE_LINE,
    APP_CONFIRM_HEADER,
    APP_CONFIRM_SUMMARY,
    APP_CANCELLED,
    APP_DOC_CAPTION,
    APP_DOC_ERROR,
    APP_DONE,
    APP_EDIT_ATHLETE_WHAT,
    APP_EDIT_DATES_ASK,
    APP_EDIT_EVENT_NAME_ASK,
    APP_EDIT_EVENT_WHAT,
    APP_EDIT_FIELD_NAMES,
    APP_EDIT_FIELD_PROMPT,
    APP_EDIT_ORG_ASK,
    APP_EDIT_PLACE_ASK,
    APP_HINT_ATHLETE_FULL_NAME,
    APP_HINT_COACH,
    APP_HINT_ORG,
    APP_HINT_RANK,
    APP_HINT_WEIGHT,
    APP_HINT_WEIGHT_INVALID,
    APP_HINT_YEAR_BIRTH,
    APP_HINT_YEAR_INVALID,
    APP_ORG_ANSWER_YES_NO,
    APP_START,
    APP_START_EVENT_INFO,
    APP_START_HINT,
    APP_START_NO_REGULATION,
    APP_USE_BUTTONS,
    APP_WEIGHT_INVALID,
    APP_YEAR_INVALID,
)
from bot.services.word_generator import build_application_doc

logger = logging.getLogger(__name__)

# States
ORG_CONFIRM, ORG_NAME, FULL_NAME, YEAR_BIRTH, WEIGHT_CATEGORY, RANK, COACH, ADD_ANOTHER, CONFIRM_EDIT, EDIT_ORG, EDIT_EVENT_FIELD, EDIT_ATHLETE_FIELD = range(12)


async def start_application(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Entry: /create_application."""
    user_id = update.effective_user.id if update.effective_user else None
    logger.info("User %s started application flow", user_id)
    context.user_data.clear()
    context.user_data["athletes"] = []
    last_org_name = ""
    if user_id is not None:
        reg_path = REGULATIONS_DIR / f"user_{user_id}.json"
        if reg_path.exists():
            try:
                data = json.loads(reg_path.read_text(encoding="utf-8"))
                context.user_data["event_name"] = data.get("event_name") or ""
                context.user_data["event_name_v"] = data.get("event_name_v") or ""
                context.user_data["place"] = data.get("place") or ""
                context.user_data["dates"] = data.get("dates") or ""
                last_org_name = (data.get("last_org_name") or "").strip()
            except (json.JSONDecodeError, OSError) as e:
                logger.warning("User %s: failed to load regulations from %s: %s", user_id, reg_path.name, e)
    await update.message.reply_text(APP_START)
    event_name = context.user_data.get("event_name", "")
    if event_name:
        await update.message.reply_text(
            APP_START_EVENT_INFO.format(
                event_name=event_name,
                place=context.user_data.get("place", ""),
                dates=context.user_data.get("dates", ""),
            )
        )
    else:
        await update.message.reply_text(APP_START_NO_REGULATION)
    await update.message.reply_text(APP_START_HINT)
    if last_org_name:
        context.user_data["last_org_name"] = last_org_name
        await update.message.reply_text(APP_ASK_ORG_USE_PREV.format(org_name=last_org_name))
        return ORG_CONFIRM
    await update.message.reply_text(APP_ASK_ORG)
    await update.message.reply_text(APP_HINT_ORG)
    return ORG_NAME


async def receive_org_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle Да/Нет: use saved org name or ask for new one."""
    text = (update.message.text or "").strip().lower()
    yes_values = ("да", "д", "yes", "y")
    no_values = ("нет", "н", "no", "n")
    if text in yes_values:
        context.user_data["org_name"] = context.user_data.get("last_org_name", "")
        await update.message.reply_text(APP_ASK_ATHLETE_FULL_NAME)
        await update.message.reply_text(APP_HINT_ATHLETE_FULL_NAME)
        return FULL_NAME
    if text in no_values:
        await update.message.reply_text(APP_ASK_ORG)
        await update.message.reply_text(APP_HINT_ORG)
        return ORG_NAME
    await update.message.reply_text(APP_ORG_ANSWER_YES_NO)
    return ORG_CONFIRM


async def receive_org_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Save organization name, persist for next time, ask athlete full name."""
    org_name = (update.message.text or "").strip()
    context.user_data["org_name"] = org_name

    user_id = update.effective_user.id if update.effective_user else None
    if user_id is not None and org_name:
        reg_path = REGULATIONS_DIR / f"user_{user_id}.json"
        try:
            data = {}
            if reg_path.exists():
                data = json.loads(reg_path.read_text(encoding="utf-8"))
            data["last_org_name"] = org_name
            reg_path.parent.mkdir(parents=True, exist_ok=True)
            reg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("User %s: failed to save last_org_name to %s: %s", user_id, reg_path.name, e)

    await update.message.reply_text(APP_ASK_ATHLETE_FULL_NAME)
    await update.message.reply_text(APP_HINT_ATHLETE_FULL_NAME)
    return FULL_NAME


async def receive_full_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Save current athlete full name, ask year of birth."""
    if "current_athlete" not in context.user_data:
        context.user_data["current_athlete"] = {}
    context.user_data["current_athlete"]["full_name"] = (update.message.text or "").strip()
    await update.message.reply_text(APP_ASK_YEAR_BIRTH)
    await update.message.reply_text(APP_HINT_YEAR_BIRTH)
    return YEAR_BIRTH


async def receive_year_birth(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Save year (with validation), ask weight category."""
    raw = (update.message.text or "").strip()
    if not raw.isdigit() or len(raw) != 4:
        await update.message.reply_text(APP_YEAR_INVALID)
        await update.message.reply_text(APP_HINT_YEAR_INVALID)
        return YEAR_BIRTH
    year = int(raw)
    if year < 1980 or year > 2015:
        await update.message.reply_text(APP_YEAR_INVALID)
        await update.message.reply_text(APP_HINT_YEAR_INVALID)
        return YEAR_BIRTH
    context.user_data["current_athlete"]["year_birth"] = raw
    await update.message.reply_text(APP_ASK_WEIGHT)
    await update.message.reply_text(APP_HINT_WEIGHT)
    return WEIGHT_CATEGORY


async def receive_weight_category(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Save weight as number + « кг», ask rank."""
    raw = (update.message.text or "").strip().replace(",", ".")
    try:
        value = float(raw)
    except ValueError:
        await update.message.reply_text(APP_WEIGHT_INVALID)
        await update.message.reply_text(APP_HINT_WEIGHT_INVALID)
        return WEIGHT_CATEGORY
    if value <= 0 or value > 200:
        await update.message.reply_text(APP_WEIGHT_INVALID)
        await update.message.reply_text(APP_HINT_WEIGHT_INVALID)
        return WEIGHT_CATEGORY
    context.user_data["current_athlete"]["weight_category"] = f"{value:.1f}".rstrip("0").rstrip(".") + " кг"
    await update.message.reply_text(APP_ASK_RANK)
    await update.message.reply_text(APP_HINT_RANK)
    return RANK


async def receive_rank(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Save rank, ask coach."""
    context.user_data["current_athlete"]["rank"] = (update.message.text or "").strip()
    await update.message.reply_text(APP_ASK_COACH)
    await update.message.reply_text(APP_HINT_COACH)
    return COACH


async def receive_coach(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Save coach, append athlete, show add/finish buttons."""
    context.user_data["current_athlete"]["coach"] = (update.message.text or "").strip()
    context.user_data["athletes"].append(dict(context.user_data["current_athlete"]))
    context.user_data["current_athlete"] = {}

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(APP_BTN_ADD, callback_data="add"),
            InlineKeyboardButton(APP_BTN_FINISH, callback_data="finish"),
        ],
    ])
    await update.message.reply_text(APP_ATHLETE_ADDED, reply_markup=keyboard)
    return ADD_ANOTHER


def _build_confirm_summary(context: ContextTypes.DEFAULT_TYPE) -> str:
    """Собрать текст сводки заявки для шага подтверждения."""
    ud = context.user_data
    event_name = ud.get("event_name") or "—"
    place = ud.get("place") or "—"
    dates = ud.get("dates") or "—"
    org_name = ud.get("org_name") or "—"
    athletes = ud.get("athletes") or []
    lines = []
    for i, a in enumerate(athletes, 1):
        lines.append(
            APP_CONFIRM_ATHLETE_LINE.format(
                i=i,
                full_name=a.get("full_name", "—"),
                year_birth=a.get("year_birth", "—"),
                weight_category=a.get("weight_category", "—"),
                rank=a.get("rank", "—"),
                coach=a.get("coach", "—"),
            )
        )
    athletes_block = "\n".join(lines) if lines else "Спортсменов нет"
    return APP_CONFIRM_SUMMARY.format(
        event_name=event_name,
        place=place,
        dates=dates,
        org_name=org_name,
        athletes_block=athletes_block,
    )


def _build_confirm_keyboard(context: ContextTypes.DEFAULT_TYPE) -> InlineKeyboardMarkup:
    """Клавиатура: Всё верно, Изменить данные (подменю редактирования)."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(APP_BTN_CONFIRM, callback_data="confirm")],
        [InlineKeyboardButton(APP_BTN_EDIT_MENU, callback_data="edit_menu")],
    ])


def _build_edit_menu_keyboard(context: ContextTypes.DEFAULT_TYPE) -> InlineKeyboardMarkup:
    """Подменю редактирования: организация, данные соревнования, спортсмены, Назад."""
    buttons = [
        [InlineKeyboardButton(APP_BTN_EDIT_ORG, callback_data="edit_org")],
        [InlineKeyboardButton(APP_BTN_EDIT_EVENT, callback_data="edit_event")],
    ]
    athletes = context.user_data.get("athletes") or []
    for i in range(len(athletes)):
        buttons.append([InlineKeyboardButton(APP_BTN_EDIT_ATHLETE.format(i=i + 1), callback_data=f"edit_athlete_{i}")])
    buttons.append([InlineKeyboardButton(APP_BTN_BACK, callback_data="back")])
    return InlineKeyboardMarkup(buttons)


def _build_edit_event_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора поля соревнования: название, место, даты, Назад."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(APP_BTN_EDIT_EVENT_NAME, callback_data="edit_event_event_name")],
        [InlineKeyboardButton(APP_BTN_EDIT_PLACE, callback_data="edit_event_place")],
        [InlineKeyboardButton(APP_BTN_EDIT_DATES, callback_data="edit_event_dates")],
        [InlineKeyboardButton(APP_BTN_BACK, callback_data="back")],
    ])


def _build_edit_athlete_field_keyboard(athlete_index: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора поля спортсмена для редактирования + Назад."""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(APP_BTN_EDIT_FIO, callback_data=f"edit_athlete_{athlete_index}_full_name"),
            InlineKeyboardButton(APP_BTN_EDIT_YEAR, callback_data=f"edit_athlete_{athlete_index}_year_birth"),
        ],
        [
            InlineKeyboardButton(APP_BTN_EDIT_WEIGHT, callback_data=f"edit_athlete_{athlete_index}_weight_category"),
            InlineKeyboardButton(APP_BTN_EDIT_RANK, callback_data=f"edit_athlete_{athlete_index}_rank"),
        ],
        [InlineKeyboardButton(APP_BTN_EDIT_COACH, callback_data=f"edit_athlete_{athlete_index}_coach")],
        [InlineKeyboardButton(APP_BTN_BACK, callback_data="back")],
    ])


async def add_another_or_finish(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handle InlineKeyboard: add -> ask full name again; finish -> show confirm/edit step."""
    query = update.callback_query
    await query.answer()

    if query.data == "add":
        await query.edit_message_text(text=APP_ASK_ATHLETE_FULL_NAME)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=APP_HINT_ATHLETE_FULL_NAME)
        return FULL_NAME

    if query.data != "finish":
        return ADD_ANOTHER

    # Finish: show summary and confirm/edit buttons
    summary = _build_confirm_summary(context)
    keyboard = _build_confirm_keyboard(context)
    await query.edit_message_text(text=APP_CONFIRM_HEADER)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=summary, reply_markup=keyboard)
    return CONFIRM_EDIT


async def confirm_edit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """CONFIRM_EDIT: confirm -> build doc; edit_org -> EDIT_ORG; edit_athlete_N -> submenu; edit_athlete_N_field -> EDIT_ATHLETE_FIELD."""
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "confirm":
        try:
            path = await asyncio.to_thread(build_application_doc, context.user_data)
        except Exception as e:
            logger.exception("Failed to build application doc for user %s", update.effective_user.id if update.effective_user else None)
            await query.edit_message_text(text=APP_DOC_ERROR.format(error=e))
            context.user_data.clear()
            return ConversationHandler.END
        logger.info("Application doc created: %s, sending to user %s", path.name, update.effective_user.id if update.effective_user else None)
        with open(path, "rb") as f:
            await context.bot.send_document(
                chat_id=update.effective_chat.id,
                document=f,
                filename=path.name,
                caption=APP_DOC_CAPTION,
            )
        await query.edit_message_text(text=APP_DONE)
        context.user_data.clear()
        return ConversationHandler.END

    if data == "edit_menu":
        keyboard = _build_edit_menu_keyboard(context)
        await query.edit_message_text(text=APP_EDIT_EVENT_WHAT, reply_markup=keyboard)
        return CONFIRM_EDIT

    if data == "edit_org":
        back_kb = InlineKeyboardMarkup([[InlineKeyboardButton(APP_BTN_BACK, callback_data="back")]])
        await query.edit_message_text(text=APP_EDIT_ORG_ASK, reply_markup=back_kb)
        return EDIT_ORG

    if data == "edit_event":
        keyboard = _build_edit_event_keyboard()
        await query.edit_message_text(text=APP_EDIT_EVENT_WHAT, reply_markup=keyboard)
        return CONFIRM_EDIT

    if data.startswith("edit_event_"):
        # edit_event_event_name, edit_event_place, edit_event_dates
        field = data[len("edit_event_"):]
        if field in ("event_name", "place", "dates"):
            context.user_data["edit_event_field"] = field
            prompts = {"event_name": APP_EDIT_EVENT_NAME_ASK, "place": APP_EDIT_PLACE_ASK, "dates": APP_EDIT_DATES_ASK}
            back_kb = InlineKeyboardMarkup([[InlineKeyboardButton(APP_BTN_BACK, callback_data="back")]])
            await query.edit_message_text(text=prompts[field], reply_markup=back_kb)
            return EDIT_EVENT_FIELD

    if data == "back":
        summary = _build_confirm_summary(context)
        keyboard = _build_confirm_keyboard(context)
        await query.edit_message_text(text=APP_CONFIRM_HEADER + "\n\n" + summary, reply_markup=keyboard)
        return CONFIRM_EDIT

    if data.startswith("edit_athlete_"):
        # edit_athlete_0 or edit_athlete_0_full_name (field may contain _)
        rest = data[len("edit_athlete_"):]
        parts = rest.split("_", 1)  # ["0", "full_name"] or ["0"]
        athlete_index = int(parts[0])
        if len(parts) == 1:
            # edit_athlete_0 -> show which field to edit
            keyboard = _build_edit_athlete_field_keyboard(athlete_index)
            await query.edit_message_text(
                text=APP_EDIT_ATHLETE_WHAT.format(i=athlete_index + 1),
                reply_markup=keyboard,
            )
            return CONFIRM_EDIT
        # edit_athlete_0_full_name -> go to EDIT_ATHLETE_FIELD
        field_name = parts[1]  # full_name, year_birth, weight_category, rank, coach
        context.user_data["edit_athlete_index"] = athlete_index
        context.user_data["edit_athlete_field"] = field_name
        field_label = APP_EDIT_FIELD_NAMES.get(field_name, field_name)
        back_kb = InlineKeyboardMarkup([[InlineKeyboardButton(APP_BTN_BACK, callback_data="back")]])
        await query.edit_message_text(
            text=APP_EDIT_FIELD_PROMPT.format(field_name=field_label),
            reply_markup=back_kb,
        )
        return EDIT_ATHLETE_FIELD

    return CONFIRM_EDIT


async def back_to_confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обработка кнопки «Назад»: вернуться к экрану проверки заявки (из EDIT_ORG / EDIT_EVENT_FIELD / EDIT_ATHLETE_FIELD)."""
    query = update.callback_query
    await query.answer()
    if query.data != "back":
        return CONFIRM_EDIT
    summary = _build_confirm_summary(context)
    keyboard = _build_confirm_keyboard(context)
    await query.edit_message_text(text=APP_CONFIRM_HEADER + "\n\n" + summary, reply_markup=keyboard)
    return CONFIRM_EDIT


async def receive_edit_org(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """EDIT_ORG: save new org name, re-show summary and keyboard."""
    org_name = (update.message.text or "").strip()
    context.user_data["org_name"] = org_name

    user_id = update.effective_user.id if update.effective_user else None
    if user_id is not None and org_name:
        reg_path = REGULATIONS_DIR / f"user_{user_id}.json"
        try:
            data = {}
            if reg_path.exists():
                data = json.loads(reg_path.read_text(encoding="utf-8"))
            data["last_org_name"] = org_name
            reg_path.parent.mkdir(parents=True, exist_ok=True)
            reg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("User %s: failed to save org_name to %s: %s", user_id, reg_path.name, e)

    summary = _build_confirm_summary(context)
    keyboard = _build_confirm_keyboard(context)
    await update.message.reply_text(APP_CONFIRM_HEADER)
    await update.message.reply_text(summary, reply_markup=keyboard)
    return CONFIRM_EDIT


def _persist_regulation_fields(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> None:
    """Записать event_name, place, dates в data/regulations/user_{id}.json."""
    reg_path = REGULATIONS_DIR / f"user_{user_id}.json"
    try:
        data = {}
        if reg_path.exists():
            data = json.loads(reg_path.read_text(encoding="utf-8"))
        for key in ("event_name", "event_name_v", "place", "dates"):
            if key in context.user_data:
                data[key] = context.user_data[key]
        reg_path.parent.mkdir(parents=True, exist_ok=True)
        reg_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except (json.JSONDecodeError, OSError) as e:
        logger.warning("User %s: failed to persist regulations to %s: %s", user_id, reg_path.name, e)


async def receive_edit_event_field(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """EDIT_EVENT_FIELD: save event_name/place/dates, persist to regulations JSON, re-show summary."""
    field = context.user_data.get("edit_event_field", "event_name")
    value = (update.message.text or "").strip()
    context.user_data[field] = value
    if field == "event_name":
        context.user_data["event_name_v"] = value

    user_id = update.effective_user.id if update.effective_user else None
    if user_id is not None:
        _persist_regulation_fields(context, user_id)

    summary = _build_confirm_summary(context)
    keyboard = _build_confirm_keyboard(context)
    await update.message.reply_text("Изменено. Проверьте данные:")
    await update.message.reply_text(summary, reply_markup=keyboard)
    return CONFIRM_EDIT


async def receive_edit_athlete_field(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """EDIT_ATHLETE_FIELD: validate, update athlete field, re-show summary."""
    idx = context.user_data.get("edit_athlete_index", 0)
    field = context.user_data.get("edit_athlete_field", "")
    athletes = context.user_data.get("athletes") or []
    if idx < 0 or idx >= len(athletes):
        logger.warning("User %s: edit athlete index out of range (idx=%s, len=%s)", update.effective_user.id if update.effective_user else None, idx, len(athletes))
        await update.message.reply_text("Ошибка: спортсмен не найден. Проверьте данные заявки.")
        summary = _build_confirm_summary(context)
        keyboard = _build_confirm_keyboard(context)
        await update.message.reply_text(summary, reply_markup=keyboard)
        return CONFIRM_EDIT

    raw = (update.message.text or "").strip()
    if field == "year_birth":
        if not raw.isdigit() or len(raw) != 4:
            await update.message.reply_text(APP_YEAR_INVALID)
            return EDIT_ATHLETE_FIELD
        year = int(raw)
        if year < 1980 or year > 2015:
            await update.message.reply_text(APP_YEAR_INVALID)
            return EDIT_ATHLETE_FIELD
        athletes[idx][field] = raw
    elif field == "weight_category":
        raw_clean = raw.replace(",", ".")
        try:
            value = float(raw_clean)
        except ValueError:
            await update.message.reply_text(APP_WEIGHT_INVALID)
            return EDIT_ATHLETE_FIELD
        if value <= 0 or value > 200:
            await update.message.reply_text(APP_WEIGHT_INVALID)
            return EDIT_ATHLETE_FIELD
        athletes[idx][field] = f"{value:.1f}".rstrip("0").rstrip(".") + " кг"
    else:
        athletes[idx][field] = raw

    summary = _build_confirm_summary(context)
    keyboard = _build_confirm_keyboard(context)
    await update.message.reply_text("Изменено. Проверьте данные:")
    await update.message.reply_text(summary, reply_markup=keyboard)
    return CONFIRM_EDIT


async def _add_another_remind(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Remind user to use buttons or /cancel when in ADD_ANOTHER."""
    await update.message.reply_text(APP_USE_BUTTONS)
    return ADD_ANOTHER


async def _confirm_edit_remind(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Remind to use buttons when in CONFIRM_EDIT."""
    summary = _build_confirm_summary(context)
    keyboard = _build_confirm_keyboard(context)
    await update.message.reply_text("Используйте кнопки ниже для подтверждения или изменения данных:")
    await update.message.reply_text(summary, reply_markup=keyboard)
    return CONFIRM_EDIT


async def cancel_application(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel: /cancel."""
    logger.info("User %s cancelled application", update.effective_user.id if update.effective_user else None)
    context.user_data.clear()
    await update.message.reply_text(APP_CANCELLED)
    return ConversationHandler.END


def build_application_conversation_handler() -> ConversationHandler:
    """Build ConversationHandler for application flow."""
    return ConversationHandler(
        entry_points=[
            CommandHandler("create_application", start_application),
        ],
        states={
            ORG_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_org_confirm)],
            ORG_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_org_name)],
            FULL_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_full_name)],
            YEAR_BIRTH: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_year_birth)],
            WEIGHT_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_weight_category)],
            RANK: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_rank)],
            COACH: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_coach)],
            ADD_ANOTHER: [
                CallbackQueryHandler(add_another_or_finish),
                MessageHandler(filters.TEXT & ~filters.COMMAND, _add_another_remind),
            ],
            CONFIRM_EDIT: [
                CallbackQueryHandler(confirm_edit_callback),
                MessageHandler(filters.TEXT & ~filters.COMMAND, _confirm_edit_remind),
            ],
            EDIT_ORG: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_edit_org),
                CallbackQueryHandler(back_to_confirm_callback),
            ],
            EDIT_EVENT_FIELD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_edit_event_field),
                CallbackQueryHandler(back_to_confirm_callback),
            ],
            EDIT_ATHLETE_FIELD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_edit_athlete_field),
                CallbackQueryHandler(back_to_confirm_callback),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_application)],
    )
