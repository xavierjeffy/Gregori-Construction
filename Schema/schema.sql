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

CREATE TABLE equip_calc (
    sort_order_no INT,
    second_sort_no INT,
    sort_order_group_title VARCHAR(255),
    company_no INT,
    transaction_no INT,
    line_no INT,
    equipment_no VARCHAR(50),
    equipment_description VARCHAR(255),
    date_booked DATE,
    job_no INT,
    phase_no INT,
    cost_code_no VARCHAR(50),
    cost_class_no INT,
    equipment_units DECIMAL(10,2),
    equipment_unit_type VARCHAR(10),
    equipment_rate DECIMAL(10,2),
    equipment_amount DECIMAL(10,2)
);