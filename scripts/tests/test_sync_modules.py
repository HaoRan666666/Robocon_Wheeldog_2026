import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "sync_modules", Path(__file__).resolve().parents[1] / "sync_modules.py"
)
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.sources = self.root / "sources"
        self.sources.mkdir()
        for name in sync.MODULES:
            repo = self.sources / name
            sync.git("init", "-b", "main", str(repo), cwd=self.sources)
            (repo / "src").mkdir()
            (repo / "src/main.py").write_text(f"# {name}\n")
            (repo / "src/obsolete.py").write_text("# obsolete\n")
            (repo / "src/build").mkdir()
            (repo / "src/build/ignored.py").write_text("# build output\n")
            (repo / "src/robot.yaml").write_text("calibration: team only\n")
            (repo / "src/policy.onnx").write_text("excluded model\n")
            (repo / "src/.env.prod").write_text("example=exclude\n")
            (repo / "src/large.txt").write_bytes(b"x" * (sync.MAX_FILE + 1))
            (repo / "src/lfs.txt").write_text("version https://git-lfs.github.com/spec/v1\n")
            (repo / "src/linked.py").symlink_to("main.py")
            self.commit(name)
        self.config = {
            name: {"repository": f"example/{name}", "branch": "main",
                   "redistribution_approval": "Review fixture", "include": ["src/*"]}
            for name in sync.MODULES
        }
        self.destination = self.root / "modules"

    def commit(self, name, *, allow_empty=False):
        repo = self.sources / name
        sync.git("add", "-A", cwd=repo)
        args = ["--allow-empty"] if allow_empty else []
        sync.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-m", "Fixture", *args, cwd=repo)

    def fetch(self, name, source, workspace, target):
        repo = self.sources / name
        sha = sync.git("rev-parse", "HEAD", cwd=repo).decode().strip()
        sync.export_tree(repo, sha, source["include"], target)
        return {"repository": f"https://github.com/{source['repository']}",
                "branch": source["branch"], "commit": sha}

    def run_sync(self, **options):
        sync.synchronize(self.root, self.config, fetch=self.fetch, **options)

    def manifest(self):
        return json.loads((self.destination / sync.MANIFEST).read_text())

    def test_add_modify_delete_and_exclude(self):
        self.run_sync()
        first = self.manifest()
        self.assertEqual(set(first["files"]), {
            "training/src/main.py", "training/src/obsolete.py",
            "deployment/src/main.py", "deployment/src/obsolete.py",
        })
        src = self.sources / "training/src"
        (src / "obsolete.py").unlink()
        (src / "main.py").write_text("# modified\n")
        (src / "new.py").write_text("# new\n")
        (src / "new.py").chmod(0o755)
        self.commit("training")
        self.commit("deployment", allow_empty=True)
        self.run_sync()
        second = self.manifest()
        self.assertNotEqual(first["modules"]["training"]["commit"], second["modules"]["training"]["commit"])
        self.assertEqual(first["modules"]["deployment"], second["modules"]["deployment"])
        self.assertTrue(second["files"]["training/src/new.py"][1])
        self.assertFalse((self.destination / "training/src/obsolete.py").exists())
        self.assertEqual((self.destination / "training/src/main.py").read_text(), "# modified\n")

    def test_filtered_only_change_preserves_manifest_bytes(self):
        self.run_sync()
        before = (self.destination / sync.MANIFEST).read_bytes()
        (self.sources / "training/src/policy.onnx").write_text("new excluded model")
        self.commit("training")
        self.run_sync()
        self.assertEqual(before, (self.destination / sync.MANIFEST).read_bytes())

    def test_second_source_failure_preserves_both_snapshots(self):
        self.run_sync()
        before = self.manifest()
        (self.sources / "training/src/main.py").write_text("# changed\n")
        self.commit("training")
        def fetch_then_fail(name, source, workspace, target):
            if name == "deployment":
                raise OSError("unavailable")
            return self.fetch(name, source, workspace, target)

        with self.assertRaisesRegex(OSError, "unavailable"):
            sync.synchronize(self.root, self.config, fetch=fetch_then_fail)
        self.assertEqual(before, self.manifest())

    def test_promotion_failure_restores_previous_snapshot(self):
        self.run_sync()
        before = self.manifest()
        (self.sources / "training/src/main.py").write_text("# changed\n")
        self.commit("training")
        rename = Path.rename

        def fail_promotion(path, destination):
            if path.name == "next":
                raise OSError("promotion failed")
            return rename(path, destination)

        with patch.object(Path, "rename", fail_promotion):
            with self.assertRaisesRegex(OSError, "promotion failed"):
                self.run_sync()
        self.assertEqual(before, self.manifest())
        self.assertEqual(before["files"], sync.inventory(self.destination))

    def test_restart_recovers_interrupted_swap(self):
        self.run_sync()
        before = self.manifest()
        self.destination.rename(self.root / ".snapshot-sync/previous")
        self.run_sync()
        self.assertEqual(before, self.manifest())

    def test_local_edits_are_preserved(self):
        self.run_sync()
        path = self.destination / "training/src/main.py"
        path.write_text("# local edit\n")
        with self.assertRaisesRegex(ValueError, "local changes"):
            self.run_sync()
        self.assertEqual(path.read_text(), "# local edit\n")

    def test_possible_secret_aborts(self):
        secret = b"-----BEGIN " + b"PRIVATE KEY-----"
        (self.sources / "training/src/main.py").write_bytes(secret)
        self.commit("training")
        with self.assertRaisesRegex(ValueError, "credential-like"):
            self.run_sync()
        self.assertFalse(self.destination.exists())

    def test_unapproved_sources_are_never_fetched(self):
        for source in self.config.values():
            source["include"] = []
            source["redistribution_approval"] = ""
        with patch.object(self, "fetch") as fetch:
            self.run_sync()
        fetch.assert_not_called()
        self.assertFalse(self.destination.exists())

    def test_materialize_fetches_selected_branch(self):
        source = self.config["training"]
        fixture_repo = self.sources / "training"
        sync.git("branch", "unrelated", cwd=fixture_repo)
        (fixture_repo / "src/main.py").write_text("# main branch tip\n")
        self.commit("training")
        git = sync.git

        def route_to_fixture(*args, **kwargs):
            if args[0] == "fetch":
                args = tuple(fixture_repo.as_uri() if part.startswith("https://") else part
                             for part in args)
            return git(*args, **kwargs)

        workspace = self.root / "clones"
        workspace.mkdir()
        with patch.object(sync, "verify_public") as verify, patch.object(sync, "git", route_to_fixture):
            details = sync.materialize("training", source, workspace, self.destination)
        verify.assert_called_once_with(source["repository"])
        self.assertEqual(details["commit"], git("rev-parse", "main", cwd=fixture_repo).decode().strip())
        self.assertEqual((self.destination / "src/main.py").read_text(), "# main branch tip\n")
        self.assertFalse((self.destination / ".git").exists())

    def test_private_source_is_rejected_before_git_fetch(self):
        response = {"private": True, "visibility": "private", "full_name": "example/training"}
        with patch.object(sync, "urlopen") as urlopen, patch.object(sync, "git") as git:
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(response)
            with self.assertRaisesRegex(ValueError, "public visibility"):
                sync.materialize("training", self.config["training"], self.root, self.destination)
        git.assert_not_called()

    def test_renamed_source_fails_identity_check(self):
        response = {"private": False, "visibility": "public", "full_name": "example/renamed"}
        with patch.object(sync, "urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = json.dumps(response)
            with self.assertRaisesRegex(ValueError, "repository identity"):
                sync.verify_public("example/training")


if __name__ == "__main__":
    unittest.main()
