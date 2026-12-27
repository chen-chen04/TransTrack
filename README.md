# TransTrack | Fleet & Remittance Management System

**TransTrack** is a desktop-based fleet and remittance management system developed to help manage transportation operations, including vehicle records, driver information, unit assignments, attendance, inventory, and financial transactions.

The system aims to organize daily fleet operations and make transportation management more efficient through a centralized desktop application.

## Features

- **Dashboard** - Provides an overview of fleet operations.
- **Driver Management** - Manages driver information and records.
- **Unit Management** - Handles vehicle records and unit information.
- **Unit Assignments** - Manages driver and vehicle assignments.
- **Attendance Management** - Records and monitors driver attendance.
- **Inventory Management** - Tracks inventory and related transactions.
- **Remittance Management** - Handles remittance records and transactions.
- **Tire Management** - Manages tire requests, replenishment, and records.
- **Unit Expenses** - Records and monitors vehicle-related expenses.
- **Reports and Invoices** - Generates reports and PDF documents.

## Technologies Used

- Python
- PyQt5
- PostgreSQL
- psycopg2
- python-dotenv
- FPDF2
- ReportLab
- Matplotlib

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/chen-chen04/TransTrack.git
cd TransTrack
```

### 2. Create a Virtual Environment

```bash
py -3.12 -m venv .venv
```

Activate the environment:

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root directory using `.env.example` as your reference.

Configure your PostgreSQL database credentials:

```env
DB_NAME=TRANSTRACK_DB
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432
```

### 5. Set Up the Database

Make sure PostgreSQL is installed and running.

Create or restore the required database and execute the provided SQL setup script in the `SQL` folder.

### 6. Run the Application

```bash
python Login_Page.py
```

## Project Structure

```text
TransTrack/
│
├── Images/              # Application images and icons
├── SQL/                 # Database SQL scripts
├── Login_Page.py        # Application entry point
├── Register_Page.py     # Registration interface
├── main_window.py       # Main application window
├── requirements.txt     # Python dependencies
├── .env.example         # Environment configuration template
└── README.md            # Project documentation
```

## Database

TransTrack uses PostgreSQL as its database management system. Database connection settings are configured through environment variables stored in a local `.env` file.

## Developer

Developed as a group project using Python, PyQt5, and PostgreSQL.

---

**TransTrack | Fleet & Remittance Management System**
