import mysql.connector
from werkzeug.security import generate_password_hash
import os
from dotenv import load_dotenv

load_dotenv()

# MySQL Database Configuration
db_config = {
    'host': os.getenv('DB_HOST'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME')
}

# Connect to MySQL
def get_db_connection():
    return mysql.connector.connect(**db_config)

# Function to add a new user
def insert_user(email, username, first_name, last_name, password):
    hashed_password = generate_password_hash(password)
    
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO users (email, username, first_name, last_name, hashed_password)
            VALUES (%s, %s, %s, %s, %s)
        """, (email, username, first_name, last_name, hashed_password))

        conn.commit()
        print("User added successfully!")
    
    except mysql.connector.Error as err:
        print(f"Error: {err}")
    
    finally:
        cursor.close()
        conn.close()
