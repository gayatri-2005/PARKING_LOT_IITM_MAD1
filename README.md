ParkMate – Vehicle Parking App
 Project Overview
Smart Park is a web-based application to manage vehicle parking lots. It helps users book parking spots easily and lets admins manage parking lots and view summaries like revenue and bookings. This is useful for both customers and parking lot owners.

Technologies Used
Flask – Web framework to build backend

SQLite – Database to store users, bookings, and parking info

Flask-Login – For user login and session management

Flask-Migrate – To manage database changes

Chart.js – For displaying charts in admin summary

HTML + CSS + Bootstrap – To design user interface

🗃️ Database Tables
User – Stores name, email, mobile, is_admin

ParkingLot – Stores name, address, price per hour, total spots

ParkingSpot – Linked to lots, each spot has name and status

Booking – Tracks user bookings with start and release time

🚀 How to Run the App
Clone or download this project folder.

Make sure you have Python and Flask installed.

Open terminal and go to project folder.

Run the following commands:
pip install -r requirements.txt
python app.py
Open browser and visit: http://127.0.0.1:5000

🔐 Admin Credentials
When app runs first time, it creates an admin automatically:
Username: Gayathri  
Password: Gaya123