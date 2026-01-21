# Use an official Python runtime as a parent image
FROM python:3.10-slim

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container at /app
COPY requriment.txt .

# Install CPU-only PyTorch and torchvision first to take advantage of caching and reduce size
# specific index-url is crucial for CPU-only versions, extra-index-url allows fetching other deps like typing-extensions from pypi
RUN pip install --no-cache-dir torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple

# Install other packages specified in requriment.txt
RUN pip install --no-cache-dir -r requriment.txt

# Copy the current directory contents into the container at /app
COPY . .

# Expose port 5000 to the outside world
EXPOSE 5000

# Run main.py when the container launches
CMD ["python", "main.py"]
