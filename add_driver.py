from PyQt5.QtGui import QIcon
from dotenv import load_dotenv
import os
import sys
from PyQt5.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout,
    QFileDialog, QDateEdit, QGridLayout, QSpacerItem, QSizePolicy, QFrame, QMessageBox, QApplication
)
from utils import resource_path
from PyQt5.QtCore import QDate, Qt
import psycopg2

load_dotenv()

class Add_Driver(QWidget):
    def __init__(self, switch_page_callback=None, admin_id=None):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id  # Store the admin_id
        self.file_path = None
        self.policeC_file_path = None
        self.drugC_file_path = None
        self.teamC_file_path = None
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.setWindowTitle("Add New Driver")
        self.showMaximized()  # Full screen
        self.initUI()

    def initUI(self):
        # Initialize all widgets first
        # First Name
        self.txt_first_name = QLineEdit(self)

        # Last Name
        self.txt_last_name = QLineEdit(self)

        # Middle Initial
        self.txt_middle_initial = QLineEdit(self)

        # Phone Number
        self.txt_phone_number = QLineEdit(self)

        # Driver Date Registered
        self.date_driver_registered = QDateEdit(self)
        self.date_driver_registered.setCalendarPopup(True)
        self.date_driver_registered.setDate(QDate.currentDate())
        self.date_driver_registered.setMaximumDate(QDate.currentDate())

        # Driver's License Number
        self.txt_driver_license_number = QLineEdit(self)

        # Upload buttons and status labels
        self.btn_driver_license_upload = QPushButton("Upload File", self)
        self.btn_driver_license_upload.clicked.connect(self.upload_file)
        self.lbl_status = QLabel("No file selected", self)

        self.btn_driver_policeC_upload = QPushButton("Upload File", self)
        self.btn_driver_policeC_upload.clicked.connect(self.upload_policeC_file)
        self.lbl_policeC_status = QLabel("No file selected", self)

        self.btn_driver_drugC_upload = QPushButton("Upload File", self)
        self.btn_driver_drugC_upload.clicked.connect(self.upload_drugC_file)
        self.lbl_drugC_status = QLabel("No file selected", self)

        self.btn_driver_teamC_upload = QPushButton("Upload File", self)
        self.btn_driver_teamC_upload.clicked.connect(self.upload_teamC_file)
        self.lbl_teamC_status = QLabel("No file selected", self)

        # Register and Back buttons
        self.btn_register = QPushButton("Register", self)
        self.btn_register.setStyleSheet("background-color: #2E72F6; color: white; padding: 10px 20px; font-weight: bold; border-radius: 5px;")
        self.btn_register.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.btn_register.clicked.connect(self.register_driver)

        self.btn_back = QPushButton("Back", self)
        self.btn_back.setStyleSheet("background-color: #dcdcdc; padding: 10px 20px; font-weight: bold; border-radius: 5px;")
        self.btn_back.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.btn_back.clicked.connect(self.back_to_previous_page)

        # Map widgets to self.inputs for consistency with methods
        self.inputs = {
            "first_name": self.txt_first_name,
            "last_name": self.txt_last_name,
            "middle_initial": self.txt_middle_initial,
            "phone": self.txt_phone_number,
            "date_registered": self.date_driver_registered,
            "license_no": self.txt_driver_license_number
        }

        # Main layout (vertical to stack elements top to bottom)
        main_layout = QVBoxLayout(self)

        # Add vertical stretch to center the form vertically
        main_layout.addStretch()

        # === FORM SECTION (Centered) ===
        form_layout = QVBoxLayout()

        # Form title (centered)
        title_label = QLabel("<h2>Add New Driver</h2>")
        title_label.setAlignment(Qt.AlignCenter)
        form_layout.addWidget(title_label)

        # Form card with fields
        form_card = QFrame()
        form_card.setStyleSheet("QFrame { background: white; border-radius: 15px; padding: 20px; }")
        form_card.setFixedWidth(600)  # Fixed width for better centering
        form_card_layout = QGridLayout(form_card)

        label_style = "font-size: 16px; font-weight: bold;"
        input_style = "padding: 6px; font-size: 14px; border: 1px solid #dcdcdc; border-radius: 5px;"

        # Fields
        fields = [
            ("First Name:", self.txt_first_name),
            ("Last Name:", self.txt_last_name),
            ("Middle Initial:", self.txt_middle_initial),
            ("Phone:", self.txt_phone_number),
            ("Driver Date Registered:", self.date_driver_registered),
            ("License No.:", self.txt_driver_license_number)
        ]

        for i, (label_text, widget) in enumerate(fields):
            label = QLabel(label_text)
            label.setStyleSheet(label_style)
            widget.setStyleSheet(input_style)
            form_card_layout.addWidget(label, i, 0)
            form_card_layout.addWidget(widget, i, 1)

        # Center the form card horizontally
        form_card_container = QHBoxLayout()
        form_card_container.addStretch()
        form_card_container.addWidget(form_card)
        form_card_container.addStretch()
        form_layout.addLayout(form_card_container)

        # Upload Section
        upload_card = QFrame()
        upload_card.setStyleSheet("QFrame { background: white; border-radius: 15px; padding: 20px; }")
        upload_card.setFixedWidth(600)  # Match form card width
        upload_layout = QGridLayout(upload_card)

        self.upload_labels = {
            "Driver's License": self.lbl_status,
            "Driver's Police Clearance": self.lbl_policeC_status,
            "Driver's Drug Clearance": self.lbl_drugC_status,
            "Driver's TEAM Clearance": self.lbl_teamC_status
        }

        upload_fields = [
            ("Driver's License:", self.btn_driver_license_upload, self.lbl_status),
            ("Driver's Police Clearance:", self.btn_driver_policeC_upload, self.lbl_policeC_status),
            ("Driver's Drug Clearance:", self.btn_driver_drugC_upload, self.lbl_drugC_status),
            ("Driver's TEAM Clearance:", self.btn_driver_teamC_upload, self.lbl_teamC_status)
        ]

        for i, (label_text, btn, status) in enumerate(upload_fields):
            label = QLabel(label_text)
            label.setStyleSheet(label_style)
            btn.setStyleSheet("padding: 6px; background-color: #f0f0f0; border: 1px solid #dcdcdc; border-radius: 5px;")
            status.setStyleSheet("font-size: 13px; color: #666;")
            upload_layout.addWidget(label, i, 0)
            upload_layout.addWidget(btn, i, 1)
            upload_layout.addWidget(status, i, 2)

        # Center the upload card horizontally
        upload_card_container = QHBoxLayout()
        upload_card_container.addStretch()
        upload_card_container.addWidget(upload_card)
        upload_card_container.addStretch()
        form_layout.addLayout(upload_card_container)

        # Add the form layout to the main layout
        main_layout.addLayout(form_layout)

        # === BUTTONS SECTION (Centered at Bottom) ===
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(self.btn_register)
        button_layout.addSpacing(20)  # Space between buttons
        button_layout.addWidget(self.btn_back)
        button_layout.addStretch()

        main_layout.addLayout(button_layout)

        # Add vertical stretch to push buttons to the bottom
        main_layout.addStretch()

        self.setLayout(main_layout)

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

    def upload_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a File",
            "",
            "All Files (*)"
        )
        if file_path:
            self.file_path = file_path
            self.upload_labels["Driver's License"].setText(f"Selected: {file_path.split('/')[-1]}")

    def upload_policeC_file(self):
        policeC_file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a File",
            "",
            "All Files (*)"
        )
        if policeC_file_path:
            self.policeC_file_path = policeC_file_path
            self.upload_labels["Driver's Police Clearance"].setText(f"Selected: {policeC_file_path.split('/')[-1]}")

    def upload_drugC_file(self):
        drugC_file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a File",
            "",
            "All Files (*)"
        )
        if drugC_file_path:
            self.drugC_file_path = drugC_file_path
            self.upload_labels["Driver's Drug Clearance"].setText(f"Selected: {drugC_file_path.split('/')[-1]}")

    def upload_teamC_file(self):
        teamC_file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select a File",
            "",
            "All Files (*)"
        )
        if teamC_file_path:
            self.teamC_file_path = teamC_file_path
            self.upload_labels["Driver's TEAM Clearance"].setText(f"Selected: {teamC_file_path.split('/')[-1]}")

    def format_name(self, name):
        return ' '.join(word.capitalize() for word in name.split())

    def register_driver(self):
        first_name = self.inputs["first_name"].text().strip().title()
        last_name = self.inputs["last_name"].text().strip().title()
        middle_initial = self.inputs["middle_initial"].text().strip().upper()
        phone_number = self.inputs["phone"].text().strip()
        license_number = self.inputs["license_no"].text().strip()
        registration_date = self.inputs["date_registered"].date()
        manual_date = None
        is_active = True

        if not is_active:
            QMessageBox.warning(self, "Error", "Please enter driver status.")
            return

        if registration_date != QDate.currentDate():
            manual_date = registration_date.toPyDate()
        else:
            manual_date = QDate.currentDate().toPyDate()

        if not all([first_name, last_name, phone_number, license_number]):
            QMessageBox.warning(self, "Error", "Please fill all required fields.")
            return

        if not self.file_path:
            QMessageBox.warning(self, "Error", "Please upload driver's license file.")
            return

        if not self.policeC_file_path:
            QMessageBox.warning(self, "Error", "Please upload driver's police clearance file.")
            return

        if not self.drugC_file_path:
            QMessageBox.warning(self, "Error", "Please upload driver's drug clearance file.")
            return

        if not self.teamC_file_path:
            QMessageBox.warning(self, "Error", "Please upload driver's TEAM clearance file.")
            return

        if not phone_number.isdigit():
            QMessageBox.warning(self, "Error", "Phone number should contain only digits.")
            return

        conn = None
        try:
            conn = self.connect_to_db()
            if conn:
                cursor = conn.cursor()

                if manual_date:
                    cursor.execute(
                        """INSERT INTO DRIVER
                        (DRIVER_FNAME, DRIVER_LNAME, DRIVER_INITIAL, DRIVER_PHONE, 
                        DRIVER_LICENSE_NUMBER, DRIVER_LICENSE_PATH, DRIVER_DATE_REGISTERED,
                        DRIVER_POLICE_CLEARANCE_PATH, DRIVER_DRUG_CLEARANCE_PATH, 
                        DRIVER_TEAM_CLEARANCE_PATH, IS_ACTIVE, ADMIN_ID)
                        VALUES (%s, %s ,%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (
                            self.format_name(first_name),
                            self.format_name(last_name),
                            middle_initial,
                            phone_number,
                            license_number,
                            self.file_path,
                            manual_date,
                            self.policeC_file_path,
                            self.drugC_file_path,
                            self.teamC_file_path,
                            is_active,
                            self.admin_id
                        )
                    )
                else:
                    cursor.execute(
                        """INSERT INTO DRIVER
                        (DRIVER_FNAME, DRIVER_LNAME, DRIVER_INITIAL, DRIVER_PHONE, 
                        DRIVER_LICENSE_NUMBER, DRIVER_LICENSE_PATH, DRIVER_DATE_REGISTERED,
                        DRIVER_POLICE_CLEARANCE_PATH, DRIVER_DRUG_CLEARANCE_PATH, 
                        DRIVER_TEAM_CLEARANCE_PATH, IS_ACTIVE, ADMIN_ID)
                        VALUES (%s, %s ,%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                        (
                            self.format_name(first_name),
                            self.format_name(last_name),
                            middle_initial,
                            phone_number,
                            license_number,
                            self.file_path,
                            manual_date,
                            self.policeC_file_path,
                            self.drugC_file_path,
                            self.teamC_file_path,
                            is_active,
                            self.admin_id
                        )
                    )

                conn.commit()
                QMessageBox.information(self, "Success", "Driver Registered Successfully!")
                self.clear_form()
                self.switch_page_callback('driver_management')

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Registration Failed: {e}")
            if conn:
                conn.rollback()

        finally:
            if conn:
                conn.close()

    def clear_form(self):
        self.inputs["first_name"].clear()
        self.inputs["last_name"].clear()
        self.inputs["middle_initial"].clear()
        self.inputs["phone"].clear()
        self.inputs["license_no"].clear()
        self.upload_labels["Driver's License"].setText("No file selected")
        self.btn_driver_license_upload.setText("Upload File")
        self.file_path = None
        self.upload_labels["Driver's Police Clearance"].setText("No file selected")
        self.btn_driver_policeC_upload.setText("Upload File")
        self.upload_labels["Driver's Drug Clearance"].setText("No file selected")
        self.btn_driver_drugC_upload.setText("Upload File")
        self.upload_labels["Driver's TEAM Clearance"].setText("No file selected")
        self.policeC_file_path = None
        self.drugC_file_path = None
        self.teamC_file_path = None
        self.inputs["date_registered"].setDate(QDate.currentDate())

    def back_to_previous_page(self):
        self.switch_page_callback('driver_management')

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Add_Driver(switch_page_callback=lambda x: print(f"Switching to {x}"), admin_id="1")
    window.show()
    sys.exit(app.exec_())