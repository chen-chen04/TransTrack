from dotenv import load_dotenv
import os
import sys
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QMessageBox,
)
from PyQt5.QtGui import QPixmap, QFont, QIcon
from PyQt5.QtCore import Qt, QTimer
import psycopg2
from Register_Page import Register_Page
from main_window import MainWindow

load_dotenv()


class Login_Page(QWidget):
    def __init__(self):
        super().__init__()
        self.current_admin_id = None  # Store the logged-in admin ID
        self.setWindowTitle("Log in")
        self.setFixedSize(900, 500)
        self.setStyleSheet("background-color: #fceecf;")
        self.setWindowIcon(QIcon(self.resource_path("Images/transtrack_logo2.png")))
        self.initUI()

    def resource_path(self, relative_path):
        """ Get absolute path to resource, works for dev and for PyInstaller's onefile mode """
        try:
            # PyInstaller creates a temp folder and stores path in _MEIPASS
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")

        path = os.path.join(base_path, relative_path)

        # Debugging
        print(f"Resource lookup: {relative_path} -> {path}")

        return path

    def initUI(self):
        main_layout = QHBoxLayout(self)

        # Left-side image
        image_label = QLabel()
        image_path = self.resource_path("Images/finalPic.png")

        # Debug output
        print(f"Attempting to load image from: {image_path}")
        print(f"Image exists: {os.path.exists(image_path)}")

        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            pixmap = pixmap.scaledToWidth(500, Qt.SmoothTransformation)
            image_label.setPixmap(pixmap)
        else:
            error_msg = f"Image not found at:\n{image_path}"
            print(error_msg)
            image_label.setText(error_msg)
            image_label.setStyleSheet("font-size: 16px; color: red;")

        image_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(image_label, 1)

        # Right-side layout
        right_layout = QVBoxLayout()
        right_layout.setAlignment(Qt.AlignCenter)

        # Card Frame
        form_card = QFrame()
        form_card.setFixedWidth(380)
        form_card.setStyleSheet("""
            QFrame {
                background-color: #FAEBC8;
                border: 3px solid #06213F;
                border-radius: 25px;
            }
        """)

        form_layout = QVBoxLayout()
        form_layout.setSpacing(15)
        form_layout.setContentsMargins(30, 40, 30, 40)

        # Title
        title = QLabel("Login")
        title.setFont(QFont("Georgia", 28, QFont.Bold))
        title.setStyleSheet("color: #b93131; border: none;")
        title.setAlignment(Qt.AlignCenter)
        form_layout.addWidget(title)

        # Username
        username_label = QLabel("Username:")
        username_label.setFont(QFont("Georgia", 14, QFont.Bold))
        username_label.setStyleSheet("color: #0b2545; border: none;")
        self.txt_username = QLineEdit()
        self.txt_username.setPlaceholderText("Enter your username")
        self.txt_username.setStyleSheet("""
            QLineEdit {
                padding: 10px;
                border: 2px solid #0b2545;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
        """)
        form_layout.addWidget(username_label)
        form_layout.addWidget(self.txt_username)

        # Password
        password_label = QLabel("Password:")
        password_label.setFont(QFont("Georgia", 14, QFont.Bold))
        password_label.setStyleSheet("color: #0b2545; border: none;")
        self.txt_password = QLineEdit()
        self.txt_password.setPlaceholderText("Enter your password")
        self.txt_password.setEchoMode(QLineEdit.Password)
        self.txt_password.setStyleSheet("""
                    QLineEdit {
                        padding: 10px;
                        border: 2px solid #0b2545;
                        border-radius: 8px;
                        font-size: 14px;
                        background-color: white;
                    }
                """)

        self.txt_username.returnPressed.connect(self.login_user)
        form_layout.addWidget(password_label)
        form_layout.addWidget(self.txt_password)

        # Login Button
        btn_login = QPushButton("Login")
        btn_login.setCursor(Qt.PointingHandCursor)
        btn_login.setStyleSheet("""
            QPushButton {
                background-color: #0b2545;
                color: white;
                padding: 12px;
                border-radius: 10px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1e3c67;
            }
        """)
        btn_login.clicked.connect(self.login_user)
        form_layout.addWidget(btn_login)

        # Register Button
        btn_register = QPushButton("Register")
        btn_register.setCursor(Qt.PointingHandCursor)
        btn_register.setStyleSheet("""
            QPushButton {
                background-color: #b93131;
                color: white;
                padding: 12px;
                border-radius: 10px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #a12a2a;
            }
        """)
        btn_register.clicked.connect(self.register_page)
        form_layout.addWidget(btn_register)

        form_card.setLayout(form_layout)
        right_layout.addWidget(form_card)
        main_layout.addLayout(right_layout, 1)

    def connect_to_db(self):
        """Connect to the PostgreSQL database using environment variables."""
        try:
            conn = psycopg2.connect(
                dbname=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD"),
                host=os.getenv("DB_HOST"),
                port=os.getenv("DB_PORT")
            )
            return conn
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to connect to the database: {e}")
            return None

    def verify_login(self, username, password):
        """Simplified login verification - checks plain text password"""
        conn = self.connect_to_db()
        if not conn:
            return False, "Database connection failed"

        try:
            cursor = conn.cursor()

            # Check if username and password match
            cursor.execute("SELECT ADMIN_ID FROM ADMIN WHERE ADMIN_USERNAME = %s AND ADMIN_PASSWORD = %s",
                           (username, password))
            result = cursor.fetchone()

            if result:
                self.current_admin_id = result[0]  # Store the admin_id
                print(f'Admin ID: {self.current_admin_id}')
                return True, "Login successful"
            else:
                return False, "Invalid username or password"

        except Exception as e:
            return False, f"Database error: {str(e)}"
        finally:
            if conn:
                conn.close()

    # Button Functionalities

    def login_user(self):
        """Handle login button click."""
        username = self.txt_username.text()
        password = self.txt_password.text()

        if not username or not password:
            QMessageBox.warning(self, "Error", "Please enter both username and password")
            return

        success, message = self.verify_login(username, password)
        if success:
            QMessageBox.information(self, "Success", message)
            self.main_window = MainWindow(self.current_admin_id)  # Pass admin_id
            self.main_window.show()
            self.hide()
        else:
            QMessageBox.warning(self, "Error", message)

    def register_page(self):
        self.register_page = Register_Page()
        self.register_page.show()
        self.hide()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    login_page = Login_Page()
    login_page.show()
    sys.exit(app.exec_())