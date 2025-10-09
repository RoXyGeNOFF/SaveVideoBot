# 🚀 Установка CLI Launcher для SaveVideoBot

**Разработано [DenisNekrasov.dev](https://DenisNekrasov.dev)**

## 📋 Обзор

SaveVideoBot CLI Launcher - это мощный инструмент командной строки для управления всеми аспектами SaveVideoBot:

- ✅ **Упрощенное управление** - Один интерфейс для всех операций
- ✅ **Кроссплатформенность** - Работает на Linux, macOS, Windows
- ✅ **Автоматизация** - Скрипты для развертывания и обслуживания
- ✅ **Мониторинг** - Встроенные инструменты мониторинга
- ✅ **Конфигурация** - Централизованное управление настройками

## 🛠️ Установка

### 1. Автоматическая установка (рекомендуется)

```bash
# Клонировать репозиторий
git clone https://github.com/RoXyGeNOFF/SaveVideoBot.git
cd SaveVideoBot

# Установить CLI
make cli-install
```

### 2. Ручная установка

#### Linux/macOS:

```bash
# Установить зависимости
pip install -r requirements-cli.txt

# Сделать файлы исполняемыми
chmod +x savevideobot.py svb

# Проверить установку
./svb help
```

#### Windows:

```bash
# Установить зависимости
pip install -r requirements-cli.txt

# Проверить установку
svb.bat help
```

### 3. Установка зависимостей

```bash
# Основные зависимости
pip install -r requirements.txt

# CLI зависимости
pip install -r requirements-cli.txt

# Или все сразу
pip install -r requirements.txt -r requirements-cli.txt
```

## ⚙️ Настройка

### 1. Инициализация конфигурации

```bash
# Автоматическая инициализация
./svb config-init

# Или вручную
cp env.example .env
```

### 2. Редактирование конфигурации

Отредактируйте файл `.env`:

```env
# Telegram Bot Configuration
BOT_TOKEN=your_telegram_bot_token_here
ADMIN_ID=123456789,987654321

# Database Configuration
POSTGRES_URL=postgresql://user:password@localhost:5432/botdb

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# Bot Mode (webhook or polling)
BOT_MODE=polling
```

### 3. Валидация конфигурации

```bash
# Проверить конфигурацию
./svb config-validate

# Показать текущую конфигурацию
./svb config
```

## 🎯 Быстрый старт

### 1. Разработка

```bash
# Запуск dev окружения
./svb dev

# Проверка статуса
./svb status

# Просмотр логов
./svb logs app
```

### 2. Продакшен

```bash
# Сборка образов
./svb build

# Запуск продакшена
./svb prod

# Мониторинг
./svb logs-f app
```

### 3. Kubernetes

```bash
# Деплой в K8s
./svb k8s-deploy

# Проверка статуса
./svb k8s-status

# Просмотр логов
./svb k8s-logs
```

## 📚 Основные команды

### 🔧 Разработка

```bash
./svb dev                    # Запуск dev окружения
./svb test                   # Запуск тестов
./svb lint                   # Проверка кода
./svb migrate                # Миграции БД
```

### 🚀 Продакшен

```bash
./svb prod                   # Запуск продакшена
./svb build                  # Сборка образов
./svb stop                   # Остановка сервисов
./svb restart                # Перезапуск
```

### 🤖 Сервисы

```bash
./svb bot                    # Запуск бота
./svb api                    # Запуск API
./svb worker                 # Запуск Celery worker
./svb flower                 # Мониторинг
```

### 🐳 Docker

```bash
./svb build                  # Сборка образов
./svb logs                   # Просмотр логов
./svb clean                  # Очистка ресурсов
```

### ☸️ Kubernetes

```bash
./svb k8s-deploy             # Деплой в K8s
./svb k8s-status             # Статус K8s
./svb k8s-logs               # Логи K8s
```

## 🔧 Конфигурация

### Файл конфигурации CLI

Создайте файл `svb-config.yaml` для настройки CLI:

```yaml
# SaveVideoBot CLI Configuration
defaults:
  bot_mode: "polling"
  log_level: "INFO"
  concurrency: 4

docker:
  compose_files:
    dev: "docker-compose.dev.yml"
    prod: "docker-compose.yml"

kubernetes:
  namespace: "savevideobot"
  manifests_dir: "k8s"
```

### Переменные окружения

```bash
# Переопределение настроек
export SVB_BOT_MODE=webhook
export SVB_LOG_LEVEL=DEBUG
export SVB_CONCURRENCY=8

./svb dev
```

## 🎨 Алиасы

### Linux/macOS

Добавьте в `~/.bashrc` или `~/.zshrc`:

```bash
# SaveVideoBot aliases
alias svb='./svb'
alias svb-dev='./svb dev'
alias svb-prod='./svb prod'
alias svb-logs='./svb logs'
alias svb-status='./svb status'
alias svb-build='./svb build'
alias svb-test='./svb test'
alias svb-lint='./svb lint'
```

### Windows

Создайте файл `svb-aliases.bat`:

```batch
@echo off
REM SaveVideoBot aliases for Windows

set SVB_ROOT=%~dp0

doskey svb=%SVB_ROOT%svb.bat $*
doskey svb-dev=%SVB_ROOT%svb.bat dev
doskey svb-prod=%SVB_ROOT%svb.bat prod
doskey svb-logs=%SVB_ROOT%svb.bat logs
doskey svb-status=%SVB_ROOT%svb.bat status
doskey svb-build=%SVB_ROOT%svb.bat build
doskey svb-test=%SVB_ROOT%svb.bat test
doskey svb-lint=%SVB_ROOT%svb.bat lint
```

## 🚨 Устранение неполадок

### Частые проблемы

1. **"Permission denied" (Linux/macOS)**
   ```bash
   chmod +x savevideobot.py svb
   ```

2. **"Command not found"**
   ```bash
   # Проверить зависимости
   pip install -r requirements-cli.txt
   
   # Проверить Python
   python3 --version
   ```

3. **"Docker not running"**
   ```bash
   # Запустить Docker
   sudo systemctl start docker  # Linux
   # Или через Docker Desktop
   ```

4. **"Database connection failed"**
   ```bash
   # Проверить конфигурацию
   ./svb config-validate
   
   # Проверить подключение
   ./svb db-shell
   ```

### Отладка

```bash
# Включить debug режим
export SVB_DEBUG=true
./svb dev

# Подробные логи
./svb logs --tail 1000

# Проверка конфигурации
./svb config
```

## 📊 Мониторинг

### Статус системы

```bash
# Общий статус
./svb status

# Статус Docker
docker-compose ps

# Статус Kubernetes
./svb k8s-status
```

### Логи

```bash
# Логи всех сервисов
./svb logs

# Логи конкретного сервиса
./svb logs app
./svb logs worker

# Следование за логами
./svb logs-f app
```

## 🔄 Workflow примеры

### Разработка

```bash
# 1. Начало работы
./svb config-init
./svb config-validate

# 2. Запуск dev окружения
./svb dev

# 3. Проверка кода
./svb lint
./svb test

# 4. Создание миграции
./svb migrate-create

# 5. Применение миграций
./svb migrate
```

### Продакшен

```bash
# 1. Сборка образов
./svb build

# 2. Запуск продакшена
./svb prod

# 3. Проверка статуса
./svb status

# 4. Мониторинг
./svb logs-f app
```

### Деплой в Kubernetes

```bash
# 1. Подготовка
./svb config-validate
./svb build

# 2. Деплой
./svb k8s-deploy

# 3. Проверка
./svb k8s-status

# 4. Мониторинг
./svb k8s-logs
```

## 📚 Дополнительные ресурсы

- [CLI_USAGE.md](CLI_USAGE.md) - Подробная документация CLI
- [README.md](README.md) - Основная документация проекта
- [ADMIN_SETUP.md](ADMIN_SETUP.md) - Настройка админских функций
- [examples/cli-examples.sh](examples/cli-examples.sh) - Примеры использования

## 🆘 Поддержка

Если у вас возникли проблемы:

1. Проверьте [CLI_USAGE.md](CLI_USAGE.md)
2. Запустите `./svb config-validate`
3. Проверьте логи: `./svb logs`
4. Создайте issue в GitHub