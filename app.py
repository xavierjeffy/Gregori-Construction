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

    # Checking if input matches an exact equipment number
    exact_match_query = """SELECT DISTINCT equipment_no FROM eq_usage WHERE equipment_no = %s"""
    cursor.execute(exact_match_query, (equipment_no,))  # Fixed tuple syntax
    exact_match = cursor.fetchone()

    if exact_match:
        search_pattern = equipment_no
    else:
        search_pattern = f"{equipment_no}%"  # Prefix search

    # Query the database to get the total usage
    query = """
    SELECT equipment_no, SUM(equipment_units) AS total_usage
    FROM eq_usage
    WHERE equipment_no LIKE %s
    AND date_booked BETWEEN %s AND %s
    GROUP BY equipment_no
    """

    # Execute the query with proper parameters
    cursor.execute(query, (search_pattern, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
    results = cursor.fetchall()

    utilization_data = {}  # Dictionary to store utilization data

    for row in results:
        if "equipment_no" not in row or "total_usage" not in row:
            print(f"Missing expected keys in row: {row}")
            continue  # Skip this row if the expected keys are missing
            
        eq_no = row["equipment_no"]
        total_usage = row["total_usage"] if row["total_usage"] else 0

        # Calculate workdays as before
        days_diff = (end_date - start_date).days + 1
        num_weeks = days_diff // 7
        remaining_days = days_diff % 7
        workdays = num_weeks * 4
        start_weekday = start_date.weekday()

        for i in range(remaining_days):
            day = (start_weekday + i) % 7
            if day < 4:  # Monday (0) to Thursday (3) are workdays
                workdays += 1

        total_available_hours = workdays * 10
        utilization_percentage = (total_usage / total_available_hours) * 100 if total_available_hours > 0 else 0
        utilization_percentage = round(utilization_percentage)

        print(f"Processing equipment {eq_no}: {total_usage} hours used out of {total_available_hours} available, {utilization_percentage}%")

        # Store the results in the dictionary
        utilization_data[eq_no] = {
            "utilization_percentage": utilization_percentage,
            "total_usage": total_usage,
            "total_available_hours": total_available_hours
        }

    cursor.close()
    conn.close()
    return utilization_data


@app.route('/equipment_utilization')  # bugs- when i pull all D's it calculates dump trucks into that. It also doesnt have correct description
def equipment_utilization():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Getting equipment list for dropdown
    cursor.execute("SELECT eq_category_no, description FROM eq_category")
    equipment_list = cursor.fetchall()

    # Define special cases with correct prefixes
    special_cases = {
        "TRAIL": "TR",  # Trailers -> TR
        "DTRK": "DT"    # Dump Trucks -> DT
    }

    formatted_equipment_list = []
    equipment_descriptions = {}

    for eq in equipment_list:
        eq_name = eq['eq_category_no']
        eq_description = eq['description']

        # Determine the correct value prefix
        eq_value = next((value for key, value in special_cases.items() if eq_name.startswith(key)), eq_name[:1])

        # Append correctly formatted entry
        formatted_equipment_list.append({'value': eq_value, 'display': eq_description})
        
        # Store descriptions using the same key used for lookup
        equipment_descriptions[eq_value] = eq_description


    # Get query parameters
    equipment_no_str = request.args.get('equipment_no', '')
    start_date_str = request.args.get('start_date', default=datetime.now().strftime('%Y-%m-%d'))
    end_date_str = request.args.get('end_date', default=datetime.now().strftime('%Y-%m-%d'))

    # Get the view mode parameter
    aggregate_view = request.args.get('view_mode') == 'aggregate'
    
    equipment_nos = [eq.strip().upper() for eq in equipment_no_str.split(',')] if equipment_no_str else []
    print(f"Equipment: {equipment_nos}, Start: {start_date_str}, End: {end_date_str}, Aggregate View: {aggregate_view}")
    
    # Initialize dictionaries for template
    equipment_utilizations = {}
    total_usage_map = {}
    total_hours_map = {}
    
    if not equipment_nos:
        conn.close()
        return render_template('utilization.html',
                           equipment_no="",
                           start_date=start_date_str,
                           end_date=end_date_str,
                           equipment_list=formatted_equipment_list,
                           equipment_utilizations=equipment_utilizations,
                           total_usage=total_usage_map,
                           total_available_hours=total_hours_map,
                           equipment_descriptions=equipment_descriptions,
                           aggregate_view=aggregate_view,
                           user=current_user,
                           lit=getImportTime())

    # Parse dates
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    except ValueError:
        conn.close()
        flash("Invalid date format.", "danger")
        return redirect(url_for('equipment_utilization'))
    
    if start_date > end_date:
        conn.close()
        flash("Error: Start date cannot be after end date.", "danger")
        return redirect(url_for('equipment_utilization'))
    
    try:
        for eq_no in equipment_nos:
            description = equipment_descriptions.get(eq_no, "No description available")

            if aggregate_view:
                # For aggregate view, get all equipment numbers that start with the prefix
                cursor.execute("SELECT DISTINCT equipment_no FROM eq_usage WHERE equipment_no LIKE %s AND date_booked BETWEEN %s AND %s",
                            (f"{eq_no}%", start_date_str, end_date_str))
                prefix_results = cursor.fetchall()
                
                if not prefix_results:
                    continue  # No results found with this prefix
                
                total_usage_hours = 0
                total_available_hours = 0
                
                for row in prefix_results:
                    eq_prefix = row['equipment_no']
                    utilization_data = calculate_utilization(eq_prefix, start_date, end_date)
                    
                    for _, eq_info in utilization_data.items():
                        total_usage_hours += eq_info["total_usage"]
                        total_available_hours += eq_info["total_available_hours"]
                
                aggregate_percentage = (total_usage_hours / total_available_hours) * 100 if total_available_hours > 0 else 0
                
                # Store the aggregate data
                equipment_utilizations[eq_no] = {
                    'utilization': aggregate_percentage,
                    'description': description
                }
                total_usage_map[eq_no] = total_usage_hours
                total_hours_map[eq_no] = total_available_hours
            else:
                # First, check if the equipment number exists for an exact match
                cursor.execute("SELECT COUNT(*) as count FROM eq_usage WHERE equipment_no = %s AND date_booked BETWEEN %s AND %s",
                            (eq_no, start_date_str, end_date_str))
                equipment_count = cursor.fetchone()['count']
                
                if equipment_count > 0:
                    utilization_data = calculate_utilization(eq_no, start_date, end_date)
                    
                    for eq_key, eq_info in utilization_data.items():
                        equipment_utilizations[eq_key] = {
                            'utilization': eq_info["utilization_percentage"],
                            'description': description
                        }
                        total_usage_map[eq_key] = eq_info["total_usage"]
                        total_hours_map[eq_key] = eq_info["total_available_hours"]
                else:
                    cursor.execute("SELECT DISTINCT equipment_no FROM eq_usage WHERE equipment_no LIKE %s AND date_booked BETWEEN %s AND %s",
                                (f"{eq_no}%", start_date_str, end_date_str))
                    prefix_results = cursor.fetchall()
                    
                    for row in prefix_results:
                        eq_prefix = row['equipment_no']
                        utilization_data = calculate_utilization(eq_prefix, start_date, end_date)
                        
                        for eq_key, eq_info in utilization_data.items():
                            equipment_utilizations[eq_key] = {
                                'utilization': eq_info["utilization_percentage"],
                                'description': description
                            }
                            total_usage_map[eq_key] = eq_info["total_usage"]
                            total_hours_map[eq_key] = eq_info["total_available_hours"]
    
    except Exception as e:
        conn.close()
        print(f"Error in equipment utilization: {str(e)}")  # Detailed logging
        flash(f"Error processing equipment utilization: {str(e)}", "danger")
        return redirect(url_for('equipment_utilization'))
    finally:
        conn.close()
    
    return render_template('utilization.html',
                           equipment_no=equipment_no_str,
                           start_date=start_date_str,
                           end_date=end_date_str,
                           equipment_list=formatted_equipment_list,
                           equipment_utilizations=equipment_utilizations,
                           total_usage=total_usage_map,
                           total_available_hours=total_hours_map,
                           equipment_descriptions=equipment_descriptions,
                           aggregate_view=aggregate_view,
                           user=current_user,
                           lit=getImportTime())


if __name__ == '__main__':
    app.run(debug=True)