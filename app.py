from flask import Flask, render_template, request # type: ignore
import mysql.connector

app = Flask(__name__)

# MySQL Database Configuration
db_config = {
    "host": "localhost",
    "user": "root",  # Change if needed
    "password": "Aspen1680",  # Add your MySQL password here
    "database": "equipment_db"
}

# Connect to MySQL
def get_db_connection():
    return mysql.connector.connect(**db_config)

@app.route('/')
def home():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES;")  # Get all tables
    tables = [table[0] for table in cursor.fetchall()]
    conn.close()
    return render_template("index.html", tables=tables)

# Fetch and display eq_usage data in HTML
@app.route('/view_table', methods=['GET'])  # should we keep only 1 html with all tables or put them into different htmls
def view_table():
    table_name = request.args.get("table")
    if not table_name:
        return "No table selected", 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute(f"SELECT * FROM {table_name};")
        data = cursor.fetchall()
        columns = cursor.column_names
    except mysql.connector.Error as err:
        conn.close()
        return f"Error: {err}", 400

    conn.close()
    return render_template("table.html", table_name=table_name, data=data, columns=columns)


if __name__ == '__main__':
    app.run(debug=True)
