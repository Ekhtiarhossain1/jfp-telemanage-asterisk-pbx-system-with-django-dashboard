# JFP Asterisk Dashboard

A Django dashboard for managing JFP Asterisk extensions, departments, IVR queues, and call history.

## Prerequisites

- Python 3
- Django 6.1
- MySQL-compatible database and its Python driver (for example, `mysqlclient`)
- An Asterisk installation for PBX integration

## Local setup

Create and activate a virtual environment, then install the project dependencies used by your environment. Configure values before running the application:

```bash
export DJANGO_SECRET_KEY='generate-a-long-random-value'
export DB_PASSWORD='your-database-password'
export DB_NAME='asteriskcdr'
export DB_USER='asteriskuser'
python manage.py migrate
python manage.py runserver
```

Additional configuration is documented in [`.env.example`](.env.example). Do not commit a real `.env` file or Asterisk credentials.

## Upload to GitHub

1. Create a new empty repository on GitHub. Do not initialize it with a README, `.gitignore`, or license.
2. From this folder, initialize and commit the project:

   ```bash
   git init -b main
   git add .
   git commit -m "Initial commit"
   ```

3. Connect the GitHub repository and push (replace the URL):

   ```bash
   git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
   git push -u origin main
   ```

GitHub will ask you to sign in or use a personal access token when needed. Keep the repository private unless you have confirmed no private infrastructure details should be public.
