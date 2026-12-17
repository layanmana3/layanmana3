FROM node:24-alpine AS ui
WORKDIR /ui
COPY package.json dashboard.jsx ./
RUN npm install && npx esbuild dashboard.jsx --bundle --minify --outfile=app.js
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
COPY public public
COPY --from=ui /ui/app.js public/app.js
RUN useradd -m pilot && chown pilot /app
USER pilot
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
