"""Serve the local LENS workspace and record answers next to response.json."""
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

ROOT = Path(__file__).resolve().parent
ANSWER_LOCK = Lock()


class LensHandler(SimpleHTTPRequestHandler):
    timeout = 15

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_POST(self):
        if self.path != "/api/answers":
            return self.send_error(404)
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host or self.headers.get("Origin") != f"http://{host}":
            return self.send_error(403)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 1024 * 1024:
                return self.send_error(413)
            update = json.loads(self.rfile.read(size))
            source = json.loads((ROOT / "response.json").read_text("utf-8"))
            if type(source.get("revision")) is not int or source["revision"] < 1:
                return self.send_error(400)
            if any(update[k] != source[k] for k in ("documentId", "revision")):
                return self.send_error(409)
            question = update["question"]
            if question not in {s["id"] for s in source["dialogue"]["sections"]}:
                return self.send_error(400)
            answer = update["answer"]
            if not isinstance(answer, dict):
                return self.send_error(400)
            with ANSWER_LOCK:
                self.save_answer(source, question, answer)
        except AnswerFileConflict:
            return self.send_error(409)
        except (KeyError, TypeError, ValueError, OSError):
            return self.send_error(400)
        self.send_response(204)
        self.end_headers()

    @staticmethod
    def save_answer(source, question, answer):
        path = ROOT / f"answers-v{source['revision']}.json"
        data = {k: source[k] for k in ("documentId", "revision")}
        data["answers"] = {}
        if path.exists():
            previous = json.loads(path.read_text("utf-8"))
            if any(previous[k] != data[k] for k in ("documentId", "revision")):
                raise AnswerFileConflict
            data["answers"] = previous["answers"]
        data["answers"][question] = answer
        with NamedTemporaryFile(dir=ROOT, delete=False) as tmp:
            name = Path(tmp.name)
        try:
            name.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


class AnswerFileConflict(Exception):
    """The answer file belongs to a different document or revision."""


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8001), LensHandler) as server:
        host, port = server.server_address
        print(f"LENS Workspace: http://{host}:{port}/index.html", flush=True)
        print("Press Ctrl+C to stop the server.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
