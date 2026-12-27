import os
import sys
from datetime import datetime
import psycopg2
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QFrame, QPushButton,
    QVBoxLayout, QHBoxLayout, QDateEdit, QSizePolicy, QHeaderView,
    QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox, QComboBox
)
from PyQt5.QtCore import Qt, QDate
from fpdf import FPDF
from dotenv import load_dotenv

load_dotenv()


class Unit_Tire_History(QWidget):
    def __init__(self, unit_id=None, parent=None):
        super().__init__(parent)
        self.unit_id = unit_id
        self.initUI()
        self.load_tire_history()

    def initUI(self):
        # Main layout with proper spacing and margins
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # Title
        title = QLabel("Tire History")
        title.setStyleSheet("""
            font-size: 20px; 
            font-weight: bold; 
            font-family: 'Poppins';
        """)
        main_layout.addWidget(title)

        # Filter controls layout
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(15)

        # Filter controls
        lbl_select_date = QLabel("Filter by:")
        lbl_select_date.setStyleSheet("font-family: 'Poppins';")

        # Month dropdown
        self.cmbx_month = QComboBox()
        self.cmbx_month.addItems(["All Months", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
        self.cmbx_month.setStyleSheet("""
            QComboBox {
                background-color: white;
                border-radius: 5px;
                padding: 8px;
                font-family: 'Poppins';
                min-width: 120px;
            }
        """)

        # Year dropdown
        self.cmbx_year = QComboBox()
        self.cmbx_year.addItems(["All Years"] + [str(year) for year in range(2020, 2030)])
        self.cmbx_year.setCurrentText(str(QDate.currentDate().year()))
        self.cmbx_year.setStyleSheet("""
            QComboBox {
                background-color: white;
                border-radius: 5px;
                padding: 8px;
                font-family: 'Poppins';
                min-width: 120px;
            }
        """)

        # Export button
        btn_export = QPushButton("Export Report")
        btn_export.setFixedSize(150, 40)
        btn_export.setStyleSheet("""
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
                background-color: #c20631;
            }
            QPushButton:pressed {
                background-color: #c20631;
            }
        """)
        btn_export.clicked.connect(self.export_tire_history)

        # Add widgets to filter layout
        filter_layout.addWidget(lbl_select_date)
        filter_layout.addWidget(self.cmbx_month)
        filter_layout.addWidget(self.cmbx_year)
        filter_layout.addStretch()
        filter_layout.addWidget(btn_export)

        # Table setup with enhanced styling
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(
            ["Tire ID", "Driver Name", "Position", "Start Date", "End Date", "Status", "Admin"])

        # Apply consistent styling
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
            QTableCornerButton::section {
                background-color: #2c3e50;
                border-top-left-radius: 20px;
            }
        """)

        header = self.table.horizontalHeader()
        header.setFixedHeight(60)
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header.setStyleSheet("""
            QHeaderView::section {
                padding: 16px 8px;
            }
        """)

        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.table.setMinimumHeight(300)

        # Connect signals
        self.cmbx_month.currentIndexChanged.connect(self.load_tire_history)
        self.cmbx_year.currentIndexChanged.connect(self.load_tire_history)

        # Add widgets to main layout
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.table, 1)  # Table takes most space

    def safe_strftime(self, date_value, date_format='%Y-%m-%d'):
        """Safe date formatting that handles None values"""
        if date_value is None:
            return "N/A"
        try:
            return date_value.strftime(date_format)
        except AttributeError:
            return "N/A"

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

    def load_tire_history(self):
        """Load tire history data for the current unit with optional month/year filtering"""
        if not self.unit_id:
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            # Build the query with optional month/year filtering
            query = """
                SELECT 
                    ta.TIRE_ID,
                    d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_NAME,
                    tp.POSITION_NAME,
                    ta.T_ASSIGNMENT_START_DATE,
                    ta.T_ASSIGNMENT_END_DATE,
                    ta.T_ASSIGNMENT_STATUS,
                    a.ADMIN_USERNAME
                FROM TIRE_ASSIGNMENT ta
                JOIN DRIVER_UNIT_ASSIGNMENT dua ON ta.ASSIGNMENT_ID = dua.ASSIGNMENT_ID
                JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                JOIN UNIT u ON dua.UNIT_ID = u.UNIT_ID
                LEFT JOIN TIRE_POSITION tp ON ta.POSITION_ID = tp.POSITION_ID
                LEFT JOIN ADMIN a ON ta.ADMIN_ID = a.ADMIN_ID
                WHERE u.UNIT_ID = %s
            """

            params = [self.unit_id]

            # Apply month filter if not "All Months"
            month = self.cmbx_month.currentIndex()  # 0 = "All Months"
            year = self.cmbx_year.currentText()

            if month > 0:  # A specific month is selected
                query += " AND EXTRACT(MONTH FROM ta.T_ASSIGNMENT_START_DATE) = %s"
                params.append(month)  # month is already 1-12 since index 0 is "All"

            if year != "All Years":
                query += " AND EXTRACT(YEAR FROM ta.T_ASSIGNMENT_START_DATE) = %s"
                params.append(int(year))

            query += " ORDER BY ta.T_ASSIGNMENT_START_DATE DESC"

            cursor.execute(query, params)
            tire_history = cursor.fetchall()

            self.table.setRowCount(len(tire_history))

            for row_idx, history in enumerate(tire_history):
                (tire_id, driver_name, position,
                 start_date, end_date, status, admin) = history

                self.table.setItem(row_idx, 0, QTableWidgetItem(str(tire_id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(driver_name))
                self.table.setItem(row_idx, 2, QTableWidgetItem(position if position else "N/A"))
                self.table.setItem(row_idx, 3, QTableWidgetItem(self.safe_strftime(start_date)))
                self.table.setItem(row_idx, 4, QTableWidgetItem(self.safe_strftime(end_date)))
                self.table.setItem(row_idx, 5, QTableWidgetItem(status))
                self.table.setItem(row_idx, 6, QTableWidgetItem(admin if admin else "N/A"))

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load tire history: {str(e)}")
        finally:
            if conn:
                conn.close()

    def export_tire_history(self):
        """Export tire history to PDF with improved styling"""
        if self.table.rowCount() == 0:
            QMessageBox.warning(self, "Export Error", "No data to export.")
            return

        # Create default filename
        export_date = datetime.now().strftime("%Y-%m-%d")
        default_filename = f"unit_{self.unit_id}_tire_history_{export_date}.pdf"

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save PDF", default_filename, "PDF Files (*.pdf)"
        )
        if not file_path:
            return

        # Create PDF with improved styling
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)

        # Header
        pdf.set_font("Arial", "B", 16)
        pdf.set_text_color(44, 62, 80)  # Dark blue-gray
        pdf.cell(0, 10, f"Tire History Report (Unit ID: {self.unit_id})", 0, 1, "C")

        # Filter information
        pdf.set_font("Arial", "", 12)
        pdf.set_text_color(0, 0, 0)  # Black

        month_filter = self.cmbx_month.currentText()
        year_filter = self.cmbx_year.currentText()
        filter_text = "Showing: "
        if month_filter != "All Months":
            filter_text += f"Month: {month_filter} "
        if year_filter != "All Years":
            filter_text += f"Year: {year_filter}"
        if filter_text == "Showing: ":
            filter_text = "Showing: All records"

        pdf.cell(0, 10, filter_text, 0, 1, "C")
        pdf.cell(0, 10, f"Generated on: {export_date}", 0, 1, "C")
        pdf.ln(10)

        # Table headers
        pdf.set_font("Arial", "B", 12)
        pdf.set_fill_color(220, 220, 220)  # Light gray
        col_widths = [20, 40, 25, 25, 25, 25, 20]  # Adjusted column widths

        headers = ["Tire ID", "Driver", "Position", "Start Date", "End Date", "Status", "Admin"]
        for i, header in enumerate(headers):
            pdf.cell(col_widths[i], 10, header, 1, 0, "C", 1)
        pdf.ln()

        # Table rows
        pdf.set_font("Arial", "", 11)
        for row in range(self.table.rowCount()):
            for col in range(self.table.columnCount()):
                item = self.table.item(row, col)
                text = item.text() if item else ""
                pdf.cell(col_widths[col], 8, text, 1, 0, "L")
            pdf.ln()

        try:
            pdf.output(file_path)
            QMessageBox.information(self, "Success", f"Report successfully exported to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export PDF:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Unit_Tire_History(unit_id=20)
    window.resize(1000, 700)
    window.show()
    sys.exit(app.exec_())