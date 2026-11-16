import os
import logging
import threading

from cinema.app import create_app
from cinema.publisher import start_publisher

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = create_app()
    stop = threading.Event()
    publisher = start_publisher(stop)
    try:
        # Um único processo de API com threads, sem reloader duplicando rotinas.
        app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")),
                threaded=True, use_reloader=False)
    finally:
        stop.set()
        publisher.join(timeout=15)
