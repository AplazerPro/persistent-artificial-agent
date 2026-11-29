"""Create a generated world and print its initial runtime state."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"src"))
from experiment_001.runtime import create_world_runtime
def main():
    parser=argparse.ArgumentParser(description="Preview initial world runtime state.")
    parser.add_argument("--seed",type=int,default=1)
    parser.add_argument("--profile",default="baseline_001")
    args=parser.parse_args()
    runtime=create_world_runtime(args.profile,args.seed)
    print("World Runtime 001")
    print(json.dumps(runtime.to_summary(),indent=2))
    walkable=sum(runtime.is_walkable(x,y) for y in range(runtime.height) for x in range(runtime.width))
    print(f"Walkable tiles: {walkable}/{runtime.width*runtime.height}")
if __name__=="__main__": main()
