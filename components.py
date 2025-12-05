import os
from datetime import datetime
from PyQt6 import QtWidgets, QtGui, QtCore
from PyQt6.QtCore import Qt, pyqtSignal, QDate, QDateTime
from PyQt6.QtGui import QColor, QDoubleValidator
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit, QCheckBox, 
                             QDialogButtonBox, QLabel, QDateTimeEdit, QTextEdit, 
                             QGroupBox, QHBoxLayout, QListWidget, QListWidgetItem, 
                             QPushButton, QComboBox, QDateEdit, QMessageBox, QTableWidget, 
                             QTableWidgetItem, QAbstractItemView, QHeaderView, QApplication)
import pandas as pd
from sqlalchemy import text

# Delegate for Table Styling
class FailedRowDelegate(QtWidgets.QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.failed_brush = QtGui.QBrush(QtGui.QColor("#C55"))
        self.failed_text_pen = QtGui.QPen(Qt.GlobalColor.white)
        self.default_text_pen = QtGui.QPen(Qt.GlobalColor.black)

    def paint(self, painter, option, index):
        status_index = index.siblingAtColumn(6)
        is_failed = str(status_index.data()).strip().lower() == 'failed' if status_index.data() else False

        if option.state & QtWidgets.QStyle.StateFlag.State_Selected:
            super().paint(painter, option, index)
            return

        if is_failed:
            painter.save()
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            rect = option.rect.adjusted(0, 0, 0, 0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self.failed_brush)
            painter.drawRect(rect)
            painter.restore()

        painter.save()
        text = index.data(Qt.ItemDataRole.DisplayRole)
        alignment = index.data(Qt.ItemDataRole.TextAlignmentRole)
        if alignment is None:
            alignment = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft

        if is_failed:
            painter.setPen(self.failed_text_pen)
        else:
            painter.setPen(self.default_text_pen)

        text_rect = option.rect.adjusted(5, 0, -5, 0)
        painter.drawText(text_rect, int(alignment), text)
        painter.restore()

# Dialog Classes
class UserDialog(QDialog):
    def __init__(self, username=None, qc_access=True, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edit User" if username else "Add User")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.username_edit = QLineEdit(username)
        if username:
            self.username_edit.setReadOnly(True)

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setPlaceholderText("Leave blank to keep current password" if username else "Required")

        self.qc_access_check = QCheckBox("Has QC Access")
        self.qc_access_check.setChecked(qc_access)

        form_layout.addRow("Username:", self.username_edit)
        form_layout.addRow("Password:", self.password_edit)
        form_layout.addRow(self.qc_access_check)

        layout.addLayout(form_layout)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def get_data(self):
        return {
            "username": self.username_edit.text(),
            "password": self.password_edit.text(),
            "qc_access": self.qc_access_check.isChecked()
        }

class WipIssuanceDialog(QtWidgets.QDialog):
    def __init__(self, qc_id, lot_number, username, parent=None):
        super().__init__(parent)
        self.qc_id = qc_id
        self.lot_number = lot_number
        self.username = username
        self.setWindowTitle("Issue Lot to WIP")
        self.setModal(True)
        self.setMinimumWidth(400)
        self.setupUi()

    def setupUi(self):
        main_layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        self.lot_label = QLabel(f"<b>{self.lot_number}</b>")

        self.issuance_date_edit = QDateTimeEdit(QDateTime.currentDateTime())
        self.issuance_date_edit.setCalendarPopup(True)
        self.issuance_date_edit.setDisplayFormat("yyyy-MM-dd HH:mm")

        self.issued_by_edit = QLineEdit(self.username)
        self.issued_by_edit.setReadOnly(True)

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Optional notes about the issuance...")
        self.notes_edit.setFixedHeight(80)

        form_layout.addRow("Lot Number:", self.lot_label)
        form_layout.addRow("Issuance Date/Time:", self.issuance_date_edit)
        form_layout.addRow("Issued By:", self.issued_by_edit)
        form_layout.addRow("Notes:", self.notes_edit)

        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )

        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)

        main_layout.addLayout(form_layout)
        main_layout.addWidget(button_box)

    def get_data(self):
        return {
            "qc_id": self.qc_id,
            "lot_number": self.lot_number,
            "issuance_date": self.issuance_date_edit.dateTime().toPyDateTime(),
            "issued_by": self.issued_by_edit.text(),
            "notes": self.notes_edit.toPlainText()
        }

class ReportGeneratorDialog(QDialog):
    statusUpdate = pyqtSignal(str, int)

    def __init__(self, db_engine, parent=None):
        super().__init__(parent)
        self.engine = db_engine
        self.setWindowTitle("Custom Report Generator")
        self.setMinimumSize(600, 500)
        self.setModal(True)

        self.AVAILABLE_COLUMNS = {
            'qc.id': 'QC Record ID', 'qc.lot_number': 'Lot Number', 'qc.bag_no': 'Bag Number',
            'qc.internal_lot': 'Internal Lot', 'qc.customer': 'Customer', 'qc.product_code': 'Product Code',
            'qc.formula_id': 'Formula ID', 'qc.status': 'Status', 'qc.qc_type': 'QC Type',
            'qc.original_lot': 'Original Lot', 'qc.remarks': 'Remarks', 'qc.action': 'Action Taken',
            'qc.evaluated_by': 'Evaluated By', 'qc.evaluated_on': 'Evaluated On',
            'qc.time_endorsed': 'Time Endorsed', 'qc.encoded_on': 'Encoded On', 'qc.operator': 'Operator',
            'qc.supervisor': 'Supervisor', 'qc.is_active': 'Is Active Record',
        }

        self.setupUi()

    def setupUi(self):
        layout = QVBoxLayout(self)

        column_group = QGroupBox("1. Select Columns to Include")
        column_layout = QVBoxLayout(column_group)
        self.column_list_widget = QListWidget()
        for db_col, friendly_name in self.AVAILABLE_COLUMNS.items():
            item = QListWidgetItem(friendly_name)
            item.setData(Qt.ItemDataRole.UserRole, db_col)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.column_list_widget.addItem(item)

        col_button_layout = QHBoxLayout()
        select_all_btn, deselect_all_btn = QPushButton("Select All"), QPushButton("Deselect All")
        select_all_btn.clicked.connect(self.select_all_columns)
        deselect_all_btn.clicked.connect(self.deselect_all_columns)
        col_button_layout.addWidget(select_all_btn)
        col_button_layout.addWidget(deselect_all_btn)
        col_button_layout.addStretch()

        column_layout.addWidget(self.column_list_widget)
        column_layout.addLayout(col_button_layout)

        filter_group = QGroupBox("2. Apply Filters (Optional)")
        filter_layout = QFormLayout(filter_group)
        self.date_filter_from, self.date_filter_to = QDateEdit(QDate.currentDate().addMonths(-1)), QDateEdit(
            QDate.currentDate())
        self.status_filter_combo = QComboBox()
        self.status_filter_combo.addItems(["Any Status", "Passed", "Failed"])
        self.search_bar = QLineEdit(placeholderText="Filter by Lot, Customer, Code...")

        date_hbox = QHBoxLayout()
        date_hbox.addWidget(self.date_filter_from)
        date_hbox.addWidget(QLabel(" to "))
        date_hbox.addWidget(self.date_filter_to)
        filter_layout.addRow("Date Range:", date_hbox)
        filter_layout.addRow("Status:", self.status_filter_combo)
        filter_layout.addRow("Search Term:", self.search_bar)

        sort_format_group = QGroupBox("3. Define Sorting and Output")
        sort_format_layout = QFormLayout(sort_format_group)
        self.sort_by_combo, self.sort_order_combo, self.output_format_combo = QComboBox(), QComboBox(), QComboBox()
        self.sort_order_combo.addItems(["Ascending", "Descending"])
        self.output_format_combo.addItems(["Excel (*.xlsx)", "CSV (*.csv)"])

        sort_format_layout.addRow("Sort By:", self.sort_by_combo)
        sort_format_layout.addRow("Sort Order:", self.sort_order_combo)
        sort_format_layout.addRow("Output Format:", self.output_format_combo)

        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.button(QDialogButtonBox.StandardButton.Ok).setText("Generate Report")
        button_box.accepted.connect(self.generate_report)
        button_box.rejected.connect(self.reject)

        layout.addWidget(column_group)
        layout.addWidget(filter_group)
        layout.addWidget(sort_format_group)
        layout.addWidget(button_box)

        self.column_list_widget.itemChanged.connect(self.update_sort_options)
        self.update_sort_options()

    def update_sort_options(self):
        current_sort = self.sort_by_combo.currentText()
        self.sort_by_combo.clear()
        self.sort_by_combo.addItem("Default (Newest First)")
        for i in range(self.column_list_widget.count()):
            item = self.column_list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                self.sort_by_combo.addItem(item.text())

        if self.sort_by_combo.findText(current_sort) != -1:
            self.sort_by_combo.setCurrentText(current_sort)

    def select_all_columns(self):
        for i in range(self.column_list_widget.count()): self.column_list_widget.item(i).setCheckState(
            Qt.CheckState.Checked)

    def deselect_all_columns(self):
        for i in range(self.column_list_widget.count()): self.column_list_widget.item(i).setCheckState(
            Qt.CheckState.Unchecked)

    def generate_report(self):
        try:
            selected_columns_map = {}
            for i in range(self.column_list_widget.count()):
                item = self.column_list_widget.item(i)
                if item.checkState() == Qt.CheckState.Checked:
                    selected_columns_map[item.text()] = item.data(Qt.ItemDataRole.UserRole)

            if not selected_columns_map:
                QMessageBox.warning(self, "Selection Error",
                                    "Please select at least one column to include in the report.")
                return

            columns_sql = ", ".join(selected_columns_map.values())
            query = f"SELECT {columns_sql} FROM quality_control qc"

            conditions = []
            params = {}

            conditions.append("qc.encoded_on BETWEEN :date_from AND :date_to")
            params['date_from'] = self.date_filter_from.date().toPyDate()
            params['date_to'] = self.date_filter_to.date().addDays(1).toPyDate()

            status = self.status_filter_combo.currentText()
            if status != "Any Status":
                conditions.append("qc.status = :status")
                params['status'] = status

            search_term = self.search_bar.text().strip()
            if search_term:
                conditions.append(
                    "(qc.lot_number ILIKE :term OR qc.customer ILIKE :term OR qc.product_code ILIKE :term)")
                params['term'] = f'%{search_term}%'

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            sort_col_friendly = self.sort_by_combo.currentText()
            sort_col_db = selected_columns_map.get(sort_col_friendly)
            if sort_col_db:
                sort_order = "DESC" if self.sort_order_combo.currentText() == "Descending" else "ASC"
                query += f" ORDER BY {sort_col_db} {sort_order}"
            else:
                query += " ORDER BY qc.id DESC"

            file_format = self.output_format_combo.currentText()
            ext = '.xlsx' if 'xlsx' in file_format else '.csv'
            default_filename = f"Custom_Report_{datetime.now():%Y%m%d_%H%M%S}{ext}"
            path, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save Custom Report", default_filename,
                                                            f"{file_format};;All Files (*)")

            if not path:
                return

            self.statusUpdate.emit("Generating custom report, please wait...", 0)
            QApplication.processEvents()

            df = pd.read_sql(text(query), self.engine, params=params)
            reverse_rename_dict = {v.split('.')[-1] if '.' in v else v: k for k, v in selected_columns_map.items()}
            df.columns = [col.split('.')[-1] for col in df.columns]
            df.rename(columns=reverse_rename_dict, inplace=True)

            if "Excel" in file_format:
                df.to_excel(path, index=False)
            else:
                df.to_csv(path, index=False)

            self.statusUpdate.emit(f"Custom report saved to {os.path.basename(path)}", 7000)
            QMessageBox.information(self, "Success",
                                    f"Your custom report has been generated and saved successfully.\n\nPath: {path}")
            self.accept()

        except Exception as e:
            QMessageBox.critical(self, "Report Generation Error", f"An error occurred: {e}")

class CarMaterialDialog(QDialog):
    def __init__(self, parent=None, rm_code=None, percentage=None):
        super().__init__(parent)
        self.setWindowTitle("Edit Material" if rm_code else "Add Material")
        self.setMinimumWidth(350)

        layout = QVBoxLayout(self)
        form_layout = QFormLayout()

        self.rm_code_edit = QLineEdit(rm_code)
        self.percentage_edit = QLineEdit(str(percentage) if percentage is not None else "")
        self.percentage_edit.setValidator(QDoubleValidator(0.0, 100.0, 5))

        form_layout.addRow("RM Code:", self.rm_code_edit)
        form_layout.addRow("Percentage (%):", self.percentage_edit)
        layout.addLayout(form_layout)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_data(self):
        rm_code = self.rm_code_edit.text().strip()
        percentage = self.percentage_edit.text().strip()
        if not rm_code or not percentage:
            return None
        return {"rm_code": rm_code, "percentage": percentage}

class NotificationsDialog(QDialog):
    def __init__(self, username, db_engine, parent=None):
        super().__init__(parent)
        self.username = username
        self.engine = db_engine
        self.setWindowTitle(f"Notifications for {self.username}")
        self.setMinimumSize(600, 400)

        layout = QVBoxLayout(self)

        self.notification_list = QListWidget()
        self.notification_list.setWordWrap(True)
        layout.addWidget(self.notification_list)

        button_layout = QHBoxLayout()
        self.mark_read_btn = QPushButton("Mark Selected as Read")
        self.mark_all_read_btn = QPushButton("Mark All as Read")
        self.close_btn = QPushButton("Close")

        button_layout.addWidget(self.mark_read_btn)
        button_layout.addWidget(self.mark_all_read_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.close_btn)
        layout.addLayout(button_layout)

        self.mark_read_btn.clicked.connect(self.mark_selected_as_read)
        self.mark_all_read_btn.clicked.connect(self.mark_all_as_read)
        self.close_btn.clicked.connect(self.accept)

        self.load_notifications()

    def load_notifications(self):
        self.notification_list.clear()
        try:
            with self.engine.connect() as connection:
                query = text("""
                    SELECT id, message, is_read, created_at 
                    FROM app_notifications 
                    WHERE recipient_username = :user 
                    ORDER BY created_at DESC
                """)
                results = connection.execute(query, {"user": self.username}).mappings().fetchall()

            for row in results:
                item_text = f"[{row['created_at'].strftime('%Y-%m-%d %H:%M')}]\n{row['message']}"
                list_item = QtWidgets.QListWidgetItem(item_text)
                list_item.setData(Qt.ItemDataRole.UserRole, row['id'])

                if not row['is_read']:
                    font = list_item.font()
                    font.setBold(True)
                    list_item.setFont(font)
                    list_item.setBackground(QColor("#E8F8F5"))

                self.notification_list.addItem(list_item)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load notifications: {e}")

    def _mark_as_read_in_db(self, notification_ids):
        if not notification_ids: return False
        try:
            with self.engine.connect() as connection:
                with connection.begin() as transaction:
                    query = text("UPDATE app_notifications SET is_read = TRUE WHERE id = ANY(:ids)")
                    connection.execute(query, {"ids": notification_ids})
                    transaction.commit()
            return True
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Could not mark notifications as read: {e}")
            return False

    def mark_selected_as_read(self):
        selected_items = self.notification_list.selectedItems()
        if not selected_items: return
        ids_to_mark = [item.data(Qt.ItemDataRole.UserRole) for item in selected_items]
        if self._mark_as_read_in_db(ids_to_mark):
            self.load_notifications()

    def mark_all_as_read(self):
        ids_to_mark = []
        for i in range(self.notification_list.count()):
            item = self.notification_list.item(i)
            ids_to_mark.append(item.data(Qt.ItemDataRole.UserRole))
        if self._mark_as_read_in_db(ids_to_mark):
            self.load_notifications()

import socket
import uuid
import re
from PyQt6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QFrame, QVBoxLayout, QLabel, 
                             QLineEdit, QPushButton)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from sqlalchemy import text
from database import get_engine
from styles import AppStyles, IconProvider

class LoginWindow(QMainWindow):
    login_successful = pyqtSignal(str, object, str)

    def __init__(self):
        super().__init__()
        self.setObjectName("LoginWindow")
        self.setupUi()

    def setupUi(self):
        self.setWindowTitle("MBPI QC Application - Login")
        self.setWindowIcon(IconProvider.get_icon(IconProvider.APP_ICON, color=AppStyles.LOGIN_ICON_COLOR))
        self.resize(500, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        form_frame = QFrame(objectName="FormFrame")
        form_frame.setMaximumWidth(400)
        main_layout.addWidget(form_frame)

        layout = QVBoxLayout(form_frame)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(15)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_pixmap = IconProvider.get_pixmap(IconProvider.LOGIN_FORM_ICON, AppStyles.LOGIN_ICON_COLOR, QSize(150, 150))
        layout.addWidget(QLabel(pixmap=logo_pixmap), alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(10)

        layout.addWidget(
            QLabel("Quality Control Login", objectName="LoginTitle", alignment=Qt.AlignmentFlag.AlignCenter))

        instruction = QLabel("Use your system credentials to access the application.",
                             alignment=Qt.AlignmentFlag.AlignCenter)
        instruction.setStyleSheet("font-size: 9pt; color: #6c757d;")
        layout.addWidget(instruction)

        layout.addSpacing(20)

        self.username_widget, self.username = self._create_input_field(IconProvider.USERNAME, "Username")
        self.password_widget, self.password = self._create_input_field(IconProvider.PASSWORD, "Password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)

        layout.addWidget(self.username_widget)
        layout.addWidget(self.password_widget)
        layout.addSpacing(10)

        self.login_btn = QPushButton("Login", objectName="PrimaryButton")
        self.login_btn.setMinimumHeight(45)
        self.login_btn.setShortcut("Return")
        self.login_btn.clicked.connect(self.login)
        layout.addWidget(self.login_btn)

        self.status_label = QLabel("", objectName="StatusLabel", alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)
        layout.addStretch()

        self.setStyleSheet(AppStyles.LOGIN_STYLESHEET)

    def _create_input_field(self, icon_name, placeholder_text):
        container = QWidget(objectName="InputFrame")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(10, 0, 5, 0)
        layout.setSpacing(10)

        icon_label = QLabel()
        pixmap = IconProvider.get_pixmap(icon_name, AppStyles.LOGIN_ICON_COLOR, QSize(20, 20))
        icon_label.setPixmap(pixmap)

        line_edit = QLineEdit(placeholderText=placeholder_text)
        layout.addWidget(icon_label)
        layout.addWidget(line_edit)
        return container, line_edit

    def login(self):
        username = self.username.text()
        password_input = self.password.text()
        if not username or not password_input:
            self.status_label.setText("Username and password are required.")
            return

        self.login_btn.setEnabled(False)
        self.status_label.setText("Verifying...")

        engine = get_engine()
        if not engine:
            self.status_label.setText("Database connection failed.")
            self.login_btn.setEnabled(True)
            return

        try:
            with engine.connect() as connection:
                with connection.begin() as transaction:
                    query = text("SELECT password, qc_access, role FROM users WHERE username = :user")
                    result = connection.execute(query, {"user": username}).fetchone()

                    if result and result[0] == password_input and result[1]:
                        hostname, ip_address, mac_address = self._get_workstation_info_for_login()
                        log_query = text("""
                            INSERT INTO qc_audit_trail (timestamp, username, action_type, details, hostname, ip_address, mac_address)
                            VALUES (NOW(), :username, 'LOGIN', 'User logged in successfully.', :hostname, :ip_address, :mac_address)
                        """)
                        connection.execute(log_query, {
                            "username": username,
                            "hostname": hostname,
                            "ip_address": ip_address,
                            "mac_address": mac_address
                        })
                        transaction.commit()
                        user_role = result[2]
                        self.login_successful.emit(username, engine, user_role)
                        self.close()
                    else:
                        self.status_label.setText("Invalid credentials or no QC access.")
                        transaction.rollback()
        except Exception as e:
            self.status_label.setText("Database error.")
            print(f"Login Error: {e}")
        finally:
            self.login_btn.setEnabled(True)

    def _get_workstation_info_for_login(self):
        hostname, ip_address, mac_address = 'Unknown', 'N/A', 'N/A'
        try:
            hostname = socket.gethostname()
            ip_address = socket.gethostbyname(hostname)
        except Exception:
            pass
        try:
            mac_num = uuid.getnode()
            mac_address = ':'.join(re.findall('..', '%012x' % mac_num))
        except Exception:
            pass
        return hostname, ip_address, mac_address