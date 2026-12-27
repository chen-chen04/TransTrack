import sys
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QFrame, QPushButton, QLineEdit, QMessageBox, QComboBox
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt
import psycopg2
from dotenv import load_dotenv
from utils import resource_path
import os
load_dotenv()


class Add_Bus_Page(QWidget):
    def __init__(self, switch_page_callback, admin_id, unit_type="Bus"):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self.setWindowTitle("Add Unit Property")
        self.setFixedSize(450, 500)
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.initUI()
        self.update_next_unit_id_label()  # For dynamic unit id

    def initUI(self):
        # Bus image
        lbl_bus_picture = QLabel(self)
        pixmap_bus = QPixmap("../Images/bus green.png")
        pixmap_bus = pixmap_bus.scaled(100, 100,
                                       Qt.KeepAspectRatio)  # Resizing the image without destroying aspect ratio
        lbl_bus_picture.setPixmap(pixmap_bus)
        lbl_bus_picture.move(25, 2)       # Bus image
        lbl_bus_picture = QLabel(self)
        pixmap_bus = QPixmap("../Images/bus green.png")
        pixmap_bus = pixmap_bus.scaled(100, 100,
                                       Qt.KeepAspectRatio)  # Resizing the image without destroying aspect ratio
        lbl_bus_picture.setPixmap(pixmap_bus)
        lbl_bus_picture.move(25, 2)

        self.lbl_unit_id = QLabel(self)
        self.lbl_unit_id.move(240, 40)

        # Horizontal line below image
        h_line = QFrame(self)
        h_line.setFrameShape(QFrame.HLine)
        h_line.setLineWidth(1)
        h_line.setFixedWidth(400)
        h_line.move(25, 90)

        # Unit type Label
        lbl_unit_type = QLabel("Unit Type:", self)
        lbl_unit_type.move(50, 120)
        lbl_unit_type.setStyleSheet("""
            QLabel{
                font-weight: bold;
                font-size: 20px;
            }     
        """)

        # Unit type Combobox
        self.cbx_unit_type = QComboBox(self)
        self.cbx_unit_type.addItems(["Bus", "Jeepney"])
        self.cbx_unit_type.setCurrentIndex(0)
        self.cbx_unit_type.move(275, 120)
        self.cbx_unit_type.resize(100, 20)
        self.cbx_unit_type.currentIndexChanged.connect(self.unit_type_changed)

        # Plate number label
        lbl_plate_number = QLabel("Plate Number:", self)
        lbl_plate_number.move(50, 170)
        lbl_plate_number.setStyleSheet("""
            QLabel{
                font-weight: bold;
                font-size: 20px;
            }
        """)

        self.txt_plate_number = QLineEdit(self)
        self.txt_plate_number.move(250, 165)

        # Route label
        lbl_route = QLabel("Route:", self)
        lbl_route.move(50, 220)
        lbl_route.setStyleSheet("""
            QLabel{
                font-weight: bold;
                font-size: 20px; 
            }
        """)

        self.txt_route = QLineEdit(self)
        self.txt_route.move(250, 215)
        self.txt_route.setPlaceholderText("Crossing - Parkmall via Pacific Mall")

        # Status label
        lbl_status = QLabel("Status:", self)
        lbl_status.move(50, 270)
        lbl_status.setStyleSheet("""
                    QLabel{
                        font-weight: bold;
                        font-size: 20px; 
                    }
                """)

        self.cbx_status = QComboBox(self)
        self.cbx_status.addItems(["Available", "Not Available", "Under Maintenance", "Retired"])
        self.cbx_status.move(275, 270)
        self.cbx_status.resize(100, 20)

        # Rent Fee
        lbl_rent_fee = QLabel("Rent Fee:", self)
        lbl_rent_fee.move(50, 320)
        lbl_rent_fee.setStyleSheet("""
                QLabel{
                    font-weight: bold;
                    font-size: 20px; 
                }
            """)

        self.txt_rent_fee = QLineEdit(self)
        self.txt_rent_fee.move(300, 325)
        self.txt_rent_fee.setText("2900.00")

        # Horizontal line above add button
        h_line = QFrame(self)
        h_line.setFrameShape(QFrame.HLine)
        h_line.setLineWidth(1)
        h_line.setFixedWidth(500)
        h_line.move(0, 450)

        # Add button
        btn_add = QPushButton("Add", self)
        btn_add.move(175, 460)
        btn_add.clicked.connect(self.add_bus_unit)

        # Back button
        btn_back = QPushButton("Back", self)
        btn_back.move(300, 460)
        btn_back.clicked.connect(self.back_to_previous_page)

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
            self.lbl_unit_id.setStyleSheet("font-weight: bold; font-size: 20px;")
            self.lbl_unit_id.adjustSize()
            self.lbl_unit_id.raise_()
            self.lbl_unit_id.show()
        except Exception as e:
            print("Error fetching UNIT_ID:", e)
        finally:
            conn.close()


    def unit_type_changed(self):
        selected_unit_type = self.cbx_unit_type.currentText()
        if selected_unit_type == "Jeepney":
            self.switch_page_callback('add_jeepney')

    def back_to_previous_page(self):
        self.switch_page_callback('unit_management')


if __name__ == "__main__":
    app = QApplication(sys.argv)
    loading_screen = Add_Bus_Page()
    loading_screen.show()
    sys.exit(app.exec_())