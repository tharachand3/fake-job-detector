FROM node:22-slim AS web
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
# The page takes its accuracy numbers from here.
COPY reports/ /reports/
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
# The free server has a fraction of one processor. By default the maths library starts
# a thread for every processor it sees, and those threads only get in each other's way.
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY detector/ detector/
COPY api/ api/
COPY models/ models/
COPY --from=web /web/dist web/dist
RUN useradd --create-home app
USER app
# No access log: a shared message can arrive in the address (/?text=...), and the page
# promises that nothing is saved.
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
