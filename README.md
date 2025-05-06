# Gregori Equipment Management System (GEMS)

The **Gregori Equipment Management System (GEMS)** is a secure, web-based tool built for **Gregori Construction Inc.** to streamline management of their heavy equipment fleet. It enables efficient **importing, querying, and reporting** of equipment usage data while offering built-in support for **utilization tracking**, **Excel import/export**, and **role-based access control**.

---

## 🚀 Features

- Secure login and session management (admin/user roles)
- Excel-based equipment usage data import
- Utilization/Revenue calculator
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

## 📦 Virtual Environment Setup

Install Python 3.8+ and create a virtual environment (recommended).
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
DB_NAME=gregori
USER_DB_NAME=users

SECRET_KEY=your_secret_key (You can randomly generate this using python or just type a random series of numbers/letters)
```

---

---

## 📦 Database Setup

Install Version 8.0.42 of MySQL Workbench, create a new database, and import ONLY the "finalschema.sql" file located in the "Schema" folder.

---

## 🖥️ How to Run Locally

```bash
# Activate your virtual environment if you haven't
flask run
```

Then visit:  
**http://localhost:5000**

---

## 🗃 Database Tables

- `users`: login credentials
- `equip`: stores full equipment info
- `eq_usage`: equipment usage data
- `equip_calc`: includes the internal rate and a few other things that "equip" doesn't
- `eq_category`: equipment categories
- `import_timestamp`: logs of import events and timing