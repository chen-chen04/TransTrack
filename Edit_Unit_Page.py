import sys
from PyQt5.QtWidgets import QWidget, QLabel, QFrame, QPushButton, QLineEdit, QMessageBox, QComboBox, QApplication
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt
import psycopg2
from dotenv import load_dotenv
from utils import resource_path
import os
load_dotenv()

class Edit_Unit_Page(QWidget):
    def __init__(self, admin_id, unit_id, switch_page_callback):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.unit_id = unit_id
        self.setWindowTitle("Edit Unit")
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.setFixedSize(450, 500)
        self.initUI()
        self.load_unit_details()
        print(self.unit_id)

    def initUI(self):
        # Image Label (top)
        self.lbl_image = QLabel(self)
        self.lbl_image.setGeometry(25, 2, 100, 100)
        self.lbl_image.setScaledContents(True)

        # UNIT ID label
        self.lbl_unit_id = QLabel(f"UNIT {self.unit_id}", self)
        self.lbl_unit_id.setStyleSheet("font-weight: bold; font-size: 20px;")
        self.lbl_unit_id.move(240, 40)

        # Horizontal Line
        h_line = QFrame(self)
        h_line.setFrameShape(QFrame.HLine)
        h_line.setLineWidth(1)
        h_line.setFixedWidth(400)
        h_line.move(25, 90)

        # Unit Type
        lbl_unit_type = QLabel("Unit Type:", self)
        lbl_unit_type.move(50, 120)
        lbl_unit_type.setStyleSheet("font-weight: bold; font-size: 20px;")

        self.cbx_unit_type = QComboBox(self)
        self.cbx_unit_type.addItems(["Bus", "Jeepney"])
        self.cbx_unit_type.move(275, 120)
        self.cbx_unit_type.resize(100, 20)
        self.cbx_unit_type.currentIndexChanged.connect(self.update_unit_image)

        # Plate Number
        lbl_plate_number = QLabel("Plate Number:", self)
        lbl_plate_number.move(50, 170)
        lbl_plate_number.setStyleSheet("font-weight: bold; font-size: 20px;")

        self.txt_plate_number = QLineEdit(self)
        self.txt_plate_number.move(250, 165)

        # Route
        lbl_route = QLabel("Route:", self)
        lbl_route.move(50, 220)
        lbl_route.setStyleSheet("font-weight: bold; font-size: 20px;")

        self.txt_route = QLineEdit(self)
        self.txt_route.move(250, 215)
        self.txt_route.setPlaceholderText("Crossing - Parkmall via Pacific Mall")

        # Status
        lbl_status = QLabel("Status:", self)
        lbl_status.move(50, 270)
        lbl_status.setStyleSheet("font-weight: bold; font-size: 20px;")

        self.cbx_status = QComboBox(self)
        self.cbx_status.addItems(["Available", "Not Available", "Under Maintenance", "Retired"])
        self.cbx_status.move(275, 270)
        self.cbx_status.resize(100, 20)
        self.cbx_status.currentIndexChanged.connect(self.update_unit_image)

        #Rent Fee Label
        lbl_rent_fee = QLabel("Rent Fee:", self)
        lbl_rent_fee.move(50, 320)
        lbl_rent_fee.setStyleSheet("font-weight: bold; font-size: 20px;")

        self.txt_rent_fee = QLineEdit(self)
        self.txt_rent_fee.move(250, 320)

        # Horizontal Line Bottom
        h_line_bottom = QFrame(self)
        h_line_bottom.setFrameShape(QFrame.HLine)
        h_line_bottom.setLineWidth(1)
        h_line_bottom.setFixedWidth(500)
        h_line_bottom.move(0, 430)

        # Save Button
        btn_save = QPushButton("Save", self)
        btn_save.move(175, 460)
        btn_save.clicked.connect(self.save_changes)

        # Back Button
        btn_back = QPushButton("Back", self)
        btn_back.move(300, 460)
        btn_back.clicked.connect(self.back_to_unit_page)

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

    # Add this inside the class definition at the top
    def load_unit_details(self):
        conn = self.connect_to_db()
        if not conn:
            return
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT UNIT_TYPE, UNIT_PLATE_NUM, UNIT_ROUTE, UNIT_STATUS, UNIT_RENT_FEE FROM UNIT WHERE UNIT_ID = %s",
                (self.unit_id,))
            result = cursor.fetchone()
            if result:
                unit_type, plate_num, route, status, rent_fee = result

                # Save original values
                self.original_values = {
                    "unit_type": unit_type,
                    "plate_num": plate_num,
                    "route": route,
                    "status": status,
                    "rent_fee": rent_fee
                }

                self.cbx_unit_type.setCurrentText(unit_type)
                self.txt_plate_number.setPlaceholderText(plate_num)
                self.txt_route.setPlaceholderText(route)
                self.cbx_status.setCurrentText(status)
                self.txt_rent_fee.setPlaceholderText(str(rent_fee))

                self.update_status_options()
                self.update_unit_image()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
        finally:
            conn.close()


    def update_unit_image(self):
        self.unit_type = self.cbx_unit_type.currentText()
        self.status = self.cbx_status.currentText()

        image_map = {
            "Bus": {
                "Available": resource_path("Images/bus.png"),
                "Not Available": resource_path("Images/bus.png"),
                "Under Maintenance": resource_path("Images/bus.png"),
                "Retired": resource_path("Images/bus.png")
            },
            "Jeepney": {
                "Available": resource_path("Images/jeep.png"),
                "Not Available": resource_path("Images/jeep.png"),
                "Under Maintenance": resource_path("Images/jeep.png"),
                "Retired": resource_path("Images/jeep.png")
            }
        }

        image_path = image_map.get(self.unit_type, {}).get(self.status, "")
        if image_path:
            pixmap = QPixmap(image_path)
            self.lbl_image.setPixmap(pixmap.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def update_status_options(self):
        """Update status combobox based on original status."""
        current_status = self.cbx_status.currentText()
        original_status = self.original_values["status"]

        allowed_statuses = []

        if original_status == "Available":
            allowed_statuses = ["Under Maintenance", "Not Available", "Retired"]
        elif original_status == "Under Maintenance":
            allowed_statuses = ["Available", "Retired"]
        elif original_status == "Not Available":
            allowed_statuses = ["Available", "Under Maintenance"]
        elif original_status == "Retired":
            allowed_statuses = ["Available"]  # Or empty list if retirement is final

        # Always include the current status in allowed options
        if original_status not in allowed_statuses:
            allowed_statuses.insert(0, original_status)

        self.cbx_status.blockSignals(True)
        self.cbx_status.clear()
        self.cbx_status.addItems(allowed_statuses)

        # Try to maintain current selection if valid
        if current_status in allowed_statuses:
            self.cbx_status.setCurrentText(current_status)
        else:
            self.cbx_status.setCurrentText(original_status)
        self.cbx_status.blockSignals(False)

    def save_changes(self):
        if not hasattr(self, 'original_values'):
            QMessageBox.warning(self, "Error", "Original data not loaded.")
            return

        unit_type = self.cbx_unit_type.currentText() or self.original_values["unit_type"]
        plate_number = self.txt_plate_number.text().strip().upper() or self.original_values["plate_num"]
        route = self.txt_route.text().strip().title() or self.original_values["route"]
        status = self.cbx_status.currentText() or self.original_values["status"]

        # Validate rent fee input
        rent_fee_text = self.txt_rent_fee.text().strip()
        if rent_fee_text:
            try:
                rent_fee = float(rent_fee_text)
            except ValueError:
                QMessageBox.warning(self, "Invalid Input", "Please enter a valid number for rent fee.")
                return
        else:
            rent_fee = self.original_values["rent_fee"]

        if not plate_number or not route:
            QMessageBox.warning(self, "Error", "Please fill in all fields.")
            return

        conn = self.connect_to_db()
        if not conn:
            return

        try:
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE UNIT 
                SET UNIT_TYPE = %s, UNIT_PLATE_NUM = %s, UNIT_ROUTE = %s, UNIT_STATUS = %s, UNIT_RENT_FEE = %s 
                WHERE UNIT_ID = %s
            """, (unit_type, plate_number, route, status, rent_fee, self.unit_id))

            conn.commit()
            QMessageBox.information(self, "Success", "Unit updated successfully.")
            self.unit_type = unit_type  # Update for back button
            self.status = status
            self.back_to_unit_page()

        except Exception as e:
            conn.rollback()
            QMessageBox.critical(self, "Error", str(e))
        finally:
            conn.close()


    def back_to_unit_page(self):
        self.switch_page_callback('unit_properties', unit_id=self.unit_id, unit_type=self.unit_type, unit_status=self.status)
        # self.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    editor = Edit_Unit_Page(1)  # You can replace with actual unit_id
    editor.show()
    sys.exit(app.exec_())
