import os

from cinema.app import create_app

if __name__ == "__main__":
    # Um único processo, múltiplas threads, sem reloader duplicando rotinas.
    create_app().run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")),
                     threaded=True, use_reloader=False)
