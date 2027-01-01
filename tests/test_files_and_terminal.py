#!/usr/bin/env python3
"""text files, environment variables and the terminal size on the Python, native and WebAssembly backends."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ZOOMY = os.path.join(os.path.dirname(HERE), "zoomy.py")
fails = 0
def check(label, ok, why=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok: fails += 1; print("   ", why[-400:])
SOURCE = '''Let a text be called saved_text
Let a text be called path_text
set path_text to "text_file_test.txt"
write "alpha,{1 + 2},ünï\\nsecond line" to file path_text
if file path_text exists:
    read file path_text into saved_text
    print saved_text
    print length of saved_text
append "!" to file path_text
read file path_text into saved_text
print saved_text
delete file path_text
if file path_text exists:
    print "still there"
else:
    print "gone"
print "[{environment variable "ZOOMY86_VALUE"}]"
print "[{environment variable "ZOOMY86_MISSING"}]"
print "{terminal width} x {terminal height}"
'''
EXPECT = "alpha,3,ünï\nsecond line\n23\nalpha,3,ünï\nsecond line!\ngone\n[hello world]\n[]\n"
env = dict(os.environ, ZOOMY86_VALUE="hello world", COLUMNS="91", LINES="37")
env.pop("ZOOMY86_MISSING", None)
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "a.zmy"); open(p, "w").write(SOURCE)
    for flag in ("--python", "--native", "--wasm"):
        b = subprocess.run([sys.executable, ZOOMY, p, flag, "--run"], capture_output=True, text=True, cwd=t, env=env)
        out = b.stdout.split("\n", 1)[1] if b.stdout.startswith("[Success]") else b.stdout
        out = out.replace("\r", "")
        tail = out.split("[]\n",1)[-1]
        check(flag + ": files and environment", out.startswith(EXPECT), b.stdout + b.stderr)
        if flag != "--native":      # the machine-code build asks the terminal itself (an ioctl) and ignores COLUMNS/LINES when piped
            check(flag + ": terminal size from COLUMNS and LINES", tail.strip() == "91 x 37", tail)
        else:
            check(flag + ": terminal size is 0 x 0 when output is piped", tail.strip() == "0 x 0", tail)

# text programs can also wait, switch key mode and read keys (the heap lowering knows those statements)
KEYS = """Let a text be called greeting
Let numbers be called key_code and waiting_flag
set greeting to "keys"
turn on key mode
wait 0.01 seconds
read the waiting input into waiting_flag
read a key into key_code without waiting
turn off key mode
print "{greeting} {waiting_flag} {key_code}"
"""
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "k.zmy"); open(p, "w").write(KEYS)
    for flag in ("--python", "--native", "--wasm"):
        b = subprocess.run([sys.executable, ZOOMY, p, flag, "--run"], capture_output=True, text=True, input="x", cwd=t)
        check(flag + ": key mode, waiting and reading a key in a text program", "keys 1 120" in b.stdout, b.stdout + b.stderr)
print(f"\n{fails} failure(s)"); sys.exit(1 if fails else 0)
