# Movie Magic — Online Movie Ticket Booking Website

A modern, responsive movie ticket booking web application built with **HTML, CSS, JavaScript, Python Flask**, **Amazon DynamoDB**, and **Amazon SNS** using **Boto3**, prepared for **AWS EC2** deployment.

## Features

- **Home Page & Navigation**: Custom Movie Magic logo, responsive navigation bar, featured blockbuster hero banner, and quick search.
- **User Authentication**: Registration and Login pages backed by DynamoDB (`MovieMagic_Users`) with Werkzeug password hashing and Flask sessions.
- **Popular & Latest Movies**: Showcase of 8 curated sample movies with custom cinema posters, ratings, genres, durations, and pricing.
- **Search & Filter**: Search movies by title and filter by genre or category (Popular / Latest).
- **Showtime Selection**: Choose theatre, upcoming date, and show time with live seat availability updates via `/api/seats`.
- **Interactive Seat Map**: Visual cinema auditorium (Rows `A–H`, 10 seats per row, VIP recliner rows `G–H`, center aisle) with real-time seat selection and booked-seat locking.
- **Dynamic Price Calculation**: Client-side live breakdown (Standard vs. VIP recliner pricing + convenience fee) verified server-side on submission.
- **Booking Confirmation & History**: Generates unique Booking ID (`MM-YYYYMMDD-XXXXXX`), saves to DynamoDB (`MovieMagic_Bookings`), sends confirmation email via **Amazon SNS**, renders a printable digital pass, and lists all tickets on **My Bookings**.

---

## Project Structure

```text
movie-magic/
├── app.py                   # Flask routes, auth, search, booking & seat API
├── aws_service.py           # Boto3 DynamoDB + Amazon SNS service (plus local mode)
├── config.py                # Environment-driven configuration
├── sample_data.py           # Sample movies, theatres, and showtimes
├── setup_aws.py             # Provision DynamoDB tables, SNS topic & seed movies
├── wsgi.py                  # Gunicorn WSGI entry point for EC2
├── requirements.txt
├── .env.example
├── deploy/
│   ├── movie-magic.service  # Systemd service for AWS EC2
│   └── nginx.conf           # Nginx reverse proxy configuration
├── static/
│   ├── css/style.css        # Modern dark purple & black responsive theme
│   ├── js/main.js           # Seat selection, live price calc & AJAX seat lookup
│   └── images/              # Movie Magic logo & SVG movie posters
├── templates/               # Jinja2 HTML templates
└── tests/
    └── test_app.py          # End-to-end automated Flask test suite
```

---

## Running Locally

### Option A: Local Offline Mode (No AWS Account Required)

1. Navigate into the project directory:
   ```bash
   cd movie-magic
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   # macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create `.env` from `.env.example` and set `STORAGE_MODE=local`:
   ```env
   SECRET_KEY=dev-secret-key
   STORAGE_MODE=local
   ```
5. Start the Flask app:
   ```bash
   python app.py
   ```
6. Open `http://127.0.0.1:5000` in your browser.

### Option B: Local with Real AWS DynamoDB & SNS

1. Configure AWS credentials (`aws configure` or `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` in `.env`) and set `STORAGE_MODE=aws`.
2. Provision DynamoDB tables, seed sample movies, and create the SNS topic:
   ```bash
   python setup_aws.py
   ```
3. Copy the printed `SNS_TOPIC_ARN` into your `.env` file.
4. Run `python app.py`.

---

## Deploying on AWS EC2

1. **Attach an IAM Role to your EC2 Instance**:
   - Grant permissions for `AmazonDynamoDBFullAccess` (or scoped access to `MovieMagic_Users`, `MovieMagic_Movies`, `MovieMagic_Bookings` and their indexes) and `AmazonSNSFullAccess` (or `sns:CreateTopic`, `sns:Subscribe`, `sns:Publish`).
2. **Launch EC2 & Open Ports**:
   - Use Amazon Linux 2023 or Ubuntu 22.04.
   - Allow inbound TCP traffic on port **80** (HTTP) and/or **5000** (Gunicorn) and **22** (SSH) in your Security Group.
3. **Install Dependencies & Provision AWS Resources**:
   ```bash
   git clone <your-repo-url> ~/movie-magic
   cd ~/movie-magic
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   # Edit .env with STORAGE_MODE=aws, AWS_REGION, and strong SECRET_KEY
   python setup_aws.py
   # Add the printed SNS_TOPIC_ARN into .env
   ```
4. **Run with Gunicorn + Systemd**:
   ```bash
   sudo cp deploy/movie-magic.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable movie-magic
   sudo systemctl start movie-magic
   sudo systemctl status movie-magic
   ```
5. *(Optional)* **Serve on Port 80 with Nginx**:
   ```bash
   sudo cp deploy/nginx.conf /etc/nginx/conf.d/movie-magic.conf
   sudo systemctl restart nginx
   ```
