"""Build the internal source candidate; no cloud calls or binary runtime."""
import argparse
import hashlib
import os
from pathlib import Path
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 2 * 1024 * 1024
VERSION = "0.1.0"
FILES = (
    'README.md',
    'docs/CANDIDATO.md',
    'docs/ENGENHARIA_REVERSA.md',
    'docs/GUIA_DE_VALIDACAO.md',
    'docs/specs/metadados-no-plano.md',
    'docs/specs/rejeitar-nulo-nos-controles-de-orcamento.md',
    'scripts/package_candidate.py',
    'terraform/alerts.tf',
    'terraform/allocation.tf',
    'terraform/budget.tf',
    'terraform/forecast.tf',
    'terraform/horizon_budget.tf',
    'terraform/main.tf',
    'terraform/outputs.tf',
    'terraform/risk.tf',
    'terraform/terraform.tfvars.example',
    'terraform/tests/alerts.tftest.hcl',
    'terraform/tests/allocation.tftest.hcl',
    'terraform/tests/budget.tftest.hcl',
    'terraform/tests/budget_null.tftest.hcl',
    'terraform/tests/environment.tftest.hcl',
    'terraform/tests/forecast.tftest.hcl',
    'terraform/tests/forecast_enforcement.tftest.hcl',
    'terraform/tests/horizon_budget.tftest.hcl',
    'terraform/tests/risk.tftest.hcl',
    'terraform/tests/scalar_null.tftest.hcl',
    'terraform/variables.tf',
    'tests/test_package_candidate.py',
)

def read_source(path):
    before = path.lstat()
    if (path.resolve(strict=True) != path or not stat.S_ISREG(before.st_mode)
            or before.st_nlink != 1):
        raise ValueError("candidate requires unaliased regular sources")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1
                or not os.path.samestat(before, opened)):
            raise ValueError("source changed during open")
        if opened.st_size > MAX_BYTES:
            raise ValueError("candidate source exceeds 2 MiB")
        data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("candidate source exceeds 2 MiB")
    return data


def build(destination):
    entries = {name: read_source(ROOT / name) for name in FILES}
    entries["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n"
        for name, data in sorted(entries.items())
    ).encode()
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    created = None
    try:
        with os.fdopen(os.open(destination, flags, 0o600), "wb") as target:
            created = os.fstat(target.fileno())
            with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED) as archive:
                for name, data in sorted(entries.items()):
                    entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    archive.writestr(entry, data)
    except BaseException:
        if created is not None:
            try:
                if os.path.samestat(created, Path(destination).lstat()):
                    Path(destination).unlink()
            except OSError:
                pass
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=f"Build local candidate {VERSION}")
    parser.add_argument("destination", type=Path)
    build(parser.parse_args().destination)
