# Магазин на Django и Stripe Checkout

Небольшой каталог с оплатой товара или целого заказа. Django собирает позиции, количество, налог и купон на сервере. Покупатель переходит по ссылке на страницу оплаты Stripe.

## Запустить локально

```bash
cd PaymentSystem
python -m pip install -r requirements.txt
cp .env.example .env
```

Впиши в `.env` собственный `SECRET_KEY` и тестовый `STRIPE_SECRET_KEY`. Ключ Django можно сгенерировать командой `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

```bash
python manage.py migrate
python manage.py loaddata catalog
python manage.py createsuperuser
python manage.py runserver
```

Пример каталога содержит три товара и три заказа. Загружай его в новую базу. Аккаунт администратора создаётся отдельно. ID налогов и купонов задаются в админке и должны относиться к твоему аккаунту Stripe.

Для Docker заполни тот же файл `PaymentSystem/.env` и выполни из корня `docker compose up --build`. При первом запуске контейнер создаст базу и загрузит пример каталога. При следующих запусках сохранятся твои товары. Каталог открывается на [localhost:8000](http://localhost:8000).

## API

`POST /buy-item/{id}` и `POST /buy-order/{id}` возвращают `session_id` и `url`. Суммы в каталоге указаны в рублях, в Checkout передаются копейки. Возврат со страницы оплаты сам по себе не подтверждает платёж.

`python manage.py test` проверяет параметры заказа и обработку пустой корзины с подменой Stripe.

## Подтверждение платежей

Настрой `STRIPE_WEBHOOK_SECRET` (секрет конкретного webhook endpoint) и направь Stripe-события `checkout.session.completed`, `checkout.session.async_payment_succeeded` и `checkout.session.async_payment_failed` на `POST /webhooks/stripe`.

Сервис проверяет подпись по исходному телу запроса, сохраняет ID обработанного события и обновляет только известную локальную Checkout-сессию. Повтор события не создаёт вторую запись; поздняя ошибка не отменяет уже подтверждённую оплату. Сумма хранится в минимальных денежных единицах.

`python manage.py shell` → `from items.models import PaymentSession; print(list(PaymentSession.objects.values()))` — проверка записей в локальной базе.

Это демонстрация приёма платежных событий, а не готовый биллинг: авторизация заказов, защита от повторного создания Checkout-сессий и сверка платежей с заказами не реализованы. Нет выдачи товара или реальных денежных операций в тестах.


### Журнал платежей

В Django Admin доступны два раздела только для просмотра: Payment sessions и Payment events. Можно искать по ID и фильтровать события по статусу/типу. Это позволяет проверять обработку webhook, не редактируя результат оплаты вручную.

CI проверяет в том числе реальную HMAC-подпись тестового webhook через SDK Stripe, повторную доставку и изменение подписанного тела. Также собирает контейнер, запускает миграции и проверяет наличие каталога. Реальная оплата не требуется.
