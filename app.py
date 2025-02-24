from flask import Flask, render_template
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
    return "Welcome to the Equipment Usage Dashboard!"

# Fetch and display eq_usage data in HTML
@app.route('/eq_usage')
def eq_usage():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)  # Fetch rows as dictionaries
    cursor.execute("SELECT * FROM eq_usage;")
    data = cursor.fetchall()
    conn.close()
    return render_template("eq_usage.html", data=data)

if __name__ == '__main__':
    app.run(debug=True)
