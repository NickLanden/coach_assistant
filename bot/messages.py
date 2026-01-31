"""Все пользовательские сообщения бота в одном модуле."""

# Название бота (отображается в приветствии и справке)
BOT_NAME = "Заявка в ринг"

# --- Команды /start и /help ---
START_GREETING = (
    "Привет! Я бот «Заявка в ринг» — помогаю с положениями о соревнованиях по боксу и заявками на участие.\n\n"
    "Что я умею:\n"
    "• Отправь мне PDF или Word (.docx) с положением о соревновании — я сделаю краткую выжимку.\n"
    "• /create_application — создание заявки: ввод данных по спортсменам.\n\n"
    "Справка: /help"
)

HELP_FULL = (
    "Команды:\n"
    "/start — приветствие и инструкции\n"
    "/create_application — создание заявки: ввод данных по спортсменам\n"
    "/help — эта справка\n\n"
    "Можно отправить PDF или Word (.docx) с положением о соревновании — я сделаю выжимку; название, место и сроки подставятся в заявку."
)

COMMANDS_QUICK_HELP = (
    "Дальше можно:\n"
    "• /create_application — создать заявку на соревнование\n"
    "• /help — все команды и подсказки"
)

# --- Документы (PDF/Word) ---
DOC_ONLY_PDF_DOCX = "Поддерживаются только PDF и Word (.docx)."
DOC_FILE_TOO_LARGE = "Файл слишком большой. Максимум — {max_mb:.0f} МБ."
DOC_PROCESSING = "Обрабатываю документ..."
DOC_DOWNLOAD_FAILED = "Не удалось скачать файл: {error}"
DOC_PARSE_ERROR = "Ошибка при разборе документа: {error}"
DOC_PROCESS_ERROR = "Ошибка при обработке файла."
DOC_PDF_NO_TEXT = (
    "Не удалось извлечь текст из PDF (возможно, это скан). "
    "Для распознавания сканов установите Tesseract — см. RUN_BOT.md."
)
DOC_NO_TEXT = "Не удалось извлечь текст из документа."
SUMMARY_HEADER = "Выжимка положения:\n\n{summary}"
DOC_SUMMARY_ERROR = "Ошибка суммаризации: {error}"
DOC_OPENAI_KEY_INVALID = (
    "Неверный OPENAI_API_KEY. Укажите настоящий ключ в .env — "
    "получить: https://platform.openai.com/account/api-keys"
)
DOC_OPENAI_ERROR = "Ошибка при обращении к OpenAI: {error}"

# --- Заявка (application flow) ---
APP_START = (
    "Создание заявки на участие. Нужно ввести данные по спортсменам. "
    "В любой момент можно отменить: /cancel"
)
APP_START_HINT = (
    "Понадобится: название организации (клуба); по каждому спортсмену — ФИО, год рождения, вес, разряд, тренеры. "
    "Можно добавить нескольких спортсменов."
)
APP_START_EVENT_INFO = "Соревнование: {event_name}\nМесто: {place}\nДаты: {dates}"
APP_START_NO_REGULATION = (
    "Подсказка: если сначала отправите положение о соревновании (PDF или Word), "
    "в заявку подставятся название, место и даты."
)
APP_ASK_ORG = "Введите название организации или клуба:"
APP_ASK_ORG_USE_PREV = "Использовать название «{org_name}»? Ответьте Да или Нет."
APP_ORG_ANSWER_YES_NO = "Ответьте «Да» или «Нет»."
APP_HINT_ORG = "Например: СШ «Олимпия», БК «Ринг»"
APP_ASK_ATHLETE_FULL_NAME = "Введите ФИО спортсмена:"
APP_HINT_ATHLETE_FULL_NAME = "Например: Иванов Иван Иванович"
APP_ASK_YEAR_BIRTH = "Год рождения спортсмена:"
APP_HINT_YEAR_BIRTH = "Например: 2010"
APP_ASK_WEIGHT = "Вес (число):"
APP_HINT_WEIGHT = "Например: 67"
APP_YEAR_INVALID = "Введите год рождения четырьмя цифрами. Допустимый диапазон: 1980–2015."
APP_HINT_YEAR_INVALID = "Например: 2010"
APP_WEIGHT_INVALID = "Введите число — вес в килограммах."
APP_HINT_WEIGHT_INVALID = "Например: 67"
APP_ASK_RANK = "Разряд / звание:"
APP_HINT_RANK = "Например: 1 юн. разряд, КМС, без разряда"
APP_ASK_COACH = "ФИО тренеров:"
APP_HINT_COACH = "Например: Петров П.П., Сидорова А.А."
APP_ATHLETE_ADDED = "Спортсмен добавлен. Добавить ещё или завершить заявку?"
APP_BTN_ADD = "Добавить спортсмена"
APP_BTN_FINISH = "Завершить заявку"
APP_CONFIRM_HEADER = "Проверьте данные заявки. Что-то изменить?"
APP_CONFIRM_SUMMARY = (
    "Соревнование: {event_name}\nМесто: {place}\nДаты: {dates}\nОрганизация: {org_name}\n\n{athletes_block}"
)
APP_CONFIRM_ATHLETE_LINE = "{i}. {full_name}, {year_birth}, {weight_category}, {rank}, тренеры: {coach}"
APP_BTN_BACK = "Назад"
APP_BTN_CONFIRM = "Всё верно — сформировать заявку"
APP_BTN_EDIT_MENU = "Изменить данные"
APP_BTN_EDIT_ORG = "Изменить организацию"
APP_BTN_EDIT_EVENT = "Изменить данные соревнования"
APP_BTN_EDIT_EVENT_NAME = "Название соревнования"
APP_BTN_EDIT_PLACE = "Место"
APP_BTN_EDIT_DATES = "Сроки проведения"
APP_BTN_EDIT_ATHLETE = "Изменить спортсмена {i}"
APP_EDIT_ORG_ASK = "Введите новое название организации или клуба:"
APP_EDIT_EVENT_NAME_ASK = "Введите новое название соревнования:"
APP_EDIT_PLACE_ASK = "Введите новое место проведения:"
APP_EDIT_DATES_ASK = "Введите новые сроки проведения:"
APP_EDIT_EVENT_WHAT = "Что изменить?"
APP_EDIT_ATHLETE_WHAT = "Что изменить у спортсмена {i}?"
APP_BTN_EDIT_FIO = "ФИО"
APP_BTN_EDIT_YEAR = "Год рождения"
APP_BTN_EDIT_WEIGHT = "Вес"
APP_BTN_EDIT_RANK = "Разряд"
APP_BTN_EDIT_COACH = "Тренеры"
APP_EDIT_FIELD_PROMPT = "Введите новое значение для {field_name}:"
APP_EDIT_FIELD_NAMES = {"full_name": "ФИО", "year_birth": "год рождения", "weight_category": "вес", "rank": "разряд", "coach": "тренеров"}
APP_DOC_ERROR = "Ошибка при создании документа: {error}"
APP_DOC_CAPTION = "Заявка сформирована."
APP_DONE = "Заявка создана и отправлена выше."
APP_USE_BUTTONS = "Используйте кнопки выше («Добавить спортсмена» или «Завершить заявку») или /cancel."
APP_CANCELLED = "Создание заявки отменено."
