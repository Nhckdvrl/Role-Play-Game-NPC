"""Entry point with a __main__ guard for vLLM versions that start workers with spawn (fgvd env, Qwen3.5).
usage: same as score_abcd.py"""
import os
import runpy

if __name__ == "__main__":
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "score_abcd.py"), run_name="score_abcd")
