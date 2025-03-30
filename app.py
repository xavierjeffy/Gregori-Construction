from flask import Flask, render_template, request, redirect, url_for, flash, session 
import mysql.connector # to connect to mysql
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user #for flask user things
import hashlib # to hash passwords
import os # to get envs from .env file
from dotenv import load_dotenv # to load envs
from addUser import insert_user # from add user python file
from importFile import eq_usage_import # from import python file
from importFile import eq_usage_file_check
from werkzeug.utils import secure_filename
from datetime import datetime # for utilization

app = Flask(__name__)

load_dotenv()

app.secret_key = os.getenv('SECRET_KEY', "DEFAULT_KEY")

# Connect to MySQL
# Function to get database connection
def get_db_connection(db_name=None):
    db_config = {
        'host': os.getenv('DB_HOST'),
        'user': os.getenv('DB_USER'),
        'password': os.getenv('DB_PASSWORD'),
        'database': db_name or os.getenv('DB_NAME')  # Default to main DB rather than user DB
    }
    return mysql.connector.connect(**db_config)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)  # Redirect here if @login_required fails

class User(UserMixin): # with flask you must have an id for logins so thats why this is here
    def __init__(self, user_id, email):
        self.id = user_id
        self.email = email

@login_manager.user_loader # to load users after login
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

def getImportTime():
    # Fetch last import timestamp
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT last_import FROM import_timestamp LIMIT 1;")
    last_import = cursor.fetchone()
    conn.close()

    last_import_time = last_import[0] if last_import else "No imports yet."
    return last_import_time

@app.route('/')
def home():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES;")
    tables = [table[0] for table in cursor.fetchall()]

    conn.close()
    return render_template("index.html", tables=tables, user=current_user, lit=getImportTime())

@app.route('/view_table', methods=['GET'])
def view_table():
    table_name = request.args.get("table")
    if not table_name:
        return "No table selected", 400
    
    table_display_name = Tablenamemap.get(table_name, table_name)

    page = request.args.get("page", 1, type=int)
    rows_per_page = 25
    offset = (page - 1) * rows_per_page

    search_term = request.args.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Build base query
    if search_term:
        # Get column names for dynamic search
        cursor.execute(f"SHOW COLUMNS FROM `{table_name}`;")
        columns = [col['Field'] for col in cursor.fetchall()]
        
        # Dynamically build search conditions for each column
        like_statements = " OR ".join([f"`{col}` LIKE %s" for col in columns])
        like_values = [f"%{search_term}%" for _ in columns]

        # Get total rows count for search results
        cursor.execute(
            f"SELECT COUNT(*) as total FROM `{table_name}` WHERE {like_statements}",
            like_values
        )
        total_rows = cursor.fetchone()['total']

        # Fetch paginated search results
        cursor.execute(
            f"SELECT * FROM `{table_name}` WHERE {like_statements} LIMIT %s OFFSET %s",
            like_values + [rows_per_page, offset]
        )
    else:
        # No search, just paginate normally
        cursor.execute(f"SELECT COUNT(*) as total FROM `{table_name}`")
        total_rows = cursor.fetchone()['total']
        cursor.execute(f"SELECT * FROM `{table_name}` LIMIT %s OFFSET %s", (rows_per_page, offset))

    data = cursor.fetchall()
    columns = cursor.column_names
    total_pages = (total_rows // rows_per_page) + (1 if total_rows % rows_per_page > 0 else 0)

    conn.close()
    return render_template(
        "table.html", 
        table_name=table_name,
        table_display_name = table_display_name,
        data=data, 
        columns=columns, 
        user=current_user,
        page=page,
        total_pages=total_pages,
        lit=getImportTime()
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

    return render_template('login.html', user=current_user)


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
        if rows_inserted == 0:
            flash(f'No new records to import.')
        else:
            flash(f'Successfully imported {rows_inserted} new records!', 'success')
    else:
        flash('Invalid file type. Please upload a .xlsx file.', 'danger')

    return redirect(url_for('home'))


def calculate_utilization(equipment_no, start_date, end_date):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Calculate the number of workdays between start_date and end_date (excluding weekends)
    days_diff = (end_date - start_date).days + 1
    num_weeks = days_diff // 7
    remaining_days = days_diff % 7
    
    # Calculate workdays (work days are Monday(0) through Thursday(3))
    workdays = num_weeks * 4
    
    # Handle remaining days
    start_weekday = start_date.weekday()
    for i in range(remaining_days):
        day = (start_weekday + i) % 7
        if day < 4:  # Monday through Thursday (0-3)
            workdays += 1
    
    # Calculate total available hours (10 hours per workday)
    total_available_hours = workdays * 10
    print("Total Available Hours for Utilization", total_available_hours)
    
    # Get the sum of equipment_units for the specified equipment and date range
    query = """
    SELECT SUM(equipment_units) AS total_usage
    FROM eq_usage
    WHERE equipment_no = %s
    AND date_booked BETWEEN %s AND %s
    """
    
    cursor.execute(query, (equipment_no, start_date.strftime('%Y-%m-%d'), end_date))
    result = cursor.fetchone()
    
    total_usage = result['total_usage'] if result['total_usage'] else 0
    
    # Calculate utilization percentage and round to the nearest whole number
    utilization_percentage = (total_usage / total_available_hours) * 100 if total_available_hours > 0 else 0
    utilization_percentage = round(utilization_percentage)
    
    print("Equipment Units: ", total_usage)
    
    cursor.close()
    conn.close()
    
    return utilization_percentage, total_usage, total_available_hours

@app.route('/equipment_utilization')
def equipment_utilization():
    conn = get_db_connection() # create connection
    cursor = conn.cursor(dictionary=True)
    
    # getting all equipment numbers from table for dropdown search bar
    cursor.execute("SELECT eq_category_no FROM eq_category")
    equipment_list = cursor.fetchall()

    # formatting equipment names for datalist
    # datalist is the dropdown for equipment numbers
    formatted_equipment_list = []
    for eq in equipment_list:
        eq_name = eq['eq_category_no']  # Get the equipment number string
        
        if eq_name.startswith(('TRAIL', 'DTRK')):  # add more cases if we need them
            formatted_equipment_list.append({'value': eq_name[:2], 'display': eq_name})
        else:
            formatted_equipment_list.append({'value': eq_name[:1], 'display': eq_name})
    
    # Get query parameters
    equipment_no = request.args.get('equipment_no')
    start_date_str = request.args.get('start_date', default=datetime.now().strftime('%Y-%m-%d'))
    end_date_str = request.args.get('end_date', default=datetime.now().strftime('%Y-%m-%d'))
    
    # Print parameters to console for debugging
    print(f"Equipment: {equipment_no}, Start: {start_date_str}, End: {end_date_str}")
    
    # Initialize utilization variables
    utilization = None
    equipment_utilizations = {}
    
    if not equipment_no:
        conn.close()
        return render_template('utilization.html',
                               equipment_no="",
                               start_date=start_date_str,
                               end_date=end_date_str,
                               equipment_list=formatted_equipment_list,
                               equipment_utilizations={},
                               total_usage="",
                               total_available_hours="",
                               user=current_user)
    
    # Parse dates
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    except ValueError:
        conn.close()
        return render_template('utilization.html',
                               equipment_no=equipment_no,
                               start_date=start_date_str,
                               end_date=end_date_str,
                               equipment_list=formatted_equipment_list,
                               equipment_utilizations={},
                               total_usage="",
                               total_available_hours="",
                               error="Invalid date format",
                               user=current_user)
    
    # Validate date range
    if start_date > end_date:
        conn.close()
        return render_template('utilization.html',
                               equipment_no=equipment_no,
                               start_date=start_date_str,
                               end_date=end_date_str,
                               equipment_list=formatted_equipment_list,
                               equipment_utilizations={},
                               total_usage="",
                               total_available_hours="",
                               error="Error: Start date cannot be after end date",
                               user=current_user)
    
    # Verify the equipment number exists in eq_usage table
    try:
        cursor.execute("SELECT COUNT(*) as count FROM eq_usage WHERE equipment_no = %s AND date_booked BETWEEN %s AND %s", 
                       (equipment_no, start_date_str, end_date_str))
        equipment_count = cursor.fetchone()['count']
        
        if equipment_count == 0:
            conn.close()
            return render_template('utilization.html',
                                   equipment_no=equipment_no,
                                   start_date=start_date_str,
                                   end_date=end_date_str,
                                   equipment_list=formatted_equipment_list,
                                   equipment_utilizations={},
                                   total_usage="",
                                   total_available_hours="",
                                   error=f"Error: No usage records found for equipment {equipment_no} in the given date range",
                                   user=current_user)

        # Calculate utilization for the specific equipment
        utilization, total_usage, total_available_hours = calculate_utilization(equipment_no, start_date, end_date)
        
        # Ensure the key in equipment_utilizations matches exactly
        equipment_utilizations[equipment_no] = utilization

    except Exception as e:
        print(f"Error processing equipment utilization: {e}")
        conn.close()
        return render_template('utilization.html',
                               equipment_no=equipment_no,
                               start_date=start_date_str,
                               end_date=end_date_str,
                               equipment_list=formatted_equipment_list,
                               equipment_utilizations={},
                               total_usage=total_usage,
                               total_available_hours=total_available_hours,
                               error=f"Error processing equipment utilization: {str(e)}",
                               user=current_user)
    finally:
        # Ensure connection is always closed
        conn.close()

    return render_template('utilization.html',
                           equipment_no=equipment_no,
                           start_date=start_date_str,
                           end_date=end_date_str,
                           equipment_list=formatted_equipment_list,
                           equipment_utilizations=equipment_utilizations,
                           total_usage=total_usage,
                           total_available_hours=total_available_hours,
                           user=current_user,
                           lit=getImportTime())

if __name__ == '__main__':
    app.run(debug=True)
