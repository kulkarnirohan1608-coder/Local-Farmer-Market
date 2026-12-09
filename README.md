# Local Farmer Market Information System (LFMIS)
**Prepared for Google Anti-Gravity & Local Flask + MySQL Execution**

## Project Overview
The **Local Farmer Market Information System** is a community-focused agricultural marketplace connecting smallholder farmers directly with local consumers in Haliyal and surrounding villages. It eliminates middleman commission cuts, provides real-time harvest stock visibility, displays daily APMC market benchmark prices, and enables instant one-tap phone calling and WhatsApp messaging.

### Academic Credits
- **Institution:** KLS Vishwanathrao Deshpande Institute of Technology (KLS VDIT), Haliyal – 581329
- **Department:** Computer Science and Engineering (AI & ML)
- **Team Members:** Apoorva V A, Harshita K, Pavanraj M R, Prathmesh R P
- **Project Guide:** Prof. Kanchan K

---

## Package Contents
```text
Local_Farmer_Market_Information_System_AntiGravity/
├── ANTI_GRAVITY_BUILD_PROMPT.md       # Complete master specification for Google Anti-Gravity
├── README.md                          # Setup, architecture, and local run guide
├── docs/
│   ├── ARCHITECTURE_AND_WORKFLOWS.md  # System architecture, ER diagram & user workflows
│   └── ASSETS_AND_IMAGES_GUIDE.md     # Folder structure, camera upload & image optimization guide
├── config/
│   └── categories_50_plus.json        # 56 agricultural categories across 9 parent groups
├── database/
│   └── schema_and_seed.sql            # Complete MySQL DDL + 56 categories + sample farmers, products & mandi rates
└── flask_starter/                     # Working starter skeleton ready to expand or run
    ├── requirements.txt
    ├── .env.example
    └── app.py
```

---

## Deploy to Vercel through GitHub

Vercel deployment files are included at the project root: `vercel.json`, `api/index.py`, and `requirements.txt`. Follow `VERCEL_DEPLOYMENT.md` for the complete GitHub-to-Vercel setup and required environment variables. **Important:** Vercel does not host MySQL or provide persistent local upload storage; use a remotely hosted MySQL database and external object storage for production product images. The supplied project is a starter skeleton, so complete the templates and remaining features before production deployment.

## How to Use with Google Anti-Gravity
1. Open **Google Anti-Gravity** and create a new workspace.
2. Upload or paste the contents of `ANTI_GRAVITY_BUILD_PROMPT.md` as your primary build instruction.
3. Attach `database/schema_and_seed.sql` and `config/categories_50_plus.json` as project reference files so Anti-Gravity generates exact matching SQL queries and category dropdowns.
4. Instruct Anti-Gravity to build directly atop `flask_starter/app.py` and verify every route (`/`, `/register`, `/login`, `/buy`, `/sell`, `/farmer/dashboard`, `/market-prices`, `/about`, `/settings`, `/admin`).

---

## How to Run Locally (Step-by-Step)

### Prerequisites
- Python 3.10+
- MySQL Server 8.0+ (or XAMPP / MySQL Workbench)

### Step 1: Set Up the MySQL Database
1. Start your MySQL server and log in:
   ```bash
   mysql -u root -p
   ```
2. Import the schema and sample dataset:
   ```sql
   SOURCE database/schema_and_seed.sql;
   ```
   This creates the database `local_farmer_market`, all 5 tables (`users`, `categories`, `products`, `market_prices`, `orders`), 56 agricultural categories, sample farmer/customer/admin accounts, sample produce listings, and Haliyal/Dharwad APMC prices.

### Step 2: Configure Python Virtual Environment
```bash
cd flask_starter
python -m venv venv

# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Copy `.env.example` to `.env` and update your MySQL credentials:
```env
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=lfmis_haliyal_2026_secret_key
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=local_farmer_market
```

### Step 4: Launch the Application
```bash
python app.py
```
Open your browser to `http://127.0.0.1:5000`.

### Default Seeded Login Credentials
| Role | Mobile Number | Password | Village |
| :--- | :--- | :--- | :--- |
| **Farmer** | `9845011111` | `Farmer@123` | Haliyal |
| **Farmer** | `9845022222` | `Farmer@123` | Dandeli |
| **Customer** | `9845033333` | `Customer@123` | Haliyal Town |
| **Admin** | `9999900000` | `Admin@123` | Haliyal APMC |
