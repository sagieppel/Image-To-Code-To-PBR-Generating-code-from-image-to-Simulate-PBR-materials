import os
import runpy


def run_code(code_path, outdir=None, size=512):
    """Load a PBR generator from a file and return (success, message)."""
    try:
        code_path = os.fspath(code_path)
        if outdir is None:
            outdir = os.path.join(os.path.dirname(code_path), "PBR")

        module = runpy.run_path(code_path)
        generate_pbr = module.get("generate_PBR")
        if not callable(generate_pbr):
            return False, f"{code_path} does not define a callable generate_PBR"

        os.makedirs(outdir, exist_ok=True)
        generate_pbr(outdir, size=size)
    except (Exception, SystemExit) as error:
        return False, f"{type(error).__name__}: {error}"

    return True, "PBR generation succeeded"
