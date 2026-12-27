
from codecs import backslashreplace_errors
from PyQt5.QtWidgets import (QTableWidget, QTableWidgetItem, QHeaderView,
                             QMessageBox, QWidget, QLabel,
                             QApplication, QFrame, QPushButton, QLineEdit, QVBoxLayout, QHBoxLayout, QMenu, QComboBox,
                             QDateEdit, QScrollArea, QFileDialog, QDialog, QFormLayout, QDialogButtonBox, QGroupBox, QTabWidget, QCheckBox)
from PyQt5.QtGui import QDoubleValidator, QIcon
from PyQt5.QtCore import QDate
from PyQt5.QtCore import Qt
from fpdf import FPDF
from PyQt5.QtGui import QPixmap
from datetime import date
from datetime import datetime
from datetime import timedelta
import sys, psycopg2
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Spacer
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog
from PyQt5.QtGui import QTextDocument
from dotenv import load_dotenv
from utils import resource_path
import os

load_dotenv()

class TireWindow(QWidget):
    def __init__(self, admin_id):
        super().__init__()
        self.admin_id = admin_id
        self.current_admin_username = self.get_admin_username()
        self.setWindowTitle("Tire Inventory")
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.setMinimumSize(800, 600)
        self.initUI()
        self.initialize_tire_positions()
        self.load_tires_data()

    def initUI(self):
        # Main layout - vertical box layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)

        # Top bar layout (search + logo)
        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)

        tire_inventory_label = QLabel("Tire Inventory")
        tire_inventory_label.setStyleSheet("font-size: 25px; font-weight: bold;")
        # Logo
        logo_label = QLabel("TransTrack")
        logo_label.setStyleSheet("font-size: 18px; font-weight: bold;")

        top_layout.addWidget(tire_inventory_label)
        top_layout.addStretch()
        top_layout.addWidget(logo_label)

        # Mid layout
        mid_layout = QHBoxLayout()
        mid_layout.setSpacing(15)
        self.sort_cb = QComboBox()
        self.sort_cb.addItem("None")
        self.sort_cb.addItem("Stock-in date (Newest First)")
        self.sort_cb.addItem("Stock-in date (Oldest First)")
        mid_layout.addWidget(QLabel("Sort by:"))
        self.sort_cb.currentIndexChanged.connect(self.sort_tires)
        mid_layout.addWidget(self.sort_cb)
        mid_layout.addStretch()

        btn_remove_product = QPushButton("Remove Product")
        btn_remove_product.clicked.connect(self.remove_selected_tired)
        btn_remove_product.setFixedSize(150, 30)

        btn_stock_in = QPushButton("Stock In")
        btn_stock_in.setFixedSize(150, 30)
        btn_stock_in.clicked.connect(self.show_tire_stock_in_dialog)

        mid_layout.addWidget(btn_remove_product)
        mid_layout.addWidget(btn_stock_in)

        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(15)
        bottom_layout.addStretch()
        btn_assigned_tires = QPushButton("Assigned Tires")
        btn_assigned_tires.setFixedSize(150, 30)
        btn_assigned_tires.clicked.connect(self.show_assigned_tires)
        bottom_layout.addWidget(btn_assigned_tires)

        btn_payment_tires = QPushButton("Tire Payments")
        btn_payment_tires.setFixedSize(150, 30)
        btn_payment_tires.clicked.connect(self.show_tire_payments)
        bottom_layout.addWidget(btn_payment_tires)

        # Create tires table
        self.tires_table = QTableWidget()
        self.tires_table.setColumnCount(8)
        self.tires_table.setHorizontalHeaderLabels([
            "Tire ID", "Serial Number", "Brand", "Ply Rating",
            "DOT Code", "Supplier", "Price", "Action"
        ])
        self.tires_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tires_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)

        main_layout.addLayout(top_layout)
        main_layout.addLayout(mid_layout)
        main_layout.addLayout(bottom_layout)
        main_layout.addWidget(self.tires_table)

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



    def initialize_tire_positions(self):
        conn = self.connect_to_db()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            # Check if table is empty
            cursor.execute("SELECT COUNT(*) FROM TIRE_POSITION")
            count = cursor.fetchone()[0]

            if count == 0:
                # Insert default positions if table is empty
                cursor.executemany("""
                    INSERT INTO TIRE_POSITION (POSITION_NAME, DESCRIPTION, SORT_ORDER)
                    VALUES (%s, %s, %s)
                """, [
                    ('Front Left', 'Driver side front tire', 1),
                    ('Front Right', 'Passenger side front tire', 2),
                    ('Rear Left', 'Driver side rear tire', 3),
                    ('Rear Right', 'Passenger side rear tire', 4)
                ])
                conn.commit()
                print("Default tire positions inserted.")
            else:
                print("TIRE_POSITION already has data.")

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to insert tire positions: {e}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()

    def show_tire_stock_in_dialog(self):
        """Show dialog for adding new tires to inventory"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Stock In New Tires")
        dialog.setFixedSize(500, 400)

        layout = QFormLayout()

        # Create form fields
        serial_number_edit = QLineEdit()
        brand_edit = QLineEdit()
        ply_rating_edit = QLineEdit()
        dot_code_edit = QLineEdit()
        supplier_edit = QLineEdit()
        price_edit = QLineEdit()
        price_edit.setValidator(QDoubleValidator(0, 999999, 2))  # Price validation

        # Add fields to form
        layout.addRow("Serial Number:", serial_number_edit)
        layout.addRow("Brand:", brand_edit)
        layout.addRow("Ply Rating:", ply_rating_edit)
        layout.addRow("DOT Code:", dot_code_edit)
        layout.addRow("Supplier:", supplier_edit)
        layout.addRow("Price:", price_edit)

        # Add buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(lambda: self.process_tire_stock_in(
            dialog, serial_number_edit.text(), brand_edit.text(), ply_rating_edit.text(),
            dot_code_edit.text(), supplier_edit.text(), price_edit.text()
        ))
        button_box.rejected.connect(dialog.reject)
        layout.addRow(button_box)

        dialog.setLayout(layout)
        dialog.exec_()

    def process_tire_stock_in(self, dialog, serial_number, brand, ply_rating, dot_code, supplier, price):
        """Process the tire stock in form"""
        # Get values from form
        serial_number = serial_number.strip()
        brand = brand.strip()
        ply_rating = ply_rating.strip()
        dot_code = dot_code.strip()
        supplier = supplier.strip()
        price = price.strip()

        # Validate required fields
        if not all([serial_number, price]):
            QMessageBox.warning(self, "Missing Information", "Serial Number and Price are required fields.")
            return

        try:
            price = float(price)
        except ValueError:
            QMessageBox.warning(self, "Invalid Price", "Please enter a valid price.")
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            # Insert new tire
            cursor.execute("""
                INSERT INTO TIRE_STOCK_IN (
                    TIRE_SERIAL_NUMBER,
                    TIRE_BRAND,
                    TIRE_PLY_RATING,
                    TIRE_DOT_CODE,
                    TIRE_SUPPLIER,
                    TIRE_PRICE,
                    ADMIN_ID
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING TIRE_ID
            """, (
                serial_number,
                brand if brand else None,
                ply_rating if ply_rating else None,
                dot_code if dot_code else None,
                supplier if supplier else None,
                price,
                self.admin_id
            ))

            tire_id = cursor.fetchone()[0]
            conn.commit()

            QMessageBox.information(self, "Success", f"Tire {serial_number} added to inventory with ID: {tire_id}")
            dialog.accept()
            self.load_tires_data()  # Refresh the table

        except psycopg2.IntegrityError as e:
            conn.rollback()
            if "tire_serial_number" in str(e):
                QMessageBox.warning(self, "Duplicate Serial", "A tire with this serial number already exists.")
            else:
                QMessageBox.critical(self, "Database Error", f"Failed to add tire: {str(e)}")
        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to add tire: {str(e)}")
        finally:
            if conn:
                conn.close()

    def load_tires_data(self):
        """Load Tires data"""
        conn = self.connect_to_db()
        if not conn:
            return False, "Database connection failed."

        try:
            cursor = conn.cursor()
            query = """
                SELECT t.TIRE_ID, t.TIRE_SERIAL_NUMBER, t.TIRE_BRAND,
                t.TIRE_PLY_RATING, t.TIRE_DOT_CODE, t.TIRE_SUPPLIER, 
                t.TIRE_PRICE
                FROM TIRE_STOCK_IN t
                LEFT JOIN TIRE_ASSIGNMENT ta ON t.TIRE_ID = ta.TIRE_ID
                WHERE ta.TIRE_ID IS NULL
                ORDER BY t.TIRE_ID DESC
            """
            cursor.execute(query)
            tires = cursor.fetchall()

            self.tires_table.setRowCount(len(tires))

            for row_idx, tire in enumerate(tires):
                tire_id, tire_sn, tire_brand, tire_ply_rating, tire_dot_code, tire_supplier, tire_price = tire

                # Add data items
                self.tires_table.setItem(row_idx, 0, QTableWidgetItem(str(tire_id)))
                self.tires_table.setItem(row_idx, 1, QTableWidgetItem(str(tire_sn)))
                self.tires_table.setItem(row_idx, 2, QTableWidgetItem(str(tire_brand)))
                self.tires_table.setItem(row_idx, 3, QTableWidgetItem(str(tire_ply_rating)))
                self.tires_table.setItem(row_idx, 4, QTableWidgetItem(str(tire_dot_code)))
                self.tires_table.setItem(row_idx, 5, QTableWidgetItem(str(tire_supplier)))
                self.tires_table.setItem(row_idx, 6, QTableWidgetItem(str(tire_price)))

                # Add assign button
                btn_assign = QPushButton("Assign")
                btn_assign.setFixedSize(80, 25)
                btn_assign.clicked.connect(lambda _, row=row_idx, tid=tire_id: self.assign_tire(row, tid))

                btn_container = QWidget()
                btn_layout = QHBoxLayout()
                btn_layout.setContentsMargins(0, 0, 0, 0)
                btn_layout.addWidget(btn_assign)
                btn_container.setLayout(btn_layout)

                self.tires_table.setCellWidget(row_idx, 7, btn_container)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load tires: {str(e)}")
        finally:
            if cursor:
                cursor.close()
            if conn:
                conn.close()




    def assign_tire(self, row, tire_id):
        self.current_tire_id = tire_id
        self.tires_table.selectRow(row)

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            # Check if tire is already assigned
            cursor.execute("""
                SELECT T_ASSIGNMENT_STATUS FROM TIRE_ASSIGNMENT 
                WHERE TIRE_ID = %s 
                AND (T_ASSIGNMENT_END_DATE IS NULL OR T_ASSIGNMENT_END_DATE >= CURRENT_DATE)
            """, (tire_id,))

            if cursor.fetchone():
                QMessageBox.warning(self, "Already Assigned", "This tire has already been assigned.")
                return

            # Get tire price
            cursor.execute("SELECT TIRE_PRICE FROM TIRE_STOCK_IN WHERE TIRE_ID = %s", (tire_id,))
            tire_price = cursor.fetchone()[0]

            # Get active driver-unit assignments
            cursor.execute("""
                SELECT d.DRIVER_ID, d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME,
                    u.UNIT_ID, u.UNIT_PLATE_NUM, u.UNIT_TYPE, dua.ASSIGNMENT_ID, u.UNIT_ARRIVAL_DATE
                FROM DRIVER d
                JOIN DRIVER_UNIT_ASSIGNMENT dua ON d.DRIVER_ID = dua.DRIVER_ID
                JOIN UNIT u ON dua.UNIT_ID = u.UNIT_ID
                WHERE d.IS_ACTIVE = TRUE AND dua.STATUS = 'Assigned'
                AND (dua.END_DATE IS NULL OR dua.END_DATE >= CURRENT_DATE)
                AND u.UNIT_STATUS = 'Not Available'
                ORDER BY d.DRIVER_LNAME, d.DRIVER_FNAME
            """)

            driver_unit_assignments = cursor.fetchall()

            if not driver_unit_assignments:
                QMessageBox.warning(self, "Empty", "No active drivers with assigned units available.")
                return

            # Create tire assignment dialog
            if self.show_tire_assignment_dialog("Tire", driver_unit_assignments, tire_price):
                self.load_tires_data()  # Refresh the table

        except Exception as e:
            if conn:
                conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to assign tire: {str(e)}")
        finally:
            if conn:
                conn.close()




    def show_tire_assignment_dialog(self, product_name, driver_unit_assignments, tire_price, is_replacement=False):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Assign {product_name} (Tire) to Driver/Unit")
        dialog.setFixedSize(600, 500)
        tire_price = float(tire_price) if tire_price else 0.0

        assignment_data = {}
        for driver_id, driver_name, unit_id, unit_plate_num, unit_type, assignment_id, unit_arrival_date in driver_unit_assignments:
            assignment_data[assignment_id] = {
                'driver_name': driver_name,
                'unit_plate_num': unit_plate_num,
                'unit_type': unit_type,
                'unit_arrival_date': unit_arrival_date
            }

        driver_unit_combo = QComboBox()
        for assignment_id, data in assignment_data.items():
            display_text = f"{data['driver_name']} - {data['unit_type']} ({data['unit_plate_num']})"
            driver_unit_combo.addItem(display_text, assignment_id)

        position_combo = QComboBox()
        self.load_tire_positions_into_combo(position_combo)

        layout = QVBoxLayout()

        driver_group = QGroupBox("Driver and Unit")
        driver_layout = QVBoxLayout()
        driver_layout.addWidget(driver_unit_combo)
        driver_group.setLayout(driver_layout)
        layout.addWidget(driver_group)

        position_group = QGroupBox("Tire Position")
        position_layout = QVBoxLayout()
        position_layout.addWidget(position_combo)
        position_group.setLayout(position_layout)
        layout.addWidget(position_group)

        info_group = QGroupBox("Tire Assignment Information")
        info_layout = QFormLayout()

        date_label = QLabel()
        age_label = QLabel()
        payment_status_label = QLabel()

        info_layout.addRow("Date:", date_label)
        info_layout.addRow("Age:", age_label)
        info_layout.addRow("Payment Status:", payment_status_label)

        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        price_label = QLabel()
        layout.addWidget(price_label)

        payment_group = QGroupBox("Payment Information")
        payment_layout = QFormLayout()

        amount_paid_edit = QLineEdit()
        amount_paid_edit.setValidator(QDoubleValidator(0, 999999, 2))
        change_label = QLabel("₱0.00")

        payment_layout.addRow("Amount Paid:", amount_paid_edit)
        payment_layout.addRow("Change:", change_label)
        payment_group.setLayout(payment_layout)
        layout.addWidget(payment_group)
        payment_group.setVisible(False)

        def calculate_change():
            if not payment_group.isVisible() or not tire_price:
                return

            try:
                amount_text = amount_paid_edit.text()
                amount_paid = float(amount_text) if amount_text else 0.0
                change = amount_paid - tire_price
                change_label.setText(f"₱{max(0, change):.2f}")

                if change < 0:
                    change_label.setStyleSheet("color: red;")
                else:
                    change_label.setStyleSheet("")

            except ValueError:
                change_label.setText("₱0.00")
                change_label.setStyleSheet("")

        def update_info_display():
            current_assignment_id = driver_unit_combo.currentData()
            position_id = position_combo.currentData()

            if not current_assignment_id or not position_id:
                return

            history = self.get_position_history(current_assignment_id, position_id)
            if not history:
                return

            current_date = date.today()
            payment_required = False

            if history['is_first_assignment']:
                unit_arrival_date = history['unit_arrival_date']
                date_label.setText(unit_arrival_date.strftime("%Y-%m-%d"))

                age_months = (current_date.year - unit_arrival_date.year) * 12 + \
                             (current_date.month - unit_arrival_date.month)
                if current_date.day < unit_arrival_date.day:
                    age_months -= 1

                age_label.setText(f"{age_months} months")
                payment_required = age_months < 6
                payment_reason = "unit is less than 6 months old"

            else:
                last_assignment_date = history['last_assignment_date']
                date_label.setText(last_assignment_date.strftime("%Y-%m-%d"))

                age_months = (current_date.year - last_assignment_date.year) * 12 + \
                             (current_date.month - last_assignment_date.month)
                if current_date.day < last_assignment_date.day:
                    age_months -= 1

                age_label.setText(f"{age_months} months")
                payment_required = age_months < 6
                payment_reason = "previous tire assignment is less than 6 months old"

            if payment_required:
                payment_status_label.setText(f"Payment required ({payment_reason})")
                payment_status_label.setStyleSheet("color: red;")
                price_label.setText(f"Tire Price: ₱{tire_price:.2f}" if tire_price else "Tire Price: N/A")
                price_label.show()
            else:
                payment_status_label.setText("No payment needed")
                payment_status_label.setStyleSheet("color: green;")
                price_label.hide()

            payment_group.setVisible(payment_required)
            if payment_required:
                amount_paid_edit.clear()
                change_label.setText("₱0.00")

        def validate_input():
            if payment_group.isVisible():
                try:
                    amount_paid = float(amount_paid_edit.text() or 0)
                    if amount_paid < 0:
                        QMessageBox.warning(dialog, "Invalid Amount",
                                            "Payment amount cannot be negative.")
                        return

                    if amount_paid < tire_price:
                        balance = tire_price - amount_paid
                        QMessageBox.information(dialog, "Partial Payment",
                                                f"Partial payment recorded. Balance: ₱{balance:.2f}")
                except ValueError:
                    QMessageBox.warning(dialog, "Invalid Amount", "Please enter a valid payment amount")
                    return

            current_assignment_id = driver_unit_combo.currentData()
            position_id = position_combo.currentData()
            current_date = datetime.now().date()

            conn = self.connect_to_db()
            if not conn:
                return

            try:
                cursor = conn.cursor()

                cursor.execute("""
                        SELECT T_ASSIGNMENT_ID, TIRE_ID, T_ASSIGNMENT_START_DATE
                        FROM TIRE_ASSIGNMENT
                        WHERE ASSIGNMENT_ID = %s 
                        AND POSITION_ID = %s
                        AND T_ASSIGNMENT_STATUS = 'Assigned'
                        AND (T_ASSIGNMENT_END_DATE IS NULL OR T_ASSIGNMENT_END_DATE >= CURRENT_DATE)
                    """, (current_assignment_id, position_id))

                existing_assignment = cursor.fetchone()

                if existing_assignment:
                    old_assignment_id, old_tire_id, old_start_date = existing_assignment

                    assignment_age_months = (current_date.year - old_start_date.year) * 12 + \
                                            (current_date.month - old_start_date.month)
                    if current_date.day < old_start_date.day:
                        assignment_age_months -= 1

                    unit_arrival_date = assignment_data[current_assignment_id]['unit_arrival_date']
                    unit_age_months = (current_date.year - unit_arrival_date.year) * 12 + \
                                      (current_date.month - unit_arrival_date.month)
                    if current_date.day < unit_arrival_date.day:
                        unit_age_months -= 1

                    payment_required = (unit_age_months < 6 and not existing_assignment) or (assignment_age_months < 6)

                    if payment_required:
                        amount_paid = float(amount_paid_edit.text()) if payment_group.isVisible() else 0

                        cursor.execute("""
                                UPDATE TIRE_ASSIGNMENT 
                                SET T_ASSIGNMENT_END_DATE = %s,
                                    T_ASSIGNMENT_STATUS = 'Replaced',
                                    REASON_FOR_REPLACEMENT = 'Routine replacement'
                                WHERE T_ASSIGNMENT_ID = %s
                            """, (current_date, old_assignment_id))

                        # if payment_required:
                        #     cursor.execute("""
                        #         INSERT INTO TIRE_PAYMENT (
                        #             PAYMENT_AMOUNT, TIRE_ID, T_ASSIGNMENT_ID, ADMIN_ID
                        #         ) VALUES (%s, %s, %s, %s)
                        #     """, (tire_price, old_tire_id, old_assignment_id, self.admin_id))

                cursor.execute("""
                        INSERT INTO TIRE_ASSIGNMENT (
                            T_ASSIGNMENT_START_DATE,
                            T_ASSIGNMENT_STATUS,
                            ASSIGNMENT_ID,
                            TIRE_ID,
                            POSITION_ID,
                            ADMIN_ID
                        ) VALUES (%s, %s, %s, %s, %s, %s)
                        RETURNING T_ASSIGNMENT_ID
                    """, (
                    current_date,
                    'Assigned',
                    current_assignment_id,
                    self.current_tire_id,
                    position_id,
                    self.admin_id
                ))

                new_t_assignment_id = cursor.fetchone()[0]

                if payment_group.isVisible():
                    amount_paid = float(amount_paid_edit.text())
                    cursor.execute("""
                            INSERT INTO TIRE_PAYMENT (
                                PAYMENT_AMOUNT, TIRE_ID, T_ASSIGNMENT_ID, ADMIN_ID
                            ) VALUES (%s, %s, %s, %s)
                        """, (amount_paid, self.current_tire_id, new_t_assignment_id, self.admin_id))

                conn.commit()
                QMessageBox.information(self, "Success", "Tire assigned successfully!")
                dialog.accept()
                return True

            except Exception as e:
                if conn:
                    conn.rollback()
                QMessageBox.critical(dialog, "Error", f"Failed to assign tire: {str(e)}")
                return False
            finally:
                if conn:
                    conn.close()

        amount_paid_edit.textEdited.connect(calculate_change)
        driver_unit_combo.currentIndexChanged.connect(update_info_display)
        position_combo.currentIndexChanged.connect(update_info_display)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(validate_input)
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)

        dialog.setLayout(layout)
        update_info_display()

        return dialog.exec_() == QDialog.Accepted





    def load_tire_positions_into_combo(self, combo_box):
        """Load tire positions from database into a combo box"""
        conn = self.connect_to_db()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT POSITION_ID, POSITION_NAME FROM TIRE_POSITION ORDER BY SORT_ORDER")
                for pos_id, pos_name in cursor.fetchall():
                    combo_box.addItem(pos_name, pos_id)
            except Exception as e:
                QMessageBox.warning(self, "Warning", f"Couldn't load tire positions: {str(e)}")
            finally:
                conn.close()

    def get_position_history(self, assignment_id, position_id):
        """Check if this position has previous assignments and return relevant data"""
        conn = self.connect_to_db()
        if not conn:
            return None

        try:
            cursor = conn.cursor()

            # Check if this position has any previous assignments
            cursor.execute("""
                SELECT T_ASSIGNMENT_START_DATE 
                FROM TIRE_ASSIGNMENT
                WHERE ASSIGNMENT_ID = %s AND POSITION_ID = %s
                ORDER BY T_ASSIGNMENT_START_DATE DESC
                LIMIT 1
            """, (assignment_id, position_id))

            result = cursor.fetchone()
            if result:
                return {
                    'has_history': True,
                    'last_assignment_date': result[0],
                    'is_first_assignment': False
                }
            else:
                # No history for this position - get unit arrival date
                cursor.execute("""
                    SELECT u.UNIT_ARRIVAL_DATE 
                    FROM DRIVER_UNIT_ASSIGNMENT dua
                    JOIN UNIT u ON dua.UNIT_ID = u.UNIT_ID
                    WHERE dua.ASSIGNMENT_ID = %s
                """, (assignment_id,))

                unit_arrival_date = cursor.fetchone()[0]
                return {
                    'has_history': False,
                    'unit_arrival_date': unit_arrival_date,
                    'is_first_assignment': True
                }

        except Exception as e:
            QMessageBox.warning(self, "Warning", f"Couldn't check position history: {str(e)}")
            return None
        finally:
            conn.close()


    def sort_tires(self, index):
        if index == 0:
            self.load_tires_data()
        else:
            conn = self.connect_to_db()
            if not conn:
                return

            try:
                cursor = conn.cursor()

                # Base query
                query = """
                    SELECT t.TIRE_ID, t.TIRE_SERIAL_NUMBER, t.TIRE_BRAND,
                    t.TIRE_PLY_RATING, t.TIRE_DOT_CODE, t.TIRE_SUPPLIER, 
                    t.TIRE_PRICE
                    FROM TIRE_STOCK_IN t
                    LEFT JOIN TIRE_ASSIGNMENT ta ON t.TIRE_ID = ta.TIRE_ID
                    WHERE ta.TIRE_ID IS NULL
                """

                # Add sorting
                if index == 1:
                    query += "ORDER BY t.TIRE_ID DESC"
                elif index == 2:
                    query += "ORDER BY t.TIRE_ID ASC"


                cursor.execute(query)
                tires = cursor.fetchall()

                self.tires_table.setRowCount(len(tires))

                for row_idx, tire in enumerate(tires):
                    tire_id, tire_sn, tire_brand, tire_ply_rating, tire_dot_code, tire_supplier, tire_price = tire

                    # Add data items
                    self.tires_table.setItem(row_idx, 0, QTableWidgetItem(str(tire_id)))
                    self.tires_table.setItem(row_idx, 1, QTableWidgetItem(str(tire_sn)))
                    self.tires_table.setItem(row_idx, 2, QTableWidgetItem(str(tire_brand)))
                    self.tires_table.setItem(row_idx, 3, QTableWidgetItem(str(tire_ply_rating)))
                    self.tires_table.setItem(row_idx, 4, QTableWidgetItem(str(tire_dot_code)))
                    self.tires_table.setItem(row_idx, 5, QTableWidgetItem(str(tire_supplier)))
                    self.tires_table.setItem(row_idx, 6, QTableWidgetItem(str(tire_price)))

                    # Add assign button
                    btn_assign = QPushButton("Assign")
                    btn_assign.setFixedSize(80, 25)
                    btn_assign.clicked.connect(lambda _, row=row_idx, tid=tire_id: self.assign_tire(row, tid))

                    btn_container = QWidget()
                    btn_layout = QHBoxLayout()
                    btn_layout.setContentsMargins(0, 0, 0, 0)
                    btn_layout.addWidget(btn_assign)
                    btn_container.setLayout(btn_layout)

                    self.tires_table.setCellWidget(row_idx, 7, btn_container)

            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to sort tires: {str(e)}")
            finally:
                if cursor:
                    cursor.close()
                if conn:
                    conn.close()


    def remove_selected_tired(self):
        selected_row = self.tires_table.currentRow()

        if selected_row == -1:
            QMessageBox.warning(self, "No Selection", "Please select a tire to remove.")
            return

        # Get tire ID from the selected_row
        tire_id_item = self.tires_table.item(selected_row, 0)
        if not tire_id_item:
            QMessageBox.critical(self, "Error", "Could not get tire information.")
            return

        tire_id = tire_id_item.text()
        tire_sn = self.tires_table.item(selected_row, 1).text()

        # Confirm deletetion
        reply = QMessageBox.question(
            self,
            "Confirm Removal",
            f"Are you siure you want to remove tire {tire_sn} (ID: {tire_id})?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.No:
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            cursor.execute("DELETE FROM TIRE_STOCK_IN WHERE TIRE_ID = %s", (tire_id,))

            if cursor.rowcount == 0:
                QMessageBox.warning(self, "Not Found", "The selected tire was not found in the database.")
            else:
                conn.commit()
                QMessageBox.information(self, "Success", "Tire removed successfully.")
                self.load_tires_data()  # Refresh the table

        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to remove tire: {str(e)}")
        finally:
            if conn:
                conn.close()


    def show_assigned_tires(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Assigned Tires")
        dialog.setMinimumSize(1000, 800)  # Increased size to accommodate filters

        main_layout = QVBoxLayout()

        top_layout = QHBoxLayout()

        assigned_tires_label = QLabel("Assigned Tires")
        assigned_tires_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        top_layout.addWidget(assigned_tires_label)


        mid_layout = QHBoxLayout()

        # Status filter
        self.status_cb = QComboBox()
        self.status_cb.addItem("All Statuses")
        self.status_cb.addItem("Assigned")
        self.status_cb.addItem("Replaced")
        mid_layout.addWidget(QLabel("Status:"))
        mid_layout.addWidget(self.status_cb)


        # Date range filter
        self.assigned_from_date = QDateEdit()
        self.assigned_from_date.setCalendarPopup(True)
        self.assigned_from_date.setDate(QDate.currentDate().addMonths(-1))
        self.assigned_to_date = QDateEdit()
        self.assigned_to_date.setCalendarPopup(True)
        self.assigned_to_date.setDate(QDate.currentDate())

        mid_layout.addWidget(QLabel("From:"))
        mid_layout.addWidget(self.assigned_from_date)
        mid_layout.addWidget(QLabel("To:"))
        mid_layout.addWidget(self.assigned_to_date)



        # Admin filter
        self.admin_cb = QComboBox()
        self.admin_cb.addItem("All Admins")

        mid_layout.addWidget(QLabel("Added by Admin:"))
        mid_layout.addWidget(self.admin_cb)

        # Apply filters button
        btn_apply = QPushButton("Apply Filters")
        btn_apply.clicked.connect(lambda: self.load_assigned_tires_data(table))
        mid_layout.addWidget(btn_apply)

        btn_clear = QPushButton("Clear")
        btn_clear.clicked.connect(lambda: self.clear_filter_assigned_tires(table))
        mid_layout.addWidget(btn_clear)



        # Create table to display assigned tires
        table = QTableWidget()
        table.setColumnCount(8)
        table.setHorizontalHeaderLabels([
            "Tire ID", "Unit ID", "Driver ID", "Position",
            "Start Date", "End Date", "Status", "Admin"
        ])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        # Load initial data and admin list
        self.load_assigned_admin_list()
        self.load_assigned_tires_data(table)

        # Add close button
        bottom_layout = QHBoxLayout()
        btn_generate_report = QPushButton("Generate Report")
        btn_generate_report.clicked.connect(self.generate_assigned_tires_report)
        bottom_layout.addWidget(btn_generate_report)
        bottom_layout.addStretch()

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dialog.close)
        bottom_layout.addWidget(btn_close)

        main_layout.addLayout(top_layout)
        main_layout.addLayout(mid_layout)
        main_layout.addWidget(table)
        main_layout.addLayout(bottom_layout)
        # main_layout.addWidget(btn_close, alignment=Qt.AlignRight)

        dialog.setLayout(main_layout)
        dialog.exec_()



    def show_tire_payments(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Tire Payments")
        dialog.setMinimumSize(1200, 800)

        main_layout = QVBoxLayout()

        # Title
        top_layout = QHBoxLayout()
        payments_label = QLabel("Tire Payments")
        payments_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        top_layout.addWidget(payments_label)
        top_layout.addStretch()

        # Filters
        mid_layout = QHBoxLayout()

        # Driver filter
        self.payment_driver_cb = QComboBox()
        self.payment_driver_cb.addItem("All Drivers")

        conn = self.connect_to_db()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT d.DRIVER_ID, d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_NAME
                    FROM TIRE_PAYMENT tp
                    JOIN TIRE_ASSIGNMENT ta ON tp.T_ASSIGNMENT_ID = ta.T_ASSIGNMENT_ID
                    JOIN DRIVER_UNIT_ASSIGNMENT dua ON ta.ASSIGNMENT_ID = dua.ASSIGNMENT_ID
                    JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                    ORDER BY DRIVER_NAME
                """)
                for driver_id, driver_name in cursor.fetchall():
                    self.payment_driver_cb.addItem(driver_name, driver_id)
            except Exception as e:
                QMessageBox.warning(self, "Warning", f"Couldn't load drivers: {str(e)}")
            finally:
                conn.close()

        mid_layout.addWidget(QLabel("Driver:"))
        mid_layout.addWidget(self.payment_driver_cb)

        # Status filter
        self.payment_status_cb = QComboBox()
        self.payment_status_cb.addItem("All Statuses")
        self.payment_status_cb.addItem("Fully Paid")
        self.payment_status_cb.addItem("Partially Paid")
        mid_layout.addWidget(QLabel("Status:"))
        mid_layout.addWidget(self.payment_status_cb)

        # Admin filter
        self.payment_admin_cb = QComboBox()
        self.payment_admin_cb.addItem("All Admins")
        mid_layout.addWidget(QLabel("Added by Admin:"))
        mid_layout.addWidget(self.payment_admin_cb)

        # Buttons
        btn_apply = QPushButton("Apply Filters")
        btn_apply.clicked.connect(lambda: self.load_tire_payments_data(table))
        mid_layout.addWidget(btn_apply)

        btn_clear = QPushButton("Clear")
        btn_clear.clicked.connect(lambda: self.clear_filter_payments(table))
        mid_layout.addWidget(btn_clear)

        # Table
        table = QTableWidget()
        table.setColumnCount(9)
        table.setHorizontalHeaderLabels([
            "Driver", "Unit", "Tire", "Position",
            "Price", "Paid Amount", "Balance", "Status", "Action"
        ])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        # Load initial data
        self.load_payment_admin_list()
        self.load_tire_payments_data(table)

        # Bottom buttons
        bottom_layout = QHBoxLayout()
        btn_generate_report = QPushButton("Generate Report")
        btn_generate_report.clicked.connect(self.generate_tire_payments_summary_report)
        bottom_layout.addWidget(btn_generate_report)
        bottom_layout.addStretch()

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dialog.close)
        bottom_layout.addWidget(btn_close)

        # Final layout
        main_layout.addLayout(top_layout)
        main_layout.addLayout(mid_layout)
        main_layout.addWidget(table)
        main_layout.addLayout(bottom_layout)

        dialog.setLayout(main_layout)
        dialog.exec_()







    def load_assigned_admin_list(self):
        """Load list of admins for the filter dropdown"""
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("SELECT ADMIN_ID, ADMIN_USERNAME FROM ADMIN ORDER BY ADMIN_USERNAME")
            admins = cursor.fetchall()

            for admin_id, admin_username in admins:
                self.admin_cb.addItem(admin_username, admin_id)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load admin list: {str(e)}")
        finally:
            if conn:
                conn.close()




    def load_assigned_tires_data(self, table):
        """Load assigned tires data with applied filters"""
        # Get filter values
        status_filter = self.status_cb.currentText()
        from_date = self.assigned_from_date.date().toString("yyyy-MM-dd")
        to_date = self.assigned_to_date.date().toString("yyyy-MM-dd")
        admin_id = self.admin_cb.currentData() if self.admin_cb.currentIndex() > 0 else None

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            # Base query
            query = """
                SELECT 
                    ta.TIRE_ID,
                    u.UNIT_ID,
                    d.DRIVER_ID,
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
                WHERE 1=1
                """


            params = []

            # Apply status filter
            if status_filter != "All Statuses":
                query += " AND ta.T_ASSIGNMENT_STATUS = %s"
                params.append(status_filter)

            # Apply date range filter
            query += " AND ta.T_ASSIGNMENT_START_DATE BETWEEN %s AND %s"
            params.extend([from_date, to_date])

            # Apply admin filter
            if admin_id:
                query += " AND ta.ADMIN_ID = %s"
                params.append(admin_id)

            query += " ORDER BY ta.T_ASSIGNMENT_START_DATE DESC"

            cursor.execute(query, params)
            assigned_tires = cursor.fetchall()
            table.setRowCount(len(assigned_tires))

            for row_idx, tire in enumerate(assigned_tires):
                tire_id, unit_id, driver_id, position_name, start_date, end_date, status, admin_username = tire
                table.setItem(row_idx, 0, QTableWidgetItem(str(tire_id)))
                table.setItem(row_idx, 1, QTableWidgetItem(str(unit_id)))
                table.setItem(row_idx, 2, QTableWidgetItem(str(driver_id)))
                table.setItem(row_idx, 3, QTableWidgetItem(str(position_name) if position_name else "N/A"))
                table.setItem(row_idx, 4, QTableWidgetItem(start_date.strftime("%Y-%m-%d") if start_date else "N/A"))
                table.setItem(row_idx, 5, QTableWidgetItem(end_date.strftime("%Y-%m-%d") if end_date else "N/A"))
                table.setItem(row_idx, 6, QTableWidgetItem(str(status)))
                table.setItem(row_idx, 7, QTableWidgetItem(str(admin_username)))

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load assigned tires: {str(e)}")
        finally:
            if conn:
                conn.close()






    def generate_assigned_tires_report(self):
        """Generate PDF report for assigned tires"""
        from_date = self.assigned_from_date.date().toString("yyyy-MM-dd")
        to_date = self.assigned_to_date.date().toString("yyyy-MM-dd")
        status_filter = self.status_cb.currentText()
        admin_id = self.admin_cb.currentData() if self.admin_cb.currentIndex() > 0 else None

        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Build query
            query = """
                SELECT 
                    ta.TIRE_ID,
                    u.UNIT_ID,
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
                WHERE ta.T_ASSIGNMENT_START_DATE BETWEEN %s AND %s
            """
            params = [from_date, to_date]

            if status_filter != "All Statuses":
                query += " AND ta.T_ASSIGNMENT_STATUS = %s"
                params.append(status_filter)

            if admin_id:
                query += " AND ta.ADMIN_ID = %s"
                params.append(admin_id)

            query += " ORDER BY ta.T_ASSIGNMENT_START_DATE DESC"
            cursor.execute(query, params)
            assigned_tires = cursor.fetchall()

            if not assigned_tires:
                QMessageBox.information(self, "No Data", "No assigned tires found with current filters.")
                return





            # Open file dialog to choose save location and filename
            default_filename = f"assigned_tires_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            filepath, _ = QFileDialog.getSaveFileName(
                self,
                "Save Assigned Tires Report",
                default_filename,
                "PDF Files (*.pdf);;All Files (*)"
            )

            if not filepath:  # User cancelled the dialog
                return

            # Ensure the file has a .pdf extension
            if not filepath.lower().endswith('.pdf'):
                filepath += '.pdf'

            try:
                # Create PDF using FPDF
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Arial", "B", size=12)

                # Title
                pdf.cell(200, 10, txt="Assigned Tires Report", ln=1, align='C')
                pdf.set_font("Arial", "", 12)
                pdf.ln(10)

                # Build summary parts
                summary_parts = []

                # Status
                if status_filter != "All Statuses":
                    summary_parts.append(f"{status_filter.capitalize()} Tires")
                else:
                    summary_parts.append("All assigned tires")

                # Date Range
                date_from = self.assigned_from_date.date().toString("MMMM d, yyyy")
                date_to = self.assigned_to_date.date().toString("MMMM d, yyyy")
                summary_parts.append(f"assigned from {date_from} to {date_to}")

                # Admin
                admin = self.admin_cb.currentText()
                if admin == "All admins":
                    summary_parts.append("assigned by all admins")
                else:
                    summary_parts.append(f"assigned by admin '{admin}'")

                # Write summary to PDF
                summary_text = "Report for " + ", ".join(summary_parts)
                pdf.multi_cell(0, 10, txt=summary_text)
                pdf.ln(5)

                # Generate date
                pdf.cell(0, 10, f"Report generated: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", 0, 1)
                pdf.cell(0, 10, f"Generated by: {self.current_admin_username}", 0, 1)
                pdf.ln(10)

                # Table headers
                headers = ["Tire ID", "Unit", "Driver", "Position", "Start Date", "End Date", "Status", "Admin"]
                col_widths = [15, 15, 30, 30, 30, 30, 20, 20]  # Adjusted widths for the columns

                # Set font for headers
                pdf.set_font("Arial", 'B', 10)
                for i, header in enumerate(headers):
                    pdf.cell(col_widths[i], 10, txt=header, border=1)
                pdf.ln()

                # Table data
                pdf.set_font("Arial", size=10)
                for row in assigned_tires:
                    tire_id, unit_id, driver_name, position, start_date, end_date, status, admin_username = row
                    row_data = [
                        str(tire_id),
                        str(unit_id),
                        driver_name,
                        position or "N/A",
                        start_date.strftime("%Y-%m-%d") if start_date else "N/A",
                        end_date.strftime("%Y-%m-%d") if end_date else "N/A",
                        status,
                        admin_username or "N/A"
                    ]
                    for i in range(len(headers)):
                        pdf.cell(col_widths[i], 10, txt=row_data[i], border=1)
                    pdf.ln()

                # Add total counts after the table
                pdf.ln(5)
                pdf.set_font("Arial", 'B', 10)
                pdf.cell(0, 10, txt=f"Total Assigned Tires: {len(assigned_tires)}", ln=1)
                # pdf.cell(0, 10, txt=f"Total Amount of Unpaid Assigned Tires: {unpaid_total:.2f} php", ln=1)

                # Save the PDF
                pdf.output(filepath)

                QMessageBox.information(self, "Success", f"Report saved successfully to:\n{filepath}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to generate report: {str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Database error: {str(e)}")
        finally:
            if conn:
                conn.close()








    def generate_tire_payments_summary_report(self):
        driver_id = self.payment_driver_cb.currentData() if self.payment_driver_cb.currentIndex() > 0 else None
        status_filter = self.payment_status_cb.currentText()
        admin_id = self.payment_admin_cb.currentData() if self.payment_admin_cb.currentIndex() > 0 else None

        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            query = """
                SELECT 
                    d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_NAME,
                    u.UNIT_PLATE_NUM,
                    t.TIRE_SERIAL_NUMBER,
                    pos.POSITION_NAME,
                    t.TIRE_PRICE,
                    COALESCE(SUM(tp.PAYMENT_AMOUNT), 0) AS PAID_AMOUNT,
                    t.TIRE_PRICE - COALESCE(SUM(tp.PAYMENT_AMOUNT), 0) AS BALANCE,
                    CASE 
                        WHEN t.TIRE_PRICE = 0 THEN 'Free'
                        WHEN COALESCE(SUM(tp.PAYMENT_AMOUNT), 0) >= t.TIRE_PRICE THEN 'Fully Paid'
                        WHEN COALESCE(SUM(tp.PAYMENT_AMOUNT), 0) > 0 THEN 'Partially Paid'
                        ELSE 'Unpaid'
                    END AS STATUS
                FROM TIRE_ASSIGNMENT ta
                JOIN DRIVER_UNIT_ASSIGNMENT dua ON ta.ASSIGNMENT_ID = dua.ASSIGNMENT_ID
                JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                JOIN UNIT u ON dua.UNIT_ID = u.UNIT_ID
                JOIN TIRE_STOCK_IN t ON ta.TIRE_ID = t.TIRE_ID
                LEFT JOIN TIRE_POSITION pos ON ta.POSITION_ID = pos.POSITION_ID
                LEFT JOIN TIRE_PAYMENT tp ON ta.T_ASSIGNMENT_ID = tp.T_ASSIGNMENT_ID AND ta.TIRE_ID = tp.TIRE_ID
                WHERE t.TIRE_PRICE > 0
                AND EXISTS (
                    SELECT 1 FROM TIRE_PAYMENT tp
                    WHERE tp.T_ASSIGNMENT_ID = ta.T_ASSIGNMENT_ID AND tp.TIRE_ID = ta.TIRE_ID
                )
            """
            params = []

            if driver_id:
                query += " AND d.DRIVER_ID = %s"
                params.append(driver_id)

            if admin_id:
                query += " AND ta.ADMIN_ID = %s"
                params.append(admin_id)

            query += """
                GROUP BY 
                    d.DRIVER_FNAME, d.DRIVER_LNAME,
                    u.UNIT_PLATE_NUM,
                    t.TIRE_SERIAL_NUMBER,
                    pos.POSITION_NAME,
                    t.TIRE_PRICE
            """

            if status_filter == "Fully Paid":
                query += " HAVING COALESCE(SUM(tp.PAYMENT_AMOUNT), 0) >= t.TIRE_PRICE AND t.TIRE_PRICE > 0"
            elif status_filter == "Partially Paid":
                query += " HAVING COALESCE(SUM(tp.PAYMENT_AMOUNT), 0) > 0 AND COALESCE(SUM(tp.PAYMENT_AMOUNT), 0) < t.TIRE_PRICE"
            elif status_filter == "Free":
                query += " HAVING t.TIRE_PRICE = 0"

            query += " ORDER BY DRIVER_NAME"

            cursor.execute(query, params)
            rows = cursor.fetchall()

            if not rows:
                QMessageBox.information(self, "No Data", "No tire payment records found with current filters.")
                return

            total_paid = sum(r[5] for r in rows)

            # Generate PDF using FPDF for consistent style
            filepath, _ = QFileDialog.getSaveFileName(
                self,
                "Save Tire Payments Report",
                f"tire_payments_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                "PDF Files (*.pdf);;All Files (*)"
            )

            if not filepath:
                return
            if not filepath.lower().endswith('.pdf'):
                filepath += '.pdf'

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", 12)
            pdf.cell(200, 10, txt="Tire Payments Summary Report", ln=1, align='C')
            pdf.set_font("Arial", "", 12)
            pdf.ln(10)

            summary_parts = []

            driver_text = self.payment_driver_cb.currentText()
            if driver_text != "All drivers":
                summary_parts.append(f"Driver: {driver_text}")
            else:
                summary_parts.append("All drivers")

            summary_parts.append(f"Status: {status_filter}")
            summary_parts.append(f"Admin: {self.payment_admin_cb.currentText()}")

            summary_text = "Report for " + ", ".join(summary_parts)
            pdf.multi_cell(0, 10, txt=summary_text)
            pdf.ln(5)
            pdf.cell(0, 10, f"Report generated: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", 0, 1)
            pdf.cell(0, 10, f"Generated by: {self.current_admin_username}", 0, 1)
            pdf.ln(10)

            # Table headers
            headers = ["Driver", "Unit", "Tire", "Position", "Price", "Paid", "Balance", "Status"]
            col_widths = [20, 20, 20, 20, 30, 30, 30, 20]

            pdf.set_font("Arial", 'B', 10)
            for i, header in enumerate(headers):
                pdf.cell(col_widths[i], 10, txt=header, border=1)
            pdf.ln()

            # Table data
            pdf.set_font("Arial", size=10)
            for row in rows:
                driver, unit, tire_sn, pos, price, paid, balance, status = row
                values = [
                    driver,
                    unit,
                    tire_sn,
                    pos or "N/A",
                    f"{price:.2f} Php" if price > 0 else "Free",
                    f"{paid:.2f} Php" if price > 0 else "N/A",
                    f"{balance:.2f} Php" if price > 0 else "N/A",
                    status
                ]
                for i in range(len(headers)):
                    pdf.cell(col_widths[i], 10, txt=str(values[i]), border=1)
                pdf.ln()

            pdf.ln(5)
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(0, 10, txt=f"Total Paid Amount: {total_paid:.2f} Php", ln=1)

            pdf.output(filepath)
            QMessageBox.information(self, "Success", f"Report saved successfully to:\n{filepath}")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate report: {str(e)}")









    def load_payment_admin_list(self):
        """Load list of admins for the filter dropdown"""
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("SELECT ADMIN_ID, ADMIN_USERNAME FROM ADMIN ORDER BY ADMIN_USERNAME")
            admins = cursor.fetchall()

            for admin_id, admin_username in admins:
                self.payment_admin_cb.addItem(admin_username, admin_id)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load admin list: {str(e)}")
        finally:
            if conn:
                conn.close()







    def load_tire_payments_data(self, table):

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            query = """
                SELECT 
                    ta.T_ASSIGNMENT_ID,
                    ta.TIRE_ID,
                    d.DRIVER_FNAME || ' ' || d.DRIVER_LNAME AS DRIVER_NAME,
                    u.UNIT_PLATE_NUM AS UNIT_NAME,
                    t.TIRE_SERIAL_NUMBER,
                    pos.POSITION_NAME,
                    t.TIRE_PRICE,
                    (
                        SELECT COALESCE(SUM(tp.PAYMENT_AMOUNT), 0)
                        FROM TIRE_PAYMENT tp
                        WHERE tp.T_ASSIGNMENT_ID = ta.T_ASSIGNMENT_ID
                        AND tp.TIRE_ID = ta.TIRE_ID
                    ) AS PAID_AMOUNT,
                    t.TIRE_PRICE - (
                        SELECT COALESCE(SUM(tp.PAYMENT_AMOUNT), 0)
                        FROM TIRE_PAYMENT tp
                        WHERE tp.T_ASSIGNMENT_ID = ta.T_ASSIGNMENT_ID
                        AND tp.TIRE_ID = ta.TIRE_ID
                    ) AS BALANCE,
                    CASE 
                        WHEN (
                            SELECT COALESCE(SUM(tp.PAYMENT_AMOUNT), 0)
                            FROM TIRE_PAYMENT tp
                            WHERE tp.T_ASSIGNMENT_ID = ta.T_ASSIGNMENT_ID
                            AND tp.TIRE_ID = ta.TIRE_ID
                        ) >= t.TIRE_PRICE THEN 'Fully Paid'
                        WHEN (
                            SELECT COALESCE(SUM(tp.PAYMENT_AMOUNT), 0)
                            FROM TIRE_PAYMENT tp
                            WHERE tp.T_ASSIGNMENT_ID = ta.T_ASSIGNMENT_ID
                            AND tp.TIRE_ID = ta.TIRE_ID
                        ) > 0 THEN 'Partially Paid'
                        ELSE 'Unpaid'
                    END AS STATUS,
                    ta.T_ASSIGNMENT_STATUS
                FROM TIRE_ASSIGNMENT ta
                JOIN DRIVER_UNIT_ASSIGNMENT dua ON ta.ASSIGNMENT_ID = dua.ASSIGNMENT_ID
                JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                JOIN UNIT u ON dua.UNIT_ID = u.UNIT_ID
                JOIN TIRE_STOCK_IN t ON ta.TIRE_ID = t.TIRE_ID
                LEFT JOIN TIRE_POSITION pos ON ta.POSITION_ID = pos.POSITION_ID
                WHERE t.TIRE_PRICE > 0
                AND EXISTS (
                    SELECT 1 FROM TIRE_PAYMENT tp
                    WHERE tp.T_ASSIGNMENT_ID = ta.T_ASSIGNMENT_ID AND tp.TIRE_ID = ta.TIRE_ID
                )
                ORDER BY DRIVER_NAME, ta.T_ASSIGNMENT_ID DESC;
            """
            cursor.execute(query)
            results = cursor.fetchall()
            table.setRowCount(len(results))

            for row_idx, row in enumerate(results):
                (assignment_id, tire_id, driver_name, plate, tire_sn,
                 position, price, paid, balance, status, assignment_status) = row

                table.setItem(row_idx, 0, QTableWidgetItem(driver_name))
                table.setItem(row_idx, 1, QTableWidgetItem(plate))
                table.setItem(row_idx, 2, QTableWidgetItem(tire_sn))
                table.setItem(row_idx, 3, QTableWidgetItem(position))
                table.setItem(row_idx, 4, QTableWidgetItem(f"₱{price:.2f}"))
                table.setItem(row_idx, 5, QTableWidgetItem(f"₱{paid:.2f}"))
                table.setItem(row_idx, 6, QTableWidgetItem(f"₱{balance:.2f}"))
                table.setItem(row_idx, 7, QTableWidgetItem(status))

                btn_container = QWidget()
                btn_layout = QHBoxLayout()
                btn_layout.setContentsMargins(0, 0, 0, 0)

                def make_pay_handler(aid, tid, tsn, bal):
                    return lambda: self.show_payment_dialog(aid, tid, tsn, bal, table)

                def make_history_handler(aid, tid, tsn):
                    return lambda: self.show_payment_history(aid, tid, tsn)

                btn_pay = QPushButton("Pay")
                btn_pay.setFixedSize(60, 25)
                btn_pay.clicked.connect(make_pay_handler(assignment_id, tire_id, tire_sn, balance))

                # Disable Pay button if status is "Fully Paid"
                if status == "Fully Paid":
                    btn_pay.setEnabled(False)

                btn_history = QPushButton("History")
                btn_history.setFixedSize(60, 25)
                btn_history.clicked.connect(make_history_handler(assignment_id, tire_id, tire_sn))

                btn_layout.addWidget(btn_pay)
                btn_layout.addWidget(btn_history)
                btn_container.setLayout(btn_layout)
                table.setCellWidget(row_idx, 8, btn_container)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load tire payments: {e}")
        finally:
            conn.close()





    def show_payment_dialog(self, assignment_id, tire_id, tire_sn, balance, table):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Payment for {tire_sn}")
        dialog.setFixedSize(400, 200)

        layout = QVBoxLayout()

        balance_label = QLabel(f"Current Balance: ₱{float(balance):.2f}")
        layout.addWidget(balance_label)

        amount_layout = QHBoxLayout()
        amount_layout.addWidget(QLabel("Payment Amount:"))
        amount_edit = QLineEdit()
        amount_edit.setValidator(QDoubleValidator(0, 999999, 2))
        amount_layout.addWidget(amount_edit)
        layout.addLayout(amount_layout)

        new_balance_label = QLabel("New Balance: ₱0.00")
        layout.addWidget(new_balance_label)

        def update_balance():
            try:
                payment = float(amount_edit.text() or 0)
                new_bal = float(balance) - payment
                new_balance_label.setText(f"New Balance: ₱{new_bal:.2f}")
            except ValueError:
                new_balance_label.setText("New Balance: ₱0.00")

        amount_edit.textEdited.connect(update_balance)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(lambda: self.process_payment(
            dialog, assignment_id, tire_id, tire_sn, amount_edit.text(), balance, table
        ))
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)

        dialog.setLayout(layout)
        dialog.exec_()






    def process_payment(self, dialog, assignment_id, tire_id, tire_sn, amount_text, current_balance, table):
        try:
            amount = float(amount_text or 0)
        except ValueError:
            QMessageBox.warning(dialog, "Invalid Amount", "Please enter a valid payment amount.")
            return

        if amount <= 0:
            QMessageBox.warning(dialog, "Invalid Amount", "Amount must be greater than 0.")
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO TIRE_PAYMENT (
                    PAYMENT_AMOUNT, PAYMENT_DATE, T_ASSIGNMENT_ID, TIRE_ID, ADMIN_ID
                ) VALUES (%s, CURRENT_DATE, %s, %s, %s)
            """, (amount, assignment_id, tire_id, self.admin_id))

            conn.commit()

            QMessageBox.information(dialog, "Payment Successful",
                                    f"₱{amount:.2f} recorded for Tire {tire_sn}.")
            dialog.accept()

            self.load_tire_payments_data(table)

        except Exception as e:
            conn.rollback()
            QMessageBox.critical(dialog, "Error", f"Failed to record payment: {str(e)}")
        finally:
            conn.close()







    def show_payment_history(self, assignment_id, tire_id, tire_sn):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Payment History for {tire_sn}")
        dialog.setFixedSize(600, 400)

        layout = QVBoxLayout()
        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["Date", "Amount", "Admin"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(table)

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT p.PAYMENT_DATE, p.PAYMENT_AMOUNT, a.ADMIN_USERNAME
                FROM TIRE_PAYMENT p
                JOIN ADMIN a ON p.ADMIN_ID = a.ADMIN_ID
                WHERE p.T_ASSIGNMENT_ID = %s AND p.TIRE_ID = %s
                ORDER BY p.PAYMENT_DATE ASC
            """, (assignment_id, tire_id))
            rows = cursor.fetchall()
            table.setRowCount(len(rows))

            for i, (date, amount, admin) in enumerate(rows):
                table.setItem(i, 0, QTableWidgetItem(date.strftime("%Y-%m-%d")))
                table.setItem(i, 1, QTableWidgetItem(f"₱{amount:.2f}"))
                table.setItem(i, 2, QTableWidgetItem(admin))

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load history: {e}")
        finally:
            conn.close()

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dialog.close)
        layout.addWidget(btn_close, alignment=Qt.AlignRight)

        dialog.setLayout(layout)
        dialog.exec_()







    def clear_filter_assigned_tires(self, table):
        self.status_cb.setCurrentIndex(0)  # All Statuses
        self.assigned_from_date.setDate(QDate.currentDate().addMonths(-1))
        self.assigned_to_date.setDate(QDate.currentDate())
        self.admin_cb.setCurrentIndex(0)  # All Admins
        self.load_assigned_tires_data(table)





    def clear_filter_payments(self, table):
        self.payment_driver_cb.setCurrentIndex(0)
        self.payment_status_cb.setCurrentIndex(0)
        self.payment_admin_cb.setCurrentIndex(0)
        self.load_tire_payments_data(table)




if __name__ == "__main__":
    app = QApplication(sys.argv)
    tire_window2 = TireWindow(1)
    tire_window2.show()
    sys.exit(app.exec_())