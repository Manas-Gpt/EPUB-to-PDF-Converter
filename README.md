# 📖 EPUB → PDF Converter

A full-stack web application that converts EPUB books into beautifully typeset PDF files — all processed locally on your machine, no cloud upload required.

---

## ✨ Features

- **Drag & Drop** upload with instant EPUB metadata preview
- **Book stats** — title, author, language, word count, section count, heading count
- **Conversion options** — page size (A4 / Letter), font size, margins, table of contents toggle
- **Beautiful PDF output** — styled title page, auto-generated TOC, proper heading hierarchy, embedded images with captions, justified body text, page numbers
- **100% local** — files never leave your machine
- **Single-file backend** — everything runs from one `main.py`

---

## 🗂 Project Structure

```
├── main.py            # Flask backend + embedded frontend (single file)
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

---

## ⚙️ Requirements

- Python **3.8+**
- pip

---

## 🚀 Quick Start

### 1. Clone or download the project

```bash
git clone https://github.com/your-username/epub-to-pdf.git
cd epub-to-pdf
```

### 2. (Optional) Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the server

```bash
python main.py
```

### 5. Open the app

Navigate to **http://localhost:5000** in your browser. That's it!

---

## 🖥️ Usage

1. **Upload** — drag & drop an `.epub` file onto the upload zone, or click to browse
2. **Preview** — the app instantly shows the book's title, author, language, word count, and chapter stats
3. **Configure** — choose your preferred page size, font size, margin width, and whether to include a table of contents
4. **Convert** — click **Convert to PDF** and the file downloads automatically

---

## 🔌 API Reference

The backend exposes three endpoints:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Serves the frontend web UI |
| `GET` | `/api/health` | Health check — returns `{"status": "ok"}` |
| `POST` | `/api/preview` | Parse an EPUB and return metadata + stats |
| `POST` | `/api/convert` | Convert an EPUB to PDF and stream the result |

### `POST /api/preview`

**Request** — `multipart/form-data`

| Field | Type | Description |
|-------|------|-------------|
| `file` | File | The `.epub` file to analyse |

**Response** — `application/json`

```json
{
  "metadata": {
    "title": "Book Title",
    "author": "Author Name",
    "language": "en",
    "description": "..."
  },
  "stats": {
    "chapters": 12,
    "wordCount": 84500,
    "headings": 47
  }
}
```

### `POST /api/convert`

**Request** — `multipart/form-data`

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `file` | File | — | The `.epub` file to convert |
| `pageSize` | string | `A4` | `A4` or `Letter` |
| `fontSize` | integer | `11` | Font size in points (9–16) |
| `includeToc` | string | `true` | `true` or `false` |
| `margin` | float | `2.0` | Page margin in centimetres |

**Response** — `application/pdf` (file download)

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `flask` | Web framework — serves the UI and API |
| `flask-cors` | Cross-Origin Resource Sharing support |
| `ebooklib` | Parses EPUB files and extracts content |
| `reportlab` | Generates PDF files with rich formatting |
| `pillow` | Image processing for embedded EPUB images |
| `beautifulsoup4` | Parses HTML content inside EPUB chapters |
| `lxml` | Fast XML/HTML parser used by BeautifulSoup |

---

## 🛠️ Troubleshooting

**Port already in use**
```bash
# Change the port in the last line of main.py:
app.run(debug=True, port=5001)
```

**`ModuleNotFoundError`**
Make sure your virtual environment is activated and you ran `pip install -r requirements.txt`.

**Conversion is slow**
Large EPUBs with many images take longer. The progress bar animates while processing — just wait for the download prompt.

**Images not appearing in PDF**
Some EPUBs use unusual image paths. The converter attempts to resolve them automatically; images that can't be matched are silently skipped so the rest of the book still converts.

**EPUB parsing errors**
Older or DRM-protected EPUBs may fail to parse. Try removing DRM with a tool like Calibre before converting.

---
