from pathlib import Path
import subprocess
import tempfile
import unittest
import gitspool as app


class Tests(unittest.TestCase):
    def test_real_repo(self):
        with tempfile.TemporaryDirectory() as folder:
            def git(*args):
                return subprocess.check_output(["git", "-C", folder, *args])
            git("init", "-q")
            git("config", "user.name", "Test identity")
            git("config", "user.email", "test@example.invalid")
            path = Path(folder) / "a name.txt"
            path.write_text("private source")
            git("add", ".")
            git("commit", "-qm", "private subject")
            git("mv", "a name.txt", "b.txt")
            git("commit", "-qm", "move")
            rows = app.history(folder, 10)
            self.assertEqual([r["files"] for r in rows], [["a name.txt"], ["a name.txt", "b.txt"]])
            self.assertEqual(app.history(folder, 1), rows[-1:])
            page = app.render(app.model(rows, "secret-project", mask=True))
            for value in ("private source", "private subject", "secret-project", "a name.txt",
                          "b.txt", "test@example.invalid", rows[0]["id"], rows[0]["day"]):
                self.assertNotIn(value, page)

    def test_safe_embedding(self):
        data = app.model([dict(id="x", day="", files=["</script><script>bad()"])], "</script>")
        self.assertEqual(app.render(data).count("</script>"), 1)

    def test_limit(self):
        with self.assertRaises(ValueError):
            app.history(".", 0)
        with self.assertRaises(ValueError):
            app.model([], "empty")

    def test_sample(self):
        rows = app.json.loads((app.ROOT / "example.json").read_text())
        model = app.model(rows, "pallets/flask", demo=True)
        self.assertEqual(len(model["frames"]), 40)
        self.assertEqual(model["total"], 42)
        self.assertEqual(sum("src/flask/app.py" in r["files"] and "tests/test_basic.py" in r["files"] for r in rows), 3)

    def test_top_paths(self):
        rows = [dict(day="", id="x", files=[str(i) for i in range(300)]),
                dict(day="", id="y", files=["99"])]
        m = app.model(rows, "foo")
        self.assertEqual(len(m["paths"]), 48)
        self.assertIn("99", m["paths"])
        self.assertEqual(m["frames"][0]["total"], 300)
