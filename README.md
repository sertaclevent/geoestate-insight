# GeoEstate Insight

Map-based property analysis web app built with **React + Leaflet + Django REST + PostgreSQL**.

This project focuses on a clean MVP:
- Interactive map with residential property markers
- Filterable property dataset (city, district, type, rooms, price, size)
- Property detail panel
- Statistics panel
- District-aware valuation estimate (price/m2 benchmark based)
- Buy opportunity detection (`estimated value > asking price`)
- Superuser-only custom data entry screen
- Deployable structure with backend + database via Docker

## Project Overview

GeoEstate Insight visualizes synthetic residential listings on a map and supports quick market analysis workflows:
- left panel for filters
- center map for geospatial exploration
- right panel for statistics and selected property insights

The valuation endpoint uses benchmark average price per square meter and returns an estimated value for the selected property area.

## Tech Stack

- Frontend: React (Vite), React-Leaflet, Axios
- Backend: Django, Django REST Framework, django-cors-headers
- Database: PostgreSQL
- Runtime: Docker Compose (backend + postgres)

## Features (MVP)

- `GET /api/properties/`
  - Returns property list for map markers and filtered listing
- `GET /api/properties/{id}/`
  - Returns property detail
- `GET /api/statistics/`
  - Returns aggregate stats for filtered set
- `POST /api/valuation/`
  - Returns benchmark `price_per_sqm` and estimated valuation
- `GET /api/opportunities/`
  - Returns purchase opportunities for current filters (sorted by upside)
- `POST /api/auth/superuser-login/`
  - Returns auth token for superuser data entry
- `POST /api/admin/properties/`
  - Creates property record (superuser token required)

Supported filters on list/statistics:
- `city`, `district`, `property_type`, `rooms`
- `min_price`, `max_price`
- `min_sqm`, `max_sqm`
- Optional map bounds: `min_lat`, `max_lat`, `min_lng`, `max_lng`

## Database Schema

Main table: `properties_property`
- `title`, `description`
- `city`, `district`, `address`
- `latitude`, `longitude`
- `property_type` (`apartment`, `house`, `villa`)
- `rooms`, `area_sqm`, `price_eur`
- `created_at`, `updated_at`

## API Overview

### `GET /api/properties/`
Example:
```http
GET /api/properties/?city=Berlin&district=Mitte&min_price=250000&max_price=900000
```

### `GET /api/properties/{id}/`
Example:
```http
GET /api/properties/12/
```

### `GET /api/statistics/`
Example:
```http
GET /api/statistics/?city=Berlin&property_type=apartment
```

Response includes:
- `total_properties`
- `avg_price`, `min_price`, `max_price`
- `avg_area_sqm`, `avg_rooms`
- `avg_price_per_sqm`

### `POST /api/valuation/`
Request:
```json
{
  "city": "Berlin",
  "district": "Mitte",
  "property_type": "apartment",
  "area_sqm": "85.00"
}
```

### `GET /api/opportunities/`
Example:
```http
GET /api/opportunities/?city=Berlin&property_type=apartment&limit=25
```

Result fields include:
- `benchmark_source`, `benchmark_price_per_sqm`
- `estimated_price`
- `upside_amount`, `upside_percent`

Response:
```json
{
  "benchmark_source": "district",
  "benchmark_samples": 45,
  "benchmark_price_per_sqm": "7245.31",
  "estimated_price": "615851.35",
  "currency": "EUR"
}
```

### `POST /api/auth/superuser-login/`
Request:
```json
{
  "username": "admin",
  "password": "your-password"
}
```

Response:
```json
{
  "token": "YOUR_AUTH_TOKEN",
  "username": "admin"
}
```

### `POST /api/admin/properties/`
Headers:
```http
Authorization: Token YOUR_AUTH_TOKEN
```

Request example:
```json
{
  "title": "Modern Apartment in Mitte",
  "description": "Newly listed property.",
  "city": "Berlin",
  "district": "Mitte",
  "address": "Example Str 15",
  "latitude": "52.520900",
  "longitude": "13.401100",
  "property_type": "apartment",
  "rooms": 3,
  "area_sqm": "81.00",
  "price_eur": "549000.00"
}
```

## Setup Instructions

## 1) Backend + PostgreSQL (Docker)

```bash
docker compose up --build
```

This starts:
- PostgreSQL on `localhost:5432`
- Django API on `http://localhost:8000`

On first run backend executes:
- `python manage.py migrate`
- `python manage.py seed_properties --if-empty --count 450`

Create a superuser (once) for data entry:
```bash
docker compose exec backend python manage.py createsuperuser
```

## 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on:
- `http://localhost:5173`

Set API base url in `frontend/.env`:
```bash
VITE_API_BASE_URL=http://localhost:8000/api
```

Open `http://localhost:5173`, then switch to `Superuser Data Entry` from the top bar.

## 3) Local Backend Without Docker (Optional)

Use local Python environment and run:
```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_properties --count 450 --if-empty
python manage.py createsuperuser
python manage.py runserver
```

## Sample Data Note

Data is synthetic and generated for demo purposes. Listings do not represent real properties.

## Screenshots

Add screenshots into `docs/screenshots/` and link here:
- Dashboard overview
- Superuser data entry form
- Property detail + valuation panel

## Future Improvements (Post-MVP)

- Heatmap by density / price
- Draw polygon for area-based analysis
- Nearby POI analysis (transport, school, market)
- Comparable properties suggestion
- PDF valuation export
- Saved searches

## CV Positioning

Suggested CV line:

**GeoEstate Insight - Map-Based Property Analysis Tool**  
Developed a full-stack web application using React, Django, and Leaflet to visualize and analyze residential property data through an interactive map interface. Implemented filtering, location-based property exploration, statistical summaries, and a basic valuation module using district-level price-per-square-meter benchmarks. Designed REST APIs for property retrieval, analytics, and valuation, and deployed the application as a live demo.
