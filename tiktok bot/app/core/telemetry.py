import time
from aiohttp import web
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from loguru import logger

# Metrics definitions
DOWNLOADS_TOTAL = Counter('bot_downloads_total', 'Total number of successful downloads', ['service'])
ERRORS_TOTAL = Counter('bot_errors_total', 'Total number of errors', ['type'])
PROCESSING_TIME = Histogram('bot_processing_seconds', 'Time spent processing a request')

async def metrics_handler(request):
    """
    Export metrics for Prometheus.
    """
    data = generate_latest()
    return web.Response(body=data, content_type=CONTENT_TYPE_LATEST)

async def health_check_handler(request):
    """
    Simple health check for Docker/K8s.
    """
    return web.json_response({"status": "healthy", "timestamp": time.time()})

async def start_telemetry_server(host: str = "0.0.0.0", port: int = 8080):
    """
    Starts an aiohttp server for metrics and health checks.
    """
    app = web.Application()
    app.router.add_get('/metrics', metrics_handler)
    app.router.add_get('/health', health_check_handler)
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    
    logger.info(f"Telemetry server started at http://{host}:{port}")
    await site.start()
