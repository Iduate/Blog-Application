# Django Blog Application

A full-featured blog application built with Django that includes user authentication, CRUD operations for posts, commenting system, and post likes functionality.

## Features

- **User Authentication**
  - Login/Logout functionality
  - User registration through admin interface
  - Protected routes for authenticated users

- **Blog Posts**
  - Create new posts (authenticated users)
  - Read posts (all users)
  - Update posts (authors only)
  - Delete posts (authors only)
  - Pagination for post listings

- **Interaction Features**
  - Comment system on posts
  - Like/Unlike posts
  - Real-time like counter using AJAX

## Technology Stack

- Python 3.11
- Django 5.2.5
- Bootstrap 5
- jQuery (for AJAX functionality)
- SQLite (default database)
- django-widget-tweaks

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd "Blog Application"
```

2. Create a virtual environment and activate it:
```bash
python -m venv .venv
# On Windows
.venv\Scripts\activate
# On Unix or MacOS
source .venv/bin/activate
```

3. Install required packages:
```bash
pip install django django-widget-tweaks
```

4. Apply database migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

5. Create a superuser:
```bash
python manage.py createsuperuser
```

6. Run the development server:
```bash
python manage.py runserver
```

The application will be available at `http://127.0.0.1:8000/`

## Usage

1. Access the admin interface at `http://127.0.0.1:8000/admin/` to create users and manage content
2. Visit the home page at `http://127.0.0.1:8000/`
3. Log in at `http://127.0.0.1:8000/login/`
4. Create new posts at `http://127.0.0.1:8000/post/new/` (when logged in)

## Project Structure

```
Blog Application/
├── blog/                   # Main application directory
│   ├── migrations/        # Database migrations
│   ├── templates/        # HTML templates
│   │   └── blog/
│   ├── admin.py         # Admin configuration
│   ├── models.py        # Database models
│   ├── views.py         # View logic
│   └── urls.py          # URL routing
├── blog_project/         # Project configuration
│   ├── settings.py      # Project settings
│   ├── urls.py          # Main URL routing
│   └── wsgi.py          # WSGI configuration
├── manage.py            # Django management script
└── README.md            # Project documentation
```

## Models

- **Post**
  - title (CharField)
  - content (TextField)
  - created_date (DateTimeField)
  - updated_date (DateTimeField)
  - author (ForeignKey to User)
  - likes (ManyToManyField with User)

- **Comment**
  - post (ForeignKey to Post)
  - author (ForeignKey to User)
  - content (TextField)
  - created_date (DateTimeField)

## Security Features

- CSRF protection enabled
- User authentication required for creating/editing/deleting posts
- Author-only access for post modification
- Secure password handling

## License

This project is open-source and available under the MIT License.

## Contributing

1. Fork the repository
2. Create a new branch
3. Make your changes
4. Submit a pull request

## Support

For support, please open an issue in the repository or contact the maintainer.
