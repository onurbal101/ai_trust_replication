"""Describe or check the reference math libraries without saving local paths."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

import numpy
import scipy

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent / "verification/numerics.json"
THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")
R_INFO = """
cat(jsonlite::toJSON(list(
  version=as.character(getRversion()), platform=R.version$platform,
  blas=basename(unname(extSoftVersion()["BLAS"])), lapack=as.character(La_version()),
  GLMMadaptive=packageDescription("GLMMadaptive",fields="Version"),
  geepack=as.character(packageVersion("geepack")), lme4=as.character(packageVersion("lme4")),
  library_count=length(.libPaths()), prefix=normalizePath(file.path(R.home(),"../.."))
),auto_unbox=TRUE))
"""


def numerical_stack():
    executable = os.environ.get("TRUST_RSCRIPT", "Rscript")
    details = json.loads(
        subprocess.check_output([executable, "--vanilla", "-e", R_INFO], text=True)
    )
    metadata = Path(details.pop("prefix")) / "conda-meta"
    binaries = {}
    for name in ("libopenblas", "libblas", "liblapack", "llvm-openmp"):
        for path in metadata.glob(name + "-*.json"):
            package = json.loads(path.read_text())
            binaries[name] = {k: package[k] for k in ("version", "build", "md5")}

    def library(module):
        config = module.__config__.CONFIG["Build Dependencies"]
        return dict(
            version=module.__version__,
            blas=config["blas"]["name"],
            lapack=config["lapack"]["name"],
        )

    return dict(
        platform=platform.system(),
        architecture=platform.machine(),
        os_version=platform.mac_ver()[0] or platform.release(),
        python=platform.python_version(),
        numpy=library(numpy),
        scipy=library(scipy),
        r=details,
        r_binaries=binaries,
        threads={k: os.getenv(k) for k in THREADS},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    current = numerical_stack()
    print(json.dumps(current, indent=2))
    if args.check:
        expected = json.loads(BASELINE.read_text())
        different = [k for k in expected if current.get(k) != expected[k]]
        if different:
            sys.exit(
                "Reference environment differs for "
                + ", ".join(different)
                + ". See verification/numerics.json."
            )
