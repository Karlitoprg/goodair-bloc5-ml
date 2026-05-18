FROM apache/spark:3.4.1

USER root

# Python + pip
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Alias python
RUN ln -s /usr/bin/python3 /usr/bin/python

# Libs ML + EDA
RUN pip3 install --no-cache-dir \
    psycopg2-binary \
    sqlalchemy \
    pandas \
    scikit-learn \
    jupyterlab \
    matplotlib \
    seaborn \
    fastapi \
    "uvicorn[standard]" \
    pydantic \
    requests

WORKDIR /app

COPY train_pm25.py /app/train_pm25.py
RUN mkdir -p /app/models

CMD ["jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root"]
