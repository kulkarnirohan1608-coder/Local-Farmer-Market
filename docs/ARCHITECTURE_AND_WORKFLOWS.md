# System Architecture & Feature Workflows

## 1. Layered Architecture
- **Presentation Layer (Mobile-First Frontend):**
  - Jinja2 server-rendered templates styled with Bootstrap 5 + custom CSS theme (`#2E7D32` Forest Green, `#FAF8F1` Light Cream, `#FFFFFF` Pure White).
  - Mobile HTML5 Media Capture (`capture="environment"`) + FileReader live preview JS.
  - Responsive bottom navigation bar for screens `< 768px`.
- **Application Layer (Python Flask):**
  - Blueprints / modular route handlers for Auth, Marketplace (`/buy`), Farmer Portal (`/sell`, `/farmer/dashboard`), Mandi Rates (`/market-prices`), Settings (`/settings`), and Admin (`/admin`).
  - `Pillow` image processing pipeline: validates MIME type, strips EXIF orientation, resizes images to max `1000px` width, and saves optimized JPEGs to `static/uploads/products/`.
- **Data Persistence Layer (MySQL 8.0):**
  - Relational schema enforcing foreign keys (`ON DELETE CASCADE`), indexed search columns (`category_id`, `village`, `status`), and transactional stock deduction on order placement.

## 2. Database Entity-Relationship Summary
- **`users`**: `id`, `full_name`, `phone` (UNIQUE), `password_hash`, `role` (`farmer`, `customer`, `admin`), `village`, `district`, `upi_id`, `is_verified`, `created_at`
- **`categories`**: `id`, `parent_group`, `name`, `local_name`, `default_unit`, `icon_slug`
- **`products`**: `id`, `farmer_id` (FK -> `users.id`), `category_id` (FK -> `categories.id`), `product_name`, `price`, `unit`, `quantity`, `village`, `description`, `contact_number`, `image_path`, `status` (`available`, `out_of_stock`), `created_at`, `updated_at`
- **`market_prices`**: `id`, `commodity_name`, `category_group`, `market_name`, `min_price`, `max_price`, `modal_price`, `unit`, `trend` (`up`, `down`, `stable`), `price_date`
- **`orders`**: `id`, `receipt_code`, `product_id` (FK -> `products.id`), `customer_id` (FK -> `users.id`), `farmer_id` (FK -> `users.id`), `quantity_ordered`, `total_amount`, `payment_method`, `payment_status`, `delivery_mode`, `order_status`, `created_at`

## 3. Core User Workflows
1. **Farmer Produce Listing Workflow:**
   Farmer logs in -> Navigates to **Sell Products** -> Taps **"Take Photo"** (opens rear mobile camera) or **"Choose from Gallery"** -> Enters product name, selects from 56 categories, enters price, stock quantity, village, description, and contact number -> Flask validates fields, compresses photo, saves file to disk, and inserts row into `products` -> Redirects to **Farmer Dashboard** with live listing visible.
2. **Customer Discovery & Direct Contact Workflow:**
   Customer opens **Buy Products** -> Searches keyword (e.g., *"Hapus Mango"* or *"Jasmine"*) and filters by Category + Village -> Views real farm photo, available stock, and farmer price -> Compares with **Market Prices** -> Taps **Call Farmer** (`tel:`) or **WhatsApp** (`wa.me` with auto-composed message) or completes **Demo Payment Reservation**.
