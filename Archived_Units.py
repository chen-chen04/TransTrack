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


class Archived_Units(QWidget):
    def __init__(self, switch_page_callback=None, admin_id=10):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.setWindowTitle("Archive Units")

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

        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)
        top_widget = QWidget()
        top_widget.setGraphicsEffect(self.create_shadow())
        top_widget.setLayout(top_layout)
        top_layout.setContentsMargins(20, 20, 20, 20)  # Left, Top, Right, Bottom
        top_widget.setStyleSheet("background-color: white;")
        top_widget.setGraphicsEffect(self.create_shadow())

        # # Search components
        # search_container = QHBoxLayout()
        # search_container.setSpacing(10)
        # search_logo = QSvgWidget("Images/search.svg")
        # search_logo.setFixedSize(25, 25)  # Makes the SVG 20x20 pixels

        # Search components
        search_container = QHBoxLayout()
        search_container.setSpacing(10)
        search_container.setContentsMargins(0, 0, 0, 0)

        # Search logo with resource_path handling
        search_logo = QSvgWidget()
        try:
            # Use resource_path for PyInstaller compatibility
            search_icon_path = resource_path("Images/search.svg")
            search_logo.load(search_icon_path)

            # Verify the SVG loaded correctly
            if not search_logo.renderer().isValid():
                raise FileNotFoundError(f"Search SVG not found or invalid at: {search_icon_path}")

            search_logo.setFixedSize(25, 25)
            search_logo.setStyleSheet("background: transparent;")

        except Exception as e:
            print(f"Error loading search icon: {str(e)}")  # Debug output
            # Fallback - create empty widget with same dimensions
            search_logo = QWidget()
            search_logo.setFixedSize(25, 25)
            search_logo.setStyleSheet("background: transparent;")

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
        try:
            # Use resource_path for PyInstaller compatibility
            clear_icon_path = resource_path("Images/clear.svg")
            btn_clear.setIcon(QIcon(clear_icon_path))

            # Verify the icon loaded correctly
            if btn_clear.icon().isNull():
                raise FileNotFoundError(f"Clear icon not found at: {clear_icon_path}")

            btn_clear.setIconSize(QSize(16, 16))  # Slightly smaller than button size

        except Exception as e:
            print(f"Error loading clear icon: {str(e)}")  # Debug output
            # Fallback: set text if icon fails
            btn_clear.setText("X")
            btn_clear.setStyleSheet("font-weight: bold;")

        # Button configuration
        btn_clear.setFixedSize(20, 20)
        btn_clear.setToolTip("Clear search")
        btn_clear.setCursor(Qt.PointingHandCursor)
        btn_clear.setStyleSheet("""
            QPushButton {
                border: none;
                background: transparent;
                padding: 2px;
            }
            QPushButton:hover {
                background: rgba(0, 0, 0, 0.1);
                border-radius: 3px;
            }
        """)
        btn_clear.clicked.connect(self.clear_search)

        # Add to layout
        search_line_layout.addStretch()
        search_line_layout.addWidget(btn_clear)

        # Add container and search line to main search layout
        search_container.addWidget(container)
        search_container.addWidget(search_line)
        search_container.addStretch()

        # Logo with resource path handling
        logo_label = QLabel()
        try:
            # Use resource_path for PyInstaller compatibility
            logo_path = resource_path("Images/logo.png")
            logo_pixmap = QPixmap(logo_path)

            # Verify the image loaded correctly
            if logo_pixmap.isNull():
                raise FileNotFoundError(f"Logo image not found at: {logo_path}")

            # Scale logo if needed (adjust size as required)
            logo_pixmap = logo_pixmap.scaled(120, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            logo_label.setPixmap(logo_pixmap)
            logo_label.setStyleSheet("background: transparent;")
            logo_label.setAlignment(Qt.AlignCenter)

        except Exception as e:
            print(f"Error loading logo: {str(e)}")  # Debug output
            # Fallback - text logo
            logo_label.setText("MyApp")
            logo_label.setStyleSheet("""
                QLabel {
                    color: #333333;
                    font-size: 24px;
                    font-weight: bold;
                    background: transparent;
                }
            """)
            logo_label.setAlignment(Qt.AlignCenter)

        # Add to layout
        top_layout.addLayout(search_container)
        top_layout.addWidget(logo_label)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(0)

        lbl_unit_page_header = QLabel("Archived Units")
        lbl_unit_page_header.setStyleSheet("""
            QLabel {
                font-size: 20px; font-weight: bold; font-family: 'Poppins';
            }
        """)
        btn_back = QPushButton("Back")
        btn_back.clicked.connect(self.back_to_previous_page)
        btn_back.setStyleSheet(
            "background-color: white; min-width: 100px; height: 30px; font-family: 'Poppins'; font-size: 13px; border: none; border-radius: 5px;")
        btn_back.setGraphicsEffect(self.create_shadow())
        header_layout.addWidget(lbl_unit_page_header)
        header_layout.addStretch()
        header_layout.addWidget(btn_back)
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

        # -----------------------------------------------------------------

        filter_layout = QHBoxLayout()
        filter_layout.addWidget(tabbed_pane)
        filter_layout.addStretch()

        lower_layout.addLayout(header_layout)
        lower_layout.addLayout(filter_layout)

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

        main_layout = QVBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(top_widget)
        main_layout.addWidget(lower_widget)

        self.set_active_button(self.all_units, 'All')
        self.setLayout(main_layout)
        self.setAttribute(Qt.WA_StyledBackground, True)  # Force stylesheet background
        self.setStyleSheet("background-color: #fbfefe;")  # Simplified

    def back_to_previous_page(self):
        self.switch_page_callback('unit_management')

    def apply_filters(self):
        """Apply both type and status filters"""
        if self.active_button == self.all_units:
            unit_type = 'All'
        elif self.active_button == self.bus:
            unit_type = 'Bus'
        else:
            unit_type = 'Jeepney'

        self.search_box.clear()
        self.load_units_with_filters(unit_type_filter=unit_type, status_filter=None, unit_id=None)

    def filter_table(self):
        unit_id = self.search_box.text().lower()
        self.load_units_with_filters(unit_type_filter=None, status_filter=None, unit_id=unit_id)

    def clear_search(self):
        """Clear the search box and show all rows in the table"""
        self.search_box.clear()
        self.load_units_with_filters()

    def load_units_with_filters(self, unit_type_filter="All", status_filter="All", unit_id=None):
        """Load units with both type and status filters applied"""
        status_filter = 'Retired'
        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            if unit_id == None:
                # Base query
                query = "SELECT UNIT_ID, UNIT_TYPE, UNIT_STATUS FROM UNIT WHERE UNIT_STATUS = 'Retired'"
                params = []

                # Add type filter if not "All"
                if unit_type_filter != "All":
                    query += " AND UNIT_TYPE = %s"
                    params.append(unit_type_filter)
                query += " ORDER BY UNIT_ID ASC"
                cursor.execute(query, params)
                units = cursor.fetchall()
            else:
                query = "SELECT UNIT_ID, UNIT_TYPE, UNIT_STATUS FROM UNIT WHERE UNIT_STATUS = 'Retired' AND UNIT_ID == %s", (
                unit_id,)

                cursor.execute("""
                    SELECT 
                        u.UNIT_ID, 
                        u.UNIT_TYPE,
                        u.UNIT_STATUS
                    FROM 
                        UNIT u
                    WHERE 
                        u.UNIT_STATUS = 'Retired'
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
                self.unit_frames.append(unit_frame)

                # Image logic with resource path handling
                img_label = QLabel(unit_frame)
                try:
                    # Determine image path based on unit type
                    if unit_type == "Bus":
                        image_path = resource_path("Images/bus.png")
                    elif unit_type == "Jeepney":
                        image_path = resource_path("Images/jeep.png")
                    else:
                        raise ValueError(f"Unknown unit type: {unit_type}")

                    # Load and verify image
                    pixmap = QPixmap(image_path)
                    if not pixmap.isNull():
                        pixmap = pixmap.scaled(img_width, img_height,
                                               Qt.KeepAspectRatio,
                                               Qt.SmoothTransformation)
                        img_label.setPixmap(pixmap)
                    else:
                        raise FileNotFoundError(f"Image not found at: {image_path}")

                except Exception as e:
                    print(f"Error loading vehicle image ({unit_type}): {str(e)}")
                    # Fallback display
                    img_label.setText(unit_type[0])  # Show first letter of vehicle type
                    img_label.setStyleSheet("""
                        QLabel {
                            background-color: #f0f0f0;
                            border-radius: 5px;
                            color: #666666;
                            font-size: 16px;
                            font-weight: bold;
                            border: none;
                        }
                    """)

                # Common configuration
                img_label.setGeometry(5, 5, img_width, img_height)
                img_label.setStyleSheet("background: transparent; border: none;")
                img_label.setAlignment(Qt.AlignCenter)

                # Event handlers
                img_label.mousePressEvent = lambda event, uid=unit_id, uf=unit_frame: (
                    self.unit_clicked(uid, uf)
                )
                img_label.mouseDoubleClickEvent = lambda event, uid=unit_id, ut=unit_type, us=unit_status: (
                    self.open_unit_frame(uid, ut, us)
                )

                # Make label accept mouse events
                img_label.setAttribute(Qt.WA_TransparentForMouseEvents, False)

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

    def set_active_button(self, button, status):
        # Reset all buttons to inactive style
        self.search_box.clear()
        self.all_units.setStyleSheet(self.inactive_style)
        self.bus.setStyleSheet(self.inactive_style)
        self.jeep.setStyleSheet(self.inactive_style)
        button.setStyleSheet(self.active_style)
        self.active_button = button
        self.apply_filters()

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


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Archived_Units(admin_id=10)
    window.show()
    sys.exit(app.exec_())