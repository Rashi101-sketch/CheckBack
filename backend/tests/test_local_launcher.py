import importlib.util
import io
from pathlib import Path
from unittest.mock import Mock


spec = importlib.util.spec_from_file_location("checkback_local_launcher", Path(__file__).parents[1] / "scripts" / "run_local.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class Response(io.BytesIO):
    status = 200

    def __init__(self, body, content_type="application/json"):
        super().__init__(body)
        self.headers = {"Content-Type": content_type}


def test_launcher_requires_both_backend_health_and_the_actual_console():
    opener = Mock()
    opener.open.side_effect = [Response(b'{"ok":true}'), Response(b'<title>CheckBack</title>', "text/html")]
    assert launcher.check_ready("http://127.0.0.1:8000", opener)[0]
    opener.open.side_effect = [Response(b'{"ok":true}'), Response(b'<title>Something else</title>', "text/html")]
    assert not launcher.check_ready("http://127.0.0.1:8000", opener)[0]
    opener.open.side_effect = [Response(b'{"ok":false}')]
    assert not launcher.check_ready("http://127.0.0.1:8000", opener)[0]
    opener.open.side_effect = [OSError("socket access forbidden")]
    ready, reason = launcher.check_ready("http://127.0.0.1:8000", opener)
    assert not ready and "forbidden" in reason


def test_launcher_stops_waiting_if_the_process_exits():
    child = Mock()
    child.poll.return_value = 1
    check = Mock()
    ready, reason = launcher.wait_ready(child, "http://127.0.0.1:8000", check=check)
    assert not ready and "exited" in reason
    check.assert_not_called()


def test_launcher_timeout_never_reports_ready():
    child = Mock()
    child.poll.return_value = None
    ready, reason = launcher.wait_ready(child, "http://127.0.0.1:8000", timeout=0)
    assert not ready and "timed out" in reason


def test_launcher_cleanup_only_terminates_the_process_it_started():
    child = Mock()
    child.poll.return_value = None
    launcher.stop_owned_process(child)
    child.terminate.assert_called_once()
    child.wait.assert_called_once_with(timeout=8)
    stopped = Mock()
    stopped.poll.return_value = 0
    launcher.stop_owned_process(stopped)
    stopped.terminate.assert_not_called()
