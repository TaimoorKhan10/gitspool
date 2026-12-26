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

    def test_shallow_history(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            origin = root / "origin"
            subprocess.run(["git", "init", "-q", str(origin)], check=True)

            def git(*args):
                subprocess.run(["git", "-C", str(origin), *args], check=True)

            git("config", "user.name", "Fixture")
            git("config", "user.email", "test@example.invalid")
            (origin / "stable.txt").write_text("unchanged")
            for i in range(3):
                (origin / "edited.txt").write_text(str(i))
                git("add", ".")
                git("commit", "-qm", str(i))

            full = app.history(origin)
            self.assertEqual(len(full), 3)
            clone = root / "shallow"
            subprocess.run(["git", "clone", "-q", "--depth=1", origin.as_uri(), str(clone)],
                           check=True)
            with self.assertRaisesRegex(ValueError, "fetch-depth: 0"):
                app.history(clone)
            subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--deepen=1"], check=True)
            self.assertEqual(app.history(clone), full[-1:])
            subprocess.run(["git", "-C", str(clone), "fetch", "-q", "--unshallow"], check=True)
            self.assertEqual(app.history(clone), full)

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
