# University Lost & Found Management System

A simple, beginner-friendly web application built with **Python Flask** and **SQLite** for the Software Engineering university course project.

## Features

### Student Features
- Register a new student account and log in/out securely (hashed passwords).
- Report a **Lost** item or **Found** item with optional image upload.
- Browse, search by keyword, and filter items by category, report type, and status.
- View full item details.
- Submit an ownership claim with proof description for open found items.
- Track claim status (`Pending`, `Approved`, `Rejected`) and administrator notes.

### Administrator Features
- Protected Administrator Dashboard with live campus statistics.
- View, filter, update statuses (`Open`, `Claimed`, `Returned`, `Closed`), and delete reported items.
- Review student claims and approve or reject them (approving automatically marks the item as `Returned`).

## Project Structure

```
University-Lost-and-Found/
├── app.py                      # Main Flask application & routes
├── models.py                   # Domain models (User, Student, Administrator, Item, Claim)
├── requirements.txt            # Python dependencies
├── README.md                   # Project setup & run guide
├── database/
│   ├── init_db.py              # Database schema & demo data initializer
│   └── database.db             # SQLite database
├── templates/                  # Jinja2 HTML templates (13 pages + base + 404)
│   └── admin/                  # Admin dashboard, manage items, manage claims
├── static/
│   ├── css/style.css           # Responsive university design system
│   ├── js/main.js              # Alert dismissal & delete confirmations
│   └── uploads/                # Uploaded item images
├── tests/
│   └── test_app.py             # Automated unit & workflow tests
├── UML/
│   ├── UseCase/                # Use Case Diagram (PNG)
│   ├── Class/                  # Class Diagram (PNG)
│   ├── Sequence/               # 5 Sequence Diagrams (PNG)
│   ├── Collaboration/          # 5 Collaboration / Communication Diagrams (PNG)
│   ├── Activity/               # Swimlane Activity Diagram (PNG)
│   ├── DFD/                    # DFD Level 0 & Level 1 (PNG)
│   └── PlantUML_Source/        # Editable .puml source files
├── Documentation/
│   └── University_Lost_and_Found_Documentation.docx
├── Presentation/
│   └── University_Lost_and_Found_Presentation.pptx
└── screenshots/                # Real screenshots captured from the running app
```

## How to Run Locally

1. **Create and activate a virtual environment** (optional if `.venv` already exists):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```powershell
   python app.py
   ```

4. **Open in your browser**:
   Visit `http://127.0.0.1:5000`

## Demo Credentials

- **Student Account:** `student@university.edu` / `student123`
- **Administrator Account:** `admin@university.edu` / `admin123`

## Running Tests

```powershell
python tests/test_app.py
```

## Team Members

- **Yousef Ahmed Abdelkawy** — `24601`
- **Abdelaziz Hassan Eltedawy** — `23070`
- **Basel Tarek Aboelkhair** — `24039`
- **Mohamed Hassan Gohar** — `23215`
- **Maher Adel Khamis** — `22141`
