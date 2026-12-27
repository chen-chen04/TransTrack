import sys

from PyQt5.QtGui import *
from PyQt5.QtSvg import *
from PyQt5.QtWidgets import *
import psycopg2
from PyQt5.QtCore import *
from dotenv import load_dotenv
from utils import resource_path
import os

load_dotenv()


class Unit_Management_Page(QWidget):
    def __init__(self, switch_page_callback, admin_id):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.setWindowTitle("Unit Management")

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

    def initUI(self):
        lower_widget = QWidget()
        lower_layout = QVBoxLayout(lower_widget)
        lower_layout.setContentsMargins(50, 30, 50, 30)
        lower_layout.setSpacing(20)
        lower_widget.setObjectName("lower_widget")
        lower_widget.setStyleSheet("""
            #lower_widget {
                background-color: transparent;                       
            }
        """)

        # Header layout
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)
        top_widget = QWidget()
        top_widget.setGraphicsEffect(self.create_shadow())
        top_widget.setLayout(top_layout)
        top_layout.setContentsMargins(20, 20, 20, 20)  # Left, Top, Right, Bottom
        top_widget.setStyleSheet("background-color: white;")
        top_widget.setGraphicsEffect(self.create_shadow())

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
        self.search_box.setPlaceholderText("Search Unit")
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
        search_container.addStretch()

        # Logo
        logo_label = QLabel()
        logo_label.setPixmap(QPixmap(resource_path("Images/logo.png")))
        top_layout.addLayout(search_container)
        top_layout.addWidget(logo_label)

        lbl_unit_page_header = QLabel("Units")
        lbl_unit_page_header.setStyleSheet("""
            QLabel {
                font-size: 20px; font-weight: bold; font-family: 'Poppins';
            }
        """)
        # lbl_unit_page_header.setAlignment(Qt.ALignLeft)
        # -----------------------------------------------------------------
        tabbed_pane = QWidget()
        tabbed_pane.setFixedWidth(400)
        tabbed_pane_layout = QHBoxLayout(tabbed_pane)
        tabbed_pane_layout.setSpacing(20)
        self.all_units = QPushButton("All Units")
        self.bus = QPushButton("Bus")
        self.jeep = QPushButton("Jeep")
        tabbed_pane_layout.addWidget(self.all_units)
        tabbed_pane_layout.addWidget(self.bus)
        tabbed_pane_layout.addWidget(self.jeep)

        self.all_units.setFixedWidth(100)
        self.bus.setFixedWidth(100)
        self.jeep.setFixedWidth(100)

        # Apply initial styles
        self.all_units.setStyleSheet(self.inactive_style)
        self.bus.setStyleSheet(self.inactive_style)
        self.jeep.setStyleSheet(self.inactive_style)

        # Connect signals
        self.all_units.clicked.connect(lambda: self.set_active_button(self.all_units, 'All'))
        self.bus.clicked.connect(lambda: self.set_active_button(self.bus, 'Bus'))
        self.jeep.clicked.connect(lambda: self.set_active_button(self.jeep, 'Jeepney'))

        status_filter_layout = QHBoxLayout()
        lbl_status_filter = QLabel("Status:")
        lbl_status_filter.setStyleSheet("font-family: 'Poppins'; font-size: 14px; color: gray")
        self.cbx_status_filter = QComboBox()
        self.cbx_status_filter.addItems(["All", "Vacant", "Occupied", "Under Maintenance"])
        self.cbx_status_filter.currentTextChanged.connect(self.apply_filters)
        status_filter_layout.addWidget(lbl_status_filter)
        status_filter_layout.addWidget(self.cbx_status_filter)
        self.cbx_status_filter.setStyleSheet(
            "background-color: white; border-radius: 5px; min-width: 130; min-height: 30px; font-family: 'Poppins'; font-size: 14px;")
        self.cbx_status_filter.setGraphicsEffect(self.create_shadow())

        # lbl_filter = QLabel("Filter:")
        # self.cbx_filter = QComboBox()
        # self.cbx_filter.addItems(["All", "Bus", "Jeepney"])
        # self.cbx_filter.currentTextChanged.connect(self.filter)

        # -----------------------------------------------------------------

        btn_archive = QPushButton()
        btn_archive.clicked.connect(self.archive)
        btn_archive.setFixedSize(40, 40)
        btn_archive.setIcon(QIcon(resource_path("Images/archive.svg")))
        btn_archive.setStyleSheet("""
            QPushButton {
                background-color: white;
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
        btn_archive.setGraphicsEffect(self.create_shadow())

        btn_add = QPushButton("  Add Unit")
        btn_add.clicked.connect(self.add_unit)
        btn_add.setFixedSize(150, 40)
        btn_add.setIcon(QIcon(resource_path("Images/add.svg")))
        btn_add.setIconSize(QSize(30, 30))
        btn_add.setCursor(Qt.PointingHandCursor)
        btn_add.setGraphicsEffect(self.create_shadow())
        btn_add.setStyleSheet("""
            QPushButton {
                background-color: #d80737;
                color: white;
                border-radius: 5px;
                padding: 8px 12px;
                font-family: 'Poppins';
                font-size: 14px;
                border: none; font-weight: 500;
            }
            QPushButton:hover {
                background-color: #c20631;  
            }
            QPushButton:pressed {
                background-color: #c20631;
            }
            QPushButton::icon {
                padding-left: 5px;  
            }
        """)

        # Add filter and buttons to the header
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(tabbed_pane)
        filter_layout.addStretch()
        filter_layout.addLayout(status_filter_layout)
        filter_layout.addWidget(btn_archive)
        filter_layout.addWidget(btn_add)

        # header_layout.addLayout(filter_layout)
        # header_layout.addWidget(lbl_unit_page_header, alignment=Qt.AlignCenter)
        # header_layout.addStretch()
        # header_layout.addWidget(btn_archive)

        lower_layout.addWidget(lbl_unit_page_header)
        lower_layout.addLayout(filter_layout)

        # Scroll area to hold dynamic unit widgets
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("border: none;")
        self.scroll_area.setGraphicsEffect(self.create_shadow())

        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setSpacing(20)
        self.scroll_area.setWidget(self.scroll_content)
        self.scroll_content.setStyleSheet("background-color: white; border-radius: 20px;")
        self.scroll_content.setGraphicsEffect(self.create_shadow())

        lower_layout.addWidget(self.scroll_area)
        # Bottom buttons layout

        main_layout = QVBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(top_widget)
        main_layout.addWidget(lower_widget)

        self.set_active_button(self.all_units, 'All')
        self.setLayout(main_layout)
        self.setAttribute(Qt.WA_StyledBackground, True)  # Force stylesheet background
        self.setStyleSheet("background-color: #fbfefe;")  # Simplified

        # self.load_units('All')

    def apply_filters(self):
        """Apply both type and status filters"""
        # Get current type filter (from active button)
        if self.active_button == self.all_units:
            unit_type = 'All'
        elif self.active_button == self.bus:
            unit_type = 'Bus'
        else:
            unit_type = 'Jeepney'

        # Get status filter
        status_filter = self.cbx_status_filter.currentText()
        self.search_box.clear()
        self.load_units_with_filters(unit_type, status_filter)

    def filter_table(self):
        unit_id = self.search_box.text().lower()
        self.load_units_with_filters(unit_type_filter=None, status_filter=None, unit_id=unit_id)

    def clear_search(self):
        """Clear the search box and show all rows in the table"""
        self.search_box.clear()
        self.load_units_with_filters()

    def load_units_with_filters(self, unit_type_filter="All", status_filter="All", unit_id=None):
        """Load units with both type and status filters applied"""
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            if unit_id == None:
                # Base query
                query = "SELECT UNIT_ID, UNIT_TYPE, UNIT_STATUS FROM UNIT WHERE UNIT_STATUS != 'Retired'"
                params = []

                # Add type filter if not "All"
                if unit_type_filter != "All":
                    query += " AND UNIT_TYPE = %s"
                    params.append(unit_type_filter)

                # Add status filter if not "All"
                if status_filter != "All":
                    if status_filter == "Vacant":
                        query += " AND UNIT_STATUS = 'Available'"
                    elif status_filter == "Occupied":
                        query += " AND UNIT_STATUS = 'Not Available'"
                    elif status_filter == "Under Maintenance":
                        query += " AND UNIT_STATUS = 'Under Maintenance'"

                query += " ORDER BY UNIT_ID ASC"
                cursor.execute(query, params)
                units = cursor.fetchall()
            else:
                query = "SELECT UNIT_ID, UNIT_TYPE, UNIT_STATUS FROM UNIT WHERE UNIT_STATUS != 'Retired' AND UNIT_ID == %s", (
                unit_id,)

                cursor.execute("""
                    SELECT 
                        u.UNIT_ID, 
                        u.UNIT_TYPE,
                        u.UNIT_STATUS
                    FROM 
                        UNIT u
                    WHERE 
                        u.UNIT_STATUS != 'Retired'
                        AND
                        u.UNIT_ID = %s
                """, (unit_id,))
                units = cursor.fetchall()

            # Clear layout before adding new filtered results
            for i in reversed(range(self.scroll_layout.count())):
                widget = self.scroll_layout.itemAt(i).widget()
                if widget is not None:
                    widget.setParent(None)

            grid_container = QWidget()
            grid_layout = QGridLayout(grid_container)
            grid_layout.setHorizontalSpacing(20)
            grid_layout.setVerticalSpacing(40)
            grid_layout.setContentsMargins(10, 30, 10, 30)

            img_width = 150
            img_height = 100
            id_label_height = 30
            max_items_per_row = 5

            self.unit_frames = []

            for index, unit in enumerate(units):
                unit_id, unit_type, unit_status = unit

                # Create wrapper widget with colored background based on status
                wrapper = QWidget()
                wrapper.setFixedSize(img_width + 20, img_height + id_label_height + 20)

                # Set background color based on status
                if unit_status == "Available":
                    wrapper.setStyleSheet("background-color: lightgreen; border-radius: 5px;")
                elif unit_status == "Not Available":
                    wrapper.setStyleSheet("background-color: lightcoral; border-radius: 5px;")
                elif unit_status == "Under Maintenance":
                    wrapper.setStyleSheet("background-color: orange; border-radius: 5px;")
                else:
                    wrapper.setStyleSheet("background-color: lightgray; border-radius: 5px;")
                wrapper.setGraphicsEffect(self.create_shadow())

                unit_frame = QFrame(wrapper)
                unit_frame.setFixedSize(img_width + 10, img_height + id_label_height + 15)
                unit_frame.setStyleSheet("QFrame { background: transparent; border: none; }")
                unit_frame.move(5, 5)
                unit_frame.mousePressEvent = lambda event, uid=unit_id, uf=unit_frame: self.unit_clicked(uid, uf)
                self.unit_frames.append(unit_frame)

                # Image logic
                if unit_type == "Bus":
                    image_path = resource_path("Images/bus.png")
                elif unit_type == "Jeepney":
                    image_path = resource_path("Images/jeep.png")

                img_label = QLabel(unit_frame)
                pixmap = QPixmap(image_path)
                if not pixmap.isNull():
                    pixmap = pixmap.scaled(img_width, img_height, Qt.KeepAspectRatio)
                    img_label.setPixmap(pixmap)
                else:
                    img_label.setText("NO IMAGE")

                img_label.setGeometry(5, 5, img_width, img_height)
                img_label.setStyleSheet("background: transparent; border: none;")
                img_label.setAlignment(Qt.AlignCenter)
                img_label.mousePressEvent = lambda event, uid=unit_id, uf=unit_frame: self.unit_clicked(uid, uf)
                img_label.mouseDoubleClickEvent = lambda event, uid=unit_id, ut=unit_type, us=unit_status: (
                    self.open_unit_frame(uid, ut, us)
                )

                # ID Label
                id_label = QLabel(f"UNIT ID: {unit_id}", unit_frame)
                id_label.setStyleSheet("font-size: 12px; background: transparent; border: none;")
                id_label.adjustSize()
                label_x_offset = 5 + (img_width - id_label.width()) // 2
                id_label.move(label_x_offset, img_height + 10)

                # Add the wrapper to grid layout
                row = index // max_items_per_row
                col = index % max_items_per_row
                grid_layout.addWidget(wrapper, row, col)

            self.scroll_layout.addWidget(grid_container)
            # self.scroll_layout.addWidget(grid_container, alignment=Qt.AlignTop | Qt.AlignLeft)

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error loading units: {e}")
        finally:
            conn.close()

    # Update the set_active_button method to use the new filtering:
    def set_active_button(self, button, status):
        # Reset all buttons to inactive style
        self.search_box.clear()
        self.all_units.setStyleSheet(self.inactive_style)
        self.bus.setStyleSheet(self.inactive_style)
        self.jeep.setStyleSheet(self.inactive_style)
        button.setStyleSheet(self.active_style)
        self.active_button = button
        self.apply_filters()  # This will apply both type and status filters

    def create_shadow(self, blur_radius=20, x_offset=2, y_offset=5, color=QColor(220, 220, 220, 255)):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        return shadow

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

    # Button Functionalities
    def add_unit(self):
        dialog = Add_Bus_Page(self.switch_page_callback, self.admin_id)

        # Execute the dialog (modal) - this will block until dialog is closed
        dialog.exec_()

    def open_unit_frame(self, unit_id, unit_type, unit_status):
        self.switch_page_callback('unit_properties', unit_id=unit_id, unit_type=unit_type, unit_status=unit_status)

    def unit_clicked(self, unit_id, unit_frame):
        """Handle when a unit is clicked"""
        # Reset all frames to transparent border
        for frame in self.unit_frames:
            frame.setStyleSheet("""
                QFrame {
                    border: 2px solid transparent;
                    border-radius: 5px;
                }
            """)

        # Highlight the clicked frame
        unit_frame.setStyleSheet("""
            QFrame {
                border: 2px solid blue;
                border-radius: 5px;
                background-color: rgba(173, 216, 230, 50);
            }
        """)

        self.selected_unit = unit_id

        # Enable edit button
        for btn in self.findChildren(QPushButton):
            if btn.text() in ["Edit"]:
                btn.setEnabled(True)

        # Fetch unit type and status from the database
        conn = self.connect_to_db()
        if not conn:
            return

        cursor = conn.cursor()
        cursor.execute("SELECT UNIT_TYPE, UNIT_STATUS FROM UNIT WHERE UNIT_ID = %s", (unit_id,))
        unit_type, unit_status = cursor.fetchone()
        conn.close()

    def filter(self):
        selected_filter = self.cbx_filter.currentText()
        self.load_units(selected_filter)

    def archive(self):
        self.switch_page_callback('archived_units')

class Add_Bus_Page(QDialog):
    def __init__(self, switch_page_callback, admin_id, unit_type="Bus"):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.setWindowTitle("Add Unit Property")
        self.setFixedSize(500, 600)

        # Modern styling
        self.setStyleSheet("""
            QDialog {
                background-color: #fafafa;
                font-family: 'Poppins';
            }
            QLabel {
                color: black;
            }
            QLineEdit, QComboBox {
                background-color: white;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                min-height: 25px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #4d90fe;
            }
            QPushButton {
                background-color: white;
                color: black;
                border: none;
                border-radius: 4px;
                padding: 8px 14px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #fbfefe;
            }
            QPushButton:pressed {
                background-color: gray;
            }
            QFrame {
                color: black;
            }
        """)

        self.initUI()
        self.update_next_unit_id_label()  # For dynamic unit id

    def initUI(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(30, 20, 30, 20)
        main_layout.setSpacing(15)

        # Header section
        header_layout = QHBoxLayout()

        # Unit ID label
        self.lbl_unit_id = QLabel()
        self.lbl_unit_id.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        header_layout.addWidget(self.lbl_unit_id)

        main_layout.addLayout(header_layout)

        # Horizontal line
        h_line = QFrame()
        h_line.setFrameShape(QFrame.HLine)
        h_line.setLineWidth(1)
        main_layout.addWidget(h_line)

        # Form layout
        form_layout = QFormLayout()
        form_layout.setVerticalSpacing(20)
        form_layout.setHorizontalSpacing(20)

        # Unit type
        lbl_unit_type = QLabel("Unit Type:")
        lbl_unit_type.setStyleSheet("font-weight: bold; font-size: 14px; color: black; font-family: 'Poppins';")
        self.cbx_unit_type = QComboBox()
        self.cbx_unit_type.addItems(["Bus", "Jeepney"])
        self.cbx_unit_type.setCurrentIndex(0)
        self.cbx_unit_type.currentIndexChanged.connect(self.unit_type_changed)
        form_layout.addRow(lbl_unit_type, self.cbx_unit_type)

        # Plate number
        lbl_plate_number = QLabel("Plate Number:")
        lbl_plate_number.setStyleSheet("font-weight: bold; font-size: 14px; color: black; font-family: 'Poppins';")
        self.txt_plate_number = QLineEdit()
        form_layout.addRow(lbl_plate_number, self.txt_plate_number)

        # Route
        lbl_route = QLabel("Route:")
        lbl_route.setStyleSheet("font-weight: bold; font-size: 14px; color: black; font-family: 'Poppins';")
        self.txt_route = QLineEdit()
        self.txt_route.setPlaceholderText("Crossing - Parkmall via Pacific Mall")
        form_layout.addRow(lbl_route, self.txt_route)

        # Status
        lbl_status = QLabel("Status:")
        lbl_status.setStyleSheet("font-weight: bold; font-size: 14px; color: black; font-family: 'Poppins';")
        self.cbx_status = QComboBox()
        self.cbx_status.addItems(["Available", "Not Available", "Under Maintenance", "Retired"])
        form_layout.addRow(lbl_status, self.cbx_status)

        # Rent Fee
        lbl_rent_fee = QLabel("Rent Fee:")
        lbl_rent_fee.setStyleSheet("font-weight: bold; font-size: 14px; color: black; font-family: 'Poppins';")
        self.txt_rent_fee = QLineEdit()
        self.txt_rent_fee.setText("2900.00")
        form_layout.addRow(lbl_rent_fee, self.txt_rent_fee)

        main_layout.addLayout(form_layout)

        # Add stretch to push buttons to bottom
        main_layout.addStretch()

        # Horizontal line above buttons
        h_line = QFrame()
        h_line.setFrameShape(QFrame.HLine)
        h_line.setLineWidth(1)
        main_layout.addWidget(h_line)

        # Button layout
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        # Add button
        btn_add = QPushButton("Add")
        btn_add.clicked.connect(self.add_bus_unit)
        button_layout.addWidget(btn_add)
        btn_add.setGraphicsEffect(self.create_shadow())

        # Back button
        btn_back = QPushButton("Cancel")
        btn_back.clicked.connect(self.back_to_previous_page)
        button_layout.addWidget(btn_back)
        btn_back.setGraphicsEffect(self.create_shadow())

        main_layout.addLayout(button_layout)

        self.setLayout(main_layout)
        self.setObjectName("self")
        self.setStyleSheet("""
            #self {
                background-color: white;               
            }
            #self * {
                color: black;
                font-family: 'Poppins';
            }
        """)

    # All other methods remain exactly the same as in the original class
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

    def add_bus_unit(self):
        unit_type = self.cbx_unit_type.currentText()
        plate_number = self.txt_plate_number.text().strip()
        route = self.txt_route.text().strip() or self.txt_route.placeholderText()
        status = self.cbx_status.currentText()
        rent_fee_str = self.txt_rent_fee.text().strip()

        # ✅ Validate rent fee is a valid number
        try:
            rent_fee = float(rent_fee_str)
            if rent_fee <= 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid Input", "Please enter a valid positive number for rent fee.")
            return

        # ✅ Validate required fields
        if not plate_number or not route:
            QMessageBox.warning(self, "Missing Fields", "Please fill in all fields.")
            return

        # ✅ Validate plate number uniqueness BEFORE insert
        conn = self.connect_to_db()
        if conn is None:
            return

        try:
            cursor = conn.cursor()

            # Check if plate number already exists
            cursor.execute("SELECT 1 FROM UNIT WHERE UNIT_PLATE_NUM = %s", (plate_number,))
            if cursor.fetchone():
                QMessageBox.warning(self, "Duplicate Plate", "Plate number already exists in the system.")
                return

            # ✅ All validation passed, now safe to insert
            query = """
                INSERT INTO UNIT (UNIT_TYPE, UNIT_PLATE_NUM, UNIT_ROUTE, UNIT_STATUS, UNIT_RENT_FEE, ADMIN_ID)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING UNIT_ID
            """
            cursor.execute(query, (unit_type, plate_number, route, status, rent_fee, self.admin_id))
            unit_id = cursor.fetchone()[0]
            conn.commit()

            QMessageBox.information(self, "Success", f"Unit added! (UNIT ID: {unit_id})")
            self.txt_plate_number.clear()
            self.txt_route.clear()
            self.update_next_unit_id_label()
            self.close()
            self.back_to_previous_page()

        except psycopg2.Error as e:
            conn.rollback()
            QMessageBox.critical(self, "Database Error", f"Database error: {e.pgerror or str(e)}")
        finally:
            conn.close()

    def update_next_unit_id_label(self):
        conn = self.connect_to_db()
        if conn is None:
            return
        try:
            cursor = conn.cursor()

            # Get the sequence name automatically using pg_get_serial_sequence
            cursor.execute("SELECT pg_get_serial_sequence('unit', 'unit_id')")
            sequence_name = cursor.fetchone()[0]

            # Peek the next value without incrementing it
            cursor.execute("SELECT last_value + 1 FROM {}".format(sequence_name))
            next_id = cursor.fetchone()[0]

            self.lbl_unit_id.setText(f"UNIT {next_id}")
            self.lbl_unit_id.setStyleSheet("font-weight: bold; font-size: 14px; color: black; font-family: 'Poppins';")
        except Exception as e:
            print("Error fetching UNIT_ID:", e)
        finally:
            conn.close()

    def create_shadow(self, blur_radius=20, x_offset=2, y_offset=5, color=QColor(220, 220, 220, 255)):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        return shadow

    def unit_type_changed(self):
        selected_unit_type = self.cbx_unit_type.currentText()
        if selected_unit_type == 'Jeepney':
            self.txt_route.setPlaceholderText("Jeep Route")
            self.txt_rent_fee.setText("1500.00")
        elif selected_unit_type == 'Bus':
            self.txt_route.setPlaceholderText("Bus Route")
            self.txt_rent_fee.setText("2900.00")

    def back_to_previous_page(self):
        self.switch_page_callback('unit_management')
        self.close()