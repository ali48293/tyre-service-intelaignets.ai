# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Install system dependencies required for OpenCV
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container at /app
COPY requriment.txt .

# Remove cuda suffix to allow installing standard PyPI versions
RUN sed -i 's/[+]cu126//g' requriment.txt

# Install any needed packages specified in requriment.txt
# Using --no-cache-dir to keep the image size down
RUN pip install --no-cache-dir -r requriment.txt

# Copy the current directory contents into the container at /app
COPY . .

# Expose port 5000 to the outside world
EXPOSE 5000

# Run main.py when the container launches
CMD ["python", "main.py"]
