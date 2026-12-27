import sys
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIntValidator, QIcon
import psycopg2
import sys, os, psycopg2
from dotenv import load_dotenv
from utils import resource_path

load_dotenv()


class AddProductDialog(QDialog):
    def __init__(self, admin_id=10, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add New Product")
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.setModal(True)
        self.admin_id = admin_id

        layout = QFormLayout(self)

        self.name_input = QLineEdit()
        self.description_input = QLineEdit()
        self.price_input = QLineEdit()
        self.quantity_input = QLineEdit()

        layout.addRow("Product Name:", self.name_input)
        layout.addRow("Description:", self.description_input)
        layout.addRow("Price:", self.price_input)
        layout.addRow("Initial Quantity (optional):", self.quantity_input)

        buttons = QHBoxLayout()
        self.add_button = QPushButton("Add Product")
        self.cancel_button = QPushButton("Cancel")

        buttons.addWidget(self.add_button)
        buttons.addWidget(self.cancel_button)

        layout.addRow(buttons)

        self.add_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)


class StockInDialog(QDialog):
    def __init__(self, product_name, admin_id=10, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Stock In - {product_name}")
        self.setModal(True)
        self.admin_id = admin_id

        layout = QFormLayout(self)

        self.quantity_input = QLineEdit()
        self.quantity_input.setValidator(QIntValidator(1, 9999))

        layout.addRow("Quantity to Add:", self.quantity_input)

        buttons = QHBoxLayout()
        self.confirm_button = QPushButton("Confirm")
        self.cancel_button = QPushButton("Cancel")

        buttons.addWidget(self.confirm_button)
        buttons.addWidget(self.cancel_button)

        layout.addRow(buttons)

        self.confirm_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)


class AssignProductDialog(QDialog):
    def __init__(self, product_name, price, current_stock, admin_id=10, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Assign {product_name}")
        self.setModal(True)
        self.admin_id = admin_id

        self.product_name = product_name
        self.price = price
        self.current_stock = current_stock

        layout = QFormLayout(self)

        # Unit dropdown
        self.unit_combo = QComboBox()
        self.populate_units()

        # Quantity input
        self.quantity_input = QLineEdit()
        self.quantity_input.setValidator(QIntValidator(1, current_stock))
        self.quantity_input.textChanged.connect(self.update_total)

        # Price label
        self.price_label = QLabel(f"₱{price:.2f}")

        # Total amount label
        self.total_label = QLabel("₱0.00")

        layout.addRow("Unit:", self.unit_combo)
        layout.addRow("Quantity:", self.quantity_input)
        layout.addRow("Price per unit:", self.price_label)
        layout.addRow("Total Amount:", self.total_label)

        buttons = QHBoxLayout()
        self.assign_button = QPushButton("Assign")
        self.cancel_button = QPushButton("Cancel")

        buttons.addWidget(self.assign_button)
        buttons.addWidget(self.cancel_button)

        layout.addRow(buttons)

        self.assign_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)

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

    def populate_units(self):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Get active units with their drivers and assignment IDs
            cursor.execute("""
                SELECT 
                    dua.ASSIGNMENT_ID,
                    u.UNIT_ID, 
                    u.UNIT_PLATE_NUM, 
                    u.UNIT_TYPE,
                    d.DRIVER_ID,
                    d.DRIVER_FNAME, 
                    d.DRIVER_LNAME
                FROM DRIVER_UNIT_ASSIGNMENT dua
                JOIN UNIT u ON dua.UNIT_ID = u.UNIT_ID
                JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
                WHERE d.IS_ACTIVE = TRUE 
                AND dua.STATUS = 'Assigned'
                AND dua.END_DATE IS NULL 
                AND u.UNIT_STATUS = 'Not Available'
                AND u.UNIT_TYPE = 'Bus'
                ORDER BY u.UNIT_PLATE_NUM
            """)

            for assignment_id, unit_id, plate_num, unit_type, driver_id, fname, lname in cursor.fetchall():
                display_text = f"{plate_num} ({unit_type}) - {fname} {lname}"
                # Store both assignment_id and unit_id as combo box data
                self.unit_combo.addItem(display_text, (assignment_id, unit_id))

            cursor.close()
            conn.close()

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load units: {str(e)}")

    def update_total(self):
        quantity = self.quantity_input.text()
        if quantity.isdigit():
            qty = int(quantity)
            total = qty * self.price
            self.total_label.setText(f"₱{total:.2f}")


class InventoryManagement(QMainWindow):
    def __init__(self, admin_id=10):
        super().__init__()
        self.setWindowTitle("Inventory Management")

        self.admin_id = admin_id

        self.initUI()
        self.showMaximized()
        self.load_inventory()

    def initUI(self):
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)

        self.layout = QVBoxLayout()
        self.central_widget.setLayout(self.layout)

        # Add product button
        self.add_product_btn = QPushButton("Add New Product")
        self.add_product_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.add_product_btn.clicked.connect(self.show_add_product_dialog)

        # Create a horizontal layout for the button to align it to the left
        button_layout = QHBoxLayout()
        button_layout.addWidget(self.add_product_btn)
        button_layout.addStretch()  # This will push the button to the left
        self.layout.addLayout(button_layout)

        # Inventory table
        self.inventory_table = QTableWidget()
        self.inventory_table.setColumnCount(6)
        self.inventory_table.setHorizontalHeaderLabels([
            "Product Name", "Description", "Price", "In Stock", "Actions", "ID"
        ])

        # Hide the ID column (column 5)
        self.inventory_table.setColumnHidden(5, True)

        # Configure table properties for better display
        self.inventory_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.inventory_table.horizontalHeader().setStretchLastSection(True)
        self.inventory_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.inventory_table.verticalHeader().setVisible(False)
        self.inventory_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.inventory_table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.layout.addWidget(self.inventory_table, stretch=1)

    def load_inventory(self):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            cursor.execute(
                "SELECT PRODUCT_ID, PRODUCT_NAME, DESCRIPTION, PRICE, IN_STOCK FROM PRODUCT ORDER BY PRODUCT_NAME")
            products = cursor.fetchall()

            self.inventory_table.setRowCount(len(products))

            for row, (product_id, name, desc, price, stock) in enumerate(products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(name))
                self.inventory_table.setItem(row, 1, QTableWidgetItem(desc))
                self.inventory_table.setItem(row, 2, QTableWidgetItem(f"₱{price:.2f}"))
                self.inventory_table.setItem(row, 3, QTableWidgetItem(str(stock)))

                # Action buttons
                btn_widget = QWidget()
                btn_layout = QHBoxLayout(btn_widget)

                stock_in_btn = QPushButton("Stock In")
                stock_in_btn.setStyleSheet("padding: 5px;")
                stock_in_btn.clicked.connect(
                    lambda _, p_id=product_id, p_name=name: self.stock_in_product(p_id, p_name))

                assign_btn = QPushButton("Assign")
                assign_btn.setStyleSheet("padding: 5px;")
                assign_btn.clicked.connect(lambda _, p_id=product_id, p_name=name, p_price=price, p_stock=stock:
                                           self.assign_product(p_id, p_name, p_price, p_stock))

                btn_layout.addWidget(stock_in_btn)
                btn_layout.addWidget(assign_btn)
                btn_layout.setContentsMargins(0, 0, 0, 0)

                self.inventory_table.setCellWidget(row, 4, btn_widget)
                self.inventory_table.setItem(row, 5, QTableWidgetItem(str(product_id)))  # Hidden product ID

            cursor.close()
            conn.close()

            # Adjust column widths
            self.inventory_table.resizeColumnsToContents()
            self.inventory_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load inventory: {str(e)}")

    def show_add_product_dialog(self):
        dialog = AddProductDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            name = dialog.name_input.text().strip()
            description = dialog.description_input.text().strip()
            price = dialog.price_input.text().strip()
            quantity = dialog.quantity_input.text().strip() or "0"

            if not name or not price:
                QMessageBox.warning(self, "Input Error", "Product name and price are required!")
                return

            try:
                price_val = float(price)
                quantity_val = int(quantity)

                conn = self.connect_to_db()
                cursor = conn.cursor()

                # In a real app, you'd get the actual admin ID from login session
                admin_id = self.admin_id

                cursor.execute("""
                    INSERT INTO PRODUCT (PRODUCT_NAME, DESCRIPTION, PRICE, IN_STOCK, ADMIN_ID)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING PRODUCT_ID
                """, (name, description, price_val, quantity_val, admin_id))

                product_id = cursor.fetchone()[0]

                if quantity_val > 0:
                    cursor.execute("""
                        INSERT INTO STOCK_IN (PRODUCT_ID, QUANTITY, ADMIN_ID)
                        VALUES (%s, %s, %s)
                    """, (product_id, quantity_val, admin_id))

                conn.commit()
                cursor.close()
                conn.close()

                self.load_inventory()

            except ValueError:
                QMessageBox.warning(self, "Input Error", "Please enter valid numbers for price and quantity!")
            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Failed to add product: {str(e)}")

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

    def stock_in_product(self, product_id, product_name):
        dialog = StockInDialog(product_name, self)
        if dialog.exec_() == QDialog.Accepted:
            quantity = dialog.quantity_input.text().strip()

            if not quantity.isdigit() or int(quantity) <= 0:
                QMessageBox.warning(self, "Input Error", "Please enter a valid positive quantity!")
                return

            quantity = int(quantity)

            try:
                conn = self.connect_to_db()
                cursor = conn.cursor()

                # In a real app, you'd get the actual admin ID from login session
                admin_id = self.admin_id

                # Update product stock
                cursor.execute("""
                    UPDATE PRODUCT 
                    SET IN_STOCK = IN_STOCK + %s 
                    WHERE PRODUCT_ID = %s
                """, (quantity, product_id))

                # Record stock in transaction
                cursor.execute("""
                    INSERT INTO STOCK_IN (PRODUCT_ID, QUANTITY, ADMIN_ID)
                    VALUES (%s, %s, %s)
                """, (product_id, quantity, admin_id))

                conn.commit()
                cursor.close()
                conn.close()

                self.load_inventory()

            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Failed to update stock: {str(e)}")

    def assign_product(self, product_id, product_name, price, current_stock):
        if current_stock <= 0:
            QMessageBox.warning(self, "Stock Error", "This product is out of stock!")
            return

        dialog = AssignProductDialog(product_name, price, current_stock, self)
        if dialog.exec_() == QDialog.Accepted:
            quantity = dialog.quantity_input.text().strip()
            assignment_data = dialog.unit_combo.currentData()  # This is now a tuple (assignment_id, unit_id)

            if not quantity.isdigit() or int(quantity) <= 0:
                QMessageBox.warning(self, "Input Error", "Please enter a valid positive quantity!")
                return

            quantity = int(quantity)
            total_amount = quantity * price
            assignment_id, unit_id = assignment_data  # Unpack the tuple

            try:
                conn = self.connect_to_db()
                cursor = conn.cursor()

                # Check current stock
                cursor.execute("SELECT IN_STOCK FROM PRODUCT WHERE PRODUCT_ID = %s", (product_id,))
                actual_stock = cursor.fetchone()[0]

                if actual_stock < quantity:
                    QMessageBox.warning(self, "Stock Error",
                                        f"Only {actual_stock} items available now. Please adjust your quantity.")
                    return

                # Update product stock
                cursor.execute("""
                    UPDATE PRODUCT 
                    SET IN_STOCK = IN_STOCK - %s 
                    WHERE PRODUCT_ID = %s
                """, (quantity, product_id))

                # Record assignment with reference to driver-unit assignment
                cursor.execute("""
                    INSERT INTO PRODUCT_ASSIGNMENT (
                        PRODUCT_ID, 
                        ASSIGNMENT_ID,
                        QUANTITY, 
                        PRICE_AT_ASSIGNMENT, 
                        TOTAL_AMOUNT, 
                        ADMIN_ID
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    product_id,
                    assignment_id,  # Using the driver-unit assignment ID
                    quantity,
                    price,
                    total_amount,
                    self.admin_id
                ))

                conn.commit()
                cursor.close()
                conn.close()

                self.load_inventory()

                QMessageBox.information(self, "Success",
                                        f"Successfully assigned {quantity} {product_name}(s) to the unit!")

            except Exception as e:
                QMessageBox.critical(self, "Database Error", f"Failed to assign product: {str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InventoryManagement()
    window.show()
    sys.exit(app.exec_())