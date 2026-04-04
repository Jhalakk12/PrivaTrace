"""Helper: run build_pptx.py but save to PrivaTrace_v2.pptx to avoid file-lock."""
import os

__file__ = os.path.abspath(os.path.join(os.path.dirname(__file__) if '__file__' in dir() else '.', 'build_pptx.py'))
ALT_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PrivaTrace_v2.pptx")

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_pptx.py"), encoding="utf-8").read()
src = src.replace("prs.save(OUT_PATH)", "prs.save(_ALT_OUT)")
src = "_ALT_OUT = " + repr(ALT_OUT) + "\n" + src

ns = {"__file__": os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_pptx.py")}
exec(compile(src, "build_pptx.py", "exec"), ns)
