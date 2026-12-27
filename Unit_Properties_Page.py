import sys
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QFrame, QMessageBox, QPushButton,
    QVBoxLayout, QHBoxLayout, QStackedWidget, QSizePolicy, QLineEdit,
    QGridLayout, QGroupBox, QGraphicsDropShadowEffect
)
from PyQt5.QtGui import QPixmap, QColor, QFont, QIcon
from PyQt5.QtCore import Qt, QSize
from Edit_Unit_Page import Edit_Unit_Page
import psycopg2
from Unit_Remittance_History import Unit_Remittance_History
from Unit_Expenses import Unit_Expenses
from Unit_Tire_History import Unit_Tire_History
from dotenv import load_dotenv
from utils import resource_path
import os

load_dotenv()


class Unit_Properties_Page(QWidget):
    def __init__(self, switch_page_callback=None, admin_id=None, unit_id=None, unit_type=None, unit_status=None):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.unit_id = unit_id
        self.unit_type = unit_type
        self.unit_status = unit_status
        self.current_admin_username = self.get_admin_username()
        self.setWindowTitle(f"Unit Property - {unit_id}")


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

        self.stack = QStackedWidget()
        self.pages = {}
        self.initUI()
        self.load_unit_details()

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

        # Top bar with logo - Modern styling
        top_widget = QWidget()
        top_widget.setObjectName("topWidget")
        top_widget.setStyleSheet("""
            #topWidget { 
                background-color: white; 
                border-bottom: 1px solid #e0e0e0;
            }
        """)
        top_widget.setFixedHeight(80)

        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(30, 20, 30, 20)
        top_layout.setSpacing(0)

        # Empty container for alignment (matches assignments page)
        search_container = QWidget()
        search_container.setFixedSize(40, 40)
        top_layout.addWidget(search_container)

        top_layout.addStretch()

        # Logo on right side with shadow effect
        logo_label = QLabel()
        logo_label.setPixmap(QPixmap(resource_path("Images/logo.png")).scaled(150, 40, Qt.KeepAspectRatio))
        top_layout.addWidget(logo_label)

        # Main content area with modern card styling
        content_widget = QWidget()
        content_widget.setStyleSheet("background-color: #f5f7fa;")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(50, 30, 50, 30)
        content_layout.setSpacing(20)

        # Title and buttons layout
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)

        title_label = QLabel("Unit Properties")
        title_label.setStyleSheet("""
            font-size: 24px; 
            font-weight: 600; 
            font-family: 'Poppins';
            color: #2c3e50;
        """)
        title_layout.addWidget(title_label)

        title_layout.addStretch()

        # Action buttons with consistent styling
        btn_back = QPushButton("Back")
        btn_back.setFixedSize(100, 40)
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.setStyleSheet("""
            QPushButton {
                background-color: #3b6dbd;
                color: white;
                border-radius: 5px;
                font-family: 'Poppins';
                font-size: 14px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #2a5bac;
            }
        """)
        btn_back.setGraphicsEffect(self.create_shadow())
        btn_back.clicked.connect(self.back_to_previous_page)
        title_layout.addWidget(btn_back)

        btn_edit = QPushButton("Edit")
        btn_edit.setFixedSize(100, 40)
        btn_edit.setCursor(Qt.PointingHandCursor)
        btn_edit.setStyleSheet("""
            QPushButton {
                background-color: #d80737;
                color: white;
                border-radius: 5px;
                font-family: 'Poppins';
                font-size: 14px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #c20631;
            }
        """)
        btn_edit.setGraphicsEffect(self.create_shadow())
        btn_edit.clicked.connect(self.show_edit_window)
        title_layout.addWidget(btn_edit)

        content_layout.addLayout(title_layout)

        # Tab navigation with underlined style (matches assignments page)
        tabbed_pane_layout = QHBoxLayout()
        tabbed_pane_layout.setSpacing(40)
        tabbed_pane_layout.setContentsMargins(50, 0, 50, 0)

        self.remittance_btn = QPushButton("Remittance")
        self.expenses_btn = QPushButton("Expenses")
        self.allDriver_btn = QPushButton("Unit Tire History")

        tabbed_pane_layout.addWidget(self.remittance_btn)
        tabbed_pane_layout.addWidget(self.expenses_btn)
        tabbed_pane_layout.addWidget(self.allDriver_btn)
        tabbed_pane_layout.addStretch()

        # Set consistent button widths
        self.remittance_btn.setFixedWidth(120)
        self.expenses_btn.setFixedWidth(120)
        self.allDriver_btn.setFixedWidth(120)

        # Apply initial styles (matches assignments page)
        self.remittance_btn.setStyleSheet(self.inactive_style)
        self.expenses_btn.setStyleSheet(self.inactive_style)
        self.allDriver_btn.setStyleSheet(self.inactive_style)

        # Connect signals
        self.remittance_btn.clicked.connect(lambda: self.set_active_button(self.remittance_btn, 'Remittance'))
        self.expenses_btn.clicked.connect(lambda: self.set_active_button(self.expenses_btn, 'Expenses'))
        self.allDriver_btn.clicked.connect(lambda: self.set_active_button(self.allDriver_btn, 'Unit Tire History'))

        content_layout.addLayout(tabbed_pane_layout)

        # Unit info card with modern styling
        info_card = QGroupBox()
        info_card.setStyleSheet("""
            QGroupBox {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 10px;
                font-family: 'Poppins';
                padding-top: 20px;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 5px;
                color: #555;
                font-weight: 500;
            }
            QLabel {
                font-size: 14px;
                color: #333;
            }
        """)

        # Add shadow effect (matches assignments page)
        shadow = self.create_shadow()
        info_card.setGraphicsEffect(shadow)

        info_layout = QGridLayout(info_card)
        info_layout.setHorizontalSpacing(30)
        info_layout.setVerticalSpacing(15)
        info_layout.setContentsMargins(20, 20, 20, 20)

        # First row - Unit ID, Type, Plate Number
        unit_id_label = QLabel("Unit ID:")
        unit_id_label.setStyleSheet("font-weight: 600; color: #555;")
        info_layout.addWidget(unit_id_label, 0, 0)

        self.unit_id_label = QLabel(str(self.unit_id))
        self.unit_id_label.setStyleSheet("font-weight: 500;")
        info_layout.addWidget(self.unit_id_label, 0, 1)

        type_label = QLabel("Type:")
        type_label.setStyleSheet("font-weight: 600; color: #555;")
        info_layout.addWidget(type_label, 0, 2)

        self.type_label = QLabel(self.unit_type)
        self.type_label.setStyleSheet("font-weight: 500;")
        info_layout.addWidget(self.type_label, 0, 3)

        plate_num_label = QLabel("Plate Number:")
        plate_num_label.setStyleSheet("font-weight: 600; color: #555;")
        info_layout.addWidget(plate_num_label, 0, 4)

        self.plate_num_label = QLabel()
        self.plate_num_label.setStyleSheet("font-weight: 500;")
        info_layout.addWidget(self.plate_num_label, 0, 5)

        # Second row - Route, Rent Fee
        route_label = QLabel("Route:")
        route_label.setStyleSheet("font-weight: 600; color: #555;")
        info_layout.addWidget(route_label, 1, 0)

        self.route_label = QLabel()
        self.route_label.setStyleSheet("font-weight: 500;")
        info_layout.addWidget(self.route_label, 1, 1)

        rent_fee_label = QLabel("Rent Fee:")
        rent_fee_label.setStyleSheet("font-weight: 600; color: #555;")
        info_layout.addWidget(rent_fee_label, 1, 4)

        self.rent_fee_label = QLabel()
        self.rent_fee_label.setStyleSheet("font-weight: 500; color: #27ae60;")
        info_layout.addWidget(self.rent_fee_label, 1, 5)

        # Third row - Status, Registered By
        status_label = QLabel("Status:")
        status_label.setStyleSheet("font-weight: 600; color: #555;")
        info_layout.addWidget(status_label, 2, 0)

        self.status_label = QLabel(self.unit_status)
        info_layout.addWidget(self.status_label, 2, 1)

        registered_by_label = QLabel("Registered By:")
        registered_by_label.setStyleSheet("font-weight: 600; color: #555;")
        info_layout.addWidget(registered_by_label, 2, 4)

        self.registered_by_label = QLabel(self.current_admin_username)
        self.registered_by_label.setStyleSheet("font-weight: 500; color: #3498db;")
        info_layout.addWidget(self.registered_by_label, 2, 5)

        content_layout.addWidget(info_card)

        # Stacked widget for pages
        self.stack.setStyleSheet("""
            QStackedWidget {
                background-color: white;
                border-radius: 10px;
                border: 1px solid #e0e0e0;
            }
        """)
        self.stack.setGraphicsEffect(self.create_shadow())
        content_layout.addWidget(self.stack, 1)

        # Add widgets to main layout
        main_layout.addWidget(top_widget)
        main_layout.addWidget(content_widget)

        # Set initial active button
        self.set_active_button(self.remittance_btn, 'Remittance')

    def create_shadow(self, blur_radius=15, x_offset=3, y_offset=3, color=QColor(0, 0, 0, 60)):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        return shadow

    def set_active_button(self, button, page_name):
        # Reset all buttons to inactive style
        self.remittance_btn.setStyleSheet(self.inactive_style)
        self.expenses_btn.setStyleSheet(self.inactive_style)
        self.allDriver_btn.setStyleSheet(self.inactive_style)

        # Set the clicked button to active style
        button.setStyleSheet(self.active_style)
        self.active_button = button

        # Create or show the appropriate page
        if page_name not in self.pages:
            if page_name == 'Remittance':
                self.pages[page_name] = Unit_Remittance_History(self.unit_id)
            elif page_name == 'Expenses':
                self.pages[page_name] = Unit_Expenses(self.unit_id)
            elif page_name == 'Unit Tire History':
                self.pages[page_name] = Unit_Tire_History(self.unit_id)
            self.stack.addWidget(self.pages[page_name])

        self.stack.setCurrentWidget(self.pages[page_name])

    def show_edit_window(self):
        self.edit = Edit_Unit_Page(self.admin_id, self.unit_id, self.switch_page_callback)
        self.edit.show()

    def back_to_previous_page(self):
        if self.switch_page_callback:
            self.switch_page_callback('unit_management')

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

    def load_unit_details(self):
        try:
            conn = self.connect_to_db()
            if conn is None:
                return
            cursor = conn.cursor()
            cursor.execute("""
                SELECT UNIT_TYPE, UNIT_PLATE_NUM, UNIT_ROUTE, UNIT_STATUS, 
                       UNIT_RENT_FEE, ADMIN_ID
                FROM UNIT
                WHERE UNIT_ID = %s
            """, (self.unit_id,))
            result = cursor.fetchone()

            if result:
                unit_type, plate_num, route, status, rent_fee, admin_id = result

                self.type_label.setText(unit_type)
                self.plate_num_label.setText(plate_num)
                self.route_label.setText(route)
                self.rent_fee_label.setText(f"₱{float(rent_fee):,.2f}")
                self.status_label.setText(status)

                # Enhanced status styling
                if status.lower() == 'available':
                    self.status_label.setStyleSheet("""
                        color: #27ae60; 
                        font-weight: 600;
                        padding: 3px 8px;
                        background-color: #e8f5e9;
                        border-radius: 4px;
                    """)
                else:
                    self.status_label.setStyleSheet("""
                        color: #e74c3c; 
                        font-weight: 600;
                        padding: 3px 8px;
                        background-color: #ffebee;
                        border-radius: 4px;
                    """)

                # Fetch the admin who created the unit
                cursor.execute("SELECT ADMIN_USERNAME FROM ADMIN WHERE ADMIN_ID = %s", (admin_id,))
                admin_data = cursor.fetchone()
                admin_username = admin_data[0] if admin_data else "Unknown"
                self.registered_by_label.setText(admin_username)
            else:
                QMessageBox.warning(self, "Not Found", f"No data found for unit ID: {self.unit_id}")

        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Error fetching unit details: {e}")
        finally:
            if conn:
                conn.close()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Unit_Properties_Page(None, 1, 1, "Bus", "Not Available")
    window.resize(1000, 700)
    window.show()
    sys.exit(app.exec_())