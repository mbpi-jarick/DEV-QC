import sys
import psycopg2
import select
import pandas as pd
from sqlalchemy import create_engine, text
from PyQt6.QtCore import QObject, QThread, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import QApplication, QMessageBox
from config import DB_CONFIG

# Global Engine Instance
engine = None


def get_engine():
    global engine
    if engine is None:
        try:
            db_url = f"postgresql+psycopg2://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['dbname']}"
            engine = create_engine(db_url, pool_pre_ping=True)
        except Exception as e:
            print(f"FATAL: Could not create database engine. Error: {e}")
    return engine


def initialize_database():
    print("Initializing database schema...")
    global engine
    engine = get_engine()
    if not engine:
        sys.exit(1)

    try:
        with engine.connect() as connection:
            with connection.begin() as transaction:
                commands = [
                    "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, qc_access BOOLEAN DEFAULT FALSE);",
                    "CREATE TABLE IF NOT EXISTS legacy_customers (customer_id TEXT PRIMARY KEY, customer_name TEXT NOT NULL UNIQUE, address1 TEXT, address2 TEXT, tin TEXT, last_synced_on TIMESTAMP WITH TIME ZONE);",
                    "CREATE TABLE IF NOT EXISTS legacy_production (lot_number TEXT PRIMARY KEY, prod_code TEXT, customer_name TEXT, formula_id TEXT, operator TEXT, supervisor TEXT, last_synced_on TIMESTAMP WITH TIME ZONE);",
                    "CREATE INDEX IF NOT EXISTS idx_legacy_production_lot_number ON legacy_production (lot_number);",
                    "CREATE TABLE IF NOT EXISTS quality_control (id SERIAL PRIMARY KEY, lot_number TEXT, product_code TEXT, customer TEXT, status TEXT, remarks TEXT, action TEXT, original_lot TEXT, evaluated_by TEXT, evaluated_on TIMESTAMP, encoded_on TIMESTAMP, updated_by TEXT, updated_on TIMESTAMP, time_endorsed TIMESTAMP, qc_type TEXT, formula_id TEXT, status_changed BOOLEAN DEFAULT FALSE, is_active BOOLEAN DEFAULT TRUE, previous_version_id INTEGER NULL);",
                    "CREATE TABLE IF NOT EXISTS quality_control_tbl2 (id INTEGER, lot_number TEXT, evaluation_date TIMESTAMP, original_lot TEXT, status TEXT, product_code TEXT, qc_type TEXT, formula_id TEXT, date_endorsed TIMESTAMP, encoded_on TIMESTAMP);",
                    "CREATE TABLE IF NOT EXISTS returns (return_id SERIAL PRIMARY KEY, lot_number TEXT, quantity NUMERIC, product_code TEXT, customer TEXT, formula_id TEXT, remarks TEXT, return_date DATE, origin_lot TEXT, edited BOOLEAN DEFAULT FALSE, last_edited TIMESTAMP);",
                    "CREATE TABLE IF NOT EXISTS qc_logs (log_time TIMESTAMP, action_type TEXT, qc_id INTEGER, lot_number TEXT, customer TEXT, product_code TEXT, status TEXT, remarks TEXT);",
                    "CREATE TABLE IF NOT EXISTS special_holidays (holiday_date DATE PRIMARY KEY, description TEXT NOT NULL);",
                    """
                    CREATE TABLE IF NOT EXISTS qc_audit_trail (
                        id SERIAL PRIMARY KEY,
                        timestamp TIMESTAMP WITHOUT TIME ZONE DEFAULT (NOW() AT TIME ZONE 'UTC'),
                        username TEXT NOT NULL,
                        action_type TEXT NOT NULL,
                        details TEXT,
                        hostname TEXT
                    );
                    """,
                    "CREATE TABLE IF NOT EXISTS wip_issuance (id SERIAL PRIMARY KEY, qc_id INTEGER REFERENCES quality_control(id), lot_number TEXT, issuance_date TIMESTAMP NOT NULL, issued_by TEXT, notes TEXT);",
                    """
                    CREATE TABLE IF NOT EXISTS qc_sample_endorsements (
                        id SERIAL PRIMARY KEY,
                        reference_no TEXT UNIQUE NOT NULL,
                        category TEXT NOT NULL,
                        production_date DATE,
                        production_endorsed_datetime TIMESTAMP WITH TIME ZONE,
                        product_code TEXT,
                        lot_number TEXT,
                        endorsed_by TEXT,
                        qa_acknowledged_by TEXT,
                        qa_acknowledged_datetime TIMESTAMP WITH TIME ZONE,
                        encoded_by TEXT,
                        encoded_on TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                    """,
                    """
                    CREATE TABLE IF NOT EXISTS corrective_action_reports (
                        id SERIAL PRIMARY KEY,
                        wip_number TEXT UNIQUE NOT NULL,
                        report_date DATE,
                        qc_signature TEXT,
                        description TEXT,
                        customer TEXT,
                        lot_number TEXT,
                        product_code TEXT,
                        problem_analysis TEXT,
                        corrective_action_summary TEXT,
                        target_date DATE,
                        responsible_person TEXT,
                        encoded_by TEXT,
                        encoded_on TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                    """,
                    """
                    CREATE TABLE IF NOT EXISTS car_materials (
                        id SERIAL PRIMARY KEY,
                        car_id INTEGER NOT NULL REFERENCES corrective_action_reports(id) ON DELETE CASCADE,
                        rm_code TEXT,
                        percentage NUMERIC(10, 5)
                    );
                    """,
                    """
                    CREATE TABLE IF NOT EXISTS app_notifications (
                        id SERIAL PRIMARY KEY,
                        recipient_username TEXT NOT NULL,
                        message TEXT NOT NULL,
                        is_read BOOLEAN DEFAULT FALSE,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        related_qc_id INTEGER NULL
                    );
                    """
                ]
                for command in commands:
                    connection.execute(text(command))

                # Check for columns and add if missing (Schema migration)
                def column_exists(table_name, column_name):
                    query = text("""
                        SELECT EXISTS (
                            SELECT 1
                            FROM information_schema.columns
                            WHERE table_name = :table AND column_name = :column
                        );
                    """)
                    return connection.execute(query, {"table": table_name, "column": column_name}).scalar()

                if column_exists('qc_audit_trail', 'workstation') and not column_exists('qc_audit_trail', 'hostname'):
                    connection.execute(text("ALTER TABLE qc_audit_trail RENAME COLUMN workstation TO hostname;"))

                if not column_exists('qc_audit_trail', 'ip_address'):
                    connection.execute(text("ALTER TABLE qc_audit_trail ADD COLUMN IF NOT EXISTS ip_address TEXT;"))

                if not column_exists('qc_audit_trail', 'mac_address'):
                    connection.execute(text("ALTER TABLE qc_audit_trail ADD COLUMN IF NOT EXISTS mac_address TEXT;"))

                connection.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS role TEXT DEFAULT 'Editor';"))
                connection.execute(text("UPDATE users SET role = 'Admin' WHERE username = 'admin';"))

                connection.execute(
                    text("ALTER TABLE quality_control ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;"))
                connection.execute(
                    text("ALTER TABLE quality_control ADD COLUMN IF NOT EXISTS previous_version_id INTEGER NULL;"))
                connection.execute(text("ALTER TABLE quality_control ADD COLUMN IF NOT EXISTS operator TEXT;"))
                connection.execute(text("ALTER TABLE quality_control ADD COLUMN IF NOT EXISTS supervisor TEXT;"))
                connection.execute(text("ALTER TABLE quality_control ADD COLUMN IF NOT EXISTS bag_no TEXT;"))
                connection.execute(text("ALTER TABLE quality_control ADD COLUMN IF NOT EXISTS internal_lot TEXT;"))
                connection.execute(text("ALTER TABLE quality_control_tbl2 ADD COLUMN IF NOT EXISTS bag_no TEXT;"))
                connection.execute(text("ALTER TABLE quality_control_tbl2 ADD COLUMN IF NOT EXISTS internal_lot TEXT;"))
                connection.execute(text("ALTER TABLE returns ADD COLUMN IF NOT EXISTS replacement_dr_date DATE;"))
                connection.execute(text(
                    "ALTER TABLE qc_sample_endorsements ADD COLUMN IF NOT EXISTS production_endorsed_datetime TIMESTAMP WITH TIME ZONE;"))

                # Initial Data
                users_to_add = {"admin": "itadmin", "Chelsea": "pass", "Linzy Jam": "pass"}
                user_insert_query = text(
                    "INSERT INTO users (username, password, qc_access) VALUES (:user, :pwd, TRUE) ON CONFLICT (username) DO NOTHING;")
                for user, pwd in users_to_add.items():
                    connection.execute(user_insert_query, {"user": user, "pwd": pwd})

                connection.execute(text(
                    "INSERT INTO special_holidays (holiday_date, description) VALUES ('2024-12-24', 'Special Non-Working Day') ON CONFLICT (holiday_date) DO NOTHING;"))
                connection.execute(text(
                    "SELECT setval('quality_control_id_seq', COALESCE((SELECT MAX(id) FROM quality_control), 1));"))

                transaction.commit()
        print("Database initialized successfully.")
    except Exception as e:
        if "relation \"quality_control_id_seq\" does not exist" in str(e):
            print("Warning: 'quality_control_id_seq' not found, likely first run.")
        else:
            print(f"Database initialization failed: {e}")
            app = QApplication.instance() or QApplication(sys.argv)
            if app:
                QMessageBox.critical(None, "Database Initialization Error", f"Error: {e}")
            sys.exit(1)


class DatabaseWorker(QObject):
    finished = pyqtSignal()
    error = pyqtSignal(str)
    result = pyqtSignal(object)

    def __init__(self, db_engine, query, params=None):
        super().__init__()
        self.engine = db_engine
        self.query = query
        self.params = params or {}

    @pyqtSlot()
    def run(self):
        try:
            with self.engine.connect() as connection:
                df = pd.read_sql(self.query, connection, params=self.params)
            self.result.emit(df)
        except Exception as e:
            self.error.emit(str(e))
        finally:
            self.finished.emit()


class NotificationListener(QThread):
    notification_received = pyqtSignal(str)

    def __init__(self, db_config, parent=None):
        super().__init__(parent)
        self.db_config = db_config
        self.is_running = True

    def run(self):
        conn = None
        while self.is_running:
            try:
                conn = psycopg2.connect(
                    dbname=self.db_config['dbname'],
                    user=self.db_config['user'],
                    password=self.db_config['password'],
                    host=self.db_config['host'],
                    port=self.db_config['port']
                )
                conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)

                with conn.cursor() as curs:
                    curs.execute("LISTEN qc_actions;")
                    print("Notification listener started on channel 'qc_actions'.")

                while self.is_running:
                    if select.select([conn], [], [], 5) == ([], [], []):
                        continue

                    conn.poll()
                    while conn.notifies:
                        notification = conn.notifies.pop(0)
                        # print(f"Received notification: {notification.payload}")
                        self.notification_received.emit(notification.payload)

            except psycopg2.Error as e:
                print(f"Notification listener connection error: {e}. Reconnecting in 10 seconds...")
                if conn: conn.close()
                self.sleep(10)
            except Exception as e:
                print(f"An unexpected error occurred in the notification listener: {e}")
                self.sleep(10)

        if conn:
            conn.close()

    def stop(self):
        self.is_running = False