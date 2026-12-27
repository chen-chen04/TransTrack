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
from datetime import datetime, timedelta
import psycopg2
import sys, os, psycopg2
from dotenv import load_dotenv
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

load_dotenv()

from datetime import datetime, date
from decimal import Decimal
import calendar


class NetEarningsLineChart(FigureCanvas):
    def __init__(self, parent=None, dashboard=None):
        self.fig = Figure(figsize=(8, 4), dpi=100, facecolor='white')
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.dashboard = dashboard
        self.setup_chart_style()
        self.plot_net_earnings_chart()

    def setup_chart_style(self):
        """Setup modern chart styling"""
        # Set the figure and axes background
        self.fig.patch.set_facecolor('white')
        self.ax.set_facecolor('#fafafa')

        # Remove top and right spines for cleaner look
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)
        self.ax.spines['left'].set_color('#e0e0e0')
        self.ax.spines['bottom'].set_color('#e0e0e0')

        # Grid styling
        self.ax.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
        self.ax.set_axisbelow(True)

    def get_monthly_net_earnings(self, year=None):
        """Calculate net earnings for each month of the specified year"""
        if not self.dashboard or not self.dashboard.connection:
            return [0] * 12

        if year is None:
            year = datetime.now().year

        monthly_earnings = []

        try:
            cursor = self.dashboard.connection.cursor()

            for month in range(1, 13):
                # Get total remittance for the month
                remittance_query = """
                    SELECT COALESCE(SUM(total_remittance), 0) as total_remittance
                    FROM remittance 
                    WHERE EXTRACT(YEAR FROM unit_time_in) = %s 
                    AND EXTRACT(MONTH FROM unit_time_in) = %s
                """
                cursor.execute(remittance_query, (year, month))
                total_remittance = cursor.fetchone()[0] or 0

                # Get total tire payments for the month
                tire_payments_query = """
                    SELECT COALESCE(SUM(payment_amount), 0) as total_tire_payments
                    FROM tire_payment 
                    WHERE EXTRACT(YEAR FROM payment_date) = %s 
                    AND EXTRACT(MONTH FROM payment_date) = %s
                """
                cursor.execute(tire_payments_query, (year, month))
                total_tire_payments = cursor.fetchone()[0] or 0

                # Get total product assignments (expenses) for the month
                expenses_query = """
                    SELECT COALESCE(SUM(total_amount), 0) as total_expenses
                    FROM product_assignment 
                    WHERE EXTRACT(YEAR FROM assignment_date) = %s 
                    AND EXTRACT(MONTH FROM assignment_date) = %s
                """
                cursor.execute(expenses_query, (year, month))
                total_expenses = cursor.fetchone()[0] or 0

                # Calculate net earnings: remittance + tire_payments - expenses
                net_earnings = float(total_remittance) + float(total_tire_payments) - float(total_expenses)
                monthly_earnings.append(max(0, net_earnings))  # Ensure non-negative

            cursor.close()
            return monthly_earnings

        except Exception as e:
            print(f"Error calculating monthly net earnings: {e}")
            return [0] * 12

    def plot_net_earnings_chart(self):
        """Plot the net earnings line chart"""
        # Clear the previous plot
        self.ax.clear()
        self.setup_chart_style()

        # Get current year data
        current_year = datetime.now().year
        monthly_data = self.get_monthly_net_earnings(current_year)

        # Month labels
        months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

        # Create x-axis positions
        x_positions = list(range(len(months)))

        # Plot the line with modern styling
        line = self.ax.plot(
            x_positions,
            monthly_data,
            linewidth=3,
            color='#4CAF50',  # Modern green color
            marker='o',
            markersize=8,
            markerfacecolor='#4CAF50',
            markeredgecolor='white',
            markeredgewidth=2,
            alpha=0.9
        )[0]

        # Add subtle area fill under the line
        self.ax.fill_between(
            x_positions,
            monthly_data,
            alpha=0.1,
            color='#4CAF50',
            interpolate=True
        )

        # Customize axes
        self.ax.set_xlim(-0.5, 11.5)
        self.ax.set_ylim(0, 100000)  # Set max to 100k, adjust as needed

        # Set y-axis ticks (0 to 100k in 10k increments)
        y_ticks = list(range(0, 110000, 10000))
        y_labels = [f'{int(y / 1000)}k' if y > 0 else '0' for y in y_ticks]
        self.ax.set_yticks(y_ticks)
        self.ax.set_yticklabels(y_labels)

        # Set x-axis
        self.ax.set_xticks(x_positions)
        self.ax.set_xticklabels(months)

        # Labels and title
        self.ax.set_title(f'Net Earnings by Month ({current_year})',
                          fontsize=16, fontweight='bold', color='#333', pad=20)
        self.ax.set_xlabel('Month', fontsize=12, color='#666')
        self.ax.set_ylabel('Net Earnings (₱)', fontsize=12, color='#666')

        # Style the tick labels
        self.ax.tick_params(axis='both', colors='#666', labelsize=10)

        # Add value labels on data points for better readability
        for i, value in enumerate(monthly_data):
            if value > 0:  # Only show labels for non-zero values
                self.ax.annotate(
                    f'₱{value / 1000:.0f}k',
                    (i, value),
                    textcoords="offset points",
                    xytext=(0, 10),
                    ha='center',
                    fontsize=9,
                    color='#333',
                    alpha=0.8
                )

        # Tight layout to prevent clipping
        self.fig.tight_layout()
        self.draw()

    def update_chart(self):
        """Update the chart with new data"""
        self.plot_net_earnings_chart()


# Replace your existing create_line_graph_widget method with this:
def create_line_graph_widget(self):
    """Create the line graph widget (Widget 2) - Net Earnings Chart"""
    line_graph = QWidget()
    line_graph.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 12px; padding: 15px;")
    line_graph_layout = QVBoxLayout(line_graph)

    # Create the net earnings chart
    self.net_earnings_chart = NetEarningsLineChart(parent=line_graph, dashboard=self)
    line_graph_layout.addWidget(self.net_earnings_chart)

    return line_graph


# Add this method to your GridWindow class to update the line chart
def update_net_earnings_chart(self):
    """Update the net earnings line chart"""
    if hasattr(self, 'net_earnings_chart') and self.net_earnings_chart:
        self.net_earnings_chart.update_chart()


# Also add this to your __init__ method after the existing update calls:
# self.update_net_earnings_chart()  # Initial load for net earnings chart

class UnitsDonutChart(FigureCanvas):
    def __init__(self, parent=None, dashboard=None):
        self.fig = Figure(figsize=(4, 4), dpi=100, facecolor='white')
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.dashboard = dashboard
        self.wedges = []
        self.plot_donut_chart()
        self.mpl_connect("button_press_event", self.on_click)

    # def plot_donut_chart(self):
    #     """Plot the donut chart for units status"""
    #     # Clear the previous plot
    #     self.ax.clear()

    #     # Get data from dashboard
    #     if self.dashboard:
    #         units_data = self.dashboard.get_units_status_data()
    #         self.labels = ['In Use', 'Idle', 'Under Maintenance']
    #         self.sizes = [
    #             units_data['in_use'],
    #             units_data['idle'],
    #             units_data['under_maintenance']
    #         ]
    #     else:
    #         # Default data for testing
    #         self.labels = ['In Use', 'Idle', 'Under Maintenance']
    #         self.sizes = [0, 0, 0]

    #     # Modern color palette
    #     self.colors = ['#4CAF50', '#F44336', '#FF9800']  # Green, Orange, Red

    #     self.total = sum(self.sizes)

    #     if self.total == 0:
    #         # Show empty state
    #         self.ax.text(0, 0, 'No Units\nAvailable', ha='center', va='center',
    #                      fontsize=14, weight='bold', color='#666')
    #         self.ax.set_xlim(-1, 1)
    #         self.ax.set_ylim(-1, 1)
    #     else:
    #         # Create donut chart
    #         wedges, texts = self.ax.pie(
    #             self.sizes,
    #             labels=None,
    #             colors=self.colors,
    #             startangle=90,
    #             wedgeprops=dict(width=0.4, edgecolor='white', linewidth=2)
    #         )

    #         # Add center label with total
    #         self.ax.text(0, 0, f'Total Units\n{self.total}', ha='center', va='center',
    #                      fontsize=12, weight='bold', color='#333')

    #         # Create custom legend with counts
    #         legend_labels = [f'{label}\n{count}' for label, count in zip(self.labels, self.sizes)]
    #         self.ax.legend(wedges, legend_labels, title="Unit Status",
    #                        loc="center", bbox_to_anchor=(1.3, 0.5),
    #                        frameon=False, fontsize=10)

    #         self.wedges = wedges

    #     # Remove axes and make it clean
    #     self.ax.set_aspect('equal')
    #     self.fig.patch.set_facecolor('white')
    #     self.ax.axis('off')

    #     # Adjust layout to prevent clipping
    #     self.fig.tight_layout()
    #     self.draw()

    def plot_donut_chart(self):
        """Plot the donut chart for units status"""
        self.ax.clear()

        # Get data
        if self.dashboard:
            units_data = self.dashboard.get_units_status_data()
            self.labels = ['In Use', 'Idle', 'Under Maintenance']
            self.sizes = [
                units_data['in_use'],
                units_data['idle'],
                units_data['under_maintenance']
            ]
        else:
            self.labels = ['In Use', 'Idle', 'Under Maintenance']
            self.sizes = [0, 0, 0]

        self.colors = ['#4CAF50', '#F44336', '#FF9800']
        self.total = sum(self.sizes)

        if self.total == 0:
            self.ax.text(0, 0, 'No Units\nAvailable', ha='center', va='center',
                         fontsize=14, weight='bold', color='#666')
            self.ax.set_xlim(-1, 1)
            self.ax.set_ylim(-1, 1)
        else:
            wedges, _ = self.ax.pie(
                self.sizes,
                labels=None,
                colors=self.colors,
                startangle=90,
                wedgeprops=dict(width=0.4, edgecolor='white', linewidth=2),
                radius=1.2  # make donut bigger within canvas
            )

            self.ax.text(0, 0, f'Total Units\n{self.total}', ha='center', va='center',
                         fontsize=13, weight='bold', color='#333')

            legend_labels = [f'{label} ({count})' for label, count in zip(self.labels, self.sizes)]
            self.ax.legend(
                wedges,
                legend_labels,
                title=None,
                loc='lower center',
                bbox_to_anchor=(0.5, -0.15),
                ncol=3,  # make legend horizontal
                frameon=False,
                fontsize=9
            )

            self.wedges = wedges

        self.ax.set_aspect('equal')
        self.fig.patch.set_facecolor('white')
        self.ax.axis('off')
        self.fig.subplots_adjust(top=1, bottom=0.25)  # add space for bottom legend
        self.draw()

    def on_click(self, event):
        """Handle click events on chart segments"""
        if event.inaxes != self.ax or not self.wedges:
            return

        for i, wedge in enumerate(self.wedges):
            if wedge.contains_point([event.x, event.y]):
                label = self.labels[i]
                count = self.sizes[i]
                percentage = (count / self.total * 100) if self.total > 0 else 0

                # Show tooltip or update info somewhere
                print(f"Clicked: {label} - {count} units ({percentage:.1f}%)")
                break

    def update_chart(self):
        """Update the chart with new data"""
        self.plot_donut_chart()


class GridWindow(QWidget):
    def __init__(self, admin_id):
        super().__init__()
        self.admin_id = admin_id
        self.connection = None  # Initialize connection as None
        self.setWindowTitle("Updated QGridLayout Layout")
        self.resize(800, 600)
        self.setup_database_connection()  # Setup connection first
        self.initUI()
        self.connect_signals()
        self.load_admin_info()  # Load admin name
        self.update_financial_data()  # Initial load
        self.update_card_data()  # Initial load for cards
        self.update_units_chart()  # Initial load for units chart
        self.update_net_earnings_chart()

    def setup_database_connection(self):
        """Setup database connection"""
        try:
            self.connection = psycopg2.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                database=os.getenv('DB_NAME', 'your_database'),
                user=os.getenv('DB_USER', 'your_user'),
                password=os.getenv('DB_PASSWORD', 'your_password'),
                port=os.getenv('DB_PORT', '5432')
            )
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to connect to database: {str(e)}")
            self.connection = None

    def connect_signals(self):
        """Connect date picker signals to update functions"""
        self.net_date_picker.dateChanged.connect(self.update_financial_data)
        self.card_date_picker.dateChanged.connect(self.update_card_data)
        self.card_date_picker.dateChanged.connect(self.update_units_chart)

    def get_units_status_data(self):
        """Get units status data for the donut chart"""
        if not self.connection:
            return {'in_use': 0, 'idle': 0, 'under_maintenance': 0}

        # Check if card_date_picker exists, otherwise use current date
        if hasattr(self, 'card_date_picker'):
            selected_date = self.card_date_picker.date().toPyDate()
        else:
            from datetime import date
            selected_date = date.today()

        try:
            cursor = self.connection.cursor()

            # Get all units
            cursor.execute("SELECT COUNT(*) FROM unit")
            total_units = cursor.fetchone()[0] or 0

            # Get units in use (have attendance on selected date)
            cursor.execute("""
                SELECT COUNT(DISTINCT unit_id) 
                FROM attendance 
                WHERE DATE(time_in) = %s
            """, (selected_date,))
            in_use = cursor.fetchone()[0] or 0

            # Get units under maintenance
            cursor.execute("""
                SELECT COUNT(*) 
                FROM unit 
                WHERE LOWER(unit_status) LIKE '%maintenance%'
            """)
            under_maintenance = cursor.fetchone()[0] or 0

            # Calculate idle units (total - in_use - under_maintenance)
            idle = max(0, total_units - in_use - under_maintenance)

            cursor.close()

            return {
                'in_use': in_use,
                'idle': idle,
                'under_maintenance': under_maintenance
            }

        except Exception as e:
            print(f"Error getting units status data: {e}")
            return {'in_use': 0, 'idle': 0, 'under_maintenance': 0}

    def update_units_chart(self):
        """Update the units donut chart"""
        if hasattr(self, 'units_chart') and self.units_chart:
            self.units_chart.update_chart()

    def load_admin_info(self):
        """Load admin information from database"""
        if not self.connection:
            return

        try:
            cursor = self.connection.cursor()
            query = """
                SELECT admin_fname, admin_lname
                FROM admin 
                WHERE admin_id = %s
            """
            cursor.execute(query, (self.admin_id,))
            result = cursor.fetchone()
            cursor.close()

            if result:
                first_name, last_name = result
                self.greeting.setText(f"{first_name}!")
            else:
                self.greeting.setText("Admin")

        except Exception as e:
            print(f"Error loading admin info: {e}")
            self.greeting.setText("Admin")

    def get_units_in_use_count(self, selected_date):
        """Get count of units that have time_in on the selected date"""
        if not self.connection:
            return 0

        try:
            cursor = self.connection.cursor()
            query = """
                SELECT COUNT(DISTINCT unit_id) as unit_count
                FROM attendance 
                WHERE DATE(time_in) = %s
            """
            cursor.execute(query, (selected_date,))
            result = cursor.fetchone()
            cursor.close()
            return result[0] if result and result[0] else 0
        except Exception as e:
            print(f"Error getting units in use count: {e}")
            return 0

    def get_daily_remittance_total(self, selected_date):
        """Get total remittance for the selected date"""
        if not self.connection:
            return Decimal('0.00')

        try:
            cursor = self.connection.cursor()
            query = """
                SELECT COALESCE(SUM(total_remittance), 0) as total_remittance
                FROM remittance 
                WHERE DATE(unit_time_in) = %s
            """
            cursor.execute(query, (selected_date,))
            result = cursor.fetchone()
            cursor.close()
            return Decimal(str(result[0])) if result and result[0] else Decimal('0.00')
        except Exception as e:
            print(f"Error getting daily remittance: {e}")
            return Decimal('0.00')

    def create_arrow_svg(self, is_up=True, color="green"):
        """Create SVG arrow icon"""
        if is_up:
            svg_content = f'''
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M7 14L12 9L17 14" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            '''
        else:
            svg_content = f'''
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M7 10L12 15L17 10" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            '''
        return svg_content

    def calculate_percentage_change(self, current, previous):
        """Calculate percentage change between current and previous values"""
        if previous == 0:
            return 100.0 if current > 0 else 0.0

        change = ((current - previous) / previous) * 100
        return change

    def update_card_data(self):
        """Update card data based on selected date"""
        selected_date = self.card_date_picker.date().toPyDate()
        yesterday = selected_date - timedelta(days=1)

        # Update card date display
        self.card_date.setText(selected_date.strftime("%B %d, %Y"))

        # Get units in use data
        current_units = self.get_units_in_use_count(selected_date)
        yesterday_units = self.get_units_in_use_count(yesterday)

        # Update units in use display
        self.units_in_use_number.setText(str(current_units))

        # Calculate percentage change for units
        units_change = self.calculate_percentage_change(current_units, yesterday_units)
        is_units_up = current_units >= yesterday_units
        units_color = "green" if is_units_up else "red"

        # Create arrow text for units
        arrow_direction = "↑" if is_units_up else "↓"
        units_arrow_text = f"{arrow_direction} {abs(units_change):.1f}% from yesterday"
        self.units_in_use_arrow.setText(units_arrow_text)
        self.units_in_use_arrow.setStyleSheet(f"color: {units_color}; font-size: 10px;")

        # Get remittance data
        current_remittance = self.get_daily_remittance_total(selected_date)
        yesterday_remittance = self.get_daily_remittance_total(yesterday)

        # Update remittance display
        self.daily_remittance_worth.setText(f"₱{float(current_remittance):.2f}")

        # Calculate percentage change for remittance
        remittance_change = self.calculate_percentage_change(
            float(current_remittance),
            float(yesterday_remittance)
        )
        is_remittance_up = current_remittance >= yesterday_remittance
        remittance_color = "green" if is_remittance_up else "red"

        # Create arrow text for remittance
        arrow_direction = "↑" if is_remittance_up else "↓"
        remittance_arrow_text = f"{arrow_direction} {abs(remittance_change):.1f}% from yesterday"
        self.daily_remittance_arrow.setText(remittance_arrow_text)
        self.daily_remittance_arrow.setStyleSheet(f"color: {remittance_color}; font-size: 10px;")

        # Debug output
        print(f"Card data updated for {selected_date}")
        print(f"Units in use: {current_units} (yesterday: {yesterday_units})")
        print(f"Daily remittance: ₱{float(current_remittance):.2f} (yesterday: ₱{float(yesterday_remittance):.2f})")

    def get_total_remittance(self, selected_date):
        """Get total remittance for the selected date"""
        if not self.connection:
            return Decimal('0.00')

        try:
            cursor = self.connection.cursor()
            query = """
                SELECT COALESCE(SUM(total_remittance), 0) as total_remittance
                FROM remittance 
                WHERE DATE(unit_time_in) = %s
            """
            cursor.execute(query, (selected_date,))
            result = cursor.fetchone()
            cursor.close()
            return Decimal(str(result[0])) if result and result[0] else Decimal('0.00')
        except Exception as e:
            print(f"Error getting remittance: {e}")
            return Decimal('0.00')

    def get_product_assignments(self, selected_date):
        """Get product assignments (stock out) for the selected date"""
        if not self.connection:
            return []

        try:
            cursor = self.connection.cursor()
            query = """
                SELECT 
                    p.product_name as description,
                    pa.quantity,
                    pa.price_at_assignment,
                    pa.total_amount,
                    pa.product_assignment_id
                FROM product_assignment pa
                LEFT JOIN product p ON pa.product_id = p.product_id
                WHERE DATE(pa.assignment_date) = %s
                ORDER BY pa.assignment_date DESC
            """
            cursor.execute(query, (selected_date,))
            results = cursor.fetchall()
            cursor.close()
            return results
        except Exception as e:
            print(f"Error getting product assignments: {e}")
            # If products table doesn't exist or has different structure, use fallback
            try:
                cursor = self.connection.cursor()
                query = """
                    SELECT 
                        CONCAT('Product ID: ', pa.product_id) as description,
                        pa.quantity,
                        pa.price_at_assignment,
                        pa.total_amount,
                        pa.product_assignment_id
                    FROM product_assignment pa
                    WHERE DATE(pa.assignment_date) = %s
                    ORDER BY pa.assignment_date DESC
                """
                cursor.execute(query, (selected_date,))
                results = cursor.fetchall()
                cursor.close()
                return results
            except Exception as e2:
                print(f"Error with fallback query: {e2}")
                return []

    def populate_expenses_table(self, assignments):
        """Populate the expenses table with product assignments"""
        self.expenses_table.setRowCount(len(assignments))

        for row, assignment in enumerate(assignments):
            description, quantity, price, total, assignment_id = assignment

            # Description
            desc_item = QTableWidgetItem(str(description) if description else "Unknown Product")
            self.expenses_table.setItem(row, 0, desc_item)

            # Quantity
            qty_item = QTableWidgetItem(str(quantity))
            self.expenses_table.setItem(row, 1, qty_item)

            # Price
            price_item = QTableWidgetItem(f"₱{float(price):.2f}")
            self.expenses_table.setItem(row, 2, price_item)

            # Total Price
            total_item = QTableWidgetItem(f"₱{float(total):.2f}")
            self.expenses_table.setItem(row, 3, total_item)

    def calculate_total_expenses(self, assignments):
        """Calculate total expenses from assignments"""
        total = Decimal('0.00')
        for assignment in assignments:
            total += Decimal(str(assignment[3]))  # total_amount is at index 3
        return total

    def calculate_net_earnings(self, total_remittance, total_expenses):
        """Calculate net earnings (remittance - expenses)"""
        return total_remittance - total_expenses

    def update_financial_data(self):
        """Update all financial data based on selected date"""
        selected_date = self.net_date_picker.date().toPyDate()

        # Get total remittance
        total_remittance = self.get_total_remittance(selected_date)
        self.total_remittance.setText(f"Total Remittance: ₱{float(total_remittance):.2f}")

        # Get product assignments (expenses)
        assignments = self.get_product_assignments(selected_date)
        self.populate_expenses_table(assignments)

        # Calculate total expenses
        total_expenses = self.calculate_total_expenses(assignments)
        self.total_expenses.setText(f"Total Expenses: ₱{float(total_expenses):.2f}")

        # Calculate net earnings
        net_earnings = self.calculate_net_earnings(total_remittance, total_expenses)
        self.net_earnings.setText(f"Net Earnings: ₱{float(net_earnings):.2f}")

        # Update status
        print(f"Financial data updated for {selected_date}")
        print(f"Remittance: ₱{float(total_remittance):.2f}")
        print(f"Expenses: ₱{float(total_expenses):.2f}")
        print(f"Net Earnings: ₱{float(net_earnings):.2f}")

    # def create_cards_widget(self):
    #     """Create the cards widget (Widget 1)"""
    #     cards = QWidget()
    #     cards.setObjectName("cards")
    #     cards.setStyleSheet("""
    #         QWidget#cards {
    #             background-color: white;
    #             border-radius: 12px;
    #         }
    #     """)
    #     self.greeting1 = QLabel("Welcome Back")
    #     self.greeting = QLabel()
    #     self.greeting1.setStyleSheet("font-weight: bold; font-size: 20px; font-family: 'Poppins'; color: #384957;")
    #     self.greeting.setStyleSheet("font-weight: bold; font-size: 20px; font-family: 'Poppins'; color: #384957;")

    #     self.card_date_picker = QDateEdit()
    #     self.card_date_picker.setCalendarPopup(True)
    #     self.card_date_picker.setDate(QDate.currentDate())
    #     self.card_date_picker.setDisplayFormat("yyyy-MM-dd")
    #     # self.card_date_picker.setStyleSheet("font-size: 11px; font-family: 'Poppins'; color: white; border: 1px solid;")

    #     self.card_date = QLabel()
    #     self.card_date.setStyleSheet("font-size: 12px; color: gray;")

    #     horizontal_card = QHBoxLayout()

    #     units_in_use = QWidget()
    #     units_in_use.setStyleSheet("background-color: white; border-radius: 8px; padding: 10px;")
    #     vertical = QVBoxLayout(units_in_use)
    #     units_in_use_label = QLabel("Units In Use")
    #     units_in_use_label.setStyleSheet("font-weight: bold; font-size: 12px; color: #666;")

    #     self.units_in_use_number = QLabel("0")
    #     self.units_in_use_number.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")

    #     self.units_in_use_arrow = QLabel("No data")
    #     self.units_in_use_arrow.setStyleSheet("font-size: 10px; color: gray;")

    #     vertical.addWidget(units_in_use_label)
    #     vertical.addWidget(self.units_in_use_number)
    #     vertical.addWidget(self.units_in_use_arrow)

    #     daily_remittance = QWidget()
    #     daily_remittance.setStyleSheet("background-color: white; border-radius: 8px; padding: 10px;")
    #     daily_remittance_vertical = QVBoxLayout(daily_remittance)
    #     daily_remittance_label = QLabel("Daily Remittance")
    #     daily_remittance_label.setStyleSheet("font-weight: bold; font-size: 12px; color: #666;")

    #     self.daily_remittance_worth = QLabel("₱0.00")
    #     self.daily_remittance_worth.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")

    #     self.daily_remittance_arrow = QLabel("No data")
    #     self.daily_remittance_arrow.setStyleSheet("font-size: 10px; color: gray;")

    #     daily_remittance_vertical.addWidget(daily_remittance_label)
    #     daily_remittance_vertical.addWidget(self.daily_remittance_worth)
    #     daily_remittance_vertical.addWidget(self.daily_remittance_arrow)

    #     horizontal_card.setSpacing(10)
    #     horizontal_card.addWidget(units_in_use)
    #     horizontal_card.addWidget(daily_remittance)

    #     card_layout = QVBoxLayout(cards)
    #     card_layout.setSpacing(0)
    #     horizontal = QHBoxLayout()
    #     horizontal.addWidget(self.greeting1)
    #     horizontal.addWidget(self.card_date_picker)

    #     card_layout.addLayout(horizontal)
    #     card_layout.addWidget(self.greeting)
    #     card_layout.addWidget(self.card_date)
    #     card_layout.addLayout(horizontal_card)

    #     return cards

    def create_cards_widget(self):
        """Create the cards widget (Widget 1)"""
        cards = QWidget()
        cards.setObjectName("cards")
        cards.setStyleSheet("""
            QWidget#cards {
                background-color: white;
                border-radius: 12px;
            }
        """)
        self.greeting1 = QLabel("Welcome Back")
        self.greeting = QLabel()
        self.greeting1.setStyleSheet("font-weight: bold; font-size: 20px; font-family: 'Poppins'; color: #384957;")
        self.greeting.setStyleSheet("font-weight: bold; font-size: 20px; font-family: 'Poppins'; color: #384957;")

        self.card_date_picker = QDateEdit()
        self.card_date_picker.setCalendarPopup(True)
        self.card_date_picker.setDate(QDate.currentDate())
        self.card_date_picker.setDisplayFormat("yyyy-MM-dd")

        self.card_date = QLabel()
        self.card_date.setStyleSheet("font-size: 12px; color: gray;")

        horizontal_card = QHBoxLayout()

        # Units in Use Card
        units_in_use = QWidget()
        units_in_use.setObjectName("unitsInUseCard")  # Set object name for styling
        units_in_use.setStyleSheet("""
            QWidget#unitsInUseCard {
                background-color: #e6f2ff;
                border-radius: 8px;
                padding: 10px;
                border: 1px solid #cce0ff;
            }
            QLabel {
                background-color: transparent;
            }
        """)
        vertical = QVBoxLayout(units_in_use)
        units_in_use_label = QLabel("Units In Use")
        units_in_use_label.setStyleSheet("font-weight: bold; font-size: 12px; color: #666;")

        self.units_in_use_number = QLabel("0")
        self.units_in_use_number.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")

        self.units_in_use_arrow = QLabel("No data")
        self.units_in_use_arrow.setStyleSheet("font-size: 10px; color: gray;")

        vertical.addWidget(units_in_use_label)
        vertical.addWidget(self.units_in_use_number)
        vertical.addWidget(self.units_in_use_arrow)

        # Daily Remittance Card
        daily_remittance = QWidget()
        daily_remittance.setObjectName("dailyRemittanceCard")  # Set object name for styling
        daily_remittance.setStyleSheet("""
            QWidget#dailyRemittanceCard {
                background-color: #e6f2ff;
                border-radius: 8px;
                padding: 10px;
                border: 1px solid #cce0ff;
            }
            QLabel {
                background-color: transparent;
            }
        """)
        daily_remittance_vertical = QVBoxLayout(daily_remittance)
        daily_remittance_label = QLabel("Daily Remittance")
        daily_remittance_label.setStyleSheet("font-weight: bold; font-size: 12px; color: #666;")

        self.daily_remittance_worth = QLabel("₱0.00")
        self.daily_remittance_worth.setStyleSheet("font-size: 24px; font-weight: bold; color: #333;")

        self.daily_remittance_arrow = QLabel("No data")
        self.daily_remittance_arrow.setStyleSheet("font-size: 10px; color: gray;")

        daily_remittance_vertical.addWidget(daily_remittance_label)
        daily_remittance_vertical.addWidget(self.daily_remittance_worth)
        daily_remittance_vertical.addWidget(self.daily_remittance_arrow)

        horizontal_card.setSpacing(10)
        horizontal_card.addWidget(units_in_use)
        horizontal_card.addWidget(daily_remittance)

        card_layout = QVBoxLayout(cards)
        card_layout.setSpacing(0)
        horizontal = QHBoxLayout()
        horizontal.addWidget(self.greeting1)
        horizontal.addWidget(self.card_date_picker)

        card_layout.addLayout(horizontal)
        card_layout.addWidget(self.greeting)
        card_layout.addWidget(self.card_date)
        card_layout.addLayout(horizontal_card)

        return cards

    def create_line_graph_widget(self):
        """Create the line graph widget (Widget 2) - Net Earnings Chart"""
        line_graph = QWidget()
        line_graph.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 12px; padding: 15px;")
        line_graph_layout = QVBoxLayout(line_graph)

        # Create the net earnings chart
        self.net_earnings_chart = NetEarningsLineChart(parent=line_graph, dashboard=self)
        line_graph_layout.addWidget(self.net_earnings_chart)

        return line_graph

    # Add this method to your GridWindow class to update the line chart
    def update_net_earnings_chart(self):
        """Update the net earnings line chart"""
        if hasattr(self, 'net_earnings_chart') and self.net_earnings_chart:
            self.net_earnings_chart.update_chart()

    def create_most_used_widget(self):
        """Create the most used widget (Widget 3) - Top 10 Most Assigned Products"""
        most_used = QWidget()
        most_used.setStyleSheet("""
            background-color: white;
            border: 1px solid #ddd;
            border-radius: 12px;
            padding: 15px;
        """)

        layout = QVBoxLayout(most_used)

        # Title label
        title = QLabel("Most Requested Parts")
        title.setStyleSheet("""
            font-weight: bold;
            font-size: 14px;
            color: #333;
            margin-bottom: 10px;
        """)
        layout.addWidget(title)

        # Create a scroll area for the list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border: none;")

        # Container widget for scroll area
        container = QWidget()
        container.setStyleSheet("background-color: transparent;")
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(5)

        # Get top products data
        top_products = self.get_top_products()

        if not top_products:
            # Show empty state if no products
            empty_label = QLabel("No product assignments found")
            empty_label.setStyleSheet("color: #666; font-size: 12px;")
            empty_label.setAlignment(Qt.AlignCenter)
            container_layout.addWidget(empty_label)
        else:
            # Create a card for each top product
            for i, (product_name, total_quantity) in enumerate(top_products, 1):
                product_card = QWidget()
                product_card.setStyleSheet("""
                    background-color: #f8f9fa;
                    border-radius: 8px;
                    padding: 10px;
                """)

                card_layout = QHBoxLayout(product_card)
                card_layout.setContentsMargins(10, 5, 10, 5)

                # Rank badge
                rank_label = QLabel(str(i))
                rank_label.setStyleSheet("""
                    QLabel {
                        background-color: #4CAF50;
                        color: white;
                        font-weight: bold;
                        border-radius: 10px;
                        padding: 2px 8px;
                        min-width: 20px;
                        text-align: center;
                    }
                """)
                rank_label.setAlignment(Qt.AlignCenter)
                rank_label.setFixedSize(24, 24)

                # Product name
                name_label = QLabel(product_name)
                name_label.setStyleSheet("font-weight: bold; color: #333;")
                name_label.setWordWrap(True)

                # Quantity
                qty_label = QLabel(f"{total_quantity} assigned")
                qty_label.setStyleSheet("color: #666; font-size: 12px;")

                # Add widgets to card layout
                card_layout.addWidget(rank_label)
                card_layout.addWidget(name_label, 1)
                card_layout.addWidget(qty_label)

                container_layout.addWidget(product_card)

        # Add stretch to push cards to top
        container_layout.addStretch()

        # Set container to scroll area
        scroll.setWidget(container)
        layout.addWidget(scroll)

        return most_used

    def get_top_products(self, limit=10):
        """Get top products by assignment quantity"""
        if not self.connection:
            return []

        try:
            cursor = self.connection.cursor()
            query = """
                SELECT 
                    p.product_name,
                    SUM(pa.quantity) as total_quantity
                FROM product_assignment pa
                LEFT JOIN product p ON pa.product_id = p.product_id
                GROUP BY p.product_name
                ORDER BY total_quantity DESC
                LIMIT %s
            """
            cursor.execute(query, (limit,))
            results = cursor.fetchall()
            cursor.close()

            # Fallback if product table doesn't exist or join fails
            if not results or any(r[0] is None for r in results):
                cursor = self.connection.cursor()
                query = """
                    SELECT 
                        CONCAT('Product ID: ', pa.product_id),
                        SUM(pa.quantity) as total_quantity
                    FROM product_assignment pa
                    GROUP BY pa.product_id
                    ORDER BY total_quantity DESC
                    LIMIT %s
                """
                cursor.execute(query, (limit,))
                results = cursor.fetchall()
                cursor.close()

            return results

        except Exception as e:
            print(f"Error getting top products: {e}")
            return []

    # def create_net_widget(self):
    #     """Create the net widget (Widget 4)"""
    #     net_widget = QWidget()
    #     net_widget_layout = QVBoxLayout(net_widget)
    #     net_widget.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 12px; padding: 15px;")

    #     # Date picker
    #     self.net_date_picker = QDateEdit()
    #     self.net_date_picker.setCalendarPopup(True)
    #     self.net_date_picker.setDate(QDate.currentDate())
    #     self.net_date_picker.setDisplayFormat("yyyy-MM-dd")

    #     # Financial labels
    #     self.total_remittance = QLabel("Total Remittance: ₱0.00")
    #     self.total_remittance.setStyleSheet("font-weight: bold; font-size: 12px;")

    #     # Add tire payments label
    #     self.tire_payments_label = QLabel("Tire Payments: ₱0.00")
    #     self.tire_payments_label.setStyleSheet("font-weight: bold; font-size: 12px;")

    #     expenses = QLabel("Expenses")
    #     expenses.setStyleSheet("font-weight: bold; font-size: 12px;")

    #     # Expenses table
    #     self.expenses_table = QTableWidget()
    #     self.expenses_table.setColumnCount(4)
    #     self.expenses_table.setHorizontalHeaderLabels([
    #         "Description", "Quantity", "Price", "Total Price"
    #     ])
    #     self.expenses_table.verticalHeader().setDefaultSectionSize(60)
    #     self.expenses_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    #     self.expenses_table.horizontalHeader().setStretchLastSection(True)
    #     self.expenses_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    #     self.expenses_table.verticalHeader().setVisible(False)
    #     self.expenses_table.setSelectionBehavior(QTableWidget.SelectRows)
    #     self.expenses_table.setEditTriggers(QTableWidget.NoEditTriggers)

    #     # Total expenses and net earnings labels
    #     self.total_expenses = QLabel("Total Expenses: ₱0.00")
    #     self.total_expenses.setStyleSheet("font-weight: bold; font-size: 12px;")

    #     self.net_earnings = QLabel("Net Earnings: ₱0.00")
    #     self.net_earnings.setStyleSheet("font-weight: bold; font-size: 12px; color: green;")

    #     # Add widgets to layout
    #     net_widget_layout.addWidget(self.net_date_picker)
    #     net_widget_layout.addWidget(self.total_remittance)
    #     net_widget_layout.addWidget(self.tire_payments_label)  # Add tire payments label
    #     net_widget_layout.addWidget(expenses)
    #     net_widget_layout.addWidget(self.expenses_table)
    #     net_widget_layout.addWidget(self.total_expenses)
    #     net_widget_layout.addWidget(self.net_earnings)

    #     return net_widget

    def create_net_widget(self):
        """Create the net widget (Widget 4)"""
        net_widget = QWidget()
        net_widget_layout = QVBoxLayout(net_widget)
        net_widget_layout.setSpacing(8)  # Smaller gaps between elements
        net_widget_layout.setContentsMargins(20, 20, 20, 20)

        # Modern clean background without borders
        net_widget.setStyleSheet("""
            QWidget {
                background-color: #ffffff;
                font-family: 'Poppins', sans-serif;
            }
        """)

        # Date picker with modern styling
        self.net_date_picker = QDateEdit()
        self.net_date_picker.setCalendarPopup(True)
        self.net_date_picker.setDate(QDate.currentDate())
        self.net_date_picker.setDisplayFormat("yyyy-MM-dd")
        self.net_date_picker.setStyleSheet("""
        QDateEdit {
            font-family: 'Poppins', sans-serif;
            font-size: 13px;
            padding: 8px 12px;
            padding-right: 30px;
            background-color: #f8f9fa;
            border: none;
            border-radius: 8px;
            color: #2c3e50;
        }
        QDateEdit:focus {
            background-color: #e9ecef;
        }
        QDateEdit::drop-down {
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 20px;
            border: none;
            background: transparent;
        }
        QDateEdit::down-arrow {
            image: none;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 6px solid #6c757d;
            width: 0;
            height: 0;
        }
        QDateEdit::down-arrow:hover {
            border-top-color: #495057;
        }
    """)

        # Financial labels with modern typography
        self.total_remittance = QLabel("Total Remittance: ₱0.00")
        self.total_remittance.setStyleSheet("""
            font-family: 'Poppins', sans-serif;
            font-weight: 600;
            font-size: 13px;
            color: #2c3e50;
            margin: 2px 0;
        """)

        self.tire_payments_label = QLabel("Tire Payments: ₱0.00")
        self.tire_payments_label.setStyleSheet("""
            font-family: 'Poppins', sans-serif;
            font-weight: 600;
            font-size: 13px;
            color: #2c3e50;
            margin: 2px 0;
        """)

        expenses = QLabel("Expenses")
        expenses.setStyleSheet("""
            font-family: 'Poppins', sans-serif;
            font-weight: 700;
            font-size: 14px;
            color: #1a202c;
            margin: 8px 0 4px 0;
        """)

        # Modern expenses table with custom scrollbar
        self.expenses_table = QTableWidget()
        self.expenses_table.setColumnCount(4)
        self.expenses_table.setHorizontalHeaderLabels([
            "Description", "Quantity", "Price", "Total Price"
        ])
        self.expenses_table.verticalHeader().setDefaultSectionSize(50)
        self.expenses_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.expenses_table.horizontalHeader().setStretchLastSection(True)
        self.expenses_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.expenses_table.verticalHeader().setVisible(False)
        self.expenses_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.expenses_table.setEditTriggers(QTableWidget.NoEditTriggers)

        # Modern table styling with custom scrollbar
        self.expenses_table.setStyleSheet("""
            QTableWidget {
                font-family: 'Poppins', sans-serif;
                background-color: #ffffff;
                alternate-background-color: #f8f9fa;
                gridline-color: #e9ecef;
                border: none;
                border-radius: 8px;
                selection-background-color: #e3f2fd;
            }

            QTableWidget::item {
                padding: 12px 8px;
                font-size: 12px;
                color: #2c3e50;
                border-bottom: 1px solid #f1f3f4;
            }

            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: #1565c0;
            }

            QHeaderView::section {
                font-family: 'Poppins', sans-serif;
                background-color: #f8f9fa;
                padding: 12px 8px;
                border: none;
                border-bottom: 2px solid #e9ecef;
                font-weight: 600;
                font-size: 12px;
                color: #495057;
                text-align: left;
            }

            QHeaderView::section:first {
                border-radius: 8px 0 0 0;
            }

            QHeaderView::section:last {
                border-radius: 0 8px 0 0;
            }

            /* Custom Scrollbar */
            QScrollBar:vertical {
                background: #f8f9fa;
                width: 8px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical {
                background: #ced4da;
                border-radius: 4px;
                min-height: 20px;
            }

            QScrollBar::handle:vertical:hover {
                background: #adb5bd;
            }

            QScrollBar::handle:vertical:pressed {
                background: #868e96;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }

            QScrollBar:horizontal {
                background: #f8f9fa;
                height: 8px;
                border-radius: 4px;
            }

            QScrollBar::handle:horizontal {
                background: #ced4da;
                border-radius: 4px;
                min-width: 20px;
            }

            QScrollBar::handle:horizontal:hover {
                background: #adb5bd;
            }

            QScrollBar::handle:horizontal:pressed {
                background: #868e96;
            }

            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {
                border: none;
                background: none;
            }
        """)

        # Total expenses and net earnings labels
        self.total_expenses = QLabel("Total Expenses: ₱0.00")
        self.total_expenses.setStyleSheet("""
            font-family: 'Poppins', sans-serif;
            font-weight: 600;
            font-size: 13px;
            color: #2c3e50;
            margin: 2px 0;
        """)

        self.net_earnings = QLabel("Net Earnings: ₱0.00")
        self.net_earnings.setStyleSheet("""
            font-family: 'Poppins', sans-serif;
            font-weight: 700;
            font-size: 14px;
            color: #27ae60;
            margin: 2px 0;
        """)

        # Add widgets to layout with proper spacing
        net_widget_layout.addWidget(self.net_date_picker)
        net_widget_layout.addWidget(self.total_remittance)
        net_widget_layout.addWidget(self.tire_payments_label)
        net_widget_layout.addWidget(expenses)
        net_widget_layout.addWidget(self.expenses_table, 1)  # Give table more space with stretch factor
        net_widget_layout.addWidget(self.total_expenses)
        net_widget_layout.addWidget(self.net_earnings)

        return net_widget

    def create_units_pie_widget(self):
        """Create the units pie widget (Widget 5)"""
        units_pie = QWidget()
        units_pie.setStyleSheet("background-color: white; border: 1px solid #ddd; border-radius: 12px; padding: 15px;")
        units_pie_layout = QVBoxLayout(units_pie)

        units_label = QLabel("Units Status")
        units_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #333; margin-bottom: 10px;")
        units_pie_layout.addWidget(units_label)

        # Create the donut chart
        self.units_chart = UnitsDonutChart(parent=units_pie, dashboard=self)
        units_pie_layout.addWidget(self.units_chart)

        return units_pie

    def initUI(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(20)
        # Header layout
        # header_layout = QHBoxLayout()
        # header_layout.setSpacing(10)

        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)
        top_widget = QWidget()
        top_widget.setGraphicsEffect(self.create_shadow())
        top_widget.setLayout(top_layout)
        top_layout.setContentsMargins(20, 20, 20, 20)  # Left, Top, Right, Bottom
        top_widget.setStyleSheet("background-color: white;")
        top_widget.setGraphicsEffect(self.create_shadow())

        dashboard_label = QLabel("Dashboard")
        dashboard_label.setStyleSheet("font-size: 20px; font-weight: bold; font-family: 'Poppins'; color: #384957;")

        logo_label = QLabel()
        logo_label.setPixmap(QPixmap("Images/logo.png"))
        top_layout.addWidget(dashboard_label)
        top_layout.addStretch()
        top_layout.addWidget(logo_label)

        main_layout.addWidget(top_widget)

        layout = QGridLayout()
        layout.setContentsMargins(30, 0, 30, 30)
        layout.setSpacing(20)
        main_layout.addLayout(layout)

        # Create widgets using the same logic as dashboard.py
        widget1 = self.create_cards_widget()  # Cards widget
        widget2 = self.create_line_graph_widget()  # Line graph widget
        widget3 = self.create_most_used_widget()  # Most used widget
        widget4 = self.create_net_widget()  # Net widget
        widget5 = self.create_units_pie_widget()  # Units pie widget

        # Updated widgets with correct row, col, rowspan, colspan
        layout.addWidget(widget1, 0, 0, 4, 4)  # 0–4 col, 0–4 row
        layout.addWidget(widget2, 0, 4, 4, 4)  # 4–8 col, 0–4 row
        layout.addWidget(widget3, 0, 8, 5, 2)

        layout.addWidget(widget4, 4, 0, 6, 8)  # 0–8 col, 4–10 row
        layout.addWidget(widget5, 5, 8, 5, 2)

        self.setObjectName("mainDashboard")
        self.setLayout(main_layout)
        self.setStyleSheet("""
            QWidget#mainDashboard {
                background-color: #f0f4f8;
            }
        """)

    def create_shadow(self, blur_radius=20, x_offset=2, y_offset=5, color=QColor(220, 220, 220, 255)):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        return shadow

    def closeEvent(self, event):
        """Clean up database connection when closing"""
        if hasattr(self, 'connection') and self.connection:
            self.connection.close()
        event.accept()

    def get_tire_payments(self, selected_date):
        """Get tire payments for the selected date"""
        if not self.connection:
            return Decimal('0.00')

        try:
            cursor = self.connection.cursor()
            query = """
                SELECT COALESCE(SUM(payment_amount), 0) as total_tire_payments
                FROM tire_payment 
                WHERE DATE(payment_date) = %s
            """
            cursor.execute(query, (selected_date,))
            result = cursor.fetchone()
            cursor.close()
            return Decimal(str(result[0])) if result and result[0] else Decimal('0.00')
        except Exception as e:
            print(f"Error getting tire payments: {e}")
            return Decimal('0.00')

    def update_financial_data(self):
        """Update all financial data based on selected date"""
        selected_date = self.net_date_picker.date().toPyDate()

        # Get total remittance
        total_remittance = self.get_total_remittance(selected_date)
        self.total_remittance.setText(f"Total Remittance: ₱{float(total_remittance):.2f}")

        # Get tire payments
        total_tire_payments = self.get_tire_payments(selected_date)
        self.tire_payments_label.setText(f"Tire Payments: ₱{float(total_tire_payments):.2f}")

        # Get product assignments (expenses)
        assignments = self.get_product_assignments(selected_date)
        self.populate_expenses_table(assignments)

        # Calculate total expenses
        total_expenses = self.calculate_total_expenses(assignments)
        self.total_expenses.setText(f"Total Expenses: ₱{float(total_expenses):.2f}")

        # Calculate net earnings (remittance + tire_payments - expenses)
        net_earnings = total_remittance + total_tire_payments - total_expenses
        self.net_earnings.setText(f"Net Earnings: ₱{float(net_earnings):.2f}")

        # Update status
        print(f"Financial data updated for {selected_date}")
        print(f"Remittance: ₱{float(total_remittance):.2f}")
        print(f"Tire Payments: ₱{float(total_tire_payments):.2f}")
        print(f"Expenses: ₱{float(total_expenses):.2f}")
        print(f"Net Earnings: ₱{float(net_earnings):.2f}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = GridWindow(10)  # Pass admin_id parameter
    win.show()
    sys.exit(app.exec_())