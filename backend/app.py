from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

from db import init_db, save_user
from personalized_scraper import run_scraper_for_user, WEBSITES, scrape_website

# Load environment variables from .env
load_dotenv()

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend
init_db()  # Ensure SQLite table is ready

# Send a confirmation email
def send_email(to_email, subject, body):
    from_email = os.getenv("EMAIL_ADDRESS")
    password = os.getenv("EMAIL_PASSWORD")

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(from_email, password)
            smtp.send_message(msg)
            print(f"[OK] Email sent to {to_email}")
    except Exception as e:
        print(f"[ERROR] Email error: {e}")

# Registration API endpoint
@app.route("/register", methods=["POST"])
def register():
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ["firstName", "lastName", "email", "country", "preferences", "frequency"]
        for field in required_fields:
            if not data.get(field):
                return jsonify({"message": f"{field} is required"}), 400
        
        # Map camelCase to snake_case for database
        user = {
            "first_name": data["firstName"],
            "last_name": data["lastName"],
            "email": data["email"],
            "country": data["country"],
            "phone": data.get("phone", ""),
            "address": data.get("address", ""),
            "preferences": data["preferences"],
            "frequency": data["frequency"].lower()
        }

        # Save to database
        save_user(user)
        print("[DB] User saved to SQLite")

        # Send confirmation email
        confirmation_body = f"""Hello {user['first_name']},

You have successfully registered for refugee opportunity updates.

We'll send you info about:
- {', '.join(user['preferences'])}
Frequency: {user['frequency'].capitalize()}

Best,
Refugee Opportunities Team
"""
        send_email(user["email"], "Your Refugee Opportunity Subscription", confirmation_body)

        # Run scraper for user
        run_scraper_for_user(user)

        return jsonify({
            "message": "Registration successful",
            "email": user["email"]
        }), 201

    except Exception as e:
        print(f"[ERROR] Registration error: {e}")
        return jsonify({"message": "An error occurred during registration. Please try again."}), 500

# Opportunities API endpoint
@app.route("/opportunities", methods=["GET"])
def opportunities():
    try:
        all_results = {}
        for site in WEBSITES:
            results = scrape_website(site)
            if results:
                all_results[site] = [{"title": title, "url": url} for title, url in results]
        
        return jsonify({
            "opportunities": all_results,
            "total": sum(len(v) for v in all_results.values())
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Opportunities error: {e}")
        return jsonify({"message": "Failed to fetch opportunities"}), 500

# Health check endpoint
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(debug=True, port=5000)
