# ETA Calculator

This is a Flask-based web application that provides real-time bus arrival information (PIS - Passenger Information System) for different cities. It is designed to be extensible, allowing for the addition of new cities and data sources.

## Project Overview

The application exposes several endpoints:

- A home page to display general information.
- City-specific views (e.g., `/delhi/...`) to show PIS for individual stops.
- A RESTful API (`/v2/...`) for programmatic access to the data.

It integrates with Elastic APM for performance monitoring, which can be configured via environment variables.

## Prerequisites

- Python 3.x
- `pip` for package management
- A virtual environment tool (e.g., `venv`)

## Installation and Setup

1. **Clone the repository:**

   ```bash
   git clone https://github.com/transport-stack/eta-calculator.git
   cd eta-calculator
   ```

2. **Create and activate a virtual environment:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

   On Windows, use: `venv\Scripts\activate`

3. **Install the required packages:**

   ```bash
   pip install -r requirements.txt
   ```

## Environment Variables

The application uses environment variables for configuration. Create a `.env` file in the project root and add the following variables. You can use `env_main.py` as a reference.

```ini
# .env file

# Elastic APM Configuration (Optional)
ELASTIC_APM_ENABLED=False
ELK_SECRET_TOKEN=your_elk_secret_token
ELK_SERVER_URL=your_elk_server_url
```

If `ELASTIC_APM_ENABLED` is set to `True`, the application will attempt to connect to your Elastic APM server.

## Running Migrations and Seeding Data

The project contains a script to generate URL slugs for transit stops from a GTFS file. This is necessary for the PIS URLs to function correctly.

Run the following script to populate the stop database:

```bash
python scripts/create_url_slugs_from_stops_gtfs.py
```

## Running the Application

To start the Flask development server, run:

```bash
flask run
```

Or directly via `app.py`:

```bash
python app.py
```

The application will be accessible at `http://127.0.0.1:5000` by default, though the `app.py` script specifies a different host and port if run directly.

## Project Structure

- `app.py`: The main Flask application entry point.
- `requirements.txt`: A list of Python dependencies.
- `views/`: Contains the blueprints for different web pages (e.g., Delhi-specific views).
- `api/`: Contains the blueprints for the RESTful API endpoints.
- `modules/`: Houses reusable business logic and utility functions.
- `templates/`: HTML templates for rendering web pages.
- `scripts/`: Utility scripts for tasks like database seeding.
- `tests/`: Contains the test suite for the application.
- `cronjobs/`: Scripts intended to be run on a schedule.

## Running Tests

To run the test suite, you can use `pytest`:

```bash
pytest
```

This will discover and run the tests located in the `tests/` directory.
