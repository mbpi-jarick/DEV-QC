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