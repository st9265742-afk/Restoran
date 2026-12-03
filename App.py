import os
from datetime import datetime
from decimal import Decimal, InvalidOperation
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, flash, abort

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-me")
DB = dict(host=os.getenv("DB_HOST", "localhost"), user=os.getenv("DB_USER", "root"),
          password=os.getenv("DB_PASSWORD", ""), database=os.getenv("DB_NAME", "restaurant_db"), charset="utf8mb4")
BOOLS = {"is_active", "is_available", "Доступна"}

def q(sql, args=(), one=False, commit=False):
    c = mysql.connector.connect(**DB); cur = c.cursor(dictionary=True)
    try:
        cur.execute(sql, args)
        if commit:
            c.commit(); return cur.lastrowid
        r = cur.fetchall()
        return (r[0] if r else None) if one else r
    finally:
        cur.close(); c.close()

ENT = {
 "clients": dict(t="CLIENTS", title="Клієнти", search=["x.first_name", "x.last_name", "x.phone"], fields=[
   ("first_name", "Ім’я", "text", 1), ("last_name", "Прізвище", "text", 1), ("phone", "Телефон", "text", 1), ("email", "Email", "email", 0)]),
 "tables": dict(t="restaurant_tables", title="Столики", search=["x.table_number", "x.location"], fields=[
   ("table_number", "Номер", "number", 1), ("seating_capacity", "Місць", "number", 1), ("location", "Розташування", "text", 0),
   ("status", "Стан", "select:available,unavailable", 1)]),
 "reservations": dict(t="RESERVATIONS", title="Бронювання", search=["c.last_name", "c.phone", "x.status"],
   sql="SELECT x.id, CONCAT(c.last_name,' ',c.first_name) AS `Клієнт`, c.phone AS `Телефон`, t.table_number AS `Столик`, x.start_time AS `Початок`, x.end_time AS `Кінець`, x.guest_count AS `Гостей`, x.status AS `Статус` FROM RESERVATIONS x JOIN CLIENTS c ON c.id=x.client_id JOIN restaurant_tables t ON t.id=x.table_id",
   fields=[("client_id", "Клієнт", "fk:CLIENTS:CONCAT(last_name,' ',first_name,', ',phone)", 1),
           ("table_id", "Столик", "fk:restaurant_tables:CONCAT('№',table_number,' (',seating_capacity,' місць)')", 1),
           ("start_time", "Початок", "datetime-local", 1), ("end_time", "Кінець", "datetime-local", 1), ("guest_count", "Гостей", "number", 1),
           ("status", "Статус", "select:pending,confirmed,cancelled,completed", 1)]),
 "categories": dict(t="CATEGORIES", title="Категорії", search=["x.name"], fields=[("name", "Назва", "text", 1), ("description", "Опис", "textarea", 0)]),
 "dishes": dict(t="DISHES", title="Меню", search=["x.name", "c.name"],
   sql="SELECT x.id, x.name AS `Назва`, c.name AS `Категорія`, x.price AS `Ціна`, x.portion_weight AS `Порція`, x.is_available AS `Доступна` FROM DISHES x JOIN CATEGORIES c ON c.id=x.category_id",
   fields=[("category_id", "Категорія", "fk:CATEGORIES:name", 1), ("name", "Назва", "text", 1), ("description", "Опис", "textarea", 0),
           ("price", "Ціна", "number", 1), ("portion_weight", "Вага/об’єм порції", "number", 0), ("is_available", "Доступна", "checkbox", 0)]),
 "employees": dict(t="EMPLOYEES", title="Працівники", search=["x.first_name", "x.last_name", "x.position"], fields=[
   ("first_name", "Ім’я", "text", 1), ("last_name", "Прізвище", "text", 1), ("position", "Посада", "text", 1), ("phone", "Телефон", "text", 0),
   ("salary", "Зарплата", "number", 1), ("hire_date", "Дата прийняття", "date", 1), ("is_active", "Активний", "checkbox", 0)]),
 "orders": dict(t="ORDERS", title="Замовлення", search=["x.id", "t.table_number", "e.last_name", "x.status"],
   sql="SELECT x.id, x.created_at AS `Створено`, t.table_number AS `Столик`, CONCAT(e.last_name,' ',e.first_name) AS `Офіціант`, x.total_sum AS `Сума`, x.status AS `Статус` FROM ORDERS x JOIN restaurant_tables t ON t.id=x.table_id JOIN EMPLOYEES e ON e.id=x.employee_id",
   fields=[("client_id", "Клієнт (необов’язково)", "fk:CLIENTS:CONCAT(last_name,' ',first_name)", 0),
           ("table_id", "Столик", "fk:restaurant_tables:CONCAT('№',table_number)", 1),
           ("employee_id", "Працівник", "fk:EMPLOYEES:CONCAT(last_name,' ',first_name)", 1),
           ("status", "Статус", "select:new,preparing,served,cancelled", 1)]),
 "payments": dict(t="PAYMENTS", title="Оплати", search=["x.order_id", "x.status"],
   sql="SELECT x.id, x.order_id AS `Замовлення`, x.amount AS `Сума`, x.payment_date AS `Дата`, x.payment_method AS `Спосіб`, x.status AS `Статус` FROM PAYMENTS x",
   fields=[("order_id", "Замовлення", "fk:ORDERS:CONCAT('№',id,' — ',total_sum,' грн')", 1), ("amount", "Сума", "number", 1),
           ("payment_method", "Спосіб", "select:cash,card", 1), ("status", "Статус", "select:pending,successful,failed", 1)]),
}

@app.context_processor
def nav():
    return dict(ENT=ENT)

def ent(key):
    return ENT.get(key) or abort(404)

def parse(e):
    d = {}
    for n, l, k, r in e["fields"]:
        v = request.form.get(n, "").strip()
        if k == "checkbox": d[n] = 1 if request.form.get(n) else 0
        elif not v:
            if r: raise ValueError(f"Поле «{l}» обов’язкове")
            d[n] = None
        elif k == "datetime-local": d[n] = datetime.fromisoformat(v)
        elif k == "number":
            try: Decimal(v)
            except InvalidOperation: raise ValueError(f"Поле «{l}» має бути числом")
            d[n] = v
        else: d[n] = v
    return d

def check(key, d, rid):
    """Бізнес-правила, які не можна задати лише в MySQL (розділ 4.1.10 курсової)."""
    rid = rid or 0
    if key == "reservations":
        if d["end_time"] <= d["start_time"]: return "Кінець бронювання має бути пізніше за початок"
        t = q("SELECT seating_capacity, status FROM restaurant_tables WHERE id=%s", (d["table_id"],), one=True)
        if t["status"] != "available": return "Цей столик тимчасово недоступний"
        if int(d["guest_count"]) > t["seating_capacity"]: return f"Столик вміщує максимум {t['seating_capacity']} гостей"
        if d["status"] in ("pending", "confirmed") and q(
            "SELECT 1 FROM RESERVATIONS WHERE table_id=%s AND status IN ('pending','confirmed') AND start_time<%s AND end_time>%s AND id<>%s",
            (d["table_id"], d["end_time"], d["start_time"], rid), one=True):
            return "На цей час столик уже заброньовано"
    if key == "orders" and not q("SELECT 1 FROM EMPLOYEES WHERE id=%s AND is_active", (d["employee_id"],), one=True):
        return "Неактивного працівника не можна призначити на замовлення"
    if key == "payments" and d["status"] == "successful":
        o = q("SELECT total_sum, (SELECT COALESCE(SUM(amount),0) FROM PAYMENTS WHERE order_id=%s AND status='successful' AND id<>%s) AS paid FROM ORDERS WHERE id=%s",
              (d["order_id"], rid, d["order_id"]), one=True)
        if o["paid"] + Decimal(d["amount"]) > o["total_sum"]: return f"Сума оплат перевищує суму замовлення ({o['total_sum']} грн)"

def build(e, src):
    out = []
    for n, l, k, r in e["fields"]:
        kind, opts = k.split(":")[0], []
        if kind == "select": opts = [(o, o) for o in k.split(":")[1].split(",")]
        if kind == "fk":
            _, tb, lb = k.split(":", 2)
            opts = [(str(x["id"]), x["l"]) for x in q(f"SELECT id, {lb} AS l FROM {tb} ORDER BY id")]
        v = src.get(n)
        if isinstance(v, datetime) and kind == "datetime-local": v = v.strftime("%Y-%m-%dT%H:%M")
        out.append(dict(name=n, label=l, kind=kind, req=r, opts=opts, val="" if v is None else v))
    return out

@app.route("/")
def index():
    return render_template("index.html",
        revenue=q("SELECT DATE(payment_date) AS d, SUM(amount) AS s FROM PAYMENTS WHERE status='successful' GROUP BY DATE(payment_date) ORDER BY d DESC LIMIT 14"),
        top=q("SELECT d.name, SUM(oi.quantity) AS n FROM ORDER_ITEMS oi JOIN DISHES d ON d.id=oi.dish_id JOIN ORDERS o ON o.id=oi.order_id WHERE o.status<>'cancelled' GROUP BY d.id, d.name ORDER BY n DESC LIMIT 10"),
        statuses=q("SELECT status, COUNT(*) AS n FROM ORDERS GROUP BY status ORDER BY n DESC"),
        debts=q("""SELECT o.id, o.total_sum, o.total_sum - COALESCE(SUM(CASE WHEN p.status='successful' THEN p.amount END),0) AS rest
                   FROM ORDERS o LEFT JOIN PAYMENTS p ON p.order_id=o.id WHERE o.status<>'cancelled' GROUP BY o.id, o.total_sum HAVING rest>0 ORDER BY o.id"""))

@app.route("/<key>/")
def lst(key):
    e = ent(key); s = request.args.get("q", "").strip()
    sql, args = e.get("sql") or f"SELECT x.* FROM {e['t']} x", []
    if s:
        sql += " WHERE " + " OR ".join(f"{c} LIKE %s" for c in e["search"]); args = [f"%{s}%"] * len(e["search"])
    rows = q(sql + " ORDER BY x.id DESC", args)
    labels = {f[0]: f[1] for f in e["fields"]}; labels["id"] = "№"
    return render_template("list.html", e=e, key=key, rows=rows, cols=list(rows[0]) if rows else [], labels=labels, bools=BOOLS, s=s)

def form(key, rid=None):
    e = ent(key)
    row = q(f"SELECT * FROM {e['t']} WHERE id=%s", (rid,), one=True) if rid else {"is_active": 1, "is_available": 1}
    if rid and not row: abort(404)
    if request.method == "POST":
        try:
            d = parse(e); err = check(key, d, rid)
        except ValueError as ex:
            err = str(ex)
        if not err:
            cols = ",".join(f"`{c}`" for c in d)
            try:
                if rid:
                    q(f"UPDATE {e['t']} SET " + ",".join(f"`{c}`=%s" for c in d) + " WHERE id=%s", [*d.values(), rid], commit=True); new = rid
                else:
                    new = q(f"INSERT INTO {e['t']} ({cols}) VALUES ({','.join(['%s'] * len(d))})", list(d.values()), commit=True)
                flash("Збережено")
                return redirect(url_for("order", oid=new) if key == "orders" and not rid else url_for("lst", key=key))
            except mysql.connector.Error as ex:
                err = f"Помилка бази даних: {ex.msg}"
        flash(err, "err"); row = request.form
    return render_template("form.html", e=e, key=key, rid=rid, fields=build(e, row))

app.add_url_rule("/<key>/new", "new", lambda key: form(key), methods=["GET", "POST"])
app.add_url_rule("/<key>/<int:rid>/edit", "edit", form, methods=["GET", "POST"])

@app.post("/<key>/<int:rid>/delete")
def delete(key, rid):
    try:
        q(f"DELETE FROM {ent(key)['t']} WHERE id=%s", (rid,), commit=True); flash("Видалено")
    except mysql.connector.Error:
        flash("Не можна видалити: на запис посилаються інші дані. Для страв і працівників зніміть позначку «Доступна»/«Активний».", "err")
    return redirect(url_for("lst", key=key))

@app.route("/orders/<int:oid>")
def order(oid):
    o = q("SELECT o.*, t.table_number FROM ORDERS o JOIN restaurant_tables t ON t.id=o.table_id WHERE o.id=%s", (oid,), one=True) or abort(404)
    items = q("SELECT oi.id, d.name, oi.quantity, oi.unit_price, oi.line_total FROM ORDER_ITEMS oi JOIN DISHES d ON d.id=oi.dish_id WHERE oi.order_id=%s", (oid,))
    dishes = q("SELECT id, name, price FROM DISHES WHERE is_available ORDER BY name")
    paid = q("SELECT COALESCE(SUM(amount),0) AS s FROM PAYMENTS WHERE order_id=%s AND status='successful'", (oid,), one=True)["s"]
    return render_template("order.html", o=o, items=items, dishes=dishes, paid=paid)

def change_items(oid, sql, args, ok):
    """Зміна складу + перерахунок суми в одній транзакції."""
    c = mysql.connector.connect(**DB); cur = c.cursor(dictionary=True)
    try:
        cur.execute(sql, args)
        cur.execute("UPDATE ORDERS SET total_sum=(SELECT COALESCE(SUM(line_total),0) FROM ORDER_ITEMS WHERE order_id=%s) WHERE id=%s", (oid, oid))
        c.commit(); flash(ok)
    except mysql.connector.Error as ex:
        c.rollback(); flash(f"Помилка: {ex.msg}", "err")
    finally:
        cur.close(); c.close()

@app.post("/orders/<int:oid>/items")
def add_item(oid):
    dish = q("SELECT id, price FROM DISHES WHERE id=%s AND is_available", (request.form.get("dish_id"),), one=True)
    qty = request.form.get("quantity", "")
    if not dish or not qty.isdigit() or int(qty) < 1: flash("Оберіть доступну страву та кількість більше нуля", "err")
    else: change_items(oid, "INSERT INTO ORDER_ITEMS (order_id, dish_id, quantity, unit_price) VALUES (%s,%s,%s,%s)", (oid, dish["id"], int(qty), dish["price"]), "Позицію додано")
    return redirect(url_for("order", oid=oid))

@app.post("/orders/<int:oid>/items/<int:iid>/delete")
def del_item(oid, iid):
    change_items(oid, "DELETE FROM ORDER_ITEMS WHERE id=%s AND order_id=%s", (iid, oid), "Позицію видалено")
    return redirect(url_for("order", oid=oid))

if __name__ == "__main__":
    app.run(debug=True)