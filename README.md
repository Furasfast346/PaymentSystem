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

Это демонстрация Checkout, без webhook-подтверждения, авторизации заказов и защиты от повторного создания сессий.
