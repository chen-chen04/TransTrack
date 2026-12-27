import sys

from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (QWidget, QLabel, QLineEdit, QPushButton,
                             QVBoxLayout, QHBoxLayout, QMessageBox, QApplication, QDateEdit)
from datetime import datetime
from Invoice import Invoice
from PyQt5.QtCore import Qt, QDate
import psycopg2
from dotenv import load_dotenv
from utils import resource_path

import os

load_dotenv()


class Remittance(QWidget):
    def __init__(self, driver_id, unit_id, date, admin_id, return_time=None):
        super().__init__()
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        #Passed parameters for this page
        self.driver_id = driver_id
        self.unit_id = unit_id
        self.date = date
        self.admin_id = admin_id
        self.unit_plate_num = self.fetch_unit_plate_number()
        self.driver_name = self.get_driver_name_from_id(self.driver_id)
        self.unit_time_in = self.fetch_unit_time_in()
        print(f"Received return_time: {return_time}")
        self.return_time = return_time if return_time else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.rent_fee = self.fetch_unit_rent_fee()
        print(f"Displaying return_time: {self.return_time}")
        self.setWindowTitle("Unit Remittance")
        self.setFixedSize(400, 400)
        self.initUI()
        self.update_penalty_fee()


    def initUI(self):
        # Create labels section

        #Unit label
        lbl_unit_id_unit_plate_num = QLabel("Unit:", self)
        lbl_unit_id_unit_plate_num.setStyleSheet("""
            QLabel{
                font-weight: bold;
                font-size: 15px;
            }
        """)
        lbl_fetched_unit_id_unit_plate_no = QLabel(f"{self.unit_id} - {self.unit_plate_num}", self)

        #Driver label
        lbl_driver_name = QLabel("Driver Name:", self)
        lbl_driver_name.setStyleSheet("""
                    QLabel{
                        font-weight: bold;
                        font-size: 15px;
            }
        """)
        lbl_fetched_driver_name = QLabel(f"{self.driver_name}", self)

        #Remittance label
        lbl_remittance = QLabel("Remittance Date:", self)
        lbl_remittance.setStyleSheet("""
                    QLabel{
                        font-weight: bold;
                        font-size: 15px;
            }
        """)
        date_remittance_date = QDateEdit(self)
        date_remittance_date.setCalendarPopup(True)  # Show calendar when clicked
        date_remittance_date.setDate(QDate.currentDate())  # Set current date by default
        date_remittance_date.setMaximumDate(QDate.currentDate())
        date_remittance_date.setFixedWidth(150)

        #Unit Time in label
        lbl_time_in = QLabel("Unit Time in:", self)
        lbl_time_in.setStyleSheet("""
                    QLabel{
                        font-weight: bold;
                        font-size: 15px;
            }
        """)
        lbl_fetched_time_in = QLabel(f"{self.unit_time_in}", self)

        #Unit Return time label
        lbl_return_time = QLabel("Unit Return time:", self)
        lbl_return_time.setStyleSheet("""
                    QLabel{
                        font-weight: bold;
                        font-size: 15px;
            }
        """)
        self.lbl_fetch_current_time = QLabel(f"{self.return_time}", self)

        #Remitance fee label
        lbl_remittance_fee = QLabel("Remittance Fee:", self)
        lbl_remittance_fee.setStyleSheet("""
                    QLabel{
                        font-weight: bold;
                        font-size: 15px;
            }
        """)

        self.lbl_rent_fee = QLabel(f"₱{self.rent_fee:.2f}", self)
        self.lbl_rent_fee.setStyleSheet("color: red; font-size: 14px;")

        #Penalty fee label
        lbl_penalty = QLabel("Penalty Fee:", self)
        lbl_penalty.setStyleSheet("""
                            QLabel{
                                font-weight: bold;
                                font-size: 15px;
                    }
                """)
        self.lbl_penalty_fee = QLabel("₱0.00", self)
        self.lbl_penalty_fee.setStyleSheet("color: red; font-size: 14px;")


        #Total remittance label
        lbl_total_remittance = QLabel("Total Remittance:", self)
        lbl_total_remittance.setStyleSheet("""
                            QLabel{
                                font-weight: bold;
                                font-size: 15px;
                    }
                """)

        self.lbl_total_remittance_fee = QLabel("₱0.00", self)
        self.lbl_total_remittance_fee.setStyleSheet("""
            QLabel {
                color: red;
                font-size: 14px;
                font-weight: bold;
            }
        """)

        #Pay button
        self.btn_pay = QPushButton("Pay", self)
        self.btn_pay.clicked.connect(self.submit_payment)

        # Label directory section
        lbl_unit_id_unit_plate_num.move(25, 25)
        lbl_fetched_unit_id_unit_plate_no.move(200, 25)
        lbl_driver_name.move(25, 60)
        lbl_fetched_driver_name.move(200, 60)
        lbl_remittance.move(25, 95)
        date_remittance_date.move(200, 95)
        lbl_time_in.move(25, 130)
        lbl_fetched_time_in.move(200, 130)
        lbl_return_time.move(25, 165)
        self.lbl_fetch_current_time.move(200, 165)
        lbl_remittance_fee.move(25, 200)
        self.lbl_rent_fee.move(200, 200)
        lbl_penalty.move(25, 235)
        self.lbl_penalty_fee.move(200, 235)
        lbl_total_remittance.move(25, 270)
        self.lbl_total_remittance_fee.move(200, 270)
        self.btn_pay.move(160, 350)


        # Show the window
        self.show()


    #Function to fetch the unit_plate_num using unit_id
    def fetch_unit_plate_number(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()
            cur.execute("SELECT UNIT_PLATE_NUM FROM UNIT WHERE UNIT_ID = %s", (self.unit_id,))
            result = cur.fetchone()
            cur.close()
            conn.close()

            if result:
                return result[0]
            else:
                return "Unknown"

        except Exception as e:
            print(f"Error fetching unit plate number: {e}")
            return "Error"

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

    #Function to fetch Time in
    def fetch_unit_time_in(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Query to get the time_in for this driver, unit, and date

            cur.execute("""
                SELECT TIME_IN FROM ATTENDANCE 
                WHERE DRIVER_ID = %s AND UNIT_ID = %s AND DATE(TIME_IN) = %s
            """, (self.driver_id, self.unit_id, self.date))

            result = cur.fetchone()
            cur.close()
            conn.close()

            if result and result[0]:
                # Format the timestamp as you prefer (e.g., "YYYY-MM-DD HH:MM:SS")
                return result[0].strftime("%Y-%m-%d %H:%M:%S")
            else:
                return "Not recorded"

        except Exception as e:
            print(f"Error fetching unit time in: {e}")
            return "Error"

    #Function to fetch unit_rent_fee from unit_id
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
                return 0.0  # Default value if not found

        except Exception as e:
            print(f"Error fetching unit rent fee: {e}")
            return 0.0

    #Function to fetch attendance_id
    def fetch_attendance_id(self):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            cur.execute("""
                SELECT ATTENDANCE_ID FROM ATTENDANCE 
                WHERE DRIVER_ID = %s AND UNIT_ID = %s AND DATE(TIME_IN) = %s
            """, (self.driver_id, self.unit_id, self.date))

            result = cur.fetchone()
            cur.close()
            conn.close()

            if result:
                return result[0]
            return None

        except Exception as e:
            print(f"Error fetching attendance ID: {e}")
            return None

    #trace penalty if lapas 11pm ug 1am
    def calculate_penalty(self):
        try:
            # Parse the return time string into a datetime object
            return_time = datetime.strptime(self.return_time, "%Y-%m-%d %H:%M:%S")
            return_hour = return_time.hour
            print(f"Return hour: {return_hour}")  # Debug print

            # Initialize penalty
            penalty = 0.0

            # Apply penalty rules (updated ranges)
            if 23 <= return_hour or return_hour < 1:  # 11 PM to 1 AM
                penalty = 150.00
            elif 1 <= return_hour < 5:  # 1 AM to 4:59 AM
                penalty = 300.00

            print(f"Calculated penalty: {penalty}")  # Debug print
            return penalty

        except Exception as e:
            print(f"Error calculating penalty: {e}")
            return 0.0

    #to update penalty_fee label + total remittance_fee
    def update_penalty_fee(self):
        penalty = self.calculate_penalty()
        total = self.rent_fee + penalty

        print(f"Updating UI - Penalty: {penalty}, Total: {total}")  # Debug
        # Update penalty display
        self.lbl_penalty_fee.setText(f"₱{penalty:.2f}")

        # Update total display
        self.lbl_total_remittance_fee.setText(f"₱{total:.2f}")

        # Style penalty based on amount
        if penalty > 0:
            self.lbl_penalty_fee.setStyleSheet("color: red; font-size: 14px; font-weight: bold;")
        else:
            self.lbl_penalty_fee.setStyleSheet("color: black; font-size: 14px;")

    def submit_payment(self):
        try:
            # Calculate amounts
            penalty = self.calculate_penalty()
            total = self.rent_fee + penalty

            # Get attendance ID
            attendance_id = self.fetch_attendance_id()
            if not attendance_id:
                QMessageBox.warning(self, "Error", "Could not find attendance record")
                return

            # Connect to database
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # FIRST: Update ATTENDANCE table with TIME_OUT
            cur.execute("""
                UPDATE ATTENDANCE 
                SET TIME_OUT = %s
                WHERE ATTENDANCE_ID = %s
            """, (self.return_time, attendance_id))

            # SECOND: Insert into REMITTANCE table
            cur.execute("""
                INSERT INTO REMITTANCE (
                    ATTENDANCE_ID,
                    UNIT_ID,
                    ADMIN_ID,
                    DRIVER_ID,
                    DRIVER_NAME,
                    UNIT_TIME_IN,
                    UNIT_RETURNED_TIME,
                    REMITTANCE_FEE,
                    PENALTY,
                    TOTAL_REMITTANCE,
                    AMOUNT_PAID
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING REMITTANCE_ID
            """, (
                attendance_id,
                self.unit_id,
                self.admin_id,
                self.driver_id,
                self.driver_name,
                self.unit_time_in,
                self.return_time,
                self.rent_fee,
                penalty,
                total,
                total  # Assuming full payment
            ))

            # Get the newly created remittance_id
            remittance_id = cur.fetchone()[0]
            self.remittance_id = remittance_id

            # THIRD: Insert into INVOICE table
            cur.execute("""
                        INSERT INTO INVOICE (
                            REMITTANCE_ID,
                            ADMIN_ID,
                            DRIVER_ID,
                            UNIT_ID
                        ) VALUES (%s, %s, %s, %s)
                        RETURNING INVOICE_ID

                    """, (
                remittance_id,
                self.admin_id,
                self.driver_id,
                self.unit_id
            ))

            # Get the newly created invoice_id
            invoice_id = cur.fetchone()[0]
            conn.commit()

            # Show detailed success message
            success_msg = "Payment Recorded Successfully"
            QMessageBox.information(self, "Success", success_msg)

            # Pass all required parameters including the invoice_id
            self.invoice_window = Invoice(
                driver_id=self.driver_id,
                admin_id=self.admin_id,
                invoice_id=invoice_id,
                unit_id=self.unit_id,
                remittance_id = self.remittance_id
            )
            self.invoice_window.show()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to record payment:\n{str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()
            self.close()

if __name__ == "__main__":
    # Parameters for testing: driver_id, unit_id, date, admin_id
    app = QApplication(sys.argv)
    remittance_window = Remittance(driver_id=1, unit_id=1001, date="2025-05-05", admin_id=1)
    sys.exit(app.exec_())