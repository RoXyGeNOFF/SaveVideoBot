# 🚀 SaveVideoBot CLI Launcher

Удобный командный интерфейс для управления SaveVideoBot.

**Разработано [DenisNekrasov.dev](https://DenisNekrasov.dev)**

## 📦 Установка

### 1. Сделать файлы исполняемыми

```bash
chmod +x savevideobot.py
chmod +x svb
```

### 2. Установить дополнительные зависимости

```bash
pip install -r requirements-cli.txt
```

### 3. (Опционально) Создать алиас

```bash
# Добавить в ~/.bashrc или ~/.zshrc
alias svb='./svb'
alias savevideobot='python3 savevideobot.py'
```

## 🎯 Быстрый старт

### Основные команды

```bash
# Запуск в режиме разработки
./svb dev

# Запуск в продакшене
./svb prod

# Показать статус системы
./svb status

# Показать логи
./svb logs app
```

## 📋 Полный список команд

### 🔧 Разработка

```bash
./svb dev                    # Запуск dev окружения
./svb dev-build             # Запуск с пересборкой
./svb test                  # Запуск тестов
./svb lint                  # Проверка кода
./svb lint-fix              # Исправление кода
```

### 🚀 Продакшен

```bash
./svb prod                  # Запуск prod окружения
./svb prod-build           # Запуск с пересборкой
./svb stop                 # Остановка всех сервисов
./svb restart              # Перезапуск сервисов
```

### 🤖 Сервисы

```bash
./svb bot                  # Запуск бота (polling)
./svb bot-webhook          # Запуск бота (webhook)
./svb api                  # Запуск FastAPI сервера
./svb worker               # Запуск Celery worker
./svb beat                 # Запуск Celery beat
./svb flower               # Запуск Flower мониторинга
```

### 🗄️ База данных

```bash
./svb migrate              # Применить миграции
./svb migrate-create       # Создать новую миграцию
./svb db-reset             # Сбросить БД (ОСТОРОЖНО!)
./svb db-shell             # Открыть shell БД
```

### 🐳 Docker

```bash
./svb build                # Сборка Docker образов
./svb build-dev            # Сборка dev образов
./svb clean                # Очистка Docker ресурсов
./svb logs [service]       # Показать логи
./svb logs-f [service]     # Следовать за логами
```

### ☸️ Kubernetes

```bash
./svb k8s-deploy           # Деплой в Kubernetes
./svb k8s-delete           # Удаление из Kubernetes
./svb k8s-status           # Статус в Kubernetes
./svb k8s-logs             # Логи в Kubernetes
./svb k8s-port-forward     # Port forwarding
```

### 🎛️ Helm

```bash
./svb helm-install         # Установка Helm chart
./svb helm-upgrade         # Обновление Helm chart
./svb helm-uninstall       # Удаление Helm chart
./svb helm-status          # Статус Helm
```

### 🛠️ Утилиты

```bash
./svb status               # Статус системы
./svb config               # Показать конфигурацию
./svb config-validate      # Валидация конфигурации
./svb config-init          # Инициализация конфигурации
./svb admin-stats          # Статистика админа
./svb admin-cleanup        # Очистка файлов
```

## 🎨 Расширенное использование

### Python CLI (полный функционал)

```bash
# Использование полного Python CLI
python3 savevideobot.py <command> [options]

# Примеры
python3 savevideobot.py dev --build --logs
python3 savevideobot.py bot --mode webhook --debug
python3 savevideobot.py worker --concurrency 8 --queues downloads
python3 savevideobot.py build --target dev --no-cache
python3 savevideobot.py logs --service app --follow --tail 50
```

### Конфигурация

CLI использует файл `svb-config.yaml` для настроек:

```yaml
# Пример конфигурации
defaults:
  bot_mode: "polling"
  log_level: "INFO"
  concurrency: 4

docker:
  compose_files:
    dev: "docker-compose.dev.yml"
    prod: "docker-compose.yml"
```

### Переменные окружения

```bash
# Переопределение настроек через env
export SVB_BOT_MODE=webhook
export SVB_LOG_LEVEL=DEBUG
export SVB_CONCURRENCY=8

./svb dev
```

## 🔍 Мониторинг и отладка

### Проверка статуса

```bash
# Общий статус
./svb status

# Статус Docker
docker-compose ps

# Статус Kubernetes
./svb k8s-status

# Статус Helm
./svb helm-status
```

### Логи

```bash
# Логи всех сервисов
./svb logs

# Логи конкретного сервиса
./svb logs app
./svb logs worker
./svb logs db

# Следование за логами
./svb logs-f app

# Логи в Kubernetes
./svb k8s-logs
```

### Валидация

```bash
# Проверка конфигурации
./svb config-validate

# Проверка кода
./svb lint

# Запуск тестов
./svb test
```

## 🚨 Устранение неполадок

### Частые проблемы

1. **"Command not found"**
   ```bash
   # Убедитесь, что файлы исполняемые
   chmod +x savevideobot.py svb
   
   # Проверьте зависимости
   pip install -r requirements-cli.txt
   ```

2. **"Docker not running"**
   ```bash
   # Запустите Docker
   sudo systemctl start docker
   
   # Проверьте статус
   docker --version
   ```

3. **"Database connection failed"**
   ```bash
   # Проверьте конфигурацию
   ./svb config-validate
   
   # Проверьте подключение
   ./svb db-shell
   ```

4. **"Kubernetes not available"**
   ```bash
   # Проверьте kubectl
   kubectl version
   
   # Проверьте контекст
   kubectl config current-context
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

## 📊 Примеры workflow

### Разработка

```bash
# 1. Начало работы
./svb config-init
./svb config-validate

# 2. Запуск dev окружения
./svb dev-build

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

### Обслуживание

```bash
# 1. Очистка файлов
./svb admin-cleanup

# 2. Очистка Docker
./svb clean

# 3. Перезапуск
./svb restart

# 4. Проверка
./svb status
```

## 🎯 Алиасы

Для удобства можно создать алиасы:

```bash
# В ~/.bashrc или ~/.zshrc
alias svb='./svb'
alias svb-dev='./svb dev'
alias svb-prod='./svb prod'
alias svb-logs='./svb logs'
alias svb-status='./svb status'
alias svb-build='./svb build'
alias svb-test='./svb test'
alias svb-lint='./svb lint'
```

## 📚 Дополнительные ресурсы

- [README.md](README.md) - Основная документация
- [ADMIN_SETUP.md](ADMIN_SETUP.md) - Настройка админских функций
- [svb-config.yaml](svb-config.yaml) - Конфигурация CLI
- [requirements-cli.txt](requirements-cli.txt) - Зависимости CLI

