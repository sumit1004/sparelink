import pymysql
from getpass import getpass

username = input("MySQL username: ")
password = getpass("MySQL password: ")
database = input("Database name: ")

try:
    connection = pymysql.connect(
        host="103.191.209.159",
        port=3306,
        user=username,
        password=password,
        database=database,
        connect_timeout=10
    )

    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE(), VERSION()")
        print(cursor.fetchone())

    print("SUCCESS: MySQL connected!")
    connection.close()

except Exception as e:
    print("FAILED:", e)