# AI Resume Analyzer 🤖📄

A professional, AI-powered resume analysis tool built with Flask that helps job seekers optimize their resumes for better job matching. Powered by Google's Gemini AI for comprehensive resume evaluation.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Features

### 🎯 Core Features
- **AI-Powered Analysis**: Leverages Google's Gemini AI for intelligent resume evaluation
- **Instant Feedback**: Get comprehensive analysis in seconds
- **Job Matching**: Compare resumes against specific job descriptions
- **Detailed Reports**: Receive strengths, improvements, and match scores

### 👤 User Management
- **User Authentication**: Secure login and registration system
- **Analysis History**: Save and track all your resume analyses
- **Profile Management**: Maintain user profiles and preferences
- **Dashboard**: Comprehensive analytics and progress tracking

### 🛠️ Technical Features
- **PDF Processing**: Secure PDF text extraction
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Real-time Validation**: Client-side and server-side validation
- **Error Handling**: Comprehensive error handling and user feedback
- **RESTful API**: JSON API endpoints for future integrations

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd resume-analyzer-app
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   # Copy the example environment file
   copy .env.example .env    # Windows
   cp .env.example .env      # macOS/Linux
   
   # Edit .env and add your Gemini API key
   GEMINI_API_KEY=your-actual-api-key-here
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Access the application**
   - Main Application: http://127.0.0.1:5000/
   - Login: http://127.0.0.1:5000/login
   - Dashboard: http://127.0.0.1:5000/dashboard

### 🔑 Default Admin Account
- **Username**: admin
- **Password**: admin123

## 📁 Project Structure

```
resume-analyzer-app/
├── app.py              # Main application file
├── config.py           # Configuration settings
├── models.py           # Database models
├── forms.py            # WTForms form definitions
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variables template
├── instance/           # Database files
│   └── database.db
├── static/            # Static assets
│   ├── styles.css     # Custom CSS
│   └── main.js        # JavaScript functionality
├── templates/         # Jinja2 templates
│   ├── base.html      # Base template
│   ├── index.html     # Main page
│   ├── login.html     # Login page
│   ├── register.html  # Registration page
│   ├── dashboard.html # User dashboard
│   └── profile.html   # User profile
├── uploads/           # Temporary file storage
└── migrations/        # Database migrations
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Flask secret key | `your-secret-key-change-this-in-production` |
| `GEMINI_API_KEY` | Google Gemini API key | Required |
| `DATABASE_URL` | Database connection string | `sqlite:///instance/database.db` |
| `FLASK_ENV` | Flask environment | `development` |
| `UPLOAD_FOLDER` | File upload directory | `uploads` |
| `MAX_CONTENT_LENGTH` | Max file size in bytes | `16777216` (16MB) |

### Getting a Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/)
2. Sign in with your Google account
3. Create a new API key
4. Add the key to your `.env` file

## 🎨 Usage

### For Job Seekers

1. **Upload Your Resume**: Upload a PDF version of your resume
2. **Provide Job Description**: Paste the target job description
3. **Get Analysis**: Receive instant AI-powered feedback
4. **Track Progress**: Create an account to save and track analyses
5. **Improve**: Use insights to enhance your resume

### For Developers

#### API Endpoints

```python
# Get user's analyses
GET /api/analyses

# Get specific analysis
GET /api/analysis/<id>

# Get user statistics
GET /api/user/stats

# Health check
GET /health
```

#### Adding New Features

The application is built with a modular structure:
- Add new routes in `app.py`
- Create forms in `forms.py`
- Add models in `models.py`
- Create templates in `templates/`

## 🧪 Testing

### Manual Testing

1. **File Upload**: Test with various PDF files
2. **User Registration**: Create new accounts
3. **Login/Logout**: Test authentication flow
4. **Analysis**: Run resume analyses
5. **Dashboard**: Check analysis history

### Automated Testing

```bash
# Run basic tests (when available)
python -m pytest tests/
```

## 🔐 Security

### Security Features

- **Input Validation**: Comprehensive form validation
- **File Type Checking**: Only PDF files accepted
- **File Size Limits**: Maximum 16MB file size
- **SQL Injection Protection**: SQLAlchemy ORM
- **XSS Protection**: Jinja2 auto-escaping
- **CSRF Protection**: WTForms CSRF tokens

### Security Best Practices

1. **Change Default Passwords**: Update admin credentials
2. **Use HTTPS**: Enable SSL in production
3. **Update Dependencies**: Keep packages up to date
4. **Environment Variables**: Never commit sensitive data
5. **Regular Backups**: Backup user data regularly

## 🚀 Deployment

### Local Development
```bash
python app.py
```

### Production Deployment

#### Using Gunicorn
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

#### Environment Configuration
```bash
export FLASK_ENV=production
export SECRET_KEY=your-production-secret-key
export GEMINI_API_KEY=your-production-api-key
```

#### Database Migration
```bash
# Initialize migrations
flask db init

# Create migration
flask db migrate -m "Initial migration"

# Apply migration
flask db upgrade
```

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/new-feature`
3. **Make changes**: Implement your feature
4. **Test thoroughly**: Ensure everything works
5. **Commit changes**: `git commit -m "Add new feature"`
6. **Push to branch**: `git push origin feature/new-feature`
7. **Create Pull Request**: Submit your changes

## 📋 TODO / Future Enhancements

- [ ] **Multiple File Formats**: Support for Word documents
- [ ] **Batch Processing**: Analyze multiple resumes at once
- [ ] **Email Notifications**: Send analysis results via email
- [ ] **Export Features**: PDF/Word report generation
- [ ] **Advanced Analytics**: Detailed statistics and trends
- [ ] **Resume Builder**: Built-in resume creation tool
- [ ] **Job Recommendations**: Suggest relevant job postings
- [ ] **Interview Prep**: Generate interview questions
- [ ] **Team Collaboration**: Share analyses with others
- [ ] **API Documentation**: Swagger/OpenAPI integration

## 🐛 Troubleshooting

### Common Issues

1. **Import Errors**: Make sure all dependencies are installed
2. **Database Errors**: Delete `instance/database.db` and restart
3. **API Errors**: Check your Gemini API key
4. **File Upload Issues**: Check file size and format
5. **Template Errors**: Ensure all templates exist

### Getting Help

- Check the console output for error messages
- Review the application logs
- Ensure all environment variables are set
- Verify file permissions

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Google Gemini AI**: For providing the AI analysis capabilities
- **Flask Community**: For the excellent web framework
- **Bootstrap**: For responsive UI components
- **Font Awesome**: For beautiful icons
- **Contributors**: Thanks to all contributors

## 📞 Support

For support, questions, or feedback:
- Create an issue on GitHub
- Email: support@resumeanalyzer.com
- Documentation: [Wiki](link-to-wiki)

---

**Built with ❤️ by developers, for job seekers**

*Transform your job application with AI-powered resume analysis!*