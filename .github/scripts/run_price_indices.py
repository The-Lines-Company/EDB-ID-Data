import runpy, traceback, os, sys
try:
    runpy.run_path(".github/scripts/update_price_indices.py", run_name="__main__")
except SystemExit as e:
    if e.code not in (0, None):
        os.makedirs("price_indices", exist_ok=True)
        open("price_indices/last_run_error.md", "w").write(f"Exited {e.code}\n\n" + (open(os.environ["PR_BODY"]).read() if os.environ.get("PR_BODY") and os.path.exists(os.environ["PR_BODY"]) else ""))
    raise
except Exception:
    os.makedirs("price_indices", exist_ok=True)
    open("price_indices/last_run_error.md", "w").write("```\n" + traceback.format_exc() + "\n```\n")
    raise
