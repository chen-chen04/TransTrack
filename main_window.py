from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QStackedWidget, QApplication, QLabel, QBoxLayout, QMessageBox
)
from PyQt5.QtCore import Qt, QSize, QEvent, pyqtSignal
from PyQt5.QtGui import QPixmap, QIcon, QPainter, QColor, QFontDatabase, QFont, QPainterPath, QCursor
from PyQt5.QtSvg import QSvgRenderer

from AddProductDialog import AddProductDialog
from driver_management import DriverManagement, DriverDetails
from Edit_Driver_Data_Page import Edit_Driver_Details
from add_driver import Add_Driver
from Unit_Management_Page import Unit_Management_Page
from Unit_Properties_Page import Unit_Properties_Page
from Edit_Unit_Page import Edit_Unit_Page
from Archived_Units import Archived_Units
from Add_Bus_Page import Add_Bus_Page
from Add_Jeepney_Page import Add_Jeepney_Page
from assignments import Assignments
from Unit_Assignment_History import Unit_Assignment_History
from Inventory import InventoryManagement
# from AddProductDialog import AddProductDialog # Already imported
from Attendance import Attendance
from admin_profile import Admin_Profile
from dashboard import *  # Assuming Dashboard class is here
import sys, os, psycopg2
from utils import resource_path
from dotenv import load_dotenv

load_dotenv()


def colored_svg_icon(svg_path, color, size=QSize(30, 30)):
    renderer = QSvgRenderer(svg_path)
    pixmap = QPixmap(size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
    painter.fillRect(pixmap.rect(), QColor(color))
    painter.end()
    return QIcon(pixmap)


class MainWindow(QMainWindow):
    logout_signal = pyqtSignal()

    def __init__(self, admin_id=None):
        super().__init__()
        self.admin_id = admin_id
        self.stack = QStackedWidget()
        self.pages = {}
        self.sidebar_buttons = {}
        self.initUI()
        # self.switch_to_page("driver_management") # Keep this or change to "dashboard" if it should be default
        self.activate_sidebar_button("dashboard")  # Or "dashboard" if it's the new default
        self.showMaximized()

        font_db = QFontDatabase()
        font_id = font_db.addApplicationFont(resource_path("Images/Poppins-Medium.ttf"))
        if font_id == -1:
            print("Failed to load Poppins font")
        else:
            print("Font loaded successfully")

    def eventFilter(self, source, event):
        if (event.type() == QEvent.MouseButtonPress and
                source is self.staff_widget and
                event.button() == Qt.LeftButton):
            self.switch_to_page('admin_profile')
            return True
        return super().eventFilter(source, event)

    def log_out(self):
        reply = QMessageBox.question(
            self,
            'Confirm Logout',
            'Are you sure you want to log out?',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            from Login_Page import Login_Page
            self.login_page = Login_Page()
            self.login_page.show()
            self.close()

    def initUI(self):
        self.setWindowTitle("Transportation Management System")
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))



        container = QWidget()
        self.setCentralWidget(container)
        main_layout = QHBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = QWidget()
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(20, 20, 20, 20)
        self.sidebar_layout.setSpacing(40)
        self.sidebar.setFixedWidth(280)
        self.sidebar.setObjectName('Sidebar')
        self.sidebar.setStyleSheet("""
            #Sidebar {
                background-color: white;
            }
            QPushButton {
                text-align: center;                    
            }
            #SidebarLabel {
                color: #ecf0f1;
                font-weight: bold;
                padding: 4px;
            }
        """)

        self.top_widget = QWidget()
        self.top_widget_layout = QBoxLayout(QBoxLayout.LeftToRight, self.top_widget)
        self.top_widget_layout.setDirection(QHBoxLayout.LeftToRight)
        self.top_widget_layout.setSpacing(0)

        self.logo = QLabel()
        self.logo.setPixmap(QPixmap(resource_path('Images/logo.png')))

        self.btn_toggle = QPushButton()
        self.btn_toggle.setIcon(QIcon(resource_path('Images/left.svg')))
        self.btn_toggle.setIconSize(QSize(20, 20))
        self.btn_toggle.setFixedSize(35, 35)
        self.btn_toggle.setObjectName("btn_toggle")
        self.btn_toggle.setStyleSheet("""
                QPushButton {
                    background: transparent;
                    border: none;
                    padding: 0;
                    margin: 0;
                }
                QPushButton::icon {
                    padding: 0;
                    margin: 0;
                }
                QPushButton:hover {
                    background-color: rgba(200, 200, 200, 50);
                    border-radius: 5px;
                }
                QPushButton:pressed {
                    background-color: rgba(150, 150, 150, 70);
                }
            """)
        self.btn_toggle.clicked.connect(self.toggle_sidebar)

        self.top_widget_layout.addWidget(self.logo, alignment=Qt.AlignCenter)
        self.top_widget_layout.addWidget(self.btn_toggle, alignment=Qt.AlignCenter)
        self.sidebar_layout.addWidget(self.top_widget)

        self.staff_widget = QWidget()
        self.staff_widget.installEventFilter(self)
        self.staff_widget.setCursor(Qt.PointingHandCursor)
        self.staff_widget.setStyleSheet("""
            QWidget {
                background-color: #fafafa;
                border-radius: 5px;
                max-height: 70px;
            }
            QWidget:hover {
                background-color: #f0f0f0;
            }
            QLabel {
                font-family: Poppins;
            }
            #staff_name {
                font-size: 14px;
                font-weight: bold;
                margin-left: 10px;
            }
            #staff_type {
                font-size: 12px;
                color: #666;
                margin-left: 10px;
            }
        """)
        self.staff_widget_layout = QHBoxLayout(self.staff_widget)
        self.staff_widget_layout.setContentsMargins(5, 5, 5, 5)

        self.staff_pic = QLabel()
        self.staff_pic.setFixedSize(50, 50)
        self.staff_pic.setAlignment(Qt.AlignCenter)
        self.staff_pic.setStyleSheet("""
            QLabel {
                border-radius: 25px;
                background-color: #e0e0e0;
                height: 50px;
                width: 50px
            }
        """)

        self.text_container = QWidget()
        text_layout = QVBoxLayout(self.text_container)
        text_layout.setContentsMargins(0, 7, 0, 0)
        text_layout.setSpacing(0)

        self.staff_name = QLabel()
        self.staff_name.setObjectName("staff_name")
        self.staff_type = QLabel()
        self.staff_type.setObjectName("staff_type")

        text_layout.addWidget(self.staff_name)
        text_layout.addWidget(self.staff_type)
        text_layout.addStretch()

        self.staff_widget_layout.addWidget(self.staff_pic)
        self.staff_widget_layout.addWidget(self.text_container)
        self.sidebar_layout.addWidget(self.staff_widget)
        self.load_staff_data()

        font_family = "Poppins"
        font = QFont(font_family, 15)
        font.setWeight(QFont.Medium)

        # --- NEW DASHBOARD BUTTON ---
        btn_dashboard = SidebarButton(text="      Dashboard", svg_path=resource_path("Images/dashboard.svg"), base_color="gray",
                                      hover_color="#d80737", press_color="white", active_color="white")
        btn_dashboard.setObjectName("SidebarButton")
        btn_dashboard.setCursor(Qt.PointingHandCursor)
        btn_dashboard.clicked.connect(lambda: self.activate_sidebar_button("dashboard"))
        btn_dashboard.setFont(font)
        self.sidebar_layout.addWidget(btn_dashboard)
        self.sidebar_buttons["dashboard"] = btn_dashboard
        # --- END NEW DASHBOARD BUTTON ---

        btn_driver = SidebarButton(text="      Driver Management", svg_path=resource_path("Images/driver.svg"), base_color="gray",
                                   hover_color="#d80737", press_color="white", active_color="white")
        btn_driver.setObjectName("SidebarButton")
        btn_driver.setCursor(Qt.PointingHandCursor)
        btn_driver.clicked.connect(lambda: self.activate_sidebar_button("driver_management"))
        btn_driver.setFont(font)
        self.sidebar_layout.addWidget(btn_driver)
        self.sidebar_buttons["driver_management"] = btn_driver

        btn_units = SidebarButton(text="      Units", svg_path=resource_path("Images/unit.svg"), base_color="gray",
                                  hover_color="#d80737", press_color="white", active_color="white")
        btn_units.setCursor(Qt.PointingHandCursor)
        btn_units.clicked.connect(lambda: self.activate_sidebar_button("unit_management"))
        btn_units.setFont(font)
        self.sidebar_layout.addWidget(btn_units)
        self.sidebar_buttons["unit_management"] = btn_units

        btn_assignments = SidebarButton(text="      View Assignments", svg_path=resource_path("Images/assign.svg"), base_color="gray",
                                        hover_color="#d80737", press_color="white", active_color="white")
        btn_assignments.setCursor(Qt.PointingHandCursor)
        btn_assignments.clicked.connect(lambda: self.activate_sidebar_button("assignments"))
        btn_assignments.setFont(font)
        self.sidebar_layout.addWidget(btn_assignments)
        self.sidebar_buttons["assignments"] = btn_assignments

        btn_timeinout = SidebarButton(text="      Time In/Out", svg_path=resource_path("Images/timeinout.svg"), base_color="gray",
                                      hover_color="#d80737", press_color="white", active_color="white")
        btn_timeinout.setCursor(Qt.PointingHandCursor)
        btn_timeinout.clicked.connect(lambda: self.activate_sidebar_button("attendance"))
        btn_timeinout.setFont(font)
        self.sidebar_layout.addWidget(btn_timeinout)
        self.sidebar_buttons["attendance"] = btn_timeinout

        btn_inventory = SidebarButton(text="      Inventory", svg_path=resource_path("Images/inventory.svg"), base_color="gray",
                                      hover_color="#d80737", press_color="white", active_color="white")
        btn_inventory.setCursor(Qt.PointingHandCursor)
        btn_inventory.clicked.connect(lambda: self.activate_sidebar_button("inventory"))
        btn_inventory.setFont(font)
        self.sidebar_layout.addWidget(btn_inventory)
        self.sidebar_buttons["inventory"] = btn_inventory

        logout_btn = SidebarButton(text="      Logout", svg_path=resource_path("Images/logout.svg"), base_color="#d80737",
                                   hover_color="#d80737", press_color="white", active_color="white", bg='#ffe7e5',
                                   bg_hover='#ffa099', bg_active='#de0f3f')
        logout_btn.setCursor(Qt.PointingHandCursor)
        logout_btn.clicked.connect(lambda: self.log_out())
        logout_btn.setFont(font)

        self.sidebar_layout.addStretch()
        self.sidebar_layout.addWidget(logout_btn)

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.stack)

    def load_staff_data(self):
        try:
            conn = psycopg2.connect(
                dbname=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD"),
                host=os.getenv("DB_HOST"),
                port=os.getenv("DB_PORT")
            )
            cursor = conn.cursor()
            cursor.execute("""
                SELECT ADMIN_PIC_PATH, ADMIN_FNAME, ADMIN_LNAME, ADMIN_TYPE 
                FROM ADMIN 
                WHERE ADMIN_ID = %s
            """, (self.admin_id,))
            admin_data = cursor.fetchone()

            if admin_data:
                pic_path, fname, lname, admin_type = admin_data
                if pic_path and os.path.exists(pic_path):
                    pixmap = QPixmap(pic_path)
                else:
                    pixmap = QPixmap(resource_path("Images/default_profile_pic.png"))
                pixmap = pixmap.scaled(50, 50, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                circular_pixmap = QPixmap(50, 50)
                circular_pixmap.fill(Qt.transparent)
                painter = QPainter(circular_pixmap)
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setRenderHint(QPainter.SmoothPixmapTransform)
                path = QPainterPath()
                path.addEllipse(0, 0, 50, 50)
                painter.setClipPath(path)
                x = (50 - pixmap.width()) // 2
                y = (50 - pixmap.height()) // 2
                painter.drawPixmap(x, y, pixmap)
                painter.end()
                self.staff_pic.setPixmap(circular_pixmap)
                self.staff_name.setText(f"{fname} {lname}")
                self.staff_type.setText(admin_type)
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"Error loading staff data: {e}")
            default_pixmap = QPixmap(resource_path("Images/default_profile.png").scaled(50, 50, Qt.KeepAspectRatioByExpanding,
                                                                          Qt.SmoothTransformation))
            circular_default = QPixmap(50, 50)
            circular_default.fill(Qt.transparent)
            painter = QPainter(circular_default)
            painter.setRenderHint(QPainter.Antialiasing)
            path = QPainterPath()
            path.addEllipse(0, 0, 50, 50)
            painter.setClipPath(path)
            painter.drawPixmap(0, 0, default_pixmap)
            painter.end()
            self.staff_pic.setPixmap(circular_default)
            self.staff_name.setText("Staff Member")
            self.staff_type.setText("Administrator")

    def activate_sidebar_button(self, name):
        for key, btn in self.sidebar_buttons.items():
            btn.set_active(key == name)
        self.switch_to_page(name)

    def toggle_sidebar(self):
        collapsed = self.sidebar.width() > 100
        new_width = 100 if collapsed else 280
        self.sidebar.setFixedWidth(new_width)

        for name, btn in self.sidebar_buttons.items():
            btn.setText("" if collapsed else self.prettify_label(name))

        if collapsed:
            self.top_widget_layout.setDirection(QVBoxLayout.TopToBottom)
            self.top_widget_layout.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            self.top_widget_layout.setSpacing(40)
            self.logo.setPixmap(QPixmap(resource_path('Images/logo_small.png')))
            self.btn_toggle.setIcon(QIcon(resource_path('Images/right.svg')))
            self.text_container.setVisible(False)
            self.staff_widget.setFixedWidth(70)
            self.staff_widget.setFixedHeight(70)
            self.staff_widget_layout.setContentsMargins(0, 0, 0, 0)
            self.staff_widget_layout.setSpacing(0)
            self.staff_widget_layout.setAlignment(Qt.AlignCenter)
            self.staff_widget.setStyleSheet("""
                QWidget {
                    background-color: #fafafa;
                    border-radius: 5px;
                    max-height: 70px;
                    max-width: 70px;
                }
                QWidget:hover {
                    background-color: #f0f0f0;
                }
            """)
            self.setStyleSheet("""
                #SidebarButton { padding: 0; margin: 0; }
                #SidebarButton::icon { padding: 0; margin: 0; }
            """)
            self.btn_toggle.setStyleSheet("""
                QPushButton { background: transparent; border: none; padding: 0; margin: 0; min-width: 35px; min-height: 35px; }
                QPushButton::icon { padding: 0; margin: 0; }
                QPushButton:hover { background-color: rgba(200, 200, 200, 50); border-radius: 5px; }
                QPushButton:pressed { background-color: rgba(150, 150, 150, 70); }
            """)
        else:
            self.top_widget_layout.setDirection(QHBoxLayout.LeftToRight)
            self.top_widget_layout.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.logo.setPixmap(QPixmap(resource_path('Images/logo.png')))
            self.btn_toggle.setIcon(QIcon(resource_path('Images/left.svg')))
            self.text_container.setVisible(True)
            self.staff_widget.setFixedWidth(220)  # Restored original fixed width
            self.staff_widget.setFixedHeight(70)  # Explicitly set height back if it was changed
            self.staff_widget_layout.setContentsMargins(5, 5, 5, 5)
            self.staff_widget_layout.setAlignment(Qt.AlignLeft)
            self.staff_widget.setStyleSheet("""
                QWidget {
                    background-color: #fafafa;
                    border-radius: 5px;
                    max-height: 70px;
                }
                QWidget:hover {
                    background-color: #f0f0f0;
                }
                QLabel { font-family: Poppins; }
                #staff_name { font-size: 14px; font-weight: bold; margin-left: 10px; }
                #staff_type { font-size: 12px; color: #666; margin-left: 10px; }
            """)
            self.btn_toggle.setStyleSheet("""
                QPushButton { background: transparent; border: none; padding: 0; margin: 0; min-width: 35px; min-height: 35px; }
                QPushButton:hover { background-color: rgba(200, 200, 200, 50); border-radius: 5px; }
                QPushButton:pressed { background-color: rgba(150, 150, 150, 70); }
            """)
            # Reset general stylesheet for SidebarButton if it was changed for collapsed state
            self.setStyleSheet("")  # Clear specific #SidebarButton styles, rely on SidebarButton class's own styles

        self.btn_toggle.setIconSize(QSize(20, 20))
        self.logo.setFixedSize(QSize(50, 50) if collapsed else QSize(180, 40))

    def prettify_label(self, key):
        mapping = {
            "dashboard": "      Dashboard",  # Added dashboard
            "driver_management": "      Driver Management",
            "assignments": "      View Assignments",
            "unit_management": "      Units",
            "attendance": "      Attendance",  # Corrected from "attendance": "      Attendance" to match existing
            "inventory": "      Inventory",
        }
        return mapping.get(key, key.replace("_", " ").title())  # Fallback for unmapped keys

    def switch_to_page(self, page_name, driver_data=None, unit_id=None, unit_type=None, unit_status=None):
        page = None  # Initialize page to None

        if page_name == "dashboard":  # Added dashboard page
            # Assuming Dashboard class takes (switch_to_page_callback, admin_id)
            # Adjust if your Dashboard class constructor is different
            page = GridWindow(self.admin_id)
        elif page_name == "driver_management":
            page = DriverManagement(self.switch_to_page, self.admin_id)
        elif page_name == "driver_details" and driver_data:
            page = DriverDetails(self.switch_to_page, self.admin_id, driver_data)
        elif page_name == "edit_driver_details" and driver_data:
            page = Edit_Driver_Details(self.switch_to_page, self.admin_id, driver_data)
        elif page_name == "add_driver":
            page = Add_Driver(self.switch_to_page, self.admin_id)
        elif page_name == "unit_management":
            page = Unit_Management_Page(self.switch_to_page, self.admin_id)
        elif page_name == "unit_properties":
            page = Unit_Properties_Page(self.switch_to_page, self.admin_id, unit_id, unit_type, unit_status)
        elif page_name == "edit_unit":
            page = Edit_Unit_Page(self.switch_to_page, self.admin_id, unit_id)
        elif page_name == "archived_units":
            page = Archived_Units(self.switch_to_page, self.admin_id)
        elif page_name == "add_bus":
            page = Add_Bus_Page(self.switch_to_page, self.admin_id)
        elif page_name == "add_jeepney":
            page = Add_Jeepney_Page(self.switch_to_page, self.admin_id)
        elif page_name == "assignments":
            page = Assignments(self.switch_to_page, self.admin_id)
        elif page_name == "unit_assignment_history":
            page = Unit_Assignment_History(self.switch_to_page, self.admin_id, unit_id)
        elif page_name == "attendance":
            page = Attendance(self.switch_to_page, self.admin_id)
        elif page_name == "inventory":
            page = InventoryManagement(self.admin_id, self.switch_to_page)
        elif page_name == 'admin_profile':
            page = Admin_Profile(self.admin_id, self.load_staff_data)
        else:  # Existing page logic
            page = self.pages.get(page_name)
            if page:
                if hasattr(page, "refresh"):
                    page.refresh()
                self.stack.setCurrentWidget(page)
                return  # Important: return here to skip new page creation logic below
            else:
                print(f"Warning: Page '{page_name}' not found and no creation rule defined.")
                return

        if page is None:  # Should not happen if page_name is valid and handled above
            print(f"Error: Could not create or find page '{page_name}'.")
            return

        # Replace old instance if exists, or add new
        if page_name in self.pages:
            old_page = self.pages[page_name]
            if old_page is not page:  # If a new instance was created
                self.stack.removeWidget(old_page)
                old_page.deleteLater()  # Ensure proper cleanup

        self.pages[page_name] = page
        if self.stack.indexOf(page) == -1:  # Add only if not already added (e.g. by previous logic)
            self.stack.addWidget(page)
        self.stack.setCurrentWidget(page)


class SidebarButton(QPushButton):
    def __init__(self, text, svg_path, base_color, hover_color, press_color, active_color, bg='white',
                 bg_hover='#ffe7e5', bg_active='#de0f3f'):
        super().__init__(text)
        self.svg_path = svg_path
        self.base_color = base_color
        self.hover_color = hover_color
        self.press_color = press_color
        self.active_color = active_color
        self.bg = bg
        self.bg_hover = bg_hover
        self.bg_active = bg_active

        # Initialize is_active BEFORE update_style is called
        self.is_active = False

        icon_size = QSize(25, 25)
        self.base_icon = colored_svg_icon(svg_path, base_color, icon_size)
        self.hover_icon = colored_svg_icon(svg_path, hover_color, icon_size)
        self.press_icon = colored_svg_icon(svg_path, press_color, icon_size)
        self.active_icon = colored_svg_icon(svg_path, active_color, icon_size)

        self.setIcon(self.base_icon)
        self.setIconSize(icon_size)
        self.setMinimumHeight(50)
        self.setMinimumWidth(40)

        self.update_style()  # Initial style set

    def update_style(self):
        current_bg = self.bg
        current_text_color = self.base_color
        current_icon = self.base_icon

        if self.is_active:
            current_bg = self.bg_active
            current_text_color = self.active_color
            current_icon = self.active_icon
        elif self.underMouse() and self.isEnabled():
            if self.isDown():
                current_bg = self.bg_active  # Using bg_active for pressed state as per original logic
                current_text_color = self.press_color
                current_icon = self.press_icon
            else:  # Hover state
                current_bg = self.bg_hover
                current_text_color = self.hover_color
                current_icon = self.hover_icon

        self.setIcon(current_icon)
        self.setStyleSheet(f"""
            QPushButton {{
                text-align: left;
                padding-left: 15px;
                font-size: 14px;
                background-color: {current_bg};
                color: {current_text_color};
                border: none;
                border-radius: 5px;
            }}
            QPushButton::icon {{
                padding-right: 10px; 
            }}
        """)

    def enterEvent(self, event):
        self.update_style()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update_style()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.update_style()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if self.underMouse():  # Check if mouse is still over button after release
            self.update_style()
        # If not under mouse, leaveEvent would have already been triggered or will be.

    def set_active(self, active):
        self.is_active = active
        self.update_style()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    # Pass a valid admin_id, e.g., 1 or any existing ID from your ADMIN table
    # For testing, ensure an admin with ID 10 exists or change it.
    window = MainWindow(admin_id=10)  # Example admin_id
    window.show()
    sys.exit(app.exec_())