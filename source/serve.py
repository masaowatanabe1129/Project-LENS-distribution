"""Serve LENS and record answers and review feedback next to response.json."""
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
        if self.path not in ("/api/answers", "/api/feedback"):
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
            with ANSWER_LOCK:
                source = json.loads((ROOT / "response.json").read_text("utf-8"))
                if type(source.get("revision")) is not int or source["revision"] < 1:
                    return self.send_error(400)
                if any(update[k] != source[k] for k in ("documentId", "revision")):
                    return self.send_error(409)
                version = self.save_update(source, update)
        except AnswerFileConflict:
            return self.send_error(409)
        except (KeyError, TypeError, ValueError, OSError):
            return self.send_error(400)
        if version is None:
            self.send_response(204)
            self.end_headers()
            return
        result = json.dumps({"feedbackVersion": version}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(result)))
        self.end_headers()
        self.wfile.write(result)

    def save_update(self, source, update):
        path = ROOT / f"answers-v{source['revision']}.json"
        data = {k: source[k] for k in ("documentId", "revision")}
        data["answers"] = {}
        if path.exists():
            previous = json.loads(path.read_text("utf-8"))
            if any(previous[k] != data[k] for k in ("documentId", "revision")):
                raise AnswerFileConflict
            data.update(previous)
        version = None
        if self.path == "/api/answers":
            question = update["question"]
            answer = update["answer"]
            if question not in {s["id"] for s in source["dialogue"]["sections"]} or not isinstance(answer, dict):
                raise ValueError("Invalid answer")
            data["answers"][question] = answer
        else:
            feedback = update["feedback"]
            expected = update["feedbackVersion"]
            if type(expected) is not int or expected < 0 or not isinstance(feedback, list):
                raise ValueError("Invalid feedback update")
            for comment in feedback:
                if (not isinstance(comment, dict) or comment.get("type") not in ("question", "change_request")
                        or not isinstance(comment.get("targetId"), str) or not isinstance(comment.get("text"), str)
                        or type(comment.get("resolved")) is not bool):
                    raise ValueError("Invalid review comment")
            version = data.get("feedbackVersion", 0)
            if feedback == data.get("feedback"):
                return version
            if expected != version:
                raise AnswerFileConflict
            version += 1
            data.update(feedback=feedback, feedbackVersion=version)
        with NamedTemporaryFile(dir=ROOT, delete=False) as tmp:
            name = Path(tmp.name)
        try:
            name.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)
        return version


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
