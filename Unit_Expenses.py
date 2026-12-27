import os
import sys
import psycopg2
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QFrame, QPushButton,
    QVBoxLayout, QHBoxLayout, QDateEdit, QSizePolicy, QHeaderView, QTableWidget, QTableWidgetItem,
    QFileDialog, QMessageBox, QScrollArea
)
from PyQt5.QtCore import Qt, QDate
from fpdf import FPDF
from dotenv import load_dotenv

load_dotenv()


class Unit_Expenses(QWidget):
    def __init__(self, unit_id=None, parent=None):
        super().__init__(parent)
        self.unit_id = unit_id
        self.initUI()
        self.set_default_date_range()
        self.load_expenses()

    def initUI(self):
        # Main layout with proper spacing and margins
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # Title
        title = QLabel("Unit Expenses")
        title.setStyleSheet("""
            font-size: 20px; 
            font-weight: bold; 
            font-family: 'Poppins';
        """)
        main_layout.addWidget(title)

        # Filter controls layout
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(15)

        # Date range controls
        lbl_from_date = QLabel("From:")
        lbl_from_date.setStyleSheet("font-family: 'Poppins';")

        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("yyyy-MM-dd")
        self.date_from.setMaximumDate(QDate.currentDate())
        self.date_from.setStyleSheet("""
            QDateEdit {
                background-color: white;
                border-radius: 5px;
                padding: 8px;
                font-family: 'Poppins';
                min-width: 120px;
            }
        """)

        lbl_to_date = QLabel("To:")
        lbl_to_date.setStyleSheet("font-family: 'Poppins';")

        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("yyyy-MM-dd")
        self.date_to.setMaximumDate(QDate.currentDate())
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setStyleSheet("""
            QDateEdit {
                background-color: white;
                border-radius: 5px;
                padding: 8px;
                font-family: 'Poppins';
                min-width: 120px;
            }
        """)

        # Buttons
        self.btn_load = QPushButton("Load Expenses")
        self.btn_load.setFixedSize(150, 40)
        self.btn_load.setStyleSheet("""
            QPushButton {
                background-color: #2c3e50;
                color: white;
                border-radius: 5px;
                padding: 8px 12px;
                font-family: 'Poppins';
                font-size: 14px;
                border: none;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #34495e;
            }
            QPushButton:pressed {
                background-color: #34495e;
            }
        """)
        self.btn_load.clicked.connect(self.load_expenses)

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
        btn_export.clicked.connect(self.export_report)

        # Add widgets to filter layout
        filter_layout.addWidget(lbl_from_date)
        filter_layout.addWidget(self.date_from)
        filter_layout.addWidget(lbl_to_date)
        filter_layout.addWidget(self.date_to)
        filter_layout.addStretch()
        filter_layout.addWidget(self.btn_load)
        filter_layout.addWidget(btn_export)

        # Table setup with enhanced styling
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["Date", "Product", "Quantity", "Price", "Total Amount", "Driver"])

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

        # Total expenses label
        self.lbl_total_expenses = QLabel("Total Expenses: P0.00")
        self.lbl_total_expenses.setAlignment(Qt.AlignRight)
        self.lbl_total_expenses.setStyleSheet("""
            font-weight: bold; 
            font-size: 16px;
            font-family: 'Poppins';
        """)

        # Add widgets to main layout
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.table, 1)  # Table takes most space
        main_layout.addWidget(self.lbl_total_expenses)

    def load_expenses(self):
        if not self.unit_id:
            QMessageBox.warning(self, "Warning", "No unit selected")
            return

        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            from_date = self.date_from.date().toString("yyyy-MM-dd")
            to_date = self.date_to.date().toString("yyyy-MM-dd")

            query = """
                SELECT 
                    pa.ASSIGNMENT_DATE,
                    p.PRODUCT_NAME, 
                    pa.QUANTITY, 
                    pa.PRICE_AT_ASSIGNMENT, 
                    pa.TOTAL_AMOUNT,
                    d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_NAME
                FROM PRODUCT_ASSIGNMENT pa
                JOIN DRIVER_UNIT_ASSIGNMENT dua ON pa.ASSIGNMENT_ID = dua.ASSIGNMENT_ID
                JOIN UNIT u ON dua.UNIT_ID = u.UNIT_ID
                JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                JOIN PRODUCT p ON pa.PRODUCT_ID = p.PRODUCT_ID
                WHERE u.UNIT_ID = %s
                  AND pa.ASSIGNMENT_DATE BETWEEN %s AND %s
                ORDER BY pa.ASSIGNMENT_DATE ASC;
            """
            cur.execute(query, (self.unit_id, from_date, to_date))
            records = cur.fetchall()

            self.table.setRowCount(len(records))
            total_expense = 0.0

            for row_idx, row_data in enumerate(records):
                for col_idx, col_data in enumerate(row_data):
                    item = QTableWidgetItem(str(col_data))
                    item.setFlags(item.flags() ^ Qt.ItemIsEditable)

                    # Right-align numeric columns
                    if col_idx in [2, 3, 4]:  # Quantity, Price, Total Amount
                        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

                    self.table.setItem(row_idx, col_idx, item)

                total_expense += float(row_data[4])  # Sum Total Amount

            self.lbl_total_expenses.setText(f"Total Expenses: P{total_expense:,.2f}")

            if not records:
                QMessageBox.information(self, "No Results", "No expense records found for the selected date range.")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load expenses:\n{str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def set_default_date_range(self):
        if not self.unit_id:
            return

        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            query = """
                SELECT 
                    MIN(pa.ASSIGNMENT_DATE), 
                    MAX(pa.ASSIGNMENT_DATE)
                FROM PRODUCT_ASSIGNMENT pa
                JOIN DRIVER_UNIT_ASSIGNMENT dua ON pa.ASSIGNMENT_ID = dua.ASSIGNMENT_ID
                WHERE dua.UNIT_ID = %s
            """
            cur.execute(query, (self.unit_id,))
            min_date, max_date = cur.fetchone()

            if min_date and max_date:
                self.date_from.setDate(QDate.fromString(str(min_date), "yyyy-MM-dd"))
                self.date_to.setDate(QDate.fromString(str(max_date), "yyyy-MM-dd"))
            else:
                self.date_from.setDate(QDate.currentDate().addMonths(-1))
                self.date_to.setDate(QDate.currentDate())

        except Exception as e:
            QMessageBox.warning(self, "Warning", f"Could not set default date range:\n{str(e)}")
            self.date_from.setDate(QDate.currentDate().addMonths(-1))
            self.date_to.setDate(QDate.currentDate())
        finally:
            if 'conn' in locals():
                conn.close()

    def export_report(self):
        if self.table.rowCount() == 0:
            QMessageBox.warning(self, "Export Error", "No data to export.")
            return

        from_date_str = self.date_from.date().toString("yyyy-MM-dd")
        to_date_str = self.date_to.date().toString("yyyy-MM-dd")
        default_filename = f"unit_{self.unit_id}_expenses_{from_date_str}_to_{to_date_str}.pdf"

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
        pdf.cell(0, 10, f"Unit Expenses Report (Unit ID: {self.unit_id})", 0, 1, "C")

        pdf.set_font("Arial", "", 12)
        pdf.set_text_color(0, 0, 0)  # Black
        pdf.cell(0, 10, f"Date Range: {from_date_str} to {to_date_str}", 0, 1, "C")
        pdf.ln(10)

        # Table headers
        pdf.set_font("Arial", "B", 12)
        pdf.set_fill_color(220, 220, 220)  # Light gray
        col_widths = [30, 50, 20, 25, 35, 40]  # Adjusted widths

        headers = ["Date", "Product", "Qty", "Price", "Total", "Driver"]
        for i, header in enumerate(headers):
            pdf.cell(col_widths[i], 10, header, 1, 0, "C", 1)
        pdf.ln()

        # Table rows
        pdf.set_font("Arial", "", 11)
        for row in range(self.table.rowCount()):
            for col in range(self.table.columnCount()):
                text = self.table.item(row, col).text()

                # Right-align numeric columns
                align = 'R' if col in [2, 3, 4] else 'L'
                pdf.cell(col_widths[col], 8, text, 1, 0, align)
            pdf.ln()

        # Total expenses
        pdf.ln(5)
        pdf.set_font("Arial", "B", 12)
        total_text = self.lbl_total_expenses.text().replace("P", "P")  # Ensure consistent currency symbol
        pdf.cell(0, 10, total_text, 0, 1, "R")

        try:
            pdf.output(file_path)
            QMessageBox.information(self, "Success", f"Report successfully exported to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to export PDF:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Unit_Expenses(unit_id=20)
    window.resize(1000, 700)
    window.show()
    sys.exit(app.exec_())