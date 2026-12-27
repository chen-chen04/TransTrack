
from dotenv import load_dotenv
import os
import re
import sys
import psycopg2
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QFrame, QMessageBox, QComboBox, QFormLayout
)
from PyQt5.QtGui import QPixmap, QFont, QIcon
from PyQt5.QtCore import Qt

load_dotenv()


class Register_Page(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Register")
        self.setWindowIcon(QIcon(self.resource_path("Images/transtrack_logo2.png")))
        self.setFixedSize(1000, 650)
        self.setStyleSheet("background-color: #fceecf; font-family: 'Georgia';")
        self.initUI()

    def resource_path(self, relative_path):
        """ Get absolute path to resource, works for dev and for PyInstaller's onefile mode """
        try:
            # PyInstaller creates a temp folder and stores path in _MEIPASS
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")

        path = os.path.join(base_path, relative_path)

        # Debugging line (remove after testing)
        print(f"Resource lookup: {relative_path} -> {path}")

        return path

    def initUI(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(30)

        # Left-side image
        image_label = QLabel()
        image_path = self.resource_path("Images/finalPic.png")

        # Debug output
        print(f"Attempting to load image from: {image_path}")
        print(f"Image exists: {os.path.exists(image_path)}")

        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            pixmap = pixmap.scaledToWidth(380, Qt.SmoothTransformation)
            image_label.setPixmap(pixmap)
        else:
            error_msg = f"Image not found at:\n{image_path}"
            print(error_msg)
            image_label.setText(error_msg)
            image_label.setStyleSheet("font-size: 16px; color: red;")

        image_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(image_label, 1)

        # Right Form Section
        form_frame = QFrame()
        form_frame.setFixedWidth(500)
        form_frame.setStyleSheet("""
            QFrame {
                background-color: #FAEBC8;
                border: 3px solid #06213F;
                border-radius: 25px;
            }
        """)
        outer_layout = QVBoxLayout(form_frame)
        outer_layout.setContentsMargins(40, 30, 40, 30)
        outer_layout.setSpacing(12)

        title = QLabel("REGISTER")
        title.setFont(QFont("Georgia", 24, QFont.Bold))
        title.setStyleSheet("color: #b93131; border: none;")
        title.setAlignment(Qt.AlignCenter)
        outer_layout.addWidget(title)

        form_layout = QFormLayout()
        form_layout.setLabelAlignment(Qt.AlignLeft)
        form_layout.setFormAlignment(Qt.AlignTop)
        form_layout.setHorizontalSpacing(10)
        form_layout.setVerticalSpacing(8)

        label_style = "color: #0b2545; font-size: 14px; font-weight: bold; border: none;"
        input_style = """
            QLineEdit, QComboBox {
                background-color: white;
                border: 2px solid #0b2545;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 13px;
                min-height: 28px;
            }
        """

        # Fields
        self.txt_fname = QLineEdit()
        self.txt_lname = QLineEdit()
        self.txt_email = QLineEdit()
        self.txt_email.setPlaceholderText("exampleemail@gmail.com")
        self.txt_username = QLineEdit()

        self.txt_password = QLineEdit()
        self.txt_password.setEchoMode(QLineEdit.Password)
        self.txt_password.setPlaceholderText("Min 8 chars with uppercase, lowercase, number")

        self.txt_confirm = QLineEdit()
        self.txt_confirm.setEchoMode(QLineEdit.Password)
        self.txt_confirm.setPlaceholderText("Min 8 chars with uppercase, lowercase, number")

        self.combo_admin_type = QComboBox()
        self.combo_admin_type.addItems(["Day Shift", "Night Shift"])

        inputs = [
            ("First Name", self.txt_fname),
            ("Last Name", self.txt_lname),
            ("Email", self.txt_email),
            ("Username", self.txt_username),
            ("Password", self.txt_password),
            ("Re-enter Password", self.txt_confirm),
            ("Admin Type", self.combo_admin_type)
        ]

        for label_text, widget in inputs:
            label = QLabel(label_text + ":")
            label.setStyleSheet(label_style)
            widget.setStyleSheet(input_style)
            form_layout.addRow(label, widget)

        outer_layout.addLayout(form_layout)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_register = QPushButton("REGISTER")
        btn_register.setFixedSize(150, 40)
        btn_register.setStyleSheet("""
            QPushButton {
                background-color: #0b2545;
                color: white;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #1e3c67; }
        """)
        btn_register.clicked.connect(self.register_user)

        btn_back = QPushButton("BACK TO LOGIN")
        btn_back.setFixedSize(150, 40)
        btn_back.setStyleSheet("""
            QPushButton {
                background-color: #b93131;
                color: white;
                border-radius: 6px;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #a12a2a; }
        """)
        btn_back.clicked.connect(self.back_to_login_page)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_register)
        btn_layout.addWidget(btn_back)
        btn_layout.addStretch()

        outer_layout.addSpacing(10)
        outer_layout.addLayout(btn_layout)

        main_layout.addWidget(form_frame)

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


    #Button Functionalities


    def register_user(self):
        """Register a new user in the database with full admin details."""
        fname = self.txt_fname.text().strip().title()
        lname = self.txt_lname.text().strip().title()
        email = self.txt_email.text().strip()
        username = self.txt_username.text().strip()
        password = self.txt_password.text().strip()
        reentered_password = self.txt_confirm.text().strip()  # Assuming you added a line edit for re-entering the password
        admin_type = self.combo_admin_type.currentText()

        # Check if all fields are filled
        if not all([fname, lname, email, username, password, reentered_password, admin_type]):
            QMessageBox.warning(self, "Input Error", "Please fill in all the fields.")
            return

        # Check if the passwords match
        if password != reentered_password:
            QMessageBox.warning(self, "Input Error", "Passwords do not match.")
            return

        # Check if the password is strong
        password_regex = r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{6,}$'  # Minimum length 6, with at least one lowercase, one uppercase, and one number
        if not re.match(password_regex, password):
            QMessageBox.warning(self, "Input Error", "Password must contain at least one uppercase letter, one lowercase letter, and one number.")
            return

        # Check if the email is valid
        if '@' not in email or '.' not in email:
            QMessageBox.warning(self, "Input Error", "Please enter a valid email address.")
            return

        conn = self.connect_to_db()
        if conn:
            try:
                cursor = conn.cursor()

                # Check if the username or email already exists
                cursor.execute("SELECT 1 FROM ADMIN WHERE ADMIN_USERNAME = %s OR ADMIN_EMAIL = %s", (username, email))
                if cursor.fetchone():
                    QMessageBox.warning(self, "Input Error", "Username or email already exists.")
                    return

                # Insert the new admin into the database
                cursor.execute("""
                    INSERT INTO ADMIN (
                        ADMIN_FNAME,
                        ADMIN_LNAME,
                        ADMIN_EMAIL,
                        ADMIN_USERNAME,
                        ADMIN_PASSWORD,
                        ADMIN_TYPE
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (fname, lname, email, username, password, admin_type))

                conn.commit()

                # Only show success message if the registration was successful
                QMessageBox.information(self, "Success", "Admin registered successfully!")

                # Redirect to login page
                from Login_Page import Login_Page
                self.login_page = Login_Page()
                self.login_page.show()
                self.close()

            except Exception as e:
                # If there's any error (including unique constraint violation), handle it
                QMessageBox.critical(self, "Database Error", f"Failed to register admin: {e}")

            finally:
                cursor.close()
                conn.close()

    def back_to_login_page(self):
        from Login_Page import Login_Page
        self.Login_page = Login_Page()
        self.Login_page.show()
        self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    register_page = Register_Page()
    register_page.show()
    sys.exit(app.exec_())