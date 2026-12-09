# GOOGLE ANTI-GRAVITY MASTER BUILD PROMPT
# Project: Local Farmer Market Information System (LFMIS)
# Institution: KLS Vishwanathrao Deshpande Institute of Technology (KLS VDIT), Haliyal – 581329
# Team: Apoorva V A, Harshita K, Pavanraj M R, Prathmesh R P | Guide: Prof. Kanchan K

Build a complete, production-ready, mobile-first full-stack web application titled **"Local Farmer Market Information System"** using **Python (Flask)** for the backend, **MySQL** (`mysql-connector-python` / `PyMySQL`) for the relational database, and **HTML5, CSS3, Bootstrap 5, and Vanilla JavaScript** for the frontend.

## 1. VISUAL THEME & RURAL ACCESSIBILITY DESIGN
- **Color Palette**:
  - Primary Forest Green: `#2E7D32`
  - Fresh Leaf Green: `#4CAF50`
  - Soft Light Cream Background: `#FAF8F1`
  - Pure White Cards/Containers: `#FFFFFF`
  - High-Contrast Dark Charcoal Text: `#1B261D`
  - Warm Harvest Accent (Highlights/Badges): `#F59E0B`
- **Rural Farmer UX Rules**:
  - Minimum touch target size of `48px x 48px` for all buttons and inputs.
  - Large, legible typography (`16px` base body, clear category icons + English/Kannada-friendly labels).
  - Low-bandwidth optimization: compress/resize uploaded images on the server using `Pillow` (max width `1000px`, JPEG quality `82%`) so pages load fast on rural mobile networks.
  - Sticky bottom mobile navigation bar for quick one-thumb access to Home, Buy, Sell, Market Prices, and Dashboard.

## 2. USER ROLES & AUTHENTICATION (NO FAKE AUTH)
- **Three Roles**: `farmer`, `customer`, `admin` (default Admin seeded in SQL).
- **Security**:
  - Password hashing with `werkzeug.security.generate_password_hash` and `check_password_hash`.
  - Session-based login with `@login_required` and `@role_required('farmer')` / `@role_required('admin')` decorators.
  - CSRF protection and strict server-side input validation (phone number 10-digit regex, positive numeric price/quantity checks, allowed image MIME/extension whitelist: `.jpg`, `.jpeg`, `.png`, `.webp`).

## 3. REQUIRED PAGES & ROUTES
1. **`/` (Home)**: Hero banner highlighting zero-commission direct farm-to-home trade around Haliyal/Uttara Kannada, quick category grid (Grains, Vegetables, Fruits, Flowers, Dry Fruits, Spices, Dairy & Honey, Pulses, Seeds & Saplings), live featured produce, and today's top mandi rates ticker.
2. **`/register` (Registration)**: Role selector cards (Farmer vs. Customer), Full Name, Mobile Number (10 digits), Password, Village/Town (e.g., Haliyal, Dandeli, Yellapur, Alnavar, Dharwad, Mundgod, Joida), District, and optional UPI ID (for farmers).
3. **`/login` (Login)** & **`/logout` (Logout)**: Mobile number + password authentication, flash alerts for errors, automatic role-based redirect (`/farmer/dashboard` for Farmers, `/buy` for Customers, `/admin` for Admin).
4. **`/buy` (Buy Products)**:
   - Real-time search bar (by product name, description, or farmer name).
   - Multi-filter sidebar/bar: Category (50+ categories grouped under 9 parent groups), Village/Location dropdown, Price range, and "In Stock Only" toggle.
   - Product cards displaying real uploaded image, product title, category badge, price per unit (`₹/kg`, `₹/quintal`, `₹/dozen`, `₹/bunch`), available stock quantity, village location, farmer name, **"Call Farmer"** (`tel:+91...`), **"WhatsApp Message"** (`https://wa.me/91...?text=...` pre-filled with product inquiry), and **"Order / Reserve (Demo Pay)"** modal.
5. **`/sell` (Sell Products - Farmer Only)**:
   - Form fields: Product Name, Category (searchable select of 50+ categories), Price (`₹`), Unit (`kg`, `quintal`, `dozen`, `bunch`, `liter`, `piece`), Available Quantity, Village, Description, Contact Number (pre-filled from profile, editable).
   - **Dual Photo Capture**:
     - `<input type="file" name="product_image" accept="image/*" capture="environment">` button labeled **"Take Photo with Camera"** (opens rear camera directly on mobile devices).
     - `<input type="file" name="product_image" accept="image/*">` button labeled **"Upload from Gallery"** with live client-side image preview before submission.
   - Saves image to `static/uploads/products/` with UUID filename and stores relative path + metadata in MySQL `products` table.
6. **`/farmer/dashboard` (Farmer Dashboard - Farmer Only)**:
   - Summary KPI cards: Active Listings, Total Stock Listed, Customer Inquiries/Orders, Estimated Harvest Value.
   - Full **CRUD** table/cards for the logged-in farmer's products:
     - **Add** new produce button.
     - **Edit** modal/page (`/farmer/product/edit/<id>`) updating price, stock quantity, description, status (`available` / `out_of_stock`), or replacing photo.
     - **Delete** (`/farmer/product/delete/<id>`) with confirmation prompt and cleanup of orphaned upload file.
   - Incoming demo orders / reservation requests from customers with status toggle (`Pending`, `Confirmed`, `Completed`).
7. **`/market-prices` (Local Agricultural Market Prices)**:
   - Displays live APMC / local mandi daily rates (Min Price, Max Price, Modal Price per Quintal/Kg) across nearby markets (Haliyal APMC, Dharwad APMC, Hubballi APMC, Yellapur Market).
   - Filter by commodity category and market center; visual indicator showing today's price trend (`↑`, `↓`, `→`).
   - Admin interface to add/update daily mandi rates directly in MySQL.
8. **`/about` (About Us)**:
   - Project background, problem statement (eliminating middleman commission cuts and stock blindspots), objectives, and KLS VDIT Haliyal CSE (AI&ML) project team credits.
9. **`/settings` (Account & App Settings)**:
   - Update profile details (Name, Village, Phone, Language preference toggle UI, UPI ID), change password securely, and manage notification preferences.
10. **`/admin` (Admin Panel - Admin Role)**:
    - Manage registered Farmers & Customers (verify/suspend), moderate product listings, and update daily APMC Market Prices.

## 4. DEMO PAYMENT & RESERVATION WORKFLOW
- Clicking **"Reserve / Demo Pay"** on a product opens a clean checkout modal allowing the customer to choose quantity (validated `<= available_stock`), pickup vs. local delivery, and payment mode (**UPI Demo**, **Cash on Farm Pickup**, **Card Demo**).
- Submitting generates a realistic transaction receipt ID (e.g., `LFMIS-2026-84920`), records the order in the `orders` table, and atomically decrements `available_quantity` in MySQL.

## 5. VERIFICATION & TESTING CHECKLIST
- Ensure all SQL queries use parameterized placeholders (`%s`) to prevent SQL injection.
- Ensure every form has server-side validation and user-friendly flash messages.
- Verify no dead links, no placeholder `alert('coming soon')` buttons, and full persistence across server restarts.
