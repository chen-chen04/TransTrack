import sys
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtSvg import *
from decimal import Decimal
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from datetime import datetime
import psycopg2
import sys, os, psycopg2
from TireWindow import TireWindow
from utils import resource_path
from dotenv import load_dotenv

load_dotenv()


class AddProductDialog(QDialog):
    def __init__(self, admin_id=10, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add New Product")
        self.setModal(True)
        self.admin_id = admin_id

        layout = QFormLayout(self)

        self.name_input = QLineEdit()
        self.description_input = QLineEdit()
        self.price_input = QLineEdit()
        self.quantity_input = QLineEdit()

        layout.addRow("Parts Name:", self.name_input)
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
                display_text = f"Unit {unit_id} - {fname} {lname}"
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
    def __init__(self, admin_id=10, switch_page_callback=None):
        super().__init__()
        self.setWindowTitle("Inventory Management")
        self.admin_id = admin_id
        self.switch_page_callback = switch_page_callback
        self.initUI()
        # self.showMaximized()
        self.load_inventory()

    def initUI(self):
        self.central_widget = QWidget()
        self.central_widget.setObjectName("central")
        self.central_widget.setStyleSheet("""
            #central {
                background-color: #fafafa;                              
            }
        """)
        self.setCentralWidget(self.central_widget)

        central_layout = QVBoxLayout()
        central_layout.setContentsMargins(30, 50, 30, 30)
        central_layout.setSpacing(30)
        self.central_widget.setLayout(central_layout)

        title = QLabel("Inventory")
        title.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins';")

        tire_btn = QPushButton("Tire Inventory")
        tire_btn.clicked.connect(self.show_tire_inv)
        tire_btn.setFixedSize(150, 40)
        tire_btn.setGraphicsEffect(self.create_shadow())
        tire_btn.setCursor(Qt.PointingHandCursor)
        tire_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                color: black;
                border-radius: 5px;
                padding: 8px 12px;
                font-family: 'Poppins';
                font-size: 14px;
                border: none;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: gray; color: white;  /* Darker green on hover */
            }
            QPushButton:pressed {
                background-color: gray; color: white; /* Even darker when pressed */
            }
            QPushButton::icon {
                padding-left: 5px;  /* Space between icon and text */
            }
        """)

        curr_inv_status_btn = QPushButton("  Export PDF")
        curr_inv_status_btn.clicked.connect(self.ready_generate)
        curr_inv_status_btn.setFixedSize(150, 40)

        curr_inv_status_btn.setIcon(QIcon(resource_path("Images/download.svg")))
        curr_inv_status_btn.setIconSize(QSize(30, 30))  # Set appropriate icon size

        curr_inv_status_btn.setCursor(Qt.PointingHandCursor)
        curr_inv_status_btn.setGraphicsEffect(self.create_shadow())

        # Style the button
        curr_inv_status_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                color: black;
                border-radius: 5px;
                padding: 8px 12px;
                font-family: 'Poppins';
                font-size: 14px;
                border: none;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: gray; color: white;  
            }
            QPushButton:pressed {
                background-color: gray; color: white; 
            }
            QPushButton::icon {
                padding-left: 5px; 
            }
        """)
        self.add_product_btn = QPushButton("  Add Product")
        self.add_product_btn.clicked.connect(self.show_add_product_dialog)
        self.add_product_btn.setFixedSize(150, 40)

        self.add_product_btn.setIcon(QIcon(resource_path("Images/add.svg")))
        self.add_product_btn.setIconSize(QSize(30, 30))  # Set appropriate icon size

        self.add_product_btn.setCursor(Qt.PointingHandCursor)
        self.add_product_btn.setGraphicsEffect(self.create_shadow())

        self.add_product_btn.setStyleSheet("""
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

        # self.add_product_btn = QPushButton("Add New Product")
        # self.add_product_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        # Create a horizontal layout for the button to align it to the left
        button_layout = QHBoxLayout()
        button_layout.addWidget(title)
        button_layout.addStretch()
        button_layout.addWidget(tire_btn)
        button_layout.addWidget(curr_inv_status_btn)
        button_layout.addWidget(self.add_product_btn)
        central_layout.addLayout(button_layout)

        summary = QHBoxLayout()
        summary.setContentsMargins(0, 0, 0, 0)
        summary.setSpacing(3)

        inv_value_widget = QWidget()
        inv_value_widget.setContentsMargins(10, 10, 10, 10)
        inv_value_widget.setStyleSheet(
            "background: white; max-width: 300px; min-width:300px; border-top-left-radius: 10px; border-top-right-radius: 0px; border-bottom-left-radius: 10px; border-bottom-right-radius: 0px;")
        vlayout = QVBoxLayout()
        inv_value_widget.setLayout(vlayout)
        inv_value_label = QLabel("Total Inventory Value")
        inv_value_label.setStyleSheet("font-size: 15px; font-weight: bold; font-family: 'Poppins'; color: gray;")
        vlayout.addWidget(inv_value_label)
        self.inv_value = QLabel("0.00")
        self.inv_value.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins';")
        vlayout.addWidget(self.inv_value)
        summary.addWidget(inv_value_widget)

        inv_summary = QWidget()
        inv_summary.setObjectName("inv_summary")
        inv_summary.setStyleSheet("""
            #inv_summary {
                background: white;   
            }
        """)
        inv_summary.setContentsMargins(30, 20, 20, 20)
        inv_summary_layout = QVBoxLayout()
        inv_summary.setLayout(inv_summary_layout)

        self.total_product = QLabel("")
        self.total_product.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins';")
        inv_summary_layout.addWidget(self.total_product)

        self.stock_line = QHBoxLayout()
        self.stock_line.setContentsMargins(0, 5, 0, 0)
        self.stock_line.setSpacing(2)
        self.green_line = QWidget()
        self.green_line.setStyleSheet("background:#58855C; min-height: 10px; max-height:10px; border-radius: 5px;")
        self.stock_line.addWidget(self.green_line)
        self.yellow_line = QWidget()
        self.yellow_line.setStyleSheet("background:yellow; min-height: 10px; max-height:10px; border-radius: 5px;")
        self.stock_line.addWidget(self.yellow_line)
        self.red_line = QWidget()
        self.red_line.setStyleSheet("background:red; min-height: 10px; max-height:10px; border-radius: 5px;")
        self.stock_line.addWidget(self.red_line)
        self.stock_line.addStretch()
        inv_summary_layout.addLayout(self.stock_line)

        stock_layout = QHBoxLayout()
        green_widget = QWidget()
        green_widget.setStyleSheet(
            "max-width: 5px; min-width: 5px; min-height: 12px; max-height:12px; background-color: green;")
        self.suffiecient_stock = QLabel("Sufficient Stock: ")
        orange_widget = QWidget()
        orange_widget.setStyleSheet(
            "max-width: 5px; min-width: 5px; min-height: 12px; max-height:12px; background-color: orange;")
        self.low_stock = QLabel("Low Stock: ")
        red_widget = QWidget()
        red_widget.setStyleSheet(
            "max-width: 5px; min-width: 5px; min-height: 12px; max-height:12px; background-color: red;")
        self.out_of_stock = QLabel("Out of Stock: ")
        stock_layout.addWidget(green_widget)
        stock_layout.addWidget(self.suffiecient_stock)
        stock_layout.addWidget(orange_widget)
        stock_layout.addWidget(self.low_stock)
        stock_layout.addWidget(red_widget)
        stock_layout.addWidget(self.out_of_stock)
        stock_layout.addStretch()
        inv_summary_layout.addLayout(stock_layout)

        # stock_layout.setSpacing(20)
        summary.addWidget(inv_summary)

        total_stock = QWidget()
        total_stock.setContentsMargins(10, 10, 10, 10)
        total_stock.setStyleSheet(
            "background: white; max-width: 300px; min-width:300px; border-top-left-radius: 0px; border-top-right-radius: 10px; border-bottom-left-radius: 0px; border-bottom-right-radius: 10px;")
        vlayout = QVBoxLayout()
        total_stock.setLayout(vlayout)

        total_stock_label = QLabel("Total Stock")
        total_stock_label.setStyleSheet("font-size: 15px; font-weight: bold; font-family: 'Poppins'; color: gray;")
        vlayout.addWidget(total_stock_label)
        self.total_stock_num = QLabel("")
        self.total_stock_num.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins';")
        vlayout.addWidget(self.total_stock_num)

        summary.addWidget(total_stock)

        history = QVBoxLayout()
        movement_btn = QPushButton("View Movement History")
        movement_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                min-width: 100px;
                min-height:35px; 
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        movement_btn.clicked.connect(self.show_movement_history)
        movement_btn.setGraphicsEffect(self.create_shadow())
        history.addWidget(movement_btn)
        assigned_history = QPushButton("View Assigned Parts")
        assigned_history.setStyleSheet("""
            QPushButton {
                background-color: white;
                border-radius: 5px;
                padding: 5px 15px;
                font-family: 'Poppins';
                min-width: 100px; min-height: 35px; font-weight: 500;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        assigned_history.setGraphicsEffect(self.create_shadow())
        assigned_history.clicked.connect(self.show_assigned_history)
        history.addWidget(assigned_history)
        summary.addSpacing(30)
        summary.addLayout(history)

        central_layout.addLayout(summary)

        functions = QWidget()
        functions_layout = QHBoxLayout(functions)
        central_layout.addWidget(functions)

        # Search components
        search_container = QHBoxLayout()
        search_container.setSpacing(10)

        search_line = QWidget()
        search_line_layout = QHBoxLayout(search_line)
        search_line_layout.setSpacing(10)
        search_line_layout.setAlignment(Qt.AlignLeft)
        search_line.setStyleSheet("background-color: white; max-width: 350px; max-height: 40px; border-radius: 5px;")
        search_line.setGraphicsEffect(self.create_shadow())

        self.search_rec = QLineEdit()
        self.search_rec.setPlaceholderText("Search Parts")
        self.search_rec.setFixedHeight(20)
        self.search_rec.setFixedWidth(300)
        self.search_rec.setStyleSheet(
            "border: none; background-color: transparent; font-family: 'Poppins'; font-size: 14px;")
        self.search_rec.returnPressed.connect(self.load_inventory)
        self.search_rec.textChanged.connect(self.load_inventory)
        search_line_layout.addWidget(self.search_rec)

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

        # search_container.addWidget(container)
        search_container.addWidget(search_line)
        search_container.addStretch()
        functions_layout.addLayout(search_container)
        functions_layout.addStretch()

        lbl_status_filter = QLabel("Status:")
        lbl_status_filter.setStyleSheet("font-family: 'Poppins'; font-size: 14px; color: gray")
        self.cbx_status_filter = QComboBox()
        self.cbx_status_filter.addItems(["All", "Sufficient Stock", "Low Stock", "Out of Stock"])
        self.cbx_status_filter.currentTextChanged.connect(self.load_inventory)
        self.cbx_status_filter.setStyleSheet(
            "background-color: white; border-radius: 5px; min-width: 130; min-height: 30px; font-family: 'Poppins'; font-size: 14px;")
        self.cbx_status_filter.setGraphicsEffect(self.create_shadow())
        functions_layout.addWidget(lbl_status_filter)
        functions_layout.addWidget(self.cbx_status_filter)

        lbl_status_filter = QLabel("Sort By:")
        lbl_status_filter.setStyleSheet("font-family: 'Poppins'; font-size: 14px; color: gray")
        self.sort_by = QComboBox()
        self.sort_by.addItems(["Date Added", "Name", "Price"])
        self.sort_by.currentTextChanged.connect(self.load_inventory)
        self.sort_by.setStyleSheet(
            "background-color: white; border-radius: 5px; min-width: 130; min-height: 30px; font-family: 'Poppins'; font-size: 14px;")
        self.sort_by.setGraphicsEffect(self.create_shadow())
        functions_layout.addWidget(lbl_status_filter)
        functions_layout.addWidget(self.sort_by)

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
        functions_layout.addWidget(self.clear_filter_btn)

        # Inventory table
        self.inventory_table = QTableWidget()
        self.inventory_table.setColumnCount(7)  # Changed from 6 to 7
        self.inventory_table.setHorizontalHeaderLabels([
            "Parts Name", "Description", "Price", "In Stock", "Status", "Actions", "ID"
        ])

        # Hide the ID column (now column 6)
        self.inventory_table.setColumnHidden(6, True)
        self.inventory_table.verticalHeader().setDefaultSectionSize(60)  # Adjust height (default is 30-35)

        # Configure table properties for better display
        self.inventory_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.inventory_table.horizontalHeader().setStretchLastSection(True)
        self.inventory_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.inventory_table.verticalHeader().setVisible(False)
        self.inventory_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.inventory_table.setEditTriggers(QTableWidget.NoEditTriggers)

        central_layout.addWidget(self.inventory_table, stretch=1)

    def show_tire_inv(self):
        self.tire_window = TireWindow(self.admin_id)
        self.tire_window.show()

    def show_movement_history(self):
        dialog = MovementHistoryDialog(parent=self)
        dialog.exec_()

    def show_assigned_history(self):
        dialog = ProductAssignmentHistoryDialog(parent=self, db_connection_func=self.connect_to_db)
        dialog.exec_()

    def ready_generate(self):
        self.search_rec.clear()
        self.load_inventory()
        self.generate_inventory_pdf()

    from PyQt5.QtWidgets import QFileDialog

    def generate_inventory_pdf(self):
        # Get current selected status
        if self.inventory_table.rowCount() == 0:
            QMessageBox.warning(self, "Warning", "No data to generate report")
            return

        status_filter = self.cbx_status_filter.currentText()

        # Title based on status
        if status_filter == "All":
            title = "Inventory Stock Level"
        elif status_filter == "Sufficient Stock":
            title = "Inventory Stock Level for Sufficient Stock"
        elif status_filter == "Low Stock":
            title = "Inventory Stock Level for Low Stock"
        elif status_filter == "Out of Stock":
            title = "Out of Stock Parts"
        else:
            title = "Inventory Stock Level"

        # Get admin info using self.admin_id
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()
            cursor.execute("SELECT ADMIN_FNAME, ADMIN_LNAME FROM ADMIN WHERE ADMIN_ID = %s", (self.admin_id,))
            admin_data = cursor.fetchone()
            admin_name = f"{admin_data[0]} {admin_data[1]}" if admin_data else "Unknown Admin"
            cursor.close()
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to get admin info: {str(e)}")
            return

        # Ask user where to save the PDF
        report_date = datetime.now().strftime("%Y-%m-%d")
        default_filename = f"{title} - {report_date}.pdf"
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Save PDF Report", default_filename, "PDF Files (*.pdf)"
        )

        if not save_path:
            return  # User cancelled

        # Setup PDF document
        doc = SimpleDocTemplate(save_path, pagesize=A4)
        elements = []
        styles = getSampleStyleSheet()

        # Title
        elements.append(Paragraph(title, styles['Title']))
        elements.append(Spacer(1, 12))

        # Table headers
        data = [["Product Name", "Description", "Price", "In Stock", "Status"]]

        # Populate table data
        for row in range(self.inventory_table.rowCount()):
            name = self.inventory_table.item(row, 0).text()
            desc = self.inventory_table.item(row, 1).text()
            price = self.inventory_table.item(row, 2).text()
            stock = self.inventory_table.item(row, 3).text()
            status = self.inventory_table.item(row, 4).text()
            data.append([name, desc, price, stock, status])

        # Table with font size 9
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 24))

        # Summary
        if status_filter == "All":
            elements.append(Paragraph(f"Total Inventory Value: {self.inv_value.text()}", styles['Normal']))
            elements.append(Paragraph(f"Number of Products: {self.total_product.text()}", styles['Normal']))
            elements.append(Paragraph(f"{self.suffiecient_stock.text()}", styles['Normal']))
            elements.append(Paragraph(f"{self.low_stock.text()}", styles['Normal']))
            elements.append(Paragraph(f"{self.out_of_stock.text()}", styles['Normal']))
            elements.append(Spacer(1, 12))

        # Admin info and report date
        elements.append(Paragraph(f"Generated by: {admin_name}", styles['Normal']))
        elements.append(Paragraph(f"Date Generated: {report_date}", styles['Normal']))

        # Build PDF
        try:
            doc.build(elements)
            QMessageBox.information(self, "PDF Generated", f"Report saved as:\n{save_path}")
        except Exception as e:
            QMessageBox.critical(self, "PDF Error", f"Failed to generate PDF: {str(e)}")


    def update_stock_lines(self, sufficient, low, out):
        total = sufficient + low + out
        if total == 0:
            # If no products, make all lines equal
            self.green_line.setFixedWidth(30)
            self.yellow_line.setFixedWidth(30)
            self.red_line.setFixedWidth(30)
            return

        # Calculate percentages
        green_width = int(300 * (sufficient / total))
        yellow_width = int(300 * (low / total))
        red_width = 300 - green_width - yellow_width  # Ensure total is 300

        # Set minimum width of 10px for visibility even if count is low
        green_width = max(10, green_width)
        yellow_width = max(10, yellow_width)
        red_width = max(10, red_width)

        self.green_line.setFixedWidth(green_width)
        self.yellow_line.setFixedWidth(yellow_width)
        self.red_line.setFixedWidth(red_width)

    def clear_filter(self):
        self.search_rec.clear()
        self.sort_by.setCurrentIndex(0)
        self.cbx_status_filter.setCurrentIndex(0)
        self.load_inventory()

    def calculate_inventory_stats(self):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Calculate total inventory value and stock quantities
            cursor.execute("""
                SELECT 
                    COUNT(PRODUCT_ID) as product_count,
                    SUM(PRICE * IN_STOCK) as total_value,
                    SUM(IN_STOCK) as total_stock,
                    SUM(CASE WHEN IN_STOCK = 0 THEN 1 ELSE 0 END) as out_of_stock,
                    SUM(CASE WHEN IN_STOCK > 0 AND IN_STOCK < 10 THEN 1 ELSE 0 END) as low_stock,
                    SUM(CASE WHEN IN_STOCK >= 10 THEN 1 ELSE 0 END) as sufficient_stock
                FROM PRODUCT
            """)

            stats = cursor.fetchone()
            product_count, total_value, total_stock, out_of_stock, low_stock, sufficient_stock = stats

            cursor.close()
            conn.close()

            return {
                'product_count': product_count or 0,
                'total_value': total_value or 0,
                'total_stock': total_stock or 0,
                'out_of_stock': out_of_stock or 0,
                'low_stock': low_stock or 0,
                'sufficient_stock': sufficient_stock or 0
            }

        except Exception as e:
            print(f"Error calculating inventory stats: {e}")
            return {
                'product_count': 0,
                'total_value': 0,
                'total_stock': 0,
                'out_of_stock': 0,
                'low_stock': 0,
                'sufficient_stock': 0
            }

    def load_inventory(self):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Get current filter values
            search_text = self.search_rec.text().strip().lower()
            status_filter = self.cbx_status_filter.currentText()
            sort_by = self.sort_by.currentText()

            # Base query
            query = "SELECT PRODUCT_ID, PRODUCT_NAME, DESCRIPTION, PRICE, IN_STOCK FROM PRODUCT"

            # Add WHERE clauses based on filters
            conditions = []
            params = []

            # Search filter
            # Search filter
            if search_text:
                conditions.append("(LOWER(PRODUCT_NAME) LIKE (%s) OR LOWER(DESCRIPTION) LIKE (%s))")
                params.extend([f"%{search_text}%", f"%{search_text}%"])

            # Status filter
            if status_filter != "All":
                if status_filter == "Sufficient Stock":
                    conditions.append("IN_STOCK >= 10")
                elif status_filter == "Low Stock":
                    conditions.append("IN_STOCK < 10 AND IN_STOCK > 0")
                elif status_filter == "Out of Stock":
                    conditions.append("IN_STOCK = 0")

            # Combine conditions
            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            # Add ORDER BY based on sort selection
            if sort_by == "Name":
                query += " ORDER BY PRODUCT_NAME"
            elif sort_by == "Price":
                query += " ORDER BY PRICE"
            else:  # Default is "Date Added" or no sort specified
                query += " ORDER BY PRODUCT_ID"  # Assuming PRODUCT_ID reflects insertion order

            # Execute the query with parameters if needed
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)

            products = cursor.fetchall()

            self.inventory_table.setStyleSheet("""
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

            header = self.inventory_table.horizontalHeader()
            header.setFixedHeight(60)  # Increase header height for better spacing
            header.setSectionResizeMode(QHeaderView.Stretch)
            header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # Align text left + vertically centered
            header.setStyleSheet("""
                QHeaderView::section {
                    padding: 16px 8px;  /* 12px top/bottom, 8px left/right */
                }
            """)

            self.inventory_table.setShowGrid(False)
            self.inventory_table.verticalHeader().setVisible(False)
            self.inventory_table.setAlternatingRowColors(True)

            self.inventory_table.setRowCount(len(products))

            for row, (product_id, name, desc, price, stock) in enumerate(products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(name))
                self.inventory_table.setItem(row, 1, QTableWidgetItem(desc))
                self.inventory_table.setItem(row, 2, QTableWidgetItem(f"₱{price:.2f}"))
                self.inventory_table.setItem(row, 3, QTableWidgetItem(str(stock)))

                # Add status item with colored background
                status_item = QTableWidgetItem()
                if stock == 0:
                    status_item.setText("Out of Stock")
                    status_item.setForeground(QBrush(QColor(200, 0, 0)))  # Dark Red Text
                elif stock < 10:
                    status_item.setText("Low Stock")
                    status_item.setForeground(QBrush(QColor(255, 140, 0)))  # Orange Text
                else:
                    status_item.setText("Sufficient Stock")
                    status_item.setForeground(QBrush(QColor(0, 128, 0)))  # Dark Green Text

                status_item.setFlags(status_item.flags() ^ Qt.ItemIsEditable)  # Make read-only
                self.inventory_table.setItem(row, 4, status_item)

                # Action buttons (now moved to column 5)
                btn_widget = QWidget()
                btn_layout = QHBoxLayout(btn_widget)

                stock_in_btn = QPushButton("Stock In")
                stock_in_btn.setStyleSheet("padding: 5px; font-family: 'Poppins'; font-weight: 400;")
                stock_in_btn.setGraphicsEffect(self.create_shadow())
                stock_in_btn.clicked.connect(
                    lambda _, p_id=product_id, p_name=name: self.stock_in_product(p_id, p_name))
                stock_in_btn.setCursor(Qt.PointingHandCursor)

                assign_btn = QPushButton("Assign")
                assign_btn.setStyleSheet("padding: 5px; font-family: 'Poppins'; font-weight: 400;")
                assign_btn.setGraphicsEffect(self.create_shadow())
                assign_btn.clicked.connect(lambda _, p_id=product_id, p_name=name, p_price=price, p_stock=stock:
                                           self.assign_product(p_id, p_name, p_price, p_stock))
                assign_btn.setCursor(Qt.PointingHandCursor)
                edit_btn = QPushButton()
                edit_btn.setFixedSize(25, 25)
                edit_btn.setCursor(Qt.PointingHandCursor)
                edit_btn.clicked.connect(lambda _, p_id=product_id: self.edit_product(p_id))

                edit_btn.setIcon(QIcon(resource_path("Images/edit.svg")))
                edit_btn.setIconSize(QSize(20, 20))  # Set appropriate icon size

                edit_btn.setCursor(Qt.PointingHandCursor)

                # Style the button
                edit_btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: white;
                        border-radius: 5px;
                        padding: 8px 12px;
                        font-family: 'Poppins';
                        font-size: 14px;
                        border: none;
                                            font-weight: 500;
                    }
                    QPushButton:hover {
                        background-color: #fafafa;  /* Darker green on hover */
                    }
                    QPushButton:pressed {
                        background-color: #fafafa;  /* Even darker when pressed */
                    }
                    QPushButton::icon {
                        padding-left: 5px;  /* Space between icon and text */
                    }
                """)
                del_btn = QPushButton()
                del_btn.setFixedSize(25, 25)
                del_btn.setCursor(Qt.PointingHandCursor)
                del_btn.clicked.connect(lambda _, p_id=product_id: self.delete_product(p_id))

                del_btn.setIcon(QIcon(resource_path("Images/delete.svg")))
                del_btn.setIconSize(QSize(20, 20))  # Set appropriate icon size

                del_btn.setCursor(Qt.PointingHandCursor)

                # Style the button
                del_btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: white;
                        border-radius: 5px;
                        padding: 8px 12px;
                        font-family: 'Poppins';
                        font-size: 14px;
                        border: none;
                                            font-weight: 500;
                    }
                    QPushButton:hover {
                        background-color: #fafafa;  /* Darker green on hover */
                    }
                    QPushButton:pressed {
                        background-color: #fafafa;  /* Even darker when pressed */
                    }
                    QPushButton::icon {
                        padding-left: 5px;  /* Space between icon and text */
                    }
                """)

                btn_layout.addWidget(stock_in_btn)
                btn_layout.addWidget(assign_btn)
                btn_layout.addWidget(edit_btn)
                btn_layout.addWidget(del_btn)
                btn_layout.setContentsMargins(0, 0, 0, 0)

                self.inventory_table.setCellWidget(row, 5, btn_widget)
                self.inventory_table.setItem(row, 6,
                                             QTableWidgetItem(str(product_id)))  # Hidden product ID (now column 6)

            cursor.close()
            conn.close()

            # Adjust column widths
            self.inventory_table.resizeColumnsToContents()
            self.inventory_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)

            # Update the summary widgets
            stats = self.calculate_inventory_stats()
            self.inv_value.setText(f"₱{stats['total_value']:,.2f}")
            self.total_stock_num.setText(f"{stats['total_stock']} in stock")
            self.total_product.setText(f"{stats['product_count']} Product{'s' if stats['product_count'] != 1 else ''}")
            self.suffiecient_stock.setText(f"Sufficient Stock: {stats['sufficient_stock']}")
            self.low_stock.setText(f"Low Stock: {stats['low_stock']}")
            self.out_of_stock.setText(f"Out of Stock: {stats['out_of_stock']}")

            # Update the stock status lines
            self.update_stock_lines(
                stats['sufficient_stock'],
                stats['low_stock'],
                stats['out_of_stock']
            )

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to load inventory: {str(e)}")

    def edit_product(self, product_id):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Check if product has any stock_in or assignment records
            cursor.execute("""
                SELECT COUNT(*) FROM STOCK_IN WHERE PRODUCT_ID = %s
                UNION ALL
                SELECT COUNT(*) FROM PRODUCT_ASSIGNMENT WHERE PRODUCT_ID = %s
            """, (product_id, product_id))

            stock_in_count, assignment_count = cursor.fetchone()[0], cursor.fetchone()[0]

            if stock_in_count > 0 or assignment_count > 0:
                QMessageBox.warning(self, "Cannot Edit",
                                    "This product cannot be edited because it has existing stock or assignment records.")
                return

            # Get current product details
            cursor.execute("""
                SELECT PRODUCT_NAME, DESCRIPTION, PRICE 
                FROM PRODUCT 
                WHERE PRODUCT_ID = %s
            """, (product_id,))

            product_data = cursor.fetchone()
            if not product_data:
                QMessageBox.warning(self, "Error", "Product not found.")
                return

            name, description, price = product_data

            # Create edit dialog
            dialog = QDialog(self)
            dialog.setWindowTitle("Edit Product")
            dialog.setFixedSize(400, 300)

            layout = QVBoxLayout(dialog)

            # Name field
            name_label = QLabel("Parts Name:")
            name_input = QLineEdit()
            name_input.setPlaceholderText(name)
            name_input.setText(name)

            # Description field
            desc_label = QLabel("Description:")
            desc_input = QTextEdit()
            desc_input.setPlaceholderText(description)
            desc_input.setText(description)

            # Price field
            price_label = QLabel("Price:")
            price_input = QLineEdit()
            price_input.setPlaceholderText(str(price))
            price_input.setText(str(price))

            # Validator for price (numeric only)
            price_validator = QDoubleValidator(0, 999999.99, 2)
            price_validator.setNotation(QDoubleValidator.StandardNotation)
            price_input.setValidator(price_validator)

            # Buttons
            btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            btn_box.accepted.connect(dialog.accept)
            btn_box.rejected.connect(dialog.reject)

            # Add widgets to layout
            layout.addWidget(name_label)
            layout.addWidget(name_input)
            layout.addWidget(desc_label)
            layout.addWidget(desc_input)
            layout.addWidget(price_label)
            layout.addWidget(price_input)
            layout.addWidget(btn_box)

            if dialog.exec_() == QDialog.Accepted:
                new_name = name_input.text().strip()
                new_desc = desc_input.toPlainText().strip()
                new_price = price_input.text().strip()

                # Validate inputs
                if not new_name:
                    QMessageBox.warning(self, "Error", "Product name cannot be empty.")
                    return

                if not new_price:
                    QMessageBox.warning(self, "Error", "Price cannot be empty.")
                    return

                try:
                    new_price = float(new_price)
                except ValueError:
                    QMessageBox.warning(self, "Error", "Invalid price format.")
                    return

                # Check if the new name/description combination already exists (excluding current product)
                cursor.execute("""
                    SELECT COUNT(*) FROM PRODUCT 
                    WHERE LOWER(PRODUCT_NAME) = LOWER(%s) 
                    AND LOWER(DESCRIPTION) = LOWER(%s)
                    AND PRODUCT_ID != %s
                """, (new_name, new_desc, product_id))

                if cursor.fetchone()[0] > 0:
                    QMessageBox.warning(self, "Error", "A product with this name and description already exists.")
                    return

                # Update product
                cursor.execute("""
                    UPDATE PRODUCT 
                    SET PRODUCT_NAME = %s, DESCRIPTION = %s, PRICE = %s
                    WHERE PRODUCT_ID = %s
                """, (new_name, new_desc, new_price, product_id))

                conn.commit()
                QMessageBox.information(self, "Success", "Product updated successfully.")
                self.load_inventory()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to edit product: {str(e)}")
        finally:
            cursor.close()
            conn.close()

    def delete_product(self, product_id):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Check if product has any stock_in or assignment records
            cursor.execute("""
                SELECT COUNT(*) FROM STOCK_IN WHERE PRODUCT_ID = %s
                UNION ALL
                SELECT COUNT(*) FROM PRODUCT_ASSIGNMENT WHERE PRODUCT_ID = %s
            """, (product_id, product_id))

            stock_in_count, assignment_count = cursor.fetchone()[0], cursor.fetchone()[0]

            if stock_in_count > 0 or assignment_count > 0:
                QMessageBox.warning(self, "Cannot Delete",
                                    "This product cannot be deleted because it has existing stock or assignment records.")
                return

            # Get product name for confirmation message
            cursor.execute("SELECT PRODUCT_NAME FROM PRODUCT WHERE PRODUCT_ID = %s", (product_id,))
            product_name = cursor.fetchone()[0]

            # Confirmation dialog
            confirm = QMessageBox.question(
                self,
                "Confirm Deletion",
                f"Are you sure you want to delete '{product_name}'?",
                QMessageBox.Yes | QMessageBox.No
            )

            if confirm == QMessageBox.Yes:
                cursor.execute("DELETE FROM PRODUCT WHERE PRODUCT_ID = %s", (product_id,))
                conn.commit()
                QMessageBox.information(self, "Success", "Product deleted successfully.")
                self.load_inventory()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete product: {str(e)}")
        finally:
            cursor.close()
            conn.close()

    def clear_search(self):
        """Clear the search box and show all rows in the table"""
        self.search_rec.clear()
        self.load_inventory()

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

    def create_shadow(self, blur_radius=20, x_offset=2, y_offset=5, color=QColor(220, 220, 220, 255)):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        return shadow


class MovementHistoryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Inventory Movement History")
        self.resize(1000, 600)

        # Store original date range
        self.original_start_date = None
        self.original_end_date = None

        # Layouts
        main_layout = QVBoxLayout()
        filter_layout = QHBoxLayout()
        bottom_layout = QHBoxLayout()

        # Date Range Filter Widgets
        self.start_date = QDateEdit(calendarPopup=True)
        self.end_date = QDateEdit(calendarPopup=True)

        self.filter_btn = QPushButton("Filter")
        self.filter_btn.clicked.connect(self.load_data)
        self.clear_filter = QPushButton("Clear")
        self.clear_filter.clicked.connect(self.clear_filters)

        filter_layout.addWidget(QLabel("From:"))
        filter_layout.addWidget(self.start_date)
        filter_layout.addWidget(QLabel("To:"))
        filter_layout.addWidget(self.end_date)
        filter_layout.addWidget(self.filter_btn)
        filter_layout.addWidget(self.clear_filter)

        # Table Widget
        self.table = QTableWidget()
        self.table.setColumnCount(6)  # Added column for running total
        self.table.setHorizontalHeaderLabels(["Type", "Date", "Parts Name", "Quantity", "Running Total", "Admin"])

        # Bottom Summary Label
        self.remaining_stock_label = QLabel("Remaining Stock: 0")
        self.initial_stock_label = QLabel("Initial Stock: 0")

        bottom_layout.addWidget(self.initial_stock_label)
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.remaining_stock_label)

        # Add layouts to main
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.table)
        main_layout.addLayout(bottom_layout)

        self.setLayout(main_layout)

        # Initialize with default dates
        self.initialize_date_range()
        self.load_data()

    def initialize_date_range(self):
        """Set the initial date range based on the earliest and latest movement dates"""
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Get the earliest and latest movement dates
            cursor.execute("""
                SELECT MIN(earliest_date), MAX(latest_date) FROM (
                    SELECT MIN(DATE_ADDED) as earliest_date, MAX(DATE_ADDED) as latest_date FROM STOCK_IN
                    UNION ALL
                    SELECT MIN(ASSIGNMENT_DATE) as earliest_date, MAX(ASSIGNMENT_DATE) as latest_date FROM PRODUCT_ASSIGNMENT
                ) AS date_ranges
            """)

            min_date, max_date = cursor.fetchone()

            if min_date and max_date:
                self.original_start_date = min_date
                self.original_end_date = max_date

                # Set the date widgets to the original range
                self.start_date.setDate(QDate(min_date.year, min_date.month, min_date.day))
                self.end_date.setDate(QDate(max_date.year, max_date.month, max_date.day))
            else:
                # If no records exist, use current date as default
                today = QDate.currentDate()
                self.start_date.setDate(today)
                self.end_date.setDate(today)

            cursor.close()
            conn.close()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to initialize date range: {str(e)}")

    def clear_filters(self):
        """Reset filters to original date range"""
        if self.original_start_date and self.original_end_date:
            self.start_date.setDate(QDate(
                self.original_start_date.year,
                self.original_start_date.month,
                self.original_start_date.day
            ))
            self.end_date.setDate(QDate(
                self.original_end_date.year,
                self.original_end_date.month,
                self.original_end_date.day
            ))
        self.load_data()

    def load_data(self):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Get date range values
            start = self.start_date.date().toPyDate()
            end = self.end_date.date().toPyDate()

            # Get initial stock (stock before the start date)
            initial_stock_query = """
                SELECT p.PRODUCT_NAME, 
                       COALESCE((
                           SELECT SUM(CASE 
                               WHEN m.TYPE = 'STOCK IN' THEN m.QUANTITY 
                               ELSE -m.QUANTITY 
                           END)
                           FROM (
                               SELECT 'STOCK IN' AS TYPE, s.DATE_ADDED, s.PRODUCT_ID, s.QUANTITY
                               FROM STOCK_IN s
                               WHERE s.DATE_ADDED < %s
                               UNION ALL
                               SELECT 'ASSIGNMENT' AS TYPE, pa.ASSIGNMENT_DATE, pa.PRODUCT_ID, pa.QUANTITY
                               FROM PRODUCT_ASSIGNMENT pa
                               WHERE pa.ASSIGNMENT_DATE < %s
                           ) m
                           WHERE m.PRODUCT_ID = p.PRODUCT_ID
                       ), 0) AS INITIAL_STOCK
                FROM PRODUCT p
            """
            cursor.execute(initial_stock_query, (start, start))
            initial_stocks = {row[0]: row[1] for row in cursor.fetchall()}

            # Get movements within date range
            movement_query = """
                SELECT m.TYPE, m.DATE_ADDED, m.PRODUCT_NAME, m.QUANTITY, m.ADMIN_NAME, m.PRODUCT_ID 
                FROM (
                    SELECT 'STOCK IN' AS TYPE, s.DATE_ADDED, p.PRODUCT_NAME, 
                           s.QUANTITY, 
                           a.ADMIN_FNAME || ' ' || a.ADMIN_LNAME AS ADMIN_NAME,
                           s.PRODUCT_ID
                    FROM STOCK_IN s
                    JOIN PRODUCT p ON s.PRODUCT_ID = p.PRODUCT_ID
                    JOIN ADMIN a ON s.ADMIN_ID = a.ADMIN_ID
                    WHERE s.DATE_ADDED BETWEEN %s AND %s
                    UNION ALL
                    SELECT 'ASSIGNMENT' AS TYPE, pa.ASSIGNMENT_DATE AS DATE_ADDED, p.PRODUCT_NAME, 
                           -pa.QUANTITY, 
                           a.ADMIN_FNAME || ' ' || a.ADMIN_LNAME AS ADMIN_NAME,
                           pa.PRODUCT_ID
                    FROM PRODUCT_ASSIGNMENT pa
                    JOIN PRODUCT p ON pa.PRODUCT_ID = p.PRODUCT_ID
                    JOIN ADMIN a ON pa.ADMIN_ID = a.ADMIN_ID
                    WHERE pa.ASSIGNMENT_DATE BETWEEN %s AND %s
                ) AS m
                ORDER BY m.DATE_ADDED ASC;
            """
            cursor.execute(movement_query, (start, end, start, end))
            records = cursor.fetchall()

            # Style the table
            self.style_table()

            # Load data into table with running totals
            self.table.setRowCount(len(records))
            product_running_totals = {name: initial_stocks.get(name, 0) for name in initial_stocks}

            for row_idx, row in enumerate(records):
                m_type, m_date, product_name, quantity, admin_name, product_id = row

                # Update running total for this product
                product_running_totals[product_name] = product_running_totals.get(product_name, 0) + quantity

                self.table.setItem(row_idx, 0, QTableWidgetItem(m_type))
                self.table.setItem(row_idx, 1, QTableWidgetItem(m_date.strftime("%Y-%m-%d")))
                self.table.setItem(row_idx, 2, QTableWidgetItem(product_name))
                self.table.setItem(row_idx, 3, QTableWidgetItem(str(quantity)))
                self.table.setItem(row_idx, 4, QTableWidgetItem(str(product_running_totals[product_name])))
                self.table.setItem(row_idx, 5, QTableWidgetItem(admin_name))

            # Calculate summary statistics
            total_initial_stock = sum(initial_stocks.values())
            total_final_stock = sum(product_running_totals.values())

            self.initial_stock_label.setText(f"Initial Stock (before {start}): {total_initial_stock}")
            self.initial_stock_label.setStyleSheet(
                "font-size: 15px; font-weight: bold; background: white; padding:8px; border-radius: 10px;")
            self.remaining_stock_label.setText(f"Remaining Stock (as of {end}): {total_final_stock}")
            self.remaining_stock_label.setStyleSheet(
                "font-size: 15px; font-weight: bold; background: white; padding:8px; border-radius: 10px;")

            cursor.close()
            conn.close()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load data: {str(e)}")

    def style_table(self):
        """Apply styling to the table"""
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

class ProductAssignmentHistoryDialog(QDialog):
    def __init__(self, parent=None, db_connection_func=None):
        super().__init__(parent)
        self.setWindowTitle("Inventory Assignment History")
        self.resize(1100, 600)

        self.connect_to_db = db_connection_func
        self.original_start_date = None
        self.original_end_date = None

        # Layouts
        main_layout = QVBoxLayout()
        filter_layout = QHBoxLayout()
        total_layout = QHBoxLayout()

        # Date Filter Widgets
        self.start_date = QDateEdit(calendarPopup=True)
        self.end_date = QDateEdit(calendarPopup=True)

        self.filter_btn = QPushButton("Filter")
        self.filter_btn.clicked.connect(self.load_data)
        self.clear_filter = QPushButton("Clear Filter")
        self.clear_filter.clicked.connect(self.clear_filters)

        # Filter Layout Widgets
        filter_layout.addWidget(QLabel("From:"))
        filter_layout.addWidget(self.start_date)
        filter_layout.addWidget(QLabel("To:"))
        filter_layout.addWidget(self.end_date)
        filter_layout.addWidget(self.filter_btn)
        filter_layout.addWidget(self.clear_filter)

        # Table Widget
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Assignment Date", "Unit ID",
            "Parts Name", "Quantity", "Price at Assignment",
            "Total Amount", "Driver Name"
        ])

        # Total Amount Label
        self.total_amount_label = QLabel("Total Amount: ₱ 0.00")
        self.total_amount_label.setStyleSheet(
            "font-family: 'Poppins'; font-size: 15px; font-weight: bold; padding: 8px; background: white; border-radius: 10px;")

        total_layout.addWidget(self.total_amount_label)

        # Add layouts to main layout
        main_layout.addLayout(filter_layout)
        main_layout.addWidget(self.table)
        main_layout.addLayout(total_layout)

        self.setLayout(main_layout)

        # Initialize with default dates and load data
        self.initialize_date_range()
        self.load_data()

    def initialize_date_range(self):
        """Set the initial date range based on the earliest and latest assignment dates"""
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Get the earliest and latest assignment dates
            cursor.execute("""
                SELECT MIN(ASSIGNMENT_DATE), MAX(ASSIGNMENT_DATE) 
                FROM PRODUCT_ASSIGNMENT
            """)

            min_date, max_date = cursor.fetchone()

            if min_date and max_date:
                self.original_start_date = min_date
                self.original_end_date = max_date

                # Set the date widgets to the original range
                self.start_date.setDate(QDate(min_date.year, min_date.month, min_date.day))
                self.end_date.setDate(QDate(max_date.year, max_date.month, max_date.day))
            else:
                # If no records exist, use current date as default
                today = QDate.currentDate()
                self.start_date.setDate(today)
                self.end_date.setDate(today)

            cursor.close()
            conn.close()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to initialize date range: {str(e)}")

    def clear_filters(self):
        """Reset filters to original date range"""
        if self.original_start_date and self.original_end_date:
            self.start_date.setDate(QDate(
                self.original_start_date.year,
                self.original_start_date.month,
                self.original_start_date.day
            ))
            self.end_date.setDate(QDate(
                self.original_end_date.year,
                self.original_end_date.month,
                self.original_end_date.day
            ))
        self.load_data()

    def load_data(self):
        try:
            conn = self.connect_to_db()
            cursor = conn.cursor()

            # Style the table
            self.style_table()

            # Date range values
            start = self.start_date.date().toPyDate()
            end = self.end_date.date().toPyDate()

            # Query with date filtering
            query = """
                SELECT pa.ASSIGNMENT_DATE,
                       u.UNIT_ID,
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
                WHERE pa.ASSIGNMENT_DATE BETWEEN %s AND %s
                ORDER BY pa.ASSIGNMENT_DATE;
            """

            cursor.execute(query, (start, end))
            records = cursor.fetchall()

            # Load records into table
            self.table.setRowCount(len(records))

            total_amount = Decimal('0.00')  # Initialize as Decimal

            for row_idx, row_data in enumerate(records):
                assignment_date, unit_id, product_name, quantity, price, amount, driver_name = row_data

                # Add to total amount (Decimal + Decimal)
                total_amount += amount

                # Create table items
                self.table.setItem(row_idx, 0, QTableWidgetItem(assignment_date.strftime("%Y-%m-%d")))
                self.table.setItem(row_idx, 1, QTableWidgetItem(str(unit_id)))
                self.table.setItem(row_idx, 2, QTableWidgetItem(product_name))
                self.table.setItem(row_idx, 3, QTableWidgetItem(str(quantity)))
                self.table.setItem(row_idx, 4, QTableWidgetItem(f"{float(price):.2f}"))  # Convert to float for display
                self.table.setItem(row_idx, 5, QTableWidgetItem(f"{float(amount):.2f}"))  # Convert to float for display
                self.table.setItem(row_idx, 6, QTableWidgetItem(driver_name))

            # Convert total to float for display formatting
            total_float = float(total_amount)
            self.total_amount_label.setText(f"Total Amount: ₱ {total_float:,.2f}")

            cursor.close()
            conn.close()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load data:\n{str(e)}")

    def style_table(self):
        """Apply styling to the table"""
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


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InventoryManagement(1)
    window.show()
    sys.exit(app.exec_())