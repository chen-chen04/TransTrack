from codecs import backslashreplace_errors
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtSvg import *
import sys, psycopg2
from datetime import datetime, date
from fpdf import FPDF
from PyQt5.QtWidgets import QFileDialog
from dotenv import load_dotenv
from utils import resource_path
import os

load_dotenv()


class DriverManagement(QWidget):
    def __init__(self, switch_page_callback, admin_id):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.current_admin_username = self.get_admin_username()
        self.driver_data = None
        self.setWindowTitle("Driver Data")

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
        self.load_admin_names()
        self.load_data()

    def get_admin_username(self):
        """Get the username of the currently logged-in admin"""
        if not self.admin_id:
            return "System"

        conn = self.connect_to_db()
        if not conn:
            return "Unknown"

        try:
            with conn.cursor() as cur:
                cur.execute("SELECT ADMIN_USERNAME FROM ADMIN WHERE ADMIN_ID = %s", (self.admin_id,))
                result = cur.fetchone()
                return result[0] if result else "Unknown"
        except Exception:
            return "Unknown"
        finally:
            conn.close()

    def initUI(self):
        # Main layout - vertical box layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        table_layout_widget = QWidget()
        table_layout_widget.setObjectName("table_layout_widget")
        table_layout_widget.setStyleSheet("""
            #table_layout_widget {
                background-color: transparent;                            
            }
        """)

        table_layout = QVBoxLayout(table_layout_widget)
        table_layout.setContentsMargins(50, 40, 50, 30)
        table_layout.setSpacing(10)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)
        top_widget = QWidget()
        top_widget.setGraphicsEffect(self.create_shadow())
        top_widget.setLayout(top_layout)
        top_layout.setContentsMargins(20, 20, 20, 20)  # Left, Top, Right, Bottom
        top_widget.setStyleSheet("background-color: white;")

        search_container = QHBoxLayout()
        search_container.setSpacing(10)
        search_logo = QSvgWidget(resource_path("Images/search.svg"))
        search_logo.setFixedSize(25, 25)  # Makes the SVG 20x20 pixels

        container = QWidget()
        container.setGraphicsEffect(self.create_shadow())

        container.setFixedSize(40, 40)  # Fixed container size (includes padding)
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)  # No margins - let shadow be visible
        container_layout.addWidget(search_logo, alignment=Qt.AlignCenter)

        container.setStyleSheet("""
            background-color: #d80737;
            border-radius: 5px; 
        """)

        container.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        search_line = QWidget()
        search_line_layout = QHBoxLayout(search_line)
        search_line_layout.setSpacing(10)
        search_line_layout.setAlignment(Qt.AlignLeft)
        search_line.setStyleSheet("background-color: #fbfefe; max-width: 350px; max-height: 40px; border-radius: 5px;")
        search_line.setGraphicsEffect(self.create_shadow())

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search driver")
        self.search_box.setFixedHeight(20)
        self.search_box.setFixedWidth(300)
        self.search_box.setStyleSheet(
            "border: none; background-color: transparent; font-family: 'Poppins'; font-size: 14px;")
        self.search_box.returnPressed.connect(self.filter_table)
        search_line_layout.addWidget(self.search_box)

        btn_clear = QPushButton()
        btn_clear.setIcon(QIcon(resource_path('Images/clear.svg')))  # Directly use QIcon with SVG path
        btn_clear.setFixedSize(20, 20)
        btn_clear.setToolTip("Clear search")
        btn_clear.clicked.connect(self.clear_search)
        btn_clear.setStyleSheet("""
            QPushButton {
                border: none;
                background: transparent;
            }
            QPushButton:hover {
                background: rgba(0, 0, 0, 0.1);
            }
        """)
        search_line_layout.addStretch()
        search_line_layout.addWidget(btn_clear)

        search_container.addWidget(container)
        search_container.addWidget(search_line)
        search_container.addStretch()

        logo_label = QLabel()
        logo_label.setPixmap(QPixmap(resource_path("Images/logo.png")))
        top_layout.addLayout(search_container)
        top_layout.addWidget(logo_label)

        functions_layout = QHBoxLayout()
        functions_layout.setSpacing(15)

        drivers_label = QLabel("Drivers")
        drivers_label.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins';")

        btn_add_driver = QPushButton("  Add Driver")
        btn_add_driver.clicked.connect(self.add_driver)
        btn_add_driver.setFixedSize(150, 40)

        btn_add_driver.setIcon(QIcon(resource_path("Images/add.svg")))
        btn_add_driver.setIconSize(QSize(30, 30))

        btn_add_driver.setCursor(Qt.PointingHandCursor)
        btn_add_driver.setGraphicsEffect(self.create_shadow())

        btn_add_driver.setStyleSheet("""
            QPushButton {
                background-color: #d80737;
                color: white;
                border-radius: 5px;
                padding: 8px 12px;
                font-family: 'Poppins';
                font-size: 14px;
                border: none;
                                     font-weight: 500;
            }
            QPushButton:hover {
                background-color: #c20631;  /* Darker green on hover */
            }
            QPushButton:pressed {
                background-color: #c20631;  /* Even darker when pressed */
            }
            QPushButton::icon {
                padding-left: 5px;  /* Space between icon and text */
            }
        """)

        self.btn_toggle_filter = QPushButton()
        self.btn_toggle_filter.setIcon(QIcon(resource_path("Images/filter.svg")))
        self.btn_toggle_filter.setToolTip("Toggle filters")
        self.btn_toggle_filter.setCheckable(True)
        self.btn_toggle_filter.setChecked(True)
        self.btn_toggle_filter.setFixedSize(40, 40)
        self.btn_toggle_filter.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_filter.setStyleSheet("""
            QPushButton {
                background-color: #f0f0f0;
                border-radius: 5px;
                border: none;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
            QPushButton:checked {
                background-color: #d0d0d0;
            }
        """)
        self.btn_toggle_filter.setGraphicsEffect(self.create_shadow())

        functions_layout.addWidget(drivers_label)
        functions_layout.addStretch()
        functions_layout.addWidget(self.btn_toggle_filter)
        functions_layout.addWidget(btn_add_driver)

        tabbed_pane = QWidget()
        tabbed_pane.setFixedWidth(400)
        tabbed_pane_layout = QHBoxLayout(tabbed_pane)
        tabbed_pane_layout.setSpacing(20)
        self.activeDriver_btn = QPushButton("Active")
        self.inactiveDriver_btn = QPushButton("Inactive")
        self.allDriver_btn = QPushButton("All")
        tabbed_pane_layout.addWidget(self.activeDriver_btn)
        tabbed_pane_layout.addWidget(self.inactiveDriver_btn)
        tabbed_pane_layout.addWidget(self.allDriver_btn)

        self.activeDriver_btn.setFixedWidth(100)
        self.inactiveDriver_btn.setFixedWidth(100)
        self.allDriver_btn.setFixedWidth(120)

        self.activeDriver_btn.setStyleSheet(self.inactive_style)
        self.inactiveDriver_btn.setStyleSheet(self.inactive_style)
        self.allDriver_btn.setStyleSheet(self.inactive_style)

        self.activeDriver_btn.clicked.connect(lambda: self.set_active_button(self.activeDriver_btn, 'Active'))
        self.inactiveDriver_btn.clicked.connect(lambda: self.set_active_button(self.inactiveDriver_btn, 'Inactive'))
        self.allDriver_btn.clicked.connect(lambda: self.set_active_button(self.allDriver_btn, 'All'))

        self.filter_group = QGroupBox()
        self.filter_group.setObjectName("filterGroup")
        self.filter_group.setStyleSheet("""
            QGroupBox#filterGroup {
                border: 1px solid #ddd;
                border-radius: 5px;
                font-family: 'Poppins';
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
            }
            QGroupBox * {
                font-family: 'Poppins';
                font-size: 13px; border: none; border-radius: 5px;                   
            }
        """)
        self.filter_group.setFixedHeight(200)

        # Main filter layout
        filter_layout = QVBoxLayout(self.filter_group)
        # filter_layout.setContentsMargins(15, 15, 15, 15)
        filter_layout.setSpacing(10)

        self.status_cb = QComboBox()
        self.status_cb.addItems(["active", "inactive", "all"])

        # Date range row
        date_layout = QHBoxLayout()
        date_layout.setSpacing(10)
        date_layout.addWidget(QLabel("Date Range:"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        # self.date_from.setDate(QDate.currentDate().addMonths(-1))
        earliest_driver_date = self.get_earliest_driver_date_from_db()

        if earliest_driver_date:
            # Convert datetime.date to QDate
            self.date_from.setDate(
                QDate(earliest_driver_date.year, earliest_driver_date.month, earliest_driver_date.day))
        self.date_from.setStyleSheet("padding: 3px;")
        date_layout.addWidget(self.date_from, 1)  # Stretch factor 1

        date_layout.addWidget(QLabel("To:"))

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setStyleSheet("padding: 3px;")
        date_layout.addWidget(self.date_to, 1)  # Stretch factor 1
        filter_layout.addLayout(date_layout)

        # Assigned by row
        admin_layout = QHBoxLayout()
        admin_layout.setSpacing(10)
        admin_layout.addWidget(QLabel("Added By:"))
        self.admin_cb = QComboBox()
        self.admin_cb.setStyleSheet("padding: 3px;")
        admin_layout.addWidget(self.admin_cb, 1)  # Stretch factor 1
        filter_layout.addLayout(admin_layout)

        # Sort by row
        sort_layout = QHBoxLayout()
        sort_layout.setSpacing(10)
        sort_layout.addWidget(QLabel("Sort by:"))
        self.sort_cb = QComboBox()
        self.sort_cb.addItem("None")
        self.sort_cb.addItem("First Name (A-Z)")
        self.sort_cb.addItem("Last Name (A-Z)")
        self.sort_cb.addItem("Registration Date (Newest First)")
        self.sort_cb.addItem("Registration Date (Oldest First)")
        self.sort_cb.setStyleSheet("padding: 3px;")
        sort_layout.addWidget(self.sort_cb, 1)  # Stretch factor 1
        filter_layout.addLayout(sort_layout)

        # Button row
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.filter_btn = QPushButton("Filter")
        self.filter_btn.clicked.connect(self.on_filter_clicked)
        self.filter_btn.setStyleSheet("""
            QPushButton {
                background-color: #d80737;
                color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                border: none; min-width: 100px;
            }
            QPushButton:hover {
                background-color: #c20631;
            }
        """)
        self.filter_btn.setGraphicsEffect(self.create_shadow())
        btn_layout.addWidget(self.filter_btn)

        self.clear_filter_btn = QPushButton("Clear")
        self.clear_filter_btn.clicked.connect(self.clear_filter)
        self.clear_filter_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        self.clear_filter_btn.setGraphicsEffect(self.create_shadow())
        btn_layout.addWidget(self.clear_filter_btn)

        btn_layout.addStretch()  # Push buttons to the left

        self.generate_report_btn = QPushButton("Generate Report")
        self.generate_report_btn.clicked.connect(self.generate_report)
        self.generate_report_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                border: none; min-width: 100px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
        """)
        self.generate_report_btn.setGraphicsEffect(self.create_shadow())
        btn_layout.addWidget(self.generate_report_btn)

        filter_layout.addLayout(btn_layout)


        # --------------------------------------------------------------------------------------
        # Table widget
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "Driver ID", "Last Name", "First Name", "Date Registered", "Unit Assigned", "Action"
        ])
        self.table.cellClicked.connect(self.show_driver_details)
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

        table_layout.addLayout(functions_layout)
        table_layout.addWidget(tabbed_pane)
        table_layout.addWidget(self.filter_group)
        table_layout.addWidget(self.table)

        # Add all sections to main layout
        main_layout.addWidget(top_widget)
        main_layout.addWidget(table_layout_widget)


        # Set stretch factors to make table take remaining space
        main_layout.setStretch(0, 0)  # Top bar doesn't stretch
        main_layout.setStretch(1, 0)  # Functions bar doesn't stretch
        main_layout.setStretch(2, 0)  # Functions bar doesn't stretch
        main_layout.setStretch(3, 1)  # Table takes all remaining space

        self.set_active_button(self.activeDriver_btn, 'Active')
        self.setLayout(main_layout)

        self.btn_toggle_filter.clicked.connect(self.toggle_filter_group)

    def toggle_filter_group(self):
        """Toggle the visibility of the filter widget"""
        self.filter_group.setVisible(self.btn_toggle_filter.isChecked())
        # Adjust the layout spacing when filters are hidden
        if not self.btn_toggle_filter.isChecked():
            self.layout().setStretch(3, 0)  # Remove stretch from filter area
        else:
            self.layout().setStretch(3, 1)  # Restore stretch

    def set_active_button(self, button, status):
        # Reset all buttons to inactive style
        self.allDriver_btn.setStyleSheet(self.inactive_style)
        self.activeDriver_btn.setStyleSheet(self.inactive_style)
        self.inactiveDriver_btn.setStyleSheet(self.inactive_style)

        # Set the clicked button to active style
        button.setStyleSheet(self.active_style)
        self.active_button = button
        if status == 'Active':
            self.status_cb.setCurrentIndex(0)
            self.on_filter_clicked()
        elif status == 'Inactive':
            self.status_cb.setCurrentIndex(1)
            self.on_filter_clicked()
        elif status == 'All':
            self.status_cb.setCurrentIndex(2)
            self.on_filter_clicked()

        # load the query
        # set the status dropdown to the respective status

    def create_shadow(self, blur_radius=20, x_offset=2, y_offset=5, color=QColor(220, 220, 220, 255)):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        return shadow

    def clear_search(self):
        """Clear the search box and show all rows in the table"""
        self.search_box.clear()
        for row in range(self.table.rowCount()):
            self.table.setRowHidden(row, False)

    def load_admin_names(self):
        """Load admin usernames into the combo box"""
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            with conn.cursor() as cur:
                cur.execute("SELECT ADMIN_USERNAME FROM ADMIN ORDER BY ADMIN_USERNAME")
                self.admin_cb.addItem("All Admins", "")  # First item is "All Admins"
                for (admin_username,) in cur.fetchall():
                    self.admin_cb.addItem(admin_username, admin_username)  # Store username as data
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load admin options: {e}")
        finally:
            conn.close()

    def add_driver(self):
        self.switch_page_callback('add_driver')

    def filter_table(self):
        search_text = self.search_box.text().lower()

        # Show all rows before filtering
        for row in range(self.table.rowCount()):
            self.table.setRowHidden(row, False)

        for row in range(self.table.rowCount()):
            driver_id_item = self.table.item(row, 0)
            lname_item = self.table.item(row, 1)
            fname_item = self.table.item(row, 2)

            if not driver_id_item or not lname_item or not fname_item:
                continue  # Skip incomplete rows

            driver_id = driver_id_item.text().lower()
            full_name = f"{fname_item.text().lower()} {lname_item.text().lower()}"

            # Hide row if search text is not in either ID or name
            if search_text not in driver_id and search_text not in full_name:
                self.table.setRowHidden(row, True)
        # self.search_box.clear()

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

    def load_data(self, query=None, params=None):
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            if query:
                cursor.execute(query, params)
            else:
                cursor.execute("""
                        SELECT 
                            d.DRIVER_ID, 
                            d.DRIVER_LNAME, 
                            d.DRIVER_FNAME, 
                            d.DRIVER_DATE_REGISTERED, 
                            d.IS_ACTIVE,
                            u.UNIT_ID
                        FROM DRIVER d
                        LEFT JOIN (
                            SELECT 
                                DRIVER_ID, 
                                UNIT_ID,
                                ROW_NUMBER() OVER (PARTITION BY DRIVER_ID ORDER BY START_DATE DESC) as rn
                            FROM DRIVER_UNIT_ASSIGNMENT
                            WHERE STATUS = 'Assigned'
                        ) u ON d.DRIVER_ID = u.DRIVER_ID AND u.rn = 1
                        WHERE d.IS_ACTIVE = TRUE
                        ORDER BY d.DRIVER_ID DESC
                    """)

            self.drivers = cursor.fetchall()
            self.table.setRowCount(len(self.drivers))
            self.table.setEditTriggers(QTableWidget.NoEditTriggers)

            # Modern table styling with rounded corners and border
            self.table.setStyleSheet("""
                QTableWidget {
                    background-color: white;
                    border: 1px solid #e0e0e0;
                    border-radius: 20px;
                    gridline-color: transparent;
                    font-family: 'Poppins';
                    font-size: 14px;
                }

                QHeaderView {
                    background-color: transparent;
                    border: none;
                    border-top-left-radius: 20px;
                    border-top-right-radius: 20px;
                }

                QHeaderView::section {
                    background-color: #2c3e50;
                    color: white;
                    border: none;
                    font-weight: 500;
                    font-family: 'Poppins';
                    font-size: 14px;
                }

                QTableWidget::item {
                    padding: 10px;
                    border-bottom: 1px solid #f0f0f0;
                }

                QTableWidget::item:selected {
                    background-color: #e3f2fd;
                    color: black;
                }

                /* Corner button styling */
                QTableCornerButton::section {
                    background-color: #2c3e50;
                    border-top-left-radius: 20px;
                }
            """)

            header = self.table.horizontalHeader()
            header.setFixedHeight(60)  # Increase header height for better spacing
            header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # Align text left + vertically centered
            header.setStyleSheet("""
                QHeaderView::section {
                    padding: 16px 8px;  /* 12px top/bottom, 8px left/right */
                }
            """)

            # Additional visual settings
            self.table.setShowGrid(False)
            self.table.verticalHeader().setVisible(False)
            self.table.setAlternatingRowColors(True)

            # Modern font settings
            font = QFont()
            font.setFamily("Poppins")
            font.setPointSize(14)
            self.table.setFont(font)

            header = self.table.horizontalHeader()
            header.setSectionResizeMode(QHeaderView.Stretch)
            header.setDefaultAlignment(Qt.AlignLeft)
            self.table.verticalHeader().setDefaultSectionSize(40)
            self.table.verticalHeader().setVisible(False)

            # Column resize modes
            header.setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID
            header.setSectionResizeMode(1, QHeaderView.ResizeToContents)  # Last Name
            header.setSectionResizeMode(2, QHeaderView.ResizeToContents)  # First Name
            header.setSectionResizeMode(3, QHeaderView.ResizeToContents)  # Date
            header.setSectionResizeMode(4, QHeaderView.ResizeToContents)  # Unit
            header.setSectionResizeMode(5, QHeaderView.ResizeToContents)  # Action

            for row_idx, (driver_id, lname, fname, date_registered, status, unit_id) in enumerate(self.drivers):
                # Driver ID
                id_item = QTableWidgetItem(str(driver_id))
                id_item.setData(Qt.UserRole, driver_id)
                id_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(row_idx, 0, id_item)

                # Last Name
                lname_item = QTableWidgetItem(lname)
                lname_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(row_idx, 1, lname_item)

                # First Name
                fname_item = QTableWidgetItem(fname)
                fname_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(row_idx, 2, fname_item)

                # Date Registered
                date_item = QTableWidgetItem(str(date_registered))
                date_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(row_idx, 3, date_item)

                # Unit ID
                unit_item = QTableWidgetItem(str(unit_id) if unit_id else "None")
                unit_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                if not unit_id:
                    unit_item.setForeground(QColor("#e74c3c"))  # Red for missing units
                self.table.setItem(row_idx, 4, unit_item)

                # Action button
                action_btn = QPushButton("Assign Unit" if unit_id is None else "Switch Unit")
                action_btn.setFixedSize(120, 32)
                action_btn.setCursor(Qt.PointingHandCursor)
                action_btn.clicked.connect(lambda _, row=row_idx: self.handle_assign_unit(row))

                action_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #3498db;
                        color: white;
                        border: none;
                        border-radius: 5px;
                        font-size: 12px;
                        font-family: 'Poppins';
                    }
                    QPushButton:hover {
                        background-color: #2980b9;
                    }
                    QPushButton:disabled {
                        background-color: #95a5a6;
                        color: #ecf0f1;
                    }
                """)

                if not status:
                    action_btn.setDisabled(True)
                    action_btn.setText("Inactive")

                self.table.setCellWidget(row_idx, 5, action_btn)

            # Additional table settings
            self.table.setSelectionBehavior(QTableWidget.SelectRows)
            self.table.setSelectionMode(QTableWidget.SingleSelection)
            self.table.setFocusPolicy(Qt.NoFocus)
            self.table.resizeRowsToContents()  # Auto-size to content

            # Set column widths
            header = self.table.horizontalHeader()

            # Set unit_id (column 0) to a fixed width (e.g., 100px)
            header.setSectionResizeMode(0, QHeaderView.Fixed)  # Fixed width for Unit ID
            header.resizeSection(0, 100)  # Set width to 100 pixels

            # Let other columns stretch to fill available space
            for col in range(1, self.table.columnCount()):
                header.setSectionResizeMode(col, QHeaderView.Stretch)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load data: {e}")
        finally:
            conn.close()

    # method that receive when u click action_btn (for assign)
    def handle_assign_unit(self, row):
        driver_id = self.table.item(row, 0).data(Qt.UserRole)

        # Pass the driver_id and admin_id to the dialog

        select_unit_dialog = Select_Unit_Page(self.admin_id, driver_id, None)
        if select_unit_dialog.exec_() == QDialog.Accepted:
            self.refresh()

    def show_driver_details(self, row, column):
        driver_id = self.table.item(row, 0).data(Qt.UserRole)
        print(driver_id)

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("""
                    SELECT 
                        d.*, 
                        a.ADMIN_USERNAME 
                    FROM 
                        DRIVER d
                    JOIN 
                        ADMIN a 
                    ON 
                        d.ADMIN_ID = a.ADMIN_ID
                    WHERE 
                        d.DRIVER_ID = %s
                """, (driver_id,))

            self.driver_data = cursor.fetchone()
            print(f"Driver data fetched: {self.driver_data}")
            if self.driver_data:
                # switch to driver_details_window page
                self.switch_page_callback("driver_details", self.driver_data)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load details: {e}")
        finally:
            conn.close()

    def refresh(self, _=None):
        self.search_box.clear()  # Clear any previous search
        self.table.clearContents()  # Clear the table's existing rows
        self.load_data()  # Reload from the database

    def on_filter_clicked(self):
        for row in range(self.table.rowCount()):
            self.table.setRowHidden(row, False)
        status = self.status_cb.currentText()
        added_by_admin = self.admin_cb.currentData()
        sort_by = self.sort_cb.currentText()

        # Check if user selected a date different from the dummy minimum
        date_from = (
            self.date_from.date().toString("yyyy-MM-dd")
            if self.date_from.date() != self.date_from.minimumDate()
            else None
        )

        date_to = (
            self.date_to.date().toString("yyyy-MM-dd")
            if self.date_to.date() != self.date_to.minimumDate()
            else None
        )

        self.filter_drivers(status, date_from, date_to, added_by_admin, sort_by)

    def get_earliest_driver_date_from_db(self) -> date | None:
        """
        Connects to the PostgreSQL database and fetches the minimum
        driver_date_registered.
        Returns a datetime.date object or None if no date is found or an error occurs.
        """
        conn = None
        earliest_date = None
        try:
            conn = self.connect_to_db()
            cur = conn.cursor()
            cur.execute("SELECT MIN(driver_date_registered) FROM public.driver;")
            result = cur.fetchone()
            if result and result[0]:
                earliest_date = result[0]  # This will be a datetime.date object
            cur.close()
        except (Exception, psycopg2.Error) as error:
            print(f"Error while fetching earliest driver date: {error}")
            # Handle error appropriately, maybe log it or show a message to the user
        finally:
            if conn:
                conn.close()
        return earliest_date

    def clear_filter(self):
        # Reset ComboBoxes
        # self.status_cb.setCurrentIndex(0)  # Clears the combo box selection
        if hasattr(self, 'admin_cb') and hasattr(self.admin_cb, 'setCurrentIndex'):
            self.admin_cb.setCurrentIndex(0)  # Clears the admin input text field
        if hasattr(self, 'sort_cb') and hasattr(self.sort_cb, 'setCurrentIndex'):
            self.sort_cb.setCurrentIndex(0)  # Clears the sort combo box selection

        # Reset DatePickers
        earliest_driver_date = self.get_earliest_driver_date_from_db()

        if earliest_driver_date:
            # Convert datetime.date to QDate
            self.date_from.setDate(
                QDate(earliest_driver_date.year, earliest_driver_date.month, earliest_driver_date.day))
        else:
            # Fallback if no date is found or error occurs (e.g., set to one month ago)
            self.date_from.setDate(QDate.currentDate().addMonths(-1))
            print("Could not retrieve earliest driver date, using default.")

        self.date_to.setDate(QDate.currentDate())

        # Reload data
        if hasattr(self, 'on_filter_clicked'):
            # self.load_data()
            self.on_filter_clicked()
        else:
            print("Warning: load_data method not found.")

    def filter_drivers(self, status='active', date_from=None, date_to=None, added_by_admin=None, sort_by=None):
        query = """
            SELECT d.DRIVER_ID, d.DRIVER_LNAME, d.DRIVER_FNAME, d.DRIVER_DATE_REGISTERED, d.IS_ACTIVE,
                u.UNIT_ID
            FROM DRIVER d
            LEFT JOIN (
                SELECT DISTINCT ON (DRIVER_ID) DRIVER_ID, UNIT_ID
                FROM DRIVER_UNIT_ASSIGNMENT
                WHERE STATUS = 'Assigned'
                ORDER BY DRIVER_ID, START_DATE DESC
            ) u ON d.DRIVER_ID = u.DRIVER_ID
            JOIN ADMIN a ON d.ADMIN_ID = a.ADMIN_ID
            WHERE 1=1
        """
        params = []

        if status != 'all':
            query += " AND d.IS_ACTIVE = %s"
            params.append(True if status == 'active' else False)

        if date_from and date_to:
            query += " AND d.DRIVER_DATE_REGISTERED BETWEEN %s AND %s"
            params.extend([date_from, date_to])

        if added_by_admin:
            query += " AND a.ADMIN_USERNAME = %s"
            params.append(added_by_admin)

        if sort_by == "First Name (A-Z)":
            query += " ORDER BY d.DRIVER_FNAME ASC"
        elif sort_by == "Last Name (A-Z)":
            query += " ORDER BY d.DRIVER_LNAME ASC"
        elif sort_by == "Registration Date (Newest First)":
            query += " ORDER BY d.DRIVER_DATE_REGISTERED DESC"
        elif sort_by == "Registration Date (Oldest First)":
            query += " ORDER BY d.DRIVER_DATE_REGISTERED ASC"

        print("Final Query:", query)
        print("Params:", params)
        self.load_data(query, params)

    def generate_report(self):
        # Get the current filtered data (either all or filtered)
        rows = []
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row):  # Only include visible rows
                row_data = []
                for col in range(self.table.columnCount() - 1):  # Skip action column
                    item = self.table.item(row, col)
                    row_data.append(item.text() if item else "")
                rows.append(row_data)

        if not rows:
            QMessageBox.warning(self, "No Data", "No data to generate report for.")
            return

        # Open file dialog to choose save location and filename
        default_filename = f"driver_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Save Driver Report",
            default_filename,
            "PDF Files (*.pdf);;All Files (*)"
        )

        if not filepath:  # User cancelled the dialog
            return

        # Ensure the file has a .pdf extension
        if not filepath.lower().endswith('.pdf'):
            filepath += '.pdf'

        try:
            # Create PDF
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", size=12)

            # Title
            pdf.cell(200, 10, txt="Driver Registration Report", ln=1, align='C')
            pdf.set_font("Arial", "", 12)
            pdf.ln(10)

            summary_parts = []

            # Status
            status = self.status_cb.currentText()
            if status != "all":
                summary_parts.append(f"{status.capitalize()} Drivers")
            else:
                summary_parts.append("All drivers")

            # Date Range
            date_from = self.date_from.date().toString("MMMM d, yyyy")
            date_to = self.date_to.date().toString("MMMM d, yyyy")
            summary_parts.append(f"registered from {date_from} to {date_to}")

            # Admin
            admin = self.admin_cb.currentText()
            if admin == "All admins":
                summary_parts.append("added by admin 'All admins'")
            else:
                summary_parts.append(f"added by admin '{admin}'")

            # Sort by
            sort_by = self.sort_cb.currentText()
            if sort_by != "None":
                summary_parts.append(f"(sorted by {sort_by})")

            # Write summary to PDF
            summary_text = "Report for " + ", ".join(summary_parts)
            print("Para check lamangs - Summary text:", summary_text)

            pdf.multi_cell(0, 10, txt=summary_text)
            pdf.ln(5)

            # Generate date
            pdf.cell(0, 10, f"Report generated: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", 0, 1)
            pdf.cell(0, 10, f"Generated by: {self.current_admin_username}", 0, 1)
            pdf.ln(10)

            # Table headers
            headers = ["Driver ID", "Last Name", "First Name", "Date Registered", "Unit Assigned"]
            col_widths = [30, 40, 40, 40, 40]

            # Set font for headers
            pdf.set_font("Arial", 'B', 10)
            for i, header in enumerate(headers):
                pdf.cell(col_widths[i], 10, txt=header, border=1)
            pdf.ln()

            # Table data
            pdf.set_font("Arial", size=10)
            for row in rows:
                for i in range(len(headers)):
                    pdf.cell(col_widths[i], 10, txt=row[i], border=1)
                pdf.ln()

            # Add total count after the table
            pdf.ln(5)  # Add some space after the table
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(0, 10, txt=f"Total Drivers: {len(rows)}", ln=1)

            # Save the PDF
            pdf.output(filepath)

            QMessageBox.information(self, "Success", f"Report saved successfully to:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate report: {str(e)}")


class DriverDetails(QWidget):
    def __init__(self, switch_page_callback, admin_id, driver_data):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.driver_data = driver_data
        self.layout = QVBoxLayout(self)
        if driver_data:
            self.initUI(driver_data)
        self.setStyleSheet("border: none; background-color: #f4f4f4;")

    def refresh(self, driver_data):
        while self.layout.count():
            child = self.layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self.driver_data = driver_data
        self.initUI(driver_data)

    def display_image(self, label, path):
        if path and os.path.exists(path):
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                label.setPixmap(
                    pixmap.scaled(label.width(), label.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            else:
                label.setText("Invalid image")
        else:
            label.setText("Image not found")

    def open_fullscreen(self, image_path):
        if not image_path or not os.path.exists(image_path):
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Image Viewer")
        dialog.setWindowModality(Qt.ApplicationModal)
        dialog.resize(800, 600)
        dialog.setStyleSheet("background-color: white;")

        # Center the dialog on the screen
        screen_geometry = QApplication.primaryScreen().geometry()
        x = (screen_geometry.width() - dialog.width()) // 2
        y = (screen_geometry.height() - dialog.height()) // 2
        dialog.move(x, y)

        layout = QVBoxLayout(dialog)
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(image_path).scaled(
            800, 600, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        label.setPixmap(pixmap)
        layout.addWidget(label)

        dialog.exec_()

    def create_shadow_frame(self, min_width, min_height):
        frame = QFrame()
        frame.setStyleSheet("""
            background-color: white;
            border-radius: 24px;
        """)
        frame.setMinimumSize(min_width, min_height)
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(15)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 50))
        frame.setGraphicsEffect(shadow)
        return frame

    def initUI(self, driver_data):
        self.layout.setContentsMargins(30, 30, 30, 30)
        self.layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content_widget = QWidget()
        scroll.setWidget(content_widget)
        main_layout = QVBoxLayout(content_widget)
        main_layout.setSpacing(50)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(60)

        # LEFT SIDE
        left_layout = QVBoxLayout()
        left_layout.setSpacing(20)

        title = QLabel("Driver’s Information")
        title.setFont(QFont("Poppins", 25, QFont.Bold))
        title.setStyleSheet("color: black;")
        left_layout.addWidget(title)

        info_frame = self.create_shadow_frame(700, 400)
        info_layout = QGridLayout()
        info_layout.setContentsMargins(40, 40, 40, 40)
        info_layout.setHorizontalSpacing(40)
        info_layout.setVerticalSpacing(50)

        labels = ["First Name:", "Last Name:", "Middle Initial:", "Phone:", "Date Registered:"]
        values = [
            driver_data[1],
            driver_data[2],
            driver_data[3],
            driver_data[4],
            driver_data[7].strftime('%Y-%m-%d') if isinstance(driver_data[7], (datetime, date)) else str(driver_data[7])
        ]

        for i, (label_text, value_text) in enumerate(zip(labels, values)):
            label = QLabel(label_text)
            label.setFont(QFont("Poppins", 11))
            label.setStyleSheet("color: black;")
            value = QLabel(value_text)
            value.setFont(QFont("Poppins", 11))
            value.setStyleSheet("color: black;")
            info_layout.addWidget(label, i, 0)
            info_layout.addWidget(value, i, 1, alignment=Qt.AlignRight)

        info_frame.setLayout(info_layout)
        left_layout.addWidget(info_frame)
        left_layout.addStretch()
        top_layout.addLayout(left_layout, 3)

        # RIGHT SIDE
        right_layout = QVBoxLayout()
        right_layout.setSpacing(30)

        logo_label = QLabel()
        logo_label.setFixedSize(400, 150)
        logo_label.setPixmap(
            QPixmap(resource_path("Images/TransTrack.png")).scaled(500, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo_label.setAlignment(Qt.AlignRight)
        right_layout.addWidget(logo_label, alignment=Qt.AlignRight)

        # Buttons
        button_row = QHBoxLayout()
        for text, callback in [("Edit", self.edit_driver),
                               ("Remove" if driver_data[11] else "Restore",
                                self.remove_driver if driver_data[11] else self.restore_driver),
                               ("Back", self.back_to_driver_data)]:
            btn = QPushButton(text)
            btn.setFixedSize(100, 35)
            btn.setFont(QFont("Poppins", 10))
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet("""
                background-color: #3b6dbd;
                color: white;
                border-radius: 8px;
            """)
            btn.clicked.connect(callback)
            button_row.addWidget(btn)
        right_layout.addLayout(button_row)

        info_boxes = [
            ("Added By:", driver_data[-1]),
            ("Status:", "Active" if driver_data[11] else "Inactive", True),
            ("Driver ID:", str(driver_data[0])),
            ("License No.:", str(driver_data[5]))
        ]

        for label_text, value_text, *status in info_boxes:
            frame = self.create_shadow_frame(320, 65)
            layout = QHBoxLayout()
            layout.setContentsMargins(20, 10, 20, 10)
            label = QLabel(label_text)
            label.setFont(QFont("Poppins", 10))
            layout.addWidget(label, alignment=Qt.AlignLeft)

            value = QLabel(value_text)
            value.setFont(QFont("Poppins", 10))
            value.setAlignment(Qt.AlignRight)
            if status:
                value.setStyleSheet("color: #a6d96a; font-weight: 600;")
            layout.addWidget(value)
            frame.setLayout(layout)
            right_layout.addWidget(frame)

        right_layout.addStretch()
        top_layout.addLayout(right_layout, 2)
        main_layout.addLayout(top_layout)

        # BOTTOM — IMAGES
        bottom_layout = QGridLayout()
        bottom_layout.setSpacing(30)
        bottom_layout.setContentsMargins(10, 10, 10, 10)

        clearance_titles = ["License Picture", "Police Clearance", "Drug Clearance", "TEAM Clearance"]
        clearance_paths = [driver_data[6], driver_data[8], driver_data[9], driver_data[10]]

        for i, (label_text, path) in enumerate(zip(clearance_titles, clearance_paths)):
            label = QLabel(label_text)
            label.setFont(QFont("Poppins", 11))
            label.setAlignment(Qt.AlignCenter)
            bottom_layout.addWidget(label, 0, i)

            box = self.create_shadow_frame(180, 220)
            img_layout = QVBoxLayout(box)
            img_layout.setContentsMargins(10, 10, 10, 10)
            img_layout.setAlignment(Qt.AlignCenter)

            img_label = QLabel()
            img_label.setFixedSize(160, 160)
            img_label.setAlignment(Qt.AlignCenter)
            self.display_image(img_label, path)

            # Click to view fullscreen
            img_label.mousePressEvent = lambda event, p=path: self.open_fullscreen(p)

            img_layout.addWidget(img_label)
            bottom_layout.addWidget(box, 1, i)

        main_layout.addLayout(bottom_layout)
        self.layout.addWidget(scroll)

    def restore_driver(self):
        print("Restore driver clicked")

    def back_to_driver_data(self):
        if self.switch_page_callback:
            self.switch_page_callback()

    # Button Functionalities inside Driver_Detail_Window
    def display_image(self, label, path):
        if path and os.path.exists(path):
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(label.width(), label.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
                label.setPixmap(scaled)
            else:
                label.setText("Invalid image")
        else:
            label.setText("Image not found")

    def edit_driver(self):
        self.switch_page_callback('edit_driver_details', self.driver_data)
        print(self.driver_data)

    def back_to_driver_data(self):
        self.switch_page_callback('driver_management')

    def remove_driver(self):
        reply = QMessageBox.question(self, "Confirm Removal", "Are you sure you want to remove this driver?",
                                     QMessageBox.Yes | QMessageBox.No)

        if reply == QMessageBox.Yes:
            try:
                conn = self.connect_to_db()
                if not conn:
                    return
                cursor = conn.cursor()

                driver_id = self.driver_data[0]

                # First, check if the driver has an assigned unit
                cursor.execute("""
                    SELECT UNIT_ID 
                    FROM DRIVER_UNIT_ASSIGNMENT 
                    WHERE DRIVER_ID = %s AND STATUS = 'Assigned'
                    ORDER BY START_DATE DESC 
                    LIMIT 1
                """, (driver_id,))
                assigned_unit = cursor.fetchone()

                if assigned_unit:
                    unit_id = assigned_unit[0]

                    # If a unit is assigned, update the assignment to terminated
                    cursor.execute("""
                        UPDATE DRIVER_UNIT_ASSIGNMENT
                        SET STATUS = 'Terminated', END_DATE = CURRENT_DATE
                        WHERE DRIVER_ID = %s AND STATUS = 'Assigned'
                    """, (driver_id,))

                    # Also, set the unit status back to available
                    cursor.execute("""
                        UPDATE UNIT
                        SET UNIT_STATUS = 'Available'
                        WHERE UNIT_ID = %s
                    """, (unit_id,))

                # Update the driver status to inactive (IS_ACTIVE = false)
                cursor.execute("""
                    UPDATE DRIVER 
                    SET IS_ACTIVE = FALSE 
                    WHERE DRIVER_ID = %s
                """, (driver_id,))

                conn.commit()
                cursor.close()
                conn.close()

                # Show success message
                QMessageBox.information(self, "Success", "Driver removed successfully.")

                # Switch back to the driver management page
                self.switch_page_callback('driver_management')

            except Exception as e:
                # Show error message if something goes wrong
                QMessageBox.critical(self, "Error", f"Failed to remove driver:\n{e}")

    def restore_driver(self):
        reply = QMessageBox.question(self, "Confirm Removal", "Are you sure you want to restore this driver?",
                                     QMessageBox.Yes | QMessageBox.No)

        if reply == QMessageBox.Yes:
            try:
                conn = self.connect_to_db()
                if not conn:
                    return
                cursor = conn.cursor()

                # Update the driver status to inactive (IS_ACTIVE = false)
                cursor.execute("""
                    UPDATE DRIVER 
                    SET IS_ACTIVE = TRUE 
                    WHERE DRIVER_ID = %s
                """, (self.driver_data[0],))

                conn.commit()
                cursor.close()
                conn.close()

                # Show success message
                QMessageBox.information(self, "Success", "Driver restored successfully.")

                # Switch back to the driver management page
                self.switch_page_callback('driver_management')

            except Exception as e:
                # Show error message if something goes wrong
                QMessageBox.critical(self, "Error", f"Failed to remove driver:\n{e}")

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


# Frame mogawas after u hit Assign btn
class Select_Unit_Page(QDialog):
    def __init__(self, admin_id, driver_id, unit_id):
        super().__init__()
        self.admin_id = admin_id
        self.driver_id = driver_id
        self.unit_id = unit_id
        self.selected_unit = None
        self.setWindowTitle("Assign Unit to Driver")
        self.setFixedSize(1000, 750)

        # Style variables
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

    def initUI(self):
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        # -------------------------------------------
        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)
        top_widget = QWidget()
        # top_widget.setGraphicsEffect(self.create_shadow())
        # top_widget.setLayout(top_layout)
        top_layout.setContentsMargins(20, 20, 20, 20)  # Left, Top, Right, Bottom
        top_widget.setStyleSheet("background-color: white;")
        top_widget.setGraphicsEffect(self.create_shadow())

        # Search components
        search_container = QHBoxLayout()
        search_container.setSpacing(10)
        search_logo = QSvgWidget(resource_path("Images/search.svg"))
        search_logo.setFixedSize(25, 25)  # Makes the SVG 20x20 pixels

        # --- Method 2: Wrap in a styled container (if background is needed) ---
        container = QWidget()
        container.setGraphicsEffect(self.create_shadow())

        container.setFixedSize(40, 40)  # Fixed container size (includes padding)
        container_layout = QHBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)  # No margins - let shadow be visible
        container_layout.addWidget(search_logo, alignment=Qt.AlignCenter)

        container.setStyleSheet("""
            background-color: #d80737;
            border-radius: 5px; 
        """)

        # Ensure container has proper size policy
        container.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        search_line = QWidget()
        search_line_layout = QHBoxLayout(search_line)
        search_line_layout.setSpacing(10)
        search_line_layout.setAlignment(Qt.AlignLeft)
        search_line.setStyleSheet("background-color: #fbfefe; max-width: 350px; max-height: 40px; border-radius: 5px;")
        search_line.setGraphicsEffect(self.create_shadow())

        self.search_rec = QLineEdit()
        self.search_rec.setPlaceholderText("Search Unit")
        self.search_rec.setFixedHeight(20)
        self.search_rec.setFixedWidth(300)
        self.search_rec.setStyleSheet(
            "border: none; background-color: transparent; font-family: 'Poppins'; font-size: 14px;")
        self.search_rec.returnPressed.connect(self.filter_units)
        search_line_layout.addWidget(self.search_rec)

        btn_clear = QPushButton()
        btn_clear.setIcon(QIcon(resource_path('Images/clear.svg'))) # Directly use QIcon with SVG path
        btn_clear.setFixedSize(20, 20)
        btn_clear.setToolTip("Clear search")
        btn_clear.clicked.connect(self.clear_search)
        btn_clear.setStyleSheet("""
            QPushButton {
                border: none;
                background: transparent;
            }
            QPushButton:hover {
                background: rgba(0, 0, 0, 0.1);
            }
        """)
        search_line_layout.addStretch()
        search_line_layout.addWidget(btn_clear)

        search_btn = QPushButton("Search")
        search_btn.clicked.connect(self.filter_units)
        search_btn.setStyleSheet(
            "background-color: #fbfefe; font-family: 'Poppins'; min-width: 80px; min-height: 40px; border-radius: 5px; border: none;")
        search_btn.setGraphicsEffect(self.create_shadow())
        search_btn.setCursor(Qt.PointingHandCursor)
        search_btn.setAutoDefault(False)  # Prevent triggering on Enter
        search_btn.setDefault(False)

        search_container.addWidget(container)
        search_container.addWidget(search_line)
        search_container.addWidget(search_btn)
        search_container.addStretch()

        # Logo
        logo_label = QLabel()
        logo_label.setPixmap(QPixmap(resource_path("Images/logo.png")))

        main_layout.addLayout(search_container)

        # --------------------------------------------------

        # Header
        header = QLabel("Select Unit to Assign")
        header.setStyleSheet("""
            QLabel {
                font-weight: bold;
                font-size: 15px;
                color: #333;
                font-family: 'Poppins';
            }
        """)
        main_layout.addWidget(header)

        # Tabbed pane for filters
        tabbed_pane = QWidget()
        tabbed_pane.setFixedWidth(400)
        tabbed_pane_layout = QHBoxLayout(tabbed_pane)
        tabbed_pane_layout.setSpacing(20)

        self.all_units = QPushButton("All Units")
        self.bus = QPushButton("Bus")
        self.jeep = QPushButton("Jeep")

        tabbed_pane_layout.addWidget(self.all_units)
        tabbed_pane_layout.addWidget(self.bus)
        tabbed_pane_layout.addWidget(self.jeep)

        self.all_units.setFixedWidth(100)
        self.bus.setFixedWidth(100)
        self.jeep.setFixedWidth(100)

        # Apply initial styles
        self.all_units.setStyleSheet(self.inactive_style)
        self.bus.setStyleSheet(self.inactive_style)
        self.jeep.setStyleSheet(self.inactive_style)

        # Connect signals
        self.all_units.clicked.connect(lambda: self.set_active_button(self.all_units, 'All'))
        self.bus.clicked.connect(lambda: self.set_active_button(self.bus, 'Bus'))
        self.jeep.clicked.connect(lambda: self.set_active_button(self.jeep, 'Jeepney'))

        main_layout.addWidget(tabbed_pane, alignment=Qt.AlignCenter)

        # Scroll area for units
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)

        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setSpacing(20)
        self.scroll_layout.setContentsMargins(10, 10, 10, 10)
        self.scroll_area.setWidget(self.scroll_content)

        main_layout.addWidget(self.scroll_area)

        # Assign button
        btn_assign = QPushButton("Assign")
        btn_assign.setFixedSize(150, 40)
        btn_assign.setStyleSheet("""
            QPushButton {
                background-color: #de0f3f;
                color: white;
                border-radius: 5px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #c00e3a;
            }
        """)
        btn_assign.clicked.connect(self.assign_unit)
        main_layout.addWidget(btn_assign, alignment=Qt.AlignCenter)

        # Load initial units
        # self.load_units('All')
        self.set_active_button(self.all_units, 'All')

    def set_active_button(self, button, unit_type):
        self.all_units.setStyleSheet(self.inactive_style)
        self.bus.setStyleSheet(self.inactive_style)
        self.jeep.setStyleSheet(self.inactive_style)
        """Set the active button in the tabbed pane"""
        # if not self.search_rec.text().strip():
        #     self.load_units(unit_type_filter=unit_type, unit_id=None)

        button.setStyleSheet(self.active_style)
        self.active_button = button
        self.load_units(unit_type_filter=unit_type, unit_id=None)
        # self.search_rec.clear()

    def filter_units(self):
        unit_id = self.search_rec.text().strip().lower()  # Added strip() for safety
        if unit_id:  # Only search if there's actually text
            print(f"Searching for unit: {unit_id}")
            self.load_units(unit_type_filter=None, unit_id=unit_id)
        else:
            # If search box is empty, show all units based on current filter
            current_filter = self.active_button.text() if self.active_button else "All Units"
            filter_map = {
                "All Units": "All",
                "Bus": "Bus",
                "Jeep": "Jeepney"
            }
            self.load_units(unit_type_filter=filter_map.get(current_filter, "All"))

    def clear_search(self):
        self.search_rec.clear()
        current_filter = self.active_button.text() if self.active_button else "All Units"
        filter_map = {
            "All Units": "All",
            "Bus": "Bus",
            "Jeep": "Jeepney"
        }
        self.load_units(unit_type_filter=filter_map.get(current_filter, "All"))

    def create_shadow(self):
        """Create shadow effect for unit cards"""
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(10)
        shadow.setXOffset(2)
        shadow.setYOffset(2)
        shadow.setColor(QColor(0, 0, 0, 100))
        return shadow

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

    def load_units(self, unit_type_filter="All", unit_id=None):
        print(f"Loading units - filter: {unit_type_filter}, unit_id: {unit_id}")
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            print(unit_id, 'Naay na dawat pag enter search')
            if unit_id:  # Explicit check for non-None unit_id
                cursor.execute("""
                    SELECT  
                        u.UNIT_ID, 
                        u.UNIT_TYPE,
                        u.UNIT_STATUS
                    FROM 
                        UNIT u
                    WHERE 
                        u.UNIT_ID = %s
                """, (unit_id,))

                units = cursor.fetchall()

                if not units:
                    QMessageBox.information(self, "Not Found", f"Unit with ID {unit_id} not found")
                    return

                # Check if the found unit meets criteria
                unit = units[0]
                if unit[2] != 'Available':
                    QMessageBox.warning(self, "Not Available", f"Unit {unit_id} is not Available")
                    return

                # Check if unit is assigned
                cursor.execute("""
                    SELECT 1 FROM DRIVER_UNIT_ASSIGNMENT dua
                    WHERE dua.UNIT_ID = %s 
                    AND dua.STATUS = 'Assigned'
                """, (unit_id,))
                if cursor.fetchone():
                    QMessageBox.warning(self, "Assigned", f"Unit {unit_id} is already assigned to a driver")
                    return

                # If we get here, the unit is valid - proceed to display
                units = [unit]  # Use just this unit for display
                print(units, 'kani ang ma display')
            else:
                # Original logic for when no unit_id is specified
                if unit_type_filter == "All":
                    cursor.execute("""
                        SELECT u.UNIT_ID, u.UNIT_TYPE, u.UNIT_STATUS 
                        FROM UNIT u
                        WHERE u.UNIT_STATUS = 'Available'
                        AND NOT EXISTS (
                            SELECT 1 FROM DRIVER_UNIT_ASSIGNMENT dua
                            WHERE dua.UNIT_ID = u.UNIT_ID 
                            AND dua.STATUS = 'Assigned'
                        )
                        ORDER BY u.UNIT_ID ASC
                    """)
                else:
                    cursor.execute("""
                        SELECT u.UNIT_ID, u.UNIT_TYPE, u.UNIT_STATUS 
                        FROM UNIT u
                        WHERE u.UNIT_TYPE = %s
                        AND u.UNIT_STATUS = 'Available'
                        AND NOT EXISTS (
                            SELECT 1 FROM DRIVER_UNIT_ASSIGNMENT dua
                            WHERE dua.UNIT_ID = u.UNIT_ID 
                            AND dua.STATUS = 'Assigned'
                        )
                        ORDER BY u.UNIT_ID ASC
                    """, (unit_type_filter,))

                units = cursor.fetchall()
            print(units)

            # Clear previous widgets
            for i in reversed(range(self.scroll_layout.count())):
                widget = self.scroll_layout.itemAt(i).widget()
                if widget:
                    widget.setParent(None)

            grid_container = QWidget()
            grid_layout = QGridLayout(grid_container)
            grid_layout.setHorizontalSpacing(20)
            grid_layout.setVerticalSpacing(20)
            grid_layout.setContentsMargins(10, 10, 10, 10)

            img_width = 150
            img_height = 100
            id_label_height = 30
            max_items_per_row = 5

            self.unit_frames = []

            for index, unit in enumerate(units):
                unit_id, unit_type, unit_status = unit

                # Create wrapper widget with colored background based on status
                wrapper = QWidget()
                wrapper.setFixedSize(img_width + 20, img_height + id_label_height + 20)
                wrapper.setStyleSheet("background-color: lightgreen; border-radius: 5px;")
                wrapper.setGraphicsEffect(self.create_shadow())

                unit_frame = QFrame(wrapper)
                unit_frame.setFixedSize(img_width + 10, img_height + id_label_height + 15)
                unit_frame.setStyleSheet("QFrame { background: transparent; border: none; }")
                unit_frame.move(5, 5)
                unit_frame.mousePressEvent = lambda event, uid=unit_id, uf=unit_frame: self.unit_clicked(uid, uf)
                self.unit_frames.append(unit_frame)

                # Image logic
                image_path = resource_path("Images/bus.png") if unit_type == "Bus" else resource_path("Images/jeep.png")

                img_label = QLabel(unit_frame)
                pixmap = QPixmap(image_path)
                if not pixmap.isNull():
                    pixmap = pixmap.scaled(img_width, img_height, Qt.KeepAspectRatio)
                    img_label.setPixmap(pixmap)
                else:
                    img_label.setText("NO IMAGE")

                img_label.setGeometry(5, 5, img_width, img_height)
                img_label.setStyleSheet("background: transparent; border: none;")
                img_label.setAlignment(Qt.AlignCenter)

                # ID Label
                id_label = QLabel(f"UNIT ID: {unit_id}", unit_frame)
                id_label.setStyleSheet("font-size: 12px; background: transparent; border: none;")
                id_label.adjustSize()
                label_x_offset = 5 + (img_width - id_label.width()) // 2
                id_label.move(label_x_offset, img_height + 10)

                # Add the wrapper to grid layout
                row = index // max_items_per_row
                col = index % max_items_per_row
                grid_layout.addWidget(wrapper, row, col)

            self.scroll_layout.addWidget(grid_container)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error loading units: {e}")
        finally:
            conn.close()

    def unit_clicked(self, unit_id, unit_frame):
        """Handle when a unit is clicked"""
        self.selected_unit = unit_id

        # Reset all frames to transparent
        for frame in self.unit_frames:
            frame.parent().setStyleSheet("background-color: lightgreen; border-radius: 5px;")

        # Highlight the clicked frame
        unit_frame.parent().setStyleSheet("""
            background-color: rgba(173, 216, 230, 150);
            border-radius: 5px;
            border: 2px solid blue;
        """)

    def assign_unit(self):
        if not self.selected_unit:
            QMessageBox.warning(self, "Error", "Please select a unit first.")
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            # 1. Verify unit is available
            cursor.execute("""
                SELECT UNIT_STATUS FROM UNIT WHERE UNIT_ID = %s
            """, (self.selected_unit,))
            result = cursor.fetchone()

            if not result:
                QMessageBox.warning(self, "Error", "Unit not found!")
                return

            unit_status = result[0]

            if unit_status != 'Available':
                QMessageBox.warning(self, "Error",
                                    f"Cannot assign unit - current status: {unit_status}")
                return

            # 2. Check if driver already has an active assignment
            cursor.execute("""
                SELECT UNIT_ID FROM DRIVER_UNIT_ASSIGNMENT 
                WHERE DRIVER_ID = %s AND STATUS = 'Assigned'
            """, (self.driver_id,))
            existing_assignment = cursor.fetchone()

            if existing_assignment:
                # Terminate previous assignment
                cursor.execute("""
                    UPDATE DRIVER_UNIT_ASSIGNMENT
                    SET END_DATE = CURRENT_DATE, STATUS = 'Switched'
                    WHERE DRIVER_ID = %s AND STATUS = 'Assigned'
                """, (self.driver_id,))

                # Set previous unit back to Available
                cursor.execute("""
                    UPDATE UNIT
                    SET UNIT_STATUS = 'Available'
                    WHERE UNIT_ID = %s
                """, (existing_assignment[0],))

            # 3. Create new assignment
            cursor.execute("""
                INSERT INTO DRIVER_UNIT_ASSIGNMENT (
                    DRIVER_ID, UNIT_ID, START_DATE, STATUS, ADMIN_ID
                ) VALUES (%s, %s, CURRENT_DATE, 'Assigned', %s)
            """, (self.driver_id, self.selected_unit, self.admin_id))

            # 4. Update unit status to Not Available
            cursor.execute("""
                UPDATE UNIT
                SET UNIT_STATUS = 'Not Available'
                WHERE UNIT_ID = %s
            """, (self.selected_unit,))

            conn.commit()
            QMessageBox.information(self, "Success",
                                    f"Unit {self.selected_unit} assigned to driver {self.driver_id}")
            self.accept()

        except Exception as e:
            conn.rollback()
            error_msg = str(e).replace("\n", " ")
            print(f"Database error: {error_msg}")  # Debug logging
            QMessageBox.critical(self, "Error",
                                 f"Failed to assign unit:\n{error_msg}")
        finally:
            conn.close()




