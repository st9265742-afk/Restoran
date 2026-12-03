# Веб-застосунок «Ресторан» (Flask + MySQL)
Створіть БД: mysql -u root -p < schema.sql (MySQL 8.0.16+, містить тестові дані).
pip install -r requirements.txt
Параметри з’єднання (за потреби): змінні DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, SECRET_KEY.
python app.py → http://127.0.0.1:5000

Модулі: клієнти, столики, бронювання, категорії, меню, працівники, замовлення (склад + автоперерахунок суми), оплати, звіти.