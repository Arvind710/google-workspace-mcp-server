FROM python:3.12-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Non-root user the app will run as (-m creates a home dir + matching group;
# avoids assuming a specific nologin binary path exists in this base image)
RUN useradd -m appuser

WORKDIR /app

# Copy dependency files first for caching
COPY pyproject.toml uv.lock ./

# Install dependencies only — --no-install-project skips building the local
# package here, since source files (e.g. README.md, referenced by
# pyproject.toml) aren't copied into the image yet at this layer.
RUN uv sync --no-dev --frozen --no-install-project

# Copy the rest of the application
COPY . .

# Install the project itself
RUN uv sync --no-dev --frozen

# auth.py writes a refreshed token.json back to CWD at runtime (see
# get_credentials()'s refresh path), so appuser needs write access to /app.
RUN chown -R appuser:appuser /app
USER appuser

# Railway sets PORT automatically
CMD ["uv", "run", "python", "-m", "google_workspace_mcp.server"]
