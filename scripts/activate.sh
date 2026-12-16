# Source from any directory. No global shell/conda/pip configuration is changed.
B2D_PROJECT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export B2D_ROOT="$B2D_PROJECT/data"
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1
export HF_HUB_DISABLE_XET=1
export PYTHONPATH="$B2D_PROJECT${PYTHONPATH:+:$PYTHONPATH}"
source "$B2D_PROJECT/.venv/bin/activate"
cd "$B2D_PROJECT"
