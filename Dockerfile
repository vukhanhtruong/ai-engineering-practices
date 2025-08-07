FROM python:3.13-slim

WORKDIR /app

# Install dependencies
COPY ./app/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy app code and config
COPY app/ /app
COPY .streamlit/ /app/.streamlit

# Expose Streamlit default port
EXPOSE 8501

# Run the app headlessly
CMD ["streamlit", "run", "/app/app.py", \
  "--server.address=0.0.0.0", \
  "--server.port=8501", \
  "--server.headless=true"]

