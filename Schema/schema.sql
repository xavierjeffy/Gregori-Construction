CREATE TABLE IF NOT EXISTS "users" (
	"id"	INTEGER NOT NULL UNIQUE,
	"email"	TEXT UNIQUE,
	"username"	TEXT UNIQUE,
	"first_name"	TEXT,
	"last_name"	TEXT,
	"hashed_password"	TEXT,
	PRIMARY KEY("id" AUTO_INCREMENT)
);

CREATE TABLE category (
	cat_id TEXT, 
	cat_desc TEXT, 
	eq_category_no TEXT, 
	description TEXT
);
CREATE TABLE IF NOT EXISTS "eq_usage" (
	"id"	INTEGER NOT NULL UNIQUE,
	"equipment_no"	TEXT,
	"transaction_no"	INTEGER,
	"date_booked"	DATETIME,
	"job_no"	TEXT,
	"equipment_units"	NUMERIC,
	"cost_code_no"	TEXT,
	"date_modified"	DATETIME,
	PRIMARY KEY("id" AUTO_INCREMENT)
);
CREATE TABLE IF NOT EXISTS "eq_category" (
	"eq_category_no"	VARCHAR NOT NULL,
	"description"	VARCHAR,
	"date_modified"	DATETIME,
	PRIMARY KEY("eq_category_no")
);
CREATE INDEX "ix_eq_category_cat_id" ON "eq_category" (
	"eq_category_no"
);
CREATE TABLE IF NOT EXISTS "equip" (
	"equipment_no"	VARCHAR NOT NULL,
	"description"	VARCHAR,
	"serial_number"	VARCHAR,
	"model_year"	INTEGER,
	"eq_category_no"	VARCHAR,
	"purchase_price"	NUMERIC,
	"default_hourly_rate"	NUMERIC,
	"rate_idle_syst"	NUMERIC,
	"rate_down_syst"	NUMERIC,
	"rate_oper_calc"	NUMERIC,
	"rate_idle_calc"	NUMERIC,
	"rate_down_calc"	NUMERIC,
	"purchase_date"	DATETIME,
	"date_modified"	DATETIME,
	PRIMARY KEY("equipment_no")
);
CREATE INDEX "ix_equip_eq_no" ON "equip" (
	"equipment_no"
);

CREATE TABLE import_timestamp (
    id INT AUTO_INCREMENT PRIMARY KEY,
    last_import TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);