# KrishiSetu Multi-Agent System

A production-ready FastAPI backend for an agricultural intelligence platform powered by multi-agent systems.

## Project Structure

```
KrishiSetu/
├── app/
│   ├── api/                 # API route handlers and endpoints
│   ├── agents/              # Multi-agent system components
│   ├── core/                # Core configuration and utilities
│   │   └── config.py        # Environment and settings management
│   ├── models/              # Pydantic models and schemas
│   ├── services/            # Business logic and services
│   ├── main.py              # FastAPI application entry point
│   └── __init__.py
├── requirements.txt         # Python dependencies
├── .env.example             # Example environment variables
└── README.md               # Project documentation
```

## Quick Start

### Prerequisites

- Python 3.9+
- pip or poetry

### Installation

1. **Clone the repository:**
   ```bash
   cd KrishiSetu
   ```

2. **Create a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your GCP and Firebase credentials
   ```

5. **Run the application:**
   ```bash
   python -m uvicorn app.main:app --reload
   ```

The API will be available at `http://localhost:8000`

- API Documentation: `http://localhost:8000/docs` (Swagger UI)
- Alternative Documentation: `http://localhost:8000/redoc` (ReDoc)
- Health Check: `http://localhost:8000/health`

## Configuration

Environment variables are managed through the `.env` file. Required variables:

- `GCP_PROJECT_ID`: Your Google Cloud Project ID
- `GCP_REGION`: GCP region (default: us-central1)
- `FIREBASE_CREDENTIALS_PATH`: Path to Firebase service account JSON file
- `DEBUG`: Debug mode (default: False)
- `LOG_LEVEL`: Logging level (default: INFO)

## API Endpoints

### Health Check
- **GET** `/health` - Application health status

### Root
- **GET** `/` - Welcome endpoint and API information

## Development

### Running with Hot Reload

```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Project Dependencies

- **FastAPI**: Modern web framework for building APIs
- **Uvicorn**: ASGI server
- **Google Cloud AI Platform**: For AI/ML services
- **Firebase Admin SDK**: Real-time database and authentication
- **Pydantic**: Data validation using Python type annotations
- **python-dotenv**: Environment variable management

## Production Deployment

For production deployment:

1. Create a proper `.env` file with production values
2. Set `DEBUG=False`
3. Use a production ASGI server (e.g., Gunicorn with Uvicorn workers)
4. Enable HTTPS/SSL
5. Set appropriate CORS origins
6. Configure logging and monitoring

Example production command:
```bash
gunicorn app.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --access-logfile - \
    --error-logfile -
```

## State Management and Sessions

- Uses environment-based configuration
- Stateless API design for horizontal scalability
- Support for GCP and Firebase integration

## Contributing

1. Follow PEP 8 style guidelines
2. Use type hints for all functions
3. Add docstrings to all modules, classes, and functions
4. Ensure code is well-tested before submitting

## License

Proprietary - KrishiSetu Team

## Support

For issues and questions, please contact the development team.
