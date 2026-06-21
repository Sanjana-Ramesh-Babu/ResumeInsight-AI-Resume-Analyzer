# ResumeInsight

Smart resume analysis, scoring, and career recommendations — powered by NLP.

ResumeInsight parses uploaded PDF resumes, extracts skills and keywords, predicts career fields, recommends courses, and provides an admin dashboard for analytics.

## Features

### User
- Upload a resume (PDF) and get instant analysis
- Skill extraction and role-based recommendations
- Resume scoring with improvement tips
- Course and video recommendations

### Feedback
- Rate the tool (1–5) and leave comments
- View rating analytics

### Admin
- View all user data in tabular format
- Export data as CSV
- Pie charts for ratings, predicted fields, experience level, scores, and location

## Tech Stack

- **Frontend:** Streamlit, HTML/CSS
- **Backend:** Python 3.9
- **Database:** MySQL
- **NLP:** spaCy, pyresparser, NLTK, pdfminer3
- **Charts:** Plotly

## Requirements

1. [Python 3.9](https://www.python.org/downloads/release/python-3912/)
2. [MySQL](https://www.mysql.com/downloads/)
3. Visual Studio Build Tools for C++ (needed for some Python packages on Windows)

## Setup & Installation

### 1. Clone the repository

```bash
git clone https://github.com/Sanjana-Ramesh-Babu/ResumeInsight-AI-Resume-Analyzer.git
cd ResumeInsight-AI-Resume-Analyzer
```

### 2. Create and activate virtual environment

```bash
py -3.9 -m venv venvapp
```

**Windows (PowerShell):**
```powershell
.\venvapp\Scripts\Activate.ps1
```

**Windows (CMD):**
```cmd
venvapp\Scripts\activate.bat
```

### 3. Install dependencies

```bash
cd App
pip install -r requirements.txt
pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-2.3.1/en_core_web_sm-2.3.1.tar.gz
```

### 4. Configure environment variables

Copy the example env file and add your credentials:

```bash
copy .env.example .env
```

Edit `App/.env`:

```env
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DATABASE=cv

ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_secure_admin_password
```

> **Never commit `.env` to GitHub.** It is already listed in `.gitignore`.

### 5. Create MySQL database

```sql
CREATE DATABASE cv;
```

Tables are created automatically when you first run the app.

### 6. Replace pyresparser module (required)

Copy the custom parser into your virtual environment:

```bash
copy ..\pyresparser\resume_parser.py ..\venvapp\Lib\site-packages\pyresparser\resume_parser.py
```

### 7. Run the app

From the `App` folder (with `venvapp` activated):

```bash
streamlit run App.py
```

**Or use the launcher from the project root:**

```powershell
.\run.ps1
```

```cmd
run.bat
```

Open **http://localhost:8501** in your browser.

## Admin Access

Admin credentials are set in your local `App/.env` file (`ADMIN_USERNAME` and `ADMIN_PASSWORD`). They are not stored in the codebase.

## Known Issues

- **GeocoderUnavailable** — check your internet connection
- **streamlit not recognized** — make sure `venvapp` is activated, or use `..\venvapp\Scripts\streamlit.exe run App.py`
- **spaCy model download fails** — use the direct pip install URL shown in step 3

## Project Structure

```
ResumeInsight/
├── App/
│   ├── App.py              # Main Streamlit application
│   ├── Courses.py          # Course recommendation data
│   ├── .env.example        # Environment variable template
│   ├── .streamlit/         # Streamlit theme config
│   └── Uploaded_Resumes/   # Local resume uploads (gitignored)
├── pyresparser/
│   └── resume_parser.py    # Custom resume parser
├── run.bat / run.ps1       # Quick launch scripts
└── venvapp/                # Virtual environment (gitignored)
```

## Security Notes

- Resume PDFs in `App/Uploaded_Resumes/` are **not** uploaded to GitHub
- Local configuration files like `App/.env` are ignored by git and should never be committed
- MySQL data lives in your local database only
- Keep `App/.env` private at all times
- This repository only stores code and documentation, not passwords or uploaded resume files

## License

MIT License — see [LICENSE](LICENSE).

## Acknowledgements

Built on open-source libraries including [pyresparser](https://github.com/OmkarPathak/pyresparser), spaCy, and Streamlit.
