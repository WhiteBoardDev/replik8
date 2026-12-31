import threading
from pathlib import Path
import requests
import pytest
import time
from web_server import main



def temp_download_folder():
    temp_download_folder = "temp_test_download"
    Path(temp_download_folder).unlink(missing_ok=True)
    Path(temp_download_folder).mkdir()


@pytest.fixture(scope="session", autouse=True)
def launch_server():
    Path("db/pytest.db").unlink(missing_ok=True)
    with open("test_server.log", "w") as log_file:
        print("launching server")
        stop_event = threading.Event()
        server_args = [
                "--website_base_url",
                "http://localhost:8080",
                "--server_port",
                "8080",
                "--server_id",
                "local-test",
                "--bind_address",
                "0.0.0.0",
                "--disable_https",
                "True",
                "--announce_url",
                "http://localhost:8080",
                "--database_file",
                "db/pytest.db",
                "--test_root_password",
                "123456789012345abc",
                "--test_root_peer_key",
                "root_peer_test_test"
            ]
        server_thread = threading.Thread(
                target=main,
                args=(server_args, stop_event),
                daemon=True
                )

        server_thread.start()
    
        attempts = 0
        while True:
            if attempts > 10:
                raise Exception("Server refused to start")
            attempts = attempts + 1
            try:
                resp = requests.get("http://localhost:8080")
                assert resp.status_code == 401
                break
            except:
                time.sleep(0.5)
                pass
        
        yield

        stop_event.set()
        server_thread.join(5)

