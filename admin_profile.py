from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt, QDate, QSize
import sys, psycopg2
from PyQt5.QtGui import QFont, QFontDatabase, QPixmap, QPainter, QColor, QBrush, QPainterPath, QIcon
from dotenv import load_dotenv
from utils import resource_path
import os

load_dotenv()


class Admin_Profile(QWidget):
    def __init__(self, admin_id, refresh_callback=None):
        super().__init__()
        self.admin_id = admin_id
        self.refresh_callback = refresh_callback
        self.conn = self.connect_to_db()
        self.current_password = None

        font_db = QFontDatabase()
        font_id = font_db.addApplicationFont(resource_path("Images\Poppins-Medium.ttf"))  # Provide the full path to your TTF file
        if font_id == -1:
            print("Failed to load Poppins font")
            self.base_font = QFont()
        else:
            print('Successfully loaded font for admin')
            self.base_font = QFont("Poppins", 15)

        self.title_font = QFont("Poppins", 20, QFont.Bold)

        self.active_button = None
        self.active_style = """
            QPushButton {
                background-color: transparent; 
                color: #de0f3f; 
                font-family: 'Poppins'; 
                font-size: 15px; 
                font-weight: 500; 
                border: none;
                border-bottom: 2px solid #de0f3f;
            }
        """
        self.inactive_style = """
            QPushButton {
                background-color: transparent; 
                color: gray; 
                font-family: 'Poppins'; 
                font-size: 15px; 
                font-weight: 500; 
                border: none;
            }
            QPushButton:hover { 
                color: red; 
                border-bottom: 2px solid #de0f3f
            }
        """

        self.initUI()
        self.load_admin_info()

    def connect_to_db(self):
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

    def initUI(self):
        self.setWindowTitle("Admin Profile")
        font_family = "Poppins"
        font_title = QFont(font_family, 18)
        font_title.setWeight(QFont.Medium)

        font_family = "Poppins"
        base_font = QFont(font_family, 20)
        base_font.setWeight(QFont.Medium)

        # Main layout
        main_layout = QHBoxLayout()
        self.setLayout(main_layout)

        # ==== LEFT CONTAINER ====
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        left_layout.setSpacing(0)
        left_widget.setLayout(left_layout)
        left_widget.setStyleSheet("background-color: transparent;")
        # left_widget.setMaximumWidth(1000)
        main_layout.addWidget(left_widget, 7)

        # Profile Label
        profile_label = QLabel("Profile")
        profile_label.setFont(font_title)
        profile_label.setMaximumHeight(100)
        profile_label.setStyleSheet(
            "font-family: 'Poppins'; background-color: transparent; font-size: 35px; color: #3a3f53; font-weight: 500")
        left_layout.addWidget(profile_label)

        # Profile Pic Widget
        profile_pic_widget = QWidget()
        profile_pic_widget.setMaximumHeight(200)
        profile_pic_widget.setObjectName("profile_pic_widget")
        profile_pic_widget.setContentsMargins(70, 20, 20, 20)
        # profile_pic_widget.setStyleSheet("border-top-left-radius: 10px; border-top-right-radius: 10px; border-bottom-left-radius: 0px; border-bottom-right-radius: 0px; background-color: white;")
        profile_pic_widget.setStyleSheet("""
            #profile_pic_widget {
                border-top-left-radius: 20px;
                border-top-right-radius: 20px;
                border-bottom-left-radius: 0px;
                border-bottom-right-radius: 0px;
                border-bottom: 2px solid #f1f1f1;  
            }
            QWidget * {
                background-color: white;
            }
        """)
        profile_pic_layout = QHBoxLayout()
        profile_pic_widget.setLayout(profile_pic_layout)

        self.profile_pic = QLabel("Profile Pic Placeholder")
        self.profile_pic.setFixedSize(100, 100)
        self.profile_pic.setStyleSheet("background-color: #ccc; border-radius: 50px;")

        right_pic_info = QWidget()
        right_pic_layout = QVBoxLayout()
        right_pic_layout.setContentsMargins(30, 20, 30, 20)
        right_pic_layout.setSpacing(2)
        right_pic_info.setLayout(right_pic_layout)

        upload_btn = QPushButton("Upload new photo")
        upload_btn.setCursor(Qt.PointingHandCursor)
        upload_btn.clicked.connect(lambda: self.upload_profile_picture())
        upload_btn.setStyleSheet("""
            QPushButton {
                max-width: 200px; min-height: 20px; border: 2px solid #f7f7f7; border-radius: 10px; 
                background-color: #fbfefe; color: #5e636e; padding: 10px; font-family: 'Poppins'; 
                font-size: 14px; font-weight: 500;
            }
            QPushButton:hover { background-color: #f7f7f7; }
            QPushButton:pressed { background-color: #fbfefe; }
        """)
        req1 = QLabel("At least 800x800 px recommended")
        req1.setStyleSheet(
            "font-family: 'Poppins'; font-size: 12px; font-weight: 550; color: #aaaab2; margin: 0; padding: 0; margin-top: 22px;")
        req2 = QLabel("JPG or PNG is allowed")
        req2.setStyleSheet(
            "font-family: 'Poppins'; font-size: 12px; font-weight: 550; color: #aaaab2; margin: 0; padding: 0;")

        right_pic_layout.addWidget(upload_btn)
        right_pic_layout.addWidget(req1)
        right_pic_layout.addWidget(req2)

        profile_pic_layout.addWidget(self.profile_pic)
        profile_pic_layout.addWidget(right_pic_info)

        left_layout.addWidget(profile_pic_widget)

        # ==== PERSONAL INFO WIDGET ====
        # Create container widget for personal info
        personal_info_container = QWidget()
        personal_info_container.setObjectName("personal_info_container")
        # personal_info_container.setStyleSheet("""
        #     background-color: red;
        #     border-radius: 0px 0px 20px 20px;
        #     padding: 20px;
        # """)
        personal_info_container.setStyleSheet("""
            #personal_info_container {
                border-top-left-radius: 0px;
                border-top-right-radius: 0px;
                border-bottom-left-radius: 20px;
                border-bottom-right-radius: 20px;
            }
            QWidget * {
                background-color: white;
                padding: 20px;
            }
        """)

        # Main layout for the container
        personal_info_container_layout = QVBoxLayout(personal_info_container)
        personal_info_container_layout.setContentsMargins(70, 60, 60, 70)  # Inner padding
        personal_info_container_layout.setSpacing(15)

        # Create the actual personal info widget
        personal_info_widget = QWidget()
        personal_info_widget.setObjectName("personal_info_widget")
        # personal_info_widget.setStyleSheet("border: 2px solid;")
        personal_info_widget.setStyleSheet("""
            #personal_info_widget {
                border: 2px solid #f1f1f1; border-radius: 20px; max-height: 500px;
            }
        """)
        personal_info_layout = QVBoxLayout(personal_info_widget)
        personal_info_layout.setContentsMargins(30, 30, 30, 30)  # No extra margins
        personal_info_layout.setSpacing(15)

        # Header with "Personal Info" and Edit Button
        header_layout = QHBoxLayout()
        header_label = QLabel("Personal Info")
        header_label.setStyleSheet("font-family: 'Poppins'; font-size: 15px; color: #5e636e; font-weight: bold;")
        # edit_button = QPushButton("    Edit")
        # edit_button.clicked.connect(self.edit_admin_profile)
        # edit_button.setIcon(QIcon('Images/edit.svg'))
        # edit_button.setStyleSheet("""
        #     QPushButton {
        #         padding: 5px 10px;
        #         font-family: 'Poppins';
        #         font-size: 12px;
        #         font-weight: medium;
        #         margin-right: 20px;
        #         border: 2px solid #f7f7f7; border-radius: 10px; min-width: 70px; background-color: #fbfefe; color: #5e636e;}
        #     QPushButton:hover { background-color: #f7f7f7; }
        #     QPushButton:pressed { background-color: #fbfefe; }
        # """)
        # header_layout.addWidget(header_label)
        # header_layout.addStretch()
        # header_layout.addWidget(edit_button)
        # personal_info_layout.addLayout(header_layout)
        edit_button = QPushButton("    Edit")
        try:
            # Use resource_path for PyInstaller compatibility
            edit_icon_path = resource_path("Images/edit.svg")
            edit_button.setIcon(QIcon(edit_icon_path))

            # Verify the icon loaded correctly
            if edit_button.icon().isNull():
                raise FileNotFoundError(f"Edit icon not found at: {edit_icon_path}")

            edit_button.setIconSize(QSize(16, 16))  # Adjust icon size as needed

        except Exception as e:
            print(f"Error loading edit icon: {str(e)}")  # Debug output
            # Fallback: keep text but without icon
            edit_button.setText("Edit")

        # Button configuration
        edit_button.clicked.connect(self.edit_admin_profile)
        edit_button.setCursor(Qt.PointingHandCursor)
        edit_button.setStyleSheet("""
            QPushButton {
                padding: 5px 10px;
                font-family: 'Poppins';
                font-size: 12px;
                font-weight: medium;
                margin-right: 20px;
                border: 2px solid #f7f7f7;
                border-radius: 10px;
                min-width: 70px;
                background-color: #fbfefe;
                color: #5e636e;
            }
            QPushButton:hover {
                background-color: #f7f7f7;
            }
            QPushButton:pressed {
                background-color: #fbfefe;
            }
            QPushButton:disabled {
                background-color: #f0f0f0;
                color: #a0a0a0;
            }
        """)

        # Add to layout
        header_layout.addWidget(header_label)
        header_layout.addStretch()
        header_layout.addWidget(edit_button)
        personal_info_layout.addLayout(header_layout)

        # Info fields grid
        info_grid = QVBoxLayout()
        info_grid.setSpacing(20)

        # First row
        row1 = QHBoxLayout()
        row1.setSpacing(10)  # Reduced from 15
        row1.setContentsMargins(5, 5, 5, 5)  # Added small margins
        self.fullname_label = self.create_info_box("Full Name")
        self.email_label = self.create_info_box("Email")
        self.admin_type_label = self.create_info_box("Admin Type")

        # Set size policies for each box
        for box in [self.fullname_label, self.email_label, self.admin_type_label]:
            box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            box.setMaximumWidth(200)  # Set a reasonable maximum width

        row1.addWidget(self.fullname_label)
        row1.addWidget(self.email_label)
        row1.addWidget(self.admin_type_label)
        info_grid.addLayout(row1)

        # Second row - same changes
        row2 = QHBoxLayout()
        row2.setSpacing(10)
        row2.setContentsMargins(5, 5, 5, 5)
        self.username_label = self.create_info_box("Username")
        self.password_label = self.create_info_box("Password", masked=True)
        self.created_at_label = self.create_info_box("Created At")

        for box in [self.username_label, self.password_label, self.created_at_label]:
            box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            box.setMaximumWidth(200)

        row2.addWidget(self.username_label)
        row2.addWidget(self.password_label)
        row2.addWidget(self.created_at_label)
        info_grid.addLayout(row2)

        personal_info_layout.addLayout(info_grid)
        personal_info_container_layout.addWidget(personal_info_widget)

        # Add to main left layout below profile pic
        left_layout.addWidget(personal_info_container)

        # Placeholder Right Widget
        right_widget = QWidget()
        main_right_layout = QVBoxLayout()
        main_right_layout.setContentsMargins(50, 50, 50, 50)
        main_right_layout.setSpacing(20)
        right_widget.setLayout(main_right_layout)
        right_widget.setObjectName("right_widget")
        right_widget.setStyleSheet("""
            #right_widget {
                border-top-left-radius: 20px;
                border-top-right-radius: 0px;
                border-bottom-left-radius: 20px;
                border-bottom-right-radius: 0px;
                border-bottom: 1.5px solid #fafafa;  
            }
            QWidget * {
                background-color: white;
            }
        """)
        operations_label = QLabel("Handled Operations")
        operations_label.setStyleSheet("font-family: 'Poppins'; font-size: 16px; font-weight: 600; color: #5e636e;")
        main_right_layout.addWidget(operations_label)

        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 0, 0, 0)  # Remove extra margins
        btn_layout.setSpacing(10)

        btn_container = QWidget()
        btn_container.setLayout(btn_layout)
        btn_container.setMaximumWidth(400)  # Set maximum width for button container
        btn_container.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        self.driver_btn = QPushButton("Driver")
        self.unit_btn = QPushButton("Unit")
        self.assignment_btn = QPushButton("Assignment")

        self.driver_btn.setFixedWidth(100)
        self.unit_btn.setFixedWidth(100)
        self.assignment_btn.setFixedWidth(120)

        # Apply initial styles
        self.driver_btn.setStyleSheet(self.inactive_style)
        self.unit_btn.setStyleSheet(self.inactive_style)
        self.assignment_btn.setStyleSheet(self.inactive_style)

        # Connect signals
        self.driver_btn.clicked.connect(lambda: self.set_active_button(self.driver_btn, self.load_driver_data))
        self.unit_btn.clicked.connect(lambda: self.set_active_button(self.unit_btn, self.load_unit_data))
        self.assignment_btn.clicked.connect(
            lambda: self.set_active_button(self.assignment_btn, self.load_assignment_data))

        # Add to layout
        btn_layout.addWidget(self.driver_btn)
        btn_layout.addWidget(self.unit_btn)
        btn_layout.addWidget(self.assignment_btn)

        self.table = QTableWidget()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setStyleSheet("""
                        QTableWidget {
                            background-color: #ffffff;
                            border: 1px solid #e0e0e0;
                            border-radius: 8px;
                            gridline-color: #f0f0f0;
                            font-family: 'Segoe UI', Arial;
                            font-size: 14px;
                        }

                        QTableWidget::item {
                            padding: 8px;
                            border-bottom: 1px solid #f5f5f5;
                            color: #333333;
                        }

                        QTableWidget::item:selected {
                            background-color: #e3f2fd;
                            color: #1976d2;
                        }

                        QHeaderView::section {
                            background-color: #f8f9fa;
                            padding: 12px 8px;
                            border: none;
                            font-size: 14px;
                            font-weight: 500;
                            color: #555555;
                            border-bottom: 2px solid #e0e0e0;
                        }

                        QTableWidget::item:hover {
                            background-color: #f5f5f5;
                        }

                        QScrollBar:vertical {
                            border: none;
                            background: #f8f9fa;
                            width: 10px;
                            margin: 0px 0px 0px 0px;
                        }

                        QScrollBar::handle:vertical {
                            background: #d1d5db;
                            min-height: 20px;
                            border-radius: 4px;
                        }

                        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                            height: 0px;
                        }
                    """)

        # Initialize with driver view active
        self.set_active_button(self.driver_btn, self.load_driver_data)
        self.setStyleSheet("background-color: #fbfefe")

        main_right_layout.addWidget(btn_container, alignment=Qt.AlignLeft)
        main_right_layout.addWidget(self.table)

        main_layout.addWidget(right_widget, 3)

    def set_active_button(self, button, load_method):
        # Reset all buttons to inactive style
        self.driver_btn.setStyleSheet(self.inactive_style)
        self.unit_btn.setStyleSheet(self.inactive_style)
        self.assignment_btn.setStyleSheet(self.inactive_style)

        # Set the clicked button to active style
        button.setStyleSheet(self.active_style)
        self.active_button = button

        # Call the load method
        load_method()

    def load_driver_data(self):
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "ID", "Name", "Date Registered", "Status"
        ])
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("""
                    SELECT 
                        d.DRIVER_ID, 
                        d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_FULLNAME,
                        d.DRIVER_DATE_REGISTERED, 
                        d.IS_ACTIVE
                    FROM DRIVER d
                    ORDER BY d.DRIVER_ID
                """)

            self.drivers = cursor.fetchall()

            # Additional modern styling settings
            self.table.setShowGrid(False)  # Hide grid lines
            self.table.verticalHeader().setVisible(False)  # Hide row numbers
            self.table.setAlternatingRowColors(True)  # Zebra striping

            # Set column resize modes
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID column
            header.setSectionResizeMode(1, QHeaderView.Stretch)  # Name column
            header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # Date column
            header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Status column

            # Modern font settings
            font = QFont()
            font.setFamily("Poppins")
            font.setPointSize(12)
            self.table.setFont(font)

            # Populate the table (your existing code)
            for row_idx, (driver_id, driver_fullname, date_registered, status) in enumerate(self.drivers):
                # Create items with modern styling
                items = [
                    QTableWidgetItem(str(driver_id)),
                    QTableWidgetItem(str(driver_fullname)),
                    QTableWidgetItem(str(date_registered)),
                    QTableWidgetItem("Active" if status else "Inactive")
                ]

                # Status column styling
                if status:
                    items[3].setForeground(QColor("green"))  # Green for active
                else:
                    items[3].setForeground(QColor("red"))  # Red for inactive

                # Center-align ID and status columns
                items[0].setTextAlignment(Qt.AlignCenter)
                items[3].setTextAlignment(Qt.AlignCenter)

                # Set items in table
                for col, item in enumerate(items):
                    self.table.setItem(row_idx, col, item)
                self.table.setRowCount(len(self.drivers))
                self.table.setEditTriggers(QTableWidget.NoEditTriggers)

            for row_idx, (driver_id, driver_fullname, date_registered, status) in enumerate(self.drivers):
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(driver_id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(str(driver_fullname)))
                self.table.setItem(row_idx, 2, QTableWidgetItem(str(date_registered)))
                self.table.setItem(row_idx, 3, QTableWidgetItem("Active" if status else "Inactive"))

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load data: {e}")
        finally:
            conn.close()

    def load_unit_data(self):
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "Unit ID", "Plate Number", "Type", "Status"
        ])

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    u.UNIT_ID,
                    u.UNIT_PLATE_NUM,
                    u.UNIT_TYPE,
                    u.UNIT_STATUS
                FROM UNIT u
                ORDER BY u.UNIT_ID
            """)

            units = cursor.fetchall()
            self.table.setRowCount(len(units))

            # Apply modern styling (same as driver table)
            self.table.setShowGrid(False)
            self.table.verticalHeader().setVisible(False)
            self.table.setAlternatingRowColors(True)

            # Column resize modes
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID
            header.setSectionResizeMode(1, QHeaderView.Stretch)  # Plate
            header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # Type
            header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Status

            # Status color mapping
            status_colors = {
                'Available': '#2e7d32',  # Green
                'Not Available': '#d32f2f',  # Red
                'Under Maintenance': '#ff9800',  # Orange
                'Retired': '#757575'  # Gray
            }

            for row_idx, (unit_id, plate_num, unit_type, status) in enumerate(units):
                items = [
                    QTableWidgetItem(str(unit_id)),
                    QTableWidgetItem(plate_num),
                    QTableWidgetItem(unit_type),
                    QTableWidgetItem(status)
                ]

                # Apply status color
                if status in status_colors:
                    items[3].setForeground(QColor(status_colors[status]))

                # Center-align ID and status
                items[0].setTextAlignment(Qt.AlignCenter)
                items[3].setTextAlignment(Qt.AlignCenter)

                # Set items in table
                for col, item in enumerate(items):
                    self.table.setItem(row_idx, col, item)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load unit data: {e}")
        finally:
            conn.close()

    def load_assignment_data(self):
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([
            "Assignment ID", "Unit ID", "Driver Name", "Status"
        ])

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    a.ASSIGNMENT_ID,
                    a.UNIT_ID,
                    d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_NAME,
                    a.STATUS
                FROM DRIVER_UNIT_ASSIGNMENT a
                JOIN DRIVER d ON a.DRIVER_ID = d.DRIVER_ID
                ORDER BY a.ASSIGNMENT_ID
            """)

            assignments = cursor.fetchall()
            self.table.setRowCount(len(assignments))

            # Apply modern styling
            self.table.setShowGrid(False)
            self.table.verticalHeader().setVisible(False)
            self.table.setAlternatingRowColors(True)

            # Column resize modes
            header = self.table.horizontalHeader()
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # Assignment ID
            header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Unit ID
            header.setSectionResizeMode(2, QHeaderView.Stretch)  # Driver Name
            header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Status

            # Status color mapping
            status_colors = {
                'Assigned': '#2e7d32',  # Green
                'Switched': '#0288d1',  # Blue
                'Terminated': '#d32f2f'  # Red
            }

            for row_idx, (assign_id, unit_id, driver_name, status) in enumerate(assignments):
                items = [
                    QTableWidgetItem(str(assign_id)),
                    QTableWidgetItem(str(unit_id)),
                    QTableWidgetItem(driver_name),
                    QTableWidgetItem(status)
                ]

                # Apply status color
                if status in status_colors:
                    items[3].setForeground(QColor(status_colors[status]))

                # Center-align IDs and status
                items[0].setTextAlignment(Qt.AlignCenter)
                items[1].setTextAlignment(Qt.AlignCenter)
                items[3].setTextAlignment(Qt.AlignCenter)

                # Set items in table
                for col, item in enumerate(items):
                    self.table.setItem(row_idx, col, item)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load assignment data: {e}")
        finally:
            conn.close()

    def upload_profile_picture(self):
        # Open file dialog to select image
        file_dialog = QFileDialog()
        file_dialog.setNameFilter(resource_path("Images (*.png *.jpg *.jpeg *.bmp *.gif)"))
        file_dialog.setFileMode(QFileDialog.ExistingFile)

        if file_dialog.exec_():
            selected_files = file_dialog.selectedFiles()
            if selected_files:
                image_path = selected_files[0]

                # Check if the file is a valid image
                valid_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.gif']
                if not any(image_path.lower().endswith(ext) for ext in valid_extensions):
                    QMessageBox.warning(self, "Invalid File",
                                        "Please select a valid image file (PNG, JPG, JPEG, BMP, GIF).")
                    return

                try:
                    # Update the database with the new image path
                    cursor = self.conn.cursor()
                    cursor.execute("""
                        UPDATE admin 
                        SET admin_pic_path = %s 
                        WHERE admin_id = %s
                    """, (image_path, self.admin_id))
                    self.conn.commit()

                    # Update the profile picture display
                    self.load_profile_pic(image_path)

                    if self.refresh_callback:
                        self.refresh_callback()

                    QMessageBox.information(self, "Success", "Profile picture updated successfully!")
                except Exception as e:
                    self.conn.rollback()
                    QMessageBox.critical(self, "Error", f"Failed to update profile picture: {e}")

    def create_info_box(self, label_text, masked=False):
        box = QGroupBox()
        box.setStyleSheet("""
            QGroupBox {
                border: 2.3px solid #f1f1f1;
                margin: 0px;
                padding: 20px;
                min-height: 100px;
                min-width: 200px;
                max-width: 270px; border-radius: 10px;
            }
        """)

        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)  # Remove all margins
        layout.setSpacing(0)  # Reduced spacing between label and value

        # Label
        label = QLabel(label_text)
        label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        label.setStyleSheet("""
            QLabel {
                font-family: 'Poppins';
                font-size: 12px;
                color: #aaaab2;
                margin: 0px;
                padding: 0px; font-weight: 550; 
            }
        """)

        # Value
        value_label = QLabel("Loading...")
        if masked:
            value_label.setText("●●●●●●●●")
        value_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        value_label.setStyleSheet("""
            QLabel {
                font-family: 'Poppins';
                font-size: 14px;
                font-weight: bold;
                color: #5e636e;
                margin: 0px;
                padding: 0px;
            }
        """)

        layout.addWidget(label)
        layout.addWidget(value_label)
        box.value_label = value_label

        # Set fixed size policy to prevent expansion
        box.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        return box

    def load_admin_info(self):
        if not self.conn:
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT admin_fname, admin_lname, admin_email, admin_type, 
                       admin_username, admin_password, created_at, admin_pic_path
                FROM admin WHERE admin_id = %s
            """, (self.admin_id,))
            result = cursor.fetchone()
            if result:
                fname, lname, email, admin_type, username, password, created_at, pic_path = result
                fullname = f"{fname} {lname}"
                self.current_password = password
                self.fullname_label.value_label.setText(fullname)
                self.email_label.value_label.setText(email)
                self.admin_type_label.value_label.setText(admin_type)
                self.username_label.value_label.setText(username)
                self.password_label.value_label.setText("●●●●●●●●")
                self.created_at_label.value_label.setText(created_at.strftime("%Y-%m-%d %H:%M"))

                # Load profile picture
                self.load_profile_pic(pic_path)
            else:
                QMessageBox.warning(self, "Not Found", "Admin data not found.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to fetch admin data: {e}")

    def load_profile_pic(self, pic_path):
        # Get the size of the profile picture label
        size = min(self.profile_pic.width(), self.profile_pic.height())

        # Create a transparent pixmap for the mask
        mask = QPixmap(size, size)
        mask.fill(Qt.transparent)

        # Create a circular mask
        painter = QPainter(mask)
        painter.setBrush(QBrush(Qt.white))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(0, 0, size, size)
        painter.end()

        # # Load image or use default
        # if pic_path and os.path.exists(pic_path):
        #     pixmap = QPixmap(pic_path)
        # else:
        #     # Use a default image (replace with your path)
        #     default_path = "Images/default_pic.svg"
        #     if os.path.exists(default_path):
        #         pixmap = QPixmap(default_path)
        #     else:
        #         # Fallback to colored circle
        #         pixmap = QPixmap(size, size)
        #         pixmap.fill(Qt.transparent)
        #         painter = QPainter(pixmap)
        #         painter.setBrush(QBrush(QColor("#cccccc")))
        #         painter.setPen(Qt.NoPen)
        #         painter.drawEllipse(0, 0, size, size)
        #         painter.end()

        # Load image or use default
        try:
            # First try the provided pic_path if it exists
            if pic_path and os.path.exists(pic_path):
                pixmap = QPixmap(pic_path)
            else:
                # Use default image with resource_path handling
                try:
                    default_path = resource_path("Images/default_pic.svg")
                    pixmap = QPixmap(default_path)
                    if pixmap.isNull():
                        raise FileNotFoundError(f"Default image not found at: {default_path}")
                except Exception as default_img_error:
                    print(f"Error loading default image: {str(default_img_error)}")
                    # Fallback to colored circle
                    pixmap = QPixmap(size, size)
                    pixmap.fill(Qt.transparent)
                    painter = QPainter(pixmap)
                    painter.setRenderHint(QPainter.Antialiasing)
                    painter.setBrush(QBrush(QColor("#cccccc")))
                    painter.setPen(Qt.NoPen)
                    painter.drawEllipse(0, 0, size, size)
                    painter.end()

            # Scale the pixmap if it's not the fallback circle
            if not pixmap.isNull():
                pixmap = pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        except Exception as e:
            print(f"Error loading profile image: {str(e)}")
            # Ultimate fallback
            pixmap = QPixmap(size, size)
            pixmap.fill(Qt.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setBrush(QBrush(QColor("#cccccc")))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(0, 0, size, size)
            painter.end()

        # Scale the pixmap to fit the circle
        pixmap = pixmap.scaled(
            size, size,
            Qt.KeepAspectRatioByExpanding,
            Qt.SmoothTransformation
        )

        # Create the final circular image
        circular_pixmap = QPixmap(size, size)
        circular_pixmap.fill(Qt.transparent)

        painter = QPainter(circular_pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        # Draw the circular clip path
        path = QPainterPath()
        path.addEllipse(0, 0, size, size)
        painter.setClipPath(path)

        # Draw the pixmap centered
        painter.drawPixmap(0, 0, pixmap)
        painter.end()

        self.profile_pic.setPixmap(circular_pixmap)

    def edit_admin_profile(self):
        # Get current admin data
        admin_data = {
            'fname': self.fullname_label.value_label.text().split()[0],
            'lname': self.fullname_label.value_label.text().split()[1],
            'username': self.username_label.value_label.text(),
            'admin_type': self.admin_type_label.value_label.text(),
            'email': self.email_label.value_label.text(),
            'password': self.current_password  # This should be loaded from DB
        }

        # Create and show edit dialog
        dialog = EditAdminDialog(admin_data, self)
        if dialog.exec_() == QDialog.Accepted:
            edited_data = dialog.edited_data

            try:
                cursor = self.conn.cursor()

                # Check for unique username
                if edited_data['username'] != admin_data['username']:
                    cursor.execute("SELECT admin_id FROM admin WHERE admin_username = %s", (edited_data['username'],))
                    if cursor.fetchone():
                        QMessageBox.warning(self, "Error", "Username already exists. Please choose a different one.")
                        return

                # Check for unique email
                if edited_data['email'] != admin_data['email']:
                    cursor.execute("SELECT admin_id FROM admin WHERE admin_email = %s", (edited_data['email'],))
                    if cursor.fetchone():
                        QMessageBox.warning(self, "Error", "Email already exists. Please choose a different one.")
                        return

                # Update the database
                cursor.execute("""
                    UPDATE admin 
                    SET admin_fname = %s, admin_lname = %s, admin_username = %s, 
                        admin_type = %s, admin_email = %s, admin_password = %s
                    WHERE admin_id = %s
                """, (
                    edited_data['fname'], edited_data['lname'], edited_data['username'],
                    edited_data['admin_type'], edited_data['email'], edited_data['password'],
                    self.admin_id
                ))
                self.conn.commit()

                # Reload the admin info to reflect changes
                self.load_admin_info()
                if self.refresh_callback:
                    self.refresh_callback()
                QMessageBox.information(self, "Success", "Profile updated successfully!")

            except Exception as e:
                self.conn.rollback()
                QMessageBox.critical(self, "Error", f"Failed to update profile: {e}")


class Driver(QWidget):
    def __init__(self, admin_id):
        super().__init__()
        self.admin_id = admin_id

    def connect_to_db(self):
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

    def initUI(self):
        self.table = QTableWidget()
        # self.table.setColumn(4)
        # self.table.setHorizontalHeaderLabels([
        #     "ID", "Name", "Date Registered", "Status"
        # ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #ddd;
                font-size: 14px;
            }
            QHeaderView::section {
                background-color: #f8f8f8;
                padding: 8px;
                font-weight: bold;
            }
        """)

        def load_data(self):
            conn = self.connect_to_db()
            if not conn:
                return

            try:
                cursor = conn.cursor()
                cursor.execute("""
                        SELECT 
                            d.DRIVER_ID, 
                            d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_FULLNAME,
                            d.DRIVER_DATE_REGISTERED, 
                            d.IS_ACTIVE,
                        FROM DRIVER d
                        ORDER BY d.DRIVER_ID
                    """)

                self.drivers = cursor.fetchall()
                # self.table.setRowCount(len(self.drivers))
                self.table.setEditTriggers(QTableWidget.NoEditTriggers)

                for row_idx, (driver_id, lname, fname, date_registered, status, unit_id) in enumerate(self.drivers):
                    # self.table.setItem(row_idx, 0, QTableWidgetItem(str(driver_id)))
                    item = QTableWidgetItem(str(driver_id))
                    item.setData(Qt.UserRole, driver_id)
                    self.table.setItem(row_idx, 0, item)
                    self.table.setItem(row_idx, 1, QTableWidgetItem(lname))
                    self.table.setItem(row_idx, 2, QTableWidgetItem(fname))
                    self.table.setItem(row_idx, 3, QTableWidgetItem(str(date_registered)))
                    self.table.setItem(row_idx, 4, QTableWidgetItem(str(unit_id) if unit_id else "None"))
                    # self.table.setItem(row_idx, 5, QTableWidgetItem(status))

                    # Action button (For assign unit)
                    action_btn = QPushButton("Assign Unit" if unit_id is None else "Switch Unit")
                    action_btn.setFixedSize(80, 25)
                    action_btn.setCursor(Qt.PointingHandCursor)
                    action_btn.clicked.connect(
                        lambda _, row=row_idx: self.handle_assign_unit(row))  # Connect to new method
                    # action_btn.setStyleSheet("QPushButton { border: none; font-size: 16px; }")
                    if not status:
                        action_btn.setDisabled(True)
                    # menu = QMenu()
                    # menu.addAction("Remittance History", lambda _, d_id=driver_id: self.show_remittance_history(d_id))
                    # menu.addAction("Unit Used History", lambda _, d_id=driver_id: self.show_unit_history(d_id))
                    # action_btn.setMenu(menu)

                    self.table.setCellWidget(row_idx, 5, action_btn)

            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to load data: {e}")
            finally:
                conn.close()


class EditAdminDialog(QDialog):
    def __init__(self, admin_data, parent=None):
        super().__init__(parent)
        self.admin_data = admin_data
        self.setWindowTitle("Edit Admin Profile")
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.setModal(True)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()
        self.setLayout(layout)

        form_layout = QFormLayout()

        # First Name
        self.fname_edit = QLineEdit()
        self.fname_edit.setPlaceholderText(self.admin_data['fname'])
        form_layout.addRow("First Name:", self.fname_edit)

        # Last Name
        self.lname_edit = QLineEdit()
        self.lname_edit.setPlaceholderText(self.admin_data['lname'])
        form_layout.addRow("Last Name:", self.lname_edit)

        # Username
        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText(self.admin_data['username'])
        form_layout.addRow("Username:", self.username_edit)

        # Admin Type (Dropdown)
        self.admin_type_combo = QComboBox()
        self.admin_type_combo.addItems(['Day Shift', 'Night Shift'])
        current_index = 0 if self.admin_data['admin_type'] == 'Day Shift' else 1
        self.admin_type_combo.setCurrentIndex(current_index)
        form_layout.addRow("Admin Type:", self.admin_type_combo)

        # Email
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText(self.admin_data['email'])
        form_layout.addRow("Email:", self.email_edit)

        # Original Password
        self.original_pass_edit = QLineEdit()
        self.original_pass_edit.setEchoMode(QLineEdit.Password)
        form_layout.addRow("Original Password:", self.original_pass_edit)

        # New Password
        self.new_pass_edit = QLineEdit()
        self.new_pass_edit.setEchoMode(QLineEdit.Password)
        form_layout.addRow("New Password:", self.new_pass_edit)

        layout.addLayout(form_layout)

        # Dialog buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.validate_and_accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def validate_and_accept(self):
        # Get all values - use placeholder if field is empty
        fname = self.fname_edit.text() or self.fname_edit.placeholderText()
        lname = self.lname_edit.text() or self.lname_edit.placeholderText()
        username = self.username_edit.text() or self.username_edit.placeholderText()
        admin_type = self.admin_type_combo.currentText()
        email = self.email_edit.text() or self.email_edit.placeholderText()
        original_pass = self.original_pass_edit.text()
        new_pass = self.new_pass_edit.text()

        # Validate password if trying to change it
        if new_pass:
            if not original_pass:
                QMessageBox.warning(self, "Error", "Please enter your original password to change it.")
                return

            # Verify original password matches
            if original_pass != self.admin_data['password']:
                QMessageBox.warning(self, "Error", "Original password is incorrect.")
                return

        # Validate required fields
        if not all([fname, lname, username, email]):
            QMessageBox.warning(self, "Error", "All fields except password are required.")
            return

        # Store the data to be used by parent
        self.edited_data = {
            'fname': fname,
            'lname': lname,
            'username': username,
            'admin_type': admin_type,
            'email': email,
            'password': new_pass if new_pass else self.admin_data['password']
        }

        self.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Admin_Profile(10)
    window.show()
    sys.exit(app.exec_())