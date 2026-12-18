import pathlib
import subprocess
import sys
import tempfile
import textwrap
import unittest

WORKFLOW = pathlib.Path(__file__).resolve().parents[1] / ".github/workflows/security.yml"
SOURCE = WORKFLOW.read_text().split("<<'PY_OSV_EMPTY'\n", 1)[1].split("          PY_OSV_EMPTY", 1)[0]
SCRIPT = textwrap.dedent(SOURCE)


class EmptyPackageSources(unittest.TestCase):
    def check_source(self, name, content, expected):
        with tempfile.TemporaryDirectory() as directory:
            source = pathlib.Path(directory) / name
            if content is not None:
                source.write_text(content)
            log = pathlib.Path(directory) / "osv.txt"
            log.write_text(f"Scanned {source} file and found 0 packages\n")
            result = subprocess.run([sys.executable, "-c", SCRIPT, str(log)], capture_output=True, text=True)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_project_references_are_not_packages(self):
        self.check_source("app.csproj", '<Project><ItemGroup><ProjectReference Include="Core.csproj" /></ItemGroup></Project>', 0)

    def test_properties_are_not_packages(self):
        self.check_source("Directory.Build.props", '<Project><PropertyGroup><TargetFramework>net10.0</TargetFramework></PropertyGroup></Project>', 0)

    def test_namespaced_empty_manifest(self):
        self.check_source("app.csproj", '<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003" />', 0)

    def test_package_reference_remains_blocking(self):
        self.check_source("app.csproj", '<Project><ItemGroup><PackageReference Include="Example" Version="1.0" /></ItemGroup></Project>', 1)

    def test_central_package_version_remains_blocking(self):
        self.check_source("Directory.Packages.props", '<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003"><ItemGroup><PackageVersion Include="Example" Version="1.0" /></ItemGroup></Project>', 1)

    def test_lockfiles_remain_blocking(self):
        for name in ["pnpm-lock.yaml", "package-lock.json", "packages.lock.json", "bun.lock"]:
            with self.subTest(name=name):
                self.check_source(name, "{}", 1)

    def test_malformed_missing_and_wrong_xml_remain_blocking(self):
        for content in ["<Project>", "<Other />", None]:
            with self.subTest(content=content):
                self.check_source("app.csproj", content, 1)

    def test_scanner_directory_is_not_lockfile(self):
        with tempfile.TemporaryDirectory() as directory:
            log = pathlib.Path(directory) / "osv.txt"
            log.write_text(f"Scanned {directory} file and found 0 packages\n")
            result = subprocess.run([sys.executable, "-c", SCRIPT, str(log)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
