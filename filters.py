from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QDateEdit,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QApplication, QMessageBox
)
from PyQt5.QtCore import QDate
import psycopg2
import sys
from dotenv import load_dotenv
import os
load_dotenv()


class DriverFilterWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Driver Filter")
        self.resize(800, 500)
        self.conn = self.connect_db()
        self.init_ui()
        self.filter_drivers()  # Default: active drivers

    def init_ui(self):
        layout = QVBoxLayout()

        # Filter controls
        filter_layout = QHBoxLayout()

        self.status_cb = QComboBox()
        self.status_cb.addItems(["active", "inactive", "all"])
        filter_layout.addWidget(QLabel("Status:"))
        filter_layout.addWidget(self.status_cb)

        self.date_from = QDateEdit()
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("yyyy-MM-dd")
        self.date_from.setDate(QDate(2000, 1, 1))  # dummy value, won't be used
        self.date_from.setMinimumDate(QDate(2000, 1, 1))
        self.date_from.setSpecialValueText("")  # shows blank
        self.date_from.setDate(self.date_from.minimumDate())  # force blank
        filter_layout.addWidget(QLabel("From:"))
        filter_layout.addWidget(self.date_from)

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("yyyy-MM-dd")
        self.date_to.setDate(QDate(2000, 1, 1))
        self.date_to.setMinimumDate(QDate(2000, 1, 1))
        self.date_to.setSpecialValueText("")
        self.date_to.setDate(self.date_to.minimumDate())
        filter_layout.addWidget(QLabel("To:"))
        filter_layout.addWidget(self.date_to)

        self.admin_input = QLineEdit()
        filter_layout.addWidget(QLabel("Added by Admin:"))
        filter_layout.addWidget(self.admin_input)

        self.sort_cb = QComboBox()
        self.sort_cb.addItem("None")
        self.sort_cb.addItem("First Name (A-Z)")
        self.sort_cb.addItem("Last Name (A-Z)")
        self.sort_cb.addItem("Registration Date (Newest First)")
        self.sort_cb.addItem("Registration Date (Oldest First)")
        filter_layout.addWidget(QLabel("Sort by:"))
        filter_layout.addWidget(self.sort_cb)



        self.filter_btn = QPushButton("Filter")
        self.filter_btn.clicked.connect(self.on_filter_clicked)
        filter_layout.addWidget(self.filter_btn)

        layout.addLayout(filter_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Status", "Registered At", "Added By"])
        layout.addWidget(self.table)

        self.setLayout(layout)

    def connect_db(self):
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

    def filter_drivers(self, status='active', date_from=None, date_to=None, added_by_admin=None, sort_by=None):
        query = """
            SELECT d.DRIVER_ID, d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS full_name, 
                CASE WHEN d.IS_ACTIVE THEN 'Active' ELSE 'Inactive' END AS status, 
                d.DRIVER_DATE_REGISTERED, a.ADMIN_USERNAME
            FROM DRIVER d
            JOIN ADMIN a ON d.ADMIN_ID = a.ADMIN_ID
            WHERE 1=1
        """
        params = []

        if status != 'all':
            query += " AND d.IS_ACTIVE = %s"
            params.append(True if status == 'active' else False)

        # Only filter by date if both are provided
        if date_from and date_to:
            query += " AND d.DRIVER_DATE_REGISTERED BETWEEN %s AND %s"
            params.extend([date_from, date_to])

        if added_by_admin:
            query += " AND a.ADMIN_USERNAME ILIKE %s"
            params.append(f"%{added_by_admin}%")

        # Sorting logic
        if sort_by == "First Name (A-Z)":
            query += " ORDER BY d.DRIVER_FNAME ASC"
        elif sort_by == "Last Name (A-Z)":
            query += " ORDER BY d.DRIVER_LNAME ASC"
        elif sort_by == "Registration Date (Newest First)":
            query += " ORDER BY d.DRIVER_DATE_REGISTERED DESC"
        elif sort_by == "Registration Date (Oldest First)":
            query += " ORDER BY d.DRIVER_DATE_REGISTERED ASC"

        with self.conn.cursor() as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

        self.table.setRowCount(0)
        for row_idx, row in enumerate(rows):
            self.table.insertRow(row_idx)
            for col_idx, value in enumerate(row):
                self.table.setItem(row_idx, col_idx, QTableWidgetItem(str(value)))

    def on_filter_clicked(self):
        status = self.status_cb.currentText()
        admin = self.admin_input.text().strip()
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

        self.filter_drivers(status, date_from, date_to, admin, sort_by)



if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DriverFilterWidget()
    window.show()
    sys.exit(app.exec_())
