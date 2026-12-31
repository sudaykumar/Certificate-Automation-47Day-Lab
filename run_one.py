"""Run one (process, seed): python run_one.py full 11   -> results/run_full_11.json"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "lab"))
from experiment import run
p, s = sys.argv[1], int(sys.argv[2]); tag = sys.argv[3] if len(sys.argv) > 3 else "r3"
port = 20000 + {"issuance_only":0,"inventory":100,"full":200}[p] + s * 400
os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
r = run(p, s, os.path.join(HERE, "work", f"{tag}_{p}_{s}"), base_port=port)
json.dump(r, open(os.path.join(HERE, "results", f"run_{p}_{s}.json"), "w"), indent=2); print(r)
