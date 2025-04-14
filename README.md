# Gregori Equipment Management System (GEMS)

The **Gregori Equipment Management System (GEMS)** is a secure, web-based tool built for **Gregori Construction Inc.** to streamline management of their heavy equipment fleet. It enables efficient **importing, querying, and reporting** of equipment usage data while offering built-in support for **utilization tracking**, **Excel import/export**, and **role-based access control**.

---

## 🚀 Features

- Secure login and session management (admin/user roles)
- Excel-based equipment usage data import
- Utilization calculator with date filtering
- Data querying with advanced filters
- Export results to Excel
- Custom error handling and flash messaging
- Supports internal use via local network deployment

---

## 🛠 Tech Stack

- **Backend:** Python, Flask, Flask-Login
- **Frontend:** Jinja2, HTML/CSS, JavaScript (Bootstrap)
- **Database:** MySQL
- **Utilities:** Pandas, OpenPyXL, SQLAlchemy
- **Security:** Password hashing, parameterized SQL queries, role-based access
- **Deployment:** Run locally first — deployment details to be updated when ready

---

## 📦 Requirements

Install Python 3.8+ and create a virtual environment (recommended).

Install dependencies:

```bash
pip install -r requirements.txt
```

Sample `requirements.txt`:

```txt
Flask==3.1.0
Flask-Login==0.6.3
mysql-connector-python==8.3.0
pandas==2.2.2
SQLAlchemy==2.0.29
sqlparse==0.4.4
python-dotenv==1.0.1
openpyxl==3.1.2
Werkzeug==3.0.1
```

---

## 📦 Virtual Environment Setup

For an isolated Python environment, follow these steps:

1. **Create the virtual environment**:  
   Open your terminal, navigate to your project directory, and run:
   ```bash
   python -m venv venv
   ```

2. **Activate the virtual environment**:
   - **On Windows:**
     ```bash
     venv\Scripts\activate
     ```
   - **On macOS and Linux:**
     ```bash
     source venv/bin/activate
     ```

3. **Install the dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

Your project will now use the isolated Python environment, helping keep dependencies clean and separate.

---

## 🔐 Environment Configuration

Create a `.env` file in your project root with the following:

```env
DB_HOST=localhost
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=gregori_db
SECRET_KEY=your_flask_secret
```

---

## 🖥️ How to Run Locally

```bash
# Activate your virtual environment if you haven't
flask run
```

Then visit:  
**http://localhost:5000**

You should see the GEMS login screen.

---

## 👥 User Roles

- **Admin**
  - Import Excel files
  - Add new users
  - Calculate utilization
  - Export reports
- **User**
  - Query equipment data
  - Use filters and utilization tools
  - Export reports

---

## 📂 Functionality Overview

### 🔑 Login / Logout
- Secure login using hashed passwords
- Role-based redirection
- Flash messages for invalid attempts

### 📤 Import Equipment Data (Admins Only)
- Upload `.xlsx` file from the UI
- Backend validation checks for formatting
- Flash errors for malformed input or duplicates

### 📊 Utilization Calculator
- Select equipment/category
- Set date range
- See:
  - Hours booked
  - Revenue
  - Utilization %

### 📁 Export
- Click “Export” after generating reports
- Data downloaded as `.xlsx` file
- Includes calculated utilization and revenue

### 🔍 View Data
- Filter by equipment number and date range
- View data in table with sortable headers

---

## 🧪 Error Handling

| Scenario | Message | Action |
|---------|---------|--------|
| Wrong login | `Invalid email or password` | Re-enter credentials |
| Password mismatch | `Passwords do not match!` | Re-enter matching passwords |
| Invalid file format | `Invalid file format` | Check Excel file formatting |
| Export with bad date | `Invalid date format for export` | Use `YYYY-MM-DD` |
| Reverse date range | `Start date cannot be after end date` | Adjust dates |

---

## 🗃 Database Tables

- `users`: login credentials and roles
- `equip`: stores full equipment info (serial number, category, etc.)
- `equip_usage`: booking data
- `equip_calc`: calculated utilization
- `eq_category`: equipment categories
- `import_timestamp`: logs of import events and timing

All queries are parameterized for security.

---

## 🧱 Architecture Overview

- **Layered Architecture**: Presentation → Business Logic → Data Access
- **Frontend**: Dynamic HTML rendered with Flask templates
- **Backend**: Route handling, validations, and data calculations
- **Database**: MySQL with indices and normalization for performance

---

## 🛡️ Security

- Passwords are hashed using `hashlib`
- SQL injection is prevented via parameterized queries
- Admin-only views are protected by `@login_required` decorators and role checks
- Sessions are managed using `Flask-Login`

---

## 🧰 Troubleshooting

| Issue | Possible Cause | Solution |
|-------|----------------|----------|
| App won’t start | Missing env vars | Check `.env` file |
| Can't log in | DB not connected | Check MySQL credentials |
| Data import fails | Bad Excel formatting | Refer to example format |
| Utilization not calculating | No data | Make sure relevant data exists for selected period |
| Export fails | Wrong date format | Use YYYY-MM-DD |

---

## 📝 Example Excel Format (for Import)

| equipment_no | date_booked | hours_booked | internal_rate |
|--------------|-------------|---------------|----------------|
| E10          | 2024-01-04  | 8             | 120            |

Make sure date format is `YYYY-MM-DD`.

---

## 📞 Support

If you encounter an issue, check the logs and this README first.  
Still stuck? Reach out to the project maintainer, IT admin at Gregori Construction, or utilize AI.
