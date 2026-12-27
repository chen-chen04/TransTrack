from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sys, psycopg2
from dotenv import load_dotenv
import os
from datetime import datetime
from utils import resource_path
from fpdf import FPDF

load_dotenv()


class Unit_Assignment_History(QWidget):
    def __init__(self, switch_page_callback=None, admin_id=None, unit_id=None):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.unit_id = unit_id
        self.current_admin_username = self.get_admin_username()
        self.setWindowTitle("Unit Assignment History")
        self.initUI()
        self.load_filter_options()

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

    def get_earliest_start_date(self):
        """Fetch the earliest start_date from driver_unit_assignment table."""
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()
            cursor.execute("SELECT MIN(start_date) FROM driver_unit_assignment;")
            result = cursor.fetchone()
            cursor.close()
            conn.close()

            if result and result[0]:
                return QDate.fromString(str(result[0]), "yyyy-MM-dd")
        except Exception as e:
            print("Database error:", e)

        # Fallback if no date found or error occurred
        return QDate.currentDate().addMonths(-1)

    def initUI(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(50, 50, 50, 50)
        main_layout.setSpacing(25)
        self.setStyleSheet("""
            QPushButton:hover {
                    background-color: rgba(200, 200, 200, 50);
                    border-radius: 5px;
            }
            /* Pressed effect */
            QPushButton:pressed {
                background-color: rgba(150, 150, 150, 70);
            }
        """)

        header_layout = QHBoxLayout()
        title = QLabel("Assignment History")
        title.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins'; color: #2c3e50")
        header_layout.addWidget(title)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)

        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.back_to_previous_page)
        btn_back.setGraphicsEffect(self.create_shadow())
        btn_back.setCursor(Qt.PointingHandCursor)
        header_layout.addWidget(btn_back)
        btn_back.setStyleSheet("""
            QPushButton {
                background-color: white; min-width: 100px; height: 30px; font-family: 'Poppins'; font-size: 13px; border: none; border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
            QPushButton:checked {
                background-color: #d0d0d0;
            }
        """)

        info_layout = QHBoxLayout()
        self.unit_info_label = QLabel()
        self.unit_info_label.setStyleSheet("""
            QLabel {
                font-size: 17px;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px; color: #2c3e50;
            }
        """)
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
        info_layout.addWidget(self.unit_info_label)
        info_layout.addWidget(self.btn_toggle_filter)
        main_layout.addLayout(info_layout)

        # Filter Group Box
        self.filter_group = QGroupBox()
        self.filter_group.setObjectName("filterGroup")
        self.filter_group.setStyleSheet("""
            QGroupBox#filterGroup {
                border: 1px solid #ddd;
                border-radius: 10px;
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
        self.filter_group.setGraphicsEffect(self.create_shadow())
        filter_layout = QFormLayout()

        # Status filter
        self.status_combo = QComboBox()
        self.status_combo.addItems(["All", "Ongoing", "Switched", "Terminated"])
        self.status_combo.setGraphicsEffect(self.create_shadow())
        filter_layout.addRow("Status:", self.status_combo)

        # # Date range filter
        # self.date_from = QDateEdit()
        # self.date_from.setCalendarPopup(True)
        # self.date_from.setDate(QDate.currentDate().addMonths(-1))
        # self.date_to = QDateEdit()
        # self.date_to.setCalendarPopup(True)
        # self.date_to.setDate(QDate.currentDate())
        # self.date_to.setGraphicsEffect(self.create_shadow())

        # Date range filter
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(self.get_earliest_start_date())  # Use DB value
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setGraphicsEffect(self.create_shadow())

        date_layout = QHBoxLayout()
        date_layout.addWidget(self.date_from)
        date_layout.addWidget(QLabel("to"))
        date_layout.addWidget(self.date_to)
        filter_layout.addRow("Date Range:", date_layout)

        # Driver filter
        self.driver_combo = QComboBox()
        self.driver_combo.setGraphicsEffect(self.create_shadow())
        self.driver_combo.addItem("All Drivers", None)
        filter_layout.addRow("Driver:", self.driver_combo)

        # Admin filter
        self.admin_combo = QComboBox()

        self.admin_combo.addItem("All Admins", None)
        self.admin_combo.setGraphicsEffect(self.create_shadow())
        filter_layout.addRow("Assigned By:", self.admin_combo)

        # Sort by
        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "Start Date (Newest First)",
            "Start Date (Oldest First)",
            "End Date (Newest First)",
            "End Date (Oldest First)",
            "Driver Name (A-Z)",
            "Driver Name (Z-A)"
        ])
        self.sort_combo.setGraphicsEffect(self.create_shadow())
        filter_layout.addRow("Sort By:", self.sort_combo)

        # Filter buttons
        # Filter buttons
        button_layout = QHBoxLayout()
        self.filter_button = QPushButton("Filter")
        self.filter_button.setStyleSheet("""
            QPushButton {
                background-color: #d80737;
                color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                max-width: 100px; min-width: 100px;
            }
            QPushButton:hover {
                background-color: #c20631;
            }
        """)
        self.filter_button.setGraphicsEffect(self.create_shadow())
        self.filter_button.clicked.connect(self.apply_filters)
        self.clear_button = QPushButton("Clear Filters")
        self.clear_button.clicked.connect(self.clear_filters)
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                min-width: 100px;
                max-width: 100px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        self.clear_button.setGraphicsEffect(self.create_shadow())
        self.report_button = QPushButton("Export PDF")
        self.report_button.clicked.connect(self.generate_pdf_report)
        self.report_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                border: none; max-width: 100px; min-width: 100px;
            }
            QPushButton:hover {
                background-color: #0b7dda;
            }
        """)
        self.report_button.setGraphicsEffect(self.create_shadow())
        button_layout.addWidget(self.filter_button)
        button_layout.addWidget(self.clear_button)
        button_layout.addStretch()
        button_layout.addWidget(self.report_button)
        filter_layout.addRow(button_layout)

        self.filter_group.setLayout(filter_layout)
        main_layout.addWidget(self.filter_group)

        # Table to show assignment history
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Driver", "Start Date", "End Date", "Status", "Assigned By"])

        # Configure table appearance
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet("""
            QTableWidget {
                font-size: 12px;
            }
            QHeaderView::section {
                background-color: #e0e0e0;
                padding: 5px;
                font-weight: bold;
            }
        """)

        main_layout.addWidget(self.table)
        self.setLayout(main_layout)
        self.load_data()
        self.btn_toggle_filter.clicked.connect(self.toggle_filter_group)

    def create_shadow(self, blur_radius=20, x_offset=2, y_offset=5, color=QColor(220, 220, 220, 255)):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        return shadow

    def toggle_filter_group(self):
        """Toggle the visibility of the filter widget"""
        self.filter_group.setVisible(self.btn_toggle_filter.isChecked())
        # Adjust the layout spacing when filters are hidden
        if not self.btn_toggle_filter.isChecked():
            self.layout().setStretch(3, 0)  # Remove stretch from filter area
        else:
            self.layout().setStretch(3, 1)  # Restore stretch

    def back_to_previous_page(self):
        self.switch_page_callback('assignments')

    def generate_pdf_report(self):
        """Generate a PDF report based on current filters and table data"""
        if self.table.rowCount() == 0:
            QMessageBox.warning(self, "Warning", "No data to generate report")
            return
        rows = []
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row):  # Only include visible rows
                row_data = []
                for col in range(self.table.columnCount()):
                    item = self.table.item(row, col)
                    row_data.append(item.text() if item else "")
                rows.append(row_data)

        if not rows:
            QMessageBox.warning(self, "No Data", "No data to generate report for.")
            return

        # Open file dialog to choose save location and filename
        default_filename = f"unit_assignment_H_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Save Unit Assignment History Report",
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
            pdf.cell(200, 10, txt=f"Unit Assignment History Report for UNIT {self.unit_id}", ln=1, align='C')
            pdf.set_font("Arial", "", 12)
            pdf.ln(10)

            summary_parts = []

            # Status
            status = self.status_combo.currentText()
            if status != "All":
                summary_parts.append(f"Status: '{status.capitalize()}' assignment")
            else:
                summary_parts.append("Status: 'All' assignments")

            # Date Range
            date_from = self.date_from.date().toString("MMMM d, yyyy")
            date_to = self.date_to.date().toString("MMMM d, yyyy")
            summary_parts.append(f"date from {date_from} to {date_to}")

            # Admin
            admin = self.admin_combo.currentText()
            if admin == "All admins":
                summary_parts.append("assigned by admin 'All admins'")
            else:
                summary_parts.append(f"assigned by admin '{admin}'")

            # Sort by
            sort_by = self.sort_combo.currentText()
            if sort_by != "None":
                summary_parts.append(f"(sorted by {sort_by})")
            driver = self.driver_combo.currentText()
            if driver == 'All Drivers':
                summary_parts.append(f"for all drivers")
            else:
                summary_parts.append(f"for {driver.capitalize()}")

            # Add report metadata
            # pdf.cell(0, 10, f"Report generated on: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", 0, 1)
            # pdf.cell(0, 10, f"Generated by: {self.current_admin_username}", 0, 1)
            # pdf.ln(10)

            # Write summary to PDF
            summary_text = "Report for " + ", ".join(summary_parts)
            pdf.multi_cell(0, 10, txt=summary_text)
            pdf.ln(5)

            # Generate date
            pdf.cell(0, 10, f"Report generated: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", 0, 1)
            pdf.cell(0, 10, f"Generated by: {self.current_admin_username}", 0, 1)
            pdf.ln(10)

            # Add table headers
            headers = ["Driver", "Start Date", "End Date", "Status", "Assigned By"]
            col_widths = [50, 30, 40, 40, 30]  # Adjust as needed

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
            pdf.cell(0, 10, txt=f"Total rows: {len(rows)}", ln=1)

            # Save the PDF
            pdf.output(filepath)

            QMessageBox.information(self, "Success", f"Report saved successfully to:\n{filepath}")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate PDF: {str(e)}")

    # [Rest of the methods remain unchanged: load_filter_options, connect_to_db,
    # apply_filters, clear_filters, load_data, map_status]

    def load_filter_options(self):
        """Load driver and admin options for the dropdowns"""
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            with conn.cursor() as cur:
                # Load drivers for this unit
                cur.execute("""
                    SELECT DISTINCT d.DRIVER_ID, d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS driver_name
                    FROM DRIVER_UNIT_ASSIGNMENT dua
                    JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                    WHERE dua.UNIT_ID = %s
                    ORDER BY driver_name
                """, (self.unit_id,))

                for driver_id, driver_name in cur.fetchall():
                    self.driver_combo.addItem(driver_name, driver_id)

                # Load admins who assigned this unit
                cur.execute("""
                    SELECT DISTINCT a.ADMIN_ID, a.ADMIN_USERNAME
                    FROM DRIVER_UNIT_ASSIGNMENT dua
                    JOIN ADMIN a ON dua.ADMIN_ID = a.ADMIN_ID
                    WHERE dua.UNIT_ID = %s
                    ORDER BY a.ADMIN_USERNAME
                """, (self.unit_id,))

                for admin_id, admin_username in cur.fetchall():
                    self.admin_combo.addItem(admin_username, admin_id)

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load filter options: {e}")
        finally:
            conn.close()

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

    def apply_filters(self):
        """Apply the selected filters and reload data"""
        self.load_data()

    def clear_filters(self):
        """Reset all filters to default values"""
        self.status_combo.setCurrentIndex(0)
        self.date_from.setDate(self.get_earliest_start_date())
        self.date_to.setDate(QDate.currentDate())
        self.driver_combo.setCurrentIndex(0)
        self.admin_combo.setCurrentIndex(0)
        self.sort_combo.setCurrentIndex(0)
        self.load_data()

        # def load_data(self):
        if not self.unit_id:
            QMessageBox.warning(self, "Warning", "No unit ID provided")
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            with conn.cursor() as cur:
                # Get current unit info and active assignment
                cur.execute("""
                    SELECT 
                        u.UNIT_ID, 
                        u.UNIT_TYPE, 
                        COALESCE(d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME, 'No Driver Assigned') AS driver_name
                    FROM UNIT u
                    LEFT JOIN (
                        SELECT * FROM DRIVER_UNIT_ASSIGNMENT
                        WHERE UNIT_ID = %s AND STATUS = 'Assigned'
                        ORDER BY START_DATE DESC
                        LIMIT 1
                    ) dua ON u.UNIT_ID = dua.UNIT_ID
                    LEFT JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                    WHERE u.UNIT_ID = %s
                """, (self.unit_id, self.unit_id))

                unit_info = cur.fetchone()
                if unit_info:
                    unit_id, unit_type, driver_name = unit_info
                    self.unit_info_label.setText(
                        f"Unit ID: {unit_id} | Unit Type: {unit_type} | Current Driver: {driver_name}"
                    )
                else:
                    self.unit_info_label.setText(f"No unit found with ID: {self.unit_id}")
                    return

                # Build the filtered query
                query = """
                    SELECT 
                        d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS driver_name,
                        dua.START_DATE,
                        dua.END_DATE,
                        dua.STATUS,
                        a.ADMIN_USERNAME
                    FROM DRIVER_UNIT_ASSIGNMENT dua
                    JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                    JOIN ADMIN a ON dua.ADMIN_ID = a.ADMIN_ID
                    WHERE dua.UNIT_ID = %s
                """
                params = [self.unit_id]

                # Apply status filter
                status_map = {
                    "Ongoing": ("Assigned", None),
                    "Switched": ("Switched", "NOT NULL"),
                    "Terminated": ("Terminated", None)
                }
                current_status = self.status_combo.currentText()
                if current_status != "All":
                    status_value, end_date_condition = status_map[current_status]
                    query += " AND dua.STATUS = %s"
                    params.append(status_value)
                    if end_date_condition:
                        query += f" AND dua.END_DATE IS {end_date_condition}"

                # Apply date range filter
                date_from = self.date_from.date().toString("yyyy-MM-dd")
                date_to = self.date_to.date().toString("yyyy-MM-dd")
                query += " AND dua.START_DATE BETWEEN %s AND %s"
                params.extend([date_from, date_to])

                # Apply driver filter
                driver_id = self.driver_combo.currentData()
                if driver_id:
                    query += " AND dua.DRIVER_ID = %s"
                    params.append(driver_id)

                # Apply admin filter
                admin_id = self.admin_combo.currentData()
                if admin_id:
                    query += " AND dua.ADMIN_ID = %s"
                    params.append(admin_id)

                # Apply sorting
                sort_options = {
                    0: "dua.START_DATE DESC",
                    1: "dua.START_DATE ASC",
                    2: "dua.END_DATE DESC NULLS LAST",
                    3: "dua.END_DATE ASC NULLS LAST",
                    4: "driver_name ASC",
                    5: "driver_name DESC"
                }
                query += " ORDER BY " + sort_options[self.sort_combo.currentIndex()]

                # Execute the filtered query
                cur.execute(query, params)
                assignments = cur.fetchall()
                self.table.setRowCount(len(assignments))
                self.table.setGraphicsEffect(self.create_shadow())

                for row_idx, (driver_name, start_date, end_date, status, admin_username) in enumerate(assignments):
                    status_display = self.map_status(status, end_date)

                    # Create items and set alignment
                    items = [
                        QTableWidgetItem(driver_name),
                        QTableWidgetItem(start_date.strftime("%Y-%m-%d")),
                        QTableWidgetItem(end_date.strftime("%Y-%m-%d") if end_date else "Ongoing"),
                        QTableWidgetItem(status_display),
                        QTableWidgetItem(admin_username)
                    ]

                    for col, item in enumerate(items):
                        item.setTextAlignment(Qt.AlignCenter)
                        self.table.setItem(row_idx, col, item)

        except Exception as e:
            QMessageBox.critical(self, "Query Error", f"Failed to load unit assignment history: {e}")
        finally:
            conn.close()

    def load_data(self):
        if not self.unit_id:
            QMessageBox.warning(self, "Warning", "No unit ID provided")
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            with conn.cursor() as cur:
                # Get current unit info and active assignment
                cur.execute("""
                    SELECT 
                        u.UNIT_ID, 
                        u.UNIT_TYPE, 
                        COALESCE(d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME, 'No Driver Assigned') AS driver_name
                    FROM UNIT u
                    LEFT JOIN (
                        SELECT * FROM DRIVER_UNIT_ASSIGNMENT
                        WHERE UNIT_ID = %s AND STATUS = 'Assigned'
                        ORDER BY START_DATE DESC
                        LIMIT 1
                    ) dua ON u.UNIT_ID = dua.UNIT_ID
                    LEFT JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                    WHERE u.UNIT_ID = %s
                """, (self.unit_id, self.unit_id))

                unit_info = cur.fetchone()
                if unit_info:
                    unit_id, unit_type, driver_name = unit_info
                    self.unit_info_label.setText(
                        f"Unit ID: {unit_id} | Unit Type: {unit_type} | Current Driver: {driver_name}"
                    )
                else:
                    self.unit_info_label.setText(f"No unit found with ID: {self.unit_id}")
                    return

                # Build the filtered query
                query = """
                    SELECT 
                        d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS driver_name,
                        dua.START_DATE,
                        dua.END_DATE,
                        dua.STATUS,
                        a.ADMIN_USERNAME
                    FROM DRIVER_UNIT_ASSIGNMENT dua
                    JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                    JOIN ADMIN a ON dua.ADMIN_ID = a.ADMIN_ID
                    WHERE dua.UNIT_ID = %s
                """
                params = [self.unit_id]

                # Apply status filter
                status_map = {
                    "Ongoing": ("Assigned", None),
                    "Switched": ("Switched", "NOT NULL"),
                    "Terminated": ("Terminated", None)
                }
                current_status = self.status_combo.currentText()
                if current_status != "All":
                    status_value, end_date_condition = status_map[current_status]
                    query += " AND dua.STATUS = %s"
                    params.append(status_value)
                    if end_date_condition:
                        query += f" AND dua.END_DATE IS {end_date_condition}"

                # Apply date range filter
                date_from = self.date_from.date().toString("yyyy-MM-dd")
                date_to = self.date_to.date().toString("yyyy-MM-dd")
                query += " AND dua.START_DATE BETWEEN %s AND %s"
                params.extend([date_from, date_to])

                # Apply driver filter
                driver_id = self.driver_combo.currentData()
                if driver_id:
                    query += " AND dua.DRIVER_ID = %s"
                    params.append(driver_id)

                # Apply admin filter
                admin_id = self.admin_combo.currentData()
                if admin_id:
                    query += " AND dua.ADMIN_ID = %s"
                    params.append(admin_id)

                # Apply sorting
                sort_options = {
                    0: "dua.START_DATE DESC",
                    1: "dua.START_DATE ASC",
                    2: "dua.END_DATE DESC NULLS LAST",
                    3: "dua.END_DATE ASC NULLS LAST",
                    4: "driver_name ASC",
                    5: "driver_name DESC"
                }
                query += " ORDER BY " + sort_options[self.sort_combo.currentIndex()]

                # Execute the filtered query
                cur.execute(query, params)
                assignments = cur.fetchall()
                self.table.setRowCount(len(assignments))

                # Apply the same styling as in populate_table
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

                    QTableCornerButton::section {
                        background-color: #2c3e50;
                        border-top-left-radius: 20px;
                    }
                """)

                # Configure header
                header = self.table.horizontalHeader()
                header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                header.setFixedHeight(40)
                header.setStyleSheet("""
                    QHeaderView::section {
                        padding: 10px 8px;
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
                """)

                # Set additional table properties
                self.table.setAlternatingRowColors(True)
                self.table.setSelectionBehavior(QTableView.SelectRows)
                self.table.setSelectionMode(QTableView.SingleSelection)

                # Set font
                font = QFont()
                font.setFamily("Poppins")
                font.setPointSize(12)
                self.table.setFont(font)

                # Set grid style
                self.table.setShowGrid(False)

                # Set column widths to stretch
                header.setSectionResizeMode(QHeaderView.Stretch)

                # Set row height
                self.table.verticalHeader().setDefaultSectionSize(40)
                self.table.verticalHeader().setVisible(False)

                for row_idx, (driver_name, start_date, end_date, status, admin_username) in enumerate(assignments):
                    status_display = self.map_status(status, end_date)

                    # Create items and set alignment
                    items = [
                        QTableWidgetItem(driver_name),
                        QTableWidgetItem(start_date.strftime("%Y-%m-%d")),
                        QTableWidgetItem(end_date.strftime("%Y-%m-%d") if end_date else "Ongoing"),
                        QTableWidgetItem(status_display),
                        QTableWidgetItem(admin_username)
                    ]

                    for col, item in enumerate(items):
                        item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                        self.table.setItem(row_idx, col, item)

        except Exception as e:
            QMessageBox.critical(self, "Query Error", f"Failed to load unit assignment history: {e}")
        finally:
            conn.close()

    def map_status(self, status, end_date):
        status_mapping = {
            'Assigned': 'Ongoing' if end_date is None else 'Completed',
            'Switched': 'Switched',
            'Terminated': 'Terminated'
        }
        return status_mapping.get(status, status)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Unit_Assignment_History(unit_id=10)  # Test with unit ID 6
    # window.resize(1000, 700)
    window.show()
    sys.exit(app.exec_())
