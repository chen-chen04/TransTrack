import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QFrame, QMessageBox, QPushButton,
    QVBoxLayout, QHBoxLayout, QDateEdit, QComboBox, QSizePolicy, QHeaderView, QTableWidget, QTableWidgetItem,
    QFileDialog
)
from PyQt5.QtGui import QPixmap, QColor, QBrush
from PyQt5.QtCore import Qt, QDate
from fpdf import FPDF

from Edit_Unit_Page import Edit_Unit_Page
import psycopg2
from dotenv import load_dotenv
import os
from Invoice import Invoice

load_dotenv()


class Unit_Remittance_History(QWidget):
    def __init__(self, unit_id=None, parent=None):
        super().__init__(parent)
        self.unit_id = unit_id
        self.initUI()

    def initUI(self):
        # Main layout for this widget
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # Title
        title = QLabel("Unit Remittance History")
        title.setStyleSheet("""
            font-size: 20px; 
            font-weight: bold; 
            font-family: 'Poppins';
        """)
        main_layout.addWidget(title)

        # Filter controls layout
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(10)

        # Month and year filter controls
        lbl_select_date = QLabel("Select Date:")
        lbl_select_date.setStyleSheet("font-family: 'Poppins';")

        self.cmbx_month = QComboBox()
        self.cmbx_month.addItems(["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
        self.cmbx_month.setFixedSize(150, 40)
        self.cmbx_month.setCurrentIndex(0)
        self.cmbx_month.setStyleSheet("""
            QComboBox {
                background-color: white;
                border-radius: 5px;
                padding: 5px;
                font-family: 'Poppins';
            }
        """)

        self.cmbx_year = QComboBox()
        self.cmbx_year.addItems(["All"] + [str(year) for year in range(2020, 2030)])
        self.cmbx_year.setFixedSize(150, 40)
        self.cmbx_year.setCurrentText(str(QDate.currentDate().year()))
        self.cmbx_year.setCurrentText("All")
        self.cmbx_year.setStyleSheet("""
            QComboBox {
                background-color: white;
                border-radius: 5px;
                padding: 5px;
                font-family: 'Poppins';
            }
        """)

        # Export button
        btn_generate_report = QPushButton("Export")
        btn_generate_report.setFixedSize(150, 40)
        btn_generate_report.setStyleSheet("""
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
        btn_generate_report.clicked.connect(self.export_with_fpdf)

        # Add widgets to filter layout
        filter_layout.addWidget(lbl_select_date)
        filter_layout.addWidget(self.cmbx_month)
        filter_layout.addWidget(self.cmbx_year)
        filter_layout.addStretch()
        filter_layout.addWidget(btn_generate_report)

        # Connect signals
        self.cmbx_month.currentIndexChanged.connect(self.generate_unit_remittance)
        self.cmbx_year.currentIndexChanged.connect(self.generate_unit_remittance)

        # Results table
        self.table = QTableWidget()
        self.table.setColumnCount(3)  # Date, Payment, Driver Name
        self.table.setHorizontalHeaderLabels(["Date", "Payment", "Driver Name"])

        # Apply styling similar to attendance table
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
        self.table.itemDoubleClicked.connect(self.show_remittance_details)

        # Total payment label
        self.lbl_total_payment = QLabel("Total Payment: P0.00")
        self.lbl_total_payment.setAlignment(Qt.AlignRight)
        self.lbl_total_payment.setStyleSheet("""
            font-weight: bold; 
            font-size: 16px;
            font-family: 'Poppins';
        """)

        # Add widgets to main layout
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.table, 1)  # Table takes most space
        main_layout.addWidget(self.lbl_total_payment)

        self.generate_unit_remittance()

    def on_date_changed(self, date):
        if date.day() != 1:
            self.sender().setDate(QDate(date.year(), date.month(), 1))

    def generate_unit_remittance(self):
        print(f"Selected Unit ID: {self.unit_id}")
        month_name = self.cmbx_month.currentText()
        year = self.cmbx_year.currentText()

        # Convert month name to number
        month_map = {
            "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
            "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12
        }
        month_num = month_map.get(month_name, 1)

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
                    r.unit_returned_time::date as date,
                    r.total_remittance as payment,
                    r.driver_name
                FROM remittance r
                WHERE r.unit_id = %s
            """
            params = [self.unit_id]

            if year != "All":
                from datetime import date
                import calendar

                start_date = date(int(year), month_num, 1)
                end_day = calendar.monthrange(int(year), month_num)[1]
                end_date = date(int(year), month_num, end_day)

                query += " AND r.unit_returned_time::date BETWEEN %s AND %s"
                params.extend([start_date, end_date])

                print("Applying date filter:", start_date, "to", end_date)

            query += " ORDER BY r.unit_returned_time DESC"
            print("Executing SQL:", query)
            print("With parameters:", params)

            cur.execute(query, params)
            results = cur.fetchall()

            print(f"Fetched rows: {len(results)}")
            self.table.setRowCount(len(results))
            total_payment = 0

            for row_idx, (date, payment, driver_name) in enumerate(results):
                date_item = QTableWidgetItem(date.strftime("%Y-%m-%d"))
                date_item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row_idx, 0, date_item)

                payment_item = QTableWidgetItem(f"P{float(payment):,.2f}")
                payment_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(row_idx, 1, payment_item)

                driver_item = QTableWidgetItem(driver_name)
                driver_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(row_idx, 2, driver_item)

                total_payment += float(payment)

            self.lbl_total_payment.setText(f"Total Payment: P{total_payment:,.2f}")

            if not results:
                QMessageBox.information(self, "No Results",
                                        "No remittance records found for this unit with the selected filters.")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to fetch remittance data:\n{str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def show_remittance_details(self, item):
        row = item.row()
        date = self.table.item(row, 0).text()
        payment_text = self.table.item(row, 1).text()
        driver_name = self.table.item(row, 2).text()

        try:
            cleaned_payment = payment_text.replace('P', '').replace(',', '')
            payment = float(cleaned_payment)
        except ValueError:
            QMessageBox.critical(self, "Error", "Invalid payment format")
            return

        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            cur.execute("""
                SELECT 
                    r.driver_id, 
                    r.admin_id,
                    i.invoice_id,
                    r.remittance_id
                FROM remittance r
                JOIN invoice i ON r.remittance_id = i.remittance_id
                WHERE r.unit_id = %s 
                AND r.unit_returned_time::date = %s
                AND r.driver_name = %s
                AND r.total_remittance = %s
            """, (self.unit_id, date, driver_name, payment))

            result = cur.fetchone()

            if result:
                driver_id, admin_id, invoice_id, remittance_id = result
                self.invoice_window = Invoice(
                    driver_id=driver_id,
                    admin_id=admin_id,
                    invoice_id=invoice_id,
                    unit_id=self.unit_id,
                    remittance_id=remittance_id
                )
                self.invoice_window.show()
            else:
                QMessageBox.warning(self, "Not Found", "Could not find invoice record for this remittance")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to fetch invoice details:\n{str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def export_with_fpdf(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "", "PDF Files (*.pdf)")
        if not file_path:
            return
        if not file_path.endswith(".pdf"):
            file_path += ".pdf"

        pdf = RemittancePDF()
        pdf.filter_month = self.cmbx_month.currentText()
        pdf.filter_year = self.cmbx_year.currentText()
        pdf.add_page()
        pdf.set_font("Arial", size=11)

        # Table headers
        pdf.set_fill_color(220, 220, 220)
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(60, 10, "Date", border=1, fill=True, align='C')
        pdf.cell(50, 10, "Payment", border=1, fill=True, align='C')
        pdf.cell(70, 10, "Driver Name", border=1, ln=True, fill=True, align='C')

        # Table rows
        pdf.set_font("Arial", '', 11)
        for row in range(self.table.rowCount()):
            date = self.table.item(row, 0).text()
            payment = self.table.item(row, 1).text()
            driver = self.table.item(row, 2).text()

            pdf.cell(60, 10, date, border=1)
            pdf.cell(50, 10, payment, border=1, align='R')
            pdf.cell(70, 10, driver, border=1, ln=True)

        # Total Payment
        pdf.ln(5)
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 10, self.lbl_total_payment.text(), ln=True, align='R')

        try:
            pdf.output(file_path)
            QMessageBox.information(self, "Success", "PDF report generated successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate PDF:\n{str(e)}")


class RemittancePDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 14)
        self.cell(0, 10, 'Unit Remittance Report', ln=True, align='C')

        self.set_font('Arial', '', 11)
        month = getattr(self, "filter_month", "All")
        year = getattr(self, "filter_year", "All")
        self.cell(0, 10, f"Filtered by: {month} {year}", ln=True, align='C')
        self.ln(5)