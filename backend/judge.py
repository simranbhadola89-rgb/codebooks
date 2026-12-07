"""Builds a hidden harness around the user's solution, runs it in a sandbox, and compares results.
User code is placed FIRST in the file so reported line numbers match the editor (minus PRELUDE lines)."""
import json, os, re, subprocess, tempfile, uuid

class InfraError(Exception): pass

PY_T = {"int[]": "List[int]", "int": "int", "bool": "bool", "string": "str"}
CPP_T = {"int[]": "vector<int>&", "int": "int", "bool": "bool", "string": "string"}
CPP_RET = {"int[]": "vector<int>", "int": "int", "bool": "bool", "string": "string"}
JAVA_T = {"int[]": "int[]", "int": "int", "bool": "boolean", "string": "String"}
JAVA_RET = {"int[]": "int[]", "int": "int", "bool": "boolean", "string": "String"}
PRELUDE = {
    "python": "from typing import List\n",
    "cpp": "#include <bits/stdc++.h>\nusing namespace std;\n",
    "java": "import java.util.*;\n",
}

def starter(lang, fn):
    n, ps, r = fn["name"], fn["params"], fn["returns"]
    if lang == "python":
        args = ", ".join(f"{a}: {PY_T[t]}" for a, t in ps)
        return f"class Solution:\n    def {n}(self, {args}) -> {PY_T[r]}:\n        # Write your solution here\n        pass\n"
    if lang == "java":
        args = ", ".join(f"{JAVA_T[t]} {a}" for a, t in ps)
        default = {"int": "0", "bool": "false", "string": '""', "int[]": "new int[0]"}.get(r, "null")
        return f"class Solution {{\n    public {JAVA_RET[r]} {n}({args}) {{\n        // Write your solution here\n        return {default};\n    }}\n}}\n"
    args = ", ".join(f"{CPP_T[t]} {a}" for a, t in ps)
    return f"class Solution {{\npublic:\n    {CPP_RET[r]} {n}({args}) {{\n        // Write your solution here\n\n    }}\n}};\n"

def enc_arg(t, v):
    if t == "int[]": return f"{len(v)} " + " ".join(map(str, v))
    if t == "bool": return "1" if v else "0"
    return str(v)

def dec_out(t, s):
    if t == "int[]": return json.loads(s)
    if t == "int": return int(s)
    if t == "bool": return s.strip() == "true"
    return s

def show(v): return json.dumps(v, separators=(",", ":")) if not isinstance(v, str) else json.dumps(v)

def fmt_input(fn, args): return "\n".join(f"{a} = {show(v)}" for (a, _), v in zip(fn["params"], args))

PY_HARNESS = '''
import sys as _s, time as _t, traceback as _tb, json as _j
def _enc(r):
    if isinstance(r, bool): return "true" if r else "false"
    if isinstance(r, list): return _j.dumps(r, separators=(",", ":"))
    return str(r)
def _main():
    L = _s.stdin.read().split("\\n"); T = int(L[0]); p = 1; out = _s.__stdout__
    types = %(types)s
    for _ in range(T):
        args = []
        for t in types:
            l = L[p]; p += 1
            args.append(list(map(int, l.split()[1:])) if t == "int[]" else int(l) if t == "int" else l == "1" if t == "bool" else l)
        try:
            _s.stdout = _s.stderr; t0 = _t.perf_counter()
            r = Solution().%(name)s(*args); ms = (_t.perf_counter() - t0) * 1000; _s.stdout = out
            out.write("@@OK %%.3f %%s\\n" %% (ms, _enc(r)))
        except BaseException as e:
            _s.stdout = out; ln = [f.lineno for f in _tb.extract_tb(e.__traceback__) if f.filename.endswith("main.py")]
            out.write("@@ERR %%d %%s\\n" %% (ln[-1] if ln else 0, (type(e).__name__ + ": " + str(e)).replace("\\n", " ")))
        out.flush()
    try:
        import resource; out.write("@@MEM %%d\\n" %% resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    except Exception: pass
_main()
'''

def cpp_harness(fn):
    reads, names = [], []
    for i, (_, t) in enumerate(fn["params"]):
        v = f"a{i}"; names.append(v)
        reads.append({"int[]": f'getline(cin,l); vector<int> {v}; {{istringstream is(l); int n; is>>n; {v}.resize(n); for(auto&x:{v}) is>>x;}}',
                      "int": f"getline(cin,l); int {v}=stoi(l);", "bool": f'getline(cin,l); bool {v}=(l=="1");',
                      "string": f"getline(cin,l); string {v}=l;"}[t])
    return f'''
static string enc(int v){{return to_string(v);}}
static string enc(bool v){{return v?"true":"false";}}
static string enc(const string&v){{return v;}}
static string enc(const vector<int>&v){{string s="[";for(size_t i=0;i<v.size();i++){{if(i)s+=",";s+=to_string(v[i]);}}return s+"]";}}
int main(){{ios::sync_with_stdio(false);string l;getline(cin,l);int T=stoi(l);
 for(int t=0;t<T;t++){{
  {" ".join(reads)}
  try{{Solution sol;auto t0=chrono::steady_clock::now();auto r=sol.{fn["name"]}({",".join(names)});
   double ms=chrono::duration<double,milli>(chrono::steady_clock::now()-t0).count();
   cout<<"@@OK "<<ms<<" "<<enc(r)<<"\\n"<<flush;}}
  catch(const exception&e){{cout<<"@@ERR 0 "<<e.what()<<"\\n"<<flush;}}
 }}}}
'''

def java_harness(fn):
    """Harness as a separate public class Main that calls Solution."""
    reads, names, types = [], [], []
    for i, (_, t) in enumerate(fn["params"]):
        v = f"a{i}"; names.append(v); types.append(t)
        if t == "int[]":
            reads.append(f'String[] _p{i}=br.readLine().trim().split("\\\\s+"); int _n{i}=Integer.parseInt(_p{i}[0]); int[] {v}=new int[_n{i}]; for(int _j=0;_j<_n{i};_j++) {v}[_j]=Integer.parseInt(_p{i}[_j+1]);')
        elif t == "int":
            reads.append(f'int {v}=Integer.parseInt(br.readLine().trim());')
        elif t == "bool":
            reads.append(f'boolean {v}=br.readLine().trim().equals("1");')
        else:
            reads.append(f'String {v}=br.readLine();')
    ret = fn["returns"]
    if ret == "int[]":
        enc_body = 'StringBuilder sb=new StringBuilder("["); for(int i=0;i<r.length;i++){if(i>0)sb.append(",");sb.append(r[i]);} return sb.append("]").toString();'
    elif ret == "bool":
        enc_body = 'return r?"true":"false";'
    elif ret == "int":
        enc_body = 'return String.valueOf(r);'
    else:
        enc_body = 'return r;'
    return f'''
class Main {{
  static String enc({JAVA_RET[ret]} r) {{ {enc_body} }}
  public static void main(String[] args) throws Exception {{
    java.io.BufferedReader br = new java.io.BufferedReader(new java.io.InputStreamReader(System.in));
    int T = Integer.parseInt(br.readLine().trim());
    for (int t = 0; t < T; t++) {{
      {" ".join(reads)}
      try {{
        Solution sol = new Solution();
        long t0 = System.nanoTime();
        {JAVA_RET[ret]} r = sol.{fn["name"]}({",".join(names)});
        double ms = (System.nanoTime() - t0) / 1e6;
        System.out.println("@@OK " + String.format(java.util.Locale.US, "%.3f", ms) + " " + enc(r));
        System.out.flush();
      }} catch (Throwable e) {{
        System.out.println("@@ERR 0 " + e.getClass().getSimpleName() + ": " + String.valueOf(e.getMessage()).replace("\\n", " "));
        System.out.flush();
      }}
    }}
  }}
}}
'''

def build_source(lang, code, fn):
    if lang == "python":
        return PRELUDE[lang] + code + "\n" + PY_HARNESS % {"types": json.dumps([t for _, t in fn["params"]]), "name": fn["name"]}
    if lang == "java":
        # User provides class Solution; harness provides class Main
        return PRELUDE[lang] + code + "\n" + java_harness(fn)
    return PRELUDE[lang] + code + "\n" + cpp_harness(fn)

def _docker_available():
    import shutil
    return shutil.which("docker") is not None

def _run_unsafe(lang, work, stdin_text, total):
    """Run without Docker. Works on Windows and Unix. DEVELOPMENT ONLY."""
    import sys
    inp = os.path.join(work, "input.txt")
    if lang == "python":
        py = sys.executable or "python"
        with open(inp, "r", encoding="utf-8") as fin:
            p = subprocess.run([py, os.path.join(work, "main.py")], stdin=fin,
                               capture_output=True, text=True, timeout=total, errors="replace",
                               cwd=work, env={"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8"})
        return p
    if lang == "java":
        # Compile all .java files then run Main
        sources = [os.path.join(work, f) for f in os.listdir(work) if f.endswith(".java")]
        compile_p = subprocess.run(["javac", "-encoding", "UTF-8"] + sources,
                                   capture_output=True, text=True, timeout=30, errors="replace", cwd=work)
        if compile_p.returncode != 0:
            class Fake:
                returncode = 101
                stdout = "@@CE\n" + (compile_p.stderr or compile_p.stdout or "compile failed")
                stderr = ""
            return Fake()
        with open(inp, "r", encoding="utf-8") as fin:
            return subprocess.run(["java", "-Xss8m", "-Xmx256m", "-cp", work, "Main"], stdin=fin,
                                  capture_output=True, text=True, timeout=total, errors="replace",
                                  cwd=work, env={"PATH": os.environ.get("PATH", "")})
    # C++
    exe = os.path.join(work, "a.exe" if os.name == "nt" else "a")
    compile_p = subprocess.run(["g++", "-O2", "-std=c++17", "-o", exe, os.path.join(work, "main.cpp")],
                               capture_output=True, text=True, timeout=30, errors="replace", cwd=work)
    if compile_p.returncode != 0:
        class Fake:
            returncode = 101
            stdout = "@@CE\n" + (compile_p.stderr or compile_p.stdout or "compile failed")
            stderr = ""
        return Fake()
    with open(inp, "r", encoding="utf-8") as fin:
        return subprocess.run([exe], stdin=fin, capture_output=True, text=True, timeout=total,
                              errors="replace", cwd=work, env={"PATH": os.environ.get("PATH", "")})

def _sandbox(lang, source, stdin_text, limit_s, mem_mb):
    """Returns dict(status, stdout, stderr, code). status: ok|timeout|mle|compile_error."""
    unsafe = os.environ.get("CODEBOOKS_UNSAFE_LOCAL") == "1" or not _docker_available()
    with tempfile.TemporaryDirectory() as d:
        try: os.chmod(d, 0o755)
        except Exception: pass
        if lang == "python":
            fn = "main.py"
        elif lang == "java":
            # Split user Solution and Main harness into separate files for javac
            # source = PRELUDE + user code (class Solution) + harness (class Main)
            # Write whole thing as one file then also extract — simpler: write Solution.java and Main.java
            # For simplicity write combined source as Solution.java containing both classes is invalid
            # (only one public class). Our Solution is package-private, Main is package-private — OK in one file?
            # In Java, only one public top-level class per file, named after file. Both can be package-private.
            fn = "Main.java"  # both classes package-private is fine in one file named Main.java only if Main is the public one
            # Actually both are non-public so filename can be anything; use Combined.java or Main.java
            fn = "Main.java"
        else:
            fn = "main.cpp"
        for name, text in ((fn, source), ("input.txt", stdin_text)):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f: f.write(text)
            try: os.chmod(os.path.join(d, name), 0o644)
            except Exception: pass
        total = limit_s + (25 if lang in ("cpp", "java") else 3)
        name = None
        try:
            if unsafe:
                p = _run_unsafe(lang, d, stdin_text, total)
            else:
                name = "cb-" + uuid.uuid4().hex[:12]
                if lang == "python":
                    inner = 'python /work/main.py < /work/input.txt'
                    image = "python:3.12-slim"
                elif lang == "java":
                    inner = ('javac -encoding UTF-8 /work/Main.java 2>/tmp/ce.txt || { echo @@CE; cat /tmp/ce.txt; exit 101; }; '
                             'java -Xss8m -Xmx%dm -cp /work Main < /work/input.txt' % mem_mb)
                    image = "eclipse-temurin:21-jdk"
                else:
                    inner = ('g++ -O2 -std=c++17 -o /tmp/a /work/main.cpp 2>/tmp/ce.txt || { echo @@CE; cat /tmp/ce.txt; exit 101; }; '
                             '/tmp/a < /work/input.txt')
                    image = "gcc:13"
                cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--memory", f"{mem_mb}m", "--memory-swap", f"{mem_mb}m",
                       "--pids-limit", "64", "--cpus", "1", "--read-only", "--tmpfs", "/tmp:rw,exec,size=64m", "--cap-drop", "ALL",
                       "--security-opt", "no-new-privileges", "--user", "65534:65534", "-v", f"{d}:/work:ro", image, "sh", "-c", inner]
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=total, errors="replace",
                                   env={"PATH": os.environ.get("PATH", "")})
        except subprocess.TimeoutExpired as e:
            if name: subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            return {"status": "timeout", "stdout": (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), "stderr": "", "code": -1}
        except FileNotFoundError as e:
            raise InfraError(f"Code runner missing a required program ({e.filename or 'unknown'}). For C++ install g++, for Java install JDK, or use Python.")
        out, err = (p.stdout or "")[:65536], (p.stderr or "")[:8192]
        if not unsafe and p.returncode == 125: raise InfraError("Docker could not start the sandbox: " + err.strip()[:200])
        if out.startswith("@@CE"): return {"status": "compile_error", "stdout": out[5:], "stderr": err, "code": p.returncode}
        if p.returncode == 137 and "@@" not in out[-200:]: return {"status": "mle", "stdout": out, "stderr": err, "code": 137}
        return {"status": "ok", "stdout": out, "stderr": err, "code": p.returncode}

def _compile_error(lang, text, offset):
    if lang == "cpp":
        m = re.search(r"main\.cpp:(\d+):(\d+): (?:fatal )?error: (.*)", text)
        if m: return {"category": "Compilation Error", "message": m.group(3), "line": int(m.group(1)) - offset, "col": int(m.group(2))}
    elif lang == "java":
        m = re.search(r"Main\.java:(\d+):(?:\d+:)?\s*error:\s*(.*)", text)
        if m: return {"category": "Compilation Error", "message": m.group(2).strip(), "line": int(m.group(1)) - offset, "col": None}
        msg = [x for x in text.strip().splitlines() if "error:" in x][-1:] or [text.strip()[:300] or "Compilation failed"]
        return {"category": "Compilation Error", "message": msg[0], "line": None, "col": None}
    else:
        lines = re.findall(r'main\.py", line (\d+)', text); msg = [x for x in text.strip().splitlines() if x][-1:] or ["Syntax error"]
        return {"category": "Compilation Error", "message": msg[0], "line": int(lines[-1]) - offset if lines else None, "col": None}
    return {"category": "Compilation Error", "message": text.strip()[:500] or "Compilation failed", "line": None, "col": None}

def evaluate(problem, lang, code, tests, limit_ms, mem_mb, hide_hidden=True):
    """tests: list of {args, expected, hidden}. Returns result dict (no persistence)."""
    fn = problem["function"]; types = [t for _, t in fn["params"]]
    stdin = f"{len(tests)}\n" + "\n".join("\n".join(enc_arg(t, v) for t, v in zip(types, tc["args"])) for tc in tests) + "\n"
    offset = PRELUDE[lang].count("\n")
    r = _sandbox(lang, build_source(lang, code, fn), stdin, max(1, limit_ms // 1000), mem_mb)
    res = {"verdict": None, "passed": 0, "total": len(tests), "runtime_ms": None, "memory_kb": None, "cases": [], "error": None,
           "time_limit_ms": limit_ms, "memory_limit_mb": mem_mb}
    if r["status"] == "compile_error":
        res.update(verdict="Compilation Error", error=_compile_error(lang, r["stdout"], offset)); return res
    results, mem = [], None
    for ln in r["stdout"].splitlines():
        if ln.startswith("@@OK "): _, ms, out = (ln.split(" ", 2) + [""])[:3]; results.append(("ok", float(ms), out))
        elif ln.startswith("@@ERR "): _, line, msg = (ln.split(" ", 2) + [""])[:3]; results.append(("err", int(line or 0), msg))
        elif ln.startswith("@@MEM "): mem = int(ln.split()[1])
    if not results and lang == "python" and "SyntaxError" in r["stderr"]:
        res.update(verdict="Compilation Error", error=_compile_error(lang, r["stderr"], offset)); return res
    total_ms, verdict = 0.0, None
    for i, tc in enumerate(tests):
        hide = tc.get("hidden") and hide_hidden
        case = {"index": i + 1, "hidden": bool(hide), "passed": False, "input": None if hide else fmt_input(fn, tc["args"]),
                "expected": None if hide else show(tc["expected"]), "actual": None, "error": None}
        if i >= len(results):
            if r["status"] == "timeout": verdict = verdict or "Time Limit Exceeded"; case["error"] = f"Exceeded {limit_ms} ms"
            elif r["status"] == "mle": verdict = verdict or "Memory Limit Exceeded"; case["error"] = f"Exceeded {mem_mb} MB"
            else:
                verdict = verdict or "Runtime Error"; case["error"] = f"Process crashed (exit code {r['code']})"
                res["error"] = res["error"] or {"category": "Runtime Error", "message": (r["stderr"].strip().splitlines() or [case["error"]])[-1], "line": None, "col": None}
            res["cases"].append(case); break
        kind, a, b = results[i]
        if kind == "err":
            verdict = verdict or "Runtime Error"; case["error"] = b
            res["error"] = res["error"] or {"category": "Runtime Error", "message": b, "line": a - offset if a else None, "col": None}
        else:
            total_ms += a
            try:
                actual = dec_out(fn["returns"], b); exp = tc["expected"]
                ok = sorted(actual) == sorted(exp) if problem.get("unordered") and isinstance(exp, list) else actual == exp
                case["actual"] = None if hide else show(actual); case["passed"] = ok
            except Exception: case["error"] = "Could not read output"
            if not case["passed"]: verdict = verdict or "Wrong Answer"
            else: res["passed"] += 1
        res["cases"].append(case)
    res["verdict"] = verdict or "Accepted"
    if r["status"] == "timeout": res["verdict"] = "Time Limit Exceeded"
    if res["verdict"] == "Accepted" or results:
        res["runtime_ms"] = round(total_ms, 2); res["memory_kb"] = mem
    return res
