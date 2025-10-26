# Currency Exchange API

A RESTful API that fetches country data from external sources, stores it in a MySQL database, and provides various endpoints for querying and managing the data.

## Features

- Fetch and cache country data from external APIs
- Store country information including exchange rates
- Calculate estimated GDP using population and exchange rates
- Filter countries by region or currency
- Sort countries by estimated GDP
- Generate and serve summary images
- CRUD operations for country records

## Setup Instructions

### Prerequisites

- Python 3.8+
- MySQL 5.7+
- Virtual Environment (optional but recommended)

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd <repository-directory>
```

2. Create and activate a virtual environment (optional):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure the database:
- Create a MySQL database
- Update the .env file with your database credentials

5. Run migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

6. Start the development server:
```bash
python manage.py runserver
```

## Environment Variables

Create a `.env` file in the root directory with the following variables:

```env
# MySQL
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASS=your_password
DB_NAME=country_cache

# App
APP_HOST=0.0.0.0
APP_PORT=8000

# External
COUNTRIES_API=https://restcountries.com/v2/all?fields=name,capital,region,population,flag,currencies
EXCHANGE_API=https://open.er-api.com/v6/latest/USD

# Request timeouts (seconds)
EXTERNAL_TIMEOUT=10

# Other
CACHE_IMAGE_PATH=./app/cache/summary.png
```

## API Endpoints

- `POST /countries/refresh` - Fetch all countries and exchange rates
- `GET /countries` - List all countries (supports filtering and sorting)
  - Query parameters:
    - `region=Africa` - Filter by region
    - `currency=NGN` - Filter by currency code
    - `sort=gdp_desc` - Sort by estimated GDP
- `GET /countries/:name` - Get country details by name
- `DELETE /countries/:name` - Delete a country record
- `GET /status` - Show total countries and last refresh timestamp
- `GET /countries/image` - Get summary image

## Example Response

```json
{
  "id": 1,
  "name": "Nigeria",
  "capital": "Abuja",
  "region": "Africa",
  "population": 206139589,
  "currency_code": "NGN",
  "exchange_rate": 1600.23,
  "estimated_gdp": 25767448125.2,
  "flag_url": "https://flagcdn.com/ng.svg",
  "last_refreshed_at": "2025-10-22T18:00:00Z"
}
```

## Error Handling

The API returns appropriate HTTP status codes and error messages:

- 400 Bad Request - Invalid input data
- 404 Not Found - Resource not found
- 500 Internal Server Error - Server-side error
- 503 Service Unavailable - External API unavailable

## Dependencies

- Django - Web framework
- Django REST framework - REST API toolkit
- Requests - HTTP library
- Pillow - Image processing
- MySQL client - Database connector
- Python-dotenv - Environment variables management