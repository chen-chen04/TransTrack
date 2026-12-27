import sys
from PyQt5.QtCore import QDate, Qt
from PyQt5.QtCore import QEvent
from PyQt5.QtGui import QIcon

from PyQt5.QtWidgets import (
    QApplication, QLabel, QPushButton, QLineEdit, QWidget, QMessageBox, QFileDialog, QDateEdit,
    QVBoxLayout, QHBoxLayout, QGridLayout, QSizePolicy, QFrame,
)
from utils import resource_path
from dotenv import load_dotenv
import os
import psycopg2

load_dotenv()


class Edit_Driver_Details(QWidget):
    def __init__(self, switch_page_callback, admin_id, driver_data=None):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.driver_data = driver_data
        self.file_path = None
        self.file_path_police = None
        self.file_path_drug = None
        self.file_path_team = None
        self.setWindowTitle("Edit Driver Data")
        self.showMaximized()  # Full screen
        self.initUI()
        self.load_data()

        try:
            if driver_data:
                self.load_data()
        except Exception as e:
            print("Error loading driver data OPO:", e)

    def refresh(self, driver_data):
        # 1. First completely clear all existing state
        self.clear_all_widgets()

        # 2. Reset all internal state
        self.reset_state()

        # 3. Set new data
        self.driver_data = driver_data

        # 4. Rebuild UI
        self.initUI()

        # 5. Load data
        self.load_data()

    def clear_all_widgets(self):
        # Create a temporary layout to orphan all widgets
        temp_layout = QVBoxLayout()
        for widget in self.findChildren(QWidget):
            temp_layout.addWidget(widget)
            widget.setParent(None)

        # Force immediate deletion
        QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        QApplication.processEvents()

    def reset_state(self):
        # Reset all file paths
        self.file_path = None
        self.file_path_police = None
        self.file_path_drug = None
        self.file_path_team = None

        # Clear references to widgets
        self.txt_first_name = None
        self.txt_last_name = None
        self.txt_middle_initial = None
        self.txt_phone_number = None
        self.date_driver_registered = None
        self.txt_driver_license_number = None
        self.btn_driver_license_upload = None
        self.lbl_status = None
        self.btn_police = None
        self.lbl_status_police = None
        self.btn_drug = None
        self.lbl_status_drug = None
        self.btn_team = None
        self.lbl_status_team = None
        self.btn_update = None
        self.btn_back = None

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
        self.btn_driver_license_upload.clicked.connect(
            lambda: self.upload_file('file_path', self.lbl_status))
        self.lbl_status = QLabel("No file selected", self)

        self.btn_police = QPushButton("Upload File", self)
        self.btn_police.clicked.connect(
            lambda: self.upload_file('file_path_police', self.lbl_status_police))
        self.lbl_status_police = QLabel("No file selected", self)

        self.btn_drug = QPushButton("Upload File", self)
        self.btn_drug.clicked.connect(
            lambda: self.upload_file('file_path_drug', self.lbl_status_drug))
        self.lbl_status_drug = QLabel("No file selected", self)

        self.btn_team = QPushButton("Upload File", self)
        self.btn_team.clicked.connect(
            lambda: self.upload_file('file_path_team', self.lbl_status_team))
        self.lbl_status_team = QLabel("No file selected", self)

        # Update and Back buttons
        self.btn_update = QPushButton("Save Changes", self)
        self.btn_update.setStyleSheet(
            "background-color: #2E72F6; color: white; padding: 10px 20px; font-weight: bold; border-radius: 5px;")
        self.btn_update.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.btn_update.clicked.connect(self.save_changes)

        self.btn_back = QPushButton("Back", self)
        self.btn_back.setStyleSheet(
            "background-color: #dcdcdc; padding: 10px 20px; font-weight: bold; border-radius: 5px;")
        self.btn_back.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.btn_back.clicked.connect(self.back_to_previous_page)

        # Map widgets to self.inputs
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
        title_label = QLabel("<h2>Update Driver</h2>")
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

        upload_fields = [
            ("Driver's License:", self.btn_driver_license_upload, self.lbl_status),
            ("Police Clearance:", self.btn_police, self.lbl_status_police),
            ("Drug Clearance:", self.btn_drug, self.lbl_status_drug),
            ("TEAM Clearance:", self.btn_team, self.lbl_status_team)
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
        button_layout.addWidget(self.btn_update)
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

    def upload_file(self, attr_name, status_label):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select File", "", "Image Files (*.png *.jpg *.jpeg)")
        if file_path:
            setattr(self, attr_name, file_path)
            status_label.setText(f"File: {file_path.split('/')[-1]}")

    def format_name(self, name):
        return ' '.join(word.capitalize() for word in name.split())

    def load_data(self):
        if not self.driver_data:
            QMessageBox.warning(self, "Error", "No driver data available to load.")
            return

        self.original_values = {
            "driver_id": self.driver_data[0],
            "fname": self.driver_data[1] if self.driver_data[1] else "",
            "lname": self.driver_data[2] if self.driver_data[2] else "",
            "initial": self.driver_data[3] if self.driver_data[3] else "",
            "phone": self.driver_data[4] if self.driver_data[4] else "",
            "license_num": self.driver_data[5] if self.driver_data[5] else "",
            "license_path": self.driver_data[6] if self.driver_data[6] else "",
            "date_registered": self.driver_data[7] if self.driver_data[7] else QDate.currentDate(),
            "police_path": self.driver_data[8] if self.driver_data[8] else "",
            "drug_path": self.driver_data[9] if self.driver_data[9] else "",
            "team_path": self.driver_data[10] if self.driver_data[10] else "",
            "status": self.driver_data[11] if self.driver_data[11] else "Active",
        }

        # Clear and populate fields
        self.txt_first_name.clear()
        self.txt_first_name.setPlaceholderText(self.original_values["fname"])

        self.txt_last_name.clear()
        self.txt_last_name.setPlaceholderText(self.original_values["lname"])

        self.txt_middle_initial.clear()
        self.txt_middle_initial.setPlaceholderText(self.original_values["initial"])

        self.txt_phone_number.clear()
        self.txt_phone_number.setPlaceholderText(self.original_values["phone"])

        self.txt_driver_license_number.clear()
        self.txt_driver_license_number.setPlaceholderText(self.original_values["license_num"])

        self.date_driver_registered.setDate(self.original_values["date_registered"])

    def save_changes(self):
        if not hasattr(self, 'original_values'):
            QMessageBox.warning(self, "Error", "Original data not loaded.")
            return

        driver_id = self.original_values["driver_id"]

        # Get new or fallback values
        first_name = self.format_name(self.txt_first_name.text().strip().title())
        if not first_name:
            first_name = self.original_values["fname"]

        last_name = self.format_name(self.txt_last_name.text().strip().title())
        if not last_name:
            last_name = self.original_values["lname"]

        middle_initial = self.format_name(self.txt_middle_initial.text().strip().upper())
        if not middle_initial:
            middle_initial = self.original_values["initial"]

        phone = self.txt_phone_number.text().strip()
        if not phone:
            phone = self.original_values["phone"]

        license_num = self.txt_driver_license_number.text().strip()
        if not license_num:
            license_num = self.original_values["license_num"]

        date_registered = self.date_driver_registered.date().toPyDate()

        license_path = self.file_path if self.file_path else self.original_values["license_path"]
        police_path = self.file_path_police if self.file_path_police else self.original_values["police_path"]
        drug_path = self.file_path_drug if self.file_path_drug else self.original_values["drug_path"]
        team_path = self.file_path_team if self.file_path_team else self.original_values["team_path"]

        # Minimal validation
        if not first_name or not last_name or not phone or not license_num:
            QMessageBox.warning(self, "Validation Error", "Please fill in required fields (Name, Phone, License).")
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("""
                    UPDATE driver
                    SET driver_fname = %s,
                        driver_lname = %s,
                        driver_initial = %s,
                        driver_phone = %s,
                        driver_license_number = %s,
                        driver_license_path = %s,
                        driver_date_registered = %s,
                        driver_police_clearance_path = %s,
                        driver_drug_clearance_path = %s,
                        driver_team_clearance_path = %s
                    WHERE driver_id = %s
                """, (
                first_name, last_name, middle_initial, phone,
                license_num, license_path, date_registered,
                police_path, drug_path, team_path,
                driver_id  # WHERE clause parameter
            ))

            conn.commit()
            QMessageBox.information(self, "Success", "Driver data updated successfully!")

            # Refresh and return
            cursor.execute("SELECT * FROM driver WHERE driver_id = %s", (driver_id,))
            updated_driver_data = cursor.fetchone()

            cursor.execute("SELECT admin_username FROM admin WHERE admin_id = %s", (self.admin_id,))
            admin_username = cursor.fetchone()[0]

            # Add admin_username to updated_driver_data as a list or tuple
            updated_driver_data = list(updated_driver_data)  # Convert to list so we can append
            updated_driver_data.append(admin_username)

            self.switch_page_callback('driver_details', updated_driver_data)
            self.close()

        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to update driver data: {e}")
        finally:
            conn.close()

    def back_to_previous_page(self):
        self.switch_page_callback('driver_details', self.driver_data)