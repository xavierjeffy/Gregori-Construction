import mysql.connector
import os
from dotenv import load_dotenv
import hashlib
import random
import string

load_dotenv()

# MySQL DB config
db_config = {
    'host': os.getenv('DB_HOST'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('USER_DB_NAME') # new user db (need to create this in mysql workbench and add it to your env "create database users;")
}

def hash_password(password): # func to hash password with salt using sha256
    salt = "".join(random.choices(string.hexdigits, k=32))
    salted_password = (password+salt).encode("utf-8")
    hash_object = hashlib.sha256(salted_password)
    hashed_password = hash_object.hexdigest()
    return hashed_password, salt
    
def get_db_connection():
    return mysql.connector.connect(**db_config)

def insert_user(email, first_name, last_name, password): # fucn to insert a new user into the db
    hashed_password, salt = hash_password(password)
    
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute('''
            INSERT INTO users (email, first_name, last_name, hash_password, salt)
            VALUES (%s, %s, %s, %s, %s)''', (email, first_name, last_name, hashed_password, salt))

        conn.commit()
        print("User added successfully!")
    
    except mysql.connector.Error as err: # printing errors if there are any
        print(f"Error: {err}")
    
    finally:
        cursor.close()
        conn.close()
