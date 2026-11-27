# CampusEvents - Event Registration System

Flask + SQLite + HTML/CSS/JS

## Features
- Admin: event create / edit / delete, registered students ki list, CSV download
- Student: sign up, login, event me register / cancel, "My events"
- Seat limit: seats full hone par registration band (race-safe)
- Ek student ek event me sirf ek baar register kar sakta hai

## Run
1. `pip install -r requirements.txt`
2. `python app.py`
3. Browser: http://127.0.0.1:5000

## Admin login (pehli baar apne aap banta hai)
- Email: admin@college.edu
- Password: admin123
(app.py me ADMIN_EMAIL / ADMIN_PASSWORD badal sakte hain, ya events.db delete karke dobara run karein.)

## Structure
```
app.py  schema.sql  requirements.txt
templates/  static/ (style.css, app.js)
```
