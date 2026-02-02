# Установка бота на сервер с нуля

Пошаговая настройка «Заявка в ринг» на чистом Ubuntu (или другом Linux) сервере.

## 0. Безопасность сервера (рекомендуется выполнить первым)

После первого входа по SSH выполните на сервере скрипт настройки безопасности (UFW, fail2ban, ужесточение SSH, пользователь для бота). **Убедитесь, что вход по SSH-ключу уже работает** (в `/root/.ssh/authorized_keys` есть ваш публичный ключ), иначе после отключения паролей вы потеряете доступ.

Скопируйте скрипт на сервер и запустите от root:

```bash
# На вашем Mac — скопировать скрипт на сервер
scp telegram_boxing_bot/docs/server_security_setup.sh root@IP_СЕРВЕРА:/root/

# На сервере
bash /root/server_security_setup.sh
```

Скрипт делает: устанавливает и включает UFW (разрешает порт 22), устанавливает и настраивает fail2ban для SSH, отключает вход по паролю и разрешает root только по ключу, создаёт пользователя `bot` (опционально). Подробности — в комментариях внутри [docs/server_security_setup.sh](server_security_setup.sh).

---

## 1. Доставить код на сервер

Для варианта А нужен git; если его нет, сначала выполните шаг 2 или установите только git: `sudo apt update && sudo apt install -y git`.

**Вариант А: репозиторий на GitHub/GitLab**

На сервере:

```bash
# Если ставите от root в /opt
sudo git clone https://github.com/ВАШ_ЛОГИН/telegram_boxing_bot.git /opt/telegram_boxing_bot
cd /opt/telegram_boxing_bot
```

**Вариант Б: копирование с вашего компьютера**

На **вашем компьютере** (из каталога, где лежит проект):

```bash
rsync -avz --exclude 'venv' --exclude '__pycache__' --exclude '.env' \
  telegram_boxing_bot/ user@IP_СЕРВЕРА:/opt/telegram_boxing_bot/
```

Замените `user` и `IP_СЕРВЕРА` на пользователя и IP вашего сервера. На сервере каталог `/opt/telegram_boxing_bot` должен существовать (создайте его при необходимости: `mkdir -p /opt/telegram_boxing_bot`).

---

## 2. Установить системные пакеты (на сервере)

```bash
sudo apt update
sudo apt install -y git python3-venv python3-pip
```

Git нужен для клонирования репозитория (вариант А) и для обновлений (`git pull`). Если код доставляете через rsync (вариант Б), git можно не ставить.

Опционально, для распознавания текста в отсканированных PDF:

```bash
sudo apt install -y tesseract-ocr tesseract-ocr-rus
```

---

## 3. Виртуальное окружение и зависимости

На сервере, в каталоге бота:

```bash
cd /opt/telegram_boxing_bot   # или ваш путь
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
deactivate
```

---

## 4. Настроить переменные окружения

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

Заполните минимум:

- **TELEGRAM_BOT_TOKEN** — токен от [@BotFather](https://t.me/BotFather).

При необходимости добавьте `OPENAI_API_KEY` и `OPENAI_MODEL` для суммаризации положений. Сохраните и закройте редактор.

---

## 5. Шаблон заявки

Положите файл шаблона заявки в каталог бота:

```bash
# Если копируете с локальной машины:
# scp /путь/к/zayavka_template.docx user@IP_СЕРВЕРА:/opt/telegram_boxing_bot/data/templates/
```

На сервере проверьте:

```bash
ls -la /opt/telegram_boxing_bot/data/templates/zayavka_template.docx
```

Если файла нет, команда `/create_application` будет выдавать ошибку «Шаблон заявки не найден». Формат шаблона описан в `data/templates/README.md`.

---

## 6. Запуск от отдельного пользователя (рекомендуется)

Если вы выполнили скрипт безопасности (шаг 0), пользователь `bot` уже создан — остаётся выдать ему права на каталог бота. Иначе создайте пользователя и настройте ключи (см. [server_security_setup.sh](server_security_setup.sh)).

```bash
sudo chown -R bot:bot /opt/telegram_boxing_bot
```

Если хотите запускать бота от root, в юните укажите `User=root` (или удалите строку `User=bot`) и владельца каталога не меняйте.

---

## 7. Сервис systemd

Создайте файл сервиса:

```bash
sudo nano /etc/systemd/system/zayavka-v-ring.service
```

Вставьте (путь и пользователь — под себя):

```ini
[Unit]
Description=Telegram bot «Заявка в ринг»
After=network.target

[Service]
Type=simple
User=bot
WorkingDirectory=/opt/telegram_boxing_bot
EnvironmentFile=/opt/telegram_boxing_bot/.env
ExecStart=/opt/telegram_boxing_bot/venv/bin/python -m bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Если бот установлен не в `/opt/telegram_boxing_bot`, замените пути. Если запускаете от root, укажите `User=root` или удалите строку `User=bot`.

Включите и запустите сервис:

```bash
sudo systemctl daemon-reload
sudo systemctl enable zayavka-v-ring
sudo systemctl start zayavka-v-ring
sudo systemctl status zayavka-v-ring
```

Просмотр логов в реальном времени:

```bash
journalctl -u zayavka-v-ring -f
```

---

## 8. Проверка

В Telegram найдите бота по имени и отправьте `/start`. Бот должен ответить приветствием.

---

## Краткий чеклист

- [ ] Код на сервере (`/opt/telegram_boxing_bot` или свой путь)
- [ ] Установлены `git` (для варианта А), `python3-venv`, `python3-pip`, при необходимости `tesseract-ocr`, `tesseract-ocr-rus`
- [ ] Создано venv и установлены зависимости (`pip install -r requirements.txt`)
- [ ] Файл `.env` с `TELEGRAM_BOT_TOKEN` (и при необходимости OpenAI)
- [ ] Шаблон `data/templates/zayavka_template.docx` на месте
- [ ] При необходимости создан пользователь `bot` и права на каталог
- [ ] Сервис systemd создан, включён и запущен
- [ ] В Telegram команда `/start` отвечает

Дальнейшие детали по деплою и обновлению: [DEPLOYMENT.md](DEPLOYMENT.md).
