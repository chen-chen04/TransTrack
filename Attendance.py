from PyQt5.QtWidgets import (QTableWidget, QTableWidgetItem, QHeaderView,
                             QMessageBox, QWidget, QLabel,
                             QApplication, QFrame, QPushButton, QLineEdit, QVBoxLayout, QHBoxLayout, QMenu, QComboBox,
                             QDateEdit, QScrollArea, QGridLayout, QDialog, QButtonGroup, QSizePolicy)
from PyQt5.QtCore import QDate, QTimer
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QIcon
import sys, psycopg2
from datetime import datetime
from dotenv import load_dotenv
from utils import resource_path
import os

from Remittance import Remittance

load_dotenv()


class Attendance(QWidget):
    def __init__(self, switch_page_callback, admin_id):
        super().__init__()
        self.switch_page_callback = switch_page_callback
        self.admin_id = admin_id
        self._ignore_cell_change = False
        self.initUI()
        self.date_picker.setDate(QDate.currentDate())
        self.last_refreshed_date = QDate.currentDate()
        self.load_data()
        self.setup_refresh_timer()

    def initUI(self):
        # Main layout with proper spacing and margins
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # Top bar layout (date + logo)
        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)

        # Date components with improved styling
        date_container = QHBoxLayout()
        date_container.setSpacing(10)

        lbl_date = QLabel("Select Date:")
        lbl_date.setStyleSheet("font-family: 'Poppins';")

        self.date_picker = QDateEdit()
        self.date_picker.setFixedHeight(40)
        self.date_picker.setFixedWidth(180)
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("yyyy-MM-dd")
        self.date_picker.setMinimumDate(QDate(2000, 1, 1))
        self.date_picker.setMaximumDate(QDate.currentDate())
        self.date_picker.setStyleSheet("""
            QDateEdit {
                background-color: white;
                border-radius: 5px;
                padding: 8px;
                font-family: 'Poppins';
            }
            QDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border-left-width: 1px;
                border-left-color: #e0e0e0;
                border-left-style: solid;
                border-top-right-radius: 5px;
                border-bottom-right-radius: 5px;
            }
        """)

        date_container.addWidget(lbl_date)
        date_container.addWidget(self.date_picker)
        date_container.addStretch()

        # Logo on the right
        logo_label = QLabel("TransTrack")
        logo_label.setStyleSheet("""
            font-size: 18px; 
            font-weight: bold; 
            font-family: 'Poppins';
            color: #2c3e50;
        """)

        top_layout.addLayout(date_container)
        top_layout.addStretch()
        top_layout.addWidget(logo_label)

        # Title bar with improved styling
        title_layout = QHBoxLayout()
        title_layout.setSpacing(15)

        title_label = QLabel("Attendance")
        title_label.setStyleSheet("""
            font-size: 20px; 
            font-weight: bold; 
            font-family: 'Poppins';
            color: #2c3e50;
        """)

        self.btn_view_history = QPushButton("View History")
        self.btn_view_history.setFixedSize(150, 40)
        self.btn_view_history.setStyleSheet("""
            QPushButton {
                background-color: #2c3e50;
                color: white;
                border-radius: 5px;
                padding: 8px 12px;
                font-family: 'Poppins';
                font-size: 14px;
                border: none;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #34495e;
            }
            QPushButton:pressed {
                background-color: #34495e;
            }
        """)

        title_layout.addWidget(title_label)
        title_layout.addStretch()
        title_layout.addWidget(self.btn_view_history)

        # Table widget with enhanced styling
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Unit ID", "Driver Name", "Time in", "Time out"])

        # Apply consistent styling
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
                padding: 16px 8px;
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

        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # Add all sections to main layout
        main_layout.addLayout(top_layout)
        main_layout.addLayout(title_layout)
        main_layout.addWidget(self.table, 1)

        # Signal connections
        self.date_picker.dateChanged.connect(self.load_data)
        self.table.cellChanged.connect(self.on_cell_changed)
        self.btn_view_history.clicked.connect(self.open_attendance_history)
        self.setLayout(main_layout)

    def load_data(self):
        try:
            # Disable cell change signals while loading data
            self._ignore_cell_change = True

            self.table.setRowCount(0)

            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Get the selected date from the date picker
            selected_date = self.date_picker.date().toPyDate()

            # Get all assigned units and their drivers
            query = """
            SELECT
                dua.UNIT_ID,
                d.DRIVER_ID,
                CONCAT(d.DRIVER_FNAME, ' ', d.DRIVER_LNAME) AS driver_name
            FROM DRIVER_UNIT_ASSIGNMENT dua
            JOIN DRIVER d ON dua.DRIVER_ID = d.DRIVER_ID
            WHERE dua.STATUS = 'Assigned'
            ORDER BY dua.UNIT_ID;
            """
            cur.execute(query)
            rows = cur.fetchall()

            for row_num, (unit_id, driver_id, driver_name) in enumerate(rows):
                self.table.insertRow(row_num)

                # UNIT_ID
                self.table.setItem(row_num, 0, QTableWidgetItem(str(unit_id)))

                # DRIVER NAME
                self.table.setItem(row_num, 1, QTableWidgetItem(driver_name))

                # Check if TIME_IN exists for the selected date
                cur.execute("""
                    SELECT TIME_IN, TIME_OUT FROM ATTENDANCE
                    WHERE DRIVER_ID = %s AND UNIT_ID = %s AND DATE(TIME_IN) = %s
                """, (driver_id, unit_id, selected_date))
                attendance_record = cur.fetchone()

                # TIME IN checkbox
                time_in_checkbox = QTableWidgetItem()
                time_in_checkbox.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                time_in_checkbox.setCheckState(Qt.Checked if attendance_record else Qt.Unchecked)
                time_in_checkbox.setTextAlignment(Qt.AlignCenter)

                # Disable checkbox if the selected date is in the past
                if selected_date < datetime.now().date():
                    time_in_checkbox.setFlags(Qt.ItemIsUserCheckable)  # Disable the checkbox
                elif attendance_record:
                    time_in_checkbox.setFlags(Qt.ItemIsEnabled)  # Enable if there's already a record for today

                self.table.setItem(row_num, 2, time_in_checkbox)

                # TIME OUT checkbox
                time_out_checkbox = QTableWidgetItem()
                time_out_checkbox.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                time_out_checked = Qt.Checked if (attendance_record and attendance_record[1]) else Qt.Unchecked
                time_out_checkbox.setCheckState(time_out_checked)
                time_out_checkbox.setTextAlignment(Qt.AlignCenter)

                # Disable Time Out checkbox if there's no TIME_IN
                if not attendance_record or not attendance_record[0]:  # no TIME_IN
                    time_out_checkbox.setFlags(Qt.NoItemFlags)  # fully disables interaction
                elif time_out_checked == Qt.Checked:
                    time_out_checkbox.setFlags(Qt.ItemIsEnabled)  # disable interaction after checking
                else:
                    time_out_checkbox.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)  # allow checking
                self.table.setItem(row_num, 3, time_out_checkbox)

            cur.close()
            conn.close()

        except Exception as e:
            print("Error during load_data:", e)
            QMessageBox.critical(self, "Error", f"Failed to load data:\n{e}")
        finally:
            self._ignore_cell_change = False

    def setup_refresh_timer(self):
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(60000)  # every 60 seconds
        self.refresh_timer.timeout.connect(self.refresh_checkboxes)
        self.refresh_timer.start()

    def refresh_checkboxes(self):
        today = QDate.currentDate()

        # Update maximum date dynamically as the date changes
        self.date_picker.setMaximumDate(today)

        for i in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(i, 0)
            time_in_item = self.table.item(i, 6)  # Time In column
            date_item = self.table.item(i, 7)  # Date column

            if checkbox and time_in_item and date_item:
                try:
                    time_in_value = time_in_item.text().strip()
                    date_value = date_item.text().strip()

                    if time_in_value and date_value:
                        record_date = datetime.datetime.strptime(date_value, '%Y-%m-%d').date()

                        if record_date == today:
                            # Reset checkbox only if today pa gihapon ang date
                            checkbox.setChecked(False)
                            checkbox.setEnabled(True)

                except Exception as e:
                    print(f"Error refreshing checkbox at row {i}: {e}")

    def check_date(self):
        # Get the current date
        current_date = QDate.currentDate()

        # If the date is now greater than the selected date, enable it
        selected_date = self.date_picker.date()

        if selected_date == current_date:
            self.date_picker.setMaximumDate(current_date)
        elif selected_date > current_date:
            # If future date, update the maximum date dynamically
            self.date_picker.setMaximumDate(current_date)
        else:
            self.date_picker.setMaximumDate(current_date)

    def refresh_today_data(self):
        current_date = QDate.currentDate()
        print("Refreshing data at", datetime.now())
        if current_date != self.last_refreshed_date:
            print("Date changed to", current_date.toString())
            self.date_picker.setDate(current_date)  # Triggers load_data()
            self.last_refreshed_date = current_date
        else:
            if self.date_picker.date() == current_date:
                self.load_data()  # This will reset and reload the checkboxes

    def on_cell_changed(self, row, column):
        if self._ignore_cell_change:
            return

        # Get the selected date from the date picker
        selected_date = self.date_picker.date().toPyDate()

        if column == 2:  # Time In column
            checkbox_item = self.table.item(row, 2)
            if checkbox_item.checkState() == Qt.Checked:
                unit_id = self.table.item(row, 0).text()
                driver_name = self.table.item(row, 1).text()

                # Prevent loop by blocking cellChanged temporarily
                self._ignore_cell_change = True
                self.update_time_in_in_db(unit_id, driver_name, selected_date)

                # Disable the checkbox after being checked
                checkbox_item.setFlags(Qt.ItemIsEnabled)  # Disable user interaction
                checkbox_item.setCheckState(Qt.Checked)  # Keep it checked
                self._ignore_cell_change = False

        elif column == 3:  # Time Out column
            checkbox_item = self.table.item(row, 3)

            if checkbox_item.checkState() == Qt.Checked:
                try:
                    unit_id = self.table.item(row, 0).text()
                    driver_name = self.table.item(row, 1).text()
                    driver_id = self.get_driver_id_from_name(driver_name)

                    if driver_id is None:
                        QMessageBox.warning(self, "Error", f"Could not find driver ID for {driver_name}")
                        checkbox_item.setCheckState(Qt.Unchecked)  # Reset the checkbox
                        return

                    # Use self.admin_id which was passed to the Attendance class
                    admin_id = self.admin_id
                    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    # Create and show the Remittance window
                    self.open_remittance = Remittance(
                        driver_id=driver_id,
                        unit_id=unit_id,
                        date=selected_date,
                        admin_id=admin_id,
                        return_time=current_time
                    )

                    self.open_remittance.show()


                    # Update database
                    self._ignore_cell_change = True
                    # self.update_time_out_in_db(unit_id, driver_name, selected_date)

                    # Disable the checkbox
                    checkbox_item.setFlags(Qt.ItemIsEnabled)
                    checkbox_item.setCheckState(Qt.Checked)
                    self._ignore_cell_change = False

                except Exception as e:
                    print(f"Error opening remittance window: {e}")
                    QMessageBox.critical(self, "Error", f"Failed to open remittance:\n{e}")
                    checkbox_item.setCheckState(Qt.Unchecked)  # Reset the checkbox on error
                    self._ignore_cell_change = False

    def update_time_in_in_db(self, unit_id, driver_name, selected_date):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Get driver ID first from the name
            cur.execute("SELECT DRIVER_ID FROM DRIVER WHERE CONCAT(DRIVER_FNAME, ' ', DRIVER_LNAME) = %s",
                        (driver_name,))
            result = cur.fetchone()
            if not result:
                QMessageBox.warning(self, "Not Found", f"No driver found for {driver_name}")
                return
            driver_id = result[0]

            # Check if there's already a record for the selected date
            cur.execute("""
                SELECT 1 FROM ATTENDANCE 
                WHERE DRIVER_ID = %s AND UNIT_ID = %s AND DATE(TIME_IN) = %s
            """, (driver_id, unit_id, selected_date))
            if cur.fetchone():
                QMessageBox.information(self, "Info", "Time In already recorded for this day.")
                return

            # Record time in
            now = datetime.now()
            cur.execute("""
                INSERT INTO ATTENDANCE (DRIVER_ID, UNIT_ID, TIME_IN, ADMIN_ID)
                VALUES (%s, %s, %s, %s)
            """, (driver_id, unit_id, now, self.admin_id))
            conn.commit()
            QMessageBox.information(self, "Success",
                                    f"Time In recorded for {driver_name} at {now.strftime('%H:%M:%S')}")

            cur.close()
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to record Time In:\n{e}")

    def update_time_out_in_db(self, unit_id, driver_name, selected_date):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            # Get driver ID first from the name
            cur.execute("SELECT DRIVER_ID FROM DRIVER WHERE CONCAT(DRIVER_FNAME, ' ', DRIVER_LNAME) = %s",
                        (driver_name,))
            result = cur.fetchone()
            if not result:
                QMessageBox.warning(self, "Not Found", f"No driver found for {driver_name}")
                return
            driver_id = result[0]

            # Check if there's a time in record for the selected date
            cur.execute("""
                SELECT TIME_OUT FROM ATTENDANCE 
                WHERE DRIVER_ID = %s AND UNIT_ID = %s AND DATE(TIME_IN) = %s
            """, (driver_id, unit_id, selected_date))
            record = cur.fetchone()

            if not record:
                QMessageBox.warning(self, "Error", "No Time In recorded for this day.")
                return

            if record[0]:  # If time_out already exists
                QMessageBox.information(self, "Info", "Time Out already recorded for this day.")
                return

            # Update time out
            cur.execute("""
                UPDATE ATTENDANCE 
                SET TIME_OUT = CURRENT_TIMESTAMP
                WHERE DRIVER_ID = %s AND UNIT_ID = %s AND DATE(TIME_IN) = %s
            """, (driver_id, unit_id, selected_date))
            conn.commit()
            QMessageBox.information(self, "Success", "Time Out has been recorded successfully.")

            cur.close()
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to record Time Out:\n{e}")

    def get_driver_id_from_name(self, driver_name):
        try:
            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()
            cur.execute("SELECT driver_id FROM driver WHERE CONCAT(driver_fname, ' ', driver_lname) = %s",
                        (driver_name,))
            result = cur.fetchone()
            cur.close()
            conn.close()
            return result[0] if result else None
        except Exception as e:
            print(f"Error getting driver ID: {e}")
            return None

    def open_attendance_history(self):
        self.attendance_history = ViewAttendanceHistory()
        self.attendance_history.show()


class ViewAttendanceHistory(QWidget):
    def __init__(self, unit_id=None, driver_id=None):
        super().__init__()
        self.setWindowTitle("Attendance History")
        self.unit_id = unit_id
        self.driver_id = driver_id
        self.setWindowIcon(QIcon(resource_path("Images/transtrack_logo2.png")))
        self.setFixedSize(900, 650)
        self.initUI()

    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # Date selection with improved styling
        date_layout = QHBoxLayout()
        lbl_date = QLabel("Select Date:")
        lbl_date.setStyleSheet("font-family: 'Poppins';")

        self.date_picker = QDateEdit()
        self.date_picker.setCalendarPopup(True)
        self.date_picker.setDisplayFormat("yyyy-MM-dd")
        self.date_picker.setDate(QDate.currentDate())
        self.date_picker.setMaximumDate(QDate.currentDate())
        self.date_picker.setStyleSheet("""
            QDateEdit {
                background-color: white;
                border-radius: 5px;
                padding: 8px;
                font-family: 'Poppins';
                min-width: 150px;
            }
        """)

        date_layout.addWidget(lbl_date)
        date_layout.addWidget(self.date_picker)
        date_layout.addStretch()
        main_layout.addLayout(date_layout)

        # Tab buttons with improved styling
        self.tab_buttons = QButtonGroup()
        tab_layout = QHBoxLayout()
        tab_layout.setSpacing(10)

        self.time_in_btn = QPushButton("Time In History")
        self.time_in_btn.setCheckable(True)
        self.time_in_btn.setChecked(True)
        self.time_in_btn.setFixedHeight(40)

        self.time_out_btn = QPushButton("Time Out History")
        self.time_out_btn.setCheckable(True)
        self.time_out_btn.setFixedHeight(40)

        button_style = """
            QPushButton {
                background-color: %s;
                color: white;
                border-radius: 5px;
                padding: 8px 12px;
                font-family: 'Poppins';
                font-size: 14px;
                border: none;
                font-weight: 500;
                min-width: 150px;
            }
            QPushButton:hover {
                background-color: #34495e;
            }
            QPushButton:checked {
                background-color: #34495e;
                border: 2px solid #2c3e50;
            }
        """

        self.time_in_btn.setStyleSheet(button_style % "#2c3e50")
        self.time_out_btn.setStyleSheet(button_style % "#2c3e50")

        self.tab_buttons.addButton(self.time_in_btn, 0)
        self.tab_buttons.addButton(self.time_out_btn, 1)

        tab_layout.addWidget(self.time_in_btn)
        tab_layout.addWidget(self.time_out_btn)
        tab_layout.addStretch()
        main_layout.addLayout(tab_layout)

        # Table with enhanced styling
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(4)
        self.history_table.setHorizontalHeaderLabels(["Unit ID", "Driver Name", "Time", "Recorded By"])

        self.history_table.setStyleSheet("""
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
                padding: 16px 8px;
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

        header = self.history_table.horizontalHeader()
        header.setFixedHeight(60)
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        self.history_table.setShowGrid(False)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.history_table.setSortingEnabled(True)

        main_layout.addWidget(self.history_table)

        # Signal connections
        self.date_picker.dateChanged.connect(self.load_history)
        self.tab_buttons.buttonClicked.connect(self.load_history)

        # Initial load
        self.load_history()

    def load_history(self):
        try:
            selected_date = self.date_picker.date().toPyDate()
            is_time_in = self.tab_buttons.checkedId() == 0  # 0 = Time In, 1 = Time Out

            conn = psycopg2.connect(
                host=os.getenv("DB_HOST"),
                database=os.getenv("DB_NAME"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD")
            )
            cur = conn.cursor()

            time_column = "a.TIME_IN" if is_time_in else "a.TIME_OUT"

            # Base query
            base_query = f"""
            SELECT 
                a.UNIT_ID,
                CONCAT(d.DRIVER_FNAME, ' ', d.DRIVER_LNAME) AS driver_name,
                {time_column},
                CONCAT(ad.ADMIN_FNAME, ' ', ad.ADMIN_LNAME) AS recorded_by
            FROM ATTENDANCE a
            JOIN DRIVER d ON a.DRIVER_ID = d.DRIVER_ID
            JOIN ADMIN ad ON a.ADMIN_ID = ad.ADMIN_ID
            WHERE DATE({time_column}) = %s
            """

            conditions = []
            params = [selected_date]

            if self.unit_id:
                conditions.append("a.UNIT_ID = %s")
                params.append(self.unit_id)
            if self.driver_id:
                conditions.append("a.DRIVER_ID = %s")
                params.append(self.driver_id)

            if conditions:
                base_query += " AND " + " AND ".join(conditions)

            # Order by UNIT_ID ascending first, then by time column descending
            base_query += f" ORDER BY a.UNIT_ID ASC, {time_column} DESC"

            cur.execute(base_query, tuple(params))
            records = cur.fetchall()

            self.history_table.setRowCount(len(records))
            self.history_table.setSortingEnabled(False)

            for row_num, record in enumerate(records):
                unit_item = QTableWidgetItem(str(record[0]))
                unit_item.setData(Qt.UserRole, record[0])
                self.history_table.setItem(row_num, 0, unit_item)

                driver_item = QTableWidgetItem(record[1])
                self.history_table.setItem(row_num, 1, driver_item)

                time_value = record[2]
                time_text = time_value.strftime("%Y-%m-%d %H:%M:%S") if time_value else "N/A"
                time_item = QTableWidgetItem(time_text)
                time_item.setData(Qt.UserRole, time_value if time_value else "")
                self.history_table.setItem(row_num, 2, time_item)

                recorded_item = QTableWidgetItem(record[3])
                self.history_table.setItem(row_num, 3, recorded_item)

            self.history_table.setSortingEnabled(True)
            cur.close()
            conn.close()

        except psycopg2.Error as e:
            QMessageBox.critical(self, "Database Error", f"Database error occurred:\n{e}")
            print(f"Database error: {e}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"An unexpected error occurred:\n{e}")
            print(f"Error: {e}")

    def open(self):
        self.show()

