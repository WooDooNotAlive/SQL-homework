import csv
import io
import os
from typing import Any, Dict, List
import psycopg2

# Параметры подключения к вашей БД PostgreSQL
DB_HOST = "localhost"
DB_PORT = "1417"
DB_NAME = "north"
DB_USER = "postgres"
DB_PASSWORD = os.getenv("PG_PASSWORD", "misandrei")


def get_file_path(filename: str) -> str:
    """Возвращает абсолютный путь к файлу относительно текущей папки."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(current_dir, filename)


def read_text_safely(file_path: str) -> str:
    """Читает весь файл целиком с автоподбором кодировки."""
    encodings = ("utf-8", "utf-8-sig", "cp1251", "windows-1252", "latin-1")
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    # Резервный вариант, если ни одна кодировка не подошла
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def read_csv_safely(file_path: str) -> List[Dict[str, Any]]:
    """Считывает CSV-данные с автоопределением кодировки и разделителя."""
    content = read_text_safely(file_path)
    sample = content[:1024]

    delimiter = ","
    if "\t" in sample and "," not in sample:
        delimiter = "\t"
    elif ";" in sample and "," not in sample:
        delimiter = ";"

    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
    return list(reader)


def create_tables(cur, sql_file_path: str) -> None:
    """Создает таблицы в базе данных на основе SQL-файла."""
    sql_query = read_text_safely(sql_file_path)
    cur.execute(sql_query)
    print("Таблицы успешно созданы в БД north.")


def populate_employees(cur, csv_path: str) -> None:
    """Заполняет таблицу employees данными из CSV."""
    rows = read_csv_safely(csv_path)
    for row in rows:
        cur.execute(
            """
            INSERT INTO employees
            (first_name, last_name, title, birth_date, notes)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                row["first_name"],
                row["last_name"],
                row["title"],
                row["birth_date"],
                row["notes"],
            ),
        )
    print(f"Таблица employees успешно заполнена ({len(rows)} записей).")


def populate_customers(cur, csv_path: str) -> None:
    """Заполняет таблицу customers данными из CSV."""
    rows = read_csv_safely(csv_path)
    for row in rows:
        cur.execute(
            """
            INSERT INTO customers
            (customer_id, company_name, contact_name)
            VALUES (%s, %s, %s)
            """,
            (
                row["customer_id"],
                row["company_name"],
                row["contact_name"],
            ),
        )
    print(f"Таблица customers успешно заполнена ({len(rows)} записей).")


def populate_orders(cur, csv_path: str) -> None:
    """Заполняет таблицу orders данными из CSV."""
    rows = read_csv_safely(csv_path)
    for row in rows:
        cur.execute(
            """
            INSERT INTO orders
            (order_id, customer_id, employee_id, order_date, ship_city)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                int(row["order_id"]),
                row["customer_id"],
                int(row["employee_id"]),
                row["order_date"],
                row["ship_city"],
            ),
        )
    print(f"Таблица orders успешно заполнена ({len(rows)} записей).")


def main() -> None:
    """Основная функция выполнения скрипта."""
    sql_path = get_file_path("create_tables.sql")
    emp_csv = get_file_path(os.path.join("north_data", "employees_data.csv"))
    cust_csv = get_file_path(os.path.join("north_data", "customers_data.csv"))
    ord_csv = get_file_path(os.path.join("north_data", "orders_data.csv"))

    conn = None
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        conn.autocommit = False

        with conn.cursor() as cur:
            create_tables(cur, sql_path)
            populate_employees(cur, emp_csv)
            populate_customers(cur, cust_csv)
            populate_orders(cur, ord_csv)

            conn.commit()
            print("\nВсе данные успешно загружены в базу данных north!")

    except Exception as error:
        if conn:
            conn.rollback()
        print(f"Произошла ошибка: {error}")
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    main()