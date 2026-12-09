-- ============================================================================
-- Local Farmer Market Information System (LFMIS) - MySQL Schema & Seed Data
-- KLS Vishwanathrao Deshpande Institute of Technology, Haliyal
-- ============================================================================

CREATE DATABASE IF NOT EXISTS local_farmer_market CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE local_farmer_market;

DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS market_prices;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS users;

-- 1. Users Table (Farmers, Customers, Admin)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    phone VARCHAR(15) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('farmer', 'customer', 'admin') NOT NULL DEFAULT 'customer',
    village VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL DEFAULT 'Uttara Kannada',
    upi_id VARCHAR(100) DEFAULT NULL,
    language_pref ENUM('en', 'kn') NOT NULL DEFAULT 'en',
    is_verified TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Categories Table (50+ Agricultural Categories)
CREATE TABLE categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    parent_group VARCHAR(80) NOT NULL,
    name VARCHAR(120) NOT NULL UNIQUE,
    default_unit VARCHAR(30) NOT NULL DEFAULT 'kg',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Products Table (Farmer Listings with Photo Paths)
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    farmer_id INT NOT NULL,
    category_id INT NOT NULL,
    product_name VARCHAR(150) NOT NULL,
    price DECIMAL(10, 2) NOT NULL CHECK (price > 0),
    unit VARCHAR(30) NOT NULL DEFAULT 'kg',
    quantity DECIMAL(10, 2) NOT NULL CHECK (quantity >= 0),
    village VARCHAR(100) NOT NULL,
    description TEXT,
    contact_number VARCHAR(15) NOT NULL,
    image_path VARCHAR(255) NOT NULL DEFAULT 'images/placeholder-produce.png',
    status ENUM('available', 'out_of_stock') NOT NULL DEFAULT 'available',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_product_farmer FOREIGN KEY (farmer_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_product_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT,
    INDEX idx_product_village (village),
    INDEX idx_product_status (status)
) ENGINE=InnoDB;

-- 4. Daily Local Agricultural Market Prices (APMC Benchmarks)
CREATE TABLE market_prices (
    id INT AUTO_INCREMENT PRIMARY KEY,
    commodity_name VARCHAR(120) NOT NULL,
    category_group VARCHAR(80) NOT NULL,
    market_name VARCHAR(120) NOT NULL,
    min_price DECIMAL(10, 2) NOT NULL,
    max_price DECIMAL(10, 2) NOT NULL,
    modal_price DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(30) NOT NULL DEFAULT 'Quintal',
    trend ENUM('up', 'down', 'stable') NOT NULL DEFAULT 'stable',
    price_date DATE NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 5. Demo Orders & Harvest Reservations Table
CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    receipt_code VARCHAR(40) NOT NULL UNIQUE,
    product_id INT NOT NULL,
    customer_id INT NOT NULL,
    farmer_id INT NOT NULL,
    quantity_ordered DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    delivery_mode ENUM('farm_pickup', 'local_delivery') NOT NULL DEFAULT 'farm_pickup',
    payment_method ENUM('upi_demo', 'cash_on_pickup', 'card_demo') NOT NULL DEFAULT 'upi_demo',
    payment_status ENUM('paid_demo', 'pending_pickup') NOT NULL DEFAULT 'paid_demo',
    order_status ENUM('pending', 'confirmed', 'completed', 'cancelled') NOT NULL DEFAULT 'confirmed',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_order_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT fk_order_customer FOREIGN KEY (customer_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_order_farmer FOREIGN KEY (farmer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================================================
-- SEED DATA: 56 Agricultural Categories
-- ============================================================================
INSERT INTO categories (parent_group, name, default_unit) VALUES
('Grains & Cereals', 'Paddy / Raw Rice (Bhatta)', 'quintal'),
('Grains & Cereals', 'Sona Masoori Rice', 'kg'),
('Grains & Cereals', 'Basmati Rice', 'kg'),
('Grains & Cereals', 'Red Matta / Parboiled Rice', 'kg'),
('Grains & Cereals', 'Jowar (Sorghum)', 'quintal'),
('Grains & Cereals', 'Ragi (Finger Millet)', 'kg'),
('Grains & Cereals', 'Bajra (Pearl Millet)', 'kg'),
('Grains & Cereals', 'Maize (Sweet & Feed Corn)', 'quintal'),
('Grains & Cereals', 'Wheat (Sharbati / Local)', 'quintal'),
('Grains & Cereals', 'Foxtail Millet (Navane)', 'kg'),
('Fresh Vegetables', 'Tomato (Hybrid & Desi)', 'kg'),
('Fresh Vegetables', 'Onion (Red & White)', 'kg'),
('Fresh Vegetables', 'Potato', 'kg'),
('Fresh Vegetables', 'Brinjal (Eggplant)', 'kg'),
('Fresh Vegetables', 'Okra (Lady Finger / Bendekai)', 'kg'),
('Fresh Vegetables', 'Green Chilli', 'kg'),
('Fresh Vegetables', 'Cabbage', 'kg'),
('Fresh Vegetables', 'Cauliflower', 'piece'),
('Fresh Vegetables', 'Carrot', 'kg'),
('Fresh Vegetables', 'Beans (French & Cluster)', 'kg'),
('Fresh Vegetables', 'Bitter Gourd (Hagalakai)', 'kg'),
('Fresh Vegetables', 'Ridge Gourd & Bottle Gourd', 'kg'),
('Fresh Vegetables', 'Leafy Greens (Spinach, Coriander, Methi)', 'bunch'),
('Fresh Fruits', 'Mango (Alphonso, Totapuri, Mallika)', 'dozen'),
('Fresh Fruits', 'Banana (Yelakki & Robusta)', 'dozen'),
('Fresh Fruits', 'Papaya', 'kg'),
('Fresh Fruits', 'Guava', 'kg'),
('Fresh Fruits', 'Pomegranate', 'kg'),
('Fresh Fruits', 'Watermelon', 'kg'),
('Fresh Fruits', 'Sapota (Chikoo)', 'kg'),
('Fresh Fruits', 'Pineapple', 'piece'),
('Fresh Fruits', 'Custard Apple (Sitaphal)', 'kg'),
('Fresh Fruits', 'Jackfruit (Halasu)', 'piece'),
('Flowers & Garlands', 'Marigold (Orange & Yellow)', 'kg'),
('Flowers & Garlands', 'Jasmine (Mallige / Kakada)', 'kg'),
('Flowers & Garlands', 'Rose (Desi & Button)', 'kg'),
('Flowers & Garlands', 'Chrysanthemum (Sevanthi)', 'kg'),
('Flowers & Garlands', 'Tuberose (Sugandharaja)', 'kg'),
('Flowers & Garlands', 'Lotus & Pooja Flowers', 'bunch'),
('Dry Fruits & Nuts', 'Cashew Nuts (Whole & Split)', 'kg'),
('Dry Fruits & Nuts', 'Almonds (Badam)', 'kg'),
('Dry Fruits & Nuts', 'Raisins (Dry Grapes / Kishmish)', 'kg'),
('Dry Fruits & Nuts', 'Dry Figs (Anjeer)', 'kg'),
('Dry Fruits & Nuts', 'Walnuts (Akhrot)', 'kg'),
('Dry Fruits & Nuts', 'Pistachios', 'kg'),
('Dry Fruits & Nuts', 'Groundnuts / Peanuts (Raw & Roasted)', 'kg'),
('Spices & Condiments', 'Byadagi Red Chilli (Dry)', 'kg'),
('Spices & Condiments', 'Turmeric Fingers & Powder', 'kg'),
('Spices & Condiments', 'Black Pepper', 'kg'),
('Spices & Condiments', 'Cardamom (Elaichi)', 'kg'),
('Spices & Condiments', 'Ginger (Fresh)', 'kg'),
('Spices & Condiments', 'Garlic', 'kg'),
('Pulses & Legumes', 'Toor Dal (Pigeon Pea)', 'kg'),
('Pulses & Legumes', 'Green Gram (Moong)', 'kg'),
('Pulses & Legumes', 'Black Gram (Urad)', 'kg'),
('Pulses & Legumes', 'Bengal Gram (Chana)', 'kg'),
('Farm Dairy, Honey & Jaggery', 'Organic Jaggery (Bella - Block & Powder)', 'kg'),
('Farm Dairy, Honey & Jaggery', 'Wild Forest & Multiflora Honey', 'kg'),
('Farm Dairy, Honey & Jaggery', 'Pure Cow & Buffalo Ghee', 'liter'),
('Farm Dairy, Honey & Jaggery', 'Fresh Farm Milk & Curd', 'liter'),
('Seeds, Saplings & Organic Inputs', 'Fruit & Vegetable Saplings', 'piece'),
('Seeds, Saplings & Organic Inputs', 'Vermicompost & Organic Manure', 'quintal');

-- SEED DATA: Sample Users (Passwords: Farmer@123, Customer@123, Admin@123)
INSERT INTO users (full_name, phone, password_hash, role, village, district, upi_id, is_verified) VALUES
('Basavaraj Patil', '9845011111', 'scrypt:32768:8:1$aGjgZuGisgB66Uu3$3c776ce560c26f2efc5d6e8f70a7d2b605e6a7402189938f96aa3cab9683d05ff1acd89e72088ac8ec3ef71df28bfe4c82cd01a5d7b2696aae927c846f493b77', 'farmer', 'Haliyal', 'Uttara Kannada', 'basavaraj@upi', 1),
('Shankar Gouda', '9845022222', 'scrypt:32768:8:1$aGjgZuGisgB66Uu3$3c776ce560c26f2efc5d6e8f70a7d2b605e6a7402189938f96aa3cab9683d05ff1acd89e72088ac8ec3ef71df28bfe4c82cd01a5d7b2696aae927c846f493b77', 'farmer', 'Dandeli', 'Uttara Kannada', 'shankar.farm@upi', 1),
('Manjunath Hegde', '9845044444', 'scrypt:32768:8:1$aGjgZuGisgB66Uu3$3c776ce560c26f2efc5d6e8f70a7d2b605e6a7402189938f96aa3cab9683d05ff1acd89e72088ac8ec3ef71df28bfe4c82cd01a5d7b2696aae927c846f493b77', 'farmer', 'Yellapur', 'Uttara Kannada', 'hegde.organic@upi', 1),
('Ananya Deshpande', '9845033333', 'scrypt:32768:8:1$iIFJnI8ioKvTfEcT$8043333665fe5f31813e5ec8b597cc72adec8903557806f8bcb7955e9e55e178ccd6ef7e2bf3a916ea258e520d556a67b68fdfce06e6090c93cf34ae925fd64c', 'customer', 'Haliyal Town', 'Uttara Kannada', NULL, 1),
('APMC Market Admin', '9999900000', 'scrypt:32768:8:1$C7njkaVTv0rZEyVM$777601b1c3906e6bcb58fc838ddcf9ef72c6caaa8139bec390f3c69b1ea1a781922e66071e2eb5327718caf8b7d635367c339b8cc7edaa52f11d9ed4a2f217ce', 'admin', 'Haliyal APMC', 'Uttara Kannada', NULL, 1);

-- SEED DATA: Sample Produce Listings
INSERT INTO products (farmer_id, category_id, product_name, price, unit, quantity, village, description, contact_number, image_path, status) VALUES
(1, 1, 'Organic Haliyal Paddy (Bhatta)', 2450.00, 'quintal', 35.00, 'Haliyal', 'Freshly harvested sun-dried local paddy grown with minimal chemical input. Direct farm pickup available.', '9845011111', 'images/placeholder-produce.png', 'available'),
(1, 11, 'Farm Fresh Desi Tomatoes', 28.00, 'kg', 120.00, 'Haliyal', 'Harvested this morning, firm and ripe red tomatoes ideal for households and local eateries.', '9845011111', 'images/placeholder-produce.png', 'available'),
(2, 24, 'Alphonso Mangoes (Naturally Ripened)', 480.00, 'dozen', 40.00, 'Dandeli', 'Carbide-free hay-ripened Alphonso mangoes directly from our Dandeli orchard.', '9845022222', 'images/placeholder-produce.png', 'available'),
(2, 35, 'Fresh Mysore Mallige (Jasmine)', 320.00, 'kg', 15.00, 'Dandeli', 'Morning-plucked fragrant jasmine buds suitable for weddings, pooja, and garland makers.', '9845022222', 'images/placeholder-produce.png', 'available'),
(3, 40, 'Malnad Whole Cashew Nuts (W240)', 760.00, 'kg', 50.00, 'Yellapur', 'Crunchy, graded whole cashew kernels processed cleanly from Yellapur farms.', '9845044444', 'images/placeholder-produce.png', 'available'),
(3, 55, 'Chemical-Free Organic Jaggery Cubes', 65.00, 'kg', 200.00, 'Yellapur', 'Traditional wood-fired sugarcane jaggery without sulphur or artificial bleaching.', '9845044444', 'images/placeholder-produce.png', 'available');

-- SEED DATA: Local APMC Market Prices
INSERT INTO market_prices (commodity_name, category_group, market_name, min_price, max_price, modal_price, unit, trend, price_date) VALUES
('Paddy (Common)', 'Grains & Cereals', 'Haliyal APMC', 2250.00, 2520.00, 2400.00, 'Quintal', 'up', '2026-11-25'),
('Maize (Yellow)', 'Grains & Cereals', 'Haliyal APMC', 2050.00, 2280.00, 2190.00, 'Quintal', 'stable', '2026-11-25'),
('Tomato (Local)', 'Fresh Vegetables', 'Haliyal APMC', 22.00, 32.00, 27.00, 'Kg', 'down', '2026-11-25'),
('Onion (Red)', 'Fresh Vegetables', 'Dharwad APMC', 2600.00, 3400.00, 3050.00, 'Quintal', 'up', '2026-11-25'),
('Byadagi Red Chilli', 'Spices & Condiments', 'Hubballi APMC', 16500.00, 24000.00, 20500.00, 'Quintal', 'up', '2026-11-25'),
('Whole Cashew Kernel', 'Dry Fruits & Nuts', 'Yellapur Market', 720.00, 820.00, 770.00, 'Kg', 'stable', '2026-11-25'),
('Marigold Flower', 'Flowers & Garlands', 'Dharwad Market', 45.00, 70.00, 58.00, 'Kg', 'up', '2026-11-25'),
('Organic Jaggery', 'Farm Dairy, Honey & Jaggery', 'Haliyal APMC', 5800.00, 6800.00, 6300.00, 'Quintal', 'stable', '2026-11-25');
