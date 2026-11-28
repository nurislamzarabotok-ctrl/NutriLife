# 🚀 NutriLife — Пошаговая инструкция по бесплатному запуску (0 ₸)

Эта инструкция для вас (разработчика): как за 10–15 минут выложить **сайт + 3D-книгу + ИИ + Telegram-бота** в интернет бесплатно и навсегда, а затем передать управление клиенту.

---

## Шаг 1. Подготовьте 3 бесплатных ключа

1. **Telegram Bot Token:**
   * Откройте `@BotFather` в Telegram → `/newbot` → задайте имя (например, `NutriLife`) и username (например, `NutriLife_kz_bot`).
   * Скопируйте полученный `BOT_TOKEN`.
2. **Telegram ID клиента (будущего Админа):**
   * Попросите клиента написать боту `@userinfobot` — он пришлёт числовой `Id` (например, `512345678`). Это и есть `ADMIN_IDS`. *(Можно указать несколько ID через запятую, например ваш и клиента на время теста.)*
3. **Бесплатный ключ ИИ (Google Gemini):**
   * Зайдите на `https://aistudio.google.com/apikey` → нажмите **Create API key** → скопируйте `GEMINI_API_KEY`.
   * *(Опционально — резерв на +1 000 бесплатных запросов/день)*: зарегистрируйтесь на `https://console.groq.com/keys` → скопируйте `GROQ_API_KEY`.
4. **Секретный ключ для защиты 3D-книги (`BOOK_TOKEN_SECRET`):**
   * Выполните в терминале:
     ```powershell
     python -c "import secrets; print(secrets.token_urlsafe(32))"
     ```
   * **Важно:** этот ключ нужно прописать **одинаковым** и на Vercel, и на сервере бота!

---

## Шаг 2. Выкладка сайта + 3D-книги + ИИ на бесплатный Vercel

1. В файле `website/config.js` впишите настоящий username вашего бота (без `@`):
   ```js
   BOT_USERNAME: "NutriLife_kz_bot",
   ```
2. Загрузите папку `NutriLife` в **приватный репозиторий GitHub**.
3. Зайдите на `https://vercel.com` → **Add New Project** → выберите ваш репозиторий.
4. В настройках проекта укажите:
   * **Root Directory:** `website`
   * **Environment Variables** (Переменные окружения):
     * `BOOK_TOKEN_SECRET` = *(ваш секрет из Шага 1)*
     * `GEMINI_API_KEY` = *(ваш бесплатный ключ Gemini)*
     * `GROQ_API_KEY` = *(опционально, резервный ключ Groq)*
5. Нажмите **Deploy**. Через 30 секунд сайт будет доступен навсегда по адресу вида `https://nutrilife-kz.vercel.app`.

---

## Шаг 3. Выкладка Telegram-бота на бесплатный Render / Koyeb (24/7)

1. Зайдите на `https://render.com` (или `https://koyeb.com`) → **New Web Service** → подключите тот же GitHub-репозиторий.
2. Укажите параметры (они уже прописаны в `render.yaml`):
   * **Root Directory:** `bot`
   * **Build Command:** `pip install -r requirements.txt`
   * **Start Command:** `python main.py`
3. Добавьте **Environment Variables**:
   * `BOT_TOKEN` = *(токен из @BotFather)*
   * `ADMIN_IDS` = *(Telegram ID клиента-админа)*
   * `KASPI_PHONE` = *(номер Kaspi клиента, например `+7 777 123 45 67`)*
   * `KASPI_RECIPIENT` = *(имя получателя в Kaspi, например `Айгерим С.`)*
   * `PRICE_KZT` = `4990`
   * `WEBAPP_URL` = `https://ваш-сайт.vercel.app` *(без слеша в конце!)*
   * `BOOK_TOKEN_SECRET` = *(тот же секрет, что и на Vercel!)*
   * `GEMINI_API_KEY` = *(ключ Gemini)*
   * `GROQ_API_KEY` = *(опционально)*
   * `PORT` = `8080`
4. **Чтобы бесплатный Render не «засыпал»:**
   * Зайдите на бесплатный `https://uptimerobot.com` → создайте HTTP-монитор раз в 5 минут на адрес `https://ваш-бот.onrender.com/health`. Бот будет работать 24/7 без перерывов!

---

## Шаг 4. Локальный тест перед сдачей клиенту

```powershell
# 1. Проверить сайт локально:
python -m http.server 8000 --directory website
# Откройте http://localhost:8000 в браузере (или с телефона в той же Wi-Fi сети)

# 2. Запустить тесты кибербезопасности:
python -m pytest -v tests/test_security_and_core.py
```

---

## Шаг 5. Передача проекта клиенту

1. Уберите свой Telegram ID из `ADMIN_IDS` (оставьте только ID клиента).
2. Отдайте клиенту файл **`CLIENT_ADMIN_GUIDE.md`** — в нём простыми словами расписано, как принимать оплаты, отменять случайные нажатия, общаться в анонимной поддержке и делать возвраты.
