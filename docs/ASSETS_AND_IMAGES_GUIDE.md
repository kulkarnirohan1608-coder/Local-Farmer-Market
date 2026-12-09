# Assets, Camera Upload & Image Placement Guide

## 1. Directory Structure for Static Assets
```text
flask_starter/static/
├── css/
│   └── theme.css                  # Green (#2E7D32), White (#FFFFFF), Light Cream (#FAF8F1) design tokens
├── js/
│   └── app.js                     # Camera/gallery image preview, live search filter, demo payment calculator
├── images/
│   ├── hero-farm.jpg              # Banner image for Home page (local fields / fresh harvest basket)
│   ├── placeholder-produce.png    # Fallback image if a product photo is missing
│   └── categories/                # Category thumbnails (9 parent group icons)
│       ├── grains.png
│       ├── vegetables.png
│       ├── fruits.png
│       ├── flowers.png
│       ├── dry-fruits.png
│       ├── spices.png
│       ├── pulses.png
│       ├── dairy-honey.png
│       └── seeds-saplings.png
└── uploads/
    └── products/                  # Runtime directory where farmer-uploaded photos are stored
```

## 2. Mobile Camera & Gallery Upload Implementation
Use two clear, large touch buttons linked to `<input type="file">` elements so rural farmers on Android/iOS phones can either snap a fresh photo directly or pick an existing gallery photo:

```html
<!-- Option A: Direct Rear Camera Capture -->
<label class="btn btn-success btn-lg w-100 mb-2">
  📷 Take Photo with Camera
  <input type="file" name="camera_image" accept="image/*" capture="environment" class="d-none" onchange="previewProduceImage(this)">
</label>

<!-- Option B: Gallery / File Upload -->
<label class="btn btn-outline-success btn-lg w-100">
  🖼️ Upload from Gallery
  <input type="file" name="gallery_image" accept="image/png, image/jpeg, image/webp" class="d-none" onchange="previewProduceImage(this)">
</label>

<img id="imagePreview" src="/static/images/placeholder-produce.png" alt="Preview" class="img-fluid rounded mt-3 border">
```

## 3. Server-Side Image Processing (`Pillow`)
- **Allowed Extensions:** `{'png', 'jpg', 'jpeg', 'webp'}`
- **Max Upload Size:** `8 MB` (`app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024`)
- **Storage Rule:** Never store raw binary BLOBs in MySQL (which bloats database backups and slows queries). Save the optimized image file in `static/uploads/products/<uuid4>.jpg` and store the relative path `uploads/products/<uuid4>.jpg` in the `products.image_path` column.
