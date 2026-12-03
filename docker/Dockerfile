FROM python:3.11-slim AS build
WORKDIR /app
COPY . .
RUN python scripts/build_site.py

FROM python:3.11-slim
WORKDIR /site
COPY --from=build /app/dist/ ./
COPY --from=build /app/pedagogy_tool/ /app/pedagogy_tool/
ENV PYTHONPATH=/app
EXPOSE 8080
CMD ["python", "-m", "pedagogy_tool", "serve", "--directory", "/site", "--port", "8080", "--host", "0.0.0.0"]
