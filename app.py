from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import hashlib
import os
from dotenv import load_dotenv
from addUser import insert_user
from importFile import eq_usage_import
from importFile import eq_usage_file_check
from werkzeug.utils import secure_filename

app = Flask(__name__)

load_dotenv()

# MySQL Database Configuration
db_config = {
    'host': os.getenv('DB_HOST'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME'),
    'auth_plugin': 'mysql_native_password',  # Use this to avoid SSL errors
    'use_pure': True,
    'ssl_ca': ''  # Disable SSL explicitly
}

app.secret_key = os.getenv('SECRET_KEY', "DEFAULT_KEY")

# Connect to MySQL
# Function to get database connection
def get_db_connection(db_name=None):
    db_config = {
        'host': os.getenv('DB_HOST'),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
        'database': db_name or os.getenv('DB_NAME')  # Default to main DB
    }
    return mysql.connector.connect(**db_config)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)  # Redirect here if @login_required fails

# Mock User class (replace this with a real user lookup from your database)
class User(UserMixin): # with flask you must have an id for logins so thats why this is here
    def __init__(self, user_id, email):
        self.id = user_id
        self.email = email

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
    user_data = cursor.fetchone()
    conn.close()

    if user_data:
        return User(user_data['user_id'], user_data['email'])
    
    return None

#Table dictionary so readable names appear in the template
Tablenamemap = { 
    "eq_usage": "equipment usage",
    "eq_category":"equipment category",
}
@app.route('/')
def home():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES;")
    tables = [table[0] for table in cursor.fetchall()]

        # Fetch last import timestamp
    cursor.execute("SELECT last_import FROM import_timestamp LIMIT 1;")
    last_import = cursor.fetchone()
    last_import_time = last_import_time = last_import[0] if last_import else "No imports yet."

    conn.close()
    return render_template("index.html", tables=tables, user=current_user, lit=last_import_time)

@app.route('/view_table', methods=['GET'])
def view_table():
    table_name = request.args.get("table")
    if not table_name:
        return "No table selected", 400
    
    #Info
    table_display_name = Tablenamemap.get(table_name, table_name) #Uses normal table name if not found in map

    # Pagination settings
    page = request.args.get("page", 1, type=int)
    rows_per_page = 25
    offset = (page - 1) * rows_per_page

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get total row count
    cursor.execute(f"SELECT COUNT(*) as total FROM `{table_name}`")
    total_rows = cursor.fetchone()['total']
    total_pages = (total_rows // rows_per_page) + (1 if total_rows % rows_per_page > 0 else 0)

    # Fetch paginated rows
    try:
        cursor.execute(f"SELECT * FROM `{table_name}` LIMIT %s OFFSET %s", (rows_per_page, offset))
        data = cursor.fetchall()
        columns = cursor.column_names
    except mysql.connector.Error as err:
        conn.close()
        return f"Error: {err}", 400

    conn.close()
    return render_template(
        "table.html", 
        table_name=table_name,
        table_display_name = table_display_name,
        data=data, 
        columns=columns, 
        user=current_user,
        page=page,
        total_pages=total_pages
    )

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        # Connect to the USER database instead of default DB
        conn = get_db_connection(os.getenv('USER_DB_NAME'))
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user_data = cursor.fetchone()

        
        conn.close()  

        if user_data:
            input_hashed = hashlib.sha256((password + user_data['salt']).encode("utf-8")).hexdigest()

            if input_hashed == user_data['hash_password']:
                user = User(user_data['user_id'], user_data['email'])
                login_user(user)
                flash('Login successful!', 'success')
                return redirect(url_for('home'))

        flash('Invalid email or password', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully', 'success')
    return redirect(url_for('home'))

#Route for adding user
@app.route('/addUser', methods=['GET', 'POST'])
def register_user():
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        password = request.form['password']
        
        # Call the insert_user function from addUser.py
        insert_user(email, first_name, last_name, password)
        
        flash("User added successfully!", "success")

    return render_template('addUser.html')  # Form to add a new user

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection(os.getenv('USER_DB_NAME'))  # ✅ Use user database
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
    user_data = cursor.fetchone()
    conn.close()

    if user_data:
        return User(user_data['user_id'], user_data['email'])

    return None


UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)  # Ensure the folder exists

@app.route('/import_xlsx', methods=['POST'])
def import_xlsx():
    if 'file' not in request.files:
        flash('No file part', 'danger')
        return redirect(url_for('home'))
    
    file = request.files['file']
    if file.filename == '':
        flash('No selected file', 'danger')
        return redirect(url_for('home'))

    if file and file.filename.endswith('.xlsx'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Check if file format is correct
        check = eq_usage_file_check(filepath)
        if check != "OK":
            os.remove(filepath)
            flash('Invalid file format', 'danger')
            return redirect(url_for('home'))
        
        # Import data
        rows_inserted = eq_usage_import(filepath)
        flash(f'Successfully imported {rows_inserted} new records!', 'success')
    else:
        flash('Invalid file type. Please upload a .xlsx file.', 'danger')

    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
