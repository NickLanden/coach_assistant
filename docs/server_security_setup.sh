#!/bin/bash
# Настройка безопасности сервера Ubuntu для бота «Заявка в ринг»:
# UFW (порт 22), fail2ban для SSH, ужесточение SSH (ключи, без пароля).
# Запускать на сервере от root: bash server_security_setup.sh

set -e

if [[ $EUID -ne 0 ]]; then
  echo "Запустите скрипт от root: sudo bash server_security_setup.sh"
  exit 1
fi

echo "=== 1. Обновление пакетов ==="
apt update -qq

echo "=== 2. UFW: установка и настройка ==="
apt install -y ufw
ufw allow 22/tcp
ufw --force enable
ufw status

echo "=== 3. fail2ban для SSH ==="
apt install -y fail2ban
systemctl enable fail2ban
systemctl start fail2ban
# Локальная настройка jail для sshd (если ещё нет)
if ! grep -q '^\[sshd\]' /etc/fail2ban/jail.local 2>/dev/null; then
  cat >> /etc/fail2ban/jail.local << 'EOF'

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 3600
EOF
  systemctl restart fail2ban
fi
echo "fail2ban: $(systemctl is-active fail2ban)"

echo "=== 4. Ужесточение SSH (только ключи, без пароля) ==="
AUTH_KEYS="/root/.ssh/authorized_keys"
if [[ ! -s "$AUTH_KEYS" ]]; then
  echo "ВНИМАНИЕ: $AUTH_KEYS пуст или отсутствует."
  echo "Сначала добавьте ваш публичный ключ в $AUTH_KEYS, иначе после отключения паролей вы потеряете доступ."
  echo "Пропуск изменения SSH (PasswordAuthentication остаётся включённым)."
else
  cp -a /etc/ssh/sshd_config /etc/ssh/sshd_config.bak.$(date +%Y%m%d%H%M%S)
  sed -i -E 's/^#?PasswordAuthentication .*/PasswordAuthentication no/' /etc/ssh/sshd_config
  sed -i -E 's/^#?PermitRootLogin .*/PermitRootLogin prohibit-password/' /etc/ssh/sshd_config
  grep -q '^PasswordAuthentication' /etc/ssh/sshd_config || echo "PasswordAuthentication no" >> /etc/ssh/sshd_config
  grep -q '^PermitRootLogin' /etc/ssh/sshd_config || echo "PermitRootLogin prohibit-password" >> /etc/ssh/sshd_config
  systemctl restart ssh
  echo "SSH: вход по паролю отключён, root только по ключу."
fi

echo "=== 5. Пользователь для бота (опционально) ==="
if ! id -u bot &>/dev/null; then
  adduser --disabled-password --gecos "" bot
  if [[ -s /root/.ssh/authorized_keys ]]; then
    mkdir -p /home/bot/.ssh
    cp /root/.ssh/authorized_keys /home/bot/.ssh/
    chown -R bot:bot /home/bot/.ssh
    chmod 700 /home/bot/.ssh
    chmod 600 /home/bot/.ssh/authorized_keys
    echo "Пользователь 'bot' создан, ключи скопированы — вход по SSH: ssh bot@сервер"
  else
    echo "Пользователь 'bot' создан. Добавьте ключи в /home/bot/.ssh/authorized_keys для входа по SSH."
  fi
else
  echo "Пользователь 'bot' уже существует."
fi

echo ""
echo "=== Готово. Рекомендуется проверить вход по SSH в новом окне перед закрытием текущей сессии. ==="
