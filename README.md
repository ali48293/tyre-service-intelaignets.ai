# Tyre Tread Damage Detection Microservice

This microservice analyzes tyre images to detect tread depth and damage using computer vision and deep learning models (MiDaS).

## Features
- **Depth Estimation**: Uses MiDaS to create depth maps of tyre treads.
- **Damage Classification**: Classifies tyre condition as "New", "Good", or "Replace" based on groove depth.
- **REST API**: FastAPI-based interface for easy integration.
- **S3 Integration**: Automatically uploads input images and analysis results to AWS S3.
- **Database Tracking**: Logs all requests and results in a PostgreSQL database.

## Prerequisites
- **Python 3.10+**
- **Docker** (optional, for containerized deployment)
- **uv** (optional, for fast python package management)
- **PostgreSQL** database running locally or remotely.
- **AWS Credentials** for S3 access.

## Environment Setup
Create a `.env` file in the root directory with the following variables:

```env
# ---------------- AWS ----------------
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_BUCKET=your_bucket_name
AWS_REGION=us-west-1

# ---------------- Database ----------------
POSTGRES_SERVER=localhost
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
POSTGRES_DB=postgres
POSTGRES_PORT=5432
```

---

## 🚀 How to Run

### Option 1: Using Docker (Recommended)
This is the easiest way to run the application in an isolated environment.

1.  **Build the Image**:
    ```bash
    docker build -t tyre_detection_optimized .
    ```

2.  **Run the Container**:
    We provide a helper script that runs the container with host networking enabled (allowing it to access your local database).
    ```bash
    bash run_docker.sh
    ```
    *Alternatively, run manually (matching the script):*
    ```bash
    docker run -d \
      --name tyre_detection_optimized \
      -p 5000:5000 \
      --add-host=host.docker.internal:host-gateway \
      -e POSTGRES_SERVER=host.docker.internal \
      --env-file .env \
      tyre_detection_optimized
    ```

3.  **Access the API**:
    Open [http://localhost:5000/docs](http://localhost:5000/docs) to see the interactive API documentation.
    You can also verify the service is running by checking [http://localhost:5000/health](http://localhost:5000/health).

### Option 2: Using uv (Fast Python Manager)
If you prefer running locally with `uv`:

1.  **Install uv** (if not installed):
    ```bash
    pip install uv
    ```

2.  **Sync Dependencies**:
    Since `uv.lock` is present, use `uv sync` to install dependencies from `pyproject.toml` and `uv.lock` into a virtual environment.
    ```bash
    uv sync
    ```
    *Alternatively, if you want to install from `requriment.txt`:*
    ```bash
    uv pip install -r requriment.txt
    ```

3.  **Run the Application**:
    ```bash
    uv run main.py
    ```
    The server will start on `http://0.0.0.0:5000`.

## API Endpoints
- `POST /detect`: Upload an image file or provide an image URL for analysis.
- `GET /status/{process_id}`: Check the status and retrieve results for a specific process ID.
- `GET /docs`: Interactive Swagger UI.
