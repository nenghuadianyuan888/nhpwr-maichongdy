# -*- coding: utf-8 -*-
"""本地发布：把工程推送到 GitHub（main），触发 GitHub Pages 重建。
用法：python3 _src/publish.py -m "更新说明" [--no-push]
"""
import argparse, subprocess, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd, check=True):
    p = subprocess.run(cmd, cwd=ROOT, shell=True, text=True, capture_output=True)
    out = (p.stdout or "") + (p.stderr or "")
    print("$ %s\n%s" % (cmd, out.strip()[-1500:]))
    if check and p.returncode != 0:
        sys.exit(p.returncode)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-m", "--message", default="")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()
    run("git add -A")
    msg = a.message or "更新站点内容"
    p = run("git diff --cached --quiet", check=False)
    if p.returncode == 0:
        print("nothing to commit")
    else:
        run('git commit -m "%s"' % msg.replace('"', "'"))
    if not a.no_push:
        run("git push origin HEAD")
    return 0


if __name__ == "__main__":
    sys.exit(main())