from datetime import date
import pandas as pd
import mysql.connector
from sqlalchemy import create_engine
import os
import sqlparse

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

gine = create_engine(f"mysql+mysqlconnector://{db_config['user']}:{db_config['password']}@{db_config['host']}/{db_config['database']}")

def sanitize_sql_input(value):
    # Checks for suspicious SQL patterns and sanitizes the input.
    parsed = sqlparse.parse(value)
    for stmt in parsed:
        if stmt.get_type() in ['DELETE', 'DROP', 'INSERT', 'UPDATE', 'ALTER']:
            raise ValueError("Potentially malicious SQL detected.")
    return value

def eq_usage_file_check(eq_usage_file):
    df = pd.read_excel(eq_usage_file, nrows=2)

    # Error Handling... Ensure the DataFrame has enough columns before accessing
    if len(df.columns) < 18:  # Since we need at least index 17
        return "Error: Not enough columns in Excel."
    
    col_00 = df.columns[0]
    col_06 = df.columns[6]
    col_08 = df.columns[8]
    col_09 = df.columns[9]
    col_17 = df.columns[17]

    check_columns = (col_00 == 'sort_order_no' and col_06 == 'equipment_no'
                     and col_08 == 'date_booked' and col_09 == 'job_no' 
                     and col_17 == 'equipment_units')

    return 'OK' if check_columns else 'No'

#Update the timestamp table with the latest import time
def update_import_timestamp():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Insert a new row if empty, else update the existing row
    cursor.execute("""
        INSERT INTO import_timestamp (id, last_import) 
        VALUES (1, NOW()) 
        ON DUPLICATE KEY UPDATE last_import = NOW();
    """)
    
    conn.commit()
    conn.close()
    print("Timestamp updated successfully.")


def eq_usage_import(eq_usage_file):
    # 01 - Import Equipment Usage Data
    eq_usage_df_raw = pd.read_excel(eq_usage_file)
    eq_usage_df = eq_usage_df_raw[['equipment_no', 'transaction_no', 'date_booked', 'job_no', 'equipment_units', 'cost_code_no']].copy()
    
    today = date.today()
    eq_usage_df['date_modified'] = today

    # 02 - Clean Up & Format Import Data
    #eq_usage_df['job_no'] = eq_usage_df['job_no'].astype(str)
    #eq_usage_df['cost_code_no'] = eq_usage_df['cost_code_no'].astype(str).str.replace(' ', '')
    #eq_usage_df['equipment_no'] = eq_usage_df['equipment_no'].astype(str).str.replace(' ', '')
    for col in ['job_no', 'cost_code_no', 'equipment_no']:
        eq_usage_df[col] = eq_usage_df[col].astype(str).str.replace(' ', '').apply(sanitize_sql_input)
    eq_usage_df['date_booked'] = pd.to_datetime(eq_usage_df['date_booked']).dt.date
    eq_usage_df = eq_usage_df.drop(columns=['date_modified'], errors='ignore')

    # 03 - Query Transaction Numbers that Exist in the DB
    transaction_df_raw = pd.read_sql('SELECT transaction_no FROM eq_usage', con=gine)
    transaction_list = transaction_df_raw['transaction_no'].unique()
    
    # 05 - Remove import_df Rows with Existing Transaction Numbers
    eq_usage_df = eq_usage_df[~eq_usage_df['transaction_no'].isin(transaction_list)]
    eq_usage_df.to_excel('eq_import.xlsx', index=False)
    
    # 06 - Add New Transactions to Database
    if not eq_usage_df.empty:
        eq_usage_df.to_sql('eq_usage', gine, if_exists='append', index=False)
        print(f"Successfully inserted {len(eq_usage_df)} new records into the database.")
        update_import_timestamp()
    else:
        print("No new records to insert into the database.")
    
    return len(eq_usage_df)