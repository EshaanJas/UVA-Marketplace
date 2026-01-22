# Marketplace (Django)

UVA second-hand marketplace web application providing user accounts, listings, file uploads (local or S3), and messaging between users.

Quick start (development)
1. python -m venv venv
2. source venv/bin/activate
3. pip install -r requirements.txt
4. Create a `.env` file at project root with at minimum:
   -  GOOGLE_CLIENT_ID, GOOGLE_SECRET_KEY
   -  AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_STORAGE_BUCKET_NAME
5. python manage.py migrate
6. python manage.py createsuperuser
7. python manage.py runserver

License
- See [`license.md`](license.md:1)
