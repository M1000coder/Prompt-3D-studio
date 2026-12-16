#!/usr/bin/env python3
"""CLI: python3 run.py "a blue robot" --format glb --out robot.glb
        python3 run.py --serve
"""
import argparse, sys
from pathlib import Path
from prompt3d.parser import plan_scene
from prompt3d.exporters import EXPORTERS, EXTENSIONS
from prompt3d.server import serve

def main():
    ap=argparse.ArgumentParser(description="One sentence -> editable 3D scene")
    ap.add_argument("prompt",nargs="*",help="scene description, French or English")
    ap.add_argument("--format",choices=sorted(EXPORTERS),default="glb")
    ap.add_argument("--out",help="output file (default: prompt-3d-scene.<ext>)")
    ap.add_argument("--detail",type=int,choices=[0,1,2,3],default=2)
    ap.add_argument("--serve",action="store_true",help="start the local studio interface")
    ap.add_argument("--port",type=int,default=8765)
    args=ap.parse_args()
    if args.serve:
        serve(port=args.port); return 0
    prompt=" ".join(args.prompt).strip()
    if not prompt:
        ap.print_help(); return 2
    scene=plan_scene(prompt,args.detail)
    out=Path(args.out or f"prompt-3d-scene.{EXTENSIONS[args.format]}")
    out.write_bytes(EXPORTERS[args.format](scene,args.detail))
    print(f"{out}  ({scene['object_count']} objects, {out.stat().st_size} bytes)")
    return 0

if __name__=="__main__":
    sys.exit(main())
