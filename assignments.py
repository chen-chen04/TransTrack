from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtSvg import *
from PyQt5.QtPrintSupport import QPrinter
from PyQt5.QtGui import QTextDocument, QTextCursor, QTextTableFormat, QTextCharFormat, QFont
from PyQt5.QtCore import QMarginsF
from fpdf import FPDF
import sys, psycopg2
from datetime import datetime
from dotenv import load_dotenv
from utils import resource_path
import os

load_dotenv()


class Assignments(QWidget):
    def __init__(self, switch_page_callback=None, admin_id=None):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.current_admin_username = self.get_admin_username()
        self.setWindowTitle("Unit Assignments")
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
        print(self.admin_id)

    def set_active_button(self, button, status):
        # Reset all buttons to inactive style
        self.terminated_btn.setStyleSheet(self.inactive_style)
        self.current_ass_btn.setStyleSheet(self.inactive_style)
        self.switched_btn.setStyleSheet(self.inactive_style)
        self.all_ass_btn.setStyleSheet(self.inactive_style)

        # Set the clicked button to active style
        button.setStyleSheet(self.active_style)
        self.active_button = button
        if status == 'assigned':
            self.status_cb.setCurrentIndex(0)
            self.on_filter_clicked()
        elif status == 'switched':
            self.status_cb.setCurrentIndex(1)
            self.on_filter_clicked()
        elif status == 'terminated':
            self.status_cb.setCurrentIndex(2)
            self.on_filter_clicked()
        elif status == 'all':
            self.status_cb.setCurrentIndex(3)
            self.on_filter_clicked()
        print(status)
        stat = self.status_cb.currentText()
        print(stat)
        # self.load_data()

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
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        lower_layout = QVBoxLayout()
        lower_layout.setContentsMargins(50, 30, 50, 30)
        lower_layout.setSpacing(10)

        # Top bar layout (search + logo)
        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)
        top_widget = QWidget()
        top_widget.setGraphicsEffect(self.create_shadow())
        top_widget.setLayout(top_layout)
        top_layout.setContentsMargins(20, 20, 20, 20)  # Left, Top, Right, Bottom
        top_widget.setStyleSheet("background-color: white;")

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

        # Styling and shadow - IMPORTANT: Set these AFTER setting the layout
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
        # search_container.addWidget(btn_search)
        search_container.addStretch()  # Pushes everything to the left

        # Logo
        logo_label = QLabel()
        logo_label.setPixmap(QPixmap(resource_path("Images/logo.png")))
        top_layout.addLayout(search_container)
        top_layout.addWidget(logo_label)

        # Functions bar (title + buttons)
        functions_layout = QHBoxLayout()
        functions_layout.setSpacing(0)
        functions_layout.setContentsMargins(50, 40, 50, 20)

        self.drivers_label = QLabel("Current Assignments")
        self.drivers_label.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins';")

        functions_layout.addWidget(self.drivers_label)
        functions_layout.addStretch()  # Pushes buttons to the right
        # --------------------------------------------------------------------------------

        tabbed_pane_layout = QHBoxLayout()
        tabbed_pane_layout.setSpacing(40)
        tabbed_pane_layout.setContentsMargins(50, 0, 50, 0)
        self.current_ass_btn = QPushButton("Current")
        self.switched_btn = QPushButton("Switched")
        self.terminated_btn = QPushButton("Terminated")
        self.all_ass_btn = QPushButton("All")
        tabbed_pane_layout.addWidget(self.current_ass_btn)
        tabbed_pane_layout.addWidget(self.switched_btn)
        tabbed_pane_layout.addWidget(self.terminated_btn)
        tabbed_pane_layout.addWidget(self.all_ass_btn)
        tabbed_pane_layout.addStretch()

        self.current_ass_btn.setFixedWidth(100)
        self.switched_btn.setFixedWidth(100)
        self.terminated_btn.setFixedWidth(100)
        self.all_ass_btn.setFixedWidth(100)

        # Apply initial styles
        self.current_ass_btn.setStyleSheet(self.inactive_style)
        self.switched_btn.setStyleSheet(self.inactive_style)
        self.terminated_btn.setStyleSheet(self.inactive_style)
        self.all_ass_btn.setStyleSheet(self.inactive_style)

        # Connect signals
        self.current_ass_btn.clicked.connect(lambda: self.set_active_button(self.current_ass_btn, 'assigned'))
        self.switched_btn.clicked.connect(lambda: self.set_active_button(self.switched_btn, 'switched'))
        self.terminated_btn.clicked.connect(lambda: self.set_active_button(self.terminated_btn, 'terminated'))
        self.all_ass_btn.clicked.connect(lambda: self.set_active_button(self.all_ass_btn, 'all'))

        self.btn_toggle_filter = QPushButton()
        self.btn_toggle_filter.setIcon(QIcon(resource_path("Images/filter.svg")))
        self.btn_toggle_filter.setToolTip("Toggle filters")
        self.btn_toggle_filter.setCheckable(True)
        self.btn_toggle_filter.setChecked(True)  # Start with filters visible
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
        tabbed_pane_layout.addWidget(self.btn_toggle_filter)

        # --------------------------------------------------------------------------------

        # Status
        self.status_cb = QComboBox()
        self.status_cb.addItems(["assigned", "switched", "terminated", "all"])
        # filter_layout.addWidget(QLabel("Status:"))
        # filter_layout.addWidget(self.status_cb)

        # Create group box for filters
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
        filter_layout.setSpacing(10)

        # # Date range row
        # date_layout = QHBoxLayout()
        # date_layout.setSpacing(10)
        # date_layout.addWidget(QLabel("From:"))
        # self.date_from = QDateEdit()
        # self.date_from.setCalendarPopup(True)
        # self.date_from.setDate(QDate.currentDate().addMonths(-1))
        # self.date_from.setStyleSheet("padding: 3px;")
        # date_layout.addWidget(self.date_from, 1)  # Stretch factor 1

        # Date range row
        date_layout = QHBoxLayout()
        date_layout.setSpacing(10)
        date_layout.addWidget(QLabel("From:"))

        # Get the earliest start_date from the database
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()
            cursor.execute("SELECT MIN(start_date) FROM driver_unit_assignment")
            result = cursor.fetchone()
            if result and result[0]:
                earliest_date = QDate(result[0].year, result[0].month, result[0].day)
            else:
                earliest_date = QDate.currentDate().addMonths(-1)
        except Exception as e:
            print("Error fetching earliest date from DB:", e)
            earliest_date = QDate.currentDate().addMonths(-1)
        finally:
            if cursor: cursor.close()
            if conn: conn.close()

        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(earliest_date)
        self.date_from.setStyleSheet("padding: 3px;")
        date_layout.addWidget(self.date_from, 1)  # Stretch factor 1

        date_layout.addWidget(QLabel("To:"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setStyleSheet("padding: 3px;")
        date_layout.addWidget(self.date_to, 1)  # Stretch factor 1
        filter_layout.addLayout(date_layout)

        # Admin combobox row
        admin_layout = QHBoxLayout()
        admin_layout.setSpacing(10)
        admin_layout.addWidget(QLabel("Assigned by Admin:"))
        self.admin_cb = QComboBox()
        self.admin_cb.setStyleSheet("padding: 3px;")
        admin_layout.addWidget(self.admin_cb, 1)  # Stretch factor 1
        filter_layout.addLayout(admin_layout)

        # Sort by combobox row
        sort_layout = QHBoxLayout()
        sort_layout.setSpacing(10)
        sort_layout.addWidget(QLabel("Sort by:"))
        self.sort_cb = QComboBox()
        self.sort_cb.addItem("None")
        self.sort_cb.addItem("Date Added Ascending")
        self.sort_cb.addItem("Date Added Descending")
        self.sort_cb.addItem("Unit ID")
        self.sort_cb.addItem("Driver Name")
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
                min-width: 100px;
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

        # ----------------------------------------------------------------------------------

        # Table widget
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Unit ID", "Driver", "Date Started", "Assigned by", "Action"
        ])
        # self.table.cellClicked.connect(self.show_driver_details)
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

        # Add all sections to main layout
        main_layout.addWidget(top_widget)
        main_layout.addLayout(functions_layout)
        main_layout.addLayout(tabbed_pane_layout)
        lower_layout.addWidget(self.filter_group)
        lower_layout.addWidget(self.table)
        main_layout.addLayout(lower_layout)

        # Bottom buttons (Generate Report)
        # self.generate_report_btn = QPushButton("Generate Report")
        # self.generate_report_btn.clicked.connect(self.generate_report)
        # main_layout.addWidget(self.generate_report_btn)

        # Set stretch factors to make table take remaining space
        lower_layout.setStretch(0, 0)  # Top bar doesn't stretch
        lower_layout.setStretch(1, 0)  # Functions bar doesn't stretch
        lower_layout.setStretch(2, 1)  # Table takes all remaining space

        self.set_active_button(self.current_ass_btn, 'assigned')
        self.btn_toggle_filter.clicked.connect(self.toggle_filter_group)

        # Set the main layout
        self.setLayout(main_layout)

    def toggle_filter_group(self):
        """Toggle the visibility of the filter widget"""
        self.filter_group.setVisible(self.btn_toggle_filter.isChecked())
        # Adjust the layout spacing when filters are hidden
        if not self.btn_toggle_filter.isChecked():
            self.layout().setStretch(3, 0)  # Remove stretch from filter area
        else:
            self.layout().setStretch(3, 1)  # Restore stretch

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
                    self.admin_cb.addItem(admin_username, self.admin_id)  # Store username as data
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load admin options: {e}")
        finally:
            conn.close()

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
        self.load_data()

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

    def load_data(self):
        # Connect to database
        conn = self.connect_to_db()
        try:
            cur = conn.cursor()

            # Base query
            query = """
                SELECT 
                    u.unit_id, 
                    d.driver_fname || ' ' || d.driver_lname AS driver_name,
                    a.start_date,
                    a.end_date,
                    a.status,
                    adm.admin_username
                FROM driver_unit_assignment a
                INNER JOIN driver d ON a.driver_id = d.driver_id
                INNER JOIN unit u ON a.unit_id = u.unit_id
                INNER JOIN admin adm ON a.admin_id = adm.admin_id
            """

            where_clauses = []
            params = []

            # Search
            search_term = self.search_box.text().strip()
            if search_term:
                where_clauses.append("(d.driver_fname ILIKE %s OR d.driver_lname ILIKE %s OR u.unit_id::TEXT ILIKE %s)")
                params += [f"%{search_term}%", f"%{search_term}%", f"%{search_term}%"]

            # Status filter
            status = self.status_cb.currentText()
            if status != "all":
                where_clauses.append("a.status = %s")
                params.append(
                    status.capitalize())  # Capitalize because in DB it is 'Assigned', 'Switched', 'Terminated'

            # Date range filter
            if self.date_from.date() != QDate(2000, 1, 1) and self.date_to.date() != QDate(2000, 1, 1):
                where_clauses.append("a.start_date BETWEEN %s AND %s")
                params.append(self.date_from.date().toString("yyyy-MM-dd"))
                params.append(self.date_to.date().toString("yyyy-MM-dd"))

            # Admin filter - UPDATED FOR QCOMBOBOX
            admin_id = self.admin_cb.currentData()  # Get the admin ID from combo box
            print(admin_id)
            if admin_id:  # If an admin is selected (not "All Admins")
                where_clauses.append("a.admin_id = %s")
                params.append(admin_id)

            if where_clauses:
                query += " WHERE " + " AND ".join(where_clauses)

            # Sorting
            sort_option = self.sort_cb.currentText()
            if sort_option == "Date Added Ascending":
                query += " ORDER BY a.start_date ASC"
            elif sort_option == "Date Added Descending":
                query += " ORDER BY a.start_date DESC"
            elif sort_option == "Unit ID":
                query += " ORDER BY u.unit_id"
            elif sort_option == "Driver Name":
                query += " ORDER BY driver_name"

            cur.execute(query, tuple(params))
            records = cur.fetchall()

            self.populate_table(records)

            cur.close()
            conn.close()

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def populate_table(self, records):
        self.table.setRowCount(0)

        # Set modern table styling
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
                    padding: 12px;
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
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # Align text left + vertically centered
        header.setFixedHeight(40)  # Increase header height for better spacing
        header.setStyleSheet("""
            QHeaderView::section {
                padding: 10px 8px;  /* Adjust padding for better vertical centering */
            }
        """)

        # Set alternate row colors for better readability
        self.table.setAlternatingRowColors(True)

        # Set selection behavior and style
        self.table.setSelectionBehavior(QTableView.SelectRows)
        self.table.setSelectionMode(QTableView.SingleSelection)
        self.table.setStyleSheet(self.table.styleSheet() + """
            QTableWidget::item:selected {
                background-color: #e2e6ea;
                color: black;
            }
        """)

        # Set font
        font = QFont()
        font.setFamily("Poppins")
        font.setPointSize(12)
        self.table.setFont(font)

        # Set grid style
        self.table.setShowGrid(False)

        # Set column widths to stretch
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setDefaultAlignment(Qt.AlignLeft)

        # Set row height
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.verticalHeader().setVisible(False)

        status_filter = self.status_cb.currentText()

        if status_filter in ['switched', 'terminated', 'all']:
            self.table.setColumnCount(6)
            self.table.setHorizontalHeaderLabels([
                "Unit ID", "Driver", "Date Started", "Date Ended", "Status", "Assigned by"
            ])
        else:
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels([
                "Unit ID", "Driver", "Date Started", "Assigned by", "Action"
            ])

        for row_data in records:
            row = self.table.rowCount()
            self.table.insertRow(row)

            if status_filter in ['switched', 'terminated', 'all']:
                for col, data in enumerate(row_data):
                    if col == 2:
                        item = QTableWidgetItem(data.strftime('%Y-%m-%d') if data else "")
                    elif col == 3:
                        if data:
                            item = QTableWidgetItem(data.strftime('%Y-%m-%d'))
                        else:
                            item = QTableWidgetItem("Ongoing")
                    else:
                        item = QTableWidgetItem(str(data))
                    item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                    if col == 1:
                        item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                    self.table.setItem(row, col, item)

            else:
                # Special populate for 'assigned'
                item0 = QTableWidgetItem(str(row_data[0]))  # Unit ID
                item1 = QTableWidgetItem(str(row_data[1]))  # Driver Name
                item2 = QTableWidgetItem(row_data[2].strftime('%Y-%m-%d') if row_data[2] else "")  # Start Date
                item3 = QTableWidgetItem(str(row_data[5]))  # Admin Username

                item1.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)

                for idx, item in enumerate([item0, item1, item2, item3]):
                    item.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
                    self.table.setItem(row, idx, item)

                # Add View History Button with modern styling
                btn = QPushButton("View History")
                btn.setFixedSize(120, 32)
                btn.setCursor(Qt.PointingHandCursor)
                btn.setStyleSheet("""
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
                btn.clicked.connect(lambda ch, unit_id=row_data[0]: self.view_history(unit_id))
                self.table.setCellWidget(row, 4, btn)
        # Set column widths
        header = self.table.horizontalHeader()
        header.setFixedHeight(60)  # Increase header height for better spacing
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # Align text left + vertically centered
        header.setStyleSheet("""
            QHeaderView::section {
                padding: 16px 8px;  /* 12px top/bottom, 8px left/right */
            }
        """)
        self.table.resizeRowsToContents()  # Auto-size to content

        # Set unit_id (column 0) to a fixed width (e.g., 100px)
        header.setSectionResizeMode(0, QHeaderView.Fixed)  # Fixed width for Unit ID
        header.resizeSection(0, 100)  # Set width to 100 pixels

        # Let other columns stretch to fill available space
        for col in range(1, self.table.columnCount()):
            header.setSectionResizeMode(col, QHeaderView.Stretch)

    def on_filter_clicked(self):
        status = self.status_cb.currentText()
        if status == "assigned":
            self.drivers_label.setText("Current Assignments")
        elif status == "switched":
            self.drivers_label.setText("Switched Assignments")
        elif status == "terminated":
            self.drivers_label.setText("Terminated Assignments")
        else:  # All
            self.drivers_label.setText("Assignment History")
        self.load_data()

    def clear_filter(self):
        """Reset all filters to their default values"""
        self.search_box.clear()

        # Get the earliest start_date from the database
        conn = self.connect_to_db()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT MIN(start_date) FROM driver_unit_assignment")
            result = cursor.fetchone()
            if result and result[0]:
                earliest_date = result[0]
            else:
                earliest_date = QDate.currentDate().addMonths(-1)  # fallback
        except Exception as e:
            print("Database error while fetching earliest date:", e)
            earliest_date = QDate.currentDate().addMonths(-1)
        finally:
            cursor.close()
            conn.close()

        # Set date filters
        self.date_from.setDate(QDate(earliest_date.year, earliest_date.month, earliest_date.day))
        self.date_to.setDate(QDate.currentDate())

        self.admin_cb.setCurrentIndex(0)  # Reset to "All Admins"
        self.sort_cb.setCurrentIndex(0)  # Reset to "None"
        self.load_data()

    def view_history(self, unit_id):
        # QMessageBox.information(self, "History", f"View history for Unit ID {unit_id}")
        # You can open another dialog here showing all previous assignments of this unit
        self.switch_page_callback('unit_assignment_history', unit_id=unit_id)

    def generate_report(self):
        # Get the current filtered data (either all or filtered)
        rows = []
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row):  # Only include visible rows
                row_data = []
                for col in range(self.table.columnCount()):
                    # Handle button column differently
                    if col == self.table.columnCount() - 1 and self.status_cb.currentText() == 'assigned':
                        continue  # Skip the action column for assigned status
                    item = self.table.item(row, col)
                    if item:
                        row_data.append(item.text())
                    else:
                        # Handle case where cell might be a widget (like the button)
                        widget = self.table.cellWidget(row, col)
                        if widget:
                            row_data.append("")  # Empty string for widget cells
                        else:
                            row_data.append("")
                rows.append(row_data)

        if not rows:
            QMessageBox.warning(self, "No Data", "No data to generate report for.")
            return

        # Open file dialog to choose save location and filename
        default_filename = f"unit_assignment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Save Unit Assignment Report",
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
            pdf.cell(200, 10, txt="Unit Assignment Report", ln=1, align='C')
            pdf.set_font("Arial", "", 12)
            pdf.ln(10)

            summary_parts = []

            # Get current filter values
            # Status
            status = self.status_cb.currentText()
            if status != "all":
                summary_parts.append(f"Status: '{status.capitalize()}' assignments")
            else:
                summary_parts.append("Status: 'All' assignments")

            # Date Range
            date_from = self.date_from.date().toString("MMMM d, yyyy")
            date_to = self.date_to.date().toString("MMMM d, yyyy")
            summary_parts.append(f"date from {date_from} to {date_to}")

            # Admin
            admin_filter = self.admin_cb.currentText()
            if admin_filter == "All admins":
                summary_parts.append("assigned by admin 'All admins'")
            else:
                summary_parts.append(f"assigned by admin '{admin_filter}'")

            # Sort by
            sort_by = self.sort_cb.currentText()
            if sort_by != "None":
                summary_parts.append(f"(sorted by {sort_by})")

            # Write summary to PDF
            summary_text = "Report for " + ", ".join(summary_parts)
            pdf.multi_cell(0, 10, txt=summary_text)
            pdf.ln(5)

            # Generate date
            pdf.cell(0, 10, f"Report generated: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", 0, 1)
            pdf.cell(0, 10, f"Generated by: {self.current_admin_username}", 0, 1)
            pdf.ln(10)

            # Determine table headers based on status filter
            status_filter = self.status_cb.currentText()
            if status_filter in ['switched', 'terminated', 'all']:
                headers = ["Unit ID", "Driver", "Date Started", "Date Ended", "Status", "Assigned by"]
                col_widths = [30, 30, 30, 30, 30, 40]
            else:  # assigned status
                headers = ["Unit ID", "Driver", "Date Started", "Assigned by"]
                col_widths = [30, 50, 50, 50]

            # Set font for headers
            pdf.set_font("Arial", 'B', 10)
            for i, header in enumerate(headers):
                pdf.cell(col_widths[i], 10, txt=header, border=1)
            pdf.ln()

            # Table data
            pdf.set_font("Arial", size=10)
            for row in rows:
                # For assigned status, we have 5 columns in the table but only want to show 4 in the PDF
                if status_filter == 'assigned':
                    row = row[:4]  # Take only first 4 columns (skip the action column)

                for i in range(len(headers)):
                    if i < len(row):  # Ensure we don't go out of bounds
                        pdf.cell(col_widths[i], 10, txt=row[i], border=1)
                    else:
                        pdf.cell(col_widths[i], 10, txt="", border=1)
                pdf.ln()

            # Add total count after the table
            pdf.ln(5)  # Add some space after the table
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(0, 10, txt=f"Total rows: {len(rows)}", ln=1)

            # Save the PDF
            pdf.output(filepath)

            QMessageBox.information(self, "Success", f"Report saved successfully to:\n{filepath}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate report: {str(e)}")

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


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Assignments(switch_page_callback=None, admin_id=10)
    window.show()
    sys.exit(app.exec_())
