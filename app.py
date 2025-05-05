from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector # to connect to mysql
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user #for flask user things
import hashlib # to hash passwords
import os # to get envs from .env file
import io
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from flask import send_file
from dotenv import load_dotenv # to load envs
from add_user import insert_user # from add user python file
from importFile import eq_usage_import # from import python file
from importFile import eq_usage_file_check
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta # for utilization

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
    "eq_usage": "Equipment usage",
    "eq_category":"Equipment category",
    "equip_calc": "Equipment calc",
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

    allowed_tables = ['eq_usage', 'eq_category', 'equip_calc', 'equip'] #Only showing the tables that matter
    cursor.execute("SHOW TABLES;")
    all_tables = [table[0] for table in cursor.fetchall()]
    tables = [t for t in all_tables if t in allowed_tables] #It'll look so clean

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

    # getting args from html form
    search_term = request.args.get("search", "").strip()
    search_start = request.args.get("start_date", "")
    search_end = request.args.get("end_date", "")

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    where_clauses = []
    values = []

    # optional search
    if search_term:
        cursor.execute(f"SHOW COLUMNS FROM `{table_name}`;")  # get all column names from the table
        columns = [col['Field'] for col in cursor.fetchall()]  # extract just the column names
        like_clauses = [f"`{col}` LIKE %s" for col in columns]  # create a like condition for each column
        where_clauses.append("(" + " OR ".join(like_clauses) + ")")  # combine like conditions with or
        values.extend([f"%{search_term}%" for _ in columns])  # add wildcard search values to the list

    # optional filtering by date
    date_columns = {
        "equip": "purchase_date"
    }

    # get the column to filter by, or default to 'date_booked'
    date_column = date_columns.get(table_name, "date_booked")

    # only apply filters if the table should have date filters
    if table_name != "eq_category":
        if search_start:
            where_clauses.append(f"`{date_column}` >= %s")# filter rows on or after the start date
            values.append(search_start)  # add start date to query values
        if search_end:
            where_clauses.append(f"`{date_column}` <= %s")
            values.append(search_end)


    # combining the where clause
    where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

    # counting the total rows
    count_sql = f"SELECT COUNT(*) as total FROM `{table_name}` {where_sql}"
    cursor.execute(count_sql, values)
    total_rows = cursor.fetchone()['total']

    # grabbing the paginated data
    data_sql = f"SELECT * FROM `{table_name}` {where_sql} LIMIT %s OFFSET %s"
    cursor.execute(data_sql, values + [rows_per_page, offset])

    data = cursor.fetchall()
    columns = cursor.column_names
    total_pages = (total_rows // rows_per_page) + (1 if total_rows % rows_per_page > 0 else 0)

    conn.close()
    return render_template(
        "table.html",
        table_name=table_name,
        table_display_name=table_display_name,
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
@app.route('/add_user', methods=['GET', 'POST'])
@login_required
def register_user():
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if password != confirm_password:
            flash("Passwords do not match!", "danger")
            return render_template('add_user.html', user=current_user, first_name=first_name, last_name=last_name, email=email)
        
        # Call the insert_user function from add_user.py
        insert_user(email, first_name, last_name, password)
        flash("User added successfully!", "success")
    
        return redirect(url_for('register_user')) # when user refreshes page the form doesnt stay and you dont get annoying for resubmission popup

    return render_template('add_user.html', user=current_user)  # Form to add a new user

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
        if rows_inserted == "SQL_INJECTION":
            os.remove(filepath)
            flash('Malicious SQL code detected, ignoring import.', 'danger')
            return redirect(url_for('home'))
        elif rows_inserted == 0:
            flash(f'No new records to import.')
        else:
            flash(f'Successfully imported {rows_inserted} new records!', 'success')
    else:
        flash('Invalid file type. Please upload a .xlsx file.', 'danger')

    return redirect(url_for('home'))


def calculate_utilization(equipment_no, start_date, end_date):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # checking if the input matches an equipment number
    cursor.execute("""SELECT DISTINCT equipment_no FROM eq_usage WHERE equipment_no = %s""", (equipment_no,))
    exact_match = cursor.fetchone()

    if exact_match:
        search_pattern = equipment_no
    else:
        search_pattern = f"{equipment_no}%"  # handle categories

    # Query total usage per equipment
    usage_query = """
    SELECT equipment_no, SUM(equipment_units) AS total_usage
    FROM eq_usage
    WHERE equipment_no LIKE %s
    AND date_booked BETWEEN %s AND %s
    GROUP BY equipment_no
    """
    cursor.execute(usage_query, (search_pattern, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
    results = cursor.fetchall()

    # Query usage by day per equipment
    daily_usage_query = """
    SELECT date_booked, SUM(equipment_units) AS daily_usage
    FROM eq_usage
    WHERE equipment_no LIKE %s
    AND date_booked BETWEEN %s AND %s
    GROUP BY date_booked
    """
    cursor.execute(daily_usage_query, (search_pattern, start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')))
    daily_usage_rows = cursor.fetchall()
    usage_by_date = {row['date_booked']: row['daily_usage'] for row in daily_usage_rows}

    utilization_data = {}

    for row in results:
        eq_no = row.get("equipment_no")
        total_usage = row.get("total_usage", 0)

        # --- Calculate workdays with weekend override ---
        workdays = 0
        current_date = start_date

        while current_date <= end_date:
            weekday = current_date.weekday()  # 0 = Mon, ..., 6 = Sun

            if weekday < 4:
                workdays += 1  # Mon–Thu always workdays
            elif usage_by_date.get(current_date, 0) > 0:
                workdays += 1  # Weekend with usage

            current_date += timedelta(days=1)

        total_available_hours = workdays * 10
        utilization_percentage = (total_usage / total_available_hours) * 100 if total_available_hours > 0 else 0
        utilization_percentage = round(utilization_percentage)

        # Get equipment description and rate
        cursor.execute("""
            SELECT equipment_description, equipment_rate
            FROM equip_calc
            WHERE equipment_no LIKE %s
            ORDER BY date_booked DESC
            LIMIT 1
        """, (f"%{eq_no}%",))
        equip_info = cursor.fetchone()
        equipment_description = equip_info["equipment_description"] if equip_info else "N/A"
        equipment_rate = float(equip_info["equipment_rate"]) if equip_info else 0

        print(f"Processing equipment {eq_no}: {total_usage} hrs used / {total_available_hours} hrs available = {utilization_percentage}%, Desc: {equipment_description}, Rate: {equipment_rate}")

        utilization_data[eq_no] = {
            "utilization_percentage": utilization_percentage,
            "total_usage": total_usage,
            "total_available_hours": total_available_hours,
            "equipment_description": equipment_description,
            "equipment_rate": equipment_rate
        }

    cursor.close()
    conn.close()
    return utilization_data



@app.route('/equipment_utilization')
def equipment_utilization():
    # getting query parameters
    equipment_no_str = request.args.get('equipment_no', '')
    start_date_str = request.args.get('start_date', default=datetime.now().strftime('%Y-%m-%d'))
    end_date_str = request.args.get('end_date', default=datetime.now().strftime('%Y-%m-%d'))
    aggregate_view = request.args.get('view_mode') == 'aggregate'
    include_inactive = request.args.get('include_inactive') == 'on'

    
    # parsing the dates 
    # also error checking
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
        if start_date > end_date:
            flash("Error: Start date cannot be after end date.", "danger")
            return redirect(url_for('equipment_utilization'))
    except ValueError:
        flash("Invalid date format.", "danger")
        return redirect(url_for('equipment_utilization'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # equipment prefixes dict
        # since there are multiple equipment that start with the same letter
        equipment_prefixes = {
            "TRAIL": "TR", # Trailers
            "DTRK": "DT", # Dump Trucks
            "PW" : "PW", # Pressure Washers
        }
        
        # getting equipment categories for dropdown search bar
        cursor.execute("SELECT eq_category_no, description FROM eq_category")
        equipment_list = cursor.fetchall()
        
        # processing the equipment list
        formatted_equipment_list = []
        equipment_descriptions = {}
        
        for eq in equipment_list:
            eq_name = eq['eq_category_no']
            eq_description = eq['description']
            
            # getting the prefix (use special case or first letter)
            prefix = next((value for key, value in equipment_prefixes.items() 
                         if eq_name.startswith(key)), eq_name[:1])
                
            formatted_equipment_list.append({'value': prefix, 'display': eq_description})
            equipment_descriptions[prefix] = eq_description
    
        
        # sorting through selected equipment
        equipment_nos = [eq.strip().upper() for eq in equipment_no_str.split(',')] if equipment_no_str else []
        equipment_utilizations = {}
        total_usage_map = {}
        total_hours_map = {}
        
        # if no equipment was selected, just render the template
        # if you dont have this it will infinitely redirect and crash this page
        if not equipment_nos:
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
                               include_inactive=include_inactive,
                               user=current_user,
                               lit=getImportTime())
        
        # Before your loop over equipment_nos, get all inactive equipment
        cursor.execute("SELECT equipment_no FROM equip WHERE active = 0")
        inactive_equipment = {row['equipment_no'] for row in cursor.fetchall()}
        print("INACTIVE", inactive_equipment)
        
        for eq_no in equipment_nos:
            description = equipment_descriptions.get(eq_no, "No description available")

            # find equipment that matches the prefix
            # using regex to make sure DT's dont get pulled/calcualted with D's
            # ^ makes sure it starts with eq_no
            # $ makes sure it ends there (exact match)
            # [0-9] allows numbers but blocks additional letters like T or R
            cursor.execute("""
                SELECT DISTINCT eu.equipment_no
                FROM eq_usage eu
                JOIN equip e ON eu.equipment_no = e.equipment_no
                WHERE eu.equipment_no REGEXP CONCAT('^', %s, '($|[0-9])')
                AND eu.date_booked BETWEEN %s AND %s
                AND (%s OR e.active = 1)
                ORDER BY eu.equipment_no
            """, (eq_no, start_date_str, end_date_str, include_inactive))

            
            matched_equipment = cursor.fetchall()
                    
            if not matched_equipment:
                continue
                
            if aggregate_view: # sum up all matching equipment usage
                total_usage = 0
                total_available = 0
                total_equipment_count = 0
                
                for item in matched_equipment:
                    eq_item = item['equipment_no']

                    utilization_data = calculate_utilization(eq_item, start_date, end_date)
                    
                    total_usage += utilization_data[eq_item]["total_usage"]
                    total_available += utilization_data[eq_item]["total_available_hours"]
                    total_equipment_count += 1
                
                # calculating aggregate utilization
                utilization_pct = (total_usage / total_available * 100) if total_available > 0 else 0
                
                equipment_utilizations[eq_no] = {
                    'utilization': utilization_pct,
                    'description': description,
                    'rate' : "N/A"
                }
                total_usage_map[eq_no] = total_usage
                total_hours_map[eq_no] = total_available
                
            else: # individual view 
                  # calculating each equipment separately
                for item in matched_equipment:
                    eq_item = item['equipment_no']
                    utilization_data = calculate_utilization(eq_item, start_date, end_date)
                    
                    equipment_utilizations[eq_item] = {
                        'utilization': utilization_data[eq_item]["utilization_percentage"],
                        'description': utilization_data[eq_item]["equipment_description"],
                        'rate': utilization_data[eq_item]["equipment_rate"]
                    }
                    total_usage_map[eq_item] = utilization_data[eq_item]["total_usage"]
                    total_hours_map[eq_item] = utilization_data[eq_item]["total_available_hours"]
        
    except Exception as e:
        #print(f"Error in equipment utilization: {str(e)}")
        flash(f"Error processing equipment utilization: {str(e)}", "danger")
        return redirect(url_for('equipment_utilization'))
    
    finally:
        conn.close()
    
    # rendering final page after queries have been handled
    return render_template('utilization.html',
                           equipment_no=equipment_no_str,
                           start_date=start_date_str,
                           end_date=end_date_str,
                           equipment_list=formatted_equipment_list,
                           equipment_utilizations=equipment_utilizations,
                           total_usage=total_usage_map,
                           total_available_hours=total_hours_map,
                           aggregate_view=aggregate_view,
                           include_inactive=include_inactive,
                           inactive_equipment=inactive_equipment,
                           user=current_user,
                           lit=getImportTime())

@app.route('/equipment/<equipment_no>')
def equipment_stats(equipment_no): # Page to show important info of each equipment
    equipment_no = equipment_no.strip() # if there is padding at the end of an equipment number
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get description and rate from equip_calc using LIKE (in case it's partial match)
    cursor.execute("""
        SELECT equipment_description, equipment_rate
        FROM equip_calc
        WHERE equipment_no LIKE %s
        AND equipment_description IS NOT NULL AND equipment_description != ''
        ORDER BY date_booked DESC
        LIMIT 1
    """, (f"%{equipment_no}%",)) #It works now hooray!

    equip_row = cursor.fetchone()
    description = equip_row['equipment_description'] if equip_row else "No description available"

    # Get usage stats from eq_usage
    cursor.execute("""
        SELECT MIN(date_booked) AS first_use,
               MAX(date_booked) AS last_use
        FROM eq_usage
        WHERE equipment_no = %s
    """, (equipment_no,))
    usage_stats = cursor.fetchone()

    #Get active stats from main equip
    cursor.execute("""
        SELECT active
        FROM equip
        WHERE equipment_no LIKE %s
    """, (equipment_no,))
    active_row = cursor.fetchone()

    # Safely extract the boolean value
    active = bool(active_row['active']) if active_row and 'active' in active_row else False

    conn.close()

    no_data = not usage_stats or usage_stats['first_use'] is None

    return render_template('equipment_stats.html',
                           equipment_no=equipment_no,
                           description=description,
                           first_use=usage_stats['first_use'] if usage_stats else None,
                           last_use=usage_stats['last_use'] if usage_stats else None,
                           user=current_user,
                           lit=getImportTime(),
                           no_data=no_data,
                           active=active)

@app.route('/equipment/<equipment_no>/toggle', methods=['POST']) #Equipment activation/deactivation functionality
def toggle_equipment_status(equipment_no):
    equipment_no = equipment_no.strip().upper()
    conn = get_db_connection()
    cursor = conn.cursor()

    # Flip the value of active
    cursor.execute("""
        UPDATE equip
        SET active = NOT active
        WHERE equipment_no = %s
    """, (equipment_no,))
    
    conn.commit()
    conn.close()

    return redirect(url_for('equipment_stats', equipment_no=equipment_no))

@app.route('/export_utilization', methods=['POST'])
def export_utilization():
    equipment_no_str = request.form.get('equipment_no', '')
    start_date_str = request.form.get('start_date')
    end_date_str = request.form.get('end_date')
    aggregate_view = request.form.get('view_mode') == 'aggregate'
    include_inactive = request.form.get('include_inactive') == 'on'
    
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')
    except ValueError:
        flash("Invalid date format for export.", "danger")
        return redirect(url_for('equipment_utilization'))
    
    # parsing and cleaning the eq numbers
    equipment_nos = [eq.strip().upper() for eq in equipment_no_str.split(',')] if equipment_no_str else []
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Equipment Utilization"
    
    ws['A1'] = "Equipment Utilization Report"
    ws['A1'].font = Font(bold=True, size=14)
    ws['A2'] = f"Date Range: {start_date_str} to {end_date_str}"
    ws['A2'].font = Font(italic=True)
    
    headers = ["GCI Equipment Number", "Equipment Description", "Potential Hours", 
               "Actual Hours", "Internal Rate ($/Hour)", "Internal Revenue ($)", "Utilization (%)"]
    
    header_fill = PatternFill(start_color="4682B4", end_color="4682B4", fill_type="solid")  # blue header
    inactive_fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")  # light red fill for inactive equipment
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_num, value=header)
        cell.font = Font(bold=True, color="FFFFFF")  # white text
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # getting equipment descriptions dictionary
    cursor.execute("SELECT eq_category_no, description FROM eq_category")
    equipment_list = cursor.fetchall()
    
    equipment_prefixes = {
        "TRAIL": "TR",  # Trailers
        "DTRK": "DT",   # Dump Trucks
        "PW" : "PW",    # Pressure Washers
    }
    
    equipment_descriptions = {}
    for eq in equipment_list:
        eq_name = eq['eq_category_no']
        eq_description = eq['description']
        prefix = next((value for key, value in equipment_prefixes.items() 
                     if eq_name.startswith(key)), eq_name[:1])
        equipment_descriptions[prefix] = eq_description
    
    # gets the inactive equipment list
    cursor.execute("SELECT equipment_no FROM equip WHERE active = 0")
    inactive_equipment = {row['equipment_no'] for row in cursor.fetchall()}
    
    row_num = 5  # start after headers
    
    for eq_no in equipment_nos:
        description = equipment_descriptions.get(eq_no, "No description available")
        
        cursor.execute("""
            SELECT DISTINCT eu.equipment_no 
            FROM eq_usage eu
            JOIN equip e ON eu.equipment_no = e.equipment_no
            WHERE eu.equipment_no REGEXP CONCAT('^', %s, '($|[0-9])')
            AND eu.date_booked BETWEEN %s AND %s
            AND (%s OR e.active = 1)
        """, (eq_no, start_date_str, end_date_str, include_inactive))
        
        matched_equipment = cursor.fetchall()
        if not matched_equipment:
            continue
            
        if aggregate_view:
            total_usage = 0
            total_available = 0
            weighted_rate_sum = 0
            
            for item in matched_equipment:
                eq_item = item['equipment_no']
                utilization_data = calculate_utilization(eq_item, start_date, end_date)
                
                # converting to float to avoid type errors
                eq_total_usage = float(utilization_data[eq_item]["total_usage"])
                eq_rate = float(utilization_data[eq_item]["equipment_rate"])
                
                total_usage += eq_total_usage
                total_available += float(utilization_data[eq_item]["total_available_hours"])
                weighted_rate_sum += eq_total_usage * eq_rate
            
            # calculating aggregate stats
            utilization_pct = (total_usage / total_available * 100) if total_available > 0 else 0
            avg_rate = weighted_rate_sum / total_usage if total_usage > 0 else 0
            internal_revenue = total_usage * avg_rate
            
            # writing rows of data to the excel sheet
            ws.cell(row=row_num, column=1, value=eq_no)
            ws.cell(row=row_num, column=2, value=utilization_data[eq_item]["equipment_description"])
            ws.cell(row=row_num, column=3, value=total_available)
            ws.cell(row=row_num, column=4, value=total_usage)
            ws.cell(row=row_num, column=5, value=avg_rate)
            ws.cell(row=row_num, column=6, value=internal_revenue)
            ws.cell(row=row_num, column=7, value=f"{round(utilization_pct, 2)}%")
            
            row_num += 1
            
        else:
            # individual equipment view
            for item in matched_equipment:
                eq_item = item['equipment_no']
                utilization_data = calculate_utilization(eq_item, start_date, end_date)
                
                # converting to float to avoid type errors
                total_usage = float(utilization_data[eq_item]["total_usage"])
                total_available = float(utilization_data[eq_item]["total_available_hours"])
                equipment_rate = float(utilization_data[eq_item]["equipment_rate"])
                internal_revenue = total_usage * equipment_rate
                utilization_pct = utilization_data[eq_item]["utilization_percentage"]
                
                # writing rows of data to the excel sheet
                ws.cell(row=row_num, column=1, value=eq_item)
                ws.cell(row=row_num, column=2, value=utilization_data[eq_item]["equipment_description"])
                ws.cell(row=row_num, column=3, value=total_available)
                ws.cell(row=row_num, column=4, value=total_usage)
                ws.cell(row=row_num, column=5, value=equipment_rate)
                ws.cell(row=row_num, column=6, value=internal_revenue)
                ws.cell(row=row_num, column=7, value=f"{round(utilization_pct, 2)}%")
                
                # adds the red fill for inactive equipment rows
                if include_inactive and eq_item in inactive_equipment:
                    for col_idx in range(1, 8):
                        ws.cell(row=row_num, column=col_idx).fill = inactive_fill
                
                row_num += 1
    
    conn.close()
    
    # auto-adjusting the column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # saving to a BytesIO object
    excel_file = io.BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)
    
    # generating the filename
    current_date = datetime.now().strftime('%Y%m%d')
    filename = f"equipment_utilization_{current_date}.xlsx"
    
    return send_file(
        excel_file,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename
    )

# -----------------------------
# GLOBAL ERROR HANDLING SECTION
# -----------------------------

@app.errorhandler(500)
def internal_server_error(error):
    return render_template('error.html', message="An unexpected error occurred."), 500

@app.errorhandler(404)
def page_not_found(error):
    return render_template('error.html', message="Page not found."), 404



if __name__ == '__main__':
    app.run(debug=True)