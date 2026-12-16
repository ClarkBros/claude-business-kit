"""Serves the made-up sites on this computer, checks each one, and compares with answer-key.json.
Run: python3 tests/run_test.py"""
import datetime, http.server, json, os, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
from crawl import Site, Robots
from checks import Checker


def serve(folder):
    root = os.path.join(HERE, "sites", folder)

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            p = self.path.split("?")[0].lstrip("/")
            for c in (p, p + ".html", os.path.join(p, "index.html")):
                f = os.path.join(root, c)
                if os.path.isfile(f):
                    break
            else:
                self.send_response(404); self.end_headers(); self.wfile.write(b"not here"); return
            t = open(f, encoding="utf-8").read().replace("{{BASE}}", "http://127.0.0.1:%d" % self.server.server_port).replace("{{YEAR}}", str(datetime.date.today().year))
            self.send_response(200)
            self.send_header("Content-Type", {"txt": "text/plain", "xml": "application/xml"}.get(f.rsplit(".", 1)[-1], "text/html") + "; charset=utf-8")
            self.end_headers(); self.wfile.write(t.encode())
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, "http://127.0.0.1:%d/" % s.server_port


def main():
    key = json.load(open(os.path.join(HERE, "answer-key.json")))
    tot = {"found": 0, "missed": 0, "false alarms": 0, "right to pass": 0}
    for name in ("bad", "good", "mixed", "holdout"):
        srv, url = serve(name)
        out = Checker(Site(url, delay=0)).run()
        srv.shutdown()
        print("\n%s: %d of 15 pass" % (name.upper(), sum(r["status"] == "pass" for r in out.values())))
        for k, (want, words, why) in key[name].items():
            r = out[int(k.rstrip("b"))]
            if want == "fail":
                res = "found" if r["status"] == "fail" and words.lower() in (r["proof"] + " ".join(r["notes"])).lower() else "missed"
            else:
                res = "right to pass" if r["status"] == "pass" and words.lower() in r["proof"].lower() else "false alarms"
            tot[res] += 1
            if res in ("missed", "false alarms") or "-v" in sys.argv:
                print("  %-13s check %-3s %s | got %s: %s" % (res.upper(), k, why, r["status"], r["proof"]))
    print("\n" + ", ".join("%s %d" % kv for kv in tot.items()))
    rb = [("", "GPTBot", "/", True), ("User-agent: *\nDisallow: /", "Googlebot", "/", False), ("User-agent: *\nDisallow: /\nUser-agent: Googlebot\nAllow: /", "Googlebot", "/x", True),
          ("User-agent: *\nDisallow: /a\nAllow: /a/b", "x", "/a/b/c", True), ("User-agent: *\nDisallow: /*.pdf$", "x", "/q.pdf", False), ("User-agent: *\nDisallow: /*.pdf$", "x", "/q.pdfx", True),
          ("User-agent: *\nDisallow:", "x", "/", True), ("# hi\nUSER-AGENT: oai-searchbot\ndisallow: /", "OAI-SearchBot", "/", False)]
    bad = [c for c in rb if Robots(c[0]).verdict(c[1], c[2])[0] != c[3]]
    print("robots.txt rules: %d of %d right" % (len(rb) - len(bad), len(rb)))
    return 1 if tot["missed"] or tot["false alarms"] or bad else 0


if __name__ == "__main__":
    sys.exit(main())
