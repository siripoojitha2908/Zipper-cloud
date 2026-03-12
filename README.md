# 🗜️ Cloud File Zipper - Storage Optimization System

A modern full-stack web application that intelligently compresses files using the **Huffman** compression algorithm to reduce cloud storage costs. Built with Flask, MySQL, AWS S3, and a beautiful Glassmorphism UI.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0-green.svg)
![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)
![AWS S3](https://img.shields.io/badge/AWS-S3-yellow.svg)

## ✨ Features

### Intelligent Compression
- **Huffman Coding Algorithm** - Optimal lossless compression for text/code files
- **GZIP Compression** - For documents and spreadsheets
- **Smart Classification** - Automatically detects file types and applies best compression strategy
- **Skip Already Compressed** - Efficiently handles images, videos, and archives

### Cloud Storage
- **AWS S3 Integration** - Secure cloud storage for compressed files
- **Presigned URLs** - Secure file downloads with expiring links
- **User Isolation** - Each user's files stored in separate S3 paths

### Security
- **JWT Authentication** - Secure token-based authentication
- **Password Hashing** - Bcrypt-style secure password storage
- **Protected Routes** - All file operations require authentication

### Analytics Dashboard
- **Storage Savings** - Track total space saved through compression
- **Compression Stats** - View detailed compression ratios per file
- **Visual Charts** - Beautiful donut charts showing storage distribution

### Modern UI
- **Glassmorphism Design** - Stunning glass-effect cards and components
- **Animated Backgrounds** - Floating gradient spheres
- **Responsive Layout** - Works on desktop, tablet, and mobile
- **Drag & Drop Upload** - Easy file uploading experience

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- MySQL 8.0 or higher
- AWS Account with S3 access
- Node.js (optional, for frontend development)

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/cloud-file-zipper.git
cd cloud-file-zipper
```

### 2. Setup Database
```bash
# Login to MySQL
mysql -u root -p

# Create database and run schema
CREATE DATABASE zipper_cloud;
USE zipper_cloud;
SOURCE database/schema.sql;
```

### 3. Configure Environment
Create a `.env` file in the `backend/` directory:

```env
# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your-super-secret-key-change-in-production

# Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your-mysql-password
DB_NAME=zipper_cloud

# AWS S3 Configuration
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-s3-bucket-name

# JWT Configuration
JWT_SECRET_KEY=your-jwt-secret-key
JWT_EXPIRATION_HOURS=24
```

### 4. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 5. Run the Application
```bash
# Development mode
python app.py

# Or with Flask CLI
flask run --debug
```

### 6. Access the Application
- Frontend: `http://localhost:5000` (or open frontend/index.html)
- API: `http://localhost:5000/api`

## 📁 Project Structure

```
Zipper cloud/
├── backend/
│   ├── app.py                 # Flask application factory
│   ├── config.py              # Configuration settings
│   ├── requirements.txt       # Python dependencies
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user_model.py      # User & UserAnalytics models
│   │   └── file_model.py      # File & CompressionLog models
│   ├── services/
│   │   ├── __init__.py
│   │   ├── huffman.py         # Huffman compression engine
│   │   ├── classifier.py      # File type classifier
│   │   ├── compressor.py      # Compression orchestrator
│   │   └── s3_service.py      # AWS S3 operations
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth_routes.py     # Authentication endpoints
│   │   └── file_routes.py     # File management endpoints
│   └── utils/
│       ├── __init__.py
│       └── jwt_handler.py     # JWT utilities
├── database/
│   └── schema.sql             # MySQL database schema
├── frontend/
│   ├── index.html             # Landing page
│   ├── login.html             # Login page
│   ├── register.html          # Registration page
│   ├── dashboard.html         # Main dashboard
│   ├── css/
│   │   └── styles.css         # Glassmorphism styles
│   └── js/
│       ├── config.js          # Frontend configuration
│       ├── api.js             # API client
│       ├── auth.js            # Authentication logic
│       └── dashboard.js       # Dashboard functionality
└── README.md
```

## 🔧 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/register` | Register new user |
| POST | `/api/login` | Login user |
| GET | `/api/verify` | Verify JWT token |
| GET | `/api/profile` | Get user profile |
| PUT | `/api/profile` | Update user profile |

### Files
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload` | Upload and compress file |
| GET | `/api/files` | List user files (paginated) |
| GET | `/api/download/{id}` | Download file |
| DELETE | `/api/files/{id}` | Delete file |
| GET | `/api/analytics` | Get storage analytics |

## 🔬 Huffman Algorithm

The Huffman compression algorithm works by:

1. **Frequency Analysis** - Count character frequencies in the file
2. **Build Tree** - Create a binary tree with lowest frequencies at leaves
3. **Generate Codes** - Assign shorter binary codes to frequent characters
4. **Encode** - Replace characters with their binary codes
5. **Pack** - Store as compact bitarray with header for decompression

```
Example:
Original: "AAABBC" (6 bytes)
Huffman:  A=0, B=10, C=11 → "000101011" (~2 bytes)
Savings:  ~67%
```

## 📊 Compression Methods

| File Type | Method | Expected Savings |
|-----------|--------|------------------|
| Text (.txt, .md) | Huffman | 40-70% |
| Code (.py, .js) | Huffman | 30-60% |
| Documents (.doc, .pdf) | GZIP | 20-40% |
| Spreadsheets (.xlsx) | GZIP | 30-50% |
| Images | None | 0% (already compressed) |
| Videos | None | 0% (already compressed) |
| Archives | None | 0% (already compressed) |

## 🛡️ Security Considerations

- Always use HTTPS in production
- Generate strong secrets for JWT and Flask
- Use IAM roles with minimal S3 permissions
- Enable S3 bucket encryption
- Regularly rotate AWS access keys
- Implement rate limiting for API endpoints

## 🚢 Production Deployment

### Using Gunicorn (Linux/Mac)
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:create_app()
```

### Using Waitress (Windows)
```bash
waitress-serve --port=5000 app:create_app
```

### Environment Variables
Ensure all `.env` variables are set as environment variables in production:
```bash
export FLASK_ENV=production
export SECRET_KEY=your-production-secret
# ... other variables
```

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📧 Support

For support, email support@cloudfilezipper.com or open an issue on GitHub.

---

Built with ❤️ by Cloud File Zipper Team
