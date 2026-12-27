import sys
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QFrame, QPushButton, QLineEdit, QMessageBox, QComboBox, \
    QVBoxLayout
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtCore import Qt
import psycopg2
from utils import resource_path
from dotenv import load_dotenv
import os
load_dotenv()

class Invoice(QWidget):
    def __init__(self, driver_id, admin_id, invoice_id, unit_id, remittance_id):
        super().__init__()
        self.driver_id = driver_id
        self.driver_name = self.get_driver_name_from_id(self.driver_id)
        self.driver_license = self.fetch_driver_license_number()
        self.admin_id = admin_id
        self.admin_username = self.fetch_admin_username()
        self.invoice_id = invoice_id
        self.invoice_date = self.fetch_invoice_date(self.invoice_id)
        self.unit_id= unit_id
        self.unit_rent_fee = self.fetch_unit_rent_fee()
        self.remittance_id = remittance_id
        self.penalty_fee = self.fetch_penalty_fee()
        self.setWindowTitle("Invoice")
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.setFixedSize(800, 800)
        self.initUI()

    def initUI(self):
        #Invoice Header
        lbl_invoice = QLabel("Invoice", self)
        lbl_invoice.setStyleSheet("""
        QLabel {
            font-size: 42px;
            font-weight: bold;
        }
    """)
        lbl_invoice.move(50, 20)

        #Corporation name label
        lbl_corp_name = QLabel("Amistad Tiu TransCorp.", self)
        lbl_corp_name.setStyleSheet("font-size: 20px;")
        lbl_corp_name.move(50, 100)

        #Address label
        lbl_address = QLabel("Abuno Pajac \n"
                             "Lapu-Lapu City, 6015", self)
        lbl_address.setStyleSheet("font-size: 20px;")
        lbl_address.move(50, 125)

        #Cellphone number label
        lbl_cp_number = QLabel("0962-946-9183 \n"
                               "0931-11-75742", self)
        lbl_cp_number.setStyleSheet("font-size: 20px;")
        lbl_cp_number.move(500, 100)

        #Email label
        lbl_email = QLabel("aireenatiu@yahoo.com", self)
        lbl_email.setStyleSheet("font-size: 22px;")
        lbl_email.move(500, 150)

# ----------------------------- container ------------------------------
        # Box Container for Bill Section
        container_frame = QFrame(self)
        container_frame.setGeometry(50, 200, 700, 250)
        container_frame.setFrameShape(QFrame.Box)
        container_frame.setFrameShadow(QFrame.Raised)
        container_frame.setLineWidth(2)
        container_frame.setStyleSheet("""
            QFrame {
                background-color: #e0e0e0;  /* light gray */
                border-radius: 8px;
            }
        """)

        # Label inside the box

        #bill header label
        lbl_bill = QLabel("Remittance to:", container_frame)
        lbl_bill.setStyleSheet("font-size: 24px; font-weight: bold;")
        lbl_bill.move(20, 20)

        #invoice detail header label
        lbl_invoice_detail = QLabel("Invoice Details", container_frame)
        lbl_invoice_detail.setStyleSheet("font-size: 24px; font-weight: bold;")
        lbl_invoice_detail.move(450, 20)

        #driver id label
        lbl_driver_id = QLabel("Driver ID:", container_frame)
        lbl_driver_id.setStyleSheet("font-size: 20px;")
        lbl_driver_id.move(20, 80)

        #fetched driver id
        lbl_fetched_driver_id = QLabel(f"{self.driver_id}", container_frame)
        lbl_fetched_driver_id.setStyleSheet("font-size: 20px;")
        lbl_fetched_driver_id.move(180, 80)

        #driver name label
        lbl_driver_name = QLabel("Driver Name:", container_frame)
        lbl_driver_name.setStyleSheet("font-size: 20px;")
        lbl_driver_name.move(20, 120)

        #fetched drive name from driver_id
        lbl_fetched_driver_name = QLabel(f"{self.driver_name}", container_frame)
        lbl_fetched_driver_name.setStyleSheet("font-size: 20px;")
        lbl_fetched_driver_name.move(180, 120)

        #driver's license label
        lbl_driver_license = QLabel("Driver's License:", container_frame)
        lbl_driver_license.setStyleSheet("font-size: 20px;")
        lbl_driver_license.move(20, 160)

        #fetched driver's license from driver_id
        lbl_fetched_driver_license = QLabel(f"{self.driver_license}", container_frame)
        lbl_fetched_driver_license.setStyleSheet("font-size: 20px;")
        lbl_fetched_driver_license.move(180, 160)

        #unit_id label
        lbl_unit_id = QLabel("Unit ID:", container_frame)
        lbl_unit_id.setStyleSheet("font-size: 20px;")
        lbl_unit_id.move(20, 200)

        #fetched unit_id
        lbl_fetched_unit_id = QLabel(f"{self.unit_id}", container_frame)
        lbl_fetched_unit_id.setStyleSheet("font-size: 20px;")
        lbl_fetched_unit_id.move(180, 200)


        #invoice label
        lbl_invoice = QLabel("Invoice ID:", container_frame)
        lbl_invoice.setStyleSheet("font-size: 20px;")
        lbl_invoice.move(450, 80)

        #fetch invoice id
        lbl_fetched_invoice_id = QLabel(f"{self.invoice_id}", container_frame)
        lbl_fetched_invoice_id.setStyleSheet("font-size: 20px;")
        lbl_fetched_invoice_id.move(575, 80)

        #admin label
        lbl_admin = QLabel("Admin:", container_frame)
        lbl_admin.setStyleSheet("font-size: 20px;")
        lbl_admin.move(450, 120)

        #fetched admin username from admin_id
        lbl_fetched_admin_username = QLabel(f"{self.admin_username}", container_frame)
        lbl_fetched_admin_username.setStyleSheet("font-size: 20px;")
        lbl_fetched_admin_username.move(575, 120)

        #invoice date label
        lbl_invoice_date = QLabel("Invoice Date:", container_frame)
        lbl_invoice_date.setStyleSheet("font-size: 20px;")
        lbl_invoice_date.move(450, 160)

        #fetched invoice date
        lbl_fetched_invoice_date = QLabel(f"{self.invoice_date}", container_frame)
        lbl_fetched_invoice_date.setStyleSheet("font-size: 20px;")
        lbl_fetched_invoice_date.move(575, 160)
#------------------------- END OF CONTAINER --------------------------------

        #remittance header label
        lbl_remittance_header = QLabel("Remittance", self)
        lbl_remittance_header.setStyleSheet("font-size: 24px; font-weight: bold;")
        lbl_remittance_header.move(75, 470)

        #amount header label
        lbl_amount_header = QLabel("Amount", self)
        lbl_amount_header.setStyleSheet("font-size: 24px; font-weight: bold;")
        lbl_amount_header.move(625, 470)

        line = QFrame(self)
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("""
            QFrame {
                border: 2px solid black;
            }
        """)
        line.setGeometry(50, 510, 700, 2)

        self.setStyleSheet("""
        *{
        font-family: 'Poppins';
        }
        """)

        #remittance fee label
        lbl_remittance_fee_label = QLabel("Remittance Fee", self)
        lbl_remittance_fee_label.setStyleSheet("font-size: 22px;")
        lbl_remittance_fee_label.move(75, 535)

        #fetched remittance fee label
        lbl_fetched_remittance_fee = QLabel(f"{self.fetch_unit_rent_fee()}", self)
        lbl_fetched_remittance_fee.setStyleSheet("font-size: 22px; font-weight: bold;")
        lbl_fetched_remittance_fee.move(645, 535)

        #penalty fee label
        lbl_penalty_fee = QLabel("Penalty:", self)
        lbl_penalty_fee.setStyleSheet("font-size: 22px;")
        lbl_penalty_fee.move(75, 575)

        #fetched penalty fee label
        lbl_penalty_fee_amount = QLabel(f"P{self.penalty_fee:.2f}", self)
        lbl_penalty_fee_amount.setStyleSheet("""
                font-size: 22px;
                color: red;
            """)
        lbl_penalty_fee_amount.move(665, 575)

        # total fee label
        lbl_total_fee_label = QLabel("Total Amount", self)
        lbl_total_fee_label.setStyleSheet("""
                font-size: 22px;
                font-weight: bold;
            """)
        lbl_total_fee_label.move(75, 620)

        # total fee amount
        total_amount = self.fetch_unit_rent_fee() + self.penalty_fee
        lbl_total_fee_amount = QLabel(f"P{total_amount:.2f}", self)
        lbl_total_fee_amount.setStyleSheet("""
                font-size: 22px;
                font-weight: bold;
            """)
        lbl_total_fee_amount.move(625, 620)






    #Function to fetch driver name from driver_id
    def get_driver_name_from_id(self, driver_id):
        try:
            # Connect to the database
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Query to fetch the driver's first and last name based on driver_id
            cur.execute("SELECT driver_fname, driver_lname FROM driver WHERE driver_id = %s", (driver_id,))
            result = cur.fetchone()

            cur.close()
            conn.close()

            # If result is found, return the full name
            if result:
                return f"{result[0]} {result[1]}"
            else:
                return "Unknown"

        except Exception as e:
            print(f"Error fetching driver name: {e}")
            return "Error"

    #function to fetch driver license from driver id
    def fetch_driver_license_number(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()
            cur.execute("""
                SELECT DRIVER_LICENSE_NUMBER 
                FROM DRIVER 
                WHERE DRIVER_ID = %s
            """, (self.driver_id,))
            result = cur.fetchone()
            cur.close()
            conn.close()

            if result:
                return result[0]
            else:
                return "Not Available"
        except Exception as e:
            print(f"Error fetching driver license number: {e}")
            return "Error"

    #function to fetch admin_username from admin_id
    def fetch_admin_username(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            cur.execute("SELECT ADMIN_USERNAME FROM ADMIN WHERE ADMIN_ID = %s", (self.admin_id,))
            result = cur.fetchone()

            cur.close()
            conn.close()

            if result:
                return result[0]
            else:
                return "Unknown Admin"
        except Exception as e:
            print(f"Error fetching admin username: {e}")
            return "Error"

    def fetch_invoice_id(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Query to get the latest invoice_id for the current driver/admin
            cur.execute("""
                SELECT INVOICE_ID 
                FROM INVOICE 
                WHERE DRIVER_ID = %s AND ADMIN_ID = %s
                ORDER BY CREATED_AT DESC 
                LIMIT 1
            """, (self.driver_id, self.admin_id))

            result = cur.fetchone()
            cur.close()
            conn.close()

            if result:
                return result[0]  # Returns just the invoice_id
            else:
                return None  # No invoice found

        except Exception as e:
            print(f"Error fetching invoice ID: {e}")
            return None

    def fetch_invoice_date(self, invoice_id):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Make sure INVOICE_DATE exists as a column in your INVOICE table
            cur.execute("""
                SELECT CREATED_AT 
                FROM INVOICE 
                WHERE INVOICE_ID = %s
            """, (invoice_id,))

            result = cur.fetchone()
            cur.close()
            conn.close()

            if result:
                return result[0].strftime("%Y-%m-%d")
            else:
                return "No Date Found"
        except Exception as e:
            print(f"Error fetching invoice date: {e}")
            return "Error"

    #fetch unit_rent_fee from unit_id
    def fetch_unit_rent_fee(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Query to get the rent fee for this unit
            cur.execute("""
                SELECT UNIT_RENT_FEE FROM UNIT 
                WHERE UNIT_ID = %s
            """, (self.unit_id,))

            result = cur.fetchone()
            cur.close()
            conn.close()

            if result and result[0]:
                return float(result[0])
            else:
                return 0.0

        except Exception as e:
            print(f"Error fetching unit rent fee: {e}")
            return 0.0

    #fetch penalty_fee from remittance_id
    def fetch_penalty_fee(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Query to get the penalty fee from REMITTANCE table
            cur.execute("""
                SELECT PENALTY 
                FROM REMITTANCE 
                WHERE REMITTANCE_ID = %s
            """, (self.remittance_id,))

            result = cur.fetchone()
            cur.close()
            conn.close()

            if result and result[0] is not None:
                return float(result[0])
            else:
                return 0.0  # Default value if not found

        except Exception as e:
            print(f"Error fetching penalty fee: {e}")
            return 0.0


if __name__ == "__main__":
    app = QApplication(sys.argv)
    login_page = Invoice(1011, 1, 2, 1, 1)
    login_page.show()
    sys.exit(app.exec_())

