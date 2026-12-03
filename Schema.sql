CREATE DATABASE IF NOT EXISTS restaurant_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE restaurant_db;

CREATE TABLE CLIENTS (id INT AUTO_INCREMENT PRIMARY KEY, first_name VARCHAR(50) NOT NULL, last_name VARCHAR(50) NOT NULL, phone VARCHAR(20) NOT NULL, email VARCHAR(100)) ENGINE=InnoDB;
CREATE TABLE restaurant_tables (id INT AUTO_INCREMENT PRIMARY KEY, table_number INT NOT NULL UNIQUE, seating_capacity INT NOT NULL, location VARCHAR(100), status VARCHAR(20) NOT NULL DEFAULT 'available',
  CHECK (seating_capacity > 0), CHECK (status IN ('available','unavailable'))) ENGINE=InnoDB;
CREATE TABLE RESERVATIONS (id INT AUTO_INCREMENT PRIMARY KEY, client_id INT NOT NULL, table_id INT NOT NULL, start_time DATETIME NOT NULL, end_time DATETIME NOT NULL, guest_count INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, status VARCHAR(20) NOT NULL DEFAULT 'pending',
  CHECK (guest_count > 0), CHECK (end_time > start_time), CHECK (status IN ('pending','confirmed','cancelled','completed')),
  FOREIGN KEY (client_id) REFERENCES CLIENTS(id) ON DELETE RESTRICT, FOREIGN KEY (table_id) REFERENCES restaurant_tables(id) ON DELETE RESTRICT) ENGINE=InnoDB;
CREATE TABLE CATEGORIES (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL UNIQUE, description TEXT) ENGINE=InnoDB;
CREATE TABLE DISHES (id INT AUTO_INCREMENT PRIMARY KEY, category_id INT NOT NULL, name VARCHAR(100) NOT NULL, description TEXT, price DECIMAL(10,2) NOT NULL, portion_weight INT, is_available BOOLEAN NOT NULL DEFAULT TRUE,
  CHECK (price >= 0), CHECK (portion_weight IS NULL OR portion_weight > 0), FOREIGN KEY (category_id) REFERENCES CATEGORIES(id) ON DELETE RESTRICT) ENGINE=InnoDB;
CREATE TABLE EMPLOYEES (id INT AUTO_INCREMENT PRIMARY KEY, first_name VARCHAR(50) NOT NULL, last_name VARCHAR(50) NOT NULL, position VARCHAR(50) NOT NULL, phone VARCHAR(20),
  salary DECIMAL(10,2) NOT NULL DEFAULT 0, hire_date DATE NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE, CHECK (salary >= 0)) ENGINE=InnoDB;
CREATE TABLE ORDERS (id INT AUTO_INCREMENT PRIMARY KEY, client_id INT NULL, table_id INT NOT NULL, employee_id INT NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  total_sum DECIMAL(10,2) NOT NULL DEFAULT 0, status VARCHAR(20) NOT NULL DEFAULT 'new',
  CHECK (total_sum >= 0), CHECK (status IN ('new','preparing','served','cancelled')),
  FOREIGN KEY (client_id) REFERENCES CLIENTS(id) ON DELETE RESTRICT, FOREIGN KEY (table_id) REFERENCES restaurant_tables(id) ON DELETE RESTRICT,
  FOREIGN KEY (employee_id) REFERENCES EMPLOYEES(id) ON DELETE RESTRICT) ENGINE=InnoDB;
CREATE TABLE ORDER_ITEMS (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, dish_id INT NOT NULL, quantity INT NOT NULL, unit_price DECIMAL(10,2) NOT NULL,
  line_total DECIMAL(10,2) GENERATED ALWAYS AS (quantity * unit_price) STORED, CHECK (quantity > 0), CHECK (unit_price >= 0),
  FOREIGN KEY (order_id) REFERENCES ORDERS(id) ON DELETE RESTRICT, FOREIGN KEY (dish_id) REFERENCES DISHES(id) ON DELETE RESTRICT) ENGINE=InnoDB;
CREATE TABLE PAYMENTS (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, amount DECIMAL(10,2) NOT NULL, payment_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  payment_method VARCHAR(20) NOT NULL, status VARCHAR(20) NOT NULL DEFAULT 'pending',
  CHECK (amount > 0), CHECK (payment_method IN ('cash','card')), CHECK (status IN ('pending','successful','failed')),
  FOREIGN KEY (order_id) REFERENCES ORDERS(id) ON DELETE RESTRICT) ENGINE=InnoDB;

-- Тестові дані
INSERT INTO CLIENTS (first_name,last_name,phone,email) VALUES ('Олена','Коваленко','+380501112233','olena@example.com'),('Андрій','Шевченко','+380671234567',NULL);
INSERT INTO restaurant_tables (table_number,seating_capacity,location) VALUES (1,2,'Біля вікна'),(2,4,'Основний зал'),(3,6,'Тераса');
INSERT INTO CATEGORIES (name) VALUES ('Закуски'),('Основні страви'),('Десерти'),('Напої');
INSERT INTO DISHES (category_id,name,price,portion_weight) VALUES (1,'Брускета',95,150),(2,'Борщ',120,350),(2,'Піца Маргарита',210,450),(3,'Чізкейк',110,140),(4,'Лимонад',70,300);
INSERT INTO EMPLOYEES (first_name,last_name,position,phone,salary,hire_date) VALUES ('Ірина','Мельник','Офіціант','+380931112233',15000,'2025-03-01'),('Петро','Бондар','Адміністратор','+380631112233',22000,'2024-06-15');